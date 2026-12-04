# Quickstart

在仓库根目录执行。Windows 本地回归为 Python 3.11；既有 NAS 真实入口为 Python 3.12，正式执行前按冻结清单核验。依赖为 `requirements.lock`，现有环境可直接使用 `.venv`。新环境可运行 `python -m venv .venv` 后安装锁文件：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
```

## 离线结果复核

以下不连接 NAS、Docker 或模型。先验证冻结文件，再按已冻结的历史/正式结果逐条复核；不重新扫描后续运行目录给旧结果改组。历史表不是按新评分器重新判定旧任务。

```powershell
.\.venv\Scripts\python.exe -B -m eval.release verify-freeze artifacts/opsrun-release-v1.delivery.json
# 历史导出已冻结；直接查看 unified-results.json，不重跑历史扫描。
.\.venv\Scripts\python.exe -B -m eval.release review .runs/release-local/examples/healthy-model
.\.venv\Scripts\python.exe -B -m eval.release review .runs/release-local/examples/healthy-model --mode rules
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -m pip check
```

桌面沙箱临时目录若出现 Windows WinError 650，将 TEMP/TMP 指向仓库 `.runs/release-local/tmp` 后回归，不改持久化原子替换逻辑。离线样例使用注入 Docker/HTTP/模型替身，不能当真实成绩。

## 真实诊断与已执行批次（历史命令，禁止重放）

本批已按批准范围完成。以下保存当时命令结构，仅用于解释入口，不得再次执行原批或以新输出目录绕过禁止重复派发。未来真实调用必须有新计划、最新历史累计和相应授权。历史快照内的原冻结命令按当时字节核验；当前根目录用交付清单核验更新后的文档。先依 REPORT 的上传预检、环境/镜像核验与受保护服务指纹检查完成准备。`R` 是匹配本快照的新登记副本；`H` 是经核验累计106的原始账户副本；`A` 是获得用户真实批准后由控制端保存的批准凭证。不要复制密钥、改原登记或运行旧一次性 transport execute。

```sh
python -B -m eval.release verify-freeze eval/plans/release-v1.freeze.json
python -B -m eval.release run --plan eval/plans/release-v1.pending.json --freeze eval/plans/release-v1.freeze.json --approval "$A" --registration "$R" --history "$H" --output "$B" --mode model
```

命令顺序运行计划内14个独立环境任务。每任务模型结束后，在相同未重置环境用独立空证据工具实例跑固定规则基线，不额外请求模型、不额外增加环境任务。前后独立 Oracle 与最终清理共用；两种模式分别评分，不能称盲评或独立环境样本。基线不读取金标，不调用 reset 冒充修复。

批准凭证字段：`approved=true`、`plan_digest`（`eval.batch.digest(plan)`，规范JSON哈希）、`freeze_sha256`（清单文件字节哈希）、`agent_write_limit=0`、`approved_modes=["model"]`、`user_authorization_source`（真实用户批准原文/证据位置）。批准文件是可信操作员记录，不是认证服务，不应自行伪造。pending 配置保持 authorized=false；入口仅在有效批准后内存启用。

发生已知模型失败而环境及清理安全时保留失败并继续；任何未知、环境错误、清理不确定或版本漂移停止批次。崩溃后不可重启整批命令：已有 run 目录/持久开始标记阻止重派，先对账并保留所有失败。新版本重跑须单列分组并另行获得额度，不追加最佳成绩。

正式完成后离线逐条复评分，再汇总一次到不存在的 summary.json，避免覆盖旧汇总：

```sh
python -B -m eval.release review "$B/v1-healthy-01"
python -B -m eval.release review "$B/v1-healthy-01" --mode rules
python -B -m eval.release summary "$B"
```

## 审批操作

本批14任务 Agent写派发上限0，不使用以下写入口。历史审批能力通过 `opsrun.cli --mode model --repair-db DB --task-id TASK` 显式创建 pending 请求，并由可信人类终端对具体动作逐项批准。单次诊断需要已有登记、state、独立前后检查和单独额度；不要用它绕过本批账户。

```sh
python -B -m opsrun.repair_cli show --database "$DB" --registration "$R" --state "$S" --action-id "$ID"
python -B -m opsrun.repair_cli approve --database "$DB" --registration "$R" --state "$S" --action-id "$ID"
python -B -m opsrun.repair_cli execute --database "$DB" --registration "$R" --state "$S" --action-id "$ID"
```

approve 要求人类交互输入动作ID和请求摘要；reject 使用相同精确绑定。未知写结果通过 reconcile 只读核对，不重放 execute。夹具 build/prepare/inject/reset/cleanup 是评测器操作，与 Agent写动作分别记账。已有一次真实审批修复不因本批整理而重跑。

## 本次正式结果复核

[正式报告](../eval/reports/release-v1/FORMAL_REPORT.md)与正式证据索引给出原始路径和哈希。先解压完整交付包，再执行以下纯离线命令；复核脚本只读原始结果和固定评分，不调用模型、Docker或NAS。

```powershell
.\.venv\Scripts\python.exe -B -m eval.release verify-freeze artifacts/opsrun-release-v1.delivery.json
.\.venv\Scripts\python.exe -B -m eval.release review .runs/OPSRUN-RELEASE-V1-20261204-01/real/remote-evidence/batch/v1-healthy-02
.\.venv\Scripts\python.exe -B -m eval.release review .runs/OPSRUN-RELEASE-V1-20261204-01/real/remote-evidence/batch/v1-healthy-02 --mode rules
```

该例应分别显示模型失败与规则通过；保留失败是预期结果。可按计划的14个run_id逐条复核，不追加模型请求。若需要验证评测时全部原始135文件，应将原始源码包解压到独立空目录并在其中运行原verify-freeze命令，避免将评测后的文档更新当作代码漂移。
