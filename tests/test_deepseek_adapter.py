import json
import os
from pathlib import Path
import stat
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from opsrun.model_client import ModelClient, ModelBudgetError, ModelResponseError


def cfg():
    return json.loads((Path(__file__).resolve().parents[1]/'config/deepseek-readonly.json').read_text())


def wire(content='{}', finish='stop'):
    return {'_request_sent': True, 'model': 'actual-returned-version',
            'usage': {'prompt_tokens': 10, 'completion_tokens': 2, 'total_tokens': 12},
            'choices': [{'finish_reason': finish, 'message': {'content': content}}]}


class DeepSeekAdapterTests(unittest.TestCase):
    def test_only_0600_file_key_reaches_worker_env_not_parent_payload_or_records(self):
        client = ModelClient(cfg())
        info = SimpleNamespace(st_mode=stat.S_IFREG|0o600, st_uid=1234, st_size=17)
        with patch.dict(os.environ, {'PATH':'test-parent'}, clear=True), \
             patch('opsrun.model_client.os.open', return_value=55) as opened, \
             patch('opsrun.model_client.os.fstat', return_value=info), \
             patch('opsrun.model_client.os.getuid', return_value=1234, create=True), \
             patch('opsrun.model_client.os.read', return_value=b'test-file-key-only'), \
             patch('opsrun.model_client.os.close') as closed, \
             patch('opsrun.model_client.subprocess.run', return_value=subprocess.CompletedProcess([],0,json.dumps(wire()),'')) as worker:
            self.assertEqual(client.request('synthetic', {}, [], 15), {})
            self.assertEqual(opened.call_args.args[0],cfg()['api_key_file'])
            self.assertEqual(worker.call_args.kwargs['env']['OPSRUN_API_KEY'],'test-file-key-only')
            self.assertNotIn('OPSRUN_API_KEY',os.environ)
            self.assertNotIn('test-file-key-only',worker.call_args.kwargs['input'])
            self.assertNotIn('test-file-key-only',json.dumps(client.metadata()))
            body=json.loads(worker.call_args.kwargs['input'])['body']
            self.assertEqual(body['thinking'],{'type':'disabled'})
            self.assertIs(body['stream'],False)
            self.assertEqual(body['max_tokens'],512)
            self.assertEqual(body['response_format'],{'type':'json_object'})
            closed.assert_called_once_with(55)
        self.assertFalse(client.metadata()['provider_hard_limits_verified'])
        self.assertFalse(client.metadata()['byte_token_bound_verified'])

    def test_wrong_mode_owner_or_path_prevents_secret_read_and_worker(self):
        bad=cfg();bad['api_key_file']='/tmp/other-key'
        with self.assertRaises(ValueError):ModelClient(bad)
        for mode,uid in [(0o644,1234),(0o600,999)]:
            client=ModelClient(cfg())
            with patch('opsrun.model_client.os.open', return_value=55), \
                 patch('opsrun.model_client.os.fstat', return_value=SimpleNamespace(st_mode=stat.S_IFREG|mode,st_uid=uid,st_size=10)), \
                 patch('opsrun.model_client.os.getuid', return_value=1234, create=True), \
                 patch('opsrun.model_client.os.close'),patch('opsrun.model_client.os.read') as read, \
                 patch('opsrun.model_client.subprocess.run') as worker:
                with self.assertRaises(ValueError):client.request('synthetic',{},[],15)
                read.assert_not_called();worker.assert_not_called()

    def test_empty_invalid_or_truncated_saved_once_without_retry(self):
        for content,finish in [('', 'stop'),('   ','stop'),('not json','stop'),('{}','length')]:
            client=ModelClient(cfg())
            with patch.object(client,'_worker_env',return_value={'OPSRUN_API_KEY':'test'}), \
                 patch('opsrun.model_client.subprocess.run',return_value=subprocess.CompletedProcess([],0,json.dumps(wire(content,finish)),'')) as worker:
                with self.assertRaises((ModelResponseError,json.JSONDecodeError)):
                    client.request('synthetic',{},[],15)
                self.assertEqual(worker.call_count,1)
                self.assertEqual(client.records[0]['raw_content'],content)
                self.assertEqual(client.records[0]['finish_reason'],finish)
                self.assertIsNotNone(client.records[0]['error'])
                self.assertEqual(client.records[0]['usage']['total_tokens'],12)

    def test_round_shared_24_dispatches_and_input_body_cap(self):
        ledger={'calls':0}
        clients=[ModelClient(cfg(),round_ledger=ledger) for _ in range(3)]
        with patch('opsrun.model_client.ModelClient._worker_env',return_value={'OPSRUN_API_KEY':'test'}), \
             patch('opsrun.model_client.subprocess.run',return_value=subprocess.CompletedProcess([],0,json.dumps(wire()),'')) as worker:
            for client in clients[:2]:
                for _ in range(12):client.request('synthetic',{},[],15)
                with self.assertRaises(ModelBudgetError):client.request('synthetic',{},[],15)
            with self.assertRaises(ModelBudgetError):clients[2].request('synthetic',{},[],15)
            self.assertEqual(worker.call_count,24)
            self.assertEqual(ledger['calls'],24)
        client=ModelClient(cfg())
        with patch.object(client,'_worker_env') as read,patch('opsrun.model_client.subprocess.run') as worker:
            with self.assertRaises(ModelBudgetError):client.request('x'*16384,{},[],15)
            read.assert_not_called();worker.assert_not_called()


if __name__=='__main__':unittest.main()
