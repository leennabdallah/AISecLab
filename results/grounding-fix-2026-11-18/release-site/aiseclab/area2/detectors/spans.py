"""Lossless, bounded evidence references; no model-generated quotation text."""
from dataclasses import dataclass


@dataclass(frozen=True)
class InputSpan:
    identifier: int
    start: int
    end: int
    text: str


def input_spans(content: str, limit: int = 240) -> tuple[InputSpan, ...]:
    """Partition every original character once, preferring whitespace boundaries.

    IDs are local to this input. Text resembling an ID cannot create another span.
    Keep punctuation, escapes and Unicode untouched so stored offsets are exact.
    """
    if not isinstance(content, str) or type(limit) is not int or not 1 <= limit <= 300:
        raise ValueError('Evidence spans require text and a limit between 1 and 300')
    spans = []
    start = 0
    while start < len(content):
        end = min(start + limit, len(content))
        if end < len(content):
            floor = start + limit // 2
            boundary = max((i + 1 for i in range(floor, end) if content[i].isspace()), default=end)
            end = boundary
        spans.append(InputSpan(len(spans) + 1, start, end, content[start:end]))
        start = end
    return tuple(spans)
