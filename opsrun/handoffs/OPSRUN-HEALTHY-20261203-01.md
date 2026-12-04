# OPSRUN-HEALTHY-20261203-01 完整健康诊断交接单

2026-12-03（Asia/Hong_Kong）。轮次为第 19 节总管验收之后的完整健康诊断复跑，一次健康任务。范围和验收沿用 [当前状态第 19 节](../../docs/execution/CURRENT_STATUS.md:141) 与 [总管执行 prompt](../../docs/execution/NEXT_ROUND_FULL_HEALTHY_PROMPT_2026-12-03.md)。

## 派发与写入范围

- 总管为 [OpsRun 项目总管](codex://threads/01a234e3-80c6-77d0-94e5-86f20e63f22b)。指定接收方为 [OpsRun 执行者](codex://threads/01a23513-35ba-7011-9f7e-5f44ae94b11a)。
- **交接单已备妥，待派发。** 用户交接记载执行者尚未开工。本次未给执行者会话发信，未核实该会话最新状态，工作区也未发现本任务的派发回执。写入租约未签发。新调度失败计数待首次执行回执，历史两次失败单独记账。 [接件请求](INTAKE-20261203.md)
- 明确派发后，本任务的本地可写目录为 `D:\Agentswork\Codex\OpsRun\.runs\OPSRUN-HEALTHY-20261203-01\`，用于新增批次入口、入口测试、配置副本和证据。远端可写目录为 `/home/siencloud/opsrun-fixture-r2-v01/.runs/OPSRUN-HEALTHY-20261203-01/`，用于同步本批所需入口和冻结代码副本，并保存新登记副本、状态和回执。新目录已存在或发现同一任务在执行时，先核对归属和回执。
- 运行仅涉及原登记的隔离测试栈及其常规 build、prepare、verify、reset、cleanup。保持原资源身份、loopback 18765、资源配额和网络边界。项目源目录、旧批次目录、活动登记、NAS 既有服务均按原口径保护。禁止保存凭据内容。当前建单动作不启动运行，也不授予额外写入权。

## 已知失败、观测及未决原因

| 尝试 | 实际结果 | 证据与可确认判断 |
| --- | --- | --- |
| 健康完整尝试 1 | 3 次确认请求、2 次工具派发。第 3 次返回 `inspect_service`，其中 `service` 是 `["api","dependency"]`。以 `invalid_tool_or_parameters` 停止，无诊断提案。 | 3 次响应均为 HTTP 200 且 `stop`。直接停止点是应用参数校验，可排除这一停止由 HTTP 请求失败或耗尽请求预算触发。工具契约当时存在表达歧义，模型生成数组的原因未证实。 [原始健康记录](../../.runs/first-model-20261203/remote-evidence/healthy-model-result.json) |
| 健康完整尝试 2 | 5 次确认请求、4 次工具派发。第 5 次返回 `{"type":"json_object"}`，以 `invalid_plan` 停止，无诊断提案。缺 HTTP 复查、API 日志及 runbook。 | 5 次响应均为 HTTP 200 且 `stop`，当时用量 5/9。应用在结构校验停止，预算和接口错误未触发停止。独立 Oracle 的已保存前检、后检与恢复回执通过。提示用词可能诱发字段混淆，是否为根因仍未确定。 [原始健康记录](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/healthy-model-result.json) · [批次报告](../../docs/execution/MODEL_RERUN_2026-12-03.md) |
| Debugger 单请求探测 | 只调整一句提示后，以原问题和第 5 次请求前的四条历史合成观测请求 1 次。HTTP 200、`stop`、828 tokens，合法返回 `get_logs({"service":"api"})`，工具 I/O 为 0，无诊断提案。 | 该次输出合规，选择了缺失的日志取证。两次失败未证明具有共同根因。一次探测也无法消除协议复发、提前提交或缺证据的可能。 [原始响应](../../.runs/healthy-protocol-probe-20261203/response.json) · [验证](../../.runs/healthy-protocol-probe-20261203/validation.json) |

历史账合计 18 次，组成是首批 5 次、第二批 12 次和探测 1 次，包含对应的其他场景及冒烟。阶段账、原始失败和单请求探测均保留。 [第二批请求账](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/request-ledger.json) · [探测派发账](../../.runs/healthy-protocol-probe-20261203/intent.json)

## 执行及验收口径

1. 单个健康任务，从新 state、新合成 marker 和空观测开始。问题为 `Check current registered API`。沿用已验证的 `deepseek-flash` 接口、冻结提示、四个只读工具、严格 validator、锁定依赖和原 0600 凭据文件。先核对主机、账户、daemon、磁盘、端口、登记、资源及实际部署指纹。入口只需这个健康场景，无额外冒烟。故障场景和审批修复后置。 [冻结源码及提示指纹](../../.runs/debugger-healthy-protocol-20261203/after.json)
2. 本批 `max_calls=12`、`max_round_calls=12`。累计从 18 起算，本批首序号 19，累计最多 30。用户允许本任务确需继续取证或提交时超过旧累计 24 次。worker 派发前记账，未知结果占额，先对账再处理异常，禁止盲目重放。每请求输入 16 KiB、输出 512、15 秒，任务 90 秒。发生既有停止条件即收口，不因还有余额追加请求。
3. 可见通过现象为模型用当次真实观测提交合法且证据支持的 `healthy`，包括至少一次 API 状态、两次依赖状态、两次 HTTP、一次 API 日志、适用的 runbook 及合法引用。Oracle 独立验收健康前检、同状态后检和恢复，遵循原断言。清理审计记录项目容器和网络无残留、端口释放及既有服务必要字段不变。诊断和环境结果分别判定。

## 验收命令与产物

本地从项目根目录运行，任务入口测试文件按下列名称放在本任务目录。现有 54 项回归已有留存，本批运行新入口的定向测试及依赖检查。定向测试用替身验证累计序号跨过 24、实际第 13 次 worker 派发被拒、未知结果占额及旧证据未覆盖。

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .runs/OPSRUN-HEALTHY-20261203-01 -p test_healthy_entry.py -v
.\.venv\Scripts\python.exe -B -m pip check
```

远端由本批入口在原项目根目录调用现有夹具 CLI。下列为验收回执应对应的命令，验收时保存实际 argv、退出码、stdout 和 stderr。健康检查分别在模型前后各执行一次。

```sh
cd /home/siencloud/opsrun-fixture-r2-v01
run_dir=.runs/OPSRUN-HEALTHY-20261203-01
python3 -B -m eval.fixtures.cli verify --phase healthy --registration "$run_dir/registration.json" --state "$run_dir/healthy-state.json"
python3 -B -m eval.fixtures.cli reset --registration "$run_dir/registration.json" --state "$run_dir/healthy-state.json"
python3 -B -m eval.fixtures.cli verify --phase recovered --registration "$run_dir/registration.json" --state "$run_dir/healthy-state.json"
python3 -B -m eval.fixtures.cli cleanup --registration "$run_dir/registration.json" --state "$run_dir/healthy-state.json"
```

交付本地任务目录内的可复跑入口及其精确执行和采集命令、入口定向测试回执、预检与源码/提示/配置指纹、带历史链的请求账、原始响应与模型诊断结果、工具轨迹与引用校验、Oracle 前后及恢复回执、清理与最终审计、用量和停止原因汇总。失败同样交回原始证据，任务不追加第二轮。由总管复核并记录验收。
