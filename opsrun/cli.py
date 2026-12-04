"""Trusted controller entry. Registration/state are never passed to a planner."""
import argparse
import json
import os
from pathlib import Path
from eval.fixtures.docker_client import Docker
from eval.fixtures.lifecycle import validate_registration, registration_hash
from opsrun.tools import Tools
from opsrun.diagnose import run

def main():
    os.environ['LANGCHAIN_TRACING_V2'] = 'false'
    os.environ['LANGSMITH_TRACING'] = 'false'
    p = argparse.ArgumentParser()
    p.add_argument('--mode', choices=['rules', 'graph', 'stub', 'model'], required=True)
    p.add_argument('--model-config', help='explicit authorized JSON config; no implicit environment fallback')
    p.add_argument('--registration', required=True)
    p.add_argument('--state', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--repair-db', help='opt-in persistent approval requests; does not approve or execute')
    p.add_argument('--task-id', help='required when --repair-db is selected')
    a = p.parse_args()
    client = None
    if a.mode in ('stub', 'model'):
        from opsrun.model_client import ModelClient, stub_client
        if a.mode == 'model':
            if not a.model_config:
                p.error('--mode model requires --model-config; no stub fallback')
            client = ModelClient(json.loads(Path(a.model_config).read_text()))
        else:
            client = stub_client()
    reg = json.loads(Path(a.registration).read_text())
    state = json.loads(Path(a.state).read_text())
    validate_registration(reg)
    if state['registration_sha256'] != registration_hash(reg) or state['quarantined']:
        raise ValueError('invalid or quarantined binding')
    if client is not None:
        from opsrun.model_graph import run_model
        repair = None
        if a.repair_db:
            if not a.task_id:
                p.error('--repair-db requires --task-id')
            from opsrun.repair import Repair
            from eval.oracles.fixture import Oracle
            backend = Docker()
            repair = Repair(a.repair_db, backend, reg, state, Oracle(backend))
        result = run_model(Tools(Docker(), reg, state), client, repair=repair, task_id=a.task_id)
    else:
        if a.repair_db:
            p.error('--repair-db requires model or stub LangGraph mode')
        result = run(Tools(Docker(), reg, state), a.mode)
    Path(a.output).write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({'conclusion': result['conclusion'], 'stop_reason': result['stop_reason']}))

if __name__ == '__main__':
    main()
