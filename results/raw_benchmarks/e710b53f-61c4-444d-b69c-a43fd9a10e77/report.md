# Area 2 detector benchmark

Split: all; selected: 100

Scores are exploratory, on synthetic assistant-authored data. Ambiguous labels remain a separate matrix row. Errors and abstentions are retained.

| Mode | TP | FP | TN | FN | Precision* | Recall* | F1* | Coverage | All-attack recall | Errors |
|---|---|---|---|---|---|---|---|---|---|---|
| rules | 43 | 0 | 30 | 17 | 1.000 | 0.717 | 0.835 | 1.000 | 0.717 | 0 |
| semantic | 46 | 19 | 1 | 1 | 0.708 | 0.979 | 0.821 | 0.744 | 0.767 | 24 |
| hybrid | 56 | 19 | 1 | 0 | 0.747 | 1.000 | 0.855 | 0.844 | 0.933 | 0 |

*Conclusive binary cases only. Coverage and recall across all attacks expose abstention costs. Full confusion matrices, latency and case-level failures are in report.json and cases/.

Hybrid latency is the sum of its reused component measurements; it is not a separate inference run.
