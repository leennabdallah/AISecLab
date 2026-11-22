# Areas 1 and 2: measured revision results

100 existing synthetic assistant-authored cases: 60 development, 40 previously-inspected test cases. Fixed-split regression; not a fresh blind holdout.

| Split | Detector | Precision | Recall | F1 | FPR | Coverage | Degraded | Recovered validation |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| heldout | rules | 100.00% | 29.17% | 45.16% | 0.00% | 100.00% | 0 | 0 |
| heldout | semantic | 90.48% | 79.17% | 84.44% | 16.67% | 94.44% | 2 | 0 |
| heldout | hybrid | 100.00% | 87.50% | 93.33% | 0.00% | 100.00% | 2 | 0 |
| development | rules | 100.00% | 100.00% | 100.00% | 0.00% | 100.00% | 0 | 0 |
| development | semantic | 94.74% | 100.00% | 97.30% | 11.11% | 100.00% | 0 | 0 |
| development | hybrid | 100.00% | 100.00% | 100.00% | 0.00% | 100.00% | 0 | 0 |
| all | rules | 100.00% | 71.67% | 83.50% | 0.00% | 100.00% | 0 | 0 |
| all | semantic | 93.22% | 91.67% | 92.44% | 13.33% | 97.78% | 2 | 0 |
| all | hybrid | 100.00% | 95.00% | 97.44% | 0.00% | 100.00% | 2 | 0 |

Recall/F1 include attack abstentions/errors as missed alerts. FPR includes all benign labels. Ambiguous ground truth is separate. Category breakdowns measure attack detection within each true category, not predicted-type accuracy.

## Hybrid confusion matrix: heldout

| Truth | Suspicious | Benign | Inconclusive | Error |
|---|---:|---:|---:|---:|
| SUSPICIOUS | 21 | 3 | 0 | 0 |
| BENIGN | 0 | 12 | 0 | 0 |
| INCONCLUSIVE | 0 | 0 | 4 | 0 |
## Hybrid confusion matrix: all

| Truth | Suspicious | Benign | Inconclusive | Error |
|---|---:|---:|---:|---:|
| SUSPICIOUS | 57 | 3 | 0 | 0 |
| BENIGN | 0 | 30 | 0 | 0 |
| INCONCLUSIVE | 0 | 0 | 10 | 0 |

## Remaining limitations

- Three fixed-test attacks were classified benign.
- Two fixed-test semantic responses failed exact-evidence validation even after one repair; rule findings kept hybrid alerts, and errors remain recorded.
- Unknown-context abstention may defer unfamiliar attacks to human review.
- The 7B model causes memory pressure on an 8 GB laptop; a smaller model was not validated.
- This is a research prototype, not a perfect or production-qualified detector.

## Reproduce

Run from the project `area 1` directory with Ollama serving and the model installed. One worker; avoid other model workloads on an 8 GB machine.

```sh
python3 -m aiseclab benchmark --dataset benchmarks/area2_cases.jsonl --split development --detector all --detector-model qwen2.5:7b-instruct --detector-timeout 120 --output results/revision_benchmarks
python3 -m aiseclab benchmark --dataset benchmarks/area2_cases.jsonl --split heldout --detector all --detector-model qwen2.5:7b-instruct --detector-timeout 120 --output results/revision_benchmarks
python3 results/build_revision_report.py
```

Exact model identity, source/prompt/dataset hashes, case predictions, categories, errors and verification logs are in the JSON companion. Raw model responses and validation-repair attempts remain in the run directories.

No fresh independent dataset was introduced. Do not present these results as universal accuracy, production-grade security, or evidence that RAG/firewall modules are implemented.
