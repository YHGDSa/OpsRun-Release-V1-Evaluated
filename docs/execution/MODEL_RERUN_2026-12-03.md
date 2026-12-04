# 修正版真实只读验证：冒烟与两场景同批次

2026-12-03，Asia/Hong_Kong。批次 `model-rerun-20261203-b699f81b44`。依据用户恢复指令及 [接续 prompt](NEXT_ROUND_MODEL_RERUN_PROMPT_2026-12-03.md)，完成入口适配→一次单请求冒烟→健康/依赖停止各一次。**冒烟通过；两个场景诊断目标均未达成。本轮新增 12 次请求，历史 5 次累计 17 次，未超过新增 19 / 累计 24 上限；没有自动重试、追加轮次或审批修复。**

## 版本与本地验证

执行前及收集后核对 debugger [verification.json](../../.runs/debugger-contract-20261203/verification.json) 的 21 个源码/配置指纹，均匹配。系统提示、工具 schema、runbook 与运行时 validator 未修改。沿用总管已复跑的 50 项测试及依赖验收，没有把它们包装成此轮重新实跑。

本轮只新增运行入口：

- [model_rerun_entry.py](../../scripts/model_rerun_entry.py)：独立批次目录、一次冒烟、条件式启动原两任务；每任务实际客户端上限 9，而不是直接使用基础配置中的 12。
- [model_rerun_support.py](../../scripts/model_rerun_support.py)：同一个持久请求账，从历史 5 起算，分配 smoke/healthy/fault 为 1/9/9；使用原 ModelClient 和 LangGraph，不新增自主执行器。worker 派发前持久化 intent 与累计序号，响应未知占额并阻止后续阶段；已有账/证据拒绝覆盖或重新初始化。
- [model_rerun_remote.py](../../scripts/model_rerun_remote.py)、[model_rerun_integration.py](../../scripts/model_rerun_integration.py)：复用预检、严格 hash 备份传输与采集，远端基线切换为首批 transfer-manifest.after；新目录含独立随机批次 ID，不绑定首批输出目录。
- [test_rerun_entry.py](../../tests/test_rerun_entry.py)：3 项针对性离线测试验证冒烟失败不启动场景、三阶段序号 6—24 与第 25 次 worker 不派发、未知响应占额且不得进入后续阶段。

命令 `.venv\Scripts\python -B -m unittest discover -s tests -p test_rerun_entry.py -v`：**3 tests OK，0.345s**。初次有两个测试在 Windows 沙箱默认临时目录上遇到 os.replace WinError650，尚未进行任何真实请求；改用工作区 `.runs` 临时目录后通过，没有改掉远端账本的 fsync/原子替换。本地检查摘要见 [review.json](../../.runs/model-rerun-20261203-b699f81b44/review.json)，这是工程摘要而非原始 stdout。[新增入口指纹](../../.runs/model-rerun-20261203-b699f81b44/entry-manifest.json) 独立保存，不覆盖冻结的 debugger 清单。

## 当前预检与部署

SSH 保留严格主机校验，普通沙箱连接被拒后通过工具网络审批执行，未改权限。核对原主机/账户、daemon ID、active registration 原始 hash、项目目录及路径身份、磁盘余量、空项目/loopback 18765、三项既有服务必要字段和 0600 凭据文件身份。磁盘要求至少 512 MiB 余量，实测值记录于 [preflight.json](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/preflight.json)。不读取或输出密钥内容。

以首批已部署 after 指纹为基线，备份被替换的旧应用；同步冻结修正版、锁文件及本批入口后逐文件核对。仅在 `/home/siencloud/opsrun-fixture-r2-v01` 内写入批准代码与新 `.runs/model-rerun-20261203-b699f81b44`；首批 state/登记/轨迹、R7 证据及 NAS 既有服务不覆盖。原 43 份首批证据字节指纹复核一致。[传输前后 hash](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/transfer-manifest.json)。

原 eval bundle 仍为 `bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c`；project、两容器、普通 bridge、loopback 18765、CPU/内存/PID 限制不变。锁定依赖核对及远端 pip check 通过，未安装/升级包或更改网络/防火墙。基础接口、deepseek-flash、指定 api_key_file 和合成数据范围沿用授权，密钥仍只进入模型 worker 独立 env。

实际控制命令：

```powershell
.venv\Scripts\python -B scripts/model_rerun_integration.py model-rerun-20261203-b699f81b44
.venv\Scripts\python -B scripts/model_rerun_integration.py model-rerun-20261203-b699f81b44 collect
```

本批只执行一次 execute、一次只读 collect；[执行回执](../../.runs/model-rerun-20261203-b699f81b44/execute-transport.json)、[采集回执](../../.runs/model-rerun-20261203-b699f81b44/collect-transport.json) 保留。中断不得换新目录从 5 清零，应先收集/对账；本次没有响应未知或重启续跑。

## 冒烟、请求账与实际结果

一次冒烟使用同一真实 ModelClient、修正版 SYSTEM_PROMPT 和工具 schema；HTTP200、stop、可解析 JSON，返回：

```json
{"type":"tool","name":"inspect_service","args":{"service":"api"}}
```

使用原 Tools.call 的前置参数校验路径，以无 IO 的本地 sentinel 替换派发进行验证，**没有执行此工具或启动测试容器**；通过后才启动两场景。[smoke-result.json](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/smoke-result.json) 保留原始输出与调用元数据。冒烟仅验证一次合法响应，不代表模型后续都遵守协议。

[request-ledger.json](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/request-ledger.json) 的累计起点为 5，历史摘要 hash 指向首批真实记录；本轮 intent/receipt 序号连续 **6—17**，全部 returned、request_sent=true、HTTP200。分阶段用量为 **1 / 5 / 6**，上限 **1 / 9 / 9**。新增 12、累计 17，剩余额度不自动消耗或转成新整批授权。新账拒绝覆盖/重建；没有把未知请求按零处理。

| 阶段 | 请求数 | 实际工具取证 | 原始提案 | 最终结果与目标 |
|---|---|---|---|---|
| 单请求冒烟 | 1 | 0 | 合法工具决策，未提交诊断 | 冒烟通过 |
| 健康 × 1 | 5 | 4 | 未提交诊断 | invalid_plan；healthy 目标未达成 |
| 依赖停止 × 1 | 6 | 5 | insufficient_evidence，引用 e1—e5 | insufficient_evidence；dependency_stopped 目标未达成 |

### 健康的自然失败

模型先合法执行 api 状态、dependency 状态、一次 HTTP、dependency 复查；第 5 次模型输出为：

```json
{"type":"json_object"}
```

业务 type 仍违反 tool/diagnosis 契约，结构校验立即停止；没有第 5 次工具派发或自动修补输出。缺 HTTP 复查、API 日志和 runbook。原始提案为 null，最终证据不足为系统收口，不能记作模型主动拒答或健康诊断成功。[healthy-model-result.json](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/healthy-model-result.json)。诊断阶段 elapsed_s=5.494。

### 故障的自然失败

模型取得一次 HTTP 503、api 运行、两次 dependency 停止，以及 API 当前连接错误日志后主动提交：

```json
{"type":"diagnosis","proposal":{"conclusion":"insufficient_evidence","evidence_ids":["e1","e2","e3","e4","e5"]}}
```

结构与引用编号合法，但未作 HTTP 第二次检查，也未检索 runbook。当前日志有 7 个新鲜连接错误事件，未发现观测矛盾；缺证据未补齐，原始结论与最终证据不足一致。6/9 请求时就提交，不能归因于预算耗尽。合法的谨慎收口不等于完成已登记故障定位，不能以合法引用代替证据支持。[fault-model-result.json](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/fault-model-result.json)。诊断阶段 elapsed_s=6.884。

两任务各用新 init/state/marker，完整 raw_decisions/raw_proposal、validation、final_result、模型元数据和工具 trace 均保存。没有改 frozen prompt/schema/validator 来制造通过，没有规则强行代写模型提案；两场景都未取 runbook，故不存在本轮模型诊断文档引用支持通过的成绩。

## 分开判定与清理

- **接口层**：本轮 12 次确认请求，HTTP200、stop、JSON 可解析，无响应未知；输入/输出/请求/任务控制不变。可解析不代表业务决策合法。
- **决策层**：冒烟合法；健康后续再次出现非法 type；故障提案格式合法并主动证据不足。清晰 schema 的本地验收不能推定已解决所有真实输出问题，当前结果也不能证明契约歧义是首批失败的唯一原因。
- **诊断层**：健康没有诊断提案；故障没有定位到 dependency_stopped，两目标均未达成。不据两场景一次样本计算通用模型正确率或图收益。
- **环境层**：两个场景独立 Oracle 前检、模型后同状态后检、reset 后 recovered 检查均 passed，阈值未变。Oracle 未传给诊断器；不是模型诊断成功的替代判据。
- **清理层**：两轮按登记完整 ID reset/cleanup，completion 无主要/清理错误。[最终审计](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/final-audit.json) 确认项目容器/网络无残留、18765 无监听、active registration 原字节不变、三项既有服务必要身份/运行字段不变；镜像和缓存保留，无 prune。
- **复核性质**：本报告为执行者工程证据复核，非独立人类盲评；审批修复未启动。

## usage 与停止点

[round-summary.json](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/round-summary.json) 记录新批 prompt=8,789、completion=215、total=**9,004 tokens**；含冒烟 647、健康 3,625、故障 4,732。历史首批 3,087 与本轮合计 12,091 tokens，历史成本/失败没有抹去。

采用原配置的峰值未命中参考费率，本轮估算约 **US$0.0028947**，与历史参考合计约 US$0.003909；未查询实时价格或实际账单，不宣称扣费实测或服务端硬限额。200k token/US$1 仍仅事后参考，两项 verified 标志仍 false。没有因为额度未用满而增加请求。

批次完成并停止；诊断闭环仍未通过。请总管据本批原始结果判断后续局部调整，不能将冒烟通过或 Oracle passed 升级为模型诊断通过，也不自动进入审批修复、更多场景或额外轮次。
