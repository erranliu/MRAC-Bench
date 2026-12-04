# case3 v1 · Antigravity · Spec @7 / harness v3 / high（各 1 次）

整理时间：2026-12-04T12:30:57.087409+08:00。

两模型从相同 case3 v1 原始输入各重新运行一次，使用官方 Antigravity CLI 1.5.23、`spec-mrac-v2@7`、harness v3、high；串行，无自动重试。最多 8 次审计，第 8 轮只审计，每次调用上限 1800 秒。运行期间没有并行进行全量回归或其他模型实验。

源包 `steerline-pr196` 与注册包 `C000003/v1` 的 case.yaml、Spec、三份附件逐字节一致。固定基线 `6dce3cf1abf293e18bd78f92677c72a3fa2f0210`；原始 Spec SHA-256 `63077ed93d2106435ff1c0a97170e0aa7efd4303d7c69be2fcd379de86e733be`。

## 汇总

| 模型 | 状态 | 审计 / 修复 | 流程耗时 min | CLI 总 token | 围栏审计通过数 |
|---|---|---:|---:|---:|---:|
| Claude Opus 5.5 High | AGENT_ERROR | 1 / 0 | 2.51 | 102,935 | 0 |
| Gemini 4 Neon High | CONVERGED | 4 / 2 | 55.09 | 1,837,416 | 0 |

Token 按 CLI 原始 usage 累计，cache 和 thinking 单列在 JSON 中，不重复加到 CLI 总 token。费用未知，不套用 Codex 的统计或价格口径；未启用额度耗尽后的付费 AI credits。发现为模型报告，未经独立裁决；收敛是协议停止条件。

## @7 格式调整

仅接受完整包裹 JSON 的单层围栏（可带 json 标记），解包后执行原有严格字段、唯一键、audit ID、severity、非空内容及仓库证据校验。说明文字、多块、嵌套围栏、未知语言或非法 JSON 均拒绝。修复 needs_input 使用相同规则，不能同时修改 Spec 并请求输入。纯 JSON 提示词保持原样，预算、双 clean、六轮暂停、MCP 工具及 harness v3 监督规则不变。

旧 @6 运行仍为原始 AUDIT_INVALID：原始输出、哈希和状态未修改。只在独立诊断中证明新规则可解析 Neon 原回复的空 findings 和 Opus 原回复的 4 项发现，未将其补算为新运行结果。

## Claude Opus 5.5 High

Run：`20261204T033216Z-steerline-pr196-3bbf9fb8`。停止原因：`AGENT_ERROR`。

错误：`AGENT_ERROR`，阶段 `audit-01`。Third-party quota reached. Please switch to Gemini models or upgrade your subscription to increase your limits. Resets in 4h19m57s.

| 审计 | P0 | P1 | P2 | P3 | 状态 |
|---:|---:|---:|---:|---:|---|
| 1 | 未知 | 未知 | 未知 | 未知 | AGENT_ERROR |

| 阶段 | 耗时 min | CLI 总 token | 完整 JSON 围栏 | 传输错误 |
|---|---:|---:|---|---|
| audit-01 | 1.76 | 102935 | 否 | AGENT_ERROR |

原始证据：`runs/20261204T033216Z-steerline-pr196-3bbf9fb8`；最终 Spec：`artifacts/spec.initial.md`。

## Gemini 4 Neon High

Run：`20261204T033534Z-steerline-pr196-698bd6bc`。停止原因：`Two empty-findings audits at the fixed baseline`。

| 审计 | P0 | P1 | P2 | P3 | 状态 |
|---:|---:|---:|---:|---:|---|
| 1 | 0 | 3 | 2 | 0 | issues_found |
| 2 | 0 | 0 | 3 | 0 | issues_found |
| 3 | 0 | 0 | 0 | 0 | clean |
| 4 | 0 | 0 | 0 | 0 | clean |

| 阶段 | 耗时 min | CLI 总 token | 完整 JSON 围栏 | 传输错误 |
|---|---:|---:|---|---|
| audit-01 | 10.14 | 316793 | 否 | 无 |
| repair-01 | 7.42 | 242545 | 否 | 无 |
| audit-02 | 11.35 | 364193 | 否 | 无 |
| repair-02 | 4.40 | 106338 | 否 | 无 |
| audit-03 | 9.64 | 371859 | 否 | 无 |
| audit-04 | 10.96 | 435688 | 否 | 无 |

原始证据：`runs/20261204T033534Z-steerline-pr196-698bd6bc`；最终 Spec：`artifacts/spec.round-02.md`。

## 执行与验证

`antigravity_cli / isolated-mcp-only`：每阶段新会话、独立配置用户目录和空工作目录，仅提供指定仓库/Spec MCP。harness v3 指外层完成、工具和超时监督，不表示与 Codex 的系统提示词、原生工具或 OS 沙盒相同。

执行代码 SHA-256：`ef7bd9e25e90181cf1f1fb5a409b5845f0e554e1ae632c36e7184183ee0059c0`，运行期间核对未变化。针对性回归 91 passed（243.16 秒），覆盖新旧版本解析、恢复、原始回复保留、非法格式/字段、修复边界和审计预算。Ruff、格式和 diff 空白检查通过。

[完整数据](spec-v7-harness3-case3-antigravity-results.json) · [协议说明](../Protocols.md) · [旧 Neon @6](spec-v6-harness3-case3-neon-results.md) · [旧 Opus @6](spec-v6-harness3-case3-antigravity-opus55-results.md)
