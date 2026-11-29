# Addendum 2 (29 November 2026): judge host for the Area 3 context during the test

The test started (`test-run.log`) on the frozen judge routing for the Area 2/3 checks (OpenRouter bf16
hosts Novita, Crusoe). Both were overloaded (repeated HTTP 429, up to 8 retries per call): one case finished
in 15 minutes. The firewall itself calls no model and its frozen sources are unchanged; the judge only
produces the Area 2/3 flags in the context the firewall reads and the defended (Area 3 v8) context. From
case A-01 on (`test-run-deepinfra.log`, `run_test_deepinfra.py`), that judge ran on OpenRouter's DeepInfra
fp8 host. On 15 v8 test cases re-run on that host, all 30 answers and 300 gate actions matched the bf16
results (`results/area3-v8-2026-11-28/host-check/AGREEMENT.json`). Case A-00 kept its bf16 result. The
response cache records the serving host of every judge call.
