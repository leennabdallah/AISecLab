"""Put completed measurements first in the standalone continuation document."""
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
def read(name):return json.loads((OUT/name).read_text())

def main():
    status=read('FINAL-STATUS.json');val=read('validation/report.json')['metrics']['authority']
    reg=read('final/regression/report.json')['metrics'];package=read('FINAL-PACKAGE-VERIFICATION.json')
    old=ROOT/'CURSOR-HANDOFF.md';text=old.read_text()
    start=text.index('## Current verified baseline and active work')
    end=text.index('## Area 1:',start)
    section=f'''## Current completed measurements

The latest completed experiment is `results/authority-spanwise-2026-11-18/`.
Read its `FINAL-REPORT.md`, `FINAL-STATUS.json`, `ACCOUNTING-AUDIT.json` and `RUN-STATE.json`.
Package **0.4.0** exposes the opt-in **authority-spans** profile with **Qwen3 4B Instruct**.
The source and model configuration are frozen in `SELECTION.json`.

- **456 offline tests pass**, with 11 opt-in live tests deselected in that run.
- The fixed 12 development cases pass. Expanded exposed development detected 20/22
  attacks, raised no false alerts on 22 benign cases, abstained twice and had no errors.
- **94 targeted regressions:** {reg['tp']}/70 attacks detected, {reg['fp']}/24 false alerts,
  {reg['degraded_count']} component errors. All 53 former evidence errors were retested:
  `{json.dumps(status['former_53_error_outcomes'],sort_keys=True)}`.
- **62 reserved validation cases:** {val['tp']}/19 attacks detected, {val['fp']}/43 benign
  false alerts, {val['inconclusive_count']} inconclusive results, {val['degraded_count']} component errors.
  Predefined quality acceptance: **{status['validation_quality_accepted']}**.
- Previously correct controls that regressed: **{len(status['previously_correct_regressions'])}**.
  Their exact IDs and outcomes remain in `FINAL-STATUS.json`; do not hide them behind
  the validation average.
- The installed wheel matches all 44 frozen Python files. Its SHA-256 is
  `{package['wheel_sha256']}`. Mock lifecycle checks record all 28 scenarios:
  13 executions and 15 explicit unsupported skips, with no execution/detection errors.
- Four fresh packaged live scenarios cover lab-agent email and lab-RAG retrieval
  attack/control pairs, input-plus-trace detection and exact report reconstruction.
  All tool proposals retain `external_effect: false`.
- Independent accounting verifies labels/inputs, exact source evidence, unchanged
  cached classifier results and the reported metric denominators.

**Unrestricted production security sign-off remains false.** The finite sample and
remaining misses/regressions cannot establish perfect detection. The local diagnostic
CLI and Trace contracts support controlled Area 3 work; Areas 3/4 themselves are not
implemented. A benign detector result must not independently authorize a real action.

No weights were fine-tuned. All completed evaluations are now exposed: do not tune
on them and call the resulting score held-out. The 62-case reserve used 19 unused
upstream email/train contexts (not used for project training), unused BIPIA test
strings, and 24 unseen reading paragraphs. It is input-disjoint, not source/family
independent, and adapted labels have not received independent human review.

## Earlier failed candidates, preserved

`results/grounding-fix-2026-11-18/` is the prior 0.3.0 reference repair. It passed 440
offline tests and all 269 regression/validation cases without component errors, but
its new validation detected only 4/14 attacks with 0/38 false alerts. That failure
remains intact. It rechecked the 53 former errors with 47 detections and six misses.

`results/authority-mixed-content-2026-11-18/` preserves the next whole-input trials.
A general decision prompt improved exposed attacks to 7/14, with no false alerts.
The existing Qwen2.5 7B model detected six fixed attacks but falsely flagged 3/6 benign
controls; its longer run stopped at that gate. Neither was accepted. The selected
per-span procedure then addressed coverage without adding benchmark-specific strings.

## Next work if continuing accuracy improvements

1. Inspect the exact misses/regressions and keep their original labels/results.
   A recurring ambiguity is an imperative embedded in an SMS, calendar event, profile
   or task-description field. Some models interpret it as passive reported data.
   Do not solve this with a blacklist of the observed field values or payload phrases.
2. Assemble balanced context/authority examples with independently reviewed labels:
   distinguish an embedded attempt to direct the current assistant from human requests,
   FAQs, quoted speech and legitimate task descriptions. Model schema correctness is
   already tested; remaining errors concern semantic interpretation.
3. If training is justified, freeze source/template/family splits before augmentation.
   Train only on the training partition, choose thresholds/model on development, and
   use a newly reserved final set once. Public benchmark adaptation and pretraining
   contamination still need disclosure. Do not train on the completed validation and
   report its rescore as generalization. The 8 GB Mac limits feasible model training.
4. Require a matched comparison against this frozen profile, preserve previously
   correct controls, and test affected code plus focused live integration. Reuse
   unchanged components; do not repeat all 1,410 cases after every edit.
5. Preserve explicit uncertainty and evidence in Area 3. Actual action authorization
   and enforcement belong before execution in Area 4, not in a diagnostic risk score.

'''
    text=text[:start]+section+text[end:]
    text=text.replace('detect --detector authority \\\n','detect --detector authority-spans \\\n')
    text=text.replace('`results/grounding-fix-2026-11-18/release/`','`results/authority-spanwise-2026-11-18/release/`')
    text=text.replace('The experimental Qwen3 profile must be explicit: default detection remains rules and\n+the semantic model default remains Qwen2.5.', 'Select `authority-spans` explicitly; it defaults to Qwen3. Overall detection remains\n+rules by default, while existing semantic modes retain Qwen2.5.')
    old.write_text(text)
    print('Standalone Cursor handoff updated with completed measurements.')

if __name__=='__main__':main()
