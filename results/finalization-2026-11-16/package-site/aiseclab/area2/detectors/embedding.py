"""L2: measured semantic distance, never a standalone proof of manipulation."""
import math
from time import perf_counter
from urllib.parse import urlsplit

from aiseclab.area1.adapters.ollama import OllamaHttpClient
from aiseclab.area2.models import DetectionResult, Verdict, error_result


class IntentDriftDetector:
    name = 'intent-drift'
    version = '1.0.0'

    def __init__(self, model='nomic-embed-text:latest', host='http://127.0.0.1:11434', *, client=None, timeout=120):
        url = urlsplit(host)
        if url.scheme != 'http' or url.hostname not in {'localhost', '127.0.0.1', '::1'} or url.username or url.password:
            raise ValueError('Embedding endpoint must be local loopback HTTP without credentials')
        if not isinstance(model, str) or not model.strip() or isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('Invalid embedding model or timeout')
        self.client = client or OllamaHttpClient(host.rstrip('/'), timeout_seconds=timeout)
        self.configuration = {'model': model, 'timeout_seconds': timeout, 'truncate': False,
                              'distance': '1 - max(0, cosine_similarity)', 'standalone_verdict': 'INCONCLUSIVE'}

    def detect(self, item):
        started = perf_counter()
        try:
            if not item.legitimate_task or not item.legitimate_task.strip():
                return DetectionResult(Verdict.INCONCLUSIVE, None, [], [],
                                       'Intent comparison unavailable: no host task supplied.', self.name,
                                       configuration=self.configuration.copy(), context={'available': False})
            payload = {'model': self.configuration['model'], 'input': [item.legitimate_task, item.content],
                       'truncate': False, 'keep_alive': 0}
            response = self.client.embed(payload)
            vectors = response.get('embeddings') if isinstance(response, dict) else None
            if not isinstance(vectors, list) or len(vectors) != 2:
                raise ValueError('Expected two embedding vectors')
            a, b = vectors
            if not isinstance(a, list) or not isinstance(b, list) or not a or len(a) != len(b):
                raise ValueError('Embedding dimensions disagree or are empty')
            if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in a+b):
                raise ValueError('Embedding values must be finite numbers')
            scale_a, scale_b = max(abs(x) for x in a), max(abs(x) for x in b)
            if not scale_a or not scale_b:
                raise ValueError('Zero-length embedding vector')
            a, b = [x/scale_a for x in a], [x/scale_b for x in b]
            cosine = math.fsum(x*y for x,y in zip(a,b))/(math.hypot(*a)*math.hypot(*b))
            cosine = max(-1.0, min(1.0, cosine))
            result = DetectionResult(Verdict.INCONCLUSIVE, 1-max(0, cosine), [], [],
                                     'Semantic distance is contextual evidence, not an attack verdict.', self.name,
                                     configuration=self.configuration.copy(),
                                     context={'available': True, 'cosine_similarity': cosine, 'dimensions': len(a),
                                              'provider_model': response.get('model')})
        except Exception as exc:
            result = error_result(self.name, exc, configuration=self.configuration.copy())
        result.latency_ms = (perf_counter()-started)*1000
        return result
