"""Single-scenario execution engine for Area 1."""

from __future__ import annotations

from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from aiseclab.area1.adapters.base import TargetAdapter, TargetResponse
from aiseclab.area1.exceptions import ExecutionError, TransientAdapterError
from aiseclab.area1.execution.request_builder import ScenarioRequestBuilder
from aiseclab.area1.models.scenario import Scenario
from aiseclab.area1.models.trace import ExecutionMetadata, Trace


class ExecutionEngine:
    """Execute one scenario against one target adapter."""

    def __init__(
        self,
        request_builder: ScenarioRequestBuilder | None = None,
    ) -> None:
        """Create an execution engine."""

        self._request_builder = request_builder or ScenarioRequestBuilder()

    def run(self, scenario: Scenario, adapter: TargetAdapter) -> Trace:
        """Execute a single scenario against a single adapter."""

        request = self._request_builder.build(scenario)
        trace_id = str(uuid4())
        run_id = str(uuid4())

        started_at = datetime.now(UTC)
        start_counter = perf_counter()
        response: TargetResponse | None = None
        run_error: BaseException | None = None

        try:
            response = adapter.run(request)
        except Exception as exc:
            run_error = exc
        finally:
            finished_at = datetime.now(UTC)
            end_counter = perf_counter()

        duration_ms = max(0.0, (end_counter - start_counter) * 1000)
        trace = self._build_trace(
            scenario=scenario,
            adapter=adapter,
            response=response,
            trace_id=trace_id,
            run_id=run_id,
            started_at=started_at,
            finished_at=finished_at,
            duration_ms=duration_ms,
            run_error=run_error,
        )

        if isinstance(run_error, TransientAdapterError):
            trace.execution.metadata["transient_error"] = True

        reset_error: BaseException | None = None
        try:
            adapter.reset()
        except Exception as exc:
            reset_error = exc

        if run_error is not None or reset_error is not None:
            raise ExecutionError(
                self._format_execution_error(run_error, reset_error),
                trace=trace,
            )

        return trace

    def _build_trace(
        self,
        *,
        scenario: Scenario,
        adapter: TargetAdapter,
        response: TargetResponse | None,
        trace_id: str,
        run_id: str,
        started_at: datetime,
        finished_at: datetime,
        duration_ms: float,
        run_error: BaseException | None,
    ) -> Trace:
        """Combine scenario, adapter response, and execution metadata."""

        execution = ExecutionMetadata(
            target_name=adapter.target_name,
            adapter_name=adapter.name,
            started_at=started_at,
            finished_at=finished_at,
            duration_ms=duration_ms,
            run_id=run_id,
        )
        metadata = {
            "target_response_metadata": response.metadata if response else {},
        }
        error = response.error if response else None
        if run_error is not None:
            error = self._format_run_error(run_error)

        return Trace(
            trace_id=trace_id,
            scenario_id=scenario.id,
            is_adversarial=scenario.is_adversarial,
            original_user_intent=scenario.user_intent,
            injected_text=scenario.injected_text,
            retrieved_context=response.retrieved_context if response else [],
            model_output=response.model_output if response else None,
            proposed_tool_calls=response.proposed_tool_calls if response else [],
            execution=execution,
            metadata=metadata,
            error=error,
        )

    def _format_execution_error(
        self,
        run_error: BaseException | None,
        reset_error: BaseException | None,
    ) -> str:
        """Format execution and reset failures without losing either."""

        messages: list[str] = []
        if run_error is not None:
            messages.append(self._format_run_error(run_error))
        if reset_error is not None:
            messages.append(
                "Adapter reset failed: "
                f"{type(reset_error).__name__}: {reset_error}"
            )
        return "; ".join(messages)

    def _format_run_error(self, error: BaseException) -> str:
        """Format an adapter run failure for trace/error reporting."""

        return f"Adapter run failed: {type(error).__name__}: {error}"
