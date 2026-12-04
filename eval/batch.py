"""Plan-bound account; reuse durable intent/receipt storage and audited client."""
import copy
import hashlib
import json
from pathlib import Path
from opsrun.model_client import ModelBudgetError
from scripts.model_rerun_support import RequestLedger, AuditedClient


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def validate_plan(plan):
    runs = plan['runs']
    if (type(plan['history_calls']) is not int or plan['history_calls'] < 0
            or type(plan['batch_limit']) is not int or not 0 < plan['batch_limit'] <= 168
            or plan['agent_write_limit'] != 0 or not runs
            or len({r['run_id'] for r in runs}) != len(runs)
            or any(not isinstance(r['run_id'], str) or not r['run_id']
                   or type(r['max_calls']) is not int or not 0 < r['max_calls'] <= 12 for r in runs)
            or sum(r['max_calls'] for r in runs) != plan['batch_limit']):
        raise ValueError('invalid batch plan')


class PlanLedger(RequestLedger):
    def __init__(self, path, plan, history):
        validate_plan(plan)
        if (history['cumulative_calls'] != plan['history_calls']
                or any(e['status'] != 'returned' for e in history['events'])
                or digest(history) != plan['history_digest']):
            raise ModelBudgetError('history mismatch or unresolved requests')
        dict.__init__(self, calls=0)
        self.path, self.stage = Path(path), None
        self.CAPS = {r['run_id']: r['max_calls'] for r in plan['runs']}
        self.data = dict(plan=copy.deepcopy(plan), plan_digest=digest(plan), calls=0,
                         limit=plan['batch_limit'], history_calls=plan['history_calls'],
                         cumulative_calls=plan['history_calls'],
                         cumulative_limit=plan['history_calls']+plan['batch_limit'],
                         started_stages=[], stage_calls={k: 0 for k in self.CAPS}, events=[])
        with self.path.open('x', encoding='utf-8'):
            pass
        self.persist()

    def begin(self, run_id):
        super().begin(run_id)
        if run_id in self.data['started_stages']:
            raise ModelBudgetError('run already started; no redispatch')
        self.data['started_stages'].append(run_id)
        self.persist()

    def __setitem__(self, key, value):
        if (key != 'calls' or type(value) is not int or value != self['calls']+1
                or value > self.data['limit'] or self.stage is None
                or self.data['stage_calls'][self.stage] >= self.CAPS[self.stage]
                or any(e['status'] != 'returned' for e in self.data['events'])):
            raise ModelBudgetError('limit or unknown request')
        self.data['calls'] = value
        self.data['cumulative_calls'] = self.data['history_calls']+value
        self.data['stage_calls'][self.stage] += 1
        task = next(r['task_id'] for r in self.data['plan']['runs'] if r['run_id'] == self.stage)
        self.data['events'].append(dict(sequence=self.data['cumulative_calls'],
                                       batch_sequence=value, run_id=self.stage, task_id=task, status='intent'))
        self.persist()
        dict.__setitem__(self, key, value)

    def receipt(self, record):
        event = self.data['events'][-1]
        if event['status'] != 'intent':
            raise ModelBudgetError('receipt already recorded')
        event.update(status='returned' if record.get('request_sent') is True else 'unknown',
                     receipt=record)
        self.persist()

    @classmethod
    def resume(cls, path, plan):
        validate_plan(plan)
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        caps = {r['run_id']: r['max_calls'] for r in plan['runs']}
        events = data['events']
        if (data['plan'] != plan or data['plan_digest'] != digest(plan)
                or data['history_calls'] != plan['history_calls']
                or data['limit'] != plan['batch_limit']
                or data['cumulative_limit'] != plan['history_calls']+plan['batch_limit']
                or type(data['calls']) is not int or not 0 <= data['calls'] <= data['limit']
                or data['cumulative_calls'] != plan['history_calls']+data['calls']
                or len(events) != data['calls'] or set(data['stage_calls']) != set(caps)
                or len(set(data['started_stages'])) != len(data['started_stages'])
                or not set(data['started_stages']) <= set(caps)
                or any(type(data['stage_calls'][k]) is not int or not 0 <= data['stage_calls'][k] <= caps[k]
                       or data['stage_calls'][k] != sum(e['run_id'] == k for e in events) for k in caps)
                or any(e['status'] != 'returned' or e['sequence'] != plan['history_calls']+i
                       or e['batch_sequence'] != i or e['run_id'] not in data['started_stages']
                       or e['task_id'] != next(r['task_id'] for r in plan['runs'] if r['run_id'] == e['run_id'])
                       for i, e in enumerate(events, 1))):
            raise ModelBudgetError('account requires reconciliation')
        obj = cls.__new__(cls)
        dict.__init__(obj, calls=data['calls'])
        obj.path, obj.stage, obj.CAPS, obj.data = Path(path), None, caps, data
        return obj
