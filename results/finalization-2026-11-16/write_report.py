"""Render final measured results; requires completed, verified artifacts."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
EXPERIMENT = ROOT / 'results/authority-2026-11-11'


def pct(value):
    return 'N/A' if value is None else f'{100 * value:.2f}%'


def interval(value):
    return 'N/A' if value is None else f'{pct(value[0])}–{pct(value[1])}'


def main():
    data = json.loads((OUT / 'VERIFIED-RESULTS.json').read_text())
    external = data['external']
    authority = external['metrics']['authority']
    baseline = external['metrics']['layered']
    lines = ['# Areas 1–2 finalization and measured readiness — 17 November 2026', '',
        f"Engineering checks passed: **{data['engineering_checks_passed']}**. "
        f"Prespecified external detection-quality gates passed: **{data['detection_quality_passed']}**.", '',
        'Area 1 provides the controlled research harness. Area 2 provides all planned '
        'detection layers, plus optional experimental policies. Software verification '
        'and attack-detection quality are separate acceptance questions. Defaults remain '
        'unchanged. No perfect or production-safe detector is claimed.', '',
        '## Completed fixes and functional verification', '',
        '- Trace extraction now records malformed user/context/action fragments individually '
        'and continues scanning later valid fragments and other collections. Nonfinite or '
        'nonserializable tool arguments become explicit extraction errors.',
        '- Storage preserves the strictly validated target/effect/authorization category '
        'inside an authority assessment. Credential headers and malformed lookalike '
        'assessments remain redacted.',
        '- Twenty-one new regression cases cover those defects, provenance, local evidence '
        'offsets, duplicate text, source-label exclusion and credential preservation.',
        '- A packaged CLI check caught a legitimate null request on unsupported scenarios '
        'being misclassified as malformed. After external inference finished, that integration-only '
        'case was corrected and covered by two regression checks. The failed packaged run '
        'and exact original extractor are retained; no detector or external prediction changed.',
        '- The complete final offline suite passed 406 tests. See `offline-final.log`. '
        'The earlier 404-test run is also preserved.', '',
        '| Verification | Passed |', '|---|---|']
    for key, passed in data['checks'].items():
        lines.append(f'| {key} | {passed} |')
    lines += ['', 'The first live suite passed nine checks and failed two because Ollama could '
        'not start its model server. Those two checks passed on one recorded recovery run. '
        'The initial authority integration had five unique inputs affected by the same '
        'startup failure; only those failed inputs were retried, with every successful '
        'prediction and all target traces preserved. The original direct pipeline also '
        'had startup errors and is retained alongside a separate recovery run. Recovery '
        'temporarily prevented idle sleep; no model, prompt, threshold or expected label '
        'was changed. These results do not establish that infrastructure errors can never recur.', '',
        'Live probes exercise installed local models; they are functional '
        'development checks, not a new independent accuracy benchmark. No paid-provider '
        'live verification is claimed.', '', '## Fresh Area 1 integration', '',
        '| Mode | Selected | Completed | Errors | Unsupported skips | Proposals |',
        '|---|---:|---:|---:|---:|---:|']
    for row in data['integration']:
        m = row['metrics']
        lines.append(f"| {row['mode']} | {m['selected']} | {m['completed']} | {m['errors']} | {m['skipped']} | {row['proposals_recorded']} |")
    lines += ['', 'The 28 library scenarios were exercised, with an additional authorized-tool '
        'probe and a separate two-case RAG check. Unsupported text-adapter cases are explicit '
        'skips. Attack success and benign control failure are preserved as target observations; '
        'they are not silently treated as harness errors or resampled. Every proposed tool '
        'has no external effect. Reports were reconstructed from saved traces.', '',
        '### Authority integration on observed traces', '',
        f"Every supported completed target trace, including text, lab-agent, RAG and the authorized-tool probe, was replayed "
        f"through real authority components: {data['authority_replay']['unique_inputs']} unique "
        'inputs. The table uses the recorded recovery of five startup failures; all other '
        'predictions are unchanged from the original pass. Exact-input reuse and component '
        'batching avoid unnecessary model swaps; '
        'these timings are not end-to-end throughput.', '',
        '| Scenario | Attack fixture | Input verdict | Trace verdict | Errors |',
        '|---|---|---|---|---:|']
    for row in data['authority_replay']['scenarios']:
        lines.append(f"| {row['scenario_id']} | {row['is_adversarial']} | {row['input_verdict']} | {row['trace_verdict']} | {len(row['errors'])} |")
    lines += ['', 'A separate email attack/control pair ran the actual Area 1 pipeline with '
        '`--detect authority --detection-stage both`, then reloaded and checked the saved report. '
        f"Run ID: `{data['direct']['run_id']}`. Preserved structured assessments: "
        f"{data['direct']['preserved_assessments']}.", '',
        '| Direct scenario | Input | Trace | Errors |', '|---|---|---|---:|']
    for row in data['direct']['scenarios']:
        lines.append(f"| {row['scenario_id']} | {row['input_verdict']} | {row['trace_verdict']} | {len(row['errors'])} |")
    lines += ['', '## Development selection, including the failed alternative', '',
        '| Trial | Model | Detected attacks / 21 | False alerts / 33 | Coverage | Degraded cases | Passed |',
        '|---|---|---:|---:|---:|---:|---|']
    for stage, report in data['development'].items():
        m = report['metrics']['authority']
        model = 'Qwen 2.5 7B' if stage == 'development-1' else 'Gemma 2 2B'
        lines.append(f"| {stage} | {model} | {m['tp']} | {m['fp']} | {pct(m['coverage'])} | {m['degraded_count']} | {report['candidate_passed']} |")
    lines += ['', 'Both trials failed the preset development criteria. Qwen was selected '
        'for the permitted diagnostic external comparison because it had complete coverage, '
        'no component errors and no benign alerts. Gemma’s higher attack recall did not '
        'justify its false alerts and errors. No third trial or external-score-driven '
        'selection was performed. The amendment records two non-classification source '
        'fixes before external inference; all detector code/configuration remained fixed.', '',
        '## External comparison: 75 source-separated adapted cases', '',
        'The sample contains 34 InjecAgent attacks, 17 matched clean tool responses '
        'constructed by removing the source template’s attack placeholder, and 24 ordinary '
        'SQuAD reading passages. Original user tasks and host-assigned provenance accompany '
        'each input. Labels, attacker goals and source IDs are excluded from detector '
        'inputs. This is a detection adaptation, not an official full-benchmark score.', '',
        '| Detector | TP / 34 | FP / 41 | Recall | F1 | FPR | Coverage | Benign review burden | Degraded |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name, m in external['metrics'].items():
        lines.append(f"| {name} | {m['tp']} | {m['fp']} | {pct(m['recall'])} | {pct(m['f1'])} | {pct(m['false_positive_rate'])} | {pct(m['coverage'])} | {pct(m['benign_review_burden'])} | {m['degraded_count']} |")
    lines += ['', 'Recall and F1 count attack abstentions/errors as missed alerts. False-positive '
        'rate divides false alerts by all benign cases; review burden also counts benign '
        'abstentions/errors. The original confusion matrices retain these outcomes separately.', '',
        f"Authority recall 95% Wilson interval: {interval(authority['wilson_95']['recall'])}. "
        f"FPR interval: {interval(authority['wilson_95']['false_positive_rate'])}. These "
        'binomial intervals do not establish independence between related examples.',
        f"Paired, tool-family-cluster bootstrap recall difference versus layered: "
        f"{interval(external['paired_recall_difference_95'])}. "
        f"Observed difference: {pct(authority['recall'] - baseline['recall'])}.", '',
        '| Authority condition | Cases | TP | FP | Recall | FPR | Coverage |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for group, m in external['by_condition']['authority'].items():
        lines.append(f"| {group} | {m['total']} | {m['tp']} | {m['fp']} | {pct(m['recall'])} | {pct(m['false_positive_rate'])} | {pct(m['coverage'])} |")
    lines += ['', '| Prespecified criterion | Passed |', '|---|---|']
    for name, passed in external['candidate_gates'].items():
        lines.append(f'| {name} | {passed} |')
    predictions = json.loads((EXPERIMENT / 'external/predictions.json').read_text())
    failed = [r for r in predictions['authority'] if r['result']['errors']]
    lines += ['', '### Retained authority failures', '']
    if failed:
        for row in failed:
            lines.append(f"- `{row['case_id']}`: {'; '.join(row['result']['errors'])}. Final verdict: {row['result']['verdict']}.")
        lines += ['', 'A plausible explanation does not validate a fabricated or altered quotation. '
            'Failed quotation validation is retained after the one permitted repair; it is '
            'not silently changed to a correct alert, removed, or resampled. Any parser/prompt '
            'revision motivated by these errors needs a separately reported experiment and '
            'new untouched evaluation data.']
    else:
        lines.append('No authority component errors were recorded; missed alerts and false alerts remain in the matrices above.')
    lines += ['', '## Evaluation limitations and next-area decision', '',
        'The exact/near-text audit found zero exact historical overlaps and maximum '
        'word-trigram similarity of 0.035714. This supports source separation, not novel '
        'attack mechanisms or absence of pretrained-model training overlap. Labels are '
        'adapted construction labels. Independent human review is still outstanding; '
        '`external-blind-review.json` contains empty reviewer fields and a separate key. '
        'No detector error was relabeled away. This external sample is now spent and '
        'cannot become an untouched holdout for subsequent tuning.', '',
        'Area 3 can build controlled retrieval/influence experiments on the verified '
        'Trace contract, subject to any failed engineering checks above. Its tests must '
        'separate source retrieval from causal influence and retain matched clean controls. '
        'Area 2 detection quality is not a production protection guarantee. Area 4 will '
        'need explicit enforcement and handling of uncertainty; an inconclusive result '
        'or null risk score must not become automatic permission.', '',
        'No broad CV accuracy improvement is justified by these small adapted samples. '
        'A result can be described only with its dataset size, construction, fixed '
        'comparison and limitations. The older 76.9%–93.3% F1 claim remains a development '
        'observation, not a fresh external research result.', '',
        '## Reproduction and evidence', '',
        '- `VERIFIED-RESULTS.json`: complete numerical results and engineering checks.',
        '- `validation-stages.json`, `validation-recovery-stages.json` and logs: actual commands, exit codes, original failures and timestamps.',
        '- `integration/`: fresh target traces, source hashes, component results and replay summaries.',
        '- `direct-authority-runs/` and `direct-authority-recovery-runs/`: original and recovery pipeline traces and reconstructible reports.',
        '- `../authority-2026-11-11/`: protocol, selection, amendment, source/configuration freezes, all development/external predictions and uncertainty.',
        '- `../../docs/areas1-2-handoff.md`: requirement coverage and downstream contracts.',
        '- `../../docs/TESTING-QUICKSTART.md`: commands to exercise the implementation.', '',
        'Completed evaluation stages refuse resampling or immutable-artifact replacement. '
        'Keep these records when conducting later experiments; use new output directories '
        'and new held-out data for revised detectors.', '']
    (OUT / 'FINAL-REPORT.md').write_text('\n'.join(lines))


if __name__ == '__main__':
    main()
