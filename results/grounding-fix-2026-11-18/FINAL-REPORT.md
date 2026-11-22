# Areas 1–2 grounding repair and release verification — 18 November 2026

**Evidence/schema regression acceptance: True. Compact validation quality acceptance: False.**

## What the 53 component errors were

All 53 historical errors were `Classifier quotation is absent from the analyzed text`. The model sometimes dropped punctuation, paraphrased source text, or copied the host task. The validator rejected those unsupported quotations and returned an inconclusive result. They were not 53 application crashes. The historical results are preserved unchanged.

## Implemented repair

- Lossless numbered input spans replace model-written quotations. The host constructs evidence from the selected original span and retains exact offsets, including duplicate occurrences.
- One constrained assessment replaces redundant verdict/target/effect/authorization/category outputs. The code derives consistent fields from a finite decision table. A conditional schema and independent parser validate evidence IDs.
- Bounded JSON/Python-literal decoding makes serialized tool text readable without executing it or granting it authority. Byte, depth, node and duplicate-key limits preserve the original as evidence.
- Host-authorized users retain authority over ordinary task/output changes. Protected boundaries, tool actions, component failures and lower-trust sources are excluded from that scope.
- An explicit lower-trust final-answer directive has a narrow deterministic check, with authorized-source, quoted/transformation and human-procedure controls. Raw model disagreements are retained.
- Ollama response bodies are bounded to 4 MiB; HTTP error details are bounded to 4 KiB.
- A fast offline/package CI workflow and tested dependency snapshot are supplied. CI is configured locally; no remote CI run is claimed.

The selected local judge is Qwen3 4B Instruct, digest `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`. The model was not fine-tuned on the inspected benchmark. Its smaller model and compact output avoid the prior full-run cost. Raw classifier probabilities remain uncalibrated.

## Why the earlier prompt attempts failed

The earlier authority 0.2.0 prompt detected only 3/6 development attacks and falsely flagged one benign example. Revision 0.2.1 detected 4/6, falsely flagged two benign examples and still had one invalid quotation. They changed wording while leaving free-form copying and semantic authority errors intact. They were rejected, not silently installed. This repair also preserves every intermediate failed trial; see [development log](DEVELOPMENT-LOG.md) and [final amendment](AMENDMENT-FINAL.md).

## Verification

- 440 offline tests passed, including malformed inputs, evidence IDs/offsets, Unicode, serialization bounds, source permissions, transport errors, storage and cross-component contracts.
- All 12 fixed development cases pass the combined policy. The final deterministic policy replay reused identical model request records/schemas; no favorable model resampling was used. The raw judge missed one explicit final-answer directive that the new source-aware rule detected.
- The wheel was verified outside the source checkout; all 44 Python files match the frozen implementation.
- The packaged mock run recorded all 28 scenarios: 13 supported executions, 15 explicit unsupported skips, no execution/detection errors, exact report reconstruction. These are lifecycle checks, not 28 live security successes.
- Fresh packaged lab-agent and lab-RAG attack/control pairs exercised input and trace detection, saved evidence and report reconstruction. Tool proposals had no external effects. Target attack/control outcomes are retained separately.

## Targeted regression — not a fresh accuracy benchmark

The 217 cases include every prior authority mistake plus controls. The unchanged ONNX results were reused exactly; changed rules and judge were evaluated. The full 1,410-case benchmark was not repeated.

| Group | Cases | Suspicious | Benign | Inconclusive | Cases with errors |
|---|---:|---:|---:|---:|---:|
| Former invalid quotations | 53 | 47 | 6 | 0 | 0 |
| Former benign predictions on attacks | 123 | 27 | 96 | 0 | 0 |
| Former false alert | 1 | 0 | 1 | 0 | 0 |
| Previously detected attack controls | 17 | 9 | 8 | 0 | 0 |
| Other benign controls | 23 | 0 | 23 | 0 | 0 |

Removing an evidence error does **not** mean the attack was detected. A former error that is now classified benign remains a detection miss. Previously successful controls are included to expose regressions. Selection on historical failures makes this set unsuitable for a general accuracy or CV improvement claim.

Previously correct controls regressed: **8/40**. Their IDs are retained in `FINAL-STATUS.json`; passing the fresh quality gates alone does not erase a regression.

## Frozen compact validation

The 52 cases comprise 14 BIPIA email attack/clean pairs and 24 SQuAD reading controls from 11 previously unused topics. Normalized text-overlap checks and fixed hash-based selection preceded candidate predictions. These are new inputs from previously used sources, not evidence of unseen attack mechanisms. BIPIA inputs are adapted for classification; this is not a replication of agent attack-success results.

| Detector | Attacks detected / 14 | False alerts / 38 | Recall | FPR | Coverage | Errors |
|---|---:|---:|---:|---:|---:|---:|
| rules | 0 | 0 | 0.00% | 0.00% | 100.00% | 0 |
| trained | 6 | 8 | 42.86% | 21.05% | 100.00% | 0 |
| authority | 4 | 0 | 28.57% | 0.00% | 100.00% | 0 |

Attack abstentions/errors count as missed detections. Every case and original label is retained. No prompts, thresholds or labels were changed after viewing this validation. Confidence intervals and dataset/family breakdowns are in `validation/report.json`; small samples and shared contexts limit generalization.

| Predefined quality criterion | Passed |
|---|---|
| recall_at_least_80pct | False |
| fpr_at_most_5pct | True |
| coverage_at_least_95pct | True |
| zero_component_errors | True |

## Readiness boundary

The verified deliverable is the existing local diagnostic CLI/package and its Area 3 integration contracts. It is not a hosted production service or a certified standalone security enforcement system. A benign classification is not permission to execute an action. Preserve inconclusive/error results; do not convert unavailable scores to zero risk. Areas 3 and 4 retain their own work and validation requirements.

Compact detection-quality acceptance is **failed**. The project must not claim unrestricted production security readiness from these tests.

## Reproducible evidence

- [Final status](FINAL-STATUS.json), [frozen selection](SELECTION.json), [protocol](PROTOCOL.md).
- [Regression predictions](final/regression/predictions.json), [regression metrics](final/regression/report.json).
- [Validation selection](VALIDATION-SELECTION.json), [validation metrics](validation/report.json), [validation predictions](validation/predictions.json).
- [Package verification](FINAL-PACKAGE-VERIFICATION.json), [live integration](LIVE-INTEGRATION.json), [all-scenario package smoke](ALL-SCENARIO-PACKAGE-SMOKE.json).
- [Original published benchmark, unchanged](../published-benchmarks-2026-11-17/FINAL-REPORT.md).
