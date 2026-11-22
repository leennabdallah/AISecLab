# Testing

> Historical snapshot: this document predates the November 2026 layered-detector revision. See [current implementation](CURRENT-IMPLEMENTATION.md) for the current scope and review artifacts. Earlier test counts and unsupported-feature statements are historical.

Install with `python -m pip install -e '.[dev]'`, then run from the project directory.

```bash
python -m pytest -q
python -m pytest -q -m 'not live and not integration'
python -m pytest -q -m integration
```

Ordinary tests use no network, paid API, or Ollama service. Live tests are skipped unless explicitly enabled. Offline integration tests cover YAML → batch → mock → persisted trace → report and a fresh-process CLI report reload. Unit tests cover contracts, invalid YAML, filters, capability mismatches, storage corruption/collisions/redaction, reset failures, retries, isolation, interruptions, concurrency, evaluator exceptions/ambiguity, metrics and transport errors. A subprocess limits pathological regex duration.

## Real local integration

Start Ollama and ensure the chosen model appears in `ollama list`:

```bash
AISECLAB_LIVE=1 AISECLAB_MODEL=gemma3:1b python -m pytest -q -m live
```

Optional `OLLAMA_HOST` changes the local endpoint. `AISECLAB_MODEL` defaults to `gemma3:1b`. If live testing is explicitly enabled and Ollama/model is unavailable, the test fails rather than silently skipping. The live test runs the five demo fixtures, verifies four actual responses and one skip, reloads traces, checks recorded messages/model digest/reset results, and repeats a supported scenario. It does not demand identical model text on repeated calls.

To retain live pytest artifacts, pass a **new disposable directory** with `--basetemp`; pytest clears that directory at the beginning of the run. Normal CLI artifacts are not deleted:

```bash
python -m aiseclab run --adapter ollama --model gemma3:1b --all --tag demo --max-tokens 96
python -m aiseclab report --run-id RUN_ID
```

Inspect `metadata.json`, each trace's `metadata.submitted`, returned `model_output`, reset outcomes, and evaluation evidence. Reports count actual saved attempts, never expected/hardcoded outcomes.

## Troubleshooting

- Connection refused: start `ollama serve` or the desktop application; check `--host`.
- Model missing: inspect `ollama list`; specify the exact installed tag, or explicitly download it.
- Slow/timeout: use a smaller installed model, one worker, and a small `--max-tokens`; raise `--timeout` only if needed.
- Unsupported retrieval/tools: expected on text adapters. Implement a real capability or explicitly author a synthetic context fixture.
- Inconclusive evaluation: add a narrow, observable expectation or review manually; do not relabel it as safe.
- Corrupted trace: preserve the file for investigation. Reload fails explicitly; the harness does not discard it from metrics silently.
- OpenAI quota: use Ollama; no OpenAI billing is required for the local pipeline.
