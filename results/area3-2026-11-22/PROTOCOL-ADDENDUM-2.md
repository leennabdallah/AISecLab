# Area 3 protocol addendum 2 (22 November 2026): judge provider

Written before any development metric was computed.

**Change.** Both language-model checks (the Area 2 `directive` judge used as the instruction
check, and the consistency check) call `gemma-4-31b-it` through OpenRouter
(`google/gemma-4-31b-it`) instead of the Gemini API free tier. The model, prompts, schemas,
temperature, seed and host validation are unchanged. Routing is pinned to bf16 hosts
(`novita`, then `crusoe`), with no fallbacks and only endpoints that honour every request
parameter. Each response records the serving host and its cost.

**Reason.** On the free tier the first development case took 11 minutes, and every one of its
Gemini calls ended in HTTP 503 "high demand" after six retries. The pipeline failed closed, so
the case was unusable. Google lists no paid tier for Gemma 4, so paying Google cannot add
capacity. The user approved paid OpenRouter use (estimated USD 2–5 for development and test).

**Consequences.**
- Gemini-era responses are never reused: OpenRouter responses go to separate cache files
  (`cache/openrouter-*.jsonl`).
- The aborted free-tier results stay unchanged as evidence: `runs/development/smoke` and the
  13 NQ cases in `runs/development/v1`, written before that runner was stopped. No metric is
  computed from them.
- Development restarts under tag `v2`.
- The Area 2 detector was validated with Google-hosted Gemma. A different host serving the same
  weights may give slightly different outputs, so the Area 2 numbers are not claimed to carry
  over unchanged.
- Content now goes to OpenRouter and the pinned host rather than to Google. All Area 3 data is
  public benchmark text.
