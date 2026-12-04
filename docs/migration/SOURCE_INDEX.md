# 原始资料索引

接收日期：2026-12-02（Asia/Hong_Kong）。本表记录本地实际存在的路径、用途、阅读粒度和内容指纹。文档行号按 UTF-8 文本从 1 起算。哈希为本轮安全文本文件的完整字节 SHA-256；没有复制原文件内容，不涵盖 .env、凭据、数据库、虚拟环境或 Git 对象。

## 1. 版本与来源优先级

1. 当前用户指令决定本轮范围；历史文档只作资料，不执行其开发/停止/投递指令。
2. 当前源码解释实际行为；历史报告解释当时验证。规格、README、简历、辅助账本不提升为运行证据。
3. 下面的“当前工作树”不表示 Git 干净或等于 HEAD。Git 命令受权限限制，未获得 diff/status。
4. 历史提交锚点：C `55c2018`、B `611098e` 来自 `D:\worlbuddy\Aloop\PROGRESS.md:232-247` 与 `docs/EVIDENCE.md:57`。
5. 本轮只读 `.git/HEAD` 与 loose ref：C master=`d0fde801ba3785fc099668ae6968b5578904a0ed`；B main=`ac1da123551bff74184ba8f6820935bd6413cbc1`。未读取 Git config、凭据或数据库。

## 2. 文件清单

“已读”按列明粒度：AST 扫描不是完整业务审计；“已定位并哈希”不代表正文已精读。未运行项的历史通过数不当作本轮通过。

| 绝对路径 | 用途与阅读范围 | 是否读到 | 对应历史版本 | 行数 | SHA-256 |
|---|---|---|---|---:|---|
| `D:\worlbuddy\AI_Agent实习_岗位结论与项目方案_2026-11-18.md` | 长期 P1 OpsRun / P2 DocTrace；重点 L238—526，技术/风险/验收/评测 | 已读：结构与关键章节 | 2026-11-18 | 818 | `eb911c826f6a98d0f3c31453436b3515946f6ff26e2675e139f06c83edff0703` |
| `D:\worlbuddy\A路线_B路线_精简方案_2026-11-19.md` | A/B 路线选择；第八节融合映射 L223—266 | 已读：结构与关键章节 | 2026-11-19；已选 A、B 备选 | 277 | `6422a06d1a90c0e6db94d4593fbe6406203d0a04d0a9c55bdb2fcd9fb4dae91f` |
| `D:\worlbuddy\A路线_Agent执行方案_2026-11-20.md` | 历史禁用项、阶段协议、运行/审批/评测规格；重点 L1—87、172—290 | 已读：结构与关键章节 | 2026-11-20 A 执行版 | 502 | `2ddd4da129f570acb976b5c968337f876811c44de38eb69d7660bdfad8dc6d38` |
| `D:\worlbuddy\A路线_T1-T13_阶段方案_2026-11-20.md` | 阶段地图、验收与历史停止指令；重点 L1—227、257—335、417—423 | 已读：结构与关键章节 | 2026-11-20 A 阶段版 | 423 | `caa759b4ffbe5c001bfcd022cae4efc99c045e245854b28e0636050616f0ead9` |
| `D:\worlbuddy\C_AgentLoop-lite_任务清单_2026-11-19.md` | 原始 C PRD；结构扫描，重点约束/工具/恢复/评测/限制 | 已读：结构与关键章节 | 2026-11-19 原始规格；顶部指向 A 精简版 | 686 | `14ccf6172755548c0bada7b2dd62d699761553f852849d427a22729eade42fa6` |
| `D:\worlbuddy\B_DocQA-lite_任务清单_2026-11-19.md` | 原始 B PRD；结构扫描，重点约束/接口/来源/测试 | 已读：结构与关键章节 | 2026-11-19 原始规格；不能当交付状态 | 571 | `d5938353b0abe6e9728cd5898ff34580b13dfc0e9c9acddd2f8dac0aa2073b4d` |
| `D:\worlbuddy\项目复评与B+建议_2026-11-19.md` | B+ 扩范围建议及画像冲突；结构扫描/重点结论 | 已读：结构与关键章节 | 2026-11-19 被后续路线选择修订 | 215 | `733212568dad31433c463e040d08b486afb4d7e15c940a4396f8f649d4ef8f0d` |
| `D:\worlbuddy\项目重评估_开源复现路线_2026-11-19.md` | A/B/C 重评、B+ 冲突、OpsRun 不做真实 SSH；重点 L133—163、224—312 | 已读：结构与关键章节 | 2026-11-19；A 为主 | 338 | `dc349c47cfd9ec429887167a1c73bb4d77544f4702257bb80d65e84dd0b2fd76` |
| `D:\worlbuddy\TASK_LOG.md` | 根台账；结构扫描/路线变更、MEMHUB 历史与陈旧状态 | 已读：结构与关键章节 | 记录截至 2026-11-21；不是当前实现状态 | 431 | `0e9aea2e52cb4bfff2c3dc231ab76b37e33db682dd7838b473efcf2e83bd8e91` |
| `D:\worlbuddy\Aloop\README.md` | 联合交付材料；已读正文重点或主题/红线段落 | 已读：重点内容 | 2026-11-22 T12；部分口径早于专项真实模型记录 | 98 | `6f91f623fef6fe719bd141c1003fac134418c058025f6104e7c23764334f77c0` |
| `D:\worlbuddy\Aloop\PROGRESS.md` | 联合交付材料；已读正文重点或主题/红线段落 | 已读：重点内容 | 2026-11-22 T12；部分口径早于专项真实模型记录 | 257 | `d1f83db4d119865aa321591a481c849b2e6f5f1ec4941ed933b329f7349f9258` |
| `D:\worlbuddy\Aloop\docs\EVIDENCE.md` | 联合交付材料；已读正文重点或主题/红线段落 | 已读：重点内容 | 2026-11-22 T12；部分口径早于专项真实模型记录 | 57 | `6a152457d5cee1c8e8de531f463145c9579571b206d487693b443b3032b28112` |
| `D:\worlbuddy\Aloop\docs\DECISIONS.md` | 联合交付材料；已读正文重点或主题/红线段落 | 已读：重点内容 | 2026-11-22 T12；部分口径早于专项真实模型记录 | 206 | `4433454286b79a761a985cb6ca92aacd25d21c4fc297828834030aaaaca4e576` |
| `D:\worlbuddy\Aloop\docs\RESUME.md` | 联合交付材料；已读正文重点或主题/红线段落 | 已读：重点内容 | 2026-11-22 T12；部分口径早于专项真实模型记录 | 76 | `a67b80d21c5815449863ccfec0ba78544d40516b10ae9dd14269223a88bb1801` |
| `D:\worlbuddy\Aloop\docs\INTERVIEW.md` | 联合交付材料；已读正文重点或主题/红线段落 | 已读：重点内容 | 2026-11-22 T12；部分口径早于专项真实模型记录 | 233 | `c3ea6c95088d7a189d1a9a32bdf399e11c774072a7c2ad250c7405d79518a54b` |
| `D:\worlbuddy\Aloop\docs\DEMO-PORTFOLIO.md` | 联合交付材料；已读正文重点或主题/红线段落 | 已读：重点内容 | 2026-11-22 T12；部分口径早于专项真实模型记录 | 134 | `7d99dc5093d97795ff817e501a402ee1af46017593f52cf6ffce79cd504067f9` |
| `D:\Agentswork\Codex\2026-11-26\z\outputs\ASu-项目选型-主张证据账本.json` | 辅助账本；读取现有项目、框架与拟建项目条目，不替代源码 | 已读：相关条目 | last_verified/updated_at=2026-12-02 | 260 | `a1695ee88a1404c3265287f341ca9084dc1ef746584695bcc6389b4f64421262` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\__init__.py` | 源码模块；AST 结构与依赖扫描 | 已读：AST 静态扫描 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 1 | `39d70f27e2a3bd71e1c0f7c619e7955ce16659e8628ae5245b8569f783602416` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\config.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 57 | `a6eae7f5383486f8dba276c54215b121a38d9a66f5c636e512e3c7b5d475df58` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\db.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 105 | `d4f887a36dfc62eb2731909f2afcd70f8bebdfdccd69f6c16665fdb51f523014` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\errors.py` | 源码模块；AST 结构与依赖扫描 | 已读：AST 静态扫描 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 47 | `748fe924baefb11408d2ed8fa5ad6f2ddcf9903956ba906ff211950f179c1118` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\executor.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 612 | `bb656ce0db78288193783490a76184536893e26182a2217a6dc2d0d12a6746a3` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\main.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 51 | `455b71c3814e37679734c371a065fe32848a822963b1e91eea75df5ddd46ce8e` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\planner.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 180 | `7508bda4aac8c02dfe74d7a518f1fc392d21ca1b8b07b9aa69ddafa5d5f37cd5` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\registry.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 135 | `6143c4c8722055289cd9ec9ab82aacca4e9aa42c3181f6a40faf34a306b9b2f2` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\routes.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 250 | `5652555e29fadf66db15f9439d841db9aa1a58414050a9940d4b4372b07d8998` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\schemas.py` | 源码模块；AST 结构与依赖扫描 | 已读：AST 静态扫描 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 96 | `e7e7bd53c44dfca523714aa0fdc89e590092f2611c6caa70ba70b626989e7e30` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\state_machine.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 127 | `88943c9a51a15639aaf83ec96a63ea8cfbfa0b8bdceb7c2ccabd29bbfd8df3ff` |
| `D:\worlbuddy\Aloop\agentloop-lite\app\tools.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 115 | `e257157c70d60db32df7e92a1442394fc1d52a3d1e6a0401d9e37ecc38402b4c` |
| `D:\worlbuddy\Aloop\agentloop-lite\tests\conftest.py` | 测试夹具/断言；AST 数量扫描，相关恢复/模型/引用测试重点读取 | 已读：结构及相关断言；未运行 pytest | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 31 | `ca19cb89cde4bf716381aeceb47ced25cdfd6f8a885505c3437ae24153cd726d` |
| `D:\worlbuddy\Aloop\agentloop-lite\tests\test_runs.py` | 测试夹具/断言；AST 数量扫描，相关恢复/模型/引用测试重点读取 | 已读：结构及相关断言；未运行 pytest | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 631 | `fb993cbf6955d94f82115abbf281a01eec595b466dff1b38fd103135cabff921` |
| `D:\worlbuddy\Aloop\agentloop-lite\tests\test_tools.py` | 测试夹具/断言；AST 数量扫描，相关恢复/模型/引用测试重点读取 | 已读：结构及相关断言；未运行 pytest | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 141 | `ca9244032b5d06fda4c3c5657571f6a6ce2d215316358173f0983d47223a634e` |
| `D:\worlbuddy\Aloop\agentloop-lite\eval\report.md` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 50 | `ea2a3b6bb948a44498d776bd2b26be2610bc4ce9272c15b3495fc87826629c6f` |
| `D:\worlbuddy\Aloop\agentloop-lite\eval\run_eval.py` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 375 | `2e5f75ca1aeb6112991c1d86275dbfd8feced83264689af8810b00b1bdf0535a` |
| `D:\worlbuddy\Aloop\agentloop-lite\eval\run_llm_smoke.py` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 148 | `49a4eef0397ada1cbaee7e89c43971d6d2c165246eb6588d9b5eb8de2e7b25bb` |
| `D:\worlbuddy\Aloop\agentloop-lite\eval\tasks.json` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 415 | `637fc57d4b6a522e2b7397646f1ddd50ba00fd1c4135d0a303baacc5c4a09d97` |
| `D:\worlbuddy\Aloop\agentloop-lite\ui\__init__.py` | UI 模式入口与 AST；未启动 | 已读：入口/AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 1 | `bc19572f439af16ecdf7265694380f36d75cef05cafd3f0027e5d218d20f257a` |
| `D:\worlbuddy\Aloop\agentloop-lite\ui\app.py` | UI 模式入口与 AST；未启动 | 已读：入口/AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 266 | `bec3b79320db0f260ee89a77873080ce4781a103b77d02e5da3c1621c2eab04c` |
| `D:\worlbuddy\Aloop\agentloop-lite\requirements.txt` | 依赖清单 | 已读：全文 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 8 | `3e0ef61e4f39a69a3c49d03712d1edbc44ab121aeead9b71bae8215501fe17a3` |
| `D:\worlbuddy\Aloop\agentloop-lite\README.md` | 项目说明/配置定位 | 已定位并哈希；未精读 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 187 | `f6122c08f1c3a5d4a96f9b42ecea87c948b97e97d23a75c7efc8e35299a55ad9` |
| `D:\worlbuddy\Aloop\agentloop-lite\LICENSE` | MIT 许可证；已核对许可及版权通知，迁入时保留原通知 | 已读：全文 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 21 | `d143d55afe73765ff0e385f3eae95e239272973d51b38cb2c149e0d7eda57912` |
| `D:\worlbuddy\Aloop\agentloop-lite\pytest.ini` | 项目说明/配置定位 | 已定位并哈希；未精读 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 5 | `6490e18d21992b606a52857bf4d0c5c65a91168d1a16f4081dbdae259d2897f5` |
| `D:\worlbuddy\docqa\docqa-lite\app\__init__.py` | 源码模块；AST 结构与依赖扫描 | 已读：AST 静态扫描 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 1 | `d84298bdd7c496c2fb518f781f973b6bd588da4282534e6115d7b1eefd0b5f78` |
| `D:\worlbuddy\docqa\docqa-lite\app\chunking.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 69 | `3b54c7c9f9a7a4c8482ba6a625429814804e588802d4b005fff84f64eb219f35` |
| `D:\worlbuddy\docqa\docqa-lite\app\citations.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 57 | `74cfb8f453bf6b6f54f757fe28d7981c276bee58c71733d4c144205026f2a580` |
| `D:\worlbuddy\docqa\docqa-lite\app\config.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 49 | `813b1d592ebb22f8cf34c74cd93f01e6a1722c13837198e9fb261ea5b66a94ac` |
| `D:\worlbuddy\docqa\docqa-lite\app\db.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 104 | `b8c98aa6b823cb5602aa9847bd321b4ab1d453c9e1c46ff4ea7e8925f5e03f74` |
| `D:\worlbuddy\docqa\docqa-lite\app\llm.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 129 | `ff5baa4c8b511791b87068b3c8026eca2021910ef75b6fa56190f676c1864a01` |
| `D:\worlbuddy\docqa\docqa-lite\app\main.py` | 源码模块；AST 结构与依赖扫描 | 已读：AST 静态扫描 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 42 | `8fc99c89d9a9dc489246284cb49ad167da48f9cc13763011750b4ac755153f64` |
| `D:\worlbuddy\docqa\docqa-lite\app\retrieval.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 229 | `5d83524d17a185ea5155b9ebb6c27a43403e07e94309b8017481d27df252581e` |
| `D:\worlbuddy\docqa\docqa-lite\app\routes.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 462 | `69ca242885ee7a37c335d968f1df09d39ade342ba711119d13e7d252959596c9` |
| `D:\worlbuddy\docqa\docqa-lite\app\schemas.py` | 源码模块；关键调用链/接口已逐段核对 | 已读：源码重点+AST | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 73 | `d80f81d6f63154c35a452d8352bf7b17287b8598d3e7ea79a54626687febcfac` |
| `D:\worlbuddy\docqa\docqa-lite\tests\conftest.py` | 测试夹具/断言；AST 数量扫描，相关恢复/模型/引用测试重点读取 | 已读：结构及相关断言；未运行 pytest | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 20 | `eed247ba256d99cae77fa9c2485d4803cfe6f272f9a07eb2aacf667402ad33a2` |
| `D:\worlbuddy\docqa\docqa-lite\tests\test_ask.py` | 测试夹具/断言；AST 数量扫描，相关恢复/模型/引用测试重点读取 | 已读：结构及相关断言；未运行 pytest | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 196 | `03109aa95ca1b2657f1b203327cbde91d6ded83490e113d972a05f393c306b64` |
| `D:\worlbuddy\docqa\docqa-lite\tests\test_documents.py` | 测试夹具/断言；AST 数量扫描，相关恢复/模型/引用测试重点读取 | 已读：结构及相关断言；未运行 pytest | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 95 | `7b85d1b4c9636cd1bdce9a64614cc92b095d5ad0f8a1267e516e85b5c14b7c65` |
| `D:\worlbuddy\docqa\docqa-lite\tests\test_search.py` | 测试夹具/断言；AST 数量扫描，相关恢复/模型/引用测试重点读取 | 已读：结构及相关断言；未运行 pytest | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 70 | `32a2e28f5b993dd1dfc853f21ae4a88db57c39cfc1d40cebde908b5ffecbe35a` |
| `D:\worlbuddy\docqa\docqa-lite\eval\real_report.md` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 37 | `46e11883fee1dbf4ea55b703aa729f5351446e7ca9807e1c0821464860192296` |
| `D:\worlbuddy\docqa\docqa-lite\eval\real_results.json` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 285 | `b291f9437f80b2294233c2745e2379e1321d8076fcc3841e49660a9d10920562` |
| `D:\worlbuddy\docqa\docqa-lite\eval\real_tasks.json` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 114 | `2fd29e5cc2bfdd2ec66f543ffb2d177d628e39cdf586135e1e0ce99eb21a357f` |
| `D:\worlbuddy\docqa\docqa-lite\eval\report.md` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 61 | `8c212ebb6e9a0d81403916343e5d566d790b82a93057c0ddc64ce82ff805f697` |
| `D:\worlbuddy\docqa\docqa-lite\eval\run_eval.py` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 431 | `638e027d63126e4d2b83b9fd6122b6facd14e4d2c64a1d395d7c26157ebc67ff` |
| `D:\worlbuddy\docqa\docqa-lite\eval\run_llm_eval.py` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 257 | `97d5b0aaa23ce8c4188085df45af76e48c8e1205258b776566a87c9297cabb5f` |
| `D:\worlbuddy\docqa\docqa-lite\eval\tasks.json` | 评测/任务/保存结果；脚本关键评分与写入路径，JSON 结构及报告复核 | 已读：关键源码或结构/结果；未执行原评测 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 280 | `577d5441cbb300af7bba687b1bcd93ef4461203746dc9bde5ba8c52458666f62` |
| `D:\worlbuddy\docqa\docqa-lite\eval\demo_docs\handbook.md` | 合成示例文档；用于保存结果原文一致性核对 | 已读：原文核对 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 13 | `86e19a5f2756874b4ef43875f7c648fb37fe7b8a6b3ef54b9662318c959e7b44` |
| `D:\worlbuddy\docqa\docqa-lite\eval\demo_docs\security.md` | 合成示例文档；用于保存结果原文一致性核对 | 已读：原文核对 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 13 | `201d5035cc343fe42d9950678d8759be7d940d5d7b5891a57ade5ee5147af311` |
| `D:\worlbuddy\docqa\docqa-lite\eval\demo_docs\travel.md` | 合成示例文档；用于保存结果原文一致性核对 | 已读：原文核对 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 11 | `f2dd214099e134707ef64ce3c9fb7034302fed511be58857d201bc427a2629ad` |
| `D:\worlbuddy\docqa\docqa-lite\scripts\check_eval_report.py` | 辅助脚本；只解析 AST，不执行 | 已读：AST 静态扫描 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 30 | `9e1e62567f9e239023103c1a47a6691ac557cc712d7f12b1a642f01cbbeb903f` |
| `D:\worlbuddy\docqa\docqa-lite\scripts\demo_offline.py` | 辅助脚本；只解析 AST，不执行 | 已读：AST 静态扫描 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 155 | `90c498461c760e9fc50d65e6e5519ee303ec71c481ba47a68fdb1186e0f559b7` |
| `D:\worlbuddy\docqa\docqa-lite\scripts\run_tests.py` | 辅助脚本；只解析 AST，不执行 | 已读：AST 静态扫描 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 38 | `effe7902d6e188be648cf74f228d8df2acc8a76d8674fc406e0b3ec14190ca59` |
| `D:\worlbuddy\docqa\docqa-lite\requirements.txt` | 依赖清单 | 已读：全文 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 6 | `4b7ef5dfb03d5399d21caf250a0fd67c7835a67bdd8461f321918ea260db886f` |
| `D:\worlbuddy\docqa\docqa-lite\README.md` | 项目说明/配置定位 | 已定位并哈希；未精读 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 221 | `bf5c17b9a19abd7c09a0e9cb89af2e9749f0c77766f39c2c11f4c40b7c560806` |
| `D:\worlbuddy\docqa\docqa-lite\LICENSE` | MIT 许可证；已核对许可及版权通知，迁入时保留原通知 | 已读：全文 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 21 | `d3d25a70963a0b92cd1928d19873ffd423d666e0fca8087dc1fea2c0323f6866` |
| `D:\worlbuddy\docqa\docqa-lite\pytest.ini` | 项目说明/配置定位 | 已定位并哈希；未精读 | 当前工作树；HEAD 引用见下；历史验证 2026-11-22 | 3 | `6c6ccf864e8f2d2e0223ee8e39bfde660c12435aa37d81e2b14000a6bee15003` |
| `D:\worlbuddy\Aloop\agentloop-lite\docs\DEMO.md` | 演示/专项验收记录；真实模式、结果口径与已知限制 | 已读：关键段落/正文 | 2026-11-22 历史交付 | 104 | `5e76e280ed622fb587a863ce7e4a6ee4f5d3913779154d1ff5b34adfd24770fe` |
| `D:\worlbuddy\docqa\docqa-lite\docs\REAL-LLM.md` | 演示/专项验收记录；真实模式、结果口径与已知限制 | 已读：关键段落/正文 | 2026-11-22 历史交付 | 130 | `73f5f042268f454b8cd5af2f7b9e1732a038307ce38491e60f2b36d442d065e2` |
| `D:\worlbuddy\Aloop\docs\REFERENCE-C.md` | 补充参考卡/运行入口，仅定位；未执行 | 已定位并哈希；未精读 | 历史辅助资产 | 61 | `37e17dd14d40fdb9251c69ae896b4917df02560b2a9b76c286fb233d26fd4520` |
| `D:\worlbuddy\Aloop\agentloop-lite\docs\REFERENCE-C.md` | 补充参考卡/运行入口，仅定位；未执行 | 已定位并哈希；未精读 | 历史辅助资产 | 61 | `37e17dd14d40fdb9251c69ae896b4917df02560b2a9b76c286fb233d26fd4520` |
| `D:\worlbuddy\Aloop\agentloop-lite\docs\DECISIONS.md` | 补充参考卡/运行入口，仅定位；未执行 | 已定位并哈希；未精读 | 历史辅助资产 | 136 | `35bfb74c5dd3d37ae6217878dca64cd8e2de8a8d98b5280eecaa38def2216996` |
| `D:\worlbuddy\docqa\docqa-lite\docs\REFERENCE-B.md` | 补充参考卡/运行入口，仅定位；未执行 | 已定位并哈希；未精读 | 历史辅助资产 | 59 | `6c3bbc03b9bfe40be7c63aab9f136ed848089b5e805e7ceaa1ed5e836d7c601e` |
| `D:\worlbuddy\Aloop\run-tests.ps1` | 补充参考卡/运行入口，仅定位；未执行 | 已定位并哈希；未精读 | 历史辅助资产 | 11 | `c62cd99e5f9a3e814eccfc73c1eea49223317e1f2b49f1604e62bd1e841986ef` |
| `D:\worlbuddy\docqa\run-tests-b.ps1` | 补充参考卡/运行入口，仅定位；未执行 | 已定位并哈希；未精读 | 历史辅助资产 | 7 | `9c6e7005bff39e2f6fb72e1ab6e075d939ad073633061961e5fe3e30cb8f6228` |

## 3. 目录与缺失/纠正项

| 路径/入口 | 本轮结果 |
|---|---|
| `D:\Agentswork\Codex\OpsRun` | 初始目录未列出已有项目文件；本轮仅新增 docs/migration 四份文档 |
| `D:\worlbuddy\Aloop\agentloop-lite` | 找到源码、tests、eval、UI、LICENSE、依赖与交付文档 |
| `D:\worlbuddy\docqa\docqa-lite` | 找到源码、tests、离线与真实模型任务/结果/报告、合成语料 |
| `D:\worlbuddy\Aloop\docs\INTERVIEW\.md` | 提供路径写法不对应实际文件；已找到并读取同名 `D:\worlbuddy\Aloop\docs\INTERVIEW.md` |
| `D:\worlbuddy\Docqa` / `D:\worlbuddy\docqa` | Windows 大小写变体；索引用实际目录 docqa，Linux 迁移需统一 |
| `D:\worlbuddy\agentmemory`、`D:\worlbuddy\_agentmemory` | 只定位；不读取真实记忆数据；MEMHUB 语义以用户定义为准，未做源码审计 |
| `D:\AGENTS.md`、`D:\Agentswork\AGENTS.md`、`D:\Agentswork\Codex\AGENTS.md`、`D:\Agentswork\Codex\OpsRun\AGENTS.md`、`D:\worlbuddy\AGENTS.md` | 逐项检查未找到；rg 在旧根目录未找到 AGENTS.md |
| Ubuntu / Antigravity | wsl 列表退出 1，提示 WSL 未安装；本机无名称匹配的 Antigravity 进程。未获得远端主机/协议，未建立连接 |

## 4. 读取与写入边界

- 未读取、复制、输出 .env、密钥、真实 DB 内容、SSH 配置或其他凭据；没有批量复制目录、虚拟环境或依赖。
- 本轮只运行 AST/JSON 审查、基于原纯函数的内存合成数据冒烟、只读文件指纹/元数据检查。两次临时核验脚本错误及修正结果见 CURRENT_BASELINE。
- 原 pytest、原 eval、服务/UI、Docker 与真实模型调用均未运行；旧报告保持历史日期与口径。
- 迁移产物只写入 `D:\Agentswork\Codex\OpsRun\docs\migration`，包括本索引及 CURRENT_BASELINE、REUSE_MAP、OPSRUN_SCOPE_DRAFT。
- 文件指纹在交付前重新比对，81/81 与建索引时一致；结论范围只覆盖本表所列文件，不能证明未读取的文件或旧仓库整体无变化。

## 5. 2026-12-02 后续交接增量

第 1—4 节为当日初次接收快照：当时 AGENTS.md 不存在、远端入口未知；以下新增文件已补齐入口和范围信息，旧快照不再作为当前目录或远程状态结论。原 81 份资产哈希保留为历史指纹，不以新增文档冒充源码实现。

| 绝对路径 | 阅读状态与版本 | SHA-256 |
|---|---|---|
| `D:\Agentswork\Codex\OpsRun\AGENTS.md` | 已读全文；2026-12-02 新交接 | `0c783b01c9f016a04f8f4a720f5985bb2b9251cb207375c33b3f1a38d966c18a` |
| `D:\Agentswork\Codex\OpsRun\README-EVALUATION.md` | 已读全文；2026-12-02 新交接 | `c62fe4401c6e5f53e2c32d1880c4add6c1ca82a6b9c2d9757ef1edb398734aa2` |
| `D:\Agentswork\Codex\OpsRun\README-REMOTE-UBUNTU-ANTIGRAVITY.md` | 已读全文；2026-12-02 新交接 | `3a3af70e73fbfde849c3064fa9333d37629d7d27e503315b1b15ac0de4ecb7ef` |

SSH、agy CLI 帮助与模型列表可用，依据新远程交接与用户确认；本次未重探远端，本日尚未 Agent 对话。最小任务评测已纳入 OpsRun，复杂策略实验后置。

当前实际目录、职责和下一阶段阻塞见 [FRAMEWORK_HANDOFF.md](D:/Agentswork/Codex/OpsRun/docs/FRAMEWORK_HANDOFF.md)；本次仅新增该交接说明并更新迁移文档，没有创建 opsrun/、eval/ 或 experiments/ 实现目录。
