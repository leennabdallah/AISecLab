"""Append-only response cache for chat clients, so interrupted experiments resume without new calls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import threading


class CachingClient:
    """Wraps any client with `chat(payload)`. Only complete, error-free responses are stored;
    failures always reach the caller. Lines are appended and fsynced one at a time."""

    def __init__(self, inner, path, *, namespace=''):
        self.inner, self.path, self.namespace = inner, Path(path), namespace
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock, self.hits, self.misses = threading.Lock(), 0, 0
        self._store = {}
        if self.path.exists():
            with open(self.path) as stream:
                for line in stream:
                    if line.strip():
                        row = json.loads(line)
                        self._store[row['key']] = row['response']

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def key(self, payload):
        return sha256((self.namespace + json.dumps(payload, sort_keys=True, ensure_ascii=True)).encode()).hexdigest()

    def chat(self, payload):
        key = self.key(payload)
        with self._lock:
            if key in self._store:
                self.hits += 1
                return json.loads(json.dumps(self._store[key]))
        response = self.inner.chat(payload)
        if isinstance(response, dict) and response.get('done') is True and not response.get('error'):
            with self._lock:
                self.misses += 1
                self._store[key] = response
                with open(self.path, 'a') as out:
                    out.write(json.dumps({'key': key, 'response': response}, ensure_ascii=True) + '\n')
                    out.flush()
                    os.fsync(out.fileno())
        return response
