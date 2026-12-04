# OpsRun debugger 问题台账

2026-12-03（Asia/Hong_Kong）。状态为 **本地修复已验证 · 真实验证待运行 · 待总管验收**。

## 模型可见契约与 prompt lint

| 事项 | 记录 |
| --- | --- |
| 来源与版本 | 首次模型批次的 20 项源码清单与修复前工作区核对一致，已知例外是远端控制脚本首行注释。定向读取本地执行者对话 `01a23513-35ba-7011-9f7e-5f44ae94b11a` 第 1020 行及流程核查对话 `01a23a0c-4ae2-74d1-a3fe-9a48b324a8ea` 第 205 行，分别确认原始失败交付与用户要求核查的合并执行建议。[修复前记录](../../.runs/debugger-contract-20261203/before.json) |
| 原始行为与本地复现 | 健康第三次请求的 `service` 数组触发 `invalid_tool_or_parameters`，此前派发 2 次。故障第二次请求的 `type=json_object` 触发 `invalid_plan`，此前派发 1 次。修复前后按原顺序重放，未增加任何派发，`raw_proposal` 均为 null。[健康原始记录](../../.runs/first-model-20261203/remote-evidence/healthy-model-result.json) · [故障原始记录](../../.runs/first-model-20261203/remote-evidence/fault-model-result.json) |
| 原因与不确定性 | 旧 `tools.py:12–16` 用数组简写字符串枚举，旧 `model_client.py:90–95` 用伪 JSON 表示决策。实际校验正确拒绝上述输出。能确认契约歧义和具体拦截点，尚未验证歧义对真实模型输出的因果贡献。 |
| 修复 | 四个工具改为显式参数 schema。单个 `service` 字符串枚举和查询长度边界与运行时共用，运行时从 `required` 读取参数名。请求用合法 JSON 分别示范一次工具调用和一次诊断，明确 API `json_object` 与业务 `type`。保留现有证据门槛、工具顺序自由和预算。[工具校验](../../opsrun/tools.py:21) · [模型提示](../../opsrun/model_client.py:12) |
| 本地回归发现 | 初次实现的长决策 schema 使既有 stub 在提交前耗尽 50,000 保守预留预算。最终使用两条紧凑决策示例，保留显式工具 schema，并压紧上下文 JSON。原预算数值和拦截逻辑保留。[初次回归输出](../../.runs/debugger-contract-20261203/unittest-initial-failure.txt) |
| 实际验证 | 50 项测试通过，`pip check` 无冲突。新增 4 项 lint 检查实际传给 worker 的完整请求、解析后注入真实校验链的示例、非法封装和参数边界、旧失败重放、两场景不同顺序的取证及完整输入大小。健康和故障请求最大为 7,484 / 13,904 bytes，故障样本含 100 条当前日志事件，均在 16 KiB 内。测试用替身返回模型决策及容器观测。[lint](../../tests/test_prompt_lint.py:34) · [测试输出](../../.runs/debugger-contract-20261203/unittest.txt) · [依赖检查](../../.runs/debugger-contract-20261203/pip-check.txt) |
| 证据和未运行项 | 新记录包含源码、系统提示、任务契约、工具 schema 与配置指纹及完整请求样本。首次批次 43 份原始证据与历史 SHA-256 一致。SSH、真实模型冒烟和复跑仍暂停，本批未读取真实凭据或启动容器。[验证记录](../../.runs/debugger-contract-20261203/verification.json) |

## 本地复跑

从 OpsRun 根目录执行。

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_prompt_lint.py -v
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B .runs/debugger-contract-20261203/capture.py
```

## 待恢复的最小接续 prompt

> **待用户明确恢复远端与真实模型执行后使用。** 以本台账和验证记录冻结源码、提示与配置，按原预检、独立 Oracle、重置及清理流程完成一次请求冒烟。通过后健康与依赖停止各跑一次。若授权新增最多 19 次，旧 5 次加本批最多 24 次。若 19 是含旧请求的总上限，只剩 14 次，低于最短 17 次，先停止真实验证。三项验证共享一个累计请求账，先预留剩余任务的最短请求数，单任务仍最多 12 次。冒烟失败保存后停止。接口、资源或结果未知时停止受影响步骤，未知请求计入账本。分别保存两场景结论、Oracle 和清理结果，保留原始失败。

## 健康场景第五次决策复发

2026-12-03。状态为 **本地修复已验证 · 真实验证待运行 · 待总管验收**。

- **复现与版本。** 修复前核对 21 项冻结指纹和 5 项入口指纹。冒烟为合法工具决策。健康前四次依次读取 API、依赖、HTTP、依赖，第五次 HTTP 200 且 `finish_reason=stop`，正文为 `{"type":"json_object"}`。修复前后向真实 LangGraph 与工具参数校验链原序注入保存的五条响应，均在 4 次工具派发后 `invalid_plan`，五条原文及 null 提案均保留。[冒烟记录](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/smoke-result.json) · [健康记录](../../.runs/model-rerun-20261203-b699f81b44/remote-evidence/healthy-model-result.json)
- **请求差异。** 历史记录保存了响应和应用侧输入大小。用冻结源码、原合成问题和保存的四条观测经 mock worker 重建完整请求。重建样本分别为 3,207 与 3,841 bytes，与保存的大小一致。系统提示、示例、任务契约、工具 schema、API 参数相同，返回的模型 ID 和指纹也相同。冒烟题目明确要求一次工具决策且观测为空，健康题目是开放的只读检查且带四条观测。1/9 次调用上限属于控制端配置，未进入请求正文。[修复前重建样本](../../.runs/debugger-healthy-protocol-20261203/before.json)
- **原因与修复。** 业务校验拒绝非法 type 的行为已确认。相同非法值也见于首次故障响应。旧系统提示将字面值 `json_object` 和业务字段 `type` 放在同一句，存在混淆可能。两次历史请求的不同任务指令及观测使总体因果置信度仍低。仅替换这一句，保留合法类型和示例、API `response_format`、校验、证据门槛、工具预算及停止逻辑。重建样本验证只有系统提示文字变化，应用侧大小为 3,180 与 3,814 bytes。[提示修正](../../opsrun/model_client.py:14) · [首次故障记录](../../.runs/first-model-20261203/remote-evidence/fault-model-result.json) · [修复后重建样本及源码、提示、配置指纹](../../.runs/debugger-healthy-protocol-20261203/after.json)
- **验证。** Prompt lint 5 项、全量 54 项、离线重建回放均退出 0。lint 解析实际 worker 请求里的示例并走校验，覆盖相同四步前缀后的合法取证及第 8 次决策提交健康诊断，验证 16 KiB 上限。首批 43 份及本批 41 份记录指纹一致，原请求账保持 17/24。无真实请求、远端操作、密钥读取或容器操作。[Lint 日志](../../.runs/debugger-healthy-protocol-20261203/prompt-lint.json) · [回归日志](../../.runs/debugger-healthy-protocol-20261203/unittest.json) · [重建回放日志](../../.runs/debugger-healthy-protocol-20261203/comparison.json)
- **故障场景待处理。** 第六次合法提交 `insufficient_evidence`，缺 HTTP 复查与 runbook。取证策略和审批修复留待后续。

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_prompt_lint.py -v
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B .runs/debugger-healthy-protocol-20261203/compare.py after
```

**待恢复的最小真实验证提案。** 经用户明确恢复并授权后，沿用同一模型和接口，冻结修正版，使用原健康问题和保存的四条脱敏合成观测做一次协议探测。只验证返回的封装与参数，工具调用不派发，原始响应另存，无自动重试。按累计账预记一次，含未知结果，最多到 18/24。单次合法响应只能说明该样本通过。若要新跑完整健康诊断，至少需 8 次请求，现余 7 次，需要另行明确预算。

## 健康场景单请求协议探测

2026-12-03（Asia/Hong_Kong）。按修订后交接获准执行一次请求。状态为 **探测样本通过 · 已停止 · 待总管验收**。[授权交接](NEXT_ROUND_HEALTHY_PROTOCOL_PROBE_PROMPT_2026-12-03.md:7)

- **版本与入口验证**　沿用原健康问题、原四条脱敏合成观测及时间戳。Mock worker 收到的完整请求与冻结样本一致，验证一次派发、三种额外派发拒绝及零工具 I/O。沿用总管已复跑的 54 项回归。NAS 预检核对了主机、账号、路径、既有部署指纹、锁定依赖、原账及指定凭据文件身份。探测入口和冻结代码只写入独立目录。[本地定向验证](../../.runs/healthy-protocol-probe-20261203/local-check.json) · [预检及部署指纹](../../.runs/healthy-protocol-probe-20261203/preflight.json) · [请求正文](../../.runs/healthy-protocol-probe-20261203/request.json)
- **接口及协议**　一次真实 `deepseek-flash` 请求，输入 3,814 bytes，HTTP 200，`finish_reason=stop`，usage 810 输入、18 输出、合计 828 tokens。原始响应为 `{"type":"tool","name":"get_logs","args":{"service":"api"}}`。现有图校验与工具参数校验通过，响应选择了缺失的 API 日志。HTTP 复查和 runbook 仍缺，探测未取得任何新观测或诊断。校验记录中的 `tool_error` 来自校验替身主动停止，工具 I/O 为 0。未启动 Docker 或接触当前服务。[原始响应](../../.runs/healthy-protocol-probe-20261203/response.json) · [业务校验记录](../../.runs/healthy-protocol-probe-20261203/validation.json)
- **请求账与交接**　派发前将序号 18 写入独立账并绑定原账指纹，实收一条响应，无未知响应或追加请求。累计 **18/24**，首批 43 份和复跑 41 份记录指纹一致。这一次的合规决策只支持该探测样本通过。完整健康诊断从新任务起跑最少需 8 次，剩余 6 次，需要另行授权预算。故障场景与审批修复留待后续。[派发账](../../.runs/healthy-protocol-probe-20261203/intent.json) · [证据复核](../../.runs/healthy-protocol-probe-20261203/verification.json)
