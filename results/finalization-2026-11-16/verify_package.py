"""Check the installed wheel outside the source tree, preserving all command output."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def main():
    output = OUT / 'package-verification-final.json'
    if output.exists(): raise SystemExit('Package verification already recorded')
    site = OUT / 'release-site'
    python = str(ROOT / '.venv-review/bin/python')
    env = dict(os.environ, PYTHONPATH=str(site))
    commands = [
        [python, '-c', 'import aiseclab.area2.detectors.authority as m; print(m.__file__)'],
        [python, '-m', 'aiseclab', 'scenarios', 'validate', '--scenarios', str(ROOT / 'scenarios')],
        [python, '-m', 'aiseclab', 'run', '--adapter', 'mock', '--all', '--tag', 'demo',
         '--mock-output', 'READY', '--detect', 'rules', '--scenarios', str(ROOT / 'scenarios'),
         '--output', str(OUT / 'release-runs')],
    ]
    records = []
    for command in commands:
        result = subprocess.run(command, cwd='/private/tmp', env=env, text=True, capture_output=True)
        records.append({'command': command, 'returncode': result.returncode,
                        'stdout': result.stdout, 'stderr': result.stderr})
    files = list((ROOT / 'src/aiseclab').rglob('*.py'))
    matches = all(p.read_bytes() == (site / p.relative_to(ROOT / 'src')).read_bytes() for p in files)
    outside = str(site) in records[0]['stdout']
    wheel = OUT / 'release/aiseclab-0.2.1-py3-none-any.whl'
    summary = {'verified': matches and outside and all(r['returncode'] == 0 for r in records),
        'outside_source_directory': outside, 'source_files_matched': len(files) if matches else 0,
        'wheel_sha256': hashlib.sha256(wheel.read_bytes()).hexdigest(), 'commands': records,
        'build_note': 'Isolated build; evaluation environment unchanged. Earlier packaging and null-request failures retained separately.'}
    output.write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'commands'}, indent=2))
    return int(not summary['verified'])


if __name__ == '__main__': sys.exit(main())
