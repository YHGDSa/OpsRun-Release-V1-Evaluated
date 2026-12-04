import unittest
import json
import datetime as dt
from unittest.mock import patch
from opsrun.tools import Tools
from opsrun.diagnose import run

class Backend:
    def __init__(self, fault=False):
        self.fault, self.calls = fault, 0
    def validate(self, *args):
        self.calls += 1
        return {'api': {'running': True}, 'dependency': {'running': not self.fault}}
    def logs(self, *args):
        stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S,%f')[:-3]
        return stamp + ' dependency_connection_error' if self.fault else ''

def tools(fault=False, budget=12):
    backend = Backend(fault)
    def request(*args):
        return (503, {'error': 'dependency_unavailable'}) if fault else (200, {
            'source': 'api', 'dependency': {'source': 'dependency', 'marker': 'private-value'}})
    return Tools(backend, {'port': 18765}, {'containers': {'api': {'id': 'controller-private'}}}, request, budget)

class DiagnosisTests(unittest.TestCase):
    def test_runbook_support_requires_exact_complete_relevant_clauses(self):
        for mode in ['rules', 'graph']:
            for fault in [False, True]:
                for replacement in [[], [{'text': 'Parking policy only'}]]:
                    with self.subTest(mode=mode, fault=fault, replacement=replacement):
                        t = tools(fault)
                        dispatch = t.dispatch
                        def replaced(name, args):
                            return replacement if name == 'search_runbook' else dispatch(name, args)
                        with patch.object(t, 'dispatch', replaced):
                            r = run(t, mode)
                        self.assertEqual(r['conclusion'], 'insufficient_evidence')
                        self.assertTrue(r['citation_ids_legal'])
                        self.assertEqual(r['observation_conclusion'],
                                         'dependency_stopped' if fault else 'healthy')
                        self.assertFalse(r['content_rule_supported'])
                        self.assertFalse(r['document_support']['supported'])
                r = run(tools(fault), mode)
                self.assertTrue(r['document_support']['supported'])
                self.assertTrue(r['content_rule_supported'])

    def test_forged_or_partial_runbook_slices_do_not_support_fault(self):
        for mode in ['rules', 'graph']:
            for corrupt in ['text', 'offset', 'version', 'missing_clause']:
                with self.subTest(mode=mode, corrupt=corrupt):
                    t = tools(True)
                    dispatch = t.dispatch
                    def replaced(name, args):
                        hits = dispatch(name, args)
                        if name != 'search_runbook':
                            return hits
                        if corrupt == 'missing_clause':
                            return hits[:1]
                        for h in hits:
                            if corrupt == 'text': h['text'] = 'Unrelated text'
                            if corrupt == 'offset': h['char_start'] = -1
                            if corrupt == 'version': h['version'] = 'wrong'
                        return hits
                    with patch.object(t, 'dispatch', replaced):
                        r = run(t, mode)
                    self.assertFalse(r['content_rule_supported'])
                    self.assertEqual(r['conclusion'], 'insufficient_evidence')

    def test_malformed_plans_and_planner_exceptions_preserve_results(self):
        malformed = [None, [], 'healthy', {}, {'conclusion': [], 'evidence_ids': []},
                     {'conclusion': 'unknown', 'evidence_ids': []},
                     {'conclusion': 'healthy', 'evidence_ids': 'e1'},
                     {'conclusion': 'healthy', 'evidence_ids': [{}]},
                     {'conclusion': 'healthy', 'evidence_ids': [None]}]
        for mode in ['rules', 'graph']:
            for value in malformed:
                with self.subTest(mode=mode, value=value):
                    class Planner:
                        def propose(self, *args): return value
                    r = run(tools(), mode, planner=Planner())
                    self.assertEqual(r['stop_reason'], 'invalid_plan')
                    self.assertEqual(r['conclusion'], 'insufficient_evidence')
                    self.assertEqual(len(r['evidence']), 7)
                    self.assertEqual(len(r['trace']), 7)
                    json.dumps(r)
            class Exploding:
                def propose(self, *args): raise RuntimeError('private planner details')
            r = run(tools(), mode, planner=Exploding())
            self.assertEqual(r['stop_reason'], 'planning_error')
            self.assertFalse(r['content_rule_supported'])
            self.assertEqual(len(r['evidence']), 7)
            self.assertNotIn('private planner details', json.dumps(r))

    def test_both_modes_both_scenarios(self):
        for mode in ['rules', 'graph']:
            for fault in [False, True]:
                result = run(tools(fault), mode)
                self.assertEqual(result['conclusion'], 'dependency_stopped' if fault else 'healthy')
                self.assertNotIn('private-value', str(result))
                self.assertNotIn('controller-private', str(result))
                self.assertFalse(result['model_called'])
    def test_validation_prevents_dispatch(self):
        t = tools()
        for name, args in [('reset', {}), ('inspect_service', {'service': 'other'}),
                           ('check_service', {'url': 'http://outside'})]:
            self.assertFalse(t.call(name, args)['ok'])
        self.assertEqual(t.backend.calls, 0)
    def test_missing_and_contradictory(self):
        t = tools(True)
        t.backend.logs = lambda *args: ''
        self.assertEqual(run(t)['conclusion'], 'insufficient_evidence')
        t = tools(True)
        t.backend.validate = lambda *a: {'api': {'running': True}, 'dependency': {'running': True}}
        self.assertEqual(run(t)['conclusion'], 'insufficient_evidence')
    def test_budget_and_failure_stop(self):
        for mode in ['rules', 'graph']:
            result = run(tools(budget=1), mode)
            self.assertEqual(result['stop_reason'], 'budget_exhausted')
            t = tools()
            def fail(*a):
                raise TimeoutError('private contents')
            t.backend.validate = fail
            result = run(t, mode)
            self.assertEqual(result['conclusion'], 'insufficient_evidence')
            self.assertLessEqual(result['tool_calls'], 12)
            self.assertNotIn('private contents', str(result))
    def test_illegal_and_unsupported_citations(self):
        class Planner:
            def propose(self, *args):
                return {'conclusion': 'healthy', 'evidence_ids': ['outside']}
        r = run(tools(), planner=Planner())
        self.assertFalse(r['citation_ids_legal'])
        self.assertEqual(r['conclusion'], 'insufficient_evidence')
        class Unsupported:
            def propose(self, *args):
                return {'conclusion': 'dependency_stopped', 'evidence_ids': ['e1']}
        r = run(tools(), planner=Unsupported())
        self.assertTrue(r['citation_ids_legal'])
        self.assertFalse(r['content_rule_supported'])

if __name__ == '__main__':
    unittest.main()
