> 正式批次已交付：见 [FORMAL_RESULTS.md](FORMAL_RESULTS.md)。下表保留历史导出时状态，不用新成绩覆盖旧失败。

# 统一结果表

历史开发任务按原版本展示；新批与规则基线尚未真实运行。历史分类来自原阶段口径，本次未重新给旧结果打分。

| 版本组 | task_id | run_id | 原结论 / 停止 | 请求 | 原口径结果 |
|---|---|---|---|---:|---|
| first-model-20261203 | dependency_stopped | 8a33c1c01e624290bff9fabe2b3dd909 | insufficient_evidence / invalid_plan | 2 | 失败 |
| first-model-20261203 | healthy | 21816f4a697c4f86a310e054fd11d1c0 | insufficient_evidence / invalid_tool_or_parameters | 3 | 失败 |
| model-rerun-20261203-b699f81b44 | dependency_stopped | 0e3b317524d7484185594d257748aafb | insufficient_evidence / insufficient_evidence | 6 | 失败 |
| model-rerun-20261203-b699f81b44 | healthy | 1c1a717fdfe646f1898bef3f0caa8364 | insufficient_evidence / invalid_plan | 5 | 失败 |
| OPSRUN-APPROVED-REPAIR-20261203-01 | dependency_stopped | 4c789520fa614788bcb1e4f6397eca60 | dependency_stopped / completed | 9 | 通过 |
| OPSRUN-APPROVED-REPAIR-20261203-01 | healthy | b2934134f70942f9b29bad0ca3fc6a1c | healthy / completed | 9 | 通过 |
| OPSRUN-BOUNDARY-EVAL-20261203-01 | missing_runbook | 63987e9d038f48ac97bf881ec1eee00e | insufficient_evidence / loop_detected | 11 | 失败 |
| OPSRUN-BOUNDARY-EVAL-20261203-01 | same_symptom | 9659f3dff0064a5fbfa95e8ba06a2035 | insufficient_evidence / insufficient_evidence | 8 | 通过 |
| OPSRUN-EMPTY-RETRIEVAL-20261204-01 | dependency_stopped | 87397cb550674862a6a34f233c7ec34b | healthy / completed | 8 | 失败 |
| OPSRUN-EMPTY-RETRIEVAL-20261204-01 | missing_runbook | 0790d3a19c1b4dd18662d88919c98c56 | insufficient_evidence / insufficient_evidence | 9 | 通过 |
| OPSRUN-HEALTHY-20261203-01 | healthy | 4fced450d2ae4027a541d734ccd46c8b | healthy / completed | 9 | 通过 |
| OPSRUN-NEXT-PHASE-20261203-01 | dependency_stopped | eb6fc474229f404bacb57ccce217340b | insufficient_evidence / loop_detected | 8 | 失败 |
| OPSRUN-NEXT-PHASE-20261203-01 | dependency_stopped | a11e6f19636343d2a51f3c6e62135e10 | dependency_stopped / completed | 9 | 通过 |
| OPSRUN-NEXT-PHASE-20261203-01 | healthy | 3fedf3c0ddb1413eadaf5a21ef4bbae6 | healthy / completed | 8 | 通过 |

去重模型任务 14 条、请求合计 104；协议探测不属于完整诊断任务，累计账户以 106 为准。

历史审批修复：原 action_id=666279e71b8f47c2a9a9f5ae7cc44b1e，持久派发 1 次、verified；详见 docs/execution/APPROVED_REPAIR_20261203.md。

release-v1：健康/依赖停止/同症状/空检索各 0/3 已运行；两个冻结表述变体各 0/1。规则基线：仅离线注入回归，真实成绩 unavailable。
