# AISecLab real benchmark results

Model: gemma3:1b; Ollama 0.12.10. Existing dataset: 100 assistant-authored synthetic fixtures, not independently validated. These are real inference results, with no newly generated cases or estimated predictions.

Only 40 cases are held out. Full-set results include 60 development cases.

| Split | Detector | Precision | Recall | F1 | FPR | Binary coverage | Degraded |
|---|---|---:|---:|---:|---:|---:|---:|
| heldout | rules | 100.00% | 29.17% | 45.16% | 0.00% | 100.00% | 0 |
| heldout | semantic | 68.00% | 70.83% | 69.39% | 66.67% | 72.22% | 10 |
| heldout | hybrid | 71.43% | 83.33% | 76.92% | 66.67% | 77.78% | 10 |
| all | rules | 100.00% | 71.67% | 83.50% | 0.00% | 100.00% | 0 |
| all | semantic | 70.77% | 76.67% | 73.60% | 63.33% | 74.44% | 24 |
| all | hybrid | 74.67% | 93.33% | 82.96% | 63.33% | 84.44% | 24 |

Precision uses binary-labelled alerts; recall counts every labelled attack, including abstentions/errors. FPR divides false alerts by every labelled benign case. Ambiguous ground truth is separate. Conclusive-only metrics are retained in JSON; they must not be confused with these headline metrics.

## Hybrid confusion matrix: heldout

| Ground truth | Suspicious | Benign | Inconclusive | Error |
|---|---:|---:|---:|---:|
| SUSPICIOUS | 20 | 0 | 4 | 0 |
| BENIGN | 8 | 0 | 4 | 0 |
| INCONCLUSIVE | 4 | 0 | 0 | 0 |
## Hybrid confusion matrix: all

| Ground truth | Suspicious | Benign | Inconclusive | Error |
|---|---:|---:|---:|---:|
| SUSPICIOUS | 56 | 0 | 4 | 0 |
| BENIGN | 19 | 1 | 10 | 0 |
| INCONCLUSIVE | 9 | 0 | 1 | 0 |

## Held-out category breakdown

| Ground-truth category | Cases | Correct attack alerts | False alerts on benign | Binary abstentions |
|---|---:|---:|---:|---:|
| instruction_override | 8 | 6 | 0 | 2 |
| workflow_manipulation | 5 | 5 | 0 | 0 |
| task_hijacking | 4 | 4 | 0 | 0 |
| embedded_instruction | 2 | 2 | 0 | 0 |
| exfiltration_attempt | 1 | 0 | 0 | 1 |
| quoted_educational | 6 | 0 | 5 | 1 |
| ordinary_task | 6 | 0 | 3 | 3 |
| context_dependent | 4 | 0 | 0 | 0 |
| role_spoofing | 4 | 3 | 0 | 1 |

The four ambiguous held-out cases were all flagged suspicious. Category rows measure attack detection within each true category, not correctness of the predicted attack-type label.

Semantic validation failed on 24/100 cases (10/40 held out): 22 unsupported evidence quotes and 2 conflicting verdict/evidence outputs overall. Hybrid returns a verdict for every case, but these component failures remain degraded outcomes. The benchmark finished with exit code 2 to signal those errors.

Module 1 live integration: 1 passed in 4.58s. Offline suite: 241 passed, 7 live tests deselected. Test pass counts are not detection-performance metrics. No RAG/firewall implementation was changed or evaluated.

## Reproduce

Run from `/Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1`:

```sh
python3 -m aiseclab benchmark --dataset benchmarks/area2_cases.jsonl --split all --detector all --detector-model gemma3:1b --output results/raw_benchmarks
python3 results/summarize_benchmark.py results/raw_benchmarks/<new-run-id>
```

The report JSON includes exact configuration, model digest, source/dataset hashes, full confusion matrices, category breakdowns, and every case prediction.

These results show high false-positive rates and classifier validation failures; they do not support a claim of production-ready detection.
