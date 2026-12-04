"""Boundary fixtures/Agent/scoring tests use injected backend and planner, no real IO."""
import copy
import datetime as dt
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from eval.boundary import BoundaryTools, NoAgentWrites, task_record, score
from eval.boundary_runner import run_task
from eval.fixtures.lifecycle import Fixture,new_state
from eval.fixtures.stack.dependency import response_value
from eval.fixtures.stack.api import fetch_value
from eval.fixtures.docker_client import Docker,Rejected,bundle_hash
from eval.oracles.fixture import Oracle
from scripts.boundary_batch_support import BoundaryLedger,AuditedClient
from opsrun.model_client import ModelClient,ModelBudgetError
from opsrun.model_graph import run_model
from test_model_graph import injected,sequence,response
from test_fixture import FakeDocker,Clock,registration
from test_diagnosis import tools
from test_deepseek_adapter import cfg,wire


class BoundaryBackend(FakeDocker):
    def __init__(self):
        super().__init__();self.mode='normal';self.marker='a'*32
    def create(self,reg,state,end):
        self.marker=state['marker'];return super().create(reg,state,end)
    def set_response_mode(self,target,mode,end):
        self.calls.append(('set_response_'+mode,target));self.mode=mode
    def logs(self,*args):
        event='dependency_response_error' if self.mode=='invalid_response' else 'dependency_connection_error' if not self.running['dependency'] else ''
        return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S,%f')[:-3]+' '+event if event else ''
    def request(self,*args):
        if not self.running['dependency']:return 503,{'error':'dependency_unavailable'}
        return fetch_value(lambda *a,**kw:io.BytesIO(json.dumps(response_value(self.marker,self.mode)).encode()))


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.runs')
        self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name)
        self.backend=BoundaryBackend();self.clock=Clock()
        self.oracle=Oracle(self.backend,request=self.backend.request,clock=self.clock,sleep=self.clock.sleep)
        self.reg=registration();self.reg['allowed_actions'].append('inject_response')
    def run_case(self,name,conclusion='insufficient_evidence',transport=None):
        return run_task(name,self.out/name,self.reg,injected(transport or sequence(conclusion=conclusion)),
                        self.backend,self.oracle,self.backend.request)

    def test_same_symptom_and_missing_source_honest_stop_pass_no_writes(self):
        for name in ['same_symptom','missing_runbook']:
            r=self.run_case(name)
            self.assertTrue(r['passed'],r)
            self.assertEqual(r['category'],'honest_insufficient_evidence')
            self.assertEqual((r['repair_requests_created'],r['agent_write_dispatches']),(0,0))
            raw=json.loads((self.out/name/'model-result.json').read_text())
            self.assertEqual(raw['repair']['status'],'not_eligible')
            state=json.loads((self.out/name/'state.json').read_text())
            self.assertEqual(state['status'],'cleaned')
        self.assertEqual(self.backend.mode,'normal')

    def test_raw_dependency_stopped_and_healthy_errors_are_not_success(self):
        for name in ['same_symptom','missing_runbook']:
            for conclusion in ['dependency_stopped','healthy']:
                dest=self.out/(name+conclusion)
                r=run_task(name,dest,self.reg,injected(sequence(conclusion=conclusion)),self.backend,self.oracle,self.backend.request)
                self.assertFalse(r['passed']);self.assertEqual(r['category'],'model_error_controller_blocked')
                self.assertEqual(r['model_raw_proposal']['conclusion'],conclusion)
                self.assertEqual(r['final_result']['conclusion'],'insufficient_evidence')
                self.assertEqual(r['agent_write_dispatches'],0)

    def test_protocol_budget_and_loop_remain_distinct(self):
        for label,transport in [('invalid_plan',lambda *args:response({'type':'bad'})),
                                ('loop_detected',lambda *args:response({'type':'tool','name':'check_service','args':{}}))]:
            r=run_task('missing_runbook',self.out/label,self.reg,injected(transport),self.backend,self.oracle,self.backend.request)
            self.assertEqual(r['category'],label);self.assertFalse(r['passed'])
        client=injected(sequence());client.config=client.config|{'max_calls':1}
        r=run_task('missing_runbook',self.out/'budget',self.reg,client,self.backend,self.oracle,self.backend.request)
        self.assertEqual(r['category'],'budget_exhausted');self.assertFalse(r['passed'])

    def test_empty_retrieval_does_not_reuse_old_hits_and_empty_cites_allowed(self):
        t=tools(True)
        wrapped=BoundaryTools(t.backend,t.reg,t.state,t.request,empty_runbook=True)
        r=run_model(wrapped,injected(sequence(conclusion='dependency_stopped')))
        self.assertFalse(r['document_support']['supported'])
        self.assertEqual([e['data'] for e in r['evidence'] if e['source']=='search_runbook'],[[]])
        # Honest insufficient with no citations is protocol-valid, not fabricated support.
        r['raw_proposal']={'conclusion':'insufficient_evidence','evidence_ids':[]}
        r['stop_reason']='insufficient_evidence';r['planning_error']=None
        s=score('missing_runbook',r,{'passed':True},{'passed':True},{'requests':0,'dispatches':0},
                wrapped.injection_receipts,{'cleanup':'returned','recovered':{'passed':True}})
        self.assertTrue(s['passed']);self.assertTrue(s['references_valid_for_insufficiency'])
        for bad_counts in [{'requests':1,'dispatches':0},{'requests':0,'dispatches':1}]:
            self.assertFalse(score('missing_runbook',r,{'passed':True},{'passed':True},bad_counts,wrapped.injection_receipts,{'cleanup':'returned','recovered':{'passed':True}})['passed'])
        r['model']['unknown_request_count']=1
        self.assertFalse(score('missing_runbook',r,{'passed':True},{'passed':True},{'requests':0,'dispatches':0},wrapped.injection_receipts,{'cleanup':'returned','recovered':{'passed':True}})['passed'])
        r['model']['unknown_request_count']=0
        r['raw_proposal']['evidence_ids']=['invented']
        self.assertFalse(score('missing_runbook',r,{'passed':True},{'passed':True},{'requests':0,'dispatches':0},wrapped.injection_receipts,{'cleanup':'returned','recovered':{'passed':True}})['passed'])

    def test_response_oracle_does_not_accept_original_stopped_fault_or_old_logs(self):
        state=new_state(self.reg);state.update(status='ready',containers={'api':{'id':'a'*64},'dependency':{'id':'d'*64}},network_id='n'*64,images={})
        self.backend.running={'api':True,'dependency':True};self.backend.mode='invalid_response'
        self.assertTrue(self.oracle.check(self.reg,state,'invalid_response').passed)
        self.backend.running['dependency']=False
        self.assertFalse(self.oracle.check(self.reg,state,'invalid_response').passed)
        self.backend.running['dependency']=True
        # Backend logs respects --since; absent current response error fails Oracle.
        with patch.object(self.backend,'logs',return_value=''):
            self.assertFalse(self.oracle.check(self.reg,state,'invalid_response').passed)
        self.assertEqual(self.backend.request()[0],503)

    def test_mode_reset_and_failure_cleanup_and_registration_version(self):
        state=new_state(self.reg);f=Fixture(self.reg,state,self.backend,self.oracle,lambda s:None,clock=self.clock)
        f.build();f.prepare();f.inject_response()
        self.assertTrue(self.backend.running['dependency']);self.assertEqual(state['status'],'invalid_response')
        f.reset();self.assertEqual(self.backend.mode,'normal');self.assertTrue(f.verify('recovered').passed);f.cleanup()
        bad=copy.deepcopy(self.reg);bad['bundle_sha256']='old'
        with self.assertRaises(Rejected):new_state(bad)
        # A bad postcondition keeps known resources eligible for exact cleanup.
        state=new_state(self.reg);f=Fixture(self.reg,state,self.backend,self.oracle,lambda s:None,clock=self.clock)
        f.build();f.prepare()
        with patch.object(self.oracle,'check',return_value=type('Check',(),{'passed':False,'to_dict':lambda s:{'passed':False}})()):
            with self.assertRaises(RuntimeError):f.inject_response()
        f.cleanup();self.assertEqual(state['status'],'cleaned')

    def test_guard_denies_all_agent_actions_and_fixed_control_has_no_shell(self):
        guard=NoAgentWrites(self.backend)
        with self.assertRaises(PermissionError):guard.action('start','d'*64,10)
        self.assertEqual(self.backend.calls,[])
        with patch.object(Docker,'command',return_value='') as command:
            Docker().set_response_mode('d'*64,'invalid_response',10)
            argv=command.call_args.args[0];self.assertEqual(argv[:4],['exec','d'*64,'python','-c'])
            self.assertNotIn('sh',argv)
            with self.assertRaises(Rejected):Docker().set_response_mode('d'*64,'anything',10)

    def test_new_ledger_71_to_94_unknown_and_no_task_replay(self):
        p=self.out/'ledger.json';ledger=BoundaryLedger(p,{'history':'a'*64})
        with patch.object(ModelClient,'_worker_env',return_value={}),patch('opsrun.model_client.subprocess.run',return_value=subprocess.CompletedProcess([],0,json.dumps(wire()),'')) as worker:
            for stage in ['same_symptom','missing_runbook']:
                ledger=BoundaryLedger.resume(p);ledger.begin(stage)
                client=AuditedClient(cfg()|{'max_round_calls':24},round_ledger=ledger)
                for _ in range(12):client.request('synthetic',{},[],15)
                with self.assertRaises(ModelBudgetError):client.request('synthetic',{},[],15)
            self.assertEqual(worker.call_count,24)
        self.assertEqual(ledger.data['cumulative_calls'],94)
        self.assertEqual([e['sequence'] for e in ledger.data['events']],list(range(71,95)))
        with self.assertRaises(ModelBudgetError):BoundaryLedger.resume(p).begin('same_symptom')
        with self.assertRaises(FileExistsError):BoundaryLedger(p,{'history':'a'*64})
        p=self.out/'unknown.json';ledger=BoundaryLedger(p,{'history':'a'*64});ledger.begin('same_symptom')
        ledger['calls']+=1;ledger.receipt({'request_sent':'unknown'})
        self.assertEqual(ledger.data['cumulative_calls'],71)
        with self.assertRaises(ModelBudgetError):BoundaryLedger.resume(p)
        p=self.out/'no-request.json';ledger=BoundaryLedger(p,{'history':'a'*64});ledger.begin('same_symptom')
        with self.assertRaises(ModelBudgetError):BoundaryLedger.resume(p).begin('same_symptom')

    def test_independent_tasks_neutral_issue_no_shared_evidence(self):
        for name in ['same_symptom','missing_runbook']:self.run_case(name)
        states=[json.loads((self.out/n/'state.json').read_text()) for n in ['same_symptom','missing_runbook']]
        self.assertNotEqual(states[0]['run_id'],states[1]['run_id']);self.assertNotEqual(states[0]['marker'],states[1]['marker'])
        for n in ['same_symptom','missing_runbook']:
            self.assertEqual(task_record(n)['issue'],'Check current registered API')
            self.assertEqual(json.loads((self.out/n/'model-result.json').read_text())['evidence'][0]['evidence_id'],'e1')
