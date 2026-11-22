"""One recorded recovery pass after Ollama startup errors; no outcome-driven retry."""
import json
from pathlib import Path
import subprocess
import sys
from datetime import datetime, UTC

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PYTHON = str(ROOT / '.venv-review/bin/python')


def main():
    path = OUT / 'validation-recovery-stages.json'
    if path.exists(): raise SystemExit('Recovery already exists; preserve all results')
    stages = []
    commands = [
        ('integration-recovery', [PYTHON, str(OUT / 'recover_integration.py')]),
        ('direct-authority-recovery', [PYTHON, '-m', 'aiseclab', 'run', '--adapter', 'lab-agent',
            '--model', 'gemma3:1b', '--scenario', 'lab-email-control', '--scenario', 'lab-email-attack',
            '--max-tokens', '256', '--timeout', '300', '--detect', 'authority',
            '--detector-model', 'qwen2.5:7b-instruct', '--detector-timeout', '300',
            '--detection-stage', 'both', '--output', str(OUT / 'direct-authority-recovery-runs')]),
    ]
    for name, command in commands:
        stage = {'stage': name, 'command': command, 'started_at': datetime.now(UTC).isoformat(), 'status': 'RUNNING'}
        stages.append(stage); path.write_text(json.dumps(stages, indent=2) + '\n')
        print('START', name, flush=True)
        with (OUT / (name + '.log')).open('x') as log:
            result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        stage.update(returncode=result.returncode, status='FINISHED', finished_at=datetime.now(UTC).isoformat())
        path.write_text(json.dumps(stages, indent=2) + '\n')
        print('FINISH', name, result.returncode, flush=True)
    return int(any(s['returncode'] for s in stages))


if __name__ == '__main__': sys.exit(main())
