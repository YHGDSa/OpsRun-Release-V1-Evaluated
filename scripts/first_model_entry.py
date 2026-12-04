"""Exactly two first-pass readonly tasks; trusted fixture/Oracle side controller."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path('/home/siencloud/opsrun-fixture-r2-v01')
OUT = ROOT/'.runs/r8-first-model'
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
os.environ['LANGSMITH_TRACING']='false'
os.environ['LANGCHAIN_TRACING_V2']='false'
from eval.fixtures.docker_client import Docker, bundle_hash
from opsrun.tools import Tools
from opsrun.model_client import ModelClient
from opsrun.model_graph import run_model

manifest=json.loads((OUT/'transfer-manifest.json').read_text())['after']
cfg=json.loads((ROOT/'config/deepseek-readonly.json').read_text())
ledger={'calls':0}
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


save('model-config.json',cfg)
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
        client=ModelClient(cfg,round_ledger=ledger)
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
    if any(q.get('http_status') in (401,403) for q in result['model']['requests']):break

usage=[]
for result in results:
    usage.extend(q['usage'] for q in result['model']['requests'] if isinstance(q.get('usage'),dict))
input_tokens=sum(u.get('prompt_tokens',0) for u in usage)
output_tokens=sum(u.get('completion_tokens',0) for u in usage)
total=sum(u.get('total_tokens',0) for u in usage)
save('round-summary.json',{'scenario_attempts':len(results),'requested_scenarios':2,'repetitions_per_scenario':1,
     'round_request_attempts':ledger['calls'],'confirmed_model_requests':sum(r['model']['actual_request_count'] for r in results),
     'unknown_requests':sum(r['model']['unknown_request_count'] for r in results),
     'reported_prompt_tokens':input_tokens,'reported_completion_tokens':output_tokens,'reported_total_tokens':total,
     'usage_missing_requests':sum(not isinstance(q.get('usage'),dict) for r in results for q in r['model']['requests']),
     'posthoc_peak_cache_miss_usd_estimate':(input_tokens*.3+output_tokens*1.2)/1000000,
     'posthoc_token_reference':200000,'posthoc_usd_reference':1,'not_a_bill_or_server_hard_limit':True,
     'model_results':[{'scenario':s,'conclusion':r['conclusion'],'stop_reason':r['stop_reason']} for s,r in zip(['healthy','fault'],results)]})
