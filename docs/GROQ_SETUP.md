# TalentOrbit — Groq API Setup Guide

1. Create a free account at https://console.groq.com/ and generate an API key under **API Keys**.
2. Open `backend/.env` locally (never commit this file or paste the key in chat/screenshots).
3. Add or update these lines:
   ```env
   GROQ_API_KEY=your_private_groq_api_key_here
   GROQ_MODEL=openai/gpt-oss-120b
   GROQ_FALLBACK_MODEL=openai/gpt-oss-20b
   LLM_FALLBACK_ENABLED=false
   ```
4. Restart the backend (`.\scripts\start_all.bat`).
5. Sign in at `http://localhost:5173/resume` — the badge changes from **AI key pending** to **AI ready**.
6. Upload the synthetic sample resume from `backend/tests/fixtures/resumes/`, review the redacted text, tick the consent box, and click **Analyze resume**.

If you see HTTP `429` (rate limit), wait a minute and retry. If you see HTTP `503` (auth failed), double-check the key in `backend/.env` and restart the backend.
