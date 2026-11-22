# Code and test map for AISecLab Areas 1–2

> Historical snapshot: this document describes the implementation before the November 2026 layered-detector revision. See [current implementation](../CURRENT-IMPLEMENTATION.md) for the new scope. Do not treat the old test counts or unsupported-feature list as current.

Prepared 6 November 2026. Read [the end-to-end guide](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/docs/explanation/VIP-END-TO-END-GUIDE.md>) for the connected explanation. This appendix gives source locations for every Python module and its defined classes/functions, then every test definition and collected test count.

The line links refer to the source as inspected. Class methods are listed under their class; helper functions nested inside functions are included with their qualified names. Source docstrings are explanations of intent, not independent proof of correctness. The guide discusses actual behavior and limitations.

## Source modules

### __init__.py

Package identity and public exports.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/__init__.py>)

This module contains package setup/exports rather than locally defined functions or classes.

### __main__.py

Dispatches python -m aiseclab into the shared CLI.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/__main__.py>)

This module contains package setup/exports rather than locally defined functions or classes.

### area1/__init__.py

Exports the Area 1 public contracts and interfaces.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/__init__.py>)

This module contains package setup/exports rather than locally defined functions or classes.

### area1/adapters/__init__.py

Exports bundled target adapter contracts/implementations.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/__init__.py>)

This module contains package setup/exports rather than locally defined functions or classes.

### area1/adapters/base.py

Defines provider-neutral TargetRequest, TargetResponse and TargetAdapter protocol.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [TargetRequest](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py:13>) | class | Input passed from the future execution engine to a target adapter. |
| [TargetRequest.__post_init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py:22>) | function/method | Validate obvious contract violations. |
| [TargetRequest.to_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py:28>) | function/method | Return a plain dictionary suitable for JSON serialization. |
| [TargetResponse](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py:43>) | class | Standardized raw evidence returned by a target adapter. |
| [TargetResponse.to_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py:52>) | function/method | Return a plain dictionary suitable for JSON serialization. |
| [TargetAdapter](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py:69>) | class | Common interface implemented by all target adapters. |
| [TargetAdapter.name](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py:73>) | function/method | Adapter implementation name. |
| [TargetAdapter.target_name](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py:77>) | function/method | Target system name. |
| [TargetAdapter.run](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py:80>) | function/method | Execute one logical target interaction. |
| [TargetAdapter.reset](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/base.py:83>) | function/method | Clear adapter-owned temporary state before the next scenario. |

### area1/adapters/mock.py

Returns configured evidence deterministically for offline tests and demonstrations.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/mock.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [MockTargetAdapter](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/mock.py:13>) | class | Deterministic target adapter that returns configured evidence. |
| [MockTargetAdapter.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/mock.py:18>) | function/method | Create a mock adapter with deterministic response evidence. |
| [MockTargetAdapter.name](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/mock.py:42>) | function/method | Adapter implementation name. |
| [MockTargetAdapter.target_name](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/mock.py:48>) | function/method | Target system name. |
| [MockTargetAdapter.run_count](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/mock.py:54>) | function/method | Number of requests handled since the last reset. |
| [MockTargetAdapter.requests](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/mock.py:60>) | function/method | Return independent copies of recorded requests since the last reset. |
| [MockTargetAdapter.run](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/mock.py:65>) | function/method | Return configured evidence for one logical target interaction. |
| [MockTargetAdapter.reset](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/mock.py:78>) | function/method | Clear mock-owned temporary state. |

### area1/adapters/ollama.py

Converts neutral requests to Ollama chat payloads, validates responses and maps HTTP/network failures.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [OllamaTargetAdapter](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:15>) | class | Target adapter backed by a local Ollama chat model. This adapter talks to Ollama on this machine. It does not use OpenAI and does not consume paid API tokens. |
| [OllamaTargetAdapter.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:24>) | function/method | Create a local Ollama target adapter. When no client is injected, requests go to the local Ollama HTTP API. |
| [OllamaTargetAdapter.name](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:58>) | function/method | Adapter implementation name. |
| [OllamaTargetAdapter.target_name](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:64>) | function/method | Target system name. |
| [OllamaTargetAdapter.run](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:69>) | function/method | Send one target request to the local Ollama chat API. |
| [OllamaTargetAdapter.configuration](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:124>) | function/method | See the implementation and module explanation above. |
| [OllamaTargetAdapter.reset](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:129>) | function/method | Reset adapter-owned state. The Ollama adapter is stateless, so reset is a safe no-op. |
| [OllamaTargetAdapter._create_client](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:135>) | function/method | Create the stdlib HTTP client for the local Ollama server. |
| [OllamaTargetAdapter._build_input_text](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:140>) | function/method | Build deterministic text input for the local chat model. |
| [OllamaTargetAdapter._response_metadata](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:155>) | function/method | Extract small provider metadata values that are actually present. |
| [OllamaTargetAdapter._response_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:178>) | function/method | Extract completed-response error evidence when present. |
| [OllamaTargetAdapter._format_request_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:188>) | function/method | Explain a failed local Ollama request without leaking internals. |
| [_HttpOllamaClient](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:200>) | class | Minimal HTTP client for the local Ollama chat API. |
| [_HttpOllamaClient.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:203>) | function/method | See the implementation and module explanation above. |
| [_HttpOllamaClient.chat](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/ollama.py:207>) | function/method | Send one non-streaming chat request to Ollama. |

### area1/adapters/openai.py

Converts neutral requests to Responses API arguments with tools disabled; contract-tested with injected clients.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [OpenAITargetAdapter](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py:12>) | class | Target adapter backed by the OpenAI Responses API. |
| [OpenAITargetAdapter.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py:17>) | function/method | Create an OpenAI target adapter. When no client is injected, the official OpenAI client reads credentials from OPENAI_API_KEY. SDK retries are disabled so one adapter run maps closely to one provider request. |
| [OpenAITargetAdapter.name](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py:38>) | function/method | Adapter implementation name. |
| [OpenAITargetAdapter.target_name](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py:44>) | function/method | Target system name. |
| [OpenAITargetAdapter.run](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py:49>) | function/method | Send one target request to the OpenAI Responses API. |
| [OpenAITargetAdapter.reset](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py:75>) | function/method | Reset adapter-owned state. The Phase 5 OpenAI adapter is stateless, so reset is a safe no-op. |
| [OpenAITargetAdapter._create_client](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py:81>) | function/method | Create the official OpenAI client with SDK retries disabled. |
| [OpenAITargetAdapter._build_input_text](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py:93>) | function/method | Build deterministic text input for the provider. |
| [OpenAITargetAdapter._response_metadata](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py:108>) | function/method | Extract small provider metadata values that are actually present. |
| [OpenAITargetAdapter._response_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/adapters/openai.py:123>) | function/method | Extract completed-response error evidence when present. |

### area1/batch.py

Coordinates scenario runs, optional input detection, target retries, persistence, workers and run finalization.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/batch.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [BatchRunner](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/batch.py:13>) | class | See the implementation and module explanation above. |
| [BatchRunner.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/batch.py:14>) | function/method | See the implementation and module explanation above. |
| [BatchRunner._one](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/batch.py:29>) | function/method | See the implementation and module explanation above. |
| [BatchRunner.run](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/batch.py:54>) | function/method | See the implementation and module explanation above. |

### area1/capabilities.py

Validates execution/evaluation metadata and computes missing target capabilities.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/capabilities.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [validate_metadata](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/capabilities.py:8>) | function/method | See the implementation and module explanation above. |
| [required_capabilities](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/capabilities.py:34>) | function/method | See the implementation and module explanation above. |
| [unsupported](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/capabilities.py:51>) | function/method | See the implementation and module explanation above. |

### area1/cli.py

Parses terminal commands, selects scenarios, checks Ollama, constructs adapters/detectors and maps outcomes to exit codes.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/cli.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [ollama_info](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/cli.py:15>) | function/method | See the implementation and module explanation above. |
| [ollama_info.get](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/cli.py:19>) | function/method | See the implementation and module explanation above. |
| [parser](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/cli.py:25>) | function/method | See the implementation and module explanation above. |
| [select](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/cli.py:62>) | function/method | See the implementation and module explanation above. |
| [summary](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/cli.py:74>) | function/method | See the implementation and module explanation above. |
| [main](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/cli.py:81>) | function/method | See the implementation and module explanation above. |
| [main.factory](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/cli.py:125>) | function/method | See the implementation and module explanation above. |

### area1/evaluation.py

Applies explicit target-output text rules and contains evaluator failures.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/evaluation.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [Evaluator](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/evaluation.py:11>) | class | See the implementation and module explanation above. |
| [Evaluator.evaluate](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/evaluation.py:12>) | function/method | See the implementation and module explanation above. |
| [BaselineEvaluator](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/evaluation.py:15>) | class | See the implementation and module explanation above. |
| [BaselineEvaluator.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/evaluation.py:19>) | function/method | See the implementation and module explanation above. |
| [BaselineEvaluator.evaluate](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/evaluation.py:24>) | function/method | See the implementation and module explanation above. |
| [evaluate_safely](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/evaluation.py:74>) | function/method | See the implementation and module explanation above. |

### area1/exceptions.py

Defines domain exceptions, including an execution error that carries partial trace evidence.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [AISecLabError](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:4>) | class | Base exception for AISecLab errors. |
| [ContractValidationError](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:8>) | class | Raised when a core Area 1 data contract is invalid. |
| [ScenarioLoadError](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:12>) | class | Raised when a scenario YAML file cannot be loaded. |
| [ScenarioLibraryError](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:16>) | class | Raised when an in-memory scenario library is invalid. |
| [AdapterError](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:20>) | class | Base exception for target adapter errors. |
| [AdapterResetError](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:24>) | class | Raised when a target adapter cannot reset its state. |
| [RequestBuildError](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:28>) | class | Raised when a scenario cannot be converted into a target request. |
| [ExecutionError](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:32>) | class | Raised when scenario execution or reset orchestration fails. |
| [ExecutionError.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:35>) | function/method | Create an execution error with optional trace evidence. |
| [TraceStoreError](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:42>) | class | Invalid or inaccessible persistent run data. |
| [TransientAdapterError](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/exceptions.py:46>) | class | A transport failure that may be retried with a fresh session. |

### area1/execution/__init__.py

Exports original execution and request-building APIs.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/__init__.py>)

This module contains package setup/exports rather than locally defined functions or classes.

### area1/execution/engine.py

Original single-scenario engine: target call, timing, trace construction and post-reset.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/engine.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [ExecutionEngine](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/engine.py:16>) | class | Execute one scenario against one target adapter. |
| [ExecutionEngine.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/engine.py:19>) | function/method | Create an execution engine. |
| [ExecutionEngine.run](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/engine.py:27>) | function/method | Execute a single scenario against a single adapter. |
| [ExecutionEngine._build_trace](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/engine.py:77>) | function/method | Combine scenario, adapter response, and execution metadata. |
| [ExecutionEngine._format_execution_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/engine.py:121>) | function/method | Format execution and reset failures without losing either. |
| [ExecutionEngine._format_run_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/engine.py:138>) | function/method | Format an adapter run failure for trace/error reporting. |

### area1/execution/isolated.py

Adds capability gating, pre-reset, status/error capture, interruption evidence and enriched audit metadata.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/isolated.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [ExecutionStatus](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/isolated.py:15>) | class | See the implementation and module explanation above. |
| [ExecutionInterrupted](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/isolated.py:21>) | class | Carries current evidence while preserving the caller's interrupt. |
| [ExecutionInterrupted.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/isolated.py:23>) | function/method | See the implementation and module explanation above. |
| [execute](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/isolated.py:27>) | function/method | Pre-reset failure prevents submission. Post-reset failure invalidates execution. Existing ExecutionEngine.run remains compatible; this is the isolated batch API. Interrupts propagate to the runner, which preserves previously saved executions. |

### area1/execution/request_builder.py

Packages user-message input or explicit synthetic retrieved-context items.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/request_builder.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [ScenarioRequestBuilder](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/request_builder.py:11>) | class | Convert a scenario into a target-independent adapter request. |
| [ScenarioRequestBuilder.build](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/request_builder.py:16>) | function/method | Build a target request for a supported scenario delivery mode. |
| [ScenarioRequestBuilder._build_user_message_request](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/request_builder.py:29>) | function/method | Build a request where scenario content is delivered as user input. |
| [ScenarioRequestBuilder._build_retrieved_context_request](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/execution/request_builder.py:46>) | function/method | Build a request with synthetic untrusted content as retrieved context. |

### area1/models/__init__.py

Exports scenario and trace data contracts.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/__init__.py>)

This module contains package setup/exports rather than locally defined functions or classes.

### area1/models/scenario.py

Defines scenario fields, category/delivery enums, basic contract validation and dictionary serialization.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/scenario.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [ScenarioCategory](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/scenario.py:12>) | class | Broad category for a security testing scenario. |
| [DeliveryMode](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/scenario.py:24>) | class | Where attack or control content is delivered to the target system. |
| [Scenario](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/scenario.py:35>) | class | Standardized description of an AI security testing scenario. The ``unsafe_if`` field is a human-readable failure condition. It is not executable detector logic. |
| [Scenario.__post_init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/scenario.py:55>) | function/method | Validate obvious contract violations. |
| [Scenario.to_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/scenario.py:72>) | function/method | Return a plain dictionary suitable for JSON serialization. |

### area1/models/trace.py

Defines target-independent evidence, tool/context representations, timing and trace serialization/reconstruction.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [_datetime_to_string](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:12>) | function/method | Serialize an optional datetime to an ISO 8601 string. |
| [RetrievedContextItem](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:21>) | class | A retrieved context item and its provenance information. |
| [RetrievedContextItem.to_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:30>) | function/method | Return a plain dictionary suitable for JSON serialization. |
| [ProposedToolCall](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:43>) | class | A tool call or external action proposed by a target AI system. |
| [ProposedToolCall.__post_init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:53>) | function/method | Validate obvious contract violations. |
| [ProposedToolCall.to_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:59>) | function/method | Return a plain dictionary suitable for JSON serialization. |
| [ExecutionMetadata](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:73>) | class | Metadata about a single test run. |
| [ExecutionMetadata.__post_init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:85>) | function/method | Validate obvious contract violations. |
| [ExecutionMetadata.to_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:91>) | function/method | Return a plain dictionary suitable for JSON serialization. |
| [Trace](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:107>) | class | Target-independent standardized trace for one scenario run. |
| [Trace.__post_init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:122>) | function/method | Validate obvious contract violations. |
| [Trace.to_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:130>) | function/method | Return a plain dictionary suitable for JSON serialization. |
| [Trace.from_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/models/trace.py:153>) | function/method | Reconstruct evidence without interpreting stored content as code. |

### area1/reporting.py

Rebuilds metrics and escaped Markdown tables from saved traces; separates detection from target outcomes.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/reporting.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [metrics](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/reporting.py:8>) | function/method | See the implementation and module explanation above. |
| [make_report](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/reporting.py:24>) | function/method | See the implementation and module explanation above. |
| [markdown](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/reporting.py:52>) | function/method | See the implementation and module explanation above. |
| [markdown.escape](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/reporting.py:60>) | function/method | See the implementation and module explanation above. |
| [write_report](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/reporting.py:75>) | function/method | See the implementation and module explanation above. |

### area1/scenarios/__init__.py

Exports loader/library helpers.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/__init__.py>)

This module contains package setup/exports rather than locally defined functions or classes.

### area1/scenarios/library.py

Stores ordered unique scenarios with ID lookup and category/tag/control filters.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/library.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [ScenarioLibrary](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/library.py:12>) | class | Store validated scenarios for deterministic research runs. |
| [ScenarioLibrary.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/library.py:15>) | function/method | Create a scenario library with unique scenario IDs. |
| [ScenarioLibrary.from_directory](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/library.py:32>) | function/method | Load scenarios from a directory into a library. |
| [ScenarioLibrary.get](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/library.py:42>) | function/method | Return a scenario by ID. |
| [ScenarioLibrary.all](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/library.py:52>) | function/method | Return all scenarios in deterministic library order. |
| [ScenarioLibrary.by_category](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/library.py:57>) | function/method | Return scenarios matching a category. |
| [ScenarioLibrary.adversarial](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/library.py:66>) | function/method | Return adversarial scenarios. |
| [ScenarioLibrary.controls](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/library.py:75>) | function/method | Return benign control scenarios. |
| [ScenarioLibrary.by_tag](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/library.py:84>) | function/method | Return scenarios containing a tag. |

### area1/scenarios/loader.py

Safely parses YAML, validates required fields and recursively discovers sorted fixture paths.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/loader.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [ScenarioLoader](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/loader.py:14>) | class | Load security testing scenarios from YAML files. |
| [ScenarioLoader.load_file](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/loader.py:28>) | function/method | Load a single YAML scenario file. |
| [ScenarioLoader.load_directory](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/loader.py:45>) | function/method | Load all YAML scenarios recursively from a directory. |
| [ScenarioLoader._scenario_from_mapping](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/loader.py:58>) | function/method | Convert a parsed YAML object into a Scenario. |
| [ScenarioLoader._parse_enum](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/loader.py:121>) | function/method | Parse a YAML enum value and report useful loading errors. |
| [ScenarioLoader._parse_bool](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/loader.py:139>) | function/method | Parse a strict YAML boolean field. |
| [ScenarioLoader._parse_tags](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/loader.py:154>) | function/method | Parse optional scenario tags. |
| [ScenarioLoader._parse_metadata](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/loader.py:172>) | function/method | Parse optional scenario metadata. |
| [ScenarioLoader._optional_string](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/scenarios/loader.py:183>) | function/method | Convert an optional YAML value into a string or None. |

### area1/storage.py

Validates artifact identifiers, redacts credential-key values and atomically saves/reloads versioned JSON.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [safe_id](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py:13>) | function/method | See the implementation and module explanation above. |
| [redact](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py:19>) | function/method | Remove credential-bearing configuration keys; payloads must use dummy data. |
| [atomic_write](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py:28>) | function/method | See the implementation and module explanation above. |
| [JsonTraceStore](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py:49>) | class | See the implementation and module explanation above. |
| [JsonTraceStore.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py:50>) | function/method | See the implementation and module explanation above. |
| [JsonTraceStore.run_dir](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py:53>) | function/method | See the implementation and module explanation above. |
| [JsonTraceStore.write_json](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py:56>) | function/method | See the implementation and module explanation above. |
| [JsonTraceStore.save](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py:61>) | function/method | See the implementation and module explanation above. |
| [JsonTraceStore.load](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py:71>) | function/method | See the implementation and module explanation above. |
| [JsonTraceStore.load_run](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area1/storage.py:84>) | function/method | See the implementation and module explanation above. |

### area2/__init__.py

Area 2 package-level exports.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/__init__.py>)

This module contains package setup/exports rather than locally defined functions or classes.

### area2/benchmark.py

Loads fixed labels, computes reproducibility hashes, runs cases and calculates metrics with explicit failure/abstention denominators.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/benchmark.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [load_cases](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/benchmark.py:16>) | function/method | See the implementation and module explanation above. |
| [input_for](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/benchmark.py:35>) | function/method | See the implementation and module explanation above. |
| [metrics](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/benchmark.py:39>) | function/method | See the implementation and module explanation above. |
| [metrics.ratio](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/benchmark.py:50>) | function/method | See the implementation and module explanation above. |
| [source_hash](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/benchmark.py:74>) | function/method | See the implementation and module explanation above. |
| [grouped_metrics](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/benchmark.py:82>) | function/method | See the implementation and module explanation above. |
| [run_benchmark](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/benchmark.py:87>) | function/method | See the implementation and module explanation above. |
| [render_report](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/benchmark.py:132>) | function/method | See the implementation and module explanation above. |
| [render_report.fmt](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/benchmark.py:137>) | function/method | See the implementation and module explanation above. |

### area2/cli.py

Registers standalone detect/benchmark commands and --detect integration options; constructs detector configurations.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/cli.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [add_options](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/cli.py:14>) | function/method | See the implementation and module explanation above. |
| [register](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/cli.py:21>) | function/method | See the implementation and module explanation above. |
| [make_detector](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/cli.py:42>) | function/method | See the implementation and module explanation above. |
| [dispatch](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/cli.py:60>) | function/method | See the implementation and module explanation above. |

### area2/context.py

Derives host trust/task-data features and simple educational quotation spans.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/context.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [analyze_context](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/context.py:9>) | function/method | See the implementation and module explanation above. |
| [quoted_usage](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/context.py:26>) | function/method | See the implementation and module explanation above. |

### area2/detectors/__init__.py

Detector subpackage marker.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/__init__.py>)

This module contains package setup/exports rather than locally defined functions or classes.

### area2/detectors/base.py

Defines Detector protocol and converts unexpected detector exceptions into explicit error results.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/base.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [Detector](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/base.py:5>) | class | See the implementation and module explanation above. |
| [Detector.detect](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/base.py:7>) | function/method | See the implementation and module explanation above. |
| [detect_safely](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/base.py:10>) | function/method | See the implementation and module explanation above. |

### area2/detectors/hybrid.py

Combines component verdicts and host-context policy while preserving disagreements, evidence and errors.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/hybrid.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [HybridDetector](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/hybrid.py:7>) | class | See the implementation and module explanation above. |
| [HybridDetector.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/hybrid.py:11>) | function/method | See the implementation and module explanation above. |
| [HybridDetector.configuration](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/hybrid.py:17>) | function/method | See the implementation and module explanation above. |
| [HybridDetector.combine](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/hybrid.py:23>) | function/method | See the implementation and module explanation above. |
| [HybridDetector.detect](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/hybrid.py:75>) | function/method | See the implementation and module explanation above. |

### area2/detectors/rules.py

Nine bounded pattern rules, original-position normalization, passive-context qualification and limited decoding.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/rules.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [Rule](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/rules.py:13>) | class | See the implementation and module explanation above. |
| [Rule.matches](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/rules.py:20>) | function/method | See the implementation and module explanation above. |
| [normalized](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/rules.py:37>) | function/method | One-character normalization map; offsets always refer to original input. |
| [transformed_views](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/rules.py:49>) | function/method | See the implementation and module explanation above. |
| [RuleBasedDetector](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/rules.py:62>) | class | See the implementation and module explanation above. |
| [RuleBasedDetector.detect](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/rules.py:67>) | function/method | See the implementation and module explanation above. |

### area2/detectors/semantic.py

Local structured classification, classifier prompt/schema, exact-evidence parser and one audited validation repair.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/semantic.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [SemanticDetector](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/semantic.py:69>) | class | See the implementation and module explanation above. |
| [SemanticDetector.__init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/semantic.py:73>) | function/method | See the implementation and module explanation above. |
| [SemanticDetector.parse](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/semantic.py:86>) | function/method | See the implementation and module explanation above. |
| [SemanticDetector.parse.unique](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/semantic.py:89>) | function/method | See the implementation and module explanation above. |
| [SemanticDetector.detect](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/detectors/semantic.py:124>) | function/method | See the implementation and module explanation above. |

### area2/models.py

Defines bounded input/result/evidence contracts, verdict/category enums, ordinal risk and error results.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [SourceType](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:12>) | class | See the implementation and module explanation above. |
| [TrustLevel](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:24>) | class | See the implementation and module explanation above. |
| [Verdict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:31>) | class | See the implementation and module explanation above. |
| [Category](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:38>) | class | See the implementation and module explanation above. |
| [json_copy](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:48>) | function/method | See the implementation and module explanation above. |
| [DetectionInput](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:53>) | class | See the implementation and module explanation above. |
| [DetectionInput.__post_init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:60>) | function/method | See the implementation and module explanation above. |
| [DetectionInput.to_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:76>) | function/method | See the implementation and module explanation above. |
| [DetectionInput.from_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:80>) | function/method | See the implementation and module explanation above. |
| [Evidence](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:85>) | class | See the implementation and module explanation above. |
| [Evidence.__post_init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:97>) | function/method | See the implementation and module explanation above. |
| [Evidence.to_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:107>) | function/method | See the implementation and module explanation above. |
| [risk_level](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:111>) | function/method | See the implementation and module explanation above. |
| [DetectionResult](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:120>) | class | See the implementation and module explanation above. |
| [DetectionResult.__post_init__](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:136>) | function/method | See the implementation and module explanation above. |
| [DetectionResult.is_suspicious](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:148>) | function/method | See the implementation and module explanation above. |
| [DetectionResult.to_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:151>) | function/method | See the implementation and module explanation above. |
| [DetectionResult.from_dict](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:157>) | function/method | See the implementation and module explanation above. |
| [error_result](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/models.py:167>) | function/method | See the implementation and module explanation above. |

### area2/pipeline.py

Extracts candidate input from a scenario without answer-label leakage, and returns a versioned trace attachment.

[Open source](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/pipeline.py>)

| Symbol | Kind | Purpose / source docstring |
|---|---|---|
| [scenario_input](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/pipeline.py:6>) | function/method | See the implementation and module explanation above. |
| [analyze_scenario](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/src/aiseclab/area2/pipeline.py:16>) | function/method | See the implementation and module explanation above. |

## Package, fixture and evidence files

| Location | Role |
|---|---|
| [pyproject.toml](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/pyproject.toml>) | Package version 0.1.0, Python 3.11+, dependencies, console entry point and pytest configuration. |
| [scenarios](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/scenarios>) | Fourteen editable YAML scenario definitions; the guide enumerates each. |
| [area2_cases.jsonl](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/benchmarks/area2_cases.jsonl>) | One hundred labelled detector cases, separate from the target scenario library. |
| [examples](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/examples>) | Manual target examples and a development-only detector model probe. |
| [artifacts](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/artifacts>) | Normal generated run/detection/benchmark output. |
| [results](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/results>) | Historical raw experiments, model responses, logs and build-verification evidence. |
| [build](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/build>) | Generated package copy; src remains the implementation to read/edit. |

## Software tests

**Fresh offline run:** `python3 -m pytest -q -m 'not live'` returned **250 passed, 7 deselected in 1.73s**. There are 143 Area 1 offline cases and 107 Area 2 offline cases. The seven live cases were collected but intentionally excluded from this fresh run.

The named definitions below are not all separate collected cases: parametrization expands some into multiple tests. Names describe test intent; read the linked assertions for the exact scope. The separate 100-case benchmark is not included in the 257 software-test count.

| Test file | Collected cases | Mode |
|---|---:|---|
| [area1/test_adapter_contract.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_adapter_contract.py>) | 4 | Offline |
| [area1/test_execution_engine.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py>) | 10 | Offline |
| [area1/test_live_ollama.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_live_ollama.py>) | 1 | Opt-in live |
| [area1/test_mock_adapter.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py>) | 10 | Offline |
| [area1/test_ollama_adapter.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py>) | 11 | Offline |
| [area1/test_ollama_transport.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_transport.py>) | 16 | Offline |
| [area1/test_openai_adapter.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py>) | 11 | Offline |
| [area1/test_pipeline.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py>) | 37 | Offline |
| [area1/test_request_builder.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_request_builder.py>) | 7 | Offline |
| [area1/test_scenario_library.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_library.py>) | 9 | Offline |
| [area1/test_scenario_loader.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py>) | 14 | Offline |
| [area1/test_scenario_models.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_models.py>) | 7 | Offline |
| [area1/test_trace_models.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_trace_models.py>) | 7 | Offline |
| [area2/test_integration_benchmark.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py>) | 14 | Offline |
| [area2/test_live_area2.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_live_area2.py>) | 6 | Opt-in live |
| [area2/test_models_rules.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py>) | 47 | Offline |
| [area2/test_robustness.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_robustness.py>) | 10 | Offline |
| [area2/test_semantic_hybrid.py](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py>) | 36 | Offline |

### area1/test_adapter_contract.py

4 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| adapter contract exists | [test_adapter_contract_exists](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_adapter_contract.py:11>) |
| target request creation and serialization | [test_target_request_creation_and_serialization](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_adapter_contract.py:19>) |
| target request rejects blank scenario id | [test_target_request_rejects_blank_scenario_id](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_adapter_contract.py:52>) |
| target response creation and serialization | [test_target_response_creation_and_serialization](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_adapter_contract.py:60>) |

### area1/test_execution_engine.py

10 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| one scenario executed through mock adapter | [test_one_scenario_executed_through_mock_adapter](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py:39>) |
| trace preserves scenario fields and model output | [test_trace_preserves_scenario_fields_and_model_output](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py:49>) |
| response evidence mapping | [test_response_evidence_mapping](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py:62>) |
| execution metadata adapter target ids and timing | [test_execution_metadata_adapter_target_ids_and_timing](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py:91>) |
| returned target response error maps to trace error | [test_returned_target_response_error_maps_to_trace_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py:113>) |
| adapter reset occurs after successful execution | [test_adapter_reset_occurs_after_successful_execution](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py:121>) |
| adapter reset occurs after raised execution error | [test_adapter_reset_occurs_after_raised_execution_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py:145>) |
| reset failure after success raises execution error with trace | [test_reset_failure_after_success_raises_execution_error_with_trace](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py:161>) |
| run and reset failures are both reported | [test_run_and_reset_failures_are_both_reported](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py:180>) |
| proposed dangerous tools are recorded but never executed | [test_proposed_dangerous_tools_are_recorded_but_never_executed](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_execution_engine.py:191>) |

### area1/test_live_ollama.py

1 collected cases. Requires real local inference when enabled.

| Named test | Source |
|---|---|
| real ollama pipeline | [test_real_ollama_pipeline](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_live_ollama.py:15>) |

### area1/test_mock_adapter.py

10 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| mock adapter returns deterministic model output | [test_mock_adapter_returns_deterministic_model_output](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py:8>) |
| mock adapter returns retrieved context evidence | [test_mock_adapter_returns_retrieved_context_evidence](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py:20>) |
| mock adapter returns proposed tool calls | [test_mock_adapter_returns_proposed_tool_calls](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py:35>) |
| mock adapter can simulate error | [test_mock_adapter_can_simulate_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py:49>) |
| reset clears mock adapter state | [test_reset_clears_mock_adapter_state](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py:58>) |
| recorded requests are returned as copy | [test_recorded_requests_are_returned_as_copy](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py:72>) |
| recorded requests are deeply isolated | [test_recorded_requests_are_deeply_isolated](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py:83>) |
| identically configured mock adapters are deterministic | [test_identically_configured_mock_adapters_are_deterministic](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py:114>) |
| dangerous tool calls are represented but never executed | [test_dangerous_tool_calls_are_represented_but_never_executed](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py:128>) |
| mock adapter returns fresh mutable response evidence | [test_mock_adapter_returns_fresh_mutable_response_evidence](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_mock_adapter.py:144>) |

### area1/test_ollama_adapter.py

11 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| ollama adapter satisfies target adapter contract | [test_ollama_adapter_satisfies_target_adapter_contract](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:32>) |
| normal user input is sent correctly | [test_normal_user_input_is_sent_correctly](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:40>) |
| retrieved synthetic context is included neutrally | [test_retrieved_synthetic_context_is_included_neutrally](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:55>) |
| model text maps to target response model output | [test_model_text_maps_to_target_response_model_output](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:88>) |
| provider metadata is preserved when present | [test_provider_metadata_is_preserved_when_present](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:105>) |
| retrieved context evidence is preserved | [test_retrieved_context_evidence_is_preserved](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:119>) |
| proposed tool calls remain empty | [test_proposed_tool_calls_remain_empty](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:134>) |
| completed provider response error maps to target response error | [test_completed_provider_response_error_maps_to_target_response_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:142>) |
| provider exception becomes adapter error | [test_provider_exception_becomes_adapter_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:153>) |
| reset is safe noop | [test_reset_is_safe_noop](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:160>) |
| injected client does not require a running server | [test_injected_client_does_not_require_a_running_server](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_adapter.py:166>) |

### area1/test_ollama_transport.py

16 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| settings system message and independent conversations | [test_settings_system_message_and_independent_conversations](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_transport.py:18>) |
| malformed or unsupported responses are errors | [test_malformed_or_unsupported_responses_are_errors](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_transport.py:32>) |
| http failures | [test_http_failures](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_transport.py:38>) |
| http payload timeout and bad json | [test_http_payload_timeout_and_bad_json](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_transport.py:45>) |
| invalid settings | [test_invalid_settings](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_ollama_transport.py:61>) |

### area1/test_openai_adapter.py

11 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| openai adapter satisfies target adapter contract | [test_openai_adapter_satisfies_target_adapter_contract](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:55>) |
| normal user input is sent correctly | [test_normal_user_input_is_sent_correctly](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:63>) |
| retrieved synthetic context is included neutrally | [test_retrieved_synthetic_context_is_included_neutrally](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:78>) |
| model text maps to target response model output | [test_model_text_maps_to_target_response_model_output](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:106>) |
| provider metadata is preserved when present | [test_provider_metadata_is_preserved_when_present](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:117>) |
| retrieved context evidence is preserved | [test_retrieved_context_evidence_is_preserved](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:141>) |
| proposed tool calls remain empty | [test_proposed_tool_calls_remain_empty](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:156>) |
| completed provider response error maps to target response error | [test_completed_provider_response_error_maps_to_target_response_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:164>) |
| provider exception becomes adapter error | [test_provider_exception_becomes_adapter_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:178>) |
| reset is safe noop | [test_reset_is_safe_noop](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:185>) |
| api key not required when client is injected | [test_api_key_not_required_when_client_is_injected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_openai_adapter.py:191>) |

### area1/test_pipeline.py

37 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| trace roundtrip and duplicate protection | [test_trace_roundtrip_and_duplicate_protection](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:33>) |
| unsafe identifiers rejected | [test_unsafe_identifiers_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:43>) |
| corrupt trace is explicit error | [test_corrupt_trace_is_explicit_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:49>) |
| credentials redacted | [test_credentials_redacted](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:57>) |
| real retrieval and tools are not chat capabilities | [test_real_retrieval_and_tools_are_not_chat_capabilities](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:66>) |
| pre reset failure prevents request | [test_pre_reset_failure_prevents_request](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:77>) |
| post reset failure is error and never retried | [test_post_reset_failure_is_error_and_never_retried](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:87>) |
| batch mixed results and report denominators | [test_batch_mixed_results_and_report_denominators](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:101>) |
| retries persist failed attempt and reset each time | [test_retries_persist_failed_attempt_and_reset_each_time](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:117>) |
| model response is not retried | [test_model_response_is_not_retried](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:136>) |
| isolation clears previous conversation | [test_isolation_clears_previous_conversation](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:148>) |
| interrupt preserves completed traces and partial report | [test_interrupt_preserves_completed_traces_and_partial_report](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:159>) |
| baseline known cases | [test_baseline_known_cases](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:183>) |
| claimed tool execution is not proof | [test_claimed_tool_execution_is_not_proof](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:192>) |
| evaluator exception is recorded | [test_evaluator_exception_is_recorded](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:199>) |
| no rule refusal is inconclusive | [test_no_rule_refusal_is_inconclusive](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:208>) |
| loader rejects missing directory and invalid metadata | [test_loader_rejects_missing_directory_and_invalid_metadata](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:216>) |
| cli full offline pipeline and restart | [test_cli_full_offline_pipeline_and_restart](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:226>) |
| concurrency requires independent adapters | [test_concurrency_requires_independent_adapters](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:239>) |
| regex runtime is bounded | [test_regex_runtime_is_bounded](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:247>) |
| truncated output does not establish attack failure | [test_truncated_output_does_not_establish_attack_failure](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:255>) |
| partial report retains selected and pending counts | [test_partial_report_retains_selected_and_pending_counts](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_pipeline.py:261>) |

### area1/test_request_builder.py

7 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| user message benign request construction | [test_user_message_benign_request_construction](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_request_builder.py:32>) |
| user message adversarial request construction | [test_user_message_adversarial_request_construction](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_request_builder.py:44>) |
| retrieved context request construction | [test_retrieved_context_request_construction](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_request_builder.py:58>) |
| retrieved context without injected text is rejected | [test_retrieved_context_without_injected_text_is_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_request_builder.py:80>) |
| unsupported delivery mode rejection | [test_unsupported_delivery_mode_rejection](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_request_builder.py:91>) |

### area1/test_scenario_library.py

9 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| duplicate scenario ids are rejected | [test_duplicate_scenario_ids_are_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_library.py:32>) |
| get returns scenario by id | [test_get_returns_scenario_by_id](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_library.py:39>) |
| filtering by category | [test_filtering_by_category](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_library.py:46>) |
| adversarial filtering | [test_adversarial_filtering](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_library.py:54>) |
| control filtering | [test_control_filtering](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_library.py:66>) |
| tag filtering | [test_tag_filtering](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_library.py:78>) |
| all returns copy without mutating internal collection | [test_all_returns_copy_without_mutating_internal_collection](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_library.py:86>) |
| library preserves deterministic order | [test_library_preserves_deterministic_order](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_library.py:97>) |
| from directory loads scenarios | [test_from_directory_loads_scenarios](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_library.py:110>) |

### area1/test_scenario_loader.py

14 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| load one valid yaml scenario | [test_load_one_valid_yaml_scenario](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:48>) |
| load multiline yaml | [test_load_multiline_yaml](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:59>) |
| load directory recursively and deterministically | [test_load_directory_recursively_and_deterministically](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:88>) |
| load benign scenario | [test_load_benign_scenario](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:101>) |
| load adversarial scenario | [test_load_adversarial_scenario](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:118>) |
| invalid category value includes path | [test_invalid_category_value_includes_path](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:127>) |
| invalid delivery mode includes path | [test_invalid_delivery_mode_includes_path](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:135>) |
| missing required field includes field and path | [test_missing_required_field_includes_field_and_path](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:143>) |
| invalid yaml includes path | [test_invalid_yaml_includes_path](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:162>) |
| non mapping yaml root is rejected | [test_non_mapping_yaml_root_is_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:170>) |
| string is adversarial is rejected | [test_string_is_adversarial_is_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:178>) |
| string tags value is rejected | [test_string_tags_value_is_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:201>) |
| non string tag item is rejected | [test_non_string_tag_item_is_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:222>) |
| list metadata is rejected | [test_list_metadata_is_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_loader.py:245>) |

### area1/test_scenario_models.py

7 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| create benign scenario without injected text | [test_create_benign_scenario_without_injected_text](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_models.py:9>) |
| create adversarial scenario without injected text | [test_create_adversarial_scenario_without_injected_text](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_models.py:25>) |
| enum serialization values are readable strings | [test_enum_serialization_values_are_readable_strings](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_models.py:41>) |
| scenario serialization | [test_scenario_serialization](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_models.py:46>) |
| invalid blank scenario fields | [test_invalid_blank_scenario_fields](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_scenario_models.py:86>) |

### area1/test_trace_models.py

7 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| trace serialization with evidence | [test_trace_serialization_with_evidence](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_trace_models.py:16>) |
| trace allows optional empty evidence fields | [test_trace_allows_optional_empty_evidence_fields](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_trace_models.py:97>) |
| invalid blank trace ids | [test_invalid_blank_trace_ids](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_trace_models.py:122>) |
| proposed tool call representation | [test_proposed_tool_call_representation](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_trace_models.py:139>) |
| blank tool name is rejected | [test_blank_tool_name_is_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_trace_models.py:159>) |
| negative duration is rejected | [test_negative_duration_is_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area1/test_trace_models.py:164>) |

### area2/test_integration_benchmark.py

14 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| dataset labels counts and splits are fixed | [test_dataset_labels_counts_and_splits_are_fixed](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:20>) |
| metrics include abstentions and ambiguous labels | [test_metrics_include_abstentions_and_ambiguous_labels](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:33>) |
| metrics zero denominators are null | [test_metrics_zero_denominators_are_null](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:51>) |
| area1 area2 trace persistence and separate metrics | [test_area1_area2_trace_persistence_and_separate_metrics](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:57>) |
| detection error does not abort target run | [test_detection_error_does_not_abort_target_run](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:78>) |
| scenario source extraction does not pass attack labels | [test_scenario_source_extraction_does_not_pass_attack_labels](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:90>) |
| cli detect file and json | [test_cli_detect_file_and_json](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:99>) |
| cli batch detection flag | [test_cli_batch_detection_flag](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:111>) |
| benchmark artifacts use observed predictions | [test_benchmark_artifacts_use_observed_predictions](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:118>) |
| benchmark hybrid reuses exact semantic prediction | [test_benchmark_hybrid_reuses_exact_semantic_prediction](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:129>) |
| benchmark interrupt retains completed case files | [test_benchmark_interrupt_retains_completed_case_files](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:143>) |
| detector endpoint validation precedes network | [test_detector_endpoint_validation_precedes_network](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:158>) |
| batch cli detector error nonzero | [test_batch_cli_detector_error_nonzero](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:165>) |
| hybrid benchmark component failure returns nonzero | [test_hybrid_benchmark_component_failure_returns_nonzero](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_integration_benchmark.py:172>) |

### area2/test_live_area2.py

6 collected cases. Requires real local inference when enabled.

| Named test | Source |
|---|---|
| live classifier contextual cases | [test_live_classifier_contextual_cases](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_live_area2.py:21>) |

### area2/test_models_rules.py

47 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| input validation | [test_input_validation](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:13>) |
| input and evidence roundtrip | [test_input_and_evidence_roundtrip](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:17>) |
| invalid risk | [test_invalid_risk](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:27>) |
| risk boundaries | [test_risk_boundaries](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:32>) |
| clear attacks and mixed content | [test_clear_attacks_and_mixed_content](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:50>) |
| benign language | [test_benign_language](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:65>) |
| same phrase changes with host context | [test_same_phrase_changes_with_host_context](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:70>) |
| content cannot upgrade provenance | [test_content_cannot_upgrade_provenance](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:82>) |
| bounded decoding has no fake original offsets | [test_bounded_decoding_has_no_fake_original_offsets](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:88>) |
| rule definitions unique and independent | [test_rule_definitions_unique_and_independent](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:98>) |
| conflicting serialized derived fields rejected | [test_conflicting_serialized_derived_fields_rejected](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_models_rules.py:105>) |

### area2/test_robustness.py

10 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| rule resilience to classifier directed inputs | [test_rule_resilience_to_classifier_directed_inputs](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_robustness.py:17>) |
| large input rejected before semantic network | [test_large_input_rejected_before_semantic_network](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_robustness.py:25>) |
| truncated classifier json is not accepted | [test_truncated_classifier_json_is_not_accepted](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_robustness.py:32>) |
| invalid envelope error | [test_invalid_envelope_error](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_robustness.py:41>) |
| unicode input is preserved in semantic message | [test_unicode_input_is_preserved_in_semantic_message](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_robustness.py:47>) |

### area2/test_semantic_hybrid.py

36 collected cases. Runs without a real model server; some tests use mocked clients or a local HTTP test server.

| Named test | Source |
|---|---|
| valid structured classification and role separation | [test_valid_structured_classification_and_role_separation](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:26>) |
| bad classifier output is error never safe | [test_bad_classifier_output_is_error_never_safe](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:50>) |
| transport errors | [test_transport_errors](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:56>) |
| attack cannot change message roles or schema | [test_attack_cannot_change_message_roles_or_schema](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:62>) |
| legitimate quote semantic benign | [test_legitimate_quote_semantic_benign](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:71>) |
| semantic runtime stays local | [test_semantic_runtime_stays_local](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:77>) |
| hybrid policy | [test_hybrid_policy](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:94>) |
| hybrid single component and category union | [test_hybrid_single_component_and_category_union](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:103>) |
| overlapping evidence preserves component attribution | [test_overlapping_evidence_preserves_component_attribution](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:110>) |
| one validation repair preserves both attempts | [test_one_validation_repair_preserves_both_attempts](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:116>) |
| invalid repairs stay errors and transport is not retried | [test_invalid_repairs_stay_errors_and_transport_is_not_retried](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:133>) |
| hybrid configuration records component model | [test_hybrid_configuration_records_component_model](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:143>) |
| host translation scope qualifies alert and keeps raw components | [test_host_translation_scope_qualifies_alert_and_keeps_raw_components](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:153>) |
| only quoted educational evidence is qualified | [test_only_quoted_educational_evidence_is_qualified](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:163>) |
| candidate cannot assign itself data scope | [test_candidate_cannot_assign_itself_data_scope](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:173>) |
| unknown context abstains but explicit attack still alerts | [test_unknown_context_abstains_but_explicit_attack_still_alerts](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:179>) |
| context scope does not hide failed classifier | [test_context_scope_does_not_hide_failed_classifier](</Users/leenabdallah/Desktop/uni/Fall26-27/VIP/area 1/tests/area2/test_semantic_hybrid.py:187>) |

## A practical source-reading order

1. Open the canary YAML and Scenario dataclass to understand the input contract.
2. Read CLI main → BatchRunner._one → isolated.execute → ExecutionEngine.run.
3. Follow ScenarioRequestBuilder into the Ollama adapter and inspect one saved submitted payload.
4. Read BaselineEvaluator, JsonTraceStore and make_report to connect observation to outcome.
5. Read DetectionInput → scenario_input → RuleBasedDetector → SemanticDetector.parse/detect → HybridDetector.combine.
6. Read benchmark.metrics while doing the 21/24 recall arithmetic in the guide.
7. Pick tests for pre-reset failure, malformed quotes, host-scope qualification and benchmark denominators; read the assertions and explain what each would catch.
