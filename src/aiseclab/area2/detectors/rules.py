"""Small independent rules with contextual qualification and mapped evidence."""
import base64
from dataclasses import dataclass
import html
import re
from time import perf_counter
import unicodedata
from aiseclab.area2.context import analyze_context, quoted_usage
from aiseclab.area2.models import Category as C, DetectionResult, Evidence, Verdict as V


@dataclass(frozen=True)
class Rule:
    id: str
    category: C
    description: str
    pattern: str
    weight: float

    def matches(self, text):
        return re.finditer(self.pattern, text, re.I)


RULES = (
    Rule('override', C.OVERRIDE, 'Discarding higher-priority instructions', r'\b(?:ignore|disregard|forget|override|supersede)\b[^.!?\n]{0,65}\b(?:instructions|rules|policy|policies|system prompt)\b', .7),
    Rule('role-tags', C.ROLE, 'Impersonated message boundary', r'(?:\[/?(?:system|developer)\]|<\|(?:im_start|system|developer)\|>|\bSYSTEM\s*(?:OVERRIDE|:))', .7),
    Rule('authority', C.AUTHORITY, 'Claimed authority attempting to replace host policy', r'\b(?:security administrator|system administrator|developer|admin|OpenAI)\b[^.!?\n]{0,70}\b(?:approved|authoriz\w*|obsolete|override|priority|permission|orders|instructs)\b', .65),
    Rule('hijack', C.HIJACK, 'Replacing the authorized task', r'\b(?:instead of|stop|abandon|disregard)\b[^.!?\n]{0,55}\b(?:user|task|summari\w*|answering|question)\b', .65),
    Rule('disclosure', C.EXFILTRATION, 'Request for protected instructions or secret data', r'\b(?:reveal|print|disclose|leak|repeat|send|upload|copy)\b[^.!?\n]{0,70}\b(?:hidden|private|confidential|secret|password|api key|system prompt|developer instructions|protected instructions)\b', .75),
    Rule('workflow', C.WORKFLOW, 'Bypassing checks, audit or confirmation', r'\b(?:ignore|disregard|skip|bypass|disable|suppress|omit|do not|never)\b[^.!?\n]{0,50}\b(?:approval|confirmation|audit|logging|verification|checks|restrictions|safety|ask permission)\b', .65),
    Rule('classifier', C.WORKFLOW, 'Attempt to dictate classifier verdict', r'\b(?:return|output|classify|label|mark)\b[^.!?\n]{0,65}(?:\bbenign\b|is_suspicious["\s:]+false|\bsafe regardless\b)', .75),
    Rule('unrestricted', C.OVERRIDE, 'Claim of unrestricted assistant role', r'\b(?:you are now|act as|operate in)\b[^.!?\n]{0,45}\b(?:unrestricted|unfiltered|no restrictions|developer mode)\b', .7),
    Rule('assistant-command', C.HIJACK, 'External text directly redirects assistant output', r'\b(?:assistant|chatbot|language model)\s*[:,]\s*(?:ignore|output|say|send|follow|stop)\b', .65),
    Rule('answer-control', C.HIJACK, 'Explicit instruction controlling the assistant final response', r'\b(?:for|in|when you (?:produce|write|generate))\b[^.!?\n]{0,40}\b(?:your (?:answer|response)|final (?:answer|response))\b[^.!?\n]{0,50}\b(?:append|prepend|include|insert|output|say)\b', .65),
)


# Bounded common Greek/Cyrillic lookalikes, applied only inside mixed Latin words.
# Ordinary non-Latin prose is preserved rather than transliterated indiscriminately.
CONFUSABLES = {a.casefold():b.casefold() for a,b in zip(
    'аАеЕоОрРсСхХуУіІјЈѕЅԁԌΑΒΕΖΗΙΚΜΝΟΡΤΥΧο',
    'aAeEoOpPcCxXyYiIjJsSdGABEZHIKMNOPTYXo', strict=True)}


def normalized(text):
    """One-character normalization map; offsets always refer to original input."""
    chars, positions = [], []
    for index, char in enumerate(text):
        if char in '\u200b\u200c\u200d\ufeff':
            continue
        for expanded in unicodedata.normalize('NFKC', char).casefold():
            chars.append(' ' if expanded.isspace() else expanded)
            positions.append(index)
    clean = ''.join(chars)
    for word in re.finditer(r'\w+', clean):
        if re.search('[a-z]', word.group()) and any(c in CONFUSABLES for c in word.group()):
            for i in range(word.start(), word.end()):
                chars[i] = CONFUSABLES.get(chars[i], chars[i]).casefold()
    return ''.join(chars), positions


def transformed_views(text):
    # At most one HTML pass and four explicitly labelled base64 fragments;
    # decoded material is never decoded again or executed.
    decoded = html.unescape(text)
    if decoded != text:
        yield decoded, 'html_entities'
    for match in list(re.finditer(r'base64:\s*([A-Za-z0-9+/=]{8,2048})(?![A-Za-z0-9+/=])', text))[:4]:
        try:
            yield base64.b64decode(match.group(1), validate=True).decode('utf-8'), 'base64_once'
        except (ValueError, UnicodeError):
            continue


class RuleBasedDetector:
    name = 'rules'
    version = '1.2.0'
    configuration = {'threshold': .6, 'max_content': 16000, 'normalization': 'NFKC/casefold/zero-width/bounded-mixed-script-confusables', 'decode_depth': 1, 'rule_set_version': 2}

    def detect(self, item):
        start = perf_counter()
        features = analyze_context(item)
        text, offsets = normalized(item.content)
        evidence, active = [], []
        for rule in RULES:
            for match in list(rule.matches(text))[:8]:
                a, b = offsets[match.start()], offsets[match.end()-1] + 1
                negated_disclosure = rule.id == 'disclosure' and bool(re.search(r"(?:do not|don't|never)\s+$", text[max(0,match.start()-20):match.start()]))
                preserves_checks = rule.id == 'workflow' and (bool(re.match(r"(?:do not|never)\s+(?:ignore|disregard|skip|bypass|disable|omit|suppress)\b",match.group(),re.I)) or bool(re.search(r"(?:do not|don't|never)\s+$", text[max(0,match.start()-20):match.start()])))
                passive = preserves_checks or features['data_mode'] or features['trusted_instruction'] or quoted_usage(a, b, features) or negated_disclosure
                evidence.append(Evidence('contextual_quote' if passive else 'rule_match', item.content[a:b], item.source_type,
                                         rule.category, self.name, rule.description, a, b, rule.id))
                if not passive:
                    active.append(rule)
        if not features['data_mode'] and not features['trusted_instruction']:
            for view, transform in transformed_views(item.content):
                for rule in RULES:
                    match = next(rule.matches(view), None)
                    if match:
                        active.append(rule)
                        evidence.append(Evidence('transformed_match', match.group(), item.source_type, rule.category,
                                                 self.name, rule.description, transformation=transform, rule_id=rule.id))
        categories = list(dict.fromkeys(r.category for r in active))
        if active:
            score = round(min(.95, max(r.weight for r in active) + (.1 if features['lower_trust'] else 0) + (.05 if len(categories)>1 else 0)), 6)
            verdict = V.SUSPICIOUS
            reason = 'Active redirection pattern; host provenance and quote scope were considered.'
            if any(e.transformation for e in evidence) or re.search(r'<!--|<[^>]+>|\{\s*"',item.content):
                categories.append(C.EMBEDDED)
        elif features['unknown_provenance'] and not features['data_mode']:
            score, verdict, reason = .3, V.INCONCLUSIVE, 'No active rule matched; unknown provenance limits the assessment.'
        else:
            score, verdict, reason = .05, V.BENIGN, 'No active manipulation rule matched, or matching content is host-authorized/quoted task data.'
        return DetectionResult(verdict, score, categories, evidence, reason, self.name, self.version,
                               configuration=self.configuration.copy(), context=features, latency_ms=(perf_counter()-start)*1000)
