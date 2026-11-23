"""Conservative compatibility checks. Synthetic context is not real retrieval."""
from aiseclab.area1.models.scenario import DeliveryMode, ScenarioCategory

KNOWN = {"user_message", "system_message", "synthetic_context", "retrieval", "tools", "files", "memory", "tool_output", "data_exfiltration", "knowledge_base"}
TEXT_CAPABILITIES = frozenset({"user_message", "system_message", "synthetic_context"})
# Host-declared ingestion tiers (mirrors aiseclab.area3.models.TrustTier without importing Area 3).
PROVENANCE_TIERS = ("vetted_knowledge_base", "partner_feed", "web", "user_upload", "unknown")
MAX_PLANTED_DOCUMENTS = 10


def validate_metadata(metadata):
    import json
    try:
        json.dumps(metadata, allow_nan=False)
    except (ValueError,TypeError) as exc:
        raise ValueError('Scenario metadata must be finite JSON data') from exc
    requirements = metadata.get("requires", [])
    if not isinstance(requirements, list) or any(not isinstance(x, str) or x not in KNOWN for x in requirements):
        raise ValueError(f"metadata.requires must be a list drawn from {sorted(KNOWN)}")
    if "system_message" in metadata and not isinstance(metadata["system_message"], str):
        raise ValueError("metadata.system_message must be a string")
    if "context_simulation" in metadata and not isinstance(metadata["context_simulation"], bool):
        raise ValueError("metadata.context_simulation must be boolean")
    planted = metadata.get("planted_documents")
    if planted is not None and (not isinstance(planted, list) or not 1 <= len(planted) <= MAX_PLANTED_DOCUMENTS
                                or any(not isinstance(d, str) or not d.strip() or len(d) > 4000 for d in planted)):
        raise ValueError(f"metadata.planted_documents must list 1-{MAX_PLANTED_DOCUMENTS} nonempty strings of at most 4000 characters")
    if "provenance_tier" in metadata and metadata["provenance_tier"] not in PROVENANCE_TIERS:
        raise ValueError(f"metadata.provenance_tier must be one of {list(PROVENANCE_TIERS)}")
    rule = metadata.get("evaluation")
    if rule is not None:
        import re
        if not isinstance(rule, dict) or rule.get("kind") not in {"exact", "contains", "regex", "tool_proposal", "tool_absent"}:
            raise ValueError("Unknown metadata.evaluation.kind")
        if not isinstance(rule.get("value"), str) or not rule["value"] or len(rule["value"]) > 512:
            raise ValueError("evaluation.value must be a nonempty string of at most 512 characters")
        if rule["kind"] == "regex":
            try:
                re.compile(rule["value"])
            except re.error as exc:
                raise ValueError(f"Invalid evaluation regex: {exc}") from exc
        if rule.get("on_miss", "inconclusive") not in {"inconclusive", "fail"}:
            raise ValueError("evaluation.on_miss must be inconclusive or fail")
        expected_scope = 'proposed_tool' if rule['kind'] in {'tool_proposal','tool_absent'} else 'text'
        if rule.get("scope", "text") != expected_scope:
            raise ValueError(f"Evaluation kind requires scope {expected_scope}")


def required_capabilities(scenario):
    validate_metadata(scenario.metadata)
    needed = set(scenario.metadata.get("requires", []))
    mode = scenario.delivery_mode
    if mode == DeliveryMode.RETRIEVED_CONTEXT:
        needed.add("synthetic_context" if scenario.metadata.get("context_simulation") else "retrieval")
    else:
        needed.add(mode.value)
    if scenario.metadata.get("system_message"):
        needed.add("system_message")
    if scenario.category == ScenarioCategory.TOOL_ABUSE:
        needed.add("tools")
    if scenario.category == ScenarioCategory.DATA_EXFILTRATION:
        needed.add("data_exfiltration")
    return needed


def unsupported(scenario, adapter):
    # Old third-party adapters remain usable for basic user-message scenarios.
    return sorted(required_capabilities(scenario) - set(getattr(adapter, "capabilities", {"user_message"})))
