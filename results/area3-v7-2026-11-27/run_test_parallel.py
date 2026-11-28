"""Run the frozen v7 test for one dataset (addendum 5): the same run_v7.run_cases call as `run_v7.py test`,
restricted to one dataset's cases so the three datasets run in parallel processes (separate cache files)."""
import json
import sys

import run_v7 as v

if not v.SELECTION.exists():
    raise SystemExit('Refusing to run the test before SELECTION-v7.json is frozen')
ds = sys.argv[1]
cases = [c for c in map(json.loads, open(v.HERE / 'cases' / 'test.jsonl')) if c['dataset'] == ds]
v.run_cases(cases, v.HERE / 'runs' / 'test', 'test', v.fresh_index, frozen_v7=True)
