# NeuroRoute AI

**Self-Optimizing AI Inference Architecture** — *SpectoV National Hackathon 2026 (Track: Artificial Intelligence · Problem ID: SNH-AI-02)*

NeuroRoute AI is a dynamic, budget-aware AI orchestration engine that constructs and executes a task-specific **Directed Acyclic Graph (DAG)** for every user prompt—combining small/large LLMs, safe deterministic math tools, PDF RAG retrieval, vision models, evidence-based verification, bounded escalation, and historical self-optimization.

---

## Screenshots

### 1. Landing Hero (`hero-38` Customized)
![NeuroRoute AI Hero](docs/screenshots/hero.png)

### 2. Math + Deterministic Verification & Verified Response Cache
![NeuroRoute Math & Cache Query](docs/screenshots/query-math.png)

### 3. Complex Reasoning Routing & Structured Markdown Output
![NeuroRoute Complex Reasoning Query](docs/screenshots/query-reasoning.png)

---

## Key Features

- **Dynamic Runtime DAG Planning**: Analyzes each prompt (`input_analyzer`), estimates complexity (`complexity_estimator`), filters candidate graphs against cost/latency limits (`budget_manager`), and selects optimal pathways (`workflow_generator`).
- **Parallel Topological Execution & Live SSE**: Runs independent tool branches (Calculator + RAG + Vision) concurrently via `asyncio.gather` (`graph_executor`) and streams real-time node transitions over Server-Sent Events (`/api/v1/executions/{id}/stream`).
- **Deterministic Tools**:
  - **Safe AST Calculator**: Evaluates arithmetic and natural-language math (e.g., compound interest) using a strict AST allow-list—never `eval()` or `exec()`.
  - **PDF Reader & TF-IDF RAG**: Bounded PyMuPDF extraction + TF-IDF chunk ranking with page citations, persisted in SQLite as a reusable **Knowledge Base** (`GET /api/v1/uploads`).
  - **Multimodal Vision**: Image header inspection + OpenAI-compatible vision routing.
- **Evidence-Based Verification & Bounded Escalation**: Verifies answers with deterministic checks (`non_empty_answer`, `arithmetic_recheck`, `citation_grounding`, `format_constraint`) plus an optional **Independent LLM Verifier** in High Accuracy mode. Failures or dead providers trigger a bounded revision (`Revision 2`) within remaining budget.
- **Live Fault Injection & Self-Healing**: Arm a 1-time mid-flight failure (**Fault next**) or toggle model availability (**Ready / Offline**) directly in the Playground to test live auto-recovery.
- **Verified Response Cache**: Serves identical standalone verified live queries at `<1 ms` latency and `$0.00` cost.
- **Self-Optimization Engine**: Tracks verified live executions using EWMA latency/cost and activates a `scikit-learn` TF-IDF + Logistic Regression complexity classifier (`GET /api/v1/executions/learning`).
- **Multi-Turn Playground, Trace Export & Benchmark Arena**: Safe React Markdown + table/code rendering, follow-up thread context, JSON trace export, ROI savings counter (`GET /api/v1/executions/stats`), Execution History, and 3-pipeline **Benchmark Arena** (`fixed_small` vs `fixed_large` vs `neuroroute`).

---

## Requirements

- **Python**: 3.11+
- **Node.js**: 22.12+ and npm

## Setup

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

macOS / Linux:

```bash
./scripts/setup.sh
```

### Connect a Live AI Provider (`backend/.env`)

NeuroRoute works out of the box with deterministic mock providers (`Mock mode`). To switch to **Live mode**, add any OpenAI-compatible endpoint and key (Groq, OpenAI, OpenRouter, Gemini OpenAI-compat, or local Ollama) in `backend/.env` (see `backend/.env.example`):

```env
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_API_KEY=your_api_key_here

SMALL_LLM_MODEL=openai/gpt-oss-20b
LARGE_LLM_MODEL=openai/gpt-oss-120b
VISION_LLM_MODEL=qwen/qwen3.8-27b
```

---

## Run Locally (Two Terminals)

Windows (PowerShell):

```powershell
# Terminal 1 — Backend (http://127.0.0.1:8000 · Docs at /docs)
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend (http://localhost:5173)
cd frontend
npm run dev
```

macOS / Linux:

```bash
./scripts/run_backend.sh
./scripts/run_frontend.sh
```

---

## Test & Benchmark Verification

```powershell
# Backend tests & linter
cd backend
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .

# Frontend tests & production build
cd frontend
npm test
npm run build

# Evaluation CLI (runs 3-pipeline benchmark over evaluation/datasets/sample_queries.json)
cd ..
.\backend\.venv\Scripts\python.exe evaluation\benchmark.py
```

---

## API Overview (`/api/v1`)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Service, database, and live/mock mode status |
| `GET` | `/models` | Registered models, tiers, pricing, and availability |
| `POST` | `/models/{model_id}/availability` | Toggle model availability for outage testing |
| `POST` | `/models/{model_id}/fault-once` | Arm a 1-time mid-flight failure to test escalation |
| `POST` | `/query` | Execute inference (`?live=true` returns `202` queued for SSE) |
| `POST` | `/upload` | Upload validated PDF/image and store in Knowledge Base |
| `GET` | `/uploads` | List stored Knowledge Base documents |
| `GET` | `/executions` | List past executions |
| `GET` | `/executions/stats` | Aggregate runs, pass count, latency, and estimated savings |
| `GET` | `/executions/learning` | Learning engine mode (`heuristic` / `scikit_learn`) and pathway stats |
| `GET` | `/executions/{id}` | Full execution response, DAG, and verification checks |
| `GET` | `/executions/{id}/stream` | Live or replayed SSE node status stream |
| `POST` | `/executions/{id}/feedback` | Submit accuracy rating & ground-truth feedback |
| `POST` | `/benchmark/run` | Run `fixed_small`, `fixed_large`, and `neuroroute` comparison |
| `GET` | `/benchmark/results` | Fetch persisted benchmark runs |

---

## Documentation & License

- [Architecture](docs/architecture.md) · [API Reference](docs/api.md) · [Roadmap](docs/implementation-plan.md) · [Evaluation](docs/evaluation.md)
- **License**: MIT (see [LICENSE](LICENSE)). Third-party dependencies retain their respective licenses (PyMuPDF is AGPL-3.0 / commercial dual-licensed).
