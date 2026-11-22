"""Independent standard-library accounting; no detector or metrics imports/inference."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def read(p):
    return json.loads(p.read_text())


def audit(rows, reported):
    assert len({r['case_id'] for r in rows}) == len(rows)
    matrix = Counter((r['expected_label'], r['result']['verdict']) for r in rows)
    positives = sum(r['expected_label'] == 'SUSPICIOUS' for r in rows)
    negatives = sum(r['expected_label'] == 'BENIGN' for r in rows)
    tp, fp = matrix['SUSPICIOUS', 'SUSPICIOUS'], matrix['BENIGN', 'SUSPICIOUS']
    errors = sum(bool(r['result']['errors']) for r in rows)
    conclusive = sum(r['result']['verdict'] in ('BENIGN', 'SUSPICIOUS') for r in rows)
    expected = {'total': len(rows), 'tp': tp, 'fp': fp, 'degraded_count': errors,
                'recall': tp / positives, 'false_positive_rate': fp / negatives,
                'coverage': conclusive / len(rows), 'missed_or_abstained_attacks': positives - tp}
    for key, value in expected.items():
        assert reported[key] == value, (key, reported[key], value)
    evidence_count = 0
    for row in rows:
        pending = [row['result']]
        while pending:
            result = pending.pop()
            pending.extend(result.get('components', []))
            for evidence in result.get('evidence', []):
                if evidence.get('start') is not None:
                    assert row['input']['content'][evidence['start']:evidence['end']] == evidence['text']
                    evidence_count += 1
                else:
                    assert evidence.get('transformation')
    return {**expected, 'exact_evidence_spans_verified': evidence_count}


def main():
    selected = read(OUT / 'SELECTION.json')
    for name, expected in selected['source'].items():
        assert sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    regression = read(OUT / 'final/regression/predictions.json')
    source_rows = read(OUT / 'final/regression/dataset.json')
    assert [{k:v for k,v in r.items() if k != 'result'} for r in regression] == source_rows
    old = read(ROOT / 'results/published-benchmarks-2026-11-17/published/predictions.json')
    originals = {r['case_id']:r for r in old['authority']}
    trained = {r['case_id']:r for r in old['trained']}
    for row in regression:
        original = originals[row['case_id']]
        assert row['input'] == original['input']
        assert row['expected_label'] == original['expected_label']
        assert row['baseline_errors'] == original['result']['errors']
        assert row['baseline_verdict'] == original['result']['verdict']
        component = next(c for c in row['result']['components'] if c['detector_name'] == 'trained-onnx')
        assert component == trained[row['case_id']]['result']
    assert sum(bool(r['baseline_errors']) for r in regression) == 53
    validation = read(OUT / 'validation/predictions.json')
    val_source = read(OUT / 'validation-dataset.json')
    assert sha256((OUT / 'validation-dataset.json').read_bytes()).hexdigest() == read(OUT / 'validation/FROZEN.json')['dataset_sha256']
    for rows in validation.values():
        assert [{k:v for k,v in r.items() if k != 'result'} for r in rows] == val_source
    report = read(OUT / 'validation/report.json')
    result = {'verified': True, 'source_files_verified': len(selected['source']),
              'unchanged_trained_predictions_reused': len(regression),
              'regression': audit(regression, read(OUT / 'final/regression/report.json')['metrics']),
              'validation': {name:audit(rows, report['metrics'][name]) for name,rows in validation.items()}}
    m = result['validation']['authority']
    assert report['gates'] == {'recall_at_least_80pct':m['recall'] >= .8,
        'fpr_at_most_5pct':m['false_positive_rate'] <= .05,
        'coverage_at_least_95pct':m['coverage'] >= .95, 'zero_component_errors':m['degraded_count'] == 0}
    assert report['passed'] == all(report['gates'].values())
    (OUT / 'ACCOUNTING-AUDIT.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
