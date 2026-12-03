"""Validated storage of uploads. Content is not parsed or indexed yet (Phase 4)."""

from uuid import uuid4

from fastapi import UploadFile

from app.core.config import Settings
from app.core.exceptions import UploadTooLargeError
from app.schemas.query import UploadResponse
from app.utils.validators import safe_filename, validate_upload


async def store_upload(file: UploadFile, settings: Settings) -> UploadResponse:
    limit = settings.max_upload_mb * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise UploadTooLargeError(f"File exceeds the {settings.max_upload_mb} MB limit.")
    filename = safe_filename(file.filename or "upload")
    kind, suffix = validate_upload(filename, content)
    file_id = uuid4().hex
    directory = settings.resolve_path(settings.upload_dir)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{file_id}{suffix}").write_bytes(content)
    return UploadResponse(file_id=file_id, kind=kind, filename=filename, size_bytes=len(content))
