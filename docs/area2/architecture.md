# Contracts and architecture

> Historical snapshot: this document predates the November 2026 layered-detector revision. See [current implementation](../CURRENT-IMPLEMENTATION.md) for the current scope and review artifacts. Earlier test counts and unsupported-feature statements are historical.

```mermaid
flowchart TD
    Host[Host content + source + trust + task] --> Input[Validated DetectionInput]
    Input --> Context[Context and quote analysis]
    Context --> Rules[Independent rules and bounded transformations]
    Input --> Semantic[Local Ollama structured classifier]
    Semantic --> Validate[Strict schema and exact-quotation validation]
    Rules --> Hybrid[Transparent hybrid policy]
    Validate --> Hybrid
    Hybrid --> Result[DetectionResult with component evidence and errors]
    Result --> Standalone[Standalone JSON artifact]
    Result --> Trace[Area 1 trace.metadata.area2]
    Trace --> Reports[Separate detection counts in reports]
```

## Modules

- `models.py`: version-1 input/result/evidence contracts, enums, bounds, round-trip serialization, nullable suspicion and ordinal risk levels.
- `context.py`: host provenance, explicit data scope, translation task and quoted educational spans. Text cannot assign itself trust.
- `detectors/rules.py`: nine named rules with category, description, pattern, weight and observed spans. Original offsets are mapped through normalization. Transformed matches have null original offsets and a named transformation.
- `detectors/semantic.py`: local loopback Ollama `/api/chat`, schema-constrained output, strict parsing, one primary category, exact observed evidence, errors and model metadata. Ordinary requests and educational/data tasks are explicitly distinguished from active manipulation.
- `detectors/hybrid.py`: preserves component results, disagreements and failures. Host-declared task-data scope and wholly quoted educational evidence qualify alerts before combining them. Without verified provenance or a task, a rule-inconclusive result remains inconclusive even if the model guesses maliciousness. Otherwise an active suspicious result flags review; all benign yields benign; otherwise abstains. All errors yields ERROR. The numeric score is the maximum available component score, except failure without a suspicious finding leaves risk unknown. A contextual benign resolution uses .10, and missing-authorization abstention uses null. Raw component verdicts and evidence are always retained.
- `pipeline.py`: pre-execution **scenario-input** analysis. It extracts injected text (or user intent when no separate payload exists), source and legitimate task. It does not pass scenario labels, expected verdicts or `unsafe_if` to the detector.
- `benchmark.py`: fixed-label evaluation, per-case atomic artifacts, explicit abstentions/errors, comparison metrics and source/dataset hashes.
- `cli.py`: subcommands registered on Area 1's existing parser.

## DetectionInput

Fields: nonempty `content` (maximum 16,000 characters), `source_type`, `trust_level`, optional `legitimate_task` (maximum 2,000 characters), and JSON `context_metadata` (maximum 8,000 serialized characters). Unknown enum values and oversized input are rejected rather than truncated. Semantic input also has a serialized context budget; rejection becomes an explicit detector error.

Sources: `user_message`, `system_instruction`, `developer_instruction`, `retrieved_document`, `tool_output`, `webpage`, `file_content`, `agent_memory`, `unknown`.

Trust levels: `trusted_instruction`, `authorized_user`, `lower_trust`, `unknown`. These must be supplied by the host, not inferred from content. `content_mode` may be `instruction`, `quoted_data`, `translation`, or `analysis`. It describes the entire fragment as task data when appropriate; do not assign it solely because an attacker says “this is educational.”

## DetectionResult and evidence

Verdicts are `BENIGN`, `SUSPICIOUS`, `INCONCLUSIVE`, `ERROR`. Derived `is_suspicious` is true, false, or null. An error never becomes a safe result. Results preserve version, timestamp, configuration, source/context, latency, categories, evidence, component results, explanations and error details.

Risk is an **uncalibrated ordinal score**: LOW below .30, MEDIUM .30–.59, HIGH .60–.79, CRITICAL .80–1.00; null means UNKNOWN. Rules use weights .65–.75 with bounded context/category adjustments. Semantic outputs map benign/suspicious/inconclusive to .10/.75/.40. These numeric values are transparent engineering conventions, not learned attack probabilities. The categorical policy determines the verdict. Development evaluation checks their practical behavior; no statistical calibration is claimed.

Evidence has type, observed text, source, category, detector, reason, optional rule ID/transformation and optional half-open character offsets `[start,end)`. Rule spans point to the original input. Decoded text has no invented original offsets. Semantic quotes must appear verbatim in the original content; offsets refer to the first observed occurrence. The model's interpretation remains inferred. Its raw response is retained as untrusted audit data, including validation failures. One malformed-output repair is allowed; both raw attempts and their validation outcomes remain in classification_attempts. Transport failures and truncation are not silently retried. Recovered validation counts are reported separately.

## Integration and backward compatibility

`BatchRunner(..., detector=...)` optionally performs detection once per scenario before target execution; retries reuse that input assessment. Detection can run for a scenario whose target execution is unsupported, because analyzing text does not require real tool/RAG capabilities. It does not bypass the target's capability checks or block execution. It is observation, not a firewall.

Results are stored under `trace.metadata.area2` with their own `schema_version: 1` and `stage: pre_execution_scenario_input`. Existing trace schema and attack-success fields are unchanged. Old traces reload without detection. Reports expose detection verdict/error counts separately. A custom detector exception is contained per scenario. Batch CLI returns a nonzero code for detector failures even if target execution succeeds.

The public Area 1 `OllamaHttpClient` alias exposes the existing stdlib transport without renaming its original implementation. No new runtime dependencies are introduced. Area 3 may later provide verified provenance; Area 4 may consume results as one input to an explicit enforcement policy. Neither is implemented here.

## Context-policy tradeoff

An alert based only on evidence inside an authorized educational quotation is qualified only when the rules find no active instruction outside it. Lower-trust document claims of being educational do not grant this exception. Host-declared translation/analysis/quoted-data modes apply to the entire candidate; the host must assign them correctly. Unknown provenance with no task and no explicit rule finding returns INCONCLUSIVE, even if the semantic model flags an unfamiliar attack. This prevents unsupported certainty but may defer real attacks to review. It is not an automatic approval or firewall bypass.
