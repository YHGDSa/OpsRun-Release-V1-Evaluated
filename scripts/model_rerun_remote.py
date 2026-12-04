"""R7-style bounded transfer and first-model controller; never calls agy."""
import base64
import datetime as dt
import getpass
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

ROOT = Path('/home/siencloud/opsrun-fixture-r2-v01')
D = ['docker', '--host', 'unix:///var/run/docker.sock']
PROJECT = 'opsrun-r2-fixture-v01'
PY = str(ROOT / '.venv-r5/bin/python')
payload = json.loads(PAYLOAD_JSON)


def command(args, timeout=30):
    start = dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return {'args': args, 'started_utc': start, 'ended_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
                'returncode': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr}
    except subprocess.TimeoutExpired:
        return {'args': args, 'started_utc': start, 'returncode': None,
                'stdout': '', 'stderr': 'controller timeout; result unknown; do not replay'}


def checked(args, timeout=30):
    r = command(args, timeout)
    if r['returncode'] != 0:
        raise RuntimeError(json.dumps(r))
    return r['stdout'].strip()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def protected():
    fields = '{"id":{{json .Id}},"image":{{json .Image}},"running":{{json .State.Running}},"started_at":{{json .State.StartedAt}},"restart_count":{{json .RestartCount}}}'
    return {name: json.loads(checked(D + ['container', 'inspect', '--format', fields, name]))
            for name in ['agentmemory-agentmemory-1', 'big-bear-firefox', 'dsh-harness']}


def empty():
    c = checked(D + ['ps', '-aq', '--filter', 'label=com.docker.compose.project=' + PROJECT])
    n = checked(D + ['network', 'ls', '-q', '--filter', 'label=com.docker.compose.project=' + PROJECT])
    port = checked(['ss', '-H', '-ltn', 'sport = :18765'])
    if c or n or port:
        raise RuntimeError('registered resources/port not empty; no automatic takeover')
    return {'containers': c, 'networks': n, 'listeners_18765': port}


assert socket.gethostname() == 'siencloud-Jasper-Lake-Client-Platform'
assert getpass.getuser() == 'siencloud'
assert ROOT.is_dir() and not ROOT.is_symlink() and ROOT.resolve() == ROOT
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
from eval.fixtures.docker_client import bundle_hash
from eval.fixtures.lifecycle import validate_registration
regpath = ROOT / '.runs/registration.json'
assert not regpath.is_symlink()
reg = json.loads(regpath.read_text())
validate_registration(reg)
assert checked(D + ['info', '--format', '{{.ID}}']) == reg['daemon_id'] == payload['daemon_id']
assert bundle_hash() == payload['fixture_bundle']
assert sha(regpath) == payload['registration_sha256']
import shutil
docker_root=checked(D+['info','--format','{{.DockerRootDir}}'])
disks={'project_free':shutil.disk_usage(ROOT).free,'docker_free':shutil.disk_usage(docker_root).free}
assert min(disks.values())>=512*1024*1024,'insufficient disk headroom'
baseline = protected()
initial_empty = empty()
key=Path('/home/siencloud/.config/opsrun/deepseek-api-key')
import stat
info=key.lstat()
assert stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode)==0o600 and info.st_uid==os.getuid(),'credential file identity/mode invalid'
before = {}
for name, encoded in payload['files'].items():
    p = ROOT / name
    assert name == 'requirements.lock' or name.startswith(('opsrun/', 'runbooks/')) or name in ('config/deepseek-readonly.json','scripts/model_rerun_entry.py','scripts/model_rerun_support.py')
    assert p.resolve().is_relative_to(ROOT)
    assert all(not parent.is_symlink() for parent in [p, *p.parents] if parent.is_relative_to(ROOT))
    data = base64.b64decode(encoded)
    actual = sha(p) if p.exists() else None
    assert actual in [None, payload['old_hashes'].get(name), hashlib.sha256(data).hexdigest()], name
    # Existing unexpected files may not be silently overwritten.
    if p.exists() and name not in payload['old_hashes']:
        assert actual == hashlib.sha256(data).hexdigest(), name
    before[name] = actual
for folder in ['opsrun', 'runbooks']:
    for p in (ROOT/folder).rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts:
            assert p.relative_to(ROOT).as_posix() in payload['files'], 'unexpected remote application file'
assert (ROOT/'.venv-r5/pyvenv.cfg').is_file()
assert sha(ROOT/'requirements.lock') == payload['expected_hashes']['requirements.lock']
versions = json.loads(checked([PY, '-c', 'import importlib.metadata,json;print(json.dumps({d.metadata["Name"].lower():d.version for d in importlib.metadata.distributions()}))']))
for line in (ROOT/'requirements.lock').read_text().splitlines():
    if '==' in line:
        name, v = line.split('==')
        assert versions[name.lower()] == v, name

OUT = ROOT/'.runs'/payload['batch_id']
OUT.mkdir(mode=0o700, exist_ok=False)


def save(name, value):
    path = OUT/name
    assert not path.exists(), 'refuse evidence overwrite: ' + name
    path.write_text(json.dumps(value, indent=2), encoding='utf-8')


save('preflight.json', {'host': socket.gethostname(), 'account': getpass.getuser(),
     'daemon_id': reg['daemon_id'], 'root': str(ROOT), 'registration_sha256': sha(regpath),
     'fixture_bundle': bundle_hash(), 'credential_mode_verified_without_reading': '0600', 'protected_before': baseline, 'empty': initial_empty,
     'versions': versions, 'before_hashes': before, 'disk_free_bytes':disks})
for name, encoded in payload['files'].items():
    p = ROOT/name
    data = base64.b64decode(encoded)
    assert (sha(p) if p.exists() else None) == before[name], 'remote changed during sync'
    if p.exists() and p.read_bytes() != data:
        backup = OUT/'source-before'/name
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_bytes(p.read_bytes())
        assert sha(backup) == before[name]
    if not p.exists() or p.read_bytes() != data:
        p.parent.mkdir(parents=True, exist_ok=True)
        temp = p.with_name(p.name + '.r8-new')
        with temp.open('xb') as h:
            h.write(data);h.flush();os.fsync(h.fileno())
        os.replace(temp, p)
    assert sha(p) == payload['expected_hashes'][name]
save('transfer-manifest.json', {'before': before, 'after': payload['expected_hashes'],
     'fixture_bundle': bundle_hash(), 'controller_sha256': payload['controller_sha256']})
assert sha(regpath) == payload['registration_sha256']
reg = dict(reg)
reg['round8_application_manifest_sha256'] = hashlib.sha256(json.dumps(payload['expected_hashes'], sort_keys=True).encode()).hexdigest()
reg['round8_authorization'] = 'User restored rerun: 1 smoke + 9 healthy + 9 fault maximum; cumulative historical 5 to 24; same resources'
save('registration.json', reg)
save('dependency-check.json', command([PY, '-m', 'pip', 'check']))


def intact():
    assert bundle_hash() == payload['fixture_bundle']
    for name, digest in payload['expected_hashes'].items():
        assert sha(ROOT/name) == digest, name


def run_command(label, args, timeout=90):
    intact()
    r = command(args, timeout)
    save(label + '.json', r)
    print(json.dumps({'operation': label, 'returncode': r['returncode']}), flush=True)
    if r['returncode'] != 0:
        raise RuntimeError(label + ' failed; evidence retained')
    return r



try:
    run_command('model-rerun-entry',[PY,'-B','scripts/model_rerun_entry.py',payload['batch_id']],800)
finally:
    audit={'protected_after':protected(),'protected_before':baseline,
           'registration_unchanged':sha(regpath)==payload['registration_sha256'],
           'fixture_bundle':bundle_hash()}
    audit['protected_unchanged']=audit['protected_after']==baseline
    try:audit['empty']=empty()
    except Exception as exc:audit['empty_error']=str(exc)
    save('final-audit.json',audit)
    assert audit['protected_unchanged'] and audit['registration_unchanged'] and 'empty' in audit
