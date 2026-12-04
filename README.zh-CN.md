<p align="right"><b>简体中文</b> · <a href="README.md">English</a></p>

# OpsRun

面向已登记隔离容器应用的故障诊断与受控修复原型。通过受限工具读取状态、日志、HTTP 和 runbook，形成带证据的诊断，由独立 Oracle 检查环境结果。高风险写操作通过 SQLite 中精确绑定的人工审批派发。

![OpsRun 诊断、证据、审批与独立验证流程](docs/assets/flow.svg)

## 本版结果

2026-12-04 冻结评测完成 14 个环境任务。模型通过 **12/14**，固定规则基线通过 **14/14**。基线在模型结束后的同一未重置环境执行，两种模式分别评分。

| 场景 | 模型 | 规则基线 |
| --- | ---: | ---: |
| 正常服务 | 2/3 | 3/3 |
| 依赖停止 | 3/3 | 3/3 |
| 同症状、证据不足 | 2/3 | 3/3 |
| 缺少 runbook | 3/3 | 3/3 |
| 英文正常场景变体 | 1/1 | 1/1 |
| 中文同症状变体 | 1/1 | 1/1 |

本批新增 115 次模型请求，历史 106 次，累计 221 次，全部有返回记录。本批 Agent 写派发为 0；历史精确审批修复保留 1 次 verified 记录。两个模型失败案例已公开保留。[正式结果](eval/reports/release-v1/FORMAL_RESULTS.md) · [失败案例](eval/reports/release-v1/FORMAL_FAILURES.md)

## 安装与离线测试

本地回归环境使用 Python 3.11，正式远端执行使用 Python 3.12。以下命令仅安装依赖和运行本地测试。

```bash
git clone https://github.com/YHGDSa/OpsRun-Release-V1-Evaluated.git
cd OpsRun-Release-V1-Evaluated
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
python -m pip install -r requirements.lock
python -B -m unittest discover -s tests -v
```

Windows 可直接用虚拟环境解释器执行最后两步。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

真实诊断需要已登记环境、模型配置和任务授权。完整命令、冻结包复核与审批职责见 [Quickstart](docs/QUICKSTART.md)。评测时的原始清单保留历史字节哈希，展示文档已更新，复核原始冻结版本应在独立目录解压原始源码归档后执行。

## 实现与目录

| 路径 | 内容 |
| --- | --- |
| `opsrun/` | 受限工具、模型诊断、LangGraph 编排、SQLite 审批与回执 |
| `eval/fixtures/` | 隔离应用的故障注入与清理 |
| `eval/oracles/` | 独立环境检查 |
| `eval/suite.py`、`eval/batch.py` | 统一评分、请求预算、持久账户与任务派发记录 |
| `eval/reports/release-v1/` | 正式结果、失败分析、变体说明与证据索引 |
| `artifacts/` | 历史冻结交付包与清单 |

## 能力范围

当前证据覆盖一个隔离应用、四类开发场景和两个表述变体。LangGraph 负责编排分支与审批后的短图，SQLite 保存动作审批与执行状态。原生 interrupt/checkpointer 持久化仍未实现；外部动作结果未知时需要对账。复用范围、第三方依赖和历史交付细节见 [详细说明](README-DETAILS.zh-CN.md)。
