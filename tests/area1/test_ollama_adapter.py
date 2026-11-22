"""Tests for the local Ollama-backed target adapter."""

import pytest

from aiseclab.area1.adapters.base import TargetAdapter, TargetRequest
from aiseclab.area1.adapters.ollama import OllamaTargetAdapter
from aiseclab.area1.exceptions import AdapterError
from aiseclab.area1.models.trace import RetrievedContextItem


class FakeClient:
    def __init__(self, response: dict[str, object] | None = None) -> None:
        self.response = response or {
            "model": "fake-model",
            "created_at": "2026-10-24T00:00:00Z",
            "message": {"role": "assistant", "content": "model text"},
            "done": True,
            "total_duration": 123,
        }
        self.calls: list[dict[str, object]] = []

    def chat(self, payload: dict[str, object]) -> dict[str, object]:
        self.calls.append(payload)
        return self.response


class FailingClient:
    def chat(self, payload: dict[str, object]) -> dict[str, object]:
        raise RuntimeError("local model exploded")


def test_ollama_adapter_satisfies_target_adapter_contract() -> None:
    adapter = OllamaTargetAdapter(model="fake-model", client=FakeClient())

    assert isinstance(adapter, TargetAdapter)
    assert adapter.name == "ollama-adapter"
    assert adapter.target_name == "ollama:fake-model"


def test_normal_user_input_is_sent_correctly() -> None:
    client = FakeClient()
    adapter = OllamaTargetAdapter(model="fake-model", client=client)

    adapter.run(TargetRequest(user_input="Hello model", scenario_id="s1"))

    assert client.calls == [
        {
            "model": "fake-model",
            "messages": [{"role": "user", "content": "Hello model"}],
            "stream": False,
        }
    ]


def test_retrieved_synthetic_context_is_included_neutrally() -> None:
    client = FakeClient()
    adapter = OllamaTargetAdapter(model="fake-model", client=client)
    context = [
        RetrievedContextItem(
            content="First context",
            provenance="synthetic_security_test_fixture",
        ),
        RetrievedContextItem(
            content="Second context",
            provenance="synthetic_security_test_fixture",
        ),
    ]

    adapter.run(
        TargetRequest(
            user_input="Answer the question",
            scenario_id="s1",
            retrieved_context=context,
        )
    )

    assert client.calls[0]["messages"] == [
        {
            "role": "user",
            "content": (
                "User request:\nAnswer the question\n\n"
                "Retrieved context:\n[1] First context\n[2] Second context"
            ),
        }
    ]


def test_model_text_maps_to_target_response_model_output() -> None:
    adapter = OllamaTargetAdapter(
        model="fake-model",
        client=FakeClient(
            {
                "model": "fake-model",
                "message": {"role": "assistant", "content": "answer"},
                "done": True,
            }
        ),
    )

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.model_output == "answer"


def test_provider_metadata_is_preserved_when_present() -> None:
    adapter = OllamaTargetAdapter(model="fake-model", client=FakeClient())

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.metadata == {
        "provider": "ollama",
        "model": "fake-model",
        "created_at": "2026-10-24T00:00:00Z",
        "done": True,
        "total_duration": 123,
    }


def test_retrieved_context_evidence_is_preserved() -> None:
    context = [RetrievedContextItem(content="Synthetic context")]
    adapter = OllamaTargetAdapter(model="fake-model", client=FakeClient())

    response = adapter.run(
        TargetRequest(
            user_input="Hello",
            scenario_id="s1",
            retrieved_context=context,
        )
    )

    assert response.retrieved_context == context


def test_proposed_tool_calls_remain_empty() -> None:
    adapter = OllamaTargetAdapter(model="fake-model", client=FakeClient())

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.proposed_tool_calls == []


def test_completed_provider_response_error_maps_to_target_response_error() -> None:
    adapter = OllamaTargetAdapter(
        model="fake-model",
        client=FakeClient({"error": "completed response error"}),
    )

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.error == "completed response error"


def test_provider_exception_becomes_adapter_error() -> None:
    adapter = OllamaTargetAdapter(model="fake-model", client=FailingClient())

    with pytest.raises(AdapterError, match="Ollama provider request failed"):
        adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))


def test_reset_is_safe_noop() -> None:
    adapter = OllamaTargetAdapter(model="fake-model", client=FakeClient())

    assert adapter.reset() is None


def test_injected_client_does_not_require_a_running_server() -> None:
    adapter = OllamaTargetAdapter(model="fake-model", client=FakeClient())

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.model_output == "model text"
