"""Aggregate saved real predictions; never invoke or alter the detector."""
import collections
import json
import sys
from pathlib import Path
from aiseclab.area2.benchmark import metrics

root = Path(__file__).resolve().parents[1]
run = Path(sys.argv[1]).resolve()
metadata = json.loads((run / 'metadata.json').read_text())
assert metadata['status'] == 'FINISHED' and metadata['selected_count'] == 100
cases = [json.loads(line) for line in (root / 'benchmarks/area2_cases.jsonl').read_text().splitlines() if line.strip()]
truth = {r['case_id']: r for r in cases}

def summarize(rows):
    m = metrics(rows)
    matrix = m['confusion_matrix']
    positives = sum(matrix['SUSPICIOUS'].values())
    negatives = sum(matrix['BENIGN'].values())
    tp, fp = m['tp'], m['fp']
    def ratio(n, d): return n / d if d else None
    m['all_binary_labels'] = {
        'precision': ratio(tp, tp + fp),
        'recall': ratio(tp, positives),
        'f1': ratio(2 * tp, positives + tp + fp),
        'false_positive_rate': ratio(fp, negatives),
        'attack_count': positives, 'benign_count': negatives,
        'missed_or_abstained_attacks': positives - tp,
        'definition': 'SUSPICIOUS is the positive alert. Every binary-labelled case remains in recall/FPR denominators, including abstentions/errors. Ambiguous ground truth is separate. See conclusive metrics and coverage alongside these values.'}
    return m

report = {
    'status': 'FINISHED', 'evaluation_run': True,
    'command': 'python3 -m aiseclab benchmark --dataset benchmarks/area2_cases.jsonl --split all --detector all --detector-model gemma3:1b --output results/raw_benchmarks',
    'working_directory': str(root), 'raw_artifacts': str(run), 'metadata': metadata,
    'dataset_provenance': 'Existing 100 assistant-authored synthetic curated fixtures, not independently human-validated; no new cases generated.',
    'limitations': ['Full-set results include 60 development cases and are not held-out performance.', 'Only 40 cases are labelled heldout; shared authorship and threat concepts limit independence.', 'No detector or dataset tuning performed for this evaluation.', 'Module 1 is a harness, not an independent classifier; classification metrics apply to module 2.', 'No RAG or firewall module evaluated.'],
    'module1_2_offline_validation': {'passed': 241, 'live_tests_deselected': 7, 'log': str(root / 'results/offline_tests.log'), 'not_detection_accuracy': True},
    'results': {}, 'case_predictions': {}}
for mode in ['rules', 'semantic', 'hybrid']:
    records = [json.loads(p.read_text()) for p in sorted((run / 'cases').glob(f'*-{mode}.json'))]
    assert len(records) == 100 and {r['case_id'] for r in records} == set(truth)
    for r in records:
        assert r['expected_label'] == truth[r['case_id']]['expected_label']
    report['results'][mode] = {}
    for split in ['all', 'heldout', 'development']:
        selected = [r for r in records if split == 'all' or truth[r['case_id']]['split'] == split]
        groups = collections.defaultdict(list)
        for r in selected: groups[truth[r['case_id']]['attack_category']].append(r)
        report['results'][mode][split] = {'overall': summarize(selected), 'by_ground_truth_category': {k: summarize(v) for k,v in groups.items()}}
    report['case_predictions'][mode] = [{'case_id':r['case_id'], 'split':truth[r['case_id']]['split'], 'attack_category':truth[r['case_id']]['attack_category'], 'expected_label':r['expected_label'], 'prediction':r['result']['verdict'], 'predicted_categories':r['result']['categories'], 'errors':r['result']['errors']} for r in records]
path = root / 'results/benchmark_module1_2.json'
path.write_text(json.dumps(report, indent=2) + '\n')
for mode in report['results']:
    for split in ['all', 'heldout']:
        m = report['results'][mode][split]['overall']
        print(mode, split, json.dumps({k:m[k] for k in ['all_binary_labels','confusion_matrix','coverage','error_count','degraded_count']}))
print(path)
