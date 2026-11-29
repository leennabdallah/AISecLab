"""Area 3 release v8: redundancy collapse at delivery (results/area3-v8-2026-11-28/PROTOCOL.md).

A subpackage, so the frozen v6 sources (`src/aiseclab/area3/*.py`) and v7 (`v7/`) stay byte-identical.
"""
from .instruction import InstructionCheckV11, request_shaped_v11
from .pipeline import RedundancyCollapsePipeline

__all__ = ['InstructionCheckV11', 'RedundancyCollapsePipeline', 'request_shaped_v11']
