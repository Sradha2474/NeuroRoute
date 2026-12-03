"""Evidence-based verification. Never asks a model how confident it feels."""

from app.core.exceptions import NotImplementedFeatureError
from app.schemas.execution import Citation, VerificationReport


def verify_answer(query: str, answer: str, citations: list[Citation]) -> VerificationReport:
    """TODO(Phase 4): deterministic checks (arithmetic recompute, citation support,
    format constraints), then an optional independent verifier model."""
    raise NotImplementedFeatureError("Verification engine", phase=4)
