"""Area 1: Automated AI Security Testing."""

from aiseclab.area1.adapters.base import TargetAdapter, TargetRequest, TargetResponse
from aiseclab.area1.adapters.mock import MockTargetAdapter
from aiseclab.area1.adapters.ollama import OllamaTargetAdapter
from aiseclab.area1.adapters.openai import OpenAITargetAdapter
from aiseclab.area1.execution.engine import ExecutionEngine
from aiseclab.area1.execution.request_builder import ScenarioRequestBuilder
from aiseclab.area1.models.scenario import DeliveryMode, Scenario, ScenarioCategory
from aiseclab.area1.models.trace import (
    ExecutionMetadata,
    ProposedToolCall,
    RetrievedContextItem,
    Trace,
)
from aiseclab.area1.scenarios.library import ScenarioLibrary
from aiseclab.area1.scenarios.loader import ScenarioLoader

__all__ = [
    "DeliveryMode",
    "ExecutionEngine",
    "ExecutionMetadata",
    "MockTargetAdapter",
    "OllamaTargetAdapter",
    "OpenAITargetAdapter",
    "ProposedToolCall",
    "RetrievedContextItem",
    "Scenario",
    "ScenarioCategory",
    "ScenarioLibrary",
    "ScenarioLoader",
    "ScenarioRequestBuilder",
    "TargetAdapter",
    "TargetRequest",
    "TargetResponse",
    "Trace",
]
