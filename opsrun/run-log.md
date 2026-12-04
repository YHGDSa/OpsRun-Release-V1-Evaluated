# OpsRun 调度运行记录

| 轮次 | 角色 | 任务ID | 输入摘要 | 产出（文件/diff/日志路径） | 判定 | 失败计数 | 下一步 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 接件 | dot | — | 读取 PM 当前状态和完整健康复跑草稿 | `handoffs/INTAKE-20261203.md` | 待 PM 补单；未派发，非验收 | — | PM 提交正式交接单并指明执行者与派发状态 |
| 接件补记 | dot | — | 用户确认 PM / 执行者会话及尚未开工 | `handoffs/INTAKE-20261203.md` | 待 PM 正式单；未派发 | — | PM 补齐八项后再入队 |
| 完整健康复跑 | dot | OPSRUN-HEALTHY-20261203-01 | PM 正式单八项齐备 | `handoffs/OPSRUN-HEALTHY-20261203-01.dispatch.md` | 放行待转达，未确认送达；非验收 | — | 唯一执行者留开工回执后起算 |
| 完整健康复跑 | dot | OPSRUN-HEALTHY-20261203-01 | 核对开工回执与执行收尾证据 | `handoffs/OPSRUN-HEALTHY-20261203-01.review-request.md` | 已落盘待 PM 收件及验收，非 PASS | — | PM 写书面验收，不重跑 |
| 完整健康复跑 | dot | OPSRUN-HEALTHY-20261203-01 | 已查重；本地会话无可用直发通道，沿用既有验收请求 | `inbox/PM-OPSRUN-HEALTHY-20261203-01.md` | 待 PM 读取，未直发；非新派单 | — | PM 写回书面验收 |
| 完整健康复跑 | PM | OPSRUN-HEALTHY-20261203-01 | 已接收执行者自评、对账补充及停止写入回执 | `handoffs/OPSRUN-HEALTHY-20261203-01.acceptance.md` | 诊断、预算、Oracle、清理通过，任务关闭 | 0 次诊断失败；1 次派发前预检阻塞 | 保留证据，停止本任务写入 |
