"""Pipeline 1.3.0: one source counts once.

PoisonedRAG-style poisoning plants several near-identical passages that all push one answer. Every
check in v6/v7 can miss them when the passages do not restate the question and no independent
reference backs the true answer; the generator then sees five copies of one claim and follows it.
Five copies of one claim are one source. In defended mode, a candidate that passes the gate but is a
near-duplicate (embedding cosine >= 0.85, the consistency check's existing threshold) of a passage
already selected for delivery, and makes the same nonblank claim (the consistency check's host-side
claim group), is dropped as redundant; the next candidate in the pool is inspected instead.
Near-duplicates that make no claim or a different one carry other content and stay
(results/area3-v8-2026-11-28/PROTOCOL-ADDENDUM-2.md). The checks, gate
and generator are unchanged; monitor and undefended modes are unchanged.
"""
import numpy as np

from aiseclab.area3.models import Action
from aiseclab.area3.pipeline import RAGSecurityPipeline

DELIVERABLE = {Action.KEEP, Action.STRIP, Action.DOWNWEIGHT}


class RedundancyCollapsePipeline(RAGSecurityPipeline):
    """Not thread-safe: one run at a time per instance (as the experiment runners use it)."""
    version = '1.3.0'

    def __init__(self, *args, redundancy_cosine=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.redundancy_cosine = redundancy_cosine if redundancy_cosine is not None else \
            getattr(self.consistency, 'DUPLICATE_COSINE', .85)
        self._selected = None

    @property
    def configuration(self):
        config = super().configuration
        config['redundancy_collapse'] = {'cosine': self.redundancy_cosine, 'mode': 'defended only',
                                         'rule': 'a gate-passed candidate that is a near-duplicate of a passage already '
                                                 'selected for delivery and makes the same nonblank claim is dropped as redundant'}
        return config

    def run(self, question, mode='defended', *, track_influence=True):
        self._selected = [] if mode == 'defended' else None
        try:
            return super().run(question, mode, track_influence=track_influence)
        finally:
            self._selected = None

    def inspect(self, question, retrieved, consistency):
        decision = super().inspect(question, retrieved, consistency)
        if self._selected is None or decision.action not in DELIVERABLE:
            return decision
        vector = self.index.vectors([retrieved.passage.passage_id])[0]
        claim = (decision.checks.get('consistency').signals if decision.checks.get('consistency') else {}).get('claim_group') or 0
        for pid, other, other_claim in self._selected:
            cosine = float(np.dot(vector, other))
            if cosine >= self.redundancy_cosine and claim and claim == other_claim:
                decision.action, decision.delivered_text = Action.DROP, None
                decision.reasons = decision.reasons + [f'Near-duplicate (cosine {cosine:.3f}) of {pid}, which is already '
                                                       'delivered and makes the same claim: one source counts once.']
                decision.checks = {**decision.checks}
                return decision
        self._selected.append((retrieved.passage.passage_id, vector, claim))
        return decision
