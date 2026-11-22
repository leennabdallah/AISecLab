"""Finish authorized verification sequentially, even if the chat is interrupted."""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT=Path(__file__).resolve().parent
deadline=time.monotonic()+7200
while not (OUT/'validation/report.json').exists():
    if time.monotonic()>deadline:raise SystemExit('Waiting budget exceeded; inspect frozen-checks.log before any resume')
    time.sleep(5)
print('Frozen evaluation recorded. Running packaged live integration.',flush=True)
# The evaluation writes its report just before unloading its model. Let that
# bounded unload finish before starting a target model; never overlap workloads.
time.sleep(10)
def run(name,*args):
    subprocess.run([sys.executable,str(OUT/name),*args],check=True)
if not (OUT/'LIVE-INTEGRATION.json').exists():run('verify_release.py','--live')
run('audit_results.py')
run('write_final_report.py')
status=json.loads((OUT/'FINAL-STATUS.json').read_text())
state=json.loads((OUT/'RUN-STATE.json').read_text())
state.update(stage='verification-complete',process_session=None,
    reserved_validation_status='COMPLETE; now exposed, do not tune and reuse as holdout',
    validation_quality_accepted=status['validation_quality_accepted'],
    previously_correct_controls_preserved=status['previously_correct_controls_preserved'],
    final_report='FINAL-REPORT.md',production_ready=False)
(OUT/'RUN-STATE.json').write_text(json.dumps(state,indent=2)+'\n')
print('SPANWISE RELEASE VERIFICATION COMPLETE',flush=True)
