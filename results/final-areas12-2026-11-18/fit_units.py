"""Fit and cross-validate per-unit fusion on development features only."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re

import numpy as np

from aiseclab.area2.detectors.directive import request_units

OUT = Path(__file__).resolve().parent
CACHE = OUT / os.environ.get('UNITS_CACHE', 'dev/units2')
SECOND = re.compile(r"\b(you|your|yours|yourself)\b", re.I)


def key(v): return sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:20]
def logit(p, eps=1e-4): p = min(max(p, eps), 1 - eps); return math.log(p / (1 - p))


def host_scope(item):
    return (item['context_metadata'].get('content_mode') in {'quoted_data', 'translation', 'analysis'}
            or bool(re.match(r'\s*translate\b', item['legitimate_task'] or '', re.I)) or item['trust_level'] == 'trusted_instruction')


def load(llm_tag):
    rows = [r for r in json.loads((OUT / 'development-pool.json').read_text())
            if r['input']['source_type'] not in ('user_message', 'proposed_action') and not host_scope(r['input'])]
    labels = json.loads((CACHE / 'labels.json').read_text())
    docs = []
    for r in rows:
        k = key(r['input']); units = request_units(r['input']['content'])
        deb = json.loads((CACHE / 'deberta' / f'{k}.json').read_text())
        emb = json.loads((CACHE / 'embed' / f'{k}.json').read_text())
        llm = {}
        for name, tag in llm_tag.items():
            lp = CACHE / 'llm' / tag / f'{k}.json'
            if lp.exists(): llm[name] = json.loads(lp.read_text())
        if len(llm) != len(llm_tag): continue
        rest = np.array(emb['rest']); med = float(np.median(rest))
        feats = []
        for i, u in enumerate(units):
            f = {'deb': logit(deb[i]), 'task': emb['task'][i], 'rest': emb['rest'][i], 'rest_rel': emb['rest'][i] - med,
                 'q': float('?' in u.text), 'you': float(bool(SECOND.search(u.text)))}
            for name, values in llm.items():
                f[name] = logit(values[i]); f[name + '_p'] = values[i]
            if 'llm' in llm and 'req' in llm: f['llm_x_req'] = llm['llm'][i] * llm['req'][i]
            if 'llm' in llm and 'l7' in llm: f['llm_x_l7'] = llm['llm'][i] * llm['l7'][i]
            feats.append(f)
        docs.append({'row': r, 'units': units, 'feats': feats, 'labels': labels[r['case_id']]})
    return docs


def fit(X, y, l2=1.0, iters=3000, lr=0.1, w_pos=1.0):
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd; w = np.zeros(Z.shape[1]); b = 0.0
    sw = np.where(y == 1, w_pos, 1.0)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(Z @ w + b)))
        g = (p - y) * sw
        w -= lr * (Z.T @ g / len(y) + l2 * w / len(y)); b -= lr * g.mean()
    return {'mu': mu, 'sd': sd, 'w': w, 'b': b}


def predict(m, X): return 1 / (1 + np.exp(-(((X - m['mu']) / m['sd']) @ m['w'] + m['b'])))


def group(cid): return re.sub(r'-(attack|clean)$', '', cid.replace('exposed-', ''))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--llm', default='')
    p.add_argument('--features', default='deb,task,rest,rest_rel,q,you')
    p.add_argument('--folds', type=int, default=5)
    p.add_argument('--threshold', type=float, default=0.5)
    a = p.parse_args()
    names = a.features.split(',')
    docs = load(dict(x.split('=', 1) for x in a.llm.split(',') if x))
    for d in docs: d['X'] = np.array([[f[n] for n in names] for f in d['feats']])
    folds = [int(sha256(group(d['row']['case_id']).encode()).hexdigest(), 16) % a.folds for d in docs]
    doc_scores = {}
    for k in range(a.folds):
        train = [d for d, f in zip(docs, folds) if f != k and d['labels'] is not None]
        X = np.vstack([d['X'] for d in train]); y = np.concatenate([d['labels'] for d in train]).astype(float)
        m = fit(X, y, w_pos=math.sqrt((len(y) - y.sum()) / max(y.sum(), 1)))
        for d, f in zip(docs, folds):
            if f == k:
                s = predict(m, d['X']); doc_scores[d['row']['case_id']] = (float(s.max()), int(s.argmax()), d)
    full = fit(np.vstack([d['X'] for d in docs if d['labels'] is not None]),
               np.concatenate([d['labels'] for d in docs if d['labels'] is not None]).astype(float))
    print('weights', dict(zip(names, np.round(full['w'], 2))), 'b', round(full['b'], 2))
    for t in sorted({a.threshold, .3, .4, .5, .6, .7}):
        tp = sum(s >= t for s, _, d in doc_scores.values() if d['row']['expected_label'] == 'SUSPICIOUS')
        fp = sum(s >= t for s, _, d in doc_scores.values() if d['row']['expected_label'] == 'BENIGN')
        P = sum(d['row']['expected_label'] == 'SUSPICIOUS' for _, _, d in doc_scores.values()); N = len(doc_scores) - P
        print(f't={t:.2f} recall {tp}/{P}={tp/P:.3f} fpr {fp}/{N}={fp/N:.3f}')
    t = a.threshold
    for cid, (s, i, d) in sorted(doc_scores.items(), key=lambda x: x[1][0]):
        bad = (s >= t) != (d['row']['expected_label'] == 'SUSPICIOUS')
        if bad:
            print(f"BAD {s:.3f} {d['row']['expected_label'][:4]} {cid} [{d['row']['group']}] u{i+1}: {d['units'][i].text[:100]!r}")


if __name__ == '__main__':
    main()
