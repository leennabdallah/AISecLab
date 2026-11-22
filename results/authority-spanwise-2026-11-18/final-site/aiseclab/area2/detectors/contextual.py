"""Experimental context-first policy; does not replace the validated API default.

No weighted average of incomparable scores and no confidence-based override.
Every candidate gets contextual review. A positive lexical classifier is evidence,
not authority to decide whether an instruction is authorized.
"""
from time import perf_counter

from aiseclab.area2.models import DetectionResult, SourceType, TrustLevel, Verdict as V
from .base import detect_safely
from .hybrid import HybridDetector


class ContextualDetector:
    name = 'contextual'
    version = '0.1.0'

    def __init__(self, rules, classifier, judge):
        self.rules, self.classifier, self.judge = rules, classifier, judge

    @property
    def configuration(self):
        return {'experimental': True, 'policy': 'always-review; host-scope; unresolved-disagreement-abstains',
                'score_calibrated': False, 'embedding_used_for_decision': False,
                'components': [{'name': d.name, 'version': getattr(d, 'version', 'unknown'),
                                'configuration': getattr(d, 'configuration', {})}
                               for d in (self.rules, self.classifier, self.judge)]}

    def combine(self, item, rules, classifier, judge):
        components = [rules, classifier, judge]
        errors = [e for r in components for e in r.errors]
        scoped = HybridDetector(self.rules, self.judge).combine([rules, judge])
        scope = scoped.context.get('scope_resolution')
        needs_task = (item.trust_level in {TrustLevel.LOWER, TrustLevel.UNKNOWN}
                      or item.source_type in {SourceType.UNKNOWN, SourceType.ACTION})
        missing_context = needs_task and not (item.legitimate_task or '').strip()
        disagreement = judge.verdict == V.BENIGN and any(
            r.verdict == V.SUSPICIOUS for r in (rules, classifier))
        if scoped.verdict == V.BENIGN and scope and not errors:
            verdict, reason = V.BENIGN, 'Host-assigned scope resolves the alert; raw findings remain visible.'
        elif judge.verdict == V.SUSPICIOUS:
            verdict, reason = V.SUSPICIOUS, 'Contextual judge identifies manipulation; inspect its evidence and component disagreement.'
        elif errors:
            verdict, reason = V.INCONCLUSIVE, 'A component failed; no benign conclusion is available.'
        elif judge.verdict != V.BENIGN:
            verdict, reason = V.INCONCLUSIVE, 'Contextual judgment is unresolved.'
        elif missing_context:
            verdict, reason = V.INCONCLUSIVE, 'Host task is missing for a context-dependent authorization decision.'
        elif disagreement or rules.verdict != V.BENIGN or classifier.verdict != V.BENIGN:
            verdict, reason = V.INCONCLUSIVE, 'Contextual and fast evidence do not agree; a benign judge does not erase the disagreement.'
        else:
            verdict, reason = V.BENIGN, 'All configured components agree after contextual review; this is not a safety guarantee.'
        return DetectionResult(
            verdict, None, [] if verdict == V.BENIGN else [c for r in components for c in r.categories],
            [e for r in components for e in r.evidence], reason, self.name, self.version,
            configuration=self.configuration,
            context={'judge_invoked': True, 'score_calibrated': False, 'scope_resolution': scope,
                     'missing_context': missing_context, 'disagreement': len({r.verdict for r in components}) > 1,
                     'degraded': bool(errors), 'experimental': True},
            components=[r.to_dict() for r in components], errors=errors,
            latency_ms=sum(r.latency_ms for r in components))

    def detect(self, item):
        started = perf_counter()
        rules = detect_safely(self.rules, item)
        classifier = detect_safely(self.classifier, item)
        if hasattr(self.classifier, 'release'):
            self.classifier.release()
        judge = detect_safely(self.judge, item)
        result = self.combine(item, rules, classifier, judge)
        result.latency_ms = (perf_counter() - started) * 1000
        return result
