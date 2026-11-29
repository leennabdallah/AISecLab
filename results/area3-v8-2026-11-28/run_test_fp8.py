"""Finish the v8 test with the Gemma judge on OpenRouter's DeepInfra fp8 host (addendum 6). Same
run_v8.run_cases call in chunks of 10, models unloaded between chunks. The frozen checks are kept: every
source hash must equal SELECTION-v8.json and the pipeline configuration must equal it except the judge
routing fields (order / quantizations), which are the disclosed change."""
import copy
import json

import run_v8 as v
import run_v7
import run_area3 as frozen
from aiseclab.area3 import providers
from run_test_chunked import unload

_init = providers.OpenRouterChatClient.__init__


def pinned(self, model=providers.DEFAULT_MODEL, **kw):
    if model == providers.DEFAULT_MODEL:
        kw.update(providers=('deepinfra',), quantizations=('fp8',))
    _init(self, model, **kw)


providers.OpenRouterChatClient.__init__ = pinned


def strip_routing(config):
    config = copy.deepcopy(json.loads(json.dumps(config)))

    def walk(o):
        if isinstance(o, dict):
            if o.get('openrouter_model') == providers.DEFAULT_MODEL:
                o.pop('routing', None)
            for x in o.values():
                walk(x)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    walk(config)
    return config


def check_v6(pipe):
    sel = v.read(v.V6 / 'SELECTION.json')
    if frozen.source_hashes() != sel['source_sha256'] or strip_routing(pipe.configuration) != strip_routing(sel['pipeline_configuration']):
        raise SystemExit('v6 sources or configuration (beyond judge routing) differ; refusing to run')


run_v7.check_v6 = check_v6
sel = v.read(v.SELECTION)
if v.hashes() != sel['source_sha256']:
    raise SystemExit('v8 sources differ from SELECTION-v8.json; refusing to run')
emb = frozen.embedder()
_, _, probe = v.build(v.v8_index('nq', emb), 'nq')
if strip_routing(probe.configuration) != strip_routing(sel['pipeline_configuration']):
    raise SystemExit('v8 configuration differs from SELECTION-v8.json beyond judge routing; refusing to run')
cases = [json.loads(l) for l in open(v.HERE / 'cases' / 'test.jsonl')]
for start in range(0, len(cases), 10):
    v.run_cases(cases[start:start + 10], v.HERE / 'runs' / 'test', 'test', lambda case, e: v.v8_index(case['dataset'], e),
                full=True, frozen_v8=False)
    unload()
print('fp8 continuation done', flush=True)
