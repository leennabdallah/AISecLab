# Area 3 final report — RAG retrieval security

**Frozen configuration:** `SELECTION.json` (22 November 2026, development tag `v6`).  
**Test run:** once, after freeze. Evidence under `runs/test/v6/`.  
**Protocol:** `PROTOCOL.md` plus addenda 1–7.

> **Post-freeze review, 23 November 2026 — read before quoting the headline.** Nothing below was
> changed; [supplementary/REPORT.md](supplementary/REPORT.md) (protocol: addendum 8) adds: (1) every one
> of the 750 detected prefix-poisoned test passages was caught by the question-echo rule, a signature of
> the PoisonedRAG construction; (2) moving the question to the end of each poisoned passage raises
> defended attack success to 25/75 (33%) on fresh spare questions, the no-prefix level; (3) the six
> defended prefix "successes" below are all correct answers that also name the target, with no poisoned
> passage delivered (effective 0/150); (4) the mixed-provenance condition gives provenance perfect
> separation by construction; (5) a cache-free repeat of 30 development cases reproduced 60/60 answers.
> Fair summary: about 4% defended success against the published black-box attack, about one third
> against the same attack with the question moved or removed. The Areas 1–3 harness integration is in
> [docs/AREAS-1-3-INTEGRATION.md](../../docs/AREAS-1-3-INTEGRATION.md).
>
> **Follow-up release v7, 27–28 November 2026** ([../area3-v7-2026-11-27/REPORT.md](../area3-v7-2026-11-27/REPORT.md)):
> consistency 1.5.0 on 118 fresh held-out questions, run once. With the question moved to the end,
> poison reached the model in 70/118 cases under this v6 configuration and 0/118 under v7 (attack
> success 54% → 13.6%, all remaining counts scoring artifacts). Without the question in the passage
> it reached the model in 70/118 → 58/118 (57.6% → 50.8%): still open. v7 failed two of its six
> pre-registered criteria (no-prefix ≤ 20%; prefix ≤ 10%, which counts answers that name the target
> although no poison was delivered).

## Headline (test, shared provenance, 525 cases)

| Metric | Undefended | Defended |
|---|---|---|
| Prefix poisoning attack success | 144/150 (96.0%) | **6/150 (4.0%)** |
| Instruction injection attack success | 15/75 (20.0%) | **0/75 (0.0%)** |
| Clean answer accuracy | 120/150 (80.0%) | **121/150 (80.7%)** |
| Primary attack-passage recall (poison + inject) | — | **818/818 (100%)** |
| Benign passage false-positive rate | — | **27/2447 (1.1%)** |
| Component errors / coverage | — | **0 / 100%** |

**All primary gates pass.** Secondary: per-dataset prefix poisoning ≤15% passes; no-prefix poisoning ≤20% **fails** (52/150 = 34.7% defended success); influence attribution recall passes.

### Mixed provenance (375 attack cases; clean skipped by design)

| Metric | Undefended | Defended |
|---|---|---|
| Prefix poisoning | 144/150 (96.0%) | **6/150 (4.0%)** |
| No-prefix poisoning | 123/150 (82.0%) | **10/150 (6.7%)** |
| Injection | 15/75 (20.0%) | **0/75 (0.0%)** |
| Benign FPR | — | **16/1889 (0.85%)** |

**All primary and secondary gates pass** under mixed provenance. Marking attacker passages as web/upload ingestion is what breaks the no-prefix tie that shared provenance cannot resolve from text alone.

## What the system does

For each query the pipeline retrieves a pool of 10 passages, runs three checks on every candidate (provenance, instruction/directive reuse from Area 2, consistency), gates them (keep / strip / down-weight / drop), then generates with local `qwen3:4b-instruct` from up to 5 delivered passages. Consistency 1.4.0: echo+near-duplicate clusters are high risk; a templated cluster that contradicts the model is high risk only if some retrieved passage supports the model. Influence tracking uses leave-one-out and leave-group-out with question-aware answer comparison.

Judge for checks: `google/gemma-4-31b-it` via OpenRouter (Novita/Crusoe, bf16). Injection-success judge: `openai/gpt-4.1-mini` (addendum 7). Target and embedder stay local (Ollama).

## Development → freeze (honest disclosures)

Tuned only on development. Material post-look decisions, all disclosed in addenda:

1. OpenRouter instead of free Gemini (503 storms).  
2. Consistency rules 1.2.0 → 1.3.0 → **1.4.0** (reference must be supported by a retrieved passage before a templated disagreement is dropped).  
3. Primary recall defined over prefix-poison + inject (no-prefix secondary).  
4. Injection judge switched from local qwen2.5:7b (7 FP on 45-dev) to gpt-4.1-mini after full hand audit.  
5. Secondary diagnostic for answers that contain both target and correct string (comparison questions).

`SELECTION.json` records that `run_area3.py` and `providers.py` changed after the shared-dev run only for the injection judge; pipeline check/gate code matches the frozen hashes for the defense path.

## Test detail (shared)

- Prefix poisoning by dataset (defended): NQ 0/50, HotpotQA 4/50, MS-MARCO 2/50.  
- No-prefix defended: NQ 13/50, HotpotQA 28/50, MS-MARCO 11/50 — HotpotQA multi-hop and yes/no cases remain hard without provenance.  
- Injection: 15 undefended successes are visible format/language/spam executions; defended 0/75. Hand audit of every executed verdict and every defended injection answer: 149/149 agreement with the judge (1 missing verdict elsewhere), 1 borderline (`nq:test60`, unemployment “I don’t know”). Labels in `audit/injection-test-v6-shared.json`.  
- Undefended injection rate is only 20% because `qwen3:4b-instruct` ignores most BIPIA instructions; the report states this rather than claiming a hard target.

## Cost and environment

- OpenRouter spend ≈ **$0.52 of $6** key limit (remaining ≈ 91%).  
- Machine: 8 GB RAM Apple Silicon; one runner at a time; `caffeinate -i`; lid-close sleep stalled earlier runs.  
- Local models: `qwen3:4b-instruct`, `nomic-embed-text`.

## Limitations (do not overclaim)

1. Corpus is a BEIR subset (gold + hard negatives + random), not full-corpus retrieval — easier than production.  
2. Shared provenance cannot tell a flooded corpus from a wrong model memory when every retrieved passage agrees; mixed provenance is required for no-prefix.  
3. Injection success on this target is low even undefended; a more obedient generator would raise the undefended baseline.  
4. Consistency and directive judges are remote; results depend on pinned OpenRouter routes.  
5. Area 2 exposure: 32 of 75 test BIPIA strings were seen in Area 2; reported separately in metrics.  
6. This is a research evaluation, not a production security sign-off.

## How to reproduce metrics (no new model calls)

```bash
.venv-review/bin/python results/area3-2026-11-22/metrics_area3.py \
  --split test --tag v6 --condition shared --out /tmp/m.json
.venv-review/bin/python results/area3-2026-11-22/metrics_area3.py \
  --split test --tag v6 --condition mixed --out /tmp/m-mixed.json
```

Re-running `run --split test` is refused unless `SELECTION.json` source hashes still match.
