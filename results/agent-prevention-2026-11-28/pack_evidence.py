"""Pack the agent-prevention per-case records into deterministic xz archives (same tool as v6/v7).
    python pack_evidence.py pack | verify | unpack"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'area3-2026-11-22' / 'supplementary'))
import pack_evidence as base  # noqa: E402

base.AREA3, base.OUT = HERE, HERE / 'evidence'
base.GROUPS = {'agent-development': ['runs/dev-r0', 'runs/dev-r1'], 'agent-test': ['runs/test']}

if __name__ == '__main__':
    base.main()
