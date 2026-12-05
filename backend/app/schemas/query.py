"""Query request contract. Mirrors frontend/src/types/execution.ts."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.constants import (
    MAX_ATTACHMENTS,
    MAX_COST_USD_CEILING,
    MAX_ESCALATIONS_CEILING,
    MAX_QUERY_CHARS,
    MAX_TIMEOUT_SECONDS,
    AttachmentKind,
    OptimizationMode,
)


class AttachmentRef(BaseModel):
    file_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    kind: AttachmentKind
    filename: str = Field(max_length=255)


class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=MAX_QUERY_CHARS)
    attachments: list[AttachmentRef] = Field(default_factory=list, max_length=MAX_ATTACHMENTS)
    optimization_mode: OptimizationMode = OptimizationMode.BALANCED
    # None means "use the server default".
    max_cost_usd: float | None = Field(None, gt=0, le=MAX_COST_USD_CEILING)
    timeout_seconds: int | None = Field(None, gt=0, le=MAX_TIMEOUT_SECONDS)
    max_escalations: int | None = Field(None, ge=0, le=MAX_ESCALATIONS_CEILING)
    conversation_context: str | None = Field(None, max_length=4000)

    @field_validator("query")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("query must not be blank")
        return value.strip()


class UploadResponse(BaseModel):
    file_id: str
    kind: AttachmentKind
    filename: str
    size_bytes: int
