# 第七轮：第六轮修复版与 NAS 真实只读工具集成

日期：2026-12-03（Asia/Hong_Kong）。**完成健康场景 × 1 轮、依赖停止场景 × 1 轮；每轮 rules/stub 各独立取证一次，共 4 份诊断。** 本轮 stub 是真实 LangGraph plan→tool→plan / submit→END，未使用旧 graph 固定流水线。真实模型、agy、审批修复均未运行；不计算模型成功率或模式提升。

## 1. 版本、身份与同步

执行前逐项核对 [local-budget-fix-manifest.json](../../.runs/round6/local-budget-fix-manifest.json) 的当前本地文件 SHA-256，全部匹配。原第六轮 source-manifest、stub 示例、39 项本地回归证据保持原版本，不覆盖。本轮未修改应用、预算机制或夹具，仅新增受限控制脚本和本报告。

SSH 使用既有 agentmemory-hub，保留 StrictHostKeyChecking=yes、BatchMode=yes、IdentitiesOnly=yes、ClearAllForwardings=yes、ConnectTimeout=20。默认沙箱 SSH Permission denied 后经工具网络审批执行；未修改远端权限。实际主机/用户符合 `siencloud-Jasper-Lake-Client-Platform` / `siencloud`，daemon ID 与原登记及本地已核验副本一致；目录 `/home/siencloud/opsrun-fixture-r2-v01` 存在、不是符号链接，应用路径和父目录未通过链接越出项目。

**自然停止记录：**首次只读预检要求 active registration 文件字节 hash 与历史 registration-fixed.json 相同，未通过，在创建 `.runs/r7`、同步或 init 之前停止。随后独立只读核对，两份 JSON 解析内容完全相同、没有字段或授权范围差异，仅序列化字节身份不同；记录当前 active registration 的实测 hash `58b75842de7b48f7d63053a04a47be345369e5d49269f5a27f0a2c9a92a4e826` 作为本轮基线，继续前再次核对。没有重写登记或伪造 hash，也不是 Docker/端口/跨平台 bundle 故障。

证据：[首次预检停止](../../.runs/round7/execute-transport.json)、[只读登记核对](../../.runs/round7/registration-preflight.json)、[继续执行的原始传输回执](../../.runs/round7/execute-verified-transport.json)。这次停止没有重放已发生的容器动作。

同步限 **10 个文件**：opsrun 的 8 份源码/许可文件、runbooks/diagnosis.md 和 requirements.lock。已存在文件先与已保存的 R5 源码 hash 或当前已审阅目标 hash 比对，不接管未知远端改动；将被替换的 cli.py、diagnose.py、tools.py 三份旧应用字节备份到远端 `.runs/r7/source-before/opsrun/`，备份 hash 与替换前一致；新建 model_client.py/model_graph.py，其余文件相同则未改写。每个目标写入后再次核对 hash。

前后指纹、控制脚本指纹及传输清单：[transfer-manifest.json](../../.runs/round7/remote-evidence/transfer-manifest.json)；[旧应用备份](../../.runs/round7/remote-evidence/source-before/opsrun/diagnose.py)（同目录另有 cli.py/tools.py）。其 after 清单已逐项与当前本地应用复核。未传旧 .env、凭据、数据库、历史 state、测试金标或完整 Windows 工作区；控制脚本通过 SSH stdin 执行，没有用旧 CLI Agent 调度工具。

eval 源码没有传输或修改。夹具 bundle 仍为 **`bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c`**，不制造新夹具版本。active registration 的原始字节前后相同；本轮另存 `.runs/r7/registration.json`，附加本轮应用 manifest 摘要与同资源运行授权说明，供新 init/state 绑定，不覆盖旧登记。历史轨迹和报告未改。

现有 `.venv-r5` 按 requirements.lock 逐项核对安装版本，继续 LangGraph 0.2.76、httpx 0.29.0 等锁定依赖；**未执行 pip install、升级或系统包安装**。本轮远端 [pip check](../../.runs/round7/remote-evidence/dependency-check.json) 返回 No broken requirements found。预检版本清单与必要服务字段见 [preflight.json](../../.runs/round7/remote-evidence/preflight.json)。

## 2. 实际执行命令与运行范围

控制端入口为 [round7_integration.py](../../scripts/round7_integration.py)，远端一次性控制逻辑为 [round7_remote.py](../../scripts/round7_remote.py)。执行了：

```powershell
.venv\Scripts\python -B scripts/round7_integration.py
# 首次登记字节预检停止；只读核对并记录一致性后再次执行同入口。
.venv\Scripts\python -B scripts/round7_integration.py collect
```

第一条有两份不同回执，不覆盖失败记录；collect 为成功执行后只读取回 `.runs/r7`。本地已保存所有逐命令 args、UTC 起止时间、stdout、stderr 和退出码，而不是只保留最后一条管道状态。控制端展示摘要曾把 execute-verified 标成 evidence collected，已修正本地脚本的展示条件；该标签不改变原命令回执、远端执行或采集结果，原始 stdout 仍保存完整操作序列，没有为修正展示再跑场景。

远端 fixture 命令均使用原 CLI 与同一登记资源：

```sh
python3 -B -m eval.fixtures.cli OP --registration /home/siencloud/opsrun-fixture-r2-v01/.runs/r7/registration.json --state /home/siencloud/opsrun-fixture-r2-v01/.runs/r7/SCENARIO-state.json
```

健康顺序：init→build→prepare→verify --phase healthy→rules→stub→reset→verify --phase recovered→cleanup。

故障顺序：init→build→prepare→inject-fault→verify --phase fault→rules→stub→reset→verify --phase recovered→cleanup。

两种诊断的实际入口分别为：

```sh
/home/siencloud/opsrun-fixture-r2-v01/.venv-r5/bin/python -B -m opsrun.cli --mode rules --registration /home/siencloud/opsrun-fixture-r2-v01/.runs/r7/registration.json --state /home/siencloud/opsrun-fixture-r2-v01/.runs/r7/healthy-state.json --output /home/siencloud/opsrun-fixture-r2-v01/.runs/r7/healthy-rules-result.json
/home/siencloud/opsrun-fixture-r2-v01/.venv-r5/bin/python -B -m opsrun.cli --mode stub --registration /home/siencloud/opsrun-fixture-r2-v01/.runs/r7/registration.json --state /home/siencloud/opsrun-fixture-r2-v01/.runs/r7/healthy-state.json --output /home/siencloud/opsrun-fixture-r2-v01/.runs/r7/healthy-stub-result.json
```

故障对应替换为 fault-state.json 与 fault-{mode}-result.json；完整精确命令见 [review.json 的 commands](../../.runs/round7/review.json)，以及各 `*-command.json`/夹具操作 JSON。总计 **19 条成功运行命令回执 + 1 条成功 pip check**，不是 20 轮场景。没有使用 `--mode graph` 或 `--mode model`。

资源不变：project `opsrun-r2-fixture-v01`、sandbox `opsrun-r2-dev-v01`、两容器、专用普通 bridge `opsrun-r2-fixture-v01-isolated`、API loopback 127.0.0.1:18765、dependency 不发布宿主端口。实际容器 HostConfig 核对各 CPU 0.25、内存 134217728 bytes、PID 64；实际 API NetworkSettings 端口映射正确。证据：[健康资源快照](../../.runs/round7/remote-evidence/healthy-resource-snapshot.json)、[故障资源快照](../../.runs/round7/remote-evidence/fault-resource-snapshot.json)。网络未改，不保证出站阻断；不修改 firewall 或 daemon。

## 3. 四份真实工具结果

| 场景 × 重复轮次 | 模式 | 结论 | 实际工具尝试 / 重试 | 耗时（秒） | stub 决策/客户端尝试 |
|---|---|---|---|---|---|
| 健康 × 1 | rules | healthy / completed | 7 / 0 | 1.715 | 不适用，无模型客户端 |
| 同轮健康 | stub 新循环 | healthy / completed | 7 / 0 | 1.586 | 8 / 8 |
| 依赖停止 × 1 | rules | dependency_stopped / completed | 7 / 0 | 1.588 | 不适用，无模型客户端 |
| 同轮依赖停止 | stub 新循环 | dependency_stopped / completed | 7 / 0 | 1.671 | 8 / 8 |

原始结果：[healthy-rules](../../.runs/round7/remote-evidence/healthy-rules-result.json)、[healthy-stub](../../.runs/round7/remote-evidence/healthy-stub-result.json)、[fault-rules](../../.runs/round7/remote-evidence/fault-rules-result.json)、[fault-stub](../../.runs/round7/remote-evidence/fault-stub-result.json)。两轮 state/run_id/marker 均新建且互不相同；每份诊断单独创建 Tools，分别取得 7 条 evidence/trace，不共享成功观测缓存或把 Oracle 结果当输入。

stub 的 raw_decisions 明确先 get_logs，再按 plan→tool→plan 选择其他工具并提交诊断；每份 7 次工具决策加 1 次诊断决策。raw_proposal、validation、final_result 是不同保存字段，proposal 与最终结论本次一致，没有模型误诊被拦截样本。两份均 transport=injected/stub、request_sent=false、actual_request_count=0、unknown_request_count=0、model_called=false；usage/金额未获得则 unavailable，不将模拟预留账作为付费实测。

健康/故障 stub 的 token ceiling 预留分别为 26164 / 29890，quota unit 预留各 8，均在 stub 预算内；这些不是实际模型 token 或账单。本轮没有真实模型请求，不得据此计算模型成功率。

## 4. 证据与 Oracle 分开核验

- **状态与 HTTP**：健康两资源运行、重复业务 200/结构正常；故障 API 运行、dependency 两次确认停止、重复 HTTP 503/`dependency_unavailable`，无观测矛盾。诊断器仅看到 marker_present，不得到真实或预期 marker。
- **实际日志窗口**：所有日志证据保留采集时刻及 300 秒窗口；健康无错误事件。故障 rules 的窗口 03:42:17.026688Z—03:47:17.026688Z（11:42—11:47 +08:00），current_events 有 7 个连接错误；stub 窗口 03:42:18.670785Z—03:47:18.670785Z，current_events 有 8 个。当前客户端确实在实际 fixture UTC 时间戳上执行 30 秒新鲜度筛选，stub 先读日志也能使用本轮故障已产生的近期错误。不删除 since、不扩大上限；每行原始日志时间戳未逐行另存，不能声称保存了原始日志逐行全文。当前类别/窗口/新鲜标记与取证源码和采集时间一起复核。
- **文档**：每份检索 3 个 chunk。逐条重新核对 text 等于当前 runbook 的 char_start:char_end 切片、内容 hash 一致，必要健康/故障/其他连接错误/恢复前提条款完整覆盖；引用 id 在本次集合内，content_rule_supported 与 document_support 均为 true。不是仅以编号合法推断支持，也不是通用语义评估。
- **独立环境检查**：prepare/verify 健康、inject/verify 故障、reset/verify 恢复均由原夹具/Oracle 独立采样真实状态与业务 marker，连续 3 次、间隔 2 秒、单请求 2 秒、阶段 30 秒，prepare/reset 60 秒，阈值未降低。结果各自保存，未喂给诊断器。[健康前置 Oracle](../../.runs/round7/remote-evidence/healthy-verify-healthy.json)、[故障 Oracle](../../.runs/round7/remote-evidence/fault-verify-fault.json)、[故障恢复 Oracle](../../.runs/round7/remote-evidence/fault-verify-recovered.json)。
- **复核性质**：[review.json](../../.runs/round7/review.json) 为本地 Codex 工程复核与机器可回核项汇总，保留原 4 份结果；其中 rules 的 raw_proposal 为不适用，未伪造其具有模型决策。独立人类语义复核 **NOT RUN**，不把 Oracle 环境通过替代语义诊断评分。

## 5. 清理、历史保留与安全边界

每轮在 finally 中按登记完整 ID reset，再独立 verify recovered、cleanup。健康/故障 completion 中 primary_error/reset_error/cleanup_error 均为空，state_status=cleaned。没有额外制造超时、权限或重置故障，没有未知动作重放；镜像、共享基础镜像和构建缓存保留，无 prune/image rm/通配删除。

[final-audit.json](../../.runs/round7/remote-evidence/final-audit.json) 证明登记 project 容器/网络列表为空，`ss -H -ltn 'sport = :18765'` 无输出，端口无监听；active registration 字节不变，夹具 bundle 不变。

仅比对三项既有服务的 ID、image、running、StartedAt、RestartCount，前后完全一致。其中 Firefox 在本轮开始时就是 stopped，结束仍 stopped；不将“不变”写成“三项业务均健康”，也没有尝试启动它。未读取业务数据、旧日志、全量 inspect 或凭据。该有限字段审计不代表 NAS 全面业务验收。

远端全部原始记录在 `/home/siencloud/opsrun-fixture-r2-v01/.runs/r7/`，已只读取回 [remote-evidence](../../.runs/round7/remote-evidence/summary.json) 及 source-before 备份；R3—R6 state/登记/轨迹/报告保留。本地额外控制脚本展示修正没有改动被验收的第六轮应用或已同步指纹。

## 6. 实测边界与下一次真实模型前置

| 类别 | 本轮口径 |
|---|---|
| 第六轮本地 39 项测试 | 接收已关闭的本地回归及 manifest，本轮没有将它重新计为真实工具试验或重新扩测 |
| 第七轮真实工具集成 | **2 场景 × 1 轮 × 2 模式 = 4 份结果**，状态、HTTP、近期日志、检索、两种诊断与清理完成 |
| stub 决策 | 新 LangGraph 决策循环实际执行；客户端为 injected/stub，无付费请求 |
| 真实模型 / agy | **NOT RUN**，外部 Antigravity 复审不算任务评测授权 |
| Oracle | 实际业务/资源前置及恢复检查通过，仅在评测器侧 |
| 独立语义复核 | **NOT RUN**；本轮仅工程证据复核，无盲评或模型效果收益 |

下一次真实模型执行仍需集中落实：

1. 一个明确兼容的 HTTPS 接口、型号及运行环境凭据；不得将 agy 审查入口自动推定为应用客户端接口。
2. 明确允许发送的合成问题、受控 runbook 和脱敏观测范围；不包括 state、登记、marker 金标和 NAS 既有业务。
3. 单任务与整轮调用次数、输入/输出/总 token、时间、金额或有明确含义的额度上限，以及对应供应商硬限额/token 上界依据。配置布尔值不等于授权或外部保证，预留单位不等于实测账单。

本轮不继续建设预算平台，不自动调用模型或进入审批修复。已完成交付，交回总管验收。
