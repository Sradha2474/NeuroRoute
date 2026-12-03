# NeuroRoute AI

Self-optimizing AI inference architecture — SpectoV National Hackathon 2026,
AI track, problem SNH-AI-02.

NeuroRoute will build a task-specific computational graph for each request, execute it
within a cost/time budget, verify the result and escalate only when needed.

> **Status: Phase 0 (foundation).** No AI model is called. `POST /query` returns a
> clearly labelled **mock** execution. Routing, tools, verification, learning and
> benchmarking are not implemented yet.

## Requirements

- Python 3.11+
- Node.js 22.12+ and npm

## Setup

macOS / Linux:

```bash
./scripts/setup.sh
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

## Run (two terminals)

macOS / Linux:

```bash
./scripts/run_backend.sh     # http://127.0.0.1:8000  (API docs at /docs)
./scripts/run_frontend.sh    # http://localhost:5173
```

Windows:

```powershell
cd backend;  .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
cd frontend; npm run dev
```

## Test

```bash
cd backend && .venv/bin/python -m pytest      # Windows: .\.venv\Scripts\python.exe -m pytest
cd backend && .venv/bin/python -m ruff check .
cd frontend && npm test && npm run build
python3 evaluation/benchmark.py               # validates fixtures; exits 2 by design
```

Skipped tests mark behaviour that is not implemented yet.

## Environment variables

`backend/.env` (template: `backend/.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | Environment name |
| `LOG_LEVEL` | `INFO` | Log level |
| `DATABASE_URL` | `sqlite:///data/neuroroute.db` | Execution log database |
| `UPLOAD_DIR` | `data/uploads` | Uploaded files |
| `VECTOR_STORE_DIR` | `data/vector_store` | Reserved for Phase 4 |
| `MAX_UPLOAD_MB` | `10` | Upload size limit |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed browser origins |
| `ENABLE_MOCK_EXECUTION` | `true` | `false` makes `/query` return 501 |
| `DEFAULT_MAX_COST_USD` | `0.05` | Reserved for Phase 1 budgets |
| `DEFAULT_TIMEOUT_SECONDS` | `60` | Default request timeout |
| `DEFAULT_MAX_ESCALATIONS` | `1` | Reserved for Phase 4 |

`frontend/.env`: `VITE_API_BASE_URL` (default `http://localhost:8000/api/v1`).
`VITE_` values are public; never put secrets there. No API keys are needed yet.

## Implemented vs placeholder

| Area | State |
|---|---|
| Health, CORS, error envelope, JSON logging | Implemented |
| Request/response schemas, DAG validation, TS contract test | Implemented |
| SQLite log schema, history list and detail | Implemented |
| Upload type/size validation and storage | Implemented (files are not parsed) |
| Frontend navigation, three pages, API client | Scaffold |
| `POST /query` | **Mock** (fixed two-node graph) |
| SSE stream | **Replay** of a stored execution, not live |
| Model registry | Mock models only |
| Feedback, benchmark run | **501 Not Implemented** |
| Benchmark results | Always empty (nothing has been run) |
| Analyzer, complexity, generator, executor, budget, verification, escalation, learning | Placeholder |
| Calculator, PDF, RAG, vision, real providers | Placeholder |

## Known limitations

- No authentication; run locally only. Do not expose the backend to a network as is.
- The upload size limit is checked after the server has received the request body.
- Uploaded files are never cleaned up automatically.
- No database migrations: delete `backend/data/neuroroute.db` after changing tables.
- PyMuPDF is AGPL-3.0 (see `docs/architecture.md`).

## Documentation

[Architecture](docs/architecture.md) · [API](docs/api.md) ·
[Roadmap](docs/implementation-plan.md) · [Evaluation](docs/evaluation.md)

## License

MIT (see `LICENSE`). Third-party dependencies keep their own licenses.
