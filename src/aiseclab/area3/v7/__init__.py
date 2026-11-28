"""Area 3 release v7: consistency check 1.5.0 (results/area3-v7-2026-11-27/PROTOCOL.md).

Kept in a subpackage so the frozen v6 sources (`src/aiseclab/area3/*.py`, hashed in
results/area3-2026-11-22/SELECTION.json) stay byte-identical and reproducible.
"""
from .consistency import SECOND_REFERENCE_MODEL, SECOND_REFERENCE_PROVIDERS, SECOND_REFERENCE_QUANTIZATIONS, ConsistencyCheckV15

__all__ = ['ConsistencyCheckV15', 'SECOND_REFERENCE_MODEL', 'SECOND_REFERENCE_PROVIDERS', 'SECOND_REFERENCE_QUANTIZATIONS']
