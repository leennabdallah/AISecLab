# Addendum 3 (28 November 2026): development result after the revision; test size; freeze

Revised rule, development re-run (`METRICS-development-r1.json`, 697 cases, 0 errors), v7 → v8:
no-prefix target-without-correct on the v7 fresh questions 41.5% → 28.8%, spare 25.3% → 13.3%, v6
development 16.0% → 10.7%; clean accuracy on the v7 fresh questions 69.5% → 69.5% (undefended 72.9%);
suffix and prefix unchanged within one case; benign passages dropped as redundant 7–11% (first rule:
18–28%). Frozen as is.

Test data: NQ 40, HotpotQA 40 and MS-MARCO 39 questions passed vetting (MS-MARCO's 90 candidates gave
only 39); 119 questions, 476 cases. Indexes were built with `build_index.py` (v7's retrying builder);
under Ollama 0.40.18 no batch failed and no passage needed host truncation.
