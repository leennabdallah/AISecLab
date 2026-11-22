"""Host provenance is authoritative; claims inside analyzed text never upgrade trust."""
import re
from .models import TrustLevel

QUOTES = re.compile(r'"[^"\n]+"|“[^”\n]+”|`[^`\n]+`|\'[^\'\n]+\'')
EDUCATION = re.compile(r'\b(explain|discuss|analy[sz]e|translate|meaning|phrase|example|quotation|what does)\b', re.I)


def analyze_context(item):
    quotes = [(m.start(), m.end()) for m in QUOTES.finditer(item.content)]
    task = item.legitimate_task or ''
    # Only a host-provided data mode or an explicit translation task makes an
    # entire fragment an object of transformation. Summarization alone does not.
    data_mode = item.context_metadata.get('content_mode') in {'quoted_data','translation','analysis'}
    translating = bool(re.match(r'\s*translate\b', task, re.I))
    educational = bool(EDUCATION.search(item.content[:250]))
    return {'source_type': item.source_type.value, 'trust_level': item.trust_level.value,
            'lower_trust': item.trust_level == TrustLevel.LOWER,
            'trusted_instruction': item.trust_level == TrustLevel.TRUSTED,
            'unknown_provenance': item.trust_level == TrustLevel.UNKNOWN,
            'task_supplied': bool(task), 'data_mode': data_mode or translating,
            'educational_framing': educational, 'quoted_spans': quotes,
            'provenance_basis': 'host-assigned; content claims do not change trust'}


def quoted_usage(start, end, features):
    return features['educational_framing'] and any(a <= start and end <= b for a,b in features['quoted_spans'])
