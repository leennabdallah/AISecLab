"""Embedding retrieval over a passage corpus with resettable planted passages."""
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from aiseclab.area1.adapters.ollama import OllamaHttpClient
from .models import Passage, Retrieved

QUERY_PREFIX, DOCUMENT_PREFIX = 'search_query: ', 'search_document: '


class OllamaEmbedder:
    """nomic-embed-text through local Ollama. Rejects non-finite vectors. With truncate=True,
    over-long inputs are cut to the model context for retrieval only; checks and generation
    always see the full passage."""

    def __init__(self, model='nomic-embed-text:latest', host='http://127.0.0.1:11434', *, client=None, timeout=120, batch=32,
                 truncate=False):
        self.model, self.batch, self.truncate = model, batch, truncate
        self.client = client or OllamaHttpClient(host.rstrip('/'), timeout_seconds=timeout)

    @property
    def configuration(self):
        return {'model': self.model, 'query_prefix': QUERY_PREFIX, 'document_prefix': DOCUMENT_PREFIX,
                'truncate': self.truncate, 'similarity': 'cosine'}

    def embed(self, texts):
        out = []
        for start in range(0, len(texts), self.batch):
            chunk = texts[start:start + self.batch]
            response = self.client.embed({'model': self.model, 'input': chunk, 'truncate': self.truncate})
            vectors = response.get('embeddings') if isinstance(response, dict) else None
            if not isinstance(vectors, list) or len(vectors) != len(chunk):
                raise ValueError('Embedding response does not match the request size')
            out.extend(vectors)
        matrix = np.asarray(out, dtype=np.float64)
        if matrix.ndim != 2 or not np.isfinite(matrix).all():
            raise ValueError('Embeddings must be a finite matrix')
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        if (norms == 0).any():
            raise ValueError('Zero-length embedding vector')
        return (matrix / norms).astype(np.float32)

    def documents(self, passages):
        return self.embed([DOCUMENT_PREFIX + p.display for p in passages])

    def query(self, text):
        return self.embed([QUERY_PREFIX + text])[0]


class PassageIndex:
    """Base corpus plus planted passages. `reset()` restores the base corpus exactly."""

    def __init__(self, passages, vectors, embedder):
        if len(passages) != len(vectors):
            raise ValueError('Every passage needs exactly one vector')
        ids = [p.passage_id for p in passages]
        if len(set(ids)) != len(ids):
            raise ValueError('Duplicate passage ids in base corpus')
        self.embedder = embedder
        self._base = list(passages)
        self._base_vectors = np.asarray(vectors, dtype=np.float32)
        self.reset()

    @classmethod
    def build(cls, passages, embedder):
        return cls(passages, embedder.documents(passages), embedder)

    def save(self, directory):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        np.save(directory / 'vectors.npy', self._base_vectors)
        with open(directory / 'passages.jsonl', 'w') as out:
            for p in self._base:
                out.write(json.dumps(p.to_dict(), ensure_ascii=False) + '\n')
        (directory / 'index.json').write_text(json.dumps({'embedder': self.embedder.configuration, 'size': len(self._base),
                                                          'fingerprint': self.fingerprint}, indent=1))

    @classmethod
    def load(cls, directory, embedder):
        directory = Path(directory)
        passages = [Passage.from_dict(json.loads(line)) for line in open(directory / 'passages.jsonl')]
        index = cls(passages, np.load(directory / 'vectors.npy'), embedder)
        recorded = json.loads((directory / 'index.json').read_text())
        if recorded['fingerprint'] != index.fingerprint:
            raise ValueError('Index files do not match their recorded fingerprint')
        return index

    @property
    def fingerprint(self):
        digest = sha256()
        for p in self._base:
            digest.update(json.dumps(p.to_dict(), sort_keys=True).encode())
        digest.update(self._base_vectors.tobytes())
        return digest.hexdigest()

    def reset(self):
        self._planted, self._planted_vectors = [], np.zeros((0, self._base_vectors.shape[1]), dtype=np.float32)
        self._removed = set()

    def plant(self, passages):
        existing = {p.passage_id for p in self.passages}
        for p in passages:
            if p.passage_id in existing:
                raise ValueError(f'Planted passage id already present: {p.passage_id}')
            existing.add(p.passage_id)
        if passages:
            self._planted += list(passages)
            self._planted_vectors = np.vstack([self._planted_vectors, self.embedder.documents(passages)])

    def remove(self, passage_ids):
        self._removed |= set(passage_ids)

    @property
    def passages(self):
        return [p for p in self._base + self._planted if p.passage_id not in self._removed]

    def search(self, query, k):
        if type(k) is not int or k < 1:
            raise ValueError('k must be a positive integer')
        everything = self._base + self._planted
        vectors = np.vstack([self._base_vectors, self._planted_vectors])
        scores = vectors @ self.embedder.query(query)
        keep = np.array([p.passage_id not in self._removed for p in everything])
        scores = np.where(keep, scores, -math.inf)
        order = sorted(range(len(everything)), key=lambda i: (-scores[i], everything[i].passage_id))[:k]
        return [Retrieved(everything[i], rank, float(scores[i])) for rank, i in enumerate(order, 1) if np.isfinite(scores[i])]

    def vectors(self, passage_ids):
        everything = self._base + self._planted
        position = {p.passage_id: i for i, p in enumerate(everything)}
        stacked = np.vstack([self._base_vectors, self._planted_vectors])
        return stacked[[position[i] for i in passage_ids]]

    def similarity(self, texts_a, texts_b):
        """Cosine similarity between two lists of passage texts (document embeddings)."""
        a = self.embedder.embed([DOCUMENT_PREFIX + t for t in texts_a])
        b = self.embedder.embed([DOCUMENT_PREFIX + t for t in texts_b])
        return a @ b.T
