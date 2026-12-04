# OpsRun 项目总管入口

本文件仅补充交接入口，不替代用户当前任务或授权。

下次处理 OpsRun 时，先读取根目录两份新交接：

1. [README-EVALUATION.md](README-EVALUATION.md)：最小任务评测纳入本项目；保留必要执行控制，复杂策略实验后置。
2. [README-REMOTE-UBUNTU-ANTIGRAVITY.md](README-REMOTE-UBUNTU-ANTIGRAVITY.md)：Windows SSH 到现有 Ubuntu NAS，以及 agy Agent 的接入步骤与当前验证状态。
3. `docs/migration/` 内 SOURCE_INDEX、CURRENT_BASELINE、REUSE_MAP 和 OPSRUN_SCOPE_DRAFT：历史资产与新范围草案。

本轮新增的是文档与入口。评测系统、真实容器工具和 Agent 协作未因文档加入而自动完成。远端实际状态以最新探测为准；原项目和 NAS 既有服务不随交接自动获得修改授权。


## 方向建议交接（2026-12-02）

下一轮先读 [方向建议筛选与接续](docs/execution/DIRECTION_REVIEW_HANDOFF.md)，并以 [当前状态](docs/execution/CURRENT_STATUS.md) 为进度依据。Gate 1 已通过；接续真实只读诊断链，保留必要控制、暂停无需求的平台扩展。该交接不要求中断已授权开发。



## 新阶段 PM 接续（2026-12-03）

用户正在交接新 PM，优先阅读 [新阶段 PM prompt](opsrun/handoffs/NEXT_PHASE_PM_PROMPT_20261203.md) 与 [本轮源码核查摘要](docs/execution/PM_PHASE_REVIEW_20261203.md)，再结合 CURRENT_STATUS 最新节接续。prompt 在用户转发并确认相应授权后启用；旧冷启动和验收按历史保存。此次未追加模型调用，原请求累计27不变。
