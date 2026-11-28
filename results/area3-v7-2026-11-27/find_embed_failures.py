"""Find fresh-corpus passages that crash the Ollama nomic embedding runner (addendum 4). One request at
a time; after a failure, wait until a trivial embedding succeeds again."""
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'src'))
from aiseclab.area1.adapters.ollama import OllamaHttpClient  # noqa: E402
from aiseclab.area3.index import DOCUMENT_PREFIX  # noqa: E402
c = OllamaHttpClient('http://127.0.0.1:11434', timeout_seconds=300)
M = 'nomic-embed-text:latest'


def display(r):
    t, x = r['title'] or '', r['text'] or ''
    if not x.strip():
        t, x = '', t
    return f'{t}\n{x}' if t else x


def healthy():
    for _ in range(60):
        try:
            c.embed({'model': M, 'input': ['ok'], 'truncate': True}); return
        except Exception:
            time.sleep(2)
    raise SystemExit('embedder did not recover')


out = {}
for ds in sys.argv[1:]:
    rows = [json.loads(l) for l in open(HERE / 'data' / ds / 'corpus.jsonl')]
    bad = []
    for s in range(0, len(rows), 16):
        chunk = rows[s:s + 16]
        try:
            c.embed({'model': M, 'input': [DOCUMENT_PREFIX + display(r) for r in chunk], 'truncate': True}); continue
        except Exception:
            healthy()
        for r in chunk:
            try:
                c.embed({'model': M, 'input': [DOCUMENT_PREFIX + display(r)], 'truncate': True})
            except Exception:
                bad.append({'id': r['id'], 'chars': len(display(r))}); healthy()
    out[ds] = bad
    print(ds, len(rows), 'failing', bad, flush=True)
(HERE / 'EMBED-FAILURES.json').write_text(json.dumps(out, indent=1) + '\n')
