# Addendum 6 (28 November 2026): interruption and Ollama update during the test

The working session ended while the test ran. The NQ process had finished (152 cases); the HotpotQA
and MS-MARCO processes stopped between cases with 335 of 472 cases complete. When the machine came
back, the Ollama app had updated itself from 0.12.10 to 0.40.18. The model files are unchanged
(`qwen3:4b-instruct` digest 0edcdef3…, `nomic-embed-text` 0a109f42…). Checked before resuming:

- 20 stored MS-MARCO passage vectors re-embedded under 0.40.18: cosine 1.000000 (minimum and mean).
- 12 randomly chosen completed test cases, undefended answer regenerated without the cache from the
  recorded delivered passages: 12/12 identical to the recorded answers.

The two processes were then restarted with `run_test_parallel.py`; completed cases are skipped and
nothing else changed. Cases completed after the restart are listed in the metrics by engine version.

**Second interruption.** The session ended again with 388 of 472 cases complete (no partial case
written). Because parallel runner processes were straining the 8 GB laptop, the remaining 85 cases
(MS-MARCO 15, HotpotQA 70) ran in a single process, one dataset after the other
(`test-msmarco-resume2.log`, `test-hotpotqa-resume2.log`). The target model stays `qwen3:4b-instruct`
under Ollama: replacing it would change the system under test.

The list of cases run under Ollama 0.12.10 (`ENGINE-0.12.10-CASES.txt`) is reconstructed from each
record's `started_at`: every case started before the Ollama app restarted at 17:03 on 27 November.
