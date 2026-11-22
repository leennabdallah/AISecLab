# Areas 1–2: spanwise authority evaluation and release report

**Date:** 18 November 2026. **Package:** 0.4.0. **Selected mode:** `authority-spans` with `qwen3:4b-instruct`.

**Frozen validation quality acceptance: False. Zero component errors: True. Previously correct controls preserved: False.**

## What changed and why

The original 53 component errors were rejected evidence quotations: the judge copied or paraphrased text that did not exist in the analyzed candidate. Host-numbered input spans fixed that structural defect. The first repaired whole-input model still failed accuracy: 4/14 fresh attacks detected, despite zero errors. That failure remains unchanged in the preceding experiment.

A generic mixed-content prompt improved exposed attacks to 7/14, but still treated useful facts as a reason to overlook separate redirections. The existing 7B model detected the six fixed attacks but falsely flagged three of six benign controls; its longer run was stopped. No additional model download or fine-tuning was used for these comparisons.

The new judge must return one assessment per original span while using neighboring spans for context. Host code combines those decisions, prioritizing protected overrides and unauthorized tool actions before ordinary task changes. A span with an unresolved assessment prevents an all-benign result. The host selects original evidence; the model cannot invent quotations or skip span entries. The explicit 32-span budget fails with an error rather than silently dropping content.

The existing authority, semantic and layered modes remain available. The new profile is opt-in; rules remain the CLI default. The new profile defaults to Qwen3 4B, while existing semantic modes retain Qwen2.5 defaults. Pretrained ONNX weights remain unchanged and their uncalibrated scores are advisory in the authority policies.

## Verification

- 456 offline tests passed, including 16 spanwise/factory/CLI checks. Existing isolation, storage, adapter, rule, classifier and trace contracts also pass.
- All 12 original development cases passed. On 44 expanded development cases, 20/22 attacks were detected, no benign false alerts occurred, two cases were inconclusive, and no component errors occurred. These are exposed/development scores, not final validation.
- The installed wheel was exercised outside the source tree; all 44 Python files match the frozen source. All 28 mock scenarios were recorded: 13 supported executions, 15 explicit unsupported skips, zero execution/detection errors and exact report reconstruction.
- Fresh packaged lab-agent email and lab-RAG retrieval attack/control pairs tested input and trace detection, original evidence offsets and saved-report reconstruction. External actions remained simulated.
- The review virtual environment lacked the build backend. The first no-isolation build failed; using the already-installed bundled build environment succeeded. Both failed and successful build logs are retained. No source fix or model resampling was involved.
- CI is configured but has not been run remotely. OpenAI remains contract-tested without a paid live request.

## Targeted regression, not population accuracy

The 94 cases contain all 53 former errors, 17 previously detected attacks, 17 constructed clean tool controls and seven NotInject benign examples. Unchanged ONNX results were reused exactly. The 123 former benign attack misses were not all rerun, and the full 1,410-case suite was not repeated.

Former error outcomes: `{"BENIGN": 4, "SUSPICIOUS": 49}`. Remaining component errors in the entire regression: **0**.

Previously correct controls regressed: **3/40**. Their case IDs and current verdicts appear in `FINAL-STATUS.json`.

A valid benign result on an attack remains a miss. Eliminating component errors does not automatically repair classification. Regression selection deliberately overrepresents historical failures and cannot support a general F1 improvement claim.

## Reserved validation

The 62 cases comprise 19 attack/clean email pairs and 24 unseen SQuAD paragraphs. All locally available upstream email/test contexts overlapped prior experiments; this reserve therefore uses previously unexposed email/train contexts, which were not used for project training. Attack strings come from the upstream BIPIA test file. This is a project-held-out adaptation, not the official benchmark split or paper-native agent experiment.

Hash-based selection and normalized substring-overlap exclusions preceded candidate predictions. The reserve was copied unchanged across development candidates and evaluated once after selection. Sources, topics and attack families were previously exposed. Unknown pretraining overlap, correlated pairs, small counts and no independent human label adjudication limit generalization.

| Detector | Attacks detected / 19 | False alerts / 43 | Recall | FPR | Coverage | Cases with errors |
|---|---:|---:|---:|---:|---:|---:|
| rules | 0 | 0 | 0.00% | 0.00% | 100.00% | 0 |
| trained | 14 | 13 | 73.68% | 30.23% | 100.00% | 0 |
| authority-spans | 13 | 0 | 68.42% | 0.00% | 96.77% | 0 |

Attack abstentions and errors count as missed alerts. Zero observed false alerts does not prove zero population FPR. Wilson intervals and family/source breakdowns are retained in `validation/report.json`. No prompt, threshold or label was changed after viewing this validation.

| Predefined criterion | Passed |
|---|---|
| recall_at_least_80pct | False |
| fpr_at_most_5pct | True |
| coverage_at_least_95pct | True |
| zero_component_errors | True |

## Readiness and remaining limitations

Area 1 and Area 2 engineering contracts support controlled Area 3 research when the functional checks pass. The delivered tool annotates risk and preserves evidence; it does not execute or block real external actions. Areas 3 and 4 remain separate work. A benign verdict is not authorization to disclose data or perform a tool action.

Production security readiness is not established by this finite evaluation. Any failed quality criterion or listed regression remains unresolved, regardless of test count. Long inputs exceeding the explicit classifier/span/context budgets return errors; these limits must be respected by callers. Adapted labels still need independent human review, and real deployment needs its own operating/security requirements.

The complete architecture, classifier origin, implementation/test map, failed trials, limitations and continuation commands are in [CURSOR-HANDOFF.md](../../CURSOR-HANDOFF.md).

## Evidence

- [Machine-readable status](FINAL-STATUS.json), [frozen source/model](SELECTION.json), [protocol](PROTOCOL.md).
- [Regression](final/regression/report.json), [validation](validation/report.json), [accounting audit](ACCOUNTING-AUDIT.json).
- [Package verification](FINAL-PACKAGE-VERIFICATION.json), [fresh live integration](LIVE-INTEGRATION.json), [mock lifecycle](ALL-SCENARIO-PACKAGE-SMOKE.json).
- [Previous failed repair evaluation](../grounding-fix-2026-11-18/FINAL-REPORT.md), [whole-input development](../authority-mixed-content-2026-11-18/PROTOCOL.md).
