"""Relational models for learning resources, interview questions, and RAG index tracking."""

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class LearningResource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Curated external learning resource catalog."""

    __tablename__ = "learning_resources"

    resource_key: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(700), nullable=False, unique=True)
    skill_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    role_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    difficulty: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    access_type: Mapped[str] = mapped_column(String(40), nullable=False, default="free", index=True)
    language: Mapped[str] = mapped_column(String(20), nullable=False, default="en")
    verification_status: Mapped[str] = mapped_column(
        String(60), nullable=False, default="url_not_checked", index=True
    )
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    dataset_version: Mapped[str] = mapped_column(String(40), nullable=False, default="2.0")
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)


class InterviewQuestion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Original educational interview question bank.

    Private answer-key fields (`reference_answer`, `expected_key_points`) are stored
    separately from `question` and must NEVER be indexed into public vector payloads
    or serialized in public question-list endpoints.
    """

    __tablename__ = "interview_questions"

    question_key: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    category: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    question_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    skill_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    role_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    # Private answer key — excluded from vector indexing and public API payloads
    reference_answer: Mapped[str] = mapped_column(Text, nullable=False)
    expected_key_points: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    follow_ups: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    source_classification: Mapped[str] = mapped_column(
        String(80), nullable=False, default="talentorbit_original"
    )
    dataset_version: Mapped[str] = mapped_column(String(40), nullable=False, default="2.0")
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)


class KnowledgeDocument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Recoverable parent document registry for incremental RAG indexing."""

    __tablename__ = "knowledge_documents"

    doc_key: Mapped[str] = mapped_column(String(200), nullable=False, unique=True, index=True)
    doc_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    embedding_fingerprint: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    dataset_version: Mapped[str] = mapped_column(String(40), nullable=False, default="2.0")
    verification_status: Mapped[str] = mapped_column(
        String(60), nullable=False, default="talentorbit_authored"
    )
    source_url: Mapped[Optional[str]] = mapped_column(String(700), nullable=True)
    metadata_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)


class KnowledgeIndexRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Audit log of knowledge indexing runs and active embedding fingerprints."""

    __tablename__ = "knowledge_index_runs"

    collection_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    embedding_model: Mapped[str] = mapped_column(String(160), nullable=False)
    embedding_fingerprint: Mapped[str] = mapped_column(String(120), nullable=False)
    mode: Mapped[str] = mapped_column(String(40), nullable=False, default="incremental")
    documents_scanned: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    documents_new: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    documents_updated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    documents_unchanged: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    documents_removed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    chunks_generated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    embeddings_generated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    embeddings_reused: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="completed")
