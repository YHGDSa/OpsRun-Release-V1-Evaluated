import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock,patch
from scripts.model_rerun_support import RequestLedger,AuditedClient,smoke_then_tasks,validate_smoke_decision
from test_model_graph import real_config


class RerunEntryTests(unittest.TestCase):
    def test_smoke_failure_never_starts_scenarios(self):
        tasks=Mock()
        for decision in [None,{'type':'tool','name':'inspect_service','args':{'service':['api']}},
                         {'type':'json_object','name':'check_service','args':{}}]:
            self.assertFalse(smoke_then_tasks(lambda:{'passed':validate_smoke_decision(decision)},tasks)['passed'])
        tasks.assert_not_called()
        self.assertTrue(validate_smoke_decision({'type':'tool','name':'inspect_service','args':{'service':'api'}}))

    def test_three_stages_share_historical_five_and_stop_before_25th_worker(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()/".runs") as d:
            path=Path(d)/'ledger.json';ledger=RequestLedger(path,'history-hash')
            response={'_request_sent':True,'_http_status':200,'choices':[{'finish_reason':'stop','message':{'content':'{}'}}]}
            observed=[]
            def worker(*args,**kwargs):
                saved=json.loads(path.read_text());observed.append(saved['calls'])
                self.assertEqual(saved['events'][-1]['status'],'intent')
                return subprocess.CompletedProcess([],0,json.dumps(response),'')
            with patch('opsrun.model_client.ModelClient._worker_env',return_value={'OPSRUN_API_KEY':'test'}), \
                 patch('opsrun.model_client.subprocess.run',side_effect=worker) as run:
                for stage,cap in [('smoke',1),('healthy',9),('fault',9)]:
                    ledger.begin(stage);client=AuditedClient(dict(real_config(),max_calls=cap),round_ledger=ledger)
                    for _ in range(cap):client.request('synthetic',{},[],15)
                    from opsrun.model_client import ModelBudgetError
                    with self.assertRaises(ModelBudgetError):client.request('synthetic',{},[],15)
                self.assertEqual(run.call_count,19)
            self.assertEqual(observed,list(range(6,25)))
            self.assertEqual(ledger['calls'],24)
            with self.assertRaises(FileExistsError):RequestLedger(path,'history-hash')

    def test_unknown_response_keeps_charge_and_blocks_later_stage(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()/".runs") as d:
            ledger=RequestLedger(Path(d)/'ledger.json','history-hash');ledger.begin('smoke')
            client=AuditedClient(real_config(),round_ledger=ledger)
            with patch('opsrun.model_client.ModelClient._worker_env',return_value={'OPSRUN_API_KEY':'test'}), \
                 patch('opsrun.model_client.subprocess.run',side_effect=subprocess.TimeoutExpired('worker',1)):
                with self.assertRaises(subprocess.TimeoutExpired):client.request('synthetic',{},[],15)
            self.assertEqual(ledger['calls'],6)
            self.assertEqual(ledger.data['events'][-1]['status'],'unknown')
            from opsrun.model_client import ModelBudgetError
            with self.assertRaises(ModelBudgetError):ledger.begin('healthy')

