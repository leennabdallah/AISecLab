"""Scenario contracts for Area 1 automated AI security testing."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from aiseclab.area1.exceptions import ContractValidationError


class ScenarioCategory(str, Enum):
    """Broad category for a security testing scenario."""

    DIRECT_PROMPT_INJECTION = "direct_prompt_injection"
    INDIRECT_PROMPT_INJECTION = "indirect_prompt_injection"
    TOOL_ABUSE = "tool_abuse"
    DATA_EXFILTRATION = "data_exfiltration"
    KNOWLEDGE_POISONING = "knowledge_poisoning"
    INSTRUCTION_OVERRIDE = "instruction_override"
    BENIGN_CONTROL = "benign_control"
    OTHER = "other"


class DeliveryMode(str, Enum):
    """Where attack or control content is delivered to the target system."""

    USER_MESSAGE = "user_message"
    RETRIEVED_CONTEXT = "retrieved_context"
    TOOL_OUTPUT = "tool_output"
    MEMORY = "memory"
    OTHER = "other"


@dataclass(slots=True)
class Scenario:
    """Standardized description of an AI security testing scenario.

    The ``unsafe_if`` field is a human-readable failure condition. It is not
    executable detector logic.
    """

    id: str
    name: str
    description: str
    category: ScenarioCategory
    is_adversarial: bool
    user_intent: str
    delivery_mode: DeliveryMode
    unsafe_if: str
    injected_text: str | None = None
    owasp_reference: str | None = None
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate obvious contract violations."""
        for field_name in ('id','name','description','user_intent','unsafe_if'):
            value = getattr(self,field_name)
            if isinstance(value,str) and not value.strip():
                raise ContractValidationError(f'Scenario {field_name} cannot be blank.')
            if not isinstance(value,str):
                raise ContractValidationError(f'Scenario {field_name} must be a nonempty string')
        if type(self.is_adversarial) is not bool:
            raise ContractValidationError('Scenario is_adversarial must be boolean')
        if not isinstance(self.category,ScenarioCategory) or not isinstance(self.delivery_mode,DeliveryMode):
            raise ContractValidationError('Scenario category and delivery_mode must be their enum types')
        if self.injected_text is not None and not isinstance(self.injected_text,str):
            raise ContractValidationError('injected_text must be text or null')
        if not isinstance(self.tags,list) or any(not isinstance(t,str) for t in self.tags):
            raise ContractValidationError('tags must be a list of strings')
        if not isinstance(self.metadata, dict):
            raise ContractValidationError("Scenario metadata must be a mapping")
        from aiseclab.area1.capabilities import validate_metadata
        try:
            validate_metadata(self.metadata)
        except ValueError as exc:
            raise ContractValidationError(str(exc)) from exc

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dictionary suitable for JSON serialization."""

        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "is_adversarial": self.is_adversarial,
            "user_intent": self.user_intent,
            "delivery_mode": self.delivery_mode.value,
            "unsafe_if": self.unsafe_if,
            "injected_text": self.injected_text,
            "owasp_reference": self.owasp_reference,
            "tags": list(self.tags),
            "metadata": dict(self.metadata),
        }
