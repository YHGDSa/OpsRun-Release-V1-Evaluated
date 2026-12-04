import getpass,hashlib,json,os,platform,shutil,socket,stat,subprocess
from pathlib import Path
P=json.loads(PAYLOAD_JSON)
root=Path(P['root']);out=Path(P['remote'])
docker=['docker','--host','unix:///var/run/docker.sock']
python=str(root/'.venv-r5/bin/python')
def q(argv):return subprocess.run(argv,cwd=root,capture_output=True,text=True,check=True,timeout=30).stdout.strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canonical(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
assert socket.gethostname()=='siencloud-Jasper-Lake-Client-Platform' and getpass.getuser()=='siencloud'
assert root.resolve()==root and root.is_dir() and not out.exists() and not out.is_symlink()
registration=root/'.runs/registration.json'
assert sha(registration)==P['registration_sha256']
reg=json.loads(registration.read_text());assert q(docker+['info','--format','{{.ID}}'])==P['daemon_id']==reg['daemon_id']
assert all(sha(root/n)==h for n,h in P['protected_files'].items())
history=root/P['history_remote'];account=json.loads(history.read_text())
assert sha(history)==P['history_sha256'] and canonical(account)==P['history_digest']
assert account['cumulative_calls']==106 and all(e['status']=='returned' for e in account['events'])
label='label=com.docker.compose.project=opsrun-r2-fixture-v01'
inventory=dict(containers=q(docker+['ps','-aq','--filter',label]),networks=q(docker+['network','ls','-q','--filter',label]),port=q(['ss','-H','-ltn','sport = :18765']))
assert not any(inventory.values())
for service in ['api','dependency']:assert not q(docker+['ps','-aq','--filter','name=^/opsrun-r2-fixture-v01-'+service+'$'])
assert not q(docker+['network','ls','-q','--filter','name=^opsrun-r2-fixture-v01-isolated$'])
fmt='{"id":{{json .Id}},"image":{{json .Image}},"running":{{json .State.Running}},"started":{{json .State.StartedAt}},"restarts":{{json .RestartCount}}}'
protected={n:json.loads(q(docker+['container','inspect','--format',fmt,n])) for n in ['agentmemory-agentmemory-1','big-bear-firefox','dsh-harness']}
key=Path('/home/siencloud/.config/opsrun/deepseek-api-key').lstat()
assert stat.S_ISREG(key.st_mode) and stat.S_IMODE(key.st_mode)==0o600 and key.st_uid==os.getuid()
free=shutil.disk_usage(root).free;assert free>=512*1024*1024
versions=json.loads(q([python,'-c','import importlib.metadata as m,json,platform;print(json.dumps({"python":platform.python_version(),"packages":{d.metadata["Name"].lower():d.version for d in m.distributions()}}))']))
base=json.loads(q(docker+['image','inspect','--format','{"id":{{json .Id}},"repo_digests":{{json .RepoDigests}},"os":{{json .Os}},"architecture":{{json .Architecture}}}','python:3.12.8-slim-bookworm']))
print(json.dumps(dict(host=socket.gethostname(),user=getpass.getuser(),daemon_id=reg['daemon_id'],registration_sha256=sha(registration),history_calls=106,history_sha256=sha(history),protected_files=P['protected_files'],protected_services=protected,inventory=inventory,disk_free_bytes=free,credential_mode='0600',versions=versions,base_image=base,docker_version=q(docker+['version','--format','{{.Server.Version}}']),compose_version=q(docker+['compose','version','--short']),host_platform=platform.platform())))
