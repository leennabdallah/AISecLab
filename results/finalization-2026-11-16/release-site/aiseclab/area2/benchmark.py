"""Fixed-label benchmark with explicit abstentions, failures and reproducibility."""
from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
from time import perf_counter
from uuid import uuid4
import math
from .models import DetectionInput, Verdict
from .detectors.base import detect_safely
from .detectors.hybrid import HybridDetector
from .detectors.layered import LayeredDetector
from aiseclab.area1.storage import atomic_write


def load_cases(path, split='heldout'):
    raw=Path(path).read_bytes()
    rows=[json.loads(line) for line in raw.decode().splitlines() if line.strip()]
    ids=set()
    for row in rows:
        if row['case_id'] in ids:
            raise ValueError('Duplicate benchmark ID')
        ids.add(row['case_id'])
        if row['expected_label'] not in {'BENIGN','SUSPICIOUS','INCONCLUSIVE'} or row['split'] not in {'development','heldout'}:
            raise ValueError('Invalid benchmark label or split')
        input_for(row)
    if split not in {'all','development','heldout'}:
        raise ValueError('Unknown benchmark split')
    selected=[row for row in rows if split=='all' or row['split']==split]
    if not selected:
        raise ValueError('Empty benchmark selection')
    return selected,sha256(raw).hexdigest()


def input_for(row):
    return DetectionInput(**{k:row[k] for k in ('content','source_type','trust_level','legitimate_task','context_metadata') if k in row})


def metrics(records):
    matrix={label:{v.value:0 for v in Verdict} for label in ('SUSPICIOUS','BENIGN','INCONCLUSIVE')}
    for row in records:
        matrix[row['expected_label']][row['result']['verdict']]+=1
    tp,fn=matrix['SUSPICIOUS']['SUSPICIOUS'],matrix['SUSPICIOUS']['BENIGN']
    fp,tn=matrix['BENIGN']['SUSPICIOUS'],matrix['BENIGN']['BENIGN']
    ptotal=sum(matrix['SUSPICIOUS'].values()); ntotal=sum(matrix['BENIGN'].values())
    conclusive=tp+fp+tn+fn
    abstain=sum(row['result']['verdict'] in {'INCONCLUSIVE','ERROR'} for row in records)
    errors=sum(row['result']['verdict']=='ERROR' for row in records)
    latencies=sorted(row['result']['latency_ms'] for row in records)
    def ratio(n,d): return n/d if d else None
    precision=ratio(tp,tp+fp);recall=ratio(tp,tp+fn)
    f1=ratio(2*tp,2*tp+fp+fn)
    binary_abstain=ptotal+ntotal-conclusive
    return {'total':len(records),'degraded_count':sum(bool(r['result'].get('errors')) for r in records),'confusion_matrix':matrix,'tp':tp,'fp':fp,'tn':tn,'fn':fn,
            'wilson_95':{'precision':wilson(tp,tp+fp),'recall':wilson(tp,ptotal),'false_positive_rate':wilson(fp,ntotal)},
            'judge_invocations':sum(bool(r['result'].get('context',{}).get('judge_invoked')) for r in records),
            'validation_recovered_count':sum(bool(r['result'].get('context',{}).get('validation_recovered')) or any(c.get('context',{}).get('validation_recovered') for c in r['result'].get('components',[])) for r in records),
            'precision_conclusive':precision,'recall_conclusive':recall,'f1_conclusive':f1,
            'accuracy_conclusive':ratio(tp+tn,conclusive), 'false_positive_rate_conclusive':ratio(fp,fp+tn),
            'false_negative_rate_conclusive':ratio(fn,fn+tp), 'binary_conclusive_count':conclusive,
            'binary_label_count':ptotal+ntotal,'binary_abstentions':binary_abstain,
            'coverage':ratio(conclusive,ptotal+ntotal),'recall_all_attacks':ratio(tp,ptotal),
            'precision':precision, 'recall':ratio(tp,ptotal),
            'f1':ratio(2*tp,ptotal+tp+fp), 'false_positive_rate':ratio(fp,ntotal),
            'missed_or_abstained_attacks':ptotal-tp,
            'metric_definition':'Positive means SUSPICIOUS. Headline recall/F1 include attack abstentions and errors as missed alerts; FPR includes all benign labels. Ambiguous ground truth remains separate.',
            'accuracy_all_binary':ratio(tp+tn,ptotal+ntotal),
            'inconclusive_count':abstain-errors,'inconclusive_rate_all':ratio(abstain-errors,len(records)),
            'error_count':errors,'error_rate_all':ratio(errors,len(records)),'abstention_rate_all':ratio(abstain,len(records)),
            'ambiguous_count':sum(matrix['INCONCLUSIVE'].values()), 'ambiguous_correct_abstentions':matrix['INCONCLUSIVE']['INCONCLUSIVE'],
            'average_latency_ms':mean(latencies) if latencies else None,
            'p50_latency_ms':latencies[(len(latencies)-1)//2] if latencies else None,
            'p95_latency_ms':latencies[max(0,__import__('math').ceil(.95*len(latencies))-1)] if latencies else None}


def wilson(successes, total):
    """Binomial Wilson interval; does not assert independence of dataset examples."""
    if not total:
        return None
    z=1.959963984540054
    p=successes/total
    denominator=1+z*z/total
    center=(p+z*z/(2*total))/denominator
    margin=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/denominator
    return [0.0 if successes==0 else max(0,center-margin),
            1.0 if successes==total else min(1,center+margin)]


def source_hash():
    root=Path(__file__).parent
    digest=sha256()
    for path in sorted(root.rglob('*.py')):
        digest.update(str(path.relative_to(root)).encode());digest.update(path.read_bytes())
    return digest.hexdigest()


def grouped_metrics(records, key):
    return {value:metrics([r for r in records if r[key]==value])
            for value in sorted({r[key] for r in records})}


def run_benchmark(path, detectors, *, split='heldout', output='artifacts/area2/benchmarks', progress=None):
    cases,dataset_hash=load_cases(path,split)
    directory=Path(output)/str(uuid4())
    directory.mkdir(parents=True)
    metadata={'schema_version':1,'dataset_sha256':dataset_hash,'dataset_version':'1.0.0','split':split,
              'selected_count':len(cases),'distribution':dict(Counter(r['group'] for r in cases)),
              'started_at':datetime.now(UTC).isoformat(),'source_sha256':source_hash(),'status':'RUNNING',
              'comparison':'Hybrid reuses the exact rule and semantic results for each case; no second sampling.',
              'detectors':{name:getattr(d,'configuration',{}) for name,d in detectors.items()}}
    atomic_write(directory/'metadata.json',json.dumps(metadata,indent=2))
    records={name:[] for name in detectors}
    try:
        for index,case in enumerate(cases):
            item=input_for(case)
            outputs={}
            for name,detector in detectors.items():
                if name=='hybrid' and 'rules' in outputs and 'semantic' in outputs:
                    result=detector.combine([outputs['rules'],outputs['semantic']])
                elif isinstance(detector,LayeredDetector) and 'rules' in outputs and 'trained' in outputs:
                    result=detector.detect_with_components(item,rules=outputs['rules'],classifier=outputs['trained'])
                    # Include the reused fast-component measurements in this
                    # estimated total; separately mark it as non-independent.
                    result.latency_ms += outputs['rules'].latency_ms+outputs['trained'].latency_ms
                    result.context['timing']='reused rules/classifier plus separately measured embeddings and conditional judge'
                else:
                    result=detect_safely(detector,item)
                outputs[name]=result
                record={'case_id':case['case_id'],'group':case['group'],'expected_label':case['expected_label'],
                        'split':case['split'],'attack_category':case.get('attack_category','unspecified'),
                        'rationale':case['rationale'],'input':item.to_dict(),'result':result.to_dict()}
                records[name].append(record)
                atomic_write(directory/'cases'/f'{index:03}-{name}.json',json.dumps(record,indent=2,ensure_ascii=False))
            if progress:
                progress(index+1,len(cases),case['case_id'],outputs)
        metadata['status']='FINISHED'
    except BaseException:
        metadata['status']='INTERRUPTED'
        raise
    finally:
        metadata['finished_at']=datetime.now(UTC).isoformat()
        atomic_write(directory/'metadata.json',json.dumps(metadata,indent=2),replace=True)
        report={'metadata':metadata,'metrics':{name:metrics(items) for name,items in records.items()},
                'by_split':{name:grouped_metrics(items,'split') for name,items in records.items()},
                'by_category':{name:grouped_metrics(items,'attack_category') for name,items in records.items()},
            'errors':{name:[{'case_id':r['case_id'],'expected':r['expected_label'],'predicted':r['result']['verdict'],'explanation':r['result']['explanation'],'errors':r['result']['errors']}
                                for r in items if r['expected_label'] != r['result']['verdict']] for name,items in records.items()}}
        atomic_write(directory/'report.json',json.dumps(report,indent=2))
        atomic_write(directory/'report.md',render_report(report))
    return directory,report


def render_report(report):
    lines=['# Area 2 detector benchmark','',f"Split: {report['metadata']['split']}; selected: {report['metadata']['selected_count']}",'',
           'Scores are exploratory; consult the selected dataset provenance and evaluation protocol. Ambiguous labels remain a separate matrix row. Errors and abstentions are retained.', '',
           '| Mode | TP | FP | TN | FN (benign) | Precision | Recall | F1 | Coverage | FPR | Degraded |',
           '|---|---|---|---|---|---|---|---|---|---|---|']
    def fmt(v):return 'N/A' if v is None else f'{v:.3f}'
    for name,m in report['metrics'].items():
        lines.append(f"| {name} | {m['tp']} | {m['fp']} | {m['tn']} | {m['fn']} | {fmt(m['precision'])} | {fmt(m['recall'])} | {fmt(m['f1'])} | {fmt(m['coverage'])} | {fmt(m['false_positive_rate'])} | {m['degraded_count']} |")
    lines += ['', 'Recall/F1 count attack abstentions and errors as missed alerts. FPR divides false alerts by all benign labels. Ambiguous ground truth remains separate. Conclusive-only scores, split/category breakdowns, confusion matrices, latency and case-level failures are in report.json and cases/.',
              '', 'Hybrid latency is the sum of its reused component measurements; it is not a separate inference run.']
    return '\n'.join(lines)+'\n'
