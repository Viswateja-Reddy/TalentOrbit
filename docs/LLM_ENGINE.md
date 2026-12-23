# TalentOrbit — Centralized LLM Engine (`backend/ai/llm_engine.py`)

TalentOrbit uses a single reusable asynchronous LLM engine powered by the official **OpenAI Python SDK (`AsyncOpenAI`)** targeting **Groq's OpenAI-compatible API** (`https://api.groq.com/openai/v1`).

## Configuration (`backend/.env`)
- `LLM_PROVIDER=groq`
- `GROQ_API_KEY` (stored as Pydantic `SecretStr`, never logged or exposed)
- `GROQ_BASE_URL=https://api.groq.com/openai/v1`
- `GROQ_MODEL=openai/gpt-oss-120b`
- `GROQ_FALLBACK_MODEL=openai/gpt-oss-20b`
- `LLM_FALLBACK_ENABLED=false` (opt-in only)
- `LLM_TIMEOUT_SECONDS=45`
- `LLM_MAX_RETRIES=2` (explicit bounded exponential backoff with jitter; SDK retries set to `0`)
- `LLM_MAX_OUTPUT_TOKENS=6000`
- `LLM_TEMPERATURE=0.1`

## Interfaces (Reusable in Phases 6–13)
- `validate_configuration()`: raises HTTP `503`-mapped `LLMConfigurationError` when `GROQ_API_KEY` is missing.
- `generate_text(system_prompt, user_prompt)`: plain-text completion with usage & latency metadata.
- `generate_structured(system_prompt, user_prompt, response_model, schema_name)`: Groq strict JSON Schema (`additionalProperties: false`, all keys required) + Pydantic v2 validation.
- `close()`: called cleanly during FastAPI `lifespan` shutdown.

## Error Mapping & Safety
- Missing key / bad credentials / provider 5xx / network error → HTTP `503`
- Rate limit (`429`) → HTTP `429`
- Timeout → HTTP `504`
- Malformed JSON / empty / truncated (`finish_reason == "length"`) → HTTP `502`
- Raw prompts, resume contents, API keys, and responses are **never** logged.
