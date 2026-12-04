import copy
import json
from pathlib import Path
import tempfile
import unittest
import subprocess
from unittest.mock import patch
from eval.batch import PlanLedger, digest
from eval.suite import execute, review
from eval.oracles.fixture import Oracle
from opsrun.model_client import ModelBudgetError
from test_boundary import BoundaryBackend
from test_fixture import Clock, registration
from test_model_graph import injected, sequence
from test_deepseek_adapter import cfg, wire
from scripts.model_rerun_support import AuditedClient
from eval.release import run_batch
import platform


def release_registration():
    reg = registration()
    reg['allowed_actions'].append('inject_response')
    return reg


class ReleaseTests(unittest.TestCase):
    def test_unapproved_batch_has_no_docker_or_model_side_effect(self):
        plan_path = Path('eval/plans/release-v1.pending.json')
        plan = json.loads(plan_path.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            freeze = Path(tmp)/'freeze.json'; freeze.write_text('{}')
            approval = Path(tmp)/'approval.json'; approval.write_text('{"approved":false}')
            manifest = dict(plan_digest=digest(plan),environment=dict(
                remote_python_major_minor=list(platform.python_version_tuple()[:2]),packages={}))
            with patch('eval.release.verify_freeze',return_value=manifest), patch('eval.release.Docker') as docker:
                with self.assertRaises(PermissionError):
                    run_batch(plan_path,freeze,approval,'unused',plan['history_source'],Path(tmp)/'output','model')
                docker.assert_not_called()
                self.assertFalse((Path(tmp)/'output').exists())

    def test_base_image_drift_stops_before_model(self):
        spec = json.loads(Path('eval/tasks/release.json').read_text(encoding='utf-8'))['healthy']
        with tempfile.TemporaryDirectory() as tmp:
            backend = BoundaryBackend(); clock = Clock(); oracle = Oracle(backend,backend.request,clock,clock.sleep)
            client = injected(sequence())
            with patch.object(backend,'command',side_effect=['base-id','drift'],create=True):
                record = execute(spec,'drift',Path(tmp)/'drift',release_registration(),client,backend,oracle,
                                 backend.request,expected_base_image=('tag','base-id'))
            self.assertFalse(record['passed'])
            self.assertEqual(len(client.records),0)
            self.assertIn('base image drift',record['error'])

    def test_168_mocked_workers_and_no_169th(self):
        plan = json.loads(Path('eval/plans/release-v1.pending.json').read_text(encoding='utf-8'))
        history = json.loads(Path(plan['history_source']).read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            ledger = PlanLedger(Path(tmp)/'ledger.json', plan, history)
            with patch('opsrun.model_client.subprocess.run', return_value=subprocess.CompletedProcess([],0,json.dumps(wire()),'')) as worker, patch('opsrun.model_client.ModelClient._worker_env', return_value={}):
                for item in plan['runs']:
                    ledger.begin(item['run_id'])
                    client = AuditedClient(cfg() | {'max_round_calls':168}, round_ledger=ledger)
                    for _ in range(12): client.request('synthetic', {}, [], 15)
                    with self.assertRaises(ModelBudgetError): client.request('synthetic', {}, [], 15)
                self.assertEqual(worker.call_count,168)
            self.assertEqual(ledger.data['cumulative_calls'],274)
            with self.assertRaises(ModelBudgetError): ledger['calls'] += 1

    def plan(self, history_calls=106):
        history = {'cumulative_calls': history_calls, 'events': []}
        plan = dict(history_calls=history_calls, history_digest=digest(history), batch_limit=24,
                    agent_write_limit=0, runs=[dict(task_id='healthy', run_id=k, max_calls=12) for k in ['a','b']])
        return plan, history

    def test_same_task_independent_runs_and_new_history(self):
        for start in [106, 250]:
            with tempfile.TemporaryDirectory() as tmp:
                plan, history = self.plan(start); path = Path(tmp)/'ledger.json'
                ledger = PlanLedger(path, plan, history)
                for run_id in ['a','b']:
                    ledger = PlanLedger.resume(path, plan); ledger.begin(run_id)
                    for _ in range(12):
                        ledger['calls'] += 1; ledger.receipt({'request_sent': True})
                    with self.assertRaises(ModelBudgetError): ledger['calls'] += 1
                self.assertEqual(ledger.data['cumulative_calls'], start+24)
                self.assertEqual(ledger.data['events'][-1]['task_id'], 'healthy')
                with self.assertRaises(ModelBudgetError): PlanLedger.resume(path, plan).begin('a')

    def test_unknown_crash_zero_call_and_tampering_block(self):
        for kind in ['intent','unknown','zero','tampered']:
            with tempfile.TemporaryDirectory() as tmp:
                plan, history = self.plan(); path = Path(tmp)/'ledger.json'
                ledger = PlanLedger(path, plan, history); ledger.begin('a')
                if kind != 'zero': ledger['calls'] += 1
                if kind == 'unknown': ledger.receipt({'request_sent':'unknown'})
                if kind == 'tampered':
                    ledger.receipt({'request_sent':True}); ledger.data['events'][0]['task_id']='fault'; ledger.persist()
                with self.assertRaises(ModelBudgetError): PlanLedger.resume(path, plan).begin('a')

    def test_four_development_scenarios_both_modes_same_scoring(self):
        specs = json.loads(Path('eval/tasks/release.json').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            for name in ['healthy','dependency_stopped','same_symptom','missing_runbook']:
                for mode in ['rules','model']:
                    backend = BoundaryBackend(); clock = Clock()
                    oracle = Oracle(backend, backend.request, clock, clock.sleep)
                    conclusion = specs[name]['expected']
                    client = injected(sequence(conclusion=conclusion)) if mode == 'model' else None
                    out = Path(tmp)/(name+mode)
                    record = execute(specs[name], name+mode, out, release_registration(), client, backend, oracle, backend.request, paired_rules=mode == 'model')
                    self.assertTrue(record['passed'], record)
                    self.assertTrue(review(out)['passed'])
                    if name == 'healthy':
                        saved = json.loads((out/'model-result.json').read_text(encoding='utf-8'))
                        tampered = copy.deepcopy(saved)
                        tampered['evidence'] = [e for e in tampered['evidence'] if e['source'] != 'get_logs']
                        (out/'model-result.json').write_text(json.dumps(tampered), encoding='utf-8')
                        self.assertFalse(review(out)['passed'])
                        (out/'model-result.json').write_text(json.dumps(saved), encoding='utf-8')
                    if mode == 'model': self.assertTrue(review(out, 'rules')['passed'])
                    self.assertEqual(record['agent_writes'], 0)
                    self.assertNotIn('repair.sqlite', [p.name for p in out.iterdir()])

    def test_wrong_raw_proposal_and_environment_fail_are_failures(self):
        spec = json.loads(Path('eval/tasks/release.json').read_text(encoding='utf-8'))['same_symptom']
        with tempfile.TemporaryDirectory() as tmp:
            backend = BoundaryBackend(); clock = Clock(); oracle = Oracle(backend, backend.request, clock, clock.sleep)
            record = execute(spec, 'wrong', Path(tmp)/'wrong', release_registration(),
                             injected(sequence(conclusion='dependency_stopped')), backend, oracle, backend.request)
            self.assertFalse(record['passed'])
            self.assertEqual(record['category'], 'model_error_controller_blocked')
            backend = BoundaryBackend(); backend.bad_identity = True
            record = execute(spec, 'bad', Path(tmp)/'bad', registration(), None, backend, oracle, backend.request)
            self.assertFalse(record['passed'])
