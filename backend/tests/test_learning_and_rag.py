"""Learning engine and RAG retrieval unit tests."""

import asyncio
from datetime import UTC, datetime

import pytest

from app.core.constants import ExecutionMode, ExecutionStatus, TaskCategory, VerificationStatus
from app.db.models import ExecutionRecord
from app.engine.learning_engine import compute_stats_from_records, get_stats
from app.tools.rag_engine import RagEngine


def test_learning_engine_ignores_mock_runs_in_db(client):
    from app.db.database import SessionLocal

    # Seed one mock and one live verified execution directly in test DB.
    with SessionLocal() as session:
        session.add(
            ExecutionRecord(
                execution_id="m" * 32,
                created_at=datetime.now(UTC),
                execution_mode=ExecutionMode.MOCK,
                status=ExecutionStatus.COMPLETED,
                query_text="q1",
                optimization_mode="balanced",
                task_category=TaskCategory.MATH,
                workflow_signature="calculator>small_llm>verification",
                verification_status=VerificationStatus.PASSED,
                known_correct=True,
                latency_ms=10.0,
                cost_usd=0.001,
                escalation_count=0,
                response_json={},
            )
        )
        session.add(
            ExecutionRecord(
                execution_id="l" * 32,
                created_at=datetime.now(UTC),
                execution_mode=ExecutionMode.LIVE,
                status=ExecutionStatus.COMPLETED,
                query_text="q2",
                optimization_mode="balanced",
                task_category=TaskCategory.MATH,
                workflow_signature="calculator>small_llm>verification",
                verification_status=VerificationStatus.PASSED,
                known_correct=True,
                latency_ms=120.0,
                cost_usd=0.002,
                escalation_count=0,
                response_json={},
            )
        )
        session.commit()

        stats = get_stats(TaskCategory.MATH, "calculator>small_llm>verification", session=session)
        assert stats.samples == 1
        assert stats.ewma_latency_ms == 120.0
        assert stats.success_rate == pytest.approx(2 / 3, abs=1e-4)


def test_compute_stats_never_treats_unverified_as_success():
    unverified = ExecutionRecord(
        execution_id="u" * 32,
        created_at=datetime.now(UTC),
        execution_mode=ExecutionMode.LIVE,
        status=ExecutionStatus.COMPLETED,
        query_text="q",
        optimization_mode="balanced",
        task_category=TaskCategory.GENERAL_KNOWLEDGE,
        workflow_signature="small_llm",
        verification_status=VerificationStatus.NOT_RUN,
        known_correct=None,
        latency_ms=50.0,
        cost_usd=0.001,
        escalation_count=0,
        response_json={},
    )
    stats = compute_stats_from_records([unverified])
    assert stats.samples == 1
    assert stats.success_rate is None


def test_rag_ranks_relevant_chunks_highest():
    res = asyncio.run(
        RagEngine().run(
            {
                "query": "What is the maximum escalation limit?",
                "top_k": 1,
                "documents": [
                    {
                        "source_id": "doc1",
                        "filename": "guide.pdf",
                        "pages": [
                            {"page": 1, "text": "Bananas and apples are healthy fruits."},
                            {
                                "page": 2,
                                "text": (
                                    "NeuroRoute enforces a maximum escalation limit "
                                    "of 3 attempts."
                                ),
                            },
                        ],
                    }
                ],
            }
        )
    )
    assert res.ok
    assert res.output["citations"][0]["page"] == 2
    assert "escalation limit" in res.output["citations"][0]["snippet"]
