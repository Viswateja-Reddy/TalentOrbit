"""Lightweight symbol-preserving lexical BM25 retriever and Reciprocal Rank Fusion (RRF).

Explicitly preserves programming symbols so:
- 'C' != 'C++' != 'C#'
- 'Java' != 'JavaScript'
- 'SQL' != 'MySQL'
- '.NET', 'Node.js', 'React.js', 'I2C', 'JWT', 'RAG', 'IoT' match exactly.
"""

from collections import Counter
import math
import re
from typing import Optional

from schemas.knowledge import RetrievalFilters, RetrievedChunk

# Preserve +, #, ., and / inside technical tokens like c++, c#, .net, node.js, react.js, ci/cd
_TOKEN_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9+#./_-]*|\.[a-zA-Z0-9]+")

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "how", "i", "in", "is", "it", "me", "my", "of", "on",
    "or", "should", "tell", "that", "the", "to", "what", "when", "where",
    "which", "who", "why", "with", "you", "your", "about", "explain",
}


def tokenize_technical(text: str) -> list[str]:
    """Tokenize text while preserving programming symbols (C, C++, C#, Node.js, .NET)."""
    tokens: list[str] = []
    for raw in _TOKEN_RE.findall(str(text or "").lower()):
        cleaned = raw.strip(",;:!?\"'()")
        if cleaned.startswith(".") and len(cleaned) > 1 and cleaned[1].isalpha():
            cleaned = cleaned.rstrip(".")
        else:
            cleaned = cleaned.strip(".")
        if not cleaned or cleaned in _STOPWORDS:
            continue
        tokens.append(cleaned)
    return tokens


def chunk_matches_filters(
    chunk: RetrievedChunk,
    filters: Optional[RetrievalFilters],
) -> bool:
    """Apply exact metadata filters identically for lexical and semantic results."""
    if not filters:
        return True
    if filters.source_type:
        want = filters.source_type
        if want == "company_eligibility":
            want = "company"
        elif want == "career_role":
            want = "role"
        if chunk.source_type != want:
            return False
    if filters.company and (chunk.company or "").lower() != filters.company.lower():
        return False
    if filters.role and (chunk.role or "").lower() != filters.role.lower():
        return False
    if filters.category and (chunk.category or "").lower() != filters.category.lower():
        return False
    if filters.difficulty and (chunk.difficulty or "").lower() != filters.difficulty.lower():
        return False
    if filters.resource_type and (chunk.resource_type or "").lower() != filters.resource_type.lower():
        return False
    if filters.access_type and (chunk.access_type or "").lower() != filters.access_type.lower():
        return False
    if filters.verification_status and (chunk.verification_status or "").lower() != filters.verification_status.lower():
        return False
    if filters.skill:
        target = filters.skill.lower()
        skill_pool = [s.lower() for s in chunk.skills]
        if target not in skill_pool and target not in tokenize_technical(f"{chunk.title} {chunk.text}"):
            return False
    return True


def bm25_rank_chunks(
    query: str,
    corpus: list[RetrievedChunk],
    *,
    top_k: int = 10,
    filters: Optional[RetrievalFilters] = None,
    k1: float = 1.5,
    b: float = 0.75,
) -> list[RetrievedChunk]:
    """Rank filtered chunks using lightweight BM25 preserving exact technical symbols."""
    query_tokens = tokenize_technical(query)
    if not query_tokens or not corpus:
        return []

    filtered = [c for c in corpus if chunk_matches_filters(c, filters)]
    if not filtered:
        return []

    doc_tokens_list = [
        tokenize_technical(f"{c.title} {c.text} {' '.join(c.skills)}")
        for c in filtered
    ]
    n_docs = len(doc_tokens_list)
    avgdl = sum(len(dt) for dt in doc_tokens_list) / max(1, n_docs)

    df: Counter[str] = Counter()
    for dt in doc_tokens_list:
        for tok in set(dt):
            df[tok] += 1

    scored: list[tuple[float, RetrievedChunk]] = []
    for chunk, doc_tokens in zip(filtered, doc_tokens_list):
        if not doc_tokens:
            continue
        tf = Counter(doc_tokens)
        dl = len(doc_tokens)
        score = 0.0
        for qt in query_tokens:
            freq = tf.get(qt, 0)
            if freq == 0:
                continue
            idf = math.log(1.0 + (n_docs - df[qt] + 0.5) / (df[qt] + 0.5))
            denom = freq + k1 * (1.0 - b + b * dl / max(1.0, avgdl))
            score += idf * ((freq * (k1 + 1.0)) / denom)
        if score > 0.0:
            scored.append(
                (
                    score,
                    chunk.model_copy(
                        update={"score": round(score, 4), "retrieval_method": "lexical"}
                    ),
                )
            )

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:top_k]]


def reciprocal_rank_fusion(
    semantic_hits: list[RetrievedChunk],
    lexical_hits: list[RetrievedChunk],
    *,
    top_k: int = 5,
    rrf_k: int = 60,
    semantic_weight: float = 0.65,
    lexical_weight: float = 0.35,
) -> list[RetrievedChunk]:
    """Combine semantic and lexical rankings via weighted Reciprocal Rank Fusion.

    Note: Returned scores are RRF ranking scores (NOT cosine similarities or factual confidences).
    """
    fused_scores: dict[str, float] = {}
    by_chunk_id: dict[str, RetrievedChunk] = {}

    for rank, hit in enumerate(semantic_hits, start=1):
        fused_scores[hit.chunk_id] = fused_scores.get(hit.chunk_id, 0.0) + (
            semantic_weight / (rrf_k + rank)
        )
        by_chunk_id[hit.chunk_id] = hit

    for rank, hit in enumerate(lexical_hits, start=1):
        fused_scores[hit.chunk_id] = fused_scores.get(hit.chunk_id, 0.0) + (
            lexical_weight / (rrf_k + rank)
        )
        if hit.chunk_id not in by_chunk_id:
            by_chunk_id[hit.chunk_id] = hit

    ordered = sorted(fused_scores.items(), key=lambda pair: pair[1], reverse=True)

    # Deduplicate by parent_doc_id while preserving diversity across documents
    results: list[RetrievedChunk] = []
    seen_docs: set[str] = set()
    for cid, rrf_score in ordered:
        chunk = by_chunk_id[cid]
        dedup_key = chunk.parent_doc_id or chunk.chunk_id
        if dedup_key in seen_docs:
            continue
        seen_docs.add(dedup_key)
        results.append(
            chunk.model_copy(
                update={
                    "score": round(rrf_score, 5),
                    "retrieval_method": "hybrid",
                }
            )
        )
        if len(results) >= top_k:
            break
    return results
