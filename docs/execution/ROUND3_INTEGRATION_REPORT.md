# Round 3：Ubuntu NAS 真实夹具集成验证

日期：2026-12-02（Asia/Hong_Kong）。执行窗口约 13:45—13:52。结论：**离线 18 项通过；真实 Compose 校验、镜像构建通过；健康对照准备失败；故障流程未运行；本轮容器与网络清理通过。** 不是 Agent 评测，也没有模型调用。

## 1. 授权、登记与证据位置

依据用户本次明确批准的 ROUND2_FIXTURE_HANDOFF 第四节：在 `/home/siencloud/opsrun-fixture-r2-v01` 创建新目录，上传必要夹具/验收源码，使用登记 project、网络、两个容器、loopback 18765 和原 CPU/内存/PID 配额；允许指定基础镜像拉取、build/prepare/inject_fault/verify/reset/cleanup，保留镜像与构建缓存；禁止修改既有 NAS 服务、全机 prune、Docker 权限修改和模型调用；冲突、未知写结果或超范围时停止受影响操作。

- 远端登记：`/home/siencloud/opsrun-fixture-r2-v01/.runs/registration.json`，包含 approved=true、主机/账户、实测 daemon ID、源码 hash、动作白名单、用户授权来源、配额及排除项。
- 本地登记副本：[registration.json](D:/Agentswork/Codex/OpsRun/.runs/integration-r3/remote-evidence/registration.json)。
- 原始命令、输出、退出码及采集时间：[本地原始证据目录](D:/Agentswork/Codex/OpsRun/.runs/integration-r3)，其中 `01`—`12` JSON 为执行记录；[远端证据副本](D:/Agentswork/Codex/OpsRun/.runs/integration-r3/remote-evidence) 含 12 份登记/状态/命令/诊断记录。目录受现有 `.gitignore` 的 `.runs/` 规则忽略；没有初始化 Git。
- 远端也保留项目目录及 `.runs/`，没有将状态/登记挂载到服务。只传输 eval 下 16 个白名单源码/配置文件，没有传 tests、凭据、旧数据库、虚拟环境或其他工作区文件。
- 操作控制脚本：[remote_session.py](D:/Agentswork/Codex/OpsRun/.runs/integration-r3/remote_session.py)，仅用于这次已授权运行与证据采集；未改 eval 夹具源码或原项目。

## 2. 前置检查与 Compose 校验

| 检查 | 实测结果 |
|---|---|
| 主机/账户 | `siencloud-Jasper-Lake-Client-Platform` / `siencloud`，匹配 |
| daemon ID | `221fbb7e-ce47-43f3-af6f-862d133dd9ca`；固定使用 `unix:///var/run/docker.sock` |
| Docker / Compose / 宿主 Python | Client/Server 29.9.2；Compose 5.6.1；Python 3.12.3 |
| 磁盘 | home 与 DockerRootDir `/var/lib/docker` 同在 `/dev/sdb2`；开始可用 64,093,508 KiB，超过本次 2 GiB 最低检查值；结束可用 63,770,756 KiB。差值不归因于本项目独占使用 |
| 冲突 | 新目录初始不存在；18765 无 listener；两个精确容器名、精确网络名及 project 标签对应容器/网络/卷均无冲突 |
| Compose | 真实 `docker compose ... config --format json` 退出 0；输出保存为 [05-compose-config.json](D:/Agentswork/Codex/OpsRun/.runs/integration-r3/remote-evidence/05-compose-config.json)。校验通过不等于实际端口可达 |
| 基础镜像 | 指定 `python:3.12.8-slim-bookworm` pull 退出 0；RepoDigest=`python@sha256:2199a62885a12290dc9c5be3ca0681d367576ab7bf037da120e564723292a2f0` |

初次默认沙箱 SSH 报本地网络 Permission denied；按已授权连接申请工具网络权限后成功，未改变 SSH 主机校验或 Docker 权限。没有自动审批拒绝。

### 源码传输完整性：跨平台整包 hash 差异

上传后控制脚本发现远端整包 hash 与本地不等，返回 1，在任何镜像构建前停止。随后只读审查确认 **16/16 个文件 SHA-256 和字节长度相符**，不是传输损坏，也没有改 eval 源码。

原因定位于 [docker_client.py L17—23](D:/Agentswork/Codex/OpsRun/eval/fixtures/docker_client.py:17)：`sorted(Path.rglob(...))` 依赖路径类型的大小写排序；WindowsPath 与 PosixPath 顺序不同。在本地按 POSIX 相对路径字符串排序重新计算，精确重现 Linux 值。

- Windows 初审 bundle：`de13b08804a76034a40842ad726516e2e1ff4135fb81cb86aa52a5a8188c8f7a`
- Linux 实测 bundle：`ec4d8eee8aa86d4ce8a5f5219f83c0b4d763baccf6038fa169afdff2a5788592`
- 在 state 初始化前，将登记填写为经逐文件审查的 Linux 实测值，并保留 Windows 值、逐文件清单和排序解释；没有绕过 identity 校验。依据用户“按实测填写 ID/hash”的授权。
- 完整审查记录：[hash-integrity-review.json](D:/Agentswork/Codex/OpsRun/.runs/integration-r3/remote-evidence/hash-integrity-review.json)。这仍是应修复的跨平台可复现性缺口；本轮没有修改算法。

## 3. 离线测试（与真实集成分开）

本轮在 Windows 工作区复跑 `python -B -m unittest discover -s tests -v`：**18 tests，OK，0.215s**。复跑 bundle-hash 与第二轮 Windows 交付一致。Docker/HTTP 在这些测试中使用替身，0.215 秒不是容器采样时延。未把重复运行计为新增测试或真实任务成绩。

## 4. 健康对照：实际执行与失败

run_id：`5600c6df9240476a9dfea4f33d8bd1d1`。每条 CLI 命令均带 `--registration .runs/registration.json --state .runs/healthy.json`，完整参数与 stdout/stderr/退出码保存在原始证据中。

| 操作 | 退出码 | 实际结果 |
|---|---:|---|
| init | 0 | 创建独立 state 与新合成 marker |
| build | 0 | 两服务镜像构建完成并记录实际 image ID |
| prepare | **1** | 网络、两个容器创建/启动均有 returned 回执；独立健康检查未通过，报 `RuntimeError: prepare independent check failed` |
| verify --phase healthy | 未运行 | prepare 已失败，未推进正常流程 |
| reset | 未运行 | state 已 quarantined；未绕过其禁止复用条件 |
| cleanup | **0** | 完整身份复验后逐 ID 停止、删除两个本轮容器及网络；state=cleaned，保留 primary_error 与 quarantined=true，cleanup_error=null |

### 失败证据

[10-healthy-diagnostics.json](D:/Agentswork/Codex/OpsRun/.runs/integration-r3/remote-evidence/10-healthy-diagnostics.json) 保存失败前 state、13 个真实健康采样、所需容器字段及本轮日志：

- 两个容器都为 running=true；每次宿主 `http://127.0.0.1:18765/value` 探测均连接拒绝（`Errno 111 Connection refused`），30 秒观察窗口内没有成功样本。
- 13 个样本均 matches=false，未出现可核对的业务 marker。API/dependency 的限量日志均为空；不能由此认定应用内依赖请求已成功或已失败。
- 实际 HostConfig：两容器 CPU NanoCpus=250000000、Memory=134217728、PidsLimit=64、ReadonlyRootfs=true；API 配置了 HostIp=127.0.0.1 / HostPort=18765，dependency 无端口映射。
- 实际网络为 internal=true、driver=bridge，成员只有本轮两个容器。HostConfig 有绑定定义不能证明 daemon 已建立可用宿主发布路径。
- prepare 真实持续约 32.01 秒，仍在 60 秒操作预算内；Oracle 按窗口有界失败，没有无限重试。

**已确认现象是宿主 loopback 业务入口不可达，根因尚未确认。** 后续应核对 internal bridge 与该 daemon 的端口发布行为，以及容器内监听/实际 NetworkSettings.Ports；本轮没有为定位而执行额外容器命令、修改网络/防火墙/绑定配置、重新部署或重复该轮。不能直接把假设写成“Docker 网络问题已修复”。

## 5. 故障流程：未执行

健康基线没有成立，因此没有创建 fault state、没有第二轮构建、没有 stop dependency 注入故障，也没有故障 verify/reset/recovered 验收。故障流程记为 **NOT RUN：healthy baseline failed**，不是失败用例已验证，也不是修复通过。本轮没有为了报告制造额外故障。

## 6. 清理、保留资源与既有服务

[final-audit.json](D:/Agentswork/Codex/OpsRun/.runs/integration-r3/remote-evidence/final-audit.json) 确认：project 标签容器/网络为空，精确两个容器名为空，18765 无 listener。未执行全机 prune、image rm、compose down 或 Docker 权限修改。

以下本轮资源已删除，完整 ID 留在 state/诊断文件中：

| 资源 | 本轮实际 ID |
|---|---|
| api 容器 | `fae54fe9d46c4509ae1ffc49d95a9a309a82a3bc61b88d83355958dc4d59461a` |
| dependency 容器 | `6d09fab3f7973c0b3be19e2f0eff3c0d80f1067663b816afee9d0a50639e2711` |
| isolated 网络 | `6639442b6c802a3e77d63653b56db7daaa7c895ce04aac1ef3ecbdb49d6222a7` |

按提案保留：

- `opsrun-r2-api:5600c6df9240476a9dfea4f33d8bd1d1` → `sha256:92d519eefa6abf3322c365bd823d3166a5713eff75c575176e5a8bd7b703ea1b`
- `opsrun-r2-dependency:5600c6df9240476a9dfea4f33d8bd1d1` → `sha256:6e221667f912a91cbfdd8ef3dfecdd56daa98e3519e3c7cbb57597f4979ff337`
- 指定基础镜像、构建缓存、项目源码、登记和运行证据。未对共享缓存逐项枚举或清理。

受保护的 `agentmemory-agentmemory-1`、`big-bear-firefox`、`dsh-harness`：执行前后逐项比对容器 ID、镜像 content ID、running、StartedAt、RestartCount，全部一致且仍运行。仅读取这些必要元数据，未读其业务日志/Env/凭据，未向它们发送写操作。字段一致不冒充三项服务完整业务验收或全机变更审计。

## 7. 交回审阅与下一步

本次授权已使用到一轮健康准备失败及受限清理；没有自动进行修复后重试或开启新一轮。本轮实际调用的 pull/build/create/start/stop/rm 只涉及指定基础镜像与本轮登记资源，命令记录可核验。

下一轮先定位并修正 loopback 入口不可达，以及将 bundle_hash 改为跨平台固定排序；重新审阅变更/登记后再决定重跑健康与故障各一轮。模型接口、预算、LangGraph 和业务 Agent 继续后置。本轮到报告与证据交付停止。
