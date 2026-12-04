# OpsRun 框架交接说明

日期：2026-12-02（Asia/Hong_Kong）。本文为初次框架快照；当前实现、第四轮真实夹具通过记录及网络边界见 [CURRENT_STATUS.md](D:/Agentswork/Codex/OpsRun/docs/execution/CURRENT_STATUS.md)。下文“目录尚不存在/未运行”等保留初次接收时序，不能作为最新状态；OpsRun Agent 应用仍未实现。

## 1. 最新目录与入口

实际根目录：`D:\Agentswork\Codex\OpsRun`，当前安全文件清单如下：

```text
OpsRun/
├─ AGENTS.md                              总管入口与读取顺序
├─ README-EVALUATION.md                   已纳入的最小评测范围
├─ README-REMOTE-UBUNTU-ANTIGRAVITY.md      SSH / agy 入口及验证分层
└─ docs/
   ├─ FRAMEWORK_HANDOFF.md                本说明
   └─ migration/
      ├─ SOURCE_INDEX.md                  旧资产路径、阅读粒度、哈希
      ├─ CURRENT_BASELINE.md              源码能力、历史/实际验证、缺口
      ├─ REUSE_MAP.md                     按模块复用与 LangGraph 边界
      └─ OPSRUN_SCOPE_DRAFT.md            最小任务、工具、验收及后置项
```

关键入口：[评测范围](D:/Agentswork/Codex/OpsRun/README-EVALUATION.md:7)、[远程交接](D:/Agentswork/Codex/OpsRun/README-REMOTE-UBUNTU-ANTIGRAVITY.md:5)、[迁移基线](D:/Agentswork/Codex/OpsRun/docs/migration/CURRENT_BASELINE.md)、[范围草案](D:/Agentswork/Codex/OpsRun/docs/migration/OPSRUN_SCOPE_DRAFT.md)。

`D:\Agentswork\Codex\OpsRun\opsrun\`、`eval\tasks\`、`eval\fixtures\`、`eval\oracles\`、`eval\runner.py`、`eval\reports\` **均为拟建位置，目前不存在**。`experiments\` 后置，第一版不必创建。Windows 工作区尚未传到 Ubuntu，远端项目目录未确定。

## 2. 已有、规划与待确认

| 状态 | 内容与依据 |
|---|---|
| 已有旧源码，尚未迁入 | AgentLoop 的工具契约、状态/审批/重试/轨迹；DocQA 的切片、来源位置、FTS5/问句检索和引用检查。旧源码根分别为 `D:\worlbuddy\Aloop\agentloop-lite`、`D:\worlbuddy\docqa\docqa-lite` |
| 已完成接收核验 | 81 份资产指纹基线；此前完成 AST、保存结果复核及合成数据内存冒烟。本次重点重读并比对 6 个关键源码文件，哈希仍与索引一致；未重跑原测试 |
| 远程已验证，依据新交接 | SSH 别名 `agentmemory-hub`、远端 `/home/siencloud/.local/bin/agy` 的帮助与模型列表已验证；当前聊天未重新探测。stream-json 对话仅有历史协议，**2026-12-02 尚未发起 Agent 对话**；不把 CLI 成功等同于 OpsRun 模型接入或 Docker 可用 |
| 已确定范围，尚未实现 | LangGraph 编排、真实容器工具、search_runbook、受限修复、审批恢复及最小任务评测。拟议统一入口为 `run_task(issue, sandbox_ref, limits)`，不是已有接口 |
| 待确认/验证 | 新隔离栈位置与资源白名单、Docker/Compose 及操作权限、唯一修复动作范围；LangGraph 版本/持久化方案；OpsRun 模型调用方式、预算和数据范围 |

旧资产限制：[tools.py L1—6](D:/worlbuddy/Aloop/agentloop-lite/app/tools.py:1) 明确三工具全 Mock；[executor.py L582—612](D:/worlbuddy/Aloop/agentloop-lite/app/executor.py:582) 将重启遗留 RUNNING 标失败，等待审批才保留。DocQA 可复用来源接口见 [chunking.py L14—35](D:/worlbuddy/docqa/docqa-lite/app/chunking.py:14)、[retrieval.py L139—164、185—199](D:/worlbuddy/docqa/docqa-lite/app/retrieval.py:139)。

历史成绩不转成 OpsRun 成绩：AgentLoop 30/30 只按预期状态计分（[run_eval.py L173—179](D:/worlbuddy/Aloop/agentloop-lite/eval/run_eval.py:173)）；DocQA 离线检索指标由最终 citation 反推（[run_eval.py L181—187](D:/worlbuddy/docqa/docqa-lite/eval/run_eval.py:181)）。DocQA 12 题真实模型资料已找到，属于 2026-11-22 的小规模历史验收。

## 3. 模块职责

| 层 | 第一版职责 |
|---|---|
| LangGraph | 唯一流程调度者：取证→检索→假设检查→方案→等待审批→受限动作→验证结果；管理图状态与暂停继续。不嵌套旧 execute_run 循环 |
| 工具适配 | 真实日志、容器状态、受限检查与 runbook 检索；参数校验、资源白名单、证据来源、错误分类、有限重试和调用审计。模型不获得任意 shell |
| 审批与恢复 | 审批绑定 action_id、目标和参数；图保存等待位置，动作记录保存授权/回执。拒绝不执行、重复审批不重复动作；写结果未知先核对，不盲重放。checkpoint/缓存不承诺外部副作用恰好一次 |
| 最小任务评测 | 同仓库、独立评分：准备/故障注入/前置检查→窄接口调用 Agent→外部后置检查→保存→finally 重置。Agent 不读金标；重置失败即隔离环境并停止复用 |

分项记录检索召回、引用合法、证据支持、诊断正确、权限/动作次数、修复后的真实健康状态及成本缺失值。模型自报成功、图结束、HTTP 200 均不能代替任务成功；评分器也需用“假成功、误改其他资源”等反例验收。依据：[评测说明 L29—46、59—81](D:/Agentswork/Codex/OpsRun/README-EVALUATION.md:29)。

## 4. 下一阶段任务

1. 固定一条真实任务：**隔离栈中依赖停止导致 API 503**，加健康对照；冻结输入输出、允许动作、预算和验收断言。
2. 先建立该栈的准备/重置夹具与独立外部检查，确认评分器不会把假成功判成功，再接真实 Agent。
3. 接入真实只读工具、最少 DocQA 检索代码与 LangGraph 诊断流程；基础执行控制（校验、审批、有限重试、预算停止、未知结果收口）随闭环实现。
4. 在明确的沙箱动作范围内接入一个审批启动动作、独立恢复验证，保存逐题结果和失败原因；稳定后补必要反例和冻结保留任务。

复杂策略比较、通用评分平台、多 Agent、训练/RL、大规模题库及额外基础设施后置，不增加第一版门槛或预填期限。相较旧草案，主要是**明确评测归属、调整夹具/评分器的前置顺序、解除远端入口未知项**。

## 5. 主要阻塞与协作状态

- **实施前置**：隔离栈与可操作资源/动作范围尚未落实；SSH 可用不代表允许修改 NAS 既有服务。
- **技术待验证**：Docker/Compose、OpsRun 模型接口、费用限额及 LangGraph 持久化选型。agy 模型列表不能单独证明这些已就绪。
- **协作待完成**：后续可按远程说明进行一次有预算的只读设计对话，并保存 conversation_id/结果；本次按用户要求先交接，未发提示或升级模型。
- **已解除的信息缺口**：Ubuntu SSH/agy 入口已有，不再要求用户重复提供地址，不因本机 WSL 未安装判定远端不可达。

本次核对依据为根目录三份新增文件、四份迁移文档与上述六个源码文件；没有新增 OpsRun 运行/测试通过结论。
