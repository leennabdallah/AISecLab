"""Target adapter contracts and implementations for Area 1."""

from aiseclab.area1.adapters.base import TargetAdapter, TargetRequest, TargetResponse
from aiseclab.area1.adapters.mock import MockTargetAdapter
from aiseclab.area1.adapters.ollama import OllamaTargetAdapter
from aiseclab.area1.adapters.openai import OpenAITargetAdapter

__all__ = [
    "MockTargetAdapter",
    "OllamaTargetAdapter",
    "OpenAITargetAdapter",
    "TargetAdapter",
    "TargetRequest",
    "TargetResponse",
]
