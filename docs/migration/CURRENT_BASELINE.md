# OpsRun 接收基线

接收日期：2026-12-02（Asia/Hong_Kong）。状态：信息接收与迁移分析完成；OpsRun 尚未开发、部署或评测。本文只描述已检查的本地资产，不推定其他设备或远端仓库状态。原始文件的绝对路径、阅读粒度和 SHA-256 见 [SOURCE_INDEX.md](SOURCE_INDEX.md)。

## 1. 历史路线与当前任务

| 版本 | 已查事实 | 本轮解释 |
|---|---|---|
| 2026-11-18 长期 P1/P2 | P1 已命名 OpsRun，场景是日志、指标、runbook、重启与工单；明确选择 LangGraph MVP 底座，薄封装策略、审批、Trace、评测。P2 是 DocTrace，含队列、权限、混合检索等更大范围 | 当前是在接续旧方向，并非重新发明项目。原期限、40 题、PG/Redis/记忆/MCP 等不是当前承诺 |
| 2026-11-19 路线选择 | 选 A：两个独立 lite；B：OpsRun 融合方案作为备选，已写明把 DocQA 的切片/FTS5/引用变成 search_runbook，Agent 负责总结 | 融合思路已有来源；当前需要把 Mock 场景升级为真实容器任务 |
| 2026-11-20 执行版 | 明确禁止 LangChain/LangGraph/Docker 等；分 T1—T13 实施 | 这些是当时求职冲刺的裁剪约束，不能解释为从未考虑框架，也不自动约束新 OpsRun |
| 2026-11-22 交付记录 | PROGRESS 记载 T1—T12 完成、T13 TODO，实际为两个独立项目 | 历史“等待继续”、阶段停止与投递指令不在本轮执行 |
| 2026-12-02 当前授权 | 读取、核验、制定草案，旧项目只读 | 仅在 OpsRun 写四份迁移文档，不发布、不投递、不开发 |

来源：[长期方案 P1](D:/worlbuddy/AI_Agent实习_岗位结论与项目方案_2026-11-18.md:238)，特别是 L287、L313、L373—390；[P2](D:/worlbuddy/AI_Agent实习_岗位结论与项目方案_2026-11-18.md:394)、L456—526；[路线 A/B](D:/worlbuddy/A路线_B路线_精简方案_2026-11-19.md:13)、L223—266；[历史禁用项](D:/worlbuddy/A路线_Agent执行方案_2026-11-20.md:13)；[交付状态](D:/worlbuddy/Aloop/PROGRESS.md:3)。

## 2. 现有源码能力：AgentLoop-lite

| 模块 | 源码实际行为 | 证据与边界 |
|---|---|---|
| 工具 | get_logs、get_metrics、restart_service 全为进程内 Mock；日志/数值固定，restart 仅返回 restarted=true；FAULTS 支持超时、限流、权限、上游故障注入 | [tools.py L1—6、83—115](D:/worlbuddy/Aloop/agentloop-lite/app/tools.py:1)。三者均未连接 Docker、SSH、真实日志平台或服务 |
| 工具契约 | ToolSpec 包含 name/description/input_schema/risk/idempotent/timeout_s/fn；JSON Schema 拒绝额外字段；service 只允许 api/worker/db | [registry.py L20—35、38—105、124—135](D:/worlbuddy/Aloop/agentloop-lite/app/registry.py:20)。可保留契约思想，枚举与真实资源映射需改造 |
| 规划器 | 生产 plan() 发 OpenAI 兼容 chat/completions，请求模型返回 call_tool 或 finish JSON；解析失败只补一次修复请求；每条历史 observation 截至 300 字 | [planner.py L55—82、96—121、124—180](D:/worlbuddy/Aloop/agentloop-lite/app/planner.py:55)。没有框架编排；截断不等于摘要或 token 预算管理 |
| 不同运行方式 | API 使用真实 planner；UI 默认脚本回放，也支持显式真实模型模式；评测替换 planner.plan；新增 JSON 路径测试仅替换 planner._chat | [UI L3—10](D:/worlbuddy/Aloop/agentloop-lite/ui/app.py:3)、[评测 L104—111](D:/worlbuddy/Aloop/agentloop-lite/eval/run_eval.py:104)、[测试 L556—630](D:/worlbuddy/Aloop/agentloop-lite/tests/test_runs.py:556)。不能把离线 JSON 路径测试称为真实模型验收 |
| 状态机 | CREATED/RUNNING/WAITING_APPROVAL/SUCCEEDED/FAILED/CANCELLED；终态不可迁出；transition 用数据库条件 UPDATE，调用方持有事务 | [state_machine.py L22—53、90—127](D:/worlbuddy/Aloop/agentloop-lite/app/state_machine.py:22)。保障给定状态下合法迁移与 CAS，不证明整个执行流程具备多实例互斥 |
| 审批 | write/high 工具先创建 pending step 并挂起；approve 使用 CAS 抢占后执行同一 pending step；reject/cancel/timeout 留审计；超时是 GET/trace/approve 时惰性判断 | [executor.py L180—205、380—398、440—541](D:/worlbuddy/Aloop/agentloop-lite/app/executor.py:380)、[routes.py L95—162](D:/worlbuddy/Aloop/agentloop-lite/app/routes.py:95)。没有真实审批人身份、RBAC 或后台到期扫描；“第二次 approve=409”测试不是并发压力测试 |
| 重试与错误 | 参数错/未知工具记录后回 planner；工具超时、限流、上游错误仅在声明幂等时重试；默认最多 3 次尝试，退避 0.2/0.4 秒；权限与未分类错误不重试；最终工具失败将 run 置 FAILED | [executor.py L74—82、208—277、341—378、422—437](D:/worlbuddy/Aloop/agentloop-lite/app/executor.py:208)、[config.py L51—53](D:/worlbuddy/Aloop/agentloop-lite/app/config.py:51)。不是任意故障后的自主重规划修复 |
| 幂等与缓存 | key=sha256(run_id:seq:tool:规范化 args)；命中已持久化 success 则复用；tool_calls 唯一约束是 (key,attempt) | [executor.py L85—88、219—233、400—419](D:/worlbuddy/Aloop/agentloop-lite/app/executor.py:85)、[db.py L47—56](D:/worlbuddy/Aloop/agentloop-lite/app/db.py:47)。不同 run 不去重；先执行工具后落结果，崩溃窗口仍存在。无外部幂等协议/回执查询，不能承诺外部副作用恰好一次 |
| 恢复 | WAITING_APPROVAL 保存在 SQLite，可重启后审批；启动时遗留 RUNNING 全转 FAILED，pending 标注 OrphanedRun，要求人工对账，绝不自动重放工具 | [executor.py L582—612](D:/worlbuddy/Aloop/agentloop-lite/app/executor.py:582)、[main.py L28—36](D:/worlbuddy/Aloop/agentloop-lite/app/main.py:28)、[测试 L469—504](D:/worlbuddy/Aloop/agentloop-lite/tests/test_runs.py:469)。是审批等待恢复和异常收口，不是运行中从任意断点继续 |
| Trace 与 API | /runs 请求内同步执行至停止；trace 返回 run、steps、attempts、approvals；max_steps 默认 6，检测连续重复工具和参数 | [routes.py L60—92、106—162](D:/worlbuddy/Aloop/agentloop-lite/app/routes.py:60)、[executor.py L280—339](D:/worlbuddy/Aloop/agentloop-lite/app/executor.py:280)。不是独立 worker、分布式 tracing 或完整 token/成本观测；GET/trace 有惰性到期写入，不能作为本轮无副作用探测手段 |

## 3. 现有源码能力：DocQA-lite

| 模块 | 接口与实际行为 | 证据与边界 |
|---|---|---|
| 接入 | POST /documents/upload：UTF-8 .md/.txt，默认 2MB；字节 SHA-256 去重，空文档拒绝；同库事务写 documents/chunks；唯一冲突回查赢家 | [routes.py L82—195](D:/worlbuddy/docqa/docqa-lite/app/routes.py:82)。无文档版本实体、权限隔离、异步解析；有 deleted_at 过滤，但当前路由没有删除接口 |
| 切片 | chunk_text(text,size=400,overlap=50)->list[Chunk]；text/seq/char_start/end/line_start/end；字符为 Python 字符索引，end 不含，行号 1 起两端包含 | [chunking.py L14—69](D:/worlbuddy/docqa/docqa-lite/app/chunking.py:14)。可以回切原文；窗口会截断语义，未保证跨 chunk 长短语召回 |
| 精确检索 | search_chunks(conn,query,top_k=5)->list[SearchHit]；FTS5 trigram 短语 MATCH、bm25 排序；少于 3 字用转义 LIKE | [retrieval.py L28—62、76—87、139—164](D:/worlbuddy/docqa/docqa-lite/app/retrieval.py:139)。SearchHit 含 chunk/doc/file/text/score/overlap/字符与行号。score 在不同检索分支不具备同一尺度 |
| 问句检索 | search_for_question(conn,question,top_k=5)：先精确查，空时用最多 24 个字符 bigram 的 LIKE 候选（上限 200），按命中数排序 | [retrieval.py L167—229](D:/worlbuddy/docqa/docqa-lite/app/retrieval.py:167)。字面兜底，不是语义检索；候选扫描不是全库相关性最优；出现少量精确命中时不会补第二路候选 |
| 来源与引用 | SearchHit 保留完整字符偏移；Citation 只有 index/chunk_id/filename/行号/前 200 字 quote。validate_answer 识别裸 [n]，检查非空/存在编号/编号范围；包含固定拒答句则识别自拒 | [schemas.py L38—48、60—73](D:/worlbuddy/docqa/docqa-lite/app/schemas.py:38)、[citations.py L17—57](D:/worlbuddy/docqa/docqa-lite/app/citations.py:17)。不是逐条主张语义支持校验，也未强制每一句都有引用。混合合法引用与非法格式并不一定被拒；旧文字“非法格式一律拒答”强于实际代码 |
| 问答 | /ask 用 search_for_question，空命中或 best_overlap<0.05 先拒答；否则调模型再校验引用；结果写 qa_logs | [routes.py L283—364](D:/worlbuddy/docqa/docqa-lite/app/routes.py:283)、[config.py L44—49](D:/worlbuddy/docqa/docqa-lite/app/config.py:44)。overlap 是问题 bigram 覆盖度，不能代表可答性；合法引用不保证事实支持 |
| SSE | /ask/stream 先发候选 citations，后 token/done；开流前检查模型可用性；当前没有最终引用校验 | [routes.py L394—458](D:/worlbuddy/docqa/docqa-lite/app/routes.py:394)。done.refused=false 也可能跟在 error 后，不能单靠 done 当成功；再次请求 /ask 是另一次生成，不能追认上一条流式答案已校验 |
| 模型客户端 | httpx OpenAI 兼容 chat/stream_chat，temperature=0、max_tokens=512、60 秒超时，异常转换；只从进程环境读取配置 | [llm.py L18—72、75—129](D:/worlbuddy/docqa/docqa-lite/app/llm.py:18)、[config.py L33—39](D:/worlbuddy/docqa/docqa-lite/app/config.py:33)。可参考错误处理，OpsRun 仍需模型决策契约、预算与调用审计 |

最适合 search_runbook 的是 chunking + db 的索引结构 + retrieval + SearchHit 来源字段。无需先调用 /ask 生成一次再由 Agent 总结一次；引用编号应由当前 run 的 evidence_id 映射统一分配，补充 runbook 内容哈希/版本、环境适用性和完整来源位置。详见 [REUSE_MAP.md](REUSE_MAP.md)。

MEMHUB：本轮仅接收用户描述、[辅助账本 L75—107](D:/Agentswork/Codex/2026-11-26/z/outputs/ASu-项目选型-主张证据账本.json:75) 与 [TASK_LOG L373—390](D:/worlbuddy/TASK_LOG.md:373) 的本地存储/同步历史；未审查其源码、真实记忆库或同步服务，不主张语义提取、长期记忆效果或 OpsRun 集成。

## 4. 历史验证记录（均非本轮测试通过）

| 日期/来源 | 历史记录 | 能证明什么 / 不能证明什么 |
|---|---|---|
| 2026-11-22，[PROGRESS L230—247](D:/worlbuddy/Aloop/PROGRESS.md:230) | C：21 passed；B：14 passed，各有 1 warning | 有历史测试运行文字记录；本轮未复跑，不能当当前版本通过 |
| 2026-11-22，[AgentLoop report L3—21](D:/worlbuddy/Aloop/agentloop-lite/eval/report.md:3) | baseline 22/30、delta 30/30；审批 0/8→8/8；循环 0/6→6/6 | 脚本 planner + Mock 工具的控制流检查。评分只累计 status_ok；steps_ok 算出却没有纳入 success_rate（[脚本 L144—179](D:/worlbuddy/Aloop/agentloop-lite/eval/run_eval.py:144)）。FAILED/CANCELLED 符合预期也算“成功”；不检查诊断是否正确、修复是否生效或任意外部副作用 |
| 同上，[D16 L110—115](D:/worlbuddy/Aloop/docs/DECISIONS.md:110) | BASELINE 关闭重试、审批、循环检测，持久化仍然存在 | 不能说这组对照测出了 checkpoint 的收益；也未评测崩溃恢复成功率。早期方案的“关闭 checkpoint”未按该文字实现 |
| T7 历史阶段记录（文档更新 2026-11-22），[PROGRESS L137—155](D:/worlbuddy/Aloop/PROGRESS.md:137) | DeepSeek 真实 planner 手工/UI 冒烟：查询日志，SUCCEEDED、1 step、1 tool success | 有真实模型调用的文字记录及可运行 smoke 脚本；工具仍 Mock。未找到独立保存的 C 冒烟结果 JSON/评测报告，调用日期未单列，不能外推稳定性或完整真实任务能力 |
| 2026-11-22 11:37:02 UTC，[DocQA report L3—25](D:/worlbuddy/docqa/docqa-lite/eval/report.md:3) | 固定 fake LLM “根据片段 [1]”；行为符合预期 17/30→22/30；引用和所谓检索命中 0/12→12/12；unanswerable 仅 1/8 正确拒答 | 管线对照，不是模型效果。检索计数源于最终 citation 中是否含任一 gold_quote；baseline 不输出 citations，故记 0，不代表底层检索为 0。不是独立 Recall@5；多跳只需命中任一金标，不检查完整答案（[脚本 L149—188](D:/worlbuddy/docqa/docqa-lite/eval/run_eval.py:149)） |
| 2026-11-22 11:25:08 UTC，[real_report L3—13](D:/worlbuddy/docqa/docqa-lite/eval/real_report.md:3)、real_results.json、real_tasks.json | deepseek-chat，合成三文档、12 题：可答 4、无关 4、near_miss 4；关键词答案 4/4、被引块含金标 4/4、无答案拒答 8/8、异常 0 | 已找到本地报告、逐题结果、任务、脚本与人工复核，故不存在“12 题本地材料缺失”。自动评分是关键词/字符串检查（[run_llm_eval L77—95](D:/worlbuddy/docqa/docqa-lite/eval/run_llm_eval.py:77)），不是通用语义准确率或独立外部评测 |
| 同次验收，[REAL-LLM L99—130](D:/worlbuddy/docqa/docqa-lite/docs/REAL-LLM.md:99) | 发现 r02 擅加“财务受理后”，收紧 prompt 后消失；自动指标前后均 4/4、4/4、8/8 | 说明自动指标会漏掉事实添写。修复前结果目前主要是文档摘录，没有独立完整前后两份结果文件；人工复核有记录，不等于本轮重做盲评 |

旧材料称 DocQA fake 结果是“下限”，本文只保留它是受限脚本设置下的结果；换模型未必更好，数学意义上的下界并未证明。

## 5. 本轮实际验证（2026-12-02）

### 源码与夹具静态检查

- 使用系统 Python 3.11.9 对两个项目 app/tests/eval/ui/scripts 下直接包含的 38 个 .py 做 ast.parse，全部可解析。没有导入 app/config、加载 .env、安装依赖或生成 pycache；不等于在原 Python 3.12 依赖环境运行通过。
- 静态数到 AgentLoop 23 个 test_ 函数，DocQA 14 个；这不是 pytest 收集或通过数量。AgentLoop 后两项 L578/L602 为固定模型 JSON 响应路径测试，历史 21 passed 未覆盖其当前版本状态。
- JSON 结构复核：AgentLoop 30（8/8/8/6），DocQA 离线 30（12/8/10），真实 12（4/4/4）；DocQA 两份任务集有 tasks 包装层。

### 只读复核历史真实模型结果

- 从 real_tasks.json + real_results.json 重新计算关键词、被引块金标、拒答字段：4/4、4/4、8/8，与 summary/report 一致；检查被引块文本存在于对应合成演示文档。
- 仅重新统计保存结果，没有调用模型、没有打开数据库；不能证明服务商确实执行过该请求，也未重新验证全部自然语言含义。

### 内存复用冒烟

- 仅执行已静态审阅且不读取配置的 chunking.py、retrieval.py；从 db.py AST 提取 SCHEMA_SQL 常量，在 SQLite `:memory:` 建新库并写入合成 runbook。
- 核对多 chunk 字符回切、行号、空文档、FTS5 trigram、两字 LIKE、自然问句 fallback，均通过。本轮 Python 3.11.9 / SQLite 3.45.1；不涉及旧 DB 文件，不证明容器诊断或检索质量。
- 核验临时脚本首两次分别因任务 JSON 包装层假设、INSERT 占位符数量写错而中断；更正核验脚本后重跑通过，旧项目未改。这些不是原项目失败。

### 版本与连接检查

- Git `rev-parse/status/log` 对两旧项目均报 `Permission denied`，因此未确认工作区干净、提交包含哪些改动或 HEAD 时间。只读读取 `.git/HEAD` 与对应 loose ref：C master=`d0fde801ba3785fc099668ae6968b5578904a0ed`，B main=`ac1da123551bff74184ba8f6820935bd6413cbc1`。这是引用值，不保证工作树等于该提交。
- SOURCE_INDEX 保存所列 81 份安全文本文件的 SHA-256，作为本次工作树内容基线；交付前逐项重新计算，81/81 与索引建立时一致。该检查仅覆盖列明文件，不代表旧仓库整体状态检查。历史 PROGRESS/EVIDENCE 中 `55c2018`/`611098e` 仅是当时锚点。
- `wsl --list --quiet` 退出 1，解码输出为“未安装适用于 Linux 的 Windows 子系统”；本机 Get-Process 名称过滤未返回 Antigravity。没有已确认的远端主机/端口或协作协议，本轮未建立 Ubuntu/Antigravity 会话，也未发送消息、安装 WSL 或探测未知远端。

### 本轮未执行

未运行原 pytest、两份 run_eval.py、run_llm_eval.py、run_llm_smoke.py、UI、uvicorn、Docker；未读取环境变量中的凭据或 .env、真实数据库、SSH 配置或密钥。原评测会写旧报告/临时 DB，C 导入 config 会尝试 load_dotenv，因此选择上述无配置、内存核验。未执行项一律没有本轮 PASS 状态。

### 交付文档检查

四份文档的 56 个 Markdown 链接均解析到实际存在的文件，带行号的来源链接未超出目标文件行数；迁移目录仅含本轮要求的四份 Markdown。两旧项目 LICENSE 正文均为 MIT，迁入源码时保留各自版权与许可通知；本轮未迁入代码。

## 6. 仅有规划的能力

LangGraph 实作、真实容器状态/日志读取、假设验证、真实修复动作、修复后独立验收、隔离环境部署、保留集端到端评测、模型 token/成本完整观测，均属于下一阶段。没有证据把 MEMHUB 自动写成语义记忆引擎。MCP、向量检索、多 Agent、Redis、Kubernetes、长期记忆不构成本版默认范围。

## 7. 冲突、缺失与实施前待确认

| 项目 | 复核结果 | 处理 |
|---|---|---|
| 旧路径 | INTERVIEW 实际为 `D:\worlbuddy\Aloop\docs\INTERVIEW.md`，不是 `INTERVIEW\.md`；Docqa/docqa 为 Windows 大小写变体 | 采用实际文件，不要求重新提供；迁到 Linux 时消除大小写混用 |
| “任意步骤恢复” | 早期精简方案 L81 写杀进程后续跑，实际代码/D14 明确 RUNNING→FAILED | 以当前源码解释行为；审批等待恢复与执行中崩溃恢复分开验收 |
| 旧基线开关 | 早期方案声称关闭 checkpoint；当前 BASELINE 只关三项治理 | 不采用“checkpoint 提升恢复率”的旧叙述 |
| 两套测试数量/提交 | 当前静态 23/14；历史 21/14。当前 refs 与历史锚点不同，Git 状态不可查 | 保留版本差异，不冒称新增测试已通过；用哈希定界 |
| 真实模型材料时序 | T10/T11 无 key，后续 REAL-LLM 有 12 题结果；联合 INTERVIEW L212 和 DEMO-PORTFOLIO L111 仍说“没测” | 阶段记录可并存；旧口播已落后于专项材料。B 真实验收存在，C 仅文字冒烟记录 |
| 引用能力 | 文档有“每句/非法格式一律检查”的强叙述；代码只识别出现的 [n] 与范围 | 不当作语义支持、逐句覆盖保证；新结果契约明确区分四层指标 |
| 独立评测 | 现有任务自编、合成小语料、C 全 Mock；无真实容器任务保留集证据 | 新评测按外部状态断言与证据分项设计，不复用漂亮总分 |
| Ubuntu/Antigravity | WSL 不可用；远端连接信息未知 | 需要主机/连接入口、协作通道和现有环境状态；不需要在聊天提供密码或 key |
| 环境与模型 | 容器主机、Docker/Compose 可用性、可隔离资源、模型与费用限额未知 | 影响实现落点与真实评测；本轮草案不依赖其答案完成 |
| 修复授权范围 | 本轮明确不开发；未来是否只读诊断、是否允许隔离环境内审批启动服务待定 | 草案拆开诊断结果和修复验证，不假定可操作任何现有服务 |
| 个人职责 | 旧 RESUME 自述 AI 辅助及候选人动作，辅助账本标记待确认 | 保留来源，不由本轮审查升级为“独立从零实现/主导” |

辅助账本的“待补框架/选型方案”保留规划状态；以源码和专项报告更新内部判断，不改写原账本。后续草案见 [OPSRUN_SCOPE_DRAFT.md](OPSRUN_SCOPE_DRAFT.md)。

## 8. 2026-12-02 后续交接补充（当前状态）

上文“本轮”指当日初次迁移接收，保留其当时检查记录。现已读取根目录 AGENTS.md、README-EVALUATION.md、README-REMOTE-UBUNTU-ANTIGRAVITY.md：

- **范围更新**：[最小任务评测已纳入 OpsRun](D:/Agentswork/Codex/OpsRun/README-EVALUATION.md:7)，先任务契约、可重置夹具和外部检查，再接真实 Agent；一个开发故障与健康对照起步，复杂策略实验后置。必要执行控制不随策略实验一起后置。
- **入口缺口解除**：根据[新远程交接 L90—92](D:/Agentswork/Codex/OpsRun/README-REMOTE-UBUNTU-ANTIGRAVITY.md:90)，SSH、agy CLI 帮助与模型列表已有验证；上文“连接信息未知”不再是当前结论。本机 WSL 状态不决定远端可达性。
- **仍未完成**：本日 Agent 对话、远端 OpsRun 目录/代码同步、容器工具与评测实作；Docker/Compose、隔离栈资源与动作范围、OpsRun 模型接口和费用尚待确认/验证。新交接中的可用模型列表不等于应用模型接口已接通。
- **本次实际检查**：重读六个关键源码文件（C tools/executor/run_eval；B chunking/retrieval/run_eval），SHA-256 均与初次索引一致；检查当前目录。未重跑旧测试、未重探 SSH、未发送 Agent 提示或修改旧项目。

可转发摘要及实际/拟建目录见 [FRAMEWORK_HANDOFF.md](D:/Agentswork/Codex/OpsRun/docs/FRAMEWORK_HANDOFF.md)。原历史通过数与未执行项保持原口径。
