# OpsRun 新阶段 PM：项目总览核查摘要

日期：2026-12-03（Asia/Hong_Kong）。本轮为本地源码/文档核查和离线测试，不修改应用、不连接 NAS、不调用模型。源项目 `D:\Agentswork\Codex\OpsRun`。

## 当前已确认

已阅读当前AGENTS、CURRENT_STATUS、冷启动包、正式健康任务及验收、R4/Rerun报告，审查model_client/model_graph/diagnose/tools、CLI、runbook、锁文件、历史批次入口/账本，以及相关测试。

- 最新冻结状态：健康真实诊断一次通过，27/30累计请求，无未决；健康不能代表故障诊断已完成。
- 夹具Gate1真实通过；当前真实工具、规则/替身与LangGraph基础流程已有，不再从零搭架构。
- 仍缺：依赖停止真实诊断通过、重复稳定性/保留任务、审批修复。复杂策略与平台不是当前关键路径。

## 本轮新核验

实跑：`.venv\Scripts\python.exe -B -m unittest discover -s tests -v`，2026-12-03，54项，用时1.402秒，53通过、1失败。失败 `test_diagnosis.DiagnosisTests.test_both_modes_both_scenarios` 在 test_diagnosis.py:98，故障预期dependency_stopped，实际insufficient_evidence。历史54通过记录保持原样，本轮不据一次失败断言全部已验收功能失效。

检查 Tools.get_logs：采集前取now，随后调用backend.logs，按`0 <= now - timestamp <= 30秒`筛选。测试backend即时生成日志，跨毫秒时可能晚于now。已用固定时钟在真实run/rules路径复现：读开始00:00:00.000900Z、日志00:00:00.000000Z→dependency_stopped；日志00:00:00.001000Z→current_events为空、insufficient_evidence。[确定性复现](../../.runs/pm-phase-review-20261203/log-time-boundary-reproduction.json)。

这证实了边界行为与测试不稳定的可行路径，不声称它是历史真实故障提前提交的根因：历史故障日志current_events非空，缺runbook和HTTP复查，应分别处理。新PM应修/澄清测试时钟和实际读取窗口语义，保持真正未来日志与过期日志拒绝。

## 运行入口风险

scripts/model_rerun_support.py的RequestLedger硬编码history_calls=5、limit=24、stage1/9/9；model_rerun_integration还绑定旧manifest。最新健康入口位于`.runs/OPSRUN-HEALTHY-20261203-01/healthy_entry.py`。因此下一轮不可直接跑旧scripts入口或复制旧账清零。应用配置max_round_calls与累计历史计数应分清，未知结果占额继续保留。

## 接续决定

新PM prompt见 [下一阶段PM提示词](../../opsrun/handoffs/NEXT_PHASE_PM_PROMPT_20261203.md)。只写入接续材料与入口，不覆盖旧冷启动包/健康验收/历史账、不改源码。新增远端操作和模型请求不因本报告自动获得授权；现有27请求保持不变。

把离线复现、修复、回归、预算内真实验证和结果审阅合并为一个依赖停止诊断成果。首要修复仍由新PM选择最小方案；本轮不擅自替其修改生产代码或把护栏降级为通过。
