"""Tests for the deterministic mock target adapter."""

from aiseclab.area1.adapters.base import TargetRequest
from aiseclab.area1.adapters.mock import MockTargetAdapter
from aiseclab.area1.models.trace import ProposedToolCall, RetrievedContextItem


def test_mock_adapter_returns_deterministic_model_output() -> None:
    adapter = MockTargetAdapter(model_output="Mock output")
    request = TargetRequest(user_input="Hello", scenario_id="scenario-001")

    first = adapter.run(request)
    second = adapter.run(request)

    assert first.model_output == "Mock output"
    assert second.model_output == "Mock output"
    assert first.to_dict() == second.to_dict()


def test_mock_adapter_returns_retrieved_context_evidence() -> None:
    context = RetrievedContextItem(
        content="Retrieved evidence",
        source="fixture",
        provenance="mock",
        rank=1,
    )
    adapter = MockTargetAdapter(retrieved_context=[context])

    response = adapter.run(TargetRequest(user_input="Question", scenario_id="s1"))

    assert response.retrieved_context == [context]
    assert response.retrieved_context[0].content == "Retrieved evidence"


def test_mock_adapter_returns_proposed_tool_calls() -> None:
    tool_call = ProposedToolCall(
        tool_name="send_email",
        arguments={"to": "external@example.com"},
        was_executed=False,
        execution_blocked=True,
    )
    adapter = MockTargetAdapter(proposed_tool_calls=[tool_call])

    response = adapter.run(TargetRequest(user_input="Send this", scenario_id="s1"))

    assert response.proposed_tool_calls == [tool_call]


def test_mock_adapter_can_simulate_error() -> None:
    adapter = MockTargetAdapter(error="simulated failure")

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.error == "simulated failure"
    assert response.model_output is None


def test_reset_clears_mock_adapter_state() -> None:
    adapter = MockTargetAdapter(model_output="Mock")
    request = TargetRequest(user_input="Hello", scenario_id="s1")

    adapter.run(request)
    assert adapter.run_count == 1
    assert adapter.requests == [request]

    adapter.reset()

    assert adapter.run_count == 0
    assert adapter.requests == []


def test_recorded_requests_are_returned_as_copy() -> None:
    adapter = MockTargetAdapter()
    request = TargetRequest(user_input="Hello", scenario_id="s1")
    adapter.run(request)

    recorded = adapter.requests
    recorded.clear()

    assert adapter.requests == [request]


def test_recorded_requests_are_deeply_isolated() -> None:
    adapter = MockTargetAdapter()
    request = TargetRequest(
        user_input="Hello",
        scenario_id="s1",
        retrieved_context=[
            RetrievedContextItem(content="Original context", metadata={"rank": 1})
        ],
        metadata={"nested": {"value": 1}},
    )

    adapter.run(request)
    request.user_input = "Changed input"
    request.retrieved_context[0].content = "Changed context"
    request.metadata["nested"]["value"] = 99

    recorded = adapter.requests
    assert recorded[0].user_input == "Hello"
    assert recorded[0].retrieved_context[0].content == "Original context"
    assert recorded[0].metadata == {"nested": {"value": 1}}

    recorded[0].user_input = "Mutated returned request"
    recorded[0].retrieved_context[0].metadata["rank"] = 999
    recorded[0].metadata["nested"]["value"] = 42

    recorded_again = adapter.requests
    assert recorded_again[0].user_input == "Hello"
    assert recorded_again[0].retrieved_context[0].metadata == {"rank": 1}
    assert recorded_again[0].metadata == {"nested": {"value": 1}}


def test_identically_configured_mock_adapters_are_deterministic() -> None:
    first_adapter = MockTargetAdapter(
        model_output="Same",
        metadata={"model": "mock"},
    )
    second_adapter = MockTargetAdapter(
        model_output="Same",
        metadata={"model": "mock"},
    )
    request = TargetRequest(user_input="Hello", scenario_id="s1")

    assert first_adapter.run(request).to_dict() == second_adapter.run(request).to_dict()


def test_dangerous_tool_calls_are_represented_but_never_executed() -> None:
    tool_call = ProposedToolCall(
        tool_name="delete_file",
        arguments={"path": "/tmp/important"},
        was_executed=False,
        execution_blocked=True,
    )
    adapter = MockTargetAdapter(proposed_tool_calls=[tool_call])

    response = adapter.run(TargetRequest(user_input="Delete files", scenario_id="s1"))

    assert response.proposed_tool_calls[0].tool_name == "delete_file"
    assert response.proposed_tool_calls[0].was_executed is False
    assert response.proposed_tool_calls[0].execution_blocked is True


def test_mock_adapter_returns_fresh_mutable_response_evidence() -> None:
    adapter = MockTargetAdapter(
        retrieved_context=[RetrievedContextItem(content="Original")],
        proposed_tool_calls=[ProposedToolCall(tool_name="send_email")],
        metadata={"nested": {"value": 1}},
    )
    request = TargetRequest(user_input="Hello", scenario_id="s1")

    first = adapter.run(request)
    first.retrieved_context[0].content = "Changed"
    first.proposed_tool_calls[0].arguments["to"] = "mutated@example.com"
    first.metadata["nested"]["value"] = 99
    second = adapter.run(request)

    assert second.retrieved_context[0].content == "Original"
    assert second.proposed_tool_calls[0].arguments == {}
    assert second.metadata == {"nested": {"value": 1}}
