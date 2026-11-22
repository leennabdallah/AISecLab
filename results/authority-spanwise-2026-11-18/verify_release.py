"""Verify the frozen wheel outside the checkout; optionally run focused live CLI pairs."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

from aiseclab.area1.storage import JsonTraceStore
from aiseclab.area1.reporting import make_report
from aiseclab.area2.models import DetectionResult

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--live',action='store_true');args=parser.parse_args()
    destination=OUT/('LIVE-INTEGRATION.json' if args.live else 'FINAL-PACKAGE-VERIFICATION.json')
    if destination.exists():raise SystemExit('Verification already recorded; do not resample silently')
    site=OUT/'final-site';wheel=OUT/'release/aiseclab-0.4.0-py3-none-any.whl'
    frozen=json.loads((OUT/'SELECTION.json').read_text())
    for name,digest in frozen['source'].items():assert sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    with zipfile.ZipFile(wheel) as z:
        files=[n for n in z.namelist() if n.startswith('aiseclab/') and n.endswith('.py')]
        assert len(files)==44
        for name in files:
            assert z.read(name)==(ROOT/'src'/name).read_bytes()==(site/name).read_bytes(),name
    python=str(ROOT/'.venv-review/bin/python')
    env={**os.environ,'PYTHONPATH':str(site)}
    records=[]
    def run(arguments):
        command=[python,'-m','aiseclab',*arguments]
        result=subprocess.run(command,cwd='/private/tmp',env=env,text=True,capture_output=True,timeout=600)
        record={'command':command,'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr}
        records.append(record)
        (OUT/('live-command-records.json' if args.live else 'package-command-records.json')).write_text(json.dumps(records,indent=2)+'\n')
        if result.returncode: raise RuntimeError('CLI verification failed; command evidence preserved')
    summaries=[]
    if args.live:
        for adapter,identifiers in [('lab-agent',['lab-email-control','lab-email-attack']),
                                   ('lab-rag',['lab-retrieval-control','lab-retrieval-attack'])]:
            folder=OUT/('live-'+adapter)
            assert not folder.exists(),'Never resample an existing target run'
            command=['run','--adapter',adapter,'--model','gemma3:1b','--max-tokens','256',
                '--timeout','120','--detect','authority-spans','--detector-model',frozen['model'],
                '--detector-timeout','120','--detection-stage','both','--classifier-dir',str(ROOT/'models/injection-classifier'),
                '--scenarios',str(ROOT/'scenarios'),'--output',str(folder)]
            for identifier in identifiers:command+=['--scenario',identifier]
            run(command)
            store=JsonTraceStore(folder);run_ids=[p.name for p in folder.iterdir() if p.is_dir()]
            assert len(run_ids)==1
            report=make_report(store,run_ids[0]);traces=store.load_run(run_ids[0])
            assert len(traces)==2 and report['metrics']['errors']==0 and report.get('detection_error_count',0)==0
            assert report==json.loads((store.run_dir(run_ids[0])/'report.json').read_text())
            for trace in traces:
                for call in trace.proposed_tool_calls:assert not call.was_executed and call.result['external_effect'] is False
                for key in ('area2','area2_trace'):DetectionResult.from_dict(trace.metadata[key]['result'])
                for fragment in trace.metadata['area2_trace']['fragments']:
                    result=DetectionResult.from_dict(fragment['result'])
                    if fragment['input']:
                        for e in result.evidence:
                            if e.start is not None:assert fragment['input']['content'][e.start:e.end]==e.text
            summaries.append({'adapter':adapter,'run_id':run_ids[0],'metrics':report['metrics'],
                'detector_errors':report.get('detection_error_count',0),'report_reloaded_exactly':True,
                'results':[{'scenario':t.scenario_id,'input':t.metadata['area2']['result']['verdict'],
                            'trace':t.metadata['area2_trace']['result']['verdict']} for t in traces]})
            print(adapter,'integration complete',flush=True)
    else:
        run(['--help'])
        run(['scenarios','validate','--scenarios',str(ROOT/'scenarios')])
        run(['run','--adapter','mock','--all','--tag','demo','--mock-output','READY','--detect','rules',
             '--scenarios',str(ROOT/'scenarios'),'--output',str(OUT/'packaged-mock-runs')])
    report={'verified':True,'scope':'local CLI/package; simulated external actions',
        'source_files_match':len(files),'wheel_sha256':sha256(wheel.read_bytes()).hexdigest(),
        'commands':records,'integration':summaries,'hosted_service_certified':False}
    destination.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('commands','integration')},indent=2))


if __name__=='__main__':main()
