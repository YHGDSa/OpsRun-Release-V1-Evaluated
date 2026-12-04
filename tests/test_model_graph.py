import copy
import datetime as dt
import json
import subprocess
import unittest
from unittest.mock import patch
from test_diagnosis import tools
from opsrun.diagnose import run, finish
from opsrun.model_client import ModelClient, stub_client
from opsrun.model_graph import run_model


def response(decision, **extra):
    return {'choices': [{'message': {'content': json.dumps(decision)}}], **extra}


def sequence(order=None, conclusion=None):
    calls = order or [('get_logs', {'service': 'api'}), ('inspect_service', {'service': 'api'}),
                     ('check_service', {}), ('search_runbook', {'query': 'Healthy dependency stopped connection Recovery'}),
                     ('inspect_service', {'service': 'dependency'}), ('check_service', {}),
                     ('inspect_service', {'service': 'dependency'})]
    index = 0
    def transport(body, timeout):
        nonlocal index
        obs = json.loads(body['messages'][-1]['content'])['observations']
        if index < len(calls):
            name, args = calls[index]; index += 1
            return response({'type': 'tool', 'name': name, 'args': args})
        final = conclusion or ('dependency_stopped' if any(e['source'] == 'check_service' and
                    e['data']['http_status'] == 503 for e in obs) else 'healthy')
        return response({'type': 'diagnosis', 'proposal': {'conclusion': final,
                        'evidence_ids': [e['evidence_id'] for e in obs]}})
    return transport


def injected(transport):
    cfg = stub_client().config
    return ModelClient(cfg, transport)


def real_config():
    return stub_client().config | {'endpoint': 'https://api.deepseek.com/chat/completions',
        'model': 'deepseek-flash', 'authorized': True, 'synthetic_data_approved': True,
        'provider_hard_limits_verified': False, 'byte_token_bound_verified': False,
        'api_key_file': '/home/siencloud/.config/opsrun/deepseek-api-key',
        'app_side_stop_controls': True, 'max_input_bytes': 16384, 'max_round_calls': 24,
        'task_seconds': 90}


class ModelGraphTests(unittest.TestCase):
    def test_legal_orders_both_scenarios(self):
        for fault in [False, True]:
            for client in [stub_client(), injected(sequence())]:
                r = run_model(tools(fault), client)
                self.assertEqual(r['conclusion'], 'dependency_stopped' if fault else 'healthy')
                self.assertEqual(r['mode'], 'stub')
                self.assertFalse(r['model_called'])
                self.assertEqual(r['model']['request_attempts'], 8)
                self.assertEqual(r['model']['actual_request_count'], 0)
                self.assertNotIn('private-value', json.dumps(r))
                self.assertNotIn('controller-private', json.dumps(r))
                self.assertEqual(r['validation']['missing'], [])

    def test_raw_error_retained_when_final_rejected(self):
        r = run_model(tools(True), injected(sequence(conclusion='healthy')))
        self.assertEqual(r['raw_proposal']['conclusion'], 'healthy')
        self.assertEqual(r['final_result']['conclusion'], 'insufficient_evidence')
        self.assertFalse(r['validation']['content_rule_supported'])

    def test_missing_unrelated_partial_and_contradictory_evidence(self):
        for kind in ['unrelated', 'partial', 'contradiction', 'insufficient']:
            t = tools(True)
            dispatch = t.dispatch
            def replaced(name, args):
                data = dispatch(name, args)
                if name == 'search_runbook':
                    if kind == 'unrelated': return [{'text': 'parking'}]
                    if kind == 'partial': return data[:1]
                    if kind == 'insufficient': return []
                if kind == 'contradiction' and name == 'inspect_service' and args['service'] == 'dependency':
                    data['running'] = len(t.evidence) > 5
                return data
            with patch.object(t, 'dispatch', replaced):
                r = run_model(t, injected(sequence()))
            self.assertEqual(r['conclusion'], 'insufficient_evidence')
            self.assertFalse(r['validation']['content_rule_supported'])

    def test_invalid_tool_decisions_never_dispatch(self):
        decisions = [None, [], {'type': 'other'}, {'type': 'tool', 'name': 'reset', 'args': {}},
                     {'type': 'tool', 'name': 'inspect_service', 'args': {'service': 'NAS'}},
                     {'type': 'tool', 'name': 'check_service', 'args': {'url': 'http://outside'}}]
        for decision in decisions:
            t = tools()
            r = run_model(t, injected(lambda *a: response(decision)))
            self.assertNotEqual(r['stop_reason'], 'completed')
            self.assertEqual(t.backend.calls, 0)

    def test_format_request_failure_loop_and_budget(self):
        def fail(*a): raise RuntimeError('private request contents')
        transports = [fail, lambda *a: {'choices': [{'message': {'content': 'not json'}}]},
                      lambda *a: response({'type': 'tool', 'name': 'check_service', 'args': {}})]
        for trans, stop in zip(transports, ['planning_error', 'planning_error', 'loop_detected']):
            r = run_model(tools(), injected(trans))
            self.assertEqual(r['stop_reason'], stop)
            self.assertNotIn('private request contents', json.dumps(r))
        t = tools(budget=1)
        client = injected(sequence())
        r = run_model(t, client)
        self.assertEqual(r['stop_reason'], 'budget_exhausted')
        self.assertEqual(len(client.records), 1)
        client = injected(sequence()); client.config['max_calls'] = 1
        self.assertEqual(run_model(tools(), client)['stop_reason'], 'budget_exhausted')

    def test_stop_priority_and_no_unnecessary_planner_in_both_legacy_modes(self):
        class Exploding:
            calls = 0
            def propose(self, *a):
                self.calls += 1
                raise RuntimeError('must not be requested')
        for mode in ['rules', 'graph']:
            for kind in ['budget', 'tool']:
                t, planner = tools(budget=1 if kind == 'budget' else 12), Exploding()
                if kind == 'tool':
                    def fail(*a): raise RuntimeError('private tool error')
                    t.backend.validate = fail
                r = run(t, mode, planner=planner)
                self.assertEqual(r['stop_reason'], 'budget_exhausted' if kind == 'budget' else 'tool_error')
                self.assertEqual(planner.calls, 0)
            for reason in ['budget_exhausted', 'tool_error']:
                t = tools()
                class ConcurrentFailure:
                    def propose(self, *a):
                        t.stop(reason)
                        raise RuntimeError('secondary failure')
                r = run(t, mode, planner=ConcurrentFailure())
                self.assertEqual(r['stop_reason'], reason)
                self.assertEqual(r['planning_error'], 'planning_error')

    def test_old_logs_cannot_support_current_fault_and_window_is_bounded(self):
        t = tools(True)
        captured = []
        def logs(target, since, end):
            captured.append(float(since))
            old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=2)
            return old.strftime('%Y-%m-%d %H:%M:%S,%f')[:-3] + ' dependency_connection_error'
        t.backend.logs = logs
        r = run_model(t, injected(sequence()))
        self.assertEqual(r['conclusion'], 'insufficient_evidence')
        log = next(e['data'] for e in r['evidence'] if e['source'] == 'get_logs')
        self.assertTrue(log['events']); self.assertFalse(log['current_events'])
        self.assertEqual(len(captured), 1)
        self.assertLess(abs(dt.datetime.now(dt.timezone.utc).timestamp()-captured[0]-300), 10)

    def test_no_real_configuration_fallback(self):
        with self.assertRaises(ValueError): ModelClient({})
        with self.assertRaises(ValueError): run_model(tools(), None)

    def test_real_worker_metadata_timeout_and_usage_not_model_self_report(self):
        cfg = real_config()
        wire = response({'type': 'diagnosis', 'proposal': {'conclusion': 'insufficient_evidence',
                         'evidence_ids': []}}, model='returned-version', usage={'total_tokens': 7})
        wire['_request_sent'] = True
        wire['choices'][0]['finish_reason'] = 'stop'
        with patch('opsrun.model_client.ModelClient._worker_env', return_value={'OPSRUN_API_KEY': 'injected-not-a-key'}):
            client = ModelClient(cfg)
            with patch('opsrun.model_client.subprocess.run', return_value=subprocess.CompletedProcess([], 0, json.dumps(wire), '')):
                client.request('issue', {}, [], 10)
            m = client.metadata()
            self.assertTrue(m['model_called'])
            self.assertEqual(m['requests'][0]['response_model'], 'returned-version')
            self.assertEqual(m['requests'][0]['usage'], {'total_tokens': 7})
            with patch('opsrun.model_client.subprocess.run', side_effect=subprocess.TimeoutExpired('worker', 1)):
                with self.assertRaises(subprocess.TimeoutExpired): client.request('issue', {}, [], 10)
            self.assertEqual(client.metadata()['unknown_request_count'], 1)
            self.assertNotIn('injected-not-a-key', json.dumps(client.metadata()))


if __name__ == '__main__': unittest.main()
