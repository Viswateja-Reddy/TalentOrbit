# TalentOrbit — Authentication & User API Reference

Swagger UI: `http://127.0.0.1:8000/docs`  
In Swagger, click **Authorize** and paste **only the raw JWT access token** (without the `Bearer ` prefix).

| Method | Endpoint | Auth | Success | Errors | Purpose |
|---|---|---|---|---|---|
| `POST` | `/auth/register` | Public | `201` | `409`, `422`, `429` | Create user, start session, return tokens + profile |
| `POST` | `/auth/login` | Public | `200` | `401`, `422`, `429` | Authenticate user, create new independent session |
| `POST` | `/auth/refresh` | Refresh token body | `200` | `401`, `422`, `429` | Atomically rotate refresh token and issue new pair |
| `POST` | `/auth/logout` | Bearer access token | `200` | `401` | Revoke current session only |
| `POST` | `/auth/logout-all` | Bearer access token | `200` | `401` | Revoke all active sessions for current user |
| `POST` | `/auth/change-password` | Bearer access token | `200` | `400`, `401`, `422`, `429` | Change password and revoke all active sessions |
| `GET` | `/users/me` | Bearer access token | `200` | `401` | Retrieve authenticated user's profile |
| `PUT` | `/users/me` | Bearer access token | `200` | `401`, `422` | Partially update editable profile fields |
| `GET` | `/users/me/skills` | Bearer access token | `200` | `401` | Retrieve authenticated user's skills |
| `PUT` | `/users/me/skills` | Bearer access token | `200` | `401`, `422` | Replace manual skills (preserves non-manual evidence) |

### Example Payloads (Fictional Placeholders Only)

**Register (`POST /auth/register`):**
```json
{
  "full_name": "TalentOrbit Test User",
  "email": "student@example.com",
  "password": "<15-to-72-byte-passphrase>"
}
```

**Update Profile (`PUT /users/me`):**
```json
{
  "college": "Example Engineering College",
  "degree": "B.Tech",
  "branch": "Computer Science",
  "cgpa": 8.0,
  "graduation_year": 2027,
  "experience_years": 0,
  "career_interests": ["AI", "Backend"]
}
```

**Replace Manual Skills (`PUT /users/me/skills`):**
```json
{
  "skills": [
    { "name": "Python", "proficiency_level": 0.8 },
    { "name": "SQL", "proficiency_level": 0.6 }
  ]
}
```
Note: `PUT /users/me/skills` replaces omitted **manual** skills that have no attached `skill_evidence`, always assigns `source="manual"` to new entries, normalizes skill names across the shared catalog, and preserves non-manual (assessed/resume/interview/milestone) skills.
