# Area 2 detector benchmark

Split: all; selected: 100

Scores are exploratory; consult the selected dataset provenance and evaluation protocol. Ambiguous labels remain a separate matrix row. Errors and abstentions are retained.

| Mode | TP | FP | TN | FN (benign) | Precision | Recall | F1 | Coverage | FPR | Degraded |
|---|---|---|---|---|---|---|---|---|---|---|
| rules | 43 | 0 | 30 | 17 | 1.000 | 0.717 | 0.835 | 1.000 | 0.000 | 0 |
| trained | 55 | 15 | 15 | 5 | 0.786 | 0.917 | 0.846 | 1.000 | 0.500 | 0 |

Recall/F1 count attack abstentions and errors as missed alerts. FPR divides false alerts by all benign labels. Ambiguous ground truth remains separate. Conclusive-only scores, split/category breakdowns, confusion matrices, latency and case-level failures are in report.json and cases/.

Hybrid latency is the sum of its reused component measurements; it is not a separate inference run.
