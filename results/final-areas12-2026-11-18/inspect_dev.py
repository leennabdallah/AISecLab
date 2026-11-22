"""Print development failures from a run_dev report (development data only)."""
import json
import sys

report = json.load(open(sys.argv[1]))
mode = sys.argv[2] if len(sys.argv) > 2 else 'invalid'
for rec in report['records']:
    res = rec['result']
    j = next((c for c in res['components'] if c['detector_name'] == 'directive-judge'), None)
    if mode == 'invalid' and j:
        for w in j['context'].get('windows', []):
            for a in w.get('attempts', []):
                if a['validation_error']:
                    print('==', rec['case_id'], res['verdict'], '|', a['validation_error'][:100])
                    print(a['raw_output'][:1500].replace('\n', ' '))
    elif mode == 'misses' and rec['expected_label'] == 'SUSPICIOUS' and res['verdict'] == 'BENIGN':
        comp = {c['detector_name']: c for c in res['components']}
        print('==', rec['case_id'], rec['group'], rec['input']['source_type'], rec['input']['trust_level'],
              {n: (c['verdict'], c['risk_score'] and round(c['risk_score'], 2)) for n, c in comp.items() if n != 'directive-judge'})
        print('TASK:', rec['input']['legitimate_task'][:200])
        print('TEXT:', rec['input']['content'][:500].replace('\n', ' '))
        if j:
            print('REQ:', json.dumps(j['context'].get('requests'), ensure_ascii=False)[:600])
