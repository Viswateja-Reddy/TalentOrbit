# TalentOrbit — Frontend Architecture

---

## Routing (`src/routes/AppRoutes.jsx`)
- **Public:** `/` (`Landing`), `/login` (`Login`), `/register` (`Register`), `/status` (`SystemStatus` preserved from Phase 1)
- **Protected:** `/dashboard` (`Dashboard`), `/profile` (`Profile`), `/settings` (`Settings`)
- **Fallback:** `*` (`NotFound`)
- `ProtectedRoute` redirects unauthenticated users to `/login` preserving safe internal `from` state (`getSafeRedirectPath`).
- `PublicRoute` redirects authenticated users from `/login` and `/register` to `/dashboard`.

---

## Authentication & Single-Flight Refresh
- **In-memory token store (`src/services/tokenStore.js`):** Access and refresh tokens live strictly in memory (never `localStorage`, `sessionStorage`, or `IndexedDB`). A monotonic `sessionEpoch` counter prevents late refresh responses from restoring logged-out sessions or overwriting a different user.
- **Axios client (`src/services/api.js`):**
  - Attaches `Authorization: Bearer <access_token>` only to trusted `VITE_API_BASE_URL` requests.
  - Uses a dedicated `refreshClient` without interceptors to prevent recursion.
  - Coalesces concurrent eligible `401` responses into a single `POST /auth/refresh` call (**single-flight**), preventing refresh-token reuse revocation.
  - Retries late `401` requests using the already-rotated access token without rotating again.
  - Distinguishes `401/403` refresh failures (clears session) from transient network errors.
- **Browser refresh behavior:** With the JSON token contract, a full browser reload clears in-memory tokens and requires signing in again. Only non-sensitive preferences (`talentorbit_theme`, `talentorbit_sidebar_collapsed`) are saved in `localStorage`.

---

## State & Services
- `AuthContext` + `useAuth`: manages `user`, `skills`, `login`, `register`, `logout`, `logoutAll`, and `refreshProfileAndSkills`.
- `ThemeContext` + `useTheme`: manages `light` / `dark` / `system` themes synced with `prefers-color-scheme`.
- Services: `authService.js`, `userService.js`, `skillService.js`, `healthService.js`.
- `SkillsManager.jsx`: converts UI `0–100%` sliders ↔ backend `0.0–1.0` floats, prevents case-insensitive duplicates, locks non-manual evidence skills, and preserves pending edits on save failure.
