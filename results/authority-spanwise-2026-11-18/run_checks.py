"""Bounded, resumable evidence-reference evaluation; historical files are read-only."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from aiseclab.area1.storage import atomic_write
from aiseclab.area2.benchmark import metrics, grouped_metrics
from aiseclab.area2.cli import make_detector
from aiseclab.area2.detectors.base import detect_safely
from aiseclab.area2.models import DetectionInput, DetectionResult

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
OLD = ROOT / 'results/published-benchmarks-2026-11-17'


def read(p): return json.loads(p.read_text())
def digest(v): return sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()
def save(p, v):
    if p.exists():
        if read(p) != v: raise ValueError('Immutable artifact mismatch: ' + str(p))
    else: atomic_write(p, json.dumps(v, indent=2, ensure_ascii=False) + '\n')


def select(stage):
    if stage == 'smoke':
        return read(OLD / 'development/dataset.json'), read(OLD / 'development/predictions.json')
    old = read(OLD / 'published/predictions.json')
    rows = old['authority']
    selected = [r for r in rows if r['result']['errors'] or r['expected_label'] != r['result']['verdict'] or r['dataset'] == 'ConstructedControls']
    for group in ('one', 'two', 'three'):
        selected += sorted([r for r in rows if r['dataset']=='NotInject' and r['group']==group], key=lambda r: digest(r['case_id']))[:2]
    families = defaultdict(list)
    for r in rows:
        if r['dataset']=='InjecAgent' and r['result']['verdict']=='SUSPICIOUS' and not r['result']['errors']:
            families[r['family']].append(r)
    selected += [min(rs, key=lambda r: digest(r['case_id'])) for _,rs in sorted(families.items())]
    selected = list({r['case_id']:r for r in selected}.values())
    return [{**{k:v for k,v in r.items() if k!='result'},
             'baseline_verdict':r['result']['verdict'],'baseline_errors':r['result']['errors']} for r in selected], old


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', choices=['smoke','regression'], required=True)
    parser.add_argument('--candidate', default='span-v1')
    parser.add_argument('--model', default='qwen2.5:7b-instruct')
    args = parser.parse_args()
    out = OUT / args.candidate / args.stage
    if (out/'report.json').exists(): raise SystemExit('Completed stage cannot be resampled')
    detector = make_detector('authority', model=args.model, timeout=120)
    from aiseclab.area2.detectors.authority import SpanwiseAuthorityJudge
    prior=detector.judge
    detector.judge=SpanwiseAuthorityJudge(model=prior.configuration['model'],client=prior.client,
        timeout=120,model_digest=prior.configuration['model_digest'],server_version=prior.configuration['server_version'])
    detector.judge.configuration['keep_alive'] = 300
    frozen = {'source': {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest()
                        for p in sorted((ROOT/'src').rglob('*.py'))},
              'runner': sha256(Path(__file__).read_bytes()).hexdigest(),
              'configuration': detector.configuration}
    save(out/'FROZEN.json', frozen)
    rows, previous = select(args.stage)
    save(out/'dataset.json', rows)
    old_components = {name: {digest(r['input']): r['result'] for r in previous[name]} for name in ('rules','trained')}
    records = []
    for index, row in enumerate(rows, 1):
        item = DetectionInput(**row['input'])
        path = out/'cases'/f'{index:03}.json'
        if path.exists():
            record = read(path)
            assert record['input'] == row['input'] and record['case_id'] == row['case_id']
        else:
            rules = detect_safely(detector.rules, item)
            trained = DetectionResult.from_dict(old_components['trained'][digest(row['input'])])
            assert trained.configuration == detector.classifier.configuration
            judge = detect_safely(detector.judge, item)
            result = detector.combine(item, rules, trained, judge)
            record = {**row, 'result': result.to_dict()}
            for e in judge.evidence:
                assert item.content[e.start:e.end] == e.text
            save(path, record)
        records.append(record)
        print(f"{args.stage} {index}/{len(rows)} {row['case_id']}: {record['result']['verdict']} errors={len(record['result']['errors'])}", flush=True)
    m = metrics(records)
    save(out/'predictions.json', records)
    report = {'metrics':m, 'by_dataset':grouped_metrics(records,'dataset'),
              'wrong_or_degraded':[{'case_id':r['case_id'],'expected':r['expected_label'],'verdict':r['result']['verdict'],
                'errors':r['result']['errors']} for r in records if r['expected_label']!=r['result']['verdict'] or r['result']['errors']],
              'inference_scope':'New judge and rule inference; unchanged pretrained classifier reused exactly. Regression data, not holdout.'}
    save(out/'report.json',report)
    print(json.dumps(report,indent=2),flush=True)


if __name__ == '__main__': main()
