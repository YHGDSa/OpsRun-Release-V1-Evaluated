import datetime as dt
import hashlib,json,os,platform,subprocess,sys,traceback
from pathlib import Path
base=Path(__file__).resolve().parent;snapshot=base/'snapshot'
P=json.loads((base/'control-manifest.json').read_text())
root=Path(P['root']);docker=['docker','--host','unix:///var/run/docker.sock']
sys.path.insert(0,str(snapshot))
def q(argv):return subprocess.run(argv,cwd=root,capture_output=True,text=True,check=True,timeout=30).stdout.strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,value):
 with (base/name).open('x',encoding='utf-8') as f:
  json.dump(value,f,indent=2,ensure_ascii=False);f.flush();os.fsync(f.fileno())
def inventory():
 label='label=com.docker.compose.project=opsrun-r2-fixture-v01'
 return dict(containers=q(docker+['ps','-aq','--filter',label]),networks=q(docker+['network','ls','-q','--filter',label]),port=q(['ss','-H','-ltn','sport = :18765']))
def protected():
 fmt='{"id":{{json .Id}},"image":{{json .Image}},"running":{{json .State.Running}},"started":{{json .State.StartedAt}},"restarts":{{json .RestartCount}}}'
 return {n:json.loads(q(docker+['container','inspect','--format',fmt,n])) for n in P['preflight']['protected_services']}
started=dt.datetime.now(dt.timezone.utc).isoformat()
error=None;completed=False
try:
 from eval.release import run_batch,verify_freeze
 from eval.fixtures.docker_client import bundle_hash
 verify_freeze(snapshot/'eval/plans/release-v1.freeze.json')
 assert bundle_hash()==P['snapshot_bundle']
 assert protected()==P['preflight']['protected_services'] and not any(inventory().values())
 assert q(docker+['image','inspect','--format','{{.Id}}','python:3.12.8-slim-bookworm'])==P['preflight']['base_image']['id']
 save('runtime-preflight.json',dict(python=platform.python_version(),platform=platform.platform(),
      actual_snapshot_bundle=bundle_hash(),freeze_pre_self_manifest_bundle=json.loads((snapshot/'eval/plans/release-v1.freeze.json').read_text())['fixture_bundle'],
      bundle_note='freeze metadata was measured before adding the freeze file and evidence index; uploaded full eval tree independently hashed and bound in new registration',
      base_image=P['preflight']['base_image'],code_frozen_files=135,started_utc=started))
 run_batch(snapshot/'eval/plans/release-v1.pending.json',snapshot/'eval/plans/release-v1.freeze.json',
           base/'approval.json',base/'registration.json',base/'history.json',base/'batch','model')
 completed=True
except BaseException:
 error=traceback.format_exc()
finally:
 try:
  audit=dict(inventory=inventory(),protected_services_unchanged=protected()==P['preflight']['protected_services'],
    active_registration_unchanged=sha(root/'.runs/registration.json')==P['registration_sha256'],
    root_deployment_unchanged=all(sha(root/n)==h for n,h in P['protected_files'].items()),
    old_history_unchanged=sha(root/P['history_remote'])==P['history_sha256'],
    snapshot_bundle_unchanged=bundle_hash()==P['snapshot_bundle'],
    base_image_unchanged=q(docker+['image','inspect','--format','{{.Id}}','python:3.12.8-slim-bookworm'])==P['preflight']['base_image']['id'])
  save('final-audit.json',audit)
  if any(audit['inventory'].values()) or not all(v for k,v in audit.items() if k!='inventory'):
   completed=False;error=(error or '')+'\nFinal audit failed'
 except BaseException:
  completed=False;error=(error or '')+'\nAudit exception:\n'+traceback.format_exc()
 save('supervisor-result.json',dict(completed=completed,error=error,started_utc=started,
      ended_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
print(json.dumps(dict(completed=completed,error=error)))
