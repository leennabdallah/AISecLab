# Addendum 4 (27 November 2026): embedding the fresh corpora

Before any test case ran. `run_v7.py index` failed because the Ollama 0.12.10 `nomic-embed-text` runner
aborted (SIGABRT) on some request batches, including during `truncate: true` handling of long passages.
`run_v7.py` is frozen, so the indexes were built by a separate script, `build_index.py`, in the same
layout `run_v7.py` loads, with the same embedder configuration:

- a batch that fails twice is embedded one passage per request (NQ: 20 of 69 batches, HotpotQA: 2,
  MS-MARCO: none);
- a passage that still fails is embedded from its opening, cut on the host to the first 6,000, 4,500,
  3,000 or 2,000 characters, which is what `truncate: true` does to the token sequence. This applied to
  5 NQ passages, listed in `index/nq/host-truncated.json`. Checks and generation always receive the full
  passage, as before.

`find_embed_failures.py` and `EMBED-FAILURES.json` document the diagnosis (single-passage failures that
did not repeat were caused by the runner restarting, not by their content). Ollama now runs with
`OLLAMA_NUM_PARALLEL=1`.
