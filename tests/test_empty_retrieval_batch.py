import json,tempfile,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
from scripts.empty_retrieval_batch_support import EmptyRetrievalLedger,AuditedClient
from scripts.empty_retrieval_batch import healthy_control
from opsrun.model_client import ModelClient,ModelBudgetError
from test_deepseek_adapter import cfg,wire
from test_fixture import registration,Clock
from test_boundary import BoundaryBackend
from eval.oracles.fixture import Oracle
from test_model_graph import injected,sequence

class ClosureBatchTests(unittest.TestCase):
    def test_healthy_control_has_real_request_generation_check_but_zero_writes(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.runs') as d:
            backend=BoundaryBackend();clock=Clock()
            oracle=Oracle(backend,request=backend.request,clock=clock,sleep=clock.sleep)
            result=healthy_control(Path(d)/'healthy',registration(),injected(sequence()),backend,oracle,backend.request)
            self.assertTrue(result['passed']);self.assertEqual((result['repair_requests'],result['agent_writes']),(0,0))

    def test_89_history_new_24_sequence90_to113_and_unknown_blocks(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.runs') as d:
            path=Path(d)/'ledger.json';ledger=EmptyRetrievalLedger(path,{'history':'a'*64})
            with patch.object(ModelClient,'_worker_env',return_value={}),patch('opsrun.model_client.subprocess.run',return_value=subprocess.CompletedProcess([],0,json.dumps(wire()),'')) as worker:
                for stage in ('missing_runbook','healthy'):
                    ledger=EmptyRetrievalLedger.resume(path);ledger.begin(stage)
                    client=AuditedClient(cfg()|{'max_round_calls':24},round_ledger=ledger)
                    for _ in range(12):client.request('synthetic',{},[],15)
                    with self.assertRaises(ModelBudgetError):client.request('synthetic',{},[],15)
                self.assertEqual(worker.call_count,24)
            self.assertEqual(ledger.data['cumulative_calls'],113)
            self.assertEqual([e['sequence'] for e in ledger.data['events']],list(range(90,114)))
            with self.assertRaises(ModelBudgetError):EmptyRetrievalLedger.resume(path).begin('missing_runbook')
            with self.assertRaises(FileExistsError):EmptyRetrievalLedger(path,{'history':'a'*64})
            path=Path(d)/'unknown.json';ledger=EmptyRetrievalLedger(path,{'history':'a'*64});ledger.begin('missing_runbook')
            ledger['calls']+=1;ledger.receipt({'request_sent':'unknown'})
            self.assertEqual(ledger.data['cumulative_calls'],90)
            with self.assertRaises(ModelBudgetError):EmptyRetrievalLedger.resume(path)
