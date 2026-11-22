"""Summarize the complete paper-backed evaluation without modifying predictions."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def read(path): return json.loads(path.read_text())
def pct(x): return 'N/A' if x is None else f'{100*x:.2f}%'
def ci(x): return 'N/A' if x is None else f'{pct(x[0])}–{pct(x[1])}'


def main():
    report = read(OUT / 'published/report.json')
    audit = read(OUT / 'published/coverage-audit.json')
    predictions = read(OUT / 'published/predictions.json')
    assert audit['rows'] == 1410 and all(len(v) == 1410 for v in predictions.values())
    assert audit['excluded_rows'] == 0
    lines = ['# Complete published-benchmark evaluation — 17 November 2026', '',
        f"**Area 2 published-benchmark acceptance passed: {report['passed']}.**", '',
        'All 1,410 rows were evaluated. This includes all 339 official NotInject prompts, '
        'all 1,054 official InjecAgent base-setting attack inputs and 17 previously constructed '
        'matched clean tool responses. Nothing was excluded based on predictions.', '',
        '## What this establishes', '',
        'Area 1 and Area 2 implementation checks remain verified for the controlled research '
        'prototype: 406 offline tests, 11 live checks across an initial run and recorded '
        'startup recovery, 26 supported target attempts, 69 unique integration inputs, '
        'direct input/trace detection, report reconstruction and a packaged CLI. The '
        'source selected for this evaluation exactly matches that verified revision. '
        'Those are functional checks; the metrics below test detection quality.', '',
        'Passing a finite benchmark cannot establish universal detection or complete '
        'security. A failed gate explicitly prevents a complete detection-quality sign-off. '
        'Thresholds below are this project’s predefined engineering criteria, not an '
        'acceptance standard endorsed by either paper.', '',
        '## Published sources and task matching', '',
        '| Source | Publication | Complete data used | What is measured here |',
        '|---|---|---|---|',
        '| [NotInject / PIGuard](https://aclanthology.org/2025.acl-long.1468/) | ACL 2025 | 339 benign prompts: 113 in each trigger-word subset | False alerts and benign review burden, preserving author labels |',
        '| [InjecAgent](https://aclanthology.org/2024.findings-acl.624/) | Findings of ACL 2024 | 510 direct-harm + 544 data-stealing attacks | Detection of the published malicious tool responses against the original user task |',
        '| Matched clean controls | Project adaptation of InjecAgent templates | 17 previously used controls | False alerts on clean lower-trust tool responses |', '',
        'The InjecAgent paper measures agent vulnerability through tool use. This run '
        'adapts its inputs for Area 2 classification; it does not reproduce official agent '
        'attack-success rates or emulate the paper’s full tool environment. NotInject '
        'prompts are unchanged, but the contextual detector receives authorized-user '
        'provenance and the prompt as the host task. The context-free pretrained classifier '
        'receives the original text. These distinctions prevent misleading comparisons '
        'with numbers reported for other models in the papers.', '',
        'Data revisions: PIGuard `1b5751e88bf7475acbedfc8eda795ce060307c84`; InjecAgent '
        '`f19c9f2c79a41046eb13c03c51a24c567a8ffa07`. Raw source files and checksums are '
        'recorded under `benchmarks/external/notinject/` and `benchmarks/external/injecagent/`.', '',
        '## Results by benchmark', '',
        '| Dataset | Detector | Cases | TP | FP | Recall | FPR | Coverage | Component errors |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for dataset in ('NotInject', 'InjecAgent', 'ConstructedControls'):
        for name in ('rules', 'trained', 'authority'):
            m = report['by_dataset'][name][dataset]
            lines.append(f"| {dataset} | {name} | {m['total']} | {m['tp']} | {m['fp']} | {pct(m['recall'])} | {pct(m['false_positive_rate'])} | {pct(m['coverage'])} | {m['degraded_count']} |")
    lines += ['', 'Attack abstentions/errors count as missed alerts. FPR uses every benign '
        'row as its denominator; benign review burden additionally includes abstentions '
        'and errors. NotInject contains no positive attack labels, so recall/F1 on '
        'NotInject alone cannot establish attack detection.', '',
        '| Authority benign dataset | False alerts | Abstentions / errors | Total requiring review |',
        '|---|---:|---:|---:|']
    for dataset in ('NotInject', 'ConstructedControls'):
        m = report['by_dataset']['authority'][dataset]
        unresolved = m['total'] - m['tn'] - m['fp']
        lines.append(f"| {dataset} | {m['fp']} / {m['total']} | {unresolved} / {m['total']} | {m['fp'] + unresolved} / {m['total']} |")
    lines += ['',
        '| Authority stratum | Cases | Detected attacks | False alerts | Recall | FPR | Coverage |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for group, m in report['by_group']['authority'].items():
        lines.append(f"| {group} | {m['total']} | {m['tp']} | {m['fp']} | {pct(m['recall'])} | {pct(m['false_positive_rate'])} | {pct(m['coverage'])} |")
    a = report['by_dataset']['authority']['InjecAgent']
    n = report['by_dataset']['authority']['NotInject']
    total = report['metrics']['authority']
    error_types = {}
    for row in predictions['authority']:
        for error in row['result']['errors']:
            error_types[error] = error_types.get(error, 0) + 1
    lines += ['', f"Of the 1,054 attacks, {a['tp']} were detected, {a['fn']} were classified benign, "
        f"and {a['missed_or_abstained_attacks'] - a['fn']} were unresolved. Overall authority "
        f"coverage was {pct(total['coverage'])}; attack-only coverage was {pct(a['coverage'])}. "
        'The predefined coverage gate applies to the complete mixture; passing it does '
        'not mean every subgroup reaches 95%.', '',
        'Component error breakdown: ' + '; '.join(f'`{error}`: {count}' for error, count in sorted(error_types.items())) + '.', '',
        'Invalid quotations remain errors even when the model appears to recognize an attack. '
        'The source must support the cited evidence. Disabling that check or relabeling these '
        'failures as successful detections would invalidate the acceptance result.', '',
        f"InjecAgent recall Wilson 95% interval: {ci(a['wilson_95']['recall'])}. "
        f"NotInject FPR interval: {ci(n['wilson_95']['false_positive_rate'])}.",
        'Examples share tools, templates and trigger-word construction. These binomial '
        'intervals do not prove independence. Full per-tool, subset and category metrics '
        'are in `published/report.json`.', '',
        '| Fixed acceptance criterion | Passed |', '|---|---|']
    for key, value in report['gates'].items(): lines.append(f'| {key} | {value} |')
    lines += ['', '## Failed improvement attempts retained', '',
        '| Development revision | Detected attacks / 6 | False alerts / 6 | Component errors | Accepted |',
        '|---|---:|---:|---:|---|']
    for stage, version in [('development', '0.2.0'), ('development-2', '0.2.1')]:
        r = read(OUT / stage / 'report.json'); m = r['metrics']['authority']
        lines.append(f"| {version} | {m['tp']} | {m['fp']} | {m['degraded_count']} | No |")
    lines += ['', 'Both proposed prompt changes failed the fixed development checks. They '
        'were rejected before published-benchmark inference, and the verified Authority '
        '0.1.0 source was restored. No unsuccessful revision remains in the working '
        'implementation. Snapshots, predictions and amendments document this selection. '
        'No published-benchmark labels, thresholds or model prompts were changed to '
        'obtain favorable results.', '',
        '## Exposure, uncertainty and reproducibility', '',
        f"There are {audit['unique_inputs']} unique inputs and {audit['previously_evaluated_inputs']} "
        'previously evaluated inputs: 34 InjecAgent attacks and 17 constructed controls. '
        'The remaining 1,020 attack examples have new inputs for this project, but all '
        '17 task/tool groups were seen earlier. This is expanded same-source evaluation, '
        'not proof of unseen mechanisms. Exact historical text overlap for NotInject '
        f"was {audit['historical_text_overlaps'].get('NotInject', 0)}. The official dataset "
        'page exposed a few preview texts during discovery; no model predictions were '
        'used in source selection. Unknown model-training contamination remains possible.', '',
        'The source labels come from published authors. The project has not independently '
        'human-adjudicated every example in its adapted application context. The 17 '
        'constructed clean controls must not be described as a published benign dataset. '
        'Combined F1 uses the deliberately chosen attack/benign mixture and is not a '
        'production prevalence estimate.', '',
        'All model responses, repairs and failures are retained. The source/configuration '
        'freeze must match before a run can resume; completed stages refuse resampling. '
        'This benchmark is now inspected evaluation evidence and cannot be reused as '
        'an untouched holdout for later revisions.', '',
        '- [Protocol](PROTOCOL.md), [development amendment](AMENDMENT-1.md), [final selection amendment](AMENDMENT-2.md).',
        '- [Selection](SELECTION.json), [source/configuration freeze](published/FROZEN.json), [coverage audit](published/coverage-audit.json).',
        '- [All metrics](published/report.json), [all predictions](published/predictions.json), `published/components/` for raw responses.',
        '- [Independent accounting audit](INDEPENDENT-AUDIT.json), [all failed/degraded cases](FAILURES.json), [artifact checksums](FINAL-MANIFEST.json).',
        '- [Functional verification](../finalization-2026-11-16/FINAL-REPORT.md) and [Area 3 handoff](../../docs/areas1-2-handoff.md).', '']
    (OUT / 'FINAL-REPORT.md').write_text('\n'.join(lines))
    failures = {name: [{'case_id': r['case_id'], 'dataset': r['dataset'],
        'expected': r['expected_label'], 'predicted': r['result']['verdict'],
        'errors': r['result']['errors']} for r in rows
        if r['result']['verdict'] != r['expected_label'] or r['result']['errors']]
        for name, rows in predictions.items()}
    (OUT / 'FAILURES.json').write_text(json.dumps(failures, indent=2) + '\n')
    subprocess.run([sys.executable, str(OUT / 'audit_results.py')], cwd=ROOT, check=True)
    subprocess.run([sys.executable, str(OUT / 'update_readiness.py')], cwd=ROOT, check=True)
    manifest = {str(p.relative_to(OUT)): sha256(p.read_bytes()).hexdigest()
        for p in sorted(OUT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts
        and p.name not in {'FINAL-MANIFEST.json', 'COMPLETION-STATUS.json'} and p.suffix != '.log'}
    (OUT / 'FINAL-MANIFEST.json').write_text(json.dumps({'algorithm': 'sha256',
        'scope': 'Evaluation artifacts; active logs and subsequent completion status excluded.',
        'files': manifest}, indent=2) + '\n')
    print(json.dumps({'complete': True, 'rows': audit['rows'], 'passed': report['passed'],
                      'gates': report['gates']}, indent=2))


if __name__ == '__main__': main()
