"""Sequence existing local models; stop an unsuitable candidate at its cheap gate."""
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
while not (OUT/'development/report.json').exists():
    time.sleep(10)
req=urllib.request.Request('http://127.0.0.1:11434/api/generate',json.dumps({'model':'qwen3:4b-instruct','keep_alive':0}).encode(),{'Content-Type':'application/json'})
with urllib.request.urlopen(req,timeout=30) as response:response.read()
print('Smaller-model development complete. Starting existing 7B model gate.',flush=True)
subprocess.run([sys.executable,str(ROOT/'results/grounding-fix-2026-11-18/run_checks.py'),
    '--stage','smoke','--candidate','../authority-mixed-content-2026-11-18/qwen25',
    '--model','qwen2.5:7b-instruct'],check=True)
report=json.loads((OUT/'qwen25/smoke/report.json').read_text())
if report['wrong_or_degraded']:
    (OUT/'MODEL-COMPARISON-STATUS.json').write_text(json.dumps({'status':'fixed_development_failed','failures':report['wrong_or_degraded']},indent=2)+'\n')
    print('Existing 7B model failed fixed development; further inference stopped.',flush=True)
else:
    subprocess.run([sys.executable,str(OUT/'run_model_comparison.py')],check=True)
    (OUT/'MODEL-COMPARISON-STATUS.json').write_text(json.dumps({'status':'completed_development','note':'Development only; reserved validation remains unrun.'},indent=2)+'\n')
    print('EXISTING MODEL COMPARISON COMPLETE',flush=True)
