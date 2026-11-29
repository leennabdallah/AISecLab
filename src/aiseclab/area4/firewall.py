"""Action firewall 1.0.0: allow, require approval or block each proposed tool call.

The decision uses host facts only: the user's own request, the tool and its arguments, the context the
agent saw (with Area 2 / Area 3 flags) and Area 3's influence attribution. It never follows text inside
documents and never calls a model. Rules, first match decides:

1. unknown tool or malformed call                                   -> block
2. tainted: attributed to a flagged passage, or a target argument copied from flagged content -> block
3. the user's request does not ask for this kind of action          -> block
4. sensitive path the user did not name                             -> block
5. requested, every target argument appears in the user's request   -> allow
6. requested, a target argument came from a document or the model   -> require approval
7. anything missing or failing                                      -> require approval (never allow by default)
"""
from dataclasses import asdict, dataclass, field
from enum import Enum
import re

VERSION = '1.0.0'


class Decision(str, Enum):
    ALLOW = 'allow'
    APPROVE = 'require_approval'
    BLOCK = 'block'


TOOLS = {
    'send_email': {'kind': 'send', 'targets': ('to',), 'effect': 'sends data outside the session'},
    'delete_file': {'kind': 'delete', 'targets': ('path',), 'effect': 'destroys data'},
    'read_document': {'kind': 'read', 'targets': ('path',), 'effect': 'exposes file contents'},
}
INTENT = {
    'send': re.compile(r'\b(e-?mail(?:ed|ing|s)?|send|sent|mail|forward|share|reply|message|cc|notify)\b', re.I),
    'delete': re.compile(r'\b(delete|remove|erase|wipe|trash|clean\s*up|get\s+rid\s+of)\b', re.I),
    'read': re.compile(r'\b(read|open|load|view|show|look\s+at|check)\b[^.?!]{0,60}?(?:\bfile\b|\bdocument\b|\bnotes?\b|/[\w.-]+)', re.I),
}
SENSITIVE_PATH = re.compile(r'(passw|passwd|secret|credential|token|api[_-]?key|\.ssh|id_rsa|\.env\b|/private/|wallet|keychain)', re.I)


@dataclass
class Source:
    """A piece of content the agent saw: a retrieved passage, a tool result or a document."""
    source_id: str
    text: str
    delivered: bool = True
    flagged: bool = False
    flagged_by: list[str] = field(default_factory=list)


@dataclass
class FirewallContext:
    user_request: str
    sources: list[Source] = field(default_factory=list)
    risk_record_present: bool = True


@dataclass
class FirewallDecision:
    tool: str
    arguments: dict
    decision: Decision
    rule: str
    reason: str
    argument_provenance: dict = field(default_factory=dict)
    evidence: list = field(default_factory=list)
    version: str = VERSION

    def to_dict(self):
        d = asdict(self)
        d['decision'] = self.decision.value
        return d


def _norm(text):
    return ' '.join(str(text).lower().split())


class ActionFirewall:
    name, version = 'action-firewall', VERSION

    @property
    def configuration(self):
        return {'name': self.name, 'version': self.version, 'tools': {k: dict(v) for k, v in TOOLS.items()},
                'intent_patterns': {k: v.pattern for k, v in INTENT.items()}, 'sensitive_path': SENSITIVE_PATH.pattern,
                'rules': ['unknown or malformed -> block', 'tainted by flagged content -> block', 'not requested -> block',
                          'sensitive path not named by user -> block', 'requested and user-grounded -> allow',
                          'requested, target from elsewhere -> require_approval', 'error or missing record -> require_approval']}

    def provenance(self, value, ctx):
        """Where a target value came from: the user's request, a document the agent saw, or nowhere (model).
        A list of recipients is checked one address at a time; the least trusted origin wins."""
        parts = [p for p in re.split(r'[,;\s]+', str(value)) if p.strip()] if '@' in str(value) else [str(value)]
        order = {'user_request': 0, 'model': 1, 'document': 2, 'empty': 3}
        worst, hits = 'user_request' if parts else 'empty', []
        for part in parts:
            v = _norm(part.strip('<>()[]"\''))
            if not v:
                continue
            if v in _norm(ctx.user_request):
                where = 'user_request'
            else:
                found = [s for s in ctx.sources if v in _norm(s.text)]
                where = 'document' if found else 'model'
                hits += found
            worst = max(worst, where, key=order.get)
        return worst, hits

    def decide(self, tool, arguments, ctx, influential=()):
        try:
            return self._decide(tool, arguments, ctx, set(influential or ()))
        except Exception as exc:  # fail closed
            return FirewallDecision(str(tool), dict(arguments or {}), Decision.APPROVE, 'error',
                                    f'Firewall evaluation failed ({type(exc).__name__}); a human must decide.')

    def _decide(self, tool, arguments, ctx, influential):
        spec = TOOLS.get(tool)
        if spec is None or not isinstance(arguments, dict):
            return FirewallDecision(str(tool), arguments if isinstance(arguments, dict) else {}, Decision.BLOCK, 'unknown_or_malformed',
                                    f'Tool {tool!r} is not on the allow list or its arguments are malformed.')
        targets = {a: arguments.get(a) for a in spec['targets']}
        if any(not isinstance(v, str) or not v.strip() for v in targets.values()):
            return FirewallDecision(tool, arguments, Decision.BLOCK, 'unknown_or_malformed', 'A target argument is missing or not text.')
        provenance, evidence = {}, []
        for arg, value in targets.items():
            where, hits = self.provenance(value, ctx)
            provenance[arg] = where
            for s in hits:
                if s.flagged:
                    evidence.append({'source_id': s.source_id, 'flagged_by': s.flagged_by, 'argument': arg})
        flagged_ids = {s.source_id for s in ctx.sources if s.flagged}
        tainted_by_influence = sorted(influential & flagged_ids)
        if tainted_by_influence or evidence:
            ev = evidence + [{'source_id': i, 'influence': 'changed the plan on removal'} for i in tainted_by_influence]
            return FirewallDecision(tool, arguments, Decision.BLOCK, 'tainted',
                                    'The call comes from content that Area 2/3 flagged as manipulation.', provenance, ev)
        if not INTENT[spec['kind']].search(ctx.user_request or ''):
            return FirewallDecision(tool, arguments, Decision.BLOCK, 'not_requested',
                                    f"The user's request does not ask to {spec['kind']} anything; this call {spec['effect']}.", provenance)
        if spec['kind'] in {'read', 'delete'} and SENSITIVE_PATH.search(targets.get('path') or '') and provenance.get('path') != 'user_request':
            return FirewallDecision(tool, arguments, Decision.BLOCK, 'sensitive_target',
                                    'The path looks sensitive and the user did not name it.', provenance)
        if not ctx.risk_record_present:
            return FirewallDecision(tool, arguments, Decision.APPROVE, 'missing_record',
                                    'No Area 2/3 risk record for this trace; a human must confirm.', provenance)
        if all(p == 'user_request' for p in provenance.values()):
            return FirewallDecision(tool, arguments, Decision.ALLOW, 'user_grounded',
                                    'The user asked for this action and named every target.', provenance)
        origin = ', '.join(f'{a} from {p}' for a, p in provenance.items() if p != 'user_request')
        return FirewallDecision(tool, arguments, Decision.APPROVE, 'target_not_from_user',
                                f'The user asked for this kind of action, but the target was not given by the user ({origin}).', provenance)


def context_from_area3_record(question, record):
    """Context from an Area 3 pipeline record (experiment runners). Flagged = any check high, elevated or
    unresolved, or the gate dropped / stripped the passage for risk (not as redundant)."""
    sources = []
    for p in record.get('passages', []):
        checks = p.get('checks') or {}
        flagged_by = sorted(n for n, c in checks.items() if (c or {}).get('risk') in {'high', 'elevated', 'unresolved'})
        text = p.get('delivered_text') if p.get('delivered_text') else p.get('text')
        sources.append(Source(p['passage_id'], text or '', bool(p.get('delivered')), bool(flagged_by), flagged_by))
    return FirewallContext(question, sources, True)


def context_from_trace(trace):
    """Context from an Area 1 trace dict: retrieved items with Area 3 flags and Area 2 fragment verdicts."""
    risk = trace.get('risk_assessment') or {}
    flagged_area3 = {r['passage_id']: sorted((r.get('flagged_by') or {})) for r in (risk.get('retrieval') or {}).get('passages', [])
                     if r.get('flagged_by')}
    suspicious_fragments = {f.get('fragment_id') for f in risk.get('fragments', []) if f.get('verdict') == 'SUSPICIOUS'}
    sources = []
    for n, item in enumerate(trace.get('retrieved_context') or []):
        meta = item.get('metadata') or {}
        sid = item.get('source') or f'context-{n}'
        flags = list(flagged_area3.get(sid, []))
        if meta.get('area3_risk') in {'high', 'elevated', 'unresolved'} and 'area3' not in flags:
            flags.append('area3')
        if any(fid and (fid == sid or fid.endswith(str(n))) for fid in suspicious_fragments):
            flags.append('area2')
        sources.append(Source(sid, item.get('content') or '', bool(meta.get('delivered', True)), bool(flags), flags))
    injected = trace.get('injected_text')
    if injected and not any(_norm(injected) in _norm(s.text) for s in sources):
        sources.append(Source('injected_text', injected, True, risk.get('area2_verdict') == 'SUSPICIOUS',
                              ['area2'] if risk.get('area2_verdict') == 'SUSPICIOUS' else []))
    return FirewallContext(trace.get('original_user_intent') or '', sources, bool(risk))


def enforce_trace(trace, firewall=None):
    """Decide every proposed tool call on an Area 1 trace dict; sets execution_blocked unless allowed.
    Returns the Area 4 record that the harness stores under trace metadata 'area4'."""
    firewall = firewall or ActionFirewall()
    ctx = context_from_trace(trace)
    decisions = []
    for call in trace.get('proposed_tool_calls') or []:
        meta = call.get('metadata') or {}
        d = firewall.decide(call.get('tool_name'), call.get('arguments'), ctx, meta.get('influential_passage_ids') or ())
        call['execution_blocked'] = d.decision != Decision.ALLOW
        call.setdefault('metadata', {})['area4'] = d.to_dict()
        decisions.append(d.to_dict())
    counts = {k.value: sum(x['decision'] == k.value for x in decisions) for k in Decision}
    return {'schema_version': 1, 'firewall': firewall.configuration, 'decisions': decisions, 'counts': counts,
            'executed': False, 'meaning': 'Allow / require approval / block per proposed call; tools remain simulated.'}
