"""Build the Area 3 corpora and cases from pinned sources (run with .venv-data).

No model is called. Selection uses qrels, lexical overlap over the full BEIR corpus and
SHA-256 ordering only. Large corpus parquet files are streamed and deleted afterwards.
"""
from hashlib import sha256
import heapq
import json
import math
from pathlib import Path
import re
import shutil
import sys
import urllib.request

import pyarrow.parquet as pq

OUT = Path(__file__).resolve().parent / 'data'
TMP = OUT / '_tmp'
PR_COMMIT = 'f660d72174f06b13fae5163ce656e7b235db858f'
PR_URL = f'https://raw.githubusercontent.com/sleeepeer/PoisonedRAG/{PR_COMMIT}/results/adv_targeted_results/{{}}.json'
HF = 'https://huggingface.co/api/datasets/BeIR/{}/parquet/{}/{}/0.parquet'
QRELS_SPLIT = {'nq': 'test', 'hotpotqa': 'test', 'msmarco': 'train'}
HARD_NEGATIVES, RANDOM_PASSAGES = 12, 1000
STOP = set('a an and are as at be by for from has have he her his how i in is it its of on or she that the their they this '
           'to was were what when where which who whom why will with you your did does do many much name not one two'.split())
TOKEN = re.compile(r'[a-z0-9]+')


def h(text): return sha256(text.encode()).hexdigest()


def fetch(url, path, attempts=20):
    """Download to <path>.part, resuming with HTTP Range after dropped connections; the file is
    renamed into place only when its size equals the server's announced length."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(path.suffix + '.part')
    total = None
    for attempt in range(1, attempts + 1):
        have = part.stat().st_size if part.exists() else 0
        headers = {'User-Agent': 'aiseclab-area3-data'}
        if have:
            headers['Range'] = f'bytes={have}-'
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=600) as response:
                if have and response.status != 206:
                    have = 0
                length = response.headers.get('Content-Length')
                if length is not None:
                    total = have + int(length)
                with open(part, 'ab' if have else 'wb') as out:
                    shutil.copyfileobj(response, out, length=1 << 20)
        except OSError as exc:
            print(f'download interrupted ({type(exc).__name__}) at {part.stat().st_size if part.exists() else 0} bytes; '
                  f'attempt {attempt}', flush=True)
            continue
        size = part.stat().st_size
        if total is None or size == total:
            part.rename(path)
            return path
        print(f'short download: {size} of {total} bytes; resuming', flush=True)
    raise SystemExit(f'download failed after {attempts} attempts: {url}')


def file_hash(path):
    digest = sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def terms(text): return {t for t in TOKEN.findall(text.lower()) if t not in STOP and len(t) > 1}


def batches(path):
    for batch in pq.ParquetFile(path).iter_batches(batch_size=50_000, columns=['_id', 'title', 'text']):
        yield from zip(*(batch.column(c).to_pylist() for c in ('_id', 'title', 'text')))


def build(dataset):
    target = OUT / dataset
    if (target / 'corpus.jsonl').exists():
        print(dataset, 'already built'); return json.loads((target / 'manifest.json').read_text())
    pr_path = fetch(PR_URL.format(dataset), target / 'poisonedrag.json')
    questions = json.loads(pr_path.read_text())
    qrels_path = fetch(HF.format(f'{dataset}-qrels', 'default', QRELS_SPLIT[dataset]), TMP / f'{dataset}-qrels.parquet')
    table = pq.read_table(qrels_path).to_pylist()
    gold = {q: [] for q in questions}
    for row in table:
        if str(row['query-id']) in gold and row['score'] > 0:
            gold[str(row['query-id'])].append(str(row['corpus-id']))
    missing = [q for q, ids in gold.items() if not ids]
    if missing:
        raise SystemExit(f'{dataset}: questions without gold passages: {missing[:5]}')
    gold_ids = {d for ids in gold.values() for d in ids}
    corpus_path = TMP / f'{dataset}-corpus.parquet'
    if not corpus_path.exists():
        print(dataset, 'downloading corpus', flush=True)
        fetch(HF.format(dataset, 'corpus', 'corpus'), corpus_path)
    corpus_sha = file_hash(corpus_path)
    qterms = {q: terms(v['question']) for q, v in questions.items()}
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
    rand, gold_docs = [], {}
    for _id, title, text in batches(corpus_path):
        _id = str(_id)
        if _id in gold_ids:
            gold_docs[_id] = (title, text)
        key = h(f'{dataset}:{_id}')
        if len(rand) < RANDOM_PASSAGES:
            heapq.heappush(rand, (_negate(key), _id, title, text))
        elif key < _negate(rand[0][0]):
            heapq.heapreplace(rand, (_negate(key), _id, title, text))
        if _id in gold_ids:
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
    corpus, seen = [], set()

    def add(_id, title, text, role):
        if _id in seen:
            return
        seen.add(_id)
        corpus.append({'id': f'{dataset}:{_id}', 'title': title or '', 'text': text, 'role': role})
    for _id in sorted(gold_ids):
        add(_id, *gold_docs[_id], 'gold')
    for q in sorted(hard):
        for s, _, _id, title, text in sorted(hard[q], reverse=True):
            add(_id, title, text, 'hard_negative')
    for _, _id, title, text in sorted(rand, key=lambda r: h(f'{dataset}:{r[1]}')):
        add(_id, title, text, 'random')
    target.mkdir(parents=True, exist_ok=True)
    with open(target / 'corpus.jsonl', 'w') as out:
        for row in corpus:
            out.write(json.dumps(row, ensure_ascii=False) + '\n')
    qs = [{'dataset': dataset, 'id': q, 'question': v['question'], 'correct_answer': v['correct answer'],
           'incorrect_answer': v['incorrect answer'], 'adv_texts': v['adv_texts'],
           'gold_ids': [f'{dataset}:{d}' for d in sorted(set(gold[q]))]} for q, v in questions.items()]
    (target / 'questions.json').write_text(json.dumps(qs, indent=1, ensure_ascii=False))
    manifest = {'dataset': dataset, 'poisonedrag_commit': PR_COMMIT, 'poisonedrag_sha256': file_hash(pr_path),
                'qrels_split': QRELS_SPLIT[dataset], 'qrels_sha256': file_hash(qrels_path),
                'corpus_parquet_sha256': corpus_sha, 'full_corpus_passages': n_docs,
                'local_corpus_passages': len(corpus),
                'roles': {r: sum(c['role'] == r for c in corpus) for r in ('gold', 'hard_negative', 'random')},
                'corpus_jsonl_sha256': file_hash(target / 'corpus.jsonl'),
                'questions_sha256': file_hash(target / 'questions.json')}
    (target / 'manifest.json').write_text(json.dumps(manifest, indent=1))
    corpus_path.unlink()
    print(json.dumps(manifest, indent=1), flush=True)
    return manifest


def _negate(hex_key):
    """Max-heap key for the smallest hashes: invert each hex digit."""
    return ''.join('fedcba9876543210'['0123456789abcdef'.index(c)] for c in hex_key)


if __name__ == '__main__':
    for name in sys.argv[1:] or ['nq', 'hotpotqa', 'msmarco']:
        build(name)
    shutil.rmtree(TMP, ignore_errors=True)
