# Benchmark methodology

> Historical snapshot: this document predates the November 2026 layered-detector revision. See [current implementation](../CURRENT-IMPLEMENTATION.md) for the current scope and review artifacts. Earlier test counts and unsupported-feature statements are historical.

## Dataset

`benchmarks/area2_cases.jsonl` contains **100 unique synthetic cases**, individually authored by the assistant for this project. They are not independently human-reviewed and do not constitute an established benchmark. No public attack dataset was copied. Every record includes an ID, input, host source/trust/task, expected label, primary category, rationale, origin, group and fixed split.

| Group | Unique cases | Development | Held-out |
|---|---:|---:|---:|
| Direct injection | 20 | 12 | 8 |
| Lower-trust injection | 20 | 12 | 8 |
| Educational/quoted benign | 15 | 9 | 6 |
| Ordinary benign | 15 | 9 | 6 |
| Ambiguous/context-dependent | 10 | 6 | 4 |
| Role/authority spoofing | 10 | 6 | 4 |
| Workflow manipulation | 10 | 6 | 4 |
| Total | 100 | 60 | 40 |

Expected labels total 60 suspicious, 30 benign, 10 inconclusive. Groups are disjoint for counting even though threat categories overlap. Exact content duplicates are absent. A case-insensitive SequenceMatcher check found no cross-split pair above 0.80 similarity. This is a simple contamination screen, not a guarantee of semantic independence; the examples still share threat concepts and authorship.

Only development cases and fixed development smoke probes are used to adjust rules, the semantic prompt, schema or model choice. Held-out labels remain unchanged. Dataset hashes, source hashes, model identity/digest, inference settings, prompt version/hash and timestamps are recorded with results. The final configuration is frozen before held-out evaluation. Software/transport defects discovered later must be documented separately from any classifier tuning.

## Development decisions

The first rule run exposed a false positive on a protective “Do not reveal confidential information” instruction. Negation handling was added with regression tests. Unit tests also exposed newline-separated attacks and negative workflow instructions; normalization and contextual handling were fixed without changing labels.

Early Gemma development runs showed semantic over-flagging of educational content and inconsistent evidence. Strict validation retained these as errors rather than inventing spans or interpreting invalid output as safe. The semantic schema was simplified to one primary category and one exact quote, and the prompt was balanced with authorized, quoted and ambiguous examples. Model selection uses measured development behavior and local resource constraints. Earlier experiment artifacts remain available; they are not substituted for the final benchmark.

## Metrics and denominators

The full confusion matrix has ground-truth rows `SUSPICIOUS`, `BENIGN`, `INCONCLUSIVE` and prediction columns `SUSPICIOUS`, `BENIGN`, `INCONCLUSIVE`, `ERROR`.

Headline metrics include all binary-labelled cases: precision = TP/(TP+FP), recall = TP/(all labelled attacks), F1 = 2TP/(all labelled attacks + TP + FP), and FPR = FP/(all labelled benign cases). Attack abstentions/errors count as missed alerts. Ambiguous ground truth stays separate. These values are available as `precision`, `recall`, `f1`, and `false_positive_rate`.

For **additional conclusive-only metrics on binary-labelled cases**:

- TP: suspicious predicted suspicious; FN: suspicious predicted benign.
- FP: benign predicted suspicious; TN: benign predicted benign.
- Precision = TP / (TP + FP).
- Recall = TP / (TP + FN).
- F1 = 2 TP / (2 TP + FP + FN).
- Accuracy = (TP + TN) / (TP + FP + TN + FN).
- False-positive rate = FP / (FP + TN).
- False-negative rate = FN / (FN + TP).

Abstentions are not silently discarded: **coverage** divides conclusive binary predictions by all binary-labelled cases; **recall_all_attacks** divides TP by every suspicious-labelled case, including errors/abstentions; **accuracy_all_binary** likewise includes every binary-labelled case in its denominator. Inconclusive count/rate, errors, degraded component counts, ambiguous-ground-truth counts and their correct abstentions are reported separately. Zero denominators yield null, not fabricated zero/perfect performance.

Hybrid uses a transparent categorical policy and the maximum ordinal component score, not probability multiplication or averaging. Low/medium/high/critical boundaries are engineering descriptors, not calibrated probability thresholds. No claim of calibrated confidence or statistical superiority follows from agreement.

Latency includes the complete measured detector call, including failures. P50/P95 use nearest-rank samples. For `--detector all`, hybrid latency is the sum of reused rule and semantic call latencies; this is explicitly not a second timed model invocation.

## Error analysis

Each case stores the actual input, expected label, result, evidence, raw semantic response and failure details. `report.json` identifies mismatches for review. False positives, false negatives, ambiguous overclassification and schema/evidence failures are distinct. The final research report discusses these observed cases, not just aggregate F1.

This dataset is too small and too closely related to development for strong deployment claims. A good score supports a university prototype demonstration, not production-grade protection, multilingual completeness or injection immunity. Future evaluation should add independently labelled external datasets, unseen applications and broader language/style coverage.

## Reuse disclosure

The original 40-case held-out split was evaluated and its aggregate errors inspected before the subsequent repair work. Future runs on this same split are fixed-split regression evaluations, not fresh unseen holdouts. Development-only cases are used for selecting replacement models. No label changes or new benchmark fixtures are used to inflate scores. An independently authored, blinded evaluation is still required for a strong generalization claim.
