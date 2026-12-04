# Round 1 实施前置核验

日期：2026-12-02，Asia/Hong_Kong（UTC+08:00）。范围：读取交接、最少只读核验、任务契约草案。本轮没有开发、部署或任务评测；本文的“本轮实测”专指此次执行，不承接旧文档中同名的“本轮”。

## 1. 结论与证据分层

**Docker daemon 访问权限：PASS（2026-12-02 13:12:38 +08:00 复核）。** 用户告知已完成 Docker 授权后，本次新建 SSH 会话确认主机与账户符合预期，Docker 客户端可取得服务端信息且 `docker ps` 成功。客户端与服务端均为 29.9.2；Compose v5.6.1 来自此前实测，本次未重复运行。此前权限拒绝保留在第 3 节作为历史记录，当前结论以第 3.1 节复核为准。此 PASS 仅证明 Docker 访问通过，不代表 OpsRun 测试栈、应用、修复或评测通过；隔离资源与执行范围等仍待确认。没有尝试 sudo、改用户组、改 socket 权限、改 Docker context 或替换主机。

| 分类 | 结论 | 证据 |
|---|---|---|
| 本轮实测 | 工作目录为 `D:\Agentswork\Codex\OpsRun`；原有文件共 8 份，全部是 Markdown 交接材料 | `Get-Location`、`rg --files --hidden -g '!.git/**'`；清单见下节 |
| 本轮实测 | `.git` 不存在；`git status --short` 报 `fatal: not a git repository (or any of the parent directories): .git` | `Test-Path -LiteralPath .git`、Git 输出；不能报告提交或干净工作树 |
| 本轮实测（含后续复核） | SSH hostname、用户匹配；客户端/服务端 29.9.2，`docker ps` 成功，Docker daemon 访问权限 PASS；此前 Compose v5.6.1 可执行 | 第 3 节首次核验与第 3.1 节最新复核 |
| 接收历史记录 | SSH、agy 帮助和模型列表曾验证；stream-json 仅有历史对话协议记录 | [远程交接 L46](../../README-REMOTE-UBUNTU-ANTIGRAVITY.md:46)、[L70](../../README-REMOTE-UBUNTU-ANTIGRAVITY.md:70)、[L92](../../README-REMOTE-UBUNTU-ANTIGRAVITY.md:92)；本轮未运行 agy |
| 接收历史记录 | 旧 AgentLoop 工具全 Mock；DocQA 切片与字面检索可选择性迁移；历史成绩不代表 OpsRun 能力 | [基线 L21](../migration/CURRENT_BASELINE.md:21)、[L37](../migration/CURRENT_BASELINE.md:37)、[L49](../migration/CURRENT_BASELINE.md:49) |
| 设计建议 | 两服务候选栈、任务、预算及评分规则 | [TASK_CONTRACT_DRAFT.md](TASK_CONTRACT_DRAFT.md)；均未运行，待总管核对和明确未决项 |

## 2. 目录与交接状态

已按用户顺序读取：`AGENTS.md` → `README-EVALUATION.md` → `README-REMOTE-UBUNTU-ANTIGRAVITY.md` → `docs/FRAMEWORK_HANDOFF.md` → `docs/migration/CURRENT_BASELINE.md` → `REUSE_MAP.md` → `OPSRUN_SCOPE_DRAFT.md`；另读取 `SOURCE_INDEX.md` 的来源规则和相关路径条目（L1—45），没有扫描历史工作区。

原有 8 份文件就是上述 7 份指定文件加 `docs/migration/SOURCE_INDEX.md`。本轮新增且仅新增 `docs/execution/ROUND1_READINESS.md`、`docs/execution/TASK_CONTRACT_DRAFT.md`。原有 8 份文件写入前后逐项 SHA-256 比对，用于确认交接未被修改。

本轮 `Test-Path -LiteralPath` 确认 `opsrun`、`eval`、`experiments` 均不存在；根目录没有应用代码、依赖清单、Compose 文件或测试实现。交接里的 `eval/tasks`、`eval/fixtures`、`eval/oracles`、`eval/runner.py` 等仅是规划，不能视为可调用模块。依据：[框架交接 L25](../FRAMEWORK_HANDOFF.md:25)、[L34](../FRAMEWORK_HANDOFF.md:34)、[评测说明 L19](../../README-EVALUATION.md:19)。未探测远端项目目录，不推定它存在或不存在。

按索引定点检查以下文件存在性，均为 True：

- `D:\worlbuddy\Aloop\agentloop-lite\app\tools.py`
- `D:\worlbuddy\Aloop\agentloop-lite\app\executor.py`
- `D:\worlbuddy\docqa\docqa-lite\app\chunking.py`
- `D:\worlbuddy\docqa\docqa-lite\app\retrieval.py`

路径依据：[SOURCE_INDEX L40](../migration/SOURCE_INDEX.md:40)、[REUSE_MAP L10](../migration/REUSE_MAP.md:10)、[L23](../migration/REUSE_MAP.md:23)、[L24](../migration/REUSE_MAP.md:24)。本轮未重读、执行或导入旧源码，未重新验证其哈希或旧测试。能力判断只引用已接收审阅：旧 `tools.py:1` 为 Mock；旧 `executor.py:582` 的遗留运行失败收口不等于任意断点续跑（[基线 L29](../migration/CURRENT_BASELINE.md:29)）；旧引用编号校验不验证语义支持（[基线 L40](../migration/CURRENT_BASELINE.md:40)）。

当前方向采用 LangGraph 唯一调度，不能嵌套旧 executor 完整循环；工具参数校验、审批、有界重试、预算停止和未知结果收口是必要控制。它们尚未实现。[复用边界 L5](../migration/REUSE_MAP.md:5)、[评测范围 L7](../../README-EVALUATION.md:7)。

## 3. 最少只读远端核验

SSH 参数取自[远程交接 L25](../../README-REMOTE-UBUNTU-ANTIGRAVITY.md:25)，预期用户与主机取自 [L12](../../README-REMOTE-UBUNTU-ANTIGRAVITY.md:12)。执行命令如下，两次命令相同；时间由本机 `Get-Date` 记录：

```powershell
Get-Date -Format 'yyyy-MM-ddTHH:mm:sszzz'
ssh.exe -T -o ClearAllForwardings=yes -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=20 agentmemory-hub 'hostname; id -un; docker --version; docker compose version; docker version --format "client={{.Client.Version}} server={{.Server.Version}}"'
```

| 时间（+08:00） | 执行条件 | 结果 |
|---|---|---|
| 12:47:01 | 默认沙箱 | 本地工具退出码 1；`ssh: connect to host 100.114.0.81 port 22: Permission denied`，没有远端输出；不能据此判定远端 SSH 故障 |
| 12:49:37 | 经工具权限审批后原命令重试 | SSH 收到下列远端输出；命令最终退出码 1，最后的 daemon 查询失败 |

```text
siencloud-Jasper-Lake-Client-Platform
siencloud
Docker version 29.9.2, build a82e528
Docker Compose version v5.6.1
client=29.9.2 server=
permission denied while trying to connect to the docker API at unix:///var/run/docker.sock
```

首次核验判断（已由第 3.1 节更新）：hostname、用户名均与交接一致；严格主机校验保持开启。客户端与 Compose 版本来自此次实际输出；当时 `server=` 为空不能解释为服务端未安装或未启动，只能记“当前用户无权访问该 socket，服务端版本未获得”。首次未追加权限修复或替代入口探测。

首次核验没有读取容器列表、旧容器日志、完整 inspect、环境变量、凭据或 NAS 既有服务数据；没有发起模型对话、安装依赖、创建远端目录、传输代码、启动/停止容器或注入故障。SSH 网络审批不构成后续容器写授权。

### 3.1 用户完成 Docker 授权后的新会话复核

用户告知“已完成 Docker 授权，新 SSH 会话执行 docker ps 成功”，此为接收信息；以下结果来自本次独立实测，不推断用户采取了哪种授权方式。

按同一交接入口新建 SSH 连接，保持严格主机校验和关闭转发。默认沙箱首次执行仍报 `ssh: connect to host 100.114.0.81 port 22: Permission denied`、退出码 1，未产生远端输出；经工具网络权限审批后原命令重试成功，退出码 0。该沙箱网络限制与远端 Docker 权限是两层不同问题。

```powershell
ssh.exe -T -o ClearAllForwardings=yes -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=20 agentmemory-hub 'date -u +%Y-%m-%dT%H:%M:%SZ; hostname; id -un; docker version; docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}"'
```

远端时间为 `2026-12-02T05:12:38Z`，换算 Asia/Hong_Kong 为 **2026-12-02 13:12:38 +08:00**。必要输出摘要如下：

| 核验项 | 本次输出 | 判定 |
|---|---|---|
| hostname | `siencloud-Jasper-Lake-Client-Platform` | 与远程交接 L13 一致 |
| id -un | `siencloud` | 与远程交接 L12 一致 |
| docker version 客户端 | Docker Engine - Community 29.9.2；API 1.56；linux/amd64 | 可执行 |
| docker version 服务端 | Docker Engine - Community 29.9.2；API 1.56；linux/amd64 | 已取得服务端信息 |
| docker ps | 成功返回 3 个运行容器；无权限错误 | daemon 列表访问成功 |

`docker ps` 仅请求名称、镜像和状态字段；本次可见名称/状态为 `agentmemory-agentmemory-1`（Up 2 days，healthy）、`big-bear-firefox`（Up 2 days）、`dsh-harness`（Up 2 days）。它们是既有容器，均未修改、停止或删除；列表状态不作为这些应用的业务验收，也不作为 OpsRun 测试栈证据。

据此将 **Docker daemon 访问权限标记 PASS**，解除首次记录的访问权限阻塞。本次未读取容器日志、inspect、环境变量、凭据或服务业务数据；未执行任何容器写操作、部署、故障注入或评测，只更新本文。其他交接和任务契约文件未修改。

## 4. 前置满足项与未决门槛

| 状态 | 项目 | 下一步所需证据或确认 |
|---|---|---|
| 已满足 | 工作区和交接入口；单一故障与健康对照；同仓最小评测；框架边界 | 本文与任务契约交总管核对 |
| 已满足（限入口） | SSH 身份、Docker 客户端、Compose CLI | Compose 来自首次核验；不扩张成测试栈就绪 |
| PASS（访问权限） | 新 SSH 会话中当前账户取得 Docker 服务端信息，docker ps 成功 | 第 3.1 节实测；首次访问拒绝阻塞已解除，不代表 OpsRun 测试栈或评测通过 |
| 待确认 | 新隔离栈位置、资源归属、目录/项目名、网络/端口、资源额度及镜像 digest | 明确登记新资源白名单；NAS 既有服务没有修改授权 |
| 待确认 | 夹具准备/注入/重置权限与 Agent 唯一启动动作范围 | 两种执行身份分离，修复逐次绑定目标和参数审批 |
| 待确认 | 两任务断言、采样阈值、runbook 版本和金标隔离 | 冻结草案后先验夹具与独立检查，不先接模型 |
| 待确认 | 模型接口、型号、数据发送范围、时间/调用/token/费用上限 | 模型列表历史可用不代表接口或计费已接通；缺上限不运行真实模型 |
| 待确认 | LangGraph 版本、持久化与动作回执方案、代码版本标识方式 | 实施阶段验证；当前目录无 Git，不伪填提交 SHA |

下一轮最小任务建议：Docker 访问门槛已通过，先核对两份文档，确认新隔离资源及夹具写范围，冻结任务断言和预算；再只实现并验收一个开发故障和健康对照的准备、独立前后置检查与重置，包含假成功反例。模型与 LangGraph 接入在夹具门槛之后。上述是后续建议，不是本轮授权或已完成内容；现有 agentmemory、Firefox、dsh-harness 容器均不属于可修改资源。

本轮完成两份文档即停止，交回总管，不自动进入开发、部署或权限修复。
