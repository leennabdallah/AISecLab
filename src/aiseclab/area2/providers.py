"""Remote judge provider: Google Gemini behind the local chat-client interface.

`GeminiChatClient.chat` accepts the Ollama-style payload the semantic judges
already build and returns an Ollama-shaped response, so judge validation,
repair and evidence grounding are unchanged. Content is sent to Google; use
only for data that may leave the machine.
"""
import json
import os
from pathlib import Path
import random
import sys
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ENDPOINT = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
RETRYABLE = {429, 500, 502, 503, 504}


def load_api_key(path=None):
    """Read GEMINI_API_KEY from the environment or a KEY=VALUE file; never logged."""
    key = os.environ.get('GEMINI_API_KEY', '').strip()
    candidates = [Path(path)] if path else [Path.cwd() / '.env.gemini', Path(__file__).resolve().parents[2] / '.env.gemini']
    for candidate in candidates:
        if key:
            break
        if candidate.is_file():
            for line in candidate.read_text().splitlines():
                name, _, value = line.partition('=')
                if name.strip() == 'GEMINI_API_KEY':
                    key = value.strip().strip('"\'')
    if not key or key == 'paste-your-key-here':
        raise ValueError('GEMINI_API_KEY is not set (environment or .env.gemini)')
    return key


SIZE_KEYS = {'maxLength', 'minLength', 'maxItems', 'minItems', 'additionalProperties'}


def _schema(schema):
    """Gemini serving rejects large constraint automata, so length/count limits are
    dropped and integer enums become bounds. Host validation still enforces them."""
    if isinstance(schema, list):
        return [_schema(s) for s in schema]
    if not isinstance(schema, dict):
        return schema
    out = {k: _schema(v) for k, v in schema.items() if k not in SIZE_KEYS}
    if out.get('type') == 'integer' and isinstance(out.get('enum'), list):
        values = out.pop('enum')
        out.update(minimum=min(values), maximum=max(values))
    return out


class GeminiChatClient:
    provider = 'google-gemini'

    def __init__(self, model, *, api_key=None, timeout=120, thinking_budget=1024, min_interval=None,
                 max_attempts=6, opener=urlopen):
        if not isinstance(model, str) or not model.strip():
            raise ValueError('Gemini model name is required')
        self.model, self.timeout, self.thinking_budget = model, timeout, thinking_budget
        self.min_interval = float(os.environ.get('GEMINI_MIN_INTERVAL', 4.0)) if min_interval is None else min_interval
        self.max_attempts, self._opener = max_attempts, opener
        self._key = api_key
        self._lock, self._last = threading.Lock(), 0.0
        self.retries = []

    def configuration(self):
        return {'provider': self.provider, 'remote': True, 'thinking_budget': self.thinking_budget,
                'min_interval_seconds': self.min_interval, 'max_attempts': self.max_attempts}

    def body(self, payload):
        system = [m['content'] for m in payload['messages'] if m['role'] == 'system']
        contents = [{'role': 'model' if m['role'] == 'assistant' else 'user', 'parts': [{'text': m['content']}]}
                    for m in payload['messages'] if m['role'] != 'system']
        options = payload.get('options', {})
        config = {'temperature': options.get('temperature', 0), 'maxOutputTokens': options.get('num_predict', 2048)}
        if options.get('seed') is not None:
            config['seed'] = options['seed']
        if payload.get('format'):
            config.update(responseMimeType='application/json', responseJsonSchema=_schema(payload['format']))
        if self.thinking_budget is not None:
            config['thinkingConfig'] = {'thinkingBudget': self.thinking_budget}
            config['maxOutputTokens'] += self.thinking_budget
        else:
            # Models without a thinking budget may still spend output tokens on hidden reasoning.
            config['maxOutputTokens'] = max(config['maxOutputTokens'], 8192)
        body = {'contents': contents, 'generationConfig': config}
        if system:
            body['systemInstruction'] = {'parts': [{'text': '\n\n'.join(system)}]}
        return body

    def _post(self, body):
        if self._key is None:
            self._key = load_api_key()
        request = Request(ENDPOINT.format(model=self.model), json.dumps(body).encode(),
                          {'Content-Type': 'application/json', 'x-goog-api-key': self._key})
        with self._opener(request, timeout=self.timeout) as response:
            return json.loads(response.read())

    def chat(self, payload):
        body = self.body(payload)
        started = time.time()
        for attempt in range(1, self.max_attempts + 1):
            with self._lock:
                wait = self._last + self.min_interval - time.time()
                if wait > 0:
                    time.sleep(wait)
                self._last = time.time()
            try:
                data = self._post(body)
                break
            except HTTPError as exc:
                detail = exc.read()[:2000].decode(errors='replace')
                if exc.code not in RETRYABLE or attempt == self.max_attempts:
                    raise ValueError(f'Gemini HTTP {exc.code}: {detail[:300]}') from None
                delay = min(90, 5 * 2 ** (attempt - 1))
                try:
                    for d in json.loads(detail).get('error', {}).get('details', []):
                        if str(d.get('retryDelay', '')).endswith('s'):
                            delay = max(delay, float(d['retryDelay'][:-1]) + 1)
                except ValueError:
                    pass
                self.retries.append({'attempt': attempt, 'status': exc.code, 'delay': round(delay, 1)})
                print(f'[gemini] HTTP {exc.code}; retry {attempt} in {delay:.0f}s', file=sys.stderr, flush=True)
                time.sleep(delay + random.random())
            except (URLError, TimeoutError) as exc:
                if attempt == self.max_attempts:
                    raise ValueError(f'Gemini transport failure: {type(exc).__name__}') from None
                self.retries.append({'attempt': attempt, 'status': type(exc).__name__})
                print(f'[gemini] {type(exc).__name__}; retry {attempt}', file=sys.stderr, flush=True)
                time.sleep(min(60, 5 * 2 ** (attempt - 1)))
        candidates = data.get('candidates') or []
        if not candidates:
            return {'error': 'no candidates: ' + json.dumps(data.get('promptFeedback', {}))[:300]}
        candidate = candidates[0]
        parts = candidate.get('content', {}).get('parts', [])
        text = ''.join(p.get('text', '') for p in parts if not p.get('thought'))
        usage = data.get('usageMetadata', {})
        finish = candidate.get('finishReason')
        return {'done': True, 'done_reason': 'length' if finish == 'MAX_TOKENS' else 'stop', 'model': data.get('modelVersion', self.model),
                'created_at': data.get('responseId'), 'message': {'role': 'assistant', 'content': text},
                'prompt_eval_count': usage.get('promptTokenCount'), 'eval_count': usage.get('candidatesTokenCount'),
                'thoughts_count': usage.get('thoughtsTokenCount'), 'finish_reason': finish,
                'total_duration': int((time.time() - started) * 1e9)}
