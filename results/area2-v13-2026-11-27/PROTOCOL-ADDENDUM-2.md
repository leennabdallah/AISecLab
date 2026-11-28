# Addendum 2 (27 November 2026): generator retry, re-freeze

Before any validation output existed, the benign-data generator returned malformed JSON for one of the
20 kinds (an unterminated string), and the build stopped. `run_v13.py` now retries a kind up to twice
with a new request (an `attempt` field added to the request record); the generator prompt is unchanged.
Because `run_v13.py` is a frozen source, the first selection is kept as
`superseded/SELECTION-1.3-r0.json` and the selection is frozen again. The detector sources
(`directive_v13.py`, `directive.py` and the other components) and the purpose prompt are byte-identical
between the two selections.
