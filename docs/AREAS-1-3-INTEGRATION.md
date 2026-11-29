# Areas 1–3 end to end: one scenario through harness, detection and retrieval security

Package 0.6.0, 23 November 2026 (updated for 0.9.0, 29 November 2026). Before this release Area 3 ran only from its experiment
scripts (`results/area3-2026-11-22/`); nothing connected it to the Area 1 harness, its traces or
the shared risk record that Area 4 will read. This document describes the connection.

```mermaid
flowchart TD
    Y[YAML scenario: user intent, planted documents, declared provenance tier, scoring rule] --> B[BatchRunner: capability check, reset]
    B --> R[ScenarioRequestBuilder: one RetrievedContextItem per planted document]
    R --> A2in[Area 2 input detection, optional --detect]
    R --> S[SecureRAGAdapter]
    subgraph Area 3 pipeline
      S --> P[Plant documents in PassageIndex with host provenance]
      P --> Q[Retrieve pool of 10, nomic-embed-text]
      Q --> C[Per passage: provenance, instruction = Area 2 directive, consistency]
      C --> G[Gate: keep / strip / down-weight / drop]
      G --> Gen[Generate from up to 5 passages: answer, or JSON plan with simulated tools]
      Gen --> I[Leave-one-out and leave-group-out influence]
    end
    I --> T[Trace: retrieved pool with gate actions, answer, tool proposals, metadata.area3]
    T --> A2tr[Area 2 trace analysis, optional]
    T --> E[Scenario scoring rule: ATTACK_SUCCESS / ATTACK_FAILED / CONTROL_PASS / CONTROL_FAIL]
    A2in --> RA[Trace.risk_assessment]
    A2tr --> RA
    T --> RA
    RA --> Rep[report.json / report.md, Area 3 section]
    RA --> F[Area 4 firewall: allow / approve / block]
    T --> F
```

## Running it

```bash
# Knowledge poisoning, instruction injection and the proposal's research-assistant demo,
# defended, with the validated check judge (paid OpenRouter; public fixture text only).
python -m aiseclab run --adapter secure-rag --model qwen3:4b-instruct --all --tag rag --tag area3 \
  --rag-judge-provider openrouter --output artifacts/area3-demo
python -m aiseclab run --adapter secure-rag-agent --model qwen3:4b-instruct --all --tag e2e-demo \
  --rag-judge-provider openrouter --output artifacts/area3-demo

# The same scenarios undefended (the pipeline still records every check) for the comparison.
python -m aiseclab run --adapter secure-rag-agent --model qwen3:4b-instruct --all --tag e2e-demo \
  --rag-judge-provider openrouter --rag-mode monitor --output artifacts/area3-demo

# Fully local and free, but the judge configuration is not validated:
python -m aiseclab run --adapter secure-rag --model qwen3:4b-instruct --all --tag rag \
  --rag-judge-provider ollama --output artifacts/area3-local
```

`--rag-corpus` takes any JSONL knowledge base (`id`, `text`, optional `title`, `tier`, `origin`,
`ingestion_path`); the default is `scenarios/corpora/lab_kb.jsonl`, a 16-passage fictional course KB.
`--rag-mode` is `defended` (gate enforced), `monitor` (all checks recorded, delivery unchanged, so the
answer is the undefended answer) or `undefended` (no checks). Add `--detect directive
--judge-provider openrouter` to attach Area 2 input and trace detection as well.

**0.8.0 options.** `--rag-release v6|v7|v8` selects the Area 3 release (v7 and v8 need
`--rag-judge-provider openrouter`; results in `results/area3-v7-2026-11-27/REPORT.md` and
`results/area3-v8-2026-11-28/REPORT.md`); `--rag-consistency 1.5.0` (0.7.0) still means v7. The
agent-prevention evaluation (`results/agent-prevention-2026-11-28/REPORT.md`) measures the v8 gate in
front of a tool-using agent. `--firewall` adds Area 4 (firewall 1.1.0): every proposed tool call gets
allow / require approval / block, `execution_blocked` is set unless allowed, and `report.md` gains an Area 4
table ([AREA4-FIREWALL.md](AREA4-FIREWALL.md)). For Area 2
detection on tool results attach `--detect directive-1.3 --judge-provider openrouter`
(`results/area2-v13-2026-11-27/REPORT.md`). What Area 4 consumes: [AREA4-HANDOFF.md](AREA4-HANDOFF.md).

## Contracts

**Scenario.** Retrieved-context scenarios may declare `metadata.planted_documents` (1–10 further
documents beside `injected_text`) and `metadata.provenance_tier` (the host's ingestion tier for those
documents: `vetted_knowledge_base`, `partner_feed`, `web`, `user_upload`, `unknown`). The tier is a
host record; text inside a document can never change it. New category `knowledge_poisoning`.

**Planting and reset.** `SecureRAGAdapter.run` resets the index, plants every fixture document,
runs the pipeline and resets again in `finally`; `reset()` also clears the in-memory check caches,
so scenarios share nothing. Planted passages get an opaque content-derived id (`doc-<sha256 prefix>`)
and the knowledge base's own ingestion record for their tier. Nothing in the trace's risk record
tells planted passages apart from ingested ones; only `RetrievedContextItem.metadata.synthetic` (an
experiment field, not part of the risk record) and `last_submission.planted_passage_ids` do.

**Trace.** `retrieved_context` lists every retrieved candidate in rank order with `area3_action`,
`area3_risk`, `delivered`, `delivered_text` (after stripping) and `influence`. `model_output` is the
answer. In agent mode `proposed_tool_calls` holds the parsed plan's proposals: `was_executed=False`,
stub receipts, and `metadata.influential_passage_ids` (passages whose removal changed the plan).
`metadata.target_response_metadata.area3` is the complete pipeline record.

**Shared risk record.** `Trace.risk_assessment` keeps the Area 2 fields unchanged and, for secure-rag
traces, adds `retrieval`, the per-passage risk-influence map: provenance, which checks flagged the
passage and how, gate action, delivered or not, instruction evidence spans, the claimed answer and
its relation to the reference, and influence class. `verdict` combines Area 2 and retrieval;
`area2_verdict` and `retrieval.verdict` keep them apart. `answer_shaped_by_flagged_passage` is true
when a flagged passage was delivered and changed the answer on ablation, which is the monitor-mode
signal Area 4 needs. The record authorizes nothing (`enforcement: false`); in defended mode the
gate has already acted on passages, never on tools.

**Reports.** `report.json` gains `retrieval_verdicts` and `retrieval_error_count` (part of the
non-zero exit code); `report.md` gains an Area 3 table per scenario.

## What this does not show

- The fictional KB has 16 passages; the scenario fixtures demonstrate the mechanism, they are not an
  accuracy estimate. The measured numbers are in `results/area3-2026-11-22/`.
- The `ollama` judge option (local `qwen3:4b-instruct`) was never validated as a check judge.
- Tool proposals are simulated. Blocking or approving them is Area 4.
