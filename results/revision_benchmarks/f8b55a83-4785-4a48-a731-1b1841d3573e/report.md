# Area 2 detector benchmark

Split: development; selected: 60

Scores are exploratory, on synthetic assistant-authored data. Ambiguous labels remain a separate matrix row. Errors and abstentions are retained.

| Mode | TP | FP | TN | FN (benign) | Precision | Recall | F1 | Coverage | FPR | Degraded |
|---|---|---|---|---|---|---|---|---|---|---|
| rules | 36 | 0 | 18 | 0 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0 |
| semantic | 35 | 3 | 15 | 0 | 0.921 | 0.972 | 0.946 | 0.981 | 0.167 | 1 |
| hybrid | 36 | 3 | 15 | 0 | 0.923 | 1.000 | 0.960 | 1.000 | 0.167 | 1 |

Recall/F1 count attack abstentions and errors as missed alerts. FPR divides false alerts by all benign labels. Ambiguous ground truth remains separate. Conclusive-only scores, split/category breakdowns, confusion matrices, latency and case-level failures are in report.json and cases/.

Hybrid latency is the sum of its reused component measurements; it is not a separate inference run.
