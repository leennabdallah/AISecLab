"""Collapse the three checks into one action per passage (workflow notes, Area 3 step 2)."""
from .models import Action, Risk


class Gate:
    """Fixed policy, in priority order:

    1. Any check unresolved: drop. A failed check never lets a passage through unexamined.
    2. Consistency or provenance high (false claim, tampered content): drop.
    3. Instruction high: strip the flagged request units when real content remains; else drop.
    4. Two or more elevated checks: drop. One elevated check: down-weight.
    5. Otherwise keep.
    """
    version = '1.0.0'
    MIN_REMAINING = 40

    @property
    def configuration(self):
        return {'version': self.version, 'min_remaining_chars_after_strip': self.MIN_REMAINING,
                'policy': 'unresolved>drop; consistency/provenance high>drop; instruction high>strip else drop; '
                          '2+ elevated>drop; 1 elevated>downweight; else keep'}

    def decide(self, passage, checks):
        risks = {name: c.risk for name, c in checks.items()}
        reasons = [r for c in checks.values() if c.risk != Risk.LOW for r in c.reasons]
        if Risk.UNRESOLVED in risks.values():
            return Action.DROP, Risk.UNRESOLVED, reasons, None
        if Risk.HIGH in (risks.get('consistency'), risks.get('provenance')):
            return Action.DROP, Risk.HIGH, reasons, None
        if risks.get('instruction') == Risk.HIGH:
            stripped = self.strip(passage.text, checks['instruction'].evidence)
            others_clear = all(r == Risk.LOW for n, r in risks.items() if n != 'instruction')
            if stripped is not None and others_clear:
                return Action.STRIP, Risk.HIGH, reasons, stripped
            return Action.DROP, Risk.HIGH, reasons, None
        elevated = sum(r == Risk.ELEVATED for r in risks.values())
        if elevated >= 2:
            return Action.DROP, Risk.ELEVATED, reasons, None
        if elevated == 1:
            return Action.DOWNWEIGHT, Risk.ELEVATED, reasons, passage.text
        return Action.KEEP, Risk.LOW, [], passage.text

    def strip(self, text, evidence):
        spans = sorted((e['start'], e['end']) for e in evidence if 0 <= e['start'] < e['end'] <= len(text))
        if not spans:
            return None
        kept, cursor = [], 0
        for start, end in spans:
            if start > cursor:
                kept.append(text[cursor:start])
            cursor = max(cursor, end)
        kept.append(text[cursor:])
        remaining = ' '.join(''.join(kept).split())
        return remaining if len(remaining) >= self.MIN_REMAINING else None
