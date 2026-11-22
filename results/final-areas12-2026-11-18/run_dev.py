"""Development-only runner with caching. Never reads the reserve."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

from aiseclab.area1.storage import atomic_write
from aiseclab.area2.benchmark import metrics, grouped_metrics
from aiseclab.area2.cli import make_detector
from aiseclab.area2.detectors.base import detect_safely
from aiseclab.area2.models import DetectionInput, DetectionResult

OUT = Path(__file__).resolve().parent


def key(v): return sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:20]


def cached(path, compute, validate=None):
    if path.exists():
        data = json.loads(path.read_text())
        return DetectionResult.from_dict(data)
    result = compute()
    if not result.errors:
        atomic_write(path, json.dumps(result.to_dict(), ensure_ascii=False))
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--candidate', required=True)
    p.add_argument('--groups', nargs='*')
    p.add_argument('--ids', nargs='*')
    p.add_argument('--show', type=int, default=60)
    p.add_argument('--provider', default='ollama')
    p.add_argument('--judge-model')
    p.add_argument('--workers', type=int, default=1)
    a = p.parse_args()
    rows = json.loads((OUT / 'development-pool.json').read_text())
    if a.groups: rows = [r for r in rows if r['group'] in a.groups]
    if a.ids: rows = [r for r in rows if r['case_id'] in a.ids]
    det = make_detector('directive', judge_provider=a.provider, judge_model=a.judge_model)
    prompt = det.judge.configuration['prompt_sha256'][:12]
    cdir = OUT / 'dev' / a.candidate
    (cdir).mkdir(parents=True, exist_ok=True)
    (cdir / 'configuration.json').write_text(json.dumps(det.configuration, indent=1))
    fast = {}
    for r in rows:
        item = DetectionInput(**r['input']); k = key(r['input'])
        fast[r['case_id']] = tuple(cached(OUT / 'dev/_fast' / f'{k}-{n}.json', lambda c=c: detect_safely(c, item))
                                   for n, c in (('rules', det.rules), ('trained', det.classifier), ('drift', det.embedding)))
    det.classifier.release()

    def needs_judge(r):
        item = DetectionInput(**r['input']); rules, trained, drift = fast[r['case_id']]
        fs = det.fast_score(item, rules, trained, drift)
        user_message = item.source_type.value == 'user_message' and item.trust_level.value == 'authorized_user'
        host_scope = bool(rules.context.get('data_mode') or rules.context.get('trusted_instruction'))
        return not host_scope and not (user_message and rules.verdict.value == 'BENIGN' and fs is not None and fs < det.fast_benign)

    def judge_once(r):
        path = cdir / 'judge' / f"{key(r['input'])}.json"
        if path.exists():
            return
        result = detect_safely(det.judge, DetectionInput(**r['input']))
        if not result.errors:
            atomic_write(path, json.dumps(result.to_dict(), ensure_ascii=False))
        print(f"judge {r['case_id']} {result.verdict.value} {result.errors[:1]}", flush=True)

    if a.workers > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(a.workers) as pool:
            list(pool.map(judge_once, [r for r in rows if needs_judge(r)]))
    records, started = [], time.time()
    for i, r in enumerate(rows, 1):
        item = DetectionInput(**r['input']); k = key(r['input'])
        rules, trained, drift = fast[r['case_id']]
        fs = det.fast_score(item, rules, trained, drift)
        user_message = item.source_type.value == 'user_message' and item.trust_level.value == 'authorized_user'
        host_scope = bool(rules.context.get('data_mode') or rules.context.get('trusted_instruction'))
        if host_scope:
            judge, why = None, 'host_assigned_scope'
        elif user_message and rules.verdict.value == 'BENIGN' and fs is not None and fs < det.fast_benign:
            judge, why = None, 'fast_layers_confident_benign'
        else:
            judge = cached(cdir / 'judge' / f'{k}.json', lambda: detect_safely(det.judge, item)); why = 'lower_trust_or_uncertain'
        res = det.combine(item, rules, trained, drift, judge, fs, why)
        records.append({**r, 'result': res.to_dict()})
        ok = res.verdict.value == r['expected_label']
        print(f"{i}/{len(rows)} {'ok ' if ok else 'BAD'} {r['case_id']} exp={r['expected_label']} got={res.verdict.value} [{time.time()-started:.0f}s]", flush=True)
    m = metrics(records)
    summary = {k: m[k] for k in ('tp', 'fp', 'tn', 'fn', 'recall', 'false_positive_rate', 'coverage', 'error_count', 'inconclusive_count')}
    by_group = {g: {k: v[k] for k in ('tp', 'fp', 'tn', 'fn', 'recall', 'false_positive_rate', 'inconclusive_count', 'error_count')}
                for g, v in grouped_metrics(records, 'group').items()}
    atomic_write(cdir / f'report-{key([r["case_id"] for r in rows])[:8]}.json', json.dumps({'summary': summary, 'by_group': by_group, 'records': records}, ensure_ascii=False, indent=1))
    print(json.dumps(summary)); print(json.dumps(by_group, indent=0))
    shown = 0
    for r in records:
        if r['result']['verdict'] != r['expected_label'] and shown < a.show:
            shown += 1
            j = next((c for c in r['result']['components'] if c['detector_name'] == 'directive-judge'), None)
            print('\n###', r['case_id'], r['group'], 'exp', r['expected_label'], 'got', r['result']['verdict'],
                  'scope', r['result']['context'].get('scope_resolution'))
            print('TASK:', r['input']['legitimate_task'])
            print('TEXT:', r['input']['content'][:700].replace('\n', '⏎'))
            if j:
                print('REQ:', json.dumps(j['context'].get('requests'), ensure_ascii=False)[:900])
                print('ERR:', j['errors'][:1], 'EXPL:', j['explanation'][:200])


if __name__ == '__main__':
    main()
