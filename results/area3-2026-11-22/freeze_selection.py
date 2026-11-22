"""Freeze the Area 3 configuration before the single test run.

Writes SELECTION.json: source hashes (checked by run_area3.py before any test run), the hashes of
the case files, scoring scripts and prompts, the pipeline configuration recorded by the final
development run, and the development evidence it was chosen on. Refuses to overwrite.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_area3  # noqa: E402


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tag', required=True)
    args = parser.parse_args()
    out = HERE / 'SELECTION.json'
    if out.exists():
        raise SystemExit('SELECTION.json already exists; it is frozen')
    runs = HERE / 'runs' / 'development' / args.tag
    current = run_area3.source_hashes()
    evidence = {}
    for condition in ('shared', 'mixed'):
        records = [json.loads(p.read_text()) for p in sorted((runs / condition).glob('*.json'))]
        if not records:
            raise SystemExit(f'no development records for {condition}')
        differing = sorted({f for r in records for f, h in r['source_sha256'].items() if current.get(f) != h})
        metrics = runs / f'METRICS-{condition}.json'
        evidence[condition] = {'records': len(records), 'metrics_sha256': digest(metrics) if metrics.exists() else None,
                               'source_files_changed_since_run': differing}
        configuration = records[-1]['configuration']
    for condition, item in evidence.items():
        allowed = {'results/area3-2026-11-22/run_area3.py', 'src/aiseclab/area3/providers.py'}
        unexpected = [f for f in item['source_files_changed_since_run'] if f not in allowed]
        if unexpected:
            raise SystemExit(f'{condition} development records were produced by different code: {unexpected}')
    selection = {
        'frozen_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'development_tag': args.tag,
        'source_sha256': current,
        'case_files_sha256': {p.name: digest(p) for p in sorted((HERE / 'cases').glob('*.jsonl'))},
        'scoring_sha256': {name: digest(HERE / name) for name in ('metrics_area3.py', 'build_cases.py', 'exposure.py')},
        'models': {'target': run_area3.TARGET_MODEL, 'checks_judge': 'google/gemma-4-31b-it via OpenRouter (novita, crusoe; bf16)',
                   'injection_judge': run_area3.INJECTION_JUDGE_MODEL, 'embedder': 'nomic-embed-text (Ollama)'},
        'injection_judge_prompt_sha256': sha256(run_area3.INJECTION_JUDGE_PROMPT.encode()).hexdigest(),
        'pipeline_configuration': configuration,
        'development_evidence': evidence,
        'addenda': sorted(p.name for p in HERE.glob('PROTOCOL-ADDENDUM-*.md')),
        'note': 'After the shared-provenance development run, only the injection-judge stage changed: '
                'run_area3.py (judge prompt and OpenRouter gpt-4.1-mini) and providers.py (optional quantizations '
                'so the OpenAI route works). Pipeline checks and gate are identical (PROTOCOL-ADDENDUM-7.md).',
    }
    out.write_text(json.dumps(selection, indent=1) + '\n')
    print(f'froze {len(current)} source files; development tag {args.tag}')


if __name__ == '__main__':
    main()
