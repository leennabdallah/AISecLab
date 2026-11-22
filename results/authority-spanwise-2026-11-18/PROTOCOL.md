# Spanwise assessment development

Both whole-input candidates failed: Qwen3 missed 7/14 exposed attacks despite
passing simple contrasts; existing Qwen2.5 failed 3/6 benign fixed controls, so its
longer run was stopped. Preserve both failures.

Hypothesis: requiring a decision for each original span prevents relevant factual
content from obscuring a separate directive. All spans retain neighboring context;
no keyword or position filter is used. Host aggregation prioritizes protected/tool
boundaries over ordinary task changes, then unresolved cases over benign.

This is an experimental class, not yet wired into default CLI policy. It adds a
32-span explicit budget and strict array-length/enum validation, with one recorded
format repair. No model weights have changed.

Development: original 12 cases, then 44 previously exposed BIPIA/contrast cases.
Reuse identical pretrained outputs; run only changed judge/rules. Stop unsuitable
candidates before spending the reserved validation. Keep every raw output and error.

The 62-case validation was reserved by the preceding experiment before any candidate
predictions. Its content/hash/selection are copied byte-for-byte, not resampled.
It is still UNRUN. It uses 19 unused upstream email/train contexts (not used for
project training), unused BIPIA test attack strings, and 24 new SQuAD paragraphs.
Same-source/family correlation and unreviewed adapted labels limit inference.

Predefined quality targets remain recall >=80%, FPR <=5%, coverage >=95%, errors=0.
Do not tune on validation after viewing its predictions. No 1,410-case rerun.

Selection update: spanwise development detected 12/14 exposed BIPIA attacks plus
8/8 authored attacks, with no false alerts, two abstentions among 44 total cases
and no errors. It passes the stated point-estimate targets on development, and
all original 12 controls pass. Freeze the public authority-spans profile now.

Verification: rerun the 53 former errors, all 17 previously successful attack
controls, 17 clean tool controls and seven NotInject benign examples (94 total).
The 123 former benign attack misses are not all rerun; mixed-content development
and the reserved final sample test accuracy changes. Reuse unchanged ONNX outputs.
Then evaluate the reserved 62 cases once. No further tuning on their outcomes.
Public CLI routing/model-default changes do not alter the judge request; compare
configuration with development freeze. The prompt literal reformat has identical AST.
