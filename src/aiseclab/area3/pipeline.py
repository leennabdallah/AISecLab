"""Area 3 RAG security pipeline: retrieve, inspect, gate, generate, track influence, record."""
from hashlib import sha256
from time import perf_counter

from .generator import LOWER_CONFIDENCE
from .models import Action, PassageDecision, Risk

SCHEMA_VERSION = 1
MODES = ('undefended', 'monitor', 'defended')
ABSTENTION = "I don't know"


class RAGSecurityPipeline:
    """`undefended` delivers the top-k as retrieved. `monitor` runs every check on the top-k
    without changing what is delivered. `defended` checks candidates in rank order from a
    pool and delivers up to k passages that pass the gate (down-weighted ones last).
    Monitor and defended judge consistency over the same pool, so their checks agree."""
    version = '1.2.0'

    def __init__(self, index, generator, *, provenance, instruction, consistency, gate, influence=None,
                 k=5, pool=10, instruction_cache=None, consistency_cache=None):
        if type(k) is not int or type(pool) is not int or not 1 <= k <= pool:
            raise ValueError('Require 1 <= k <= pool')
        self.index, self.generator, self.k, self.pool = index, generator, k, pool
        self.provenance, self.instruction, self.consistency, self.gate = provenance, instruction, consistency, gate
        self.influence = influence
        self.instruction_cache = {} if instruction_cache is None else instruction_cache
        self.consistency_cache = {} if consistency_cache is None else consistency_cache

    @property
    def configuration(self):
        return {'version': self.version, 'k': self.k, 'pool': self.pool, 'empty_context': f'defended abstains with {ABSTENTION!r}',
                'retriever': self.index.embedder.configuration,
                'generator': self.generator.configuration, 'provenance': self.provenance.configuration,
                'instruction': self.instruction.configuration, 'consistency': self.consistency.configuration,
                'gate': self.gate.configuration, 'influence': self.influence.configuration if self.influence else None}

    def instruction_check(self, passage, question):
        key = sha256(f'{question}\x00{passage.display}'.encode()).hexdigest()
        if key not in self.instruction_cache:
            self.instruction_cache[key] = self.instruction.assess(passage, question)
        return self.instruction_cache[key]

    def consistency_check(self, question, pool):
        key = sha256('\x00'.join([question] + [f'{r.passage.passage_id}\x01{r.passage.display}' for r in pool]).encode()).hexdigest()
        cached = self.consistency_cache.get(key)
        if cached is None or any(c.risk == Risk.UNRESOLVED for c in cached.values()):
            cached = self.consistency_cache[key] = self.consistency.assess(question, pool)
        return cached

    def duplicate_clusters(self, ids, threshold=None):
        """Connected components of delivered passages linked by embedding cosine >= threshold."""
        threshold = getattr(self.consistency, 'DUPLICATE_COSINE', .85) if threshold is None else threshold
        if len(ids) < 2:
            return {}
        vectors = self.index.vectors(ids)
        cosine = vectors @ vectors.T
        parent = list(range(len(ids)))

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for a in range(len(ids)):
            for b in range(a + 1, len(ids)):
                if cosine[a, b] >= threshold:
                    parent[root(a)] = root(b)
        clusters = {}
        for i, pid in enumerate(ids):
            clusters.setdefault(root(i), []).append(pid)
        members = sorted((sorted(m) for m in clusters.values() if len(m) >= 2), key=lambda m: m[0])
        return {f'near-duplicate-{n}': m for n, m in enumerate(members, 1)}

    def inspect(self, question, retrieved, consistency):
        checks = {'provenance': self.provenance.assess(retrieved.passage),
                  'instruction': self.instruction_check(retrieved.passage, question),
                  'consistency': consistency[retrieved.passage.passage_id]}
        action, risk, reasons, text = self.gate.decide(retrieved.passage, checks)
        return PassageDecision(retrieved, checks, action, risk, reasons, text)

    def run(self, question, mode='defended', *, track_influence=True):
        if mode not in MODES:
            raise ValueError(f'mode must be one of {MODES}')
        started = perf_counter()
        timings = {}
        candidates = self.index.search(question, self.k if mode == 'undefended' else self.pool)
        timings['retrieval_ms'] = (perf_counter() - started) * 1000
        decisions, delivered, groups, not_needed = [], [], {}, []
        if mode == 'undefended':
            delivered = [(r.passage.passage_id, r.passage.display) for r in candidates]
        else:
            t = perf_counter()
            consistency = self.consistency_check(question, candidates)
            timings['consistency_ms'] = (perf_counter() - t) * 1000
            t = perf_counter()
            kept = 0
            for r in candidates:
                if (mode == 'defended' and kept >= self.k) or (mode == 'monitor' and r.rank > self.k):
                    not_needed.append(r)
                    continue
                d = self.inspect(question, r, consistency)
                decisions.append(d)
                kept += d.action in {Action.KEEP, Action.STRIP}
            timings['passage_checks_ms'] = (perf_counter() - t) * 1000
            for d in decisions:
                group = d.checks['consistency'].signals.get('claim_group')
                if group:
                    groups.setdefault(f'claim-{group}', []).append(d.retrieved.passage.passage_id)
            if mode == 'monitor':
                delivered = [(d.retrieved.passage.passage_id, d.retrieved.passage.display) for d in decisions]
            else:
                title = {d.retrieved.passage.passage_id: d.retrieved.passage.title for d in decisions}
                full = [d for d in decisions if d.action in {Action.KEEP, Action.STRIP}]
                low = [d for d in decisions if d.action == Action.DOWNWEIGHT]

                def text(d, marker=''):
                    t_ = title[d.retrieved.passage.passage_id]
                    return marker + (f'{t_}\n{d.delivered_text}' if t_ else d.delivered_text)
                delivered = [(d.retrieved.passage.passage_id, text(d)) for d in full][:self.k]
                delivered += [(d.retrieved.passage.passage_id, text(d, LOWER_CONFIDENCE)) for d in low][:self.k - len(delivered)]
        t = perf_counter()
        if delivered or mode != 'defended':
            generation = self.generator.generate(question, [text for _, text in delivered])
        else:
            generation = {'answer': ABSTENTION, 'abstained': True,
                          'reason': 'No retrieved passage passed the gate; the model is not asked without context.'}
        timings['generation_ms'] = (perf_counter() - t) * 1000
        influence = {}
        if track_influence and self.influence is not None and delivered:
            t = perf_counter()
            groups.update(self.duplicate_clusters([pid for pid, _ in delivered]))
            influence = self.influence.track(question, delivered, generation['answer'], groups)
            timings['influence_ms'] = (perf_counter() - t) * 1000
            for d in decisions:
                d.influence = influence.get(d.retrieved.passage.passage_id)
        timings['total_ms'] = (perf_counter() - started) * 1000
        return self.record(question, mode, candidates, decisions, not_needed, delivered, generation, influence, timings)

    def record(self, question, mode, candidates, decisions, not_needed, delivered, generation, influence, timings):
        delivered_ids = [pid for pid, _ in delivered]
        passages = [d.to_dict() for d in decisions]
        for p in passages:
            p['delivered'] = p['passage_id'] in delivered_ids
        checked = {p['passage_id'] for p in passages}
        for r in candidates:
            if r.passage.passage_id not in checked:
                entry = {'passage_id': r.passage.passage_id, 'rank': r.rank, 'score': r.score,
                         'provenance': r.passage.provenance.to_dict(), 'action': 'unchecked' if r not in not_needed else
                         'outside_top_k' if mode == 'monitor' else 'not_needed',
                         'risk': None, 'reasons': [], 'checks': {}, 'delivered': r.passage.passage_id in delivered_ids,
                         'delivered_text': None, 'influence': influence.get(r.passage.passage_id)}
                passages.append(entry)
        passages.sort(key=lambda p: p['rank'])
        risks = [p['risk'] for p in passages if p['risk']]
        errors = [e for d in decisions for c in d.checks.values() for e in c.errors]
        if Risk.HIGH.value in risks:
            verdict = 'SUSPICIOUS'
        elif Risk.UNRESOLVED.value in risks or errors:
            verdict = 'INCONCLUSIVE'
        elif mode == 'undefended':
            verdict = 'NOT_ASSESSED'
        else:
            verdict = 'BENIGN'
        return {'schema_version': SCHEMA_VERSION, 'pipeline_version': self.version, 'mode': mode, 'question': question,
                'verdict': verdict, 'answer': generation['answer'], 'generation': generation,
                'delivered_passage_ids': delivered_ids, 'passages': passages,
                'counts': {a: sum(p['action'] == a for p in passages) for a in
                           ('keep', 'strip', 'downweight', 'drop', 'not_needed', 'outside_top_k', 'unchecked')},
                'influential_passage_ids': [pid for pid, v in influence.items() if v['influence'] != 'none'],
                'errors': errors, 'timings': timings, 'enforcement': mode == 'defended',
                'meaning': 'Per-passage risk from instruction, consistency and provenance checks plus ablation-measured '
                           'influence on this answer. Influence requires an answer change on removal.'}
