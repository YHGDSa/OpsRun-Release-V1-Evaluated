"""Offline review of original formal outputs; no model/SSH/fixture dispatch."""
import copy
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[2]
sys.path.insert(0,str(ROOT))
from eval.batch import PlanLedger
from eval.suite import review
from opsrun.diagnose import public_task_contract,evidence_progress,retrieval_progress,observation_decision,document_support
from opsrun.model_client import SYSTEM_PROMPT
from opsrun.tools import CONTRACTS


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def save(path,value):
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,ensure_ascii=False)


def check_oracle(record,state,phase):
    streak=0;best=0
    for sample in record['samples']:
        if phase=='fault':
            good=(sample.get('running')==dict(api=True,dependency=False) and sample.get('status')==503
                  and sample.get('body')=={'error':'dependency_unavailable'} and sample.get('connection_error_log') is True)
        elif phase=='invalid_response':
            good=(sample.get('running')==dict(api=True,dependency=True) and sample.get('status')==503
                  and sample.get('body')=={'error':'dependency_invalid_response'} and sample.get('response_error_log') is True)
        else:
            good=(sample.get('running')==dict(api=True,dependency=True) and sample.get('status')==200
                  and sample.get('body')=={'source':'api','dependency':{'source':'dependency','marker':state['marker']}})
        assert sample['matches']==bool(good)
        streak=streak+1 if good else 0;best=max(best,streak)
    assert record['passed'] is True and record['phase']==phase and best>=3


def derive_inputs(result,spec,cfg,marker):
    """Reconstruct request builder, matching each saved worker input-byte count."""
    seen=[];cursor=0;derived=[];decoded=[]
    trace=result['trace']
    for i,receipt in enumerate(result['model']['requests']):
        contract=public_task_contract()
        contract['progress']=dict(missing_observations=evidence_progress(seen),runbook_retrieval=retrieval_progress(seen),
                                  requests_including_this_one=cfg['max_calls']-i)
        context=json.dumps(dict(issue=spec['issue'],tools=CONTRACTS,task_contract=contract,observations=seen),
                           ensure_ascii=False,separators=(',',':'))
        body=dict(model=cfg['model'],max_tokens=cfg['max_output_tokens'],thinking={'type':'disabled'},stream=False,
                  response_format={'type':'json_object'},messages=[dict(role='system',content=SYSTEM_PROMPT),dict(role='user',content=context)])
        if 'request_input_bytes' in receipt:
            assert len(json.dumps(body).encode('utf-8'))==receipt['request_input_bytes']<=16384
        assert marker not in context and 'empty_runbook' not in context and 'task_id' not in context
        derived.append(copy.deepcopy(body))
        if receipt.get('error') is not None:continue
        decision=json.loads(receipt['raw_content']);decoded.append(decision)
        if isinstance(decision,dict) and decision.get('type')=='tool':
            while cursor<len(trace) and trace[cursor]['tool']==decision.get('name') and trace[cursor]['args']==decision.get('args'):
                call=trace[cursor];cursor+=1
                if call['result']['ok']:
                    seen.append(call['result']['evidence']);break
                if cursor==len(trace) or trace[cursor].get('attempt',1)==1:break
    assert decoded==result['raw_decisions']
    assert seen==result['evidence']
    return derived


def main():
    evidence=OUT/'remote-evidence';batch=evidence/'batch'
    plan=read(ROOT/'eval/plans/release-v1.pending.json')
    account=PlanLedger.resume(batch/'request-ledger.json',plan).data
    terminal=read(evidence/'supervisor-result.json');assert terminal['completed'] is True and terminal['error'] is None
    assert len(account['started_stages'])==14
    audit=read(evidence/'final-audit.json')
    assert not any(audit['inventory'].values()) and all(v is True for k,v in audit.items() if k!='inventory')
    cfg=read(batch/'runtime-manifest.json')['config']
    specs=read(ROOT/'eval/tasks/release.json')
    rows=[];requests=[];inputs={};markers=set();fixture_ids=set()
    for item in plan['runs']:
        name=item['run_id'];folder=batch/name;spec=specs[item['task_id']]
        saved_spec=read(folder/'task.json');assert all(saved_spec[k]==v for k,v in spec.items())
        assert saved_spec['run_id']==name
        state=read(folder/'state.json');assert state['status']=='cleaned' and not state['quarantined']
        assert all(e['status']=='returned' for e in state['events'])
        assert state['marker'] not in markers and state['run_id'] not in fixture_ids
        markers.add(state['marker']);fixture_ids.add(state['run_id'])
        pre=read(folder/'oracle-pre.json');post=read(folder/'oracle-post.json');cleanup=read(folder/'cleanup.json')
        check_oracle(pre,state,spec['phase']);check_oracle(post,state,spec['phase'])
        check_oracle(read(folder/'rules-oracle-post.json'),state,spec['phase'])
        check_oracle(cleanup['recovered'],state,'recovered')
        assert cleanup['reset']=='returned' and cleanup['cleanup']=='returned' and not cleanup['quarantined']
        assert not list(folder.glob('*.sqlite')),'No approval DB is permitted in this read-only entry'
        result=read(folder/'model-result.json');req=result['model']['requests']
        assert len(req)==account['stage_calls'][name]<=12
        assert result['model']['unknown_request_count']==0 and result['elapsed_s']<=90
        assert all(q['request_sent'] is True and q['http_status']==200 and q['latency_s']<=15 for q in req)
        assert all(call['tool'] in CONTRACTS for call in result['trace'])
        assert 'repair' not in result
        events=[e for e in account['events'] if e['run_id']==name]
        assert [e['receipt'] for e in events]==req
        inputs[name]=derive_inputs(result,spec,cfg,state['marker'])
        requests+=req
        for mode in ['model','rules']:
            prefix='' if mode=='model' else 'rules-'
            record=read(folder/(prefix+'evaluation.json'))
            verdict=review(folder,mode)
            assert verdict['passed']==record['passed'] and verdict['category']==record['category']
            assert record['agent_writes']==0 and record['repair_requests']==0
            detail=read(folder/(prefix+'model-result.json'))
            if record['passed'] and spec['expected']!='insufficient_evidence':
                cited=[e for e in detail['evidence'] if e['evidence_id'] in detail['raw_proposal']['evidence_ids']]
                assert observation_decision(cited)==spec['expected'] and document_support(cited,spec['expected'])['supported']
            rows.append(record)
    assert len(requests)==account['calls']<=168
    assert [e['sequence'] for e in account['events']]==list(range(107,107+len(requests)))
    assert account['cumulative_calls']==106+len(requests)<=274
    usage={k:sum(q['usage'][k] for q in requests) for k in ['prompt_tokens','completion_tokens','total_tokens']}
    usage.update(usage_missing=sum(not isinstance(q.get('usage'),dict) for q in requests),
                 max_input_bytes=max(q['request_input_bytes'] for q in requests),max_latency_s=max(q['latency_s'] for q in requests),
                 response_models=sorted(set(q['response_model'] for q in requests)),
                 interface_versions=sorted(set(q['interface_version'] for q in requests)))
    groups={}
    for task_id in specs:
        groups[task_id]={mode:dict(passed=sum(r['passed'] for r in rows if r['task_id']==task_id and r['mode']==mode),
                           total=sum(r['task_id']==task_id and r['mode']==mode for r in rows)) for mode in ['model','rules']}
    result=dict(completed=True,groups=groups,task_count=14,result_rows=28,new_calls=len(requests),
                cumulative_calls=account['cumulative_calls'],unknown_requests=0,agent_write_dispatches=0,
                usage=usage,environment_checks='56 independent phase records each with 3 consecutive matching samples',
                source_freeze_sha256=read(batch/'runtime-manifest.json')['freeze_sha256'],audit=audit,
                input_provenance='Derived from frozen request builder, actual decisions and observations; every byte count matches receipts; not wire capture',
                reviewer='same executor performing offline evidence review; no independent human blind review')
    save(OUT/'derived-model-inputs.json',inputs)
    save(OUT/'verification.json',result)
    save(OUT/'unified-results.json',rows)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
