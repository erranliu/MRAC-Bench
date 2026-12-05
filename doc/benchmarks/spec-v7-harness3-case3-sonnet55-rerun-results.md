# case3 v1 · Sonnet 5.5 High · 回复校验修复后重跑

整理时间：2026-12-06T07:46:13.695974+08:00。

## 原因与修复

原先的 `final_text_mismatch` 是适配器误报：CLI 的 `result.response` 拼接同一回合所有 `agent_response` 文本，原适配器只比较最后一个步骤。旧 Sonnet 修复调用在步骤 83 输出进度说明、步骤 95 输出最终总结，CLI 正确返回两段拼接结果。

现在按数值步骤顺序重建所有已完成回复，不添加分隔符、不改写文本，然后继续与 CLI 结果严格核对；缺失、篡改、未结束回复或工具、错误回合等仍拒绝。版本查询也关闭自动更新。该修复属于事件适配错误修正，协议 @7、harness v3、提示词、工具权限和停止规则保持不变。

针对性回归 28 项通过，包含多段/分块回复、数值步骤顺序、截断/篡改、未完成回复、子进程、身份及工具监督。重放 27 次历史调用：原先有效的 25 次继续通过，旧 Sonnet 误报消除，旧额度错误继续失败。旧结果和原始证据未改写，也未将诊断重放计为新成绩。

## 新运行

Run：`20261205T234218Z-steerline-pr196-e95c6d9c`。case3 v1 / `spec-mrac-v2@7` / harness v3 / high；CLI 1.5.25，Antigravity `isolated-mcp-only`。从相同原始输入重新运行一次，未恢复旧调用，无自动重试；审计预算 8 轮、单次调用上限 1800 秒。

| 状态 | 审计完成 / 启动 | 修复调用 | 流程耗时 |
|---|---:|---:|---:|
| EXECUTION_ENVIRONMENT_ERROR | 1 / 1 | 1 | 3.05 分钟 |

错误：`EXECUTION_ENVIRONMENT_ERROR`，阶段 `repair-01`。Antigravity final response or tool completion could not be verified

CLI 原始错误（`repair-01`）：Third-party quota reached. Please switch to Gemini models or upgrade your subscription to increase your limits. Resets in 26h38m23s.

本次修复调用的 `final_text_matches` 为 true，回复拼接修复已生效。直接中断原因是 Sonnet 第三方额度耗尽，CLI status 为 ERROR；执行器原始终态记录为 EXECUTION_ENVIRONMENT_ERROR，未改写。重置倒计时为 CLI 在该次调用结束时的提示。仅完成 1 次审计，排除有效成绩。

| 审计 | P0 | P1 | P2 | P3 | 状态 |
|---:|---:|---:|---:|---:|---|
| 1 | 0 | 2 | 2 | 0 | issues_found |

执行代码 SHA-256：`48e5d76dae5745e3d8a71b902371257bd7199c0863821212f0fed813e0422c7a`。运行前后核对一致；输入 Spec、case.yaml 和三份附件与注册包 C000003/v1 逐字节一致，固定基线及各哈希见完整数据。

原始证据：`runs/20261205T234218Z-steerline-pr196-e95c6d9c`；最终 Spec：`artifacts/spec.initial.md`。

[完整数据](spec-v7-harness3-case3-sonnet55-rerun-results.json) · [历史成绩](case3-history.md) · [旧 Sonnet / Hydrogen 运行](spec-v7-harness3-case3-sonnet55-hydrogen-results.md)
