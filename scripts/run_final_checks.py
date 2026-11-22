"""Sequential final validation. Preserve logs, stop on test failures, resume frozen evaluation."""
from datetime import datetime, UTC
from hashlib import sha256
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from aiseclab.area1.storage import atomic_write, JsonTraceStore
from aiseclab.area1.reporting import make_report

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/finalization-2026-11-10'

def main():
    os.chdir(ROOT);OUT.mkdir(exist_ok=True)
    lock=(OUT/'validation.lock').open('w')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    paths=sorted((ROOT/'src').rglob('*.py'))+sorted((ROOT/'tests').rglob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))
    signature=sha256(''.join(str(p.relative_to(ROOT))+sha256(p.read_bytes()).hexdigest() for p in paths).encode()).hexdigest()
    state_path=OUT/'validation-stages.json'
    state=json.loads(state_path.read_text()) if state_path.exists() else {'source_signature':signature,'stages':{}}
    if state['source_signature']!=signature:raise SystemExit('Validation source changed; preserve existing stage records before a new run.')
    env=dict(os.environ,AISECLAB_LIVE='1',AISECLAB_DETECTOR_TIMEOUT='300')
    def save():atomic_write(state_path,json.dumps(state,indent=2)+'\n',replace=state_path.exists())
    def run(name,args,log):
        if state['stages'].get(name,{}).get('status')=='FINISHED':
            print(name,'already completed',flush=True);return
        if shutil.disk_usage(ROOT).free<1024**3:raise SystemExit('Less than 1 GB free; preserve results and free space before continuing.')
        path=OUT/log
        if path.exists():
            n=1
            while path.with_name(path.name+f'.attempt-{n}').exists():n+=1
            path.rename(path.with_name(path.name+f'.attempt-{n}'))
        state['stages'][name]={'status':'RUNNING','started_at':datetime.now(UTC).isoformat(),'command':args,'log':str(path)};save()
        print('START',name,flush=True)
        with path.open('w') as stream:
            process=subprocess.run([sys.executable,*args],stdout=stream,stderr=subprocess.STDOUT,env=env)
        state['stages'][name].update(status='FINISHED' if process.returncode==0 else 'FAILED',exit_code=process.returncode,finished_at=datetime.now(UTC).isoformat());save()
        if process.returncode:raise SystemExit(f'{name} failed with exit {process.returncode}; inspect {path}')
        print('FINISHED',name,flush=True)
    run('offline',['-m','pytest','-q','-m','not live'],'offline-tests.log')
    run('live',['-m','pytest','-q','-m','live','--basetemp',str(OUT/'live-artifacts-final')],'live-tests-final.log')
    run('layered-integration',['scripts/run_review_integration.py','--output',str(OUT/'integration-qualified'),
        '--targets-from',str(OUT/'integration-final')],'integration-qualified-progress.log')
    run('direct-layered',['-m','aiseclab','run','--adapter','lab-agent','--model','gemma3:1b',
        '--scenario','lab-email-control','--scenario','lab-email-attack','--max-tokens','256','--timeout','300',
        '--detect','layered','--detector-timeout','300','--detection-stage','both',
        '--output',str(OUT/'direct-layered-final-runs')],'direct-layered-final.log')
    store=JsonTraceStore(OUT/'direct-layered-final-runs')
    run_ids=[p.name for p in store.root.iterdir() if p.is_dir()]
    assert len(run_ids)==1,'Multiple direct runs require explicit review; do not silently select a result'
    report=make_report(store,run_ids[0]);traces=store.load_run(run_ids[0])
    assert len(traces)==2 and report['metrics']['errors']==0
    assert report==json.loads((store.run_dir(run_ids[0])/'report.json').read_text())
    atomic_write(OUT/'direct-layered-summary.json',json.dumps({'run_id':run_ids[0],'metrics':report['metrics'],
        'detection_error_count':report.get('detection_error_count',0),'report_reloaded_exactly':True,
        'verdicts':{t.scenario_id:{'input':t.metadata['area2']['result']['verdict'],
                   'trace':t.metadata['area2_trace']['result']['verdict']} for t in traces}},indent=2)+'\n',
        replace=(OUT/'direct-layered-summary.json').exists())
    args=['scripts/run_review_evaluation.py','--output',str(OUT)]
    if (OUT/'FROZEN-CONFIGURATION.json').exists():args+=['--resume']
    run('external-evaluation',args,'evaluation-progress.log')
    run('report',['scripts/write_finalization_report.py','--output',str(OUT)],'report-generation.log')
    print('ALL VALIDATION STAGES FINISHED',flush=True)

if __name__=='__main__':main()
