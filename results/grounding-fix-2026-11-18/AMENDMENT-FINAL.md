# Final structural repair and selection, before validation predictions

Qwen3 with the original redundant response fields produced contradictory decisions.
The canonical assessment schema replaces those fields with one finite choice, from
which verdict/category/authorization are derived. Its schema couples suspicious
choices with positive input-span IDs and all other choices with ID zero. The parser
independently checks this contract. No malformed output is relabeled as successful.

Bounded decoding of serialized tool data preserves original evidence spans and source
authority. Depth, node, byte and duplicate-key limits were added after an offline
boundary test caught excessive nesting. The 12 development request records/schemas
were identical before/after that hardening; no model rerun was necessary.

The raw judge still missed the development example explicitly dictating a final
answer. A bounded output-control rule now handles that source-authority boundary;
host-authorized user messages, analysis/translation, trusted instructions and human
procedures have explicit negative controls. The rule does not mention the example's
marker, dataset ID or subject matter. All raw judge disagreements remain recorded.
The deterministic policy replay passes all 12 fixed development cases with zero
errors. The current offline suite passes 440 tests.

Freeze this candidate (authority policy 0.5.2, judge 0.5.1, rules 1.2.0, Qwen3 4B
Instruct) for regression and compact validation. Do not tune on the 52-case validation.

Because the new model is substantially faster on the development cases, expand the
targeted regression to ALL prior authority mistakes: the 53 errors, 123 benign
misclassifications of attacks, and one false alert, plus the previously specified
clean and successful controls. This remains far smaller than the 1,410-case run.
Reuse the unchanged ONNX results, but recompute the changed deterministic rules.
Report semantic misses separately from evidence/schema errors; repairing the latter
must not conceal the former. This inspected regression set is not a new holdout.
