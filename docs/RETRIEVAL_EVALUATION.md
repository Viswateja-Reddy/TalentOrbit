# Phase 6.1 Retrieval Evaluation Report

- **Date:** 2026-12-23
- **Embedding Model:** `BAAI/bge-small-en-v1.5` (CPU, 384-dim, L2-normalized, query instruction enabled for queries only)
- **Embedding Fingerprint:** `bge_278b1179d2009908`
- **Qdrant Collection:** `talentorbit_knowledge_bge_v1` (embedded local mode, `backend/storage/qdrant`)
- **Indexed Documents / Vectors:** 389 / 389 (`1.79 MB` on disk)
- **Evaluation Set:** `data/knowledge_base/evaluation/retrieval_queries.json` (40 queries: 20 calibration + 20 held-out; 37 answerable + 3 out-of-scope)
- **Calibrated Threshold:** `RAG_MIN_SCORE = 0.58` (selected from BGE score separation: answerable `0.81–0.87` vs out-of-scope `0.44–0.50`)

## Measured Results (Real BGE Embeddings + Real Qdrant)

| Metric | Semantic-only (BGE) | Hybrid (BGE + BM25 RRF) | Target |
| --- | ---: | ---: | ---: |
| Hit Rate@5 (answerable, n=37) | **97.30%** | **94.59%** | ≥ 85% |
| MRR (answerable, n=37) | **0.8964** | **0.8806** | ≥ 0.70 |
| Precision@5 | 0.2865 | 0.2865 | — |
| Recall@5 | 0.8063 | **0.8108** | — |
| Metadata Filter Accuracy | **100.0%** | **100.0%** | 100% |
| Out-of-Scope Rejection Rate (n=3) | **100.0%** | 66.67% | High |
| Avg Latency (incl. cold query) | 77.97 ms | 102.51 ms | — |
| P95 Latency | **54.02 ms** | 114.89 ms | — |

## Failed Queries & Observations

- `q20` (*"Backend API testing"*): ranked `iq-be-10` (interview question on REST API testing) and `role-backend` ahead of learning resources `res-be-09` and `res-py-06`. The retrieved items are topically relevant; filtering by `source_type=learning_resource` returns the expected resources directly.
- `q10` (*"Mathematics required for machine learning"*, hybrid only): ranked `role-ml-engineer` and ML interview questions slightly ahead of `role-data-scientist` / `res-ai-14`.
- **Conclusion:** Semantic-only BGE meets every target with `100%` out-of-scope rejection; hybrid improves Recall@5 slightly (`0.8108` vs `0.8063`) and preserves exact technical symbols (`C`, `C++`, `C#`, `.NET`, `Node.js`, `I2C`).
