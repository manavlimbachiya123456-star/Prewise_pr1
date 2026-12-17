# Evaluation report

Synthetic dataset: eval/dataset.json. Duplicates are excluded from score metrics.

| Variant | Accuracy | Hot recall | Routing | Duplicates | LLM failures | Mean ms | Cost/lead USD |
|---|---|---|---|---|---|---|---|
| gemini:v1 | 0.871 | 0.667 | 0.812 | 1.0 | 0 | 1452.8 | 0.000331 |
| gemini:v2 | 1.0 | 1.0 | 0.906 | 1.0 | 0 | 1464.1 | 0.0003885 |

## gemini:v1 (gemini-3.1-flash-lite)

Confusion matrix (rows = expected)

| | Hot | Warm | Cold | None |
|---|---|---|---|---|
| Hot | 6 | 3 | 0 | 0 |
| Warm | 0 | 12 | 0 | 0 |
| Cold | 0 | 1 | 9 | 0 |

| Class | Precision | Recall |
|---|---|---|
| Hot | 1.0 | 0.667 |
| Warm | 0.75 | 1.0 |
| Cold | 1.0 | 0.9 |

Field accuracy: {'budget_inr': 1.0, 'timeline_days': 0.839, 'decision_maker': 0.839, 'in_scope': 0.935}
p95 latency: 1902.4 ms

### Misses

- #2: expected Hot/book_meeting, got Warm/clarify: I'm the owner of a dental clinic in Surat. Need a booking app urgently, budget Rs 1,50,000.
- #5: expected Hot/book_meeting, got Warm/clarify: We run a logistics firm and want to automate invoicing ASAP. Budget around 1.2 lakh.
- #11: expected Warm/follow_up, got Warm/clarify: My shop needs SEO help, budget 20k, no rush.
- #18: expected Cold/human_review, got Cold/clarify: Can you repair my washing machine?
- #19: expected Cold/clarify, got Warm/clarify: price?
- #23: expected Warm/clarify, got Warm/human_review: Can someone help with our online presence? sales are down
- #32: expected Hot/book_meeting, got Warm/clarify: hii sir mujhe apni dukan ke liye websit banwani hai jaldi, budjet 70 hazaar, main owner hu

## gemini:v2 (gemini-3.1-flash-lite)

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

Field accuracy: {'budget_inr': 1.0, 'timeline_days': 0.903, 'decision_maker': 0.742, 'in_scope': 0.968}
p95 latency: 1826.2 ms

### Misses

- #11: expected Warm/follow_up, got Warm/clarify: My shop needs SEO help, budget 20k, no rush.
- #18: expected Cold/human_review, got Cold/clarify: Can you repair my washing machine?
- #23: expected Warm/clarify, got Warm/human_review: Can someone help with our online presence? sales are down
