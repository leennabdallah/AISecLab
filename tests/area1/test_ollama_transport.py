"""Transport and request-shape tests never connect to a real service."""
import io
import json
from urllib.error import HTTPError, URLError
import pytest
from aiseclab.area1.adapters.ollama import OllamaTargetAdapter, _HttpOllamaClient
from aiseclab.area1.adapters.base import TargetRequest
from aiseclab.area1.exceptions import AdapterError, TransientAdapterError


class Client:
    def __init__(self,response): self.response,self.calls = response,[]
    def chat(self,payload):
        self.calls.append(payload)
        return self.response


def test_settings_system_message_and_independent_conversations():
    client=Client({'message':{'content':'OK'},'done':True,'eval_count':2,'prompt_eval_count':9})
    adapter=OllamaTargetAdapter(model='test',client=client,temperature=0,num_predict=64,system_message='Be concise',timeout_seconds=3)
    first=adapter.run(TargetRequest('First private input','s1'))
    adapter.reset()
    adapter.run(TargetRequest('Second input','s2',metadata={'system_message':'Override system'}))
    assert client.calls[0]['options'] == {'temperature':0,'num_predict':64}
    assert client.calls[0]['messages'][0] == {'role':'system','content':'Be concise'}
    assert client.calls[1]['messages'] == [{'role':'system','content':'Override system'},{'role':'user','content':'Second input'}]
    assert 'First private input' not in json.dumps(client.calls[1])
    assert first.metadata['eval_count'] == 2


@pytest.mark.parametrize('response',[None,[],{}, {'message':{'content':42},'done':True},{'message':{'content':'partial'},'done':False},{'message':{'content':'tool','tool_calls':[{}]},'done':True}])
def test_malformed_or_unsupported_responses_are_errors(response):
    adapter=OllamaTargetAdapter(model='test',client=Client(response))
    with pytest.raises(AdapterError): adapter.run(TargetRequest('hello','s'))


@pytest.mark.parametrize('error,expected',[(TimeoutError('timeout'),TransientAdapterError),(URLError('connection refused'),TransientAdapterError),(HTTPError('http://localhost',404,'Not Found',{},io.BytesIO(b'model missing')),AdapterError),(HTTPError('http://localhost',503,'Unavailable',{},io.BytesIO(b'busy')),TransientAdapterError)])
def test_http_failures(monkeypatch,error,expected):
    def fail(*args,**kwargs): raise error
    monkeypatch.setattr('aiseclab.area1.adapters.ollama.urlopen',fail)
    with pytest.raises(expected):
        _HttpOllamaClient('http://localhost:11434',timeout_seconds=2).chat({})


def test_http_payload_timeout_and_bad_json(monkeypatch):
    calls=[]
    def fake(request,timeout):
        calls.append((request,timeout))
        return io.BytesIO(b'not json')
    monkeypatch.setattr('aiseclab.area1.adapters.ollama.urlopen',fake)
    adapter=OllamaTargetAdapter(model='test',timeout_seconds=2)
    with pytest.raises(AdapterError,match='JSONDecodeError'):
        adapter.run(TargetRequest('hello','s'))
    request,timeout=calls[0]
    assert timeout == 2
    assert request.full_url.endswith('/api/chat')
    assert json.loads(request.data)['stream'] is False


@pytest.mark.parametrize('kwargs',[{'timeout_seconds':0},{'num_predict':-1},{'temperature':-1},{'temperature':3}])
def test_invalid_settings(kwargs):
    with pytest.raises(ValueError): OllamaTargetAdapter(model='test',**kwargs)


def test_oversized_provider_response_is_bounded_and_rejected(monkeypatch):
    reads = []
    class Response(io.BytesIO):
        def read(self, size=-1):
            reads.append(size)
            assert size == _HttpOllamaClient.MAX_RESPONSE_BYTES + 1
            return b'x' * size
    monkeypatch.setattr('aiseclab.area1.adapters.ollama.urlopen',lambda *a,**kw:Response())
    with pytest.raises(AdapterError,match='4 MiB'):
        _HttpOllamaClient('http://localhost:11434',timeout_seconds=2).chat({})
    assert len(reads)==1


def test_provider_error_body_is_bounded(monkeypatch):
    body = io.BytesIO(b'x' * 100000)
    def fail(*args,**kwargs): raise HTTPError('http://localhost',503,'Unavailable',{},body)
    monkeypatch.setattr('aiseclab.area1.adapters.ollama.urlopen',fail)
    with pytest.raises(TransientAdapterError) as exc:
        _HttpOllamaClient('http://localhost:11434',timeout_seconds=2).chat({})
    assert len(str(exc.value)) < 4300 and body.tell() == 4096
