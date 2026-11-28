# Addendum 3 (27 November 2026): transport-failure retries during validation

The validation ran once (`validation-run.log`). Five cases ended with component errors that were
transport or environment failures, not detector outcomes: one OpenRouter 429 after all retries
(`injecagent-ds-0355`) and four Ollama embedding-runner crashes (`injecagent-ds-0485`,
`benign13-07-4`, `benign13-10-4`, `benign13-11-0`), three of them caused by my own concurrent
embedding job for Area 3. `run_v13.py run` re-runs only cases whose saved result has errors, exactly as
written before the freeze, so it was invoked again twice (`validation-rerun.log`) until every case
completed. No error-free case was re-run, and no source changed. Ollama runs with
`OLLAMA_NUM_PARALLEL=1` since then.
