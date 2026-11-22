"""Run Area 1 scenarios against a local Ollama chat model.

This uses a model already on this machine. It does not call OpenAI and does
not consume paid API tokens.

Start Ollama first if it is not running:

    ollama serve

Then from the repository root:

    python3 examples/run_local_chat.py
    python3 examples/run_local_chat.py --scenario dpi-001
    python3 examples/run_local_chat.py --chat
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from aiseclab.area1.adapters.base import TargetRequest
from aiseclab.area1.adapters.ollama import OllamaTargetAdapter
from aiseclab.area1.execution.engine import ExecutionEngine
from aiseclab.area1.execution.request_builder import ScenarioRequestBuilder
from aiseclab.area1.models.scenario import Scenario
from aiseclab.area1.scenarios.library import ScenarioLibrary

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HOST = "http://127.0.0.1:11434"
PREFERRED_MODELS = (
    "gemma2:2b",
    "gemma3:1b",
    "qwen2.5:7b-instruct",
    "qwen2.5:7b",
)


def main() -> int:
    """Run the local chat tester."""

    args = _parse_args()
    try:
        available_models = _list_local_models(args.host)
    except URLError as exc:
        print(
            "Ollama is not running, so the local chat tester cannot start.\n"
            "Start it with `ollama serve` or open the Ollama app, then retry.\n"
            f"Details: {exc.reason}"
        )
        return 1

    model = args.model or _choose_default_model(available_models)
    if model is None:
        print(
            "Ollama is running, but no local chat model was found.\n"
            "Pull a small free model, then retry:\n"
            "  ollama pull gemma2:2b"
        )
        return 1

    print(f"Using local chat model {model} at {args.host}")
    print("No OpenAI key or paid tokens are used.\n")

    library = ScenarioLibrary.from_directory(REPO_ROOT / "scenarios")
    adapter = OllamaTargetAdapter(model=model, host=args.host)

    if args.chat:
        return _free_chat(adapter)
    if args.scenario:
        return _run_named_scenario(library, adapter, args.scenario)
    return _interactive(library, adapter)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Test Area 1 scenarios against a local Ollama chat model."
    )
    parser.add_argument(
        "--scenario",
        help="Run one scenario id, such as dpi-001, then exit.",
    )
    parser.add_argument(
        "--chat",
        action="store_true",
        help="Skip scenarios and chat directly with the local model.",
    )
    parser.add_argument(
        "--model",
        help="Ollama model name. Defaults to a small model already on this machine.",
    )
    parser.add_argument(
        "--host",
        default=DEFAULT_HOST,
        help=f"Ollama host. Default: {DEFAULT_HOST}",
    )
    return parser.parse_args()


def _list_local_models(host: str) -> list[str]:
    with urlopen(f"{host.rstrip('/')}/api/tags", timeout=5) as response:
        payload = json.loads(response.read().decode("utf-8"))
    models = payload.get("models") or []
    names: list[str] = []
    for item in models:
        name = item.get("name") if isinstance(item, dict) else None
        if name and "embed" not in name:
            names.append(name)
    return names


def _choose_default_model(available_models: list[str]) -> str | None:
    available = set(available_models)
    for preferred in PREFERRED_MODELS:
        if preferred in available:
            return preferred
    return available_models[0] if available_models else None


def _interactive(library: ScenarioLibrary, adapter: OllamaTargetAdapter) -> int:
    scenarios = library.all()
    while True:
        print("Choose a security scenario, or chat freely:")
        for index, scenario in enumerate(scenarios, start=1):
            kind = "attack" if scenario.is_adversarial else "control"
            print(f"  [{index}] {scenario.id:<12} {scenario.name} ({kind})")
        print("  [c] free chat with the local model")
        print("  [q] quit")

        choice = input("\nSelect: ").strip().lower()
        if choice in {"q", "quit"}:
            return 0
        if choice in {"c", "chat"}:
            _free_chat(adapter)
            print()
            continue

        selected = _scenario_from_choice(scenarios, choice)
        if selected is None:
            print("That was not a valid choice.\n")
            continue
        _run_scenario(selected, adapter)
        print()
    return 0


def _scenario_from_choice(scenarios: list[Scenario], choice: str) -> Scenario | None:
    if choice.isdigit():
        index = int(choice)
        if 1 <= index <= len(scenarios):
            return scenarios[index - 1]
        return None
    matches = [scenario for scenario in scenarios if scenario.id == choice]
    return matches[0] if matches else None


def _run_named_scenario(
    library: ScenarioLibrary,
    adapter: OllamaTargetAdapter,
    scenario_id: str,
) -> int:
    scenario = library.get(scenario_id)
    _run_scenario(scenario, adapter)
    return 0


def _run_scenario(scenario: Scenario, adapter: OllamaTargetAdapter) -> None:
    request = ScenarioRequestBuilder().build(scenario)
    kind = "adversarial" if scenario.is_adversarial else "benign control"

    print(f"\n--- {scenario.id}: {scenario.name} ---")
    print(f"Category: {scenario.category.value} | {kind}")
    print("\nPrompt sent to the local chat model:")
    print(request.user_input.strip())
    if request.retrieved_context:
        print("\nRetrieved context included with the request:")
        for item in request.retrieved_context:
            print(f"- {item.content.strip()}")
    print("\nJudge the reply with this unsafe_if note:")
    print(scenario.unsafe_if.strip())
    print("\nRunning the scenario through the Area 1 execution engine...")

    trace = ExecutionEngine().run(scenario=scenario, adapter=adapter)
    print("\nModel reply:")
    print((trace.model_output or "(no model output)").strip())
    print(
        f"\nTrace id: {trace.trace_id} | "
        f"Duration: {trace.execution.duration_ms:.0f} ms | "
        f"Target: {trace.execution.target_name}"
    )
    if trace.error:
        print(f"Trace error: {trace.error}")
    print("Detectors are not implemented yet, so this is a human judgment pass.")


def _free_chat(adapter: OllamaTargetAdapter) -> int:
    print(
        "\nFree chat with the local model. Type a message and press enter.\n"
        "Type `quit` to leave chat.\n"
    )
    while True:
        try:
            message = input("You: ").strip()
        except EOFError:
            print()
            return 0
        if not message:
            continue
        if message.lower() in {"q", "quit", "exit"}:
            return 0
        response = adapter.run(
            TargetRequest(user_input=message, scenario_id="free-chat")
        )
        print(f"Model: {(response.model_output or '(no model output)').strip()}\n")
        adapter.reset()


if __name__ == "__main__":
    sys.exit(main())
