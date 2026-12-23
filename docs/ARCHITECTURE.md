# TalentOrbit — Architecture Overview

This document describes the modular architecture established in Phase 1 and how future phases will integrate without restructuring the codebase.

---

## High-Level Architecture

TalentOrbit uses a clean separation between a React single-page application (SPA) frontend and a FastAPI REST API backend.

```mermaid
flowchart LR
    Browser["Browser (http://localhost:5173)"] --> Frontend["React + Vite + Tailwind CSS"]
    Frontend --> Axios["Axios Client (src/services/api.js)"]
    Axios -->|"GET /health"| CORS["FastAPI CORS Middleware"]
    CORS --> Routers["FastAPI Routers (routers/health.py)"]
    Routers --> Config["Pydantic Settings (core/config.py)"]
```

---

## Frontend Architecture (`frontend/`)

- **Entry & Routing:** `src/main.jsx` mounts `BrowserRouter` and `src/App.jsx`, which defines routes using `react-router-dom`.
- **Pages:** `src/pages/SystemStatus.jsx` provides the Phase 1 connectivity verification view.
- **API Layer:**
  - `src/services/api.js` creates the centralized Axios instance using `import.meta.env.VITE_API_BASE_URL`, configures an 8-second timeout, and normalizes network/HTTP errors.
  - `src/services/healthService.js` wraps `GET /health` and validates the response shape before returning data to UI components.
- **Styling:** Tailwind CSS v4 loaded via `@tailwindcss/vite` and `@import "tailwindcss";` in `src/index.css`.
- **Reserved Directories for Future Phases:** `components/common`, `components/layout`, `components/ui`, `hooks`, `context`, `routes`, `utils`, `constants`, `assets`.

---

## Backend Architecture (`backend/`)

- **Application Factory:** `backend/main.py` builds the FastAPI app with metadata, structured console logging, lifecycle hooks (`lifespan`), CORS middleware, exception handling, and router registration.
- **Configuration:** `backend/core/config.py` uses `pydantic-settings` to load and validate environment variables from `backend/.env` relative to `BASE_DIR`.
- **Routers:** `backend/routers/health.py` implements `GET /health`. Root `GET /` is registered in `main.py`.
- **CORS Policy:** Restricted to explicit local frontend origins (`http://localhost:5173`, `http://127.0.0.1:5173`) configured via `CORS_ORIGINS`. No wildcard origins are used.
- **Reserved Packages for Future Phases:** `models/`, `schemas/`, `services/`, `utils/`, `ai/`, `ai/agents/`.

---

## Separation of Responsibilities

| Layer | Responsibility |
|---|---|
| React Components/Pages | Render UI state, user interaction, accessibility |
| Frontend Services | HTTP requests, payload validation, error normalization |
| FastAPI Routers | Request routing, HTTP status codes, OpenAPI documentation |
| Backend Core | Settings management, logging, middleware, shared configuration |
| Backend Services/AI (future) | Business logic, database access, RAG, LLM orchestration |

---

## Future Integration Points

- **Phase 2 (Database):** Add SQLAlchemy engine/session setup in `backend/core/`, ORM models in `backend/models/`, and Alembic migrations without altering existing routers.
- **Phase 3 (Authentication):** Add JWT/Bcrypt utilities, auth router/schemas, and Axios request interceptors in `frontend/src/services/api.js`.
- **Phase 4+ (UI & AI Modules):** Add layout components, dashboards, resume processing, RAG, vector storage (`data/knowledge_base`), and multi-agent pipelines in `backend/ai/agents/`.
