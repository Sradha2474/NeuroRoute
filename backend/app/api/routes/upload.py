"""POST /upload."""

from fastapi import APIRouter, Depends, File, UploadFile

from app.core.config import Settings, get_settings
from app.schemas.query import UploadResponse
from app.services.document_service import store_upload

router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadResponse, status_code=201)
async def upload(
    file: UploadFile = File(...), settings: Settings = Depends(get_settings)
) -> UploadResponse:
    return await store_upload(file, settings)
