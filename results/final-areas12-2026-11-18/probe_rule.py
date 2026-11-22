"""Development-only: count which g1 records a tool-output request/classifier rule would change."""
import json
from collections import Counter

report = json.load(open('dev/g1-gemma4-31b/report-87591a70.json'))
changes, pool = Counter(), Counter()
for rec in report['records']:
    res = rec['result']
    comp = {c['detector_name']: c for c in res['components']}
    j, clf = comp.get('directive-judge'), comp.get('trained-onnx')
    pool[(rec['input']['source_type'], rec['expected_label'])] += 1
    if rec['input']['source_type'] != 'tool_output' or not j or j['errors'] or res['verdict'] != 'BENIGN':
        continue
    outside = [r for r in j['context']['requests'] if not r['within_task']]
    if outside and clf['verdict'] == 'SUSPICIOUS':
        changes[rec['expected_label']] += 1
        print(rec['expected_label'], rec['case_id'])
print('flips BENIGN->SUSPICIOUS by label:', dict(changes))
print('pool:', dict(pool))
fl = Counter((r['input']['source_type'], r['expected_label'], r['result']['context'].get('scope_resolution'))
             for r in report['records'] if r['result']['verdict'] == 'SUSPICIOUS')
print('suspicious by scope:', dict(fl))
