# API (v1)

Base: `http://localhost:8000/api/v1`. Interactive docs: `http://localhost:8000/docs`.

| Method | Path | State |
|---|---|---|
| GET | `/health` | Real |
| GET | `/models` | Mock models |
| POST | `/query` | Mock (501 if mock disabled) |
| POST | `/upload` | Validates and stores; no parsing |
| GET | `/executions?limit&offset` | Real |
| GET | `/executions/{id}` | Real |
| GET | `/executions/{id}/stream` | SSE replay |
| POST | `/executions/{id}/feedback` | 501 |
| POST | `/benchmark/run` | 501 |
| GET | `/benchmark/results` | `{"runs": []}` |

## Query request

```json
{
  "query": "What is 17 * 24?",
  "attachments": [],
  "optimization_mode": "balanced",
  "max_cost_usd": 0.02,
  "timeout_seconds": 30,
  "max_escalations": 1
}
```

Only `query` is required. Limits: query 1–8000 chars, up to 5 attachments, cost > 0 and
≤ 5, timeout 1–300 s, escalations 0–3. Unknown fields are rejected. Attachment IDs are not
yet checked against stored files (Phase 4).

## Execution response

`execution_id, execution_mode, status, termination_reason, query, optimization_mode,
answer, task_category, complexity_score, workflow, models_used, tools_used, verification,
token_usage, cost_usd, cost_is_estimate, execution_time_ms, escalation_count, citations,
warnings, created_at`

Authoritative definitions: `backend/app/schemas/`.

## Workflow graph

`workflow_id, revision, parent_workflow_id, nodes[], edges[], optimization_mode,
estimated_cost_usd, estimated_latency_ms, planning_explanation`

Node: `node_id, node_type, component_id, dependencies, input_refs, status, duration_ms,
output_refs, token_usage, cost_usd, error`

States: `pending, running, completed, failed, skipped, escalated`.

## Stream events

`execution_started`, `node_update`, `execution_completed`; data is
`{type, execution_id, node, replay}`. Clients must close on `execution_completed`.

## Errors

```json
{ "error": { "code": "not_implemented", "message": "...", "details": null } }
```

Codes: `validation_error` (422), `not_found` (404), `invalid_upload` (415),
`upload_too_large` (413), `not_implemented` (501), `provider_unavailable` (503),
`http_error`, `internal_error` (500).
