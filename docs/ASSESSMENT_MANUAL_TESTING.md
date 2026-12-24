# Phase 9 Manual Testing Checklist

Start TalentOrbit via `.\scripts\start_all.bat` and sign in at `http://localhost:5173`.

1. **Sidebar & Home (`/practice-tests`):** Confirm Practice Tests has no "Soon" badge and empty state displays honestly when no tests are completed.
2. **Create Assessment (`/practice-tests/create`):**
   - Select Skill Practice (`Python`), count `50` → Preview shows honest insufficient-inventory warning (`15 / 50` available).
   - Select `5` questions, `Mixed`, Timed `10 min` → Start assessment.
3. **Active Session (`/practice-tests/:id`):**
   - Inspect DevTools Network response for `/assessments/{id}/session` — confirm no `correct_option_id`, `correct_answer`, or `explanation` keys appear.
   - Select an answer, verify `Saved` indicator, refresh the page, verify answer & remaining countdown persist.
   - Mark a question for review, clear a response, navigate via Question Navigator.
4. **Submit & Review (`/practice-tests/:id/results`):**
   - Submit via confirmation modal. Verify score, attempt rate, attempted accuracy, Recharts donut & bar charts, filter chips, explanations, and Report button.
   - Click `Retry incorrect questions` when missed items exist.
5. **History & Analytics (`/practice-tests/history`, `/practice-tests/analytics`):**
   - Verify search/difficulty filters, pagination, trend chart, and average vs weighted overall accuracy.
6. **Profile Preservation:** Verify any existing `manual` or `resume` skill self-rating was **not** overwritten by completing the assessment.
7. **Theme & Responsiveness:** Verify light mode, dark mode, and mobile viewport layout.
