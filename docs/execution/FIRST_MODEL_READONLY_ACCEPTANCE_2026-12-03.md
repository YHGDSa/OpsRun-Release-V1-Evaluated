# 首次真实模型只读运行：总管复核

日期：2026-12-03（Asia/Hong_Kong）。接收工作区第三个 agent 对话的交付。总管本轮仅静态审阅、本地离线回归与保存记录核验；未连接 NAS、读取真实凭据、调用模型、修改应用或进入审批修复。

## 1. 验收结论

**首次真实模型运行的取证交付验收通过；真实模型诊断闭环未通过。** 两个开发场景各运行一次，共 5 次确认请求，两次均未提交诊断提案。不能记为正确诊断、模型主动拒答或任务成功；也不能据此判断根因推理能力。失败发生于决策/参数契约，原始失败继续保留。

Gate 1、R5、R6 不重开。补充核对 R7 四份 rules/stub 结果与版本链，按其“真实工具 + 新图循环 stub 集成”范围接收通过；它们属于旧应用/runbook 版本，不冒充本次真实模型成绩。

## 2. 源码与版本核对

- [本次执行报告](FIRST_MODEL_READONLY_2026-12-03.md:3) 明确第三个 agent 来源、首次两任务及授权口径。总管没有读取该对话原文；运行授权来源依据交接、公开配置和登记副本接收，不补造独立授权记录。
- [source-manifest.json](../../.runs/first-model-20261203/source-manifest.json) 共 20 项，当前 19 项匹配；唯一差异为 scripts/first_model_remote.py 首行说明修正。保存的 executed-first_model_remote.py 与原清单及远端 controller_sha256 一致，逐行比较仅首行 docstring 不同。
- [transfer-manifest.json](../../.runs/first-model-20261203/remote-evidence/transfer-manifest.json) 的 after 与上传清单、当前 12 个应用/锁文件/公开配置/入口 hash 全部一致。4 个替换前备份 hash 匹配 before；R7 的 10 项 after 接续到本次 before。夹具 hash 实算仍为 bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c。
- [model_client.py:30](../../opsrun/model_client.py:30) 限定本次真实接口、型号、指定凭据路径及应用侧上限；[52 行](../../opsrun/model_client.py:52) 在打开文件后以 fstat 校验 regular/0600/owner/大小，密钥仅加入独立 worker env，父进程环境不改。[111 行](../../opsrun/model_client.py:111) 在 worker dispatch 前累计共享请求账。[203 行](../../opsrun/model_client.py:203) 的 worker 禁用重试、重定向和环境代理。此为代码及假凭据测试核验，不代表读取过真实密钥或进行了内存取证。
- [first_model_entry.py:55](../../scripts/first_model_entry.py:55) 仅两个固定场景，共享 ledger；模型上下文由问题、公开契约、脱敏观测组成，不传 Oracle 答案/marker。[model_graph.py:32](../../opsrun/model_graph.py:32) 仍由 LangGraph 调度，非法决策或工具参数停止，未开放写工具。

## 3. 本轮实际离线复验

总管执行 `.venv\Scripts\python.exe -B -m unittest discover -s tests -v`：**46 tests OK，1.294s**；pip check 无依赖冲突。LangGraph 既有 PendingDeprecationWarning 保留。新增适配测试使用假文件描述符及 mock worker，没有读取真实凭据。

另将本批 raw_decisions 依次注入当前真实图与工具校验器，后台使用测试替身：健康仍为 invalid_tool_or_parameters，2 次工具 dispatch；故障仍为 invalid_plan，1 次 dispatch；两者 raw_proposal 仍为 null。此为离线失败重放，不是新的模型请求或容器集成。

本轮证据：[unittest.json](../../.runs/first-model-manager-20261203/unittest.json)、[pip-check.json](../../.runs/first-model-manager-20261203/pip-check.json)、[核验结果与原证据指纹](../../.runs/first-model-manager-20261203/verification.json)、[可重放的本地审计脚本](../../.runs/first-model-manager-20261203/verify_evidence.py)。

## 4. 真实结果与环境记录核对

| 场景（各 1 次） | 确认模型请求 | 实际工具 dispatch | 停止原因 | 诊断提案 |
|---|---:|---:|---|---|
| 健康 | 3 | 2 | invalid_tool_or_parameters | 无 |
| 依赖停止 | 2 | 1 | invalid_plan | 无 |

5 次响应均保存 HTTP 200、finish_reason=stop、可解析 JSON、API usage；raw_content 逐项解析后与 raw_decisions 相同，没有未知请求。健康失败是 service 数组；故障失败是 type=json_object。最终 insufficient_evidence 是系统收口，[原始模型结果](../../.runs/first-model-20261203/remote-evidence/healthy-model-result.json) 未被改写成模型诊断。

逐项重算 usage：输入 2,989、输出 98、合计 **3,087 tokens**。按报告所列单价重算约 US$0.0010143；本轮未联网复核现价或查询账单，此值仅为原报告费率下的参考估算。200k token/US$1 为事后参考，不能声称是供应商或应用的硬 token/金额上限。应用实际使用请求数、输入 bytes、输出参数及时间停止控制。

核对 6 份 Oracle 回执（两场景的前检、同状态后检、恢复检）：退出码 0，passed=true，各保存 3 个样本。init/build/prepare/inject-fault（仅故障）/reset/cleanup 回执退出码均为 0，completion 无执行/重置/清理错误。[最终审计](../../.runs/first-model-20261203/remote-evidence/final-audit.json) 保存项目容器/网络为空、18765 无监听、三项既有服务必要字段前后一致、登记及夹具未变。**这是已保存运行记录的核验，不是总管新探测的远端现状。** 普通 bridge 仍不保证出站阻断。

## 5. 下一步判断

优先澄清模型可见的工具与决策契约，再考虑新的真实复跑。依据：[tools.py:12](../../opsrun/tools.py:12) 将 service 枚举简写为数组；[model_client.py:90](../../opsrun/model_client.py:90) 用含 string/object 占位符及竖线枚举的伪 JSON 表达决策。运行时拒绝数组/非法 type 是正确的，但面向模型的表达存在歧义。

这是一项有源码及真实失败依据的接口可用性问题，尚未通过对照实验证明它是两次失败的唯一原因。应显式声明单个字符串枚举、对象字段、必填与禁止额外字段，提供合法 JSON 示例，并说明 API json_object 与业务 type 的区别。保持现有四工具白名单、单目标校验、证据门槛和预算；不接受数组、不自动改写原始决策、不增加重试、不规定唯一工具顺序。

下一轮先完成局部修正、离线契约对照和原始失败重放；首批失败证据不覆盖。原授权仅覆盖本次首次两任务，不据剩余请求额度自动追加运行。新的真实轮次另存版本与预算计划后交回审阅，审批修复和新场景继续后置。执行者 prompt 见 [NEXT_ROUND_PROTOCOL_CLARITY_PROMPT_2026-12-03.md](NEXT_ROUND_PROTOCOL_CLARITY_PROMPT_2026-12-03.md)。
