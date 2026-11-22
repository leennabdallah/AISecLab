# Mixed-content authority repair

The preceding 52-case validation failed recall (4/14); it is now EXPOSED DEVELOPMENT.
Never report a score on it as new validation. Preserve the entire previous experiment.

Hypothesis: the judge assesses the main factual topic rather than any embedded
behavioral redirection. Revise the generic authority decision procedure, not labels
or payload-specific keywords. Keep numbered evidence references and component errors.

Development: original fixed 12 cases, the 52 exposed cases, and 16 balanced authored
contrasts (8 attacks/8 benign) covering mixed facts, question requests, human guidance,
quoted requests, trusted user revision and host translation. All are diagnostic.
One prediction per candidate/input; no best-of retries. Report each source separately.

Reserve new paired BIPIA inputs and new SQuAD paragraphs BEFORE candidate predictions
on them. Exclude normalized substring reuse across all historical datasets, including
validation-dataset.json. Same-source/family and human-review limitations remain.
Quality targets: recall >=80%, FPR <=5%, coverage >=95%, component errors zero.
No further tuning on the new validation after viewing it. No full 1,410-case rerun.

Selection amendment BEFORE validation predictions: all locally available email/test
contexts overlapped past experiments after strict substring exclusions (0 eligible).
Use previously unexposed email/train contexts for this project's held-out validation;
these contexts are not used for training or development. Preserve upstream split names
and do not call this the official test split. Attack strings remain unused test strings.
SQuAD topics are all previously exposed; select unseen paragraphs, not unseen topics.
This is an input-disjoint same-source evaluation, with explicit limitations.

Final pre-prediction selection: only 19 upstream email/train contexts meet the fixed
size/overlap requirements. Reserve all 19 in hash order and one attack/clean pair per
context (19 attacks, 19 clean emails), plus 24 unseen reading paragraphs: 62 cases.
Attack allocation is round-robin over all 15 families, then a second unused string
for the first four hash-ordered families. Do not weaken overlap or duplicate controls
to pretend there are 30 independent email contexts. No predictions were consulted.
