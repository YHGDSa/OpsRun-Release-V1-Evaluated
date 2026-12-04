import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
from opsrun.model_client import ModelClient,ModelBudgetError
from scripts.repair_batch_support import RepairLedger,AuditedClient
from test_deepseek_adapter import cfg,wire


class RepairBatchTests(unittest.TestCase):
    def test_real_entry_fault_cleanup_and_unknown_receipt_stop(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('real_entry',Path(__file__).resolve().parents[1]/'.runs/OPSRUN-APPROVED-REPAIR-20261203-01/real/real_entry.py')
        entry=importlib.util.module_from_spec(spec);spec.loader.exec_module(entry)
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.runs') as d:
            out=Path(d);state={'status':'fault','quarantined':False,'containers':{'dependency':{'id':'d'*64}},'network_id':'n'*64}
            (out/'fault-state.json').write_text(json.dumps(state))
            calls=[]
            def fixture(stage,label,operation,phase=None):
                calls.append((label,operation,phase))
                if operation=='reset':
                    state['status']='ready';(out/'fault-state.json').write_text(json.dumps(state))
            with patch.object(entry,'OUT',out),patch.object(entry,'fixture',side_effect=fixture):
                entry.cleanup('fault')
                self.assertEqual(calls,[('reset','reset',None),('oracle-recovered','verify','recovered'),('cleanup','cleanup',None)])
                (out/'fault-build.json').write_text(json.dumps({'argv':['fixture'],'returncode':None}))
                with self.assertRaises(RuntimeError):entry.cleanup('fault')
                self.assertEqual(len(calls),3)

    def test_current_worker_24_calls_sequence_53_to_76_and_resume(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.runs') as d:
            p=Path(d)/'ledger.json';ledger=RepairLedger(p,{'history':'a'*64})
            with patch.object(ModelClient,'_worker_env',return_value={}),patch('opsrun.model_client.subprocess.run',return_value=subprocess.CompletedProcess([],0,json.dumps(wire()),'')) as worker:
                for stage in ('fault','healthy'):
                    ledger=RepairLedger.resume(p);ledger.begin(stage)
                    client=AuditedClient(cfg()|{'max_round_calls':24},round_ledger=ledger)
                    for _ in range(12):client.request('synthetic',{},[],15)
                    with self.assertRaises(ModelBudgetError):client.request('synthetic',{},[],15)
                self.assertEqual(worker.call_count,24)
            self.assertEqual([e['sequence'] for e in ledger.data['events']],list(range(53,77)))
            self.assertEqual(ledger.data['cumulative_calls'],76)
            with self.assertRaises(FileExistsError):RepairLedger(p,{'history':'a'*64})

    def test_unknown_counted_and_cannot_resume(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.runs') as d:
            p=Path(d)/'ledger.json';ledger=RepairLedger(p,{'history':'a'*64});ledger.begin('fault')
            ledger['calls']+=1;ledger.receipt({'request_sent':'unknown'})
            self.assertEqual(ledger.data['cumulative_calls'],53)
            with self.assertRaises(ModelBudgetError):RepairLedger.resume(p)
