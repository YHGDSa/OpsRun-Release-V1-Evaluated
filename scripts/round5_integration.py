"""Authorized R5 transfer/controller; fixture resources and boundaries unchanged."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
files = {}
for folder in ['opsrun', 'runbooks']:
    for p in (ROOT / folder).rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts:
            files[p.relative_to(ROOT).as_posix()] = base64.b64encode(p.read_bytes()).decode()
files['requirements.lock'] = base64.b64encode((ROOT/'requirements.lock').read_bytes()).decode()
payload = json.dumps(files)
remote = '''import os,json,base64,hashlib,subprocess,sys
from pathlib import Path
root=Path('/home/siencloud/opsrun-fixture-r2-v01');os.chdir(root)
files=json.loads(PAYLOAD)
out=root/'.runs/r5';out.mkdir(exist_ok=False)
manifest={}
for name,encoded in files.items():
 p=root/name;data=base64.b64decode(encoded)
 assert p.resolve().is_relative_to(root)
 assert not p.exists(),'refuse unreviewed overwrite: '+name
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 assert p.read_bytes()==data
 manifest[name]=hashlib.sha256(data).hexdigest()
(out/'transfer-manifest.json').write_text(json.dumps(manifest,indent=2))
def command(args,timeout=90):
 r=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
 return {'args':args,'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
def checked(args,timeout=90):
 r=command(args,timeout)
 if r['returncode']:raise RuntimeError(json.dumps(r))
 return r
checked(['python3','-m','venv','.venv-r5'])
setup=command(['.venv-r5/bin/python','-m','pip','install','--retries','0','--timeout','20','-r','requirements.lock'],180)
(out/'dependency-install.json').write_text(json.dumps(setup))
assert setup['returncode']==0,'dependency setup failed'
from eval.fixtures.docker_client import bundle_hash
from eval.fixtures.lifecycle import registration_hash
reg=json.loads((root/'.runs/registration.json').read_text())
assert reg['bundle_sha256']==bundle_hash(),'existing fixture binding changed'
# New registration/state paths retain reviewed resource scope; fixture bytes unchanged.
(out/'registration.json').write_text(json.dumps(reg))
records=[]
for scenario in ['healthy','fault']:
 state=out/(scenario+'.json')
 def fixture(op):
  r=command(['python3','-B','-m','eval.fixtures.cli',op,'--registration',str(out/'registration.json'),'--state',str(state)],320)
  records.append({'scenario':scenario,'operation':op,**r})
  (out/'operations.json').write_text(json.dumps(records,indent=2))
  if r['returncode']:raise RuntimeError('fixture '+op+' failed')
 try:
  fixture('init');fixture('build');fixture('prepare')
  if scenario=='fault':fixture('inject-fault')
  for mode in ['rules','graph']:
   target=out/(scenario+'-'+mode+'.json')
   r=checked(['.venv-r5/bin/python','-B','-m','opsrun.cli','--mode',mode,'--registration',str(out/'registration.json'),'--state',str(state),'--output',str(target)])
   result=json.loads(target.read_text())
   expected='healthy' if scenario=='healthy' else 'dependency_stopped'
   result['review']={'reviewer':'controller rule check; human/assistant semantic review pending','expected':expected,'matches':result['conclusion']==expected}
   target.write_text(json.dumps(result,indent=2))
 finally:
  if state.exists():
   current=json.loads(state.read_text())
   if current['status'] in ['ready','fault']:fixture('reset')
   if current.get('containers'):fixture('cleanup')
print(json.dumps({'records':{p.name:json.loads(p.read_text()) for p in out.glob('*.json') if p.name not in ['healthy.json','fault.json','registration.json']}}))
'''.replace('PAYLOAD',repr(payload))
ssh=['ssh.exe','-T','-o','ClearAllForwardings=yes','-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=20','agentmemory-hub','python3 -B -']
r=subprocess.run(ssh,input=remote.encode(),capture_output=True,timeout=900)
out=ROOT/'.runs/round5'
(out/'integration-transport.json').write_text(json.dumps({'returncode':r.returncode,'stdout':r.stdout.decode(errors='replace'),'stderr':r.stderr.decode(errors='replace')},indent=2),encoding='utf-8')
if r.returncode==0:
    records=json.loads(r.stdout)['records']
    for name,record in records.items():
        (out/name).write_text(json.dumps(record,indent=2),encoding='utf-8')
print(json.dumps({'returncode':r.returncode,'saved':str(out),'error':r.stderr.decode(errors='replace')[-1000:]}))
