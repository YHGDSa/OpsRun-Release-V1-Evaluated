"""Strict R7-style transport for the user-authorized first model round."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.runs/first-model-20261203'
OUT.mkdir(exist_ok=True)
files={}
for folder in ['opsrun','runbooks']:
    for path in (ROOT/folder).rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            files[path.relative_to(ROOT).as_posix()]=path.read_bytes()
for name in ['requirements.lock','config/deepseek-readonly.json','scripts/first_model_entry.py']:
    files[name]=(ROOT/name).read_bytes()
reg=json.loads((ROOT/'.runs/round7/registration-preflight.json').read_text())
controller=(ROOT/'scripts/first_model_remote.py').read_text(encoding='utf-8')
payload={'files':{n:base64.b64encode(v).decode() for n,v in files.items()},
    'expected_hashes':{n:hashlib.sha256(v).hexdigest() for n,v in files.items()},
    'old_hashes':json.loads((ROOT/'.runs/round7/remote-evidence/transfer-manifest.json').read_text())['after'],
    'registration_sha256':reg['sha256'],'daemon_id':reg['registration']['daemon_id'],
    'fixture_bundle':reg['registration']['bundle_sha256'],
    'controller_sha256':hashlib.sha256((ROOT/'scripts/first_model_remote.py').read_bytes()).hexdigest()}
collect=sys.argv[1:]==['collect']
label='collect' if collect else 'execute'
assert not (OUT/(label+'-transport.json')).exists(),'refuse replay/overwrite'
if collect:
    controller="""import json,base64
from pathlib import Path
root=Path('/home/siencloud/opsrun-fixture-r2-v01/.runs/r8-first-model')
print(json.dumps({p.relative_to(root).as_posix():base64.b64encode(p.read_bytes()).decode() for p in root.rglob('*') if p.is_file()}))
"""
else:
    controller=controller.replace('PAYLOAD_JSON',repr(json.dumps(payload)))
    (OUT/'upload-manifest.json').write_text(json.dumps(payload['expected_hashes'],indent=2),encoding='utf-8')
ssh=['ssh.exe','-T','-o','ClearAllForwardings=yes','-o','BatchMode=yes','-o','IdentitiesOnly=yes',
     '-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=20','agentmemory-hub','python3 -B -']
r=subprocess.run(ssh,input=controller.encode('utf-8'),capture_output=True,timeout=900)
(OUT/(label+'-transport.json')).write_text(json.dumps({'returncode':r.returncode,
     'stdout':r.stdout.decode(errors='replace'),'stderr':r.stderr.decode(errors='replace')},indent=2),encoding='utf-8')
if collect and r.returncode==0:
    for name,encoded in json.loads(r.stdout).items():
        dest=OUT/'remote-evidence'/name
        assert dest.resolve().is_relative_to((OUT/'remote-evidence').resolve()) and not dest.exists()
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(base64.b64decode(encoded))
print(json.dumps({'returncode':r.returncode,'evidence_directory':str(OUT),
                  'stderr_summary':r.stderr.decode(errors='replace')[-1500:]}))
