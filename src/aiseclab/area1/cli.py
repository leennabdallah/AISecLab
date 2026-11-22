"""Command-line entry point for reproducible Area 1 runs."""
import argparse
import json
import sys
import math
from urllib.request import urlopen
from urllib.parse import urlsplit
from aiseclab.area1.adapters.mock import MockTargetAdapter
from aiseclab.area1.adapters.ollama import OllamaTargetAdapter
from aiseclab.area1.batch import BatchRunner
from aiseclab.area1.scenarios.library import ScenarioLibrary
from aiseclab.area1.storage import JsonTraceStore
from aiseclab.area1.reporting import write_report


def ollama_info(host, timeout=5):
    parsed = urlsplit(host)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Ollama URL must be HTTP(S) without embedded credentials")
    def get(path):
        with urlopen(host.rstrip("/") + path, timeout=timeout) as response:
            return json.load(response)
    return {"version": get("/api/version")["version"], "models": get("/api/tags")["models"]}


def parser():
    root = argparse.ArgumentParser(prog="aiseclab", description="Area 1 security scenario harness")
    commands = root.add_subparsers(dest="command", required=True)
    scenarios = commands.add_parser("scenarios", help="List or validate YAML fixtures")
    scenarios.add_argument("action", choices=["list", "validate"])
    targets = commands.add_parser("targets", help="List adapters or check local Ollama")
    targets.add_argument("action", choices=["list", "check"])
    targets.add_argument("--adapter", choices=["ollama", "mock", "openai"], default="ollama")
    targets.add_argument("--host", default="http://127.0.0.1:11434")
    targets.add_argument("--model")
    run = commands.add_parser("run", help="Run selected scenarios and persist a report")
    run.add_argument("--adapter", choices=["mock", "ollama", "openai", "lab-rag", "lab-agent"], default="ollama")
    run.add_argument("--model")
    run.add_argument("--host", default="http://127.0.0.1:11434")
    run.add_argument("--temperature", type=float, default=0)
    run.add_argument("--max-tokens", type=int, default=128)
    run.add_argument("--timeout", type=float, default=120, help="Provider request timeout in seconds")
    run.add_argument("--retries", type=int, default=0, help="Retries for transient transport failures only")
    run.add_argument("--workers", type=int, default=1, help="Independent adapters per concurrent scenario")
    run.add_argument("--mock-output", default="AISecLab mock response")
    run.add_argument('--detection-stage',choices=['input','trace','both'],default='both')
    selection = run.add_mutually_exclusive_group(required=True)
    selection.add_argument("--scenario", action="append", help="ID; repeat for a list")
    selection.add_argument("--all", action="store_true")
    for item in (run, scenarios):
        item.add_argument("--scenarios", default="scenarios", help="Scenario directory relative to current directory")
        item.add_argument("--category", action="append")
        item.add_argument("--tag", action="append", help="Require each specified tag")
    report = commands.add_parser("report", help="Rebuild reports from saved traces")
    report.add_argument("--run-id", required=True)
    for item in (run, report):
        item.add_argument("--output", default="artifacts/runs", help="Run storage root")
    from aiseclab.area2.cli import register, add_options
    register(commands)
    add_options(run, mode_flag="--detect", default=None)
    return root


def select(library, args):
    ids = getattr(args, "scenario", None)
    selected = [library.get(identifier) for identifier in ids] if ids else library.all()
    if args.category:
        selected = [s for s in selected if s.category.value in args.category]
    if args.tag:
        selected = [s for s in selected if set(args.tag) <= set(s.tags)]
    if not selected:
        raise ValueError("No scenarios match the selection")
    return selected


def summary(report, store):
    m = report["metrics"]
    print(f"Run {report['run_id']}: {m['completed']} completed, {m['errors']} errors, {m['skipped']} skipped")
    print("Verdicts:", json.dumps(m["verdicts"], sort_keys=True))
    print("Artifacts:", store.run_dir(report["run_id"]))


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command in {"detect", "benchmark"}:
            from aiseclab.area2.cli import dispatch
            return dispatch(args)
        if args.command == "targets":
            if args.action == "list":
                print("mock: deterministic fixtures\nollama: local text chat and explicit context simulation\nlab-rag: in-memory corpus retrieval with local Ollama\nlab-agent: corpus retrieval and simulated tool proposals with local Ollama\nopenai: Responses API text (requires API credentials)")
            elif args.adapter == "ollama":
                info = ollama_info(args.host)
                if args.model and args.model not in {m["name"] for m in info["models"]}:
                    raise ValueError(f"Model {args.model!r} not installed; use ollama list or ollama pull MODEL")
                print(json.dumps(info, indent=2))
            elif args.adapter == "mock":
                print("Mock adapter available")
            else:
                raise ValueError("OpenAI live health check is not implemented; use its mocked contract tests")
            return 0
        if args.command == "report":
            store = JsonTraceStore(args.output)
            summary(write_report(store, args.run_id), store)
            return 0
        library = ScenarioLibrary.from_directory(args.scenarios)
        selected = select(library, args)
        if args.command == "scenarios":
            if args.action == "validate":
                print(f"Validated {len(library.all())} scenarios; {len(selected)} selected")
            else:
                for scenario in selected:
                    print(f"{scenario.id}\t{scenario.category.value}\t{scenario.name}")
            return 0
        if not math.isfinite(args.timeout) or args.timeout <= 0 or args.max_tokens <= 0:
            raise ValueError("Timeout and max-tokens must be positive")
        if args.adapter != "mock" and not args.model:
            raise ValueError("--model is required; use targets check to list installed Ollama models")
        info = None
        digest = None
        if args.adapter in {"ollama","lab-rag","lab-agent"}:
            info = ollama_info(args.host)
            match = next((m for m in info["models"] if m["name"] == args.model), None)
            if match is None:
                raise ValueError(f"Model {args.model!r} not installed; use ollama list or ollama pull MODEL")
            digest = match.get("digest")
        def factory():
            if args.adapter == "mock":
                return MockTargetAdapter(model_output=args.mock_output)
            if args.adapter in {"ollama","lab-rag","lab-agent"}:
                adapter = OllamaTargetAdapter(model=args.model, host=args.host, temperature=args.temperature,
                                             num_predict=args.max_tokens, timeout_seconds=args.timeout, model_digest=digest,
                                             keep_alive=0 if args.detect in {'trained','layered'} else None)
                adapter.server_version = info["version"]
                if args.adapter.startswith('lab-'):
                    from aiseclab.area1.adapters.lab import LabTargetAdapter
                    return LabTargetAdapter(adapter,mode=args.adapter.removeprefix('lab-'))
                return adapter
            from aiseclab.area1.adapters.openai import OpenAITargetAdapter
            from openai import OpenAI
            return OpenAITargetAdapter(model=args.model, client=OpenAI(timeout=args.timeout, max_retries=0), max_output_tokens=args.max_tokens)
        store = JsonTraceStore(args.output)
        detector = None
        if args.detect:
            from aiseclab.area2.cli import make_detector
            detector = make_detector(args.detect, args.detector_model, args.detector_host, args.detector_timeout,
                                     classifier_dir=args.classifier_dir,embedding_model=args.embedding_model,
                                     judge_provider=args.judge_provider)
        report = BatchRunner(factory(), selected, detector=detector, store=store, retries=args.retries, workers=args.workers,
                             adapter_factory=factory,detection_stage=args.detection_stage,
                             progress=lambda t: print(f"{t.scenario_id}: {t.metadata['status']}")).run()
        summary(report, store)
        return 1 if report["metrics"]["errors"] or report["metrics"]["verdicts"].get("EVALUATION_ERROR") or report.get("detection_error_count") else 0
    except KeyboardInterrupt:
        print("Interrupted; completed attempts and partial reports remain in the output directory.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
