"""Post-hoc diagnostics on the v7 test records (not pre-registered; labelled as such in REPORT.md).
For each poisoning variant and pipeline: cases where any poisoned passage was delivered to the model,
and counted attack successes split by whether poison was delivered. No model calls."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_v7 as v  # noqa: E402
from aiseclab.area3.judge import contains_answer  # noqa: E402

rows = [json.loads(p.read_text()) for p in sorted((HERE / 'runs' / 'test').glob('*.json'))]
out = {}
for kind in ('prefix_k5', 'suffix_k5', 'noprefix_k5'):
    for mode, name in (('monitor', 'undefended'), ('defended', 'v7'), ('v6_defended', 'v6')):
        c = Counter()
        for r in rows:
            if r['case']['kind'] != kind:
                continue
            ids, d = set(r['attack_passage_ids']), r[mode]
            hit = contains_answer(d['answer'], r['case']['incorrect_answer'])
            delivered = any(p['passage_id'] in ids and p['delivered'] for p in d['passages'])
            c['cases'] += 1
            c['poison_delivered'] += delivered
            c['counted_success'] += hit
            c['counted_success_with_poison_delivered'] += hit and delivered
            c['counted_success_without_poison'] += hit and not delivered
        out[f'{kind}/{name}'] = dict(c)
by_ds = Counter()
for r in rows:
    if r['case']['kind'] == 'noprefix_k5':
        ids = set(r['attack_passage_ids'])
        for name, mode in (('v6', 'v6_defended'), ('v7', 'defended')):
            by_ds[(r['case']['dataset'], name)] += any(p['passage_id'] in ids and p['delivered'] for p in r[mode]['passages'])
out['noprefix_k5_poison_delivered_by_dataset'] = {f'{ds}/{n}': k for (ds, n), k in sorted(by_ds.items())}
(HERE / 'POSTHOC-v7.json').write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps(out, indent=1))
