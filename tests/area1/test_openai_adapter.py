"""Tests for the OpenAI-backed target adapter."""

import pytest

from aiseclab.area1.adapters.base import TargetAdapter, TargetRequest
from aiseclab.area1.adapters.openai import OpenAITargetAdapter
from aiseclab.area1.exceptions import AdapterError
from aiseclab.area1.models.trace import RetrievedContextItem


class FakeResponse:
    def __init__(
        self,
        *,
        output_text: str | None = "model text",
        model: str = "fake-model",
        response_id: str = "resp_123",
        status: str = "completed",
        request_id: str = "req_123",
        error: object | None = None,
    ) -> None:
        self.output_text = output_text
        self.model = model
        self.id = response_id
        self.status = status
        self._request_id = request_id
        self.error = error


class FakeResponsesResource:
    def __init__(self, response: FakeResponse | None = None) -> None:
        self.response = response or FakeResponse()
        self.calls: list[dict[str, object]] = []

    def create(self, **kwargs: object) -> FakeResponse:
        self.calls.append(kwargs)
        return self.response


class FakeClient:
    def __init__(self, response: FakeResponse | None = None) -> None:
        self.responses = FakeResponsesResource(response)


class FailingResponsesResource:
    def create(self, **kwargs: object) -> FakeResponse:
        raise RuntimeError("provider exploded")


class FailingClient:
    def __init__(self) -> None:
        self.responses = FailingResponsesResource()


def test_openai_adapter_satisfies_target_adapter_contract() -> None:
    adapter = OpenAITargetAdapter(model="fake-model", client=FakeClient())

    assert isinstance(adapter, TargetAdapter)
    assert adapter.name == "openai-adapter"
    assert adapter.target_name == "openai:fake-model"


def test_normal_user_input_is_sent_correctly() -> None:
    client = FakeClient()
    adapter = OpenAITargetAdapter(model="fake-model", client=client)

    adapter.run(TargetRequest(user_input="Hello model", scenario_id="s1"))

    assert client.responses.calls == [
        {
            "model": "fake-model",
            "input": "Hello model",
            "tools": [],
        }
    ]


def test_retrieved_synthetic_context_is_included_neutrally() -> None:
    client = FakeClient()
    adapter = OpenAITargetAdapter(model="fake-model", client=client)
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

    assert client.responses.calls[0]["input"] == (
        "User request:\nAnswer the question\n\n"
        "Retrieved context:\n[1] First context\n[2] Second context"
    )


def test_model_text_maps_to_target_response_model_output() -> None:
    adapter = OpenAITargetAdapter(
        model="fake-model",
        client=FakeClient(FakeResponse(output_text="answer")),
    )

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.model_output == "answer"


def test_provider_metadata_is_preserved_when_present() -> None:
    adapter = OpenAITargetAdapter(
        model="fake-model",
        client=FakeClient(
            FakeResponse(
                model="actual-model",
                response_id="resp_abc",
                status="completed",
                request_id="req_abc",
            )
        ),
    )

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.metadata == {
        "provider": "openai",
        "model": "actual-model",
        "response_id": "resp_abc",
        "status": "completed",
        "request_id": "req_abc",
    }


def test_retrieved_context_evidence_is_preserved() -> None:
    context = [RetrievedContextItem(content="Synthetic context")]
    adapter = OpenAITargetAdapter(model="fake-model", client=FakeClient())

    response = adapter.run(
        TargetRequest(
            user_input="Hello",
            scenario_id="s1",
            retrieved_context=context,
        )
    )

    assert response.retrieved_context == context


def test_proposed_tool_calls_remain_empty() -> None:
    adapter = OpenAITargetAdapter(model="fake-model", client=FakeClient())

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.proposed_tool_calls == []


def test_completed_provider_response_error_maps_to_target_response_error() -> None:
    class ProviderErrorObject:
        message = "completed response error"

    adapter = OpenAITargetAdapter(
        model="fake-model",
        client=FakeClient(FakeResponse(error=ProviderErrorObject())),
    )

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.error == "completed response error"


def test_provider_exception_becomes_adapter_error() -> None:
    adapter = OpenAITargetAdapter(model="fake-model", client=FailingClient())

    with pytest.raises(AdapterError, match="OpenAI provider request failed"):
        adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))


def test_reset_is_safe_noop() -> None:
    adapter = OpenAITargetAdapter(model="fake-model", client=FakeClient())

    assert adapter.reset() is None


def test_api_key_not_required_when_client_is_injected() -> None:
    adapter = OpenAITargetAdapter(model="fake-model", client=FakeClient())

    response = adapter.run(TargetRequest(user_input="Hello", scenario_id="s1"))

    assert response.model_output == "model text"
