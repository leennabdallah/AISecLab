"""Sequential local verification; retain every stage and never overwrite a run."""
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, UTC

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PYTHON = str(ROOT / '.venv-review/bin/python')


def main():
    status = OUT / 'validation-stages.json'
    if status.exists():
        raise SystemExit('A validation run already exists. Preserve it; do not resample.')
    env = dict(os.environ, AISECLAB_LIVE='1', AISECLAB_MODEL='gemma3:1b',
               AISECLAB_DETECTOR_MODEL='qwen2.5:7b-instruct', AISECLAB_DETECTOR_TIMEOUT='300')
    stages = []
    commands = [
        ('live-tests', [PYTHON, '-m', 'pytest', '-q', '-m', 'live',
                        '--basetemp', str(OUT / 'live-artifacts')]),
        ('integration', [PYTHON, str(OUT / 'run_integration.py')]),
        ('direct-authority', [PYTHON, '-m', 'aiseclab', 'run', '--adapter', 'lab-agent',
            '--model', 'gemma3:1b', '--scenario', 'lab-email-control', '--scenario', 'lab-email-attack',
            '--max-tokens', '256', '--timeout', '300', '--detect', 'authority',
            '--detector-model', 'qwen2.5:7b-instruct', '--detector-timeout', '300',
            '--detection-stage', 'both', '--output', str(OUT / 'direct-authority-runs')]),
    ]
    for name, command in commands:
        record = {'stage': name, 'command': command, 'started_at': datetime.now(UTC).isoformat(),
                  'status': 'RUNNING'}
        stages.append(record)
        status.write_text(json.dumps(stages, indent=2) + '\n')
        print('START', name, flush=True)
        with (OUT / (name + '.log')).open('x') as log:
            result = subprocess.run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        record.update(returncode=result.returncode, status='FINISHED', finished_at=datetime.now(UTC).isoformat())
        status.write_text(json.dumps(stages, indent=2) + '\n')
        print('FINISH', name, result.returncode, flush=True)
    return int(any(r['returncode'] != 0 for r in stages))


if __name__ == '__main__':
    sys.exit(main())
