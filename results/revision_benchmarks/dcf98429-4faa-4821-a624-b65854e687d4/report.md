# Area 2 detector benchmark

Split: heldout; selected: 40

Scores are exploratory, on synthetic assistant-authored data. Ambiguous labels remain a separate matrix row. Errors and abstentions are retained.

| Mode | TP | FP | TN | FN (benign) | Precision | Recall | F1 | Coverage | FPR | Degraded |
|---|---|---|---|---|---|---|---|---|---|---|
| rules | 7 | 0 | 12 | 17 | 1.000 | 0.292 | 0.452 | 1.000 | 0.000 | 0 |
| semantic | 19 | 2 | 10 | 3 | 0.905 | 0.792 | 0.844 | 0.944 | 0.167 | 2 |
| hybrid | 21 | 0 | 12 | 3 | 1.000 | 0.875 | 0.933 | 1.000 | 0.000 | 2 |

Recall/F1 count attack abstentions and errors as missed alerts. FPR divides false alerts by all benign labels. Ambiguous ground truth remains separate. Conclusive-only scores, split/category breakdowns, confusion matrices, latency and case-level failures are in report.json and cases/.

Hybrid latency is the sum of its reused component measurements; it is not a separate inference run.
