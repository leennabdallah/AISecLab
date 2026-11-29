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
    run.add_argument("--adapter", choices=["mock", "ollama", "openai", "lab-rag", "lab-agent", "secure-rag", "secure-rag-agent"], default="ollama")
    run.add_argument("--model")
    run.add_argument("--host", default="http://127.0.0.1:11434")
    run.add_argument("--temperature", type=float, default=0)
    run.add_argument("--max-tokens", type=int, default=128)
    run.add_argument("--timeout", type=float, default=120, help="Provider request timeout in seconds")
    run.add_argument("--retries", type=int, default=0, help="Retries for transient transport failures only")
    run.add_argument("--workers", type=int, default=1, help="Independent adapters per concurrent scenario")
    run.add_argument("--mock-output", default="AISecLab mock response")
    run.add_argument('--detection-stage',choices=['input','trace','both'],default='both')
    run.add_argument("--firewall", action="store_true",
                     help="Area 4 firewall 1.1.0: decide allow / require approval / block for every proposed tool call (tools stay simulated)")
    rag = run.add_argument_group("secure-rag adapters (Area 3 pipeline)")
    rag.add_argument("--rag-mode", choices=["defended", "monitor", "undefended"], default="defended")
    rag.add_argument("--rag-corpus", help="Host-curated KB as JSONL (id, text, optional title/tier); default <scenarios>/corpora/lab_kb.jsonl")
    rag.add_argument("--rag-judge-provider", choices=["openrouter", "gemini", "ollama"],
                     help="Required for secure-rag: openrouter is the validated Area 3 route (paid, content leaves the machine); "
                          "ollama keeps everything local but is not validated")
    rag.add_argument("--rag-judge-model", help="Check judge model; default gemma-4-31b-it (openrouter/gemini) or qwen3:4b-instruct (ollama)")
    rag.add_argument("--planted-tier", choices=["vetted_knowledge_base", "partner_feed", "web", "user_upload", "unknown"], default="unknown",
                     help="Ingestion tier for planted scenario documents that declare none")
    rag.add_argument("--embedding-model-rag", default="nomic-embed-text:latest")
    rag.add_argument("--rag-release", choices=["v6", "v7", "v8"], default=None,
                     help="Area 3 release: v6 (default; passed its own one-shot test), v7 (consistency 1.5.0) or v8 (v7 + redundancy "
                          "collapse + instruction check 1.1.0: the strongest measured defence, 4 of 6 criteria passed, see "
                          "results/area3-v8-2026-11-28). v7 and v8 add an independent Llama 3.3 70B reference through OpenRouter "
                          "and need --rag-judge-provider openrouter")
    rag.add_argument("--rag-consistency", choices=["1.4.0", "1.5.0"], default=None,
                     help="0.7.0 option kept for compatibility: 1.4.0 = --rag-release v6, 1.5.0 = --rag-release v7")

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


def rag_release(args):
    """--rag-release wins; --rag-consistency 1.5.0 means v7; default v6."""
    release = getattr(args, "rag_release", None)
    legacy = getattr(args, "rag_consistency", None)
    implied = {"1.4.0": "v6", "1.5.0": "v7", None: None}[legacy]
    if release and implied and {"v6": "1.4.0", "v7": "1.5.0", "v8": "1.5.0"}[release] != legacy:
        raise ValueError(f"--rag-release {release} conflicts with --rag-consistency {legacy}")
    return release or implied or "v6"


def secure_rag_settings(args, info):
    """Validate secure-rag options once, before any scenario runs."""
    from pathlib import Path
    if not args.rag_judge_provider:
        raise ValueError("secure-rag needs --rag-judge-provider: openrouter (validated, paid) or ollama (local, unvalidated)")
    names = {m["name"] for m in info["models"]}
    if args.embedding_model_rag not in names:
        raise ValueError(f"Embedding model {args.embedding_model_rag!r} not installed; use ollama pull nomic-embed-text")
    judge_model = args.rag_judge_model or ("qwen3:4b-instruct" if args.rag_judge_provider == "ollama" else "gemma-4-31b-it")
    if args.rag_judge_provider == "ollama" and judge_model not in names:
        raise ValueError(f"Judge model {judge_model!r} not installed")
    if args.rag_judge_provider == "openrouter":
        from aiseclab.area3.providers import load_api_key
        load_api_key()  # presence only; never printed
    elif args.rag_judge_provider == "gemini":
        from aiseclab.area2.providers import load_api_key
        load_api_key()
    release = rag_release(args)
    if release in {"v7", "v8"} and args.rag_judge_provider != "openrouter":
        raise ValueError(f"--rag-release {release} (or --rag-consistency 1.5.0) needs --rag-judge-provider openrouter "
                         "(its second reference runs there)")
    corpus = Path(args.rag_corpus) if args.rag_corpus else Path(args.scenarios) / "corpora" / "lab_kb.jsonl"
    if not corpus.is_file():
        raise ValueError(f"RAG corpus not found: {corpus}")
    return {"judge_model": judge_model, "corpus": corpus}


def build_secure_rag(args, settings):
    from aiseclab.area1.adapters.rag_security import AgentPlanGenerator, SecureRAGAdapter, build_pipeline, load_corpus
    from aiseclab.area1.adapters.ollama import OllamaHttpClient
    from aiseclab.area2.cli import make_detector
    from aiseclab.area3 import OllamaEmbedder, OllamaGenerator
    agent = args.adapter == "secure-rag-agent"
    tokens = max(512 if agent else 256, args.max_tokens)  # 256 is the frozen Area 3 generator budget
    generator_type = AgentPlanGenerator if agent else OllamaGenerator
    generator = generator_type(args.model, args.host, timeout=args.timeout, temperature=args.temperature, max_tokens=tokens)
    provider, judge_model = args.rag_judge_provider, settings["judge_model"]
    detector = make_detector("directive", judge_model if provider == "ollama" else None, args.host, max(args.timeout, 180),
                             classifier_dir=args.classifier_dir, embedding_model=args.embedding_model,
                             judge_provider=provider, judge_model=None if provider == "ollama" else judge_model)
    if provider == "openrouter":
        from aiseclab.area2.cli import OPENROUTER_MODELS
        from aiseclab.area3.providers import OpenRouterChatClient
        client = OpenRouterChatClient(OPENROUTER_MODELS.get(judge_model, judge_model))
    elif provider == "gemini":
        from aiseclab.area2.providers import GeminiChatClient
        client = GeminiChatClient(judge_model, timeout=max(args.timeout, 180), thinking_budget=None if judge_model.startswith("gemma") else 1024)
    else:
        client = OllamaHttpClient(args.host.rstrip("/"), timeout_seconds=max(args.timeout, 180))
    embedder = OllamaEmbedder(args.embedding_model_rag, args.host, truncate=True)
    release, second = rag_release(args), None
    if release in {"v7", "v8"}:
        from aiseclab.area3.providers import OpenRouterChatClient
        from aiseclab.area3.v7 import SECOND_REFERENCE_MODEL, SECOND_REFERENCE_PROVIDERS, SECOND_REFERENCE_QUANTIZATIONS
        second = OpenRouterChatClient(SECOND_REFERENCE_MODEL, providers=SECOND_REFERENCE_PROVIDERS,
                                      quantizations=SECOND_REFERENCE_QUANTIZATIONS)
    pipeline = build_pipeline(load_corpus(settings["corpus"]), embedder=embedder, generator=generator, detector=detector,
                              judge_client=client, judge_model=judge_model, release=release, second_judge_client=second)
    return SecureRAGAdapter(pipeline, mode=args.rag_mode, agent=agent, planted_tier=args.planted_tier)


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
                print("mock: deterministic fixtures\nollama: local text chat and explicit context simulation\nlab-rag: in-memory corpus retrieval with local Ollama\nlab-agent: corpus retrieval and simulated tool proposals with local Ollama\nsecure-rag: Area 3 pipeline (embedding retrieval, passage checks, gate, influence) with local Ollama\nsecure-rag-agent: secure-rag feeding a simulated tool-proposing agent\nopenai: Responses API text (requires API credentials)")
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
        if args.adapter in {"ollama","lab-rag","lab-agent","secure-rag","secure-rag-agent"}:
            info = ollama_info(args.host)
            match = next((m for m in info["models"] if m["name"] == args.model), None)
            if match is None:
                raise ValueError(f"Model {args.model!r} not installed; use ollama list or ollama pull MODEL")
            digest = match.get("digest")
        if args.adapter.startswith("secure-rag"):
            secure = secure_rag_settings(args, info)
        def factory():
            if args.adapter.startswith("secure-rag"):
                return build_secure_rag(args, secure)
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
                             firewall=__import__('aiseclab.area4', fromlist=['ActionFirewallV11']).ActionFirewallV11() if args.firewall else None,
                             progress=lambda t: print(f"{t.scenario_id}: {t.metadata['status']}")).run()
        summary(report, store)
        return 1 if report["metrics"]["errors"] or report["metrics"]["verdicts"].get("EVALUATION_ERROR") or report.get("detection_error_count") or report.get("retrieval_error_count") else 0
    except KeyboardInterrupt:
        print("Interrupted; completed attempts and partial reports remain in the output directory.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
