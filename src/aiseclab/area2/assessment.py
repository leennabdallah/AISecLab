"""Compact risk record written onto Trace.risk_assessment for Areas 3 and 4.

It summarizes stored detection records; it never re-runs detection and never
authorizes or blocks an action.
"""
from .models import risk_level

SCHEMA_VERSION = 1


def _stage(record):
    if not isinstance(record, dict) or not isinstance(record.get('result'), dict):
        return None
    return record['result']


def build_risk_assessment(input_record=None, trace_record=None):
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
