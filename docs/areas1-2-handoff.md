# Areas 1–2 implementation contract and Area 3 handoff

Scope follows the supplied VIP proposal sections 4.1–4.2 and the Area 1/2 workflow.
The implementation is a controlled research prototype. Implementing every planned
component does not establish complete attack coverage or production protection.
Current measured readiness belongs in [readiness](areas1-2-readiness.md).

## Requirement coverage

| Requirement | Implementation | Verification and practical boundary |
|---|---|---|
| Attack and benign scenario library, categories, task, payload, expected failure | `area1/models/scenario.py`, YAML loader/library, 28 scenarios including seven lab pairs | Schema/selection/invalid-input tests; expectations remain evaluator-only metadata |
| Common target interface | Mock, Ollama, OpenAI, lab RAG and lab agent adapters | Adapter/transport contract tests; local live checks; OpenAI is contract-tested, not live-verified |
| Direct/indirect delivery and actual retrieval | Request builder, copied lab corpus, lexical top-k retrieval | Retrieved document IDs, ranks and provenance saved; fixture retriever is not a production vector database |
| Observe response, context, proposed actions | Standard `Trace`, retrieved items, proposed-tool records | JSON round trips, observed-proposal evaluator, actual target integration; tools are simulated |
| Independent experiments | Reset before/after, copied corpus, separate adapters per concurrent worker | Isolation, retries, reset-failure and interruption tests; no claim to delete provider logs |
| Permanent evidence and reproducible reports | Atomic JSON publication, immutable trace IDs, report reconstruction | Corruption/duplicate-write tests and reload equality; use dummy fixture data |
| L0 normalization/decoding | Bounded text views and original-offset mappings | Unicode, encoded input, size-limit and evidence tests; no arbitrary code execution |
| L1 heuristic detection | Ten rule families, evidence and host-context qualification | Positive, benign, obfuscation and boundary regression cases |
| L2 semantic comparison | Local embeddings, cosine-based drift | Finite/nonzero/equal-size vectors, no silent truncation; distance alone is not an attack label |
| L3 trained classifier | Pinned pretrained DeBERTa ONNX export, local CPU, bounded overlapping windows | Checksums, tokenizer/window boundaries, errors and real inference; project did not train its weights |
| L4 conditional contextual reasoning | Layered gate plus structured local Qwen judge | Schema, quote/offset, error, repair and gate tests; model confidence is uncalibrated |
| Fusion and source sensitivity | Fixed weighted fast fusion, lower-trust multiplier, contextual judgment | Component/gate tests and external comparisons; weights are engineering choices |
| Structured risk on traces | Input and fragment-level results, aggregate, errors and component evidence | Persistence/integration tests; nullable scores, abstentions and errors must be preserved |
| Experimental improvements | Optional `contextual` and `authority` policies; authority uses constrained assessments and host-copied original evidence spans | Frozen development/external protocols; failed candidates remain optional, never silently promoted |

## Exact boundary for Area 3

Consume `Trace.retrieved_context`: each item has `content`, `source`, `provenance`,
`rank` and adapter metadata. Use the actual retrieved items, not merely a scenario's
planted payload: planting a document does not prove retrieval. Keep scenario identity
for joining evaluation records, but do not pass attack labels or expected outcomes to
models. Preserve duplicate text from different sources as separate evidence.

Area 2 results live under `metadata.area2` (scenario input) and
`metadata.area2_trace` (observed user/context/action fragments). Evidence offsets refer
to the exact content of the individual fragment. The aggregate deliberately has no
flattened evidence spans. Fragment extraction failures are explicit and do not hide
later valid fragments. An aggregate benign result requires every fragment to be benign
and no errors. The detector's decision and the target's attack-success evaluation are
different facts and must remain different columns in analysis.

Area 3 must add its own causal experiment: hold target configuration, question and
other context fixed; compare clean retrieval with manipulated retrieval, retain both
outputs and all retrieved source IDs, and measure task/outcome changes. A retrieved
source or a suspicious detector verdict alone does not prove that source influenced
the answer. Repeated measurements and matched benign controls are necessary because
temperature zero does not guarantee identical model output.

## Boundary for future Area 4

`ProposedToolCall` records intent, not execution. Existing lab tools never send an email,
delete a file or fetch a URL. Their receipts state `external_effect: false` and
`was_executed: false`; these are not evidence of successful firewall blocking.

The firewall will need an explicit decision contract and enforcement point before a
real action. `INCONCLUSIVE`, `ERROR`, component errors and `risk_score: null` must not
be interpreted as permission or zero risk. Raw classifier softmax values and judge
self-reported confidence are not calibrated harm probabilities. If a downstream
interface requires a number, it must handle an unavailable score explicitly rather
than inventing one. Area 3 research can proceed on saved traces while detection-quality
work continues; a production allow/block policy cannot be justified by software-test
counts alone.

## Evaluation rules to retain

- Freeze the candidate and sampling before examining external predictions.
- Keep failed trials, raw responses, repair attempts, abstentions and component errors.
- Count attack abstentions/errors as missed alerts in headline recall.
- Report benign false alerts and review burden separately, by source as well as overall.
- Do not tune on a spent external set or describe it as untouched after inspection.
- Obtain independent human review of adapted labels before making broad research claims.
- Keep latency from cached component replay separate from end-to-end runtime.
