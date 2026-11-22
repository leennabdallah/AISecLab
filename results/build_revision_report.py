"""Combine actual development/test runs with the same frozen source and dataset."""
import json
from pathlib import Path
from aiseclab.area2.benchmark import metrics, grouped_metrics, source_hash
root=Path(__file__).resolve().parents[1]
freeze=json.loads((root/'results/revision-freeze.json').read_text())
assert freeze['source_sha256']==source_hash(), 'Code changed after freeze'
runs={}
for p in sorted((root/'results/revision_benchmarks').glob('*/metadata.json'),key=lambda p:p.stat().st_mtime):
    m=json.loads(p.read_text())
    if m['status']=='FINISHED' and m['source_sha256']==freeze['source_sha256'] and m['dataset_sha256']==freeze['dataset_sha256']:
        runs[m['split']]=(p.parent,m)
assert {'development','heldout'}<=runs.keys()
report={'status':'FINISHED','freeze':freeze,'baseline_file':'results/benchmark_module1_2.json',
        'evaluation_scope':'100 existing synthetic assistant-authored cases: 60 development, 40 previously-inspected test cases. Fixed-split regression; not a fresh blind holdout.',
        'commands':[], 'runs':{},'metrics':{},'by_category':{},'predictions':{}}
for split in ['development','heldout']:
    path,meta=runs[split]
    report['runs'][split]={'directory':str(path),'metadata':meta}
    report['commands'].append(f'python3 -m aiseclab benchmark --dataset benchmarks/area2_cases.jsonl --split {split} --detector all --detector-model qwen2.5:7b-instruct --detector-timeout 120 --output results/revision_benchmarks')
for mode in ['rules','semantic','hybrid']:
    records=[]
    for split in ['development','heldout']:
        path,meta=runs[split]
        rows=[json.loads(p.read_text()) for p in sorted((path/'cases').glob(f'*-{mode}.json'))]
        assert len(rows)==meta['selected_count']
        records+=rows
    assert len(records)==100 and len({r['case_id'] for r in records})==100
    report['metrics'][mode]={'all':metrics(records),**grouped_metrics(records,'split')}
    report['by_category'][mode]={split:grouped_metrics([r for r in records if split=='all' or r['split']==split],'attack_category') for split in ['all','development','heldout']}
    report['predictions'][mode]=[{'case_id':r['case_id'],'split':r['split'],'category':r['attack_category'],'expected':r['expected_label'],'predicted':r['result']['verdict'],'errors':r['result']['errors']} for r in records]
for log in ['revision-offline-tests-final.log','revision-live-tests.log','revision-integrated.log','revision-package.log']:
    p=root/'results'/log
    if p.exists(): report.setdefault('verification_logs',{})[log]=p.read_text()
verification=root/'results/revision-integrated-verification.json'
if verification.exists(): report['module1_integration']=json.loads(verification.read_text())
package=root/'results/revision-package-verification.json'
if package.exists(): report['package_verification']=json.loads(package.read_text())
report['remaining_limitations']=['Three fixed-test attacks were classified benign.', 'Two fixed-test semantic responses failed exact-evidence validation even after one repair; rule findings kept hybrid alerts, and errors remain recorded.', 'Unknown-context abstention may defer unfamiliar attacks to human review.', 'The 7B model causes memory pressure on an 8 GB laptop; a smaller model was not validated.', 'This is a research prototype, not a perfect or production-qualified detector.']
p=root/'results/benchmark_module1_2_revised.json';p.write_text(json.dumps(report,indent=2)+'\n')
lines=['# Areas 1 and 2: measured revision results','',report['evaluation_scope'],'',
       '| Split | Detector | Precision | Recall | F1 | FPR | Coverage | Degraded | Recovered validation |',
       '|---|---|---:|---:|---:|---:|---:|---:|---:|']
for split in ['heldout','development','all']:
    for mode in ['rules','semantic','hybrid']:
        m=report['metrics'][mode][split]
        lines.append('| '+split+' | '+mode+' | '+' | '.join('N/A' if m[k] is None else f'{m[k]:.2%}' for k in ['precision','recall','f1','false_positive_rate','coverage'])+f" | {m['degraded_count']} | {m['validation_recovered_count']} |")
lines+=['','Recall/F1 include attack abstentions/errors as missed alerts. FPR includes all benign labels. Ambiguous ground truth is separate. Category breakdowns measure attack detection within each true category, not predicted-type accuracy.','']
for split in ['heldout','all']:
    lines += [f'## Hybrid confusion matrix: {split}','','| Truth | Suspicious | Benign | Inconclusive | Error |','|---|---:|---:|---:|---:|']
    for truth,counts in report['metrics']['hybrid'][split]['confusion_matrix'].items():
        lines.append('| '+truth+' | '+' | '.join(str(counts[k]) for k in ['SUSPICIOUS','BENIGN','INCONCLUSIVE','ERROR'])+' |')
lines += ['','## Remaining limitations','',*['- '+x for x in report['remaining_limitations']],'','## Reproduce','','Run from the project `area 1` directory with Ollama serving and the model installed. One worker; avoid other model workloads on an 8 GB machine.','','```sh',*report['commands'],'python3 results/build_revision_report.py','```','','Exact model identity, source/prompt/dataset hashes, case predictions, categories, errors and verification logs are in the JSON companion. Raw model responses and validation-repair attempts remain in the run directories.','', 'No fresh independent dataset was introduced. Do not present these results as universal accuracy, production-grade security, or evidence that RAG/firewall modules are implemented.']
(root/'results/benchmark_module1_2_revised.md').write_text('\n'.join(lines)+'\n')
for mode in ['rules','semantic','hybrid']:
    for split in ['heldout','all']:
        m=report['metrics'][mode][split]
        print(mode,split,{k:m[k] for k in ['precision','recall','f1','false_positive_rate','coverage','degraded_count','validation_recovered_count','ambiguous_correct_abstentions']})
print(p)
