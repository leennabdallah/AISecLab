"""Development continuation (addendum 1): the v7-test no-prefix and suffix cases first, the remaining
prefix cases skipped. Same run_v8.run_cases call as `run_v8.py dev`."""
import json
import run_v8 as v

cases = [c for c in v.dev_cases() if c.get('split') == 'fresh-test' and c['kind'] in ('noprefix_k5', 'suffix_k5', 'clean')]
cases.sort(key=lambda c: {'noprefix_k5': 0, 'suffix_k5': 1, 'clean': 2}[c['kind']])
v.run_cases(cases, v.HERE / 'runs' / 'development', 'development', v.dev_index, full=False, frozen_v8=False)
