"""Check the serialized model contract with offline worker and tool backends."""
import datetime as dt
import json
import subprocess
import unittest
from unittest.mock import patch

from opsrun.model_client import ModelClient
from opsrun.model_graph import run_model
from test_deepseek_adapter import cfg
from test_diagnosis import tools
from test_model_graph import injected, response, sequence


def capture_worker_requests(toolset, reply):
    requests = []

    def worker(*args, **kwargs):
        payload = json.loads(kwargs['input'])
        body = payload['body']
        requests.append(body)
        result = reply(body, payload['timeout'])
        result['choices'][0]['finish_reason'] = 'stop'
        result['_request_sent'] = False
        return subprocess.CompletedProcess(args[0], 0, json.dumps(result), '')

    with patch.object(ModelClient, '_worker_env', return_value={}), \
         patch('opsrun.model_client.subprocess.run', side_effect=worker):
        result = run_model(toolset, ModelClient(cfg()))
    return requests, result


class PromptLintTests(unittest.TestCase):
    def test_full_worker_request_and_serialized_examples(self):
        requests, result = capture_worker_requests(tools(), sequence())
        self.assertEqual(result['stop_reason'], 'completed')
        body = requests[-1]
        self.assertEqual(body['response_format'], {'type': 'json_object'})
        system, user = body['messages']
        self.assertEqual((system['role'], user['role']), ('system', 'user'))
        self.assertTrue(all('json_object' not in message['content'] for message in body['messages']))
        _, examples_text = system['content'].split('\nExamples:\n')
        examples = [json.loads(line) for line in examples_text.splitlines()]
        self.assertEqual([ex['type'] for ex in examples], ['tool', 'diagnosis'])
        for example in examples:
            # Inject just the example, then stop a tool sequence with a valid diagnosis.
            decisions = iter([example, examples[-1]])
            t = tools()
            replay = run_model(t, injected(lambda *_: response(next(decisions))))
            self.assertEqual(replay['stop_reason'], 'insufficient_evidence')
            self.assertTrue(replay['validation']['structure_valid'])
            self.assertFalse(replay['validation']['rejected_tool'])
            self.assertEqual(len(t.trace), int(example['type'] == 'tool'))
            self.assertEqual(replay['raw_decisions'][0], example)
        tool, diagnosis = examples
        invalid = [
            [tool, diagnosis], tool | {'proposal': diagnosis['proposal']},
            {'type': 'tool', 'name': tool['name']}, tool | {'args': []},
            diagnosis | {'proposal': diagnosis['proposal'] | {'extra': True}},
            diagnosis | {'proposal': {'conclusion': 'healthy', 'evidence_ids': ['']}},
        ]
        for decision in invalid:
            with self.subTest(decision=decision):
                t = tools()
                replay = run_model(t, injected(lambda *_: response(decision)))
                self.assertEqual(replay['stop_reason'], 'invalid_plan')
                self.assertEqual(t.trace, [])

    def test_serialized_tool_schemas_match_argument_validation(self):
        requests, _ = capture_worker_requests(tools(), sequence())
        schemas = json.loads(requests[0]['messages'][1]['content'])['tools']
        service = {'service': {'type': 'string', 'enum': ['api', 'dependency']}}
        properties = {'inspect_service': service, 'get_logs': service, 'check_service': {},
                      'search_runbook': {'query': {'type': 'string', 'minLength': 1, 'maxLength': 200}}}
        self.assertEqual(set(schemas), set(properties))
        for name, fields in properties.items():
            self.assertEqual(schemas[name], {'type': 'object', 'properties': fields,
                             'required': list(fields), 'additionalProperties': False})
            t = tools()
            good = [{}]
            bad = [None, [], {'type': 'object', 'properties': {}, 'required': []}]
            if 'service' in fields:
                good = [{'service': value} for value in service['service']['enum']]
                bad += [{}, {'service': ['api', 'dependency']}, {'service': 'outside'}, {'service': True}]
            if 'query' in fields:
                good = [{'query': 'a'}, {'query': '查' * 200}]
                bad += [{}, {'query': ''}, {'query': '查' * 201}, {'query': 1}]
            bad.append(good[0] | {'extra': True})
            with patch.object(t, 'dispatch', return_value={}) as dispatch:
                for args in bad:
                    self.assertEqual(t.call(name, args)['error'], 'invalid_tool_or_parameters', (name, args))
                dispatch.assert_not_called()
                self.assertEqual(t.trace, [])
                for args in good:
                    self.assertTrue(t.call(name, args)['ok'], (name, args))
                self.assertEqual(dispatch.call_count, len(good))

    def test_original_failures_have_no_extra_dispatch(self):
        cases = [
            (False, '{"type":"tool","name":"inspect_service","args":{"service":["api","dependency"]}}',
             ['api', 'dependency'], 'invalid_tool_or_parameters'),
            (True, '{"type":"json_object","args":{"service":["dependency","api"]},"name":"inspect_service"}',
             ['api'], 'invalid_plan'),
        ]
        for fault, rejected, prior_services, stop in cases:
            contents = iter([json.dumps({'type': 'tool', 'name': 'inspect_service', 'args': {'service': service}})
                             for service in prior_services] + [rejected])
            t = tools(fault)
            replay = run_model(t, injected(lambda *_: {'choices': [{'message': {'content': next(contents)}}]}))
            self.assertEqual(replay['stop_reason'], stop)
            self.assertIsNone(replay['raw_proposal'])
            self.assertEqual(replay['raw_decisions'][-1], json.loads(rejected))
            self.assertEqual(replay['model']['requests'][-1]['raw_content'], rejected)
            self.assertEqual(len(replay['model']['requests']), len(prior_services) + 1)
            self.assertEqual(len(t.trace), len(prior_services))
            self.assertEqual(t.backend.calls, len(prior_services))

    def test_healthy_fifth_decision_after_recorded_tool_prefix(self):
        order = [('inspect_service', {'service': 'api'}), ('inspect_service', {'service': 'dependency'}),
                 ('check_service', {}), ('inspect_service', {'service': 'dependency'}),
                 ('check_service', {}), ('get_logs', {'service': 'api'}),
                 ('search_runbook', {'query': 'Healthy dependency stopped connection Recovery'})]
        raw_bad_decision = '{"type":"json_object"}'
        for reject_fifth in (True, False):
            with self.subTest(reject_fifth=reject_fifth):
                next_decision = sequence(order)

                def reply(body, timeout):
                    observations = json.loads(body['messages'][1]['content'])['observations']
                    if reject_fifth and len(observations) == 4:
                        return {'choices': [{'message': {'content': raw_bad_decision}}]}
                    return next_decision(body, timeout)

                requests, result = capture_worker_requests(tools(), reply)
                fifth = requests[4]
                observations = json.loads(fifth['messages'][1]['content'])['observations']
                self.assertEqual(len(observations), 4)
                self.assertEqual(fifth['response_format'], {'type': 'json_object'})
                self.assertTrue(all('json_object' not in msg['content'] for msg in fifth['messages']))
                if reject_fifth:
                    self.assertEqual(result['stop_reason'], 'invalid_plan')
                    self.assertEqual(result['model']['requests'][-1]['raw_content'], raw_bad_decision)
                    self.assertIsNone(result['raw_proposal'])
                else:
                    self.assertEqual(result['stop_reason'], 'completed')
                    self.assertEqual(result['raw_proposal']['conclusion'], 'healthy')
                    self.assertTrue(result['validation']['content_rule_supported'])
                self.assertEqual(result['tool_calls'], 4 if reject_fifth else 7)
                self.assertEqual(len(requests), 5 if reject_fifth else 8)
                self.assertLessEqual(max(len(json.dumps(body).encode()) for body in requests), 16384)

    def test_full_observations_fit_production_byte_cap(self):
        fault_order = [('inspect_service', {'service': 'dependency'}), ('check_service', {}),
                       ('inspect_service', {'service': 'dependency'}),
                       ('search_runbook', {'query': 'Healthy dependency stopped connection Recovery'}),
                       ('get_logs', {'service': 'api'}), ('check_service', {}),
                       ('inspect_service', {'service': 'api'})]
        for fault, order in [(False, None), (True, fault_order)]:
            with self.subTest(fault=fault):
                t = tools(fault)
                if fault:
                    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S,%f')[:-3]
                    t.backend.logs = lambda *_: (stamp + ' dependency_connection_error\n') * 100
                requests, result = capture_worker_requests(t, sequence(order))
                self.assertEqual(result['conclusion'], 'dependency_stopped' if fault else 'healthy')
                self.assertEqual(result['validation']['missing'], [])
                self.assertTrue(result['validation']['content_rule_supported'])
                self.assertEqual(len(requests), 8)
                last = json.loads(requests[-1]['messages'][1]['content'])
                self.assertEqual(len(last['observations']), 7)
                if fault:
                    logs = next(obs['data'] for obs in last['observations'] if obs['source'] == 'get_logs')
                    self.assertEqual(len(logs['events']), 100)
                    self.assertEqual(len(logs['current_events']), 100)
                sizes = [len(json.dumps(body).encode('utf-8')) for body in requests]
                self.assertEqual(sizes, [req['request_input_bytes'] for req in result['model']['requests']])
                self.assertEqual(cfg()['max_input_bytes'], 16 * 1024)
                self.assertLessEqual(max(sizes), cfg()['max_input_bytes'])


if __name__ == '__main__':
    unittest.main()
