# OpsRun 新 PM 冷启动包

冻结日期为 2026-12-03（Asia/Hong_Kong）。**项目接续由新 PM 负责。旧 PM 对话保留为只读档案，交付本包后不派单、不发新指令。** 用户继续简单审核并在新 PM 与执行者之间转发。以 [当前状态第 20 节](../../docs/execution/CURRENT_STATUS.md:149)、[完整健康验收单](OPSRUN-HEALTHY-20261203-01.acceptance.md) 和既有 `.runs` 记录作为接管基线。本包提供入口和索引。

## 北极星

在一个已登记的隔离容器应用上，用 LangGraph 编排真实只读取证、runbook 检索与假设检查，产出可以核验的诊断。先完成健康对照与依赖停止故障的只读验证。之后才考虑对唯一批准的动作做受控修复，并由独立 Oracle 验证业务恢复。模型负责提出决策，工具层负责参数与资源边界，Oracle 与夹具负责独立环境检查、准备和重置。评测随项目交付，分别记录诊断、证据、权限和环境结果。 [方向交接](../../docs/execution/DIRECTION_REVIEW_HANDOFF.md) · [评测范围](../../README-EVALUATION.md)

## 已关闭项及范围

| 已关闭 | 验收范围 |
| --- | --- |
| Gate 1 夹具 | 原两服务栈的真实健康、依赖停止、恢复和清理。继续复用登记、阈值和资源边界。普通 bridge 下 API 仅绑定 loopback，出站阻断未保证。 [夹具验收](../../docs/execution/ROUND4_REPAIR_REPORT.md) |
| R5、R6 只读工具与图循环 | 白名单诊断工具、runbook 取证、结构和证据校验以及有界 LangGraph 模型循环。各轮按本地或当时真实工具的原口径关闭。 [R5](../../docs/execution/ROUND5_ACCEPTANCE_REVIEW.md) · [R6](../../docs/execution/ROUND6_ACCEPTANCE_REVIEW.md) |
| R7 真实工具接通 | 健康和依赖停止各一次，rules 与 stub 各有结果。该证据用于工具及编排验收。 [R7](../../docs/execution/ROUND7_REAL_TOOL_INTEGRATION.md) |
| 协议探测及完整健康诊断 | 单请求探测只覆盖该条响应。其后 `OPSRUN-HEALTHY-20261203-01` 从空观测起跑，真实模型提交有证据支持的 `healthy`，预算、Oracle、清理通过。执行写入已关闭。 [总管验收](OPSRUN-HEALTHY-20261203-01.acceptance.md) |

以上已关闭事项不纳入首轮重开。两次历史健康失败、单请求探测、一次派发前预检阻塞及最终通过分别保留。单次健康结论的证据范围限该任务。

## 待完成与新 PM 的决策

- **故障只读诊断。** 最近一次依赖停止真实结果在 6/9 次请求时合法提交 `insufficient_evidence`，缺第二次 HTTP 检查和 runbook 证据。预算未耗尽，故障结论未达成。建议新 PM 第一单只让执行者离线回放这一个失败，确认缺项和收口原因后交回。新 PM 再决定修取证引导、决策策略或保留现行行为。 [故障原始结果](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/fault-model-result.json) · [复跑报告](../../docs/execution/MODEL_RERUN_2026-12-03.md:63)
- **首次真实故障验收。** 新 PM 在离线交付后确定是否进入、用哪个已登记场景、需要什么断言及新的可执行预算，并把范围交用户简单审核。健康通过和单次故障失败都不足以给出稳定性结论。重复稳定性、保留任务与独立语义复核继续待办。
- **审批修复。** 等只读故障任务具备可验收证据后，再决定唯一动作、审批与目标参数绑定、恢复持久化、未知写结果核对和独立业务恢复验收。现有 reset 属于测试夹具。复杂策略实验继续后置。

## 唯一账本与冻结索引

**历史计数为 5 → 17 → 18 → 27。本批上限 30，最终 27/30。** 完整健康批次以 18 为基数，新用 9 次，累计序号 19–27，无未决请求。原任务已关闭，账面余量不转作下一任务授权。以后经授权新增调用时，在同一历史链下接续，下一累计序号为 28。提前写派发意图，未知也占一次，先核对未知结果再决定后续。批次内计数可以独立记录，累计账必须接续。保留现有证据与指纹，不另建替代账、复制历史成新基线或清零。

| 核对内容 | 读取现有原件 |
| --- | --- |
| 当前源码与配置 26 项、上次复跑证据 41 份 | [修正版冻结清单](../../.runs/debugger-healthy-protocol-20261203/after.json) 的 `source_sha256`、`batch_sha256` |
| 首批证据 43 份 | [首批总管核验](../../.runs/first-model-manager-20261203/verification.json) 的 `original_evidence_sha256` |
| 健康正式批次证据 36 份 | [本批验证](../../.runs/OPSRUN-HEALTHY-20261203-01/verification.json) 的 `remote_record_sha256`，键相对于 [本批证据目录](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/) |
| 累计起点与历史链接 | [首批汇总](../../.runs/first-model-20261203/remote-evidence/round-summary.json)、[复跑请求账](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/request-ledger.json)、[探测意图](../../.runs/healthy-protocol-probe-20261203/intent.json) 与 [探测回执](../../.runs/healthy-protocol-probe-20261203/response.json) |
| 当前累计 27/30 | [正式批次请求账户](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/request-account.json)、同目录 `request-01` 至 `request-09` 的意图/回执及 [完成记录](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/completion.json) |

健康批次曾将本地重序列化 JSON 的字节指纹与远端原件混用，导致派发前预检退出。只读确认规范化内容相同和目标目录未创建后，才用核实的远端字节指纹开始实际任务。以后分别保留字节指纹与规范化内容指纹，异常不可默默跳过。配置副本中旧 `authorization_source` 文案仅作历史记录，授权口径以用户和已签发正式单为准。 [对账](../../.runs/OPSRUN-HEALTHY-20261203-01/history-reconciled.json) · [验收说明](OPSRUN-HEALTHY-20261203-01.acceptance.md)

## 禁止事项

首轮 PM 只读本地文件、比对指纹和对账，禁止连 NAS、调模型或 agy、启动容器、跑历史入口、改任何产物或派单。新执行者第一单只做本地离线回放，使用保存的合成证据和替身。后续真实操作须按正式单和用户授权限定资源、目标、数据、写路径和预算。禁止触碰既有 NAS 服务，读取或输出凭据与旧数据库，修改原项目，放宽护栏，套用历史 prompt 启动任务，覆盖原始证据，盲目重放未知结果，以及自行发布或投递。

## 转发给新 PM 的首轮 prompt

> 你接任 OpsRun PM，当前工作区为 `D:\Agentswork\Codex\OpsRun`。请从 `opsrun/handoffs/PM-COLD-START-20261203.md` 冷启动。首轮仅本地只读审计。核对 CURRENT_STATUS 第 20 节、正式健康验收单、交接包索引内的四组现有指纹，以及请求链 5→17→18→27 和最终 27/30。对本任务核对 9 对已返回请求意图与回执（累计序号 19–27），检查有无未决请求。确认哪些阶段已关闭、哪些在首轮不得重开。如果指纹或计数不一致，报告具体路径、预期值与实测值，保留原件。请用不超过一页回复，包含核对结果、已关闭边界、未完成项与建议的第一单。现在不要派单、写文件、连接 NAS、调模型或 agy、运行容器。用户审核你的回复后，你再决定是否签发单一离线任务。

## 新执行者的首单模板（待新 PM 签发）

此模板仅供新 PM 在首轮审计后起草新正式单。正式单需明确新任务 ID、唯一执行者、本地可写目录、原始证据路径、离线验收及交付。用户转发该正式单后，执行者接收这一段即可。

> 你是本单唯一执行者。先读我转发的正式单，只做「依赖停止场景提前提交证据不足的离线回放」。用正式单指向的保存响应和工具观测，替换真实模型及工具后端，验证合法 `insufficient_evidence` 收口，复核缺第二次 HTTP 检查及 runbook，并区分预算、环境和策略。交付确切复跑命令、退出码、观察结果、证据路径及尚不能判断的原因。工作写入限定新正式单目录。首单只有离线复现，生产代码、旧证据和累计 27 次请求账保持原样，零 NAS、零模型。完成后把结果交回新 PM。
