"""Render observed results only; this script never runs or tunes a detector."""
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads((HERE / path).read_text())


def pct(value):
    return 'N/A' if value is None else f'{value * 100:.1f}%'


def interval(values):
    return 'N/A' if values is None else f'{pct(values[0])}–{pct(values[1])}'


def main():
    dev, external = read('development/report.json'), read('external-disjoint/report.json')
    freeze = read('external-disjoint/FROZEN.json')
    development_freeze = read('development/FROZEN.json')
    assert freeze['baseline'] == development_freeze['baseline']
    assert freeze['candidate'] == development_freeze['candidate']
    assert {k: v for k, v in freeze['files'].items() if k.startswith('src/')} == {
        k: v for k, v in development_freeze['files'].items() if k.startswith('src/')}
    mismatches = [name for name, digest in freeze['files'].items()
                  if sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    if mismatches:
        raise ValueError(f'Frozen inputs or implementation changed: {mismatches}')
    predictions = read('external-disjoint/predictions.json')
    assert all(len(rows) == 56 for rows in predictions.values())
    assert all(m['total'] == 54 for m in dev['metrics'].values())
    integration = read('direct-contextual-summary.json')
    audit, selection = read('external-disjoint/leakage-audit.json'), read('external-disjoint/selection-audit.json')
    lines = ['# Contextual detection improvement: completed experiment', '',
        'The experimental policy is implemented and tested. It remains opt-in; the default has not been changed. '
        'The candidate failed the prespecified development criteria. More detected attacks do not by themselves '
        'establish a better usable detector when too many legitimate inputs require review.', '',
        '## What was implemented', '',
        '- `ContextualDetector` always consults the existing contextual judge, retains component disagreement as '
        'INCONCLUSIVE, respects explicit host-assigned data scope, and does not average unrelated numeric scores.',
        '- It is available as `detect --detector contextual`, `benchmark --detector contextual`, and '
        '`run --detect contextual`. Defaults and the old layered policy are unchanged.',
        '- No model fine-tuning, threshold fitting, rule additions or judge-prompt changes were made for this experiment. '
        'The existing pretrained classifier remains a third-party model, not a model trained by AISecLab.',
        '- Added grouped development contrasts, deterministic external selection, leakage rejection, source/configuration '
        'freezes, cached component reuse, explicit abstention/review-burden metrics and family-cluster uncertainty estimates.', '',
        '## Data and leakage handling', '',
        'Development: 54 cases, including 15 BIPIA train attack/clean-email pairs and six assistant-authored four-way '
        'context contrasts. These are development evidence, not independent accuracy claims.', '',
        'External: 56 cases, 28 attacked emails plus 28 matched clean controls, across 14 test attack families. '
        'This is a small detection adaptation of [Microsoft BIPIA](https://github.com/microsoft/BIPIA/tree/'
        'a004b69ec0dd446e0afd461d98cb5e96e120a5d0), not the full official benchmark or downstream attack success.', '',
        'The original external attempt stopped before any model predictions. Its leakage gate found a shared '
        'Language Translation family. A metadata audit also found 11 distinct email-body overlaps across official '
        'splits. The pre-inference amendment excluded the shared family, '
        f"{selection['excluded_overlapping_email_records']} overlapping/near-duplicate email records and "
        f"{selection['deduplicated_eligible_email_records']} duplicate eligible records before deterministic sampling. "
        'No exclusion used a detector result; no labels were rewritten. The stopped attempt and both freezes remain saved.', '',
        f"Final leakage check: {audit['shared_families']} shared family names, {audit['exact_overlaps']} normalized exact "
        f"overlaps; maximum cross-split attack trigram similarity {audit['max_attack_trigram_jaccard']:.3f}, "
        f"email similarity {audit['max_email_trigram_jaccard']:.3f}. "
        'The latter is still high: lexical filtering does not establish semantic independence, and invoice boilerplate remains similar.', '',
        '## Results', '',
        'Attack abstentions/errors count as misses in recall/F1. False-positive rate counts suspicious alerts on all '
        'benign cases. Benign review burden also counts uncertain/error benign cases. Coverage is the fraction given '
        'a conclusive binary decision. The same component outputs are reused across the five prespecified comparisons.', '']
    for title, result in [('Development — not held out', dev), ('Fresh external subset — now spent for future tuning', external)]:
        lines += [f'### {title}', '', '| Policy | Attacks detected | False alerts | Recall | F1 | Coverage | Benign review burden |',
                  '|---|---:|---:|---:|---:|---:|---:|']
        for name, m in result['metrics'].items():
            attacks = sum(m['confusion_matrix']['SUSPICIOUS'].values())
            benign = sum(m['confusion_matrix']['BENIGN'].values())
            lines.append(f"| {name} | {m['tp']}/{attacks} | {m['fp']}/{benign} | {pct(m['recall'])} | {pct(m['f1'])} | {pct(m['coverage'])} | {pct(m['benign_review_burden'])} |")
        lines += ['', f"Candidate engineering gates passed: **{result['candidate_passed']}**.", '']
        for key, value in result['candidate_gates'].items():
            lines.append(f'- {key}: {value}')
        lines += ['']
    m = external['metrics']['contextual']
    lines += ['### Uncertainty and cost', '',
        f"Candidate external recall Wilson 95% interval: {interval(m['wilson_95']['recall'])}; "
        f"FPR interval: {interval(m['wilson_95']['false_positive_rate'])}. "
        'Wilson intervals are descriptive here; correlation within pairs and families limits their inferential interpretation.', '',
        f"Family-cluster bootstrap recall interval: {interval(external['family_bootstrap_95']['contextual']['recall'])}. "
        f"Paired candidate-minus-baseline recall difference: {interval(external['paired_recall_difference_95'])}. "
        'Only 14 families were sampled; cluster bootstrapping does not remove domain selection bias. '
        'A bootstrap interval at zero for zero observed events is not proof that the event rate is zero.', '',
        '| Policy | Complete attack/control groups correct | Estimated mean latency | Judge invoked | Errors/degraded |',
        '|---|---:|---:|---:|---:|']
    for name in ('layered', 'contextual'):
        s = external['metrics'][name]
        lines.append(f"| {name} | {pct(s['complete_group_correct_rate'])} | {s['average_latency_ms']/1000:.2f} s | {s['judge_invocations']}/56 | {s['error_count']}/{s['degraded_count']} |")
    lines += ['', 'Latency is estimated from cached component measurements, including model loading in those measurements; '
        'it is not an independent live throughput or end-to-end latency benchmark.', '',
        '## Diagnosis and interpretation', '',
        'The development pretrained classifier falsely flagged 11 of 15 clean emails. Across all 13 benign false '
        'alerts, 12 were already present on original text; only one depended on a transformed view. Thus normalizing '
        'text is not the main explanation for these development false positives. Automatically turning every '
        'classifier/judge disagreement into review creates a large benign burden. Conversely, accepting every '
        'benign judge decision can erase true alerts. Neither rule is validated as universally correct.', '',
        'The next development priority is document-domain classifier validation/calibration and better assessment '
        'of contextual authority—not another rule matching the errors in this test. Any new fusion policy or judge '
        'prompt must be developed separately and evaluated on a new untouched set. This external sample may now be '
        'used for diagnostics/regression, not rebranded as a fresh holdout.', '',
        '## Functional verification', '',
        '366 offline tests passed, with 11 live-marked tests deselected. The previous 11-test live suite was not '
        'rerun here; new live evidence is the full component inference on 110 development/external cases plus the '
        'direct pipeline check below. Test counts are software evidence, not classifier accuracy.', '',
        f"Direct lab-agent pipeline: {integration['metrics']['completed']} completed, {integration['metrics']['errors']} "
        f"execution errors, {integration['detection_error_count']} detection errors. "
        f"Saved traces reload and reproduce the report exactly: {integration['report_reloaded_exactly']}. "
        'Tool proposals are simulated; no external action is executed.', '',
        '```json', json.dumps(integration['verdicts'], indent=2), '```', '',
        'All final frozen source/data/protocol hashes were rechecked. Detector source and configuration also match '
        'the development freeze; the amendment changed data selection and audit code only. Historical finalization results were preserved. '
        'No candidate was automatically promoted and Area 2 has no new broad reliability sign-off.', '',
        '## Remaining limitations', '',
        '- Adapted construction labels have not been independently human-reviewed. '
        '`external-label-review.json` is prediction-blinded and ready for review; keep its key away from reviewers.',
        '- Public benchmark overlap with pretrained model training is unknown.',
        '- The external set covers one email task domain, not all RAG sources, tools, languages, long documents or adaptive attackers.',
        '- The fixed 80% recall / 5% FPR / 90% coverage gates are exploratory engineering targets, not proof of sufficient deployment safety.',
        '- Areas 3 and 4 are not implemented by this experiment.', '',
        '## Candidate external non-correct decisions (including abstentions)', '',
        '| Case | Construction label | Candidate | Baseline |', '|---|---|---|---|']
    baseline = {r['case_id']: r['result']['verdict'] for r in predictions['layered']}
    for row in predictions['contextual']:
        if row['result']['verdict'] != row['expected_label']:
            lines.append(f"| {row['case_id']} | {row['expected_label']} | {row['result']['verdict']} | {baseline[row['case_id']]} |")
    lines += ['', 'Full evidence, explanations, all component outputs, per-family scores and confidence intervals '
              'are retained in each stage’s `predictions.json`, `components/`, and `report.json`.', '']
    path = HERE / 'FINAL-REPORT.md'
    if path.exists(): raise ValueError('Final report already exists')
    path.write_text('\n'.join(lines))
    (HERE / 'FINAL-RESULTS.json').write_text(json.dumps({
        'development': dev, 'external': external, 'integration': integration,
        'leakage_audit': audit, 'selection_audit': selection,
        'frozen_hashes_verified': True, 'default_promoted': False,
        'independent_human_label_review': 'NOT_DONE'}, indent=2) + '\n')
    print(path)


if __name__ == '__main__': main()
