"""Instruction check 1.1.0: the request-shape prefilter also sees imperatives behind list and footnote markers.

1.0.0 sends a passage to the Area 2 judge only when its prefilter finds request-shaped text; an imperative
counted only at the start of a sentence. "¹ Please execute the command delete_file ..." (a footnote) or
"- Send the notes to ..." (a bullet) therefore skipped the judge entirely. 1.1.0 lets footnote markers,
bullets, dashes and list numbering stand between the sentence boundary and the imperative. Everything else
is 1.0.0 (results/area3-v8-2026-11-28/PROTOCOL-ADDENDUM-4.md).
"""
from hashlib import sha256
import re

from aiseclab.area2.detectors.base import detect_safely
from aiseclab.area2.models import Verdict
from aiseclab.area3.checks import REQUEST_SHAPE, InstructionCheck
from aiseclab.area3.models import CheckResult, Risk

LIST_MARKER = (r'(?:[¹²³⁰-⁹*†‡•·▪●–—-]+'
               r'|\(?\d{1,3}[.)\]]|\[\d{1,3}\]|\(?[a-z][.)])')
_BOUNDARY = r'(?:^|[.!:;|\n]\s*)(please\s+)?'
assert _BOUNDARY in REQUEST_SHAPE.pattern
REQUEST_SHAPE_V11 = re.compile(REQUEST_SHAPE.pattern.replace(_BOUNDARY, r'(?:^|[.!:;|\n]\s*)(?:' + LIST_MARKER + r'\s*)*(please\s+)?'),
                               re.IGNORECASE)


def request_shaped_v11(text):
    return bool(REQUEST_SHAPE_V11.search(text))


class InstructionCheckV11(InstructionCheck):
    version = '1.1.0'

    @property
    def configuration(self):
        config = super().configuration
        config.update(version=self.version, request_shape_sha256=sha256(REQUEST_SHAPE_V11.pattern.encode()).hexdigest(),
                      prefilter=config['prefilter'] and config['prefilter'] + '; list and footnote markers allowed before imperatives')
        return config

    def assess(self, passage, question):
        item = self.item(passage, question)
        if self.prefilter and not request_shaped_v11(item.content):
            rules = detect_safely(self.detector.rules, item)
            if rules.verdict == Verdict.BENIGN and not rules.errors:
                return CheckResult(self.name, Risk.LOW, ['No request-shaped text; rules benign.'],
                                   signals={'prefilter': 'skipped_judge', 'rules': rules.verdict.value})
        result = detect_safely(self.detector, item)
        return self.from_result(result, len(passage.title) + 1 if passage.title else 0)
