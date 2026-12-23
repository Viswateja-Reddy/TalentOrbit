"""Tokenizer-aware, deterministic chunker for all 7 TalentOrbit knowledge document types.

Preserves technical identifiers (C, C++, C#, .NET, Node.js, React.js, REST APIs,
JWT, SQL, IoT, RAG, I2C), keeps short structured documents and interview questions intact,
and NEVER embeds or indexes private interview question answer keys.
"""

import hashlib
import re
import uuid
from typing import Callable, Optional

from schemas.knowledge import (
    CareerFAQDatasetItem,
    CareerRoleDatasetItem,
    CompanyDatasetItem,
    InterviewQuestionDatasetItem,
    KnowledgeChunk,
    LearningResourceDatasetItem,
    SkillGuideDatasetItem,
)
from utils.skill_normalizer import canonicalize_skill

_CHUNK_NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")
_TOKEN_APPROX_RE = re.compile(r"\S+")


def _clean_text(text: str) -> str:
    return " ".join(str(text or "").replace("\r\n", "\n").split())


def _content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]


def _default_token_count(text: str) -> int:
    # Conservative word-to-subword estimate (~1.3 tokens/word) when HF tokenizer isn't loaded
    words = len(_TOKEN_APPROX_RE.findall(text))
    return max(1, int(round(words * 1.3)))


def make_chunk_id(
    source_type: str,
    source_id: str,
    chunk_index: int,
    text_hash: str,
) -> str:
    key = f"{source_type}:{source_id}:{chunk_index}:{text_hash}"
    return str(uuid.uuid5(_CHUNK_NAMESPACE, key))


def make_doc_key(source_type: str, source_id: str) -> str:
    return f"{source_type}:{source_id}"


def split_text_token_aware(
    text: str,
    *,
    max_tokens: int = 280,
    overlap_tokens: int = 40,
    tokenizer=None,
) -> list[tuple[str, int]]:
    """Split text into chunks respecting token budget and overlap, keeping short text intact."""
    cleaned = _clean_text(text)
    if not cleaned:
        return []

    count_fn: Callable[[str], int]
    if tokenizer is not None:
        count_fn = lambda s: len(tokenizer.encode(s, add_special_tokens=False))
    else:
        count_fn = _default_token_count

    total_tokens = count_fn(cleaned)
    if total_tokens <= max_tokens:
        return [(cleaned, total_tokens)]

    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    if len(sentences) == 1:
        # Fallback to word-level slicing for long run-on text
        words = cleaned.split(" ")
        safe_overlap = max(0, min(overlap_tokens, max_tokens // 3))
        chunks: list[tuple[str, int]] = []
        start = 0
        step_words = max(20, int(max_tokens / 1.3))
        ov_words = int(safe_overlap / 1.3)
        while start < len(words):
            end = min(len(words), start + step_words)
            piece = " ".join(words[start:end]).strip()
            if piece:
                chunks.append((piece, count_fn(piece)))
            if end >= len(words):
                break
            start = max(start + 1, end - ov_words)
        return chunks

    chunks = []
    current: list[str] = []
    current_tokens = 0

    for sent in sentences:
        sent_tokens = count_fn(sent)
        if current and (current_tokens + sent_tokens) > max_tokens:
            piece = " ".join(current).strip()
            chunks.append((piece, count_fn(piece)))
            # Keep trailing sentences up to overlap_tokens
            overlap: list[str] = []
            ov_tok = 0
            for prev in reversed(current):
                pt = count_fn(prev)
                if overlap and (ov_tok + pt) > overlap_tokens:
                    break
                overlap.insert(0, prev)
                ov_tok += pt
            current = overlap
            current_tokens = ov_tok
        current.append(sent)
        current_tokens += sent_tokens

    if current:
        piece = " ".join(current).strip()
        chunks.append((piece, count_fn(piece)))

    return chunks


# Backwards-compatible helper used by earlier tests
def split_text_with_overlap(
    text: str,
    *,
    chunk_size: int = 500,
    chunk_overlap: int = 80,
) -> list[str]:
    max_tok = max(16, int(chunk_size / 4))
    ov_tok = max(0, int(chunk_overlap / 4))
    return [c for c, _ in split_text_token_aware(text, max_tokens=max_tok, overlap_tokens=ov_tok)]


def _emit_chunks(
    *,
    text: str,
    source_type: str,
    source_id: str,
    title: str,
    section: str,
    company: Optional[str] = None,
    company_ids: Optional[list[str]] = None,
    role: Optional[str] = None,
    role_ids: Optional[list[str]] = None,
    category: Optional[str] = None,
    skills: Optional[list[str]] = None,
    skill_ids: Optional[list[str]] = None,
    difficulty: Optional[str] = None,
    resource_type: Optional[str] = None,
    access_type: Optional[str] = None,
    provider: Optional[str] = None,
    verification_status: str = "talentorbit_authored",
    source_url: Optional[str] = None,
    last_verified_at: Optional[str] = None,
    dataset_version: str = "2.0",
    embedding_fingerprint: str = "",
    max_tokens: int = 280,
    overlap_tokens: int = 40,
    tokenizer=None,
    keep_intact: bool = False,
) -> list[KnowledgeChunk]:
    cleaned = _clean_text(text)
    if not cleaned:
        return []

    if keep_intact:
        cnt = (
            len(tokenizer.encode(cleaned, add_special_tokens=False))
            if tokenizer is not None
            else _default_token_count(cleaned)
        )
        pieces = [(cleaned, cnt)]
    else:
        pieces = split_text_token_aware(
            cleaned,
            max_tokens=max_tokens,
            overlap_tokens=overlap_tokens,
            tokenizer=tokenizer,
        )

    doc_key = make_doc_key(source_type, source_id)
    normalized_skills = sorted(
        {canonicalize_skill(s)[0] for s in (skills or []) if str(s).strip()}
    )
    out: list[KnowledgeChunk] = []
    for idx, (piece, tok_cnt) in enumerate(pieces):
        digest = _content_hash(piece)
        out.append(
            KnowledgeChunk(
                chunk_id=make_chunk_id(source_type, source_id, idx, digest),
                parent_doc_id=doc_key,
                text=piece,
                source_type=source_type,
                source_id=source_id,
                title=title,
                section=section,
                company=company,
                company_ids=list(company_ids or []),
                role=role,
                role_ids=list(role_ids or []),
                category=category,
                skills=normalized_skills,
                skill_ids=list(skill_ids or []),
                difficulty=difficulty,
                resource_type=resource_type,
                access_type=access_type,
                provider=provider,
                verification_status=verification_status,
                source_url=source_url,
                last_verified_at=last_verified_at,
                dataset_version=dataset_version,
                embedding_fingerprint=embedding_fingerprint,
                chunk_index=idx,
                content_hash=digest,
                token_count=tok_cnt,
            )
        )
    return out


def build_knowledge_chunks(
    *,
    companies: list[CompanyDatasetItem],
    roles: list[CareerRoleDatasetItem],
    skill_guides: list[SkillGuideDatasetItem],
    faqs: list[CareerFAQDatasetItem],
    resources: Optional[list[LearningResourceDatasetItem]] = None,
    questions: Optional[list[InterviewQuestionDatasetItem]] = None,
    max_tokens: int = 280,
    overlap_tokens: int = 40,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
    tokenizer=None,
    embedding_fingerprint: str = "",
) -> list[KnowledgeChunk]:
    """Build deterministic, metadata-rich KnowledgeChunks for all supported datasets.

    NOTE: For InterviewQuestionDatasetItem, ONLY public fields (question, category,
    difficulty, question_type, skills, roles) are indexed — `reference_answer` and
    `expected_key_points` are strictly excluded from the public vector collection.
    """
    if chunk_size is not None and max_tokens == 280:
        max_tokens = max(120, int(chunk_size / 2))
    if chunk_overlap is not None and overlap_tokens == 40:
        overlap_tokens = max(20, int(chunk_overlap / 2))

    chunks: list[KnowledgeChunk] = []

    for comp in companies:
        comp_id = comp.company_id or f"comp-{comp.name.lower().replace(' ', '-')}"
        parts = [
            f"Company: {comp.name} ({comp.industry}).",
            comp.description,
        ]
        if comp.aliases:
            parts.append(f"Also known as: {', '.join(comp.aliases)}.")
        if comp.preparation_topics:
            parts.append(
                f"General preparation topics: {', '.join(comp.preparation_topics)}."
            )
        role_titles = [r.role_title for r in comp.roles]
        if role_titles:
            parts.append(f"Associated roles: {', '.join(role_titles)}.")
        parts.append(
            "Eligibility note: Specific CGPA, backlog, location, and graduation-year criteria "
            "vary by recruitment drive and year. Verify on the official careers page."
        )
        chunks.extend(
            _emit_chunks(
                text=" ".join(parts),
                source_type="company",
                source_id=comp_id,
                title=f"{comp.name} — Careers & Preparation",
                section="overview",
                company=comp.name,
                company_ids=[comp_id],
                category=comp.industry,
                skills=comp.preparation_topics,
                verification_status=comp.verification_status,
                source_url=comp.careers_url or comp.website,
                last_verified_at=comp.last_verified_at.isoformat() if comp.last_verified_at else None,
                dataset_version=comp.dataset_version,
                embedding_fingerprint=embedding_fingerprint,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens,
                tokenizer=tokenizer,
                keep_intact=True,
            )
        )

    for role in roles:
        role_id = role.role_id or f"role-{role.title.lower().replace(' ', '-')}"
        mandatory = [canonicalize_skill(s.name)[0] for s in role.skills if s.is_mandatory]
        recommended = [canonicalize_skill(s.name)[0] for s in role.skills if not s.is_mandatory]
        parts = [
            f"Career Role: {role.title} ({role.category}).",
            role.description,
        ]
        if role.responsibilities:
            parts.append(f"Typical responsibilities: {'; '.join(role.responsibilities)}.")
        if mandatory:
            parts.append(f"Required technical skills: {', '.join(mandatory)}.")
        if recommended:
            parts.append(f"Recommended skills: {', '.join(recommended)}.")
        if role.prerequisites:
            parts.append(f"Beginner prerequisites: {', '.join(role.prerequisites)}.")
        if role.project_categories:
            parts.append(f"Suggested projects: {', '.join(role.project_categories)}.")
        chunks.extend(
            _emit_chunks(
                text=" ".join(parts),
                source_type="role",
                source_id=role_id,
                title=f"{role.title} Role Guide",
                section="role_overview",
                role=role.title,
                role_ids=[role_id],
                category=role.category,
                skills=[s.name for s in role.skills],
                verification_status="talentorbit_heuristic",
                dataset_version=role.dataset_version,
                embedding_fingerprint=embedding_fingerprint,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens,
                tokenizer=tokenizer,
            )
        )

    for guide in skill_guides:
        canonical_name, _, canonical_cat = canonicalize_skill(
            guide.skill, fallback_category=guide.category
        )
        text = f"Skill Guide: {guide.title} ({canonical_name} — {canonical_cat}). {guide.content}"
        chunks.extend(
            _emit_chunks(
                text=text,
                source_type="skill_guide",
                source_id=guide.id,
                title=guide.title,
                section="learning_guide",
                category=canonical_cat,
                skills=[canonical_name],
                verification_status="talentorbit_authored",
                source_url=guide.source_url,
                embedding_fingerprint=embedding_fingerprint,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens,
                tokenizer=tokenizer,
            )
        )

    for faq in faqs:
        text = f"Career FAQ: {faq.title} ({faq.category}). {faq.content}"
        chunks.extend(
            _emit_chunks(
                text=text,
                source_type="career_faq",
                source_id=faq.id,
                title=faq.title,
                section="faq",
                category=faq.category,
                verification_status="talentorbit_authored",
                source_url=faq.source_url,
                embedding_fingerprint=embedding_fingerprint,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens,
                tokenizer=tokenizer,
            )
        )

    for res in resources or []:
        text = (
            f"Learning Resource: {res.title} by {res.provider} "
            f"({res.difficulty}, {res.resource_type}, {res.access_type}). "
            f"{res.description}"
        )
        chunks.extend(
            _emit_chunks(
                text=text,
                source_type="learning_resource",
                source_id=res.resource_id,
                title=res.title,
                section="resource",
                role_ids=res.role_ids,
                skill_ids=res.skill_ids,
                category=res.resource_type,
                difficulty=res.difficulty,
                resource_type=res.resource_type,
                access_type=res.access_type,
                provider=res.provider,
                verification_status=res.verification_status,
                source_url=res.url,
                last_verified_at=res.last_checked_at.isoformat() if res.last_checked_at else None,
                dataset_version=res.dataset_version,
                embedding_fingerprint=embedding_fingerprint,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens,
                tokenizer=tokenizer,
                keep_intact=True,
            )
        )

    for q in questions or []:
        # Public question text ONLY — reference_answer & expected_key_points stay private in SQL!
        text = (
            f"Interview Question ({q.category}, {q.difficulty}, {q.question_type}): "
            f"{q.question}"
        )
        chunks.extend(
            _emit_chunks(
                text=text,
                source_type="interview_question",
                source_id=q.question_id,
                title=f"{q.category} — {q.question_type.replace('_', ' ').title()}",
                section="interview_question",
                role_ids=q.roles,
                skill_ids=q.skills,
                category=q.category,
                difficulty=q.difficulty,
                verification_status=q.source_classification,
                dataset_version=q.dataset_version,
                embedding_fingerprint=embedding_fingerprint,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens,
                tokenizer=tokenizer,
                keep_intact=True,
            )
        )

    return chunks
