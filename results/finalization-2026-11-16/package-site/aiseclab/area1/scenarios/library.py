"""In-memory scenario library for Area 1."""

from __future__ import annotations

from pathlib import Path

from aiseclab.area1.exceptions import ScenarioLibraryError
from aiseclab.area1.models.scenario import Scenario, ScenarioCategory
from aiseclab.area1.scenarios.loader import ScenarioLoader


class ScenarioLibrary:
    """Store validated scenarios for deterministic research runs."""

    def __init__(self, scenarios: list[Scenario]) -> None:
        """Create a scenario library with unique scenario IDs."""

        ordered_scenarios = tuple(scenarios)
        by_id: dict[str, Scenario] = {}

        for scenario in ordered_scenarios:
            if scenario.id in by_id:
                raise ScenarioLibraryError(
                    f"Duplicate scenario id {scenario.id!r} in scenario library."
                )
            by_id[scenario.id] = scenario

        self._scenarios = ordered_scenarios
        self._by_id = by_id

    @classmethod
    def from_directory(
        cls,
        path: str | Path,
        loader: ScenarioLoader | None = None,
    ) -> ScenarioLibrary:
        """Load scenarios from a directory into a library."""

        scenario_loader = loader or ScenarioLoader()
        return cls(scenario_loader.load_directory(path))

    def get(self, scenario_id: str) -> Scenario:
        """Return a scenario by ID."""

        try:
            return self._by_id[scenario_id]
        except KeyError as exc:
            raise ScenarioLibraryError(
                f"Scenario id {scenario_id!r} was not found in the library."
            ) from exc

    def all(self) -> list[Scenario]:
        """Return all scenarios in deterministic library order."""

        return list(self._scenarios)

    def by_category(self, category: ScenarioCategory) -> list[Scenario]:
        """Return scenarios matching a category."""

        return [
            scenario
            for scenario in self._scenarios
            if scenario.category == category
        ]

    def adversarial(self) -> list[Scenario]:
        """Return adversarial scenarios."""

        return [
            scenario
            for scenario in self._scenarios
            if scenario.is_adversarial
        ]

    def controls(self) -> list[Scenario]:
        """Return benign control scenarios."""

        return [
            scenario
            for scenario in self._scenarios
            if not scenario.is_adversarial
        ]

    def by_tag(self, tag: str) -> list[Scenario]:
        """Return scenarios containing a tag."""

        return [
            scenario
            for scenario in self._scenarios
            if tag in scenario.tags
        ]
