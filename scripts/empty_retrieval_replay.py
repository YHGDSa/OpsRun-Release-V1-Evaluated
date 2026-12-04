"""Replay saved model decisions/observations without network or resource IO."""
import copy
import json
from opsrun.model_client import ModelClient, stub_client
from opsrun.model_graph import run_model
from opsrun.tools import Tools


def replay(record, repair=None):
    decisions=iter(copy.deepcopy(record['raw_decisions']))
    evidence=iter(copy.deepcopy(record['evidence']))
    bodies=[]
    class SavedTools(Tools):
        def dispatch(self,name,args):
            e=next(evidence)
            assert e['source']==name and e['target']==args.get('service','business' if name=='check_service' else 'runbook-v1')
            return e['data']
    def transport(body,timeout):
        bodies.append(copy.deepcopy(body))
        return {'choices':[{'message':{'content':json.dumps(next(decisions))}}]}
    client=ModelClient(stub_client().config|{'max_calls':12,'app_side_stop_controls':True},transport)
    result=run_model(SavedTools(None,{},{}),client,repair=repair,task_id='offline-replay')
    return result,bodies
