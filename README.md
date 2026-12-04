<p align="right"><a href="README.zh-CN.md">简体中文</a> · <b>English</b></p>

# OpsRun

An evidence-based diagnostic and controlled repair prototype for a registered, isolated container application. Restricted tools inspect service state, logs, HTTP responses, and runbooks. An independent oracle checks the environment. SQLite binds human approval to a specific repair request.

![OpsRun diagnostic, evidence, approval, and verification flow](docs/assets/flow.svg)

## Recorded evaluation

The frozen evaluation on December 4, 2026 completed 14 environment tasks. The model passed **12/14**, and the fixed-rule baseline passed **14/14**. The rule baseline ran after the model in the same environment without a reset. Each mode was scored separately.

| Scenario | Model | Rule baseline |
| --- | ---: | ---: |
| Healthy service | 2/3 | 3/3 |
| Stopped dependency | 3/3 | 3/3 |
| Similar symptom with insufficient evidence | 2/3 | 3/3 |
| Missing runbook | 3/3 | 3/3 |
| English healthy variant | 1/1 | 1/1 |
| Chinese similar-symptom variant | 1/1 | 1/1 |

The batch used 115 model requests, in addition to 106 historical requests. All 221 have recorded responses. This batch dispatched zero agent write actions. One earlier human-approved repair has a verified receipt. [Formal results](eval/reports/release-v1/FORMAL_RESULTS.md) · [Two model failures](eval/reports/release-v1/FORMAL_FAILURES.md)

## Install and run local tests

Local regression used Python 3.11. The evaluated remote environment used Python 3.12.

```bash
git clone https://github.com/YHGDSa/OpsRun-Release-V1-Evaluated.git
cd OpsRun-Release-V1-Evaluated
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -B -m unittest discover -s tests -v
```

On Windows, use `.\.venv\Scripts\python.exe` for the last two commands.

Live diagnosis requires a registered environment, model configuration, and task authorization. The [Quickstart](docs/QUICKSTART.md) documents historical evaluation commands and operator responsibilities. Historical freeze manifests retain their original hashes. To verify an evaluated archive, extract it into a separate directory and run its original verification command there.

## Implementation

| Path | Responsibility |
| --- | --- |
| `opsrun/` | Restricted tools, model integration, LangGraph orchestration, SQLite approval and receipts |
| `eval/fixtures/`, `eval/oracles/` | Fault injection, cleanup, and independent environment checks |
| `eval/suite.py`, `eval/batch.py` | Shared scoring, request accounting, and persistent dispatch records |
| `eval/reports/release-v1/` | Results, failure analysis, variants, and evidence index |
| `artifacts/` | Historical delivery archives and manifests |

## Scope

Evidence covers one isolated application, four development scenarios, and two wording variants. LangGraph orchestrates diagnosis and the short dispatch/verify graph. SQLite stores approval and execution records. Native LangGraph interrupt/checkpointer persistence is still outside the implementation. An unknown external action result requires reconciliation. [Detailed original handover in Chinese](README-DETAILS.zh-CN.md)
