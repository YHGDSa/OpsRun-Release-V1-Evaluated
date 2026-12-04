# 第六轮：单模型有界只读图与客户端适配

## 预算类型 P2 本地补修（2026-12-03，待总管复审关闭）

仅修改 [model_client.py](../../opsrun/model_client.py) 的构造期预算校验，新增 [test_model_budget_types.py](../../tests/test_model_budget_types.py)。没有重写预算系统、增加依赖或启动其他阶段。

- max_calls、max_output_tokens、max_total_tokens、max_input_bytes 必须为 Python 正整数，明确拒绝 bool、1.0/1.5 等浮点数、字符串、零/负值、NaN/Infinity、缺失及其他类型；无转换或取整。
- timeout_s、max_quota_units、per_request_quota_units 保留正有限 int/float，允许 0.25、1.5 等小数；仍拒绝 bool、非有限值和非法类型。
- 校验在真实模式授权/凭据检查之前共用执行。非法预算配置既不进入 injected transport，也不启动真实 worker，且不会查询环境凭据。
- 新增 3 个回归方法，通过 subTest 覆盖两种模式和所有字段；使用注入/mock、虚假端点与模拟凭据 lookup，不访问实际凭据或网络。N=1/2/3 的上限分别只允许 N 次 transport/worker mock dispatch，第 N+1 次抛 ModelBudgetError，计数保持 N。连续量字段的小数通过初始化且原类型/数值保留。

本地实跑 `.venv\Scripts\python -B -m unittest discover -s tests -v`：**39 tests OK，1.408s**，原 36 项无回归；`.venv\Scripts\python -m pip check`：**No broken requirements found**。LangGraph 原有 future-default 警告仍保留。subTest 不计为新增场景或真实请求次数。

原 [source-manifest.json](../../.runs/round6/source-manifest.json)、测试日志和两份 stub 示例不覆盖，仍对应原第六轮版本；新本地版本及原版本对照见 [local-budget-fix-manifest.json](../../.runs/round6/local-budget-fix-manifest.json)。本地检查摘要见 [local-budget-fix-validation.json](../../.runs/round6/local-budget-fix-validation.json)。**修复版尚未上传或远端运行；真实模型、NAS/容器操作、独立语义复核均未执行。** 原验收报告保持原样，交回总管复审，不由执行者自行宣布第六轮关闭。下文保留原始交付口径；本补充为当前整数预算契约。

日期：2026-12-03（Asia/Hong_Kong）。已完成本地代码、假客户端循环和离线回归；**真实模型 NOT RUN，真实 Docker/NAS 工具集成 NOT RUN，独立语义复核 NOT RUN**。Gate 1、第五轮不重开，未改夹具/网络/端口/权限，未调用 agy。历史四份真实诊断仍属于第五轮修复前版本，不作为本轮 IO。

## 交付实现

| 文件 | 本轮职责 |
|---|---|
| [model_graph.py](../../opsrun/model_graph.py) | 真正的 LangGraph plan→tool→plan / submit→END 循环；模型单次只提出工具或诊断 JSON。所有调用由图路由，不嵌套 executor、CLI Agent 或客户端自主循环。工具、步骤、模型调用及墙钟上限共同收口 |
| [model_client.py](../../opsrun/model_client.py) | 唯一 HTTPS chat-completions JSON 适配器；只请求响应，不执行工具，不自动重试。真实配置失败显式异常；注入 transport 永远标 stub。可信调用记录模型 ID、响应 model/system_fingerprint、usage/缺失、时延、异常类别、确认/未知请求次数；不读取模型 content 中自报成本 |
| [tools.py](../../opsrun/tools.py) | 保留四工具、登记映射和身份验证；所有实际 dispatch/重试统一计入 12 次预算，失败停止后不继续 dispatch；总 deadline 90 秒。只读瞬时 TimeoutError/TimeoutExpired 最多两次尝试，无图层二次重试 |
| [diagnose.py](../../opsrun/diagnose.py) | 保留固定规则与旧 scripted 图；主停止原因优先，已有终态不再调用规划器。沿用受控 runbook 条款支持校验，不降为仅引用编号检查 |
| [cli.py](../../opsrun/cli.py) | rules、graph（旧 scripted）、stub（新循环假客户端）、model（显式配置的真实模式）四入口；model 缺配置绝不降级 stub，初始化在接触 Docker 前完成 |
| [test_model_graph.py](../../tests/test_model_graph.py) | 本轮 9 个新增测试方法，覆盖不同合法顺序、两场景、原始误诊保留、无关/部分 runbook、矛盾/不足证据、非法工具/参数、格式/请求错误、循环/预算、停止原因、新旧日志、模式与元数据 |

无新增依赖。继续使用锁中的 LangGraph 0.2.76 / httpx 0.29.0。官方 API 核对：[StateGraph、条件边、compile/invoke](https://docs.langchain.com/oss/python/langgraph/graph-api)。HTTPX 的 read timeout 只是读取块的等待时间，见[官方说明](https://www.python-httpx.org/advanced/timeouts/)；因此真实请求由一次性子进程发出，父进程按剩余墙钟 timeout 回收，不把 socket inactivity timeout 冒充总超时。无 checkpoint 或审批持久化。

## 决策、数据与停止契约

模型单次返回且仅返回以下之一：

```json
{"type":"tool","name":"inspect_service","args":{"service":"dependency"}}
```

```json
{"type":"diagnosis","proposal":{"conclusion":"dependency_stopped","evidence_ids":["e1","e2"]}}
```

诊断提案沿用 healthy/dependency_stopped/insufficient_evidence 三结论与 evidence_ids 最小结构。未知决策类型、字段不符、未知工具/越权参数均停止，无工具 dispatch；同一个决策最多两次，第三次 loop_detected；默认最多 20 个决策步骤，LangGraph recursion_limit=44 作为额外保护。默认演示 stub 客户端最多 10 次请求；真实模式所有上限由已批准配置给出。达到预算/工具错误终态后，不请求新的模型提案。

模型收到问题、工具契约与脱敏证据的副本，不收到 registration、fixture state、预期/实际 marker、完整容器 ID 或 Docker/SSH/shell/URL 能力。控制端持有原私有映射，继续复用原 Docker.validate；没有添加写工具。客户端也没有工具执行接口。进程内注入回调不是对恶意 Python 的安全沙箱，此边界仍保留。

新结果分开保存：

1. `raw_decisions` / `raw_proposal`：实际决策序列与最终提案，不把误诊重写成模型主动拒答。客户端格式不合法时保留 `raw_content` 和解析异常类别；不保存 API 的额外 reasoning 字段。
2. `validation`：结构、工具拒绝、引用合法、观测规则、文档条款支持、缺失项与冲突列表。内容支持仍仅适用于受控 runbook v1，不是通用语义评分；当前两类确定性观测断言没有扩为未来所有诊断必须与基线字符串一致的平台。
3. `final_result`：系统允许输出的诊断、建议及停止原因。原始错误和最终拦截可分别复核，不能只报拦截后正确率。`independent_score` 明确 NOT RUN，由评测器另算，Oracle 不进入客户端上下文。

固定基线继续提供独立对照；本轮没有评价图优于规则。所有恢复行为只产生建议及审批/目标重验/独立后检前提，没有执行修复能力。

停止原因先到先保留：`budget_exhausted` / `tool_error` 不再被后续 `planning_error` 覆盖；规划器异常另记 `planning_error`。包括规划器内部先触发预算/工具终态再抛异常的叠加失败，已有 evidence/trace 仍保存。通常终态成立后直接跳过 planner，因而不会人为产生第二个异常。

## 日志窗口

每次 get_logs 以采集时刻向前 **300 秒**设置 since；仍 tail≤100 行、≤32 KiB、固定 service 白名单与事件类别脱敏。返回 window_start/window_end、采集时间、freshness_seconds=30、timestamp_basis。窗口内历史事件在 events 中，只有能按现有 fixture UTC 应用时间戳解析、距采集时刻 0—30 秒的事件进入 current_events；无时间戳不自动算新鲜。

当前故障还必须有独立的 API 运行、重复依赖停止、重复 HTTP 503 与相应错误类别；旧日志不能独立证明故障。动态图可以先读日志，若只有旧事件，应检查业务后再重读日志，而不是依赖固定调用顺序。本轮未改原 Docker 客户端或扩大日志读取；测试替身日志更新为实际 fixture 的时间戳形状。对其他时区/其他服务日志格式不作通用兼容承诺，需另行明确；本轮时钟/实际日志窗口未远端重测。

## 模型元数据与预算边界

已读总体复审授权：其 gemini-4-carbon-low 仅授权一次外部审查，**不是本轮任务调用授权**。没有读取旧 .env 或密钥。真实适配器只从新进程环境 `OPSRUN_API_KEY` 取值，不输出/复制密钥；endpoint/model/预算使用明确 JSON，不猜 agy 接口，也不连接旧服务。

真实客户端初始化要求：authorized、synthetic_data_approved、provider_hard_limits_verified、byte_token_bound_verified 均显式确认；HTTPS `/chat/completions` 完整端点、model 和所有正的有限数预算；环境密钥存在。预算字段：max_calls、max_total_tokens、max_output_tokens、max_input_bytes、timeout_s、max_quota_units、per_request_quota_units。

每次请求先校验调用数、上下文大小、剩余 deadline，并预留批准的最坏单请求额度；以序列化请求字节数+最大输出作为保守 token 上界预留，**必须先验证所选供应商 tokenizer/chat overhead 确实满足该界限**，否则 byte_token_bound_verified 不得确认，真实模式保持阻塞。provider_hard_limits_verified 要求供应商/调用方另有已核实硬限额；配置布尔值不是本项目证明外部限额的证据。预留 token/额度只是控制账，不作为实测 usage/金额；actual_amount=unavailable。供应商返回 usage 原样记录，超过总 token 上限停止，不做重试补偿。整轮调用方还需共用同一客户端预算或另有批准的轮次硬上限，不能以多次重建客户端绕过总额。本轮未运行真实预算/计费验收。

元数据 `request_attempts` 是客户端尝试/记录数（含可能在预算预留处阻止的尝试）；`actual_request_count` 仅计可信真实 worker 明确返回已发出；超时或连接/响应未知单列 unknown_request_count。model_called 在确认发出时 true、无真实请求时 false、仅有未知时 unavailable。注入客户端即便返回仿真 usage，也始终标 injected/stub、实际请求计数零；测试模拟真实 worker 的返回仅验证元数据逻辑，不是网络请求证据。

真实执行前集中待确认的最少事项：

- 一个可用的 chat-completions HTTPS 接口与型号，供应商 tokenizer/硬限额是否可验证；agy 总体审查入口不能自动充当此适配器的接口。
- 批准发送本项目合成问题、runbook 和脱敏观测，凭据只由运行环境提供。
- 每任务及整轮调用、输入/输出/总 token、时间、金额或有明确含义的额度单位及硬上限。当前代码中的 quota unit 尚未绑定任何真实计价或账户额度。

这些缺口不阻塞本轮本地实现和假客户端验证；本轮真实模型为 NOT RUN，不静默调用 agy。

## 本轮执行、证据及版本

```powershell
.venv\Scripts\python -B -m unittest discover -s tests -v
.venv\Scripts\python -m pip check
.venv\Scripts\python -B -m opsrun.cli --help
```

最终 **36 tests OK，0.658s；No broken requirements found**，原 27 项无回归。记录见 [unittest.json](../../.runs/round6/unittest.json)、[pip-check.json](../../.runs/round6/pip-check.json)。LangGraph future allowed_objects 默认值警告仍保留，没有新增依赖/安装或自然网络失败；本轮所有客户端都被注入或 mock，未联网。

离线脱敏示例：[healthy-stub.json](../../.runs/round6/healthy-stub.json)、[dependency_stopped-stub.json](../../.runs/round6/dependency_stopped-stub.json)。只保存两类场景各 1 份离线示例，且各自假客户端 8 次决策、7 次工具取证；不同顺序及反例在回归 subTest 中验证，**不是新增真实场景或重复实验**。

版本清单：[source-manifest.json](../../.runs/round6/source-manifest.json) 包含当前应用、runbook、测试和锁文件 SHA-256。eval 夹具 bundle 保持 `bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c`。本轮未上传/覆盖远端版本、未 init/state、未操作容器；旧 R5/P2 manifest 与轨迹均保留。任何下一次真实运行必须核对本 manifest 并用新 state，不能复用旧绑定或伪称本轮已完成真实 IO。

CLI（在登记测试栈已按授权准备之后，由可信控制端使用）：

```sh
python -B -m opsrun.cli --mode rules --registration REGISTRATION.json --state NEW_STATE.json --output rules.json
python -B -m opsrun.cli --mode stub --registration REGISTRATION.json --state NEW_STATE.json --output stub.json
python -B -m opsrun.cli --mode model --model-config APPROVED_MODEL.json --registration REGISTRATION.json --state NEW_STATE.json --output model.json
```

上面是可运行入口格式，不是已获准的真实模型配置或本轮远端执行记录。没有栈时直接运行离线 unittest 即可完整验证新循环。真实工具集成为本轮可选项，此次未追加；真实模型及独立评分/语义复核均未运行。没有为了报告制造额外故障。

本轮完成，交回总管复核；不自动开始审批修复、扩大模型评测或平台开发。
