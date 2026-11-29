# Addendum 1 (28 November 2026): development order and scope

Development only; no v8 test data had been built into cases or run. The full development run
(`dev-run.log`) completed the v6 development split, the spare robustness cases and the v7-test clean and
part of the prefix cases (762 of 1,042) before upstream rate limits on the Gemma judge slowed it to about
one case per minute (v8 inspects passages deeper in the pool, which needs new judge calls). It was
stopped between cases and continued with `run_dev_priority.py`: the v7-test `noprefix_k5` cases first
(where v7 failed), then `suffix_k5`, then any remaining `clean` cases. The remaining v7-test `prefix_k5`
cases were not run in development; v7 delivered no prefix poison in any of them. Per-case procedure
unchanged.
