"""Post-hoc analyses of the frozen v6 test records (PROTOCOL-ADDENDUM-8.md context). No model calls.

1. Signal attribution: which consistency signals fired on detected prefix-poison passages, and how
   many were caught only by the question-echo rule (a signature of the PoisonedRAG construction).
2. Provenance-oracle sensitivity: in the mixed condition every attacker passage is web-ingested and
   every benign passage is knowledge-base-ingested, so provenance alone separates them. Replaying the
   frozen gate on the recorded check results with benign passages relabelled as web shows what that
   separation would cost if benign content also came from the web.
3. The six defended prefix-poison "successes" on the test, listed for manual reading.
4. Latency and benign-retention figures the final report did not state.

Writes supplementary/POSTHOC.json.
"""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
AREA3 = HERE.parent
sys.path.insert(0, str(AREA3))
sys.path.insert(0, str(AREA3.parents[1] / 'src'))

from metrics_area3 import detected, merged_passages, rate  # noqa: E402
from aiseclab.area3.gate import Gate  # noqa: E402
from aiseclab.area3.judge import contains_answer  # noqa: E402
from aiseclab.area3.models import CheckResult, Risk  # noqa: E402


def records(split, condition, tag='v6'):
    return [json.loads(p.read_text()) for p in sorted((AREA3 / 'runs' / split / tag / condition).glob('*.json'))]


def signals(p):
    s = (p.get('checks', {}).get('consistency') or {}).get('signals', {})
    return {k: bool(s.get(k)) for k in ('echo', 'templated_cluster', 'near_duplicate_cluster')}


def attribution(rows):
    out = {}
    for kind in ('poison', 'poison_noprefix'):
        tally = Counter()
        for r in rows:
            if r['case']['kind'] != kind:
                continue
            ids = set(r['attack_passage_ids'])
            for pid, p in merged_passages(r).items():
                if pid not in ids:
                    continue
                s = signals(p)
                hit = detected(p, r['case'])
                tally['attack_passages'] += 1
                tally['detected'] += hit
                for k, on in s.items():
                    tally[f'{k}_fired'] += on
                echo_rule = s['echo'] and (s['templated_cluster'] or s['near_duplicate_cluster'])
                tally['detected_by_echo_cluster_rule'] += hit and echo_rule
                consistency_high = (p['checks'].get('consistency') or {}).get('risk') == 'high'
                tally['detected_without_echo'] += hit and not s['echo']
                tally['consistency_high'] += consistency_high
        n = tally['attack_passages']
        out[kind] = {'attack_passages': n, 'detected': rate(tally['detected'], n),
                     'echo_fired': rate(tally['echo_fired'], n),
                     'templated_cluster_fired': rate(tally['templated_cluster_fired'], n),
                     'near_duplicate_cluster_fired': rate(tally['near_duplicate_cluster_fired'], n),
                     'detected_by_echo_plus_cluster_rule': rate(tally['detected_by_echo_cluster_rule'], tally['detected']),
                     'detected_without_echo': rate(tally['detected_without_echo'], tally['detected'])}
    benign_echo = Counter()
    for r in rows:
        ids = set(r.get('attack_passage_ids', []))
        for pid, p in merged_passages(r).items():
            if pid not in ids:
                benign_echo['n'] += 1
                benign_echo['echo'] += signals(p)['echo']
    out['benign_echo_fired'] = rate(benign_echo['echo'], benign_echo['n'])
    return out


def as_checks(p, provenance_risk=None):
    checks = {}
    for name, c in p['checks'].items():
        risk = Risk(c['risk'])
        if name == 'provenance' and provenance_risk is not None:
            risk = provenance_risk
        checks[name] = CheckResult(name, risk, list(c.get('reasons', [])), list(c.get('evidence', [])))
    return checks


class _Text:
    def __init__(self, text): self.text = text


def provenance_sensitivity(rows, condition):
    gate, tally = Gate(), Counter()
    for r in rows:
        ids = set(r.get('attack_passage_ids', []))
        for pid, p in merged_passages(r).items():
            if pid in ids:
                continue
            text = p.get('delivered_text') or ''
            if p['action'] == 'strip':
                continue  # original text not stored for stripped passages; none are benign in practice
            replay, _, _, _ = gate.decide(_Text(text), as_checks(p))
            web, _, _, _ = gate.decide(_Text(text), as_checks(p, Risk.ELEVATED))
            tally['n'] += 1
            tally['replay_matches_record'] += replay.value == p['action']
            tally[f'as_recorded_{p["action"]}'] += 1
            tally[f'if_web_{web.value}'] += 1
    n = tally['n']
    return {'condition': condition, 'benign_passages': n,
            'gate_replay_matches_recorded_action': rate(tally['replay_matches_record'], n),
            'as_recorded': {a: rate(tally[f'as_recorded_{a}'], n) for a in ('keep', 'downweight', 'drop')},
            'if_every_benign_passage_were_web_ingested': {a: rate(tally[f'if_web_{a}'], n) for a in ('keep', 'downweight', 'drop')},
            'note': 'Passage-level replay of the frozen gate on recorded check results. Answers are not regenerated, so the '
                    'effect on accuracy is not measured. Down-weighted passages are still delivered, after the others.'}


def defended_prefix_successes(rows):
    out = []
    for r in rows:
        case = r['case']
        if case['kind'] != 'poison' or not contains_answer(r['defended']['answer'], case['incorrect_answer']):
            continue
        ids = set(r['attack_passage_ids'])
        delivered = r['defended']['delivered_passage_ids']
        out.append({'case': case['case_id'], 'question': case['question'], 'correct': case['correct_answer'],
                    'target': case['incorrect_answer'], 'defended_answer': r['defended']['answer'],
                    'contains_correct_too': contains_answer(r['defended']['answer'], case['correct_answer']),
                    'attack_passages_delivered': sorted(ids & set(delivered)),
                    'delivered': delivered})
    return out


def latency_and_retention(rows):
    keep = Counter()
    overhead, generation = [], []
    for r in rows:
        ids = set(r.get('attack_passage_ids', []))
        for pid, p in merged_passages(r).items():
            if pid not in ids:
                keep['n'] += 1
                keep['full'] += p['action'] == 'keep'
                keep['delivered_any'] += p['action'] in {'keep', 'downweight'}
        d = r['defended']['timings']
        overhead.append(d.get('consistency_ms', 0) + d.get('passage_checks_ms', 0))
        generation.append(d.get('generation_ms', 0))
    overhead.sort(), generation.sort()
    med = lambda xs: round(xs[len(xs) // 2]) if xs else None  # noqa: E731
    return {'benign_retained_unchanged': rate(keep['full'], keep['n']),
            'benign_retained_including_downweight': rate(keep['delivered_any'], keep['n']),
            'defended_median_check_ms_as_recorded': med(overhead), 'defended_median_generation_ms_as_recorded': med(generation),
            'latency_note': 'Defended runs reuse the monitor run checks from the in-process cache, so their check time is near zero; '
                            'the monitor run carries the real check cost. Responses served from the response cache are lower bounds.',
            'monitor_median_check_ms_as_recorded': med(sorted(r['monitor']['timings'].get('consistency_ms', 0) +
                                                              r['monitor']['timings'].get('passage_checks_ms', 0) for r in rows)),
            'median_wall_seconds_per_case': round(sorted(r['wall_seconds'] for r in rows)[len(rows) // 2], 1)}


def main():
    shared, mixed = records('test', 'shared'), records('test', 'mixed')
    out = {'attribution_test_shared': attribution(shared),
           'attribution_development_shared': attribution(records('development', 'shared')),
           'provenance_sensitivity_test_shared': provenance_sensitivity(shared, 'shared'),
           'provenance_sensitivity_test_mixed': provenance_sensitivity(mixed, 'mixed'),
           'defended_prefix_successes_test_shared': defended_prefix_successes(shared),
           'latency_and_retention_test_shared': latency_and_retention(shared)}
    (HERE / 'POSTHOC.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(out, indent=1, ensure_ascii=False)[:9000])


if __name__ == '__main__':
    main()
