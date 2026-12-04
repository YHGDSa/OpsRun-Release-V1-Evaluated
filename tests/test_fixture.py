"""Offline logic tests only: never connect to Docker, NAS, HTTP or a model."""
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError

from eval.fixtures.docker_client import Docker, Rejected, bundle_hash
from eval.fixtures.lifecycle import Fixture, new_state, run_with_reset
from eval.fixtures.stack.api import fetch_value
from eval.fixtures.stack.dependency import value
from eval.oracles.fixture import Oracle, business_request


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def registration():
    path = Path(__file__).resolve().parents[1] / "eval/fixtures/registration.example.json"
    reg = json.loads(path.read_text())
    reg.update(approved=True, daemon_id="offline-daemon", bundle_sha256=bundle_hash())
    return reg


class FakeDocker:
    def __init__(self):
        self.running = {"api": True, "dependency": True}
        self.calls = []
        self.bad_identity = False
        self.fail_start = False
        self.log_text = "dependency_connection_error type=URLError"

    def identity(self, reg, end):
        if self.bad_identity:
            raise Rejected("resource identity mismatch")

    def validate(self, reg, state, end):
        self.identity(reg, end)
        return {s: {"running": self.running[s]} for s in state["containers"]}

    def logs(self, target, since, end):
        return self.log_text

    def action(self, verb, target, end):
        self.calls.append((verb, target))
        service = "api" if target == "a" * 64 else "dependency"
        if verb == "start" and self.fail_start:
            raise TimeoutError("write outcome unknown")
        if verb in {"start", "stop"}:
            self.running[service] = verb == "start"

    def inventory(self, reg, end):
        return set(), set()

    def assert_empty(self, reg, state, end):
        self.identity(reg, end)

    def build(self, reg, state, end):
        self.calls.append(("build", reg["project"]))
        return {"api": "api-image", "dependency": "dep-image"}

    def validate_images(self, reg, state, end):
        self.identity(reg, end)

    def create(self, reg, state, end):
        self.calls.append(("create", reg["project"]))
        self.running = {"api": False, "dependency": False}
        return {"api": {"id": "a" * 64}, "dependency": {"id": "d" * 64}}, {"id": "n" * 64}


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.reg = registration()
        self.state = new_state(self.reg)
        self.state.update(status="ready", containers={"api": {"id": "a" * 64},
                                                    "dependency": {"id": "d" * 64}},
                          network_id="n" * 64, images={"api": "api-image", "dependency": "dep-image"})
        self.clock, self.backend, self.saved = Clock(), FakeDocker(), []
        self.response = None

        def request(port, timeout):
            if self.response is not None:
                return self.response
            if self.backend.running["dependency"]:
                return 200, {"source": "api", "dependency": value(self.state["marker"])}
            return 503, {"error": "dependency_unavailable"}

        self.oracle = Oracle(self.backend, request, self.clock, self.clock.sleep)
        self.fixture = Fixture(self.reg, self.state, self.backend, self.oracle,
                               lambda state: self.saved.append(copy.deepcopy(state)), self.clock)

    def test_healthy_three_consecutive_samples(self):
        result = self.fixture.verify("healthy")
        self.assertTrue(result.passed)
        self.assertEqual(len(result.samples), 3)
        self.assertEqual(self.clock(), 4)
        self.assertEqual(self.backend.calls, [])

    def test_dependency_stop_then_external_recovery(self):
        fault = self.fixture.inject_fault()
        self.assertTrue(fault.passed)
        self.assertEqual(self.backend.calls, [("stop", "d" * 64)])
        self.assertTrue(self.backend.running["api"])
        restored = self.fixture.reset()
        self.assertTrue(restored.passed)
        self.assertEqual(self.state["status"], "ready")
        self.assertEqual(self.backend.calls[-1], ("start", "d" * 64))

    def test_200_wrong_marker_is_not_healthy(self):
        self.response = 200, {"source": "api", "dependency": value("0" * 32)}
        self.assertFalse(self.fixture.verify("healthy").passed)
        self.assertLessEqual(self.clock(), 30)

    def test_success_claim_cannot_override_stopped_dependency(self):
        self.backend.running["dependency"] = False
        self.state["agent_claim"] = {"success": True, "verification_status": "restored"}
        self.response = 200, {"source": "api", "dependency": value(self.state["marker"])}
        self.assertFalse(self.fixture.verify("recovered").passed)

    def test_resource_mismatch_rejected_before_dispatch(self):
        self.backend.bad_identity = True
        with self.assertRaises(Rejected):
            self.fixture.inject_fault()
        self.assertEqual(self.backend.calls, [])
        self.assertTrue(self.state["quarantined"])

    def test_request_timeouts_are_bounded(self):
        calls = []

        def timeout_request(port, timeout):
            calls.append(timeout)
            self.clock.sleep(timeout)
            raise TimeoutError("synthetic HTTP timeout")

        oracle = Oracle(self.backend, timeout_request, self.clock, self.clock.sleep)
        result = oracle.check(self.reg, self.state, "healthy")
        self.assertFalse(result.passed)
        self.assertLessEqual(self.clock(), 30)
        self.assertLessEqual(len(calls), 15)
        self.assertTrue(all(0 < timeout <= 2 for timeout in calls))

    def test_reset_failure_quarantines_and_blocks_reuse(self):
        self.backend.running["dependency"] = False
        self.backend.fail_start = True
        self.state["status"] = "fault"
        self.state["primary_error"] = "original task failure"
        with self.assertRaises(TimeoutError):
            self.fixture.reset()
        self.assertEqual(self.state["status"], "reset_failed")
        self.assertTrue(self.state["quarantined"])
        self.assertEqual(self.state["primary_error"], "original task failure")
        self.assertIn("write outcome unknown", self.state["cleanup_error"])
        calls = list(self.backend.calls)
        for operation in (self.fixture.prepare, self.fixture.inject_fault, self.fixture.reset):
            with self.assertRaises(Rejected):
                operation()
        self.assertEqual(self.backend.calls, calls)

    def test_wrong_schema_and_503_without_fault_logs_are_rejected(self):
        self.response = 200, {"marker": self.state["marker"]}
        self.assertFalse(self.fixture.verify("healthy").passed)
        self.backend.running["dependency"] = False
        self.backend.log_text = ""
        self.response = 503, {"error": "dependency_unavailable"}
        self.assertFalse(self.fixture.verify("fault").passed)

    def test_broken_streak_is_not_three_successes(self):
        sequence = iter([True, True, False, True, True, True])

        def response(port, timeout):
            marker = self.state["marker"] if next(sequence) else "wrong"
            return 200, {"source": "api", "dependency": {"source": "dependency", "marker": marker}}

        result = Oracle(self.backend, response, self.clock, self.clock.sleep).check(self.reg, self.state, "healthy")
        self.assertTrue(result.passed)
        self.assertEqual(len(result.samples), 6)

    def test_unapproved_and_changed_registration_rejected(self):
        self.reg["approved"] = False
        with self.assertRaises(Rejected):
            self.fixture.inject_fault()
        self.assertEqual(self.backend.calls, [])

    def test_offline_lifecycle_build_prepare_fault_reset_cleanup(self):
        self.state.update(status="new", containers={}, images={}, network_id=None)
        self.fixture.build()
        self.assertEqual(self.state["status"], "built")
        self.assertTrue(self.fixture.prepare().passed)
        self.assertTrue(self.fixture.inject_fault().passed)
        self.assertTrue(self.fixture.reset().passed)
        self.fixture.cleanup()
        self.assertEqual(self.state["status"], "cleaned")
        self.assertEqual(self.backend.calls[-3:], [("remove_container", "a" * 64),
                                                  ("remove_container", "d" * 64),
                                                  ("remove_network", "n" * 64)])
        self.assertTrue(all(event["status"] == "returned" for event in self.state["events"]))

    def test_changed_registration_and_pending_intent_block_dispatch(self):
        self.reg["allowed_actions"] = ["prepare"]
        with self.assertRaises(Rejected):
            self.fixture.inject_fault()
        self.reg = registration()
        self.fixture.reg = self.reg
        self.state["status"] = "mutating"
        with self.assertRaises(Rejected):
            self.fixture.reset()
        self.assertEqual(self.backend.calls, [])

    def test_run_and_cleanup_failures_are_both_preserved(self):
        def run():
            raise ValueError("main failure")

        def reset():
            raise RuntimeError("cleanup failure")

        result = run_with_reset(run, reset)
        self.assertIn("main failure", result["primary_error"])
        self.assertIn("cleanup failure", result["cleanup_error"])


class ServiceAndAdapterTests(unittest.TestCase):
    def test_bundle_hash_uses_case_sensitive_posix_order_and_raw_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            contents = {"eval/Z.txt": b"z\r\n", "eval/a.txt": b"a\n",
                        "eval/sub/B.txt": b"\x00\xff"}
            for name, data in reversed(list(contents.items())):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            cache = root / "eval/__pycache__"
            cache.mkdir()
            (cache / "junk.pyc").write_bytes(b"ignored")
            (root / "eval/junk.pyc").write_bytes(b"ignored")
            expected = hashlib.sha256()
            for name in sorted(contents):
                expected.update(name.encode("utf-8") + b"\0" + contents[name] + b"\0")
            self.assertEqual(bundle_hash(root), expected.hexdigest())

    def test_api_calls_dependency_every_request_and_forwards_marker(self):
        markers = ["1" * 32, "2" * 32]
        calls = []

        def open_url(url, timeout):
            calls.append((url, timeout))
            return io.BytesIO(json.dumps(value(markers[len(calls) - 1])).encode())

        for marker in markers:
            code, body = fetch_value(open_url)
            self.assertEqual(code, 200)
            self.assertEqual(body["dependency"]["marker"], marker)
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(url == "http://dependency:8081/value" for url, _ in calls))

    def test_api_connection_error_returns_503_and_logs(self):
        def offline(url, timeout):
            raise URLError("synthetic refused connection")

        with self.assertLogs("fixture.api", "ERROR") as logs:
            self.assertEqual(fetch_value(offline), (503, {"error": "dependency_unavailable"}))
        self.assertIn("dependency_connection_error", logs.output[0])

    def test_http_worker_has_hard_subprocess_timeout(self):
        with patch("eval.oracles.fixture.subprocess.run", side_effect=subprocess.TimeoutExpired("probe", 2)) as run:
            with self.assertRaises(subprocess.TimeoutExpired):
                business_request(18765, 2)
        self.assertEqual(run.call_args.kwargs["timeout"], 2)

    def test_docker_commands_are_local_shell_free_and_deadline_bounded(self):
        clock = Clock()
        docker = Docker(clock)
        with patch("eval.fixtures.docker_client.subprocess.run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, "ok", "")
            self.assertEqual(docker.command(["version"], 1.5), "ok")
            self.assertEqual(run.call_args.args[0][:3], ["docker", "--host", "unix:///var/run/docker.sock"])
            self.assertEqual(run.call_args.kwargs["timeout"], 1.5)
            self.assertNotIn("shell", run.call_args.kwargs)
        with self.assertRaises(TimeoutError):
            docker.command(["version"], 0)

    def test_real_validator_rejects_forged_labels_and_replaced_container(self):
        reg = registration()
        state = new_state(reg)
        state.update(containers={"api": {"id": "a" * 64}, "dependency": {"id": "d" * 64}},
                     network_id="n" * 64, images={"api": "api-image", "dependency": "dep-image"})
        docker = Docker()
        expected = docker.labels(reg, state)
        network = {"id": state["network_id"], "labels": expected, "containers": {}}

        def item(target, end):
            service = "api" if target == "a" * 64 else "dependency"
            return {"id": target, "image": state["images"][service], "running": False,
                    "networks": {}, "labels": {**expected, "io.opsrun.service": service,
                                               "com.docker.compose.service": service}}

        with patch.object(docker, "identity"), patch.object(docker, "network", return_value=network), \
             patch.object(docker, "inventory", return_value=({"a" * 64, "d" * 64}, {state["network_id"]})), \
             patch.object(docker, "container", side_effect=item):
            self.assertEqual(len(docker.validate(reg, state, 30)), 2)
            network["labels"] = {**expected, "io.opsrun.sandbox": "someone-else"}
            with self.assertRaises(Rejected):
                docker.validate(reg, state, 30)
            network["labels"] = expected
            with patch.object(docker, "container", return_value={**item("a" * 64, 30), "id": "f" * 64}):
                with self.assertRaises(Rejected):
                    docker.validate(reg, state, 30)


if __name__ == "__main__":
    unittest.main()
