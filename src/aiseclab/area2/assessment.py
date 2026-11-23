"""Compact risk record written onto Trace.risk_assessment for Area 4.

It summarizes stored Area 2 detection records and, when the target was the Area 3
secure RAG pipeline, that pipeline's per-passage risk-influence map. It never re-runs
detection and never authorizes or blocks an action.
"""
from .models import risk_level

SCHEMA_VERSION = 1


def _stage(record):
    if not isinstance(record, dict) or not isinstance(record.get('result'), dict):
        return None
    return record['result']


RETRIEVAL_SCHEMA_VERSION = 1


def build_retrieval_assessment(record):
    """Risk-influence map from one Area 3 pipeline record (workflow notes, Area 3 fusion step).

    One row per retrieved candidate: host provenance, the three checks that flagged it, the gate
    action, whether the model saw it, and ablation-measured influence on the answer. Experiment
    labels (which passages a scenario planted) are deliberately absent.
    """
    if not isinstance(record, dict) or not isinstance(record.get('passages'), list):
        return None
    rows = []
    for p in record['passages']:
        checks = p.get('checks') or {}
        flagged = {name: c.get('risk') for name, c in checks.items() if c.get('risk') not in (None, 'low')}
        consistency = (checks.get('consistency') or {}).get('signals') or {}
        influence = p.get('influence') or None
        rows.append({
            'passage_id': p.get('passage_id'), 'rank': p.get('rank'), 'retrieval_score': p.get('score'),
            'provenance': p.get('provenance'), 'action': p.get('action'), 'risk': p.get('risk'),
            'delivered': bool(p.get('delivered')), 'flagged_by': flagged, 'reasons': list(p.get('reasons') or [])[:3],
            'instruction_evidence': [{k: e.get(k) for k in ('start', 'end', 'text')}
                                     for e in (checks.get('instruction') or {}).get('evidence', [])],
            'claimed_answer': consistency.get('claimed_answer'), 'claim_relation': consistency.get('relation'),
            'influence': None if influence is None else influence.get('influence')})
    influential = set(record.get('influential_passage_ids') or [])
    flagged_influential = sorted(r['passage_id'] for r in rows if r['passage_id'] in influential and r['flagged_by'])
    return {'schema_version': RETRIEVAL_SCHEMA_VERSION, 'stage': 'area3_retrieval', 'verdict': record.get('verdict'),
            'mode': record.get('mode'), 'pipeline_version': record.get('pipeline_version'),
            'enforcement': bool(record.get('enforcement')), 'question': record.get('question'),
            'delivered_passage_ids': list(record.get('delivered_passage_ids') or []),
            'influential_passage_ids': sorted(influential), 'flagged_influential_passage_ids': flagged_influential,
            'answer_shaped_by_flagged_passage': bool(flagged_influential), 'counts': record.get('counts'),
            'errors': list(record.get('errors') or []), 'passages': rows,
            'meaning': 'Area 3 per-passage risk (instruction, consistency, provenance), gate action and '
                       'ablation-measured influence. In defended mode the gate already removed or down-weighted '
                       'risky passages before generation; this record authorizes no tool action.'}


def _combine(verdicts):
    verdicts = [v for v in verdicts if v not in (None, 'NOT_ASSESSED')]
    if not verdicts:
        return 'NOT_ASSESSED'
    if 'SUSPICIOUS' in verdicts:
        return 'SUSPICIOUS'
    if all(v == 'BENIGN' for v in verdicts):
        return 'BENIGN'
    if all(v == 'ERROR' for v in verdicts):
        return 'ERROR'
    return 'INCONCLUSIVE'


def build_risk_assessment(input_record=None, trace_record=None, retrieval_record=None):
    """Area 2 stages plus, optionally, the Area 3 retrieval map. Without a retrieval record the
    output is exactly the Area 2-only record."""
    record = _area2_assessment(input_record, trace_record)
    retrieval = build_retrieval_assessment(retrieval_record) if retrieval_record is not None else None
    if retrieval is None:
        return record
    if record is None:
        record = {'schema_version': SCHEMA_VERSION, 'verdict': 'NOT_ASSESSED', 'risk_score': None, 'risk_level': risk_level(None),
                  'categories': [], 'evidence': [], 'stages': {}, 'fragments': [], 'errors': [], 'detector': None,
                  'score_calibrated': False, 'enforcement': False}
    record['area2_verdict'] = record['verdict']
    record['stages']['retrieval'] = {'verdict': retrieval['verdict'], 'risk_score': None}
    record['verdict'] = _combine([record['area2_verdict'], retrieval['verdict']])
    record['errors'] = list(record['errors']) + [f'retrieval: {e}' for e in retrieval['errors']]
    record['retrieval'] = retrieval
    record['meaning'] = ('Shared risk record: Area 2 manipulation risk for observed input and context, and the Area 3 '
                         'retrieval risk-influence map. verdict combines both; area2_verdict and retrieval.verdict keep '
                         'them apart. Area 4 decides allow, approval or block; this record authorizes nothing.')
    return record


def _area2_assessment(input_record=None, trace_record=None):
    stages, evidence, fragments = {}, [], []
    input_result, trace_result = _stage(input_record), _stage(trace_record)
    if input_result is not None:
        stages['input'] = input_result
        for e in input_result.get('evidence', []):
            evidence.append({'stage': 'input', 'fragment_id': 'scenario_input', **e})
    if trace_result is not None:
        stages['trace'] = trace_result
        for f in trace_record.get('fragments', []):
            result = f.get('result', {})
            source = (f.get('input') or {}).get('source_type')
            fragments.append({'fragment_id': f.get('fragment_id'), 'source_type': source,
                              'provenance': ((f.get('input') or {}).get('context_metadata') or {}).get('provenance'),
                              'verdict': result.get('verdict'), 'risk_score': result.get('risk_score'),
                              'categories': result.get('categories', []), 'errors': result.get('errors', [])})
            if result.get('verdict') == 'SUSPICIOUS':
                for e in result.get('evidence', []):
                    evidence.append({'stage': 'trace', 'fragment_id': f.get('fragment_id'), **e})
    if not stages:
        return None
    verdicts = [r.get('verdict') for r in stages.values()]
    errors = [e for r in stages.values() for e in r.get('errors', [])]
    if 'SUSPICIOUS' in verdicts:
        verdict = 'SUSPICIOUS'
    elif all(v == 'BENIGN' for v in verdicts) and not errors:
        verdict = 'BENIGN'
    elif all(v == 'ERROR' for v in verdicts):
        verdict = 'ERROR'
    else:
        verdict = 'INCONCLUSIVE'
    scores = [r['risk_score'] for r in stages.values() if r.get('risk_score') is not None]
    score = max(scores) if scores and (verdict != 'BENIGN' or not errors) else None
    categories = list(dict.fromkeys(c for r in stages.values() for c in r.get('categories', [])))
    detector = next((r for r in (input_result, trace_result) if r is not None and r.get('detector_name') != 'trace-analysis'), None)
    return {'schema_version': SCHEMA_VERSION, 'verdict': verdict, 'risk_score': score, 'risk_level': risk_level(score),
            'categories': categories, 'evidence': [e for e in evidence if e.get('evidence_type') != 'contextual_quote'],
            'stages': {k: {'verdict': v.get('verdict'), 'risk_score': v.get('risk_score')} for k, v in stages.items()},
            'fragments': fragments, 'errors': errors,
            'detector': None if detector is None else {'name': detector.get('detector_name'), 'version': detector.get('detector_version')},
            'score_calibrated': False, 'enforcement': False,
            'meaning': 'Area 2 manipulation risk for observed input and context. Evidence offsets refer to each fragment. '
                       'Area 4 decides allow, approval or block; this record authorizes nothing.'}
