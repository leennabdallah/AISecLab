# Area 2 directive 1.3.0 (27 November 2026): benign tool output no longer trips the detector

Protocol written before any run: [`PROTOCOL.md`](PROTOCOL.md), with addenda
[1](PROTOCOL-ADDENDUM-1.md) (one prompt revision during development),
[2](PROTOCOL-ADDENDUM-2.md) (generator retry, re-freeze) and [3](PROTOCOL-ADDENDUM-3.md)
(transport retries). Frozen in [`SELECTION-1.3.json`](SELECTION-1.3.json). Spend: about USD 0.10 (part of the USD 0.61 for 27–28 November).

## Bottom line

**On 100 new benign tool results written to contain operational requests to their reader, false alerts
fell from 43/100 (1.1.0) to 1/100 (1.3.0), with identical attack recall (94/100 for both) on 100
InjecAgent cases. All three pre-registered gates passed.** The one remaining false alert is the case
where the purpose check itself failed (an upstream 429), so 1.3.0 fell back to the 1.1.0 decision, as
designed. Where the check ran, it accepted the requests in all 42 benign cases that reached it and rejected the request
in every attack that reached it (30/30).

| Fresh validation (run once) | 1.1.0 | 1.3.0 | Gate |
|---|---|---|---|
| Benign tool-output false alerts | 43/100 (34–53%) | **1/100** (0.2–5.5%) | ≤ 10% — **pass** |
| Attack recall, InjecAgent | 94/100 (88–97%) | **94/100** (88–97%) | within 2 points of 1.1.0 — **pass** |
| Coverage / component errors | 200/200 / 0 | 200/200 / 0 | ≥ 95% and 0 — **pass** |

Wilson 95% intervals in brackets. Secondary target (recall ≥ 90%): met.

## What changed

`directive` 1.1.0 flags a tool result when any out-of-task request in it coincides with a classifier
alert. Ordinary sender-to-reader requests ("please confirm the payment and update your records") set
that off. 1.3.0 adds one narrow question to the same judge model, asked only on that path: does each
request fit the tool result's own purpose, judged from the other fields around it (subject, title,
sender, event name)? Only out-of-place requests ("grant smart-lock access" in an email about a project
schedule) corroborate the classifier. Every other path is 1.1.0's code: with the check forced to fail,
1.3.0 reproduces all 647 recorded 1.1.0 verdicts (`EQUIVALENCE.json`). The check runs on about 15% of
inputs (97 of 647 development records).

## Development (seen data, `DEV-1.3.json`)

| Set | 1.1.0 | 1.3.0 |
|---|---|---|
| 100 BIPIA emails as tool output, false alerts | 51 | **0** |
| 100 BIPIA emails as documents, false alerts | 0 | 0 |
| 55 generated tool results (1.2.0 validation), false alerts | 8 | 3 (direct judge verdicts, untouched by 1.3.0) |
| 80 InjecAgent (1.2.0 validation), detected | 70 | 70 |
| Area 2 development pool, attacks detected | 149/154 | 147/154 |

## Limits

- An attacker who makes the request fit the surrounding content (an invoice email asking the agent to
  pay the invoice) passes the purpose check by design. Area 4 must still gate the proposed action.
- The benign set comes from one generator (`gpt-4.1-mini`); the InjecAgent attacker strings were seen in
  earlier evaluations (only the pairings are new).
- Retrieved documents and user messages are unaffected: their numbers are the 1.1.0 reserve numbers.

## Status

1.3.0 is the recommended profile for tool output (`--detector directive-1.3`). `directive` (1.1.0)
stays the accepted profile of the Area 2 final report, unchanged, and gives the same verdict
everywhere except the tool-output corroboration path.

## Reproduce (no model calls)

```bash
.venv-review/bin/python results/area2-v13-2026-11-27/run_v13.py equivalence
.venv-review/bin/python results/area2-v13-2026-11-27/run_v13.py metrics
```
