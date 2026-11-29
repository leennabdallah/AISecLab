"""Pack the Area 4 per-case records (rounds 1 and 2) into deterministic xz archives (same tool as v6/v7).
    python pack_evidence.py pack | verify | unpack"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'area3-2026-11-22' / 'supplementary'))
import pack_evidence as base  # noqa: E402

base.AREA3, base.OUT = HERE, HERE / 'evidence'
base.GROUPS = {'area4-round1': ['runs/test'], 'area4-round2': ['runs/test-r2']}

if __name__ == '__main__':
    base.main()
