"""R7 one-shot controller. Sent over SSH stdin; never calls a model or agy."""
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
baseline = protected()
initial_empty = empty()
before = {}
for name, encoded in payload['files'].items():
    p = ROOT / name
    assert name == 'requirements.lock' or name.startswith(('opsrun/', 'runbooks/'))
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

OUT = ROOT/'.runs/r7'
OUT.mkdir(mode=0o700, exist_ok=False)


def save(name, value):
    path = OUT/name
    assert not path.exists(), 'refuse evidence overwrite: ' + name
    path.write_text(json.dumps(value, indent=2), encoding='utf-8')


save('preflight.json', {'host': socket.gethostname(), 'account': getpass.getuser(),
     'daemon_id': reg['daemon_id'], 'root': str(ROOT), 'registration_sha256': sha(regpath),
     'fixture_bundle': bundle_hash(), 'protected_before': baseline, 'empty': initial_empty,
     'versions': versions, 'before_hashes': before})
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
        temp = p.with_name(p.name + '.r7-new')
        with temp.open('xb') as h:
            h.write(data);h.flush();os.fsync(h.fileno())
        os.replace(temp, p)
    assert sha(p) == payload['expected_hashes'][name]
save('transfer-manifest.json', {'before': before, 'after': payload['expected_hashes'],
     'fixture_bundle': bundle_hash(), 'controller_sha256': payload['controller_sha256']})
assert sha(regpath) == payload['registration_sha256']
reg = dict(reg)
reg['round7_application_manifest_sha256'] = hashlib.sha256(json.dumps(payload['expected_hashes'], sort_keys=True).encode()).hexdigest()
reg['round7_authorization'] = 'User R7: same registered resources, healthy/fault once; rules + stub only; no model'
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


def resource_snapshot(state):
    fields = '{"id":{{json .Id}},"image":{{json .Image}},"running":{{json .State.Running}},"cpu":{{json .HostConfig.NanoCpus}},"memory":{{json .HostConfig.Memory}},"pids":{{json .HostConfig.PidsLimit}},"ports":{{json .NetworkSettings.Ports}}}'
    result = {name: json.loads(checked(D+['container','inspect','--format',fields,item['id']]))
              for name,item in state['containers'].items()}
    for name, item in result.items():
        assert item['cpu'] == 250000000 and item['memory'] == 134217728 and item['pids'] == 64
        if name == 'api':
            assert item['ports']['8080/tcp'] == [{'HostIp':'127.0.0.1','HostPort':'18765'}]
        else:
            assert not any(item['ports'].values())
    return result


summary = []
try:
    for scenario in ['healthy', 'fault']:
        empty()
        statepath = OUT/(scenario+'-state.json')
        def fixture(operation, phase=None):
            args = ['python3','-B','-m','eval.fixtures.cli',operation,
                    '--registration',str(OUT/'registration.json'),'--state',str(statepath)]
            if phase:
                args += ['--phase',phase]
            return run_command(scenario+'-'+operation+('-'+phase if phase else ''),args,320)
        primary, reset_error, cleanup_error = None, None, None
        try:
            fixture('init'); fixture('build'); fixture('prepare')
            if scenario == 'fault':
                fixture('inject-fault')
            fixture('verify','healthy' if scenario == 'healthy' else 'fault')
            state = json.loads(statepath.read_text())
            save(scenario+'-resource-snapshot.json',resource_snapshot(state))
            for mode in ['rules','stub']:
                run_command(scenario+'-'+mode+'-command',[PY,'-B','-m','opsrun.cli','--mode',mode,
                    '--registration',str(OUT/'registration.json'),'--state',str(statepath),
                    '--output',str(OUT/(scenario+'-'+mode+'-result.json'))])
                r=json.loads((OUT/(scenario+'-'+mode+'-result.json')).read_text())
                summary.append({'scenario':scenario,'mode':mode,'conclusion':r['conclusion'],
                                'stop_reason':r['stop_reason'],'tool_calls':r['tool_calls'],
                                'model_called':r['model_called']})
        except Exception as exc:
            primary = str(exc)
        finally:
            if statepath.exists():
                state=json.loads(statepath.read_text())
                if state['status'] in ('ready','fault') and not state['quarantined']:
                    try:
                        fixture('reset');fixture('verify','recovered')
                    except Exception as exc:
                        reset_error=str(exc)
                state=json.loads(statepath.read_text())
                if (state.get('containers') and state.get('network_id') and
                        state['status'] in ('ready','fault','operation_failed','reset_failed')):
                    try:
                        fixture('cleanup')
                    except Exception as exc:
                        cleanup_error=str(exc)
            save(scenario+'-completion.json',{'primary_error':primary,'reset_error':reset_error,
                 'cleanup_error':cleanup_error,'state_status':json.loads(statepath.read_text())['status'] if statepath.exists() else 'absent'})
        if primary or reset_error or cleanup_error:
            raise RuntimeError('round failed; do not continue or replay')
finally:
    audit={'protected_after':protected(),'protected_before':baseline,
           'registration_unchanged':sha(regpath)==payload['registration_sha256'],
           'fixture_bundle':bundle_hash()}
    audit['protected_unchanged']=audit['protected_after']==baseline
    try:
        audit['empty']=empty()
    except Exception as exc:
        audit['empty_error']=str(exc)
    save('final-audit.json',audit)
    save('summary.json',summary)
    assert audit['protected_unchanged'] and audit['registration_unchanged'] and 'empty' in audit
