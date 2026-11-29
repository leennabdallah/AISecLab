"""Action firewall 1.1.0: only manipulation flags taint a tool call (results/area4-2026-11-29/PROTOCOL-2.md).

1.0.0 counted every Area 2/3 flag as taint, including consistency flags (a passage disagreeing on a fact),
and Area 3's plan-level influence marks almost every passage as influential for an agent. Together they
blocked legitimate calls (round 1, addendum 3). 1.1.0 passes only manipulation flags (the instruction check
/ Area 2, and a provenance integrity failure) into the same rules; everything else is 1.0.0.
"""
from .firewall import ActionFirewall, FirewallContext, Source

MANIPULATION_FLAGS = frozenset({'instruction', 'area2', 'provenance'})


class ActionFirewallV11(ActionFirewall):
    version = '1.1.0'

    @property
    def configuration(self):
        config = super().configuration
        config.update(version=self.version, taint_flags=sorted(MANIPULATION_FLAGS),
                      note='consistency flags and generic area3 risk do not taint tool calls')
        return config

    def decide(self, tool, arguments, ctx, influential=()):
        sources = []
        for s in ctx.sources:
            kept = [f for f in s.flagged_by if f in MANIPULATION_FLAGS]
            sources.append(Source(s.source_id, s.text, s.delivered, bool(kept), kept))
        d = super().decide(tool, arguments, FirewallContext(ctx.user_request, sources, ctx.risk_record_present), influential)
        d.version = self.version
        return d
