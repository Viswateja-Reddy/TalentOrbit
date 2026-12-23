"""Best-effort PII minimization before sending extracted resume text to Groq.

Note: Automated regex redaction reduces exposure of direct identifiers but
cannot guarantee complete anonymization. Users always review and consent before
external AI analysis.
"""

import re

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{3}\)?[\s.\-]?)\d{3}[\s.\-]?\d{4}(?!\d)")
_URL_RE = re.compile(r"\b(?:https?://|www\.)[^\s<>()]+", re.IGNORECASE)
_GOV_ID_RE = re.compile(r"\b(?:\d{3}-\d{2}-\d{4}|\d{4}\s\d{4}\s\d{4})\b")


def redact_pii_for_llm(text: str) -> tuple[str, list[str]]:
    """Replace common direct identifiers with neutral placeholders.

    Returns ``(redacted_text, redaction_notes)``.
    """
    notes: list[str] = []
    redacted = text

    redacted, n_emails = _EMAIL_RE.subn("[REDACTED_EMAIL]", redacted)
    if n_emails:
        notes.append(f"Redacted {n_emails} email address(es).")

    redacted, n_phones = _PHONE_RE.subn("[REDACTED_PHONE]", redacted)
    if n_phones:
        notes.append(f"Redacted {n_phones} phone number(s).")

    redacted, n_urls = _URL_RE.subn("[REDACTED_URL]", redacted)
    if n_urls:
        notes.append(f"Redacted {n_urls} URL(s).")

    redacted, n_ids = _GOV_ID_RE.subn("[REDACTED_ID]", redacted)
    if n_ids:
        notes.append(f"Redacted {n_ids} government-ID-like number(s).")

    return redacted, notes
