"""Injected approvals/backends only: no Docker, network, credentials or model IO."""
import copy
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from eval.fixtures.lifecycle import new_state
from eval.oracles.fixture import Oracle
from opsrun.model_client import stub_client
from opsrun.model_graph import run_model, resume_repair
from opsrun.repair import Repair, digest
from scripts.repair_support import cleanup_fixture
from test_diagnosis import tools
from test_fixture import registration, FakeDocker, Clock


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / 'repair.sqlite'
        self.reg = registration()
        self.state = new_state(self.reg)
        self.state.update(status='fault', containers={'api': {'id': 'a'*64}, 'dependency': {'id': 'd'*64}},
                          images={'api': 'a-image', 'dependency': 'd-image'}, network_id='n'*64)
        self.backend = FakeDocker()
        self.backend.running['dependency'] = False
        self.clock = Clock()
        self.now = 1000
        def request(*args):
            return 200, {'source': 'api', 'dependency': {'source': 'dependency', 'marker': self.state['marker']}}
        self.oracle = Oracle(self.backend, request=request, clock=self.clock, sleep=self.clock.sleep)
        self.manager = self.new_manager()
        self.result = run_model(tools(True), stub_client())

    def new_manager(self):
        return Repair(self.db, self.backend, self.reg, self.state, self.oracle, lambda: self.now)

    def prepare(self):
        return self.manager.prepare(self.result, 'offline-test')

    def approve(self, request):
        return self.manager.decide(request['action_id'], request['request_sha256'], 'approve', 'simulated/test approval')

    def test_approved_graph_start_once_and_independent_three_successes(self):
        request = self.prepare();self.approve(request)
        action = resume_repair(self.manager, request['action_id'])
        self.assertEqual(action['status'], 'verified')
        self.assertEqual(self.backend.calls, [('start', 'd'*64)])
        self.assertEqual(len(action['verification']['samples']), 3)
        self.assertTrue(all(s['matches'] for s in action['verification']['samples']))
        self.assertNotIn(self.state['marker'],json.dumps(action))
        self.assertEqual(self.state['status'], 'fault')  # No fixture reset has run.

    def test_healthy_insufficient_and_forged_citation_never_request(self):
        for conclusion in ['healthy', 'insufficient_evidence']:
            r=copy.deepcopy(self.result);r['conclusion']=conclusion
            self.assertEqual(self.manager.prepare(r, 'test')['status'], 'not_eligible')
        r=copy.deepcopy(self.result);r['raw_proposal']['evidence_ids']=['forged']
        self.assertEqual(self.manager.prepare(r, 'test')['status'], 'not_eligible')
        self.assertEqual(self.backend.calls, [])

    def test_reject_pending_expired_zero_writes(self):
        request=self.prepare();action=request['action_id']
        self.assertEqual(resume_repair(self.manager,action)['status'],'pending')
        self.manager.decide(action,request['request_sha256'],'reject','simulated/test approval')
        self.assertEqual(resume_repair(self.manager,action)['status'],'rejected')
        self.assertEqual(self.backend.calls,[])

    def test_expiry_after_approval_blocks(self):
        request=self.prepare();self.approve(request);self.now+=3601
        self.assertEqual(resume_repair(self.manager,request['action_id'])['status'],'blocked')
        self.assertEqual(self.backend.calls,[])

    def test_expiry_before_approval(self):
        request=self.prepare();self.now+=3601
        self.assertEqual(self.approve(request)['status'],'expired')
        resume_repair(self.manager,request['action_id']);self.assertEqual(self.backend.calls,[])

    def test_wait_restart_preserves_request_and_approval(self):
        request=self.prepare();other=self.new_manager()
        self.assertEqual(other.prepare(self.result,'same')['action_id'],request['action_id'])
        self.approve(request)
        self.assertEqual(resume_repair(other,request['action_id'])['status'],'verified')

    def test_concurrent_approve_execute_and_replay(self):
        request=self.prepare()
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda _:self.approve(request),range(2)))
            list(pool.map(lambda _:resume_repair(self.new_manager(),request['action_id']),range(2)))
        resume_repair(self.manager,request['action_id']);self.approve(request)
        self.assertEqual(self.backend.calls,[('start','d'*64)])

    def test_changed_target_registration_and_daemon_block(self):
        for field in ['target','registration','daemon']:
            with self.subTest(field=field):
                # separate private DB for each independent fixture
                self.manager=Repair(Path(self.tmp.name)/(field+'.sqlite'),self.backend,
                                    copy.deepcopy(self.reg),copy.deepcopy(self.state),self.oracle,lambda:self.now)
                request=self.prepare();self.approve(request)
                if field=='target':self.manager.state['containers']['dependency']['id']='e'*64
                elif field=='registration':self.manager.reg['extra']='changed'
                else:self.backend.bad_identity=True
                self.assertEqual(resume_repair(self.manager,request['action_id'])['status'],'blocked')
                self.backend.bad_identity=False
        self.assertEqual(self.backend.calls,[])

    def test_tampered_payload_and_wrong_approval_digest(self):
        request=self.prepare()
        with self.assertRaises(ValueError):
            self.manager.decide(request['action_id'],'bad','approve','simulated/test approval')
        self.approve(request)
        with self.manager.tx() as db:
            row=db.execute('SELECT payload FROM actions').fetchone();payload=json.loads(row['payload'])
            payload['parameters']['container_id']='e'*64
            db.execute('UPDATE actions SET payload=?',(json.dumps(payload),))
        with self.assertRaises(ValueError):resume_repair(self.manager,request['action_id'])
        self.assertEqual(self.backend.calls,[])

    def test_already_running_noop_without_attributing_recovery(self):
        request=self.prepare();self.approve(request);self.backend.running['dependency']=True
        action=resume_repair(self.manager,request['action_id'])
        self.assertEqual(action['status'],'no_op');self.assertIsNone(action['verification'])
        self.assertEqual(self.backend.calls,[])

    def test_write_timeout_unknown_never_retried_or_replaced(self):
        request=self.prepare();self.approve(request);self.backend.fail_start=True
        action=resume_repair(self.manager,request['action_id'])
        self.assertEqual(action['status'],'unknown')
        resume_repair(self.new_manager(),request['action_id'])
        reconciled=self.manager.reconcile(request['action_id'])
        self.assertEqual(reconciled['status'],'unknown')
        self.assertIn('unknown',reconciled['receipt']['reconciliation']['attribution'])
        with self.assertRaises(ValueError):self.prepare()
        self.assertEqual(self.backend.calls,[('start','d'*64)])

    def test_crash_before_effect_and_cross_request_unknown_block(self):
        request=self.prepare();self.approve(request)
        # Simulate process death after intent commit but before backend dispatch.
        with self.manager.tx() as db:
            db.execute('UPDATE actions SET status="intent" WHERE id=?',(request['action_id'],))
        resume_repair(self.new_manager(),request['action_id'])
        self.assertEqual(self.backend.calls,[])
        self.manager.reconcile(request['action_id'])
        self.assertEqual(self.manager.view(request['action_id'])['status'],'unknown')
        with self.assertRaises(ValueError):self.prepare()

    def test_crash_after_intent_or_after_external_effect_never_replays(self):
        request=self.prepare();self.approve(request)
        def crash(*args):
            self.backend.calls.append(('start','d'*64));raise KeyboardInterrupt()
        with patch.object(self.backend,'action',side_effect=crash):
            with self.assertRaises(KeyboardInterrupt):resume_repair(self.manager,request['action_id'])
        self.assertEqual(self.new_manager().view(request['action_id'])['status'],'intent')
        resume_repair(self.new_manager(),request['action_id'])
        self.assertEqual(self.backend.calls,[('start','d'*64)])
        self.manager.reconcile(request['action_id'])
        self.assertEqual(self.manager.view(request['action_id'])['status'],'unknown')

    def test_lost_receipt_after_success_and_failed_oracle(self):
        request=self.prepare();self.approve(request)
        with patch.object(self.manager,'record',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):resume_repair(self.manager,request['action_id'])
        self.assertTrue(self.backend.running['dependency'])
        self.assertEqual(self.manager.reconcile(request['action_id'])['status'],'unknown')
        resume_repair(self.new_manager(),request['action_id'])
        self.assertEqual(len(self.backend.calls),1)

    def test_start_returned_but_oracle_fails_not_success(self):
        request=self.prepare();self.approve(request)
        self.oracle.request=lambda *args:(503,{'error':'dependency_unavailable'})
        action=resume_repair(self.manager,request['action_id'])
        self.assertEqual(action['status'],'unverified')
        resume_repair(self.manager,request['action_id']);self.assertEqual(len(self.backend.calls),1)

    def test_persistent_one_start_batch_cap(self):
        request=self.prepare();self.approve(request)
        resume_repair(self.manager,request['action_id'])
        self.state['run_id']='b'*32
        self.backend.running['dependency']=False
        request=self.prepare();self.approve(request)
        self.assertEqual(resume_repair(self.new_manager(),request['action_id'])['status'],'blocked')
        self.assertEqual(len(self.backend.calls),1)

    def test_graph_generates_request_only_after_valid_diagnosis(self):
        result=run_model(tools(True),stub_client(),repair=self.manager,task_id='graph-test')
        self.assertEqual(result['repair']['status'],'pending')
        self.assertEqual(self.backend.calls,[])

    def test_cleanup_covers_fault_rejection_and_postcheck_failure(self):
        from eval.fixtures.lifecycle import Fixture
        for outcome in ['rejected','unverified','early_exit']:
            self.state['status']='fault';self.backend.running['dependency']=False
            fixture=Fixture(self.reg,self.state,self.backend,self.oracle,lambda s:None,clock=self.clock)
            saved={'business_status':outcome}
            saved['cleanup']=cleanup_fixture(fixture)
            self.assertEqual(saved['business_status'],outcome)
            self.assertEqual(saved['cleanup']['cleanup'],'returned')
            self.assertEqual(self.state['status'],'cleaned')
        self.assertTrue(cleanup_fixture(fixture,True)['quarantined'])


if __name__=='__main__':unittest.main()
