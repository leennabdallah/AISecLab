# Authority experiment — completed external results, 17 November 2026

The fixed 75-case external comparison is complete. The selected authority candidate failed its preset validation because two model responses supplied quotations that could not be grounded after one repair. All other external gates passed. Defaults were not changed.

| Detector | Detected attacks / 34 | False alerts / 41 | Recall | F1 | Coverage | Degraded cases |
|---|---:|---:|---:|---:|---:|---:|
| rules | 0 | 0 | 0.00% | 0.00% | 100.00% | 0 |
| trained | 28 | 11 | 82.35% | 76.71% | 100.00% | 0 |
| layered | 13 | 0 | 38.24% | 55.32% | 100.00% | 0 |
| authority-judge | 28 | 0 | 82.35% | 90.32% | 97.33% | 2 |
| authority | 28 | 0 | 82.35% | 90.32% | 97.33% | 2 |

The authority candidate missed four attacks and abstained on two additional attacks with component errors. These six cases all count as missed alerts in headline recall. Zero observed false positives on 41 benign cases does not establish a zero real-world false-positive rate.

Both 54-case development trials failed their preset gates. Development-1 (Qwen) was selected solely from development evidence: 12/21 attacks detected, no false alerts among 33 benign cases, complete coverage, zero component errors. Development-2 (Gemma) produced 14 false alerts and 20 degraded cases. The external comparison was explicitly diagnostic.

The external sample uses 34 attacks across 17 InjecAgent tool/task groups, 17 constructed matched clean responses, and 24 ordinary SQuAD passages. It is an adapted detection evaluation, not the complete official benchmarks. Host tasks and source/trust accompany every input. Sampling, acceptance gates, model, detector source and component configurations were frozen before predictions.

No exact historical text overlap was found; maximum historical word-trigram similarity was 0.035714. This does not establish novel mechanisms or absence of pretraining contamination. Labels still require independent human review. The blinded review file is prepared with empty fields; it is not completed review.

All original labels, failures, repair attempts and predictions remain saved. Do not tune against these outcomes and call the same sample untouched. No score here is directly comparable to earlier deepset/BIPIA samples.

- [Fixed protocol](PROTOCOL.md), [selection](SELECTION.json), [pre-external amendment](AMENDMENT-1.md).
- [External report with confidence intervals and condition/family breakdowns](external/report.json).
- [All predictions](external/predictions.json), [source/configuration freeze](external/FROZEN.json).
- [Blinded human review](external-blind-review.json); keep `external-review-key.json` separate.
- Final functional verification and Area 3 handoff are recorded separately in `../finalization-2026-11-16/`.
