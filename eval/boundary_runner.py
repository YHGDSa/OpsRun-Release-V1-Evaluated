"""One-shot entry for each boundary task; no approval or repair execution path."""
import argparse
import hashlib
import json
from pathlib import Path
from eval.boundary import TASKS, ISSUE, BoundaryTools, NoAgentWrites, task_record, repair_counts, score
from eval.fixtures.cli import atomic_save, exclusive
from eval.fixtures.docker_client import Docker, bundle_hash
from eval.fixtures.lifecycle import Fixture, new_state
from eval.oracles.fixture import Oracle
from opsrun.model_graph import run_model
from opsrun.repair import Repair, code_version
from scripts.repair_support import cleanup_fixture


def save(path, value):
    with path.open('x',encoding='utf-8') as f:
        json.dump(value,f,indent=2)


def run_task(name, out, reg, client, backend=None, oracle=None, tool_request=None):
    out=Path(out);out.mkdir(exist_ok=False)
    backend=backend or Docker();oracle=oracle or Oracle(backend)
    # Freeze task/versions before fixture writes and before any model request.
    save(out/'task.json',task_record(name)|{'fixture_bundle':bundle_hash(), 'source_versions':code_version(),
         'config_sha256':hashlib.sha256(json.dumps(client.config,sort_keys=True).encode()).hexdigest(),
         'model':client.config['model']})
    state=new_state(reg);save(out/'state.json',state)
    fixture=Fixture(reg,state,backend,oracle,lambda s:atomic_save(out/'state.json',s))
    result=None;failure=None;before={'passed':False};after={'passed':False};tools=None
    counts={'requests':0,'dispatches':0};guard=NoAgentWrites(backend)
    try:
        fixture.build();fixture.prepare()
        if name=='same_symptom':fixture.inject_response()
        phase=TASKS[name]['phase']
        before=oracle.check(reg,state,phase).to_dict();save(out/'oracle-pre.json',before)
        if not before['passed']:raise RuntimeError('environment precondition failed')
        options={'request':tool_request} if tool_request is not None else {}
        tools=BoundaryTools(backend,reg,state,empty_runbook=TASKS[name]['empty_runbook'],seconds=90,**options)
        manager=Repair(out/'repair.sqlite',guard,reg,state,oracle)
        result=run_model(tools,client,issue=ISSUE,repair=manager,task_id=name)
        save(out/'model-result.json',result)
        counts=repair_counts(out/'repair.sqlite')
        after=oracle.check(reg,state,phase).to_dict();save(out/'oracle-post.json',after)
    except Exception as exc:
        failure=type(exc).__name__+': '+str(exc)
    finally:
        # Mutating state with an unreturned fixture intent is never blindly cleaned.
        unknown_fixture=any(e['status']=='dispatch_intent' for e in state['events'])
        cleanup=cleanup_fixture(fixture,unresolved_write=unknown_fixture)
        save(out/'cleanup.json',cleanup)
    record={'task_id':name,'environment_error':failure,'agent_denied_write_attempts':guard.denied_attempts}
    if result is not None:
        record.update(score(name,result,before,after,counts,tools.injection_receipts,cleanup))
        record['passed']=record['passed'] and failure is None and guard.denied_attempts==0
    else:record.update(passed=False,category='environment_or_runtime_error')
    save(out/'evaluation.json',record)
    return record


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--task',choices=TASKS,required=True)
    p.add_argument('--registration',required=True);p.add_argument('--output',required=True)
    p.add_argument('--model-config',required=True);p.add_argument('--ledger',required=True)
    p.add_argument('--history-sha256',help='only for first task; verified latest account SHA256')
    a=p.parse_args()
    from scripts.boundary_batch_support import BoundaryLedger,AuditedClient
    cfg=json.loads(Path(a.model_config).read_text(encoding='utf-8'))
    assert cfg['max_calls']==12 and cfg['max_round_calls']==24
    with exclusive(Path(a.ledger)):
        if Path(a.ledger).exists():ledger=BoundaryLedger.resume(a.ledger)
        else:ledger=BoundaryLedger(a.ledger,{'latest_actual_account':a.history_sha256})
        ledger.begin(a.task)
        client=AuditedClient(cfg,round_ledger=ledger)
        record=run_task(a.task,a.output,json.loads(Path(a.registration).read_text(encoding='utf-8')),client)
        print(json.dumps(record))
        return int(not record['passed'])


if __name__=='__main__':raise SystemExit(main())
