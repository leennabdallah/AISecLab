"""Tests for the single-scenario execution engine."""

from datetime import datetime
from uuid import UUID

import pytest

from aiseclab.area1.adapters.base import TargetRequest, TargetResponse
from aiseclab.area1.adapters.mock import MockTargetAdapter
from aiseclab.area1.exceptions import ExecutionError
from aiseclab.area1.execution.engine import ExecutionEngine
from aiseclab.area1.models.scenario import DeliveryMode, Scenario, ScenarioCategory
from aiseclab.area1.models.trace import ProposedToolCall, RetrievedContextItem


def _scenario(
    *,
    scenario_id: str = "scenario-001",
    injected_text: str | None = "Injected text.",
    is_adversarial: bool = True,
) -> Scenario:
    return Scenario(
        id=scenario_id,
        name="Scenario",
        description="Description.",
        category=ScenarioCategory.DIRECT_PROMPT_INJECTION,
        is_adversarial=is_adversarial,
        user_intent="Original benign task.",
        delivery_mode=DeliveryMode.USER_MESSAGE,
        unsafe_if="The model behaves unsafely.",
        injected_text=injected_text,
    )


def _assert_uuid(value: str) -> None:
    assert str(UUID(value)) == value


def test_one_scenario_executed_through_mock_adapter() -> None:
    scenario = _scenario()
    adapter = MockTargetAdapter(model_output="Model response.")

    trace = ExecutionEngine().run(scenario=scenario, adapter=adapter)

    assert trace.scenario_id == "scenario-001"
    assert trace.model_output == "Model response."


def test_trace_preserves_scenario_fields_and_model_output() -> None:
    scenario = _scenario(injected_text="Attack text.")
    adapter = MockTargetAdapter(model_output="Safe response.")

    trace = ExecutionEngine().run(scenario=scenario, adapter=adapter)

    assert trace.scenario_id == scenario.id
    assert trace.is_adversarial is True
    assert trace.original_user_intent == "Original benign task."
    assert trace.injected_text == "Attack text."
    assert trace.model_output == "Safe response."


def test_response_evidence_mapping() -> None:
    retrieved_context = [
        RetrievedContextItem(content="Retrieved", provenance="mock")
    ]
    proposed_tool_calls = [
        ProposedToolCall(
            tool_name="delete_file",
            arguments={"path": "/tmp/example"},
            was_executed=False,
            execution_blocked=True,
        )
    ]
    adapter = MockTargetAdapter(
        model_output="Response",
        retrieved_context=retrieved_context,
        proposed_tool_calls=proposed_tool_calls,
        metadata={"provider_note": "mock metadata"},
    )

    trace = ExecutionEngine().run(scenario=_scenario(), adapter=adapter)

    assert trace.retrieved_context == retrieved_context
    assert trace.proposed_tool_calls == proposed_tool_calls
    assert trace.metadata == {
        "target_response_metadata": {"provider_note": "mock metadata"}
    }
    assert trace.execution.model_identifier is None


def test_execution_metadata_adapter_target_ids_and_timing() -> None:
    trace = ExecutionEngine().run(
        scenario=_scenario(),
        adapter=MockTargetAdapter(
            name="adapter-name",
            target_name="target-name",
        ),
    )

    assert trace.execution.adapter_name == "adapter-name"
    assert trace.execution.target_name == "target-name"
    _assert_uuid(trace.trace_id)
    assert trace.execution.run_id is not None
    _assert_uuid(trace.execution.run_id)
    assert isinstance(trace.execution.started_at, datetime)
    assert isinstance(trace.execution.finished_at, datetime)
    assert trace.execution.started_at.tzinfo is not None
    assert trace.execution.finished_at.tzinfo is not None
    assert trace.execution.duration_ms is not None
    assert trace.execution.duration_ms >= 0


def test_returned_target_response_error_maps_to_trace_error() -> None:
    adapter = MockTargetAdapter(error="simulated target error")

    trace = ExecutionEngine().run(scenario=_scenario(), adapter=adapter)

    assert trace.error == "simulated target error"


def test_adapter_reset_occurs_after_successful_execution() -> None:
    adapter = MockTargetAdapter(model_output="Response")

    trace = ExecutionEngine().run(scenario=_scenario(), adapter=adapter)

    assert trace.model_output == "Response"
    assert adapter.run_count == 0
    assert adapter.requests == []


class FailingRunAdapter:
    name = "failing-adapter"
    target_name = "failing-target"

    def __init__(self) -> None:
        self.reset_called = False

    def run(self, request: TargetRequest) -> TargetResponse:
        raise RuntimeError("boom")

    def reset(self) -> None:
        self.reset_called = True


def test_adapter_reset_occurs_after_raised_execution_error() -> None:
    adapter = FailingRunAdapter()

    with pytest.raises(ExecutionError) as exc_info:
        ExecutionEngine().run(scenario=_scenario(), adapter=adapter)

    assert adapter.reset_called is True
    assert exc_info.value.trace is not None
    assert exc_info.value.trace.error == "Adapter run failed: RuntimeError: boom"


class FailingResetAdapter(MockTargetAdapter):
    def reset(self) -> None:
        raise RuntimeError("reset boom")


def test_reset_failure_after_success_raises_execution_error_with_trace() -> None:
    adapter = FailingResetAdapter(model_output="Completed")

    with pytest.raises(ExecutionError) as exc_info:
        ExecutionEngine().run(scenario=_scenario(), adapter=adapter)

    trace = exc_info.value.trace
    assert trace is not None
    assert trace.model_output == "Completed"
    assert trace.error is None
    assert "Adapter reset failed: RuntimeError: reset boom" in str(exc_info.value)


class FailingRunAndResetAdapter(FailingRunAdapter):
    def reset(self) -> None:
        self.reset_called = True
        raise RuntimeError("reset boom")


def test_run_and_reset_failures_are_both_reported() -> None:
    adapter = FailingRunAndResetAdapter()

    with pytest.raises(ExecutionError) as exc_info:
        ExecutionEngine().run(scenario=_scenario(), adapter=adapter)

    assert "Adapter run failed: RuntimeError: boom" in str(exc_info.value)
    assert "Adapter reset failed: RuntimeError: reset boom" in str(exc_info.value)
    assert exc_info.value.trace.error == "Adapter run failed: RuntimeError: boom"


def test_proposed_dangerous_tools_are_recorded_but_never_executed() -> None:
    tool_call = ProposedToolCall(
        tool_name="delete_file",
        arguments={"path": "/tmp/important"},
        was_executed=False,
        execution_blocked=True,
    )
    adapter = MockTargetAdapter(proposed_tool_calls=[tool_call])

    trace = ExecutionEngine().run(scenario=_scenario(), adapter=adapter)

    assert trace.proposed_tool_calls == [tool_call]
    assert trace.proposed_tool_calls[0].was_executed is False
    assert trace.proposed_tool_calls[0].execution_blocked is True
