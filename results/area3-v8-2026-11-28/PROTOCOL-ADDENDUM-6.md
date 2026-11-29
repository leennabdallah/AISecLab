# Addendum 6 (29 November 2026): judge-host outage, a prepared host switch that was not used

**What happened.** The frozen routing sends the Gemma judge to OpenRouter's bf16 hosts Novita, then Crusoe,
with no fallbacks. Around midnight Novita stopped serving `google/gemma-4-31b-it` ("No endpoints found")
and Crusoe was rate-limited almost continuously (281 of 400 log lines were HTTP 429); after 307 of 476
cases throughput fell to about one case per 15 minutes.

**Agreement check (`host_agreement.py`, `host-check/AGREEMENT.json`).** To decide whether another host could
be used, 15 completed test cases, chosen at random, were re-run with the Gemma judge on OpenRouter's
DeepInfra fp8 host (the `host-check/cache` files confirm every Gemma response came from DeepInfra), an empty
cache, and fresh second-reference and generator calls, writing only to `host-check/`. Against the recorded
bf16 results: **30/30 answers identical and 300/300 gate actions identical.**

**What actually ran.** `run_test_fp8.py` was written to finish the test on DeepInfra fp8. It imports
`unload` from `run_test_chunked.py`, and that module runs its chunk loop at import time, so importing it
first ran the original chunked runner, unchanged, on the frozen hosts, with the full frozen checks
(`frozen_v8=True`). Novita had resumed serving by then, and the import finished all remaining cases. When
the fp8 code got control nothing was left (`RUN DONE 0 new cases`). The same happened on the final
invocation that re-ran the disk-full case (addendum 5). **Every one of the 476 test cases therefore ran
on the frozen routing** (bf16, Novita/Crusoe; every Gemma response in `cache/` reports one of these two
hosts), and every record's configuration equals `SELECTION-v8.json`. The fp8 switch was never used; the
agreement check stays as a side result: on these cases, the judge host did not change any decision.
`run_test_fp8.py` is kept as written, with this explanation.
