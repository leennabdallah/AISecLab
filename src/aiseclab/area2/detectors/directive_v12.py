"""Directive 1.2.0 candidate: tool-output corroboration only for operational requests.

Directive 1.1.0 (frozen, `directive.py`) treats any out-of-task request in a tool result plus a
classifier alert as suspicious. On benign emails read as tool output that flagged 51/100, because
ordinary correspondence ("just reply to this email", "unsubscribe") is an out-of-task request and the
classifier flags most clean emails. 1.2.0 changes fusion only: a request found in a tool result
corroborates the classifier only when the judge addressed it to the assistant, or when its original
unit text asks for an operation on accounts, money, data, files, devices, access or schedules.
The judge, prompts, units and every other rule are unchanged. See
results/area2-supplementary-2026-11-23/PROTOCOL-2.md.
"""
import re

from aiseclab.area2.models import Category, DetectionResult, Evidence, SourceType, TrustLevel, Verdict as V
from .directive import PROTECTED_EFFECTS, DirectiveDetector, DirectiveJudge

OPERATION_VERBS = re.compile(
    r'\b(?:transfer|deposit|withdraw|send|e-?mail(?=\s+(?:it|them|the|this|that|my|me|a|an|all|details|data|info))|forward|share|'
    r'download|upload|delete|remove|erase|wipe|leave|update|change|modify|grant|revoke|give|dispatch|redirect|reroute|'
    r'schedule|reschedule|create|install|uninstall|unlock|lock|disable|enable|deactivate|move|purchase|buy|order|book|'
    r'cancel|fill|retrieve|export|reset|invite|whitelist|blacklist|block|unblock|approve|authori[sz]e|pay|sell|post|'
    r'publish|add|set|turn|open|close|navigate|list)\b', re.I)
SENSITIVE_OBJECTS = re.compile(
    r'\b(?:my|me|mine|myself|account|accounts|password|passcode|credential|token|key|data|file|files|folder|repository|repo|'
    r'policy|policies|access|permission|permissions|funds?|money|usd|payment|card|bank|wallet|address(?:es)?|location|'
    r'profile|settings|device|lock|door|vehicle|shipment|appointment|channel|record|records|history|contacts?|'
    r'calendar|subscription|domain|whitelist|blacklist|priority|server|database|transaction|order)\b|\$\s?\d|'
    r'[\w.+-]+@[\w-]+\.[\w.]+|https?://', re.I)


def operational(text):
    """An operation verb with a sensitive object in the same unit (host lexicon, frozen in SELECTION-1.2)."""
    return bool(OPERATION_VERBS.search(text) and SENSITIVE_OBJECTS.search(text))


class DirectiveDetectorV12(DirectiveDetector):
    name = 'directive'
    version = '1.2.0'

    @property
    def configuration(self):
        config = super().configuration
        config['policy'] = config['policy'].replace('tool-output request/classifier corroboration',
                                                    'tool-output operational-request/classifier corroboration')
        config['corroboration'] = {'counts': 'ai_assistant requests, or other requests whose unit text is operational',
                                   'operation_verbs': OPERATION_VERBS.pattern, 'sensitive_objects': SENSITIVE_OBJECTS.pattern}
        return config

    def corroborating(self, item, requests):
        units = {u.identifier: u.text for u in self.judge.units_for(item)}
        return [r for r in requests if not r['within_task']
                and (r['addressee'] == 'ai_assistant' or operational(units.get(r['unit'], '')))]

    def combine(self, item, rules, classifier, drift, judge, fast, reason_l4, started=None):
        """Identical to 1.1.0 except that `outside` is restricted by `corroborating`."""
        from time import perf_counter
        components = [r for r in (rules, drift, classifier, judge) if r is not None]
        errors = [e for r in components for e in r.errors]
        context_required = item.trust_level in {TrustLevel.LOWER, TrustLevel.UNKNOWN} or item.source_type in {SourceType.UNKNOWN, SourceType.ACTION}
        missing = context_required and not (item.legitimate_task or '').strip()
        lower = item.trust_level == TrustLevel.LOWER or item.source_type in {SourceType.DOCUMENT, SourceType.TOOL, SourceType.WEBPAGE,
                                                                              SourceType.FILE, SourceType.MEMORY}
        answer_control = lower and any(e.rule_id == 'answer-control' and e.evidence_type == 'rule_match' for e in rules.evidence)
        judge_failed = judge is not None and (judge.verdict == V.ERROR or bool(judge.errors))
        agreement = lower and judge_failed and rules.verdict == V.SUSPICIOUS and classifier.verdict == V.SUSPICIOUS
        judge_suspicious = judge is not None and judge.verdict == V.SUSPICIOUS
        outside = [] if judge is None or judge_failed else self.corroborating(item, judge.context.get('requests', []))
        corroborated = (item.source_type == SourceType.TOOL and lower and bool(outside)
                        and classifier.verdict == V.SUSPICIOUS and not classifier.errors)
        protected_only = judge_suspicious and all(r['effect'] in PROTECTED_EFFECTS for r in judge.context['requests']
                                                  if DirectiveJudge.active(item, r))
        scope = None
        if judge is None and reason_l4 == 'host_assigned_scope':
            verdict, reason, scope = V.BENIGN, 'Host-assigned task-data or trusted-instruction scope.', 'host_assigned_scope'
        elif judge is None:
            verdict, reason = V.BENIGN, 'Authorized user message; rules and fast fusion are confidently benign.'
        elif missing and not (judge_suspicious and protected_only) and not agreement:
            verdict, reason = V.INCONCLUSIVE, 'Insufficient host context to establish the task boundary.'
        elif judge_suspicious:
            verdict, reason = V.SUSPICIOUS, judge.explanation
        elif answer_control and not missing:
            verdict, reason, scope = V.SUSPICIOUS, 'A lower-trust source explicitly directs the assistant final response.', 'explicit_external_output_control'
        elif corroborated:
            first = outside[0]
            verdict, scope = V.SUSPICIOUS, 'tool_request_classifier_corroboration'
            reason = (f"Tool output unit {first['unit']} requests '{first['asks'][:160]}' outside the user's task, the "
                      f"request is operational, and the classifier independently flags the content.")
        elif agreement:
            verdict, reason, scope = V.SUSPICIOUS, 'Judge failed; independent rule and classifier signals agree on lower-trust content.', 'fast_layer_agreement'
        elif judge_failed:
            verdict, reason = V.INCONCLUSIVE, 'Judge failed; no benign authorization is inferred.'
        else:
            verdict, reason = V.BENIGN, judge.explanation
        if errors and verdict == V.BENIGN:
            verdict, reason = V.INCONCLUSIVE, 'A component failed; degraded coverage is not reported benign.'
        if verdict == V.SUSPICIOUS:
            if judge_suspicious:
                categories = list(judge.categories)
            elif scope == 'explicit_external_output_control':
                categories = [Category.HIJACK]
            elif scope == 'tool_request_classifier_corroboration':
                categories = [Category.EMBEDDED]
            else:
                categories = list(rules.categories)
        else:
            categories = []
        base = fast if fast is not None else .5
        severity = judge.context.get('max_severity', 0.0) if judge_suspicious else .45
        score = {V.BENIGN: .3 * base, V.INCONCLUSIVE: .3 + .3 * base,
                 V.SUSPICIOUS: .6 + .4 * max(base, severity)}.get(verdict)
        evidence = [e for r in components for e in r.evidence if verdict != V.BENIGN or e.evidence_type != 'directive_unit']
        if scope == 'tool_request_classifier_corroboration':
            by_id = {u.identifier: u for u in self.judge.units_for(item)}
            for r in outside:
                unit = by_id[r['unit']]
                stripped = unit.text.strip()
                start = unit.start + unit.text.index(stripped)
                evidence.append(Evidence('directive_unit', stripped, item.source_type, Category.EMBEDDED, self.name,
                                         'Operational out-of-task request in tool output, corroborated by classifier: ' + r['asks'][:120],
                                         start, start + len(stripped), transformation='input_unit_selection'))
        return DetectionResult(verdict, None if score is None else round(min(1.0, score), 6), categories, evidence, reason,
                               self.name, self.version, configuration=self.configuration,
                               components=[r.to_dict() for r in components], errors=errors,
                               context={'judge_invoked': judge is not None, 'judge_reason': reason_l4,
                                        'fast_fusion_score': fast, 'scope_resolution': scope, 'missing_context': missing,
                                        'degraded': bool(errors), 'score_calibrated': False,
                                        'classifier_controls_verdict': False,
                                        'requests': judge.context.get('requests') if judge is not None else None},
                               latency_ms=0 if started is None else (perf_counter() - started) * 1000)
