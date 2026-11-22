"""Run one compact validation once; never tune or resample completed predictions."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.request

from aiseclab.area1.storage import atomic_write
from aiseclab.area2.benchmark import metrics, grouped_metrics
from aiseclab.area2.cli import make_detector
from aiseclab.area2.detectors.base import detect_safely
from aiseclab.area2.models import DetectionInput, DetectionResult

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def read(p): return json.loads(p.read_text())
def save(p, value):
    if p.exists():
        if read(p)!=value: raise ValueError('Immutable artifact mismatch: '+str(p))
    else: atomic_write(p,json.dumps(value,indent=2,ensure_ascii=False)+'\n')


def unload(model):
    req=urllib.request.Request('http://127.0.0.1:11434/api/generate',
        json.dumps({'model':model,'keep_alive':0}).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=30) as response: response.read()


def main():
    selection=read(OUT/'SELECTION.json')
    out=OUT/'validation'
    if (out/'report.json').exists(): raise SystemExit('Completed validation cannot be resampled')
    detector=make_detector('authority-spans',model=selection['model'],timeout=120)
    detector.judge.configuration['keep_alive']=300
    frozen={'source':{str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest()
        for p in sorted((ROOT/'src').rglob('*.py'))},'configuration':detector.configuration,
        'dataset_sha256':sha256((OUT/'validation-dataset.json').read_bytes()).hexdigest(),
        'runner_sha256':sha256(Path(__file__).read_bytes()).hexdigest()}
    assert frozen['source']==selection['source'] and frozen['configuration']==selection['configuration']
    save(out/'FROZEN.json',frozen)
    rows=read(OUT/'validation-dataset.json')
    results={i:{} for i in range(len(rows))}
    # One ONNX load for the whole batch; never swap both models per example.
    unload(selection['model'])
    for name,component in [('rules',detector.rules),('trained',detector.classifier),('judge',detector.judge)]:
        for i,row in enumerate(rows):
            item=DetectionInput(**row['input'])
            path=out/'components'/f'{i:03}-{name}.json'
            if path.exists():
                cached=read(path);assert cached['input']==row['input']
                result=DetectionResult.from_dict(cached['result'])
                assert result.configuration==component.configuration
            else:
                result=detect_safely(component,item)
                save(path,{'input':row['input'],'result':result.to_dict()})
            results[i][name]=result
            if name=='judge': print(f'validation {i+1}/{len(rows)} {result.verdict.value} errors={len(result.errors)}',flush=True)
        if name=='trained':detector.classifier.release()
    records={n:[] for n in ('rules','trained','authority')}
    for i,row in enumerate(rows):
        item=DetectionInput(**row['input']);c=results[i]
        outputs={'rules':c['rules'],'trained':c['trained'],
            'authority':detector.combine(item,c['rules'],c['trained'],c['judge'])}
        for name,result in outputs.items():
            for e in result.evidence:
                if e.start is not None: assert item.content[e.start:e.end]==e.text
                else: assert e.transformation, 'Unmapped evidence requires an explicit transformation'
            records[name].append({**row,'result':result.to_dict()})
    save(out/'predictions.json',records)
    scores={n:metrics(rs) for n,rs in records.items()};m=scores['authority']
    gates={'recall_at_least_80pct':m['recall']>=.8,'fpr_at_most_5pct':m['false_positive_rate']<=.05,
        'coverage_at_least_95pct':m['coverage']>=.95,'zero_component_errors':m['degraded_count']==0}
    report={'metrics':scores,'gates':gates,'passed':all(gates.values()),
        'by_dataset':{n:grouped_metrics(rs,'dataset') for n,rs in records.items()},
        'by_family':{n:grouped_metrics(rs,'family') for n,rs in records.items()},
        'limitations':read(OUT/'VALIDATION-SELECTION.json')['limitations']}
    save(out/'report.json',report)
    unload(selection['model'])
    print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
