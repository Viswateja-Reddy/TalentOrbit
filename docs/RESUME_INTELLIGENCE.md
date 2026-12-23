# TalentOrbit — Resume Intelligence Architecture

## Pipeline
1. **Local Upload (`POST /resume/upload`):** Bounded chunk reading (5 MB max), extension + MIME + magic header checks (`%PDF-` / `PK\x03\x04`), DOCX archive safety check (macro rejection, max 200 entries, 25 MB zip-bomb guard), UUID-based private storage under `backend/storage/resumes/`.
2. **Local Extraction (`services/resume_parser.py`):** PyMuPDF (`sort=True` reading order) for PDFs (max 10 pages, rejects encrypted & scanned image-only PDFs) and `python-docx` (paragraphs + tables) for DOCX. Runs off the event loop via `asyncio.to_thread`.
3. **Text Cleaning & PII Minimization:** Preserves technical tokens (`C++`, `C#`, `.NET`, `Node.js`, `React.js`, `CI/CD`, dates, CGPA/percentages). Redacts emails, phone numbers, URLs, and ID-like numbers before external analysis.
4. **Explicit Consent (`POST /resume/analyze`):** Rejects `consent=false` before touching Groq. Never holds a database transaction open during external LLM calls.
5. **Prompt & Validation:** Untrusted resume text is delimited in the user message only. Deterministic post-processing deduplicates skills, verifies evidence substrings, flags unsupported claims, and never converts percentages (`91.4%`) into CGPA (`9.14`).
6. **Review-First Sync (`GET /sync-preview`, `POST /sync`):** Only explicitly approved fields and user-rated new verified skills are written (with `source="resume"`). Existing manual skills and non-manual evidence are preserved. Optimistic check prevents stale overwrites.
