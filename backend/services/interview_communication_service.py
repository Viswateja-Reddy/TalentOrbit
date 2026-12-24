"""Objective transcript & typed communication metrics (Phase 10.3, Improvement 7).

NEVER fabricates speech metrics (WPM, pauses) from typed answers.
NEVER infers personality, emotion, confidence, honesty, or employability.
"""

from collections import Counter
import re
from typing import Optional
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.interview_extensions import InterviewCommunicationMetric

_FILLERS = ["um", "uh", "like", "you know", "basically", "actually", "literally", "sort of", "kind of"]


def compute_communication_metrics(
    *,
    answer_text: str,
    input_mode: str,
    duration_seconds: Optional[float] = None,
    long_pause_count: Optional[int] = None,
) -> dict:
    text = (answer_text or "").strip()
    words = re.findall(r"[a-zA-Z0-9']+", text)
    word_count = len(words)
    is_spoken = input_mode == "voice"
    limitations: list[str] = []

    if word_count == 0:
        return {
            "metric_source": "unavailable",
            "word_count": 0,
            "duration_seconds": None,
            "words_per_minute": None,
            "filler_word_count": None,
            "filler_words_found": [],
            "repeated_phrases": [],
            "long_pause_count": None,
            "conciseness_note": "No answer text submitted.",
            "limitations": ["No text available for communication analysis."],
        }

    # Repeated 2-word phrases
    lower_words = [w.lower() for w in words]
    bigrams = [f"{lower_words[i]} {lower_words[i + 1]}" for i in range(len(lower_words) - 1)]
    repeated_phrases = [p for p, cnt in Counter(bigrams).most_common(5) if cnt >= 3]

    wpm: Optional[float] = None
    filler_count: Optional[int] = None
    fillers_found: list[str] = []
    if is_spoken:
        if duration_seconds is not None and duration_seconds >= 3.0:
            wpm = round(word_count / (duration_seconds / 60.0), 1)
        else:
            limitations.append("Spoken duration unavailable; words per minute not computed.")
        lower_text = f" {text.lower()} "
        counts = 0
        for f in _FILLERS:
            matches = len(re.findall(rf"\b{re.escape(f)}\b", lower_text))
            if matches > 0:
                counts += matches
                fillers_found.append(f"{f} ({matches})")
        filler_count = counts
        limitations.append("Transcript-derived estimate from browser speech recognition; accents are never penalized.")
    else:
        limitations.append("Typed answer: speech rate (WPM), pauses, and spoken fillers are not applicable.")

    if word_count < 20:
        conciseness_note = "Very brief response; ensure key reasoning and examples are covered."
    elif word_count <= 220:
        conciseness_note = "Balanced response length."
    else:
        conciseness_note = "Detailed response; check that core points stay focused and structured."

    return {
        "metric_source": "spoken" if is_spoken else "typed",
        "word_count": word_count,
        "duration_seconds": round(float(duration_seconds), 1) if duration_seconds else None,
        "words_per_minute": wpm,
        "filler_word_count": filler_count,
        "filler_words_found": fillers_found,
        "repeated_phrases": repeated_phrases,
        "long_pause_count": long_pause_count if is_spoken else None,
        "conciseness_note": conciseness_note,
        "limitations": limitations,
    }


async def upsert_communication_metric(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    response_id: uuid.UUID,
    answer_text: str,
    input_mode: str,
    duration_seconds: Optional[float] = None,
    long_pause_count: Optional[int] = None,
) -> dict:
    data = compute_communication_metrics(
        answer_text=answer_text,
        input_mode=input_mode,
        duration_seconds=duration_seconds,
        long_pause_count=long_pause_count,
    )
    existing = (
        await db.execute(
            select(InterviewCommunicationMetric).where(
                InterviewCommunicationMetric.response_id == response_id
            )
        )
    ).scalar_one_or_none()
    if existing is None:
        existing = InterviewCommunicationMetric(user_id=user_id, response_id=response_id, **data)
        db.add(existing)
    else:
        for k, v in data.items():
            setattr(existing, k, v)
    await db.commit()
    return data
