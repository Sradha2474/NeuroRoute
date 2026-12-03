"""Escalation engine tests."""

import pytest

from app.core.exceptions import NotImplementedFeatureError
from app.engine.escalation_engine import decide


def test_placeholder_fails_loudly():
    with pytest.raises(NotImplementedFeatureError):
        decide(None, None, None, 0)


@pytest.mark.skip(reason="Phase 4: escalation engine not implemented")
def test_stops_at_max_attempts(): ...
