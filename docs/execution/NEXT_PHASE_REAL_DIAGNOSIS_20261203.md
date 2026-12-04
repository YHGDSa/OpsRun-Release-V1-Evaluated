# 真实依赖停止诊断与健康回归

2026-12-03（Asia/Hong_Kong），任务 OPSRUN-NEXT-PHASE-20261203-01。本阶段成果完成：第二次故障合法提交 dependency_stopped，随后一次真实健康回归合法提交 healthy。首轮失败和入口清理缺陷完整保留，不计作成功。新增25请求，历史27，累计52/63，无未知；剩余11不是追加场景授权。

## 实现及失败处理

入口、账户、传输与版本原始记录统一位于 [.runs/OPSRUN-NEXT-PHASE-20261203-01](../../.runs/OPSRUN-NEXT-PHASE-20261203-01/)。采用 PhaseLedger，batch calls从0开始，历史27单列，fault-1/fault-2/healthy各上限12，共享36上限；派发前持久intent，已有账户拒绝覆盖。模型仍经 model_graph 唯一编排与现有只读工具。

首轮8请求、7工具，模型第8条决策第三次选择相同check_service，被循环保护停止，raw_proposal=null，最终insufficient_evidence/loop_detected。观测次数已齐，但没有提交诊断。此次不是历史的提前提交复发。

我复用健康入口时遗漏fault状态的finally分支，故障栈未立即清理，健康首次build被资源冲突保护拒绝，健康模型调用为0。这是执行入口缺陷。保存首轮final-audit和失败健康state后，使用原故障精确绑定state执行reset、recovered、cleanup成功。修正分支接纳fault；原失败文件不覆盖，健康改用新state，仍为唯一一次真实健康模型任务。

仅追加两句系统提示，说明相同工具决策最多两次，要求结合已有观测及缺项选择有用的后续决策；没有强迫输出根因，没有降低循环保护、证据、引用或文档判据。差异在证据目录model_client.diff。接续明确校验现存8请求全部returned，再附着同一账；不重新构造零账户。第二次故障后不再尝试。

## 故障诊断

第二次9请求、8工具，11.494秒。首次及最终提案均为dependency_stopped，引用e1/e2/e3/e4/e5/e6/e8，结构、引用、观测及文档支持全通过。没有校验后追加提案。

同一执行者逐条复核当前原文：e1 API running=true；e2/e3依赖running=false；e4/e5业务HTTP503且error=dependency_unavailable；e6当前窗口包含dependency_connection_error，读取完成14:28:38.259783 UTC，新鲜度30秒。e8检索切片与runbook原文偏移及SHA256一致，覆盖Dependency stopped [248,468)、Other connection failures [469,719)、Recovery prerequisites [720,1004)完整条款。结论与这些当轮证据相符；建议仅为另行审批后启动精确依赖，没有执行Agent修复。此为同一执行者复核，不是独立人类盲评；精确条款覆盖不代表通用语义蕴含能力。

前后独立Oracle分别证明注入状态符合预期；模型没有读取Oracle、登记或marker金标。reset/recovered及cleanup通过。

## 健康回归

健康8请求、7工具，10.850秒。首次及最终提案healthy，引用e1–e7。e1 API运行、e2/e3依赖运行、e4/e5 HTTP200且source=api、dependency_source=dependency、marker_present=true；e6成功读取API日志，事件为空；e7覆盖Healthy完整条款[29,247)。同一执行者核对，引用与观测/文档支持均通过。独立Oracle前后及恢复检查通过，最终清理通过。

## 预算、版本及环境

故障1/故障2/健康分别8/9/8，共25，累计序号28–52，全部HTTP200/returned；无未知和模型重试。usage输入26126、输出521、合计26647 tokens。最大完整输入11624 bytes，最长请求1.561秒；配置输出512、请求15秒、任务90秒。沿用项目原费率事后保守参考约US$0.008463，未查询实际账单或当前价格，不宣称服务端硬限额。

精确源码、配置、SYSTEM_PROMPT、fixture bundle、requirements与环境版本见remote-evidence-v2/manifest.json、manifest-v2.json、preflight.json及verification.json；原runbook SHA256为cef0b44e86ea34fddb4af5eabbb91fac96923431d79243671b8a06346701b71c，fixture bundle为bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c。根部署实际指纹在传输前读取并备份，应用快照只写入原项目内本批目录，原部署未替换。

核对9份独立Oracle回执、3次实际cleanup；最终final-audit-v2确认登记容器/网络为空、18765释放，active registration与原部署指纹一致，agentmemory/Firefox/dsh-harness必要字段未变。首轮残留审计保留，由最终审计明确接续消除。普通bridge不保证出站阻断。

## 本地验证与复核命令

本轮实跑入口测试1项通过（0.063秒）；应用修改前59项通过（1.653秒），提示修复后59项通过（1.600秒）；pip check无冲突。原59项历史结果没有冒充本轮证据。verification.json还核对25条原始响应与决策、账序号、runbook切片、manifest和清理回执。

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -m unittest discover -s .runs/OPSRUN-NEXT-PHASE-20261203-01 -p test_entry.py -v
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B .runs/OPSRUN-NEXT-PHASE-20261203-01/verify.py
```

实际远端执行命令依次为同目录transport.py execute、transport.py collect、continue.py、collect_v2.py（均用上述venv python -B）。执行入口带一次性intent保护，禁止直接重放；各生命周期实际argv、返回码与输出在原始JSON中。原入口、修正版及传输脚本均保存，可审查而非声称一键重跑旧账户。index.json为证据指纹索引。

本阶段关闭；审批修复、同症状异因与保留场景、重复稳定性和通用语义评估仍未完成，不以本次两条成功路径代替。
