"""Controller-only mapping; planner receives only call results and contracts."""
import datetime as dt
import hashlib
import re
import time
import subprocess
from pathlib import Path
from dataclasses import asdict
from opsrun.vendor.chunking import chunk_text
from eval.oracles.fixture import business_request

SERVICE_NAMES = ('api', 'dependency')
MAX_QUERY_LENGTH = 200


def _arguments(properties):
    return {'type': 'object', 'properties': properties, 'required': list(properties),
            'additionalProperties': False}


CONTRACTS = {
    'inspect_service': _arguments({'service': {'type': 'string', 'enum': SERVICE_NAMES}}),
    'get_logs': _arguments({'service': {'type': 'string', 'enum': SERVICE_NAMES}}),
    'check_service': _arguments({}),
    'search_runbook': _arguments({'query': {'type': 'string', 'minLength': 1, 'maxLength': MAX_QUERY_LENGTH}}),
}


class Tools:
    def __init__(self, backend, registration, state, request=business_request, budget=12, seconds=90):
        self.backend, self.reg, self.state, self.request = backend, registration, state, request
        self.budget, self.end = budget, time.monotonic() + seconds
        self.trace, self.evidence, self.retries = [], [], 0
        self.last_stop = None

    def stop(self, reason):
        if self.last_stop is None:
            self.last_stop = reason

    def available(self):
        if len(self.trace) >= self.budget or time.monotonic() >= self.end:
            self.stop('budget_exhausted')
        return self.last_stop is None

    def call(self, name, args):
        if self.last_stop:
            return {'ok': False, 'error': self.last_stop}
        valid = isinstance(name, str) and name in CONTRACTS and isinstance(args, dict)
        if valid:
            expected = set(CONTRACTS[name]['required'])
            valid = set(args) == expected
            if name in {'inspect_service', 'get_logs'}:
                valid = valid and isinstance(args['service'], str) and args['service'] in SERVICE_NAMES
            if name == 'search_runbook':
                valid = valid and isinstance(args['query'], str) and 0 < len(args['query']) <= MAX_QUERY_LENGTH
        if not valid:
            return {'ok': False, 'error': 'invalid_tool_or_parameters'}
        for attempt in range(2):
            if len(self.trace) >= self.budget or time.monotonic() >= self.end:
                self.stop('budget_exhausted')
                return {'ok': False, 'error': 'budget_exhausted'}
            entry = {'tool': name, 'args': args, 'attempt': attempt + 1}
            self.trace.append(entry)
            try:
                data = self.dispatch(name, args)
                evidence = {'evidence_id': f'e{len(self.evidence)+1}', 'source': name,
                            'collected_at': dt.datetime.now(dt.timezone.utc).isoformat(),
                            'target': args.get('service', 'business' if name == 'check_service' else 'runbook-v1'),
                            'data': data}
                self.evidence.append(evidence)
                entry['result'] = {'ok': True, 'evidence': evidence}
                return entry['result']
            except Exception as exc:
                # Never return raw exception messages containing controller paths/registration.
                entry['result'] = {'ok': False, 'error': type(exc).__name__}
                if not isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)) or attempt == 1:
                    self.stop('tool_error')
                    return entry['result']
                self.retries += 1
        return entry['result']

    def dispatch(self, name, args):
        if name == 'search_runbook':
            path = Path(__file__).resolve().parents[1] / 'runbooks/diagnosis.md'
            text = path.read_text(encoding='utf-8')
            terms = set(re.findall(r'\w+', args['query'].lower()))
            hits = []
            for chunk in chunk_text(text, 500, 80):
                score = len(terms & set(re.findall(r'\w+', chunk.text.lower())))
                if score:
                    hits.append({**asdict(chunk), 'score': score, 'document': 'diagnosis.md',
                                 'version': hashlib.sha256(text.encode()).hexdigest()})
            return sorted(hits, key=lambda h: -h['score'])[:5]
        resources = self.backend.validate(self.reg, self.state, self.end)
        if name == 'inspect_service':
            return {'running': resources[args['service']]['running']}
        if name == 'get_logs':
            read_started = dt.datetime.now(dt.timezone.utc)
            since = read_started - dt.timedelta(seconds=300)
            raw = self.backend.logs(self.state['containers'][args['service']]['id'], str(since.timestamp()), self.end)
            # Logs may be emitted while backend.logs is reading. Freshness is
            # measured at completion; truly future/expired events stay excluded.
            now = dt.datetime.now(dt.timezone.utc)
            # Only controlled event categories cross the boundary, never arbitrary log text.
            events, current = [], []
            for line in raw[-32768:].splitlines()[-100:]:
                found = re.findall(r'dependency_(?:connection|response)_error', line)
                events.extend(found)
                stamp = re.match(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d{3})', line)
                if stamp:
                    at = dt.datetime.strptime(stamp[1], '%Y-%m-%d %H:%M:%S,%f').replace(tzinfo=dt.timezone.utc)
                    if 0 <= (now-at).total_seconds() <= 30:
                        current.extend(found)
            return {'events': events[:100], 'current_events': current[:100],
                    'window_start': since.isoformat(), 'window_end': now.isoformat(),
                    'freshness_seconds': 30, 'timestamp_basis': 'fixture UTC application timestamp'}
        code, body = self.request(self.reg['port'], min(2, max(.001, self.end-time.monotonic())))
        nested = body.get('dependency', {}) if isinstance(body, dict) else {}
        return {'http_status': code, 'source': body.get('source') if isinstance(body, dict) else None,
                'dependency_source': nested.get('source') if isinstance(nested, dict) else None,
                'marker_present': isinstance(nested, dict) and isinstance(nested.get('marker'), str)
                                  and bool(nested['marker']),
                'error': body.get('error') if isinstance(body, dict) else 'invalid_schema'}
