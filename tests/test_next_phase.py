"""Next-phase controls, injected workers only; no credentials/network."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from opsrun.model_client import ModelClient, ModelBudgetError
from opsrun.model_graph import run_model
from scripts.next_phase_support import PhaseLedger, AuditedClient
from test_deepseek_adapter import cfg, wire
from test_diagnosis import tools
from test_model_graph import injected, sequence, response


class NextPhaseTests(unittest.TestCase):
    def test_progress_exposes_deficits_and_honest_stop_remains_final(self):
        requests = []
        order = [('check_service', {}), ('inspect_service', {'service': 'api'}),
                 ('inspect_service', {'service': 'dependency'}),
                 ('inspect_service', {'service': 'dependency'}), ('get_logs', {'service': 'api'})]
        scripted = sequence(order, 'insufficient_evidence')
        def capture(body, timeout):
            requests.append(body)
            return scripted(body, timeout)
        result = run_model(tools(True), injected(capture))
        self.assertEqual(result['stop_reason'], 'insufficient_evidence')
        self.assertEqual(len(requests), 6)
        progress = json.loads(requests[-1]['messages'][1]['content'])['task_contract']['progress']
        self.assertEqual(progress['missing_observations'], {
            'check_service:business': 1, 'search_runbook:runbook-v1': 1})
        self.assertEqual(progress['requests_including_this_one'], 5)
        self.assertEqual(result['raw_proposal']['conclusion'], 'insufficient_evidence')
        self.assertFalse(result['content_rule_supported'])

    def test_batch_36_history_27_task_12_and_no_37th_worker(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.runs') as tmp:
            ledger = PhaseLedger(Path(tmp)/'ledger.json', {'history': 'a'*64})
            config = cfg() | {'max_round_calls': 36}
            with patch.object(ModelClient, '_worker_env', return_value={}), patch(
                    'opsrun.model_client.subprocess.run', return_value=subprocess.CompletedProcess(
                        [], 0, json.dumps(wire()), '')) as worker:
                for stage in ledger.CAPS:
                    ledger.begin(stage)
                    client = AuditedClient(config, round_ledger=ledger)
                    for _ in range(12):
                        client.request('synthetic', {}, [], 15)
                    with self.assertRaises(ModelBudgetError):
                        client.request('synthetic', {}, [], 15)
                with self.assertRaises(ModelBudgetError):
                    AuditedClient(config, round_ledger=ledger).request('synthetic', {}, [], 15)
                self.assertEqual(worker.call_count, 36)
            self.assertEqual([e['sequence'] for e in ledger.data['events']], list(range(28,64)))
            self.assertEqual(ledger.data['cumulative_calls'], 63)
            with self.assertRaises(FileExistsError):
                PhaseLedger(Path(tmp)/'ledger.json', {'history': 'a'*64})

    def test_unknown_charged_and_blocks_every_later_stage(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.runs') as tmp:
            ledger = PhaseLedger(Path(tmp)/'ledger.json', {'history': 'a'*64})
            ledger.begin('fault-1')
            with patch.object(ModelClient, '_worker_env', return_value={}), patch(
                    'opsrun.model_client.subprocess.run', side_effect=subprocess.TimeoutExpired('worker', 1)) as worker:
                client = AuditedClient(cfg() | {'max_round_calls':36}, round_ledger=ledger)
                with self.assertRaises(subprocess.TimeoutExpired):
                    client.request('synthetic', {}, [], 15)
                with self.assertRaises(ModelBudgetError):
                    client.request('synthetic', {}, [], 15)
                self.assertEqual(worker.call_count, 1)
            self.assertEqual(ledger.data['cumulative_calls'], 28)
            self.assertEqual(ledger.data['events'][0]['status'], 'unknown')
            for stage in ledger.CAPS:
                with self.assertRaises(ModelBudgetError): ledger.begin(stage)

    def test_smaller_batch_and_invalid_caps(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.runs') as tmp:
            for value in [True, 1.5, 0, 37]:
                with self.assertRaises(ValueError):
                    PhaseLedger(Path(tmp)/'unused.json', {'history':'a'*64}, value)
            ledger = PhaseLedger(Path(tmp)/'ledger.json', {'history':'a'*64}, 1)
            ledger.begin('fault-1'); ledger['calls'] += 1
            ledger.receipt({'request_sent':True})
            with self.assertRaises(ModelBudgetError): ledger['calls'] += 1
            for value in [True, 1.5, 0, 37, 63]:
                with self.assertRaises(ValueError): ModelClient(cfg() | {'max_round_calls':value})
