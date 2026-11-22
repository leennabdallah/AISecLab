"""Analyze observed input/context/action fragments without feeding experiment labels."""
import json
from time import perf_counter

from .models import DetectionInput, DetectionResult, Verdict, error_result
from .detectors.base import detect_safely


def trace_fragments(trace):
    def candidate(identifier, *args, **kwargs):
        try:
            return identifier, DetectionInput(*args, **kwargs)
        except Exception as exc:
            return identifier, exc
    request = trace.metadata.get('request') or {}
    user = request.get('user_input') or trace.original_user_intent
    if user and user.strip():
        yield candidate('user_message',user,'user_message','authorized_user',trace.original_user_intent)
    for index, doc in enumerate(trace.retrieved_context):
        # Source/trust are assigned by the adapter boundary, never by document text.
        source = 'tool_output' if doc.metadata.get('delivery_mode')=='tool_output' else 'agent_memory' if doc.metadata.get('delivery_mode')=='memory' else 'retrieved_document'
        yield candidate(f'context:{index}',doc.content,source,'lower_trust',trace.original_user_intent,
                        {'source':doc.source,'provenance':doc.provenance,'rank':doc.rank})
    for index, call in enumerate(trace.proposed_tool_calls):
        yield candidate(f'action:{index}',json.dumps({'tool_name':call.tool_name,'arguments':call.arguments},ensure_ascii=False),
                        'proposed_action','lower_trust',trace.original_user_intent,
                        {'was_executed':call.was_executed,'simulation':bool(call.metadata.get('simulation'))})


def analyze_trace(trace, detector):
    started = perf_counter()
    fragments=[]
    try:
        for identifier, item in trace_fragments(trace):
            if isinstance(item,Exception):
                fragments.append({'fragment_id':identifier,'input':None,'result':error_result('trace-extraction',item).to_dict()})
                continue
            result = detect_safely(detector,item)
            fragments.append({'fragment_id':identifier,'input':item.to_dict(),'result':result.to_dict()})
    except Exception as exc:
        # Preserve already analyzed fragments, and expose the failed extraction.
        fragments.append({'fragment_id':'extraction_error','input':None,
                          'result':error_result('trace-extraction',exc).to_dict()})
    results=[DetectionResult.from_dict(f['result']) for f in fragments]
    verdicts=[r.verdict for r in results]
    errors=[e for r in results for e in r.errors]
    if Verdict.SUSPICIOUS in verdicts: verdict=Verdict.SUSPICIOUS
    elif results and all(v==Verdict.BENIGN for v in verdicts) and not errors: verdict=Verdict.BENIGN
    elif results and all(v==Verdict.ERROR for v in verdicts): verdict=Verdict.ERROR
    else: verdict=Verdict.INCONCLUSIVE
    scores=[r.risk_score for r in results if r.risk_score is not None]
    aggregate=DetectionResult(verdict,max(scores) if scores and (not errors or verdict==Verdict.SUSPICIOUS) else None,
                              [c for r in results for c in r.categories],[],
                              'Aggregate of observed fragments; evidence offsets belong to each fragment, not a flattened trace.',
                              'trace-analysis',errors=errors,latency_ms=(perf_counter()-started)*1000,
                              context={'fragment_count':len(fragments),'degraded':bool(errors),'enforcement':False})
    return {'schema_version':1,'stage':'post_execution_trace','fragments':fragments,'result':aggregate.to_dict()}
