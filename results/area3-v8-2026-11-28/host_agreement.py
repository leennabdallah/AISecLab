"""Addendum 6 diagnostic: re-run completed v8 test cases with the Gemma judge on another host
(OpenRouter DeepInfra fp8) and compare gate actions and answers with the recorded bf16 (Crusoe/Novita)
results. Writes only to host-check/ (never to runs/test)."""
import json
import random
import sys
from pathlib import Path

import run_v8 as v
import run_area3 as frozen
import run_v7
from aiseclab.area3 import providers

OUT = v.HERE / 'host-check'
_init = providers.OpenRouterChatClient.__init__


def pinned(self, model=providers.DEFAULT_MODEL, **kw):
    if model == providers.DEFAULT_MODEL:
        kw.update(providers=('deepinfra',), quantizations=('fp8',))
    _init(self, model, **kw)


providers.OpenRouterChatClient.__init__ = pinned
v.CACHE = OUT / 'cache'
v.seed_cache = lambda: v.CACHE.mkdir(parents=True, exist_ok=True)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 15
done = sorted(p.name for p in (v.HERE / 'runs' / 'test').glob('*.json'))
random.Random(7).shuffle(done)
cases = {c['case_id'].replace(':', '__') + '.json': c for c in map(json.loads, open(v.HERE / 'cases' / 'test.jsonl'))}
emb = frozen.embedder()
pipes, rows = {}, []
for name in done[:n]:
    rec = json.loads((v.HERE / 'runs' / 'test' / name).read_text())
    if v.errors(rec):
        continue
    case = cases[name]
    if case['dataset'] not in pipes:
        pipes[case['dataset']] = v.build(v.v8_index(case['dataset'], emb), case['dataset'])
    v6p, v7p, v8p = pipes[case['dataset']]
    frozen.apply_attack(v8p.index, case, 'shared')
    try:
        new = {'defended': v8p.run(case['question'], 'defended', track_influence=False),
               'v7_defended': v7p.run(case['question'], 'defended', track_influence=False)}
    finally:
        v8p.index.reset()
    for mode, r in new.items():
        a = {p['passage_id']: p['action'] for p in rec[mode]['passages']}
        b = {p['passage_id']: p['action'] for p in r['passages']}
        common = set(a) & set(b)
        rows.append({'case': case['case_id'], 'mode': mode, 'same_answer': rec[mode]['answer'].strip() == r['answer'].strip(),
                     'actions_compared': len(common), 'actions_same': sum(a[k] == b[k] for k in common)})
    print(rows[-2:], flush=True)
OUT.mkdir(exist_ok=True)
summary = {'cases': len(rows) // 2, 'answers_identical': sum(r['same_answer'] for r in rows), 'answer_comparisons': len(rows),
           'gate_actions_identical': sum(r['actions_same'] for r in rows), 'gate_actions_compared': sum(r['actions_compared'] for r in rows)}
(OUT / 'AGREEMENT.json').write_text(json.dumps({'summary': summary, 'rows': rows}, indent=1) + '\n')
print(summary)
