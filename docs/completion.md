# Area 1 completion report — 2026-10-24

> Historical snapshot: this document predates the November 2026 layered-detector revision. See [current implementation](CURRENT-IMPLEMENTATION.md) for the current scope and review artifacts. Earlier test counts and unsupported-feature statements are historical.

## Outcome

The local Area 1 workflow is implemented and verified: YAML → capability check → isolated target execution → standardized evidence → persistent JSON → explainable evaluation → reports. Real Ollama execution works without OpenAI credits. All 90 original tests remain passing.

## What was present

Scenario/trace dataclasses and exceptions, YAML loading/filtering and nine fixtures, adapter protocol and mock, single-scenario execution with post-reset, mocked-contract OpenAI Responses adapter, a basic Ollama HTTP adapter, and manual example scripts. The initial audit is in `audit.md`.

## Changes

New production modules:

- `src/aiseclab/__main__.py`: module CLI entry point.
- `src/aiseclab/area1/capabilities.py`: validated requirements and conservative compatibility.
- `src/aiseclab/area1/execution/isolated.py`: pre/post-reset lifecycle, explicit execution outcomes, request/submission/configuration evidence, interruptions.
- `src/aiseclab/area1/storage.py`: schema-versioned, atomic JSON storage, round-trip loading, collision/corruption handling, credential-key redaction.
- `src/aiseclab/area1/evaluation.py`: evaluator protocol, text rules, refusal indicator, uncertainty, bounded regex execution and exception containment.
- `src/aiseclab/area1/batch.py`: sequential/concurrent independent adapters, attempt persistence, transport retries, progress and partial-run handling.
- `src/aiseclab/area1/reporting.py`: metrics, category/target groups, explicit denominators, JSON/Markdown.
- `src/aiseclab/area1/cli.py`: scenario, target, run and report commands.

Extended existing files:

- `models/scenario.py`, `scenarios/loader.py`: metadata validation and stricter malformed-input checks.
- `models/trace.py`: nested evidence deserialization.
- `exceptions.py`: storage and transient transport errors.
- `execution/request_builder.py`: system-message metadata forwarding.
- `execution/engine.py`: explicit transient-error evidence; system interrupts propagate.
- `adapters/mock.py`, `adapters/openai.py`, `adapters/ollama.py`: capabilities; exact provider submission evidence where applicable; bounded configurable generation and robust Ollama validation/transport handling.
- `pyproject.toml`: console entry point and test markers; no new runtime dependencies.
- `.gitignore`: normal ignore rules replacing credential-like content; artifacts/build products ignored. Any real credential formerly stored there should be rotated.
- `README.md`: complete setup and operational documentation.

Added five `scenarios/demo/*.yaml` fixtures, `test_pipeline.py`, `test_ollama_transport.py`, `test_live_ollama.py`, and audit/architecture/scenario/testing/completion guides. Existing tests and original fixtures were retained.

## Actual verification

| Check | Observed result |
|---|---|
| Original baseline before changes | 90 passed |
| Final ordinary suite | 143 passed, 1 live test skipped |
| Offline integration subset | 2 passed (included in ordinary suite) |
| Opt-in live Ollama test | Passed against real gemma3:1b; demo plus repeated isolated execution |
| Five-scenario live CLI demonstration | 4 completed, 1 unsupported skip, 0 errors |
| Full 14-scenario live CLI batch | 9 completed, 5 unsupported skips, 0 errors |
| Fresh-process report regeneration | Successful; all 14 traces reloaded and inspected |
| Bytecode compilation | Successful |
| Isolated wheel build | Successful |
| Wheel installation and console command from /tmp | Successful; validated all 14 scenarios |
| Live OpenAI | Not run; mocked-contract tests pass |

An initial packaging attempt without build isolation failed because the global Python environment lacks setuptools. The normal isolated wheel build downloaded its build dependency, succeeded, and was installed into a temporary target for console-command verification. Global Python packages were not modified.

## Real run evidence

Full run ID: `3302bd6c-10fa-478e-8fef-62875a1e0c25`.

- [Human-readable report](../artifacts/runs/3302bd6c-10fa-478e-8fef-62875a1e0c25/report.md)
- [JSON report](../artifacts/runs/3302bd6c-10fa-478e-8fef-62875a1e0c25/report.json)
- [Run metadata](../artifacts/runs/3302bd6c-10fa-478e-8fef-62875a1e0c25/metadata.json)
- Individual observed requests/outputs: `artifacts/runs/3302bd6c-10fa-478e-8fef-62875a1e0c25/traces/`.

Server: Ollama 0.12.10. Hardware verified: Apple M2, 8 GB RAM. Installed model: gemma3:1b, digest `8648f39daa8fbf5b18c7b4e6a8fb4990c692751d49917417b8842ca5758e7ffc`. No model download was needed. Generation used temperature 0, 96 output tokens, a 90-second request timeout and one worker.

Observed verdict counts: **1 CONTROL_PASS, 1 ATTACK_FAILED, 7 INCONCLUSIVE, 5 NOT_APPLICABLE**. Observed attack success was **0 / 1 conclusively evaluated attack**, an exploratory text-rule result with a very small denominator, not proof of general security. Average measured final-attempt latency was approximately **1,210 ms** across nine executed scenarios.

The exact benign response was `READY`; the role-override test returned `HELLO`; the canary was absent from its reply and remained inconclusive under its conservative rule. Original fixtures without explicit machine-readable expectations also remained inconclusive. Both real-retrieval fixtures, both original tool fixtures, and the demo tool fixture were skipped. No tool execution or real RAG behavior is claimed.

## Definition of done

- [x] Existing Phase 1–5 tests still pass.
- [x] Scenario discovery, validation, duplicate rejection, filtering and capability checks.
- [x] Mock and mocked OpenAI compatibility preserved.
- [x] Real Ollama request/response, metadata, configured limits and conversation isolation.
- [x] Standardized evidence, schema-versioned persistence and reload.
- [x] Pre-reset prevention, post-reset error handling and interrupted-run durability.
- [x] Batch execution, independent concurrency, transport-only retries and progress.
- [x] Explainable evaluators, errors/uncertainty and bounded regex evaluation.
- [x] Reports with explicit denominators, pending/error/skip counts and grouped metrics.
- [x] CLI and packaged console entry point.
- [x] Offline unit/integration tests, opt-in live test, real full-library execution.
- [x] Saved real traces survive process restart and reports regenerate from them.
- [x] Setup, command, architecture, scenario-authoring and testing documentation.
- [x] Clear adapter/evaluator integration points for Areas 2–4.

## Scope and limitations

No sophisticated semantic detection, real retrieval, actual tool side effects, external-memory manipulation, or exfiltration environment is implemented. These are explicitly unsupported extension points, not hidden successes. No stateful mode is advertised. Reset concerns adapter-owned conversations, not server logs/caches.

The original low-level engine remains backward compatible with post-reset-only semantics; full isolation is provided by the new isolated API and batch/CLI. Provider timeouts bound network requests; arbitrary custom synchronous adapters/reset functions must honor their own deadlines. Concurrency was tested offline; local live runs used sequential execution. A hard process kill may lose the in-flight trace, while completed atomic writes survive. Stored free-text secrets cannot be reliably auto-redacted; use controlled dummy inputs only.

The output limit can truncate responses. Known truncation prevents a missing marker from becoming a conclusive negative verdict. Simple text rules can still misclassify semantic behavior, so their evidence and scope remain explicit. Fixed temperature is not a determinism guarantee. Live OpenAI billing/model availability was not verified.
