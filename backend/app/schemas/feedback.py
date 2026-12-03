"""User feedback contract. Mirrors frontend/src/types/execution.ts."""

from pydantic import BaseModel, ConfigDict, Field


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: int = Field(ge=-1, le=1)
    # Set only when the user actually knows whether the answer is right.
    known_correct: bool | None = None
    comment: str | None = Field(None, max_length=2000)
