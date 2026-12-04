"""Contract visibility and validator agreement; injected clients only."""
import json
import unittest
from opsrun.model_graph import run_model
from test_diagnosis import tools
from test_model_graph import injected, response, sequence


class EvidenceContractTests(unittest.TestCase):
    def test_premature_healthy_proposals_keep_raw_and_are_rejected(self):
        base = [('inspect_service', {'service': 'api'}),
                ('inspect_service', {'service': 'dependency'}), ('check_service', {}),
                ('search_runbook', {'query': 'Healthy dependency stopped connection Recovery'})]
        for calls, missing in [(base, {'inspect_service:dependency:2', 'check_service:business:2', 'get_logs:api:1'}),
                               (base + [('inspect_service', {'service': 'dependency'}), ('check_service', {})],
                                {'get_logs:api:1'})]:
            with self.subTest(calls=len(calls)):
                r = run_model(tools(), injected(sequence(calls, 'healthy')))
                self.assertEqual(r['raw_proposal']['conclusion'], 'healthy')
                self.assertEqual(r['final_result']['conclusion'], 'insufficient_evidence')
                self.assertEqual(set(r['validation']['missing']), missing)
                self.assertFalse(r['validation']['content_rule_supported'])

    def test_actual_request_discloses_minimum_requirements_without_private_data(self):
        requests = []
        underlying = sequence()
        def capture(body, timeout):
            requests.append(json.loads(json.dumps(body)))
            return underlying(body, timeout)
        r = run_model(tools(), injected(capture))
        self.assertEqual(r['conclusion'], 'healthy')
        for body in requests:
            context = json.loads(body['messages'][-1]['content'])
            self.assertEqual(set(context), {'issue', 'tools', 'task_contract', 'observations'})
            contract = context['task_contract']
            actual = {(x['source'], x['target']): x['count'] for x in contract['minimum_successful_observations']}
            self.assertEqual(actual, {('inspect_service','api'):1, ('inspect_service','dependency'):2,
                ('check_service','business'):2, ('get_logs','api'):1, ('search_runbook','runbook-v1'):1})
            self.assertIn('any tool order', contract['order'])
            self.assertIn('events=[]', contract['healthy'])
            self.assertIn('missing/failed logs', contract['healthy'])
            self.assertIn('current_events', contract['dependency_stopped'])
            self.assertIn('30 seconds', contract['dependency_stopped'])
            self.assertIn('insufficient_evidence', contract['submission'])
            for forbidden in ['private-value', 'controller-private', 'registration', 'fixture state']:
                self.assertNotIn(forbidden, json.dumps(context))

    def test_valid_orders_and_successfully_empty_healthy_logs(self):
        orders = [
            [('get_logs',{'service':'api'}), ('inspect_service',{'service':'api'}),
             ('check_service',{}), ('search_runbook',{'query':'Healthy dependency stopped connection Recovery'}),
             ('inspect_service',{'service':'dependency'}), ('check_service',{}),
             ('inspect_service',{'service':'dependency'})],
            [('inspect_service',{'service':'dependency'}), ('inspect_service',{'service':'dependency'}),
             ('search_runbook',{'query':'Healthy dependency stopped connection Recovery'}),
             ('get_logs',{'service':'api'}), ('check_service',{}), ('inspect_service',{'service':'api'}),
             ('check_service',{})]]
        for fault in [False,True]:
            for order in orders:
                with self.subTest(fault=fault, first=order[0]):
                    r = run_model(tools(fault), injected(sequence(order)))
                    self.assertEqual(r['conclusion'], 'dependency_stopped' if fault else 'healthy')
                    self.assertTrue(r['validation']['document_support']['supported'])
                    self.assertEqual(r['validation']['missing'], [])
                    if not fault:
                        logs = [e for e in r['evidence'] if e['source']=='get_logs']
                        self.assertEqual(logs[0]['data']['events'], [])


if __name__ == '__main__': unittest.main()
