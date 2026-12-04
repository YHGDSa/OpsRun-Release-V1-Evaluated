"""Small batch-only durable request account; frozen application stays unchanged."""
import datetime as dt
import json
import os
from pathlib import Path
from opsrun.model_client import ModelClient, ModelBudgetError
from opsrun.tools import Tools


class RequestLedger(dict):
    CAPS = {'smoke': 1, 'healthy': 9, 'fault': 9}

    def __init__(self, path, history_sha256):
        super().__init__(calls=5)
        self.path, self.stage = Path(path), None
        self.data = {'history_calls': 5, 'history_summary_sha256': history_sha256,
                     'calls': 5, 'limit': 24, 'stage_calls': {k: 0 for k in self.CAPS}, 'events': []}
        with self.path.open('x', encoding='utf-8') as h:
            json.dump(self.data, h, indent=2);h.flush();os.fsync(h.fileno())

    def persist(self):
        temp=self.path.with_suffix('.pending')
        with temp.open('x',encoding='utf-8') as h:
            json.dump(self.data,h,indent=2);h.flush();os.fsync(h.fileno())
        os.replace(temp,self.path)
        if os.name=='posix':
            fd=os.open(self.path.parent,os.O_RDONLY)
            try:os.fsync(fd)
            finally:os.close(fd)

    def begin(self, stage):
        if stage not in self.CAPS or any(e['status'] in ('intent','unknown') for e in self.data['events']):
            raise ModelBudgetError('pending/unknown request requires reconciliation')
        self.stage=stage

    def __setitem__(self, key, value):
        if (key!='calls' or value!=self['calls']+1 or value>24 or self.stage is None
                or self.data['stage_calls'][self.stage]>=self.CAPS[self.stage]
                or any(e['status'] in ('intent','unknown') for e in self.data['events'])):
            raise ModelBudgetError('batch/stage limit or unresolved intent')
        self.data['calls']=value
        self.data['stage_calls'][self.stage]+=1
        self.data['events'].append({'sequence':value,'stage':self.stage,'status':'intent',
            'before_worker_utc':dt.datetime.now(dt.timezone.utc).isoformat()})
        self.persist()  # Intent is durable BEFORE the caller can dispatch the worker.
        dict.__setitem__(self,key,value)

    def receipt(self, record):
        event=self.data['events'][-1]
        event.update(status='unknown' if record.get('request_sent')=='unknown' else 'returned',
                     request_sent=record.get('request_sent'),http_status=record.get('http_status'),
                     error=record.get('error'),latency_s=record.get('latency_s'))
        self.persist()


class AuditedClient(ModelClient):
    def request(self,*args,**kwargs):
        before=self.round_ledger['calls']
        try:return super().request(*args,**kwargs)
        finally:
            if self.round_ledger['calls']>before:
                self.round_ledger.receipt(self.records[-1])


def validate_smoke_decision(decision):
    if (not isinstance(decision,dict) or set(decision)!= {'type','name','args'}
            or decision['type']!='tool'):
        return False
    class AcceptedArguments(Exception):pass
    class ValidationOnly(Tools):
        def dispatch(self,*args):raise AcceptedArguments()
    # Use EXACT runtime argument validation, replacing IO with a local sentinel.
    probe=ValidationOnly(None,{}, {})
    result=probe.call(decision['name'],decision['args'])
    return result.get('error')=='AcceptedArguments'


def smoke_then_tasks(smoke, tasks):
    result=smoke()
    if result['passed']:tasks()
    return result
