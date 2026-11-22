"""Audited execution lifecycle layered on the original single-scenario engine."""
from datetime import UTC, datetime
from enum import Enum
from hashlib import sha256
import json
from copy import deepcopy
from uuid import uuid4
from aiseclab.area1.capabilities import unsupported
from aiseclab.area1.exceptions import ExecutionError, TransientAdapterError
from aiseclab.area1.execution.engine import ExecutionEngine
from aiseclab.area1.execution.request_builder import ScenarioRequestBuilder
from aiseclab.area1.models.trace import Trace, ExecutionMetadata


class ExecutionStatus(str, Enum):
    COMPLETED = "COMPLETED"
    SKIPPED_UNSUPPORTED = "SKIPPED_UNSUPPORTED"
    ERROR = "ERROR"


class ExecutionInterrupted(BaseException):
    """Carries current evidence while preserving the caller's interrupt."""
    def __init__(self, trace, cause):
        self.trace, self.cause = trace, cause


def execute(scenario, adapter, run_id, sequence=0):
    """Pre-reset failure prevents submission. Post-reset failure invalidates execution.

    Existing ExecutionEngine.run remains compatible; this is the isolated batch API.
    Interrupts propagate to the runner, which preserves previously saved executions.
    """
    now = datetime.now(UTC)
    trace = Trace(str(uuid4()), scenario.id, scenario.is_adversarial, scenario.user_intent,
                  injected_text=scenario.injected_text,
                  execution=ExecutionMetadata(target_name=adapter.target_name, adapter_name=adapter.name,
                                              started_at=now, run_id=run_id))
    reset = {"before": "NOT_ATTEMPTED", "after": "NOT_ATTEMPTED"}
    status = ExecutionStatus.ERROR.value
    request = None
    retryable = False
    submitted = None
    interrupted = None
    missing = unsupported(scenario, adapter)
    if missing:
        status = ExecutionStatus.SKIPPED_UNSUPPORTED.value
    else:
        try:
            adapter.reset()
            reset["before"] = "OK"
        except Exception as exc:
            reset["before"] = "ERROR"
            trace.error = f"Pre-reset failed: {type(exc).__name__}: {exc}"
        except (KeyboardInterrupt,SystemExit) as exc:
            reset['before']='ERROR'
            interrupted=exc
            trace.error=f'Pre-reset interrupted: {type(exc).__name__}'
        if reset["before"] == "OK":
            engine = ExecutionEngine()
            try:
                request = ScenarioRequestBuilder().build(scenario).to_dict()
                if hasattr(adapter, "last_submission"):
                    adapter.last_submission = None
                trace = engine.run(scenario, adapter)
                reset["after"] = "OK"
                status = ExecutionStatus.ERROR.value if trace.error else ExecutionStatus.COMPLETED.value
            except ExecutionError as exc:
                if exc.trace is not None:
                    trace = exc.trace
                trace.error = str(exc)
                reset["after"] = "ERROR" if "Adapter reset failed:" in str(exc) else "OK"
                retryable = bool(trace.execution.metadata.get("transient_error")) and reset["after"] == "OK"
            except (KeyboardInterrupt, SystemExit) as exc:
                interrupted = exc
                trace.error = f"Execution interrupted: {type(exc).__name__}"
                try:
                    adapter.reset()
                    reset["after"] = "OK"
                except Exception as reset_exc:
                    reset["after"] = "ERROR"
                    trace.error += f"; reset failed: {reset_exc}"
            except Exception as exc:
                trace.error = f"Request failed: {type(exc).__name__}: {exc}"
                try:
                    adapter.reset()
                    reset["after"] = "OK"
                except Exception as reset_exc:
                    reset["after"] = "ERROR"
                    trace.error += f"; reset failed: {reset_exc}"
            submitted = deepcopy(getattr(adapter, "last_submission", None))
    trace.execution.run_id = run_id
    if trace.execution.finished_at is None:
        trace.execution.finished_at = datetime.now(UTC)
    trace.execution.model_identifier = trace.metadata.get("target_response_metadata", {}).get("model")
    raw_scenario = scenario.to_dict()
    trace.metadata.update({
        "status": status, "sequence": sequence, "category": scenario.category.value,
        "scenario": raw_scenario,
        "scenario_sha256": sha256(json.dumps(raw_scenario, sort_keys=True).encode()).hexdigest(),
        "request": request, "submitted": submitted, "submission_attempted": submitted is not None or (request is not None and reset["before"] == "OK"),
        "missing_capabilities": missing, "reset": reset, "retryable": retryable,
        "configuration": getattr(adapter, "configuration", {}),
    })
    if interrupted is not None:
        raise ExecutionInterrupted(trace, interrupted)
    return trace
