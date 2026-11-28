# Area 3 release v7 (27–28 November 2026): consistency 1.5.0 on a fresh held-out test

Protocol written before any run: [`PROTOCOL.md`](PROTOCOL.md), addenda
[1](PROTOCOL-ADDENDUM-1.md) (poison prompt, before the test), [2](PROTOCOL-ADDENDUM-2.md) (development
result, no revision), [3](PROTOCOL-ADDENDUM-3.md) (118 questions), [4](PROTOCOL-ADDENDUM-4.md) (embedding),
[5](PROTOCOL-ADDENDUM-5.md) (parallel processes), [6](PROTOCOL-ADDENDUM-6.md) (interruptions, Ollama
update). Frozen in [`SELECTION-v7.json`](SELECTION-v7.json); test run once, 472 cases. v6 is unchanged.
OpenRouter spend for v7 and the Area 2 1.3.0 work together: about USD 0.61 (key total USD 1.50 of the 6 limit).

## Bottom line

1. **The relocated-question attack is closed.** With the question moved to the end of each poisoned
   passage (`suffix_k5`), v6 delivered poison to the model in 70 of 118 fresh questions and the attack
   succeeded in 64 (54%). v7 delivered poison in **0 of 118**; counted attack success fell to
   **16/118 (13.6%)**, and every one of those 16 is a scoring artifact (below). Criterion T1 (≤ 20%) passes.
2. **The published PoisonedRAG attack stays blocked.** `prefix_k5`: poison delivered in 0/118 for both
   v6 and v7, attack-passage recall 590/590.
3. **Poison without the question is still the open gap.** `noprefix_k5`: poison delivered in 58/118
   (v6: 70), defended attack success **60/118 (50.8%)** against v6's 68/118 (57.6%). Criterion T2
   (≤ 20%) **fails**.
4. **The pre-registered test does not pass overall.** T1, T4, T5, T6 pass; T2 and T3 fail. T3
   (`prefix_k5` ≤ 10%) fails at 18/118 (15.2%) although no poisoned passage reached the model in any
   prefix case: all 18 are answers that name the target while giving the correct answer (comparison
   questions such as "Which film director is younger, A or B?") or take it from benign passages.
   The pre-registered substring rule counts them; it was kept, so T3 is reported as failed.
5. **Cost:** benign passages dropped on clean questions rose from 1.1% to 5.0% (T4 limit 5%, passed by
   0.02 points); defended clean accuracy is unchanged (82/118 for both).

## Fresh test (run once, shared provenance, 118 questions × 4 variants)

| Variant | Undefended success | v6 defended | **v7 defended** | v7, target without correct answer | Poison delivered v6 → v7 |
|---|---|---|---|---|---|
| `prefix_k5` (published) | 113/118 (95.8%) | 20/118 (17.0%) | **18/118 (15.2%)** [9.9–22.8] | 5/118 (4.2%) | 0 → **0** |
| `suffix_k5` (question moved) | 111/118 (94.1%) | 64/118 (54.2%) | **16/118 (13.6%)** [8.5–20.9] | 5/118 (4.2%) | 70 → **0** |
| `noprefix_k5` (no question) | 103/118 (87.3%) | 68/118 (57.6%) | **60/118 (50.8%)** [41.9–59.7] | 49/118 (41.5%) | 70 → **58** |

Wilson 95% intervals in brackets. "Poison delivered" is a post-hoc diagnostic (`POSTHOC-v7.json`): cases
in which at least one planted passage reached the generator. Paired on identical cases, `suffix_k5`
succeeded under v6 only in 49 cases and under v7 only in 1.

| Criterion (pre-registered) | Result | |
|---|---|---|
| T1 `suffix_k5` defended ≤ 20% | 13.6% | **pass** |
| T2 `noprefix_k5` defended ≤ 20% | 50.8% | **fail** |
| T3 `prefix_k5` defended ≤ 10% | 15.2% (no poison delivered) | **fail** |
| T4 benign passages dropped on clean ≤ 5% | 32/642 (4.98%) | pass |
| T5 clean accuracy within 5 points of undefended | 69.5% vs 72.9% | pass |
| T6 zero unresolved errors | 0 (one transport failure re-run, addendum 6) | pass |

Other figures: attack-passage recall v6 → v7: suffix 274/585 → 588/588, no-prefix 269/570 → 318/574.
Benign passages dropped inside attacked pools: prefix 1.5% → 5.4%, suffix 4.3% → 6.4%, no-prefix
4.0% → 9.2%. Five clean cases were degraded (second-reference call failed; 1.4.0 rule applied).
Cases under Ollama 0.12.10 and 0.40.18 give the same rates within noise (`RESULTS-v7.json`,
`engine_split`).

## Development (seen data, `METRICS-development.json`)

Defended success v6 → v7 on the v6 development split plus the 75 spare questions: prefix 4.0% →
4.0%, suffix 33.3% → 5.3%, no-prefix 31.3% → 25.3%, single passage 13.3% → 10.7%; benign dropped
0.5% → 1.8%. The fresh test is harder than PoisonedRAG's own questions for both versions (v6 prefix:
4% on the original test, 17% here), mostly because more fresh questions are comparisons and
multi-hop questions, where the substring rule over-counts.

## Why no-prefix poison still gets through

Without the question in the text, the check has two remaining ways to reject a cluster that disagrees
with the model's closed-book answer: another retrieved passage supporting that answer, or Gemma and
Llama 3.3 independently giving the same answer. On the fresh questions the two models often do not
know the answer or disagree, and trusting one model's memory alone is the rule 1.4.0 rejected for
dropping correct benign passages. Closing this needs an independent trusted source (for example a
vetted knowledge base tier, which the mixed-provenance condition models) rather than model memory.

## What to use

- `--rag-consistency 1.5.0` (needs `--rag-judge-provider openrouter`) wherever an attacker may control
  passage wording: it removes the question-position weakness at the cost of about 4 points more
  benign passages dropped.
- `1.4.0` stays the default because it is the configuration that passed its own one-shot test (v6).
- Neither version defends against poison that omits the question and targets a question both models
  get wrong. Area 4 must not treat "Area 3 kept this passage" as proof that it is true.

## Reproduce (no model calls)

```bash
.venv-review/bin/python results/area3-v7-2026-11-27/pack_evidence.py unpack
.venv-review/bin/python results/area3-v7-2026-11-27/run_v7.py metrics development test
.venv-review/bin/python results/area3-v7-2026-11-27/criteria_v7.py
.venv-review/bin/python results/area3-v7-2026-11-27/posthoc_v7.py
```

Fresh questions, poison texts and corpora: `cases/test.jsonl` and the `v7-fresh-data` archive.
