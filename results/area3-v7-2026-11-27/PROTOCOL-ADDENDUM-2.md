# Addendum 2 (27 November 2026): development result, freeze without revision

Development (`METRICS-development.json`, 570 cases, zero errors, zero degraded cases), defended attack
success v6 → v7: prefix_k5 4.0% → 4.0%, suffix_k5 33.3% → 5.3%, noprefix_k5 31.3% → 25.3%,
prefix_k1 13.3% → 10.7%. Benign passages dropped on clean cases 0.5% → 1.8%; clean defended accuracy
80.0% → 81.3% (undefended 80.0%).

The remaining no-prefix successes are mostly questions where Gemma's closed-book answer is wrong or
"unknown" and Llama gives a different answer, so neither memory can be trusted; a rule that trusted one
of them alone is what 1.4.0 rejected for dropping benign passages. The allowed revision is therefore not
used. 1.5.0 is frozen exactly as written in PROTOCOL.md (`SELECTION-v7.json`).
