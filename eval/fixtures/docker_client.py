"""Linux-local Docker CLI adapter. All subprocesses have deadlines, no shell."""
import getpass
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
STACK = Path(__file__).resolve().parent / "stack"
OWNER = "fixture-v0.1"
SERVICES = ("api", "dependency")


def bundle_hash(root=None):
    """Hash raw bytes in case-sensitive POSIX relative-path order on every OS."""
    root = Path(root) if root is not None else ROOT
    digest = hashlib.sha256()
    paths = [path for path in (root / "eval").rglob("*")
             if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"]
    for path in sorted(paths, key=lambda path: path.relative_to(root).as_posix()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


class Rejected(RuntimeError):
    pass


class Docker:
    def __init__(self, clock=time.monotonic):
        self.clock = clock

    def command(self, args, end, state=None, include_stderr=False):
        remaining = end - self.clock()
        if remaining <= 0:
            raise TimeoutError("operation_deadline")
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("DOCKER_", "COMPOSE_", "BUILDX_", "OPSRUN_"))}
        if state:
            env.update(OPSRUN_RUN=state["run_id"], OPSRUN_MARKER=state["marker"])
        result = subprocess.run(["docker", "--host", "unix:///var/run/docker.sock", *args],
                                cwd=STACK, env=env, capture_output=True, text=True,
                                timeout=min(remaining, 300), check=False)
        if result.returncode:
            raise RuntimeError(f"docker exit={result.returncode}: {result.stderr[-2000:]}")
        return (result.stdout + (result.stderr if include_stderr else "")).strip()

    def identity(self, reg, end):
        if bundle_hash() != reg["bundle_sha256"]:
            raise Rejected("fixture bundle changed")
        if socket.gethostname() != reg["host"] or getpass.getuser() != reg["account"]:
            raise Rejected("host/account mismatch")
        daemon = self.command(["info", "--format", "{{.ID}}"], end)
        if daemon != reg["daemon_id"]:
            raise Rejected("daemon identity mismatch")

    def container(self, target, end):
        # Only selected fields from known fixture IDs/names; never full inspect/Env.
        template = ('{"id":{{json .Id}},"image":{{json .Image}},'
                    '"labels":{{json .Config.Labels}},"running":{{json .State.Running}},'
                    '"networks":{{json .NetworkSettings.Networks}}}')
        return json.loads(self.command(["container", "inspect", "--format", template, target], end))

    def network(self, target, end):
        template = ('{"id":{{json .Id}},"labels":{{json .Labels}},'
                    '"containers":{{json .Containers}}}')
        return json.loads(self.command(["network", "inspect", "--format", template, target], end))

    @staticmethod
    def labels(reg, state):
        return {"io.opsrun.owner": OWNER, "io.opsrun.sandbox": reg["sandbox"],
                "io.opsrun.run": state["run_id"], "com.docker.compose.project": reg["project"]}

    def inventory(self, reg, end):
        project_filter = f"label=com.docker.compose.project={reg['project']}"
        containers = self.command(["ps", "-aq", "--no-trunc", "--filter", project_filter], end).split()
        networks = self.command(["network", "ls", "-q", "--no-trunc", "--filter", project_filter], end).split()
        return set(containers), set(networks)

    def assert_creation_space(self, reg, end):
        self.identity(reg, end)
        if any(self.inventory(reg, end)):
            raise Rejected("project resources already exist; no adoption")
        self.unused_name_check(reg, end)

    def assert_empty(self, reg, state, end):
        self.assert_creation_space(reg, end)
        for service in SERVICES:
            if self.command(["image", "ls", "-q", self.image_tag(service, state)], end):
                raise Rejected("image tag collision")

    def unused_name_check(self, reg, end):
        for service in SERVICES:
            found = self.command(["ps", "-aq", "--filter", f"name=^/{reg['project']}-{service}$"], end)
            if found:
                raise Rejected("container name collision")
        if self.command(["network", "ls", "-q", "--filter", f"name=^{reg['network']}$"], end):
            raise Rejected("network name collision")

    @staticmethod
    def image_tag(service, state):
        return f"opsrun-r2-{service}:{state['run_id']}"

    def build(self, reg, state, end):
        images = {}
        for service in SERVICES:
            self.identity(reg, end)
            tag = self.image_tag(service, state)
            if self.command(["image", "ls", "-q", tag], end):
                raise Rejected("image tag collision before build")
            self.command(["build", "--label", f"io.opsrun.owner={OWNER}",
                          "--label", f"io.opsrun.run={state['run_id']}",
                          "--label", f"io.opsrun.sandbox={reg['sandbox']}",
                          "--label", f"com.docker.compose.project={reg['project']}",
                          "-f", f"Dockerfile.{service}", "-t", tag, "."], end)
            images[service] = self.command(["image", "inspect", "--format", "{{.Id}}", tag], end)
        return images

    def validate_images(self, reg, state, end):
        for service in SERVICES:
            raw = self.command(["image", "inspect", "--format",
                                '{"id":{{json .Id}},"labels":{{json .Config.Labels}}}',
                                self.image_tag(service, state)], end)
            image = json.loads(raw)
            if image["id"] != state["images"][service]:
                raise Rejected("image identity mismatch")
            expected = {"io.opsrun.owner": OWNER, "io.opsrun.run": state["run_id"],
                        "io.opsrun.sandbox": reg["sandbox"],
                        "com.docker.compose.project": reg["project"]}
            if any(image["labels"].get(k) != v for k, v in expected.items()):
                raise Rejected("image labels mismatch")

    def create(self, reg, state, end):
        self.assert_creation_space(reg, end)
        self.unused_name_check(reg, end)
        self.validate_images(reg, state, end)
        self.command(["compose", "--project-name", reg["project"], "--file", str(STACK / "compose.yaml"),
                      "create", "--no-build"], end, state)
        resources = {}
        for service in SERVICES:
            resources[service] = self.container(f"{reg['project']}-{service}", end)
        network = self.network(reg["network"], end)
        return resources, network

    def validate(self, reg, state, end):
        self.identity(reg, end)
        expected_labels = self.labels(reg, state)
        network = self.network(state["network_id"], end)
        if network["id"] != state["network_id"]:
            raise Rejected("network identity mismatch")
        if any(network["labels"].get(k) != v for k, v in expected_labels.items()):
            raise Rejected("network labels mismatch")
        expected_ids = {v["id"] for v in state["containers"].values()}
        if not set(network["containers"] or {}).issubset(expected_ids):
            raise Rejected("unregistered network member")
        inventory = self.inventory(reg, end)
        if inventory != (expected_ids, {state["network_id"]}):
            raise Rejected("project inventory mismatch")
        resources = {}
        for service in state["containers"]:
            pinned = state["containers"][service]
            item = self.container(pinned["id"], end)
            labels = {**expected_labels, "io.opsrun.service": service,
                      "com.docker.compose.service": service}
            if item["id"] != pinned["id"] or item["image"] != state["images"][service]:
                raise Rejected("container/image identity mismatch")
            if any(item["labels"].get(k) != v for k, v in labels.items()):
                raise Rejected("container labels mismatch")
            networks = item["networks"] or {}
            if item["running"] and (set(networks) != {reg["network"]} or
                    networks[reg["network"]]["NetworkID"] != state["network_id"]):
                raise Rejected("container network identity mismatch")
            resources[service] = item
        return resources

    def action(self, verb, resource_id, end):
        # The lifecycle must validate the entire pinned inventory immediately before dispatch.
        if verb == "stop":
            return self.command(["container", "stop", "--time", "2", resource_id], end)
        if verb == "start":
            return self.command(["container", "start", resource_id], end)
        if verb == "remove_container":
            return self.command(["container", "rm", resource_id], end)
        if verb == "remove_network":
            return self.command(["network", "rm", resource_id], end)
        raise Rejected("action not allowed")

    def set_response_mode(self, resource_id, mode, end):
        # Evaluator only. Fixed file, exact ID, two values, no shell or model tool.
        import re
        if not re.fullmatch('[0-9a-f]{64}', resource_id) or mode not in ('normal', 'invalid_response'):
            raise Rejected('invalid response control')
        program = ("from pathlib import Path;import os;"
                   "p=Path('/run/opsrun/response-mode');"
                   "t=p.with_suffix('.tmp');t.write_text(" + repr(mode) + ");os.replace(t,p)")
        return self.command(['exec', resource_id, 'python', '-c', program], end)

    def logs(self, container_id, since, end):
        # docker logs writes application stderr to subprocess stderr; combine intentionally.
        return self.command(["logs", "--since", since, "--tail", "100", container_id],
                            min(end, self.clock() + 2), include_stderr=True)[-32768:]
