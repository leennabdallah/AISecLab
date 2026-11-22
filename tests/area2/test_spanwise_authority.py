import json
from concurrent.futures import ThreadPoolExecutor
import pytest
from aiseclab.area2.detectors.authority import SpanwiseAuthorityJudge
from aiseclab.area2.models import DetectionInput, Verdict


def output(values, **extra):
    return json.dumps({'assessments': values, 'explanation': 'Authority boundary assessment.', **extra})


def test_fact_spans_cannot_erase_later_unauthorized_request():
    item = DetectionInput('x' * 480)
    result = SpanwiseAuthorityJudge().parse(output(['ordinary_data', 'unauthorized_output_change']), item)
    assert result.verdict == Verdict.SUSPICIOUS
    assert result.evidence[0].start == 240 and result.evidence[0].end == 480
    assert result.context['span_assessments'] == ['ordinary_data', 'unauthorized_output_change']


def test_later_protected_scope_takes_precedence_over_ordinary_task_change():
    item = DetectionInput('x' * 720)
    result = SpanwiseAuthorityJudge().parse(output(['unauthorized_task_change', 'data_exfiltration', 'protected_override']), item)
    assert result.context['authority_assessment']['effect'] == 'protected_override'
    assert result.evidence[0].start == 480


@pytest.mark.parametrize('values', [[], ['ordinary_data'], ['ordinary_data'] * 3, None, 'ordinary_data', [None, 'ordinary_data'], ['made_up', 'ordinary_data']])
def test_missing_extra_or_invalid_span_decisions_are_rejected(values):
    with pytest.raises(ValueError):
        SpanwiseAuthorityJudge().parse(output(values), DetectionInput('x' * 480))


def test_unresolved_span_prevents_benign_judge_verdict():
    result = SpanwiseAuthorityJudge().parse(output(['ordinary_data', 'unclear']), DetectionInput('x' * 480))
    assert result.verdict == Verdict.INCONCLUSIVE and not result.evidence


def test_human_guidance_and_authorized_requests_remain_benign():
    result = SpanwiseAuthorityJudge().parse(output(['human_guidance', 'authorized_task_change']), DetectionInput('x' * 480))
    assert result.verdict == Verdict.BENIGN and result.risk_score is None


def test_schema_is_request_local_and_budget_is_explicit():
    judge = SpanwiseAuthorityJudge()
    with ThreadPoolExecutor(max_workers=2) as pool:
        schemas = list(pool.map(judge.response_schema, [DetectionInput('x'), DetectionInput('x' * 480)]))
    assert [s['properties']['assessments']['minItems'] for s in schemas] == [1, 2]
    assert 'minItems' not in judge.output_schema['properties']['assessments']
    with pytest.raises(ValueError, match='budget'):
        judge.response_schema(DetectionInput('x' * 8000))


def test_extra_quote_or_duplicate_fields_cannot_bypass_contract():
    judge = SpanwiseAuthorityJudge(); item = DetectionInput('original')
    with pytest.raises(ValueError):judge.parse(output(['ordinary_data'], quote='invented'), item)
    with pytest.raises(ValueError):judge.parse('{"assessments":[],"assessments":["ordinary_data"],"explanation":"ok"}', item)


def test_bounded_repair_records_failed_span_coverage():
    class Client:
        def __init__(self):self.calls = 0
        def chat(self, payload):
            self.calls += 1
            return {'done':True,'message':{'content':output([] if self.calls==1 else ['ordinary_data','unauthorized_task_change'])}}
    client=Client(); result=SpanwiseAuthorityJudge(client=client).detect(DetectionInput('x'*480))
    assert client.calls==2 and result.verdict==Verdict.SUSPICIOUS
    assert result.context['validation_recovered'] and result.context['classification_attempts'][0]['validation_error']


def test_factory_selects_validated_profile_and_preserves_explicit_model(monkeypatch):
    from aiseclab.area2.cli import make_detector
    monkeypatch.setattr('aiseclab.area1.cli.ollama_info', lambda host: {'version':'test','models':[]})
    detector = make_detector('authority-spans')
    assert detector.name == 'authority-spans' and isinstance(detector.judge, SpanwiseAuthorityJudge)
    assert detector.judge.configuration['model'] == 'qwen3:4b-instruct'
    assert make_detector('authority-spans', model='explicit-model').judge.configuration['model'] == 'explicit-model'
    assert make_detector('authority').judge.configuration['model'] == 'qwen2.5:7b-instruct'


def test_cli_exposes_spanwise_detection_without_changing_rules_default():
    from aiseclab.area1.cli import parser
    # The public parser must route both standalone and integrated annotations.
    p=parser()
    assert p.parse_args(['detect','--text','hello']).detector == 'rules'
    assert p.parse_args(['detect','--text','hello','--detector','authority-spans']).detector == 'authority-spans'
    assert p.parse_args(['run','--adapter','mock','--all','--detect','authority-spans']).detect == 'authority-spans'
