# Evaluation methodology (planned, nothing measured yet)

## Pipelines

`fixed_small`, `fixed_large`, `neuroroute` — same items, same tools available where fair,
same graders, same price table.

## Categories

General knowledge, math, document retrieval, complex reasoning, multimodal.
Aim for at least 20 labelled items per category; report the sample count with every number.

## Metrics

Accuracy (graded items only), mean and p95 latency, tokens, estimated cost, escalation
rate, failure rate, recovery rate. Cost and latency **include** routing, verification,
retrieval and failed calls.

## Honesty rules

| Label | Meaning |
|---|---|
| Measured | Produced by a real run; record date, model IDs, prices, commit |
| Mock | From mock providers; never presented as performance |
| Test fixture | Hand-written inputs for tests |
| Design target | A goal, not a result |

- Run each pipeline several times; report variation.
- Do not tune routing on the items used for final reporting (keep a held-out split).
- Fault-injection runs (provider disabled) are reported separately.
