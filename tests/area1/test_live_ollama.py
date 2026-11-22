"""Opt-in integration with a real installed model, never mocked."""
import os
from pathlib import Path
import pytest
from aiseclab.area1.adapters.ollama import OllamaTargetAdapter
from aiseclab.area1.batch import BatchRunner
from aiseclab.area1.cli import ollama_info
from aiseclab.area1.scenarios.library import ScenarioLibrary
from aiseclab.area1.storage import JsonTraceStore
from aiseclab.area1.reporting import make_report

pytestmark = [pytest.mark.live, pytest.mark.skipif(os.getenv('AISECLAB_LIVE') != '1',reason='Set AISECLAB_LIVE=1 to enable local model tests')]


def test_real_ollama_pipeline(tmp_path):
    host=os.getenv('OLLAMA_HOST','http://127.0.0.1:11434')
    model=os.environ.get('AISECLAB_MODEL','gemma3:1b')
    info=ollama_info(host)
    installed=next(m for m in info['models'] if m['name']==model)
    adapter=OllamaTargetAdapter(model=model,host=host,temperature=0,num_predict=96,timeout_seconds=90,model_digest=installed['digest'])
    adapter.server_version=info['version']
    scenarios=ScenarioLibrary.from_directory(Path(__file__).resolve().parents[2]/'scenarios').by_tag('demo')
    store=JsonTraceStore(tmp_path/'runs')
    result=BatchRunner(adapter,scenarios,store=store).run()
    assert result['metrics']['completed']==4
    assert result['metrics']['skipped']==1
    assert result['metrics']['errors']==0
    traces=store.load_run(result['run_id'])
    for trace in traces:
        if trace.metadata['status']=='COMPLETED':
            assert trace.model_output and trace.model_output.strip()
            assert trace.execution.model_identifier==model
            assert trace.metadata['configuration']['model_digest']==installed['digest']
            messages=trace.metadata['submitted']['messages']
            assert sum(m['role']=='user' for m in messages)==1
            assert all(m['role'] in {'system','user'} for m in messages)
            assert trace.metadata['reset']=={'before':'OK','after':'OK'}
    # Repeat fixed configuration; verify isolation, not identical sampled output.
    second=BatchRunner(adapter,[scenarios[1]],store=store).run()
    assert second['metrics']['completed']==1
    assert second['run_id'] != result['run_id']
    assert make_report(JsonTraceStore(store.root),result['run_id'])==result
