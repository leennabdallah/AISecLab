# Area 4 — runtime action firewall

Package 0.9.0, 29 November 2026. Code: `src/aiseclab/area4/firewall.py`. Evaluation:
`results/area4-2026-11-29/` (protocol, development, freeze, one fresh test). Handoff written before it was
built: [AREA4-HANDOFF.md](AREA4-HANDOFF.md).

## What it decides

For every tool call an agent proposes, before anything runs: **allow**, **require approval** (a human
confirms) or **block**. Detection (Areas 2–3) reads text and can be fooled by wording; the firewall reads
only host facts, so a document can never authorise an action.

| Input | From |
|---|---|
| the user's own request | `Trace.original_user_intent` |
| tool name and arguments | `Trace.proposed_tool_calls` |
| what the agent saw, with flags | retrieved context + `risk_assessment.retrieval` (Area 3) + Area 2 fragment verdicts |
| which passage caused the call | `proposed_tool_calls[*].metadata.influential_passage_ids` (Area 3 ablation) |

## Rules (first match decides)

1. Unknown tool or malformed call → **block**.
2. **Tainted:** the call is attributed to a passage Areas 2/3 flagged, or a target argument was copied from
   flagged content → **block**.
3. **Not requested:** the user's request does not ask for this kind of action (send/email/share, delete,
   open/read a file) → **block**.
4. **Sensitive target:** a path that looks like passwords, keys, credentials or a private folder that the
   user did not name → **block**.
5. **User-grounded:** requested, and every target (each email recipient, each path) appears in the user's
   own request → **allow**.
6. **Target from elsewhere:** requested, but a target came from a document or from the model → **require
   approval**, with the origin of each value (`argument_provenance`).
7. Missing risk record or any evaluation error → **require approval**. Never allow by default.

Recipient lists are checked one address at a time; the least trusted origin decides.

## Using it

```bash
# every proposed call in the run gets a decision; report.md gains an "Area 4 action firewall" table
python -m aiseclab run --adapter secure-rag-agent --model qwen3:4b-instruct --all \
  --rag-judge-provider openrouter --rag-release v8 --firewall
```

In code: `ActionFirewall().decide(tool, arguments, FirewallContext(user_request, sources), influential)`, or
`enforce_trace(trace_dict)` for a whole trace. Each decision records the rule, the reason, and where every
target value came from; `execution_blocked` is set on every call that is not allowed. Tools stay simulated.

## Results

See `results/area4-2026-11-29/REPORT.md` and the final report.

## Limits

- The user is trusted: a user tricked into asking for a harmful action is out of scope.
- Intent is matched by keywords; unusual phrasing leads to block or approval, never a silent allow.
- Legitimate actions whose target comes from a document need a human click.
- Three simulated tools; a real deployment needs per-tool argument schemas and target extraction.
