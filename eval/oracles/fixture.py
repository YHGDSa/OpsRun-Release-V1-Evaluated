"""Bounded external state + business checks, with injectable clients and clock."""
import json
from pathlib import Path
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener

CONSECUTIVE = 3
INTERVAL_S = 2.0
REQUEST_TIMEOUT_S = 2.0
WINDOW_S = 30.0
MAX_SAMPLES = 15


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def business_request(port, timeout):
    """Kill the probe worker at the total request deadline, including slow reads."""
    proc = subprocess.run([sys.executable, "-B", "-m", "eval.oracles.http_probe",
                           str(port), str(timeout)], cwd=Path(__file__).resolve().parents[2],
                          capture_output=True, text=True, timeout=timeout, check=False)
    if proc.returncode:
        raise RuntimeError(f"business probe failed: {proc.stderr[-500:]}")
    code, body = json.loads(proc.stdout)
    return code, body


def worker_request(port, timeout):
    """Fixed loopback URL, no proxies/redirects; capped response body."""
    opener = build_opener(ProxyHandler({}), NoRedirect())
    try:
        response = opener.open(f"http://127.0.0.1:{port}/value", timeout=timeout)
    except HTTPError as exc:
        response = exc
    with response:
        raw = response.read(4097)
        if len(raw) > 4096:
            raise ValueError("response_too_large")
        return response.code, json.loads(raw)


@dataclass
class CheckResult:
    phase: str
    passed: bool = False
    reason: str = "observation_window_exhausted"
    samples: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


class Oracle:
    def __init__(self, backend, request=business_request, clock=time.monotonic, sleep=time.sleep):
        self.backend, self.request, self.clock, self.sleep = backend, request, clock, sleep

    def check(self, registration, state, phase, deadline=None):
        if phase not in {"healthy", "fault", "recovered", "invalid_response"}:
            raise ValueError("unknown phase")
        end = min(deadline if deadline is not None else float("inf"), self.clock() + WINDOW_S)
        result = CheckResult(phase)
        streak = 0
        # Logs must be produced after this phase starts, not taken from a previous fault.
        since = str(time.time())
        for _ in range(MAX_SAMPLES):
            if self.clock() >= end:
                break
            sample = {"at_monotonic": self.clock()}
            try:
                resources = self.backend.validate(registration, state, end)
                running = {k: v["running"] for k, v in resources.items()}
                sample["running"] = running
                remaining = end - self.clock()
                if remaining <= 0:
                    raise TimeoutError("phase_deadline")
                code, body = self.request(registration["port"], min(REQUEST_TIMEOUT_S, remaining))
                sample.update(status=code, body=body)
                if phase == "fault":
                    logs = self.backend.logs(state["containers"]["api"]["id"], since, end)
                    sample["connection_error_log"] = "dependency_connection_error" in logs
                    good = (running == {"api": True, "dependency": False} and code == 503
                            and body == {"error": "dependency_unavailable"}
                            and sample["connection_error_log"])
                elif phase == 'invalid_response':
                    logs = self.backend.logs(state['containers']['api']['id'], since, end)
                    sample['response_error_log'] = 'dependency_response_error' in logs
                    good = (running == {'api': True, 'dependency': True} and code == 503
                            and body == {'error': 'dependency_invalid_response'}
                            and sample['response_error_log'])
                else:
                    expected = {"source": "api", "dependency": {
                        "source": "dependency", "marker": state["marker"]}}
                    good = running == {"api": True, "dependency": True} and code == 200 and body == expected
                sample["matches"] = good
                streak = streak + 1 if good else 0
            except Exception as exc:
                sample.update(error=f"{type(exc).__name__}: {exc}", matches=False)
                streak = 0
            result.samples.append(sample)
            if streak >= CONSECUTIVE and self.clock() <= end:
                result.passed, result.reason = True, "external_conditions_met"
                return result
            remaining = end - self.clock()
            if remaining <= 0:
                break
            self.sleep(min(INTERVAL_S, remaining))
        return result
