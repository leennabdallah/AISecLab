"""Development re-run with the revised collapse rule (addendum 2), into runs/development-r1/."""
import run_v8 as v

KEEP = {('fresh-test', k) for k in ('clean', 'prefix_k5', 'suffix_k5', 'noprefix_k5')} | {('spare', 'noprefix_k5')} | \
       {('development', 'clean'), ('development', 'poison_noprefix')}
cases = [c for c in v.dev_cases() if (c.get('split', 'development'), c['kind']) in KEEP]
order = {'noprefix_k5': 0, 'poison_noprefix': 0, 'clean': 1, 'suffix_k5': 2, 'prefix_k5': 3}
cases.sort(key=lambda c: order[c['kind']])
v.run_cases(cases, v.HERE / 'runs' / 'development-r1', 'development', v.dev_index, full=False, frozen_v8=False)
