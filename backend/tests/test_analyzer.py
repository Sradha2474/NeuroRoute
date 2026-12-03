"""Input analyzer tests."""

import pytest

from app.core.exceptions import NotImplementedFeatureError
from app.engine.input_analyzer import analyze_input
from app.schemas.query import QueryRequest


def test_placeholder_fails_loudly():
    with pytest.raises(NotImplementedFeatureError):
        analyze_input(QueryRequest(query="hello"))


@pytest.mark.skip(reason="Phase 1: input analyzer not implemented")
def test_detects_math_documents_and_images(): ...
