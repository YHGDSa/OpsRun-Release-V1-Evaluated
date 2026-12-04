"""Narrow next-phase request account. Importing this module performs no IO."""
import datetime as dt
from pathlib import Path
from opsrun.model_client import ModelBudgetError
from scripts.model_rerun_support import AuditedClient, RequestLedger


class PhaseLedger(RequestLedger):
    """Batch calls start at zero; immutable historical total stays separate.

    No resume/reset: existing accounts must be reconciled before any new run.
    The controller creates this only after explicit batch authorization.
    """
    CAPS = {'fault-1': 12, 'fault-2': 12, 'healthy': 12}

    def __init__(self, path, history_sha256, batch_limit=36):
        if type(batch_limit) is not int or not 1 <= batch_limit <= 36:
            raise ValueError('batch_limit must be an integer in 1..36')
        if not isinstance(history_sha256, dict) or not history_sha256 or any(
                not isinstance(v, str) or len(v) != 64 or
                any(c not in '0123456789abcdef' for c in v) for v in history_sha256.values()):
            raise ValueError('verified history hashes required')
        dict.__init__(self, calls=0)
        self.path, self.stage = Path(path), None
        self.data = {'history_calls': 27, 'history_summary_sha256': history_sha256,
                     'calls': 0, 'limit': batch_limit, 'cumulative_calls': 27,
                     'cumulative_limit': 27 + batch_limit,
                     'stage_calls': {k: 0 for k in self.CAPS}, 'events': []}
        # Exclusive durable create (including parent fsync via persist).
        with self.path.open('x', encoding='utf-8'):
            pass
        self.persist()

    def __setitem__(self, key, value):
        if (key != 'calls' or type(value) is not int or value != self['calls'] + 1
                or value > self.data['limit'] or self.stage is None
                or self.data['stage_calls'][self.stage] >= self.CAPS[self.stage]
                or any(e['status'] in ('intent', 'unknown') for e in self.data['events'])):
            raise ModelBudgetError('batch/task limit or unresolved request')
        self.data['calls'] = value
        self.data['cumulative_calls'] = 27 + value
        self.data['stage_calls'][self.stage] += 1
        self.data['events'].append({'sequence': 27 + value, 'batch_sequence': value,
            'stage': self.stage, 'status': 'intent',
            'before_worker_utc': dt.datetime.now(dt.timezone.utc).isoformat()})
        self.persist()
        dict.__setitem__(self, key, value)

    def receipt(self, record):
        event = self.data['events'][-1]
        event.update(status='returned' if record.get('request_sent') is True else 'unknown',
                     request_sent=record.get('request_sent'), http_status=record.get('http_status'),
                     error=record.get('error'), latency_s=record.get('latency_s'))
        self.persist()


__all__ = ['PhaseLedger', 'AuditedClient']
