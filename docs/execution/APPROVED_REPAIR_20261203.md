# 审批修复阶段：本地完成，真实验证待批准

任务 OPSRUN-APPROVED-REPAIR-20261203-01，2026-12-03（Asia/Hong_Kong）。本轮完成本地实现与离线回归；没有SSH、凭据读取、真实模型或真实Docker操作。新增真实请求0，累计仍52，下一序号53。不能把本地替身结果当成真实审批修复成绩。

## 上阶段定向接收

已定向读取上一批末账、成功提案及引用原文、9份Oracle回执和最终清理，核对保存部署manifest-v2与关键部署文件关联。累计序号28–52均returned、无未决；故障提案dependency_stopped及健康提案healthy的引用重新通过当前证据判据。保留首次loop_detected、fault遗漏清理、健康build冲突（0模型调用）和后续reset/recovered/cleanup连续记录。接收的是保存证据，不代表当前NAS状态已新探测。新目录receipt.json保存接收结论；不遍历全部历史hash、不重跑真实诊断。

## 实际实现

- opsrun/repair.py：仅支持start_dependency。只对合法且受证据支持的dependency_stopped生成请求，重新检查引用子集的观测及完整runbook条款；不信任模型的approved字段。请求绑定action_id、task/诊断run、完整诊断摘要、源码版本、动作参数摘要、登记指纹、daemon、完整依赖ID、项目、容器/镜像/网络与私有marker摘要，默认有效期1小时。
- opsrun/model_graph.py：在原诊断图内增加finalize和repair_request节点。默认只读行为保留；选择repair后也只生成pending请求，不执行。resume_repair由LangGraph编排派发与独立Oracle验证，不再次调用模型。
- opsrun/repair_cli.py：show/approve/reject/execute/reconcile窄入口。交互批准须输入具体action_id和request SHA256；非交互stdin拒绝批准。控制端API也要求具体摘要与审批来源，测试明确标记simulated/test approval；本地可信账户是身份边界，没有新增身份平台或签名系统。
- SQLite BEGIN IMMEDIATE与FULL同步提交审批状态和派发资格；派发前持久intent。重复或并发执行只允许一个调用获得资格。整批DB最多一次启动派发，包含未知占额；不依赖执行后计数。完成重放返回保存状态，intent/unknown永不自动重发。其他未知动作阻断新请求及其他已批准请求。
- 写前重验登记、daemon和完整资源归属/身份，校验批准摘要、参数、有效期及当前依赖状态。目标变化阻断；已经运行记no_op，不归因于Agent。写调用使用Docker.action('start', exact_id, deadline)，单独15秒，不经过Tools.call重试。
- start明确返回后，独立Oracle按原marker和连续3次成功要求检查恢复，30秒内完成；检查先于任何fixture reset。失败记unverified，不重复启动。原始Oracle结果留在私有DB，公开视图只显示脱敏样本。
- scripts/repair_support.py：清理与业务结果分开，覆盖ready/fault/已知失败状态；未知写或清理超时隔离，先对账。Fixture.reset仍是夹具恢复，不计Agent动作。

SQLite DB及登记/state只由可信控制端维护，不抵御同权限用户篡改整个数据库或绕过控制器；请求摘要用于绑定和检测改动，不是密码学身份认证。持久化保证本控制器不重复派发，不承诺外部副作用exactly-once。intent后崩溃只能读精确目标状态并保留归因未知，不能靠running状态声称恰好执行一次。未知保持阻断，需要人工对账与决定安全清理。不得换DB清零续跑；同一绑定不会创建第二动作。

## 本地验证

新增18项注入测试，观察真实调用列表及SQLite持久状态：精确ID一次start、独立3次恢复、healthy/证据不足/伪造引用零请求、拒绝/过期零写、目标/登记/daemon变化、参数篡改、重复/并发批准执行、等待后重启、intent前后崩溃、回执丢失、写超时、未知禁止重放/替代、整批一次写上限、Oracle失败不判成功，以及fault/拒绝/失败清理分离。没有真实IO或真实人类审批。

定向初测16项通过；完整回归先76项、补批次上限后77项通过（4.135秒）；最后公开视图脱敏变更的定向18项通过（1.929秒）。原59项均在完整回归中实跑通过。pip check无冲突；没有升级依赖。原始输出保留在同一证据目录tests-*.txt和pip-check.txt；最终文件指纹与差异见source-manifest.json及diffs。

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_repair.py -v
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -m pip check
```

下列是获批后在已核验NAS项目中的实际CLI模板，R/S/C/O/DB/T由控制端绑定本批登记、state、批准配置、输出、账户及task_id，A为生成的具体action_id；不复用旧入口或账户。

```sh
python -B -m opsrun.cli --mode model --model-config "$C" --registration "$R" --state "$S" --output "$O" --repair-db "$DB" --task-id "$T"
python -B -m opsrun.repair_cli show --database "$DB" --registration "$R" --state "$S" --action-id "$A"
python -B -m opsrun.repair_cli approve --database "$DB" --registration "$R" --state "$S" --action-id "$A"
python -B -m opsrun.repair_cli execute --database "$DB" --registration "$R" --state "$S" --action-id "$A"
```

模型诊断活跃限时90秒，审批等待单列1小时；恢复执行与Oracle分别重新计15/30秒，不消耗模型等待时间。CLI execute不会reset；测试控制器在业务结果保存后调用独立清理辅助函数。生产阶段传输入口及共享模型账需按新授权冻结适配，不能原样执行历史账户脚本；本轮可审查的是实际审批控制器、CLI、图与离线证据。

## 一次集中新增授权申请

申请原NAS主机、用户和/home/siencloud/opsrun-fixture-r2-v01原登记两服务内：必要只读预检、备份传输新增/变更源码与窄批次入口、build/prepare、新state及依赖停止注入、真实模型诊断、明确批准后的Agent精确start_dependency、独立恢复后检，以及最后reset/recovered/cleanup和审计。沿用API仅127.0.0.1:18765、dependency无发布端口、原CPU/内存/PID和bridge边界；不碰其他NAS服务、主机权限、防火墙。普通bridge不保证出站阻断。

新增模型最多24次：故障诊断最多一次12请求，健康无写对照最多一次12请求；不加探测、不保留第三任务或无限失败重跑。历史52单列，累计最多76，下一序号53。沿用deepseek-flash原接口及0600credential，输入16KiB、输出512、请求15秒、模型任务90秒及原工具上限；仅发送合成问题/受控观测/runbook/契约。新增请求、未知分别持久计账。token/费用仅事后参考。

Agent启动整批最多1次，未知也占额；fixture动作单列。故障生成具体请求后，向用户展示脱敏目标、结论、证据摘要、action_id、request SHA256及有效期。用户在交互CLI输入精确确认，或在聊天明确批准展示出的action_id+SHA256后，可信控制端如实记user-chat来源及该条批准记录，再恢复执行。预算授权不替代这次具体目标审批；此前不能写approved=true。拒绝或等待超时不发start，保存业务结果后按授权清理。

获批后在同一任务连续完成传输入口适配与定向检查、预检、诊断、具体目标审批步骤、单次启动、Oracle、健康对照与清理。新范围/预算未批不连接NAS；请求或写未知、资源身份/端口冲突、无法安全清理或需变更判据时停止受影响部分并报告。普通本地修复及已授权正常步骤不再逐项问。

当前待批原因来自交接文件第1/7节对新增真实写动作与新模型批次的明确限制，不是重复索取上阶段许可。全部真实结果、Oracle在reset前的结果、真实人类审批成绩、写意图/回执目前均为未运行。

## 后续用户批准（真实验证可接续）

用户随后向本聊天转达上述集中请求并明确回复“关于执行者的请求，我批准”。原栈必要传输/准备/注入/清理、新增最多24模型请求及整批最多1次Agent精确启动已获批准。历史52保留、下一序号53、累计最多76。上文待批/未运行为提交方案时状态；本次仅记录批准，尚未新增真实运行。

具体 action_id 与 request SHA256 生成并展示后，仍按该已批准方案由用户逐动作明确确认；本次范围批准不替代具体目标审批。完整执行接续见 [真实验证批准记录](../../opsrun/handoffs/APPROVED_REPAIR_REAL_AUTHORIZATION_20261203.md)。执行者无需重复询问整批范围与预算，继续入口适配、预检和真实验证。

## 集中方案获批后的真实执行：等待具体动作批准

用户已批准 [真实授权文件](../../opsrun/handoffs/APPROVED_REPAIR_REAL_AUTHORIZATION_20261203.md) 的整批范围。新增生产窄入口位于原证据目录real/，远端对应原项目内同任务real子目录，未覆盖本地交付。RepairLedger从历史52、新增0起算，故障/健康各12、整批24；已持久化的故障任务标记阻止重复启动。新入口覆盖fault清理、未知夹具回执阻断以及审批等待超时。定向3项通过（0.222s）；第一次账户测试因Windows沙箱临时路径原子替换报WinError650，改在项目.runs临时目录后通过，失败输出保留。既有77项和最终18项结果沿用上节，本次未重复全量。

已完成当前NAS身份、daemon、active registration、资源/端口空闲、磁盘、凭据身份0600及锁定依赖预检；保存真实根部署指纹并备份，冻结应用写入项目内新目录。已进行唯一一次故障诊断：9请求、8工具、11.199秒，合法dependency_stopped，全部引用/观测/完整条款校验通过。模型首次及最终提案相同，没有校验后追加请求。当前新增9、累计61/76，序号53–61均returned，无未知；健康尚未运行。

同一执行者核对：e1 API运行，e2/e3依赖停止，e4当前错误日志包含dependency_connection_error，e5/e6 HTTP503且dependency_unavailable，e7检索原文切片覆盖三条完整条款，e8为再次检索。首次/最终提案引用e1–e8。独立故障Oracle前后均通过，不能代替主张复核。原始响应、usage、提案、证据、账与预检在real/remote-evidence/；pending-verification.json保存复核摘要。

当前唯一动作请求：action_id=666279e71b8f47c2a9a9f5ae7cc44b1e，request SHA256=7b4347a7f2cb65773d5a791969a1f8f4923aecc4d6ae522b485359a7d9d18b94，start_dependency目标完整ID=6dbcf20f31ea3f4e5f28aaf727194f1b3010917c1ad0211417e82a11ed326ae4，项目opsrun-r2-fixture-v01。有效期至2026-12-04 00:02:08 +08:00。审批为pending，批准来源为空，真实Agent写派发0；通过只读SQLite核对、守护PID存活及远端冻结文件逐项一致检查。

按授权文件保留的具体动作审批步骤暂停业务执行。当前测试栈仍存在（API运行、依赖停止、loopback18765监听），尚未reset或宣称修复成功。pending-audit确认既有服务、登记及原部署不变。守护将在1小时有效期届满后将未批准请求记过期并reset/recovered/cleanup，保存到期审计；不派发Agent启动、不自动消耗健康模型预算。收到用户对具体action_id+摘要明确批准后，将记录真实user-chat原文，重新核验目标和有效期，接续单次启动、reset前独立Oracle、清理及健康对照。批准前没有真实修复/恢复成绩。

## 已收到具体动作批准，SSH连接阻断

用户随后明确批准action_id=666279e71b8f47c2a9a9f5ae7cc44b1e及原完整SHA256。真实聊天原文（含行尾反斜线）已保存real/user-approval.json，记录时间2026-12-03 23:18:21 +08:00。未将该批准冒充已送达远端或已消费审批。

首次resume连接返回SSH255、connect 100.114.0.81:22 Connection timed out，连接未建立，未提交远端脚本；只读收集及hostname核对同样超时，既有局域网备用192.168.1.2严格主机校验连接亦超时。确认是连接前失败后做唯一一次有界连接重试，仍SSH255/Connection timed out。原回执及重试回执保留，connectivity-blocker.json记录未提交命令的边界；没有因连接失败重放start或模型诊断。

本次新增模型0、Agent派发0，最后确认累计仍61，无本次已提交而未知的写请求；远端当前资源/账户状态无法重新探测。此前到期守护已核对存活，配置在2026-12-04 00:02:08 +08:00使未批准请求过期并清理；当前网络阻断下不能宣称守护已执行或清理完成。原批准已保留，无需重新批准整批。恢复连接后必须先读取同一DB及回执：若原请求仍pending且未过期，可按已批准原action_id+摘要接续；若已过期/清理，不派发旧动作、不新建action_id绕过有效期。真实启动、独立恢复和健康回归仍待完成。

## 网络恢复后接续完成：真实审批修复与健康回归通过

用户报告SSH恢复后，本执行者先只读核对：原SQLite唯一动作仍为pending/dispatch_count=0、原完整摘要一致、请求账累计61且全部returned；守护实际命令仍存活，故障state仍fault，精确绑定资源复验为API运行/依赖停止，未发现批准送达、动作、到期或健康任务回执。当时尚未到原有效期。随后沿用保留的用户批准原文，重新检查冻结版本、active registration、原账户状态及到期时间，将批准送达原账户，由原LangGraph resume_repair继续；没有另建DB/action_id或重复故障诊断。

唯一动作666279e71b8f47c2a9a9f5ae7cc44b1e最终verified，批准摘要与展示的7b4347a7f2cb65773d5a791969a1f8f4923aecc4d6ae522b485359a7d9d18b94一致。真实来源user-chat，非simulated/test approval；批准时间早于有效期。持久事务先消费批准并提交intent/dispatch_count=1，再对完整依赖ID派发一次start；动作明确返回，未发生写重试或未知。该控制器保留消费计数和回执；没有另存独立的intent时间序列，不声称外部副作用exactly-once。

Agent动作后，独立Oracle在原fault绑定下确认API和依赖均运行、业务HTTP200且私有marker正确，连续3样本通过。该原始验证在私有SQLite verification中；公开repair-result脱敏。冻结入口先保存repair-result再调用fixture reset，远端mtime顺序佐证其先后；不是以夹具reset后的恢复冒充Agent效果。之后fault reset/recovered/cleanup分别通过。

健康无写对照仅运行一次：9请求、8工具、10.708秒，首次及最终合法healthy，引用e1–e8。由同一执行者复核e1/e3 API运行、e2/e4依赖运行、e5/e6 HTTP200且api/dependency来源结构与marker存在、e7成功读取空日志、e8原文切片覆盖完整Healthy条款；引用/观测/文档校验通过，repair状态not_eligible，没有第二动作。独立Oracle前后、reset/recovered及cleanup通过。仍只证明当前开发故障和一次健康对照，不是通用语义蕴含或稳定性评估，也非独立人类盲评。

本批故障9+健康9=18新请求，历史52、累计70/76，连续序号53–70均returned/HTTP200，无未知，未增加第三任务或重跑诊断。usage输入19728、输出385、合计20113 tokens；最大完整输入11862 bytes，最长请求1.275秒，两个模型任务活跃均少于90秒。沿用原配置费率事后参考约US$0.0063804，不是实际账单或当前价格核验。Agent start派发1，fixture操作另计。最后final-audit确认登记容器/网络为空、18765无监听，既有agentmemory/Firefox/dsh-harness必要字段、active registration及原根部署指纹均未变。到期守护已确认退出。

发现并保留了一项执行证据问题：重连脚本在Windows默认GBK下读取UTF-8批准JSON，使中文批准短语产生可逆乱码；action_id、请求SHA256、决定、来源类别与批准时间均未改变。原本地用户原文、远端接收记录、SQLite来源字段均保留，未改写执行历史；已证明将远端message按GBK重编码再UTF-8解码可逐字还原本地原文，在本地及远端追加approval-encoding-correction.json。重连/送达脚本现显式UTF-8读取，避免复发。不是模拟审批或重新批准，也没有因该记录问题重派动作。

最终证据位于同一real/final-evidence/：冻结源码/config/manifest、原始响应/提案/证据、原始批准、私有SQLite及提取记录、动作回执、6份夹具Oracle回执和两次cleanup、最终审计；real/final-verification.json保存离线复核结果，final-index.json为指纹索引。私有Oracle完整样本不复制到公开展示。原网络失败回执、pending与冻结时记录保留历史状态，不覆盖为最终成功。

本轮接续命令（均在本项目根目录）：

```powershell
.\.venv\Scripts\python.exe -B .runs/OPSRUN-APPROVED-REPAIR-20261203-01/real/reconnect.py inspect
.\.venv\Scripts\python.exe -B .runs/OPSRUN-APPROVED-REPAIR-20261203-01/real/reconnect.py continue
.\.venv\Scripts\python.exe -B .runs/OPSRUN-APPROVED-REPAIR-20261203-01/real/collect_final.py
.\.venv\Scripts\python.exe -B -c "import runpy; runpy.run_path('.runs/OPSRUN-APPROVED-REPAIR-20261203-01/real/verify_final.py',run_name='__main__')"
.\.venv\Scripts\python.exe -B .runs/OPSRUN-APPROVED-REPAIR-20261203-01/real/record_correction.py
```

inspect/continue/collect为一次性证据入口，已有文件禁止覆盖；不能重跑以清零账户。verify_final是仅离线读取的复核命令。冻结应用及夹具未再修改；本轮不为网络恢复重复全量测试，沿用本阶段原77项/最终18项与生产入口3项已实跑结果。离线复核首次遇Windows默认GBK解码错误，改显式UTF-8后发现上述来源偏差，保留原文并追加校正后通过；此为证据处理问题，没有额外远端业务调用。

本阶段真实审批修复、独立恢复、健康无写对照及清理完成。后续同症状异因、保留场景、更多负例实测与多轮稳定性不在本次成果内，剩余额度不自动转用于新任务。
