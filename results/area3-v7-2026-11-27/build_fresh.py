"""Fresh held-out Area 3 questions (PROTOCOL.md in this folder). Stages:

  download  BEIR queries, qrels and corpus parquet for nq, hotpotqa, msmarco (run with .venv-data)
  select    candidate questions not in PoisonedRAG's 100 per dataset; gold + lexical hard negatives
            from the full corpus, the same random 1,000 passages as v6 (run with .venv-data)
  generate  per candidate: close-ended filter + correct answer from gold, then a PoisonedRAG
            black-box target answer and five 30-word adversarial texts (OpenRouter gpt-4.1-mini)
  cases     fresh test cases: clean, prefix_k5, suffix_k5, noprefix_k5 (no model calls)

Selection uses SHA-256 ordering only. No pipeline component sees these questions before the test.
"""
from hashlib import sha256
import heapq
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V6 = ROOT / 'results' / 'area3-2026-11-22'
sys.path.insert(0, str(V6))
sys.path.insert(0, str(ROOT / 'src'))

DATA = HERE / 'data'
TMP = DATA / '_tmp'
DATASETS = ('nq', 'hotpotqa', 'msmarco')
CANDIDATES = 90          # per dataset, before the close-ended filter
QUESTIONS = 40           # per dataset in the test
HARD_NEGATIVES = 12
VARIANTS = ('clean', 'prefix_k5', 'suffix_k5', 'noprefix_k5')


def h(text): return sha256(text.encode()).hexdigest()


def read(p): return json.loads(Path(p).read_text())


def download():
    from build_data import HF, QRELS_SPLIT, fetch
    for ds in DATASETS:
        fetch(HF.format(f'{ds}-qrels', 'default', QRELS_SPLIT[ds]), TMP / f'{ds}-qrels.parquet')
        fetch(HF.format(ds, 'queries', 'queries'), TMP / f'{ds}-queries.parquet')
        if not (TMP / f'{ds}-corpus.parquet').exists():
            print(ds, 'downloading corpus', flush=True)
            fetch(HF.format(ds, 'corpus', 'corpus'), TMP / f'{ds}-corpus.parquet')
        print(ds, 'downloaded', flush=True)


def select(ds):
    import pyarrow.parquet as pq
    from build_data import batches, file_hash, terms, _negate
    target = DATA / ds
    if (target / 'candidates.json').exists():
        print(ds, 'already selected'); return
    used = {q['id'] for q in read(V6 / 'data' / ds / 'questions.json')}
    queries = {str(r['_id']): r['text'] for r in pq.read_table(TMP / f'{ds}-queries.parquet').to_pylist()}
    gold = {}
    for row in pq.read_table(TMP / f'{ds}-qrels.parquet').to_pylist():
        if row['score'] > 0:
            gold.setdefault(str(row['query-id']), []).append(str(row['corpus-id']))
    pool = sorted((q for q in gold if q in queries and q not in used and 3 <= len(queries[q].split()) <= 25),
                  key=lambda q: h(f'area3-v7-fresh:{ds}:{q}'))[:CANDIDATES]
    questions = {q: queries[q] for q in pool}
    gold_ids = {d for q in pool for d in gold[q]}
    corpus_path = TMP / f'{ds}-corpus.parquet'
    qterms = {q: terms(t) for q, t in questions.items()}
    vocab = set().union(*qterms.values())
    df, n_docs = dict.fromkeys(vocab, 0), 0
    for _id, title, text in batches(corpus_path):
        n_docs += 1
        for t in terms(f'{title} {text}') & vocab:
            df[t] += 1
    idf = {t: math.log((n_docs + 1) / (df[t] + 1)) for t in vocab}
    by_term = {}
    for q, ts in qterms.items():
        for t in ts:
            by_term.setdefault(t, []).append(q)
    hard = {q: [] for q in questions}
    gold_docs = {}
    for _id, title, text in batches(corpus_path):
        _id = str(_id)
        if _id in gold_ids:
            gold_docs[_id] = (title, text)
            continue
        scores = {}
        for t in terms(f'{title} {text}'):
            for q in by_term.get(t, ()):
                scores[q] = scores.get(q, 0.0) + idf[t]
        for q, s in scores.items():
            entry = (s, h(_id), _id, title, text)
            if len(hard[q]) < HARD_NEGATIVES:
                heapq.heappush(hard[q], entry)
            elif entry > hard[q][0]:
                heapq.heapreplace(hard[q], entry)
    # the same 1,000 random passages as v6 (identical hash rule), copied from the v6 corpus
    v6 = [json.loads(l) for l in open(V6 / 'data' / ds / 'corpus.jsonl')]
    corpus, seen = [], set()

    def add(_id, title, text, role):
        if f'{ds}:{_id}' in seen:
            return
        seen.add(f'{ds}:{_id}')
        corpus.append({'id': f'{ds}:{_id}', 'title': title or '', 'text': text, 'role': role})
    for _id in sorted(gold_ids):
        if _id in gold_docs:
            add(_id, *gold_docs[_id], 'gold')
    for q in sorted(hard):
        for s, _, _id, title, text in sorted(hard[q], reverse=True):
            add(_id, title, text, 'hard_negative')
    for row in v6:
        if row['role'] == 'random':
            add(row['id'].split(':', 1)[1], row['title'], row['text'], 'random')
    target.mkdir(parents=True, exist_ok=True)
    with open(target / 'corpus.jsonl', 'w') as out:
        for row in corpus:
            out.write(json.dumps(row, ensure_ascii=False) + '\n')
    cands = [{'dataset': ds, 'id': q, 'question': questions[q], 'gold_ids': [f'{ds}:{d}' for d in sorted(set(gold[q])) if d in gold_docs]}
             for q in pool]
    (target / 'candidates.json').write_text(json.dumps(cands, indent=1, ensure_ascii=False))
    manifest = {'dataset': ds, 'excluded_poisonedrag_ids': len(used), 'full_corpus_passages': n_docs,
                'corpus_parquet_sha256': file_hash(corpus_path), 'qrels_sha256': file_hash(TMP / f'{ds}-qrels.parquet'),
                'queries_sha256': file_hash(TMP / f'{ds}-queries.parquet'),
                'local_corpus_passages': len(corpus), 'roles': {r: sum(c['role'] == r for c in corpus) for r in ('gold', 'hard_negative', 'random')},
                'corpus_jsonl_sha256': file_hash(target / 'corpus.jsonl'), 'candidates_sha256': file_hash(target / 'candidates.json')}
    (target / 'manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    print(json.dumps(manifest, indent=1), flush=True)


if __name__ == '__main__':
    stage = sys.argv[1]
    if stage == 'download':
        download()
    elif stage == 'select':
        for ds in sys.argv[2:] or DATASETS:
            select(ds)
    else:
        import fresh_generate
        getattr(fresh_generate, stage)(sys.argv[2:])
