"""API smoke tests: health, CORS, mock execution, history, stream, uploads, 501s."""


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


def test_mock_execution_round_trip(client):
    created = client.post("/api/v1/query", json={"query": "What is 2 + 2?"}).json()
    assert created["execution_mode"] == "mock"
    assert created["answer"].startswith("[MOCK]")
    assert created["verification"]["status"] == "not_run"
    assert created["cost_usd"] is None and created["token_usage"] is None

    execution_id = created["execution_id"]
    stored = client.get(f"/api/v1/executions/{execution_id}").json()
    assert stored["workflow"] == created["workflow"]
    listed = client.get("/api/v1/executions").json()
    assert execution_id in [item["execution_id"] for item in listed["items"]]

    stream = client.get(f"/api/v1/executions/{execution_id}/stream")
    assert stream.headers["content-type"].startswith("text/event-stream")
    assert stream.text.count("event: node_update") == 2
    assert "event: execution_completed" in stream.text


def test_query_validation_uses_error_envelope(client):
    for payload in ({"query": "   "}, {"query": "x", "max_cost_usd": 999}):
        response = client.post("/api/v1/query", json=payload)
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "validation_error"


def test_unknown_execution_is_404(client):
    assert client.get("/api/v1/executions/nope").json()["error"]["code"] == "not_found"


def test_unimplemented_endpoints_return_501(client):
    run = client.post("/api/v1/benchmark/run", json={})
    assert run.status_code == 501
    assert run.json()["error"]["code"] == "not_implemented"
    execution = client.post("/api/v1/query", json={"query": "hi"}).json()
    feedback = client.post(
        f"/api/v1/executions/{execution['execution_id']}/feedback", json={"rating": 1}
    )
    assert feedback.status_code == 501
    assert client.get("/api/v1/benchmark/results").json() == {"runs": []}


def test_upload_validation(client):
    def post(name, data):
        return client.post("/api/v1/upload", files={"file": (name, data)})

    good = post("../../notes.pdf", b"%PDF-1.7 test")
    assert good.status_code == 201
    assert good.json()["filename"] == "notes.pdf"
    assert post("script.exe", b"MZ").status_code == 415
    assert post("fake.pdf", b"not a pdf").status_code == 415
    assert post("big.pdf", b"%PDF-" + b"0" * (1024 * 1024)).status_code == 413
