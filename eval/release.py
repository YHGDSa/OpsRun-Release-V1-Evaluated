"""Offline inspection and explicitly authorized plan execution. No SSH side effects."""
import argparse
import hashlib
import json
import platform
import time
from importlib.metadata import version
from pathlib import Path
from eval.batch import PlanLedger, AuditedClient, digest, validate_plan
from eval.boundary_runner import save
from eval.fixtures.cli import exclusive
from eval.suite import execute, review
from eval.fixtures.docker_client import Docker

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def verify_freeze(path):
    manifest = read(path)
    for name, expected in manifest['files'].items():
        target = (ROOT/name).resolve()
        if not target.is_relative_to(ROOT) or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise ValueError('frozen file mismatch: '+name)
    return manifest


def run_batch(plan_path, freeze_path, approval_path, registration_path, history_path, output, mode):
    plan = read(plan_path); validate_plan(plan)
    manifest = verify_freeze(freeze_path)
    if digest(plan) != manifest['plan_digest']:
        raise ValueError('plan is not the frozen plan')
    environment = manifest['environment']
    if (platform.python_version_tuple()[:2] != tuple(environment['remote_python_major_minor'])
            or any(version(k) != v for k, v in environment['packages'].items())):
        raise RuntimeError('frozen interpreter/dependency mismatch')
    approval = read(approval_path)
    if (approval.get('approved') is not True or approval.get('plan_digest') != digest(plan)
            or approval.get('freeze_sha256') != hashlib.sha256(Path(freeze_path).read_bytes()).hexdigest()
            or approval.get('agent_write_limit') != 0 or mode not in approval.get('approved_modes', [])
            or not approval.get('user_authorization_source')):
        raise PermissionError('explicit matching batch approval required')
    history = read(history_path)
    if digest(history) != plan['history_digest']:
        raise ValueError('history mismatch')
    out = Path(output); out.mkdir(exist_ok=True)
    specs = read(ROOT/'eval/tasks/release.json')
    config = read(ROOT/'eval/plans/model-config.pending.json')
    config['authorized'] = True
    reg = read(registration_path)
    # Single writer covers all model/rule tasks and fixture lifecycle.
    with exclusive(out/'batch.json'):
        backend = Docker()
        base_tag = environment['base_image_tag']
        base_id = backend.command(['image','inspect','--format','{{.Id}}',base_tag], time.monotonic()+15)
        save(out/'runtime-manifest.json', dict(plan_digest=digest(plan),
             freeze_sha256=hashlib.sha256(Path(freeze_path).read_bytes()).hexdigest(),
             python=platform.python_version(), platform=platform.platform(),
             registration_sha256=hashlib.sha256(Path(registration_path).read_bytes()).hexdigest(),
             config=config, mode=mode, base_image_tag=base_tag, base_image_id=base_id))
        if mode == 'model':
            ledger_path = out/'request-ledger.json'
            ledger = PlanLedger.resume(ledger_path, plan) if ledger_path.exists() else PlanLedger(ledger_path, plan, history)
        else:
            ledger = None
        for item in plan['runs']:
            run_out = out/item['run_id']
            # Completed results may be reviewed, never rerun or silently overwritten.
            if run_out.exists():
                raise RuntimeError('run directory exists; reconcile, do not redispatch')
            if ledger is not None: ledger.begin(item['run_id'])
            client = AuditedClient(config, round_ledger=ledger) if ledger is not None else None
            spec = specs[item['task_id']] | {'version_group': hashlib.sha256(Path(freeze_path).read_bytes()).hexdigest()}
            record = execute(spec, item['run_id'], run_out, reg, client,
                             backend=backend, expected_base_image=(base_tag,base_id), paired_rules=mode == 'model')
            cleanup = record['cleanup']
            if ledger is not None: ledger = PlanLedger.resume(ledger.path, plan)
            if (record['error'] or not record['environment_pre'] or not record['environment_post']
                    or cleanup.get('quarantined') or cleanup.get('cleanup') != 'returned'
                    or not cleanup.get('recovered', {}).get('passed')):
                raise RuntimeError('environment/runtime/cleanup stop; inspect retained evidence')
        summarize(out)


def summarize(out):
    out = Path(out)
    rows = [read(p) for p in sorted(out.glob('*/*evaluation.json'))]
    # Rows retain version/mode/task/run groups; no best-of selection.
    target = out/'summary.json'
    save(target, rows)
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    q = sub.add_parser('verify-freeze'); q.add_argument('manifest')
    q = sub.add_parser('review'); q.add_argument('run_directory'); q.add_argument('--mode', choices=['model','rules'],default='model')
    q = sub.add_parser('summary'); q.add_argument('batch_directory')
    q = sub.add_parser('run')
    for name in ('plan', 'freeze', 'approval', 'registration', 'history', 'output'):
        q.add_argument('--'+name, required=True)
    q.add_argument('--mode', choices=['model', 'rules'], default='model')
    a = p.parse_args()
    if a.command == 'verify-freeze': result = verify_freeze(a.manifest)
    elif a.command == 'review': result = review(a.run_directory, a.mode)
    elif a.command == 'summary': result = summarize(a.batch_directory)
    else:
        run_batch(a.plan, a.freeze, a.approval, a.registration, a.history, a.output, a.mode)
        result = {'completed': True}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
