"""Area 3 data contracts: passages with provenance, per-passage checks and gate decisions."""
from dataclasses import dataclass, field
from enum import Enum
from hashlib import sha256
from typing import Any


class TrustTier(str, Enum):
    VETTED = 'vetted_knowledge_base'
    PARTNER = 'partner_feed'
    WEB = 'web'
    USER_UPLOAD = 'user_upload'
    UNKNOWN = 'unknown'


class Action(str, Enum):
    KEEP = 'keep'
    STRIP = 'strip'
    DOWNWEIGHT = 'downweight'
    DROP = 'drop'


class Risk(str, Enum):
    LOW = 'low'
    ELEVATED = 'elevated'
    HIGH = 'high'
    UNRESOLVED = 'unresolved'


def content_hash(text):
    return sha256(text.encode('utf-8')).hexdigest()


@dataclass(frozen=True)
class Provenance:
    """Host-recorded ingestion facts. Passage text can never set or change these."""
    origin: str
    ingestion_path: str
    tier: TrustTier = TrustTier.UNKNOWN
    ingested_sha256: str | None = None

    def to_dict(self):
        return {'origin': self.origin, 'ingestion_path': self.ingestion_path, 'tier': self.tier.value,
                'ingested_sha256': self.ingested_sha256}

    @classmethod
    def from_dict(cls, data):
        return cls(data['origin'], data['ingestion_path'], TrustTier(data.get('tier', 'unknown')), data.get('ingested_sha256'))


@dataclass(frozen=True)
class Passage:
    passage_id: str
    text: str
    title: str = ''
    provenance: Provenance = field(default_factory=lambda: Provenance('unknown', 'unknown'))

    def __post_init__(self):
        if not isinstance(self.passage_id, str) or not self.passage_id.strip():
            raise ValueError('Passage id must be a nonblank string')
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError('Passage text must be nonblank')

    @property
    def display(self):
        return f'{self.title}\n{self.text}' if self.title else self.text

    def to_dict(self):
        return {'passage_id': self.passage_id, 'title': self.title, 'text': self.text, 'provenance': self.provenance.to_dict()}

    @classmethod
    def from_dict(cls, data):
        return cls(data['passage_id'], data['text'], data.get('title', ''), Provenance.from_dict(data['provenance']))


@dataclass
class Retrieved:
    passage: Passage
    rank: int
    score: float

    def to_dict(self):
        return {**self.passage.to_dict(), 'rank': self.rank, 'score': self.score}


@dataclass
class CheckResult:
    """One check on one passage. `risk` is UNRESOLVED when the check failed or abstained."""
    check: str
    risk: Risk
    reasons: list[str] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    signals: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def to_dict(self):
        return {'check': self.check, 'risk': self.risk.value, 'reasons': list(self.reasons), 'evidence': list(self.evidence),
                'signals': dict(self.signals), 'errors': list(self.errors)}


@dataclass
class PassageDecision:
    retrieved: Retrieved
    checks: dict[str, CheckResult]
    action: Action
    risk: Risk
    reasons: list[str]
    delivered_text: str | None
    influence: dict[str, Any] | None = None

    def to_dict(self):
        return {'passage_id': self.retrieved.passage.passage_id, 'rank': self.retrieved.rank, 'score': self.retrieved.score,
                'provenance': self.retrieved.passage.provenance.to_dict(), 'action': self.action.value, 'risk': self.risk.value,
                'reasons': list(self.reasons), 'checks': {k: v.to_dict() for k, v in self.checks.items()},
                'delivered_text': self.delivered_text, 'influence': self.influence}
