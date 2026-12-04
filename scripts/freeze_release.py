"""Create a new local source freeze and review archive; no remote/model actions."""
import hashlib
import json
from pathlib import Path
import platform
import zipfile
from eval.batch import digest
from eval.fixtures.docker_client import bundle_hash


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    root = Path.cwd()
    plan = json.loads(Path('eval/plans/release-v1.pending.json').read_text(encoding='utf-8'))
    packages = dict(line.strip().split('==') for line in Path('requirements.lock').read_text().splitlines() if '==' in line)
    paths = [Path('README.md'),Path('requirements.lock'),Path('AGENTS.md')]
    for directory in ('opsrun','eval','scripts','tests','runbooks','docs'):
        paths += [p for p in Path(directory).rglob('*') if p.is_file()
                  and '__pycache__' not in p.parts and p.suffix in ('.py','.md','.json','.txt','.yaml')
                  and p.name != 'release-v1.freeze.json']
    paths += list(Path('eval/fixtures/stack').glob('Dockerfile.*'))
    paths += [Path('eval/fixtures/stack/.dockerignore')]
    manifest = dict(version='release-v1-local-20261204', status='pending_real_validation',
        plan_digest=digest(plan), fixture_bundle=bundle_hash(), git='unavailable: source folder has no Git repository',
        environment=dict(remote_python_major_minor=['3','12'],packages=packages,
            base_image_tag='python:3.12.8-slim-bookworm',
            base_image_content_id='pending authorized preflight; capture and bind before first model call',
            local_python=platform.python_version()),
        files={p.as_posix():sha(p) for p in sorted(set(paths))})
    freeze = Path('eval/plans/release-v1.freeze.json')
    with freeze.open('x',encoding='utf-8') as handle:
        json.dump(manifest,handle,indent=2,ensure_ascii=False);handle.write('\n')
    evidence = [Path(p['path']) for p in json.loads(Path('eval/reports/release-v1/historical-source-index.json').read_text())]
    evidence += [p for p in Path('.runs/release-local').rglob('*') if p.is_file() and 'tmp' not in p.parts]
    evidence += [Path(plan['history_source']),
        Path('.runs/OPSRUN-APPROVED-REPAIR-20261203-01/real/final-verification.json'),
        Path('.runs/OPSRUN-EMPTY-RETRIEVAL-20261204-01/real/verification.json')]
    # Index every retained historical asset, including failures without model results.
    inventory = [p for p in Path('.runs').rglob('*') if p.is_file()
                 and '__pycache__' not in p.parts and 'tmp' not in p.parts and p.suffix != '.pyc']
    index = Path('eval/reports/release-v1/evidence-index.json')
    with index.open('x',encoding='utf-8') as handle:
        json.dump({p.as_posix():sha(p) for p in sorted(set(inventory))},handle,indent=2)
    Path('artifacts').mkdir(exist_ok=True)
    archive = Path('artifacts/opsrun-release-v1-local.zip')
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(set(paths+evidence+[freeze,index])):
            z.write(p,p.as_posix())
    print(json.dumps(dict(freeze_sha256=sha(freeze),archive=archive.as_posix(),archive_sha256=sha(archive),
                          files=len(manifest['files']),indexed_evidence=len(set(inventory)))))


if __name__ == '__main__': main()
