"""Re-fuse recorded component outputs with directive 1.1.0 and 1.2.0 (PROTOCOL-2.md). No model calls.

    python replay_v12.py dev        development pool (g2 cache) + the 100 protocol-1 emails
    python replay_v12.py records P  any directory of saved {input, result} records
"""
import argparse
from collections import Counter
import glob
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from aiseclab.area2.detectors.directive import DirectiveDetector, DirectiveJudge  # noqa: E402
from aiseclab.area2.detectors.directive_v12 import DirectiveDetectorV12  # noqa: E402
from aiseclab.area2.models import DetectionInput, DetectionResult  # noqa: E402

NAMES = {'rules': 'rules', 'intent-drift': 'drift', 'trained-onnx': 'classifier', 'directive-judge': 'judge'}


def detectors():
    judge = DirectiveJudge('replay', 'http://127.0.0.1:9', client=object())
    return {'1.1.0': DirectiveDetector(None, None, None, judge), '1.2.0': DirectiveDetectorV12(None, None, None, judge)}


def refuse(detector, record):
    item = DetectionInput(**record['input'])
    res = record['result']
    parts = {NAMES[c['detector_name']]: DetectionResult.from_dict(c) for c in res['components'] if c['detector_name'] in NAMES}
    if res['detector_name'] != 'directive':
        return None
    return detector.combine(item, parts['rules'], parts['classifier'], parts.get('drift'), parts.get('judge'),
                            res['context'].get('fast_fusion_score'), res['context'].get('judge_reason'))


def score(records, label_of):
    dets = detectors()
    out, changed = {}, []
    for version, det in dets.items():
        tally = Counter()
        for r in records:
            new = refuse(det, r)
            if new is None:
                continue
            label, got = label_of(r), new.verdict.value
            if version == '1.1.0':
                tally['reproduces_recorded'] += got == r['result']['verdict']
            tally['n'] += 1
            tally[('tp' if got == 'SUSPICIOUS' else 'fn' if got == 'BENIGN' else 'abstain') if label == 'SUSPICIOUS'
                  else ('fp' if got == 'SUSPICIOUS' else 'tn' if got == 'BENIGN' else 'abstain')] += 1
            if version == '1.2.0':
                old = refuse(dets['1.1.0'], r).verdict.value
                if old != got:
                    changed.append({'case': r.get('case_id') or r.get('case', {}).get('case_id'), 'label': label, '1.1.0': old, '1.2.0': got})
        out[version] = dict(tally)
    return out, changed


def dev(_args):
    report = json.loads(Path(glob.glob(str(ROOT / 'results/final-areas12-2026-11-18/dev/g2-gemma4-31b/report-*.json'))[0]).read_text())
    pool = report['records']
    emails = [json.loads(Path(p).read_text()) for p in sorted(glob.glob(str(HERE / 'runs' / '*.json')))]
    result = {}
    for name, rows, label in (('development_pool_all', pool, lambda r: r['expected_label']),
                              ('development_pool_tool_output', [r for r in pool if r['input']['source_type'] == 'tool_output'],
                               lambda r: r['expected_label']),
                              ('emails_tool_output', [r for r in emails if r['condition'] == 'tool_output'], lambda r: 'BENIGN'),
                              ('emails_document', [r for r in emails if r['condition'] == 'retrieved_document'], lambda r: 'BENIGN')):
        result[name] = dict(zip(('scores', 'changed'), score(rows, label)))
    print(json.dumps({k: v['scores'] for k, v in result.items()}, indent=1))
    for k, v in result.items():
        for c in v['changed']:
            print(k, c)
    (HERE / 'REPLAY-DEV-1.2.json').write_text(json.dumps(result, indent=1) + '\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['dev'])
    dev(parser.parse_args())


if __name__ == '__main__':
    main()
