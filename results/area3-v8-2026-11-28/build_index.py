"""Embed the fresh corpora with per-batch retries (addendum 4). The Ollama 0.12.10 nomic runner aborts
(SIGABRT) on random batches on this machine; the failing passages differ between attempts, so a failed
batch is retried after the runner recovers. Output is the same PassageIndex layout run_v7.py loads."""
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'results' / 'area3-2026-11-22'))
sys.path.insert(0, str(HERE.parents[1] / 'src'))
import numpy as np  # noqa: E402
import run_area3 as frozen  # noqa: E402
from aiseclab.area3 import Passage, PassageIndex  # noqa: E402
from aiseclab.area3.index import DOCUMENT_PREFIX  # noqa: E402

emb = frozen.embedder()
for ds in sys.argv[1:] or frozen.DATASETS:
    directory = HERE / 'index' / ds
    if (directory / 'index.json').exists():
        print(ds, 'already indexed'); continue
    passages = []
    for row in map(json.loads, open(HERE / 'data' / ds / 'corpus.jsonl')):
        title, text = row['title'] or '', row['text'] or ''
        if not text.strip():
            title, text = '', title
        passages.append(Passage(row['id'], text, title, frozen.kb_provenance(text)))
    started, vectors, retries = time.time(), [], 0
    singles, host_truncated = 0, []

    def embed(texts, tries):
        for _ in range(tries):
            try:
                return emb.embed(texts)
            except Exception:
                time.sleep(3)
        return None
    for s in range(0, len(passages), emb.batch):
        chunk = [DOCUMENT_PREFIX + p.display for p in passages[s:s + emb.batch]]
        got = embed(chunk, 2)
        if got is None:  # the runner aborts on some batch compositions; one passage per request always fits the context
            retries += 1
            parts = []
            for i, t in enumerate(chunk):
                got1 = embed([t], 3)
                for limit in (6000, 4500, 3000, 2000):  # keep the opening, as truncate=true intends
                    if got1 is not None:
                        break
                    got1 = embed([t[:limit]], 3)
                    if got1 is not None:
                        host_truncated.append({'passage_id': passages[s + i].passage_id, 'chars': len(t), 'embedded_chars': limit})
                if got1 is None:
                    raise SystemExit(f'{ds}: passage {passages[s + i].passage_id} could not be embedded')
                parts.append(got1)
            singles += len(chunk)
            got = np.concatenate(parts)
        vectors.append(got)
    index = PassageIndex(passages, np.concatenate(vectors), emb)
    index.save(directory)
    (directory / 'host-truncated.json').write_text(json.dumps(host_truncated, indent=1) + '\n')
    print(f'{ds}: indexed {len(passages)} passages in {time.time() - started:.0f}s with {retries} batches embedded one passage at a time ({singles} passages); host-truncated {len(host_truncated)}', flush=True)
