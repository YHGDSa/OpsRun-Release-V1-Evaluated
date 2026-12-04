# OpsRun 小型评测正式交付

2026-12-04，用户集中批准后，同一任务内完成上传预检、冻结快照核验、14个环境任务、配对规则基线、独立Oracle、恢复清理、独立SSH终检、采集复评分与证据索引。模型 12/14、规则基线 14/14；失败保留，没有改代码/prompt/配置/评分器或补跑。[分场景和逐次表](FORMAL_RESULTS.md) 为主要结果，不由混合总数推断通用正确率。

## 请求与成本

历史106；新增115/168，累计221/274，序号107–221全部returned，无未知。14个独立fixture state/marker，模型与规则共28行结果。Agent写派发0、审批请求0，本批没有审批恢复动作。历史真实审批写派发1次、verified及reset前连续3次Oracle仍保留，未重复执行。旧余量未转用，本批剩余额度不用于追加任务。

接口usage合计输入127843、输出2374、总计130217 tokens，usage缺失0。最大完整请求9257 bytes、最长请求1.3068秒；模型任务活跃上限90秒、每任务≤12请求均满足。全批监督进程历时832.029秒，包含构建、Oracle和清理；工具独立时延未单独测量，记unavailable。

按原预算假设输入US$0.30/百万、输出US$1.20/百万，事后参考US$0.0412017。这是沿用历史费率的估算，未核验当前报价/缓存折扣，不是实际账单；实际金额unavailable。请求/字节/输出/时限为应用侧控制，不宣称服务端费用硬封顶。

## 环境与版本

评测源冻结SHA256 `2cfe835bcb6446ba7f9d411c095802f77b4a63f61c0221cbefd8f9f19e5c6372`，135份原文件逐一核验；原始源码与本地样例包 `artifacts/opsrun-release-v1-local.zip` 原字节保持不变。实际环境Python 3.12.3、LangGraph 0.2.76、Docker 29.9.2、Compose 5.6.1；锁文件依赖全部匹配。模型返回版本 ['deepseek-flash']；接口版本 ['bc19ba97cbe016479903222bb1578db6']，缺失未臆造。

基础镜像标签python:3.12.8-slim-bookworm，实际ID `sha256:2199a62885a12290dc9c5be3ca0681d367576ab7bf037da120e564723292a2f0`，首请求前登记且每次构建前后核验，最后未变。每次fixture镜像因独立run标签而有独立产物ID，各state保存。实际完整快照bundle `8a6be057ad678b4dc979ee42384a546c0013f798ef1a0f5db59ff5fe974a34f8`；原冻结清单中fixture_bundle是在加入清单自身与证据索引前测量的值，不能当完整上传后的哈希。传输适配独立核对完整归档eval树字节，以实际完整bundle绑定新登记副本；未改夹具校验或原登记，未放宽护栏。

未设置seed/temperature，使用接口默认采样，相关默认值未独立核验；可复现指环境/输入/代码与原始输出可追踪，不承诺模型逐次输出一致。原pending配置保留历史占位字段，实际授权来源以本聊天批准与approval.json为准，运行时配置authorized=true另存。

文档在评测后更新以展示正式结果；评测代码/prompt/runbook/配置/评分器仍是原冻结字节。原冻结源码包用于复核当时135文件；当前交付另有 `artifacts/opsrun-release-v1.delivery.json` 记录文档更新后的版本，两个清单职责明确，不重写旧冻结证据。基础镜像版本标签与实际内容ID已记录，仍不宣称任意机器重建字节一致。

## 独立状态、清理和证据

14任务的模型前/后、规则后和恢复阶段共56份Oracle记录，离线按样本重算，每份达到连续3次匹配；每任务state最终cleaned，全部夹具intent有returned回执。最终登记容器/网络和18765监听均无残留。独立于runner的另一次只读SSH进程确认daemon、基础镜像、受保护服务必要字段、active registration、根部署及106原账未变，预算内且无未知。

独立终检首次尝试因系统Python缺少LangGraph而未出具结果，原失败回执保留；随后改用纯标准库核对相同原件的哈希、账户与环境并通过。该变化仅在只读终检工具，没有改被评测代码、模型判据或重跑正式任务。

原始响应、决策、提案、trace、评分、state、Oracle、清理、逐请求账户与runtime-manifest在 `.runs/OPSRUN-RELEASE-V1-20261204-01/real/remote-evidence/`。`verification.json` 为离线复核；`independent-audit.json` 为另进程环境终检。所有请求按冻结构造器与真实观测重建输入，逐条字节数匹配worker回执；这是重建证据，不是wire抓包。未向模型传入task_id、私有marker、empty_runbook标志或Oracle/gold。

`FORMAL_EVIDENCE_INDEX.json` 给出本次原始资产及报告哈希；统一数据 `unified-results.json` 保留历史14条与本次28行，绝不混分母或挑最好结果。复核人为同一执行者，不是独立人类盲评；固定原文条款检查不是通用语义评估。

## 实际职责与限制

LangGraph负责plan/tool/submit/finalize和审批恢复后的dispatch/verify短图；SQLite负责审批请求、精确绑定、决定、消费、派发intent和回执持久化。没有使用原生interrupt/checkpointer完成流程恢复；已安装checkpoint包不算实现。未知动作禁止自动重放，不承诺exactly-once。本批只诊断，入口不传Repair能力，无法创建审批或派发Agent写；夹具注入、reset与清理是评测器动作。

四个原场景均为开发场景重复，每类只3次；两个变体是预冻结的有限表述变化，与开发任务共享环境/工具/判据，不是新根因盲测。[两个失败案例](FORMAL_FAILURES.md) 明确本次未修的失败与历史修复版本。没有生产稳定性、通用诊断能力或统计显著优越性结论；同环境规则基线说明固定场景存在可行规则路径，不能把其成绩归给模型。
