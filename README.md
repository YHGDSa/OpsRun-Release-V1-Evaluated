# OpsRun

一个面向已登记隔离容器应用的故障诊断与受控修复原型。读取状态、日志、HTTP和runbook，提交带证据的结论，独立Oracle验证环境；保留一个精确绑定审批的start_dependency动作。

本轮冻结版本14个正式任务已执行：模型 **12/14**，固定规则基线 **14/14**。分场景原始n/N见结果表；健康失败等原样保留，不以混合总数推断通用正确率。新增115请求，历史106单列，累计 **221**，无未知；本批Agent写0，历史真实审批写1次且verified。

- [Quickstart](docs/QUICKSTART.md)：离线复核、真实诊断/审批职责与历史运行命令。
- [统一结果表](eval/reports/release-v1/FORMAL_RESULTS.md)、[历史与正式结构化结果](eval/reports/release-v1/unified-results.json)。
- [正式评测报告](eval/reports/release-v1/FORMAL_REPORT.md)、[两个失败案例](eval/reports/release-v1/FORMAL_FAILURES.md)。
- [变体与重叠说明](eval/reports/release-v1/VARIANTS.md)、[正式证据索引](eval/reports/release-v1/FORMAL_EVIDENCE_INDEX.json)。
- [当前交付清单](artifacts/opsrun-release-v1.delivery.json)、[完整本地交付包](artifacts/opsrun-release-v1-evaluated.zip)。
- [评测时原始冻结源码包](artifacts/opsrun-release-v1-local.zip)：135文件原冻结字节、离线样例和历史任务原件，未覆盖。

`opsrun/`负责受限工具、诊断、模型接口与审批；`eval/fixtures/`负责注入及清理，`eval/oracles/`独立检查；`eval/suite.py`共享模型/规则结果格式和评分；`eval/batch.py`使用计划驱动持久请求账户，区分历史、批额度、task_id与run_id，保留未知阻断和禁止重复派发。

LangGraph实际负责编排诊断分支与审批后的dispatch/verify短图；SQLite实际持久化审批、精确请求绑定、消费、intent和回执。**未实现LangGraph原生interrupt/checkpointer流程持久化**；未知外部动作不自动重放，不承诺exactly-once。

评测只覆盖一个隔离测试应用的四类开发场景及两个有限表述变体，不宣称生产稳定性或通用诊断能力。没有新增Web平台、多租户、任意主机命令或新产品功能。当前目录无可用Git仓库，以工作树SHA256清单、原始源码包和运行证据标识版本。依赖许可说明与vendor许可证随源码保留。
