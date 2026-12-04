# OPSRUN-HEALTHY-20261203-01 总管验收

2026-12-03（Asia/Hong_Kong）。**完整健康诊断通过，预算通过，独立 Oracle 和清理通过。本任务关闭。** 验收范围为修正版在一个登记的健康场景中实际完成的一次诊断。依据 [原正式单](OPSRUN-HEALTHY-20261203-01.md)、[验收移交](OPSRUN-HEALTHY-20261203-01.review-request.md) 和 [执行者交付自评](../../.runs/OPSRUN-HEALTHY-20261203-01/HANDOFF.md)。

| 项目 | 总管判定及证据 |
| --- | --- |
| 诊断 | **通过。** 独立离线用原始 9 条响应和保存的 8 个真实工具结果，按实际批次配置重跑 LangGraph。首条请求为空观测，回放复现原始 `healthy` 提案、合法引用和 `completed`。原记录包含两次 API 状态、两次依赖状态、两次业务 HTTP 200、一次成功的 API 日志读取，以及覆盖健康条款的 runbook 引用。校验结果逐项与远端记录一致。 [模型结果与取证](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/healthy-model-result.json) |
| 预算 | **通过。** 9 份意图和回执连续配对，累计序号 19–27，均为 HTTP 200 和 `stop`，无未决或未知请求。新增 9/12，累计 27/30。最长请求 1.303 秒，最大应用侧输入 7,614 bytes，诊断耗时 9.167 秒。配置的输出上限 512，任务上限 90 秒。usage 合计 10,333 tokens。 [账户基线](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/request-account.json) · [首条意图](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/request-01-intent.json) · [末条回执](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/request-09-receipt.json) · [完成记录](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/completion.json) |
| Oracle | **通过。** 三份保存回执均退出 0，各有 3 个符合预期的业务 HTTP 200 样本。健康前检、同状态后检与恢复检独立于模型结论。 [前检](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/oracle-pre.json) · [后检](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/oracle-post.json) · [恢复](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/oracle-recovered.json) |
| 清理与边界 | **通过。** reset 和 cleanup 退出 0。保存的最终审计显示项目容器及网络无残留、18765 无监听，活动登记、根目录部署、既有服务必要字段和夹具 bundle 一致。 [重置](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/reset.json) · [清理](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/cleanup.json) · [最终审计](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/final-audit.json) |
| 交付与离线回归 | **通过。** 总管按原单实跑入口定向测试，2 项通过（0.444 秒），包括越过原累计 24、拒绝第 13 次 worker 派发及未知结果占额。依赖检查无冲突。核对正式单与放行指纹、26 项冻结指纹、首批 43 份、复跑 41 份及本批 36 份证据指纹。执行者自评及精确执行和采集命令已收件。 [放行单](OPSRUN-HEALTHY-20261203-01.dispatch.md) · [自评及命令](../../.runs/OPSRUN-HEALTHY-20261203-01/HANDOFF.md) · [证据索引](../../.runs/OPSRUN-HEALTHY-20261203-01/verification.json) |

## 预检异常和收件

第一次 SSH 调用退出 1。停止点在检查远端探测回执的原始字节指纹，早于建任务目录、启动夹具和派发模型请求。执行者通过用户转达补充了只读对账原始回执，退出 0，确认远端目录不存在且两份探测 JSON 的规范化内容匹配。总管重算本地规范化哈希并核对续行清单采用的远端字节指纹。对账后执行与采集均退出 0。记录为一次预检阻塞、零次额外健康诊断、零次额外模型请求。执行者原始对账命令仍保存在其会话工具记录。 [停止记录](../../.runs/OPSRUN-HEALTHY-20261203-01/BLOCKER-PREFLIGHT.md) · [对账](../../.runs/OPSRUN-HEALTHY-20261203-01/history-reconciled.json) · [续行回执](../../.runs/OPSRUN-HEALTHY-20261203-01/execute-reconciled-transport.json) · [采集回执](../../.runs/OPSRUN-HEALTHY-20261203-01/collect-transport.json)

已接收执行者独立自评，补正移交时「未见自评」的状态。执行者报告 16:36:03 +08:00 完成采集，16:37:03 +08:00 最后本地任务写入，其后停止写入。总管据此关闭本任务的执行写入范围。实际预算授权以用户本轮确认与正式单为准。配置副本的 `authorization_source` 仍残留首批说明，作为记录缺陷保留，实际限额及账本按本单判定。 [配置副本](../../.runs/OPSRUN-HEALTHY-20261203-01/remote-evidence/model-config.json)

本验收基于保存的真实运行证据和本地离线复核，未重新运行远端或调用模型。当前只验收一次完整健康诊断。历史失败保留，故障取证、重复稳定性和审批修复尚待后续。
