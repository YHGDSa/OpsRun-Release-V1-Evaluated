"""Budget boundary checks only; transports/workers and credential lookup mocked."""
import json
import subprocess
import unittest
from decimal import Decimal
from unittest.mock import Mock, patch

from opsrun.model_client import ModelBudgetError, ModelClient, stub_client
from test_model_graph import real_config


def config():
    return real_config()


class ModelBudgetTypeTests(unittest.TestCase):
    def test_discrete_limits_rejected_before_transport_worker_or_credentials(self):
        invalid = [1.5, 1.0, True, False, 0, -1, -0.5, float('nan'), float('inf'),
                   float('-inf'), '1', '', None, [], {}, b'1', complex(1), Decimal('1')]
        for real in [False, True]:
            for key in ['max_calls', 'max_output_tokens', 'max_total_tokens', 'max_input_bytes']:
                for value in invalid:
                    with self.subTest(real=real, key=key, value=value):
                        cfg = config(); cfg[key] = value
                        transport = Mock()
                        with patch('opsrun.model_client.subprocess.run') as worker, \
                             patch('opsrun.model_client.os.environ.get') as credential:
                            with self.assertRaisesRegex(ValueError, key):
                                ModelClient(cfg, None if real else transport)
                            transport.assert_not_called()
                            worker.assert_not_called()
                            credential.assert_not_called()
                cfg = config(); del cfg[key]
                with self.assertRaisesRegex(ValueError, key):
                    ModelClient(cfg, None if real else Mock())

    def test_integer_call_ceiling_dispatches_exactly_n_then_refuses(self):
        wire = {'choices': [{'finish_reason': 'stop', 'message': {'content': '{}'}}], '_request_sent': True}
        for real in [False, True]:
            for n in [1, 2, 3]:
                with self.subTest(real=real, n=n):
                    cfg = config(); cfg['max_calls'] = n
                    transport = Mock(return_value=wire.copy())
                    with patch('opsrun.model_client.ModelClient._worker_env', return_value={'OPSRUN_API_KEY':'test-placeholder'}), \
                         patch('opsrun.model_client.subprocess.run', return_value=
                               subprocess.CompletedProcess([], 0, json.dumps(wire), '')) as worker:
                        client = ModelClient(cfg, None if real else transport)
                        for _ in range(n):
                            self.assertEqual(client.request('synthetic', {}, [], 10), {})
                        with self.assertRaises(ModelBudgetError):
                            client.request('synthetic', {}, [], 10)
                        self.assertEqual(len(client.records), n)
                        self.assertEqual(worker.call_count, n if real else 0)
                        self.assertEqual(transport.call_count, 0 if real else n)

    def test_continuous_limits_keep_fractional_meaning_and_reject_invalid(self):
        for real in [False, True]:
            for key in ['timeout_s', 'max_quota_units', 'per_request_quota_units']:
                for value in [0.25, 1, 1.5]:
                    with self.subTest(real=real, key=key, valid=value):
                        cfg = config(); cfg[key] = value
                        with patch('opsrun.model_client.os.environ.get', return_value='test-placeholder'):
                            client = ModelClient(cfg, None if real else Mock())
                        self.assertEqual(client.config[key], value)
                        self.assertIs(type(client.config[key]), type(value))
                for value in [True, False, 0, -1, float('nan'), float('inf'), float('-inf'), '1', None, [], {}]:
                    with self.subTest(real=real, key=key, invalid=value):
                        cfg = config(); cfg[key] = value
                        with patch('opsrun.model_client.subprocess.run') as worker, \
                             patch('opsrun.model_client.os.environ.get') as credential:
                            with self.assertRaisesRegex(ValueError, key):
                                ModelClient(cfg, None if real else Mock())
                            worker.assert_not_called()
                            credential.assert_not_called()


if __name__ == '__main__':
    unittest.main()
