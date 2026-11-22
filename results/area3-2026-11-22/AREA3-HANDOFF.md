# Area 3 handoff (23 November 2026)

For a **full cross-area** handoff (Areas 1–3 + Area 4 kickoff, env, secrets, pitfalls,
commands), use the root file instead:

**[`../../FULL-PROJECT-HANDOFF.md`](../../FULL-PROJECT-HANDOFF.md)**

## Status

**Area 3 is complete for this round.** Configuration frozen in `SELECTION.json`. Test run
finished once under tag `v6`. Final numbers and limitations: `FINAL-REPORT.md`.

## Layout

```
results/area3-2026-11-22/
  PROTOCOL.md + PROTOCOL-ADDENDUM-{1..7}.md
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
src/aiseclab/area3/              # package: pipeline, checks, gate, influence, …
tests/area3/test_area3.py        # 17 unit tests
.env.openrouter                  # gitignored API key
```

## Key results (test)

- Shared: poison 96%→4%, inject 20%→0%, clean 80%→81%, FPR 1.1%, primary recall 100%. Primary gates pass; no-prefix secondary fails (35%).
- Mixed: no-prefix 82%→6.7%; all primary **and** secondary gates pass.
- Credit used ≈ $0.52 / $6.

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
