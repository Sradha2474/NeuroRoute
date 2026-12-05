"""Chunking and TF-IDF similarity retrieval with page citations."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import Settings, get_settings
from app.tools.base import Tool, ToolResult
from app.tools.pdf_reader import PdfReader

CHUNK_SIZE = 420
CHUNK_OVERLAP = 80
TOP_K = 4


@dataclass(frozen=True)
class DocumentChunk:
    source_id: str
    filename: str
    page: int | None
    text: str


def chunk_pages(source_id: str, filename: str, pages: list[dict[str, Any]]) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []
    for page_info in pages:
        page_num = page_info.get("page")
        text = re.sub(r"\s+", " ", str(page_info.get("text", ""))).strip()
        if not text:
            continue
        start = 0
        while start < len(text):
            end = min(len(text), start + CHUNK_SIZE)
            snippet = text[start:end].strip()
            if snippet:
                chunks.append(
                    DocumentChunk(
                        source_id=source_id,
                        filename=filename,
                        page=int(page_num) if page_num is not None else None,
                        text=snippet,
                    )
                )
            if end >= len(text):
                break
            start = max(end - CHUNK_OVERLAP, start + 1)
    return chunks


def rank_chunks(query: str, chunks: list[DocumentChunk], top_k: int = TOP_K) -> list[DocumentChunk]:
    if not chunks:
        return []
    if len(chunks) <= top_k:
        return chunks
    corpus = [c.text for c in chunks]
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform([query, *corpus])
        scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        ranked_idx = sorted(range(len(chunks)), key=lambda i: float(scores[i]), reverse=True)
        return [chunks[i] for i in ranked_idx[:top_k]]
    except ValueError:
        query_terms = set(re.findall(r"\w+", query.lower()))
        ranked_idx = sorted(
            range(len(chunks)),
            key=lambda i: len(query_terms & set(re.findall(r"\w+", chunks[i].text.lower()))),
            reverse=True,
        )
        return [chunks[i] for i in ranked_idx[:top_k]]


class RagEngine(Tool):
    tool_id = "rag_engine"

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings
        self._pdf_reader = PdfReader(settings=settings)

    async def run(self, payload: dict[str, Any]) -> ToolResult:
        query = str(payload.get("query", "")).strip()
        attachments = payload.get("attachments") or []
        settings = self._settings or get_settings()
        all_chunks: list[DocumentChunk] = []

        # Allow pre-supplied text/pages (for tests or direct calls) as well as uploaded PDFs.
        for doc in payload.get("documents") or []:
            all_chunks.extend(
                chunk_pages(
                    str(doc.get("source_id", "doc")),
                    str(doc.get("filename", "document.pdf")),
                    list(doc.get("pages", [])),
                )
            )

        pdf_reader = PdfReader(settings=settings)
        errors: list[str] = []
        for att in attachments:
            if str(att.get("kind")) != "pdf":
                continue
            res = await pdf_reader.run(
                {"file_id": att.get("file_id", ""), "filename": att.get("filename", "")}
            )
            if not res.ok:
                errors.append(res.error or "PDF extraction error")
                continue
            out = res.output or {}
            all_chunks.extend(
                chunk_pages(
                    str(out.get("file_id", "")),
                    str(out.get("filename", "document.pdf")),
                    list(out.get("pages", [])),
                )
            )

        if not all_chunks:
            msg = "; ".join(errors) if errors else "No readable PDF content available."
            return ToolResult(ok=False, error=msg)

        top = rank_chunks(query, all_chunks, top_k=int(payload.get("top_k", TOP_K)))
        citations = [
            {
                "source_id": chunk.source_id,
                "filename": chunk.filename,
                "page": chunk.page,
                "snippet": chunk.text,
            }
            for chunk in top
        ]
        return ToolResult(
            ok=True,
            output={"citations": citations, "total_chunks": len(all_chunks)},
            metadata={"chunk_count": len(all_chunks), "returned": len(citations)},
        )
