import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
REMOTE = '/home/siencloud/opsrun-fixture-r2-v01/.runs/OPSRUN-RELEASE-V1-20261204-01'


def read(path): return json.loads(path.read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def payload():
    plan=read(ROOT/'eval/plans/release-v1.pending.json')
    old=read(ROOT/'.runs/OPSRUN-EMPTY-RETRIEVAL-20261204-01/real/remote-evidence/manifest.json')
    return dict(remote=REMOTE,root='/home/siencloud/opsrun-fixture-r2-v01',
        registration_sha256=old['registration_sha256'],daemon_id='221fbb7e-ce47-43f3-af6f-862d133dd9ca',
        protected_files=old['deployed_before'],deployed_fixture_bundle=old['deployed_fixture_bundle'],
        history_remote='.runs/OPSRUN-EMPTY-RETRIEVAL-20261204-01/real/request-ledger.json',
        history_sha256=sha(ROOT/plan['history_source']),history_digest=plan['history_digest'],
        freeze_sha256=sha(ROOT/'eval/plans/release-v1.freeze.json'))


def invoke(script, name):
    with (OUT/(name+'-intent.json')).open('x',encoding='utf-8') as h:
        json.dump(dict(script_sha256=hashlib.sha256(script.encode()).hexdigest()),h)
    proc=subprocess.run(['ssh.exe','-T','-o','ClearAllForwardings=yes','-o','BatchMode=yes','-o','IdentitiesOnly=yes',
        '-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=20','agentmemory-hub','python3 -B -'],
        input=script.encode('utf-8'),capture_output=True,timeout=100)
    with (OUT/(name+'-transport.json')).open('x',encoding='utf-8') as h:
        json.dump(dict(returncode=proc.returncode,stdout=proc.stdout.decode('utf-8',errors='replace'),
                       stderr=proc.stderr.decode('utf-8',errors='replace')),h,indent=2)
    if proc.returncode: raise RuntimeError('SSH/remote failed; inspect '+name+'-transport.json')
    return json.loads(proc.stdout)


def preflight():
    script=(OUT/'remote_preflight.py').read_text(encoding='utf-8').replace('PAYLOAD_JSON',repr(json.dumps(payload())))
    result=invoke(script,'preflight')
    with (OUT/'preflight.json').open('x',encoding='utf-8') as h:json.dump(result,h,indent=2)
    print(json.dumps(result,indent=2))


def start():
    sys.path.insert(0,str(ROOT))
    from eval.release import verify_freeze
    from eval.fixtures.docker_client import bundle_hash
    verify_freeze(ROOT/'eval/plans/release-v1.freeze.json')
    archive=ROOT/'artifacts/opsrun-release-v1-local.zip'
    assert sha(archive)=='0d7e48e656a7131dced32554b6ad0afaafc8eef3f90d9f97fd570c24ac50aaa5'
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
    data=payload() | dict(approval=read(OUT/'approval.json'),preflight=read(OUT/'preflight.json'),
        archive_sha256=sha(archive),archive_b64=base64.b64encode(archive.read_bytes()).decode(),
        snapshot_bundle=bundle_hash(ROOT),supervisor=(OUT/'remote_supervisor.py').read_text(encoding='utf-8'))
    script=(OUT/'remote_start.py').read_text(encoding='utf-8').replace('PAYLOAD_JSON',repr(json.dumps(data)))
    result=invoke(script,'start')
    print(json.dumps(result))


def status(label):
    script='''import json
from pathlib import Path
base=Path(REMOTE)
result={}
for name in ['launch.json','supervisor-result.json','final-audit.json','batch/request-ledger.json']:
 p=base/name
 if p.exists():
  data=json.loads(p.read_text())
  if name.endswith('request-ledger.json'):
   data={k:data[k] for k in ['calls','cumulative_calls','started_stages','stage_calls']}
  result[name]=data
results=[]
for p in sorted((base/'batch').glob('*/evaluation.json')):
 d=json.loads(p.read_text());results.append({k:d.get(k) for k in ['run_id','task_id','passed','category','error','model_requests']})
result['tasks']=results
print(json.dumps(result))
'''.replace('REMOTE',repr(REMOTE))
    result=invoke(script,label)
    print(json.dumps(result,indent=2))


def collect(label):
    script='''import base64,json
from pathlib import Path
base=Path(REMOTE)
assert (base/'supervisor-result.json').exists(),'still running'
files={}
for folder in ['batch']:
 for p in (base/folder).rglob('*'):
  if p.is_file() and not p.is_symlink():files[p.relative_to(base).as_posix()]=base64.b64encode(p.read_bytes()).decode()
for name in ['approval.json','registration.json','history.json','preflight.json','runtime-preflight.json','launch.json','supervisor-result.json','final-audit.json','supervisor.log','supervisor.py','control-manifest.json']:
 p=base/name
 if p.exists():files[name]=base64.b64encode(p.read_bytes()).decode()
print(json.dumps(files))
'''.replace('REMOTE',repr(REMOTE))
    result=invoke(script,label)
    dest=OUT/'remote-evidence';dest.mkdir(exist_ok=False)
    for name,b64 in result.items():
        path=dest/name
        assert path.resolve().is_relative_to(dest.resolve())
        path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(base64.b64decode(b64))
    print(json.dumps(dict(files=len(result),destination=str(dest))))


def inspect_completed(label):
    script='''import json
from pathlib import Path
base=Path(REMOTE)/'batch'
results={}
for p in sorted(base.glob('*/evaluation.json')):
 folder=p.parent
 result=json.loads((folder/'model-result.json').read_text())
 results[folder.name]={'evaluation':json.loads(p.read_text()),'rules':json.loads((folder/'rules-evaluation.json').read_text()),
 'model_result':result}
print(json.dumps(results))
'''.replace('REMOTE',repr(REMOTE))
    result=invoke(script,label)
    with (OUT/(label+'.json')).open('x',encoding='utf-8') as h:json.dump(result,h,indent=2)
    for name,record in result.items():
        r=record['model_result']
        print(json.dumps(dict(run_id=name,passed=record['evaluation']['passed'],rules_passed=record['rules']['passed'],
             raw_proposal=r['raw_proposal'],stop_reason=r['stop_reason'],validation=r['validation'],
             sources=[dict(id=e['evidence_id'],source=e['source'],target=e['target']) for e in r['evidence']]),ensure_ascii=False))


def independent_audit(label):
    script=(OUT/'independent_audit.py').read_text(encoding='utf-8').replace('PAYLOAD_JSON',repr(json.dumps(payload())))
    result=invoke(script,label)
    with (OUT/'independent-audit.json').open('x',encoding='utf-8') as h:json.dump(result,h,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    op=sys.argv[1]
    if op=='preflight':preflight()
    elif op=='start':start()
    elif op=='status':status(sys.argv[2])
    elif op=='collect':collect(sys.argv[2])
    elif op=='inspect':inspect_completed(sys.argv[2])
    elif op=='audit':independent_audit(sys.argv[2] if len(sys.argv)>2 else 'independent-audit')
    else:raise ValueError(op)
