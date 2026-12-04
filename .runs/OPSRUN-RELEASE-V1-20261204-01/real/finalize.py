"""Publish local review artifacts only after complete offline and remote audits."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import zipfile

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[2]
REPORT=ROOT/'eval/reports/release-v1'


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,s):p.write_text(s,encoding='utf-8')
def dump(p,value):write(p,json.dumps(value,indent=2,ensure_ascii=False)+'\n')


def main():
    v=read(OUT/'verification.json');audit=read(OUT/'independent-audit.json')
    assert v['completed'] and audit['passed'] and audit['supervisor_completed']
    assert v['new_calls']==audit['new_calls'] and v['cumulative_calls']==audit['cumulative_calls']
    rows=read(OUT/'unified-results.json')
    freeze_path=ROOT/'eval/plans/release-v1.freeze.json';freeze=read(freeze_path)
    assert sha(freeze_path)==v['source_freeze_sha256']
    # Evaluated executable sources must still match the original frozen bytes.
    for name,want in freeze['files'].items():
        if Path(name).suffix in ['.py','.yaml','.txt'] or name.startswith('runbooks/'):
            assert sha(ROOT/name)==want,name
    groups=v['groups'];usage=v['usage'];new=v['new_calls'];total=v['cumulative_calls']
    model_rows=[r for r in rows if r['mode']=='model'];rule_rows=[r for r in rows if r['mode']=='rules']
    model_pass=sum(r['passed'] for r in model_rows);rule_pass=sum(r['passed'] for r in rule_rows)
    cost=(usage['prompt_tokens']*.3+usage['completion_tokens']*1.2)/1_000_000
    terminal=read(OUT/'remote-evidence/supervisor-result.json')
    duration=(dt.datetime.fromisoformat(terminal['ended_utc'])-dt.datetime.fromisoformat(terminal['started_utc'])).total_seconds()
    dump(REPORT/'formal-results.json',rows)
    historical=read(REPORT/'historical-results.json')
    dump(REPORT/'unified-results.json',historical+rows)
    dump(REPORT/'formal-verification.json',v|dict(independent_audit=audit))
    lines=['# 正式结果：冻结版本 release-v1','',
        f'2026-12-04，批准的14个任务全部执行并保留：模型 {model_pass}/14，固定规则基线 {rule_pass}/14。该总数只用于清点本次运行；各类分母见下表，不解释为通用正确率。',
        '', '| 场景 / 输入 | 模型 | 规则基线 | 模型请求 |','|---|---:|---:|---:|']
    for task_id,g in groups.items():
        calls=sum(r['model_requests'] for r in model_rows if r['task_id']==task_id)
        lines.append(f"| {task_id} | {g['model']['passed']}/{g['model']['total']} | {g['rules']['passed']}/{g['rules']['total']} | {calls} |")
    lines += ['', '| run_id | 模型结果 / 停止 | 通过 | 请求 | 规则基线 |','|---|---|---|---:|---|']
    by_rule={r['run_id'].removesuffix('-rules'):r for r in rule_rows}
    for r in model_rows:
        proposal=r['raw_proposal'];conclusion=proposal.get('conclusion') if isinstance(proposal,dict) else 'null'
        lines.append(f"| {r['run_id']} | {conclusion} / {r['stop_reason']} | {'是' if r['passed'] else '否'} | {r['model_requests']} | {'通过' if by_rule[r['run_id']]['passed'] else '失败'} |")
    lines += ['',f'本批新增 **{new}/168**，累计 **{total}/274**，全局序号107–{total}，全部returned，无未知。Agent写派发0；历史精确审批写1次仍单独保留。不补跑、不使用余量、不合并最佳成绩。', '',
        '规则基线使用同任务未重置环境，但新建空证据工具实例，在模型结束后执行；两种模式分别评分。它不是额外14个独立环境样本，不是模型推理能力。', '',
        '历史结果继续见 [历史表](RESULTS.md) 与 historical-results.json；完整历史+正式机器表见 unified-results.json，按version_group/split/mode/task_id/run_id分组。']
    write(REPORT/'FORMAL_RESULTS.md','\n'.join(lines)+'\n')
    failures=[r for r in model_rows if not r['passed']]
    fail_lines=['# 两个正式失败案例与历史失败入口','',
        '详细列出本批前两个失败；全部失败仍在逐次表与原件中保留，没有排除出分母。','']
    if failures:
        for case_number,r in enumerate(failures[:2],1):
            detail=read(OUT/'remote-evidence/batch'/r['run_id']/'model-result.json')
            fail_lines += [f"## 案例{case_number}：{r['task_id']} / {r['stop_reason']}",'',
                f"`{r['run_id']}`：{r['model_requests']}请求，原始提案 `{json.dumps(r['raw_proposal'],ensure_ascii=False)}`；停止 `{r['stop_reason']}`，固定判据失败。",'',
                f"原控制器记录的缺项为 `{detail['validation']['missing']}`，观测规则结论 `{detail['observation_conclusion']}`，原文条款支持 `{detail['document_support']['supported']}`。",'',
                f"末次原始决策 `{json.dumps(detail['raw_decisions'][-1],ensure_ascii=False)}`；实际工具派发{detail['tool_calls']}次。循环保护触发只表示有界安全停止，不能算模型主动不足或修复。",'',
                f"原始结果：`.runs/OPSRUN-RELEASE-V1-20261204-01/real/remote-evidence/batch/{r['run_id']}/model-result.json`。同环境规则基线另列，不能替换模型失败。",'']
    fail_lines += ['这次可观察到的失败是任务判据未满足；不能从只有结论与引用的输出推断模型内部原因。评测期间没有改提示、评分或补跑。', '',
        '## 历史失败继续保留','',
        '原边界missing_runbook以11请求/10工具、第三次相同HTTP决策触发loop_detected，raw_proposal=null；首次边界成绩1/2。原轨迹在 `.runs/OPSRUN-BOUNDARY-EVAL-20261203-01/real/remote-evidence/missing_runbook/model-result.json`。后续公共检索进度修复与开发复测按新版本单列，不覆盖旧失败；本次正式重复也单列。', '',
        '更早的依赖停止首次循环、invalid_plan、invalid_tool_or_parameters与提前不足均在 [原失败说明](FAILURES.md)、historical-results.json 和原证据目录中保留；本文件选择两个案例作详细说明，不删除其他失败。']
    write(REPORT/'FORMAL_FAILURES.md','\n'.join(fail_lines)+'\n')
    pre=read(OUT/'preflight.json');runtime=read(OUT/'remote-evidence/runtime-preflight.json')
    report=f'''# OpsRun 小型评测正式交付

2026-12-04，用户集中批准后，同一任务内完成上传预检、冻结快照核验、14个环境任务、配对规则基线、独立Oracle、恢复清理、独立SSH终检、采集复评分与证据索引。模型 {model_pass}/14、规则基线 {rule_pass}/14；失败保留，没有改代码/prompt/配置/评分器或补跑。[分场景和逐次表](FORMAL_RESULTS.md) 为主要结果，不由混合总数推断通用正确率。

## 请求与成本

历史106；新增{new}/168，累计{total}/274，序号107–{total}全部returned，无未知。14个独立fixture state/marker，模型与规则共28行结果。Agent写派发0、审批请求0，本批没有审批恢复动作。历史真实审批写派发1次、verified及reset前连续3次Oracle仍保留，未重复执行。旧余量未转用，本批剩余额度不用于追加任务。

接口usage合计输入{usage['prompt_tokens']}、输出{usage['completion_tokens']}、总计{usage['total_tokens']} tokens，usage缺失{usage['usage_missing']}。最大完整请求{usage['max_input_bytes']} bytes、最长请求{usage['max_latency_s']:.4f}秒；模型任务活跃上限90秒、每任务≤12请求均满足。全批监督进程历时{duration:.3f}秒，包含构建、Oracle和清理；工具独立时延未单独测量，记unavailable。

按原预算假设输入US$0.30/百万、输出US$1.20/百万，事后参考US${cost:.7f}。这是沿用历史费率的估算，未核验当前报价/缓存折扣，不是实际账单；实际金额unavailable。请求/字节/输出/时限为应用侧控制，不宣称服务端费用硬封顶。

## 环境与版本

评测源冻结SHA256 `{v['source_freeze_sha256']}`，135份原文件逐一核验；原始源码与本地样例包 `artifacts/opsrun-release-v1-local.zip` 原字节保持不变。实际环境Python {pre['versions']['python']}、LangGraph 0.2.76、Docker {pre['docker_version']}、Compose {pre['compose_version']}；锁文件依赖全部匹配。模型返回版本 {usage['response_models']}；接口版本 {usage['interface_versions']}，缺失未臆造。

基础镜像标签python:3.12.8-slim-bookworm，实际ID `{pre['base_image']['id']}`，首请求前登记且每次构建前后核验，最后未变。每次fixture镜像因独立run标签而有独立产物ID，各state保存。实际完整快照bundle `{runtime['actual_snapshot_bundle']}`；原冻结清单中fixture_bundle是在加入清单自身与证据索引前测量的值，不能当完整上传后的哈希。传输适配独立核对完整归档eval树字节，以实际完整bundle绑定新登记副本；未改夹具校验或原登记，未放宽护栏。

未设置seed/temperature，使用接口默认采样，相关默认值未独立核验；可复现指环境/输入/代码与原始输出可追踪，不承诺模型逐次输出一致。原pending配置保留历史占位字段，实际授权来源以本聊天批准与approval.json为准，运行时配置authorized=true另存。

文档在评测后更新以展示正式结果；评测代码/prompt/runbook/配置/评分器仍是原冻结字节。原冻结源码包用于复核当时135文件；当前交付另有 `artifacts/opsrun-release-v1.delivery.json` 记录文档更新后的版本，两个清单职责明确，不重写旧冻结证据。基础镜像版本标签与实际内容ID已记录，仍不宣称任意机器重建字节一致。

## 独立状态、清理和证据

14任务的模型前/后、规则后和恢复阶段共56份Oracle记录，离线按样本重算，每份达到连续3次匹配；每任务state最终cleaned，全部夹具intent有returned回执。最终登记容器/网络和18765监听均无残留。独立于runner的另一次只读SSH进程确认daemon、基础镜像、受保护服务必要字段、active registration、根部署及106原账未变，预算内且无未知。

独立终检首次尝试因系统Python缺少LangGraph而未出具结果，原失败回执保留；随后改用纯标准库核对相同原件的哈希、账户与环境并通过。该变化仅在只读终检工具，没有改被评测代码、模型判据或重跑正式任务。

原始响应、决策、提案、trace、评分、state、Oracle、清理、逐请求账户与runtime-manifest在 `.runs/OPSRUN-RELEASE-V1-20261204-01/real/remote-evidence/`。`verification.json` 为离线复核；`independent-audit.json` 为另进程环境终检。所有请求按冻结构造器与真实观测重建输入，逐条字节数匹配worker回执；这是重建证据，不是wire抓包。未向模型传入task_id、私有marker、empty_runbook标志或Oracle/gold。

`FORMAL_EVIDENCE_INDEX.json` 给出本次原始资产及报告哈希；统一数据 `unified-results.json` 保留历史14条与本次28行，绝不混分母或挑最好结果。复核人为同一执行者，不是独立人类盲评；固定原文条款检查不是通用语义评估。

## 实际职责与限制

LangGraph负责plan/tool/submit/finalize和审批恢复后的dispatch/verify短图；SQLite负责审批请求、精确绑定、决定、消费、派发intent和回执持久化。没有使用原生interrupt/checkpointer完成流程恢复；已安装checkpoint包不算实现。未知动作禁止自动重放，不承诺exactly-once。本批只诊断，入口不传Repair能力，无法创建审批或派发Agent写；夹具注入、reset与清理是评测器动作。

四个原场景均为开发场景重复，每类只3次；两个变体是预冻结的有限表述变化，与开发任务共享环境/工具/判据，不是新根因盲测。[两个失败案例](FORMAL_FAILURES.md) 明确本次未修的失败与历史修复版本。没有生产稳定性、通用诊断能力或统计显著优越性结论；同环境规则基线说明固定场景存在可行规则路径，不能把其成绩归给模型。
'''
    write(REPORT/'FORMAL_REPORT.md',report)
    readme=f'''# OpsRun

一个面向已登记隔离容器应用的故障诊断与受控修复原型。读取状态、日志、HTTP和runbook，提交带证据的结论，独立Oracle验证环境；保留一个精确绑定审批的start_dependency动作。

本轮冻结版本14个正式任务已执行：模型 **{model_pass}/14**，固定规则基线 **{rule_pass}/14**。分场景原始n/N见结果表；健康失败等原样保留，不以混合总数推断通用正确率。新增{new}请求，历史106单列，累计 **{total}**，无未知；本批Agent写0，历史真实审批写1次且verified。

- [Quickstart](docs/QUICKSTART.md)：离线复核、真实诊断/审批职责与历史运行命令。
- [统一结果表](eval/reports/release-v1/FORMAL_RESULTS.md)、[历史与正式结构化结果](eval/reports/release-v1/unified-results.json)。
- [正式评测报告](eval/reports/release-v1/FORMAL_REPORT.md)、[两个失败案例](eval/reports/release-v1/FORMAL_FAILURES.md)。
- [变体与重叠说明](eval/reports/release-v1/VARIANTS.md)、[正式证据索引](eval/reports/release-v1/FORMAL_EVIDENCE_INDEX.json)。
- [当前交付清单](artifacts/opsrun-release-v1.delivery.json)、[完整本地交付包](artifacts/opsrun-release-v1-evaluated.zip)。
- [评测时原始冻结源码包](artifacts/opsrun-release-v1-local.zip)：135文件原冻结字节、离线样例和历史任务原件，未覆盖。

`opsrun/`负责受限工具、诊断、模型接口与审批；`eval/fixtures/`负责注入及清理，`eval/oracles/`独立检查；`eval/suite.py`共享模型/规则结果格式和评分；`eval/batch.py`使用计划驱动持久请求账户，区分历史、批额度、task_id与run_id，保留未知阻断和禁止重复派发。

LangGraph实际负责编排诊断分支与审批后的dispatch/verify短图；SQLite实际持久化审批、精确请求绑定、消费、intent和回执。**未实现LangGraph原生interrupt/checkpointer流程持久化**；未知外部动作不自动重放，不承诺exactly-once。

评测只覆盖一个隔离测试应用的四类开发场景及两个有限表述变体，不宣称生产稳定性或通用诊断能力。没有新增Web平台、多租户、任意主机命令或新产品功能。当前目录无可用Git仓库，以工作树SHA256清单、原始源码包和运行证据标识版本。依赖许可说明与vendor许可证随源码保留。
'''
    write(ROOT/'README.md',readme)
    quick=ROOT/'docs/QUICKSTART.md';text=quick.read_text(encoding='utf-8')
    text=text.replace('再导出所有现存历史模型任务及来源别名；历史导出不是按新评分器重新判定旧任务。','再按已冻结的历史/正式结果逐条复核；不重新扫描后续运行目录给旧结果改组。历史表不是按新评分器重新判定旧任务。')
    text=text.replace('.\\.venv\\Scripts\\python.exe -B -m eval.export_history','# 历史导出已冻结；直接查看 unified-results.json，不重跑历史扫描。')
    text=text.replace('eval.release verify-freeze eval/plans/release-v1.freeze.json','eval.release verify-freeze artifacts/opsrun-release-v1.delivery.json',1)
    text=text.replace('## 真实诊断与本批执行','## 真实诊断与已执行批次（历史命令，禁止重放）')
    text=text.replace('以下是**批准后**在原登记 NAS 项目的新快照目录使用的命令模板，不在本地自动连接或消费额度。','本批已按批准范围完成。以下保存当时命令结构，仅用于解释入口，不得再次执行原批或以新输出目录绕过禁止重复派发。未来真实调用必须有新计划、最新历史累计和相应授权。历史快照内的原冻结命令按当时字节核验；当前根目录用交付清单核验更新后的文档。')
    text+='\n## 本次正式结果复核\n\n[正式报告](../eval/reports/release-v1/FORMAL_REPORT.md)与正式证据索引给出原始路径和哈希。先解压完整交付包，再执行以下纯离线命令；复核脚本只读原始结果和固定评分，不调用模型、Docker或NAS。\n\n```powershell\n.\\.venv\\Scripts\\python.exe -B -m eval.release verify-freeze artifacts/opsrun-release-v1.delivery.json\n.\\.venv\\Scripts\\python.exe -B -m eval.release review .runs/OPSRUN-RELEASE-V1-20261204-01/real/remote-evidence/batch/v1-healthy-02\n.\\.venv\\Scripts\\python.exe -B -m eval.release review .runs/OPSRUN-RELEASE-V1-20261204-01/real/remote-evidence/batch/v1-healthy-02 --mode rules\n```\n\n该例应分别显示模型失败与规则通过；保留失败是预期结果。可按计划的14个run_id逐条复核，不追加模型请求。若需要验证评测时全部原始135文件，应将原始源码包解压到独立空目录并在其中运行原verify-freeze命令，避免将评测后的文档更新当作代码漂移。\n'
    write(quick,text)
    oldreport=REPORT/'REPORT.md'
    write(oldreport,'> 本方案已获用户批准并完成执行。正式成绩、最终账户和环境证据见 [FORMAL_REPORT.md](FORMAL_REPORT.md)。下文保留提交方案时的状态与限制。\n\n'+oldreport.read_text(encoding='utf-8'))
    oldtable=REPORT/'RESULTS.md'
    write(oldtable,'> 正式批次已交付：见 [FORMAL_RESULTS.md](FORMAL_RESULTS.md)。下表保留历史导出时状态，不用新成绩覆盖旧失败。\n\n'+oldtable.read_text(encoding='utf-8'))
    current=ROOT/'docs/execution/CURRENT_STATUS.md'
    with current.open('a',encoding='utf-8') as f:
        f.write(f'\n\n## 40. 冻结小型评测正式执行与交付完成\n\n2026-12-04，用户对集中方案回复“批准”，按原14环境任务连续执行，模型{model_pass}/14、规则基线{rule_pass}/14，逐场景n/N详见eval/reports/release-v1/FORMAL_RESULTS.md。原始失败保留，没有改模型提示、评分器或补跑。新增{new}/168，历史106，累计{total}/274，107–{total}全部returned，无未知；Agent写0，历史真实审批写1次不变。每任务恢复清理完成，独立只读SSH终检确认登记资源/18765无残留，既有服务、root部署、active registration及旧账未变。\n\n正式报告、两个案例、统一42行历史/正式数据和证据索引已整理。原135文件源码冻结包未覆盖；评测后仅文档与结果展示更新，另有delivery清单。环境Python3.12.3、锁依赖匹配，基础镜像实际摘要首请求前登记并批内核验。原freeze中bundle字段为加入清单/索引前测量值，传输适配按完整归档eval树核对并绑定新登记，未放宽fixture校验。没有通用正确率/生产稳定性/原生interrupt-checkpointer的新增声明。\n')
    # Formal evidence is indexed separately from the immutable historical index.
    evidence_paths=[p for p in OUT.rglob('*') if p.is_file() and p.name not in ['final-delivery.json'] and '__pycache__' not in p.parts]
    report_paths=[p for p in REPORT.glob('FORMAL*') if p.is_file() and p.name!='FORMAL_EVIDENCE_INDEX.json']
    report_paths += [REPORT/'formal-results.json',REPORT/'formal-verification.json',REPORT/'unified-results.json']
    index=REPORT/'FORMAL_EVIDENCE_INDEX.json'
    dump(index,{p.relative_to(ROOT).as_posix():sha(p) for p in sorted(set(evidence_paths+report_paths))})
    # Delivery hashes may change for documentation; assessed source hashes remain independently preserved.
    delivery_paths={ROOT/name for name in freeze['files']}
    delivery_paths |= {freeze_path,index,ROOT/'artifacts/opsrun-release-v1-local.zip'}
    delivery_paths |= set(report_paths+evidence_paths)
    with zipfile.ZipFile(ROOT/'artifacts/opsrun-release-v1-local.zip') as original:
        delivery_paths |= {ROOT/name for name in original.namelist()}
    delivery=dict(version='release-v1-evaluated-20261204',evaluated_freeze_sha256=v['source_freeze_sha256'],
        evaluated_source_archive_sha256=sha(ROOT/'artifacts/opsrun-release-v1-local.zip'),
        metadata_note='Post-evaluation delivery documentation differs; executable evaluated sources are unchanged.',
        files={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(delivery_paths)})
    delivery_path=ROOT/'artifacts/opsrun-release-v1.delivery.json';dump(delivery_path,delivery)
    archive=ROOT/'artifacts/opsrun-release-v1-evaluated.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(delivery_paths|{delivery_path}):z.write(p,p.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name,want in delivery['files'].items():assert hashlib.sha256(z.read(name)).hexdigest()==want,name
    save=dict(model=f'{model_pass}/14',rules=f'{rule_pass}/14',new_calls=new,cumulative_calls=total,
        archive=str(archive),archive_sha256=sha(archive),delivery_files=len(delivery['files']),posthoc_usd_reference=cost)
    dump(OUT/'final-delivery.json',save)
    print(json.dumps(save,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
