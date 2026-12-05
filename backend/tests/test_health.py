"""API integration tests: health, CORS, query, live SSE, feedback, benchmarks, uploads."""

import pymupdf


def test_health(client):
    body = client.get("/api/v1/health").json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_cors_allows_only_configured_origin(client):
    ok = client.get("/api/v1/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    bad = client.get("/api/v1/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in bad.headers


def test_models_are_labelled_mock(client):
    items = client.get("/api/v1/models").json()["items"]
    assert items and all(m["is_mock"] for m in items)


def test_query_round_trip_with_calculator_and_verification(client):
    created = client.post("/api/v1/query", json={"query": "What is 17 * 24 + 9?"}).json()
    assert created["execution_mode"] == "mock"
    assert created["task_category"] == "math"
    assert "417" in created["answer"]
    assert created["verification"]["status"] == "passed"
    assert "calculator" in created["tools_used"]
    assert created["cost_usd"] is not None and created["token_usage"] is not None

    execution_id = created["execution_id"]
    stored = client.get(f"/api/v1/executions/{execution_id}").json()
    assert stored["workflow"] == created["workflow"]
    listed = client.get("/api/v1/executions").json()
    assert execution_id in [item["execution_id"] for item in listed["items"]]

    stream = client.get(f"/api/v1/executions/{execution_id}/stream")
    assert stream.headers["content-type"].startswith("text/event-stream")
    assert "event: node_update" in stream.text
    assert "event: execution_completed" in stream.text


def test_live_async_query_returns_202_and_streams(client):
    res = client.post("/api/v1/query?live=true", json={"query": "What is 8 + 5?"})
    assert res.status_code == 202
    body = res.json()
    assert body["status"] == "queued"
    stream = client.get(f"/api/v1/executions/{body['execution_id']}/stream")
    assert "event: execution_completed" in stream.text
    final = client.get(f"/api/v1/executions/{body['execution_id']}").json()
    assert final["status"] == "completed"
    assert "13" in final["answer"]


def test_feedback_and_benchmark_endpoints_persist(client):
    execution = client.post("/api/v1/query", json={"query": "What is 2 + 2?"}).json()
    fb = client.post(
        f"/api/v1/executions/{execution['execution_id']}/feedback",
        json={"rating": 1, "known_correct": True, "comment": "Exact"},
    )
    assert fb.status_code == 200
    assert fb.json()["status"] == "recorded"

    run = client.post("/api/v1/benchmark/run", json={"dataset": "sample_queries"})
    assert run.status_code == 200
    run_data = run.json()
    assert run_data["provenance"] == "mock"
    assert len(run_data["metrics"]) == 3

    results = client.get("/api/v1/benchmark/results").json()
    assert len(results["runs"]) >= 1


def test_query_validation_uses_error_envelope(client):
    for payload in ({"query": "   "}, {"query": "x", "max_cost_usd": 999}):
        response = client.post("/api/v1/query", json=payload)
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "validation_error"


def test_unknown_execution_is_404(client):
    assert client.get("/api/v1/executions/nope").json()["error"]["code"] == "not_found"


def test_upload_and_pdf_rag_query(client):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "NeuroRoute routes queries dynamically using DAG optimization.")
    pdf_bytes = doc.tobytes()

    up = client.post("/api/v1/upload", files={"file": ("arch.pdf", pdf_bytes)})
    assert up.status_code == 201
    att = up.json()

    listed_uploads = client.get("/api/v1/uploads")
    assert listed_uploads.status_code == 200
    assert any(item["file_id"] == att["file_id"] for item in listed_uploads.json()["items"])

    q = client.post(
        "/api/v1/query",
        json={
            "query": "How does NeuroRoute route queries according to the attached document?",
            "attachments": [
                {"file_id": att["file_id"], "kind": "pdf", "filename": att["filename"]}
            ],
        },
    ).json()
    assert q["task_category"] == "document_qa"
    assert "rag_engine" in q["tools_used"]
    assert len(q["citations"]) >= 1
    assert "DAG optimization" in q["citations"][0]["snippet"]


def test_upload_validation(client):
    def post(name, data):
        return client.post("/api/v1/upload", files={"file": (name, data)})

    good = post("../../notes.pdf", b"%PDF-1.7 test")
    assert good.status_code == 201
    assert good.json()["filename"] == "notes.pdf"
    assert post("script.exe", b"MZ").status_code == 415
    assert post("fake.pdf", b"not a pdf").status_code == 415
    assert post("big.pdf", b"%PDF-" + b"0" * (1024 * 1024)).status_code == 413


def test_fault_injection_triggers_escalation_and_stats_update(client):
    fault = client.post("/api/v1/models/mock-small/fault-once")
    assert fault.status_code == 200 and fault.json()["fault_armed"] is True

    res = client.post(
        "/api/v1/query",
        json={"query": "What is the capital of India?", "max_escalations": 1},
    ).json()
    assert res["status"] == "completed"
    assert res["escalation_count"] == 1
    assert "mock-large" in res["models_used"]

    # Restore availability after simulated fault marked mock-small unavailable.
    restored = client.post("/api/v1/models/mock-small/availability", json={"available": True})
    assert restored.status_code == 200 and restored.json()["available"] is True

    stats = client.get("/api/v1/executions/stats")
    assert stats.status_code == 200
    assert stats.json()["total_executions"] >= 1
    assert stats.json()["escalated_executions"] >= 1
