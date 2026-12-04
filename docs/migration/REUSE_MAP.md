# OpsRun 模块复用映射

日期：2026-12-02。此表是迁移判断，没有复制源码或开始实现。完整路径、源码哈希见 [SOURCE_INDEX.md](SOURCE_INDEX.md)，能力和验证边界见 [CURRENT_BASELINE.md](CURRENT_BASELINE.md)。

原则：LangGraph 作为拟采用的唯一流程调度者；工具适配层做参数校验、受控 IO、错误分类、调用审计；知识层返回证据；评测器独立判断环境结果。旧 executor 的循环、状态推进、审批恢复不整体嵌入图节点。LangGraph 的具体版本、checkpointer 后端与恢复 API 留到实现前验证，本文没有声称已接通。

| 原路径 | 接口与依赖 | 结论 | 判断依据 | 与 LangGraph 的职责边界 |
|---|---|---|---|---|
| `D:\worlbuddy\Aloop\agentloop-lite\app\registry.py` | ToolSpec；get_tool/validate_args；jsonschema、async callable、旧 tools | **需改造** | L25—35 契约可继承；L22 固定服务名，fn 绑定 Mock。新工具需资源白名单、输出上限、结构化证据与动作类型 | 注册/验证放工具层；图只路由决策，不再另建循环调度器 |
| `D:\worlbuddy\Aloop\agentloop-lite\app\tools.py` | get_logs(service,minutes)、get_metrics(service,metric)、restart_service(service)；FAULTS | **仅参考**；Mock 不作真实适配器 | L1—6、83—115 全固定结果；保留故障注入作为单元测试思路，真实读工具另接容器接口 | 一次节点调用对应一次受控工具；不能把模拟结果混入真实证据 |
| `D:\worlbuddy\Aloop\agentloop-lite\app\errors.py` | ValidationError/ToolTimeout/RateLimited/PermissionDenied/UpstreamError 等 | **需改造** | executor L26—35、74—77 使用的错误契约有价值；真实 Docker 还需资源不存在、目标变化、证据不足、结果未知等语义 | 工具抛结构化错误；图选择补证据、终止或人工处理 |
| `D:\worlbuddy\Aloop\agentloop-lite\app\executor.py` | execute_run、approve_run、_run_tool、idempotency_key；sqlite、planner、registry、settings | **仅参考**；整套调度不采用 | L306—437 自带 while 与规划；L440—541 自带审批执行；L582—612 自带启动收口；直接嵌套会出现两套状态、重试与恢复 | LangGraph 负责节点/边/暂停继续；仅抽取有界重试、动作审计、人工对账原则，禁止内外两层同时自动重试同一副作用 |
| `D:\worlbuddy\Aloop\agentloop-lite\app\state_machine.py` | RunStatus/ALLOWED_TRANSITIONS/transition(conn,run_id,to_status) | **仅参考** | L90—127 CAS 与事务原则可沿用；六态不是图中所有诊断阶段 | 图状态表示诊断流程；API 展示状态从图与执行记录投影；不另用六态表驱动第二个调度循环 |
| `D:\worlbuddy\Aloop\agentloop-lite\app\db.py` | runs/steps/tool_calls/approvals；connect/init_db | **需改造** | L19—66 审计分层有价值；(key,attempt) 唯一索引不能协调外部副作用；没有图 checkpoint、证据版本与核对结果 | checkpointer 存图状态；独立动作记录存批准参数、调用回执和核对状态；无须假定二者与 Docker 动作同一事务 |
| `D:\worlbuddy\Aloop\agentloop-lite\app\planner.py` | Plan(call_tool/finish)、build_messages、parse_plan、_chat/plan；httpx/settings | **需改造** | L96—180 有 JSON 解析/一次修复；历史只截 observation，finish 未要求证据。新决策需假设、支持/反证与待验证项 | 结构化模型决策由图节点调用，图决定是否继续；不沿用自由 finish 直接宣告修复成功 |
| `D:\worlbuddy\Aloop\agentloop-lite\app\routes.py`、`D:\worlbuddy\Aloop\agentloop-lite\app\schemas.py` | /runs、approve、cancel、trace、/tools；FastAPI/Pydantic | **需改造** | routes L60—92 请求内驱动旧 executor；L106—162 trace 形状可借鉴；到期 GET 可写库 | API 包装图运行/恢复；审批绑定明确 action_id 与目标快照，trace 以证据/动作事实为准 |
| `D:\worlbuddy\Aloop\agentloop-lite\app\config.py` | import 时 load_dotenv + Settings.from_env | **仅参考** | L18—23 自动读旧 .env，不适合本轮导入；新项目应显式配置注入、无敏感配置输出 | 配置集中在应用边界，图状态不保存密钥；不复制旧 .env |
| `D:\worlbuddy\Aloop\agentloop-lite\app\main.py` | create_app(db_path)、lifespan | **需改造** | L28—36 启动将所有 RUNNING 失败；单实例可说明策略，多实例不能照搬 | 根据图持久化和动作核对设计恢复，不再无条件执行旧 recover_orphaned_runs |
| `D:\worlbuddy\Aloop\agentloop-lite\ui\app.py` | Streamlit + TestClient；脚本/真实模式 | **仅参考** | L3—10 两模式利于演示，但运行进程内、强耦合旧模块且共用全局状态 | 第一版先 API/CLI 轨迹；需要 UI 时调用新 API，不在页面再建独立调度器 |
| `D:\worlbuddy\Aloop\agentloop-lite\tests\test_runs.py`、`D:\worlbuddy\Aloop\agentloop-lite\tests\test_tools.py` | 固定 Plan / stub _chat、tmp DB、FAULTS | **需改造** | 审批前无调用、权限不重试、超时有界、遗留运行对账等断言可迁移；新 JSON 测试仍离线；未进行真实并发与 kill-process 评测 | 把业务不变量映射为图与工具测试；不锁定旧状态/steps 结构，不从函数数量推定通过 |
| `D:\worlbuddy\Aloop\agentloop-lite\eval\run_eval.py`、`D:\worlbuddy\Aloop\agentloop-lite\eval\tasks.json` | 预置 Plan + Mock + baseline；status_ok 汇总 | **仅参考** | L173—179 忽略 steps_ok，无诊断/外部状态 oracle；可保留故障分类，不沿用总分 | 确定性控制流回归独立于模型评测；新任务评分由隔离环境验收器决定 |
| `D:\worlbuddy\Aloop\agentloop-lite\eval\run_llm_smoke.py` | 真实 planner + Mock tools；TestClient；配置与临时 DB | **仅参考** | 有可选真实模型路径，不是容器工具验收；会写旧目录且导入 config | 新冒烟只在新沙箱运行，分开记录模型、真实工具和最终状态 |
| `D:\worlbuddy\docqa\docqa-lite\app\chunking.py` | chunk_text(text,size=400,overlap=50)->list[Chunk]；仅 stdlib | **可复用** | L29—69 纯文本窗口与位置语义清晰；本轮合成多块偏移/行号冒烟通过；参数需按 runbook 标定 | 纯知识预处理函数，不参与图调度 |
| `D:\worlbuddy\docqa\docqa-lite\app\retrieval.py` | search_chunks/search_for_question(conn,q,top_k)->list[SearchHit]；sqlite3/dataclass | **需改造** | L139—229 已具来源；精确、LIKE、bigram 分数不统一，且没有环境/版本过滤。本轮只验证接口可运行，不验证诊断召回率 | search_runbook 内部检索器；图拿证据继续诊断，检索器不决定最终结论 |
| `D:\worlbuddy\docqa\docqa-lite\app\db.py` | SCHEMA_SQL：documents/chunks/chunks_fts/qa_logs，FTS5 triggers | **需改造** | L20—59 索引结构可保留；增加 runbook 版本/内容哈希/适用环境；qa_logs 非诊断状态 | 独立知识库，和图 checkpoint/动作审计各有职责；不搬真实 DB |
| `D:\worlbuddy\docqa\docqa-lite\app\schemas.py` | SearchHitModel、Citation、AskResponse；Pydantic | **需改造** | L38—48 来源字段有用；L60—66 citation 缺 doc_id/hash/字符偏移且 quote 截断 | 工具输出 evidence_id + 完整来源；图维护本次结果可引用集合，最终展示编号独立于数据库 id |
| `D:\worlbuddy\docqa\docqa-lite\app\citations.py` | extract_ids/validate_answer/build_citation | **需改造** | L25—45 仅编号存在/范围；L56 quote 前 200 字；不验证语义或逐句覆盖 | 保留基础编号合法性检查，再以 evidence_id 绑定结论；语义支持另设评测，不能由 checkpointer 代替 |
| `D:\worlbuddy\docqa\docqa-lite\app\routes.py` | upload/list/search/ask/ask-stream | **需改造**上传/搜索；**不采用** /ask 调度链与现有 SSE 最终语义 | L82—247 管理/检索可拆；L283—364 独立生成不必再套入 Agent；L394—458 SSE 只发候选 | search_runbook 直接返回 SearchHit 证据，不先调 /ask；图统一生成诊断结果，避免两次模型生成 |
| `D:\worlbuddy\docqa\docqa-lite\app\llm.py`、`D:\worlbuddy\docqa\docqa-lite\app\config.py` | httpx chat/stream_chat；环境配置 | **仅参考** | 错误脱敏有价值；无统一调用/成本审计；新项目选定一个模型客户端即可 | 模型调用能力供图节点使用，不保留两套平行模型配置与预算系统 |
| `D:\worlbuddy\docqa\docqa-lite\tests\test_documents.py`、`D:\worlbuddy\docqa\docqa-lite\tests\test_search.py`、`D:\worlbuddy\docqa\docqa-lite\tests\test_ask.py` | 合成文档、TestClient、patch chat/stream | **需改造** | 偏移、重复上传、空文档、越界引用可迁移；阈值/领域需重设；SSE 顺序不等于引用正确 | 预处理与证据契约独立测试；图集成另验输入到最终结果 |
| `D:\worlbuddy\docqa\docqa-lite\eval\run_eval.py`、`D:\worlbuddy\docqa\docqa-lite\eval\tasks.json` | fake 固定回答；citation 反推 retrieval_hit | **仅参考** | L159—188 指标耦合；三篇手册领域不同；不可直接当 OpsRun 评测集 | 新检索评测直接在候选上算金标证据召回；结论、引用与环境修复分开评分 |
| `D:\worlbuddy\docqa\docqa-lite\eval\run_llm_eval.py`、`D:\worlbuddy\docqa\docqa-lite\eval\real_tasks.json`、`D:\worlbuddy\docqa\docqa-lite\eval\real_results.json`、`D:\worlbuddy\docqa\docqa-lite\docs\REAL-LLM.md` | 12 题真实模型历史结果、关键词/金标评分、人工复核 | **仅参考** | 本地证据齐全，适合参考留存逐题输出/人工发现添写的做法；不迁入为 OpsRun 成绩 | 新评测须另建容器任务、冻结提示与数据版本，模型输出不能充当最终外部状态 oracle |
| `D:\worlbuddy\Aloop\docs\EVIDENCE.md`、`D:\worlbuddy\Aloop\docs\DECISIONS.md` 等联合交付材料 | 主张—证据—边界、取舍日志、演示/口播 | **仅参考** | 格式可继承；当前有 21/23、真实模型材料时序等陈旧表述 | 为新项目单独维护证据，不原封复制旧成果或历史禁用项 |
| `D:\worlbuddy\agentmemory`（仅目录存在性/历史材料，未读源码） | 用户定义为 MEMHUB：本地优先存储与同步 | **不采用**于 v1 主链 | 未做源码审查；当前故障诊断闭环不需要长期记忆或同步服务 | 图内任务状态与证据不依赖 MEMHUB；以后出现跨设备知识维护需求再单独评估 |

## 迁移顺序与保留方式

1. 在新 OpsRun 中先定义证据、工具结果、动作结果未知、诊断结果四类契约，明确最终成功由健康探测验收。
2. 再按函数/模块选择性迁入 chunking 与检索适配；保留来源、许可证和迁移差异，重新验证参数与领域样本。两旧项目 LICENSE 已全文核对为 MIT 并纳入索引，迁入时保留各自原版权与许可通知。
3. 用 LangGraph 建一条真实只读诊断链，工具参数约束/错误语义/审计放在图外的工具适配层。最大节点/调用预算与工具重试预算分开统计，统一终止条件。
4. 隔离环境验证能力另设评测器：注入故障、重置、独立探测。受审批的唯一写动作接入前，先定义操作回执、目标身份、重复审批和崩溃后人工对账；不把成功缓存当外部锁。
5. 旧项目和评测报告保留原位；新旧依赖环境独立，不迁移 .venv、数据库、凭据、真实日志或完整文件夹。当前没有执行上述迁移步骤。
