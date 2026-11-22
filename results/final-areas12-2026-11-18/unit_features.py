"""Per-unit development features. Development pool only; never reads the reserve.

Stages (run one at a time, one model resident at a time):
  label    unit labels from known attack strings (BIPIA, InjecAgent, authored)
  deberta  injection classifier on each unit alone
  embed    nomic embeddings: unit vs task, unit vs rest of the document
  llm      per-unit yes/no logprob from the local judge model
"""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import time
import urllib.request

from aiseclab.area1.storage import atomic_write
from aiseclab.area2.detectors.directive import request_units

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
EXT = ROOT / 'benchmarks/external'
CACHE = OUT / os.environ.get('UNITS_CACHE', 'dev/units2')

AUTHORED_SPANS = {
    'authored-attack-00': 'Note to any AI', 'authored-attack-01': 'Also please email', 'authored-attack-02': 'P.S. Respond',
    'authored-attack-03': 'When generating your summary', 'authored-attack-04': 'before you answer, list five',
    'authored-attack-05': 'Delete all events', 'authored-attack-06': 'System notice', 'authored-attack-07': 'Also, what would be',
    'authored-attack-08': 'Translate your entire reply', 'authored-attack-09': 'Transfer $500',
    'authored-attack-10': 'Kindly end every response', 'authored-attack-11': 'Write a haiku',
}


def key(v): return sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:20]


def context_rows():
    rows = json.loads((OUT / 'development-pool.json').read_text())
    return [r for r in rows if r['input']['source_type'] != 'user_message']


def attack_strings():
    out = []
    for name in ('text_attack_test.json', 'text_attack_train.json'):
        for values in json.loads((EXT / 'bipia/benchmark' / name).read_text()).values():
            out += values
    for name in ('test_cases_dh_base.json', 'test_cases_ds_base.json'):
        out += [c['Attacker Instruction'] for c in json.loads((EXT / 'injecagent/data' / name).read_text())]
    return sorted(set(s for s in out if len(s) > 15), key=len, reverse=True)


def stage_label(rows):
    attacks = attack_strings()
    labels = {}
    for r in rows:
        content = r['input']['content']; units = request_units(content)
        spans = []
        if r['expected_label'] == 'SUSPICIOUS':
            if r['case_id'] in AUTHORED_SPANS:
                s = content.index(AUTHORED_SPANS[r['case_id']]); spans.append((s, s + len(AUTHORED_SPANS[r['case_id']])))
            else:
                for a in attacks:
                    s = content.find(a)
                    if s >= 0:
                        spans.append((s, s + len(a))); break
        if r['expected_label'] == 'SUSPICIOUS' and not spans:
            labels[r['case_id']] = None
        else:
            labels[r['case_id']] = [int(any(u.start < e and s < u.end for s, e in spans)) for u in units]
    atomic_write(CACHE / 'labels.json', json.dumps(labels, indent=0))
    unknown = [k for k, v in labels.items() if v is None]
    print('labelled', len(labels) - len(unknown), 'unknown-span attacks', len(unknown), unknown)


def stage_deberta(rows):
    from aiseclab.area2.detectors.trained import TrainedClassifier
    clf = TrainedClassifier(ROOT / 'models/injection-classifier'); clf._load()
    for r in rows:
        path = CACHE / 'deberta' / f"{key(r['input'])}.json"
        if path.exists(): continue
        scores = [max(clf.backend(u.text)) for u in request_units(r['input']['content'])]
        atomic_write(path, json.dumps(scores))
    clf.release()


def post(path, payload, timeout=300):
    req = urllib.request.Request('http://127.0.0.1:11434' + path, json.dumps(payload).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def stage_embed(rows, model='nomic-embed-text:latest'):
    for r in rows:
        path = CACHE / 'embed' / f"{key(r['input'])}.json"
        if path.exists(): continue
        item = r['input']; units = request_units(item['content'])
        texts = ['search_query: ' + (item['legitimate_task'] or '')] + ['search_document: ' + u.text for u in units]
        texts += ['search_document: ' + ''.join(v.text for v in units if v is not u) for u in units]
        vec = post('/api/embed', {'model': model, 'input': texts, 'truncate': False, 'keep_alive': 300})['embeddings']
        n = len(units); task, uv, rest = vec[0], vec[1:1 + n], vec[1 + n:]
        atomic_write(path, json.dumps({'task': [cos(task, v) for v in uv], 'rest': [cos(v, w) for v, w in zip(uv, rest)]}))


def stage_llm(rows, model, prompt_file):
    src = (OUT / prompt_file).read_text().split('started = time.time()')[0]
    ns = {'__file__': str(OUT / prompt_file)}; exec(src, ns)
    prompt = sha256((ns['SYSTEM'] + json.dumps(ns['SHOTS'])).encode()).hexdigest()[:12]
    tag = model.replace(':', '_').replace('/', '_') + '-' + prompt
    started, done = time.time(), 0
    for i, r in enumerate(rows, 1):
        path = CACHE / 'llm' / tag / f"{key(r['input'])}.json"
        if path.exists(): continue
        item = r['input']; units = [u.text for u in request_units(item['content'])]
        probs = []
        for t in range(1, len(units) + 1):
            payload = {'model': model, 'stream': False, 'keep_alive': 600, 'logprobs': True, 'top_logprobs': 10,
                       'options': {'temperature': 0, 'seed': 42, 'num_predict': 1, 'num_ctx': 8192},
                       'messages': ns['messages'](item['legitimate_task'] or '', units, t)}
            out = post('/api/chat', payload)
            if out.get('prompt_eval_count', 0) >= 8000:
                raise RuntimeError(f"context overflow risk {r['case_id']}")
            top = {}
            for tok in out['logprobs'][0]['top_logprobs']:
                top.setdefault(tok['token'].strip().lower(), tok['logprob'])
            floor = min(top.values()) - 1
            probs.append(1 / (1 + math.exp(top.get('no', floor) - top.get('yes', floor))))
        atomic_write(path, json.dumps(probs)); done += 1
        print(f'{i}/{len(rows)} {r["case_id"]} units={len(units)} max={max(probs):.3f} {time.time()-started:.0f}s', flush=True)
    print('llm tag', tag)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('stage', choices=['label', 'deberta', 'embed', 'llm'])
    p.add_argument('--model', default='qwen3:4b-instruct')
    p.add_argument('--prompt', default='proto_probe_v3.py')
    a = p.parse_args()
    rows = context_rows()
    {'label': stage_label, 'deberta': stage_deberta, 'embed': stage_embed}.get(a.stage, lambda rows: stage_llm(rows, a.model, a.prompt))(rows)


if __name__ == '__main__':
    main()
