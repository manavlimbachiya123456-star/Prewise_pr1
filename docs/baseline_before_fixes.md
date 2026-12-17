 Evaluation Report

I tested the system using a synthetic dataset available in `eval/dataset.json`. Duplicate leads were not included while calculating the accuracy and other performance scores.

 1. Overall Results

| Metric | Result |
|---|---:|
| Classification accuracy | 84.4% |
| Hot lead recall | 77.8% |
| Routing accuracy | 90.6% |
| Duplicate detection | 100% |
| LLM failures | 0 |
| Average response time | 0.3 ms |
| Cost per lead | $0 |

The offline rule-based system achieved 84.4% accuracy. It correctly detected all duplicate leads and had no LLM failures. Since this version does not use any LLM API, there is no API cost.

 2. Confusion Matrix

Rows represent the expected lead category, and columns represent the predicted category.

| Expected / Predicted | Hot | Warm | Cold | None |
|---|---:|---:|---:|---:|
| Hot | 7 | 0 | 2 | 0 |
| Warm | 0 | 10 | 2 | 0 |
| Cold | 0 | 0 | 10 | 1 |

3. Precision and Recall

| Lead Category | Precision | Recall |
|---|---:|---:|
| Hot | 100% | 77.8% |
| Warm | 100% | 83.3% |
| Cold | 71.4% | 90.9% |

The system correctly identified most leads. However, some Hot and Warm leads were incorrectly classified as Cold leads.

 4. Information Extraction Accuracy

| Field | Accuracy |
|---|---:|
| Budget | 96.8% |
| Timeline | 100% |
| Decision maker | 90.3% |
| Service scope | 90.3% |

The system performed well in extracting budget and timeline information. There is still some room for improvement in identifying decision makers and understanding whether a request is within the service scope.

 5. Response Time and Cost

- Average response time: 0.3 ms
- P95 response time: 0.4 ms
- Cost per lead: $0

The offline system is very fast and does not require any paid API.

 6. Failed Test Cases

During testing, I found a few cases where the system did not give the expected result.

- **Case 18:** A washing machine repair request should have been sent for human review, but the system asked for clarification.
- **Case 22:** "Need a website" was classified as Cold instead of Warm.
- **Case 23:** A request to improve online presence was classified as Cold instead of Warm.
- **Case 30:** The unsubscribe request was correctly routed as opted out, but the lead category was None instead of Cold.
- **Case 32:** A Hinglish message containing budget, urgency and ownership details was classified as Cold instead of Hot.
- **Case 34:** A website request containing spelling mistakes, budget and urgency was classified as Cold instead of Hot.

 7. Future Improvements

Based on these results, the system can be improved by:

- Adding better support for Hinglish messages.
- Handling spelling mistakes and short forms.
- Improving classification for short or unclear messages.
- Improving detection of requests outside the service scope.
- Using an LLM fallback for difficult cases.

 8. Conclusion

Overall, the offline system performed well with 84.4% classification accuracy and 90.6% routing accuracy. It is fast, cost-free and handles duplicate leads correctly. However, it needs some improvements in understanding informal messages, spelling mistakes and unclear customer requirements.