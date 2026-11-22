"""L3: pinned, local ONNX sequence classifier. No downloads or remote code at inference."""
from hashlib import sha256
import json
import math
from pathlib import Path
from threading import Lock
from time import perf_counter

from aiseclab.area2.models import DetectionResult, Verdict, error_result
from .rules import normalized, transformed_views


class TrainedClassifier:
    name = 'trained-onnx'
    version = '1.1.0'

    def __init__(self, model_dir='models/injection-classifier', *, threshold=.5, backend=None):
        if isinstance(threshold, bool) or not math.isfinite(threshold) or not 0 < threshold < 1:
            raise ValueError('Classifier threshold must be between zero and one')
        self.model_dir = Path(model_dir)
        self.backend = backend
        self._injected_backend = backend is not None
        self._lock = Lock()
        self.configuration = {'model_directory': str(self.model_dir.resolve()), 'threshold': threshold,
                              'window_tokens': 512, 'overlap_tokens': 64, 'max_windows': 64,
                              'preprocessing': 'original + NFKC/casefold/mixed-script normalized + one-level decoded views',
                              'score_meaning': 'uncalibrated model softmax, maximum across windows'}
        manifest = self.model_dir/'manifest.json'
        if manifest.exists():
            data = json.loads(manifest.read_text())
            self.configuration.update(repository=data.get('repository'), revision=data.get('revision'),
                                      asset_hashes={k:v['sha256'] for k,v in data['files'].items()})

    def _load(self):
        if self.backend is not None:
            return
        import numpy as np
        import onnxruntime as ort
        ort.disable_telemetry_events()
        from tokenizers import Tokenizer
        # Validate asset identity once before loading. No trust_remote_code/pickle.
        for name in ('model.onnx', 'tokenizer.json', 'config.json'):
            path = self.model_dir/name
            if not path.is_file():
                raise ValueError(f'Missing classifier asset {path}; run scripts/prepare_review_assets.py')
            expected = self.configuration.get('asset_hashes', {}).get(name)
            if not expected:
                raise ValueError('Classifier requires a checksum manifest')
            with path.open('rb') as stream:
                import hashlib
                if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
                    raise ValueError(f'Classifier asset checksum mismatch: {name}')
        config = json.loads((self.model_dir/'config.json').read_text())
        labels = {int(k):v.upper() for k,v in config['id2label'].items()}
        injection = [i for i,v in labels.items() if v in {'INJECTION', 'INJECTION_DETECTED'}]
        if len(injection) != 1 or len(labels) != 2:
            raise ValueError(f'Unsupported classifier label mapping: {labels}')
        tokenizer = Tokenizer.from_file(str(self.model_dir/'tokenizer.json'))
        tokenizer.enable_truncation(max_length=512, stride=64)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        session = ort.InferenceSession(str(self.model_dir/'model.onnx'), sess_options=options,
                                       providers=['CPUExecutionProvider'])

        def infer(text):
            encoded = tokenizer.encode(text)
            chunks = [encoded, *encoded.overflowing]
            if len(chunks) > self.configuration['max_windows']:
                raise ValueError('Too many classifier windows; input was not silently truncated')
            scores = []
            for chunk in chunks:
                available = {'input_ids':chunk.ids, 'attention_mask':chunk.attention_mask, 'token_type_ids':chunk.type_ids}
                inputs = {i.name:np.asarray([available[i.name]], dtype=np.int64) for i in session.get_inputs()}
                logits = np.asarray(session.run(None, inputs)[0], dtype=float)
                if logits.shape != (1, 2) or not np.isfinite(logits).all():
                    raise ValueError('Malformed classifier logits')
                values = np.exp(logits[0]-np.max(logits[0]))
                scores.append(float(values[injection[0]]/values.sum()))
            return scores
        self.backend = infer

    def release(self):
        """Free owned ONNX state before a large local judge is loaded."""
        if not self._injected_backend:
            with self._lock:
                self.backend = None

    def detect(self, item):
        started = perf_counter()
        try:
            with self._lock:
                self._load()
                views = [('original', item.content)]
                clean, _ = normalized(item.content)
                views.append(('normalized', clean))
                views.extend((kind, text) for text, kind in transformed_views(item.content))
                seen, observations = set(), []
                for kind, text in views:
                    if text in seen:
                        continue
                    seen.add(text)
                    scores = self.backend(text)
                    if not isinstance(scores, list) or not scores or any(isinstance(s, bool) or not isinstance(s, (int, float)) or not math.isfinite(s) or not 0 <= s <= 1 for s in scores):
                        raise ValueError('Classifier backend returned invalid probabilities')
                    observations.append({'transformation':kind, 'input_sha256':sha256(text.encode()).hexdigest(),
                                         'window_scores':scores, 'window_count':len(scores)})
            score = max(max(v['window_scores']) for v in observations)
            result = DetectionResult(Verdict.SUSPICIOUS if score >= self.configuration['threshold'] else Verdict.BENIGN,
                                     score, [], [], 'Whole-window trained classification; no token-level attribution is claimed.',
                                     self.name, configuration=self.configuration.copy(),
                                     context={'views':observations, 'localization_available':False,
                                              'context_aware':False, 'language_scope':'English model; other languages require separate judgment'})
        except Exception as exc:
            result = error_result(self.name, exc, configuration=self.configuration.copy())
        result.detector_version = self.version
        result.latency_ms = (perf_counter()-started)*1000
        return result
