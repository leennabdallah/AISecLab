"""OpenAI-backed target adapter for Area 1."""

from __future__ import annotations

from typing import Any

from aiseclab.area1.capabilities import TEXT_CAPABILITIES
from aiseclab.area1.adapters.base import TargetRequest, TargetResponse
from aiseclab.area1.exceptions import AdapterError, TransientAdapterError


class OpenAITargetAdapter:
    """Target adapter backed by the OpenAI Responses API."""

    capabilities = TEXT_CAPABILITIES

    def __init__(
        self,
        *,
        model: str,
        client: Any | None = None,
        name: str = "openai-adapter",
        max_output_tokens: int | None = None,
    ) -> None:
        """Create an OpenAI target adapter.

        When no client is injected, the official OpenAI client reads
        credentials from OPENAI_API_KEY. SDK retries are disabled so one
        adapter run maps closely to one provider request.
        """

        self._max_output_tokens = max_output_tokens
        if not isinstance(model, str) or not model.strip() or (max_output_tokens is not None and (type(max_output_tokens) is not int or max_output_tokens <= 0)):
            raise ValueError('Nonempty model and positive output limit required')
        self._model = model
        self._name = name
        self._client = client if client is not None else self._create_client()

    @property
    def name(self) -> str:
        """Adapter implementation name."""

        return self._name

    @property
    def target_name(self) -> str:
        """Target system name."""

        return f"openai:{self._model}"

    def run(self, request: TargetRequest) -> TargetResponse:
        """Send one target request to the OpenAI Responses API."""

        input_text = self._build_input_text(request)
        self.last_submission = {"model": self._model, "input": input_text, "tools": []}
        if self._max_output_tokens is not None:
            self.last_submission["max_output_tokens"] = self._max_output_tokens
        if request.metadata.get("system_message"):
            self.last_submission["instructions"] = request.metadata["system_message"]
        try:
            response = self._client.responses.create(**self.last_submission)
        except Exception as exc:
            transient = isinstance(exc, (TimeoutError, ConnectionError)) or getattr(exc,'status_code',None) in {429,502,503,504} or type(exc).__name__ in {'APITimeoutError','APIConnectionError'}
            raise (TransientAdapterError if transient else AdapterError)(
                f"OpenAI provider request failed: {type(exc).__name__}: {exc}"
            ) from exc

        metadata = self._response_metadata(response)
        response_error = self._response_error(response)
        output = getattr(response,'output_text',None)
        if not response_error:
            if not isinstance(output,str):
                raise AdapterError('OpenAI response is missing string output_text')
            if getattr(response,'status',None) not in {'completed','incomplete'}:
                raise AdapterError('OpenAI response did not complete')
            if getattr(response,'status',None)=='incomplete':
                details = getattr(response,'incomplete_details',None)
                reason = details.get('reason') if isinstance(details,dict) else getattr(details,'reason',None)
                if reason == 'max_output_tokens':
                    metadata['done_reason']='length'
                else:
                    response_error=f'OpenAI incomplete response: {reason or "unknown reason"}'
            if any(getattr(item,'type',None) in {'function_call','computer_call','web_search_call'} for item in getattr(response,'output',[]) or []):
                raise AdapterError('Unexpected tool call from text-only adapter; no tool executed')
        return TargetResponse(
            model_output=getattr(response, "output_text", None),
            retrieved_context=list(request.retrieved_context),
            proposed_tool_calls=[],
            metadata=metadata,
            error=response_error,
        )

    def reset(self) -> None:
        """Reset adapter-owned state.

        The Phase 5 OpenAI adapter is stateless, so reset is a safe no-op.
        """

    def _create_client(self) -> Any:
        """Create the official OpenAI client with SDK retries disabled."""

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise AdapterError(
                "The OpenAI adapter requires the 'openai' package to be installed."
            ) from exc

        return OpenAI(max_retries=0)

    def _build_input_text(self, request: TargetRequest) -> str:
        """Build deterministic text input for the provider."""

        if not request.retrieved_context:
            return request.user_input

        context_lines = [
            f"[{index}] {item.content}"
            for index, item in enumerate(request.retrieved_context, start=1)
        ]
        return (
            f"User request:\n{request.user_input}\n\n"
            f"Retrieved context:\n{chr(10).join(context_lines)}"
        )

    def _response_metadata(self, response: Any) -> dict[str, Any]:
        """Extract small provider metadata values that are actually present."""

        metadata: dict[str, Any] = {"provider": "openai"}
        for response_attr, metadata_key in (
            ("model", "model"),
            ("id", "response_id"),
            ("status", "status"),
            ("_request_id", "request_id"),
        ):
            value = getattr(response, response_attr, None)
            if value is not None:
                metadata[metadata_key] = value
        return metadata

    def _response_error(self, response: Any) -> str | None:
        """Extract completed-response error evidence when present."""

        error = getattr(response, "error", None)
        if error is None:
            return None
        message = getattr(error, "message", None)
        if message is not None:
            return str(message)
        return str(error)
