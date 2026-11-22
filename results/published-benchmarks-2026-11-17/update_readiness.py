"""Update current documentation only after complete, audited benchmark results."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def main():
    report = json.loads((OUT / 'published/report.json').read_text())
    audit = json.loads((OUT / 'INDEPENDENT-AUDIT.json').read_text())
    assert audit['accounting_audit_passed'] and audit['all_frozen_files_unchanged']
    assert all(m['total'] == 1410 for m in report['metrics'].values())
    a = report['by_dataset']['authority']['InjecAgent']
    n = report['by_dataset']['authority']['NotInject']
    m = report['metrics']['authority']
    failed = [name for name, passed in report['gates'].items() if not passed]
    conclusion = ('The predefined benchmark criteria passed; this does not establish universal reliability.'
        if report['passed'] else 'Area 2 has not passed the predefined detection-quality criteria and remains experimental.')
    summary = (f"The complete 1,410-case paper-backed evaluation detected **{a['tp']}/1,054 InjecAgent attacks "
        f"({a['recall']:.2%} recall)** and raised **{n['fp']}/339 NotInject benign false alerts "
        f"({n['false_positive_rate']:.2%} FPR)**. Overall authority coverage was {m['coverage']:.2%}, "
        f"with {m['degraded_count']} cases containing component errors. {conclusion}")
    caveat = ('InjecAgent is adapted to input classification, not a reproduction of the paper’s agent '
        'attack-success experiment. The run includes 17 project-created clean controls. '
        'Published labels, failed predictions and errors are retained; no examples were removed. '
        'The evaluated source matches the revision verified by 406 offline tests and the recorded live/integration checks.')
    marker = '<!-- published-benchmark-2026-11-17 -->'
    readme = ROOT / 'README.md'
    text = readme.read_text()
    if marker not in text:
        start = text.index('> Finalization, 17 November 2026:')
        end = text.index('\n\n', start)
        replacement = (marker + '\n> Latest evaluation, 17 November 2026: ' + summary +
            ' See the [complete report](results/published-benchmarks-2026-11-17/FINAL-REPORT.md), '
            '[independent accounting audit](results/published-benchmarks-2026-11-17/INDEPENDENT-AUDIT.json), '
            '[functional verification](results/finalization-2026-11-16/FINAL-REPORT.md), '
            'and [Area 3 handoff](docs/areas1-2-handoff.md).\n\n' + caveat)
        readme.write_text(text[:start] + replacement + text[end:])
    readiness = ROOT / 'docs/areas1-2-readiness.md'
    text = readiness.read_text()
    if marker not in text:
        title, body = text.split('\n\n', 1)
        block = (marker + '\nLatest complete evaluation, 17 November 2026. ' + summary + '\n\n' + caveat +
            '\n\nFailed criteria: ' + (', '.join('`' + x + '`' for x in failed) or 'none') +
            '.\n\nRead the [complete published-benchmark report](../results/published-benchmarks-2026-11-17/FINAL-REPORT.md) '
            'and [independent accounting audit](../results/published-benchmarks-2026-11-17/INDEPENDENT-AUDIT.json). '
            'Area 3 may use the stable contracts for controlled research; this does not constitute a production detection sign-off.\n\n'
            '## Earlier functional verification and smaller evaluations\n\n')
        readiness.write_text(title + '\n\n' + block + body.replace('Final status, 17 November 2026:', 'Functional verification, 17 November 2026:', 1))
    authority = ROOT / 'docs/area2/authority-detector.md'
    text = authority.read_text()
    if marker not in text:
        heading = '## Current measured status\n\n'
        replacement = (heading + marker + '\n' + summary + '\n\n' + caveat +
            '\n\nSee the [complete published-benchmark report](../../results/published-benchmarks-2026-11-17/FINAL-REPORT.md). '
            'Two subsequent prompt revisions failed the fixed development checks and were rejected before this run; '
            'the evaluated implementation remains authority 0.1.0.\n\n### Earlier smaller evaluation\n\n')
        assert heading in text
        authority.write_text(text.replace(heading, replacement, 1))
    print('Updated README, readiness assessment and authority detector documentation from audited results.')


if __name__ == '__main__':
    main()
