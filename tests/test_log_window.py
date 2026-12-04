"""Deterministic collection-window boundaries, with no real IO."""
import datetime as dt
import unittest
from unittest.mock import patch
from test_diagnosis import tools


class LogWindowTests(unittest.TestCase):
    def test_read_completion_is_freshness_reference(self):
        start = dt.datetime(2026, 12, 3, microsecond=900, tzinfo=dt.timezone.utc)
        end = start + dt.timedelta(microseconds=1100)
        real_datetime = dt.datetime
        cases = [('during_read', end - dt.timedelta(milliseconds=1), True),
                 ('future', end + dt.timedelta(milliseconds=1), False),
                 ('expired', end - dt.timedelta(seconds=30, milliseconds=1), False),
                 ('boundary', end - dt.timedelta(seconds=30), True)]
        for label, at, accepted in cases:
            with self.subTest(label=label):
                t = tools(True)
                captured = []
                def logs(target, since, deadline):
                    captured.append(float(since))
                    return at.strftime('%Y-%m-%d %H:%M:%S,%f')[:-3] + ' dependency_connection_error'
                t.backend.logs = logs
                with patch('opsrun.tools.dt.datetime') as clock:
                    clock.now.side_effect = [start, end]
                    clock.strptime.side_effect = real_datetime.strptime
                    result = t.dispatch('get_logs', {'service': 'api'})
                self.assertEqual(bool(result['current_events']), accepted)
                self.assertTrue(result['events'])
                self.assertEqual(result['window_end'], end.isoformat())
                self.assertEqual(captured, [(start-dt.timedelta(seconds=300)).timestamp()])
                self.assertEqual(result['freshness_seconds'], 30)
