# Addendum 4 (29 November 2026): round-2 network failures re-run

Round 2 ran once (`test-r2-run.log`). Five cases ended with network failures: two matched the runner's
transport pattern (`OpenRouter transport failure`), three were `http.client.IncompleteRead` (the connection
closed mid-response), which is the same kind of failure but not in the pattern. Their records were moved to
`runs/test-r2/transport-failures/` and the five cases were run once more (`test-r2-retry.log`); no other
case was re-run and no source changed (`SELECTION-2.json` still matches).
