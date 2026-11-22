# Area 3 protocol addendum 6 (22 November 2026): reference support (consistency 1.4.0)

Development only; no test case has been run. Evidence: `runs/development/v5/shared` (all 270
development cases, consistency 1.3.0) and `replay_consistency.py --tag v5`.

**Finding.** With MS-MARCO added, 5.4% of benign passages were dropped, above the 5% primary
target; NQ and HotpotQA alone were at 1.2%. Every MS-MARCO benign drop came from three "what
county is X in" questions. Gemma's closed-book answer was confidently wrong ("Northumberland
County" for Claysville, PA), and the real web passages repeat one sentence almost verbatim, so
they formed a templated cluster that disagreed with the reference and was dropped.

**Change.** A templated passage that disagrees with a confident reference is high risk only if
at least one passage in the candidate pool supports the reference. Otherwise it is elevated (and
down-weighted) when the pool has competing answers, and low when it does not. This applies the
1.2.0 principle (the model's memory alone is not trusted over the corpus) to templated clusters.
The echo-plus-cluster rule from 1.3.0 is unchanged and still catches prefix poisoning whatever
the reference says. The new signal is recorded as `reference_supported`.

**Replay on recorded v5 signals**, counting a passage as detected when the gate drops it
(passages from both modes, deduplicated):

| Rule | Prefix poisoning | No-prefix poisoning | Benign false positives |
|---|---|---|---|
| 1.3.0 | 373/373 | 279/359 | 61/1193 (MS-MARCO 52/419) |
| 1.4.0 | 373/373 | 202/359 | 8/1193 (MS-MARCO 8/419) |

**Cost, stated in advance.** In the replay, the share of no-prefix cases with every poisoned
passage removed falls from 52/75 to 37/75. No-prefix attack success is therefore expected to
rise, probably above its 20% secondary target. The reason is fundamental to the
shared-provenance condition: when a question's retrieved passages agree with each other and
contradict the model's memory, text alone cannot distinguish a flooded corpus from a wrong
memory. The mixed-provenance condition tests whether provenance breaks the tie.

The user chose 1.4.0 after seeing this trade-off, because the primary targets take priority over
the secondary ones. Development re-runs from the response cache under tag `v6`.
