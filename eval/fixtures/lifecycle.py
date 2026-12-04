"""Small fixture lifecycle with persistent intents, pinning and quarantine."""
import copy
import hashlib
import json
import re
import time
import uuid

from eval.fixtures.docker_client import Rejected, bundle_hash

PREPARE_S = 60.0
RESET_S = 60.0
BUILD_S = 300.0
FIXED = {"sandbox": "opsrun-r2-dev-v01", "project": "opsrun-r2-fixture-v01",
         "network": "opsrun-r2-fixture-v01-isolated", "port": 18765}
ACTIONS = {"build", "prepare", "inject_fault", "inject_response", "reset", "cleanup"}


def registration_hash(reg):
    return hashlib.sha256(json.dumps(reg, sort_keys=True).encode()).hexdigest()


def validate_registration(reg):
    if reg.get("schema_version") != "0.1" or reg.get("approved") is not True:
        raise Rejected("remote resource registration is not approved")
    if any(reg.get(k) != v for k, v in FIXED.items()):
        raise Rejected("unrecognized sandbox/project/network/port")
    if reg.get("host") != "siencloud-Jasper-Lake-Client-Platform" or reg.get("account") != "siencloud":
        raise Rejected("unregistered host/account")
    if not reg.get("daemon_id") or reg["daemon_id"].startswith("PENDING"):
        raise Rejected("daemon ID has not been registered")
    if reg.get("bundle_sha256") != bundle_hash():
        raise Rejected("fixture bundle hash mismatch")
    if not set(reg.get("allowed_actions", [])).issubset(ACTIONS):
        raise Rejected("unknown allowed action")


def new_state(reg):
    validate_registration(reg)
    return {"schema_version": "0.1", "registration_sha256": registration_hash(reg),
            "run_id": uuid.uuid4().hex, "marker": uuid.uuid4().hex, "status": "new",
            "containers": {}, "images": {}, "network_id": None, "events": [],
            "primary_error": None, "cleanup_error": None, "quarantined": False}


class Fixture:
    def __init__(self, registration, state, backend, oracle, save, clock=time.monotonic):
        self.reg, self.state = registration, state
        self.backend, self.oracle, self.save, self.clock = backend, oracle, save, clock

    def guard(self, action, statuses, cleanup=False):
        validate_registration(self.reg)
        if self.state["registration_sha256"] != registration_hash(self.reg):
            raise Rejected("registration changed since initialization")
        if action not in self.reg["allowed_actions"]:
            raise Rejected("action is not authorized")
        if not re.fullmatch(r"[0-9a-f]{32}", self.state["run_id"]):
            raise Rejected("invalid run ID")
        if not re.fullmatch(r"[0-9a-f]{32}", self.state["marker"]):
            raise Rejected("invalid marker")
        if self.state["quarantined"] and not cleanup:
            raise Rejected("sandbox quarantined; reuse forbidden")
        if self.state["status"] not in statuses:
            raise Rejected("invalid lifecycle state; pending intent requires manual reconciliation")

    def intent(self, action, target):
        self.state["status"] = "mutating"
        self.state["events"].append({"action": action, "target": target, "status": "dispatch_intent"})
        self.save(self.state)  # Crash leaves a non-reusable intent, never auto-replayed.

    def receipt(self):
        self.state["events"][-1]["status"] = "returned"
        self.save(self.state)

    def fail(self, exc, cleanup=False):
        message = f"{type(exc).__name__}: {exc}"
        field = "cleanup_error" if cleanup else "primary_error"
        self.state[field] = self.state[field] or message
        self.state["status"] = "reset_failed" if cleanup else "operation_failed"
        self.state["quarantined"] = True
        self.save(self.state)

    def checked_action(self, operation, service, end):
        self.backend.validate(self.reg, self.state, end)
        target = self.state["containers"][service]["id"]
        self.intent(operation, target)
        self.backend.action(operation, target, end)
        self.receipt()

    def build(self):
        self.guard("build", {"new"})
        end = self.clock() + BUILD_S
        try:
            self.backend.assert_empty(self.reg, self.state, end)
            self.intent("build", self.reg["project"])
            self.state["images"] = self.backend.build(self.reg, self.state, end)
            self.receipt()
            self.state["status"] = "built"
            self.save(self.state)
        except Exception as exc:
            self.fail(exc)
            raise

    def prepare(self):
        self.guard("prepare", {"built"})
        end = self.clock() + PREPARE_S
        try:
            self.backend.identity(self.reg, end)
            # No existing project resources may be adopted, even if their names match.
            if any(self.backend.inventory(self.reg, end)):
                raise Rejected("project is not empty")
            self.backend.validate_images(self.reg, self.state, end)
            self.intent("create", self.reg["project"])
            containers, network = self.backend.create(self.reg, self.state, end)
            self.state["containers"] = {s: {"id": c["id"]} for s, c in containers.items()}
            self.state["network_id"] = network["id"]
            self.receipt()
            self.backend.validate(self.reg, self.state, end)
            self.checked_action("start", "dependency", end)
            self.checked_action("start", "api", end)
            result = self.oracle.check(self.reg, self.state, "healthy", end)
            self.state["last_check"] = result.to_dict()
            if not result.passed:
                raise RuntimeError("prepare independent check failed")
            self.state["status"] = "ready"
            self.save(self.state)
            return result
        except Exception as exc:
            self.fail(exc)
            raise

    def inject_fault(self):
        self.guard("inject_fault", {"ready"})
        end = self.clock() + PREPARE_S
        try:
            self.checked_action("stop", "dependency", end)
            result = self.oracle.check(self.reg, self.state, "fault", end)
            self.state["last_check"] = result.to_dict()
            if not result.passed:
                raise RuntimeError("fault precondition check failed")
            self.state["status"] = "fault"
            self.save(self.state)
            return result
        except Exception as exc:
            self.fail(exc)
            raise

    def response_mode(self, mode, end):
        self.backend.validate(self.reg, self.state, end)
        target = self.state['containers']['dependency']['id']
        self.intent('set_response_' + mode, target)
        self.backend.set_response_mode(target, mode, end)
        self.receipt()

    def inject_response(self):
        self.guard('inject_response', {'ready'})
        end = self.clock() + PREPARE_S
        try:
            self.response_mode('invalid_response', end)
            # Persist intent to restore even if post-injection Oracle fails.
            self.state['response_mode'] = 'invalid_response'
            self.save(self.state)
            result = self.oracle.check(self.reg, self.state, 'invalid_response', end)
            self.state['last_check'] = result.to_dict()
            if not result.passed:
                raise RuntimeError('invalid response precondition check failed')
            self.state['status'] = 'invalid_response'
            self.save(self.state)
            return result
        except Exception as exc:
            self.fail(exc)
            raise

    def reset(self):
        self.guard("reset", {"ready", "fault", "invalid_response"})
        end = self.clock() + RESET_S
        try:
            if self.state.get('response_mode') == 'invalid_response':
                self.response_mode('normal', end)
                self.state['response_mode'] = 'normal'
                self.save(self.state)
            resources = self.backend.validate(self.reg, self.state, end)
            if not resources["dependency"]["running"]:
                self.checked_action("start", "dependency", end)
            if not resources["api"]["running"]:
                self.checked_action("start", "api", end)
            result = self.oracle.check(self.reg, self.state, "recovered", end)
            self.state["last_check"] = result.to_dict()
            if not result.passed:
                raise RuntimeError("reset independent recovery check failed")
            self.state["status"] = "ready"
            self.save(self.state)
            return result
        except Exception as exc:
            self.fail(exc, cleanup=True)
            raise

    def cleanup(self):
        # Quarantine never authorizes broad cleanup; only a fully pinned inventory is removable.
        self.guard("cleanup", {"ready", "fault", "invalid_response", "operation_failed", "reset_failed"}, cleanup=True)
        end = self.clock() + RESET_S
        try:
            for service in ("api", "dependency"):
                resources = self.backend.validate(self.reg, self.state, end)
                if resources[service]["running"]:
                    self.checked_action("stop", service, end)
            self.backend.validate(self.reg, self.state, end)
            remaining = copy.deepcopy(self.state)
            for service in ("api", "dependency"):
                self.backend.validate(self.reg, remaining, end)
                target = remaining["containers"][service]["id"]
                self.intent("remove_container", target)
                self.backend.action("remove_container", target, end)
                self.receipt()
                del remaining["containers"][service]
            self.backend.validate(self.reg, remaining, end)
            self.intent("remove_network", self.state["network_id"])
            self.backend.action("remove_network", self.state["network_id"], end)
            self.receipt()
            if any(self.backend.inventory(self.reg, end)):
                raise RuntimeError("cleanup left project resources")
            self.state["status"] = "cleaned"
            self.save(self.state)
        except Exception as exc:
            self.fail(exc, cleanup=True)
            raise

    def verify(self, phase):
        validate_registration(self.reg)
        if self.state["registration_sha256"] != registration_hash(self.reg):
            raise Rejected("registration changed")
        return self.oracle.check(self.reg, self.state, phase)


def run_with_reset(run, reset):
    """Narrow helper preserving the main failure and cleanup failure independently."""
    result = {"primary_error": None, "cleanup_error": None}
    try:
        result["value"] = run()
    except Exception as exc:
        result["primary_error"] = f"{type(exc).__name__}: {exc}"
    finally:
        try:
            reset()
        except Exception as exc:
            result["cleanup_error"] = f"{type(exc).__name__}: {exc}"
    return result
