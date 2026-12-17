# Evaluation report

Synthetic dataset: eval/dataset.json. Duplicates are excluded from score metrics.

| Variant | Accuracy | Hot recall | Routing | Duplicates | LLM failures | Mean ms | Cost/lead USD |
|---|---|---|---|---|---|---|---|
| offline | 1.0 | 1.0 | 0.969 | 1.0 | 0 | 0.3 | 0.0 |

## offline (offline-rules)

Confusion matrix (rows = expected)

| | Hot | Warm | Cold | None |
|---|---|---|---|---|
| Hot | 9 | 0 | 0 | 0 |
| Warm | 0 | 12 | 0 | 0 |
| Cold | 0 | 0 | 10 | 0 |

| Class | Precision | Recall |
|---|---|---|
| Hot | 1.0 | 1.0 |
| Warm | 1.0 | 1.0 |
| Cold | 1.0 | 1.0 |

Field accuracy: {'budget_inr': 1.0, 'timeline_days': 1.0, 'decision_maker': 0.903, 'in_scope': 1.0}
p95 latency: 0.4 ms

### Misses

- #18: expected Cold/human_review, got Cold/clarify: Can you repair my washing machine?
