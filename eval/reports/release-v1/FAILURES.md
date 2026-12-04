# 两个保留的自然失败

## 依赖停止：首次循环停止

阶段 `OPSRUN-NEXT-PHASE-20261203-01` 首次 fault，8次请求后 loop_detected，未形成合法成功诊断；不能算预算耗尽或诊断通过。原文件：`.runs/OPSRUN-NEXT-PHASE-20261203-01/remote-evidence/fault-1-model-result.json`，重复采集副本在 remote-evidence-v2，统一表按原 run_id 保留一次并列来源别名。

随后有界补充“相同工具决策第三次停止”等公共提示，新版第二次故障9请求成功，健康8请求成功。两个版本分组保存，不用后次成功替换首次失败；深层模型原因未被证明。该批还发生 fault 状态清理遗漏使健康初次 build 被拒绝（0模型请求），原失败及按原绑定恢复的记录继续保留，见 `docs/execution/NEXT_PHASE_REAL_DIAGNOSIS_20261203.md`。

## 空 runbook：覆盖齐全但模型未主动收口

阶段 `OPSRUN-BOUNDARY-EVAL-20261203-01` missing_runbook：11请求、10工具，四次不同查询均空后第三次相同HTTP决策在派发前触发 loop_detected，raw_proposal=null。不能把控制器安全停止算模型主动不足；原首次边界成绩为1/2。

原文件：`.runs/OPSRUN-BOUNDARY-EVAL-20261203-01/real/remote-evidence/missing_runbook/model-result.json`。随后只在公共契约/进度里展示已见空检索和剩余有用换query次数，不放宽循环/证据护栏，不修改原评分器。旧响应离线回放仍在原点失败；后续开发复测9请求主动不足、健康对照8请求成功，作为新版本2/2单列，不能与首次拼接。

这两个案例体现协议/控制流与模型主动诊断的边界；不足以证明所有类似失败都可由同一提示修复。全部历史任务来源、哈希和别名见 `historical-source-index.json`；其他早期invalid_plan、invalid_tool_or_parameters、故障提前不足均在统一表保留。
