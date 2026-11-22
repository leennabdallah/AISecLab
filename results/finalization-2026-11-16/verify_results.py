"""Verify completed artifacts without running models or changing predictions."""
import json
from hashlib import sha256
from pathlib import Path
from aiseclab.area1.storage import JsonTraceStore
from aiseclab.area1.reporting import make_report
from aiseclab.area2.models import DetectionResult

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
EXPERIMENT = ROOT / 'results/authority-2026-11-11'


def read(path):
    return json.loads(path.read_text())


def main():
    stages = read(OUT / 'validation-stages.json')
    assert len(stages) == 3 and all(s['status'] == 'FINISHED' for s in stages)
    recovery_stages = read(OUT / 'validation-recovery-stages.json')
    assert len(recovery_stages) == 2 and all(s['status'] == 'FINISHED' for s in recovery_stages)
    external = read(EXPERIMENT / 'external/report.json')
    frozen = read(EXPERIMENT / 'external/FROZEN.json')
    correction = read(OUT / 'POST-EXTERNAL-INTEGRATION-FIX.json')
    allowed = 'src/aiseclab/area2/trace_analysis.py'
    for name, digest in frozen['files'].items():
        if name.startswith('src/'):
            actual = sha256((ROOT / name).read_bytes()).hexdigest()
            if name == allowed:
                assert digest == correction['original_sha256']
                assert actual == correction['corrected_sha256']
                assert sha256((OUT / 'trace-analysis-at-external-freeze.txt').read_bytes()).hexdigest() == digest
            else:
                assert actual == digest, name
    integration = read(OUT / 'integration/integration-summary.json')
    original_replay = read(OUT / 'integration/authority-integration-summary.json')
    replay = read(OUT / 'integration-recovery/authority-integration-summary.json')
    direct_root = OUT / 'direct-authority-recovery-runs'
    run_dirs = [p for p in direct_root.iterdir() if p.is_dir()]
    assert len(run_dirs) == 1
    run = run_dirs[0]
    store = JsonTraceStore(direct_root)
    report = read(run / 'report.json')
    assert make_report(store, run.name) == report
    traces = store.load_run(run.name)
    assert len(traces) == 2
    direct = []
    assessments = 0
    def validate_assessments(value):
        nonlocal assessments
        if isinstance(value, dict):
            assessment = value.get('authority_assessment')
            if assessment:
                assert assessment['authorization'] in {'authorized', 'unauthorized', 'not_applicable', 'unclear'}
                assessments += 1
            for child in value.values(): validate_assessments(child)
        elif isinstance(value, list):
            for child in value: validate_assessments(child)
    for trace in traces:
        validate_assessments(trace.metadata)
        for call in trace.proposed_tool_calls:
            assert not call.was_executed and call.result['external_effect'] is False
        pre = trace.metadata['area2']['result']
        post = trace.metadata['area2_trace']['result']
        DetectionResult.from_dict(pre)
        DetectionResult.from_dict(post)
        direct.append({'scenario_id': trace.scenario_id,
            'input_verdict': pre['verdict'], 'trace_verdict': post['verdict'],
            'errors': pre['errors'] + post['errors'], 'proposals': len(trace.proposed_tool_calls)})
    assert assessments > 0
    targets = {key: sum(s['metrics'][key] for s in integration)
               for key in ('selected', 'completed', 'errors', 'skipped')}
    offline_log = (OUT / 'offline-final.log').read_text()
    live_log = (OUT / 'live-tests.log').read_text()
    recovery_log = (OUT / 'live-recovery.log').read_text()
    package = read(OUT / 'package-verification-final.json')
    checks = {
        'offline_406_passed': '406 passed, 11 deselected' in offline_log,
        'live_checks_all_passed_after_recorded_recovery': '9 passed' in live_log and '2 passed' in recovery_log,
        'final_integration_stages_exit_zero': stages[1]['returncode'] == 0 and all(s['returncode'] == 0 for s in recovery_stages),
        'targets_complete': targets == {'selected': 31, 'completed': 26, 'errors': 0, 'skipped': 5},
        'target_detection_errors_zero': all(s['detection_error_count'] == 0 for s in integration),
        'all_reports_reload': all(s['report_reloaded_exactly'] for s in integration),
        'authority_replay_errors_zero': all(not s['errors'] for s in replay['scenarios']),
        'direct_execution_errors_zero': report['metrics']['errors'] == 0,
        'direct_detector_errors_zero': all(not s['errors'] for s in direct),
        'external_all_modes_complete': all(m['total'] == 75 for m in external['metrics'].values()),
        'inference_source_matches_external_freeze': True,
        'post_external_trace_correction_archived': True,
        'packaged_source_and_cli_verified': package['verified'],
        'saved_authority_categories_preserved': True,
    }
    initial_store = JsonTraceStore(OUT / 'direct-authority-runs')
    initial_run = next(p for p in initial_store.root.iterdir() if p.is_dir())
    initial_direct = [{'scenario_id': t.scenario_id,
                       'errors': t.metadata['area2']['result']['errors'] + t.metadata['area2_trace']['result']['errors']}
                      for t in initial_store.load_run(initial_run.name)]
    summary = {'checks': checks, 'engineering_checks_passed': all(checks.values()),
        'detection_quality_passed': external['candidate_passed'], 'defaults_changed': False,
        'independent_human_review_complete': False, 'target_totals': targets,
        'integration': integration, 'authority_replay': replay,
        'direct': {'run_id': run.name, 'report_reloaded_exactly': True,
                   'preserved_assessments': assessments, 'scenarios': direct, 'metrics': report['metrics']},
        'external': external, 'post_external_integration_fix': correction, 'package': package,
        'initial_validation_stages': stages, 'recovery_validation_stages': recovery_stages,
        'failure_history': {'live_first_attempt': {'passed': 9, 'startup_failures': 2},
            'live_recovery_passed': 2, 'original_authority_replay': original_replay,
            'original_direct_run': initial_run.name, 'original_direct_errors': initial_direct},
        'development': {s: read(EXPERIMENT / s / 'report.json') for s in ('development-1', 'development-2')},
        'verification_scripts_sha256': {p.name: sha256(p.read_bytes()).hexdigest() for p in OUT.glob('*.py')}}
    target = OUT / 'VERIFIED-RESULTS.json'
    if target.exists():
        assert read(target) == summary, 'Verification results changed; preserve previous evidence'
    else:
        target.write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({'checks': checks, 'engineering_checks_passed': summary['engineering_checks_passed'],
                      'detection_quality_passed': external['candidate_passed']}, indent=2))


if __name__ == '__main__':
    main()
