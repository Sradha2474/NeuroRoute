"""Stores user feedback for the learning engine."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.db import repositories
from app.schemas.feedback import FeedbackRequest


def submit_feedback(session: Session, execution_id: str, feedback: FeedbackRequest) -> dict:
    """Persist feedback to SQLite. Learning engine ignores mock executions automatically."""
    repositories.save_feedback(session, execution_id, feedback)
    return {"status": "recorded", "execution_id": execution_id, "rating": feedback.rating}
