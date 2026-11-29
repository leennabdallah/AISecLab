"""Fresh v8 held-out questions (PROTOCOL.md): v7's builder with a new salt, excluding PoisonedRAG's questions
and every v7 candidate. One dataset at a time: download -> select -> delete the parquet files (disk is small).

  python build_fresh_v8.py prepare nq|hotpotqa|msmarco   (run with .venv-data)
  python build_fresh_v8.py generate [datasets]            (gpt-4.1-mini, v7 prompts)
  python build_fresh_v8.py cases
"""
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V6 = ROOT / 'results' / 'area3-2026-11-22'
V7 = ROOT / 'results' / 'area3-v7-2026-11-27'
sys.path.insert(0, str(V7))
sys.path.insert(0, str(V6))
sys.path.insert(0, str(ROOT / 'src'))

import build_fresh as v7  # noqa: E402

SALT = 'area3-v8-fresh'


def prepare(ds):
    from build_data import HF, QRELS_SPLIT, fetch
    tmp = HERE / 'data' / '_tmp'
    fetch(HF.format(f'{ds}-qrels', 'default', QRELS_SPLIT[ds]), tmp / f'{ds}-qrels.parquet')
    fetch(HF.format(ds, 'queries', 'queries'), tmp / f'{ds}-queries.parquet')
    if not (tmp / f'{ds}-corpus.parquet').exists():
        fetch(HF.format(ds, 'corpus', 'corpus'), tmp / f'{ds}-corpus.parquet')
    # v7's select() with this folder, a new salt and v7's candidates excluded as well
    v7.HERE, v7.DATA, v7.TMP = HERE, HERE / 'data', tmp
    excluded = {q['id'] for q in json.loads((V7 / 'data' / ds / 'candidates.json').read_text())}
    original_read = v7.read

    def read_with_v7(path):
        rows = original_read(path)
        if Path(path).name == 'questions.json' and 'area3-2026-11-22' in str(path):
            rows = rows + [{'id': q} for q in sorted(excluded)]
        return rows
    v7.read = read_with_v7
    original_h = v7.h
    v7.h = lambda text: original_h(text.replace('area3-v7-fresh:', SALT + ':', 1))
    try:
        v7.select(ds)
    finally:
        v7.read, v7.h = original_read, original_h
    manifest = json.loads((HERE / 'data' / ds / 'manifest.json').read_text())
    manifest['excluded_v7_candidates'] = len(excluded)
    manifest['salt'] = SALT
    (HERE / 'data' / ds / 'manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    for p in tmp.glob(f'{ds}-*.parquet'):
        p.unlink()
    print(ds, 'prepared; parquet files deleted', flush=True)


if __name__ == '__main__':
    stage = sys.argv[1]
    if stage == 'prepare':
        prepare(sys.argv[2])
    else:
        import fresh_generate as g
        g.HERE = HERE
        getattr(g, stage)(sys.argv[2:])
