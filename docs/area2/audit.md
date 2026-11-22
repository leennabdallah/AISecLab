# Repository audit and integration plan

> Historical snapshot: this document predates the November 2026 layered-detector revision. See [current implementation](../CURRENT-IMPLEMENTATION.md) for the current scope and review artifacts. Earlier test counts and unsupported-feature statements are historical.

Baseline before Area 2: **143 tests passed, 1 opt-in live test skipped**. This was re-run from the actual project root (`area 1`) using its pytest configuration. Source files, stored traces, adapters, execution lifecycle, evaluator, storage, reporting, CLI, fixtures and packaging were inspected.

| Component | Exists? | Reusable? | Required change |
|---|---|---|---|
| Scenario model/library | Yes | Yes | Extract payload and source without exposing attack labels |
| Trace model/store | Yes | Yes | Add optional versioned area2 metadata; preserve existing schema |
| Ollama adapter/HTTP transport | Yes | Yes | Expose existing transport alias; classifier uses constrained output |
| Evaluation infrastructure | Yes | Yes | Keep target attack success separate from input detection |
| Detection models | No | New | Verdict, uncertainty, categories, observed evidence, inference and errors |
| Context metadata | Partial | Yes | Host-assigned source, trust, task and data scope |
| CLI | Yes | Yes | detect / benchmark subcommands and optional --detect on run |
| Fixtures | Area 1 only | Partial | Add 100 fixed-label synthetic detection cases |

Implementation order: contracts/context/rules → semantic/hybrid → trace and CLI integration → dataset/metrics → offline tests → development model selection → frozen held-out benchmark → combined live demonstration → submission review.

No new repository was created. The package remains under `area 1/src/aiseclab/`, with `area1` and `area2` as sibling Python packages. The existing directory name is retained to avoid breaking the user's installation and commands.

## Proposal alignment

The supplied proposal's sections 4.1 and 4.2 describe repeatable security testing and contextual AI-based manipulation detection. These are the Areas 1–2 delivery scope. The proposal's full demonstration additionally requires a RAG environment, a tool-using agent, retrieval influence tracking, and runtime allow/block/approval decisions. Those belong to the later Areas 3–4 integration and are not claimed by the current chat-only target demonstration.

Area 1 records target outputs and supports tool-evidence contracts; current real target adapters do not execute tools. Area 2 detects input manipulation and exposes risk/evidence for later consumers; it does not enforce a firewall. This boundary is retained rather than presenting skipped tool/RAG cases as completed experiments.
