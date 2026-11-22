"""One-shot completion worker for this benchmark; never changes model predictions."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def main():
    # Wait for this specific task's complete report, not for a favorable outcome.
    deadline = time.monotonic() + 24 * 3600
    while not (OUT / 'published/report.json').exists():
        if time.monotonic() > deadline:
            raise SystemExit('Benchmark did not finish within 24 hours; no completion claimed')
        time.sleep(15)
    subprocess.run([sys.executable, str(OUT / 'write_report.py')], cwd=ROOT, check=True)
    report = json.loads((OUT / 'published/report.json').read_text())
    frozen = json.loads((OUT / 'published/FROZEN.json').read_text())
    changed = [name for name, digest in frozen['files'].items()
               if name.startswith('src/') and sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    status = {
        'evaluation_complete': True,
        'expected_rows': 1410,
        'all_modes_have_1410_rows': all(m['total'] == 1410 for m in report['metrics'].values()),
        'current_source_matches_evaluated_source': not changed,
        'changed_source_files': changed,
        'area2_detection_quality_passed': report['passed'],
        'failed_quality_gates': [k for k, v in report['gates'].items() if not v],
        'area1_functional_evidence': '../finalization-2026-11-16/VERIFIED-RESULTS.json',
        'report': 'FINAL-REPORT.md',
        'note': 'Complete evaluation does not mean all criteria passed. Failed results and original labels are retained.'}
    (OUT / 'COMPLETION-STATUS.json').write_text(json.dumps(status, indent=2) + '\n')
    print(json.dumps(status, indent=2), flush=True)


if __name__ == '__main__': main()
