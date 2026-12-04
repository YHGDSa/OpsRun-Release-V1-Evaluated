"""Explicit per-request operator approval. Local trusted account is the authority."""
import argparse
import getpass
import json
import sys
from pathlib import Path
from eval.fixtures.docker_client import Docker
from eval.oracles.fixture import Oracle
from opsrun.repair import Repair
from opsrun.model_graph import resume_repair


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['show', 'approve', 'reject', 'execute', 'reconcile'])
    parser.add_argument('--database', required=True)
    parser.add_argument('--registration', required=True)
    parser.add_argument('--state', required=True)
    parser.add_argument('--action-id', required=True)
    args = parser.parse_args()
    backend = Docker()
    manager = Repair(args.database, backend, json.loads(Path(args.registration).read_text()),
                     json.loads(Path(args.state).read_text()), Oracle(backend))
    view = manager.view(args.action_id)
    if args.operation in ('approve', 'reject'):
        print(json.dumps(view, indent=2))
        if not sys.stdin.isatty():
            parser.error('approval requires an interactive operator terminal')
        expected = args.operation + ' ' + args.action_id + ' ' + view['request_sha256']
        if input('Type exactly: ' + expected + '\n') != expected:
            parser.error('explicit request confirmation did not match')
        view = manager.decide(args.action_id, view['request_sha256'], args.operation,
                              'human-interactive-cli:' + getpass.getuser())
    elif args.operation == 'execute':
        view = resume_repair(manager, args.action_id)
    elif args.operation == 'reconcile':
        view = manager.reconcile(args.action_id)
    print(json.dumps(view, indent=2))


if __name__ == '__main__':
    main()
