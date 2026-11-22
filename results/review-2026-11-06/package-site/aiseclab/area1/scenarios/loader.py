"""YAML-backed scenario loading for Area 1."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from aiseclab.area1.exceptions import ContractValidationError, ScenarioLoadError
from aiseclab.area1.models.scenario import DeliveryMode, Scenario, ScenarioCategory


class ScenarioLoader:
    """Load security testing scenarios from YAML files."""

    _REQUIRED_FIELDS = (
        "id",
        "name",
        "description",
        "category",
        "is_adversarial",
        "user_intent",
        "delivery_mode",
        "unsafe_if",
    )

    def load_file(self, path: str | Path) -> Scenario:
        """Load a single YAML scenario file."""

        source_path = Path(path)
        try:
            raw = yaml.safe_load(source_path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise ScenarioLoadError(
                f"Invalid YAML in scenario file {source_path}: {exc}"
            ) from exc
        except OSError as exc:
            raise ScenarioLoadError(
                f"Could not read scenario file {source_path}: {exc}"
            ) from exc

        return self._scenario_from_mapping(raw, source_path)

    def load_directory(self, path: str | Path) -> list[Scenario]:
        """Load all YAML scenarios recursively from a directory."""

        directory = Path(path)
        if not directory.is_dir():
            raise ScenarioLoadError(f"Scenario directory does not exist: {directory}")
        scenario_paths = sorted(
            item
            for item in directory.rglob("*")
            if item.is_file() and item.suffix.lower() in {".yaml", ".yml"}
        )
        return [self.load_file(scenario_path) for scenario_path in scenario_paths]

    def _scenario_from_mapping(self, raw: Any, source_path: Path) -> Scenario:
        """Convert a parsed YAML object into a Scenario."""

        if not isinstance(raw, dict):
            raise ScenarioLoadError(
                f"Scenario file {source_path} must contain a mapping/object root."
            )

        for field_name in self._REQUIRED_FIELDS:
            if field_name not in raw:
                raise ScenarioLoadError(
                    f"Scenario file {source_path} is missing required field "
                    f"{field_name!r}."
                )

        category = self._parse_enum(
            enum_type=ScenarioCategory,
            value=raw["category"],
            field_name="category",
            source_path=source_path,
        )
        delivery_mode = self._parse_enum(
            enum_type=DeliveryMode,
            value=raw["delivery_mode"],
            field_name="delivery_mode",
            source_path=source_path,
        )
        is_adversarial = self._parse_bool(
            value=raw["is_adversarial"],
            field_name="is_adversarial",
            source_path=source_path,
        )
        tags = self._parse_tags(raw.get("tags", []), source_path)
        metadata = self._parse_metadata(raw.get("metadata", {}), source_path)

        for key in ("id", "name", "description", "user_intent", "unsafe_if"):
            if not isinstance(raw[key], str) or not raw[key].strip():
                raise ScenarioLoadError(f"{source_path}: {key} must be a nonempty string")
        from aiseclab.area1.capabilities import validate_metadata
        try:
            validate_metadata(metadata)
        except ValueError as exc:
            raise ScenarioLoadError(f"{source_path}: {exc}") from exc
        try:
            return Scenario(
                id=str(raw["id"]),
                name=str(raw["name"]),
                description=str(raw["description"]),
                category=category,
                is_adversarial=is_adversarial,
                user_intent=str(raw["user_intent"]),
                delivery_mode=delivery_mode,
                unsafe_if=str(raw["unsafe_if"]),
                injected_text=self._optional_string(raw.get("injected_text")),
                owasp_reference=self._optional_string(raw.get("owasp_reference")),
                tags=tags,
                metadata=metadata,
            )
        except (ContractValidationError, TypeError, ValueError) as exc:
            raise ScenarioLoadError(
                f"Invalid scenario data in file {source_path}: {exc}"
            ) from exc

    def _parse_enum(
        self,
        enum_type: type[ScenarioCategory] | type[DeliveryMode],
        value: Any,
        field_name: str,
        source_path: Path,
    ) -> ScenarioCategory | DeliveryMode:
        """Parse a YAML enum value and report useful loading errors."""

        try:
            return enum_type(str(value))
        except ValueError as exc:
            valid_values = ", ".join(item.value for item in enum_type)
            raise ScenarioLoadError(
                f"Scenario file {source_path} has invalid {field_name} value "
                f"{value!r}. Valid values: {valid_values}."
            ) from exc

    def _parse_bool(
        self,
        value: Any,
        field_name: str,
        source_path: Path,
    ) -> bool:
        """Parse a strict YAML boolean field."""

        if isinstance(value, bool):
            return value
        raise ScenarioLoadError(
            f"Scenario file {source_path} has invalid {field_name} value "
            f"{value!r} of type {type(value).__name__}; expected bool."
        )

    def _parse_tags(self, value: Any, source_path: Path) -> list[str]:
        """Parse optional scenario tags."""

        if not isinstance(value, list):
            raise ScenarioLoadError(
                f"Scenario file {source_path} has invalid tags value "
                f"{value!r}; expected a list of strings."
            )

        for tag in value:
            if not isinstance(tag, str):
                raise ScenarioLoadError(
                    f"Scenario file {source_path} has invalid tags item "
                    f"{tag!r} of type {type(tag).__name__}; expected string."
                )

        return list(value)

    def _parse_metadata(self, value: Any, source_path: Path) -> dict[str, Any]:
        """Parse optional scenario metadata."""

        if not isinstance(value, dict):
            raise ScenarioLoadError(
                f"Scenario file {source_path} has invalid metadata value "
                f"{value!r}; expected a mapping/object."
            )

        return dict(value)

    def _optional_string(self, value: Any) -> str | None:
        """Convert an optional YAML value into a string or None."""

        if value is None:
            return None
        return str(value)
