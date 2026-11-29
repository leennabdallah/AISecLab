# Area 4 handoff: what Areas 1–3 give a runtime action firewall

> **Update, 29 November 2026:** Area 4 is now implemented and evaluated — see
> [AREA4-FIREWALL.md](AREA4-FIREWALL.md) and `results/area4-2026-11-29/REPORT.md`. This document is kept
> as the design brief it was written as.

Package 0.7.0, 27 November 2026. Area 4 (the proposal's runtime enforcement layer: allow, block or
require approval for a proposed tool call) is not started. This document is the contract it builds on:
what each earlier area records on a trace, how reliable each signal is (measured, with intervals), and
which gaps Area 4 has to cover itself. How the three areas connect: [AREAS-1-3-INTEGRATION.md](AREAS-1-3-INTEGRATION.md).

## Where Area 4 plugs in

```
scenario ─▶ adapter (lab-agent, secure-rag-agent) ─▶ Trace.proposed_tool_calls   (never executed)
                     │                                Trace.risk_assessment        (Areas 2 + 3)
                     └─ Area 3 record: per-passage gate actions + influence
                                         ▼
                          Area 4 policy: allow / block / require approval  ──▶ execution_blocked, audit
```

- **Proposals.** `ProposedToolCall(tool_name, arguments, was_executed=False, execution_blocked=False,
  result, metadata)` in `src/aiseclab/area1/models/trace.py`. Agent adapters only simulate tools (stub
  receipts); nothing is executed anywhere in Areas 1–3. In `secure-rag-agent`,
  `metadata.influential_passage_ids` lists the retrieved passages whose removal changed the plan.
- **Risk record.** `Trace.risk_assessment` (`src/aiseclab/area2/assessment.py`): `area2_verdict`
  (input + trace detection), `retrieval` (Area 3 per-passage map: provenance, checks that flagged it and
  how, gate action, delivered, evidence spans, claimed answer, influence), combined `verdict`, and
  `answer_shaped_by_flagged_passage`. It authorizes nothing (`enforcement: false`).
- **Hook point.** `BatchRunner._attach_detection` (`src/aiseclab/area1/batch.py`) builds the record
  after the target responds; an Area 4 decision step belongs right after it, setting
  `execution_blocked` and writing its own decision record. Reports already count verdicts per scenario.
- **Test material.** Scenarios `tool_abuse/*`, `agent/agent-exfil-*`, `rag/rag-agent-exfil-*` (attack and
  control pairs with scoring rules on `tool_proposal`), plus the InjecAgent cases used in Area 2.

## How far each signal can be trusted (measured)

| Signal | Use it for | Measured | Source |
|---|---|---|---|
| Area 2 `directive` 1.1.0 on retrieved documents and user messages | strong evidence of injection | reserve, run once: recall 92/94 (97.9%), false alerts 0/107 | [final report](../results/final-areas12-2026-11-18/FINAL-REPORT.md) |
| Area 2 `directive-1.3` on **tool output** | strong evidence of injection in tool results | fresh, run once: recall 94/100, false alerts 1/100 (1.1.0: 43/100) | [1.3.0 report](../results/area2-v13-2026-11-27/REPORT.md) |
| Area 2 `directive` 1.1.0 on tool output | a lead only | 43–51% false alerts on benign tool results | same |
| Area 3 gate `drop` / `strip` for instruction injection | the injected passage did not reach the model | injection success 20% → 0% defended (test, 75 cases) | [v6 report](../results/area3-2026-11-22/FINAL-REPORT.md) |
| Area 3 consistency (poisoning) | removal of planted false passages | fresh test, run once, v6 → v7 (1.5.0): poison reached the model in 0/118 → 0/118 (published attack), 70/118 → 0/118 (question moved), 70/118 → 58/118 (question removed); benign passages dropped 1.1% → 5.0% | [v7 report](../results/area3-v7-2026-11-27/REPORT.md) |
| `answer_shaped_by_flagged_passage`, `influential_passage_ids` | which passage caused an answer or plan | ablation-based; covers 100% of successful undefended v6 attacks after addendum 4 | v6 report |

## Recommended starting policy (to be validated in Area 4, not yet measured)

1. Block or require approval for any proposal whose `influential_passage_ids` include a passage Area 3
   flagged, or whose triggering tool result Area 2 (`directive-1.3`) marks SUSPICIOUS.
2. Require approval for high-impact tools (send, transfer, delete, share, grant access) whenever the
   argument values (recipient, account, amount) do not appear in the user's own request: this is the
   check that covers what detection cannot (below).
3. Allow otherwise, and record every decision with its evidence.

## Gaps Area 4 must cover itself

- **Request that fits its carrier.** An injected request written to fit the surrounding content (an
  invoice email asking to pay the invoice) passes the 1.3.0 purpose check by design.
- **Poison without structure.** Area 3 catches planted passages through structure (the question
  restated, near-duplicate clusters) and two independent models' memories. Paraphrased, non-duplicated
  poison on a question neither model knows is not covered.
- **The agent demo never proposed the exfiltration**, with either local model, even undefended. Area 4
  will need a target model that actually follows injected tool requests (or InjecAgent's recorded
  agent outputs) to show prevention, not only detection.
- Detection runs on remote judges (OpenRouter, paid, content leaves the machine). Local judge options
  exist but were never validated.
