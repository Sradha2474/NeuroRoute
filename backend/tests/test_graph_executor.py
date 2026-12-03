"""Graph executor tests."""

import asyncio

import pytest

from app.core.exceptions import NotImplementedFeatureError
from app.engine.graph_executor import GraphExecutor


def test_placeholder_fails_loudly():
    with pytest.raises(NotImplementedFeatureError):
        asyncio.run(GraphExecutor().execute(None, None))


@pytest.mark.skip(reason="Phase 3: graph executor not implemented")
def test_runs_independent_nodes_in_parallel_and_respects_dependencies(): ...
