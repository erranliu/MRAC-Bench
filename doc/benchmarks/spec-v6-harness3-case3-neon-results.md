# case3 v1 · Neon High · Spec @6 / harness v3（1 次）

整理时间：2026-12-04T10:52:05.096708+08:00。本次状态：**AUDIT_INVALID**。

模型 `gemini-4-neon-high`，Antigravity CLI `1.5.23`，`spec-mrac-v2@6`，harness v3，high，串行运行一次；总审计预算 8 轮，第 8 轮只审计，每次调用上限 1800 秒，无自动重试。

运行前段同时执行本地桩回归测试，没有并行运行其他模型实验；墙钟耗时包含当时本机负载影响。

输入使用仓库中的 `steerline-pr196` 源包，已与本机注册的 `C000003/v1` 包逐字节核对，case.yaml、Spec 和三份附件全部一致。固定基线 `6dce3cf1abf293e18bd78f92677c72a3fa2f0210`，原始 Spec SHA-256 `63077ed93d2106435ff1c0a97170e0aa7efd4303d7c69be2fcd379de86e733be`。

| 模型 | 状态 | 审计 / 修复 | 流程耗时 | CLI 总 token | API 费用 |
|---|---|---:|---:|---:|---|
| Gemini 4 Neon High | AUDIT_INVALID | 3 / 2 | 48.54 分钟 | 1,362,325 | 未知 |

Run ID：`20261204T020159Z-steerline-pr196-3f0c3b6e`。停止原因：`AUDIT_INVALID`。

执行错误：`AUDIT_INVALID`，阶段 `audit-03`。Invalid repository audit: Expecting value: line 1 column 1 (char 0)

第 3 次审计的原始回复为带 `json` 代码围栏的对象，内部 `findings` 为 `[]`。协议要求纯 JSON，现有解析器拒绝围栏，因此本轮不计为 clean，运行没有产生有效收敛结果。传输层完成校验通过；错误来自模型输出格式。原始回复保留在 `raw/audit-03/final.txt`，未去除围栏或回写为成功，也未自动重试。

## 逐轮发现

| 审计 | P0 | P1 | P2 | P3 | 状态 |
|---:|---:|---:|---:|---:|---|
| 1 | 0 | 3 | 2 | 0 | issues_found |
| 2 | 0 | 0 | 2 | 0 | issues_found |
| 3 | 未知 | 未知 | 未知 | 未知 | AUDIT_INVALID |

所有条目均为 Neon 报告的发现，没有独立裁决；收敛是协议停止条件。

## 每次调用

| 阶段 | 耗时 min | CLI 总 token | 错误 |
|---|---:|---:|---|
| audit-01 | 10.53 | 298067 | 无 |
| repair-01 | 7.27 | 194935 | 无 |
| audit-02 | 13.09 | 387535 | 无 |
| repair-02 | 2.91 | 73332 | 无 |
| audit-03 | 11.55 | 408456 | 无 |

Token 按 Antigravity CLI 原始 usage 字段累计：输入 1,222,148，输出 140,177，thinking 93,138，cache read 23,401,945。thinking、cache 单列，不重复加到 CLI 总 token。未推算 API 费用，未启用额度耗尽后的付费 AI credits；不能直接套用 Codex 的 token 统计口径。

## 执行条件

`antigravity_cli / isolated-mcp-only`：每阶段使用新的官方 CLI 会话、空工作目录和隔离配置用户目录；只提供原协议的仓库与 Spec MCP，工具 schema eager 加载，原生文件、命令、网络和子代理不参与执行。harness v3 指 bench 外层监督：30 秒完成收尾窗口、300 秒外层工具上限、会话与最终回复校验。这不表示 Antigravity 与 Codex 的原生系统提示词、工具或 OS 沙盒相同；本次应作为独立执行条件保留。

运行代码 SHA-256：`8d7436acb38794d50011f590c8cc76a78eb8aabc89eaafa892e6d849d0ddf476`。运行期间核对未变化。代码尚未提交，基准仓库 commit：`80536baedee98710ba12828109da8859bd5cd636`，dirty 为 `True`。

原始证据目录：`runs\20261204T020159Z-steerline-pr196-3f0c3b6e`；原始日志不随报告提交。

## 实现验证

全量本地回归为 496 passed、1 failed、1 skipped（1356.27 秒）；唯一失败是测试进程启动时仍为旧实现的缺失 run 恢复报错，已修复并以 `pytest --lf` 复测为 1 passed。当前 497 项均已验证通过，1 项可选真实 Codex wire 测试跳过。Antigravity 与 CLI 针对性回归为 23 passed；Ruff、格式检查和 diff 空白检查通过。另用真实 Neon 完成了独立的 Spec MCP 读写 smoke，未混入本次正式 run 统计。

[完整数据](spec-v6-harness3-case3-neon-results.json) · [接入说明](../Antigravity.md)
