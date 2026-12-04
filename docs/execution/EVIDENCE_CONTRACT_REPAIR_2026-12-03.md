# 模型可见取证契约修复

2026-12-03，Asia/Hong_Kong。本轮由**工作区第三个 agent 对话的 prompt**接续，项目总管 agent 未参与。请总管同步 [CURRENT_STATUS.md](CURRENT_STATUS.md) 的第 8 节及本记录；本轮依据用户当前指令，没有假定尚未转交的外交官建议已经生效。

## 实际改动

- [diagnose.py](../../opsrun/diagnose.py)：公开最小取证契约 readonly-evidence-v2；次数常量与校验器共用，runbook 条款集合与文档支持校验共用。API 状态至少 1 次、dependency 状态至少 2 次、HTTP 至少 2 次、API 日志成功读取至少 1 次及相应检索证据。日志明确限定 API，不用其他服务日志代替；没有降低原取证强度。
- [model_client.py](../../opsrun/model_client.py)：每次实际构造的请求 context 新增 task_contract，模型从首次请求即能看到完整要求、两类结论条件和补证/证据不足行为，不必猜校验器的隐藏门槛。不暴露登记/state/marker 金标；保留原决策、校验、最终输出三层记录。
- [model_graph.py](../../opsrun/model_graph.py)：validation.missing 使用同一公开次数定义，不复制另一套计数。
- [runbook](../../runbooks/diagnosis.md)：补齐两类结论的最低成功观测要求、任意工具顺序、成功空日志与缺失/失败日志的区别、30 秒当前错误条件及所需完整条款；不写当前故障或 task_id。变更后文档内容 hash/位置自然更新，旧 R7 引文仍绑定旧版，不将其误报为引用了新版本。
- [test_evidence_contract.py](../../tests/test_evidence_contract.py)：3 个回归方法验证缺复查、缺日志仍拒绝；成功读取空健康日志通过；两场景不同合法顺序通过；截取 ModelClient 真正交给 transport 的请求，确认要求与私有数据边界；原 healthy 提案在被拒后仍以 raw_proposal 保留。

模型可自由选择顺序；没有将 stub 七步设为唯一流程。仅有一次 api/dependency/HTTP 与 runbook 的 healthy 提案仍被拒；补齐复查但无日志仍被拒。健康空 events 是成功读取证据，工具失败不会伪装为这种证据。当前故障仍需 current_events 与状态/HTTP 相互支持，旧日志不单独证明故障。

## 实际验证及 R7 接收

在修改前核对 R7 transfer-manifest 的 10 项本地应用字节 hash，全部相符；四份保存结果对应正确 rules/stub 模式及两场景，stub 均 8 次决策、0 次真实模型请求；final-audit 保存三项必要字段不变、项目资源清理。R7 工程证据核验通过，可复用；未发现独立总管 R7 验收文件，不补造总管结论。没有重跑 stub 集成或以旧审计宣称当前 NAS 状态。

本地实际命令：

```powershell
.venv\Scripts\python -B -m unittest discover -s tests -v
.venv\Scripts\python -m pip check
```

**42 tests OK，0.900s；No broken requirements found**，原 39 项无回归。LangGraph 既有 future-default 警告保留。本次未出现新的测试失败、接口或环境运行失败；用户已给出的“过早 healthy 被拒”是修复前契约问题的复现依据，现纳入回归，不将它伪装成真实模型错误。

本地 [source-manifest.json](../../.runs/contract-repair-20261203/source-manifest.json) 保存新版本与 R7 部署版本对照；[validation-summary.json](../../.runs/contract-repair-20261203/validation-summary.json) 为实跑摘要，非原始 stdout。旧轮 manifest、轨迹和报告不覆盖。夹具及锁定依赖不变，修复版**未上传或远端运行**。

## 真实运行数和阻塞

本轮真实模型诊断 **0 次，NOT RUN**；新真实工具集成 **0 次，NOT RUN**；独立语义复核 **NOT RUN**。没有访问 NAS、调用 agy、读取旧 .env 或真实凭据；没有为了补齐预算而扩建 mock 平台或改变供应商验证布尔值。

检索当前会话与本项目交接后，唯一明确的真实模型调用授权仍为先前 Antigravity 一次总体复审，不能推定为 OpsRun 两任务额度。R6/R7 明确仍缺接口/型号及任务/整轮费用授权。已一次性集中询问，待补最少信息为：

1. 一个明确兼容接口地址和型号；密钥由运行环境提供，不贴入聊天或迁移旧项目凭据。
2. 批准发送合成问题、受控 runbook 和脱敏观测的范围。
3. 单任务与本轮两任务合计的调用、输入/输出/token、时间、金额或明确额度上限，以及可核实的供应商限额/当前 token 上界依据。正常路径需至少七次工具决策加一次诊断，额度应留少量补证余量；当前未代用户填写金额、上限或 provider_hard_limits_verified/byte_token_bound_verified。

具体接口未选定，故兼容性实测及是否需要最小预算适配仍待落实，不在缺授权时猜接口或进行付费探测。授权齐备后先预检当前远端身份/资源、按新指纹同步及新 state 运行两个首批场景；首次自然失败必须原样保存，必要重跑另存版本。此为后续执行前提，未列作本轮已完成事项。

本轮停在契约修复与离线验证，交回最少待补事项。审批修复、同症状异因/旧日志保留任务冻结与轻量 Git 维护都没有在本轮自动启动；不补造提交历史。请项目总管同步本轮由第三个 agent 对话执行的状态与后续授权缺口。
