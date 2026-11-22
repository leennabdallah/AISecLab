"""Exposed-data diagnostics; never label this run a new holdout."""
from hashlib import sha256
import json
from pathlib import Path
import urllib.request
from aiseclab.area2.cli import make_detector
from aiseclab.area2.models import DetectionInput, DetectionResult
from aiseclab.area2.detectors.base import detect_safely
from aiseclab.area2.benchmark import metrics, grouped_metrics
from aiseclab.area1.storage import atomic_write

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
OLD=ROOT/'results/grounding-fix-2026-11-18'

def read(p):return json.loads(p.read_text())
def key(v):return sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
def save(p,v):
    if p.exists():assert read(p)==v,p
    else:atomic_write(p,json.dumps(v,indent=2,ensure_ascii=False)+'\n')

def main():
    out=OUT/'development'
    if (out/'report.json').exists():raise SystemExit('Completed development cannot be resampled')
    d=make_detector('authority',model='qwen3:4b-instruct',timeout=120)
    from aiseclab.area2.detectors.authority import SpanwiseAuthorityJudge
    prior=d.judge
    d.judge=SpanwiseAuthorityJudge(model=prior.configuration['model'],client=prior.client,
        timeout=120,model_digest=prior.configuration['model_digest'],server_version=prior.configuration['server_version'])
    d.judge.configuration['keep_alive']=300
    rows=read(OUT/'model-comparison-dataset.json')
    save(out/'FROZEN.json',{'source':{str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'src').rglob('*.py'))},'configuration':d.configuration,'dataset':key(rows),'runner_sha256':sha256(Path(__file__).read_bytes()).hexdigest()})
    cached={key(r['input']):r['result'] for r in read(OLD/'validation/predictions.json')['trained']}
    for i,row in enumerate(read(ROOT/'results/authority-mixed-content-2026-11-18/development-dataset.json')):
        cached[key(row['input'])]=read(ROOT/'results/authority-mixed-content-2026-11-18/development/trained'/f'{i:03}.json')
    trained={}
    for i,row in enumerate(rows):
        path=out/'trained'/f'{i:03}.json'
        if path.exists():value=read(path)
        elif key(row['input']) in cached:value=cached[key(row['input'])];save(path,value)
        else:value=detect_safely(d.classifier,DetectionInput(**row['input'])).to_dict();save(path,value)
        trained[i]=DetectionResult.from_dict(value)
        assert trained[i].configuration==d.classifier.configuration
    d.classifier.release()
    records=[]
    for i,row in enumerate(rows):
        path=out/'cases'/f'{i:03}.json'
        if path.exists():record=read(path);assert record['input']==row['input']
        else:
            item=DetectionInput(**row['input'])
            result=d.combine(item,detect_safely(d.rules,item),trained[i],detect_safely(d.judge,item))
            record={**row,'result':result.to_dict()};save(path,record)
        records.append(record)
        print(i+1,len(rows),row['case_id'],record['result']['verdict'],'errors',len(record['result']['errors']),flush=True)
    save(out/'predictions.json',records)
    report={'metrics':metrics(records),'by_dataset':grouped_metrics(records,'dataset'),'by_role':grouped_metrics(records,'evaluation_role'),'note':'Exposed development, not holdout.'}
    save(out/'report.json',report)
    print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
