"""Learning engine and RAG retrieval unit tests."""

import asyncio
from datetime import UTC, datetime

import pytest

from app.core.constants import ExecutionMode, ExecutionStatus, TaskCategory, VerificationStatus
from app.db.models import ExecutionRecord
from app.engine.complexity_estimator import estimate_complexity
from app.engine.input_analyzer import analyze_input
from app.engine.learning_engine import (
    compute_stats_from_records,
    get_learning_summary,
    get_stats,
    predict_learned_complexity,
)
from app.engine.response_cache import lookup_verified_cache
from app.schemas.query import QueryRequest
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
                                    "NeuroRoute enforces a maximum escalation limit of 3 attempts."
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


def test_verified_cache_hits_only_live_verified_runs(client):
    from app.db.database import SessionLocal
    from app.schemas.execution import ExecutionResponse, VerificationReport

    with SessionLocal() as session:
        cached_resp = ExecutionResponse(
            execution_id="c" * 32,
            execution_mode=ExecutionMode.LIVE,
            status=ExecutionStatus.COMPLETED,
            query="What is the capital of France?",
            optimization_mode="balanced",
            answer="Paris.",
            verification=VerificationReport(status=VerificationStatus.PASSED),
            created_at=datetime.now(UTC),
        )
        session.add(
            ExecutionRecord(
                execution_id="c" * 32,
                created_at=datetime.now(UTC),
                execution_mode=ExecutionMode.LIVE,
                status=ExecutionStatus.COMPLETED,
                query_text="What is the capital of France?",
                optimization_mode="balanced",
                task_category=TaskCategory.GENERAL_KNOWLEDGE,
                workflow_signature="small_llm>verification",
                verification_status=VerificationStatus.PASSED,
                latency_ms=80.0,
                cost_usd=0.0002,
                escalation_count=0,
                response_json=cached_resp.model_dump(mode="json"),
            )
        )
        session.commit()

        hit = lookup_verified_cache(session, "  what is the capital of france? ", "balanced")
        assert hit is not None and hit.answer == "Paris."
        miss = lookup_verified_cache(session, "What is the capital of France?", "high_accuracy")
        assert miss is None


def test_scikit_learn_complexity_classifier_activates_with_verified_live_runs(client):
    from app.db.database import SessionLocal

    with SessionLocal() as session:
        for i in range(6):
            session.add(
                ExecutionRecord(
                    execution_id=f"s{i:031d}",
                    created_at=datetime.now(UTC),
                    execution_mode=ExecutionMode.LIVE,
                    status=ExecutionStatus.COMPLETED,
                    query_text=f"What is the capital city number {i}?",
                    optimization_mode="balanced",
                    task_category=TaskCategory.GENERAL_KNOWLEDGE,
                    workflow_signature="small_llm>verification",
                    verification_status=VerificationStatus.PASSED,
                    latency_ms=80.0,
                    cost_usd=0.0001,
                    escalation_count=0,
                    response_json={},
                )
            )
            session.add(
                ExecutionRecord(
                    execution_id=f"l{i:031d}",
                    created_at=datetime.now(UTC),
                    execution_mode=ExecutionMode.LIVE,
                    status=ExecutionStatus.COMPLETED,
                    query_text=f"Compare distributed system trade-offs and design plan {i}",
                    optimization_mode="balanced",
                    task_category=TaskCategory.COMPLEX_REASONING,
                    workflow_signature="large_llm>verification",
                    verification_status=VerificationStatus.PASSED,
                    latency_ms=420.0,
                    cost_usd=0.001,
                    escalation_count=0,
                    response_json={},
                )
            )
        session.commit()

        summary = get_learning_summary(session=session)
        assert summary["router_mode"] == "scikit_learn"
        assert summary["live_verified_samples"] >= 12

        prob_hard = predict_learned_complexity(
            "Compare distributed system trade-offs", session=session
        )
        prob_easy = predict_learned_complexity("What is the capital city?", session=session)
        assert prob_hard is not None and prob_easy is not None
        assert prob_hard > prob_easy

        req_hard = QueryRequest(query="Compare distributed system trade-offs")
        est = estimate_complexity(req_hard.query, analyze_input(req_hard), learned_prob=prob_hard)
        assert any(r.startswith("learned_sklearn:") for r in est.reasons)

    resp = client.get("/api/v1/executions/learning")
    assert resp.status_code == 200
    assert resp.json()["router_mode"] == "scikit_learn"
