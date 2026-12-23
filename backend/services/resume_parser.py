"""Local PDF and DOCX resume text extraction (runs outside the async event loop)."""

import asyncio
import io

from docx import Document
import pymupdf

from core.config import settings
from utils.text_cleaner import clean_resume_text

SCANNED_PDF_ERROR = (
    "This resume appears to be image-based. Please upload a text-based PDF or DOCX file."
)


class ResumeParseError(Exception):
    """Raised when resume text cannot be safely or usefully extracted."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _extract_pdf_sync(data: bytes) -> tuple[str, list[str]]:
    warnings: list[str] = []
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise ResumeParseError("The uploaded PDF file appears to be corrupted.") from exc

    try:
        if doc.is_encrypted:
            raise ResumeParseError(
                "Password-protected or encrypted PDF files are not supported."
            )
        if doc.page_count == 0:
            raise ResumeParseError("The uploaded PDF contains no pages.")
        if doc.page_count > settings.RESUME_MAX_PAGES:
            raise ResumeParseError(
                f"PDF exceeds the maximum limit of {settings.RESUME_MAX_PAGES} pages."
            )

        pages_text: list[str] = []
        for page in doc:
            # Reading-order block sorting handles basic multi-column layouts cleanly
            blocks = page.get_text("blocks", sort=True)
            block_texts = [b[4].strip() for b in blocks if len(b) > 4 and isinstance(b[4], str) and b[4].strip()]
            if block_texts:
                pages_text.append("\n".join(block_texts))

        raw = "\n\n".join(pages_text)
        cleaned = clean_resume_text(raw)
        if not cleaned or len(cleaned) < 20:
            raise ResumeParseError(SCANNED_PDF_ERROR)

        if len(cleaned) > settings.RESUME_MAX_CHARACTERS:
            raise ResumeParseError(
                f"Extracted resume text exceeds the {settings.RESUME_MAX_CHARACTERS:,}-character limit. Please upload a more concise resume."
            )

        return cleaned, warnings
    finally:
        doc.close()


def _extract_docx_sync(data: bytes) -> tuple[str, list[str]]:
    warnings: list[str] = []
    try:
        doc = Document(io.BytesIO(data))
    except Exception as exc:
        raise ResumeParseError("The uploaded DOCX file appears to be corrupted.") from exc

    parts: list[str] = []
    for paragraph in doc.paragraphs:
        if paragraph.text and paragraph.text.strip():
            parts.append(paragraph.text.strip())

    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
            if row_cells:
                parts.append(" | ".join(row_cells))

    cleaned = clean_resume_text("\n".join(parts))
    if not cleaned or len(cleaned) < 20:
        raise ResumeParseError(
            "No usable text could be extracted from this DOCX document."
        )

    if len(cleaned) > settings.RESUME_MAX_CHARACTERS:
        raise ResumeParseError(
            f"Extracted resume text exceeds the {settings.RESUME_MAX_CHARACTERS:,}-character limit. Please upload a more concise resume."
        )

    return cleaned, warnings


async def extract_resume_text(data: bytes, file_type: str) -> tuple[str, list[str]]:
    """Extract and clean text from PDF or DOCX bytes off the event loop."""
    if file_type == "pdf":
        return await asyncio.to_thread(_extract_pdf_sync, data)
    if file_type == "docx":
        return await asyncio.to_thread(_extract_docx_sync, data)
    raise ResumeParseError("Unsupported resume file type.", status_code=415)
