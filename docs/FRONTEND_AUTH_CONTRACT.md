# TalentOrbit — Frontend Authentication Contract (For Phase 4)

This contract documents the backend authentication API for Phase 4 React integration. **No frontend auth UI was implemented in Phase 3.**

- **API Base URL:** `import.meta.env.VITE_API_BASE_URL` (local: `http://127.0.0.1:8000`)
- **Authorization header:** `Authorization: Bearer <access_token>`
- **Token lifetimes:** Access = `900s` (15 min), Refresh = `7 days` (capped at session expiry)
- **Password validation (client-side helper):** Minimum 15 chars, maximum **72 UTF-8 bytes** (`new TextEncoder().encode(password).length <= 72`).

---

## Endpoints
- `POST /auth/register` → `201` `{ access_token, refresh_token, token_type, expires_in, user }`
- `POST /auth/login` → `200` `{ access_token, refresh_token, token_type, expires_in, user }`
- `POST /auth/refresh` (`{ refresh_token }`) → `200` `{ access_token, refresh_token, token_type, expires_in }`
- `POST /auth/logout` → `200` `{ message }`
- `POST /auth/logout-all` → `200` `{ message }`
- `POST /auth/change-password` → `200` `{ message }` (revokes all sessions; redirect to login)
- `GET /users/me` → `200` `UserResponse`
- `PUT /users/me` → `200` `UserResponse` (partial update; `null` clears nullable fields)
- `GET /users/me/skills` → `200` `UserSkillResponse[]`
- `PUT /users/me/skills` → `200` `UserSkillResponse[]`

---

## Concurrent Refresh Handling (Important!)
Refresh tokens are **single-use**. Sending two parallel `POST /auth/refresh` requests with the same refresh token triggers reuse detection and revokes the session.  
In Phase 4, implement a **single-flight refresh promise** inside the Axios interceptor so concurrent `401` responses share one refresh call and replay with the new access token.

---

## Browser Storage Security Decision (Before Phase 4)
Do **not** store refresh tokens persistently in `localStorage`.  
The current JSON token exchange is designed for backend & Swagger verification. Before building Phase 4 browser auth, choose between:
1. **Recommended for production:** Move refresh tokens to an `HttpOnly`, `Secure`, `SameSite=Lax` cookie with CSRF protection and `allow_credentials=True` on explicit CORS origins.
2. **Simpler local option:** Keep tokens in memory only and require re-login after full page reload.
