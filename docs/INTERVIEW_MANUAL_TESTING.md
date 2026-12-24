# Phase 10 Manual Testing Checklist

Start TalentOrbit with `.\scripts\start_all.bat` and sign in at `http://localhost:5173`.

1. **Sidebar & Home (`/mock-interviews`):** Confirm Mock Interviews has no "Coming soon" badge and shows honest empty state for new accounts.
2. **Create Interview (`/mock-interviews/create`):** Select mode (`Technical`, `HR & Behavioral`, `Project`, `Role-Specific`, `Mixed`), difficulty, question count, interaction mode (`Text + Voice`), and click **Preview setup** then **Start interview**.
3. **Simulation Privacy:** During a `simulation` interview, confirm DevTools Network `/interviews/{id}/session` contains no `reference_answer`, `expected_key_points`, or future unanswered primary questions.
4. **Draft Persistence & Timer:** Type an answer, blur/save draft, refresh page, and confirm draft text and server countdown persist.
5. **Voice Input (hardware required):** Click **Voice input**, grant mic permission, speak, stop recording, confirm transcript appears for review/editing and is **not** auto-submitted. Click **Read aloud** to verify speech synthesis and mute control.
6. **Finish & Report (`/mock-interviews/:id/report`):** Complete the interview, review radar chart (when >= 3 evaluated dimensions exist), question-wise reference guidance, and test **Print / Export PDF**.
7. **History & Analytics (`/mock-interviews/history`, `/mock-interviews/analytics`):** Confirm search, pagination, and trend chart render cleanly.
8. **Profile Preservation:** Verify existing `manual`/`resume` skill self-ratings and Phase 9 assessment evidence were **not** modified.
