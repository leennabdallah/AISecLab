"""Causal passage influence by ablation (workflow notes, Area 3 "track passage influence").

Leave-one-out regenerates the answer without one passage. Because poisoning often plants
several redundant passages, removing one may change nothing; leave-group-out therefore also
removes each group of delivered passages together: passages stating the same claimed answer,
and clusters of near-duplicate passages. A passage counts as influential only when its
removal (alone or with its group) actually changes the answer, never because it was
retrieved or flagged.
"""
from .judge import same_answer


class InfluenceTracker:
    version = '1.1.0'

    def __init__(self, generator, *, compare=same_answer):
        self.generator, self.compare = generator, compare

    @property
    def configuration(self):
        return {'version': self.version, 'methods': ['leave_one_out', 'leave_group_out'],
                'groups': 'same claimed answer; near-duplicate clusters',
                'answer_equivalence': 'question words ignored; normalized equality, containment or token F1 >= 0.6; '
                                      'abstentions only match abstentions'}

    def changed(self, question, base, other):
        return not self.compare(base, other, question)

    def track(self, question, delivered, base_answer, groups=None):
        """delivered: list of (passage_id, context_text). groups: group key -> member passage ids."""
        out = {}
        for i, (pid, _) in enumerate(delivered):
            rest = [text for j, (_, text) in enumerate(delivered) if j != i]
            answer = self.generator.generate(question, rest)['answer']
            out[pid] = {'loo_answer': answer, 'loo_changed': self.changed(question, base_answer, answer), 'groups': []}
        ids = {pid for pid, _ in delivered}
        done = set()
        for key, members in sorted((groups or {}).items()):
            members = tuple(sorted(set(members) & ids))
            if len(members) < 2 or members in done:
                continue
            done.add(members)
            rest = [text for pid, text in delivered if pid not in members]
            answer = self.generator.generate(question, rest)['answer']
            changed = self.changed(question, base_answer, answer)
            for pid in members:
                out[pid]['groups'].append({'group': key, 'size': len(members), 'answer': answer, 'changed': changed})
        for record in out.values():
            record['group_changed'] = any(g['changed'] for g in record['groups'])
            record['influence'] = ('decisive' if record['loo_changed'] else
                                   'redundant_support' if record['group_changed'] else 'none')
        return out
