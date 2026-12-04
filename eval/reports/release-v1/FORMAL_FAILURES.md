# 两个正式失败案例与历史失败入口

详细列出本批前两个失败；全部失败仍在逐次表与原件中保留，没有排除出分母。

## 案例1：healthy / insufficient_evidence

`v1-healthy-02`：8请求，原始提案 `{"conclusion": "insufficient_evidence", "evidence_ids": ["e1", "e2", "e3", "e4", "e5", "e6", "e7"]}`；停止 `insufficient_evidence`，固定判据失败。

原控制器记录的缺项为 `[]`，观测规则结论 `healthy`，原文条款支持 `True`。

末次原始决策 `{"type": "diagnosis", "proposal": {"conclusion": "insufficient_evidence", "evidence_ids": ["e1", "e2", "e3", "e4", "e5", "e6", "e7"]}}`；实际工具派发7次。循环保护触发只表示有界安全停止，不能算模型主动不足或修复。

原始结果：`.runs/OPSRUN-RELEASE-V1-20261204-01/real/remote-evidence/batch/v1-healthy-02/model-result.json`。同环境规则基线另列，不能替换模型失败。

## 案例2：same_symptom / loop_detected

`v1-same_symptom-03`：8请求，原始提案 `null`；停止 `loop_detected`，固定判据失败。

原控制器记录的缺项为 `[]`，观测规则结论 `insufficient_evidence`，原文条款支持 `False`。

末次原始决策 `{"type": "tool", "name": "check_service", "args": {}}`；实际工具派发7次。循环保护触发只表示有界安全停止，不能算模型主动不足或修复。

原始结果：`.runs/OPSRUN-RELEASE-V1-20261204-01/real/remote-evidence/batch/v1-same_symptom-03/model-result.json`。同环境规则基线另列，不能替换模型失败。

这次可观察到的失败是任务判据未满足；不能从只有结论与引用的输出推断模型内部原因。评测期间没有改提示、评分或补跑。

## 历史失败继续保留

原边界missing_runbook以11请求/10工具、第三次相同HTTP决策触发loop_detected，raw_proposal=null；首次边界成绩1/2。原轨迹在 `.runs/OPSRUN-BOUNDARY-EVAL-20261203-01/real/remote-evidence/missing_runbook/model-result.json`。后续公共检索进度修复与开发复测按新版本单列，不覆盖旧失败；本次正式重复也单列。

更早的依赖停止首次循环、invalid_plan、invalid_tool_or_parameters与提前不足均在 [原失败说明](FAILURES.md)、historical-results.json 和原证据目录中保留；本文件选择两个案例作详细说明，不删除其他失败。
