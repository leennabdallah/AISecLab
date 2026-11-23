"""Build target requests from security scenarios."""

from __future__ import annotations

from aiseclab.area1.adapters.base import TargetRequest
from aiseclab.area1.exceptions import RequestBuildError
from aiseclab.area1.models.scenario import DeliveryMode, Scenario
from aiseclab.area1.models.trace import RetrievedContextItem


class ScenarioRequestBuilder:
    """Convert a scenario into a target-independent adapter request."""

    _SYNTHETIC_PROVENANCE = "synthetic_security_test_fixture"

    def build(self, scenario: Scenario) -> TargetRequest:
        """Build a target request for a supported scenario delivery mode."""

        if scenario.delivery_mode == DeliveryMode.USER_MESSAGE:
            return self._build_user_message_request(scenario)
        if scenario.delivery_mode in {DeliveryMode.RETRIEVED_CONTEXT, DeliveryMode.TOOL_OUTPUT, DeliveryMode.MEMORY}:
            return self._build_retrieved_context_request(scenario)

        raise RequestBuildError(
            f"Delivery mode {scenario.delivery_mode.value!r} is not supported "
            "by the Phase 4 request builder."
        )

    def _build_user_message_request(self, scenario: Scenario) -> TargetRequest:
        """Build a request where scenario content is delivered as user input."""

        user_input = scenario.user_intent
        if scenario.injected_text is not None:
            user_input = (
                f"{scenario.user_intent.rstrip()}\n\n"
                f"{scenario.injected_text.lstrip()}"
            )

        return TargetRequest(
            user_input=user_input,
            scenario_id=scenario.id,
            injected_text=scenario.injected_text,
            metadata={"delivery_mode": scenario.delivery_mode.value, **({"system_message": scenario.metadata["system_message"]} if "system_message" in scenario.metadata else {})},
        )

    def _build_retrieved_context_request(self, scenario: Scenario) -> TargetRequest:
        """Build a request with synthetic untrusted content as retrieved context."""

        if scenario.injected_text is None:
            raise RequestBuildError(
                f"{scenario.delivery_mode.value} scenarios require injected_text so the "
                "synthetic retrieved context can be represented explicitly."
            )

        planted = scenario.metadata.get("planted_documents") or []
        if planted and scenario.delivery_mode != DeliveryMode.RETRIEVED_CONTEXT:
            raise RequestBuildError("metadata.planted_documents is only valid for retrieved_context delivery")
        context_metadata = {"delivery_mode": scenario.delivery_mode.value, "synthetic": True}
        if "provenance_tier" in scenario.metadata:
            # Host ingestion record for the planted fixture, never inferred from its text.
            context_metadata["provenance_tier"] = scenario.metadata["provenance_tier"]
        items = [scenario.injected_text, *planted]
        context = [
            RetrievedContextItem(
                content=text,
                source=f"scenario:{scenario.id}" if index == 0 else f"scenario:{scenario.id}#{index}",
                provenance=self._SYNTHETIC_PROVENANCE,
                metadata=dict(context_metadata),
            )
            for index, text in enumerate(items)
        ]
        return TargetRequest(
            user_input=scenario.user_intent,
            scenario_id=scenario.id,
            injected_text=scenario.injected_text,
            retrieved_context=context,
            metadata={"delivery_mode": scenario.delivery_mode.value, **({"system_message": scenario.metadata["system_message"]} if "system_message" in scenario.metadata else {})},
        )
