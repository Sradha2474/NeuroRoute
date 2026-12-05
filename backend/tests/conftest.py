"""Isolated database and upload directory for every test run."""

import os
import tempfile

import pytest

_TMP = tempfile.mkdtemp(prefix="neuroroute-test-")
# Must be set before any app module reads settings.
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["UPLOAD_DIR"] = f"{_TMP}/uploads"
os.environ["ENABLE_MOCK_EXECUTION"] = "true"
os.environ["MAX_UPLOAD_MB"] = "1"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"
# Ensure tests run deterministically with mock providers regardless of local .env keys.
os.environ["LLM_API_KEY"] = ""
os.environ["SMALL_LLM_API_KEY"] = ""
os.environ["LARGE_LLM_API_KEY"] = ""
os.environ["VISION_LLM_API_KEY"] = ""


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
