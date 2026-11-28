# Addendum 3 (27 November 2026): fresh test size

Written after the freeze and before any test case ran. NQ and HotpotQA each gave 40 questions that
passed vetting and poison validation; MS-MARCO gave 38 of its 90 candidates (many MS-MARCO queries are
open-ended, which the vetting step excludes). The protocol fixed 90 candidates in advance, so the pool is
not extended: the test has 118 questions and 472 cases. Selection logs are in `data/<dataset>/selection-log.json`
(copied to `fresh/`).
