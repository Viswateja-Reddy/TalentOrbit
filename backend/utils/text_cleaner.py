"""Resume text normalization preserving technical skill tokens and punctuation."""

import re

# Preserve symbols like +, #, ., /, -, %, :, (, ) while stripping control chars
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MULTI_SPACE_RE = re.compile(r"[ \t\u00a0]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def clean_resume_text(raw_text: str) -> str:
    """Normalize line breaks and whitespace without removing technical symbols."""
    if not raw_text:
        return ""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL_CHARS_RE.sub(" ", text)

    cleaned_lines: list[str] = []
    for line in text.split("\n"):
        collapsed = _MULTI_SPACE_RE.sub(" ", line).strip()
        cleaned_lines.append(collapsed)

    joined = "\n".join(cleaned_lines)
    joined = _MULTI_NEWLINE_RE.sub("\n\n", joined)
    return joined.strip()
