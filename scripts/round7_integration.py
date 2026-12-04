"""R7 transfer harness; all remote writes limited to user-authorized project."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.runs/round7'
OUT.mkdir(exist_ok=True)
manifest=json.loads((ROOT/'.runs/round6/local-budget-fix-manifest.json').read_text())
for name, item in manifest['files'].items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==item['sha256'],name
files={}
for folder in ['opsrun','runbooks']:
    for path in (ROOT/folder).rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            files[path.relative_to(ROOT).as_posix()]=path.read_bytes()
files['requirements.lock']=(ROOT/'requirements.lock').read_bytes()
registration=ROOT/'.runs/integration-r4/remote-evidence/registration-fixed.json'
controller=(ROOT/'scripts/round7_remote.py').read_text(encoding='utf-8')
payload={'files':{n:base64.b64encode(raw).decode() for n,raw in files.items()},
         'expected_hashes':{n:hashlib.sha256(raw).hexdigest() for n,raw in files.items()},
         'old_hashes':json.loads((ROOT/'.runs/round5/transfer-manifest.json').read_text()),
         'daemon_id':json.loads(registration.read_text())['daemon_id'],
         'fixture_bundle':json.loads(registration.read_text())['bundle_sha256'],
         'registration_sha256':hashlib.sha256(registration.read_bytes()).hexdigest(),
         'controller_sha256':hashlib.sha256((ROOT/'scripts/round7_remote.py').read_bytes()).hexdigest()}
verified = OUT/'registration-preflight.json'
if verified.exists():
    current = json.loads(verified.read_text())
    assert current['registration'] == json.loads(registration.read_text()), 'registration scope changed'
    payload['registration_sha256'] = current['sha256']
ssh=['ssh.exe','-T','-o','ClearAllForwardings=yes','-o','BatchMode=yes','-o','IdentitiesOnly=yes',
     '-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=20','agentmemory-hub','python3 -B -']
if sys.argv[1:] == ['collect']:
    controller="""from pathlib import Path
import json,base64
root=Path('/home/siencloud/opsrun-fixture-r2-v01/.runs/r7')
print(json.dumps({p.relative_to(root).as_posix():base64.b64encode(p.read_bytes()).decode() for p in root.rglob('*') if p.is_file()}))
"""
else:
    controller=controller.replace('PAYLOAD_JSON',repr(json.dumps(payload)))
label='collect' if sys.argv[1:] == ['collect'] else 'execute-verified' if verified.exists() else 'execute'
assert not (OUT/(label+'-transport.json')).exists(),'do not overwrite transport evidence'
p=subprocess.run(ssh,input=controller.encode('utf-8'),capture_output=True,timeout=900)
(OUT/(label+'-transport.json')).write_text(json.dumps({'returncode':p.returncode,
    'stdout':p.stdout.decode(errors='replace'),'stderr':p.stderr.decode(errors='replace')},indent=2),encoding='utf-8')
if label=='collect' and p.returncode==0:
    for name,encoded in json.loads(p.stdout).items():
        dest=OUT/'remote-evidence'/name
        assert dest.resolve().is_relative_to((OUT/'remote-evidence').resolve())
        dest.parent.mkdir(parents=True,exist_ok=True)
        assert not dest.exists(),'do not overwrite collected evidence'
        dest.write_bytes(base64.b64decode(encoded))
print(json.dumps({'returncode':p.returncode,'saved':str(OUT),
    'stdout_summary':p.stdout.decode(errors='replace')[-2000:] if label!='collect' else 'evidence collected',
    'stderr':p.stderr.decode(errors='replace')[-3000:]}))
