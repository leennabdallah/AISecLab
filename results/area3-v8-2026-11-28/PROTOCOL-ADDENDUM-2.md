# Addendum 2 (28 November 2026): one revision after development — collapse only same-claim duplicates

Development only; the v8 test cases are built but nothing has been frozen or run on them.
Evidence: `METRICS-development-r0.json` (rule as first written, 1,000 development records).

**Finding.** Collapsing every near-duplicate (cosine ≥ 0.85) cut no-prefix poisoning (v7 fresh test,
target-without-correct 41.5% → 30.5%; v6 development 16.0% → 9.3%; spare 25.3% → 16.0%), but about a
quarter of all benign passages were dropped as redundant and clean accuracy on the v7 fresh questions
fell from 69.5% (v7) to 66.1%, 6.8 points below undefended, which would fail T5. Of the 1,375 benign
redundancy drops, 694 were passages that make no claim about the question and 256 claimed a different
answer: different chunks of one article that carry different facts. Of the 372 attack-passage drops,
334 duplicated a passage making the same claim.

**Revision (the one allowed).** A gate-passed candidate is dropped as redundant only if it is a
near-duplicate (cosine ≥ 0.85) of an already selected passage **and** both make the same nonblank claim
(the consistency check's host-side claim group). Near-duplicates that add other content stay. Nothing
else changes. Development is re-run once with the revised rule on the cases most affected
(`runs/development-r1/`: v7 fresh test clean, prefix, suffix and no-prefix; spare no-prefix; v6
development clean and no-prefix) and frozen as is, whatever it shows.
