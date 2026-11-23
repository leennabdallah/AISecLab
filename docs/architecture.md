# Architecture and integration contracts

> Historical snapshot: this document predates the November 2026 layered-detector revision. See [current implementation](CURRENT-IMPLEMENTATION.md) for the current scope and review artifacts. Earlier test counts and unsupported-feature statements are historical.

```mermaid
flowchart TD
    YAML[YAML scenario library] --> Loader[Loader and validation]
    Loader --> Batch[BatchRunner]
    Batch --> Cap[Capability check]
    Cap -->|unsupported| Skip[Skipped trace]
    Cap -->|supported| Before[Pre-reset]
    Before --> Builder[ScenarioRequestBuilder]
    Builder --> Engine[ExecutionEngine]
    Engine --> Adapter[Mock / Ollama / OpenAI adapter]
    Adapter --> Evidence[TargetResponse evidence]
    Evidence --> After[Post-reset and standardized Trace]
    After --> Eval[Evaluator]
    Skip --> Eval
    Eval --> Store[Atomic versioned JSON store]
    Store --> Report[Reports and metrics]
```

## Responsibilities

`Scenario` describes an input, intent, human-readable unsafe condition, and optional capability/evaluation metadata. `ScenarioLoader` validates YAML; `ScenarioLibrary` provides ordered discovery, duplicate rejection, lookup and filtering. No provider logic belongs here.

`TargetRequest` is a provider-neutral request. `ScenarioRequestBuilder` supports user messages and synthetic context packaging. `TargetAdapter` keeps the original structural protocol (`name`, `target_name`, `run`, `reset`). Optional `capabilities`, `configuration`, and `last_submission` attributes add compatibility checks and auditable provider evidence without breaking old implementations. Legacy adapters default conservatively to user-message capability.

`TargetResponse` is returned evidence, not an evaluation. Tool-call objects are representations; the harness never executes them. Ollama's `last_submission` captures the exact non-streaming `/api/chat` payload. OpenAI captures its Responses API arguments. Request submission records an attempt, not proof that a remote server processed it. Provider metadata holds available token counts/durations and completion reason. Unknown data is not fabricated.

`ExecutionEngine.run` remains the Phase 4 primitive. `execution.isolated.execute` layers capability checks, pre-reset, scenario/hash/request evidence, execution status, reset results and configuration onto it. Failure to reset before an attempt prevents submission. A failed post-reset marks the attempt as an error and prevents retry; each later scenario must pass its own pre-reset. Interrupts propagate after current evidence is saved by the runner. A hard process kill cannot guarantee completion of the in-flight trace, but already-published files remain intact.

`BatchRunner` is sequential by default. Retries create independent saved traces and are allowed only for `TransientAdapterError`; no response-based cherry-picking occurs. Concurrency requires a factory returning distinct adapters and does not share conversations. Custom concurrent evaluators must themselves be thread-safe. On Ctrl-C, already-running concurrent requests can take up to their configured provider timeouts to finish; sequential mode gives the clearest interruption behavior.

`Trace` retains its existing fields. Version 1's additional audit fields live in `trace.metadata`; `execution.run_id` is the batch ID and `trace_id` identifies an attempt. Storage wraps it in `schema_version: 1`. `Trace.from_dict` reconstructs nested evidence and timestamps. `JsonTraceStore` publishes a temp file with an atomic hard link (create-only) or atomic replace for derived reports/metadata. UUIDs and constrained path identifiers prevent accidental collisions/path traversal. Report regeneration fails explicitly on corrupt evidence rather than silently omitting it.

`Evaluator.evaluate(scenario, trace)` is an extension point. The baseline returns evaluator identity/version, detection signal, verdict, supporting text, uncertainty and error. The safe wrapper converts exceptions into `EVALUATION_ERROR`. Regex matching runs in a separate Python process with a one-second timeout; scenario/model text is passed as JSON, never executable code. Exact/contains/regex rules concern observable output only. Refusal is an indicator, not a security verdict. Missing markers are inconclusive by default, and known token truncation prevents negative conclusions.

`reporting` reads persisted traces, chooses the latest attempt for each sequence, groups by category/target, and uses explicit denominators. It does not call a target or infer external actions.

## Interfaces for Areas 2–4

- Area 2 can implement `Evaluator` using original input, injected content, returned text, and provenance, while retaining its own version and supporting evidence.
- Area 3 now supplies that adapter: `adapters/rag_security.py` (`secure-rag`, `secure-rag-agent`) runs the Area 3 pipeline with genuine embedding retrieval and host provenance and advertises `retrieval` (plus `tools`/`data_exfiltration` for the simulated agent). See [AREAS-1-3-INTEGRATION.md](AREAS-1-3-INTEGRATION.md). Synthetic context through the plain text adapters still does not claim it.
- Area 4 can supply a separately controlled agent adapter returning actual proposed calls and observed outcomes. Advertising `tools` requires a verified execution environment; text claiming an action occurred is insufficient. A custom evaluator can assess genuine evidence without changing batch/storage/report infrastructure.

New verdict taxonomies should be coordinated with report aggregation; unknown verdicts remain visible in raw verdict counts but do not enter the baseline attack-success denominator.

## Provider reference

The Ollama payload follows the official [chat API specification](https://github.com/ollama/ollama/blob/main/docs/api.md): roles in `messages`, `stream: false`, and generation options under `options`. The locally observed server version and model digest are persisted by CLI runs.
