"""Upload validation: extension allow-list plus file signature check.

A signature check does not prove a file is safe; parsers must still apply limits.
"""

from pathlib import PurePosixPath

from app.core.constants import AttachmentKind
from app.core.exceptions import InvalidUploadError

_RULES: dict[str, tuple[AttachmentKind, tuple[bytes, ...]]] = {
    ".pdf": (AttachmentKind.PDF, (b"%PDF-",)),
    ".png": (AttachmentKind.IMAGE, (b"\x89PNG\r\n\x1a\n",)),
    ".jpg": (AttachmentKind.IMAGE, (b"\xff\xd8\xff",)),
    ".jpeg": (AttachmentKind.IMAGE, (b"\xff\xd8\xff",)),
    ".webp": (AttachmentKind.IMAGE, (b"RIFF",)),
}


def safe_filename(name: str) -> str:
    """Display-only name. Files are stored under a generated ID, never this value."""
    base = PurePosixPath(name.replace("\\", "/")).name
    return "".join(c for c in base if c.isprintable())[:255] or "upload"


def validate_upload(filename: str, content: bytes) -> tuple[AttachmentKind, str]:
    suffix = PurePosixPath(filename).suffix.lower()
    if suffix not in _RULES:
        raise InvalidUploadError(f"Unsupported file type. Allowed: {', '.join(_RULES)}")
    kind, signatures = _RULES[suffix]
    matches = content.startswith(signatures)
    if suffix == ".webp":
        matches = matches and content[8:12] == b"WEBP"
    if not matches:
        raise InvalidUploadError("File content does not match its extension.")
    return kind, suffix
