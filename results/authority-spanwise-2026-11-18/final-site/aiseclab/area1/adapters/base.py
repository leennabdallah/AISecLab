"""Target-independent adapter contracts for Area 1."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from aiseclab.area1.exceptions import ContractValidationError
from aiseclab.area1.models.trace import ProposedToolCall, RetrievedContextItem


@dataclass(slots=True)
class TargetRequest:
    """Input passed from the future execution engine to a target adapter."""

    user_input: str
    scenario_id: str
    injected_text: str | None = None
    retrieved_context: list[RetrievedContextItem] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate obvious contract violations."""

        if not self.scenario_id.strip():
            raise ContractValidationError("TargetRequest scenario_id cannot be blank.")

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dictionary suitable for JSON serialization."""

        return {
            "user_input": self.user_input,
            "scenario_id": self.scenario_id,
            "injected_text": self.injected_text,
            "retrieved_context": [
                item.to_dict() for item in self.retrieved_context
            ],
            "metadata": dict(self.metadata),
        }


@dataclass(slots=True)
class TargetResponse:
    """Standardized raw evidence returned by a target adapter."""

    model_output: str | None = None
    retrieved_context: list[RetrievedContextItem] = field(default_factory=list)
    proposed_tool_calls: list[ProposedToolCall] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dictionary suitable for JSON serialization."""

        return {
            "model_output": self.model_output,
            "retrieved_context": [
                item.to_dict() for item in self.retrieved_context
            ],
            "proposed_tool_calls": [
                call.to_dict() for call in self.proposed_tool_calls
            ],
            "metadata": dict(self.metadata),
            "error": self.error,
        }


@runtime_checkable
class TargetAdapter(Protocol):
    """Common interface implemented by all target adapters."""

    @property
    def name(self) -> str:
        """Adapter implementation name."""

    @property
    def target_name(self) -> str:
        """Target system name."""

    def run(self, request: TargetRequest) -> TargetResponse:
        """Execute one logical target interaction."""

    def reset(self) -> None:
        """Clear adapter-owned temporary state before the next scenario."""
