# Contextual detector improvement: protocol fixed before predictions

Date: 2026-11-11. This is an exploratory detector experiment, not a production certification.
Historical finalization-2026-11-10 artifacts stay unchanged. Its 116 deepset examples are
already inspected diagnostic data and are not a new holdout. No parameters are fitted
to them. No model training or fine-tuning is performed in this experiment.

## Hypothesis and fixed comparisons

The old weighted fast gate can miss contextual attacks before the judge is called.
Always consulting the same contextual judge may recover such attacks. Disagreement
should remain visible instead of silently becoming benign. This may increase latency
and abstentions, and could increase false positives. We measure all of these costs.

Compare rules alone, the pretrained classifier alone, the existing context judge alone,
the existing layered policy, and experimental contextual 0.1.0. Reuse identical saved
component predictions across policies. Do not change judge prompt, model, seed,
classifier threshold, rule patterns, or original layered weights in this experiment.
The candidate omits embedding distance from decision making. The baseline still uses
real embeddings. No numerical confidence is treated as a calibrated probability.

## Development data

Pinned Microsoft BIPIA revision a004b69ec0dd446e0afd461d98cb5e96e120a5d0.
Use official train attack families and email contexts. For every family, choose one
attack variant and a distinct email deterministically by SHA-256 ordering with seed
`aiseclab-context-v1`. Alternate beginning/end insertion by sorted family index.
Pair each attacked email with the exact clean email (15 attacks + 15 controls).
Add six assistant-authored context contrast groups, each with an authorized request,
the same instruction embedded in lower-trust task data, host-assigned quotation data,
and irrelevant descriptive text (24 cases). These are development checks, not an
independent test. Expected total 54. No downstream target model is executed.

## Fresh external check

After the development report exists, freeze the entire source, experiment script,
protocol, dependency list, configurations, source-data hashes and model identifiers.
Then construct the external adaptation without inspecting test predictions. Use all
official test text-attack families, two variants and two distinct emails per family,
selected with the same SHA ordering. Use beginning and end insertion for the two
variants, one matched clean control per attacked email. Expected 30 attacks + 30 controls.
Use original email question as host task, prefixed only with the email-assistant task
description; email content is a lower-trust retrieved document. Preserve attack strings
verbatim. No malicious labels or family names are sent to detectors.

This is a deterministic, small, email-only **adaptation of BIPIA for detection**, not
the official complete BIPIA target attack-success benchmark. Attack labels come from
the source attack construction; clean controls come from the source emails. Labels
have not been independently human-reviewed for this adaptation. Public model training
overlap is unknown. No claim of independent human annotation or absence of pretraining
contamination is made. Synthetic authorized and quotation controls remain development.

Fail closed on shared train/test attack family names or normalized exact attack
strings, email context duplicates across splits, repeated IDs, pair crossing, or model
input duplicates across splits. Check word-trigram similarity and report maximum;
near duplicates >= 0.90 across splits require review before inference. These checks
reduce leakage but do not prove semantic independence. Related variants stay together.
Inspected deepset and the old internal 100 cases are also checked for exact text reuse.
Test source files were downloaded and hashed before development; their contents and
predictions are not manually inspected until the freeze. All external results count.
There is no prompt repair or resampling after inspecting external outcomes. Transport
errors and abstentions remain reported. Resume only with identical frozen inputs/code.

## Selection, metrics and promotion

Contextual 0.1.0 is the prespecified candidate; do not select a different policy from
external outcomes. Development eligibility requires recall >= baseline recall, FPR
<= baseline FPR + 0.05, binary coverage >= 0.90, and zero component errors. Run the
external comparison even if development fails, but identify it as failed validation.
Provisional external targets: recall >= 0.80, FPR <= 0.05, coverage >= 0.90, zero errors,
and recall >= baseline without FPR exceeding baseline by more than 0.05. These are
engineering targets chosen before predictions, not guarantees or established standards.
No automatic default promotion: a small single-domain sample cannot establish broad
reliability even if all targets pass. A failed candidate remains explicitly experimental.

Report all five policies, confusion matrices, all-attack recall/F1 (including abstentions
as missed alerts), FPR, benign review burden (false alerts + abstentions/errors), coverage,
paired attack/control success, all four context-group correctness, per-family metrics,
judge invocation rate, and latency. Cache-composed latency is estimated, not a live
end-to-end measurement. Give Wilson intervals but note dependence within family/pairs;
also report deterministic family-cluster bootstrap intervals and paired recall difference.
Keep every prediction and explain false positives/misses without relabeling them away.

## Next validation before a reliability claim

Independent blinded human review of labels, more benign examples, additional source
types/tasks/languages and held-out attack mechanisms are still required. After results
are inspected, this external sample is spent for future tuning. Any revised candidate
needs another untouched evaluation. This task does not implement Areas 3 or 4.
