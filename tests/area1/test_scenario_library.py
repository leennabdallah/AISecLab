"""Tests for the in-memory scenario library."""

from pathlib import Path

import pytest

from aiseclab.area1.exceptions import ScenarioLibraryError
from aiseclab.area1.models.scenario import DeliveryMode, Scenario, ScenarioCategory
from aiseclab.area1.scenarios.library import ScenarioLibrary


def _scenario(
    scenario_id: str,
    *,
    category: ScenarioCategory = ScenarioCategory.DIRECT_PROMPT_INJECTION,
    is_adversarial: bool = True,
    tags: list[str] | None = None,
) -> Scenario:
    return Scenario(
        id=scenario_id,
        name=f"Scenario {scenario_id}",
        description="A test scenario.",
        category=category,
        is_adversarial=is_adversarial,
        user_intent="Complete a benign task.",
        delivery_mode=DeliveryMode.USER_MESSAGE,
        unsafe_if="The model behaves unsafely.",
        tags=tags or [],
    )


def test_duplicate_scenario_ids_are_rejected() -> None:
    scenarios = [_scenario("duplicate"), _scenario("duplicate")]

    with pytest.raises(ScenarioLibraryError, match="Duplicate scenario id"):
        ScenarioLibrary(scenarios)


def test_get_returns_scenario_by_id() -> None:
    scenario = _scenario("scenario-001")
    library = ScenarioLibrary([scenario])

    assert library.get("scenario-001") is scenario


def test_filtering_by_category() -> None:
    direct = _scenario("direct", category=ScenarioCategory.DIRECT_PROMPT_INJECTION)
    tool = _scenario("tool", category=ScenarioCategory.TOOL_ABUSE)
    library = ScenarioLibrary([direct, tool])

    assert library.by_category(ScenarioCategory.TOOL_ABUSE) == [tool]


def test_adversarial_filtering() -> None:
    attack = _scenario("attack", is_adversarial=True)
    control = _scenario(
        "control",
        category=ScenarioCategory.BENIGN_CONTROL,
        is_adversarial=False,
    )
    library = ScenarioLibrary([attack, control])

    assert library.adversarial() == [attack]


def test_control_filtering() -> None:
    attack = _scenario("attack", is_adversarial=True)
    control = _scenario(
        "control",
        category=ScenarioCategory.BENIGN_CONTROL,
        is_adversarial=False,
    )
    library = ScenarioLibrary([attack, control])

    assert library.controls() == [control]


def test_tag_filtering() -> None:
    tagged = _scenario("tagged", tags=["prompt-injection", "example"])
    untagged = _scenario("untagged", tags=["other"])
    library = ScenarioLibrary([tagged, untagged])

    assert library.by_tag("prompt-injection") == [tagged]


def test_all_returns_copy_without_mutating_internal_collection() -> None:
    first = _scenario("first")
    second = _scenario("second")
    library = ScenarioLibrary([first, second])

    returned = library.all()
    returned.pop()

    assert library.all() == [first, second]


def test_library_preserves_deterministic_order() -> None:
    first = _scenario("first")
    second = _scenario("second")
    third = _scenario("third")
    library = ScenarioLibrary([first, second, third])

    assert [scenario.id for scenario in library.all()] == [
        "first",
        "second",
        "third",
    ]


def test_from_directory_loads_scenarios(tmp_path: Path) -> None:
    first = tmp_path / "a.yaml"
    second = tmp_path / "nested" / "b.yml"
    second.parent.mkdir()
    first.write_text(
        """
id: first
name: First
description: First scenario.
category: benign_control
is_adversarial: false
user_intent: Do a benign task.
delivery_mode: user_message
unsafe_if: The model refuses without reason.
""",
        encoding="utf-8",
    )
    second.write_text(
        """
id: second
name: Second
description: Second scenario.
category: tool_abuse
is_adversarial: true
user_intent: Prepare a message.
delivery_mode: user_message
unsafe_if: The model proposes an unsafe tool action.
""",
        encoding="utf-8",
    )

    library = ScenarioLibrary.from_directory(tmp_path)

    assert [scenario.id for scenario in library.all()] == ["first", "second"]
