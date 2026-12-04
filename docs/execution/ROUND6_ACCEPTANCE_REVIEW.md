# 第六轮总管验收

日期：2026-12-03（Asia/Hong_Kong）。最新结论：**预算类型 P2 复审通过，第六轮按本地实现/离线验证范围关闭。** 第 1—5 节保留初次验收及当时问题，第 6 节为关闭依据。不重开 Gate 1 或第五轮，不扩大场景、模型或平台。真实模型、远端新循环工具集成、独立语义复核仍为 NOT RUN。

## 1. 交付范围与源码复核

- [model_graph.py L25—80](D:/Agentswork/Codex/OpsRun/opsrun/model_graph.py:25) 使用真实 LangGraph plan→tool→plan、submit→END 条件循环，模型决策与工具 dispatch 分离；规则基线仍固定，不嵌套旧 executor。决策/工具/步骤预算及重复决策停止均有代码与离线覆盖。
- [diagnose.py L99—150](D:/Agentswork/Codex/OpsRun/opsrun/diagnose.py:99) 保留先发生的 tools.last_stop；已终止时跳过额外 planner；规划异常独立记录。此前停止原因覆盖问题已按第六轮范围解决。
- [model_graph.py L86—112](D:/Agentswork/Codex/OpsRun/opsrun/model_graph.py:86) 分别保存 raw_decisions/raw_proposal、validation 和 final_result，独立评分明确 NOT RUN。原始误诊不会仅以拦截后的“证据不足”掩盖。
- [model_client.py L34—108](D:/Agentswork/Codex/OpsRun/opsrun/model_client.py:34) 单次请求、不执行工具、不自动重试；调用/预留/实际 usage 区分；真实请求由一次性 worker 施加墙钟上限。真实模式、注入模式和未知请求状态区分明确，mock 的 request_sent 不作为实际联网证据。
- [tools.py L88—104](D:/Agentswork/Codex/OpsRun/opsrun/tools.py:88) 有界回看 300 秒并标记 30 秒内 current_events；旧日志不能单独支持当前故障。该时间戳解析仅适用于当前 fixture UTC 格式，未远端重测，不外推为通用日志兼容性。
- [cli.py L21—34](D:/Agentswork/Codex/OpsRun/opsrun/cli.py:21) 真实模型配置缺失在读取 Docker 登记前失败，不降级 stub；模型没有接收 registration/state、marker、Docker 能力或 Oracle 结果。

以上接受的是实现与离线分支，不是已证明真实模型能自主诊断。规则断言与受控 runbook 校验仍限制本版结论，不宣称通用语义评分或图优于规则。

## 2. 本次实际测试与依赖检查

执行现有 `.venv`：

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
```

结果：**36 tests，OK，0.824s；No broken requirements found**。原 27 项保留，新增 9 项方法内包含多个 subTest，不将 subTest 或重复运行冒充独立场景。LangGraph future allowed_objects 默认值警告保留，没有新装依赖。

原始输出：[unittest.json](D:/Agentswork/Codex/OpsRun/.runs/round6-acceptance/unittest.json)、[pip-check.json](D:/Agentswork/Codex/OpsRun/.runs/round6-acceptance/pip-check.json)。

## 3. 必须补修：模型请求次数上限接受小数（P2）

来源：[model_client.py L28—32](D:/Agentswork/Codex/OpsRun/opsrun/model_client.py:28)、[L37—40](D:/Agentswork/Codex/OpsRun/opsrun/model_client.py:37)。所有预算统一允许正的有限 int/float，但 max_calls 是离散次数上限。配置 1.5 会通过真实模式初始化，比较 `len(records) >= 1.5` 则允许第二次尝试，违反配置表达的上限。

本次使用注入 transport，连续调用两次，得到：

```json
{"configured_max_calls":1.5,"injected_dispatch_count":2,"request_attempts":2,"network_calls":0,"real_constructor_accepted_fractional_limit":true}
```

真实构造校验探测仅使用临时环境占位 key、example.invalid 端点和 mock/注入，不发送网络请求、不读取实际凭据。证据：[budget-probe.json](D:/Agentswork/Codex/OpsRun/.runs/round6-acceptance/budget-probe.json)。

最小修复：max_calls 必须为正整数并拒绝 bool，不使用静默取整。相同模型配置中的 max_output_tokens、max_total_tokens、max_input_bytes 亦属于整数计数/大小，明确类型；timeout_s 和有明确含义的 quota unit 可保留正有限数。缺失、0、负数、NaN/Infinity 与非法类型要在请求前失败。

补回归验证小数上限不会进入 transport/worker，整数上限 N 恰好最多 N 次 dispatch、N+1 被拒，真实配置初始化与 injected 模式一致。无需真实请求、预算系统重写或新评测平台。

## 4. 版本与未运行边界

- 当前版本清单：[source-manifest.json](D:/Agentswork/Codex/OpsRun/.runs/round6/source-manifest.json)，记录应用、runbook、测试和依赖 13 个文件。验收交付前核对；不覆盖旧 R5/P2 manifest 或远端历史轨迹。
- eval 夹具 bundle 应继续为 `bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c`，本轮不改夹具、网络、配额或 NAS 服务。
- 本次未上传/部署第六轮代码、未读远端服务数据、未调用 agy 或真实模型，也未做独立人类语义复核。两个 stub 示例不是新增真实 IO。
- provider_hard_limits_verified / byte_token_bound_verified 等布尔配置只是要求操作员确认，不能自证供应商限额或 tokenizer 上界；quota unit 尚未绑定真实计价。真实模式保持待明确接口、数据范围、预算与相关证据后再运行，不以本报告批准费用。
- 无需为了关闭本地阶段重新跑所有远端夹具；下一次真实工具运行应单独按本轮新源码指纹核对。

## 5. 关闭条件与下一轮

只修第 3 节的预算类型/边界并补有意义回归，确认原 36 项无回归及 manifest 更新后，交总管复审关闭第六轮。不开展审批修复或模型调用，不重做 Gate 1/第五轮。

关闭后再落实单模型接口与费用授权，或在已有资源范围内验证新循环与真实只读工具的组合；具体真实模型成功、远端集成和语义评测结果须分别留存，不能沿用旧轮成绩。

## 6. 预算 P2 复审与关闭（2026-12-03）

总管确认 [model_client.py L16—26](D:/Agentswork/Codex/OpsRun/opsrun/model_client.py:16) 在真实模式授权/凭据读取前共用类型校验：四个次数/大小字段只接受正整数，拒绝 bool、浮点数及其他非法类型；timeout/quota 字段保留正有限整数或小数，无静默转换。只改构造期校验，没有重写预算系统。

### 实际测试与依赖检查

总管重新运行完整测试：**39 tests OK，1.921s**；pip check：**No broken requirements found**。原 36 项保留，新增三项回归方法验证真实/注入两入口的非法类型、连续量小数、N=1/2/3 次数边界；真实 worker 和凭据 lookup 均由 mock 代替，不存在真实模型请求。原 LangGraph future-default 警告继续保留。

原始输出：[budget-fix-unittest.json](D:/Agentswork/Codex/OpsRun/.runs/round6-acceptance/budget-fix-unittest.json)、[budget-fix-pip-check.json](D:/Agentswork/Codex/OpsRun/.runs/round6-acceptance/budget-fix-pip-check.json)。

### 原反例与完整性

总管单独重放 max_calls=1.5：真实构造入口和注入入口均在初始化阶段抛 ValueError；transport、worker、凭据查询均未发生。记录见 [budget-fix-probes.json](D:/Agentswork/Codex/OpsRun/.runs/round6-acceptance/budget-fix-probes.json)。

[local-budget-fix-manifest.json](D:/Agentswork/Codex/OpsRun/.runs/round6/local-budget-fix-manifest.json) 的 15 个当前文件指纹一致，所列原始 5 份证据 hash 未变，eval 夹具 bundle 也未变。仅原有 model_client.py 源码变化，另新增测试和更新交接；总管未改应用代码。

### 关闭界限与接续

预算类型 P2 关闭，第六轮本地交付通过。修复版未上传；没有远端工具集成、真实模型或独立语义复核通过结论，旧 R5 四份真实轨迹仍不能归入新版本。无需用重新做 Gate 1 或开启付费模型来关闭本地补修。

下一阶段可先将本地最新只读循环与已登记 NAS 测试栈进行 stub＋真实工具集成，在同一健康/依赖停止两场景分别保存规则与新循环结果；不扩资源/任务或接审批修复。同时集中落实模型接口、合成数据范围与任务/整轮预算，未落实前真实模型保持 NOT RUN。本次复审到文档更新停止，不自动执行下一轮。
