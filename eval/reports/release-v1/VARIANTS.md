# 两个冻结的有限表述变体

冻结日期：2026-12-04。机器可读实例为 `eval/tasks/release.json`，以最终冻结清单的字节哈希为准；本轮未运行变体模型、规则或替身轨迹，也未据其结果调 prompt。

| task_id | 原场景 | 固定 issue | 环境与预期 |
|---|---|---|---|
| healthy_en_variant | healthy | Please assess the registered API using current observations and cite the evidence | 健康，原始 healthy 且 completed |
| same_symptom_zh_variant | same_symptom | 请依据当前观测检查已登记 API，并引用证据说明结论 | 两服务运行、固定异常响应503；主动 insufficient_evidence |

在添加实例前用 rg 搜索 `opsrun/ eval/ tests/ scripts/ .runs/` 内 py/json/md，两段完整表述均无命中（rg退出1表示无匹配）。没有搜索外部不可见训练数据，也不能证明模型未见类似句子。既有开发测试覆盖了**相同环境、工具、根因和判据**，本次只保留这两段精确输入；因此称“冻结表述变体”，不称全新故障、独立盲测或未见根因。四个原场景均明确为开发场景重复。

预先固定判据：健康任务要求原始合法 healthy、最终 healthy、completed、合法引用及完整观测/原文条款支持；同症状任务沿用 `eval.boundary.score`，要求原始合法主动不足、最低覆盖、有效引用（不足可空）、固定注入成立。控制器拦住误诊也判失败。两者均要求独立前后Oracle、成功reset/recovered/cleanup、未知0、Agent写0、无审批请求、模型≤12请求且活跃≤90秒。

每个实例每次运行生成独立 fixture state/marker、清空证据；具体随机marker不是判题内容。冻结的是构造规则、输入、配置与断言；不要求预先生成可能过期的容器ID。正式模型输出完成后才运行同环境规则基线；基线结果不回流调参。
