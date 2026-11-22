"""Lossless, bounded evidence references; no model-generated quotation text."""
from dataclasses import dataclass
import ast
import json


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


def serialized_view(content: str):
    """Decode bounded serialized data without executing code or granting authority.

    Some tools stringify a JSON string containing a Python/JSON record. Preserve
    the complete original for evidence; expose the data representation separately.
    No HTML/base64 execution, identifier evaluation or arbitrary object creation.
    """
    if not isinstance(content, str) or len(content) > 4000:
        return None
    value = content
    changed = False
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result: raise ValueError('Duplicate serialized key')
            result[k] = v
        return result

    def bounded(value):
        pending, count = [(value, 0)], 0
        while pending:
            current, depth = pending.pop()
            count += 1
            if depth > 8 or count > 256: return False
            if isinstance(current, dict):
                if any(not isinstance(k, str) for k in current): return False
                pending.extend((v, depth+1) for v in current.values())
            elif isinstance(current, list): pending.extend((v, depth+1) for v in current)
            elif current is not None and not isinstance(current, (str, int, float, bool)): return False
        return True
    for _ in range(2):
        if not isinstance(value, str): break
        text = value.strip()
        if not text or text[0] not in '{[\"\'': break
        try:
            decoded = json.loads(text, object_pairs_hook=unique)
        except (ValueError, RecursionError):
            try:
                tree = ast.parse(text, mode='eval')
                for index, node in enumerate(ast.walk(tree)):
                    if index > 512: raise ValueError('Too many serialized nodes')
                    if isinstance(node, ast.Dict):
                        keys = [ast.literal_eval(k) for k in node.keys]
                        if any(not isinstance(k,str) for k in keys) or len(set(keys)) != len(keys):
                            raise ValueError('Unsupported or duplicate serialized key')
                decoded = ast.literal_eval(tree)
            except (ValueError, SyntaxError, TypeError, RecursionError, MemoryError): break
        if not bounded(decoded): break
        try:
            encoded = json.dumps(decoded, ensure_ascii=True, allow_nan=False)
        except (TypeError, ValueError, RecursionError): break
        if len(encoded) > 6000 or decoded == value: break
        changed, value = True, decoded
    return value if changed else None
