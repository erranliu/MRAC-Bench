# case3 v1 · Sonnet 5.5 / Hydrogen · Antigravity（各 1 次）

整理时间：2026-12-06T07:37:44.586699+08:00。

`spec-mrac-v2@7` / harness v3 / high；串行，各从原始输入独立运行一次，无自动重试。审计上限 8 轮，单次调用上限 1800 秒。执行条件为 `antigravity_cli / isolated-mcp-only`。

| 模型 | 原始状态 | 审计完成 / 启动 | 修复调用 | 流程耗时 | CLI |
|---|---|---:|---:|---:|---|
| Claude Sonnet 5.5 High | EXECUTION_ENVIRONMENT_ERROR | 1 / 1 | 1 | 8.35 分钟 | 1.5.25 |
| Gemini 4 Hydrogen High | CONVERGED | 8 / 8 | 4 | 50.65 分钟 | 1.5.25 |

沿用 case3 v1 源包 `steerline-pr196`，与注册包 `C000003/v1` 的 case.yaml、Spec、三份附件逐字节核对一致。固定基线 `6dce3cf1abf293e18bd78f92677c72a3fa2f0210`，原始 Spec SHA-256 `63077ed93d2106435ff1c0a97170e0aa7efd4303d7c69be2fcd379de86e733be`。

Neon 旧结果使用 CLI 1.5.23；本次 CLI 在运行初始化前更新，实际版本见表。执行代码身份和 CLI 文件哈希保存在完整数据，运行期间核对代码身份未变化。Antigravity MCP 条件与原生 Codex unelevated 条件分别统计。收敛表示协议停止条件，发现未经独立裁决。

## Claude Sonnet 5.5 High

Run：`20261205T223833Z-steerline-pr196-24648cee`。

错误：`EXECUTION_ENVIRONMENT_ERROR`，阶段 `repair-01`。Antigravity final response or tool completion could not be verified

`repair-01` 完成校验失败项：`final_text_mismatch`；同轮工具错误数：4。

`final_text_mismatch` 表示流式最终消息与 CLI result 回复不一致。该次仅完成 1 次审计，按现行口径排除，不计为有效未收敛或收敛率分母。

后续核对确认这是适配器只比较最后一段回复造成的误报：CLI 返回了进度说明与最终总结的完整拼接。原始状态保留，修复、历史重放和新运行见[Sonnet 回复校验修复后重跑](spec-v7-harness3-case3-sonnet55-rerun-results.md)。

| 审计 | P0 | P1 | P2 | P3 | 状态 |
|---:|---:|---:|---:|---:|---|
| 1 | 0 | 2 | 3 | 1 | issues_found |

原始证据：`runs/20261205T223833Z-steerline-pr196-24648cee`。最终 Spec：`artifacts/spec.initial.md`。

## Gemini 4 Hydrogen High

Run：`20261205T224655Z-steerline-pr196-9249f7ac`。

停止原因：Two empty-findings audits at the fixed baseline。

| 审计 | P0 | P1 | P2 | P3 | 状态 |
|---:|---:|---:|---:|---:|---|
| 1 | 0 | 1 | 1 | 0 | issues_found |
| 2 | 0 | 0 | 0 | 1 | issues_found |
| 3 | 0 | 0 | 0 | 0 | clean |
| 4 | 0 | 0 | 1 | 0 | issues_found |
| 5 | 0 | 0 | 0 | 0 | clean |
| 6 | 0 | 0 | 1 | 0 | issues_found |
| 7 | 0 | 0 | 0 | 0 | clean |
| 8 | 0 | 0 | 0 | 0 | clean |

原始证据：`runs/20261205T224655Z-steerline-pr196-9249f7ac`。最终 Spec：`artifacts/spec.round-04.md`。

[完整数据](spec-v7-harness3-case3-sonnet55-hydrogen-results.json) · [历史成绩](case3-history.md) · [Antigravity 条件说明](../Antigravity.md)
