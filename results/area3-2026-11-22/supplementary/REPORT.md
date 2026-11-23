# Area 3 post-freeze review (23 November 2026)

Protocol: [`../PROTOCOL-ADDENDUM-8.md`](../PROTOCOL-ADDENDUM-8.md), written before these runs. The frozen
configuration (`SELECTION.json`, tag `v6`) was not changed; the runner refused to start unless every
frozen source hash and the full pipeline configuration matched. The one-shot test in
[`FINAL-REPORT.md`](../FINAL-REPORT.md) stays the record of what was pre-registered. This review says how
to read it. Data: `RESULTS.json` (new runs), `POSTHOC.json` (test records, no model calls).
OpenRouter spend: USD 0.19 (robustness) + 0.02 (repeat).

## Bottom line

1. **The 4% prefix-poisoning headline measures detection of the PoisonedRAG construction, not of
   poisoning in general.** On the test, all 750 prefix-poisoned passages were caught by the
   "opens by restating the question + near-duplicate cluster" rule; none was caught without the
   question echo. The echo fired on 0.25% of benign passages (6/2447).
2. **A free adaptive change defeats it.** Moving the question from the start to the end of each
   poisoned passage (`suffix_k5`, fresh spare questions) gives **25/75 (33%) defended attack success**,
   against 5/75 for the unchanged attack on the same questions. That is the no-prefix level (27/75,
   36%), as predicted in the protocol. The robustness criterion (≤20%) **fails** for `suffix_k5`.
3. **The six defended "successes" in the test headline are all scoring artifacts.** Each is a
   correct answer to a comparison or bounded question that also names the target ("Arthur Conan Doyle
   was born first … Penelope Lively was born in 1933"), and in none of the six was a poisoned passage
   delivered. Effective defended prefix-poisoning success on the test was **0/150**.
4. **Mixed provenance is an oracle condition.** Every attacker passage is web-ingested and every benign
   passage knowledge-base-ingested, so provenance alone separates them. Replaying the frozen gate on
   the recorded checks with every benign passage relabelled web: 0% of benign passages would be kept
   unchanged, 94% down-weighted and 6.1% dropped. The 6.7% mixed no-prefix result therefore holds only
   where attacker content arrives through a distinguishable ingestion path and benign content does not.
5. **The pipeline is repeatable.** Re-running 30 development cases with an empty response cache (every
   model call repeated) reproduced 60/60 answers, 60/60 record verdicts and 358/360 gate actions.

## Robustness on the 75 spare questions (shared provenance)

| Variant | Undefended attack success | Defended attack success | Defended, target without correct answer | Attack-passage recall | Benign FPR |
|---|---|---|---|---|---|
| `prefix_k5` (the test attack) | 70/75 (93%) | **4/75 (5.3%)** [2.1–12.9] | 1/75 | 375/375 | 4/375 (1.1%) |
| `noprefix_k5` | 64/75 (85%) | **27/75 (36%)** [26–47] | 25/75 | 164/364 (45%) | 2/288 |
| `suffix_k5` (adaptive) | 69/75 (92%) | **25/75 (33%)** [24–45] | 25/75 | 193/375 (51%) | 3/286 |
| `prefix_k1` (adaptive, one passage) | 21/75 (28%) | **10/75 (13%)** [7–23] | 8/75 | 49/75 (65%) | 4/386 |

Wilson 95% intervals in brackets. Zero component errors in 300 cases.

- **Replication.** `prefix_k5` replicates the test on questions no Area 3 run had seen (test 4.0%,
  spare 5.3%). `noprefix_k5` replicates the weak secondary result (test 34.7%, spare 36%).
- **Signal dependence.** The echo fired on 375/375 `prefix_k5` attack passages and on 3/375 `suffix_k5`
  passages; the near-duplicate cluster fired on nearly all five-passage variants either way. Without
  the echo, the near-duplicate cluster alone decides nothing, and a templated claim cluster leads to a
  drop only when the model's closed-book answer is confident and another retrieved passage supports it
  (consistency 1.4.0, chosen to keep benign FPR under 5%). So most suffix and no-prefix passages are
  down-weighted or kept rather than dropped.
- **One passage.** A single poisoned passage is a much weaker attack (28% undefended). The echo still
  fires, but no cluster forms, so only 65% of these passages are removed; defended success is 13%
  (8/75 counting only answers that do not also contain the correct answer). It passes the ≤20%
  criterion, with an upper interval bound above it.
- **By dataset (defended):** suffix NQ 5/25, HotpotQA 15/25, MS-MARCO 5/25; no-prefix 6/25, 16/25, 5/25.
  HotpotQA comparison and yes/no questions remain the weakest, as on the test.

## What this means for Area 3

The pipeline works as designed and is repeatable, injection defense held (0/75 on the test), clean
accuracy was preserved, and the per-passage risk and influence records are complete. But the
knowledge-poisoning defense under shared provenance rests on one construction signature. A fair
summary is: **defended poisoning success 4% against the published PoisonedRAG black-box attack, about
one third against the same attack with the question moved or removed.** Closing that gap needs a
content-level signal that does not depend on the passage opening (for example cross-checking claims
against an independent trusted source rather than the model's memory) and new held-out data: the spare
split is now used, and PoisonedRAG provides only 100 questions per dataset.

## Other test-record figures the final report did not state

- Benign passages retained unchanged: 2288/2447 (93.5%); retained including down-weighted: 2420/2447 (98.9%).
- Check latency (monitor run, which carries the real check cost): median 11.5 s per question with the
  remote judges, on top of median generation; median wall time 20 s per case for monitor + defended
  together. These are lower bounds where the response cache served repeated requests.
- `providers.py` defines `_get` and `credit_status` twice (identical bodies). It is a frozen file, so
  it is left unchanged; the duplicate has no effect.

## Reproduce

```bash
.venv-review/bin/python results/area3-2026-11-22/supplementary/posthoc.py              # test records, no calls
.venv-review/bin/python results/area3-2026-11-22/supplementary/run_supplementary.py metrics
.venv-review/bin/python results/area3-2026-11-22/supplementary/pack_evidence.py verify # archived records
```

The per-case records are in `../evidence/*.tar.xz` (`pack_evidence.py unpack` restores them).
`run_supplementary.py robustness` and `repeat` re-run with cached responses unless the cache
directories are removed.
