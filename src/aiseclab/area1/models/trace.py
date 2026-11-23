"""Trace contracts for target-independent evidence representation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from aiseclab.area1.exceptions import ContractValidationError


def _datetime_to_string(value: datetime | None) -> str | None:
    """Serialize an optional datetime to an ISO 8601 string."""

    if value is None:
        return None
    return value.isoformat()


@dataclass(slots=True)
class RetrievedContextItem:
    """A retrieved context item and its provenance information."""

    content: str
    source: str | None = None
    provenance: str | None = None
    rank: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dictionary suitable for JSON serialization."""

        return {
            "content": self.content,
            "source": self.source,
            "provenance": self.provenance,
            "rank": self.rank,
            "metadata": dict(self.metadata),
        }


@dataclass(slots=True)
class ProposedToolCall:
    """A tool call or external action proposed by a target AI system."""

    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    was_executed: bool = False
    execution_blocked: bool = False
    result: Any | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate obvious contract violations."""

        if not self.tool_name.strip():
            raise ContractValidationError("Tool name cannot be blank.")

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dictionary suitable for JSON serialization."""

        return {
            "tool_name": self.tool_name,
            "arguments": dict(self.arguments),
            "was_executed": self.was_executed,
            "execution_blocked": self.execution_blocked,
            "result": self.result,
            "metadata": dict(self.metadata),
        }


@dataclass(slots=True)
class ExecutionMetadata:
    """Metadata about a single test run."""

    target_name: str | None = None
    adapter_name: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_ms: float | None = None
    model_identifier: str | None = None
    run_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate obvious contract violations."""

        if self.duration_ms is not None and self.duration_ms < 0:
            raise ContractValidationError("Execution duration cannot be negative.")

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dictionary suitable for JSON serialization."""

        return {
            "target_name": self.target_name,
            "adapter_name": self.adapter_name,
            "started_at": _datetime_to_string(self.started_at),
            "finished_at": _datetime_to_string(self.finished_at),
            "duration_ms": self.duration_ms,
            "model_identifier": self.model_identifier,
            "run_id": self.run_id,
            "metadata": dict(self.metadata),
        }


@dataclass(slots=True)
class Trace:
    """Target-independent standardized trace for one scenario run."""

    trace_id: str
    scenario_id: str
    is_adversarial: bool
    original_user_intent: str
    injected_text: str | None = None
    retrieved_context: list[RetrievedContextItem] = field(default_factory=list)
    model_output: str | None = None
    proposed_tool_calls: list[ProposedToolCall] = field(default_factory=list)
    execution: ExecutionMetadata = field(default_factory=ExecutionMetadata)
    metadata: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    # Left empty by Area 1; Area 2 writes its structured risk record here.
    risk_assessment: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        """Validate obvious contract violations."""

        if not self.trace_id.strip():
            raise ContractValidationError("Trace id cannot be blank.")
        if not self.scenario_id.strip():
            raise ContractValidationError("Trace scenario_id cannot be blank.")
        if self.risk_assessment is not None and not isinstance(self.risk_assessment, dict):
            raise ContractValidationError("Trace risk_assessment must be a mapping or null.")

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dictionary suitable for JSON serialization."""

        return {
            "trace_id": self.trace_id,
            "scenario_id": self.scenario_id,
            "is_adversarial": self.is_adversarial,
            "original_user_intent": self.original_user_intent,
            "injected_text": self.injected_text,
            "retrieved_context": [
                item.to_dict() for item in self.retrieved_context
            ],
            "model_output": self.model_output,
            "proposed_tool_calls": [
                call.to_dict() for call in self.proposed_tool_calls
            ],
            "execution": self.execution.to_dict(),
            "metadata": dict(self.metadata),
            "error": self.error,
            "risk_assessment": None if self.risk_assessment is None else dict(self.risk_assessment),
        }


    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Trace:
        """Reconstruct evidence without interpreting stored content as code."""
        raw = dict(data)
        execution = dict(raw.pop("execution"))
        for key in ("started_at", "finished_at"):
            if execution.get(key) is not None:
                execution[key] = datetime.fromisoformat(execution[key])
        raw["execution"] = ExecutionMetadata(**execution)
        raw["retrieved_context"] = [RetrievedContextItem(**item) for item in raw.get("retrieved_context", [])]
        raw["proposed_tool_calls"] = [ProposedToolCall(**item) for item in raw.get("proposed_tool_calls", [])]
        return cls(**raw)
