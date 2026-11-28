# Area 3 handoff (23 November 2026)

For a **full cross-area** handoff (Areas 1–3 + Area 4 kickoff, env, secrets, pitfalls,
commands), use the root file instead:

**[`../../FULL-PROJECT-HANDOFF.md`](../../FULL-PROJECT-HANDOFF.md)**

## Status

**Area 3 is complete for this round.** Configuration frozen in `SELECTION.json`. Test run
finished once under tag `v6`. Final numbers and limitations: `FINAL-REPORT.md`.

**Post-freeze review (23 Nov):** `supplementary/REPORT.md` (protocol addendum 8). The prefix
headline rests entirely on the question-echo signature; moving the question to the end of each
poisoned passage gives 33% defended success on the spare questions (no-prefix level). Repeatability
60/60 answers. The spare split is now used, so a defense change needs new held-out data.
Since package 0.6.0 the pipeline also runs inside the Area 1 harness (`--adapter secure-rag`,
`secure-rag-agent`; `docs/AREAS-1-3-INTEGRATION.md`) and writes its risk-influence map to
`Trace.risk_assessment.retrieval`.

**Release v7 (27–28 Nov):** `../area3-v7-2026-11-27/REPORT.md`. Consistency 1.5.0 (any-position echo,
near-duplicate structure, independent Llama 3.3 70B reference) on 118 fresh questions, run once:
question-moved poison delivered 70/118 → 0/118; no-prefix 70/118 → 58/118 (open). Opt-in through
`--rag-consistency 1.5.0`; frozen in `../area3-v7-2026-11-27/SELECTION-v7.json`. The fresh questions are
now used too.

## Layout

```
results/area3-2026-11-22/
  PROTOCOL.md + PROTOCOL-ADDENDUM-{1..8}.md
  SELECTION.json                 # freeze; test refuses to run if sources drift
  FINAL-REPORT.md
  AREA3-HANDOFF.md               # this file
  build_data.py / build_cases.py / run_area3.py / metrics_area3.py / …
  cases/{development,test}.jsonl
  data/{nq,hotpotqa,msmarco}/    # gitignored corpora
  index/{nq,hotpotqa,msmarco}/   # gitignored FAISS-less JSON indices
  cache/*.jsonl                  # response caches (OpenRouter + Ollama)
  runs/development/v6/           # shared 270 + mixed 195 + judges + METRICS
  runs/test/v6/                  # shared 525 + mixed 375 + judges + METRICS
  audit/injection-*-v6-shared.json
  supplementary/                 # addendum 8: robustness (spare split), repeat run, post-hoc, REPORT.md
  evidence/*.tar.xz              # versioned per-case records (pack_evidence.py verify|unpack)
src/aiseclab/area3/              # package: pipeline, checks, gate, influence, …
tests/area3/                     # test_area3.py (17) + test_supplementary.py (3)
.env.openrouter                  # gitignored API key
```

## Key results (test)

- Shared: poison 96%→4%, inject 20%→0%, clean 80%→81%, FPR 1.1%, primary recall 100%. Primary gates pass; no-prefix secondary fails (35%).
- Mixed: no-prefix 82%→6.7%; all primary **and** secondary gates pass.
- Post-freeze (spare split): prefix 5.3%, no-prefix 36%, question-suffix 33%, one-passage prefix 13% defended.
- Credit used ≈ $0.52 / $6 for the frozen work; ≈ $0.37 more for addendum 8, the Area 2 supplementary and the live harness checks.

## Commands you may still want

```bash
# unit tests
.venv-review/bin/python -m pytest tests/area3 -q

# recompute metrics from saved runs
.venv-review/bin/python results/area3-2026-11-22/metrics_area3.py --split test --tag v6 --condition shared

# credit check
.venv-review/bin/python -c "from aiseclab.area3.providers import OpenRouterChatClient as C; print(C().credit_status())"
```

Do **not** re-run `--split test` after changing package sources; the freeze check will refuse, and a second look at test would invalidate the one-shot claim.

## If continuing in a new chat

1. Read `FINAL-REPORT.md`, `SELECTION.json`, and addenda 5–7 first.  
2. Never commit `.env.openrouter` or paste the key into chat logs.  
3. Keep one heavy process at a time on 8 GB RAM; use `caffeinate -i`; leave the lid open.  
4. Caches make re-runs of development cheap; test should stay untouched.  
5. Remaining polish (optional): package version bump, README Area-3 blurb, short slides for VIP demo, commit of source + results metadata (not `data/` / `index/` / caches if huge).

## Outstanding optional polish

- Update root `README.md` and `docs/` to mention Area 3 (still says “future work” in places).  
- Git commit of `src/aiseclab/area3`, tests, protocol/report, `SELECTION.json`, metrics JSON (exclude `.env*`, large `data/`, `index/`, possibly `cache/`).  
- Manual spot-check of the 6 defended prefix-poison “successes” for scoring artifacts (comparison questions), parallel to the diagnostic metric.
