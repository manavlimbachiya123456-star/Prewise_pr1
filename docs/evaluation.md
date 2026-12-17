# Evaluation

**Dataset:** I used 35 synthetic leads to test the system. This includes 6 Hot, 6 Warm, 6 Cold, 5 ambiguous, 3 duplicate, 5 adversarial and 4 noisy leads. The dataset labels, rules and prompts were created by the same person.

## Prompt Comparison

I tested two versions of the prompt using the `gemini-3.1-flash-lite` model. Both prompts were tested once on the same dataset.

| Metric | Prompt v1 | Prompt v2 |
|---|---:|---:|
| Accuracy | 87.1% | 100% |
| Hot lead recall | 66.7% | 100% |
| Routing accuracy | 81.2% | 90.6% |
| Duplicate detection | 100% | 100% |
| Average latency | 1.45 s | 1.46 s |
| P95 latency | 1.90 s | 1.83 s |
| Estimated cost per lead | $0.00033 | $0.00039 |

The second prompt performed better in both classification and routing. The response time was almost the same, with a small increase in API cost.

## Confusion Matrix – Prompt v2

Rows show the expected category, and columns show the predicted category.

| Expected / Predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 9 | 0 | 0 |
| Warm | 0 | 12 | 0 |
| Cold | 0 | 0 | 10 |

All three lead categories achieved 100% precision and recall on this test dataset.

## Confusion Matrix – Prompt v1

| Expected / Predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 6 | 3 | 0 |
| Warm | 0 | 12 | 0 |
| Cold | 0 | 1 | 9 |

| Category | Precision | Recall |
|---|---:|---:|
| Hot | 100% | 67% |
| Warm | 75% | 100% |
| Cold | 100% | 90% |

The main problem with the first prompt was that it classified three Hot leads as Warm. This is important because missing a Hot lead can result in losing a potential customer.

## Field Extraction Accuracy

| Field | Prompt v1 | Prompt v2 |
|---|---:|---:|
| Budget | 100% | 100% |
| Timeline | 83.9% | 90.3% |
| Decision-maker | 83.9% | 74.2% |
| In scope | 93.5% | 96.8% |

## Why I Selected Prompt v2

I selected v2 because it correctly identified all nine Hot leads, while v1 missed three leads (#2, #5 and #32).

One possible reason for this improvement is that I added clearer instructions for converting words like "urgent" and "ASAP" into a timeline in days.

However, v2 performed slightly worse in identifying the decision-maker. This did not affect the classification scores because being a decision-maker is not mandatory for a Hot lead.

## Failure Analysis

Even though v2 achieved 100% classification accuracy, there were still some routing mistakes.

- **Case 11:** For "SEO help, budget 20k, no rush", the system asked a clarifying question instead of sending a follow-up.
- **Case 18:** For a washing machine repair request, the system asked for clarification instead of sending it for human review.
- **Case 23:** For "online presence, sales are down", the system sent the lead for human review instead of asking a clarifying question.

These cases show that correct classification does not always mean the system takes the correct action.

## Offline Rules Baseline

I also tested the rule-based system without using an LLM.

| Version | Accuracy | Hot recall | Routing accuracy |
|---|---:|---:|---:|
| Before fixes | 84.4% | 77.8% | 90.6% |
| After fixes | 100% | 100% | 96.9% |

After checking the failed cases, I made a few changes:

- Added support for spelling mistakes and Hinglish words like `websit`, `budjet` and `hazaar`.
- Made genuine customer requests within the service scope at least Warm.
- Added support for terms like "online presence".
- Removed the opt-out case from classification scoring.

After these changes, the offline system performed better on the same dataset.

## How I Avoid Missing Hot Leads

I wanted to reduce the chances of losing potential customers. For this reason, I made the decision-maker field optional for Hot lead classification.

If the system has low confidence, it sends the lead for human review instead of directly treating it as a Cold lead.

Whenever a customer replies with new information, the system checks the entire conversation again and updates the lead category if needed.

## Limitations

The dataset is small and was created by the same person who developed the rules and prompts. Because of this, 100% accuracy on this dataset does not mean the system will always perform correctly with real customers.

The next step is to test the system on a separate dataset created by another person, including more real-world messages, different languages and complex customer enquiries.

## Model Comparison

Currently, I have tested only the Gemini model. Comparison with other LLM models is still pending.