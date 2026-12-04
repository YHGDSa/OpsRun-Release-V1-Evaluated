# 下一阶段：本地修复与待批准真实验证

2026-12-03（Asia/Hong_Kong）。本轮执行者接管用户指定成果：完成依赖停止真实只读诊断，并保护健康路径。本地修复与回归完成；真实模型依赖停止诊断仍 **待运行**。未 SSH、未调用模型或 agy、未运行远端容器；新增请求 **0**，历史累计 **27**，没有启用新批次授权。

## 接管与历史核对

按 NEXT_PHASE_PM_PROMPT 接续当前物理目录。检查保存的健康 completion 与 9 对 intent/receipt，累计序号 19–27 连续、returned，无未决；没有重新遍历历史指纹或改写原账。当前目录没有可用 Git 元数据，因此用修复前源码副本、统一 diff 和文件 SHA-256 标识工作树。

保留 PM_PHASE_REVIEW 中当时 53/54 的记录。本轮修改前全量为 54/54（1.332 秒），不以这一次通过否认边界不稳定。新增固定时钟反例在修复前确定性失败：读取开始 `.000900`、日志 `.001000`、结束 `.002000` 时，当轮错误事件被误判未来。原函数也会把在读取完成时已经超过 30 秒的事件误列为 current。

## 本地改动

- `opsrun/tools.py`：300 秒后端读取下界仍取开始时刻；新鲜度与 window_end 取读取完成时刻。保留 30 秒范围、未来事件拒绝、类别过滤、字节/行数限制及资源校验。固定时钟覆盖读取期间新增日志、真正未来日志、30 秒边界与过期日志。
- `opsrun/diagnose.py` / `model_client.py`：每次请求 task_contract 增加 progress，按已成功返回的观测计算每类缺少数量，并显示单任务还可请求次数（包含当前请求）。只报告数量，不代写结论，不自动调用工具、不重试提案。文档是否相关、引用是否支持仍由原校验检查；合法 insufficient_evidence 仍立即停止，原始响应不丢失。
- `scripts/next_phase_support.py`：新批账户从 batch=0、历史=27 分开记账，累计序号从 28 开始；故障两次、健康一次各最多 12，请求总量最多 36，支持更小批次。派发前持久 intent；非确认响应占额且阻断后续；已有账拒绝覆盖。复用原审计客户端和持久写入方法，没有运行旧入口。
- `ModelClient` 的可配置批上限允许到 36，仍执行配置的实际较小上限；累计 63 不作为 max_round_calls。旧配置文件保持原值及历史用途，不代表当前新授权。新运行必须先取得用户批准，再生成当批配置。
- 进度字段最初较长，导致离线 stub 的字节预留触及旧 50,000 额度，全量出现 6 failures/1 error。已压缩为缺项映射，并将 **stub 演示专用**预留调整为 60,000；真实配置和单请求限制未随之增加。失败原文保留在 `full-suite-first-failed.json`，最终全量另存。

未修改 model_graph 编排、观测最少次数、runbook、结论校验、夹具或 Oracle。时间边界与历史故障提前收口是两个问题，不能用前者解释后者。

## 测试与轨迹复核

最终源码稳定后实跑全量 **59 tests OK，1.588 秒**；pip check：`No broken requirements found.` 包含旧非法 type/service、过期/无关证据、资源和调用预算护栏。新增账户测试使用注入 worker，不读取凭据、不发网络请求：36 次后拒绝第 37 次、每任务拒绝第 13 次、累计 28–63 连续、未知请求占额/阻断及较小批次。

本地复跑命令（项目根目录）：

```powershell
.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_log_window.py -v
.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_next_phase.py -v
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.venv\Scripts\python.exe -B -m pip check
.venv\Scripts\python.exe -B .runs/next-phase-local-20261203/review_local.py
```

原始历史响应和工具数据注入当前 LangGraph 后：

| 轨迹 | 离线结果 | 观测与请求 |
| --- | --- | --- |
| 历史故障 | 原始合法 insufficient_evidence 与最终结果完整保留 | 6 响应、5 工具；缺一次 HTTP、一次 runbook；非预算停止；新增 progress 在提交前准确显示两项缺口 |
| 已验收健康 | 原始 healthy 提案及最终 completed 保持 | 9 响应、8 工具；引用和内容支持通过，无缺项 |

上述回放的新请求体最大分别 4,766 / 7,690 bytes；全量中的生产 worker 请求构建测试另覆盖 100 条日志事件等较大输入，仍满足 16 KiB。回放客户端为注入模式，不能作为新增真实成功结果。固定时钟前后原始结果确认旧版漏收、新版收录读取期间日志；新测试也确认未来与过期事件继续被拒。

复核者：本轮同一执行者做工程检查与历史轨迹比对；没有独立人类语义盲评，也不能证明修改后模型一定补齐检查。后续真实关键主张需对当轮原始引文逐条复核。

唯一新增原始证据目录：[next-phase-local-20261203](../../.runs/next-phase-local-20261203/)。包含修复前源码、三个 diff、时间边界前后 JSON、健康/故障回放（含完整新请求）、完整测试输出及 source-manifest。原历史证据保持原位。

## 一次性远端与预算申请（未批准）

申请沿用 SSH `agentmemory-hub`、原主机/用户及 `/home/siencloud/opsrun-fixture-r2-v01` 登记栈。限定当前两服务、普通专用 bridge、API loopback18765、原资源配额。先只读核对身份/登记/端口/既有服务和旧账；仅在原项目中以新目录备份传输本次冻结应用及新入口，必要 build/prepare、新 state/marker、注入依赖停止、独立 Oracle 前后检、reset/recovered/cleanup 与最终审计。不得执行旧 hardcoded 入口或更改 NAS 既有服务、主机权限/防火墙。网络仍不保证出站阻断。

模型沿用 `https://api.deepseek.com/chat/completions` 的 `deepseek-flash` 与原 0600 credential 引用；仅发送合成问题、受控状态/日志类别、受控 runbook 与工具契约，不发送登记、私有 marker 金标或凭据。诊断只建议恢复，不调用 start_dependency。

推荐新增 **最多 36 次**，历史 27 完整保留、累计最多 **63**，下一个累计序号 **28**。故障最多两次尝试、健康最多一次回归，各最多 12；可选一请求探测占相应任务及这 36 次额度。故障成功后无需第二次尝试；本次影响共享工具/模型请求，计划做一次真实健康回归。失败只有在预算内且原因可局部修复时才重跑，不为用满额度运行。

维持每请求输入≤16 KiB、输出≤512、请求≤15 秒、单任务活跃≤90 秒和现有工具预算。费用/token 仅事后汇总，不宣称服务端硬限额。获批后在同一任务完成传输预检、必要准备、诊断、允许范围内修复/重跑、Oracle 与清理；正常步骤不重复请示。

停止受影响操作的条件：新预算未批/耗尽、请求未知需对账、资源身份或端口冲突、无法确认安全清理、需要碰既有业务或改变判据。真实失败仍保留原始结果；本阶段剩余成果为真实 dependency_stopped 通过及当轮证据复核，审批修复、保留任务和稳定性研究继续后置。

## 后续授权与交接

用户随后回复“批准，并且写prompt让新执行者开始干活”，已批准上面的原栈范围与新增最多 36 请求方案。上文“未批准”保留为提交申请时状态；新执行按 [正式接续 prompt](../../opsrun/handoffs/NEXT_EXECUTOR_REAL_DIAGNOSIS_20261203.md) 开始，不重复询问。此次仅编写交接与状态记录，实际请求仍为 27。
