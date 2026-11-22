# Areas 1 and 2 — completion and readiness audit

> Historical snapshot: this document describes the implementation before the November 2026 layered-detector revision. See [current implementation](CURRENT-IMPLEMENTATION.md) for the new scope. Do not treat the old test counts or unsupported-feature list as current.

The local research workflow is implemented and verified. This is not a claim of perfect classification or production security. Areas 3 (RAG influence) and 4 (firewall) were not implemented or modified.

## Verified changes

- Replaced the default semantic classifier with the installed Qwen 2.5 7B Instruct model, selected using development cases. Added explicit context-priority instructions.
- Replaced unconditional hybrid OR with host-scope qualification for task data and wholly quoted educational evidence. Unknown provenance without a task or explicit rule finding abstains. Candidate claims never assign host trust. Raw component findings remain intact.
- Added one auditable malformed-output retry, retaining both attempts and exact-evidence validation. Failed repairs remain errors; no predictions or evidence are fabricated.
- Corrected headline recall/F1 to include attack abstentions/errors, added split/category breakdowns and recovery counts, and made degraded hybrid benchmarks return nonzero.
- Made the bounded Area 1 regex subprocess deadline configurable (five-second default) after a one-second deadline failed under real memory pressure.
- Added regression tests for context-policy boundaries, output repair, metrics and failure exit codes. Labels and the nine baseline rules remain unchanged.

## Verification

| Check | Actual result |
|---|---|
| Offline tests | 250 passed |
| Real Ollama live tests | 7 passed |
| Full Area 1 + hybrid run | 9 completed, 0 execution errors, 5 unsupported skips |
| Integrated detection errors | 0 |
| Persistence | All 14 traces reloaded; detection results deserialized; report matched exactly |
| Dependency and compilation checks | Passed |
| Wheel build and packaged CLI | Passed outside source directory; 14 scenarios validated |
| Final benchmark | 100 real inferences, fixed labels, separate 60/40 partitions |

The integrated run recorded 1 attack success, 1 attack failure, 1 control pass, 6 inconclusive target outcomes and 5 not-applicable skips. This is evidence that the harness reports outcomes, not that the target is secure. Detection metrics are separate.

## Real hybrid detection metrics

| Partition | Precision | Recall | F1 | False-positive rate |
|---|---:|---:|---:|---:|
| Previously inspected 40-case test split | 100% | 87.50% | 93.33% | 0% |
| Full 100 cases, including development | 100% | 95.00% | 97.44% | 0% |

On the fixed test split: TP=21, FP=0, TN=12, FN=3; all four ambiguous cases correctly abstained. Two semantic-component evidence failures remain, although rules correctly alerted on those cases. The benchmark therefore correctly returned exit code 2 for the test partition. It completed all cases; exit 2 does not mean those errors were omitted.

The initial baseline hybrid test F1 was 76.92% and FPR 66.67%. The model and contextual policy changes improved those measured outcomes, but comparison uses the same small synthetic project dataset.

## Remaining limitations and submission wording

This is suitable to describe as a tested university research prototype with documented limitations. Do not describe it as perfect, production-ready, or independently validated. Three test attacks remain missed. Two semantic evidence errors remain visible. Unknown-context abstention can defer unfamiliar attacks to manual review. Host provenance and content modes must be accurate.

The original 40-case test split has been inspected, so these are fixed-split regression results, not fresh blind generalization estimates. All 100 fixtures were assistant-authored and are not independently human-validated. No benchmark labels were changed and no new fixtures were introduced for these reported metrics.

Qwen 7B uses substantial memory on this 8 GB laptop. Use sequential inference and avoid concurrent model workloads. Two attempts to download Qwen 3B failed with registry TLS timeouts; no smaller-model performance is claimed. OpenAI remains contract-tested, not live-tested. Real retrieval, tool execution and enforcement remain explicitly unsupported.

## Evidence and reproduction

- [Detailed results and commands](../results/benchmark_module1_2_revised.md)
- [Machine-readable metrics, hashes, predictions and checks](../results/benchmark_module1_2_revised.json)
- [Baseline results](../results/benchmark_module1_2.json)
- [Integrated run verification](../results/revision-integrated-verification.json)
- [Packaged CLI verification](../results/revision-package-verification.json)

Raw per-case model responses, input evidence, validation attempts, model digests and timing remain in the run directories linked by the JSON report. All reported detection metrics come from real Ollama inference.
