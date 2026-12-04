"""Offline historical inventory. Keeps failed proposals and duplicate-source aliases."""
import hashlib
import json
from pathlib import Path


def export(out):
    out = Path(out)
    records = {}; sources = []
    for path in sorted(Path('.runs').rglob('*model-result.json')):
        result = json.loads(path.read_text(encoding='utf-8'))
        if result.get('model_called') is not True: continue
        source = path.as_posix()
        sources.append(dict(path=source, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        run_id = result['run_id']
        if run_id in records:
            records[run_id]['source_aliases'].append(source)
            continue
        scenario = ('missing_runbook' if 'missing_runbook' in source else 'same_symptom' if 'same_symptom' in source
                    else 'healthy' if 'healthy' in path.name else 'dependency_stopped')
        expected = 'insufficient_evidence' if scenario in ('missing_runbook','same_symptom') else scenario
        passed = (result['conclusion'] == expected and
                  result['stop_reason'] == ('insufficient_evidence' if expected == 'insufficient_evidence' else 'completed'))
        records[run_id] = dict(schema_version=1, run_id=run_id, task_id=scenario, scenario=scenario,
            split='historical_development', version_group=path.parts[1], mode='model',
            passed=passed, verdict_basis='historical report classification; not rescored under release-v1',
            expected=expected, raw_proposal=result.get('raw_proposal','unavailable_in_old_schema'),
            stop_reason=result['stop_reason'], conclusion=result['conclusion'],
            model_requests=result['model']['request_attempts'], usage=result.get('usage','unavailable'),
            elapsed_s=result['elapsed_s'], agent_writes='see separate historical approval record',
            source_aliases=[source])
    rows = list(records.values())
    out.mkdir(exist_ok=True,parents=True)
    for name, value in [('historical-results.json',rows),('historical-source-index.json',sources)]:
        (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=['# 统一结果表','', '历史开发任务按原版本展示；新批与规则基线尚未真实运行。历史分类来自原阶段口径，本次未重新给旧结果打分。', '',
           '| 版本组 | task_id | run_id | 原结论 / 停止 | 请求 | 原口径结果 |','|---|---|---|---|---:|---|']
    for r in rows:
        lines.append(f"| {r['version_group']} | {r['task_id']} | {r['run_id']} | {r['conclusion']} / {r['stop_reason']} | {r['model_requests']} | {'通过' if r['passed'] else '失败'} |")
    lines += ['',f'去重模型任务 {len(rows)} 条、请求合计 {sum(r["model_requests"] for r in rows)}；协议探测不属于完整诊断任务，累计账户以 106 为准。', '',
              '历史审批修复：原 action_id=666279e71b8f47c2a9a9f5ae7cc44b1e，持久派发 1 次、verified；详见 docs/execution/APPROVED_REPAIR_20261203.md。', '',
              'release-v1：健康/依赖停止/同症状/空检索各 0/3 已运行；两个冻结表述变体各 0/1。规则基线：仅离线注入回归，真实成绩 unavailable。']
    (out/'RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return rows


if __name__ == '__main__':
    rows=export('eval/reports/release-v1')
    print(json.dumps({'historical_tasks':len(rows),'task_requests':sum(r['model_requests'] for r in rows)}))
