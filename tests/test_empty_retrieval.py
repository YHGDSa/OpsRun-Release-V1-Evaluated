import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from opsrun.diagnose import retrieval_progress
from opsrun.model_graph import run_model
from opsrun.repair import Repair
from eval.boundary import score,repair_counts
from scripts.empty_retrieval_replay import replay
from test_diagnosis import tools
from test_model_graph import injected,sequence

ROOT=Path(__file__).resolve().parents[1]
PREVIOUS=ROOT/'.runs/OPSRUN-BOUNDARY-EVAL-20261203-01/real/remote-evidence'
ORDER=[('inspect_service',{'service':'api'}),('inspect_service',{'service':'dependency'}),
       ('check_service',{}),('inspect_service',{'service':'dependency'}),('check_service',{}),
       ('get_logs',{'service':'api'}),('search_runbook',{'query':'Healthy dependency stopped connection Recovery'}),
       ('search_runbook',{'query':'Healthy Dependency stopped Other connection failures Recovery prerequisites'})]


class EmptyRetrievalTests(unittest.TestCase):
    def test_saved_failure_still_loops_and_same_symptom_success_survives(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'.runs') as d:
            manager=Repair(Path(d)/'repair.sqlite',None,{}, {},None)
            record=json.loads((PREVIOUS/'missing_runbook/model-result.json').read_text(encoding='utf-8'))
            r,bodies=replay(record,manager)
            self.assertEqual((r['stop_reason'],r['raw_proposal'],r['tool_calls'],len(bodies)),('loop_detected',None,10,11))
            self.assertEqual(repair_counts(Path(d)/'repair.sqlite'),{'requests':0,'dispatches':0})
            last=json.loads(bodies[-1]['messages'][1]['content'])['task_contract']['progress']
            self.assertEqual(last['missing_observations'],{})
            self.assertEqual(last['runbook_retrieval']['status'],'all_empty')
            self.assertEqual(last['runbook_retrieval']['empty_results'],4)
            self.assertEqual(last['runbook_retrieval']['clause_support'],'not_obtained')
            self.assertLessEqual(max(len(json.dumps(b).encode()) for b in bodies),16384)
            r,_=replay(json.loads((PREVIOUS/'same_symptom/model-result.json').read_text(encoding='utf-8')),manager)
            self.assertEqual(r['raw_proposal']['conclusion'],'insufficient_evidence')
            self.assertEqual(r['stop_reason'],'insufficient_evidence')

    def test_two_empty_searches_then_injected_honest_proposal_scored(self):
        t=tools(False);dispatch=t.dispatch
        t.dispatch=lambda name,args: [] if name=='search_runbook' else dispatch(name,args)
        r=run_model(t,injected(sequence(ORDER,'insufficient_evidence')))
        self.assertEqual(r['stop_reason'],'insufficient_evidence')
        self.assertEqual(r['raw_proposal']['conclusion'],'insufficient_evidence')
        s=score('missing_runbook',r,{'passed':True},{'passed':True},{'requests':0,'dispatches':0},
                [{'returned':[]},{'returned':[]}],{'cleanup':'returned','recovered':{'passed':True}})
        self.assertTrue(s['passed'])

    def test_first_empty_then_valid_document_allows_healthy_and_stopped(self):
        for fault,conclusion in [(False,'healthy'),(True,'dependency_stopped')]:
            t=tools(fault);dispatch=t.dispatch;searches=0
            def replaced(name,args):
                nonlocal searches
                if name=='search_runbook':
                    searches+=1
                    if searches==1:return []
                return dispatch(name,args)
            t.dispatch=replaced
            r=run_model(t,injected(sequence(ORDER,conclusion)))
            self.assertEqual(r['conclusion'],conclusion)
            self.assertTrue(r['content_rule_supported'])
            progress=retrieval_progress(r['evidence'])
            self.assertEqual(progress['status'],'hits_returned')
            self.assertEqual(progress['clause_support'],'requires_validation')

    def test_nonempty_irrelevant_partial_or_forged_hits_do_not_become_support(self):
        for kind in ['irrelevant','partial','forged']:
            t=tools(True);dispatch=t.dispatch
            def replaced(name,args):
                data=dispatch(name,args)
                if name!='search_runbook':return data
                if kind=='irrelevant':return [{'text':'parking policy'}]
                if kind=='partial':return data[:1]
                return [h|{'version':'forged'} for h in data]
            t.dispatch=replaced
            r=run_model(t,injected(sequence(ORDER,'dependency_stopped')))
            self.assertFalse(r['content_rule_supported'])
            self.assertEqual(r['conclusion'],'insufficient_evidence')
            self.assertEqual(retrieval_progress(r['evidence'])['clause_support'],'requires_validation')

    def test_progress_uses_only_results_and_never_forces_first_empty_stop(self):
        self.assertEqual(retrieval_progress([])['status'],'not_searched')
        obs=[{'source':'search_runbook','data':[]}]
        p=retrieval_progress(obs)
        self.assertEqual(p['different_query_allowance_after_empty'],1)
        self.assertEqual(retrieval_progress(obs*2)['different_query_allowance_after_empty'],0)
        obs.append({'source':'search_runbook','data':[{'text':'untrusted'}]})
        self.assertEqual(retrieval_progress(obs)['consecutive_empty'],0)
