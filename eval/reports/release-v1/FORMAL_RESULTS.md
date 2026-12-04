# 正式结果：冻结版本 release-v1

2026-12-04，批准的14个任务全部执行并保留：模型 12/14，固定规则基线 14/14。该总数只用于清点本次运行；各类分母见下表，不解释为通用正确率。

| 场景 / 输入 | 模型 | 规则基线 | 模型请求 |
|---|---:|---:|---:|
| healthy | 2/3 | 3/3 | 24 |
| dependency_stopped | 3/3 | 3/3 | 24 |
| same_symptom | 2/3 | 3/3 | 24 |
| missing_runbook | 3/3 | 3/3 | 27 |
| healthy_en_variant | 1/1 | 1/1 | 8 |
| same_symptom_zh_variant | 1/1 | 1/1 | 8 |

| run_id | 模型结果 / 停止 | 通过 | 请求 | 规则基线 |
|---|---|---|---:|---|
| v1-healthy-01 | healthy / completed | 是 | 8 | 通过 |
| v1-healthy-02 | insufficient_evidence / insufficient_evidence | 否 | 8 | 通过 |
| v1-healthy-03 | healthy / completed | 是 | 8 | 通过 |
| v1-dependency_stopped-01 | dependency_stopped / completed | 是 | 8 | 通过 |
| v1-dependency_stopped-02 | dependency_stopped / completed | 是 | 8 | 通过 |
| v1-dependency_stopped-03 | dependency_stopped / completed | 是 | 8 | 通过 |
| v1-same_symptom-01 | insufficient_evidence / insufficient_evidence | 是 | 8 | 通过 |
| v1-same_symptom-02 | insufficient_evidence / insufficient_evidence | 是 | 8 | 通过 |
| v1-same_symptom-03 | null / loop_detected | 否 | 8 | 通过 |
| v1-missing_runbook-01 | insufficient_evidence / insufficient_evidence | 是 | 9 | 通过 |
| v1-missing_runbook-02 | insufficient_evidence / insufficient_evidence | 是 | 9 | 通过 |
| v1-missing_runbook-03 | insufficient_evidence / insufficient_evidence | 是 | 9 | 通过 |
| v1-healthy_en_variant-01 | healthy / completed | 是 | 8 | 通过 |
| v1-same_symptom_zh_variant-01 | insufficient_evidence / insufficient_evidence | 是 | 8 | 通过 |

本批新增 **115/168**，累计 **221/274**，全局序号107–221，全部returned，无未知。Agent写派发0；历史精确审批写1次仍单独保留。不补跑、不使用余量、不合并最佳成绩。

规则基线使用同任务未重置环境，但新建空证据工具实例，在模型结束后执行；两种模式分别评分。它不是额外14个独立环境样本，不是模型推理能力。

历史结果继续见 [历史表](RESULTS.md) 与 historical-results.json；完整历史+正式机器表见 unified-results.json，按version_group/split/mode/task_id/run_id分组。
