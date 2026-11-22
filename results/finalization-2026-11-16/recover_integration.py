"""Retry only recorded model-startup failures; retain every other observation."""
import json
from pathlib import Path
from hashlib import sha256
import urllib.request
from aiseclab.area1.storage import JsonTraceStore, atomic_write
from aiseclab.area2.cli import make_detector
from aiseclab.area2.models import DetectionInput, DetectionResult
from aiseclab.area2.detectors.base import detect_safely
from aiseclab.area2.trace_analysis import analyze_trace

ROOT = Path(__file__).resolve().parents[2]
BASE = Path(__file__).resolve().parent
OLD = BASE / 'integration'
OUT = BASE / 'integration-recovery'


def read(path): return json.loads(path.read_text())
def save(path, value): atomic_write(path, json.dumps(value, indent=2) + '\n')
def key(item): return sha256(json.dumps(item.to_dict(), sort_keys=True).encode()).hexdigest()


def main():
    if OUT.exists(): raise SystemExit('Recovery already exists; do not resample')
    OUT.mkdir()
    detector = make_detector('authority', timeout=300)
    detector.judge.configuration['keep_alive'] = 300
    old = {p.name.removesuffix('-authority.json'): read(p)
           for p in (OLD / 'authority-components').glob('*-authority.json')}
    evaluated = {}
    recovered = []
    for identifier, document in sorted(old.items()):
        value = document['result']
        if not value['errors']:
            evaluated[identifier] = value
            continue
        assert all('Ollama HTTP 500' in e and 'timed out waiting for llama-server to start' in e
                   for e in value['errors']), 'Only startup transport failures may be retried'
        assert value['configuration'] == detector.configuration, 'Detector configuration changed'
        item = DetectionInput(**document['input'])
        assert key(item) == identifier
        rules = DetectionResult.from_dict(read(OLD / 'authority-components' / (identifier + '-rules.json'))['result'])
        trained = DetectionResult.from_dict(read(OLD / 'authority-components' / (identifier + '-classifier.json'))['result'])
        assert not rules.errors and not trained.errors
        judge = detect_safely(detector.judge, item)
        result = detector.combine(item, rules, trained, judge)
        evaluated[identifier] = result.to_dict()
        save(OUT / 'components' / (identifier + '-authority.json'),
             {'input': item.to_dict(), 'original_result': value, 'result': result.to_dict()})
        recovered.append({'input_hash': identifier, 'original_errors': value['errors'],
                          'recovery_errors': result.errors, 'recovery_verdict': result.verdict.value})
        print('startup recovery', len(recovered), result.verdict.value, flush=True)
    assert len(recovered) == 5, 'Unexpected failed-input count; inspect before changing recovery scope'

    class Recorded:
        name = 'authority-recovery-replay'
        def detect(self, item): return DetectionResult.from_dict(evaluated[key(item)])

    store = JsonTraceStore(OLD / 'integration-runs')
    summaries = []
    for run in read(OLD / 'integration-summary.json'):
        for trace in store.load_run(run['run_id']):
            if trace.metadata['status'] != 'COMPLETED': continue
            prefix = trace.scenario_id + '-' + trace.trace_id
            pre = read(OLD / (prefix + '-authority-input.json'))
            pre['result'] = Recorded().detect(DetectionInput(**pre['input'])).to_dict()
            post = analyze_trace(trace, Recorded())
            save(OUT / (prefix + '-authority-input.json'), pre)
            save(OUT / (prefix + '-authority-trace.json'), post)
            summaries.append({'scenario_id': trace.scenario_id, 'trace_id': trace.trace_id,
                'adapter': trace.execution.adapter_name, 'is_adversarial': trace.is_adversarial,
                'input_verdict': pre['result']['verdict'], 'trace_verdict': post['result']['verdict'],
                'errors': pre['result']['errors'] + post['result']['errors'], 'fragments': len(post['fragments'])})
    save(OUT / 'authority-integration-summary.json', {'scenarios': summaries, 'unique_inputs': len(old),
        'execution': 'Original target traces and all successful component outputs preserved; five startup failures retried once.',
        'recovery': recovered})
    request = urllib.request.Request('http://127.0.0.1:11434/api/generate',
        json.dumps({'model': detector.judge.configuration['model'], 'keep_alive': 0}).encode(),
        {'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=60) as response: response.read()
    assert all(not r['recovery_errors'] for r in recovered), 'Recovery still degraded; retain failures'


if __name__ == '__main__': main()
