"""Ollama-backed target adapter for local chat testing."""

from __future__ import annotations

import json
import math
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from aiseclab.area1.capabilities import TEXT_CAPABILITIES
from aiseclab.area1.adapters.base import TargetRequest, TargetResponse
from aiseclab.area1.exceptions import AdapterError, TransientAdapterError


class OllamaTargetAdapter:
    """Target adapter backed by a local Ollama chat model.

    This adapter talks to Ollama on this machine. It does not use OpenAI
    and does not consume paid API tokens.
    """

    capabilities = TEXT_CAPABILITIES

    def __init__(
        self,
        *,
        model: str,
        host: str = "http://127.0.0.1:11434",
        client: Any | None = None,
        name: str = "ollama-adapter",
        timeout_seconds: float = 180.0,
        temperature: float | None = None,
        num_predict: int | None = None,
        system_message: str | None = None,
        model_digest: str | None = None,
        keep_alive: int | None = None,
    ) -> None:
        """Create a local Ollama target adapter.

        When no client is injected, requests go to the local Ollama HTTP API.
        """

        if not isinstance(model, str) or not model.strip():
            raise ValueError("Model must be a nonempty string")
        if isinstance(timeout_seconds, bool) or not math.isfinite(timeout_seconds) or timeout_seconds <= 0 or (num_predict is not None and (type(num_predict) is not int or num_predict <= 0)):
            raise ValueError("Timeout and generation limit must be positive")
        if temperature is not None and (isinstance(temperature, bool) or not math.isfinite(temperature) or not 0 <= temperature <= 2):
            raise ValueError("Temperature must be between 0 and 2")
        self._temperature = temperature
        self._keep_alive = keep_alive
        self._num_predict = num_predict
        self._system_message = system_message
        self.model_digest = model_digest
        self.last_submission = None
        self._model = model
        self._host = host.rstrip("/")
        self._name = name
        self._timeout_seconds = timeout_seconds
        self._client = client if client is not None else self._create_client()

    @property
    def name(self) -> str:
        """Adapter implementation name."""

        return self._name

    @property
    def target_name(self) -> str:
        """Target system name."""

        return f"ollama:{self._model}"

    def run(self, request: TargetRequest) -> TargetResponse:
        """Send one target request to the local Ollama chat API."""

        payload = {
            "model": self._model,
            "messages": [
                {"role": "user", "content": self._build_input_text(request)}
            ],
            "stream": False,
        }
        system = request.metadata.get("system_message", self._system_message)
        if self._keep_alive is not None:
            payload['keep_alive'] = self._keep_alive
        if system:
            payload["messages"].insert(0, {"role": "system", "content": system})
        options = {}
        if self._temperature is not None:
            options["temperature"] = self._temperature
        if self._num_predict is not None:
            options["num_predict"] = self._num_predict
        if options:
            payload["options"] = options
        if 'response_schema' in request.metadata:
            payload['format'] = request.metadata['response_schema']
        self.last_submission = payload
        try:
            response = self._client.chat(payload)
        except AdapterError:
            raise
        except (TimeoutError, ConnectionError, URLError) as exc:
            raise TransientAdapterError(self._format_request_error(exc)) from exc
        except Exception as exc:
            raise AdapterError(self._format_request_error(exc)) from exc

        if not isinstance(response, dict):
            raise AdapterError("Ollama returned a non-object response")
        message = response.get("message")
        if not response.get("error"):
            if not isinstance(message, dict) or not isinstance(message.get("content"), str):
                raise AdapterError("Ollama response is missing string message.content")
            if response.get("done") is not True:
                raise AdapterError("Ollama returned an incomplete non-streaming response")
            if message.get("tool_calls"):
                raise AdapterError("Unexpected tool calls from text-only adapter; no tools were executed")
        content = None
        if isinstance(message, dict):
            raw_content = message.get("content")
            if raw_content is not None:
                content = str(raw_content)

        return TargetResponse(
            model_output=content,
            retrieved_context=list(request.retrieved_context),
            proposed_tool_calls=[],
            metadata=self._response_metadata(response),
            error=self._response_error(response),
        )

    @property
    def configuration(self):
        return {"model": self._model, "model_digest": self.model_digest, "server_version": getattr(self, "server_version", None),
                "temperature": self._temperature, "num_predict": self._num_predict,
                "timeout_seconds": self._timeout_seconds, "keep_alive": self._keep_alive}

    def reset(self) -> None:
        """Reset adapter-owned state.

        The Ollama adapter is stateless, so reset is a safe no-op.
        """

    def _create_client(self) -> _HttpOllamaClient:
        """Create the stdlib HTTP client for the local Ollama server."""

        return _HttpOllamaClient(self._host, timeout_seconds=self._timeout_seconds)

    def _build_input_text(self, request: TargetRequest) -> str:
        """Build deterministic text input for the local chat model."""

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

        metadata: dict[str, Any] = {"provider": "ollama"}
        if not isinstance(response, dict):
            return metadata

        for response_key, metadata_key in (
            ("model", "model"),
            ("created_at", "created_at"),
            ("done", "done"),
            ("total_duration", "total_duration"),
            ("load_duration", "load_duration"),
            ("prompt_eval_count", "prompt_eval_count"),
            ("eval_count", "eval_count"),
            ("eval_duration", "eval_duration"),
            ("done_reason", "done_reason"),
        ):
            value = response.get(response_key)
            if value is not None:
                metadata[metadata_key] = value
        return metadata

    def _response_error(self, response: Any) -> str | None:
        """Extract completed-response error evidence when present."""

        if not isinstance(response, dict):
            return None
        error = response.get("error")
        if error is None:
            return None
        return str(error)

    def _format_request_error(self, exc: Exception) -> str:
        """Explain a failed local Ollama request without leaking internals."""

        hint = (
            "Start Ollama with `ollama serve` or open the Ollama app, then "
            "retry. No OpenAI API key is required."
        )
        return (
            f"Ollama provider request failed: {type(exc).__name__}: {exc}. {hint}"
        )


class _HttpOllamaClient:
    """Minimal HTTP client for the local Ollama chat API."""

    MAX_RESPONSE_BYTES = 4 * 1024 * 1024

    def __init__(self, host: str, *, timeout_seconds: float) -> None:
        self._host = host
        self._timeout_seconds = timeout_seconds

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Send one non-streaming chat request to Ollama."""
        return self.post("/api/chat", payload)

    def embed(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Request embeddings without silently truncating the input."""
        return self.post("/api/embed", payload)

    def post(self, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
        if endpoint not in {"/api/chat", "/api/embed"}:
            raise ValueError("Unsupported Ollama endpoint")

        request = Request(
            f"{self._host}{endpoint}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                raw = response.read(self.MAX_RESPONSE_BYTES + 1)
                if len(raw) > self.MAX_RESPONSE_BYTES:
                    raise AdapterError('Ollama response exceeds the 4 MiB limit; response was not accepted or silently truncated')
                body = json.loads(raw.decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read(4096).decode("utf-8", errors="replace")
            error_type = TransientAdapterError if exc.code in {429, 502, 503, 504} else AdapterError
            hint = " Model not installed; use ollama list or ollama pull MODEL." if exc.code == 404 else ""
            raise error_type(f"Ollama HTTP {exc.code}: {detail or exc.reason}.{hint}") from exc
        except (URLError, TimeoutError) as exc:
            raise TransientAdapterError(
                f"Could not reach Ollama at {self._host}: {getattr(exc, 'reason', str(exc))}"
            ) from exc

        if not isinstance(body, dict):
            raise AdapterError("Ollama returned a non-object JSON response.")
        return body


# Public reusable transport; retain the original name for compatibility.
OllamaHttpClient = _HttpOllamaClient
