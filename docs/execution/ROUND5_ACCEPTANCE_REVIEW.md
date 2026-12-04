# 第五轮总管验收

交付日期：2026-12-02（Asia/Hong_Kong）。依据 [ROUND5_READONLY_HANDOFF.md](ROUND5_READONLY_HANDOFF.md) 对源码、离线测试和保存的真实环境记录进行验收；本次没有远端操作、模型调用或实现修改。

**最新结论（2026-12-03）：两项 P2 复审通过，第五轮关闭。** 本地修复版通过 27 项测试和专项反例，范围为 scripted/stub 只读原型；修复版尚未上传或远端重跑，历史四份真实诊断仍对应原 R5 版本。下文第 1—6 节保留初次有条件验收及当时问题，第 7 节记录关闭依据。不重做 Gate 1，不新增模型或审批修复成果。

## 1. 源码与职责核验

- [tools.py L11—16、27—86](D:/Agentswork/Codex/OpsRun/opsrun/tools.py:27) 暴露四个只读工具，严格检查参数与 service 枚举；控制端调用现有 backend.validate，无生命周期工具。业务返回值只保留结构与 marker_present，未将预期 marker 送给规划器。
- [cli.py L20—25](D:/Agentswork/Codex/OpsRun/opsrun/cli.py:20) 在可信控制端读取登记与 state，验证绑定/隔离状态；未把完整文件传入 planner。现有为进程内参数隔离，不是对恶意 Python 回调的沙箱。
- [diagnose.py L79—105](D:/Agentswork/Codex/OpsRun/opsrun/diagnose.py:79) 确实调用已安装 LangGraph StateGraph.compile().invoke()；不是伪造框架模式。流程固定，证据通过 tools 对象在节点间保存，图状态只保存 stopped，planner 在图结束后调用。可接受为 scripted 原型，不代表已验证模型自主选工具或持久化恢复。
- 两模式共用固定取证序列及 decide 判据，没有第二套调度循环或第二次问答生成；因此不能解释为图相较规则的效果收益。
- [runbooks/diagnosis.md](D:/Agentswork/Codex/OpsRun/runbooks/diagnosis.md) 无 task_id/当前注入答案；选择性复用 DocQA chunking，保留 MIT 许可。来源字段、原文切片和 hash 可以回核，但 runbook 支持性检查存在第 4 节缺口。

## 2. 离线测试：本次实际复跑

在既有工作区 .venv 中执行：

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
```

实际结果：**24 tests，OK，2.087s；No broken requirements found**。包括夹具 19 项和诊断 5 项。保留 LangGraph 导入时 JsonPlusSerializer 的 allowed_objects 将变更默认值警告；本版没有使用其持久化/反序列化能力，不将该警告伪装成测试失败或忽略为不存在。

下面的补充反例为独立临时诊断探测，不在上述 24 项既有测试中，不计为新增真实场景或 28 项测试。

## 3. 真实环境记录与完整性核验

未重新启动 NAS 栈，仅审查 `.runs/round5/` 保存记录：

- transfer-manifest.json 中 8 个应用/锁文件/许可文件的 SHA-256 均与当前工作树一致；eval 夹具 bundle 仍为 `bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c`。
- 4 份诊断 run_id 不同，各有 7 条独立取证记录；trace 的成功返回与 evidence 一致。均明确 model_called=false、planner=scripted/stub、usage=unavailable。
- 逐条核对引用 id 在本次集合内；每个 runbook chunk 的文本等于当前原文字符区间，版本 hash 相符。两健康记录的观测支持资源运行/业务结构正常；两故障记录支持 API 运行、依赖两次停止、重复 503 与当前连接错误事件。没有把 marker 正确性判断交给规划器。
- operations.json 的 11 次已保存夹具操作均 returncode=0：健康 init/build/prepare/reset/cleanup，故障 init/build/prepare/inject-fault/reset/cleanup。Oracle 的业务标记核对仍在评测器侧，与诊断器的结构判断分开。
- final-audit.json 保存的查询退出 0，登记 project 的容器和网络均为空。**该文件本身没有端口释放及三项既有服务前后字段比对**；因此本次接受“登记资源无残留”，不新增“第五轮已全面审计三服务未变”或“本聊天实测端口已释放”的结论。执行脚本中未见针对既有服务的写命令。
- review.json 是 Codex 复核，明确不是独立人类盲评。ensurepip 失败与隔离环境 bootstrap 记录保留，不包装成模型推理失败。

记录入口：[4 份诊断与轨迹](D:/Agentswork/Codex/OpsRun/.runs/round5)、[操作回执](D:/Agentswork/Codex/OpsRun/.runs/round5/operations.json)、[清理审计](D:/Agentswork/Codex/OpsRun/.runs/round5/final-audit.json)。计数保持 **2 场景 × 1 轮 × 2 模式=4 份诊断**，不是 4 个独立场景，更不是模型成功率。

## 4. 必须修复：runbook 内容支持没有实际检查（P2）

来源：[decide L26—39](D:/Agentswork/Codex/OpsRun/opsrun/diagnose.py:26)、[finish L53—56](D:/Agentswork/Codex/OpsRun/opsrun/diagnose.py:53)。当前只要求 search_runbook 证据的 data 非空；content_rule_supported 又由相同 decide 对引用集合重算，未检查返回片段是否支持相应判据。

本次离线复现：使用 `tests/test_diagnosis.py` 的故障工具替身，仅将检索结果替换为非空的无关停车制度片段，其余真实取证形状不变。rules 与 graph 均输出：

```json
{"conclusion":"dependency_stopped","citation_ids_legal":true,"content_rule_supported":true}
```

这不否定已保存四份记录中的正确文档，但说明“有检索结果/编号合法”仍可被误报为“runbook 内容支持”。

修复要求：在当前受控小 runbook 范围内明确所需条款/位置与诊断依据的对应关系；环境观测规则与文档支持分开记录。无关或缺少必要条款时不能令内容支持为真；按现有契约收口为证据不足。无需通用 NLI、向量库或语义评测平台。补两模式的空检索、非空无关文档、相关有效条款回归，不通过新增题库掩盖该分支。

## 5. 必须修复：规划器返回值未校验导致结果丢失（P2）

来源：[finish L50—58](D:/Agentswork/Codex/OpsRun/opsrun/diagnose.py:50)。代码直接对 proposal 调用 get；没有先验证返回类型、字段形状或处理 planner 异常。

本次离线复现：注入 `propose(...) -> None`，rules 与 graph 均抛：

```text
AttributeError: 'NoneType' object has no attribute 'get'
```

因此不是已有 stop_reason 的结构化失败，CLI 也不能保存本轮已经获得的证据和 trace。虽然当前默认 stub 恒返回合法 dict，规划器替换接口是本轮交付之一，接真实模型前应补齐这一出口。

修复要求：定义最小 proposal 契约并校验类型、允许结论、evidence_ids 结构与元素；对 None/非对象/字段类型错误和 planner 异常，返回脱敏的 planning_error 或 invalid_plan 等明确停止原因，保留已有观测/轨迹，不自报 completed。不要在本轮新增付费模型客户端或无界自动修复。补两模式回归。

## 6. 非阻塞限制与关闭条件

- CLI 当前只接受固定问题，检索查询也固定，适用于两个指定开发场景；真实用户问题驱动规划与模型选择工具尚未验收。
- content_rule_supported 是本版规则结果，不是通用语义支持评分；当前 support/counterevidence 把证据 id 汇总展示，也不表示已逐条完成模型反证推理。
- 网络继续为专用普通 bridge，API 仅绑定 loopback，不保证禁止出站联网。原资源身份、预算及未知结果控制不得放松。
- 第 4、5 节局部修复并补有意义回归、确认原 24 项无回归、更新应用 manifest/交接后即可重新审阅第五轮关闭。无须重做 Gate 1、增加场景、重复制造 ensurepip 故障或先接真实模型；新增远端运行遵循当前授权范围。
- 本次只检查与写验收文档，未替执行者修代码，未启动审批修复。建议先完成这两个缺口，再进入下一阶段。

## 7. 2026-12-03 P2 复审与关闭

**两项 P2 均关闭，第五轮按既定只读范围验收通过。** 总管读取修复源码、测试与 local-p2-manifest，并在既有本地 .venv 中实际复跑，没有远端操作、模型调用或应用代码修改。

### 文档支持复审

[document_support L45—84](D:/Agentswork/Codex/OpsRun/opsrun/diagnose.py:45) 与 observation_decision 分开；仅接受当前受控 runbook 的文档名、版本 hash、真实字符区间及原文匹配，要求对应结论所需完整条款被候选片段覆盖。可由重叠片段联合覆盖；无关、空、伪造或不完整结果不能支持最终结论。该机制限受控 v1 文档，不宣称通用语义蕴含能力。

总管重放此前“非空停车制度”反例：rules/graph 均返回 insufficient_evidence、content_rule_supported=false。新增回归同时检查空检索、相关正例、伪造文本/位置/版本及缺失条款，两模式均通过。

### 规划器失败复审

[finish L99—128](D:/Agentswork/Codex/OpsRun/opsrun/diagnose.py:99) 校验 proposal 对象、字段、允许结论、引用列表/元素；非法结构标 invalid_plan，propose 异常标 planning_error。总管重放 None 和异常反例：两模式均返回结构化失败，保留 7 条 evidence 和 7 条 trace，未泄漏异常原文，也没有自动重试规划器。原四类模式/场景正例仍通过。

### 实际验证与版本界限

- 本次完整复跑：**27 tests，OK，5.391s**；pip check：**No broken requirements found**。原 LangGraph future-default 警告仍存在，未隐藏；没有把它当成本次失败。
- 日志：[p2-unittest.json](D:/Agentswork/Codex/OpsRun/.runs/round5-acceptance/p2-unittest.json)、[p2-pip-check.json](D:/Agentswork/Codex/OpsRun/.runs/round5-acceptance/p2-pip-check.json)；专项复现：[p2-probes.json](D:/Agentswork/Codex/OpsRun/.runs/round5-acceptance/p2-probes.json)。专项复现不另算新增测试量、场景或真实任务。
- [local-p2-manifest.json](D:/Agentswork/Codex/OpsRun/.runs/round5/local-p2-manifest.json) 的 9 个当前文件指纹全部匹配；应用 diagnose.py 的新 SHA-256 为 `65c06f07b37d4f2066bf298310cdaaa85c1d107e22c7fffbb525d3a8ab716f6d`。eval 夹具 bundle 仍为 `bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c`，夹具/锁依赖/runbook 正文未变。
- 关闭依据是“原 R5 真实只读取证成立 + 两项局部输出校验的本地修复回归通过”，**不是修复版已远端集成通过**。后续部署/运行应核对新应用 manifest，不覆盖原 transfer-manifest 或四份真实轨迹。
- 审批/写动作、真实模型及预算、持久化恢复、保留集、独立人类语义复核继续后置；网络仍不保证出站阻断。关闭第五轮不自动启动下一阶段。
