# Architecture

## Request flow (target)

```mermaid
flowchart TD
    UI[React frontend] --> API[FastAPI]
    API --> A[Input analyzer] --> C[Complexity estimator] --> G[Budget-aware workflow generator]
    G --> E[Graph executor]
    E --> T[Small LLM / Large LLM / RAG / Calculator / Vision]
    T --> V[Verification]
    V -->|passed, or limits reached| R[Final response]
    V -->|failed and budget remains| G
    R --> DB[(SQLite logs)] --> L[Learning engine] --> G
    DB --> B[Benchmark dashboard]
```

The loop back to the generator produces a **new graph revision**
(`revision`, `parent_workflow_id`). A single graph never contains a cycle.

Phase 0 implements only: UI → API → fixed mock → SQLite.

## Layers

| Layer | Folder | Rule |
|---|---|---|
| HTTP | `app/api` | Thin; validate, delegate, return |
| Orchestration | `app/services` | Joins engine, providers, persistence |
| Decisions | `app/engine` | No HTTP or SQL |
| Models | `app/providers` | Vendor details stay here |
| Tools | `app/tools` | Common `Tool` interface |
| Data | `app/db` | All queries in `repositories.py` |
| Contracts | `app/schemas` | Mirrored in `frontend/src/types` |

## Decisions

1. **Own DAG engine** (NetworkX + asyncio), no agent framework: the planner and executor
   are the innovation and should be explainable to judges.
2. **snake_case JSON** end to end, so no translation layer is needed. Field names and enum
   values are checked by `tests/test_contract.py`.
3. **Unknown is `null`, never 0**: tokens, cost, accuracy.
4. **No confidence percentage.** Confidence is a list of named verification checks.
5. **Mock is explicit**: `execution_mode`, `is_mock`, `[MOCK]` prefix, UI badge.
6. **Learning excludes mocks and unverified answers.**
7. **Provider-neutral** registry; vendor, model and price come from configuration.
8. **Synchronous SQLAlchemy** with SQLite; simple, and kept off the event loop.
9. **No migrations yet** (`create_all`). Add Alembic only if it becomes painful.
10. **Dependencies split**: core, dev, and heavy `requirements-ai.txt` for later.
11. **React local state and hooks**; `store/` stays empty until needed.
12. **TypeScript 5.9** is pinned rather than the newer 7.x line, to stay on a widely
    supported toolchain.

## Differences from the requested structure

Added: `frontend/index.html`, `src/vite-env.d.ts`, `utils/formatters.test.ts`,
`store/README.md`, `public/favicon.svg`; `backend/pyproject.toml`, `requirements-ai.txt`,
`tests/conftest.py`, `tests/test_contract.py`; `.gitattributes`.
`POST /executions/{id}/feedback` lives in `routes/history.py`; the SSE stream lives in
`routes/workflow.py`.

## Planned SSE behaviour

Today `/query` finishes before the client opens the stream, which replays stored events
(`replay: true`). In Phase 3, `/query` must return an execution ID immediately (HTTP 202,
status `queued`) and run in a background task while the stream emits live events. That is
a deliberate contract change; update the frontend hooks at the same time.

## Licensing note

PyMuPDF is dual-licensed (AGPL-3.0 or commercial). An MIT license on this repository does
not change that. For an open hackathon prototype this is usually workable, but if the
project will be closed or commercial, replace it (for example with `pypdf`) before Phase 4.
It is installed now but not yet imported.

## Security baseline

- Keys only in `backend/.env`.
- Uploads: extension allow-list, signature check, size limit, generated file names.
- Calculator must use an AST allow-list; never `eval`/`exec`; never run model-written code.
- Treat retrieved document text as untrusted data (prompt-injection risk).
- Model output is rendered as plain text.
