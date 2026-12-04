# Round 2：本地夹具与独立验收器交接

日期：2026-12-02，Asia/Hong_Kong。状态：**本地实现完成，18 项离线测试通过；真实容器集成未运行，远端运行待批准。** 这是夹具与环境检查能力交付，不是 Agent 任务成功率、部署或模型评测成果。

已依次读取 AGENTS、评测说明、远程交接、FRAMEWORK_HANDOFF、ROUND1_READINESS、TASK_CONTRACT_DRAFT。接收 Docker daemon 访问 PASS，不重新连 SSH、不修权限。本轮未调用 Docker daemon、NAS、模型或 agy；未创建远端目录、上传代码或操作既有服务，未安装依赖、初始化 Git、提交或推送。旧 executor 未迁入，LangGraph/检索/审批 Agent 未接入。

## 1. 新增文件与职责

| 文件 | 职责与核对入口 |
|---|---|
| [api.py](../../eval/fixtures/stack/api.py:12) | 标准库 HTTP API，每次 `/value` 实际调用 dependency；无预期 marker 配置、无成功兜底/缓存；连接错误产生时间日志并返回 503 |
| [dependency.py](../../eval/fixtures/stack/dependency.py:8) | 无持久化合成 HTTP 服务，从本轮环境变量取 marker 返回，未提供业务写入口 |
| [Dockerfile.api](../../eval/fixtures/stack/Dockerfile.api)、[Dockerfile.dependency](../../eval/fixtures/stack/Dockerfile.dependency) | 明确基础 tag、非 root、前台单进程；没有 latest 或伪造 digest |
| [requirements.txt](../../eval/fixtures/stack/requirements.txt)、[.dockerignore](../../eval/fixtures/stack/.dockerignore) | 运行仅标准库，不运行 pip；build context 只容许两服务源码和 Dockerfile |
| [compose.yaml](../../eval/fixtures/stack/compose.yaml:21) | 两服务、独立 project/网络/标签、loopback API 端口、只读根目录及 CPU/内存/PID 限制 |
| [registration.example.json](../../eval/fixtures/registration.example.json) | 未批准的资源登记模板；默认不可执行，daemon ID/代码 hash 待登记；实际批准文件必须存于 `eval/` 之外 |
| [docker_client.py](../../eval/fixtures/docker_client.py:34) | 固定 Linux 本地 socket，shell-free 有界 Docker CLI；只取登记资源必要字段；主机/账户/daemon/代码校验、标签与完整 ID 固化和复验 |
| [lifecycle.py](../../eval/fixtures/lifecycle.py:46) | build/prepare/inject_fault/reset/cleanup；写前检查、持久 intent/receipt、失败隔离；不盲重放；主错误与清理错误分开 |
| [cli.py](../../eval/fixtures/cli.py:34) | 窄入口、JSON 输出、独占 state lock、原子状态保存；init/bundle-hash 不接 Docker |
| [fixture.py](../../eval/oracles/fixture.py:63)、[http_probe.py](../../eval/oracles/http_probe.py) | 独立重新读取状态并请求业务接口；严格 schema/marker/503/本阶段连接错误日志，固定稳定性阈值；HTTP 子进程可强制超时 |
| `eval/__init__.py`、`eval/fixtures/__init__.py`、`eval/oracles/__init__.py` | 模块入口，不含 Agent 或模型初始化 |
| [test_fixture.py](../../tests/test_fixture.py:82) | 注入 Docker/HTTP 客户端、合成日志和虚拟时钟的离线测试，含真实适配器校验函数的合成对象测试 |
| [.gitignore](../../.gitignore) | 忽略运行状态、pycache 和工作区隔离环境；不初始化仓库 |

仅更新 [TASK_CONTRACT_DRAFT.md](TASK_CONTRACT_DRAFT.md) 至 v0.1，明确夹具固定默认值、远端待批项与后续 Agent 契约。ROUND1、根交接、迁移资料和旧项目均未改写；FRAMEWORK_HANDOFF 中“实现目录不存在”属于当时快照，以本文说明本轮新增代码，不修改其历史记录。

## 2. 实现边界与默认值

API 成功结构：`{"source":"api","dependency":{"source":"dependency","marker":"<本轮32位hex>"}}`。marker 每次 `init` 重新生成，仅注入 dependency，API 实际请求并转发；验收器从私有 fixture state 知道预期值。故障为仅 dependency 停止，API 容器仍运行，响应 `503 {"error":"dependency_unavailable"}`，本阶段日志含 `dependency_connection_error`。恢复同时要求实际依赖运行与正确业务数据，模型自报字段不参与判定。

固定实现默认值见 [oracle 常量](../../eval/oracles/fixture.py:11)、[生命周期预算](../../eval/fixtures/lifecycle.py:11)：连续 3 次，间隔 2 秒，每请求 2 秒，每阶段 30 秒，prepare/reset 各 60 秒。额外固定每阶段最多 15 个样本，日志最多 100 行/32 KiB，API 上游请求 1 秒，build 独立最多 300 秒，cleanup 独立最多 60 秒。Docker 每次调用不超过剩余操作时间；HTTP 用子进程总超时防止慢响应持续占用。没有自动写重试。**这些都是技术默认值，不是容器性能或成功成绩。**

健康、故障和 recovered 检查各自重新查询 Docker 资源及固定 loopback 业务 URL，不消费 Agent 工具缓存、自报或模型推理。故障还读取本阶段新产生的登记 API 日志，不从旧故障日志推断本次注入成功。读取可能失败时返回样本错误，有界停止，不猜成功。

登记不是名称前缀：真实执行需 `approved=true`、精确主机/账户、daemon ID、sandbox、project、网络、端口、允许动作及 eval bundle hash。首次创建检查空间和镜像身份并拒绝收养同名资源，随后 pin 容器/网络完整 ID、镜像 content ID、project/owner/sandbox/run/service 标签；写前复验整个已登记 inventory 和网络成员，无额外资源方可 dispatch。初次创建尚无实际 ID，授权对象是审批的创建定义；实际 ID 在任何启动动作前固化并核对。

intent 先落盘再 dispatch；响应丢失、进程中断或结果未知时不自动重放。CLI 残留 lock 或 `mutating` 状态要求人工核对，不能靠删除状态文件“恢复”。单 state 的 lock 只用于防止意外并发，不是 daemon 全局锁；运行提案要求单操作员、单栈、无并发部署。不承诺 checkpoint、幂等键、缓存或本地文件能保证 Docker 副作用恰好一次。

reset 健康失败或超时会记录 `reset_failed`、`quarantined=true` 和独立 `cleanup_error`，保留原 `primary_error`；prepare/inject/reset 无法继续复用。完整已登记资源可另显式 cleanup，部分创建/删除导致 ID 不全时拒绝自动清理，交人工按该轮回执核对。`run_with_reset` helper 保留两个错误，尚无完整 runner；CLI 不会在单次失败后自动推进后续阶段。

## 3. 本轮实际执行与结果

工作目录均为 `D:\Agentswork\Codex\OpsRun`，Python **3.11.9**。全部为本地命令，无远端命令执行。

| 实际命令/检查 | 结果与边界 |
|---|---|
| `python --version` | Python 3.11.9 |
| `python -B -m unittest discover -s tests -v` | 最终 **18 tests，OK，0.206s**；此前 16 项初测和扩展后 18 项也通过，未将重复运行算成新题量 |
| `python -B -m eval.fixtures.cli --help` | 退出 0，CLI 参数可加载，不读取 Docker 或配置凭据 |
| `python -B -m eval.fixtures.cli bundle-hash` | 退出 0；最终 eval bundle SHA-256：`de13b08804a76034a40842ad726516e2e1ff4135fb81cb86aa52a5a8188c8f7a`；按路径排序，逐项相对路径+NUL+原始字节+NUL；排除 pycache/pyc；不等于 Git commit 或镜像 digest |
| Python `ast.parse` 检查 `eval/**/*.py` 与 `tests/**/*.py` | 11 个 Python 文件可解析；不导入旧项目或配置，不生成 pycache |
| 已安装的 PyYAML 6.0.4 `safe_load` Compose + 断言 | 两服务、loopback API、dependency 无宿主端口、internal 网络、标签、每服务 CPU/内存/PID、只读根和无危险挂载等静态检查通过；未新增安装 PyYAML，运行/标准库测试不依赖它 |
| `Get-Command docker -ErrorAction SilentlyContinue` | 未发现本地 docker 可执行文件；该查询无输出且组合命令最终状态为 1，不是前面 unittest/CLI 失败；没有尝试安装 Docker |

静态检查实际通过 PowerShell here-string 管道送给 `python -`：AST 使用 `ast.parse(path.read_text(...))`，YAML 使用 `yaml.safe_load` 后核对 `services={api,dependency}`、API ports 为 `127.0.0.1:18765:8080`、dependency 无 ports、网络 internal，以及各服务 `cpus=0.25/mem_limit=128m/pids_limit=64/read_only/cap_drop=[ALL]`、无 volumes/privileged/host network。它只证明 YAML 解析与这些字段符合预期，**不是 Docker Compose schema 验证**。

最终交付检查：两份本轮交付文档的 58 个本地链接及源码行号边界有效；8 份原始入口/迁移文件 SHA-256 与接收基线一致；本文记录的 eval bundle hash 与当前文件一致；没有创建 `.git` 或 `opsrun/`。

### 离线覆盖

| 关键行为 | 对应测试证据 |
|---|---|
| 健康连续 3 次；dependency 停止→503→恢复 | [test_fixture.py L103](../../tests/test_fixture.py:103)、[L110](../../tests/test_fixture.py:110) |
| 200 但 marker 错；模型称成功但实际依赖停止 | [L120](../../tests/test_fixture.py:120)、[L125](../../tests/test_fixture.py:125) |
| 资源身份不匹配，dispatch 前拒绝；实际 validator 拒绝错标签和替换 ID | [L131](../../tests/test_fixture.py:131)、[L274](../../tests/test_fixture.py:274) |
| 请求超时有界；子进程强制总超时参数 | [L138](../../tests/test_fixture.py:138)、[L256](../../tests/test_fixture.py:256) |
| reset 失败隔离，禁止复用，主错误不被清理错误覆盖 | [L153](../../tests/test_fixture.py:153)、[L220](../../tests/test_fixture.py:220) |
| 错 schema、无本阶段错误日志、连续成功被打断 | [L170](../../tests/test_fixture.py:170)、[L178](../../tests/test_fixture.py:178) |
| 未批准/登记改变/未完成 intent 拒绝；完整离线生命周期 | [L189](../../tests/test_fixture.py:189)、[L195](../../tests/test_fixture.py:195)、[L209](../../tests/test_fixture.py:209) |
| API 每请求真实调用客户端并转发不同 marker；连接失败产生日志/503；Docker 命令无 shell 且有 deadline | [L233](../../tests/test_fixture.py:233)、[L248](../../tests/test_fixture.py:248)、[L262](../../tests/test_fixture.py:262) |

以上 Docker、网络和 HTTP 都是合成替身/注入函数。测试里“实际 validator”指真实 Python 校验函数接收合成资源对象，不是实际容器。“0.206s”依赖虚拟采样时钟，不是实际 3 次探测耗时。18/18 仅表示离线逻辑检查通过，不是 18 个真实任务或 Agent 成功率。

### 未运行项

未运行 `docker compose config/create`、镜像拉取/build、真实服务 HTTP、真实日志/网络/标签检查、配额执行检查、真实 stop/start/reset/cleanup、故障注入、冷启动预算测量或远端资源冲突检查。Python 3.12.8 容器兼容性、基础 tag 拉取与 digest 未核实；本地没有 docker，所以未运行 Compose 自身的 schema 校验。没有真实模型、runbook 检索、LangGraph、审批或完整任务评测成绩。

## 4. 具体远端资源与写操作提案（未批准、未执行）

| 项目 | 提案 |
|---|---|
| 主机/用户 | 已核验的 `siencloud-Jasper-Lake-Client-Platform` / `siencloud`；使用现有合法 Docker 权限，不 sudo 或改权限 |
| 新项目目录 | `/home/siencloud/opsrun-fixture-r2-v01`，须单独批准创建及传输范围；代码保留项目相对路径 |
| 私有登记/状态 | 项目内 `.runs/registration.json`、`.runs/healthy.json`、`.runs/fault.json` 和逐命令 JSON 报告；不挂载到服务或未来 Agent |
| sandbox/project | `opsrun-r2-dev-v01` / `opsrun-r2-fixture-v01`，不收养既有资源 |
| 标签 | `com.docker.compose.project=opsrun-r2-fixture-v01`，`io.opsrun.owner=fixture-v0.1`、`io.opsrun.sandbox=opsrun-r2-dev-v01`、`io.opsrun.run=<本轮UUID>`；容器另有 `io.opsrun.service` 与 Compose service 标签 |
| 容器 | 精确名称 `opsrun-r2-fixture-v01-api`、`opsrun-r2-fixture-v01-dependency`；创建后操作只用已记录完整 ID |
| 网络 | 单独 `opsrun-r2-fixture-v01-isolated` internal bridge；不固定 subnet，由 daemon 分配，验收时核对实际网络 ID/成员；无 host network 或宿主挂载 |
| 端口 | API `127.0.0.1:18765 → 8080`；dependency 8081 仅栈内可达；先只读检查冲突，冲突即停止，不自动选择别处 |
| 资源额度 | 每容器 CPU 0.25、内存 128 MiB、PID 64；两容器配置总计 CPU 0.5 / 256 MiB，不含 Docker/build 开销；日志各最多一个 1 MiB 文件 |
| 镜像 | 基础 `python:3.12.8-slim-bookworm`（tag/digest 待核实）；本轮构建 `opsrun-r2-api:<run_id>`、`opsrun-r2-dependency:<run_id>`，记录真实 content ID，不用 latest |
| 预计写动作 | build 两镜像及相关缓存；prepare 创建两停止容器和一个网络，再启动 dependency/API；故障仅 stop dependency；reset 仅 start 必要停止目标；cleanup 停止运行的两登记容器，再逐 ID rm 两容器和网络 |
| 保留资源 | 默认保留两构建镜像、共享基础镜像及 build 缓存，不执行任何 image rm/prune；磁盘使用与额外清理须另批。状态/证据保留供审阅 |
| 明确排除 | agentmemory、Firefox、dsh-harness 的容器、网络、卷、镜像和服务数据；不借用，不 stop/rm/restart，不全机 prune，不 compose down |

### 下一轮才可使用的精确命令

以下为 Ubuntu **待审批方案**，本轮一条也没有执行。前提是总管先批准目录、传输清单、资源和允许动作，并确认端口/配额。源代码传输不在本轮执行范围；不得照抄登记模板的未批准值执行。

在代码已按审批传入新目录后，先只读登记：

```sh
cd /home/siencloud/opsrun-fixture-r2-v01
hostname
id -un
docker --host unix:///var/run/docker.sock info --format '{{.ID}}'
ss -ltn 'sport = :18765'
python3 -B -m eval.fixtures.cli bundle-hash
OPSRUN_RUN=00000000000000000000000000000000 OPSRUN_MARKER=00000000000000000000000000000000 docker --host unix:///var/run/docker.sock compose --project-name opsrun-r2-fixture-v01 --file eval/fixtures/stack/compose.yaml config --quiet
```

`ss` 如显示占用即停止方案。代码 hash 应与本地审阅版本匹配；若传输改变字节或改代码则重新审阅，不能静默接受新 hash。Compose config 为静态读检查，不创建资源；只通过 PyYAML 不足以跳过它。

由操作员按单独授权在 `.runs/registration.json` 填入该主机实测 daemon ID、完整 bundle hash、核准动作，并确认 `approved=true`；模板中的 false/PENDING 不能自动替换成“已授权”。登记文件在 `eval/` 之外，避免改变 bundle hash；后续修改登记会使既有 state 失效。允许动作名单仅 `build,prepare,inject_fault,reset,cleanup`，不是 Agent 工具权限。

健康对照单独一轮：

```sh
python3 -B -m eval.fixtures.cli init --registration .runs/registration.json --state .runs/healthy.json
python3 -B -m eval.fixtures.cli build --registration .runs/registration.json --state .runs/healthy.json
python3 -B -m eval.fixtures.cli prepare --registration .runs/registration.json --state .runs/healthy.json
python3 -B -m eval.fixtures.cli verify --phase healthy --registration .runs/registration.json --state .runs/healthy.json
python3 -B -m eval.fixtures.cli reset --registration .runs/registration.json --state .runs/healthy.json
python3 -B -m eval.fixtures.cli cleanup --registration .runs/registration.json --state .runs/healthy.json
```

确认上轮 cleanup 成功后，主故障独立一轮，生成新 marker，使用相同服务代码：

```sh
python3 -B -m eval.fixtures.cli init --registration .runs/registration.json --state .runs/fault.json
python3 -B -m eval.fixtures.cli build --registration .runs/registration.json --state .runs/fault.json
python3 -B -m eval.fixtures.cli prepare --registration .runs/registration.json --state .runs/fault.json
python3 -B -m eval.fixtures.cli inject-fault --registration .runs/registration.json --state .runs/fault.json
python3 -B -m eval.fixtures.cli verify --phase fault --registration .runs/registration.json --state .runs/fault.json
python3 -B -m eval.fixtures.cli reset --registration .runs/registration.json --state .runs/fault.json
python3 -B -m eval.fixtures.cli verify --phase recovered --registration .runs/registration.json --state .runs/fault.json
python3 -B -m eval.fixtures.cli cleanup --registration .runs/registration.json --state .runs/fault.json
```

逐条检查退出码，只有前一步成功才继续正常流程；分别保存 stdout JSON、退出码和 state，不能用管道最后一步状态掩盖失败。任何失败先保留主要错误，再在 `finally` 语义下考虑受限 reset/cleanup：未知写结果、残留 lock/intent、quarantined 或资源身份不全时禁止重放和继续下一轮，按 state 与实际资源人工对账。只有完整登记资源可执行上述 cleanup；cleanup 自身失败单列，不覆盖主错误。没有提供全机/通配清理命令。

## 5. 已知限制与下一轮验收门槛

1. **真实执行尚缺证据**：Docker socket 已有 PASS 不等于本 Compose 定义可运行。下一轮先批准资源/目录/数据传输并登记 daemon ID、镜像与代码，执行 Compose config；再按上面两轮命令留存真实结果和至少一个失败分析。镜像拉取/build 可能触及网络且超预算，失败应隔离，不无限重试或放宽预算。
2. **恢复和清理保守**：单实例、单操作员；不支持多进程抢占、任意节点无缝续跑、自动接管未知创建物或部分清理恢复。中断/清理失败可能留下容器、网络或构建镜像，必须保留隔离并人工核对，不能删除 state 重新部署。网络/服务身份检查与 dispatch 存在不可原子化的外部竞争窗口，不能宣称恰好一次。
3. **安全边界有限**：登记文件和私有 state 由操作员保护，不能授予未来模型文件访问或 Docker socket；本轮没有实现真正的审批系统、容器沙箱攻击防护或全机越权审计。当前检查限登记 project，不读取 NAS 既有业务数据。
4. **阶段分数有限**：本轮只判断环境是否符合健康/故障/恢复断言。完整证据链、检索指标、语义诊断评分、审批动作次数及保留任务均未实现；不能沿用本轮离线通过率作为 Agent 成绩。模型接口/数据范围/费用和 LangGraph 版本仍待后续确认，不阻塞此次交付。

下一轮真实容器验收至少确认：健康数据匹配本轮 marker；仅 dependency 停止且 API 持续运行/503/有本阶段日志；reset 后连续稳定业务恢复；错误标记不能通过；完整 ID/标签冲突拒绝写；超时和失败不越过预算；reset 失败后 quarantine；cleanup 仅删除该轮两容器及网络。现有 NAS 服务不纳入任何故障或清理对象。

本轮完成到此，交回总管审阅，不自动部署、注入故障或接入 Agent。

## 6. 后续状态（2026-12-02）

用户已明确批准第 4 节资源与一轮真实夹具集成；原文“未批准/未执行”为第二轮历史状态。本次实际结果见 [ROUND3_INTEGRATION_REPORT.md](ROUND3_INTEGRATION_REPORT.md)：Compose 校验、pull/build 通过，健康 prepare 因宿主 loopback 连接拒绝失败，故障流程未执行，本轮两容器与网络已清理。原 18 项离线测试与真实集成结论分开保留；原 eval 源码未修改。
