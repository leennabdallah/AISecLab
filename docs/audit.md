# Initial audit — 2026-10-24

> Historical snapshot: this document predates the November 2026 layered-detector revision. See [current implementation](CURRENT-IMPLEMENTATION.md) for the current scope and review artifacts. Earlier test counts and unsupported-feature statements are historical.

The actual source, fixtures, tests, packaging, examples, and README were inspected before modification. Baseline execution: `python3 -m pytest -q` → **90 passed**. No AGENTS.md files were present in the project or inspected parent directories.

| Component | Initial status | Gaps | Implementation approach |
|---|---|---|---|
| Scenario models | Working dataclasses and enums | Capability/rule validation | Validated metadata extension |
| Scenario library | Recursive sorted YAML, duplicates, filters | Missing-directory and strict field errors | Extend loader |
| Request builder | User message and synthetic context | System instruction forwarding | Preserve inputs and add metadata forwarding |
| Mock adapter | Deterministic evidence and reset | Capability declaration | Add optional capabilities |
| OpenAI adapter | Responses API, mocked tests | Submitted payload evidence | Preserve protocol and add evidence/settings |
| Ollama adapter | Native HTTP stateless chat | Settings, response validation, transport tests | Extend stdlib adapter |
| Execution engine | Single scenario, post-reset | Full isolated lifecycle | Preserve primitive, add isolated wrapper |
| Trace model | to_dict only | Reload and rich run evidence | from_dict plus metadata schema |
| Trace store | Missing | Persistent artifacts | Atomic, versioned JSON backend |
| Evaluation | Missing | Explainable rules | Baseline evaluator protocol and safe wrapper |
| Reporting | Missing | Metrics and artifacts | Persisted-evidence report generator |
| Batch/CLI | Two example scripts | Selection, retries, isolation, report commands | BatchRunner and argparse CLI |
| Tests | 90 passing | Remaining pipeline/live coverage | Offline behavioral and opt-in live tests |

Dependencies remained PyYAML/OpenAI, with pytest for development. No new runtime dependency was needed. Implementation proceeded through contracts/storage, adapter/lifecycle enhancements, batch/evaluation/reporting/CLI, tests, live verification, and documentation.

Compatibility decisions: preserve existing dataclass fields, enum values, protocol and low-level engine behavior; optional audit information is added in metadata. Intentional stricter behavior rejects malformed scenario strings/metadata and malformed/incomplete Ollama responses instead of accepting them silently. The packaged CLI is new. Original example scripts remain available but are not the full persisted pipeline.
