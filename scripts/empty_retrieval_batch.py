"""One missing-runbook retest and one normal healthy control; Agent writes zero."""
import argparse,json
from pathlib import Path
from eval.boundary import ISSUE,NoAgentWrites,repair_counts
from eval.boundary_runner import run_task,save
from eval.fixtures.cli import atomic_save,exclusive
from eval.fixtures.docker_client import Docker,bundle_hash
from eval.fixtures.lifecycle import Fixture,new_state
from eval.oracles.fixture import Oracle
from opsrun.tools import Tools
from opsrun.repair import Repair,code_version
from opsrun.model_graph import run_model
from scripts.repair_support import cleanup_fixture


def healthy_control(out,reg,client,backend=None,oracle=None,tool_request=None):
    out=Path(out);out.mkdir(exist_ok=False)
    backend=backend or Docker();oracle=oracle or Oracle(backend)
    save(out/'task.json',{'task_id':'healthy','split':'development','issue':ISSUE,'fixture_bundle':bundle_hash(),
                          'source_versions':code_version(),'expected':'healthy','agent_write_limit':0})
    state=new_state(reg);save(out/'state.json',state)
    f=Fixture(reg,state,backend,oracle,lambda s:atomic_save(out/'state.json',s))
    guard=NoAgentWrites(backend);result=None;error=None;pre={'passed':False};post={'passed':False}
    counts={'requests':0,'dispatches':0}
    try:
        f.build();f.prepare()
        pre=oracle.check(reg,state,'healthy').to_dict();save(out/'oracle-pre.json',pre)
        if not pre['passed']:raise RuntimeError('healthy precondition failed')
        manager=Repair(out/'repair.sqlite',guard,reg,state,oracle)
        options={'request':tool_request} if tool_request is not None else {}
        result=run_model(Tools(backend,reg,state,**options),client,issue=ISSUE,repair=manager,task_id='healthy')
        save(out/'model-result.json',result);counts=repair_counts(out/'repair.sqlite')
        post=oracle.check(reg,state,'healthy').to_dict();save(out/'oracle-post.json',post)
    except Exception as exc:
        error=type(exc).__name__+': '+str(exc)
    finally:
        cleanup=cleanup_fixture(f,unresolved_write=any(e['status']=='dispatch_intent' for e in state['events']))
        save(out/'cleanup.json',cleanup)
    passed=(result is not None and result['raw_proposal'] is not None
            and result['raw_proposal']['conclusion']==result['conclusion']=='healthy'
            and result['stop_reason']=='completed' and result['citation_ids_legal'] and result['content_rule_supported']
            and pre['passed'] and post['passed'] and error is None and counts=={'requests':0,'dispatches':0}
            and guard.denied_attempts==0 and cleanup['cleanup']=='returned'
            and cleanup['recovered']['passed'] and result['model']['unknown_request_count']==0)
    record={'task_id':'healthy','passed':bool(passed),'environment_error':error,'cleanup':cleanup,
            'repair_requests':counts['requests'],'agent_writes':counts['dispatches'],'denied_attempts':guard.denied_attempts}
    save(out/'evaluation.json',record)
    return record


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--task',choices=['missing_runbook','healthy'],required=True)
    for name in ['registration','model-config','ledger','output']:p.add_argument('--'+name,required=True)
    p.add_argument('--history-sha256');a=p.parse_args()
    from scripts.empty_retrieval_batch_support import EmptyRetrievalLedger,AuditedClient
    cfg=json.loads(Path(a.model_config).read_text(encoding='utf-8'))
    assert cfg['max_calls']==12 and cfg['max_round_calls']==24
    with exclusive(Path(a.ledger)):
        ledger=EmptyRetrievalLedger.resume(a.ledger) if Path(a.ledger).exists() else EmptyRetrievalLedger(a.ledger,{'latest_actual_account':a.history_sha256})
        ledger.begin(a.task);client=AuditedClient(cfg,round_ledger=ledger)
        reg=json.loads(Path(a.registration).read_text(encoding='utf-8'))
        record=run_task(a.task,a.output,reg,client) if a.task=='missing_runbook' else healthy_control(a.output,reg,client)
        print(json.dumps(record));return int(not record['passed'])


if __name__=='__main__':raise SystemExit(main())
