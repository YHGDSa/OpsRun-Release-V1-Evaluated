"""Narrow next-phase request account. Importing this module performs no IO."""
import datetime as dt
from pathlib import Path
from opsrun.model_client import ModelBudgetError
from scripts.model_rerun_support import AuditedClient, RequestLedger


class EmptyRetrievalLedger(RequestLedger):
    """Batch calls start at zero; immutable historical total stays separate.

    No resume/reset: existing accounts must be reconciled before any new run.
    The controller creates this only after explicit batch authorization.
    """
    CAPS = {'missing_runbook': 12, 'healthy': 12}

    def __init__(self, path, history_sha256, batch_limit=24):
        if type(batch_limit) is not int or not 1 <= batch_limit <= 24:
            raise ValueError('batch_limit must be an integer in 1..24')
        if not isinstance(history_sha256, dict) or not history_sha256 or any(
                not isinstance(v, str) or len(v) != 64 or
                any(c not in '0123456789abcdef' for c in v) for v in history_sha256.values()):
            raise ValueError('verified history hashes required')
        dict.__init__(self, calls=0)
        self.path, self.stage = Path(path), None
        self.data = {'history_calls': 89, 'history_summary_sha256': history_sha256,
                     'started_stages': [],
                     'calls': 0, 'limit': batch_limit, 'cumulative_calls': 89,
                     'cumulative_limit': 89 + batch_limit,
                     'stage_calls': {k: 0 for k in self.CAPS}, 'events': []}
        # Exclusive durable create (including parent fsync via persist).
        with self.path.open('x', encoding='utf-8'):
            pass
        self.persist()

    def begin(self, stage):
        super().begin(stage)
        if stage in self.data['started_stages']:
            raise ModelBudgetError('task already dispatched; no rerun')
        self.data['started_stages'].append(stage)
        self.persist()

    def __setitem__(self, key, value):
        if (key != 'calls' or type(value) is not int or value != self['calls'] + 1
                or value > self.data['limit'] or self.stage is None
                or self.data['stage_calls'][self.stage] >= self.CAPS[self.stage]
                or any(e['status'] in ('intent', 'unknown') for e in self.data['events'])):
            raise ModelBudgetError('batch/task limit or unresolved request')
        self.data['calls'] = value
        self.data['cumulative_calls'] = 89 + value
        self.data['stage_calls'][self.stage] += 1
        self.data['events'].append({'sequence': 89 + value, 'batch_sequence': value,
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

    @classmethod
    def resume(cls, path):
        import json
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        if (data['history_calls'] != 89 or data['limit'] != 24 or data['cumulative_limit'] != 113
                or data['cumulative_calls'] != 89 + data['calls']
                or data['calls'] != sum(data['stage_calls'].values())
                or set(data['stage_calls']) != set(cls.CAPS)
                or any(not 0 <= data['stage_calls'][s] <= cls.CAPS[s] for s in cls.CAPS)
                or [e['sequence'] for e in data['events']] != list(range(90, 90 + data['calls']))
                or any(e['status'] != 'returned' for e in data['events'])):
            raise ModelBudgetError('account requires reconciliation')
        obj = cls.__new__(cls)
        dict.__init__(obj, calls=data['calls'])
        obj.path, obj.stage, obj.data = Path(path), None, data
        return obj

__all__ = ['EmptyRetrievalLedger', 'AuditedClient']
