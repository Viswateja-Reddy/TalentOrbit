<div align="center">

# TalentOrbit

**AI-Powered Personalized Growth and Career Intelligence Platform**

A full-stack career intelligence platform combining secure user management, Groq-powered resume intelligence, and a Retrieval-Augmented Generation (RAG) knowledge workspace built on local BGE embeddings and Qdrant.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=0B1120)
![Vite](https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.x-D71F00)
![Qdrant](https://img.shields.io/badge/Qdrant-Local_%26_Cloud-DC244C)
![Groq](https://img.shields.io/badge/Groq-openai%2Fgpt--oss--120b-F55036)

</div>

---

## Table of Contents

- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Solution](#solution)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [AI and Resume Intelligence Pipeline](#ai-and-resume-intelligence-pipeline)
- [Retrieval-Augmented Generation Pipeline](#retrieval-augmented-generation-pipeline)
- [Knowledge Base Statistics](#knowledge-base-statistics)
- [Database Architecture](#database-architecture)
- [Project Directory Structure](#project-directory-structure)
- [Prerequisites](#prerequisites)
- [Installation and Setup](#installation-and-setup)
- [Environment Variables](#environment-variables)
- [Database Migrations](#database-migrations)
- [Knowledge Base Initialization](#knowledge-base-initialization)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [Testing and Quality Assurance](#testing-and-quality-assurance)
- [Retrieval Evaluation](#retrieval-evaluation)
- [Security and Privacy](#security-and-privacy)
- [Project Roadmap](#project-roadmap)
- [Troubleshooting](#troubleshooting)
- [Additional Documentation](#additional-documentation)
- [Author](#author)

---

## Project Overview

**TalentOrbit** is a full-stack AI platform built to help students, fresh graduates, and early-career engineers organize their technical profiles, extract structured insights from resumes with explicit privacy consent, and explore curated career knowledge through grounded, citation-backed search and question answering.

The platform pairs a modular **FastAPI + async SQLAlchemy** backend with a responsive **React + Vite + Tailwind CSS** frontend, **Groq** structured LLM inference, local CPU-friendly **BGE embeddings** (`BAAI/bge-small-en-v1.5`), and **Qdrant** vector storage (running locally without Docker, with seamless Qdrant Cloud configuration support).

---

## Problem Statement

Early-career candidates routinely struggle with fragmented preparation:

- Resumes hold valuable skills across projects and coursework that rarely stay synchronized with structured career profiles.
- Generic career chatbots hallucinate company eligibility cutoffs, invent citations, or provide unverified advice.
- Learning resources, role expectations, and interview questions are scattered across dozens of disconnected websites.
- AI resume tools frequently ingest personal contact details without transparency or user consent.

---

## Solution

TalentOrbit addresses these gaps through an integrated, privacy-conscious workflow:

1. **Structured Profile & Skills Foundation:** Secure account management with user-controlled, self-rated skill proficiencies.
2. **Consent-Gated Resume Intelligence:** Local PDF/DOCX extraction and PII redaction happen before any external Groq analysis, followed by selective profile synchronization that never assigns silent default skill ratings.
3. **Grounded Knowledge & RAG Workspace:** A curated, versioned career knowledge base indexed in Qdrant supports both zero-token hybrid local search and citation-validated AI answers that explicitly report insufficient context when evidence is missing.

---

## Key Features

### Authentication & Session Security
- User registration and login with bcrypt password hashing (work factor 12)
- Short-lived JWT access tokens (15 minutes) paired with rotated refresh tokens (up to 7 days)
- Persistent server-side sessions with refresh-token reuse detection
- Protected API routes, current-session logout, `logout-all`, and password changes

### User Management & Dashboard
- Personalized workspace dashboard with real profile completion tracking
- Editable profile, education details, and career interests
- Manual skill management and editable self-rated proficiency sliders (`0%–100%`)
- Source preservation distinguishing manual, resume-imported self-rated, and protected evidence records

### Resume Intelligence
- Secure PDF and DOCX uploads with file validation (`PyMuPDF`, `python-docx`)
- Local text extraction and preview with automated personal information redaction
- Explicit user consent required before sending text to Groq
- Structured JSON Schema extraction for skills, education, experience, projects, certifications, and improvement suggestions
- Canonical skill normalization keeping distinct technologies separate (e.g., `Java` vs `JavaScript`, `C` vs `C++` vs `C#`, `SQL` vs `MySQL`)
- Selective profile synchronization with abbreviation matching (e.g., `BTech` ↔ `Bachelor of Technology`) and duplicate prevention
- Resume history management and deletion

### Knowledge Base & RAG
- Curated, versioned datasets covering companies, career roles, skills, learning resources, interview questions, skill guides, and career FAQs
- Tokenizer-aware chunking with deterministic UUID5 identifiers and content hashes
- Local CPU embedding generation with `BAAI/bge-small-en-v1.5` (384 dimensions)
- Persistent embedded Qdrant vector storage (`backend/storage/qdrant`) with optional Qdrant Cloud support
- Hybrid retrieval combining BGE semantic search and symbol-preserving BM25 lexical ranking via Reciprocal Rank Fusion (RRF)
- Metadata filtering across document type, company, role, skill, difficulty, resource type, and access type
- Grounded Groq answers with validated source citations (`[S1]`, `[S2]`, ...) and `insufficient_context` / `retrieval_only` fallbacks
- Incremental indexing that skips unchanged documents and reuses existing embeddings
- Reproducible retrieval benchmark comparing semantic-only and hybrid retrieval

### Frontend Workspace
- Responsive landing page, login/registration flows, dashboard, profile, settings, and system status pages
- Collapsible sidebar navigation with light and dark theme support
- Dedicated **Resume Analyzer** (`/resume`) workspace
- Dedicated **Knowledge Assistant** (`/assistant`) workspace with distinct **Search Knowledge** (local hybrid search) and **Ask AI** actions
- Reusable UI components, accessible states, error banners, and retry controls

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 19, JavaScript (ES6+), Vite 6, Tailwind CSS 4, React Router DOM 7, Axios, Lucide React |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic v2, Pydantic Settings, SQLAlchemy 2.x (Async), Alembic |
| **Databases** | SQLite (`aiosqlite`, local dev), PostgreSQL-compatible (`asyncpg`, production config), Qdrant (embedded local & Cloud-ready) |
| **AI & Retrieval** | Groq API (`openai/gpt-oss-120b` primary via OpenAI Python SDK), Sentence Transformers, `BAAI/bge-small-en-v1.5`, PyTorch (CPU), RAG, BM25 + RRF hybrid retrieval |
| **Document Processing** | PyMuPDF (`pymupdf`), `python-docx`, `python-multipart` |
| **Security** | JWT (`python-jose` with cryptography), `bcrypt`, `email-validator`, CORS allowlists, auth rate limiting |
| **Testing & Quality** | Pytest, `pytest-asyncio`, HTTPX, Vitest, React Testing Library, ESLint |

---

## System Architecture

```mermaid
flowchart TB
    User([User Browser]) --> FE[React + Vite Frontend]
    FE -->|Axios REST + Bearer JWT| API[FastAPI Backend]

    subgraph Backend Services
        Auth[Authentication & Session Service]
        Profile[Profile & Skills Service]
        Resume[Resume Intelligence Service]
        RAG[Knowledge & RAG Service]
    end

    API --> Auth
    API --> Profile
    API --> Resume
    API --> RAG

    Auth --> ORM[SQLAlchemy 2.x Async ORM]
    Profile --> ORM
    Resume --> ORM
    RAG --> ORM
    ORM --> DB[(SQLite / PostgreSQL)]

    Resume --> Groq[Groq LLM API]
    RAG --> Emb[Sentence Transformers\nBAAI/bge-small-en-v1.5]
    RAG --> Qdrant[(Qdrant Vector Store)]
    RAG --> Groq
```

---

## AI and Resume Intelligence Pipeline

```mermaid
flowchart LR
    A[PDF / DOCX Upload] --> B[File Validation\nSize, Type & Pages]
    B --> C[Local Text Extraction\nPyMuPDF / python-docx]
    C --> D[PII Redaction\n& Preview]
    D --> E{Explicit User\nConsent?}
    E -->|No| Hold[Stored Locally\nNo AI Call]
    E -->|Yes| F[Groq LLM Analysis\nStrict JSON Schema]
    F --> G[Pydantic Validation\n& Skill Normalization]
    G --> H[Structured Results\n& Certifications]
    H --> I[User-Approved\nProfile Sync]
```

- Analysis uses a centralized async LLM engine (`backend/ai/llm_engine.py`) with bounded retries (max 3 total attempts), correlation request IDs, and safe error classification.
- Project and experience technologies are merged into the primary skills list without extra LLM calls.
- Newly imported resume skills require explicit user-selected proficiency ratings before synchronization — no automatic default percentage is assigned.

---

## Retrieval-Augmented Generation Pipeline

### Ingestion Flow

```mermaid
flowchart LR
    D1[Knowledge Datasets\nJSON] --> D2[Schema Validation\n& Deduplication]
    D2 --> D3[Cleaning & Skill\nNormalization]
    D3 --> D4[SQL Upsert &\nDoc Registry]
    D3 --> D5[Token-Aware\nChunking]
    D5 --> D6[BGE Embeddings\n384-dim CPU]
    D6 --> D7[(Qdrant Collection\ntalentorbit_knowledge_bge_v1)]
```

### Retrieval & Grounded Generation Flow

```mermaid
flowchart LR
    Q[User Query] --> QE[BGE Query\nEmbedding]
    QE --> Sem[Qdrant Semantic\nSearch]
    Q --> Lex[Symbol-Preserving\nBM25 Search]
    Sem --> RRF[Reciprocal Rank\nFusion]
    Lex --> RRF
    RRF --> Ctx[Context Builder\nToken Budget]
    Ctx --> LLM[Groq LLM\nStructured JSON]
    LLM --> Val[Citation\nValidation]
    Val --> Ans[Grounded Answer\n+ Verified Sources]
```

- Short structured records and interview questions stay intact; private answer keys (`reference_answer`, `expected_key_points`) are stored strictly in SQL and are **never** indexed into Qdrant or returned by public endpoints.
- Matching uses an embedding fingerprint (`bge_278b1179d2009908`) to guarantee vector-space compatibility across runs.

---

## Knowledge Base Statistics

Verified counts from `data/knowledge_base/manifest.json` and the active local index:

| Asset | Count |
| --- | ---: |
| Companies | 20 |
| Career roles | 15 |
| Company-role associations | 23 |
| Normalized catalog skills | 112 |
| Role-skill requirements | 168 |
| Learning resources | 129 |
| Interview questions | 200 |
| Skill guides | 15 |
| Career FAQs | 10 |
| Indexed knowledge documents | 389 |
| Qdrant vector embeddings | 389 |
| Embedding dimensions | 384 |

---

## Database Architecture

TalentOrbit uses **SQLAlchemy 2.x (async)** with **Alembic** migrations and runs against SQLite locally while supporting PostgreSQL via `DATABASE_URL` (`postgresql+asyncpg://...`).

- **Current Alembic head:** `8e75cf9eec11` (`add_knowledge_base_tables`)
- **Total ORM tables:** 24 application tables + `alembic_version` (25 metadata tables)
- **Core domains:** `users`, `auth_sessions`, `skills`, `user_skills`, `resumes`, `companies`, `career_roles`, `company_roles`, `role_skill_requirements`, `learning_resources`, `interview_questions`, `knowledge_documents`, `knowledge_index_runs`, plus foundational schema tables for upcoming modules (`skill_gap_analyses`, `roadmaps`, `roadmap_topics`, `roadmap_progress`, `practice_tests`, `practice_test_questions`, `interviews`, `interview_responses`, `career_twins`, `skill_evidence`, `readiness_history`, `career_scenarios`).

See [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) and [docs/ER_DIAGRAM.md](docs/ER_DIAGRAM.md) for detailed table definitions and relationships.

---

## Project Directory Structure

```text
TalentOrbit/
├── backend/
│   ├── ai/
│   │   ├── prompts/              # Versioned LLM & RAG prompt templates
│   │   ├── rag/                  # Chunker, BGE embeddings, BM25/RRF, Qdrant wrapper
│   │   ├── llm_engine.py         # Centralized async Groq client & retry logic
│   │   └── structured_output.py  # Strict JSON schema builder
│   ├── core/                     # Config, async DB, security, dependencies, rate limiting
│   ├── migrations/               # Alembic environment & versioned migrations
│   ├── models/                   # SQLAlchemy 2.x ORM models
│   ├── routers/                  # FastAPI routers (health, db, auth, users, resume, rag)
│   ├── schemas/                  # Pydantic v2 request/response DTOs
│   ├── scripts/                  # ingest_knowledge.py, evaluate_retrieval.py, build_manifest.py
│   ├── services/                 # Business logic for auth, users, resume, knowledge, RAG
│   ├── tests/                    # Pytest automated test suite
│   ├── utils/                    # Skill normalizer & education matcher
│   ├── main.py                   # FastAPI entrypoint
│   ├── requirements.txt          # Pinned runtime dependencies
│   ├── requirements-dev.txt      # Pinned test dependencies
│   └── .env.example              # Safe environment variable template
├── frontend/
│   ├── src/
│   │   ├── components/           # Reusable UI, layout, auth, profile, and resume components
│   │   ├── constants/            # Routes and navigation definitions
│   │   ├── context/              # Auth and theme providers
│   │   ├── pages/                # Landing, Login, Register, Dashboard, Profile, ResumeAnalyzer, KnowledgeAssistant, Settings, SystemStatus
│   │   ├── routes/               # Protected/public route wrappers
│   │   ├── services/             # Axios API client & feature service modules
│   │   └── tests/                # Vitest & React Testing Library tests
│   ├── package.json
│   └── .env.example
├── data/
│   └── knowledge_base/           # Versioned JSON datasets, evaluation queries & manifest.json
├── docs/                         # Architecture, API, schema, RAG & evaluation documentation
├── scripts/
│   ├── setup_knowledge.bat       # Automated Windows knowledge base setup
│   ├── start_all.bat             # Launch backend and frontend in separate terminals
│   ├── start_backend.bat
│   └── start_frontend.bat
├── .editorconfig
├── .gitignore
└── README.md
```

---

## Prerequisites

- **OS:** Windows 10/11 (PowerShell commands below) — backend and frontend also run cross-platform
- **Python:** 3.11 or 3.12 (verified with Python 3.12.6)
- **Node.js:** 22 LTS or newer with `npm`
- **Git:** 2.x
- **Groq API Key:** Free tier key from [console.groq.com](https://console.groq.com) (required for AI resume analysis and **Ask AI**; local hybrid **Search Knowledge** works without it)
- **RAM:** ~16 GB recommended for smooth local CPU inference with PyTorch

> No Docker installation, GPU, or paid vector database account is required for local development.

---

## Installation and Setup

### 1. Clone the repository

```powershell
git clone <your-repository-url>
cd TalentOrbit
```

### 2. Configure the backend environment

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Generate two **distinct** JWT secrets and place them in `backend/.env`:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Add your own `GROQ_API_KEY` inside `backend/.env` (never commit `.env` to Git).

### 3. Configure the frontend environment

```powershell
cd ..\frontend
npm.cmd install
Copy-Item .env.example .env
cd ..
```

*(Use `npm.cmd` in Windows PowerShell if script execution policy blocks `npm.ps1`.)*

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Example / Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite+aiosqlite:///./storage/talentorbit.db` | Async SQLite (local) or `postgresql+asyncpg://...` |
| `JWT_ACCESS_SECRET_KEY` | `<random-32+-byte-secret>` | Signing key for access tokens |
| `JWT_REFRESH_SECRET_KEY` | `<distinct-random-32+-byte-secret>` | Signing key for refresh tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `BCRYPT_ROUNDS` | `12` | Password hashing cost factor |
| `GROQ_API_KEY` | `<your-groq-api-key>` | Private key from [console.groq.com](https://console.groq.com) |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` | Groq OpenAI-compatible endpoint |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Primary LLM model |
| `QDRANT_MODE` | `local` | `local` (embedded, no Docker) or `cloud` |
| `QDRANT_LOCAL_PATH` | `storage/qdrant` | Local persistent Qdrant storage directory |
| `QDRANT_URL` | *(empty in local mode)* | Required only when `QDRANT_MODE=cloud` |
| `QDRANT_API_KEY` | *(empty in local mode)* | Required only when `QDRANT_MODE=cloud` |
| `QDRANT_COLLECTION` | `talentorbit_knowledge_bge_v1` | Versioned Qdrant collection name |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | Local Sentence Transformers model |
| `EMBEDDING_DIMENSION` | `384` | Output vector dimension |
| `RAG_MIN_SCORE` | `0.58` | Calibrated BGE semantic relevance threshold |
| `RAG_ALLOW_INGEST_ENDPOINT` | `false` | Keeps ingestion CLI-only for security |

### Frontend (`frontend/.env`)

| Variable | Default | Purpose |
| --- | --- | --- |
| `VITE_APP_NAME` | `TalentOrbit` | Application display name |
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | FastAPI backend URL |

Never place API keys or backend secrets inside `VITE_` variables.

---

## Database Migrations

From `backend/`:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

---

## Knowledge Base Initialization

> **Important:** In `QDRANT_MODE=local`, embedded Qdrant allows **only one process** to hold the file lock on `backend/storage/qdrant`. Make sure the backend server is **stopped** before running CLI ingestion or evaluation scripts.

Run the automated Windows setup script from the project root:

```powershell
.\scripts\setup_knowledge.bat
```

Or execute steps individually from `backend/`:

```powershell
# 1. Validate datasets and count chunks without writing
.\.venv\Scripts\python.exe -m scripts.ingest_knowledge --dry-run

# 2. First-time download of BAAI/bge-small-en-v1.5 weights + incremental indexing
.\.venv\Scripts\python.exe -m scripts.ingest_knowledge --incremental

# 3. Confirm SQL document counts match Qdrant vectors and fingerprints
.\.venv\Scripts\python.exe -m scripts.ingest_knowledge --verify

# 4. Run reproducible retrieval benchmark (semantic vs hybrid)
.\.venv\Scripts\python.exe -m scripts.evaluate_retrieval

# Explicit full collection rebuild (only when needed)
.\.venv\Scripts\python.exe -m scripts.ingest_knowledge --rebuild
```

Running `--incremental` a second time skips unchanged documents and reuses existing embeddings with zero unnecessary model regeneration.

---

## Running the Application

Start both servers together in separate terminal windows:

```powershell
.\scripts\start_all.bat
```

Or start them individually:

```powershell
.\scripts\start_backend.bat
.\scripts\start_frontend.bat
```

### Local Development URLs

| Service | URL |
| --- | --- |
| Frontend | http://localhost:5173 |
| Backend API | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| Health Check | http://127.0.0.1:8000/health |
| Database Health | http://127.0.0.1:8000/health/db |

---

## API Documentation

### Health
| Method | Endpoint | Purpose | Auth |
| --- | --- | --- | --- |
| `GET` | `/` | API metadata welcome response | Public |
| `GET` | `/health` | Backend service health check | Public |
| `GET` | `/health/db` | Live database connectivity check (`SELECT 1`) | Public |

### Authentication
| Method | Endpoint | Purpose | Auth |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | Register account and issue JWT pair | Public |
| `POST` | `/auth/login` | Log in and start persistent session | Public |
| `POST` | `/auth/refresh` | Rotate refresh token atomically | Public (refresh token) |
| `POST` | `/auth/logout` | Revoke current session | Bearer JWT |
| `POST` | `/auth/logout-all` | Revoke all user sessions | Bearer JWT |
| `POST` | `/auth/change-password` | Change password and revoke all sessions | Bearer JWT |

### User Management
| Method | Endpoint | Purpose | Auth |
| --- | --- | --- | --- |
| `GET` | `/users/me` | Retrieve current user profile | Bearer JWT |
| `PUT` | `/users/me` | Partially update user profile | Bearer JWT |
| `GET` | `/users/me/skills` | List user skills | Bearer JWT |
| `PUT` | `/users/me/skills` | Replace manually entered skills | Bearer JWT |
| `PATCH` | `/users/me/skills/{user_skill_id}` | Update self-rated proficiency (manual or resume-imported) | Bearer JWT |

### Resume Intelligence
| Method | Endpoint | Purpose | Auth |
| --- | --- | --- | --- |
| `GET` | `/resume/status` | Upload & Groq configuration status | Bearer JWT |
| `POST` | `/resume/upload` | Upload and extract PDF/DOCX text locally | Bearer JWT |
| `POST` | `/resume/analyze` | Consent-gated Groq structured resume analysis | Bearer JWT |
| `GET` | `/resume` | List authenticated user's resume history | Bearer JWT |
| `GET` | `/resume/{resume_id}` | Retrieve resume metadata & analysis results | Bearer JWT |
| `GET` | `/resume/{resume_id}/text` | Preview extracted & PII-redacted text | Bearer JWT |
| `GET` | `/resume/{resume_id}/sync-preview` | Preview proposed profile & skill updates | Bearer JWT |
| `POST` | `/resume/{resume_id}/sync` | Apply user-approved updates with explicit ratings | Bearer JWT |
| `DELETE` | `/resume/{resume_id}` | Delete resume file and analysis | Bearer JWT |

### Knowledge & RAG
| Method | Endpoint | Purpose | Auth |
| --- | --- | --- | --- |
| `GET` | `/rag/status` | Honest readiness status for Qdrant, embeddings & Groq | Public |
| `POST` | `/rag/retrieve` | Hybrid local retrieval (no Groq tokens consumed) | Bearer JWT |
| `POST` | `/rag/query` | Hybrid retrieval + grounded Groq answer with citations | Bearer JWT |
| `POST` | `/rag/ingest` | Restricted (`403` for ordinary users; CLI-only by default) | Disabled |
| `GET` | `/rag/companies` | Paginated company catalog | Bearer JWT |
| `GET` | `/rag/companies/{company_id}` | Company details and role associations | Bearer JWT |
| `GET` | `/rag/roles` | Paginated career role catalog | Bearer JWT |
| `GET` | `/rag/roles/{role_id}` | Role details and skill requirements | Bearer JWT |
| `GET` | `/rag/resources` | Filtered learning resource catalog | Bearer JWT |
| `GET` | `/rag/interview-questions` | Public interview questions (excludes answer keys) | Bearer JWT |

---

## Testing and Quality Assurance

Run backend checks from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m pytest -v
```

Run frontend checks from `frontend/`:

```powershell
npm.cmd run lint
npm.cmd run test
npm.cmd run build
```

### Local Verification Snapshot

| Check | Result |
| --- | --- |
| Backend Pytest suite | **74 passed** (0 warnings) |
| Frontend Vitest suite | **26 passed** (8 test files) |
| Total automated tests | **100 passed** |
| Frontend ESLint & production build | **Passed** |
| SQLite integrity & foreign key checks | **Passed** |
| SQL-to-Qdrant index consistency | **Passed** (389 documents / 389 vectors) |

---

## Retrieval Evaluation

Measured locally using real `BAAI/bge-small-en-v1.5` embeddings and persistent Qdrant storage (`talentorbit_knowledge_bge_v1`, `RAG_MIN_SCORE = 0.58`) across a **limited 40-query evaluation set** (37 answerable, 3 out-of-scope; 20 calibration / 20 held-out).

*Note: Retrieval metrics evaluate whether relevant documents appear in the top results; they do not represent overall LLM factual accuracy.*

| Metric | Semantic-only (BGE) | Hybrid (BGE + BM25 RRF) |
| --- | ---: | ---: |
| Hit Rate@5 (answerable, n=37) | **97.30%** | **94.59%** |
| MRR (answerable, n=37) | **0.8964** | **0.8806** |
| Precision@5 | 28.65% | 28.65% |
| Recall@5 | 80.63% | **81.08%** |
| Metadata Filter Accuracy | **100.0%** | **100.0%** |
| Out-of-Scope Rejection (n=3) | **100.0%** | 66.67% |
| P95 Retrieval Latency | **54.02 ms** | 114.89 ms |

See [docs/RETRIEVAL_EVALUATION.md](docs/RETRIEVAL_EVALUATION.md) for failed query analysis and methodology.

---

## Security and Privacy

- **Password & Token Security:** Salted bcrypt hashing (work factor 12), distinct access/refresh signing keys, short-lived access tokens, server-side hashed refresh tokens, rotation, and reuse detection.
- **User Data Isolation:** All profile, skill, and resume endpoints enforce authenticated ownership.
- **Resume Privacy:** Local text extraction with automated PII redaction and preview; external Groq analysis requires explicit user consent.
- **Shared Vector Isolation:** Private user resumes, profiles, and interview answer keys are excluded from the shared Qdrant collection.
- **Protected Ingestion & Secrets:** `POST /rag/ingest` rejects ordinary users (`403`); secrets are loaded via Pydantic `SecretStr` and excluded from logs and frontend bundles.
- **Prompt Injection Defense:** Retrieved documents are framed strictly as passive reference data and citations are validated against actually retrieved chunk IDs.

---

## Project Roadmap

**Completed**
- [x] Application infrastructure and modular FastAPI / React architecture
- [x] Relational database architecture (SQLAlchemy 2.x async + Alembic)
- [x] Authentication, persistent sessions, and user profile management
- [x] Responsive frontend workspace with light/dark themes and dashboard
- [x] Consent-gated AI resume intelligence and selective profile sync
- [x] Expanded knowledge base, local BGE embeddings, Qdrant, hybrid RAG, and evaluation

**Upcoming**
- [ ] Multi-agent career intelligence
- [ ] Personalized skill gap analysis
- [ ] Company eligibility evaluation
- [ ] Adaptive learning roadmaps
- [ ] AI-powered practice assessments
- [ ] Voice-based AI mock interviews
- [ ] Career Digital Twin
- [ ] Weighted career readiness scoring
- [ ] Career scenario simulation
- [ ] Progress analytics
- [ ] Advanced quality assurance & E2E testing
- [ ] Production deployment

---

## Troubleshooting

- **Local Qdrant lock error during ingestion:** Stop the running backend server before running `scripts.ingest_knowledge` or `scripts.evaluate_retrieval`, since embedded local Qdrant supports one process lock at a time.
- **`GROQ_API_KEY` added but backend still reports unconfigured:** Restart Uvicorn cleanly so `backend/.env` is reloaded into Pydantic Settings.
- **PowerShell blocks `npm`:** Run `npm.cmd` instead of `npm`.
- **First embedding run takes longer:** `BAAI/bge-small-en-v1.5` downloads once into the local Hugging Face cache; subsequent runs work offline.

---

## Additional Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [ER Diagram](docs/ER_DIAGRAM.md)
- [Database Migrations](docs/MIGRATIONS.md)
- [Authentication Overview](docs/AUTHENTICATION.md)
- [Authentication API](docs/AUTH_API.md)
- [Frontend Architecture](docs/FRONTEND_ARCHITECTURE.md)
- [Design System](docs/DESIGN_SYSTEM.md)
- [Groq Setup](docs/GROQ_SETUP.md)
- [LLM Engine](docs/LLM_ENGINE.md)
- [Resume Intelligence](docs/RESUME_INTELLIGENCE.md)
- [Resume API](docs/RESUME_API.md)
- [RAG Pipeline](docs/RAG_PIPELINE.md)
- [Knowledge Dataset Guide](docs/KNOWLEDGE_DATASET_GUIDE.md)
- [Retrieval Evaluation](docs/RETRIEVAL_EVALUATION.md)

---

## Author

**Viswateja Reddy**
