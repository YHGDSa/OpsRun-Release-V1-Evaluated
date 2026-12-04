"""Smoke then two model tasks, cumulative budget starts at historical five."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path('/home/siencloud/opsrun-fixture-r2-v01')
OUT = ROOT/'.runs'/sys.argv[1]
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
os.environ['LANGSMITH_TRACING']='false'
os.environ['LANGCHAIN_TRACING_V2']='false'
from eval.fixtures.docker_client import Docker, bundle_hash
from opsrun.tools import Tools
from scripts.model_rerun_support import AuditedClient, RequestLedger, validate_smoke_decision, smoke_then_tasks
from opsrun.model_graph import run_model

manifest=json.loads((OUT/'transfer-manifest.json').read_text())['after']
cfg=json.loads((ROOT/'config/deepseek-readonly.json').read_text())
history=ROOT/'.runs/r8-first-model/round-summary.json'
old=json.loads(history.read_text())
assert old['round_request_attempts']==old['confirmed_model_requests']==5 and old['unknown_requests']==0
ledger=RequestLedger(OUT/'request-ledger.json',hashlib.sha256(history.read_bytes()).hexdigest())
smoke_result=None
results=[]


def save(name, value):
    path=OUT/name
    if path.exists():raise RuntimeError('evidence exists; never replay')
    path.write_text(json.dumps(value,indent=2),encoding='utf-8')


def intact():
    for name,h in manifest.items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,name
    assert bundle_hash()=='bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c'


def fixture(scenario,state,op,phase=None,stage=''):
    intact()
    args=['python3','-B','-m','eval.fixtures.cli',op,'--registration',str(OUT/'registration.json'),'--state',str(state)]
    if phase:args += ['--phase',phase]
    start=dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        r=subprocess.run(args,capture_output=True,text=True,timeout=320)
        record={'args':args,'started_utc':start,'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    except subprocess.TimeoutExpired:
        record={'args':args,'started_utc':start,'returncode':None,'stdout':'','stderr':'unknown operation result; do not replay'}
    save(scenario+'-'+op+('-'+phase if phase else '')+stage+'.json',record)
    print(json.dumps({'scenario':scenario,'operation':op,'phase':phase,'returncode':record['returncode']}),flush=True)
    if record['returncode']!=0:raise RuntimeError('fixture operation failed; inspect saved record')


save('model-config.json',dict(cfg,batch_allocation={'historical':5,'smoke':1,'healthy':9,'fault':9,'cumulative_limit':24}))

def smoke():
    ledger.begin('smoke')
    client=AuditedClient(dict(cfg,max_calls=1),round_ledger=ledger)
    decision=None;error=None
    try:
        decision=client.request('Single synthetic readonly smoke. Return exactly one allowed tool decision with schema-valid arguments; no diagnosis and no IO execution.',
                                __import__('opsrun.tools',fromlist=['CONTRACTS']).CONTRACTS,[],15)
    except Exception as exc:error=type(exc).__name__
    record=client.records[-1] if client.records else {}
    result={'passed':error is None and record.get('http_status')==200
            and record.get('finish_reason')=='stop' and record.get('request_sent') is True
            and validate_smoke_decision(decision),'raw_decision':decision,
            'error':error,'model':client.metadata(),'tool_executed':False}
    save('smoke-result.json',result)
    return result

def tasks():
    for scenario in ['healthy','fault']:
        state=OUT/(scenario+'-state.json')
        primary,reset_error,cleanup_error=None,None,None
        try:
            fixture(scenario,state,'init');fixture(scenario,state,'build');fixture(scenario,state,'prepare')
            if scenario=='fault':fixture(scenario,state,'inject-fault')
            fixture(scenario,state,'verify','healthy' if scenario=='healthy' else 'fault')
            binding=json.loads(state.read_text())
            registration=json.loads((OUT/'registration.json').read_text())
            intact()
            ledger.begin(scenario)
            task_cfg=dict(cfg,max_calls=9)
            client=AuditedClient(task_cfg,round_ledger=ledger)
            tools=Tools(Docker(),registration,binding,budget=12,seconds=cfg['task_seconds'])
            started=dt.datetime.now(dt.timezone.utc).isoformat()
            result=run_model(tools,client)
            result['execution_context']={'started_utc':started,'ended_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
                  'config_sha256':hashlib.sha256((ROOT/'config/deepseek-readonly.json').read_bytes()).hexdigest(),
                  'application_manifest_sha256':hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()}
            save(scenario+'-model-result.json',result)
            results.append(result)
            print(json.dumps({'scenario':scenario,'conclusion':result['conclusion'],'stop_reason':result['stop_reason'],
                              'requests':len(client.records),'confirmed_sent':result['model']['actual_request_count']}),flush=True)
            fixture(scenario,state,'verify','healthy' if scenario=='healthy' else 'fault',stage='-post')
        except Exception as exc:
            primary=type(exc).__name__+': '+str(exc)
        finally:
            if state.exists():
                s=json.loads(state.read_text())
                if s['status'] in ('ready','fault') and not s['quarantined']:
                    try:
                        fixture(scenario,state,'reset');fixture(scenario,state,'verify','recovered')
                    except Exception as exc:reset_error=type(exc).__name__+': '+str(exc)
                s=json.loads(state.read_text())
                if s.get('containers') and s.get('network_id') and s['status'] in ('ready','fault','operation_failed','reset_failed'):
                    try:fixture(scenario,state,'cleanup')
                    except Exception as exc:cleanup_error=type(exc).__name__+': '+str(exc)
            save(scenario+'-completion.json',{'primary_error':primary,'reset_error':reset_error,'cleanup_error':cleanup_error,
                 'round_request_attempts':ledger['calls']})
        if primary or reset_error or cleanup_error:
            break
        # Do not spend a second scenario request if credentials/authorization were rejected.
        if any(q.get('error') or q.get('request_sent')=='unknown' or q.get('http_status')!=200 for q in result['model']['requests']):break

smoke_result=smoke_then_tasks(smoke,tasks)

usage=[q['usage'] for q in smoke_result['model']['requests'] if isinstance(q.get('usage'),dict)]
for result in results:
    usage.extend(q['usage'] for q in result['model']['requests'] if isinstance(q.get('usage'),dict))
input_tokens=sum(u.get('prompt_tokens',0) for u in usage)
output_tokens=sum(u.get('completion_tokens',0) for u in usage)
total=sum(u.get('total_tokens',0) for u in usage)
save('round-summary.json',{'scenario_attempts':len(results),'requested_scenarios':2,'repetitions_per_scenario':1,
     'historical_request_attempts':5,'new_request_attempts':ledger['calls']-5,'smoke_passed':smoke_result['passed'],'cumulative_request_attempts':ledger['calls'],'confirmed_model_requests':smoke_result['model']['actual_request_count']+sum(r['model']['actual_request_count'] for r in results),
     'unknown_requests':smoke_result['model']['unknown_request_count']+sum(r['model']['unknown_request_count'] for r in results),
     'reported_prompt_tokens':input_tokens,'reported_completion_tokens':output_tokens,'reported_total_tokens':total,
     'usage_missing_requests':sum(not isinstance(q.get('usage'),dict) for r in results for q in r['model']['requests']),
     'posthoc_peak_cache_miss_usd_estimate':(input_tokens*.3+output_tokens*1.2)/1000000,
     'posthoc_token_reference':200000,'posthoc_usd_reference':1,'not_a_bill_or_server_hard_limit':True,
     'model_results':[{'scenario':s,'conclusion':r['conclusion'],'stop_reason':r['stop_reason']} for s,r in zip(['healthy','fault'],results)]})
