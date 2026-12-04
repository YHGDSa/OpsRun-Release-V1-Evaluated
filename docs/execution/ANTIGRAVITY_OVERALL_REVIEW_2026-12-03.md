# Antigravity 总体复审与总管筛选

日期：2026-12-03（Asia/Hong_Kong）。用户明确要求连接 Ubuntu Antigravity 复审当前项目。本轮完成一次审查模型对话，不启动开发、容器或 OpsRun 真实模型任务评测。

## 1. 实际连接、版本与调用记录

- 已重新验证 SSH 主机/账户为预期 Ubuntu NAS，agy 帮助和 models 均退出 0；所选 `gemini-4-carbon-low` 在当前列表中。没有自行升级模型。
- 当前本地 diagnose.py 为 P2 修复版 SHA-256 `65c06f07b37d4f2066bf298310cdaaa85c1d107e22c7fffbb525d3a8ab716f6d`；远端仍为旧 R5 `de832e86727fce22b46f382c14735ed91da918c5d1c4f64454c366819f48c4f2`。没有覆盖远端代码，明确要求审查以内联本地快照为准。
- 提供 11 份当前文件的源码/行号、当前状态与验收摘要；文件清单及 hash 见 [source-manifest.json](D:/Agentswork/Codex/OpsRun/.runs/antigravity-review-20261203/source-manifest.json)。原始历史运行 JSON 未全部发送，27 项测试与真实环境成绩由总管已核验记录转述，审查者没有独立复跑。
- 使用 stream-json 单次发送，模型返回 SUCCESS、num_turns=1。conversation_id=`bb89b69d-f5e5-4015-bea8-664a1501a498`；调用约 10:51:31—10:52:29 +08:00，接口 duration_seconds=49.200889538。
- usage 原样记录：input_tokens=30724、output_tokens=1823、thinking_tokens=0、cache_read_tokens=0、total_tokens=32547；实际金额/剩余额度未返回，记 unavailable，不推定价格。
- 这是**外部代码/设计复审的真实模型调用**，不是 OpsRun 的模型规划或诊断成绩。没有再次提交提示或进行多模型比较。

原回复：[response.md](D:/Agentswork/Codex/OpsRun/.runs/antigravity-review-20261203/response.md)；会话结果/usage：[dialogue.json](D:/Agentswork/Codex/OpsRun/.runs/antigravity-review-20261203/dialogue.json)；完整已发送材料：[prompt.txt](D:/Agentswork/Codex/OpsRun/.runs/antigravity-review-20261203/prompt.txt)。

## 2. 只读边界核查

提示明确禁止工具、文件/记忆读取、容器/服务操作、依赖安装及文件写入；没有使用权限跳过选项。CLI 虽收到 `--mode plan --disable-slash-commands`，stderr 警告前者在禁用 slash expansion 时无效，**不能将该参数组合当成已强制执行的只读沙箱**。

为此，仅检查本次 conversation 的 transcript 元数据：共 2 条记录，类型为 USER_INPUT 与 PLANNER_RESPONSE，未发现工具调用/工具结果标记；远端旧 diagnose.py hash 前后一致。见 [transcript-audit.json](D:/Agentswork/Codex/OpsRun/.runs/antigravity-review-20261203/transcript-audit.json)。这支持“本次审查未执行工具”的记录，不冒充全机变更审计；未读取其他会话、凭据或服务业务数据。CLI 自身保存会话日志属于本次协作运行记录，不是应用部署。

## 3. Antigravity 的总体意见

结论为“有条件通过”：认为当前 scripted/stub、修复版未远端重跑、普通 bridge 非出站阻断等声明与阶段完成度相符；认为既有两项 P2 已被修复。其未来建议重点是：先做单模型只读诊断，再接审批修复；模型原始输出、运行期校验和独立评测应分开。

该评价是基于内联材料的第二意见，不替代总管验收或外部真实任务评测。下表对其问题分级与建议进行筛选，不机械采信“独立 Agent”的判断。

## 4. 总管筛选与补充核验

| 意见 | 总管决定 | 依据及实施边界 |
|---|---|---|
| 日志 since=工具实例创建时刻，未来动态选工具时可能漏掉历史故障 | **作为下一阶段设计项部分采用；不认定当前已有 P2 复现** | 当前固定链先 HTTP 检查再读日志，且客户端/daemon 在同一 NAS，审查者提出的跨机器时钟漂移并非当前事实。改为动态工具选择时应明确日志回看窗口及新旧证据时间。不得直接删 since 或只靠 tail，以免把前一故障阶段日志当成本轮证据 |
| 显式 planner=None 应当报错而不默认 stub | **不作为当前缺陷采用** | [run L147—148](D:/Agentswork/Codex/OpsRun/opsrun/diagnose.py:147) 的 None 是现有默认接口，结果明确标 scripted/stub、model_called=false，不存在当前隐藏真实调用。未来真实模型配置失败必须显式报错，不允许悄悄降级成 stub；可届时引入显式 mode/配置契约 |
| plan_error 覆盖 budget_exhausted/tool_error | **采用，已局部复现，记 P3 后续修正项** | [finish L125—128](D:/Agentswork/Codex/OpsRun/opsrun/diagnose.py:125)。总管注入 budget=1 加规划器异常，两模式最后均仅返回 planning_error，覆盖先发生的预算停止。虽 trace 未丢失，顶层统计会失真。应保留主停止原因，另列 planner_error，不扩成通用错误平台 |
| model_called/usage/planner 硬编码 | **作为真实模型适配的必做项采用** | [输出 L142—144](D:/Agentswork/Codex/OpsRun/opsrun/diagnose.py:142)。当前默认 stub 声明真实，但不能原样用于未来付费客户端。由可信调用层记录是否实际请求、模型 ID、usage/缺失原因，不能只信模型自报元数据 |
| 当前 LangGraph 是固定流水线包装 | **认可为阶段限制；下一阶段改进** | 图 API 已真实运行，但工具选择固定、planner 在图后执行，尚不能证明模型驱动的 Agent 调度。规则基线继续固定；Agent 图可增加有界的“模型决策→工具→观测→继续/提交”流程，保留参数/资源/预算控制，不嵌套旧 executor |
| 移除运行期规则覆写，仅留引用/切片校验 | **部分采用，拒绝整体削弱证据约束** | 保存 raw_proposal、校验结果、最终允许输出以及评测判定，避免把原始误诊抹成证据不足后只报最终成绩。规则基线放在对照侧，不强迫所有未来结论等于两类规则；但合法 id/精确切片本身不能证明主张支持，证据不足及动作审批仍必须限制执行。不能借此重新引入刚修复的内容支持误判 |

停止原因复现记录：[stop-priority-probe.json](D:/Agentswork/Codex/OpsRun/.runs/antigravity-review-20261203/stop-priority-probe.json)。它是本地合成叠加失败探测，没有访问 NAS、调用模型或计为新任务。该 P3 不推翻第五轮限定范围的关闭，也不触发重做 Gate 1；应在下一轮模型入口重构时一并修正。

## 5. 下一轮最小推进建议

1. 以本地修复后 manifest 为新版本基线；在实现模型入口时同时处理停止原因优先级、真实调用元数据及日志新鲜度，保留旧远端轨迹，不把它们当新版本运行证据。是否同步/重跑由下一轮实施范围决定，不在本轮自动执行。
2. 先接单模型只读图流程，仍用健康与依赖停止两个开发场景。先落实接口、合成数据发送范围、调用/token/金额或额度上限；模型原始结论、文档/环境校验和外部 Oracle 分开留存。不要继续用“图模式调用了库”代替自主工具选择证据。
3. 只读模型链稳定后接唯一审批启动动作，授权绑定目标/参数，图暂停恢复与动作回执各负其责；由独立 Oracle 验证业务恢复。Fixture.reset 仍只是评测夹具，未知写结果不能盲重放。

不新增平台、多 Agent、更多基础设施或大规模题库。不为本次外部意见重新开启已通过的夹具验收。真实模型预算/接口未明确前可以做本地适配设计和 stub 回归，不能把本次 Antigravity 审查的模型额度视为 OpsRun 任务评测授权。

## 6. 本轮停止点

完成 Ubuntu Antigravity 一次总体复审、第二意见筛选及一项本地 P3 复现，源码/既有服务未改、容器未运行；模型调用仅为已请求的外部审查。没有启动下一阶段开发或将建议自动发布/投递。
