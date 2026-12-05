"""PDF text extraction with page numbers using PyMuPDF."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pymupdf

from app.core.config import Settings, get_settings
from app.tools.base import Tool, ToolResult

MAX_PDF_PAGES = 50
MAX_PDF_CHARS = 200_000


def find_uploaded_file(upload_dir: Path, file_id: str) -> Path | None:
    """Locate a stored upload by its 32-hex ID regardless of extension."""
    if not upload_dir.exists():
        return None
    matches = sorted(upload_dir.glob(f"{file_id}.*"))
    return matches[0] if matches else None


def extract_pdf_pages(path: Path) -> list[dict[str, Any]]:
    """Extract per-page text up to bounded page and character limits."""
    pages: list[dict[str, Any]] = []
    total_chars = 0
    with pymupdf.open(path) as doc:
        for index in range(min(len(doc), MAX_PDF_PAGES)):
            text = doc[index].get_text("text").strip()
            if not text:
                continue
            remaining = MAX_PDF_CHARS - total_chars
            if remaining <= 0:
                break
            clipped = text[:remaining]
            total_chars += len(clipped)
            pages.append({"page": index + 1, "text": clipped})
    return pages


class PdfReader(Tool):
    tool_id = "pdf_reader"

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings

    async def run(self, payload: dict[str, Any]) -> ToolResult:
        file_id = str(payload.get("file_id", "")).strip()
        filename = str(payload.get("filename") or f"{file_id}.pdf")
        if not file_id:
            return ToolResult(ok=False, error="Missing file_id for PDF extraction.")
        settings = self._settings or get_settings()
        path = find_uploaded_file(settings.resolve_path(settings.upload_dir), file_id)
        if path is None:
            return ToolResult(ok=False, error=f"Uploaded PDF '{file_id}' was not found.")
        try:
            pages = extract_pdf_pages(path)
        except Exception as exc:
            return ToolResult(ok=False, error=f"Failed to read PDF: {exc}")
        return ToolResult(
            ok=True,
            output={"file_id": file_id, "filename": filename, "pages": pages},
            metadata={"page_count": len(pages)},
        )
