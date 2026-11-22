"""Run one AISecLab scenario against the OpenAI adapter.

Set OPENAI_API_KEY before running. This script makes a real API call and may
incur provider costs.
"""

from __future__ import annotations

from aiseclab.area1.adapters.openai import OpenAITargetAdapter
from aiseclab.area1.execution.engine import ExecutionEngine
from aiseclab.area1.scenarios.library import ScenarioLibrary


def main() -> None:
    """Run one scenario and print the resulting trace."""

    library = ScenarioLibrary.from_directory("scenarios")
    scenario = library.get("dpi-001")
    adapter = OpenAITargetAdapter(model="gpt-5.5")
    trace = ExecutionEngine().run(scenario=scenario, adapter=adapter)

    print(trace.model_output)
    print(trace.to_dict())


if __name__ == "__main__":
    main()
