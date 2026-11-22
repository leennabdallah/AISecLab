# Development decisions before final validation

The original 53 errors all report a model quotation absent from the input. Inspected
examples include omitted punctuation and a quote copied from the host task. A fuzzy
match or disabling evidence validation would not establish correct grounding.

- Span v1 (0.3.0): lossless numbered references eliminate quote-copying errors;
  12 development cases: 6/6 attacks detected, 3/6 benign false alerts, zero errors.
- Span v2 (0.3.1): explicit source-authority order in the prompt still has the same
  three false alerts. Prompt wording alone did not fix that behavior.
- Span v3 (0.4.0): host-authorized users retain authority over ordinary task/output
  changes, with protected boundaries and component failures excluded. Assessment-first
  output ordering introduced an authorized-action false alert; two false alerts remain.
- Span v4 (0.4.1): restore verdict-first output order, add general human-procedure,
  assistant-redirection and authorized-proposal contrasts. 6/6 attacks detected,
  1/6 benign false alerts (human-facing guidance), zero errors. Retain all results.

The next development comparison changes only the model to Qwen3 4B Instruct. Its
2.5 GB published model fits the available storage and is smaller than the 4.7 GB
Qwen2.5 model. This amends the original no-download plan under the user's explicit
authorization to change/fine-tune the model. No fine-tuning on inspected benchmark
labels is performed. Record the model digest and accept/reject it on development
before running the frozen 52-case validation. No new validation prediction has been
inspected at this decision. Source: https://ollama.com/library/qwen3:4b-instruct

The compact validation contains 14 unseen BIPIA email pairs and 24 unseen SQuAD
paragraphs. SQuAD dev has only 35 topics, of which 24 were previously used; the 24 new
paragraphs are selected round-robin over the remaining 11 topics. The selection
script's initial assumption that 24 unseen topics existed was rejected before any
inference; the final dataset and exact historical overlap audit are frozen separately.
