# 下一轮执行者 prompt：澄清决策契约（本地）

> **已暂停，当前不可执行（2026-12-03）。** 用户要求先核查流程效率；总管已撤回“修正与真实验证必须分两次交接”的安排。本文以下保留为历史计划，恢复时以新指令为准。核查见 [WORKFLOW_REVIEW_2026-12-03.md](WORKFLOW_REVIEW_2026-12-03.md)。

日期：2026-12-03（Asia/Hong_Kong）。可直接转发以下内容。

---

你是 OpsRun 执行者，工作区 D:\Agentswork\Codex\OpsRun。先读 AGENTS.md、docs/execution/CURRENT_STATUS.md、FIRST_MODEL_READONLY_2026-12-03.md 和 FIRST_MODEL_READONLY_ACCEPTANCE_2026-12-03.md。

当前事实：首次真实模型两场景均未提交诊断，5 次请求/3,087 tokens；健康返回 service 数组，故障返回 type=json_object，均正确拦截。总管复跑 46 tests OK、pip check 无冲突。Gate 1/R5/R6 保持关闭，R7 按 rules/stub 真实工具集成范围接收通过。不要重做夹具或把历史失败改成成功。

本轮只完成本地协议表达修正及离线验证，不连接 NAS、不读取真实密钥、不调用模型/agy、不上传、不进入审批修复。

1. 检查 opsrun/tools.py 的 CONTRACTS、运行时参数校验，以及 model_client.py 发给模型的完整请求。以最小改动消除 service 数组枚举与伪 JSON 示例的歧义：显式表达 service 是单个 string，enum 为 api/dependency；参数对象的 required、额外字段限制和其他类型/长度约束应与实际 validator 一致。注意当前 Tools.call 用 CONTRACTS[name] 的键作参数名，不能把 schema 元字段误当参数。使用简单共享定义或明确转换，避免为此新建通用工具框架。
2. 明确每轮仅返回一个 tool 或 diagnosis 决策；给出合法 JSON 示例，解释 response_format=json_object 只约束 API 输出格式，业务 type 仍仅 tool/diagnosis。不要在示例中暴露当前场景金标，也不要规定唯一七步流程。保持公开最低取证契约、单目标工具、证据门槛、严格拒绝、已有停止原因、请求/输入/输出/时间限制。
3. 增加必要离线回归：捕获实际交给 transport 的请求，核对 schema/示例与 validator 一致；原始两类失败经注入仍被拒，且非法决策不新增工具 dispatch；合法单目标调用和两场景不同合法顺序仍通过。只用 mock worker/测试替身；不能用离线结果声称模型已修复。原始决策不转换、不自动补字段，不加格式纠错调用或重试。
4. 检查新契约是否仍能在现有 16 KiB 输入和请求预算中容纳正常最小取证（含最终诊断）；用代表性受控观测做离线请求大小检查即可，不能预填真实模型成功率。不扩大预算或输出限制。
5. 跑相关回归及全量 unittest、pip check，分别保存输出、退出码和新源码/prompt 指纹。原 .runs/first-model-20261203 及旧清单只读，证据另建目录。更新交接与 CURRENT_STATUS，明确“本地修正完成；新版真实复跑 NOT RUN”。

交付一份简短交接：改动及行号、为什么能消除已知表达歧义、离线结果、仍不能证明的事项；附后续健康/依赖停止各一次的真实复跑提案（沿用接口、型号、合成数据与资源边界，列明新增轮次/请求上限和清理方式）。原授权的首次两任务已用完，本轮不执行该提案。若发现必须放宽护栏、改模型/接口或扩范围，先记录交回，不自行扩大。

完成后停止，交回总管复审。
