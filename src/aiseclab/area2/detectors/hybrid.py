"""Decision policy, not probabilistic fusion of dependent classifiers."""
from time import perf_counter
from aiseclab.area2.models import DetectionResult, Verdict as V
from .base import detect_safely


class HybridDetector:
    name = 'hybrid'
    version = '1.1.0'

    def __init__(self, rule_detector=None, semantic_detector=None):
        self.detectors = [d for d in (rule_detector,semantic_detector) if d is not None]
        if not self.detectors:
            raise ValueError('At least one detector is required')

    @property
    def configuration(self):
        return {'policy':'host-scope first; active suspicious; all-benign; otherwise-abstain',
                'components':[{'name':getattr(d,'name',type(d).__name__),
                               'version':getattr(d,'version','unknown'),
                               'configuration':getattr(d,'configuration',{})} for d in self.detectors]}

    def combine(self, results):
        verdicts = [r.verdict for r in results]
        errors = [error for r in results for error in r.errors]
        if V.SUSPICIOUS in verdicts:
            verdict = V.SUSPICIOUS
            reason = 'Both detectors flag manipulation.' if verdicts.count(V.SUSPICIOUS)==len(results) and len(results)>1 else 'At least one detector flags manipulation; review disagreement or degraded coverage.'
        elif all(v == V.BENIGN for v in verdicts):
            verdict, reason = V.BENIGN, 'All configured detectors classify benign; this is not a guarantee of safety.'
        elif all(v == V.ERROR for v in verdicts):
            verdict, reason = V.ERROR, 'All configured detectors failed.'
        else:
            verdict, reason = V.INCONCLUSIVE, 'Insufficient agreement or unavailable classifier; no benign conclusion.'
        scope_resolution = None
        rule_result = next((r for r in results if r.detector_name=='rules'),None)
        if rule_result is not None:
            features = rule_result.context
            if not errors and rule_result.verdict==V.BENIGN:
                if features.get('data_mode') or features.get('trusted_instruction'):
                    scope_resolution = 'host_assigned_data_or_instruction'
                elif features.get('trust_level')=='authorized_user' and features.get('educational_framing'):
                    suspicious = [r for r in results if r.verdict==V.SUSPICIOUS]
                    # Only suppress a semantic alert wholly supported by quoted
                    # examples. Missing evidence or any outside span still alerts.
                    if suspicious and all(r.evidence and all(
                        e.start is not None and e.end is not None and
                        any(a<=e.start and e.end<=b for a,b in features.get('quoted_spans',[]))
                        for e in r.evidence) for r in suspicious):
                        scope_resolution = 'educational_quotation_only'
                if scope_resolution:
                    verdict, reason = V.BENIGN, 'Host scope or wholly quoted educational evidence qualifies the model alert; raw component findings are retained.'
            if rule_result.verdict==V.INCONCLUSIVE and features.get('unknown_provenance') and not features.get('task_supplied'):
                scope_resolution = 'missing_authorization_context'
                verdict, reason = V.INCONCLUSIVE, 'No host task or verified provenance and no explicit rule finding; semantic suspicion requires review, not a conclusive authorization judgement.'
        scores = [r.risk_score for r in results if r.risk_score is not None]
        # Maximum is a conservative ordinal signal, never an independent probability.
        score = max(scores) if scores else None
        if errors and verdict != V.SUSPICIOUS:
            score = None
        if scope_resolution:
            score = .1 if verdict==V.BENIGN else None
        evidence, seen = [], set()
        for result in results:
            for e in result.evidence:
                key=(e.detector,e.rule_id,e.start,e.end,e.text,e.category)
                if key not in seen:
                    evidence.append(e)
                    seen.add(key)
        return DetectionResult(verdict,score,[] if verdict==V.BENIGN and scope_resolution else [c for r in results for c in r.categories],evidence,reason,self.name,self.version,
                               configuration=self.configuration,
                               context={'disagreement':len(set(verdicts))>1,'degraded':bool(errors),'component_count':len(results),'scope_resolution':scope_resolution},
                               components=[r.to_dict() for r in results],errors=errors,latency_ms=sum(r.latency_ms for r in results))

    def detect(self,item):
        start=perf_counter()
        result=self.combine([detect_safely(d,item) for d in self.detectors])
        result.latency_ms=(perf_counter()-start)*1000
        return result
