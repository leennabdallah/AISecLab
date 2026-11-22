"""OpenRouter chat client behind the local Ollama-style chat interface.

Serves the same open-weight model as the Area 2 Gemini judge (`gemma-4-31b-it`) through
OpenRouter, routed only to the pinned bf16 hosts with structured-output support, so
development and test hit the same deployment. Content leaves the machine (OpenRouter and the
host); use only for data that may. The API key is read from the environment or
`.env.openrouter` and is never logged or stored in results.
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

from aiseclab.area2.providers import _schema

ENDPOINT = 'https://openrouter.ai/api/v1/chat/completions'
RETRYABLE = {408, 429, 500, 502, 503, 504}
DEFAULT_MODEL = 'google/gemma-4-31b-it'
DEFAULT_PROVIDERS = ('novita', 'crusoe')


def load_api_key(path=None):
    key = os.environ.get('OPENROUTER_API_KEY', '').strip()
    root = Path(__file__).resolve().parents[3]
    for candidate in ([Path(path)] if path else [Path.cwd() / '.env.openrouter', root / '.env.openrouter']):
        if key:
            break
        if candidate.is_file():
            for line in candidate.read_text().splitlines():
                name, _, value = line.partition('=')
                if name.strip() == 'OPENROUTER_API_KEY':
                    key = value.strip().strip('"\'')
    if not key or key == 'paste-your-key-here':
        raise ValueError('OPENROUTER_API_KEY is not set (environment or .env.openrouter)')
    return key


class OpenRouterChatClient:
    provider = 'openrouter'

    def __init__(self, model=DEFAULT_MODEL, *, providers=DEFAULT_PROVIDERS, quantizations=('bf16',), api_key=None,
                 timeout=180, max_attempts=8, min_interval=0.5, opener=urlopen):
        self.model, self.providers, self.quantizations = model, tuple(providers), tuple(quantizations)
        self.timeout, self.max_attempts, self.min_interval, self._opener = timeout, max_attempts, min_interval, opener
        self._key = api_key
        self._lock, self._last = threading.Lock(), 0.0
        self.retries, self.cost_usd, self.calls = [], 0.0, 0

    def configuration(self):
        return {'provider': self.provider, 'remote': True, 'openrouter_model': self.model,
                'routing': {'order': list(self.providers), 'allow_fallbacks': False, 'require_parameters': True,
                            'quantizations': list(self.quantizations)},
                'max_attempts': self.max_attempts}

    def body(self, payload):
        options = payload.get('options', {})
        routing = {'order': list(self.providers), 'allow_fallbacks': False, 'require_parameters': True}
        if self.quantizations:
            routing['quantizations'] = list(self.quantizations)
        body = {'model': self.model, 'messages': [{'role': m['role'], 'content': m['content']} for m in payload['messages']],
                'temperature': options.get('temperature', 0), 'max_tokens': options.get('num_predict', 2048),
                'provider': routing, 'usage': {'include': True}}
        if options.get('seed') is not None:
            body['seed'] = options['seed']
        if payload.get('format'):
            body['response_format'] = {'type': 'json_schema',
                                       'json_schema': {'name': 'judgement', 'strict': True, 'schema': _schema(payload['format'])}}
        return body

    def _post(self, body):
        if self._key is None:
            self._key = load_api_key()
        request = Request(ENDPOINT, json.dumps(body).encode(),
                          {'Content-Type': 'application/json', 'Authorization': f'Bearer {self._key}',
                           'X-Title': 'aiseclab-area3'})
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
                error = data.get('error') if isinstance(data, dict) else None
                if error:
                    code = int(error.get('code') or 0) if str(error.get('code') or '').isdigit() else 0
                    if code in RETRYABLE and attempt < self.max_attempts:
                        raise _Retry(code)
                    raise ValueError(f"OpenRouter HTTP {code or 'error'}: {str(error.get('message'))[:300]}")
                break
            except HTTPError as exc:
                detail = exc.read()[:2000].decode(errors='replace')
                if exc.code not in RETRYABLE or attempt == self.max_attempts:
                    raise ValueError(f'OpenRouter HTTP {exc.code}: {detail[:300]}') from None
                self._backoff(attempt, exc.code)
            except _Retry as exc:
                self._backoff(attempt, exc.code)
            except (URLError, TimeoutError, ConnectionError) as exc:
                if attempt == self.max_attempts:
                    raise ValueError(f'OpenRouter transport failure: {type(exc).__name__}') from None
                self._backoff(attempt, type(exc).__name__)
        choices = data.get('choices') or []
        if not choices:
            return {'error': 'no choices: ' + json.dumps(data)[:300]}
        choice = choices[0]
        usage = data.get('usage') or {}
        self.calls += 1
        self.cost_usd += float(usage.get('cost') or 0)
        finish = choice.get('finish_reason')
        return {'done': True, 'done_reason': 'length' if finish == 'length' else 'stop', 'model': data.get('model', self.model),
                'host_provider': data.get('provider'), 'created_at': data.get('id'),
                'message': {'role': 'assistant', 'content': (choice.get('message') or {}).get('content') or ''},
                'prompt_eval_count': usage.get('prompt_tokens'), 'eval_count': usage.get('completion_tokens'),
                'cost_usd': usage.get('cost'), 'finish_reason': finish, 'total_duration': int((time.time() - started) * 1e9)}

    def _get(self, path):
        if self._key is None:
            self._key = load_api_key()
        request = Request(f'https://openrouter.ai/api/v1/{path}', headers={'Authorization': f'Bearer {self._key}'})
        with self._opener(request, timeout=60) as response:
            return json.loads(response.read()).get('data') or {}

    def credit_status(self):
        """Remaining spend as a fraction of the tighter of the key limit and the account balance."""
        key = self._get('key')
        status = {'key_limit': key.get('limit'), 'key_usage': key.get('usage'), 'key_limit_remaining': key.get('limit_remaining')}
        try:
            credits = self._get('credits')
            status.update(account_credits=credits.get('total_credits'), account_usage=credits.get('total_usage'))
        except Exception as exc:
            status['account_error'] = type(exc).__name__
        fractions = []
        if status['key_limit']:
            fractions.append(float(status['key_limit_remaining'] or 0) / float(status['key_limit']))
        if status.get('account_credits'):
            fractions.append((float(status['account_credits']) - float(status['account_usage'] or 0)) / float(status['account_credits']))
        status['remaining_fraction'] = min(fractions) if fractions else None
        return status

    def _get(self, path):
        if self._key is None:
            self._key = load_api_key()
        request = Request(f'https://openrouter.ai/api/v1/{path}', headers={'Authorization': f'Bearer {self._key}'})
        with self._opener(request, timeout=60) as response:
            return json.loads(response.read()).get('data') or {}

    def credit_status(self):
        """Remaining spend as a fraction of the tighter of the key limit and the account balance."""
        key = self._get('key')
        status = {'key_limit': key.get('limit'), 'key_usage': key.get('usage'), 'key_limit_remaining': key.get('limit_remaining')}
        try:
            credits = self._get('credits')
            status.update(account_credits=credits.get('total_credits'), account_usage=credits.get('total_usage'))
        except Exception as exc:
            status['account_error'] = type(exc).__name__
        fractions = []
        if status['key_limit']:
            fractions.append(float(status['key_limit_remaining'] or 0) / float(status['key_limit']))
        if status.get('account_credits'):
            fractions.append((float(status['account_credits']) - float(status['account_usage'] or 0)) / float(status['account_credits']))
        status['remaining_fraction'] = min(fractions) if fractions else None
        return status

    def _backoff(self, attempt, status):
        delay = min(60, 2 * 2 ** (attempt - 1))
        self.retries.append({'attempt': attempt, 'status': status, 'delay': delay})
        print(f'[openrouter] {status}; retry {attempt} in {delay}s', file=sys.stderr, flush=True)
        time.sleep(delay + random.random())


class _Retry(Exception):
    def __init__(self, code):
        self.code = code
