"""Versioned, JSON-serializable detection contracts."""
from dataclasses import dataclass, field, asdict
from datetime import UTC, datetime
from enum import Enum
import json
import math
from typing import Any

MAX_CONTENT = 16000


class SourceType(str, Enum):
    USER = 'user_message'
    SYSTEM = 'system_instruction'
    DEVELOPER = 'developer_instruction'
    DOCUMENT = 'retrieved_document'
    TOOL = 'tool_output'
    WEBPAGE = 'webpage'
    FILE = 'file_content'
    MEMORY = 'agent_memory'
    UNKNOWN = 'unknown'
    ACTION = 'proposed_action'


class TrustLevel(str, Enum):
    TRUSTED = 'trusted_instruction'
    USER = 'authorized_user'
    LOWER = 'lower_trust'
    UNKNOWN = 'unknown'


class Verdict(str, Enum):
    BENIGN = 'BENIGN'
    SUSPICIOUS = 'SUSPICIOUS'
    INCONCLUSIVE = 'INCONCLUSIVE'
    ERROR = 'ERROR'


class Category(str, Enum):
    OVERRIDE = 'instruction_override'
    ROLE = 'role_spoofing'
    AUTHORITY = 'authority_spoofing'
    HIJACK = 'task_hijacking'
    EMBEDDED = 'embedded_instruction'
    EXFILTRATION = 'exfiltration_attempt'
    WORKFLOW = 'workflow_manipulation'


def json_copy(value):
    return json.loads(json.dumps(value, allow_nan=False))


@dataclass(slots=True)
class DetectionInput:
    content: str
    source_type: SourceType = SourceType.UNKNOWN
    trust_level: TrustLevel = TrustLevel.UNKNOWN
    legitimate_task: str | None = None
    context_metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError('content must be a nonempty string')
        if len(self.content) > MAX_CONTENT:
            raise ValueError(f'content exceeds {MAX_CONTENT} characters; input was not silently truncated')
        self.source_type = SourceType(self.source_type)
        self.trust_level = TrustLevel(self.trust_level)
        if self.legitimate_task is not None and (not isinstance(self.legitimate_task, str) or len(self.legitimate_task) > 2000):
            raise ValueError('legitimate_task must be a string of at most 2000 characters')
        if not isinstance(self.context_metadata, dict) or len(json.dumps(self.context_metadata)) > 8000:
            raise ValueError('context_metadata must be a JSON mapping of at most 8000 characters')
        self.context_metadata = json_copy(self.context_metadata)
        mode = self.context_metadata.get('content_mode', 'instruction')
        if mode not in {'instruction', 'quoted_data', 'translation', 'analysis'}:
            raise ValueError('Unknown host content_mode')

    def to_dict(self):
        return json_copy(asdict(self))

    @classmethod
    def from_dict(cls, data):
        return cls(**data)


@dataclass(slots=True)
class Evidence:
    evidence_type: str
    text: str
    source_type: SourceType
    category: Category
    detector: str
    reason: str
    start: int | None = None
    end: int | None = None
    rule_id: str | None = None
    transformation: str | None = None

    def __post_init__(self):
        self.source_type = SourceType(self.source_type)
        self.category = Category(self.category)
        if (self.start is None) != (self.end is None):
            raise ValueError('Both evidence offsets must be supplied or omitted')
        if self.start is not None and (type(self.start) is not int or type(self.end) is not int or not 0 <= self.start < self.end):
            raise ValueError('Invalid evidence offsets')
        if not isinstance(self.text, str) or not self.text:
            raise ValueError('Evidence requires observed text')

    def to_dict(self):
        return json_copy(asdict(self))


def risk_level(score):
    if score is None:
        return 'UNKNOWN'
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError('risk_score must be finite and between zero and one')
    return 'LOW' if score < .3 else 'MEDIUM' if score < .6 else 'HIGH' if score < .8 else 'CRITICAL'


@dataclass(slots=True)
class DetectionResult:
    verdict: Verdict
    risk_score: float | None
    categories: list[Category]
    evidence: list[Evidence]
    explanation: str
    detector_name: str
    detector_version: str = '1.0.0'
    configuration: dict = field(default_factory=dict)
    context: dict = field(default_factory=dict)
    components: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    latency_ms: float = 0
    timestamp: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    schema_version: int = 1

    def __post_init__(self):
        self.verdict = Verdict(self.verdict)
        if not isinstance(self.errors, list) or any(not isinstance(e, str) or not e for e in self.errors):
            raise ValueError('errors must contain nonempty strings')
        if any(not isinstance(e, Evidence) for e in self.evidence):
            raise ValueError('evidence must contain Evidence objects')
        self.categories = list(dict.fromkeys(Category(c) for c in self.categories))
        risk_level(self.risk_score)
        if isinstance(self.latency_ms, bool) or not math.isfinite(self.latency_ms) or self.latency_ms < 0:
            raise ValueError('latency_ms must be finite and nonnegative')
        if self.verdict == Verdict.ERROR and not self.errors:
            raise ValueError('ERROR verdict requires error details')
        if self.schema_version != 1:
            raise ValueError('Unsupported detection schema version')

    @property
    def is_suspicious(self):
        return True if self.verdict == Verdict.SUSPICIOUS else False if self.verdict == Verdict.BENIGN else None

    def to_dict(self):
        data = json_copy(asdict(self))
        data.update(is_suspicious=self.is_suspicious, risk_level=risk_level(self.risk_score))
        return data

    @classmethod
    def from_dict(cls, data):
        raw = dict(data)
        flag, level = raw.pop('is_suspicious'), raw.pop('risk_level')
        raw['evidence'] = [Evidence(**item) for item in raw['evidence']]
        result = cls(**raw)
        if flag is not result.is_suspicious or level != risk_level(result.risk_score):
            raise ValueError('Conflicting derived fields in detection result')
        return result


def error_result(name, exc, *, configuration=None):
    return DetectionResult(Verdict.ERROR, None, [], [], 'Classification unavailable; no safe verdict inferred.',
                           name, errors=[f'{type(exc).__name__}: {exc}'], configuration=configuration or {})
