# TalentOrbit — Authentication Architecture

TalentOrbit uses a custom, database-backed **JWT + bcrypt** authentication system built with `python-jose[cryptography]`, `bcrypt`, `SQLAlchemy 2.x` (async), and `Alembic`.

---

## Key Components
- **Config (`backend/core/config.py`):** Requires distinct, non-placeholder signing secrets (`JWT_ACCESS_SECRET_KEY`, `JWT_REFRESH_SECRET_KEY`, >= 32 chars) loaded from `backend/.env`. No hardcoded default secrets.
- **Security (`backend/core/security.py`):** Direct `bcrypt` hashing/verification (unique salts, work factor `12`, offloaded via `asyncio.to_thread`), dummy verification for nonexistent login emails, SHA-256 `jti` digesting, and strict JWT encoding/decoding (`HS256`, required claims: `sub`, `sid`, `jti`, `token_type`, `iat`, `exp`, `iss`, `aud`).
- **Session Store (`backend/models/auth_session.py`, `backend/services/session_service.py`):** Persistent `auth_sessions` table stores active/revoked device sessions and the SHA-256 digest of the active refresh token `jti`. Raw access and refresh tokens are **never** stored.
- **Dependencies (`backend/core/dependencies.py`):** `HTTPBearer` scheme checks signature, claims, `token_type=access`, active backing `AuthSession`, and active `User`.
- **Rate Limiter (`backend/core/rate_limit.py`):** Bounded process-local sliding-window limiter (`HTTP 429` + `Retry-After`) for local development; multi-worker production should use a shared store (e.g., Redis or API gateway).

---

## Password Policy
- Minimum **15 characters**.
- Maximum **72 UTF-8 bytes** (enforced before hashing; bcrypt limit; no silent truncation).
- Spaces and Unicode allowed; passwords are never trimmed or lowercased.
- Blank/whitespace-only passwords rejected.

---

## Token Lifecycle, Rotation & Reuse Detection
- **Access token:** Short-lived (`15 minutes` default), signed with `JWT_ACCESS_SECRET_KEY`, audience `talentorbit-api`.
- **Refresh token:** Longer-lived (`7 days` default, capped at the original session `expires_at`), signed with `JWT_REFRESH_SECRET_KEY`, audience `talentorbit-refresh`.
- **Atomic rotation:** `POST /auth/refresh` performs a conditional SQL `UPDATE` matching `current_refresh_jti_hash`, `revoked_at IS NULL`, and `expires_at > now`. Concurrent requests with the same token cannot both succeed.
- **Reuse detection:** Presenting a previously rotated valid refresh token on an active session revokes **that session only** (`refresh_token_reuse_detected`), commits the revocation immediately, and returns `HTTP 401`. Unrelated device sessions remain active.

---

## Logout & Password Change
- `POST /auth/logout` revokes only the current session.
- `POST /auth/logout-all` revokes all active sessions owned by the user.
- `POST /auth/change-password` verifies the current password, rejects reuse of the same password, updates the bcrypt hash, and revokes all active sessions atomically.

---

## Error Handling & Data Protection
- Token endpoints set `Cache-Control: no-store` and `Pragma: no-cache`.
- Custom `RequestValidationError` handler redacts `password`, `current_password`, `new_password`, `refresh_token`, `access_token`, and `hashed_password` from HTTP `422` payloads.
- HTTPS is required in production deployments.
