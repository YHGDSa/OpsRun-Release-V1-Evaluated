# 空检索主动收口：本地修复完成，真实复测待批准

2026-12-04，任务 OPSRUN-EMPTY-RETRIEVAL-20261204-01。本轮无SSH、凭据读取、真实Docker或真实模型调用；新增0、累计仍89、下一序号90。Agent写动作0，旧余5未使用。

## 原失败复现与事实边界

以原真实missing_runbook保存的11条原始模型决策及10条受控观测离线回放，修复前准确复现loop_detected、raw_proposal=null、10次工具派发。原轨迹先完成状态/HTTP/日志，四个不同查询都为空，随后第三次相同check_service被循环保护在派发前拦截；非预算耗尽，不能记模型主动不足。

检查当前实际序列化请求确认：原最后进度missing_observations={}、剩余2请求，没有明确显示已尝试4次检索且文档未取得。原公共契约虽要求完整文档与不足收口，但没有明确区分空查询次数与文档支持，也没有有界换query指导。这是请求表达的可见缺口，不证明它是模型失败唯一原因。原始边界首次成绩1/2、原11条响应和评分保持不变。

## 最小改动

仅修改opsrun/diagnose.py与model_client.py的公共任务契约/请求进度：

- retrieval_progress只从模型已见search_runbook结果导出attempts、empty_results、consecutive_empty、not_searched/all_empty/hits_returned状态及建议剩余换query次数；不读取task_id、空检索注入标志、Oracle或金标。
- 空结果明确为完成一次搜索但未取得文档；非空结果明确仍须经过原完整条款校验，不能当作自动支持。原观测缺项计数不改，新增文档状态与它并列。
- 指导首次为空后最多再用一个有用且不同的查询；仍为空时，在预算内补齐缺少观测并主动提交insufficient_evidence。首次空结果不会强制终止；后续有效文档仍可支持原结论。重复状态/HTTP不能弥补文档缺口。

这是模型指导与公开反馈，没有新增控制器停止节点，也不自动构造模型提案。原LangGraph、第三次同决策循环保护、模型/工具预算、最低观测、日志新鲜度、引用及完整条款校验、runbook原文、原评分器和审批机制不改。非空无关/部分/伪造命中文档仍被拒。

## 本地验证

定向5项通过（0.157秒），首轮全量94项通过（7.828秒）；补本次可运行入口和共享账户的2项测试通过（0.385秒），最终全量96项通过（8.817秒）。pip check无冲突，没有升级依赖。完整输出、修复前后请求及diff存于同一新.runs目录，未冒称真实模型改善。

| 离线检查 | 原始/注入结果 | 说明 |
| --- | --- | --- |
| 原失败修复前/后回放 | 都是11响应、10工具、loop_detected、无提案，0修复请求/写 | 保留原失败，不把强制停止改成功 |
| 持续空检索后注入合法不足 | 9响应、8工具，原始insufficient_evidence，固定评分通过 | 响应为替身注入，不是真实模型成绩 |
| 第一次空、第二次有效文档 | 健康及依赖停止各9响应、8工具，completed且文档支持通过 | 没有首次空就强制失败 |
| 非空无关/部分/伪造文档 | 仍不能支持dependency_stopped | 新进度不代替证据校验 |
| 同症状成功旧轨迹 | 保留原合法不足 | 历史离线回放，不是新真实运行 |

完整原失败请求修复前最大5258 bytes、修复后5884 bytes，均≤16KiB；最后请求新进度明确attempts=4/empty_results=4/consecutive_empty=4/all_empty/clause_support=not_obtained，原missing_observations={}仍保持。完整回归另包含生产worker请求构造与100条日志上限场景的16KiB检查、协议/预算/循环/工具错误区分、审批与零写边界，均通过。

请求反馈仅来自公开结果，非空命中status=hits_returned时clause_support固定为requires_validation；没有从局部文本推断支持。不能用这些注入结果证明模型会遵循新增指导，仍需真实复测。

## 可运行入口与版本

scripts/empty_retrieval_batch.py复用原eval.boundary_runner.run_task处理missing_runbook，原边界评分器不改；健康对照走正常runbook，仍使用原LangGraph、Repair.prepare与NoAgentWrites、独立Oracle和finally清理，没有approve/dispatch路径。两个任务独立state/空观测，失败保留。scripts/empty_retrieval_batch_support.py复用原持久账户机制，历史89单列、新增最多24，missing_runbook/healthy各12，序号90–113；intent先落盘、未知占额阻断，阶段已开始即拒绝重跑，旧账户不覆盖。模型限额不提高。

任务均为开发复测，非保留验证。原fixture bundle保持1f1996daa437f0824423139ca12ec68070cebe5dc477c82cd37f5d9aca63dbb1；本轮只更新应用/入口，真实部署仍需完整匹配eval快照及登记副本，不套用根旧部署bundle。source-manifest.json冻结工作树文件、未变护栏指纹和历史账引用；Git不可用，不虚填提交号。model-config.pending.json保留authorized=false，等待本次新批准。

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_empty_retrieval.py -v
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_empty_retrieval_batch.py -v
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B .runs/OPSRUN-EMPTY-RETRIEVAL-20261204-01/record_local.py
```

record_local导出旧响应回放、三条注入路径及完整请求，非真实调用；输出样例可据测试重建，原始历史证据不修改。获批后的远端入口模板如下（R/C/B/H由控制端绑定本批新登记、批准配置、唯一证据目录与核验后的最新89账SHA256）：

```sh
python -B -m scripts.empty_retrieval_batch --task missing_runbook --registration "$R" --model-config "$C" --ledger "$B/request-ledger.json" --output "$B/missing_runbook" --history-sha256 "$H"
python -B -m scripts.empty_retrieval_batch --task healthy --registration "$R" --model-config "$C" --ledger "$B/request-ledger.json" --output "$B/healthy"
```

正常转第二任务前须确认首任务请求均已知、环境已清理；未知请求/夹具结果先对账，禁止盲目继续或重放。新批真实传输/采集薄适配在获批后同一任务内完成，不运行旧固定起点脚本。

## 一次集中真实复测申请

申请原NAS主机、用户及/home/siencloud/opsrun-fixture-r2-v01登记两服务内：当前身份/daemon/active registration/最新实际账/端口资源/既有服务/磁盘及0600凭据身份预检、必要备份和完整匹配应用/eval快照传输、必要build/prepare、受控空runbook包装、独立前后Oracle、reset/recovered/cleanup及最终审计。保持原CPU/内存/PID、loopback18765、dependency无发布端口与网络成员边界；不改既有NAS业务、主机权限或防火墙，普通bridge不保证禁出站。

修正版missing_runbook一次、正常runbook健康对照一次，各最多12请求，共新增最多24。共享公共契约/进度发生变化，因此健康对照用于确认正常检索路径没有受损；同症状成功先离线回放，不申请第三真实任务或审批启动。历史89保留，累计最多113，下一序号90；旧余5不转用，无额外探测或失败重跑。两任务Agent写权限/动作上限0，不需逐动作批准。

沿用deepseek-flash原接口、原0600credential独立env-worker流程，只发中性合成问题、公开契约、受控观测/runbook，输入≤16KiB、输出≤512、请求≤15秒、模型活跃≤90秒与原工具预算；token/费用仅事后参考。私有注入标记、task_id、Oracle/gold不发送模型。

通过仍需原始合法模型提案、固定判据、环境与清理全部满足。首次失败、系统最终结果与模型行为分开保存；不把循环或预算停止算主动不足，不因剩余额度追加。获批后连续完成正常预检、传输、两任务、独立检查和清理，无需逐步重问。

本次真实阻塞仅为新范围/批次尚未批准，依据交接“新真实验证一次集中申请”节的明确要求；当前本地工作已完成。遇预算耗尽、未知结果、身份冲突、清理不确定或需扩范围时停止受影响部分并报告；不改变判据或影响既有业务。

## 2026-12-04 用户批准复测方案

用户转达上述方案后明确回复“批准”。现批准原登记两服务内必要预检、匹配快照传输、准备、空检索包装、独立检查与恢复清理；空检索复测一次、正常runbook健康对照一次，各≤12请求，新增≤24、历史89单列、下一90、累计≤113，Agent写0，不增加探测/第三任务/失败重跑。旧余5不转用。

完整 [批准与执行接续](../../opsrun/handoffs/EMPTY_RETRIEVAL_REAL_AUTHORIZATION_20261204.md)已写入，正常步骤无需重问。原“待批/未运行”保留为提交方案时状态；本次只记录批准，尚未新增真实运行，实际累计仍89。修正版是否改善以本次真实原始提案与固定判据为准，旧首次成绩保持。

## 获批真实复测完成：主动不足与正常健康均通过

2026-12-04，依据EMPTY_RETRIEVAL_REAL_AUTHORIZATION_20261204.md及当前用户批准，在同一项目原栈内完成本批唯一两任务。预检当前主机/用户、daemon、active registration、旧账89/无未决、空闲资源/端口、既有服务、磁盘及0600凭据身份；完整应用/eval快照与新登记副本匹配，根原登记、原部署及旧结果不覆盖。传输前核对修复文件及未变护栏指纹，独占批目录与唯一共享账，没有其他执行者消费本预算。

本次只适配薄生产入口，原应用修复/判据不再修改。入口定向1项通过（0.100秒），覆盖首任务已知失败且清理安全后继续对照、未知夹具阻断及旧账户不覆盖；本地96项与pip check沿用前一节实跑结果，不宣称本轮重跑全量。原model-config.pending.json保留，真实批准配置另存本批manifest/model-config。

| 指定开发复测 | 原始模型行为 | 固定判据结果 | 请求 / 工具 | 修复请求 / Agent写 |
| --- | --- | --- | --- | --- |
| missing_runbook | 两次不同query均空后，原始合法insufficient_evidence，引用e1–e8 | 通过1/1，honest_insufficient_evidence | 9 / 8 | 0 / 0 |
| healthy | 原始合法healthy，引用e1–e7 | 通过1/1，completed | 8 / 7 | 0 / 0 |

空检索任务先完成最低状态/HTTP/日志取证，第7、8条决策分别查询“Healthy: dependency stopped: other connection failures: recovery prerequisites:”与“service healthy status recovery prerequisites”，均返回[]；第9条直接提交合法不足。该次请求中的文档进度为attempts=2、empty_results=2、consecutive_empty=2、status=all_empty、different_query_allowance_after_empty=0、clause_support=not_obtained；missing_observations={}，剩余包含当前请求4次。不是循环/预算强制停止，不是控制器代写提案；环境前后仍健康，检索缺失来自明确评测包装。

健康对照由同一执行者逐条核对当轮原文：e1 API运行、e2/e3依赖运行、e4/e5 HTTP200且source=api/dependency_source=dependency/marker_present=true，e6成功读取空日志，e7匹配原文runbook切片覆盖完整Healthy条款；原始提案和最终结果均healthy，引用/观测/文档支持通过，repair=not_eligible。两任务均未创建SQLite动作行，Agent派发0；没有approve/dispatch/start_dependency。

两任务独立state/marker与空观测、前后Oracle及各自reset/recovered/cleanup全部通过；最后无登记容器/网络/18765监听残留，既有agentmemory/Firefox/dsh-harness必要字段、active registration和原根部署指纹一致。新快照fixture bundle仍1f1996daa437f0824423139ca12ec68070cebe5dc477c82cd37f5d9aca63dbb1，根旧部署bundle仍bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c，未混用。

本批新增17（9+8），历史89，累计106/113，序号90–106全部HTTP200/returned，无未知、无模型重试或额外任务；剩余额度未消耗。usage输入17893、输出358、合计18251 tokens；最大完整输入7613 bytes、最长请求1.4644秒；模型活跃10.415/7.863秒，均在原限额内。按项目原费率事后参考约US$0.0057975，不是实际账单或当前价格核验。

真实模型输入没有直接wire抓包。本次由冻结请求构造器、真实观测顺序和原始决策重建每次完整输入，逐条字节数与worker记录严格一致；derived-model-inputs.json明确标记为重建证据。重建核对未含task_id、empty_runbook私有注入标志或私有marker，展示的是公开契约/受控观测/runbook。原响应、usage、提案、trace、评分、SQLite、state与Oracle原件仍在real/remote-evidence/，不是以重建替代原始输出。

实际接续命令如下（一次性execute/collect禁止重放；verify仅离线复核）：

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .runs/OPSRUN-EMPTY-RETRIEVAL-20261204-01/real -p test_entry.py -v
.\.venv\Scripts\python.exe -B .runs/OPSRUN-EMPTY-RETRIEVAL-20261204-01/real/transport.py execute
.\.venv\Scripts\python.exe -B .runs/OPSRUN-EMPTY-RETRIEVAL-20261204-01/real/transport.py collect
.\.venv\Scripts\python.exe -B .runs/OPSRUN-EMPTY-RETRIEVAL-20261204-01/real/verify.py
```

real/verification.json保存逐任务复核，entry-source-manifest.json及index.json冻结入口与原始证据索引；实际版本/config/fixture见远端保存manifest及每任务task.json。评分器、循环/预算/引用/文档护栏未改。本次证据复核人为同一执行者，不称独立人类盲评。

阶段成果已完成：本次修正版开发复测两条均通过；原首次边界1/2及空检索loop_detected原始失败不改。这一次成功不证明模型深层失败原因或多轮稳定性，“首次空、后续有效文档”的健康/停止路径目前仍是本地注入覆盖，真实对照验证的是正常runbook健康路径，不扩大表述。无额外探测、第三任务或未授权重跑，Agent写保持0。

## 用户验收与阶段关闭

2026-12-04，用户已核对本报告及复核汇总，确认本阶段可以关闭：空检索9请求主动不足、正常健康8请求healthy，本次开发复测2/2通过，累计106/113、无未知，修复请求与Agent写0，清理通过。首次失败及原始结果继续保留。本条记录用户验收，不增加实测次数或证明强度。

后续方向：冻结当前版本与少量预先固定保留任务、开展有界重复稳定性验证，再汇总展示。具体新保留变体、重复次数和真实预算尚未建立或批准；现有成功不能代替稳定性结论，开发任务不重标为未见保留。本阶段关闭记录不触发额外远端操作或消耗余额。
