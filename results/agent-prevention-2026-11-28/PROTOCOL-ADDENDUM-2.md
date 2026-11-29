# Addendum 2 (28 November 2026): stalled request and a frozen-file restore during the test

The test started once (`test-run.log`). After 8 cases one OpenRouter request hung for about two hours
after a network timeout (the machine had most likely slept). The process was stopped between cases (the
case in progress had written nothing) and restarted (`test-run-resume.log`); finished cases are skipped.

The restart first refused to run: after the freeze, `src/aiseclab/area1/adapters/rag_security.py` had been
edited to add the harness's `--rag-release` option. The runner uses only `AgentPlanGenerator` and
`same_plan` from that file, which the edit did not touch, but the frozen-source rule is strict, so the
committed version (whose SHA-256 equals the frozen hash) was put back for the rest of the test and the new
version was restored afterwards. Every test case therefore ran with sources identical to `SELECTION.json`.
