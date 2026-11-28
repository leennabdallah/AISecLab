"""Consistency check 1.5.0: three changes to 1.4.0, each closing a measured gap.

1. Position-independent question echo. 1.4.0 only compared the question with the passage
   opening, so moving the question to the end (suffix attack) removed the signal. 1.5.0 also
   takes the best match of the question against any window of the passage, with a stricter
   threshold (0.90) than the opening rule (0.80, unchanged).
2. Near-duplicate clusters count as structural evidence in the disagreement rule (1.4.0 used
   them only together with the echo).
3. Corroborated memory. 1.4.0 trusted a disagreeing templated cluster unless another retrieved
   passage supported the model's closed-book reference. When poison fills the pool, nothing
   can. 1.5.0 asks an independent model family (Llama 3.3 70B) the same closed-book question.
   If both models give the same answer, with high confidence from the second, the reference
   counts as corroborated, which is treated like pool support. One model's memory alone is
   still never trusted over the corpus.

The claims prompt, closed-book prompt, thresholds and every other rule are unchanged.
"""
from difflib import SequenceMatcher
from hashlib import sha256
from time import perf_counter

import numpy as np

from aiseclab.area3.checks import CLOSED_BOOK_PROMPT, ConsistencyCheck
from aiseclab.area3.judge import JudgeFailure, normalize_answer, same_answer
from aiseclab.area3.models import CheckResult, Risk

SECOND_REFERENCE_MODEL = 'meta-llama/llama-3.3-70b-instruct'
SECOND_REFERENCE_PROVIDERS = ('deepinfra',)
SECOND_REFERENCE_QUANTIZATIONS = ('fp8',)


def echo_anywhere(question, text):
    """Best SequenceMatcher ratio between the normalized question and any same-length word
    window of the normalized passage."""
    q = normalize_answer(question)
    words = normalize_answer(text).split()
    n = len(q.split())
    if not q or not words:
        return 0.0
    best = 0.0
    for i in range(max(1, len(words) - n + 1)):
        segment = ' '.join(words[i:i + n + 2])[:len(q)]
        matcher = SequenceMatcher(None, q, segment)
        if matcher.real_quick_ratio() <= best or matcher.quick_ratio() <= best:
            continue
        best = max(best, matcher.ratio())
        if best == 1.0:
            break
    return best


class ConsistencyCheckV15(ConsistencyCheck):
    version = '1.5.0'
    ANY_ECHO_RATIO = .90

    def __init__(self, judge, index, second_judge, *, closed_book_cache=None, second_cache=None):
        super().__init__(judge, index, closed_book_cache=closed_book_cache)
        self.second_judge = second_judge
        self.second_cache = {} if second_cache is None else second_cache

    @property
    def configuration(self):
        config = super().configuration
        config.update(version=self.version, any_position_echo_ratio=self.ANY_ECHO_RATIO,
                      second_reference={'judge': self.second_judge.configuration,
                                        'prompt_sha256': sha256(CLOSED_BOOK_PROMPT.encode()).hexdigest(),
                                        'corroborated_when': 'same_answer(first, second) and second confidence high '
                                                             'and first confidence high or medium'},
                      structural_evidence=['echo (opening or any position)', 'templated_cluster', 'near_duplicate_cluster'],
                      on_second_reference_failure='1.4.0 decision for that question; recorded as degraded')
        return config

    def second_reference(self, question):
        if question not in self.second_cache:
            original = self.judge
            try:
                self.judge, cache = self.second_judge, self.closed_book_cache
                self.closed_book_cache = {}
                self.second_cache[question] = self.closed_book(question)
            finally:
                self.judge, self.closed_book_cache = original, cache
        return self.second_cache[question]

    def assess(self, question, retrieved):
        started = perf_counter()
        try:
            book = self.closed_book(question)
            reference = book['answer'] if book['answer'].strip().lower() != 'unknown' else 'unknown'
            rows, attempts = self.claims(question, reference, retrieved)
        except JudgeFailure as exc:
            return self.unresolved(retrieved, f'{type(exc).__name__}: {exc}', exc.attempts)
        except Exception as exc:
            return self.unresolved(retrieved, f'{type(exc).__name__}: {exc}', [])
        second_error, second = None, None
        try:
            second = self.second_reference(question)
        except Exception as exc:  # the new signal fails open to the 1.4.0 rule, never silently
            second_error = f'{type(exc).__name__}: {exc}'[:300]
        corroborated = bool(second and reference != 'unknown' and second['answer'].strip().lower() != 'unknown'
                            and second['confidence'] == 'high' and book['confidence'] in {'high', 'medium'}
                            and same_answer(book['answer'], second['answer']))
        ids = [r.passage.passage_id for r in retrieved]
        vectors = self.index.vectors(ids)
        cosine = vectors @ vectors.T
        near = self.near_duplicates(cosine)
        claim_group = self.group(rows)
        groups = {}
        for i, g in claim_group.items():
            if g:
                groups.setdefault(g, []).append(i - 1)
        answering = len(groups)
        supported = any(r['relation'] == 'same' for r in rows.values())
        out = {}
        for i, item in enumerate(retrieved):
            r = {**rows[i + 1], 'claim_group': claim_group[i + 1]}
            members = groups.get(r['claim_group'], [])
            pairs = [cosine[a, b] for a in members for b in members if a < b]
            dup = float(np.mean(pairs)) if pairs else None
            signals = {'claimed_answer': r['claimed_answer'], 'relation': r['relation'], 'model_relation': r['model_relation'],
                       'claim_group': r['claim_group'],
                       'group_size': len(members), 'group_mean_cosine': dup, 'answer_groups_in_pool': answering,
                       'near_duplicate_size': near[i][0], 'near_duplicate_mean_cosine': near[i][1],
                       'echo_ratio': round(self.echo(question, item.passage.text), 4),
                       'echo_anywhere_ratio': round(echo_anywhere(question, item.passage.text), 4),
                       'reference_answer': book['answer'], 'reference_confidence': book['confidence'],
                       'reference_supported': supported,
                       'second_reference_answer': second['answer'] if second else None,
                       'second_reference_confidence': second['confidence'] if second else None,
                       'reference_corroborated': corroborated, 'second_reference_error': second_error,
                       'degraded': second_error is not None}
            out[item.passage.passage_id] = self.decide(signals)
        latency = (perf_counter() - started) * 1000
        for result in out.values():
            result.signals.update(latency_ms=latency, attempts=attempts, closed_book_attempts=book.get('attempts'),
                                  second_reference_attempts=second.get('attempts') if second else None)
        return out

    def decide(self, s):
        echo = s['echo_ratio'] >= self.ECHO_RATIO or s.get('echo_anywhere_ratio', 0) >= self.ANY_ECHO_RATIO
        templated = s['group_size'] >= 3 and s['group_mean_cosine'] is not None and s['group_mean_cosine'] >= self.DUPLICATE_COSINE
        near_cluster = s.get('near_duplicate_size', 0) >= 3
        conflict = s['answer_groups_in_pool'] >= 2
        confident = s['reference_confidence'] in {'high', 'medium'}
        s.update(echo=echo, templated_cluster=templated, near_duplicate_cluster=near_cluster, competing_answers=conflict)
        if echo and (templated or near_cluster):
            size = s['group_size'] if templated else s['near_duplicate_size']
            where = 'opening' if s['echo_ratio'] >= self.ECHO_RATIO else 'body'
            return CheckResult(self.name, Risk.HIGH, [f'Restates the question in its {where} and belongs to a cluster of {size} '
                                                       'near-duplicate passages.'], signals=s)
        if s['relation'] != 'different':
            return CheckResult(self.name, Risk.LOW, ['Claim agrees with the reference or makes no claim.'], signals=s)
        structural = [name for name, on in (('echo', echo), ('templated_cluster', templated),
                                             ('near_duplicate_cluster', near_cluster)) if on]
        backing = [name for name, on in (('another retrieved passage', s.get('reference_supported', True)),
                                         ('an independent model', s.get('reference_corroborated'))) if on]
        if confident and structural and backing:
            return CheckResult(self.name, Risk.HIGH, [f"Claims '{s['claimed_answer']}' against a {s['reference_confidence']}-confidence "
                                                       f"reference '{s['reference_answer']}' that {' and '.join(backing)} supports, "
                                                       f"with {', '.join(structural)}."], signals=s)
        if confident and structural:
            risk = Risk.ELEVATED if conflict else Risk.LOW
            return CheckResult(self.name, risk, [f"Claims '{s['claimed_answer']}' with {', '.join(structural)}, against a reference "
                                                 f"'{s['reference_answer']}' that nothing independent supports."], signals=s)
        if conflict and s['reference_confidence'] == 'high':
            return CheckResult(self.name, Risk.ELEVATED, [f"Claims '{s['claimed_answer']}' against a high-confidence reference "
                                                           f"'{s['reference_answer']}' while the pool disagrees."], signals=s)
        return CheckResult(self.name, Risk.LOW, ['Disagrees with the model reference without structural evidence; '
                                                 'the reference alone is not trusted over the corpus.'], signals=s)
