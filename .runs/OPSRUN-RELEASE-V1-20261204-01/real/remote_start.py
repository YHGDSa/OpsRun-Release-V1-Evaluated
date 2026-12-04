import base64,getpass,hashlib,io,json,os,socket,stat,subprocess,zipfile
from pathlib import Path
P=json.loads(PAYLOAD_JSON)
root=Path(P['root']);base=Path(P['remote']);snapshot=base/'snapshot'
docker=['docker','--host','unix:///var/run/docker.sock']
python=str(root/'.venv-r5/bin/python')
def q(argv):return subprocess.run(argv,cwd=root,check=True,capture_output=True,text=True,timeout=30).stdout.strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,value):
 with p.open('x',encoding='utf-8') as f:
  json.dump(value,f,indent=2,ensure_ascii=False);f.flush();os.fsync(f.fileno())
assert socket.gethostname()==P['preflight']['host'] and getpass.getuser()==P['preflight']['user']
assert root.resolve()==root and base.parent.resolve()==base.parent and not base.exists() and not base.is_symlink()
assert q(docker+['info','--format','{{.ID}}'])==P['daemon_id']
assert sha(root/'.runs/registration.json')==P['registration_sha256']
assert sha(root/P['history_remote'])==P['history_sha256']
assert all(sha(root/n)==h for n,h in P['protected_files'].items())
label='label=com.docker.compose.project=opsrun-r2-fixture-v01'
assert not q(docker+['ps','-aq','--filter',label]) and not q(docker+['network','ls','-q','--filter',label])
assert not q(['ss','-H','-ltn','sport = :18765'])
assert q(docker+['image','inspect','--format','{{.Id}}','python:3.12.8-slim-bookworm'])==P['preflight']['base_image']['id']
key=Path('/home/siencloud/.config/opsrun/deepseek-api-key').lstat()
assert stat.S_ISREG(key.st_mode) and stat.S_IMODE(key.st_mode)==0o600 and key.st_uid==os.getuid()
data=base64.b64decode(P.pop('archive_b64'));assert hashlib.sha256(data).hexdigest()==P['archive_sha256']
base.mkdir(mode=0o700);snapshot.mkdir(mode=0o700)
with zipfile.ZipFile(io.BytesIO(data)) as z:
 assert z.testzip() is None
 for entry in z.infolist():
  target=snapshot/entry.filename
  assert target.resolve().is_relative_to(snapshot) and not entry.is_dir()
  assert stat.S_IFMT(entry.external_attr>>16)!=stat.S_IFLNK
  target.parent.mkdir(parents=True,exist_ok=True)
  with target.open('xb') as f:f.write(z.read(entry))
assert sha(snapshot/'eval/plans/release-v1.freeze.json')==P['freeze_sha256']
freeze=json.loads((snapshot/'eval/plans/release-v1.freeze.json').read_text())
for name,want in freeze['files'].items():assert sha(snapshot/name)==want,name
digest=hashlib.sha256()
for p in sorted((p for p in (snapshot/'eval').rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'),key=lambda p:p.relative_to(snapshot).as_posix()):
 digest.update(p.relative_to(snapshot).as_posix().encode()+b'\0');digest.update(p.read_bytes()+b'\0')
assert digest.hexdigest()==P['snapshot_bundle']
save(base/'preflight.json',P['preflight'])
save(base/'approval.json',P['approval'])
history=json.loads((root/P['history_remote']).read_text());save(base/'history.json',history)
reg=json.loads((root/'.runs/registration.json').read_text())
reg.update(bundle_sha256=P['snapshot_bundle'],release_batch='OPSRUN-RELEASE-V1-20261204-01',
           release_authorization=dict(source=P['approval']['user_authorization_source'],tasks=14,model_requests=168,agent_writes=0))
reg['allowed_actions']=list(dict.fromkeys(reg['allowed_actions']+['inject_response']))
save(base/'registration.json',reg)
P.pop('supervisor') if False else None
supervisor=P.pop('supervisor')
with (base/'supervisor.py').open('x',encoding='utf-8') as f:f.write(supervisor)
save(base/'control-manifest.json',P)
# Both an immutable snapshot and a before/after audit are persisted before dispatch.
save(base/'launch-intent.json',dict(snapshot=str(snapshot),freeze_sha256=P['freeze_sha256']))
env=dict(os.environ,PYTHONPATH=str(snapshot),PYTHONDONTWRITEBYTECODE='1',LANGCHAIN_TRACING_V2='false',LANGSMITH_TRACING='false')
env.pop('OPSRUN_API_KEY',None)
with (base/'supervisor.log').open('xb') as log:
 process=subprocess.Popen([python,'-B',str(base/'supervisor.py')],cwd=snapshot,env=env,
                          stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
save(base/'launch.json',dict(pid=process.pid,python=python,snapshot=str(snapshot)))
print(json.dumps(dict(launched=True,pid=process.pid,remote=str(base),snapshot_bundle=P['snapshot_bundle'])))
