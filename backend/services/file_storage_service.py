"""Private local filesystem storage helper for uploaded resume documents."""

from pathlib import Path

import aiofiles

from core.config import settings
from utils.file_validation import generate_storage_filename


def get_storage_root() -> Path:
    root = settings.resume_storage_path
    root.mkdir(parents=True, exist_ok=True)
    return root


async def save_private_resume_file(data: bytes, extension: str) -> str:
    """Save file bytes under a safe UUID filename and return the relative filename only."""
    root = get_storage_root()
    storage_name = generate_storage_filename(extension)
    target = (root / storage_name).resolve()
    if target.parent != root:
        raise ValueError("Invalid storage target path.")

    async with aiofiles.open(target, "wb") as handle:
        await handle.write(data)
    return storage_name


def resolve_stored_file(storage_name: str) -> Path:
    """Resolve a stored resume filename safely inside the private resume directory."""
    root = get_storage_root()
    candidate = (root / Path(storage_name).name).resolve()
    if candidate.parent != root:
        raise ValueError("Invalid resume storage path.")
    return candidate


def delete_private_resume_file(storage_name: str) -> bool:
    """Delete a stored resume file if present. Returns True if removed or already absent."""
    try:
        target = resolve_stored_file(storage_name)
        if target.exists():
            target.unlink()
        return True
    except OSError:
        return False
