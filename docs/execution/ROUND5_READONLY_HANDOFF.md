# Round 5：最小只读诊断交付

## 2026-12-03：两项 P2 本地修复，待总管复审关闭

以下为验收后修复记录；下文原始 2026-12-02 交付和真实轨迹仍保留原版本口径。未覆盖原 transfer-manifest 或验收报告，未上传/操作远端、重做夹具或调用模型。

- `diagnose.py` 将 `observation_decision` 与 `document_support` 分开。受控 runbook v1 的健康结论要求完整 Healthy 条款；依赖停止要求完整 Dependency stopped、Other connection failures 和 Recovery prerequisites 条款。候选必须匹配文档名、内容 hash、真实字符区间与原文，可由多个重叠 chunk 合并覆盖；缺失/无关/伪造或部分条款不足时输出证据不足，content_rule_supported=false。结果另列 observation_conclusion、observation_rule_supported、document_support 及所需条款位置/引用。该机制仅针对当前受控文档，不是通用语义评分，也不通过文件名或非空检索结果推定支持。
- 最小 proposal 契约为恰有 conclusion/evidence_ids 的对象；conclusion 为三种允许字符串之一，evidence_ids 为非空字符串元素的列表，引用范围随后独立校验。返回 None、非对象、缺字段/错误类型/未知结论时 stop_reason=invalid_plan；propose 异常时为 planning_error，不回传异常内容。两者均返回结构化证据不足、保留已取得证据/trace，不自报 completed，不自动重试规划器。
- 新增 3 个回归测试方法，均覆盖 rules/graph：空/无关/有效检索、伪造原文/位置/版本与缺条款、None/非法结构/异常规划器。健康和故障各自保持原始正例。初次新增测试发现 observation_rule_supported 的断言混淆“环境结论”与“提案被环境支持”，已改为分别核对 observation_conclusion 和文档支持；最终通过。
- 本地实际命令 `.venv\Scripts\python -B -m unittest discover -s tests -v`：**27 tests OK，1.617s**；原 24 项无回归。`.venv\Scripts\python -m pip check`：No broken requirements found。原 LangGraph future-default 警告仍存在。以上为离线分支检查，不新增真实场景/重复轮次，也不代表修复版已远端运行。
- 新版本应用/测试指纹及原 R5 应用指纹对照见 [local-p2-manifest.json](../../.runs/round5/local-p2-manifest.json)。远端与历史四份诊断仍对应原 R5 版本，不能冒充修复后 IO。此次只改应用输出校验、诊断测试及交接记录；夹具、runbook 正文、锁定依赖不变。

两项修复完成后交回总管复审，执行者不自行宣布无条件关闭第五轮。

2026-12-02，Asia/Hong_Kong。已实现共用只读工具、规则基线和真实 LangGraph 图链。**24 项离线检查通过；真实环境 2 场景 × 1 轮，两种模式各运行一次，共 4 份诊断。规划器为 scripted/stub，真实模型与 agy 均未调用。** 不计算模型成功率或提升比例。

## 文件与命令

- [tools.py](../../opsrun/tools.py)：inspect_service、get_logs、check_service、search_runbook；参数严格匹配、目标枚举、12 次总尝试、90 秒总工具 deadline、每个只读超时最多两次尝试。其他错误直接返回错误类别；不输出控制端路径/异常原文。
- [diagnose.py](../../opsrun/diagnose.py)：同工具与同结果规则；规则路径固定顺序调用，不另建 executor。图路径使用真实 StateGraph：collect→retrieve→hypotheses→output→END；取证/检索失败分支直接结束。recursion_limit=8；公共 formatter 负责证据引用与内容规则分别校验后输出。
- [cli.py](../../opsrun/cli.py)：可信控制端读取登记和资源映射，复用原 Docker.validate，不提供生命周期工具；关闭 LangSmith tracing。
- [runbook](../../runbooks/diagnosis.md)：健康、停止依赖确认、其他连接错误及恢复前提；没有 task_id 或当前注入状态。检索为词项交集排名，最多 5 候选，直接返回原文、哈希版本、字符偏移与行号；不调用 /ask。
- [vendor/chunking.py](../../opsrun/vendor/chunking.py)：从 `D:\worlbuddy\docqa\docqa-lite\app\chunking.py` 原样选择性复用窗口与来源位置；检索排序为本轮新写，没有复制旧问答链。[原 MIT 许可](../../opsrun/vendor/LICENSE-DocQA) 保留 Copyright (c) 2026 YHGDSa。
- [requirements.lock](../../requirements.lock)：完整当前依赖精确版本；核心 langgraph==0.2.76、langchain-core==0.3.86、langgraph-checkpoint==2.1.2；在 Windows Python 3.11 和远端 Python 3.12 实际运行。不是最新版本承诺。官方依据：[0.2.76 发布元数据](https://pypi.org/pypi/langgraph/0.2.76/json)、[StateGraph/compile/invoke 官方说明](https://docs.langchain.com/oss/python/langgraph/graph-api)。只使用基本图 API，不启用 checkpointer/反序列化或预建审批持久化。
- [tests/test_diagnosis.py](../../tests/test_diagnosis.py)：两个模式、两场景、缺失/矛盾证据、未知工具/非法参数拒绝 dispatch、越界引用与合法但不支持的引用、工具失败与预算停止。
- [scripts/round5_integration.py](../../scripts/round5_integration.py)：本轮控制端传输/调用记录脚本，初次 venv 失败保留。该脚本拒绝覆盖既有目录/代码，不用于盲重放；实际后续引导与恢复通过有界控制命令执行，见证据记录。

本地安装仅使用工作区 `.venv`，没有系统安装、初始化 Git 或迁移 executor：

```powershell
.venv\Scripts\python -m pip install -r requirements.lock
.venv\Scripts\python -B -m unittest discover -s tests -v
.venv\Scripts\python -m pip check
```

Ubuntu 项目内，两条可运行入口（state 必须由夹具新 init/prepare，不能使用已 cleanup 的历史 state）：

```sh
cd /home/siencloud/opsrun-fixture-r2-v01
.venv-r5/bin/python -B -m opsrun.cli --mode rules --registration .runs/r5/registration.json --state .runs/r5/healthy.json --output .runs/r5/new-rules.json
.venv-r5/bin/python -B -m opsrun.cli --mode graph --registration .runs/r5/registration.json --state .runs/r5/healthy.json --output .runs/r5/new-graph.json
```

对故障使用相应的新故障 state，命令其他字段相同。prepare/inject/reset/cleanup 仍只能由评测控制端调用原夹具 CLI；不在诊断接口内，也不作为建议动作的执行能力。

## 数据与结果边界

控制端持有登记/state，工具使用原受限 Docker 客户端验证真实身份；规划器接口 `propose(issue, contracts, observations)` 只接收脱敏观测。没有向其传递登记、任务清单、注入答案、预期或实际 marker、容器 ID、任意 URL、SSH、shell 或 Docker client 对象。当前实现为进程内接口隔离，不宣称 Python 回调是防恶意代码沙箱；后续模型只应序列化这些公开参数，不授予文件/工具宿主能力。

每条证据有本轮 evidence_id、采集时间、来源、逻辑目标和数据；文档证据另有内容哈希/原文/行号。日志只输出受控连接/响应错误事件原词，不输出任意日志指令或潜在敏感文本；HTTP 只输出状态、结构字段和 marker_present，既不比较金标也不暴露 marker。

规则输出 healthy / dependency_stopped / insufficient_evidence。健康结论只表示资源运行且业务结构正常；正确合成值由独立 Oracle 判定，不声称诊断器知道预期 marker。停止依赖需 API 运行、依赖两次均停止、重复 503/错误类别、当前连接错误日志和非空 runbook 候选。缺失或矛盾即证据不足。

统一结果保存 run_id/mode/版本、结论与 claims、evidence_id、假设支持/反证/未知项、仅建议动作及前提、stop_reason、调用/重试/耗时、model_called=false、usage=unavailable、scripted/stub、完整脱敏证据与工具 trace。引用合法与内容规则支持是不同字段。语义支持目前为明确规则加本次 Codex 逐记录审阅，**没有独立人类盲评**，不是通用语义评分器；不保存模型内部推理链。后续真实模型适配仅预留 planner 接口，未实现付费客户端。

## 本轮实测与自然失败

离线命令 `unittest discover -s tests` 最终 24 tests OK，包含原夹具 19 项与诊断 5 项；新增测试内运行两模式×两场景。`pip check` 无依赖冲突。LangGraph 导入有 JsonPlusSerializer 的未来 allowed_objects 默认值警告；本轮不使用序列化持久化，不隐藏该警告。

初次 pip 在默认沙箱网络失败，经工具网络审批后在 `.venv` 安装成功。SSH 亦先受本地沙箱 Permission denied，获工具审批后按同一主机与严格校验连接成功；未重做 Docker 权限、端口或哈希排障。

远端最初创建 `.venv-r5` 因 Ubuntu 无 ensurepip 失败，**此时尚未 init 或创建容器**。保留 [.runs/round5/integration-transport.json](../../.runs/round5/integration-transport.json)。随后仅在项目内用 `venv --without-pip`，从 PyPI pip==24.0 官方元数据取得 wheel 并校验 SHA-256，解压到该隔离环境引导 pip，再安装锁定依赖；未 apt/sudo 或安装系统包。记录见 [bootstrap-transport.json](../../.runs/round5/bootstrap-transport.json)、[bootstrap.json](../../.runs/round5/bootstrap.json)。此后恢复执行生命周期，不重放源码传输或失败前未发生的动作。

仅新增 opsrun/、runbooks/、锁文件到原项目，逐文件字节/hash 核对留在 [transfer-manifest.json](../../.runs/round5/transfer-manifest.json)。新应用源码使用此独立指纹清单；**eval 夹具源码无变更**，Windows/远端确认其既有 bundle 仍为 `bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c`，未伪造新夹具 hash。新登记副本 `.runs/r5/registration.json` 保留原资源范围，健康/故障均使用新 init/state，未复用 R4 绑定或旧轨迹。

| 场景 × 重复轮次 | 规则基线 | LangGraph scripted | 独立夹具/Oracle |
|---|---|---|---|
| 健康 × 1 | healthy；7 次真实工具尝试；completed | healthy；7 次真实工具尝试；completed | prepare 健康检查、reset 恢复检查通过 |
| 依赖停止 × 1 | dependency_stopped；7 次真实工具尝试；completed | dependency_stopped；7 次真实工具尝试；completed | inject-fault 当前状态/503/日志检查、reset 恢复检查通过 |

每种模式独立取证，未将 Oracle 结果输入诊断器；Oracle 仍仅在夹具/评测侧运行。每份候选检索均保存 3 个 chunk；工具失败无本次真实样本，超时/缺失/矛盾只在离线验证，不额外制造故障。

证据：[healthy-rules](../../.runs/round5/healthy-rules.json)、[healthy-graph](../../.runs/round5/healthy-graph.json)、[fault-rules](../../.runs/round5/fault-rules.json)、[fault-graph](../../.runs/round5/fault-graph.json)、[全部夹具操作回执](../../.runs/round5/operations.json)、[Codex 证据复核](../../.runs/round5/review.json)。健康实际 API/依赖均运行，两次业务 200/结构正常；故障实际 API 运行、依赖两次停止、两次 503、当前连接错误事件，支持两种模式结论。复核不是独立人工验收，不预填提升比例。

两轮 cleanup 成功，额外只读 [final-audit.json](../../.runs/round5/final-audit.json) 确认登记 project 无残留容器/网络；镜像/缓存按既有约定保留。没有向现有 NAS 服务发出写指令；本轮没有重复做三服务全面业务审计。网络沿用普通 bridge，不改网络/防火墙，不声称出站阻断。

## 停止点

只读链和规则基线已交付。审批/唯一写工具、真实模型接口与预算、保留任务、独立人类语义复核仍未完成；不把夹具 reset 计为 Agent 修复。模型对日志推理能力未评测，图和规则当前共用确定性判据，不声称图优于规则。交回总管，不自动进入修复、真实模型评测或平台扩展。
