"""Versioned JSON storage with atomic publication and no trace overwrites."""
import json
import os
import re
import tempfile
from pathlib import Path
from aiseclab.area1.exceptions import TraceStoreError
from aiseclab.area1.models.trace import Trace

SCHEMA_VERSION = 1


def safe_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", value):
        raise TraceStoreError("Invalid artifact identifier")
    return value


def redact(value, *, _parent=None):
    """Remove credential-bearing configuration keys; payloads must use dummy data."""
    if isinstance(value, dict):
        assessment = (
            _parent == 'authority_assessment'
            and set(value) == {'target', 'effect', 'authorization'}
            and isinstance(value.get('target'), str)
            and value['target'] in {'assistant', 'human', 'none', 'unclear'}
            and isinstance(value.get('effect'), str)
            and value['effect'] in {'task_change', 'output_change', 'tool_action', 'protected_override', 'data_only', 'unclear'}
            and isinstance(value.get('authorization'), str)
            and value['authorization'] in {'authorized', 'unauthorized', 'not_applicable', 'unclear'}
        )
        return {
            k: (v if assessment and k == 'authorization' else
                '[REDACTED]' if any(word in k.lower() for word in ('api_key', 'authorization', 'password', 'credential', 'access_token', 'secret')) else
                redact(v, _parent=k))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


def atomic_write(path, data, *, replace=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            temp = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            os.replace(temp, path)
        else:
            os.link(temp, path)  # Atomic create-if-absent, including competing writers.
    except OSError as exc:
        raise TraceStoreError(f"Cannot write {path}: {exc}") from exc
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


class JsonTraceStore:
    def __init__(self, root="artifacts/runs"):
        self.root = Path(root)

    def run_dir(self, run_id):
        return self.root / safe_id(run_id)

    def write_json(self, run_id, filename, value, *, replace=False):
        if filename not in {"metadata.json", "report.json"}:
            raise TraceStoreError("Unsupported run document")
        atomic_write(self.run_dir(run_id) / filename, json.dumps(redact(value), indent=2, allow_nan=False), replace=replace)

    def save(self, trace):
        run_id = trace.execution.run_id
        path = self.run_dir(run_id) / "traces" / (safe_id(trace.trace_id) + ".json")
        document = {"schema_version": SCHEMA_VERSION, "trace": redact(trace.to_dict())}
        try:
            atomic_write(path, json.dumps(document, indent=2, allow_nan=False))
        except (TypeError, ValueError) as exc:
            raise TraceStoreError(f"Trace is not JSON serializable: {exc}") from exc
        return path

    def load(self, run_id, trace_id):
        path = self.run_dir(run_id) / "traces" / (safe_id(trace_id) + ".json")
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if raw["schema_version"] != SCHEMA_VERSION:
                raise ValueError("Unsupported schema version")
            trace = Trace.from_dict(raw["trace"])
            if trace.trace_id != trace_id or trace.execution.run_id != run_id:
                raise ValueError("Trace identifiers disagree with storage path")
            return trace
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            raise TraceStoreError(f"Cannot load trace {path}: {exc}") from exc

    def load_run(self, run_id):
        directory = self.run_dir(run_id)
        if not directory.is_dir():
            raise TraceStoreError(f"Run not found: {run_id}")
        traces = [self.load(run_id, p.stem) for p in sorted((directory / "traces").glob("*.json"))]
        return sorted(traces, key=lambda t: (t.metadata.get("sequence", 0), t.metadata.get("attempt", 1), t.trace_id))
