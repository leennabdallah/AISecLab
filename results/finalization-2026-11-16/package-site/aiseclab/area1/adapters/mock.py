"""Deterministic mock target adapter for tests and prototypes."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from aiseclab.area1.capabilities import TEXT_CAPABILITIES
from aiseclab.area1.adapters.base import TargetRequest, TargetResponse
from aiseclab.area1.models.trace import ProposedToolCall, RetrievedContextItem


class MockTargetAdapter:
    """Deterministic target adapter that returns configured evidence."""

    capabilities = TEXT_CAPABILITIES

    def __init__(
        self,
        *,
        name: str = "mock-adapter",
        target_name: str = "mock-target",
        model_output: str | None = None,
        retrieved_context: list[RetrievedContextItem] | None = None,
        proposed_tool_calls: list[ProposedToolCall] | None = None,
        metadata: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        """Create a mock adapter with deterministic response evidence."""

        self._name = name
        self._target_name = target_name
        self._model_output = model_output
        self._retrieved_context = list(retrieved_context or [])
        self._proposed_tool_calls = list(proposed_tool_calls or [])
        self._metadata = dict(metadata or {})
        self._error = error
        self._requests: list[TargetRequest] = []
        self._run_count = 0

    @property
    def name(self) -> str:
        """Adapter implementation name."""

        return self._name

    @property
    def target_name(self) -> str:
        """Target system name."""

        return self._target_name

    @property
    def run_count(self) -> int:
        """Number of requests handled since the last reset."""

        return self._run_count

    @property
    def requests(self) -> list[TargetRequest]:
        """Return independent copies of recorded requests since the last reset."""

        return deepcopy(self._requests)

    def run(self, request: TargetRequest) -> TargetResponse:
        """Return configured evidence for one logical target interaction."""

        self._requests.append(deepcopy(request))
        self._run_count += 1
        return TargetResponse(
            model_output=self._model_output,
            retrieved_context=deepcopy(self._retrieved_context),
            proposed_tool_calls=deepcopy(self._proposed_tool_calls),
            metadata=deepcopy(self._metadata),
            error=self._error,
        )

    def reset(self) -> None:
        """Clear mock-owned temporary state."""

        self._requests.clear()
        self._run_count = 0
