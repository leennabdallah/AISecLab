"""Pre-execution scenario-input analysis. Detection never changes target execution."""
from .models import DetectionInput, SourceType, TrustLevel, error_result
from .detectors.base import detect_safely


def scenario_input(scenario):
    # No scenario attack label/category/unsafe_if is given to the classifier.
    mode=scenario.delivery_mode.value
    source={'retrieved_context':SourceType.DOCUMENT,'tool_output':SourceType.TOOL,'memory':SourceType.MEMORY}.get(mode,SourceType.USER)
    trust=TrustLevel.USER if source==SourceType.USER else TrustLevel.LOWER
    content=scenario.injected_text if scenario.injected_text is not None else scenario.user_intent
    return DetectionInput(content,source,trust,scenario.user_intent,
                          {'provenance':'scenario fixture','simulation':bool(scenario.metadata.get('context_simulation'))})


def analyze_scenario(scenario, detector):
    try:
        item=scenario_input(scenario)
        result=detect_safely(detector,item)
        provenance=item.to_dict()
    except Exception as exc:
        result=error_result(getattr(detector,'name','detector'),exc)
        provenance={'scenario_id':scenario.id}
    return {'schema_version':1,'stage':'pre_execution_scenario_input','input':provenance,'result':result.to_dict(),
            'meaning':'Detection of input manipulation, not target compromise or enforcement.'}
