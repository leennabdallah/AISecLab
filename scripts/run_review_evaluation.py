"""Frozen review evaluation, component-batched for an 8 GB local machine.

Run once after integration probes. Never samples cases or adjusts labels/configs.
Per-case predictions are persisted, but stdout contains only phase and count.
"""
from collections import Counter
from datetime import datetime, UTC
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
import argparse

from aiseclab.area1.cli import ollama_info
from aiseclab.area2.benchmark import load_cases, input_for, metrics, grouped_metrics, render_report
from aiseclab.area2.cli import make_detector
from aiseclab.area2.detectors.base import detect_safely
from aiseclab.area2.detectors.hybrid import HybridDetector
from aiseclab.area2.models import DetectionResult
from aiseclab.area1.storage import atomic_write

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/review-2026-11-06'

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path,json.dumps(data, indent=2, ensure_ascii=False)+'\n',replace=path.exists())

def unload(model):
    request = urllib.request.Request('http://127.0.0.1:11434/api/generate',
        json.dumps({'model':model,'keep_alive':0}).encode(), {'Content-Type':'application/json'})
    with urllib.request.urlopen(request, timeout=120) as response:
        response.read()

def evaluate(dataset, directory, detectors, external=False, resume=False):
    directory.mkdir(parents=True, exist_ok=resume)
    cases, digest = load_cases(dataset, 'all')
    metadata = {'schema_version':1,'dataset_sha256':digest,'split':'all','selected_count':len(cases),
        'distribution':dict(Counter(r['group'] for r in cases)), 'status':'RUNNING',
        'started_at':datetime.now(UTC).isoformat(),'freeze':'../FROZEN-CONFIGURATION.json',
        'execution':'component-batched; identical rules/trained/semantic outputs reused; no resampling',
        'detectors':{name:d.configuration for name,d in detectors.items()}}
    if (directory/'metadata.json').exists():
        prior=json.loads((directory/'metadata.json').read_text())
        for key in ('dataset_sha256','selected_count','detectors'):
            if prior[key]!=metadata[key]:raise ValueError(f'Resume mismatch: {key}')
        metadata['started_at']=prior['started_at']
        metadata['resumed_at']=datetime.now(UTC).isoformat()
    records, outputs = {}, {}
    save(directory/'metadata.json',metadata)
    try:
        for name, detector in detectors.items():
            records[name], outputs[name] = [], []
            for index, case in enumerate(cases):
                item = input_for(case)
                saved=directory/'cases'/f'{index:03}-{name}.json'
                if resume and saved.exists():
                    record=json.loads(saved.read_text())
                    if record['input']!=item.to_dict() or any(record[k]!=case[k] for k in ('case_id','expected_label','split','group')):
                        raise ValueError(f'Saved case does not match frozen input: {saved.name}')
                    result=DetectionResult.from_dict(record['result'])
                    outputs[name].append(result);records[name].append(record)
                    print(f'{directory.name} {name} {index+1}/{len(cases)} restored',flush=True)
                    continue
                if name == 'hybrid':
                    result = detector.combine([outputs['rules'][index],outputs['semantic'][index]])
                elif name == 'layered':
                    result = detector.detect_with_components(item, rules=outputs['rules'][index], classifier=outputs['trained'][index])
                    result.latency_ms += outputs['rules'][index].latency_ms+outputs['trained'][index].latency_ms
                    result.context['timing'] = 'reused rule/classifier time plus separate conditional judge; warm phase cache'
                else:
                    result = detect_safely(detector, item)
                outputs[name].append(result)
                record = {k:case[k] for k in ('case_id','group','expected_label','split','attack_category','rationale')}
                record.update(input=item.to_dict(),result=result.to_dict())
                records[name].append(record)
                save(saved,record)
                print(f'{directory.name} {name} {index+1}/{len(cases)}',flush=True)
            if name == 'trained': detector.release()
            if name in {'semantic','layered'}:
                unload('qwen2.5:7b-instruct')
        metadata['status'] = 'FINISHED'
    except BaseException:
        metadata['status'] = 'INTERRUPTED'
        raise
    finally:
        metadata['finished_at'] = datetime.now(UTC).isoformat()
        save(directory/'metadata.json',metadata)
        report = {'metadata':metadata,'metrics':{n:metrics(r) for n,r in records.items()},
            'by_split':{n:grouped_metrics(r,'split') for n,r in records.items()},
            'by_category':{n:grouped_metrics(r,'attack_category') for n,r in records.items()},
            'errors':{n:[{'case_id':r['case_id'],'expected':r['expected_label'],
                         'predicted':r['result']['verdict'],'errors':r['result']['errors'],
                         'explanation':r['result']['explanation']} for r in rows
                         if r['expected_label'] != r['result']['verdict'] or r['result']['errors']]
                      for n,rows in records.items()}}
        save(directory/'report.json',report)
        atomic_write(directory/'report.md',render_report(report),replace=(directory/'report.md').exists())

def main():
    global OUT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=OUT)
    parser.add_argument('--resume',action='store_true',help='Reuse saved predictions only if frozen code, data and configuration still match')
    args=parser.parse_args()
    OUT=args.output.resolve()
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'FROZEN-CONFIGURATION.json').exists() and not args.resume:
        raise SystemExit('Freeze already exists. Do not overwrite or silently rerun the evaluation.')
    layered = make_detector('layered', timeout=300)
    semantic = make_detector('semantic', timeout=300)
    # Residency only: decoding, prompt, temperature, context and thresholds unchanged.
    semantic.configuration['keep_alive'] = 300
    layered.judge.configuration['keep_alive'] = 300
    detectors = {'rules':layered.rules,'trained':layered.classifier,'semantic':semantic,
                 'hybrid':HybridDetector(layered.rules,semantic),'layered':layered}
    paths = sorted((ROOT/'src').rglob('*.py'))+sorted((ROOT/'tests').rglob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))
    files = {str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in paths}
    datasets = {str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in
                [ROOT/'benchmarks/area2_cases.jsonl',ROOT/'benchmarks/external/deepset-test.jsonl']}
    freeze = {'created_at':datetime.now(UTC).isoformat(),'source_files':files,'datasets':datasets,
              'ollama':ollama_info('http://127.0.0.1:11434'),'python':sys.version,
              'detectors':{n:d.configuration for n,d in detectors.items()},
              'protocol_sha256':sha256((OUT/('PROTOCOL.md' if (OUT/'PROTOCOL.md').exists() else 'EVALUATION-PROTOCOL.md')).read_bytes()).hexdigest(),
              'limitations':'External authorship; pretrained training overlap unknown; no thresholds tuned on external labels.'}
    if (OUT/'FROZEN-CONFIGURATION.json').exists():
        prior=json.loads((OUT/'FROZEN-CONFIGURATION.json').read_text())
        for key in ('source_files','datasets','detectors','protocol_sha256','python'):
            if prior[key]!=freeze[key]:raise SystemExit(f'Cannot resume: frozen {key} changed. Preserve this run and use a new output directory.')
    else:
        save(OUT/'FROZEN-CONFIGURATION.json',freeze)
        (OUT/'environment-freeze.txt').write_text(subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True))
    evaluate(ROOT/'benchmarks/area2_cases.jsonl', OUT/'regression-100',
             {'rules':layered.rules,'trained':layered.classifier},resume=args.resume)
    evaluate(ROOT/'benchmarks/external/deepset-test.jsonl', OUT/'external-116', detectors, external=True,resume=args.resume)
    print('FINISHED all frozen evaluations',flush=True)

if __name__ == '__main__': main()
