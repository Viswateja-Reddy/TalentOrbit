"""Centralized asynchronous LLM engine using OpenAI SDK with Groq endpoint."""

import asyncio
from dataclasses import dataclass
import json
import logging
import random
import time
from typing import TypeVar
import uuid

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError

from ai.structured_output import build_strict_json_schema
from core.config import settings

logger = logging.getLogger("talentorbit.llm")

TModel = TypeVar("TModel", bound=BaseModel)

MAX_TOTAL_ATTEMPTS = 3


class LLMError(Exception):
    """Safe, normalized LLM exception carrying HTTP status, error code, and request ID."""

    def __init__(
        self,
        message: str,
        status_code: int = 502,
        *,
        error_code: str = "AI_PROVIDER_ERROR",
        retryable: bool = False,
        request_id: str | None = None,
        retry_after: int | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.retryable = retryable
        self.request_id = request_id
        self.retry_after = retry_after

    def to_payload(self) -> dict:
        payload: dict = {
            "detail": self.message,
            "error_code": self.error_code,
            "retryable": self.retryable,
        }
        if self.request_id:
            payload["request_id"] = self.request_id
        if self.retry_after is not None:
            payload["retry_after"] = self.retry_after
        return payload


class LLMConfigurationError(LLMError):
    def __init__(
        self,
        message: str = "AI analysis is currently unavailable. Please contact the application administrator.",
        *,
        request_id: str | None = None,
    ):
        super().__init__(
            message,
            status_code=503,
            error_code="AI_NOT_CONFIGURED",
            retryable=False,
            request_id=request_id,
        )


@dataclass
class LLMResult:
    """Safe result envelope returned by the centralized LLM engine."""

    parsed: BaseModel | str
    model_used: str
    latency_ms: int
    request_id: str = ""
    attempts: int = 1
    finish_reason: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    used_fallback: bool = False


def _parse_retry_after(exc: APIStatusError) -> int | None:
    try:
        raw = exc.response.headers.get("retry-after")
        if raw is None:
            return None
        val = int(float(raw))
        return max(1, min(val, 60))
    except (AttributeError, ValueError, TypeError):
        return None


def _safe_log(event: str, **fields) -> None:
    logger.info(json.dumps({"event": event, **fields}, default=str))


class LLMEngine:
    """Reusable async LLM client targeting Groq's OpenAI-compatible API."""

    def __init__(self) -> None:
        self._client: AsyncOpenAI | None = None
        self._client_key: str = ""

    def validate_configuration(self, request_id: str | None = None) -> None:
        if not settings.has_groq_api_key:
            _safe_log(
                "llm_config_missing",
                request_id=request_id,
                provider=settings.LLM_PROVIDER,
                model=settings.GROQ_MODEL,
                configured=False,
            )
            raise LLMConfigurationError(request_id=request_id)

    def _get_client(self, request_id: str | None = None) -> AsyncOpenAI:
        self.validate_configuration(request_id=request_id)
        api_key = settings.GROQ_API_KEY.get_secret_value().strip()
        if self._client is None or self._client_key != api_key:
            self._client = AsyncOpenAI(
                api_key=api_key,
                base_url=settings.GROQ_BASE_URL,
                timeout=float(settings.LLM_TIMEOUT_SECONDS),
                max_retries=0,  # retries managed explicitly with a 3-attempt ceiling
            )
            self._client_key = api_key
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None
            self._client_key = ""

    async def _invoke_once(
        self,
        *,
        model: str,
        messages: list[dict],
        response_format: dict | None,
        request_id: str,
        attempt: int,
    ):
        client = self._get_client(request_id=request_id)
        kwargs: dict = {
            "model": model,
            "messages": messages,
            "temperature": settings.LLM_TEMPERATURE,
            "max_tokens": settings.LLM_MAX_OUTPUT_TOKENS,
        }
        if response_format is not None:
            kwargs["response_format"] = response_format

        try:
            return await client.chat.completions.create(**kwargs)

        except AuthenticationError as exc:
            _safe_log(
                "llm_auth_failed",
                request_id=request_id,
                provider=settings.LLM_PROVIDER,
                model=model,
                attempt=attempt,
                status_code=401,
            )
            # Never return HTTP 401 for provider key failure (would log out TalentOrbit user)
            raise LLMError(
                "AI analysis is currently unavailable. Please contact the application administrator.",
                status_code=503,
                error_code="AI_PROVIDER_AUTH_FAILED",
                retryable=False,
                request_id=request_id,
            ) from exc

        except PermissionDeniedError as exc:
            _safe_log(
                "llm_permission_denied",
                request_id=request_id,
                provider=settings.LLM_PROVIDER,
                model=model,
                attempt=attempt,
                status_code=403,
            )
            raise LLMError(
                "AI analysis is currently unavailable due to provider permissions.",
                status_code=503,
                error_code="AI_PROVIDER_PERMISSION_DENIED",
                retryable=False,
                request_id=request_id,
            ) from exc

        except RateLimitError as exc:
            retry_after = _parse_retry_after(exc)
            _safe_log(
                "llm_rate_limited",
                request_id=request_id,
                provider=settings.LLM_PROVIDER,
                model=model,
                attempt=attempt,
                retry_after=retry_after,
            )
            raise LLMError(
                "The AI service has reached its current request limit. Please wait before trying again.",
                status_code=429,
                error_code="AI_RATE_LIMITED",
                retryable=True,
                request_id=request_id,
                retry_after=retry_after,
            ) from exc

        except APITimeoutError as exc:
            _safe_log(
                "llm_timeout",
                request_id=request_id,
                provider=settings.LLM_PROVIDER,
                model=model,
                attempt=attempt,
            )
            raise LLMError(
                "Analysis took longer than expected. You can retry without uploading your resume again.",
                status_code=504,
                error_code="AI_PROVIDER_TIMEOUT",
                retryable=True,
                request_id=request_id,
            ) from exc

        except APIConnectionError as exc:
            _safe_log(
                "llm_connection_error",
                request_id=request_id,
                provider=settings.LLM_PROVIDER,
                model=model,
                attempt=attempt,
            )
            raise LLMError(
                "The AI service is temporarily unavailable. Your resume is saved. Please try again shortly.",
                status_code=503,
                error_code="AI_CONNECTION_ERROR",
                retryable=True,
                request_id=request_id,
            ) from exc

        except APIStatusError as exc:
            sc = exc.status_code
            _safe_log(
                "llm_status_error",
                request_id=request_id,
                provider=settings.LLM_PROVIDER,
                model=model,
                attempt=attempt,
                provider_status_code=sc,
            )
            if sc == 404:
                raise LLMError(
                    "The configured AI model is currently unavailable.",
                    status_code=503,
                    error_code="AI_MODEL_UNAVAILABLE",
                    retryable=False,
                    request_id=request_id,
                ) from exc
            if sc >= 500:
                raise LLMError(
                    "The AI service is temporarily unavailable. Your resume is saved. Please try again shortly.",
                    status_code=503,
                    error_code="AI_PROVIDER_5XX",
                    retryable=True,
                    request_id=request_id,
                ) from exc
            raise LLMError(
                "The analysis could not be completed reliably. Your resume is saved, and you can retry.",
                status_code=502,
                error_code=f"AI_PROVIDER_{sc}",
                retryable=False,
                request_id=request_id,
            ) from exc

    async def generate_text(self, *, system_prompt: str, user_prompt: str) -> LLMResult:
        request_id = uuid.uuid4().hex[:16]
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        max_attempts = min(MAX_TOTAL_ATTEMPTS, max(1, settings.LLM_MAX_RETRIES + 1))
        last_err: LLMError | None = None

        for attempt in range(1, max_attempts + 1):
            start = time.perf_counter()
            try:
                response = await self._invoke_once(
                    model=settings.GROQ_MODEL,
                    messages=messages,
                    response_format=None,
                    request_id=request_id,
                    attempt=attempt,
                )
            except LLMError as exc:
                last_err = exc
                if not exc.retryable or attempt >= max_attempts:
                    raise
                await asyncio.sleep(min(4.0, (1.5 ** (attempt - 1)) + random.uniform(0.1, 0.4)))
                continue

            latency_ms = int((time.perf_counter() - start) * 1000)
            choice = response.choices[0] if response.choices else None
            content = (choice.message.content if choice and choice.message else "") or ""
            if not content.strip():
                raise LLMError(
                    "The AI service returned an empty response. Please try again.",
                    status_code=502,
                    error_code="AI_EMPTY_RESPONSE",
                    retryable=True,
                    request_id=request_id,
                )
            usage = response.usage
            return LLMResult(
                parsed=content.strip(),
                model_used=response.model or settings.GROQ_MODEL,
                latency_ms=latency_ms,
                request_id=request_id,
                attempts=attempt,
                finish_reason=choice.finish_reason if choice else None,
                prompt_tokens=usage.prompt_tokens if usage else None,
                completion_tokens=usage.completion_tokens if usage else None,
                total_tokens=usage.total_tokens if usage else None,
            )

        raise last_err or LLMError("AI service failed.", status_code=503, request_id=request_id)

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[TModel],
        schema_name: str,
    ) -> LLMResult:
        """Generate and Pydantic-validate strict JSON with a hard cap of 3 total attempts."""
        request_id = uuid.uuid4().hex[:16]
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        response_format = build_strict_json_schema(response_model, schema_name)
        fallback_enabled = (
            settings.LLM_FALLBACK_ENABLED and settings.GROQ_FALLBACK_MODEL != settings.GROQ_MODEL
        )
        max_attempts = min(MAX_TOTAL_ATTEMPTS, max(1, settings.LLM_MAX_RETRIES + 1))

        attempts = 0
        regenerations_used = 0
        use_fallback = False
        last_error: LLMError | None = None

        while attempts < max_attempts:
            attempts += 1
            model = settings.GROQ_FALLBACK_MODEL if use_fallback else settings.GROQ_MODEL
            start = time.perf_counter()

            try:
                response = await self._invoke_once(
                    model=model,
                    messages=messages,
                    response_format=response_format,
                    request_id=request_id,
                    attempt=attempts,
                )
            except LLMError as exc:
                last_error = exc
                if not exc.retryable or attempts >= max_attempts:
                    raise
                if fallback_enabled and not use_fallback:
                    use_fallback = True
                wait_s = exc.retry_after if exc.retry_after and exc.retry_after <= 5 else min(4.0, (1.5 ** (attempts - 1)) + random.uniform(0.1, 0.4))
                await asyncio.sleep(wait_s)
                continue

            latency_ms = int((time.perf_counter() - start) * 1000)
            choice = response.choices[0] if response.choices else None
            finish_reason = choice.finish_reason if choice else None

            if choice is None or choice.message is None:
                last_error = LLMError(
                    "The analysis could not be completed reliably. Your resume is saved, and you can retry.",
                    status_code=502,
                    error_code="AI_MISSING_CHOICES",
                    retryable=True,
                    request_id=request_id,
                )
                if attempts < max_attempts and regenerations_used < 1:
                    regenerations_used += 1
                    continue
                raise last_error

            if getattr(choice.message, "refusal", None):
                raise LLMError(
                    "The AI service declined to process this document.",
                    status_code=502,
                    error_code="AI_MODEL_REFUSAL",
                    retryable=False,
                    request_id=request_id,
                )

            if finish_reason == "length":
                _safe_log(
                    "llm_output_truncated",
                    request_id=request_id,
                    model=response.model or model,
                    attempt=attempts,
                    finish_reason=finish_reason,
                )
                raise LLMError(
                    "The analysis response was cut short. Try uploading a more concise resume.",
                    status_code=502,
                    error_code="AI_OUTPUT_INCOMPLETE",
                    retryable=False,
                    request_id=request_id,
                )

            raw_content = (choice.message.content or "").strip()
            if not raw_content:
                last_error = LLMError(
                    "The AI service returned an empty response. Please retry.",
                    status_code=502,
                    error_code="AI_EMPTY_RESPONSE",
                    retryable=True,
                    request_id=request_id,
                )
                if attempts < max_attempts and regenerations_used < 1:
                    regenerations_used += 1
                    continue
                raise last_error

            try:
                parsed_json = json.loads(raw_content)
                validated = response_model.model_validate(parsed_json)
            except (json.JSONDecodeError, ValidationError) as exc:
                err_count = len(exc.errors()) if isinstance(exc, ValidationError) else 1
                err_code = "AI_INVALID_JSON" if isinstance(exc, json.JSONDecodeError) else "AI_SCHEMA_VALIDATION_FAILED"
                _safe_log(
                    "llm_validation_failed",
                    request_id=request_id,
                    model=response.model or model,
                    attempt=attempts,
                    error_code=err_code,
                    validation_error_count=err_count,
                    finish_reason=finish_reason,
                )
                last_error = LLMError(
                    "The analysis could not be completed reliably. Your resume is saved, and you can retry.",
                    status_code=502,
                    error_code=err_code,
                    retryable=True,
                    request_id=request_id,
                )
                if attempts < max_attempts and regenerations_used < 1:
                    regenerations_used += 1
                    continue
                raise last_error

            usage = response.usage
            _safe_log(
                "llm_structured_success",
                request_id=request_id,
                model=response.model or model,
                attempt=attempts,
                duration_ms=latency_ms,
                finish_reason=finish_reason,
                prompt_tokens=usage.prompt_tokens if usage else None,
                completion_tokens=usage.completion_tokens if usage else None,
                total_tokens=usage.total_tokens if usage else None,
                used_fallback=use_fallback,
            )
            return LLMResult(
                parsed=validated,
                model_used=response.model or model,
                latency_ms=latency_ms,
                request_id=request_id,
                attempts=attempts,
                finish_reason=finish_reason,
                prompt_tokens=usage.prompt_tokens if usage else None,
                completion_tokens=usage.completion_tokens if usage else None,
                total_tokens=usage.total_tokens if usage else None,
                used_fallback=use_fallback,
            )

        raise last_error or LLMError("AI analysis failed.", status_code=502, request_id=request_id)


llm_engine = LLMEngine()
