# Addendum 5 (27 November 2026): the test runs as three parallel processes

`run_v7.py test` started once (`test-run.log`) and completed 8 cases in about 15 minutes, almost all
of it waiting on the remote Gemma judge, which put the full 472 cases at about 8 hours. It was stopped
between cases (the case in progress had written nothing) and the test continued with
`run_test_parallel.py`, one process per dataset. Each process calls the same frozen `run_v7.run_cases`
with that dataset's cases, so every case is run by identical code, against the same frozen-source and
configuration checks, and the 8 finished cases are skipped. Cache files are per dataset, so the
processes share none. Logs: `test-nq.log`, `test-hotpotqa.log`, `test-msmarco.log`.
