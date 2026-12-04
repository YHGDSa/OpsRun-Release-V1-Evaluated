# OpsRun 项目现状快照

生成时间：2026-12-03 15:35（Asia/Hong_Kong）
生成方式：读取本地工作区 `D:\Agentswork\Codex\OpsRun`，复跑 `unittest`（54 项）与 `pip check`，核对 `.runs` 证据与 `docs/execution` 最新报告。本文件是汇总，不替代各轮原始报告。

## 1. 一句话现状

只读诊断原型已跑通"真实模型 + 真实容器工具 + 独立 Oracle + 严格预算"的完整链路，但**真实模型诊断闭环尚未达成**：两批共 17 次请求，健康场景两次均因模型返回非法业务 `type` 被护栏拦截，故障场景最终提交 `insufficient_evidence`。当前处于"健康场景协议已本地修正并验收、等待一次真实探测"的暂停点。

## 2. 项目定位与边界

- 目标：给定受控故障栈，模型通过只读工具（`inspect_service` / `get_logs` / `check_service` / `search_runbook`）取证，输出带 `evidence_ids` 的诊断提案（healthy / dependency_stopped / insufficient_evidence）。
- 已实现：单模型 LangGraph 循环、单接口 Chat Completions 客户端、原始提案/校验/最终结果分离、主停止原因优先、共享请求账、密钥文件注入、prompt lint、远端严格哈希部署、独立 Oracle 与清理审计。
- 明确未实现：Agent 写动作与审批、故障修复、多模型比较、通用平台化、checkpointer 持久化。
- 模型可见数据：合成问题、受控 runbook、公开任务契约、脱敏观测；不暴露 registration、fixture state、marker 金标、Docker/SSH/URL 能力。

## 3. 关键组件

| 文件 | 职责 | 当前要点 |
|---|---|---|
| [opsrun/cli.py](../../opsrun/cli.py) | 可信控制端入口 | rules / graph / stub / model 四模式；model 必须显式 `--model-config`，无 stub 回退 |
| [opsrun/model_client.py](../../opsrun/model_client.py) | 唯一模型适配器 | 无自动重试；`thinking=disabled`、`stream=false`、`json_object`；密钥只注入 worker env |
| [opsrun/model_graph.py](../../opsrun/model_graph.py) | LangGraph 决策循环 | plan→tool→plan / submit→END；步骤、预算、墙钟共同收口 |
| [opsrun/tools.py](../../opsrun/tools.py) | 只读工具与校验 | 工具参数已是显式 JSON Schema；`required` 与运行时校验共用 |
| [opsrun/diagnose.py](../../opsrun/diagnose.py) | 契约、规则基线、结果收口 | 公开任务契约 v2；证据门槛与 runbook 条款校验 |
| [config/deepseek-readonly.json](../../config/deepseek-readonly.json) | 授权配置 | 端点、型号、预算、密钥路径；两项 provider 标志如实为 false |
| [scripts/model_rerun_entry.py](../../scripts/model_rerun_entry.py) | 复跑入口 | 冒烟 1 次 + 健康/依赖停止各上限 9 次；共享持久请求账 |
| [tests/test_prompt_lint.py](../../tests/test_prompt_lint.py) | 提示/契约一致性 | 5 项：示例可解析、schema 与 validator 一致、旧失败回放、输入大小 |

## 4. 版本与环境

- Python 3.12（远端 venv `.venv-r5`），LangGraph 0.2.76、httpx 0.29.0，锁定于 [requirements.lock](../../requirements.lock)。
- 本地检查（本次实跑）：`unittest` **54 tests OK**（1.688s），`pip check` 无冲突。
- 远端执行主机：`siencloud`，项目目录 `/home/siencloud/opsrun-fixture-r2-v01`，普通 bridge，API 仅绑定 `127.0.0.1:18765`。
- 凭据：`/home/siencloud/.config/opsrun/deepseek-api-key`（0600、当前用户 owner、regular file、`O_NOFOLLOW`、可打印 ASCII、≤4096 字节）；密钥不进父进程环境、请求 JSON、日志或报告。
- 接口：`https://api.deepseek.com/chat/completions`，型号 `deepseek-flash`。

## 5. 轮次时间线（同一天内）

| 阶段 | 结果 | 测试 |
|---|---|---|
| R1–R4 夹具与网络修复 | 容器/端口/hash 问题修复，真实健康与故障轮通过 | 19 |
| R5 只读 scripted 原型 | 规则/图 2 场景取证，2 个 P2 关闭 | 27 |
| R6 单模型图与客户端 | 预算类型 P2 修复，原始/校验/最终分离 | 36→39 |
| 取证契约修复 | 最低观测、日志新鲜度、runbook 条款进入请求 | 42 |
| R7 真实工具集成 | 2 场景 × rules/stub，严格哈希上传与清理审计 | 42 |
| **首次真实模型** | 5 请求，两场景均被护栏拦截 | 46 |
| 修正版冒烟 + 两场景 | 新增 12 请求，冒烟通过，诊断仍未达成 | 50 |
| Debugger 契约修正 | 显式 schema + 合法示例 + prompt lint | 50 |
| 健康协议复发修正 | 只改一句系统提示，离线回放通过 | 54 |

## 6. 真实模型两批结果

| 批次 | 冒烟 | 健康 | 依赖停止 | 结论 |
|---|---|---|---|---|
| 首批（5 请求） | — | 3 请求 / 2 派发，第 3 次 `service` 为数组 → `invalid_tool_or_parameters` | 2 请求 / 1 派发，第 2 次 `type:"json_object"` → `invalid_plan` | 均未提交诊断，`raw_proposal=null` |
| 复跑（12 请求） | 1 次合法工具决策，通过 | 5 请求 / 4 派发，第 5 次再次 `{"type":"json_object"}` → `invalid_plan` | 6 请求 / 5 派发，主动提交 `insufficient_evidence`（e1–e5），缺 HTTP 复查与 runbook | 诊断目标均未达成 |

关键事实：

- 所有请求 HTTP 200、`finish_reason=stop`、JSON 可解析；无认证、空内容、截断、超时或响应未知。
- 健康两次失败都是业务 `type` 非法；故障复跑是"格式合法但证据不足"的提前收口。
- 原始失败、`raw_decisions`、`validation`、`final_result`、模型元数据、工具 trace 均分开保存，未改写历史。
- 冒烟合法只证明单次样本，不证明后续协议稳定。

## 7. 预算与用量账

- 累计请求：**17/24**（首批 5 + 复跑 12）；`max_round_calls=24`，剩余 7。
- Token：首批 3,087 + 复跑 9,004 = **12,091**。
- 费用：按峰值缓存未命中参考费率（输入 US$0.30/M、输出 US$1.20/M）保守估算，合计约 **US$0.0039**；**非实际账单，非服务端硬限额**。
- 应用侧闸门：每任务调用数（首批 12，复跑入口降为 1/9/9）、整轮 24、输入 16 KiB、输出 512、请求 15 秒、任务 90 秒、未知结果占额、无隐式重试。
- 注意：配置为 `app_side_stop_controls=true` 时，客户端跳过 token 预留/累计闸门（[model_client.py:84](../../opsrun/model_client.py#L84)、[model_client.py:109](../../opsrun/model_client.py#L109)），token 只做事后核对；当前真正硬执行的是调用数、输入字节与时间。
- 缺口：授权口径是"每任务累计 100k、整轮 200k token"，但配置只有整轮 `max_total_tokens=200000`，未单独建模每任务 100k；如需严格按任务停止，应补入口侧累计校验。

## 8. 已验证的控制

- 密钥：文件身份/权限/owner/格式校验后仅注入模型 worker 的独立 env，父进程 `os.environ` 不变。
- 远端：SSH 主机/账户、daemon、registration 原始 hash、空项目/端口、既有服务字段、磁盘余量预检；按字节哈希备份与替换；未知改动拒绝覆盖。
- 环境：独立 Oracle 前置、模型后同状态后检、reset 后 recovered 检查均 passed；阈值未降低。
- 清理：项目容器/网络无残留、18765 无监听、active registration 字节不变、三项既有服务必要字段不变；镜像/缓存保留。
- 离线：prompt lint 校验实际发给 worker 的请求、示例走真实校验链、旧失败回放、两场景不同合法顺序、完整输入 ≤16 KiB（最大样本 13,904 bytes）。

## 9. 未通过 / 未完成

1. **诊断闭环**：健康无诊断提案；故障未定位到 `dependency_stopped`。不能计算诊断正确率或引用支持率。
2. **故障取证策略**：是否强制 HTTP 复查与 runbook 检索、何时允许 `insufficient_evidence` 提前提交，尚未定稿。
3. **审批修复**：无写工具、无审批绑定、无修复后独立业务后检。
4. **服务端硬限额**：未验证；`provider_hard_limits_verified` / `byte_token_bound_verified` 保持 false，US$1 仅为事后参考。
5. **出站网络**：不保证阻断；网络名 isolated 不代表隔离能力。
6. **独立盲评**：现有复核均为执行者/同族 reviewer，非独立人类盲评。
7. **版本控制**：工作区不是 Git 仓库，靠 source-manifest/hash 固定版本。

## 10. 当前暂停点与下一步

- 最新修正：健康协议只改一句系统提示，移除正文中的 API 格式值 `json_object`；54 项测试与离线回放通过，**真实表现尚未实测**。
- 建议下一步：用首次健康失败点的四条脱敏观测，做 **1 次真实协议探测**（第 18/24），只校验封装与参数，不派发工具、不启动 Docker、失败即停。
- 预算约束：完整健康诊断至少还需 8 次，当前仅剩 7；若要做完整闭环，需另行明确新增预算，不能把剩余额度当整批授权。
- 故障场景的提前提交属于另一条线，需先定取证策略，不在探测轮混修。

## 11. 证据索引

- 首次真实模型：[FIRST_MODEL_READONLY_2026-12-03.md](FIRST_MODEL_READONLY_2026-12-03.md)、[验收](FIRST_MODEL_READONLY_ACCEPTANCE_2026-12-03.md)、`.runs/first-model-20261203/`
- 复跑批次：[MODEL_RERUN_2026-12-03.md](MODEL_RERUN_2026-12-03.md)、`.runs/model-rerun-20261203-b699f81b44/`
- 契约修复：[DEBUGGER_LOG.md](DEBUGGER_LOG.md)、`.runs/debugger-contract-20261203/`、`.runs/debugger-healthy-protocol-20261203/`
- 流程核查：[WORKFLOW_REVIEW_2026-12-03.md](WORKFLOW_REVIEW_2026-12-03.md)
- 下一轮探测：[NEXT_ROUND_HEALTHY_PROTOCOL_PROBE_PROMPT_2026-12-03.md](NEXT_ROUND_HEALTHY_PROTOCOL_PROBE_PROMPT_2026-12-03.md)
- 历史轮次：R1–R7 报告见同目录；远端证据在对应 `.runs/*/remote-evidence/`。

## 12. 阅读顺序建议

`AGENTS.md` → 本快照 → `CURRENT_STATUS.md` 第 17 节 → 两批真实模型报告 → `DEBUGGER_LOG.md` → 下一轮探测 prompt。
