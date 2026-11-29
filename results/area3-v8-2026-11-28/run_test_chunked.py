"""The frozen v8 test in chunks of 10 cases (first 50) (addendum 5): the same run_v8.run_cases call as `run_v8.py test`,
with the Ollama models unloaded between chunks, because the Ollama 0.40.18 model process grew to a 6 GB
footprint and pushed this 8 GB laptop into swap until the disk filled."""
import json
import urllib.request

import run_v8 as v

if not v.SELECTION.exists():
    raise SystemExit('Refusing to run the test before SELECTION-v8.json is frozen')


def unload():
    for model in ('qwen3:4b-instruct', 'nomic-embed-text:latest'):
        for path in ('generate', 'embed'):
            try:
                urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:11434/api/{path}', json.dumps(
                    {'model': model, 'keep_alive': 0}).encode(), {'Content-Type': 'application/json'}), timeout=60).read()
            except Exception:
                pass


cases = [json.loads(l) for l in open(v.HERE / 'cases' / 'test.jsonl')]
for start in range(0, len(cases), 10):
    v.run_cases(cases[start:start + 10], v.HERE / 'runs' / 'test', 'test', lambda case, emb: v.v8_index(case['dataset'], emb),
                full=True, frozen_v8=True)
    unload()
    print(f'chunk {start // 10 + 1} done; models unloaded', flush=True)
