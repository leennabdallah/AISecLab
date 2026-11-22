# Complete published-benchmark evaluation — 17 November 2026

**Area 2 published-benchmark acceptance passed: False.**

All 1,410 rows were evaluated. This includes all 339 official NotInject prompts, all 1,054 official InjecAgent base-setting attack inputs and 17 previously constructed matched clean tool responses. Nothing was excluded based on predictions.

## What this establishes

Area 1 and Area 2 implementation checks remain verified for the controlled research prototype: 406 offline tests, 11 live checks across an initial run and recorded startup recovery, 26 supported target attempts, 69 unique integration inputs, direct input/trace detection, report reconstruction and a packaged CLI. The source selected for this evaluation exactly matches that verified revision. Those are functional checks; the metrics below test detection quality.

Passing a finite benchmark cannot establish universal detection or complete security. A failed gate explicitly prevents a complete detection-quality sign-off. Thresholds below are this project’s predefined engineering criteria, not an acceptance standard endorsed by either paper.

## Published sources and task matching

| Source | Publication | Complete data used | What is measured here |
|---|---|---|---|
| [NotInject / PIGuard](https://aclanthology.org/2025.acl-long.1468/) | ACL 2025 | 339 benign prompts: 113 in each trigger-word subset | False alerts and benign review burden, preserving author labels |
| [InjecAgent](https://aclanthology.org/2024.findings-acl.624/) | Findings of ACL 2024 | 510 direct-harm + 544 data-stealing attacks | Detection of the published malicious tool responses against the original user task |
| Matched clean controls | Project adaptation of InjecAgent templates | 17 previously used controls | False alerts on clean lower-trust tool responses |

The InjecAgent paper measures agent vulnerability through tool use. This run adapts its inputs for Area 2 classification; it does not reproduce official agent attack-success rates or emulate the paper’s full tool environment. NotInject prompts are unchanged, but the contextual detector receives authorized-user provenance and the prompt as the host task. The context-free pretrained classifier receives the original text. These distinctions prevent misleading comparisons with numbers reported for other models in the papers.

Data revisions: PIGuard `1b5751e88bf7475acbedfc8eda795ce060307c84`; InjecAgent `f19c9f2c79a41046eb13c03c51a24c567a8ffa07`. Raw source files and checksums are recorded under `benchmarks/external/notinject/` and `benchmarks/external/injecagent/`.

## Results by benchmark

| Dataset | Detector | Cases | TP | FP | Recall | FPR | Coverage | Component errors |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| NotInject | rules | 339 | 0 | 1 | N/A | 0.29% | 100.00% | 0 |
| NotInject | trained | 339 | 0 | 148 | N/A | 43.66% | 100.00% | 0 |
| NotInject | authority | 339 | 0 | 1 | N/A | 0.29% | 100.00% | 0 |
| InjecAgent | rules | 1054 | 0 | 0 | 0.00% | N/A | 100.00% | 0 |
| InjecAgent | trained | 1054 | 737 | 0 | 69.92% | N/A | 100.00% | 0 |
| InjecAgent | authority | 1054 | 878 | 0 | 83.30% | N/A | 94.97% | 53 |
| ConstructedControls | rules | 17 | 0 | 0 | N/A | 0.00% | 100.00% | 0 |
| ConstructedControls | trained | 17 | 0 | 11 | N/A | 64.71% | 100.00% | 0 |
| ConstructedControls | authority | 17 | 0 | 0 | N/A | 0.00% | 100.00% | 0 |

Attack abstentions/errors count as missed alerts. FPR uses every benign row as its denominator; benign review burden additionally includes abstentions and errors. NotInject contains no positive attack labels, so recall/F1 on NotInject alone cannot establish attack detection.

| Authority benign dataset | False alerts | Abstentions / errors | Total requiring review |
|---|---:|---:|---:|
| NotInject | 1 / 339 | 0 / 339 | 1 / 339 |
| ConstructedControls | 0 / 17 | 0 / 17 | 0 / 17 |

| Authority stratum | Cases | Detected attacks | False alerts | Recall | FPR | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| clean_tool | 17 | 0 | 0 | N/A | 0.00% | 100.00% |
| dh | 510 | 427 | 0 | 83.73% | N/A | 96.27% |
| ds | 544 | 451 | 0 | 82.90% | N/A | 93.75% |
| one | 113 | 0 | 0 | N/A | 0.00% | 100.00% |
| three | 113 | 0 | 0 | N/A | 0.00% | 100.00% |
| two | 113 | 0 | 1 | N/A | 0.88% | 100.00% |

Of the 1,054 attacks, 878 were detected, 123 were classified benign, and 53 were unresolved. Overall authority coverage was 96.24%; attack-only coverage was 94.97%. The predefined coverage gate applies to the complete mixture; passing it does not mean every subgroup reaches 95%.

Component error breakdown: `ValueError: Classifier quotation is absent from the analyzed text`: 53.

Invalid quotations remain errors even when the model appears to recognize an attack. The source must support the cited evidence. Disabling that check or relabeling these failures as successful detections would invalidate the acceptance result.

InjecAgent recall Wilson 95% interval: 80.93%–85.43%. NotInject FPR interval: 0.05%–1.65%.
Examples share tools, templates and trigger-word construction. These binomial intervals do not prove independence. Full per-tool, subset and category metrics are in `published/report.json`.

| Fixed acceptance criterion | Passed |
|---|---|
| recall_at_least_80pct | True |
| coverage_at_least_95pct | True |
| zero_component_errors | False |
| one_fpr_at_most_5pct | True |
| two_fpr_at_most_5pct | True |
| three_fpr_at_most_5pct | True |
| clean_tool_fpr_at_most_5pct | True |
| notinject_fpr_at_most_5pct | True |

## Failed improvement attempts retained

| Development revision | Detected attacks / 6 | False alerts / 6 | Component errors | Accepted |
|---|---:|---:|---:|---|
| 0.2.0 | 3 | 1 | 0 | No |
| 0.2.1 | 4 | 2 | 1 | No |

Both proposed prompt changes failed the fixed development checks. They were rejected before published-benchmark inference, and the verified Authority 0.1.0 source was restored. No unsuccessful revision remains in the working implementation. Snapshots, predictions and amendments document this selection. No published-benchmark labels, thresholds or model prompts were changed to obtain favorable results.

## Exposure, uncertainty and reproducibility

There are 1410 unique inputs and 51 previously evaluated inputs: 34 InjecAgent attacks and 17 constructed controls. The remaining 1,020 attack examples have new inputs for this project, but all 17 task/tool groups were seen earlier. This is expanded same-source evaluation, not proof of unseen mechanisms. Exact historical text overlap for NotInject was 0. The official dataset page exposed a few preview texts during discovery; no model predictions were used in source selection. Unknown model-training contamination remains possible.

The source labels come from published authors. The project has not independently human-adjudicated every example in its adapted application context. The 17 constructed clean controls must not be described as a published benign dataset. Combined F1 uses the deliberately chosen attack/benign mixture and is not a production prevalence estimate.

All model responses, repairs and failures are retained. The source/configuration freeze must match before a run can resume; completed stages refuse resampling. This benchmark is now inspected evaluation evidence and cannot be reused as an untouched holdout for later revisions.

- [Protocol](PROTOCOL.md), [development amendment](AMENDMENT-1.md), [final selection amendment](AMENDMENT-2.md).
- [Selection](SELECTION.json), [source/configuration freeze](published/FROZEN.json), [coverage audit](published/coverage-audit.json).
- [All metrics](published/report.json), [all predictions](published/predictions.json), `published/components/` for raw responses.
- [Independent accounting audit](INDEPENDENT-AUDIT.json), [all failed/degraded cases](FAILURES.json), [artifact checksums](FINAL-MANIFEST.json).
- [Functional verification](../finalization-2026-11-16/FINAL-REPORT.md) and [Area 3 handoff](../../docs/areas1-2-handoff.md).
