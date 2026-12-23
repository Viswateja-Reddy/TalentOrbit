# TalentOrbit — Resume API Reference

All endpoints require `Authorization: Bearer <access_token>` and enforce per-user ownership.

| Method | Endpoint | Success | Purpose |
|---|---|---|---|
| `GET` | `/resume/status` | `200` | Check upload availability & AI key configuration (never exposes secrets) |
| `POST` | `/resume/upload` | `201` | Upload, validate, and locally extract text from PDF/DOCX (no AI call) |
| `POST` | `/resume/analyze` | `200` | Analyze resume via Groq (`{ resume_id, consent: true }`) |
| `GET` | `/resume` | `200` | Paginated resume history for current user |
| `GET` | `/resume/{resume_id}` | `200` | Resume metadata, status, and analysis results |
| `GET` | `/resume/{resume_id}/text` | `200` | Locally extracted and PII-redacted text preview |
| `GET` | `/resume/{resume_id}/sync-preview` | `200` | Compare extracted data vs. saved profile (read-only) |
| `POST` | `/resume/{resume_id}/sync` | `200` | Apply explicitly selected fields & self-rated new verified skills |
| `DELETE` | `/resume/{resume_id}` | `204` | Delete private file & analysis (preserves imported profile/skills) |
