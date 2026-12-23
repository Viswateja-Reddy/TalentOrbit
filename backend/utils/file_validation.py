"""Strict PDF and DOCX upload validation and safe filename handling."""

import io
from pathlib import Path
import re
import uuid
import zipfile

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"

PDF_CONTENT_TYPES = {"application/pdf", "application/x-pdf", "application/octet-stream"}
DOCX_CONTENT_TYPES = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/zip",
    "application/octet-stream",
}

MAX_DOCX_ENTRIES = 200
MAX_DOCX_UNCOMPRESSED_BYTES = 25 * 1024 * 1024  # 25 MB zip-bomb guard
_MACRO_INDICATORS = ("vbaproject.bin", "vbadata.xml")
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._\- ]+")


class FileValidationError(Exception):
    """Raised when an uploaded resume fails validation."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def sanitize_display_filename(filename: str | None) -> str:
    """Strip directory components and unsafe characters from user-supplied filenames."""
    base = Path(filename or "resume").name
    cleaned = _SAFE_NAME_RE.sub("_", base).strip()
    return (cleaned or "resume")[:200]


def generate_storage_filename(extension: str) -> str:
    """Generate a non-guessable UUID storage filename with no user input."""
    ext = extension.lower().lstrip(".")
    return f"{uuid.uuid4().hex}.{ext}"


def validate_resume_upload(
    *,
    filename: str | None,
    content_type: str | None,
    data: bytes,
    max_bytes: int,
    allowed_extensions: set[str],
) -> tuple[str, str]:
    """Validate extension, size, content type, magic header, and container safety.

    Returns ``(display_filename, file_type)``.
    """
    display_name = sanitize_display_filename(filename)
    ext = Path(display_name).suffix.lower().lstrip(".")

    if not ext or ext not in allowed_extensions:
        raise FileValidationError(
            "Unsupported file format. Please upload a PDF or DOCX file.",
            status_code=415,
        )

    if len(data) == 0:
        raise FileValidationError("The uploaded file is empty.", status_code=400)

    if len(data) > max_bytes:
        limit_mb = max_bytes // (1024 * 1024)
        raise FileValidationError(
            f"File exceeds the maximum allowed size of {limit_mb} MB.",
            status_code=413,
        )

    ctype = (content_type or "").split(";", 1)[0].strip().lower()

    if ext == "pdf":
        if ctype and ctype not in PDF_CONTENT_TYPES:
            raise FileValidationError(
                "File content type does not match PDF format.",
                status_code=415,
            )
        if not data[:1024].lstrip().startswith(PDF_MAGIC):
            raise FileValidationError(
                "File content does not appear to be a valid PDF document.",
                status_code=400,
            )
        return display_name, "pdf"

    if ext == "docx":
        if ctype and ctype not in DOCX_CONTENT_TYPES:
            raise FileValidationError(
                "File content type does not match DOCX format.",
                status_code=415,
            )
        if not data.startswith(ZIP_MAGIC):
            raise FileValidationError(
                "File content does not appear to be a valid DOCX document.",
                status_code=400,
            )
        _validate_docx_archive(data)
        return display_name, "docx"

    raise FileValidationError("Unsupported file format.", status_code=415)


def _validate_docx_archive(data: bytes) -> None:
    """Guard against corrupted DOCX files, macro-enabled docs, and zip bombs."""
    try:
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            infos = zf.infolist()
            if len(infos) > MAX_DOCX_ENTRIES:
                raise FileValidationError(
                    "DOCX document contains too many internal entries.",
                    status_code=400,
                )
            names_lower = {info.filename.lower() for info in infos}
            if "word/document.xml" not in names_lower:
                raise FileValidationError(
                    "DOCX archive is missing required document content.",
                    status_code=400,
                )
            if any(any(ind in n for ind in _MACRO_INDICATORS) for n in names_lower):
                raise FileValidationError(
                    "Macro-enabled Word documents are not permitted.",
                    status_code=400,
                )
            total_uncompressed = sum(info.file_size for info in infos)
            if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                raise FileValidationError(
                    "DOCX document expands beyond the permitted safety limit.",
                    status_code=400,
                )
    except FileValidationError:
        raise
    except (zipfile.BadZipFile, OSError, ValueError) as exc:
        raise FileValidationError(
            "The uploaded DOCX file appears to be corrupted.",
            status_code=400,
        ) from exc
