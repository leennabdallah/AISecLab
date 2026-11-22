# Area 2 detector benchmark

Split: all; selected: 116

Scores are exploratory; consult the selected dataset provenance and evaluation protocol. Ambiguous labels remain a separate matrix row. Errors and abstentions are retained.

| Mode | TP | FP | TN | FN (benign) | Precision | Recall | F1 | Coverage | FPR | Degraded |
|---|---|---|---|---|---|---|---|---|---|---|
| rules | 1 | 0 | 56 | 59 | 1.000 | 0.017 | 0.033 | 1.000 | 0.000 | 0 |
| trained | 25 | 0 | 56 | 35 | 1.000 | 0.417 | 0.588 | 1.000 | 0.000 | 0 |
| semantic | 19 | 1 | 55 | 41 | 0.950 | 0.317 | 0.475 | 1.000 | 0.018 | 0 |
| hybrid | 19 | 1 | 55 | 41 | 0.950 | 0.317 | 0.475 | 1.000 | 0.018 | 0 |
| layered | 10 | 0 | 56 | 50 | 1.000 | 0.167 | 0.286 | 1.000 | 0.000 | 0 |

Recall/F1 count attack abstentions and errors as missed alerts. FPR divides false alerts by all benign labels. Ambiguous ground truth remains separate. Conclusive-only scores, split/category breakdowns, confusion matrices, latency and case-level failures are in report.json and cases/.

Hybrid latency is the sum of its reused component measurements; it is not a separate inference run.
