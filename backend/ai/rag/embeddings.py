"""Thread-safe, lazy-loaded BGE embedding service (BAAI/bge-small-en-v1.5)."""

import asyncio
import hashlib
import logging
import math
import threading
import time
from typing import Sequence

from core.config import settings

logger = logging.getLogger("talentorbit.rag.embeddings")

QUERY_PREPROCESSING_VERSION = "bge_q_v1"
DOC_PREPROCESSING_VERSION = "bge_d_v1"
CHUNKING_VERSION = "tok_v2"


class EmbeddingError(RuntimeError):
    """Raised when embedding generation or validation fails."""


class EmbeddingService:
    """Generates normalized 384-dim dense embeddings using BAAI/bge-small-en-v1.5.

    - Lazily loads a single model instance behind a thread lock.
    - Prepends the BGE retrieval query instruction ONLY to search queries, never documents.
    - Validates dimension, non-empty inputs, and finite float values.
    """

    def __init__(
        self,
        model_name: str | None = None,
        dimension: int | None = None,
        device: str | None = None,
        batch_size: int | None = None,
        query_instruction: str | None = None,
    ) -> None:
        self._model_name = model_name
        self._dimension = dimension
        self._device = device
        self._batch_size = batch_size
        self._query_instruction = query_instruction
        self._model = None
        self._model_revision: str = "default"
        self._lock = threading.Lock()
        self._load_time_ms: int | None = None

    @property
    def model_name(self) -> str:
        return self._model_name or settings.EMBEDDING_MODEL

    @property
    def dimension(self) -> int:
        return self._dimension or settings.EMBEDDING_DIMENSION

    @property
    def device(self) -> str:
        return self._device or settings.EMBEDDING_DEVICE

    @property
    def batch_size(self) -> int:
        return self._batch_size or settings.EMBEDDING_BATCH_SIZE

    @property
    def query_instruction(self) -> str:
        if self._query_instruction is not None:
            return self._query_instruction
        return settings.EMBEDDING_QUERY_INSTRUCTION

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    @property
    def load_time_ms(self) -> int | None:
        return self._load_time_ms

    @property
    def tokenizer(self):
        model = self._load_model()
        return getattr(model, "tokenizer", None)

    def get_fingerprint(self) -> dict[str, object]:
        """Return structured embedding fingerprint for safe index compatibility checks."""
        payload = {
            "model_name": self.model_name,
            "model_revision": self._model_revision,
            "dimension": self.dimension,
            "normalized": settings.NORMALIZE_EMBEDDINGS,
            "query_preprocessing_version": QUERY_PREPROCESSING_VERSION,
            "doc_preprocessing_version": DOC_PREPROCESSING_VERSION,
            "chunking_version": CHUNKING_VERSION,
        }
        canonical = "|".join(f"{k}={v}" for k, v in sorted(payload.items()))
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
        payload["fingerprint_id"] = f"bge_{digest}"
        return payload

    def get_fingerprint_id(self) -> str:
        return str(self.get_fingerprint()["fingerprint_id"])

    def _load_model(self):
        if self._model is not None:
            return self._model
        with self._lock:
            if self._model is not None:
                return self._model
            from sentence_transformers import SentenceTransformer

            start = time.perf_counter()
            logger.info("Loading embedding model '%s' on device '%s'", self.model_name, self.device)
            model = SentenceTransformer(self.model_name, device=self.device)
            self._load_time_ms = int((time.perf_counter() - start) * 1000)

            dim_fn = getattr(model, "get_embedding_dimension", None) or getattr(
                model, "get_sentence_embedding_dimension", None
            )
            actual_dim = dim_fn() if callable(dim_fn) else None
            if actual_dim is not None and int(actual_dim) != self.dimension:
                raise EmbeddingError(
                    f"Embedding dimension mismatch: expected {self.dimension}, got {actual_dim}."
                )

            cfg = getattr(model, "model_card_data", None)
            if cfg is not None and getattr(cfg, "model_id", None):
                self._model_revision = str(getattr(cfg, "base_model_revision", None) or "main")
            self._model = model
            logger.info(
                "Loaded embedding model '%s' (dim=%d) in %d ms",
                self.model_name,
                self.dimension,
                self._load_time_ms,
            )
            return self._model

    def is_model_cached_locally(self) -> bool:
        """Check whether model weights appear cached locally without triggering a download."""
        try:
            from huggingface_hub import try_to_load_from_cache

            res = try_to_load_from_cache(self.model_name, "config.json")
            return isinstance(res, str)
        except Exception:
            return False

    def _validate_vectors(self, vectors: list[list[float]]) -> list[list[float]]:
        for vec in vectors:
            if len(vec) != self.dimension:
                raise EmbeddingError(
                    f"Vector dimension mismatch: expected {self.dimension}, got {len(vec)}."
                )
            if not all(math.isfinite(float(x)) for x in vec):
                raise EmbeddingError("Embedding vector contains non-finite values (NaN/Inf).")
        return vectors

    def encode_documents_sync(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        cleaned = [str(t or "").strip() for t in texts]
        if any(not t for t in cleaned):
            raise EmbeddingError("Cannot embed empty document text.")

        model = self._load_model()
        raw = model.encode(
            cleaned,
            batch_size=self.batch_size,
            normalize_embeddings=settings.NORMALIZE_EMBEDDINGS,
            show_progress_bar=False,
        )
        return self._validate_vectors([v.tolist() for v in raw])

    def encode_query_sync(self, query: str) -> list[float]:
        cleaned = str(query or "").strip()
        if not cleaned:
            raise EmbeddingError("Cannot embed an empty query.")
        prefixed = f"{self.query_instruction}{cleaned}" if self.query_instruction else cleaned
        model = self._load_model()
        raw = model.encode(
            [prefixed],
            normalize_embeddings=settings.NORMALIZE_EMBEDDINGS,
            show_progress_bar=False,
        )
        return self._validate_vectors([v.tolist() for v in raw])[0]

    async def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        """Encode document passages asynchronously off the event loop (no query instruction)."""
        return await asyncio.to_thread(self.encode_documents_sync, texts)

    async def embed_query(self, query: str) -> list[float]:
        """Encode a search query asynchronously with the BGE retrieval instruction."""
        return await asyncio.to_thread(self.encode_query_sync, query)


embedding_service = EmbeddingService()
