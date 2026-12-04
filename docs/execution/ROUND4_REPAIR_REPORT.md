# Round 4：跨平台哈希与 loopback 修复

日期：2026-12-02（Asia/Hong_Kong）。结论：**两处问题修复并完成真实容器集成；Windows 离线 19 项测试通过；健康对照、故障、恢复、清理均通过。未接入 Agent、模型或 LangGraph，不是 Agent 成功率。**

## 1. 根因已实际复现

以旧配置在原登记项目重新建立一次测试栈：prepare 如第三轮一样失败。API 容器内请求 `127.0.0.1:8080/value` 返回 200 和正确依赖 marker；宿主请求 `127.0.0.1:18765/value` 拒绝连接。实际 `HostConfig.PortBindings` 有 loopback 绑定，但 `NetworkSettings.Ports` 为 `{"8080/tcp": null}`。

因此本次失败不是 API 没监听或依赖服务不可用，而是当前 Docker 环境未为 internal-only bridge 建立请求的宿主端口发布路径。上游亦有相同现象记录：[Moby discussion 53256](https://github.com/moby/moby/discussions/53256)、[issue 53960](https://github.com/moby/moby/issues/53960)；这些是问题报告，不据此宣称所有 Docker 版本均有相同行为。

原配置复现后按登记完整 ID 清理，未在失败 state 上继续注入故障。[复现证据](../../.runs/integration-r4/remote-evidence/network-reproduction.json)。

## 2. 实际代码变更

| 文件 | 改动 |
|---|---|
| `eval/fixtures/docker_client.py` | 先收集文件，再按大小写敏感的 POSIX 相对路径字符串排序；显式 UTF-8 编码路径、保留原始字节及 NUL 分隔；增加可选 root 参数以便独立回归验证 |
| `eval/fixtures/stack/compose.yaml` | 同一专用 bridge 的 internal 改为 false；保留两容器、原 project/网络名、loopback 18765、资源限制、非 root/只读根等配置 |
| `tests/test_fixture.py` | 增加混合大小写路径、不同换行、二进制字节与 pycache 排除的固定顺序哈希回归测试 |

**网络边界有明确变化：**这是专用项目 bridge，API 仍仅发布到宿主 `127.0.0.1:18765`，dependency 没有宿主发布端口；不使用 host network、不改 daemon/防火墙。但 `internal=false` 不保证容器禁止出站联网，不能继续将此配置描述为完全禁外连。网络名保留 isolated 是为兼容既有登记，不代表额外安全保证。如以后要求强制禁外连，应另设计网络和探测入口，不能偷偷恢复本次不工作的组合。

## 3. 哈希一致性

旧差异来自 `sorted(WindowsPath)` 与 `sorted(PosixPath)` 对大小写的处理不同，逐文件内容原本一致。修复后 16 个 eval 文件在 Windows 与 Ubuntu 计算得同一 bundle：

```text
bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c
```

[跨平台实测](../../.runs/integration-r4/remote-evidence/canonical-hash.json)。旧 registration、旧源码与原轮次证据保留；新两轮使用 `.runs/r4/registration-fixed.json`，完成后同步为远端 `.runs/registration.json`。不能复用旧 state，它们绑定旧 registration/hash；以后使用新 state 路径和 init。

## 4. 验证结果

Windows 命令：`python -B -m unittest discover -s tests -v`，Python 3.11.9，19 tests，OK（最终暂存修复版本约 0.230 秒；虚拟时钟，不是容器耗时）。旧 18 项保留，加一项哈希回归。未把测试次数计为任务量。

真实 Docker Compose config 成功；规范化 JSON 会省略 `internal=false`，控制脚本用缺省 false 解释并验证 loopback 绑定和 dependency 无 ports，未将字段省略误判为配置错误。健康与故障各使用全新 init/run_id/marker。

| 真实检查 | 结果 |
|---|---|
| 健康 prepare / verify | PASS；两服务运行，loopback 返回正确本轮业务 marker，达到连续成功阈值 |
| 实际端口映射 | PASS；`8080/tcp -> 127.0.0.1:18765`，不只检查 HostConfig |
| 错误 marker 反例 | PASS；真实 HTTP 200，但 Oracle 拒绝错误业务值 |
| 伪造资源身份反例 | PASS；完整 ID 校验拒绝，未 dispatch 写动作 |
| 故障 inject / verify | PASS；仅 dependency 停止，API 仍运行，业务 503，当前阶段连接错误日志存在 |
| reset / recovered | PASS；依赖启动，正确业务响应连续满足 3 次；没有降低阈值 |
| 两轮 cleanup | PASS；两容器及一个网络清理，端口释放 |
| NAS 既有服务 | 两轮前后 ID/image/running/StartedAt/RestartCount 一致；不是全面业务验收 |

[两轮汇总](../../.runs/integration-r4/remote-evidence/fixed-summary.json)、[最终审计与保留镜像](../../.runs/integration-r4/remote-evidence/final-audit.json)、[错误 marker](../../.runs/integration-r4/remote-evidence/wrong-marker-negative.json)、[错误身份](../../.runs/integration-r4/remote-evidence/wrong-identity-negative.json)。超时与 reset 失败隔离仍属离线覆盖；本轮没有在真实 daemon 上制造这两类故障，不将它们写为真实验收通过。

## 5. 资源与证据交接

- 使用原 Ubuntu 主机/账户、daemon ID、远端 `/home/siencloud/opsrun-fixture-r2-v01` 和原登记资源；未调用模型、未改既有服务/权限/全机网络，未执行 prune 或镜像删除。
- 原配置复现 1 轮，修复后的健康与故障各 1 轮。所有本轮容器及网络已清理；构建镜像与缓存按原提案保留，完整 image content ID 见 final-audit。
- 远端原始记录：`/home/siencloud/opsrun-fixture-r2-v01/.runs/r4/`，含旧源码备份、37 份 JSON 证据。
- 项目内证据同步到 `D:\Agentswork\Codex\OpsRun\.runs\integration-r4\remote-evidence\`；修复报告位于 `docs/execution/ROUND4_REPAIR_REPORT.md`。
- 当前聊天另保留 outputs/opsrun-r4 下的报告、changes.patch、文件前后哈希清单及证据副本，便于审阅。

本轮早期控制脚本在解释 Compose 省略的 false 字段时抛 KeyError；当时尚未 init 或创建容器，修正后继续，未重复 dispatch 生命周期动作。该控制脚本问题与夹具源码修复分开记录。

## 6. 给总管的下一步

Docker/夹具真实生命周期门槛现已通过，可以进入真实只读工具、runbook 与 LangGraph 最小诊断链的实现设计；模型接入与额度按后续授权安排。本轮没有实现人工审批 Agent、语义诊断评分、完整 runner、保留集或复杂策略实验。历史 R1—R3 文档保持原样，不能用本报告覆盖其当时失败记录。
