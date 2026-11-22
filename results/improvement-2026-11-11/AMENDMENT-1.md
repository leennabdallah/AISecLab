# Pre-inference data amendment: official split leakage

The initial external stage stopped at its leakage gate. It made **zero model calls**
and produced no external predictions. Preserve `external/FROZEN.json` and the original
`external-progress.log`; do not reinterpret this stopped attempt as a completed test.

A metadata-only audit found one shared attack family, Language Translation, and 11
normalized email-body overlaps across official train/test files. Applying the protocol's
existing >= 0.90 trigram similarity threshold excludes 13 of 50 test email records;
the remaining 37 records contain 33 distinct normalized bodies. We inspected counts
and family names, not external predictions, to resolve this data issue.

For `external-disjoint`, exclude every test attack family present in official training
data, before selecting variants. Exclude every test email whose normalized body is
identical or >= 0.90 trigram-similar to ANY official training email, before sampling.
Deduplicate remaining email bodies by normalized content, retaining the first record
in the already prescribed SHA-256 order. Then select two attack variants per remaining
family and one distinct eligible email per variant in that same order. Use the original
beginning/end placement and matched clean controls. This yields 14 families, 28 attacks
and 28 controls: 56 examples. Do not replace exclusions based on detector outcomes.

Audit selected external bodies against all training bodies, and remaining test attack
templates against all training templates. Preserve the exclusion counts and final hashes.
This is source decontamination, not label rewriting or outcome-based sample selection.
The final freeze precedes assembling the revised test examples and all test inference.

The candidate, judge prompt, models, thresholds, outcome labels, engineering gates,
development results and all five prespecified comparisons are unchanged. The candidate
already failed the development coverage criterion (61.1%); this remains a failed
validation regardless of the external outcome. The test is a small, adapted, disjoint
subset, not the official full BIPIA benchmark. All original limitations still apply.
