"""Validated storage and persistent registry of uploaded documents and images."""

from __future__ import annotations

from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import UploadTooLargeError
from app.db import repositories
from app.schemas.query import UploadResponse
from app.tools.pdf_reader import find_uploaded_file
from app.utils.validators import safe_filename, validate_upload


async def store_upload(
    file: UploadFile, settings: Settings, session: Session | None = None
) -> UploadResponse:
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
    response = UploadResponse(
        file_id=file_id, kind=kind, filename=filename, size_bytes=len(content)
    )
    if session is not None:
        repositories.save_upload_record(session, response)
    return response


def list_stored_uploads(
    settings: Settings, session: Session, limit: int = 20
) -> list[UploadResponse]:
    upload_dir = settings.resolve_path(settings.upload_dir)
    records = repositories.list_upload_records(session, limit=limit)
    return [r for r in records if find_uploaded_file(upload_dir, r.file_id) is not None]
