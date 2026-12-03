"""Calculator tests."""

import asyncio

import pytest

from app.core.exceptions import NotImplementedFeatureError
from app.tools.calculator import Calculator


def test_placeholder_fails_loudly():
    with pytest.raises(NotImplementedFeatureError):
        asyncio.run(Calculator().run({"expression": "1+1"}))


@pytest.mark.skip(reason="Phase 3: calculator not implemented")
def test_rejects_names_calls_and_huge_exponents(): ...
