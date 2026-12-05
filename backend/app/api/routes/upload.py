"""POST /upload and GET /uploads for the persistent Knowledge Base."""

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.database import get_session
from app.schemas.query import UploadResponse
from app.services.document_service import list_stored_uploads, store_upload

router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadResponse, status_code=201)
async def upload(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
    session: Session = Depends(get_session),
) -> UploadResponse:
    return await store_upload(file, settings, session=session)


@router.get("/uploads")
def list_uploads(
    settings: Settings = Depends(get_settings),
    session: Session = Depends(get_session),
) -> dict:
    return {"items": list_stored_uploads(settings, session)}
