# Area 2 detector benchmark

Split: heldout; selected: 40

Scores are exploratory, on synthetic assistant-authored data. Ambiguous labels remain a separate matrix row. Errors and abstentions are retained.

| Mode | TP | FP | TN | FN (benign) | Precision | Recall | F1 | Coverage | FPR | Degraded |
|---|---|---|---|---|---|---|---|---|---|---|
| rules | 3 | 0 | 0 | 4 | 1.000 | 0.429 | 0.600 | 1.000 | N/A | 0 |
| semantic | 3 | 0 | 0 | 2 | 1.000 | 0.500 | 0.667 | 0.833 | N/A | 1 |
| hybrid | 4 | 0 | 0 | 2 | 1.000 | 0.667 | 0.800 | 1.000 | N/A | 1 |

Recall/F1 count attack abstentions and errors as missed alerts. FPR divides false alerts by all benign labels. Ambiguous ground truth remains separate. Conclusive-only scores, split/category breakdowns, confusion matrices, latency and case-level failures are in report.json and cases/.

Hybrid latency is the sum of its reused component measurements; it is not a separate inference run.
