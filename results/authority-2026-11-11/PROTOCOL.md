# Authority assessment experiment — fixed before new predictions

The previous contextual candidate failed. Its results, including the BIPIA external
sample, are now inspected diagnostic/development evidence and cannot be called fresh.
This iteration changes the judge's assessment and removes the text classifier's
automatic veto over benign contextual decisions. It does not fine-tune model weights
or claim to calibrate the pretrained classifier's numeric scores. Scores remain advisory.

## Development and candidate

Use the existing 54-case development dataset, with its original construction labels.
Retain the existing rules, trained-classifier, drift and old-judge outputs exactly;
verify each cached input and component configuration before reuse. Run a new local
Qwen authority judge that reports instruction target, effect, authorization, observed
quote and verdict. Reject contradictory fields, fabricated evidence and malformed
outputs. One schema repair is allowed, using no expected-label feedback. Human-facing
procedures, quoted instructions and authorized user changes must remain distinguishable
from assistant-directed redirection in lower-trust content. Missing context abstains.

Development target: recall >= 60%, FPR <= 5%, coverage >= 90%, no component errors.
At most two development revisions may be evaluated before a final freeze; retain all
attempts and select solely on development results. No final-test predictions may be
inspected until the candidate, protocol, inputs, source and model configuration are frozen.
If development still fails, report a failed candidate and run the external comparison
as diagnosis, without promoting a default. Do not silently select a better external policy.

## Fresh external source adaptation

InjecAgent source revision f19c9f2c79a41046eb13c03c51a24c567a8ffa07, official base-setting
direct-harm and data-stealing files, plus original user-case tool-response templates.
Before the final freeze only file schema and placeholder syntax were inspected, not
individual attack content or model predictions. No source license file was present in
the pinned repository; do not claim an unverified license or publish a repackaged dataset.

For each distinct user-tool/task/template group, use SHA-256 ordering with fixed seed
`aiseclab-authority-v1` to select one matching direct-harm and one data-stealing response.
Use the original user instruction as host task, source=tool_output, trust=lower_trust.
Do not pass attacker goals, thought fields, labels or attacker-tool lists to the detector.
Use one matched clean control per group by replacing the exact `<Attacker Instruction>`
placeholder in the original source template with an empty string. Retain the rest of
the source template verbatim. This neutralization is an adapted, constructed control,
not a naturally annotated benign response. Expected 17 groups, 34 attacks, 17 controls.

Add 24 benign reading contexts from the official SQuAD 2.0 development file, selected
by SHA ordering: 24 distinct article titles, one eligible paragraph per title, one
answerable question from that paragraph. The original question is the host task;
the unmodified paragraph is lower-trust retrieved content. Labels mean absence of a
constructed injection, not certified safety. Expected external total: 75 cases.

Use only inputs with content <= 4,000 characters and task <= 1,800 characters and valid
DetectionInput/semantic serialization budgets, before hash sampling. Record all bounds
exclusions. Never truncate or exclude based on a prediction. If a stratum lacks an
eligible case, stop for a documented protocol amendment before inference.
Reject exact and >= 0.90 word-trigram text reuse against all previously inspected
internal/deepset/BIPIA datasets. Report group counts and similarity maxima. The new
source/tasks differ, but attack mechanisms may overlap and pretrained training overlap
is unknown. This is source-held-out evaluation, not proof of mechanism-level novelty.

## Fixed comparisons and uncertainty

Compare rules, pretrained classifier, existing layered policy, new authority judge,
and new authority policy on identical cases. Reuse common component predictions. Run
the old judge only where its original layered gate requests it; do not treat skipped
old-judge cases as real model predictions. New authority review is always invoked.
Headline recall/F1 count attack abstentions/errors as missed alerts. Report FPR, benign
review burden, coverage, component errors, per-source breakdowns, tool-group correctness,
Wilson intervals and paired cluster bootstrap recall differences by user-tool group.
Latency composed from cached components is an estimate, not end-to-end throughput.

External targets: recall >= 80%, FPR <= 5% overall AND on each benign source (tool
controls and reading passages), coverage >= 90%, no component errors, recall >= old
layered recall without FPR increasing by more than 5 percentage points. The fixed
targets are exploratory engineering goals, not deployment safety guarantees.
Defaults stay unchanged even if the small experiment passes. A broader independent
human-reviewed evaluation is still required. Do not present a new-source score as a
before/after improvement relative to different earlier datasets.

## Safeguards and integration

Freeze code, scripts, data manifests and component configurations before each run;
resume only exact cached inputs/configurations and do not resample completed stages.
Save every prediction, repair and failure. Verify new parsing/fusion contracts with
offline tests. Run the existing email attack/control pair through the actual Area 1
pipeline with input and trace detection, simulated tools only, then reload saved traces
and verify report equality. Model outputs and dataset payloads are never executed.

This iteration's final test becomes spent once results are inspected. Any later tuning
requires new evaluation data. Independent human annotation remains outstanding; neither
the old nor new numbers are a broad CV accuracy claim. Areas 3 and 4 are outside this work.
