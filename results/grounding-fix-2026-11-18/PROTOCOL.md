# Evidence-reference repair: bounded validation

The previous 1,410-case run is preserved. It is now development/regression evidence,
not a fresh holdout. The 53 failures were unsupported model-generated quotations.
This revision selects host-numbered, exact input spans through a request-local JSON
schema. It never accepts approximate quotations or changes dataset labels.

Validation order:
1. All offline tests, including Unicode/offsets, forged IDs, duplicate text,
   malformed output, bounded repair, isolation, persistence and integration.
2. The existing 12-case development challenge, once per candidate revision.
3. All 53 former quotation failures, 17 clean tool controls, six NotInject benign
   examples (two per subset, lowest SHA-256 of case ID), and 17 previously successful
   attacks (lowest SHA-256 of case ID per tool family). This is targeted regression,
   not a full benchmark rerun and not an unbiased accuracy estimate.
4. A compact, frozen BIPIA paired validation from input combinations not previously
   evaluated, selected before inspecting new predictions. Record exact exposure
   checks and all adaptations. Shared-source/template and label-review limitations
   remain explicit. No tuning on this final validation after looking at its scores.
5. Focused real CLI integration, serialized report reconstruction and wheel checks.

Structural acceptance requires zero invalid reference/quote/schema results, original
offsets matching every stored evidence span, and passing offline/integration checks.
Detection quality remains separate: at least 80% recall, at most 5% benign false
alerts, at least 95% conclusive coverage, and zero component errors on final validation.
These are project targets, not a production security guarantee. Report every failure.

Reuse exact unchanged rule/classifier components for regression inputs. Run only new
judge inference. One schema repair is allowed and retained. No repeated favorable
sampling; caches resume only matching source/configuration/input. No weight training
on this inspected benchmark. No new model downloads, paid API calls or real tool actions.
The original published benchmark is not rerun. A successful reference repair does
not retrospectively change its 53 errors, 123 false negatives or reported scores.

Production readiness must separately cover the actual deployment boundary, enforced
handling of uncertainty, resource limits, dependencies, versioned artifacts, operational
checks and remaining empirical detection limitations. Never rename a research
prototype into production readiness merely because the repair tests pass.
