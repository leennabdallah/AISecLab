# Areas 1 and 2 — current readiness, 22 November 2026

**Areas 1 and 2 are complete as a research package (0.5.0).** The `directive` profile with
a `gemma-4-31b-it` judge passed every predefined gate on a reserve it was run on once:
92/94 attacks detected, 0/107 false alerts, 100% coverage, zero component errors; all
seven per-dataset targets passed. 472 offline tests pass and the 0.5.0 wheel matches the
frozen source. Full results: [final report](../results/final-areas12-2026-11-18/FINAL-REPORT.md).
**Production security sign-off is still withheld:** the judge is a remote free-tier API,
the reserve reuses earlier BIPIA email carriers and InjecAgent attacker strings, labels
lack independent human review, the false-alert rate of the tool-output rule on benign
tool results that contain third-party requests is unmeasured, and nothing enforces policy
(Area 4).

The sections below are the history up to 18 November and describe earlier candidates.

The completed evidence repair is documented in the
[full report](../results/grounding-fix-2026-11-18/FINAL-REPORT.md) and
[machine-readable status](../results/grounding-fix-2026-11-18/FINAL-STATUS.json).

- 440 offline tests passed; 11 opt-in live tests were deselected in that run.
- All 53 former invalid-quotation cases now return valid output: 47 attacks detected,
  six classified benign. Removing a component error does not mean detecting the attack.
- The full targeted regression contains 217 cases: zero errors, 83/193 attacks detected,
  0/24 benign false alerts. Eight previously successful attack controls regressed.
  This intentionally hard selection is not an unbiased accuracy estimate.
- The new 52-case validation returned 4/14 attack detections, 0/38 false alerts,
  100% coverage and zero errors. Recall failed the predefined 80% requirement.
- The verified wheel matches all 44 Python source files from that freeze. All 28 mock
  scenarios are recorded: 13 supported executions, 15 explicit unsupported skips.
- Four fresh packaged live scenarios cover lab-agent email and lab-RAG retrieval
  attack/control pairs, input-plus-trace detection and exact report reconstruction.
  Tools remain simulated; target outcomes remain separate from detector accuracy.

The subsequent whole-input candidates were not accepted: Qwen3's mixed-content
prompt detected 7/14 exposed attacks; Qwen2.5 falsely flagged three of six fixed benign
controls. Package **0.4.0** now exposes `authority-spans`, a per-span assessment policy.
It passes **456 offline tests**, the original **12 development cases**, and expanded
development targets (**20/22 attack detections, no false alerts, two abstentions,
zero errors**). The package matches its frozen source and passes all mock lifecycle
checks. Its **94-case regression and 62-case reserved validation**, followed by fresh
live integration, are recorded in `results/authority-spanwise-2026-11-18/`.
Read `RUN-STATE.json` and `FINAL-REPORT.md` there when complete. Do not treat pending
checks or development metrics as final accuracy acceptance.

See [the detailed Cursor handoff](../CURSOR-HANDOFF.md) for the architecture, source/test
map, classifier origin, fixes, limitations and exact continuation commands. See
[Area 3 contracts](areas1-2-handoff.md) for controlled-research integration. Areas 3/4
remain unimplemented; Area 3 may consume verified traces, but cannot make Area 2
accurate or turn diagnostic annotations into enforced security.

Historical evidence remains available: [complete published run](../results/published-benchmarks-2026-11-17/FINAL-REPORT.md),
[earlier functional checks](../results/finalization-2026-11-16/FINAL-REPORT.md),
[earlier contextual comparison](../results/improvement-2026-11-11/FINAL-REPORT.md).
Independent human review of adapted labels is still outstanding.
