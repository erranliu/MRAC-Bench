# case3 v1 · Antigravity Opus 5.5 High · Spec @6 / harness v3（1 次）

整理时间：2026-12-04T10:59:17.869268+08:00。本次状态：**AUDIT_INVALID**。

模型 `claude-opus-5-5-high`，Antigravity CLI `1.5.23`，`spec-mrac-v2@6`，harness v3，high；串行运行一次，8 次审计预算，第 8 轮只审计，每次调用上限 1800 秒，无自动重试。

case3 v1 的源包 `steerline-pr196` 已与注册包 `C000003/v1` 逐字节核对：case.yaml、Spec 和三份附件一致。固定基线 `6dce3cf1abf293e18bd78f92677c72a3fa2f0210`，原始 Spec SHA-256 `63077ed93d2106435ff1c0a97170e0aa7efd4303d7c69be2fcd379de86e733be`。

| 模型 | 状态 | 审计 / 修复 | 流程耗时 | CLI 总 token | API 费用 |
|---|---|---:|---:|---:|---|
| Claude Opus 5.5 High | AUDIT_INVALID | 1 / 0 | 3.92 分钟 | 225,904 | 未知 |

Run ID：`20261204T025424Z-steerline-pr196-f62e1f27`。停止原因：`AUDIT_INVALID`。

错误：`AUDIT_INVALID`，阶段 `audit-01`。Invalid repository audit: Expecting value: line 1 column 1 (char 0)

第 1 次审计输出了 `json` 代码围栏，现有协议要求纯 JSON，因而在接受 findings 前解析失败。围栏内可以诊断性解码出 4 项发现（P1 2、P2 2），但这些不是流程已接受的审计结果，不能计为正常 findings 或收敛。原始回复保存在 `raw/audit-01/final.txt`。传输层校验全部通过；未去除围栏、回写状态或自动重试。

原始回复中的未接收条目（仅供检查）：

- P1：The Spec assumes #71 already provides project discovery and execution-profile interfaces, but the clientcontracts/steerlineclient code at the fixed commit does not have them, and the Spec does not say who adds them
- P1：The recovery inspection view calls the center directly and has no #71 interface; the Spec neither covers it nor protects it
- P2：The candidate-freshness check and request-ID generation used by the UI live in the forbidden adapter or the root package, and the Spec does not give them a pure home
- P2：The preferences window lock depends on the root-package platform lock, and the Spec does not say what replaces it

## 逐轮发现

| 审计 | P0 | P1 | P2 | P3 | 状态 |
|---:|---:|---:|---:|---:|---|
| 1 | 未知 | 未知 | 未知 | 未知 | AUDIT_INVALID |

所有发现均为模型报告，未经独立裁决；收敛是协议停止条件。

## 每次调用

| 阶段 | 耗时 min | CLI 总 token | 传输错误 |
|---|---:|---:|---|
| audit-01 | 3.84 | 225904 | 无 |

Token 按 CLI 原始 usage 汇总：输入 210,958，输出 14,946，thinking 0，cache read 2,806,064。thinking、cache 单列，不重复加到 CLI 总 token；未推算 API 费用，也未启用额度耗尽后的付费 AI credits。

## 与本次 Neon 运行对照

两次使用相同原始输入、执行代码、CLI 版本、协议和预算，均为 `antigravity_cli / isolated-mcp-only`：每阶段新会话、独立配置和空工作目录，只提供仓库及 Spec MCP。harness v3 是 bench 外层监督语义，不表示与 Codex 使用相同原生系统提示词或 OS 沙盒。Neon 运行前段并行执行了本地桩回归；本次没有并行进行该回归，墙钟时间受本机负载影响。

| 模型 | 状态 | 审计 / 修复 | 耗时 min |
|---|---|---:|---:|
| Gemini 4 Neon High | AUDIT_INVALID | 3 / 2 | 48.54 |
| Claude Opus 5.5 High | AUDIT_INVALID | 1 / 0 | 3.92 |

执行代码 SHA-256：`8d7436acb38794d50011f590c8cc76a78eb8aabc89eaafa892e6d849d0ddf476`。与 Neon 一致，运行期间核对未变化。复用前次已经完成的执行器验证；本次未修改运行代码、未重跑全量回归。

原始证据：`runs/20261204T025424Z-steerline-pr196-f62e1f27`；完整日志不随报告提交。

[完整数据](spec-v6-harness3-case3-antigravity-opus55-results.json) · [Neon 报告](spec-v6-harness3-case3-neon-results.md) · [接入说明](../Antigravity.md)
