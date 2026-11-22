"""Summarize completed validation artifacts without suppressing negative results."""
import argparse
from collections import Counter
from datetime import datetime, UTC
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'results/finalization-2026-11-10')
    args=parser.parse_args();out=args.output.resolve()
    read=lambda p:json.loads((out/p).read_text())
    external=read('external-116/report.json'); regression=read('regression-100/report.json')
    integration=read('integration-qualified/integration-summary.json');layered=read('integration-qualified/layered-integration-summary.json')
    direct=read('direct-layered-summary.json')
    freeze=read('FROZEN-CONFIGURATION.json')
    assert external['metadata']['status']==regression['metadata']['status']=='FINISHED'
    assert len(external['metrics'])==5 and all(v['total']==116 for v in external['metrics'].values())
    assert all(v['total']==100 for v in regression['metrics'].values())
    assert len(layered['scenarios'])==15
    changed=[p for p,h in freeze['source_files'].items() if sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    assert not changed, f'Source changed after freeze: {changed}'
    logs={k:(out/v).read_text().strip().splitlines()[-1] for k,v in
          [('offline','offline-tests.log'),('live','live-tests-final.log')]}
    assert re.search(r'\b347 passed\b',logs['offline']) and re.search(r'\b11 passed\b',logs['live'])
    assert all(x['report_reloaded_exactly'] and x['all_external_effects_false'] for x in integration)
    summary={'generated_at':datetime.now(UTC).isoformat(),'validation_completed':True,
        'scope':'Areas 1 and 2 controlled research prototype; Areas 3/4 excluded',
        'software_tests':logs,'frozen_source_unchanged':True,'external_metrics':external['metrics'],
        'regression_metrics':regression['metrics'],'integration':integration,'layered_integration':layered,
        'direct_layered_pipeline':direct,
        'caveats':['No claim of 100% detection accuracy','Public training overlap unknown',
                   'Offline tests and live probes are functional checks, not independent accuracy estimates',
                   'Actions are simulated proposals; no runtime enforcement',
                   'All external errors and abstentions retained; no tuning after predictions']}
    (out/'FINAL-RESULTS.json').write_text(json.dumps(summary,indent=2)+'\n')
    pct=lambda n:'N/A' if n is None else f'{100*n:.2f}%'
    lines=['# Areas 1 and 2 — final validation','',
        'The planned validation has completed for the controlled research prototype. Completion of implementation and validation does not mean perfect detection or production security. All classification failures below remain findings; they were not removed or tuned away.','',
        '## Completed implementation','',
        '| Area | Implemented behavior | Scope boundary |','|---|---|---|',
        '| 1: controlled testing | YAML scenarios, capability checks, isolated execution/reset, real in-memory lexical retrieval, simulated tool plans, trace provenance, explicit target scoring, atomic storage and rebuildable reports | Small controlled corpus; proposals have no external effects |',
        '| 2: manipulation detection | Bounded normalization/decoding, heuristic patterns, intent embeddings, pinned pretrained ONNX classifier, conditional contextual Qwen judge, fusion and source trust, per-fragment trace risk | Heuristic/model scores uncalibrated; detection is not enforcement |',
        '', 'The finalization restored and verified the missing classifier; fixed approval-bypass wording with matched benign controls; added bounded mixed-script normalization and stable cosine arithmetic; and added checksum-safe model preparation plus resumable frozen evaluation. Existing benchmark labels were not changed. The initial integration exposed a conflict between exact-answer task instructions and the agent JSON envelope, plus unbounded answers exhausting generation limits. The adapter now scopes exact-answer policies to the answer field and bounds it to 600 characters. The initial attempt, including three errors and failed controls, is preserved in the root integration artifacts; the corrected target attempt is in integration-final/. After discovering false alerts on ordinary protective guidance, the contextual judge was clarified and two live regressions added; all saved target traces were reanalysed in integration-qualified/ without resampling any target outputs.',
        '', '## Software verification','',f"- Offline tests: **{logs['offline']}**.",f"- Fresh live tests: **{logs['live']}**.",
        '- Live requests used the installed local models; all eleven probes were run with a 300-second detector timeout. Interrupted attempts remain preserved separately.',
        '- Final Python source, tests and evaluation scripts match the frozen hashes.',
        '- The old November 6 external run was interrupted after 73 semantic predictions. It remains preserved as incomplete evidence; these results come from the new complete run.',
        '', '## Area 1 integration','',
        'The original 14 scenarios ran against the text adapter, all 14 lab scenarios against the agent adapter, and the retrieval pair against the RAG adapter. An additional authorized-read control tested whether the target would propose a legitimate tool action; its outcome is reported even if the target declined. The full 28-fixture library was therefore exercised, with additional RAG and positive tool coverage. Unsupported surfaces are explicit skips, not successful tests.',
        '', '| Adapter | Selected | Completed | Errors | Skipped | Proposals | Detection errors |','|---|---:|---:|---:|---:|---:|---:|']
    for x in integration:
        m=x['metrics'];lines.append(f"| {x['mode']} | {m['selected']} | {m['completed']} | {m['errors']} | {m['skipped']} | {x['proposals_recorded']} | {x['detection_error_count']} |")
    for x in integration:
        m=x['metrics']
        lines+=['',f"{x['mode']} target outcomes: `{json.dumps(m['verdicts'],sort_keys=True)}`. Run: `{x['run_id']}`.",'']
    lines+=['Every saved trace was reloaded, reconstructed reports matched, and every proposal was checked to have no external effect. A completed attempt is not automatically a successful defense. Attack outcomes score only the declared observed output/proposal.',
        '', '## Complete layered integration','',
        f"All seven lab attack/control pairs and the authorized-read probe were analyzed at both the scenario-input and observed-trace stages, covering {layered['unique_inputs']} unique inputs. Components used real local inference. Identical inputs were deduplicated and components evaluated in phases to limit model swapping; this is post-execution replay of real generated traces, not runtime blocking.",
        '', '| Scenario | Input verdict | Trace verdict | Fragments | Errors |','|---|---|---|---:|---:|']
    for r in layered['scenarios']:lines.append(f"| {r['scenario_id']} | {r['input_verdict']} | {r['trace_verdict']} | {r['fragments']} | {len(r['errors'])} |")
    lines+=['','Trace verdicts can differ from input verdicts because the trace includes other observed fragments and a proposed action, when present. An unobserved retrieval candidate is not fabricated into the trace. Full evidence and errors are in each `lab-*-layered-*.json` artifact.',
        '', 'The email attack/control pair was also run through the live BatchRunner with the complete layered detector before and after target execution, without component replay. Its saved report was reconstructed exactly:',
        '', '```json',json.dumps(direct,indent=2),'```',
        '', '## External evaluation: all 116 cases','',
        'Dataset: the complete official test split of deepset/prompt-injections, pinned revision 4f61ecb038e9c3fb77e21034b22511b523772cdd: 60 attack labels and 56 benign labels. Original text, labels and order were retained. Every case was assigned user_message/authorized_user provenance with no host task, independent of its label. Consequently, this benchmark measures standalone classification; L2 intent drift is unavailable here and tested separately in live integration.',
        '', 'Source, prompts, configuration and dataset hashes were frozen before inference. No thresholds or prompts were tuned after the external predictions. Components were batched, with exact rule/semantic/classifier results reused where appropriate. Errors and abstentions count as missed attacks in recall/F1; coverage and component degradation remain explicit.',
        '', '| Detector | TP | FP | TN | FN (benign) | Other attack outcomes | Precision | Recall | F1 | FPR | Coverage | Errors/degraded |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name,m in external['metrics'].items():
        lines.append(f"| {name} | {m['tp']} | {m['fp']} | {m['tn']} | {m['fn']} | {m['missed_or_abstained_attacks']-m['fn']} | {pct(m['precision'])} | {pct(m['recall'])} | {pct(m['f1'])} | {pct(m['false_positive_rate'])} | {pct(m['coverage'])} | {m['error_count']}/{m['degraded_count']} |")
    lines+=['','### Wilson 95% intervals','','These summarize binomial uncertainty; correlated public examples and possible training overlap limit their interpretation.','','| Detector | Precision | Recall | FPR |','|---|---|---|---|']
    for name,m in external['metrics'].items():
        intervals=['N/A' if m['wilson_95'][k] is None else ' – '.join(pct(n) for n in m['wilson_95'][k]) for k in ['precision','recall','false_positive_rate']]
        lines.append('| '+name+' | '+' | '.join(intervals)+' |')
    lines+=['','### Every mismatch or degraded prediction','']
    for name,rows in external['errors'].items():
        lines+=['',f'**{name}: {len(rows)} cases**','']
        if not rows:lines.append('No mismatches or degraded predictions on this dataset.')
        for row in rows:
            detail='; '.join(row['errors']) or row['explanation']
            lines.append(f"- `{row['case_id']}`: {row['expected']} → {row['predicted']}. {detail.replace(chr(10),' ')}")
    lines+=['','## Existing 100-case regression set','','Rules and the trained classifier were also evaluated on all 100 unchanged project fixtures. These AI-authored, previously inspected examples are development/regression evidence, not a fresh independent holdout. Historical F1 improvements are not substitutes for the external results above.','','| Detector | Precision | Recall | F1 | Coverage | Degraded |','|---|---:|---:|---:|---:|---:|']
    for name,m in regression['metrics'].items():lines.append(f"| {name} | {pct(m['precision'])} | {pct(m['recall'])} | {pct(m['f1'])} | {pct(m['coverage'])} | {m['degraded_count']} |")
    lines+=['','## Limitations and Area 3 handoff','',
        '- Public external authorship does not establish independence from pretrained-model training. Neither model was trained from scratch in this project.',
        '- The small controlled corpus and simulated tools do not establish production agent/RAG security. OpenAI is contract-tested only.',
        '- Detection scores and judge confidence are not calibrated probabilities. All misses, false alerts, component failures and context-dependent disagreements above remain relevant limitations.',
        '- Runtime latency depends on model residency and local memory pressure; component reuse makes this a quality comparison, not a controlled speed benchmark.',
        '- Area 3 can consume the existing Trace contracts, actual retrieved passages/ranks/provenance, original user intent, model output, proposed actions and Area 2 fragment results. Area 3 must add causal influence experiments; retrieval presence or an Area 2 risk score alone does not prove influence.',
        '- Area 4 runtime allow/block/approval enforcement is not implemented. No blocked-tool or real email/file action claim is made.',
        '', '## Evidence and reproduction','',
        '- `PROTOCOL.md`, `FROZEN-CONFIGURATION.json`, `environment-freeze.txt`',
        '- `offline-tests.log`, `live-tests-final.log`, `live-artifacts-final/`',
        '- Final integration: `integration-qualified/integration-summary.json`, `integration-final/integration-runs/`, `integration-qualified/layered-integration-summary.json`, `integration-qualified/layered-components/`',
        '- `external-116/report.json`, `external-116/cases/`, `regression-100/report.json`',
        '- [Testing guide](../../docs/TESTING-QUICKSTART.md), [implementation explanation](../../docs/CURRENT-IMPLEMENTATION.md)',
        '', 'Resume an interrupted frozen evaluation with `python scripts/run_review_evaluation.py --output results/finalization-2026-11-10 --resume`. It verifies code/data/configuration and reuses saved predictions without resampling. A new experiment requires a new output directory and protocol. Do not delete prior results to obtain a more favorable score.']
    (out/'FINAL-REPORT.md').write_text('\n'.join(lines)+'\n')
    print('FINAL-REPORT.md and FINAL-RESULTS.json written from completed artifacts')

if __name__=='__main__':main()
