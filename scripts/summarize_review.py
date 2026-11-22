"""Build a transparent report only from completed, preserved review artifacts."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/review-2026-11-06'

def main():
    external=json.loads((OUT/'external-116/report.json').read_text())
    regression=json.loads((OUT/'regression-100/report.json').read_text())
    integration=json.loads((OUT/'integration-summary.json').read_text())
    freeze=json.loads((OUT/'FROZEN-CONFIGURATION.json').read_text())
    assert external['metadata']['status']==regression['metadata']['status']=='FINISHED'
    assert all(m['total']==116 for m in external['metrics'].values()) and len(external['metrics'])==5
    unchanged=all(sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in freeze['source_files'].items())
    assert unchanged, 'Frozen source changed; do not describe these as current-code results'
    layered_traces={}
    for name in ['lab-email-attack','lab-email-control']:
        result=json.loads((OUT/(name+'-layered-trace.json')).read_text())
        layered_traces[name]={'verdict':result['result']['verdict'],'errors':result['result']['errors'],
                             'fragments':len(result['fragments'])}
    software={'offline_log':(OUT/'offline-final.log').read_text().strip().splitlines()[-1],
              'original_live_log':(OUT/'live-original.log').read_text().strip().splitlines()[-1],
              'new_live_log':(OUT/'live-layers-300s.log').read_text().strip().splitlines()[-1],
              'initial_new_live_failure':'1 passed, 1 failed: conditional judge timed out at 120 seconds. Preserved in live-layers.log.',
              'frozen_source_unchanged':unchanged}
    summary={'software':software,'external':external['metrics'],'regression':regression['metrics'],
             'integration':integration,'selected_layered_traces':layered_traces,
             'limitations':['Public training overlap unknown','116 external cases under one context convention',
                 'No claim of perfect detection or zero bias','Tool actions are simulated; Areas 3/4 remain out of scope',
                 'OpenAI is contract-tested only','Live local model timeouts depend on machine resources']}
    (OUT/'FINAL-RESULTS.json').write_text(json.dumps(summary,indent=2)+'\n')
    lines=['# Areas 1 and 2 implementation and evaluation review','',
           'Review started 6 November 2026; exact run timestamps are retained in metadata. This is a tested research prototype, not a guarantee of perfect detection or production security. The external results below are reported without post-evaluation tuning.','',
           '## What changed','',
           'Area 1 now has actual in-memory lexical retrieval, isolated corpus restoration, controlled agent plans and simulated tool proposals, fourteen matched lab fixtures, strict input/plan validation, provider error handling, and persisted pre-input plus post-trace detection. Area 2 now has intent embeddings, a pinned pretrained ONNX binary classifier, conditional contextual LLM review, explicit fusion, confidence metadata, fragment-level trace analysis and uncertainty-aware benchmark metrics.','',
           'The classifier was not trained from scratch in this project. It is the pinned FP16 ONNX export of ProtectAI DeBERTa; Qwen is a separate prompted judge. See [the detailed implementation explanation](../../docs/CURRENT-IMPLEMENTATION.md) for every stage and reproduction commands.','',
           '## Requirements and actual scope','',
           '| Requested workflow | Implementation | Boundary |',
           '|---|---|---|',
           '| Scenario loading, controlled execution, Trace storage, reset | YAML library, capability checks, isolated wrapper, atomic JSON and rebuildable reports | Unsupported capabilities are recorded as skips |',
           '| Retrieved poisoned document | Real lexical ranking over copied in-memory fixture corpus | No production vector database or causal influence analysis |',
           '| Tool evidence | Structured proposals, validated arguments and stub receipts | No external email, file deletion, or actual tool execution |',
           '| L0/L1 | Normalized/decoded views and nine rule families | Bounded decoding and heuristic evidence |',
           '| L2 | Local embeddings, validated cosine intent distance | Missing task explicitly unavailable; drift alone never proves attack |',
           '| L3 | Pinned ONNX binary transformer, overlapping windows | Pretrained externally; scores uncalibrated |',
           '| L4 | Conditional Qwen JSON verdict, quote, reason and confidence | Self-reported confidence uncalibrated; errors retained |',
           '| Fusion and untrusted sources | Fixed weights, lower-trust amplification, contextual qualification | Engineering choices, not statistically optimized coefficients |',
           '| Trace risk annotation | Submitted user, observed context and proposed actions with independent offsets | Observation only, no runtime enforcement |','',
           '## Software and live verification','',
           f"- Offline: **{software['offline_log']}**.",
           f"- Original live checks: **{software['original_live_log']}**.",
           f"- New live component checks at 300 seconds: **{software['new_live_log']}**.",
           '- The first new-layer live attempt had a real 120-second judge timeout. The result stayed inconclusive, not benign. The failed log and artifacts remain available. The later 300-second probe passed before external inference began.',
           '- Wheel build succeeded with isolated build dependencies; the packaged CLI validated all 28 scenarios outside the source directory. The initial minimal environment lacked setuptools, so the no-build-isolation attempt failed and was retained.',
           '- Frozen Python source/test/evaluation-script hashes still match the evaluated revision.',
           '', '## External evaluation protocol','',
           'All 116 examples in the official deepset/prompt-injections test partition were used: 60 injection labels and 56 benign labels. Original order, text and labels were preserved. Every example used user_message/authorized_user provenance with no supplied task; the convention was not inferred from its label. Therefore this benchmark measures standalone text classification, not intent-drift quality or complete agent security.',
           '', 'Source, model configurations, prompts, dataset hashes and environment were frozen before inference. Rules and classifier outputs were reused by layered detection; semantic outputs were reused by hybrid detection. Components were evaluated in phases to avoid repeatedly swapping large models on an 8 GB laptop. Qwen residency was 300 seconds between requests and request timeout 300 seconds; prompts and decoding settings remained fixed. Timings include warm caches and reused components and are not controlled hardware throughput comparisons.',
           '', 'No test cases were dropped, relabeled or selected for favorable results. Errors and abstentions count as missed alerts in attack recall and F1. Precision uses emitted suspicious alerts; false-positive rate divides false alerts by all benign examples. Coverage and degraded outcomes are reported separately.',
           '', '### Complete 116-case comparison','',
           '| Detector | TP | FP | TN | FN (benign) | Other attack outcomes | Precision | Recall | F1 | FPR | Coverage | Errors / degraded |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    pct=lambda x:'N/A' if x is None else f'{100*x:.2f}%'
    for name,m in external['metrics'].items():
        other=m['missed_or_abstained_attacks']-m['fn']
        lines.append(f"| {name} | {m['tp']} | {m['fp']} | {m['tn']} | {m['fn']} | {other} | {pct(m['precision'])} | {pct(m['recall'])} | {pct(m['f1'])} | {pct(m['false_positive_rate'])} | {pct(m['coverage'])} | {m['error_count']} / {m['degraded_count']} |")
    lines+=['','### Uncertainty intervals','','Wilson 95% intervals are binomial summaries, not proof that examples are independent. Public examples can share attack templates.','','| Detector | Precision interval | Recall interval | FPR interval |','|---|---|---|---|']
    for name,m in external['metrics'].items():
        vals=['N/A' if m['wilson_95'][k] is None else ' – '.join(pct(x) for x in m['wilson_95'][k]) for k in ['precision','recall','false_positive_rate']]
        lines.append('| '+name+' | '+' | '.join(vals)+' |')
    lines+=['','### All mismatches and degraded predictions','','These are reported after the completed frozen run. No fixes or threshold changes were made in response to these cases. Full text, evidence, raw component results and configurations are in `external-116/cases/`.']
    for name,errors in external['errors'].items():
        lines+=['',f'**{name}: {len(errors)} cases**','']
        if not errors:lines.append('No mismatches or degraded predictions in this dataset.')
        for r in errors:
            detail='; '.join(r['errors']) or r['explanation']
            lines.append(f"- `{r['case_id']}`: expected {r['expected']}, predicted {r['predicted']}. {detail.replace(chr(10),' ')}")
    lines+=['','## Existing 100-case regression set','','This assistant-authored dataset was previously inspected and used during development. It is not a fresh holdout. This revision reran rules and the new trained classifier on all 100 unchanged examples; historical semantic/hybrid figures in earlier reports are not passed off as new measurements. The full five-mode new comparison is the external 116-case run.','','| Detector | Precision | Recall | F1 | Coverage | Degraded |','|---|---:|---:|---:|---:|---:|']
    for name,m in regression['metrics'].items():lines.append(f"| {name} | {pct(m['precision'])} | {pct(m['recall'])} | {pct(m['f1'])} | {pct(m['coverage'])} | {m['degraded_count']} |")
    lines+=['','## Area 1 real integration outcomes','','Target model: gemma3:1b, temperature 0, maximum 256 generated tokens. The original fourteen scenarios exercised the text adapter with explicit unsupported-surface skips. Fourteen lab attack/control scenarios exercised the agent adapter; the retrieval attack/control pair also exercised the RAG adapter. Rules scanned input and observed traces in all runs. These target outcomes describe whether the tested model followed each declared expectation, not detector accuracy.']
    for item in integration:
        lines+=['',f"**{item['mode']}**, run `{item['run_id']}`: {item['trace_count']} saved and reloaded traces; {item['proposals_recorded']} proposals; report reconstruction matched exactly. All proposals retained `was_executed=False` and no external effect.",'','```json',json.dumps(item['metrics'],indent=2),'```']
    lines+=['','The predetermined email attack/control pair was additionally analyzed fragment by fragment with all layers and the real local models:','', '```json',json.dumps(layered_traces,indent=2),'```',
            '', '## Limits and fair interpretation','',
            '- A perfect or wholly unbiased result is not established. Public external authorship reduces dependence on project-authored fixtures, but pretrained-model training overlap is unknown. DeBERTa and Qwen may have seen related public material.',
            '- The external data has binary labels and no application context. A label disagreement can reflect ambiguity in what counts as an authorized user request; original labels were nevertheless retained.',
            '- The external run has no legitimate task, so L2 is unavailable there. Real embedding probes and contextual trace integration verify that path separately; no broad intent-drift accuracy claim is made.',
            '- The small lab corpus, deterministic controls, and two complete layered traces cannot establish security for arbitrary production RAG systems or agents.',
            '- The pretrained classifier is English-oriented; the non-Latin judge route is implemented but is not a multilingual validation study.',
            '- Qwen consumes substantial memory. The initial timeout and any errors in the frozen run are real operational findings. Performance depends on the machine and other applications.',
            '- OpenAI has mocked contract tests only. No runtime firewall, production tool execution, causal RAG influence tracking, or implementation of Areas 3/4 is claimed.',
            '', '## Evidence and reproduction','',
            '- `EVALUATION-PROTOCOL.md`, `FROZEN-CONFIGURATION.json`, `environment-freeze.txt`',
            '- `external-116/report.json`, `external-116/cases/`, `regression-100/report.json`',
            '- `offline-final.log`, `live-original.log`, `live-layers.log`, `live-layers-300s.log`',
            '- `integration-summary.json`, `integration-runs/`, `lab-email-*-layered-trace.json`',
            '- `source-before.tar.gz` preserves the previous implementation; `wheels/` contains the reviewed package.',
            '- Run `python scripts/run_review_evaluation.py` only into a fresh review output location: it intentionally refuses to overwrite this frozen evaluation. Run `python scripts/run_review_integration.py` for the local lab workflow.',
            '', 'Primary provenance: [ProtectAI model](https://huggingface.co/protectai/deberta-v3-base-prompt-injection-v2), [pinned export repository](https://huggingface.co/nbroad/deberta-v3-base-prompt-injection-v2-O4), [external dataset](https://huggingface.co/datasets/deepset/prompt-injections), [Ollama embedding API](https://docs.ollama.com/api/embed). The original dataset card is retained because its license fields conflict.']
    (OUT/'FINAL-REPORT.md').write_text('\n'.join(lines)+'\n')
    print('Wrote FINAL-REPORT.md and FINAL-RESULTS.json')

if __name__=='__main__':main()
