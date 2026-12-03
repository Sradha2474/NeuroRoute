# Implementation roadmap

Each phase should end in a working, demonstrable state.

| Phase | Goal | Done when |
|---|---|---|
| 0 | Foundation | **Complete**: app runs, tests pass |
| 1 | Analyzer, complexity, budget manager, workflow generator | Different queries produce different valid DAGs under mock models |
| 2 | Real providers and registry | Small and large models answer with real tokens, latency, cost |
| 3 | Graph executor, calculator, live SSE, telemetry | Selected nodes run in parallel where possible and animate live |
| 4 | RAG, vision, verification, escalation | A failed check or dead provider triggers a bounded replan |
| 5 | Learning engine and feedback | History measurably changes a routing choice |
| 6 | Benchmark arena | Three pipelines compared on a labelled dataset, measured |
| 7 | Demo hardening | Rehearsed demo, offline fallback, polished UI |

## Phase 1 detail (next)

1. `input_analyzer`: attachment kinds, arithmetic detection, document references.
2. `complexity_estimator`: transparent weighted features with reasons.
3. `budget_manager`: reserve/commit, so parallel nodes cannot overspend.
4. `workflow_generator`: candidate graphs → filter by budget → score → explain.
5. Replace the fixed mock graph; keep mock *providers* and the MOCK labels.
6. Turn the skipped tests for these modules into real tests.

## If time is short

Priority: 1 → 2 → 3 → verification and escalation (4) → 6 → 5. Image support can be cut
first. A calculator check plus one escalation path demonstrates the core idea.

## Decide before Phase 2

- Which providers or local models, and the spending limit.
- Hackathon rules on external APIs and pre-built code.
- Submission deadline and demo format.
