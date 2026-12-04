# 首次真实模型只读运行

2026-12-03（Asia/Hong_Kong）。本轮由工作区第三个 agent 对话接续，项目总管 agent 未参与，请总管同步本报告与当前状态。依用户后续明确授权完成最小适配和首次运行：**健康 × 1、依赖停止 × 1，共 2 个真实模型任务、5 次确认请求；两任务均在协议/参数护栏停止，未形成诊断提案。没有重试或追加轮次，没有诊断成功成绩。**

## 实际适配与授权

- [model_client.py](../../opsrun/model_client.py)：真实模式的密钥只通过 api_key_file 指向 `/home/siencloud/.config/opsrun/deepseek-api-key`。读取时验证 regular file、0600、当前账户 owner、大小和格式，用 O_NOFOLLOW 打开；密钥只放入传给模型 worker 的独立 env 字典，未写父进程 os.environ、请求 JSON、配置、轨迹或报告。没有旧 .env/凭据回退。
- [公开配置](../../config/deepseek-readonly.json)：用户授权的合成数据、12 请求/任务、24/整轮、输入 16 KiB、输出 max_tokens=512、请求 15 秒、任务 90 秒。provider_hard_limits_verified 与 byte_token_bound_verified 如实为 false；app_side_stop_controls=true，不再以虚假的外部保证为闸门。整轮 200k token 与 US$1 仅作事后参考，既非服务端限额，也非实际扣费保证。
- 实际接口 `https://api.deepseek.com/chat/completions`，型号 `deepseek-flash`。根据当日[官方型号及价格](https://api-docs.deepseek.com/quick_start/pricing/)选择当前低价通用型号；[官方接口](https://api-docs.deepseek.com/api/create-chat-completion)支持 thinking disabled、stream=false、json_object。没有把历史 deepseek-chat 名称或 Antigravity 入口当作本次接口。
- 每次显式发送 `thinking={"type":"disabled"}`、`stream=false`、`response_format={"type":"json_object"}`。只接受 stop 的非空可解析 content；空内容、空白、非法 JSON、截断/non-stop completion 保存原始 content、usage、finish_reason 和错误后停止，不重试。没有开放服务端 web 工具或任何自主 shell。
- [first_model_entry.py](../../scripts/first_model_entry.py)：可信控制端运行两个场景，两个客户端共享同一整轮请求账，先计 dispatch attempt 再调用 worker，最多 24；每任务原四只读工具及其调用预算继续受限。Oracle 在模型前后及恢复阶段独立运行，其答案/marker 不进入模型上下文。凭据路径/配置在控制端，密钥不持久化。

应用能保证的是本次执行路径的请求数、序列化输入大小、输出参数、父进程施加的请求/任务停止条件；不保证供应商实际收费或真实 tokenizer 总量，200k/US$1 也不作为伪造的硬拦截。被中断的外部请求可能已计费，原有未知请求语义保留。本次没有请求结果未知。

## 离线验证与版本同步

原 42 项回归保留，新增 4 个方法覆盖：密钥只进入 worker env、权限/owner/路径错误拒绝、空/非法/截断不重试、共享 24 次整轮上限及输入限制。使用假的文件 descriptor/内容和 mock worker，没有在本地读取真实密钥。

实际命令 `.venv\Scripts\python -B -m unittest discover -s tests -v`：**46 tests OK，0.957s**；`pip check`：No broken requirements found。原 LangGraph future-default 警告仍保留。原始输出：[local-unittest.json](../../.runs/first-model-20261203/local-unittest.json)、[local-pip-check.json](../../.runs/first-model-20261203/local-pip-check.json)。没有安装或升级依赖。

按 R7 流程，执行前核验 SSH 主机/账户、daemon、项目目录、active registration hash、空项目/18765 端口、原应用身份与锁定依赖；额外仅 lstat 授权密钥文件的类型/权限/owner，不输出内容。默认沙箱 SSH 被拒后使用工具网络审批，未改远端权限。

仅同步 12 个必要文件：opsrun、runbook、锁文件、公开配置和一次性运行入口。替换前备份原 R7 的 diagnose.py、model_client.py、model_graph.py、runbooks/diagnosis.md 四份；逐文件核对备份/前后 hash，拒绝未知远端改动。eval 不变，原夹具 bundle 保持 `bb0b57c72f4f3624ab457802bf6d6e7ec32a542bc679165bf14bf3c4e511dd4c`。新应用 manifest 附于新的登记副本，两个场景各新 init/state/marker，历史 R7 state/报告不覆盖。

证据：[上传清单](../../.runs/first-model-20261203/upload-manifest.json)、[远端前后 hash](../../.runs/first-model-20261203/remote-evidence/transfer-manifest.json)、[本地完整源码清单](../../.runs/first-model-20261203/source-manifest.json)、[预检](../../.runs/first-model-20261203/remote-evidence/preflight.json)。运行入口为 [first_model_integration.py](../../scripts/first_model_integration.py)，远端控制端为 [first_model_remote.py](../../scripts/first_model_remote.py)，本轮执行一次 execute、一次 collect，没有覆盖或重放。

控制端模板执行时保留了 R7 的旧注释“never calls a model”，实际已调用本轮模型入口；运行后只改正此注释，没有重跑。与远端 controller_sha256 一致的原执行模板另存为 [executed-first_model_remote.py](../../.runs/first-model-20261203/executed-first_model_remote.py)。部署应用的 12 个文件 hash 未变化；原源码清单保留运行版本，注释修正不冒充执行版本。

## 首批结果与原始失败

| 场景 × 次数 | 确认模型请求 | 实际只读工具 dispatch | 诊断阶段耗时 | 结束原因 | 原始诊断提案 |
|---|---|---|---|---|---|
| 健康 × 1 | 3 | 2 | 2.892 秒 | invalid_tool_or_parameters | null：未提交诊断 |
| 依赖停止 × 1 | 2 | 1 | 2.264 秒 | invalid_plan | null：未提交诊断 |

两场景共 5 次请求全部 HTTP 200、finish_reason=stop、JSON 可解析，接口未出现认证、空内容、截断或解析失败。响应 model 为 deepseek-flash，返回 system_fingerprint=`bc19ba97cbe016479903222bb1578db6`；这只是实际返回标识，不据型号文档推定已独立验证内部权重版本。请求输入最大 2,953 / 2,778 bytes；各次客户端时延约 0.702—1.236 秒，无超时，无隐藏重试，实际量均在本次应用侧上限内。

健康场景前两次分别读取 api、dependency 状态。第三次原始决策：

```json
{"type":"tool","name":"inspect_service","args":{"service":["api","dependency"]}}
```

service 要求单个白名单字符串，数组被校验拒绝，**没有第三次工具 dispatch**。原始错误保留在 raw_decisions 和请求 raw_content 中，final_result 是系统收口的证据不足，不能称为模型主动拒答。

故障场景先读取 api 状态，第二次原始决策：

```json
{"type":"json_object","args":{"service":["dependency","api"]},"name":"inspect_service"}
```

决策 type 只允许 tool/diagnosis，故先在结构校验处拒绝，**没有第二次工具 dispatch**。JSON Object 的 API 输出格式不等于本应用允许的决策 type。

分类复核：这是两项**模型决策/参数契约违例与护栏拦截**，不是环境失败、HTTP 接口失败、根因误诊或诊断引用不支持。当前工具契约以简写枚举表达 service，存在表达歧义的可能；只能确认这些输出违反现行校验，不能把原因全部归于模型故障诊断能力。两任务尚未走到 HTTP/logs/runbook 的完整取证，更没有可评诊断正确性或引用支持的 raw_proposal；未用 final_result=insufficient_evidence 掩盖这一事实。没有为了追求通过而接受批量参数、扩大工具或自动纠正模型决策。

原始证据：[healthy-model-result.json](../../.runs/first-model-20261203/remote-evidence/healthy-model-result.json)、[fault-model-result.json](../../.runs/first-model-20261203/remote-evidence/fault-model-result.json)。raw_decisions/raw_proposal、validation、final_result、模型元数据和工具 trace 分开留存。[review.json](../../.runs/first-model-20261203/review.json) 为 Codex 工程复核，不是独立人类盲评；无诊断提案，因此诊断正确性与引用支持为不可评，不统计为正确诊断。

## usage、事后估算与 Oracle

[round-summary.json](../../.runs/first-model-20261203/remote-evidence/round-summary.json) 保存实际 API usage：prompt **2,989**，completion **98**，total **3,087 tokens**；5 次都有 usage、没有未知请求。实际 API usage 不由模型 content 自报。

按公开 Flash 峰值缓存未命中输入 US$0.30/M、输出 US$1.20/M，把全部输入保守视作未命中，事后参考估算 `(2989×0.30 + 98×1.20)/1e6 = US$0.0010143`。实际 API 有缓存命中，实际账单/账户余额未查询，**金额仍非实测扣费**；没有把约 US$1 参考或 200k token 参考写成供应商硬限额。本次未追加少量重复试验，也未为了耗尽授权而继续请求。

健康与故障的独立 Oracle 前置、模型结束后同状态后检、reset 后 recovered 检查均 passed；模型判断失败不改变真实环境的金标或 Oracle 结果。阈值继续连续 3 次、间隔 2 秒、单请求 2 秒、窗口 30 秒、prepare/reset 60 秒，没有降低。

两个 completion 的 primary_error/reset_error/cleanup_error 都为空——它们描述执行/清理过程，不代表模型诊断成功。每轮已按完整 ID reset、独立检查后 cleanup。最终[审计](../../.runs/first-model-20261203/remote-evidence/final-audit.json)确认项目容器/网络无残留、18765 无监听、三项既有服务的必要身份/运行字段不变、active registration 字节与夹具 bundle 不变；Firefox 原先停止，未被启动。镜像/缓存保留，没有 prune、系统包安装、网络/防火墙或既有服务修改。

## 剩余事项与交接

首次真实接口与预算授权已按本轮用户指令落实，不再把它们笼统写成缺失；**未获得服务端硬限额或 tokenizer 上界证明，也没有伪填其布尔值**。实际首批失败需要后续围绕明确的参数类型和决策封装表达做局部复核；若再运行，应另存 prompt/源码/config 版本、新 state 和结果，保留本批失败，不能替换成本批成功。

本轮没有接 start_dependency、审批持久化/修复、保留场景、Git 或多模型比较。没有额外调用 agy。请项目总管同步：本轮来自工作区第三个 agent 对话，已完成两场景首次真实请求与失败证据留存，未进入审批修复；先复核当前失败，再安排后续工作。
