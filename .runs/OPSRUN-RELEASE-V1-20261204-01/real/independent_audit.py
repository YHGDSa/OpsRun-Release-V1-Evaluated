"""Separate read-only process after terminal result; never dispatch fixture/model."""
import getpass,hashlib,json,socket,subprocess,sys
from pathlib import Path
P=json.loads(PAYLOAD_JSON)
root=Path(P['root']);base=Path(P['remote']);snapshot=base/'snapshot'
docker=['docker','--host','unix:///var/run/docker.sock']
def q(argv):return subprocess.run(argv,cwd=root,capture_output=True,text=True,check=True,timeout=30).stdout.strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert socket.gethostname()=='siencloud-Jasper-Lake-Client-Platform' and getpass.getuser()=='siencloud'
terminal=json.loads((base/'supervisor-result.json').read_text())
pre=json.loads((base/'preflight.json').read_text())
label='label=com.docker.compose.project=opsrun-r2-fixture-v01'
resources=dict(containers=q(docker+['ps','-aq','--filter',label]),networks=q(docker+['network','ls','-q','--filter',label]),port=q(['ss','-H','-ltn','sport = :18765']))
fmt='{"id":{{json .Id}},"image":{{json .Image}},"running":{{json .State.Running}},"started":{{json .State.StartedAt}},"restarts":{{json .RestartCount}}}'
protected={n:json.loads(q(docker+['container','inspect','--format',fmt,n])) for n in pre['protected_services']}
checks=dict(host_and_account=True,
 daemon_unchanged=q(docker+['info','--format','{{.ID}}'])==P['daemon_id'],
 protected_services_unchanged=protected==pre['protected_services'],
 root_deployment_unchanged=all(sha(root/n)==h for n,h in P['protected_files'].items()),
 active_registration_unchanged=sha(root/'.runs/registration.json')==P['registration_sha256'],
 old_account_unchanged=sha(root/P['history_remote'])==P['history_sha256'],
 base_image_unchanged=q(docker+['image','inspect','--format','{{.Id}}','python:3.12.8-slim-bookworm'])==pre['base_image']['id'],
 resources_empty=not any(resources.values()))
manifest=json.loads((snapshot/'eval/plans/release-v1.freeze.json').read_text())
assert sha(snapshot/'eval/plans/release-v1.freeze.json')==P['freeze_sha256']
assert all(sha(snapshot/name)==want for name,want in manifest['files'].items())
plan=json.loads((snapshot/'eval/plans/release-v1.pending.json').read_text())
ledger=json.loads((base/'batch/request-ledger.json').read_text())
assert ledger['plan']==plan and ledger['history_calls']==106
assert ledger['calls']==len(ledger['events'])==sum(ledger['stage_calls'].values())
assert ledger['cumulative_calls']==106+ledger['calls']
assert [e['sequence'] for e in ledger['events']]==list(range(107,107+ledger['calls']))
assert set(ledger['stage_calls'])=={r['run_id'] for r in plan['runs']}
assert all(0<=ledger['stage_calls'][r['run_id']]<=r['max_calls'] for r in plan['runs'])
checks['frozen_135_files_unchanged']=len(manifest['files'])==135
checks['no_unknown_requests']=all(e['status']=='returned' for e in ledger['events'])
checks['within_approved_budget']=ledger['calls']<=168 and ledger['cumulative_calls']<=274
result=dict(passed=all(checks.values()),checks=checks,inventory=resources,new_calls=ledger['calls'],
 cumulative_calls=ledger['cumulative_calls'],supervisor_completed=terminal['completed'],
 finished_runs=len(list((base/'batch').glob('*/evaluation.json'))),
 reviewer_process='separate read-only SSH process after supervisor terminal record',
 request_sequences=[ledger['events'][0]['sequence'],ledger['events'][-1]['sequence']] if ledger['events'] else [])
print(json.dumps(result))
