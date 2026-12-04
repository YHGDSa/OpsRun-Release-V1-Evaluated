"""Local-only fixture CLI. Remote use requires a separately approved registration."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path

from eval.fixtures.docker_client import Docker, Rejected, bundle_hash
from eval.fixtures.lifecycle import Fixture, new_state, validate_registration
from eval.oracles.fixture import Oracle


def atomic_save(path, state):
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


@contextmanager
def exclusive(path):
    lock = path.with_suffix(".lock")
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.write(descriptor, str(os.getpid()).encode())
        yield
    finally:
        os.close(descriptor)
        lock.unlink()  # Abrupt process death leaves the lock for manual reconciliation.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["bundle-hash", "init", "build", "prepare",
                                              "inject-fault", "inject-response", "verify", "reset", "cleanup"])
    parser.add_argument("--registration", type=Path)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--phase", choices=["healthy", "fault", "recovered", "invalid_response"])
    args = parser.parse_args()
    if args.operation == "bundle-hash":
        print(bundle_hash())
        return 0
    if args.registration is None or args.state is None:
        parser.error("--registration and --state are required")
    if args.operation == "verify" and args.phase is None:
        parser.error("verify requires --phase")
    try:
        registration = json.loads(args.registration.read_text(encoding="utf-8"))
        validate_registration(registration)
        args.state.parent.mkdir(parents=True, exist_ok=True)
        with exclusive(args.state):
            if args.operation == "init":
                if args.state.exists():
                    raise Rejected("state already exists; no overwrite")
                state = new_state(registration)
                atomic_save(args.state, state)
                print(json.dumps({"status": state["status"], "run_id": state["run_id"]}))
                return 0
            state = json.loads(args.state.read_text(encoding="utf-8"))
            backend = Docker()
            fixture = Fixture(registration, state, backend, Oracle(backend),
                              lambda value: atomic_save(args.state, value))
            if args.operation == "verify":
                result = fixture.verify(args.phase)
                print(json.dumps(result.to_dict(), ensure_ascii=False))
                return 0 if result.passed else 1
            method = getattr(fixture, args.operation.replace("-", "_"))
            result = method()
            print(json.dumps({"status": state["status"],
                              "check": result.to_dict() if result else None}, ensure_ascii=False))
            return 0
    except Exception as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
