"""Qdrant vector store wrapper supporting embedded local storage and Qdrant Cloud."""

import logging
from pathlib import Path
from typing import Optional

from core.config import settings
from schemas.knowledge import KnowledgeChunk, RetrievalFilters, RetrievedChunk

logger = logging.getLogger("talentorbit.rag.qdrant")


class QdrantStoreError(Exception):
    """Safe error raised when Qdrant operations fail."""


class QdrantLockError(QdrantStoreError):
    """Raised when embedded local Qdrant storage is already locked by another process."""


class QdrantVectorStore:
    """Thin abstraction over qdrant-client for embedded local storage or Qdrant Cloud."""

    def __init__(
        self,
        *,
        mode: Optional[str] = None,
        local_path: Optional[Path] = None,
        url: Optional[str] = None,
        api_key: Optional[str] = None,
        collection_name: Optional[str] = None,
        dimension: Optional[int] = None,
    ) -> None:
        self._mode_override = mode
        self._local_path_override = local_path
        self._url_override = url
        self._api_key_override = api_key
        self._collection_override = collection_name
        self._dimension_override = dimension
        self._client = None

    @property
    def mode(self) -> str:
        return (self._mode_override or settings.QDRANT_MODE).lower()

    @property
    def collection_name(self) -> str:
        return self._collection_override or settings.QDRANT_COLLECTION

    @property
    def dimension(self) -> int:
        return self._dimension_override or settings.EMBEDDING_DIMENSION

    @property
    def local_path(self) -> Path:
        return self._local_path_override or settings.qdrant_storage_path

    def _get_client(self):
        if self._client is not None:
            return self._client

        from qdrant_client import QdrantClient

        try:
            if self.mode == "cloud":
                target_url = (self._url_override or settings.QDRANT_URL).strip()
                target_key = (
                    self._api_key_override
                    if self._api_key_override is not None
                    else settings.QDRANT_API_KEY.get_secret_value().strip()
                )
                if not target_url or not target_key:
                    raise QdrantStoreError(
                        "QDRANT_MODE is 'cloud' but QDRANT_URL or QDRANT_API_KEY is missing."
                    )
                logger.info("Connecting to Qdrant Cloud collection '%s'", self.collection_name)
                self._client = QdrantClient(url=target_url, api_key=target_key)
            else:
                path = self.local_path
                path.mkdir(parents=True, exist_ok=True)
                logger.info("Opening embedded Qdrant storage at %s", path)
                self._client = QdrantClient(path=str(path))
        except RuntimeError as exc:
            msg = str(exc)
            if "already accessed by another instance" in msg or "lock" in msg.lower():
                raise QdrantLockError(
                    "Local Qdrant storage is currently owned by another process. "
                    "Stop the running backend server before executing CLI indexing."
                ) from exc
            raise QdrantStoreError(f"Failed to open Qdrant store: {type(exc).__name__}") from exc

        return self._client

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:
                pass
            self._client = None

    def collection_exists(self) -> bool:
        return bool(self._get_client().collection_exists(self.collection_name))

    def ensure_collection(self, *, reset: bool = False) -> None:
        from qdrant_client.models import Distance, VectorParams

        client = self._get_client()
        exists = client.collection_exists(self.collection_name)
        if exists and reset:
            client.delete_collection(self.collection_name)
            exists = False
        if not exists:
            client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.dimension,
                    distance=Distance.COSINE,
                ),
            )
            logger.info(
                "Created Qdrant collection '%s' (dim=%d, distance=COSINE)",
                self.collection_name,
                self.dimension,
            )
        else:
            info = client.get_collection(self.collection_name)
            vec_cfg = info.config.params.vectors
            actual_size = getattr(vec_cfg, "size", None)
            if actual_size is not None and int(actual_size) != self.dimension:
                raise QdrantStoreError(
                    f"Collection '{self.collection_name}' dimension mismatch: "
                    f"expected {self.dimension}, found {actual_size}."
                )

    def count_points(self) -> int:
        client = self._get_client()
        if not client.collection_exists(self.collection_name):
            return 0
        info = client.get_collection(self.collection_name)
        return int(info.points_count or 0)

    def health_check(self) -> tuple[bool, int, Optional[str]]:
        try:
            count = self.count_points()
            return True, count, None
        except Exception as exc:
            logger.warning("Qdrant health check failed: %s", type(exc).__name__)
            return (
                False,
                0,
                str(exc) if isinstance(exc, QdrantStoreError) else "Vector store unavailable.",
            )

    def upsert_chunks(
        self,
        chunks: list[KnowledgeChunk],
        vectors: list[list[float]],
    ) -> int:
        if len(chunks) != len(vectors):
            raise QdrantStoreError("Chunk count and embedding vector count must match.")
        if not chunks:
            return 0

        from qdrant_client.models import PointStruct

        self.ensure_collection()
        client = self._get_client()

        points = [
            PointStruct(
                id=chunk.chunk_id,
                vector=vector,
                payload={
                    "parent_doc_id": chunk.parent_doc_id,
                    "source_id": chunk.source_id,
                    "text": chunk.text,
                    "source_type": chunk.source_type,
                    "title": chunk.title,
                    "section": chunk.section,
                    "company": chunk.company,
                    "company_ids": chunk.company_ids,
                    "role": chunk.role,
                    "role_ids": chunk.role_ids,
                    "category": chunk.category,
                    "skills": chunk.skills,
                    "skill_ids": chunk.skill_ids,
                    "difficulty": chunk.difficulty,
                    "resource_type": chunk.resource_type,
                    "access_type": chunk.access_type,
                    "provider": chunk.provider,
                    "verification_status": chunk.verification_status,
                    "source_url": chunk.source_url,
                    "last_verified_at": chunk.last_verified_at,
                    "dataset_version": chunk.dataset_version,
                    "embedding_fingerprint": chunk.embedding_fingerprint,
                    "chunk_index": chunk.chunk_index,
                    "content_hash": chunk.content_hash,
                    "token_count": chunk.token_count,
                },
            )
            for chunk, vector in zip(chunks, vectors)
        ]

        batch_size = 64
        for start in range(0, len(points), batch_size):
            client.upsert(
                collection_name=self.collection_name,
                points=points[start : start + batch_size],
            )
        return len(points)

    def delete_by_source(self, source_type: str, source_id: str) -> None:
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        client = self._get_client()
        if not client.collection_exists(self.collection_name):
            return
        client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[
                    FieldCondition(key="source_type", match=MatchValue(value=source_type)),
                    FieldCondition(key="source_id", match=MatchValue(value=source_id)),
                ]
            ),
        )

    def delete_by_parent_doc(self, parent_doc_id: str) -> None:
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        client = self._get_client()
        if not client.collection_exists(self.collection_name):
            return
        client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[
                    FieldCondition(key="parent_doc_id", match=MatchValue(value=parent_doc_id)),
                ]
            ),
        )

    def get_existing_fingerprints(self) -> set[str]:
        client = self._get_client()
        if not client.collection_exists(self.collection_name):
            return set()
        fps: set[str] = set()
        offset = None
        while True:
            records, offset = client.scroll(
                collection_name=self.collection_name,
                limit=256,
                offset=offset,
                with_payload=["embedding_fingerprint"],
                with_vectors=False,
            )
            for rec in records:
                fp = (rec.payload or {}).get("embedding_fingerprint")
                if fp:
                    fps.add(str(fp))
            if offset is None:
                break
        return fps

    def _payload_to_chunk(self, point_id: str, payload: dict, score: float = 0.0, method: str = "semantic") -> RetrievedChunk:
        return RetrievedChunk(
            chunk_id=str(point_id),
            parent_doc_id=str(payload.get("parent_doc_id", "")),
            source_id=str(payload.get("source_id", "")),
            score=round(float(score), 4),
            retrieval_method=method,
            text=str(payload.get("text", "")),
            source_type=str(payload.get("source_type", "unknown")),
            title=str(payload.get("title", "Untitled Source")),
            section=str(payload.get("section", "overview")),
            company=payload.get("company"),
            role=payload.get("role"),
            category=payload.get("category"),
            skills=list(payload.get("skills") or []),
            difficulty=payload.get("difficulty"),
            resource_type=payload.get("resource_type"),
            access_type=payload.get("access_type"),
            provider=payload.get("provider"),
            verification_status=str(payload.get("verification_status", "talentorbit_authored")),
            source_url=payload.get("source_url"),
            last_verified_at=payload.get("last_verified_at"),
        )

    def _build_filter(self, filters: Optional[RetrievalFilters]):
        if not filters:
            return None

        from qdrant_client.models import FieldCondition, Filter, MatchValue

        conditions = []
        if filters.source_type:
            want = filters.source_type
            if want == "company_eligibility":
                want = "company"
            elif want == "career_role":
                want = "role"
            conditions.append(
                FieldCondition(key="source_type", match=MatchValue(value=want))
            )
        if filters.company:
            conditions.append(
                FieldCondition(key="company", match=MatchValue(value=filters.company))
            )
        if filters.role:
            conditions.append(
                FieldCondition(key="role", match=MatchValue(value=filters.role))
            )
        if filters.category:
            conditions.append(
                FieldCondition(key="category", match=MatchValue(value=filters.category))
            )
        if filters.difficulty:
            conditions.append(
                FieldCondition(key="difficulty", match=MatchValue(value=filters.difficulty))
            )
        if filters.resource_type:
            conditions.append(
                FieldCondition(key="resource_type", match=MatchValue(value=filters.resource_type))
            )
        if filters.access_type:
            conditions.append(
                FieldCondition(key="access_type", match=MatchValue(value=filters.access_type))
            )
        if filters.verification_status:
            conditions.append(
                FieldCondition(
                    key="verification_status",
                    match=MatchValue(value=filters.verification_status),
                )
            )
        if filters.skill:
            conditions.append(
                FieldCondition(key="skills", match=MatchValue(value=filters.skill))
            )
        return Filter(must=conditions) if conditions else None

    def list_chunks(self, *, filters: Optional[RetrievalFilters] = None) -> list[RetrievedChunk]:
        """Scroll all matching chunks from Qdrant (for lightweight BM25 lexical ranking)."""
        client = self._get_client()
        if not client.collection_exists(self.collection_name):
            return []
        query_filter = self._build_filter(filters)
        items: list[RetrievedChunk] = []
        offset = None
        while True:
            records, offset = client.scroll(
                collection_name=self.collection_name,
                scroll_filter=query_filter,
                limit=256,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            for rec in records:
                items.append(self._payload_to_chunk(str(rec.id), rec.payload or {}, score=0.0, method="lexical"))
            if offset is None:
                break
        return items

    def search(
        self,
        query_vector: list[float],
        *,
        top_k: int = 5,
        min_score: float = 0.0,
        filters: Optional[RetrievalFilters] = None,
    ) -> list[RetrievedChunk]:
        client = self._get_client()
        if not client.collection_exists(self.collection_name):
            return []

        query_filter = self._build_filter(filters)
        response = client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=query_filter,
            limit=top_k,
            score_threshold=min_score if min_score > 0.0 else None,
            with_payload=True,
        )

        return [
            self._payload_to_chunk(str(p.id), p.payload or {}, score=float(p.score), method="semantic")
            for p in response.points
        ]


vector_store = QdrantVectorStore()
