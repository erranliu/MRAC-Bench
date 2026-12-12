# case3 v1 · harness v2 / v3 历史成绩

有效测试 **23 次**，其中完整流程 19 次，符合门槛的中断 4 次。

| 模型 | 来源 | 执行条件 | 有效次数 | 收敛 / 未收敛（含中断） | 中断 | 平均时间 | 收敛率 | 平均完成审计次数 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| DeepSeek V4.1 Flash 1017 | deepseek | codex_exec / unelevated | 1 | 0 / 1 | 0 | 96.0 分钟 | 0%（0/1） | 8.0 |
| DeepSeek V4.1 Flash（10-05） | deepseek | codex_exec / unelevated | 1 | 0 / 1 | 0 | 50.7 分钟 | 0%（0/1） | 6.0 |
| Gemini 4 Hydrogen High | antigravity | antigravity_cli / isolated-mcp-only | 1 | 1 / 0 | 0 | 50.6 分钟 | 100%（1/1） | 8.0 |
| Gemini 4 Neon High | antigravity | antigravity_cli / isolated-mcp-only | 1 | 1 / 0 | 0 | 55.1 分钟 | 100%（1/1） | 4.0 |
| gpt-5.6-luna | openai | codex_exec / unelevated | 1 | 0 / 1 | 0 | 56.3 分钟 | 0%（0/1） | 6.0 |
| gpt-5.6-sol | openai | codex_exec / unelevated | 1 | 1 / 0 | 0 | 22.7 分钟 | 100%（1/1） | 4.0 |
| gpt-6-astra | openai | codex_exec / unelevated | 2 | 2 / 0 | 0 | 6.5 分钟 | 100%（2/2） | 2.5 |
| gpt-6-luna | openai | codex_exec / unelevated | 2 | 1 / 1 | 0 | 29.0 分钟 | 50%（1/2） | 7.5 |
| gpt-6-sol | openai | codex_exec / unelevated | 2 | 1 / 1 | 1 | 27.7 分钟 | 50%（1/2） | 4.5 |
| gpt-6.1-sol | openai | codex_exec / unelevated | 2 | 2 / 0 | 0 | 3.9 分钟 | 100%（2/2） | 2.0 |
| gpt-6.1-terra | openai | codex_exec / unelevated | 1 | 1 / 0 | 0 | 5.1 分钟 | 100%（1/1） | 4.0 |
| gpt-6.2-astra | openai | codex_exec / unelevated | 2 | 0 / 2 | 0 | 75.7 分钟 | 0%（0/2） | 6.0 |
| gpt-6.2-sol | openai | codex_exec / unelevated | 2 | 0 / 2 | 1 | 76.9 分钟 | 0%（0/2） | 5.5 |
| gpt-6.3-astra | openai | codex_exec / unelevated | 1 | 0 / 1 | 0 | 72.8 分钟 | 0%（0/1） | 6.0 |
| minimax/minimax-m4 | openrouter | codex_exec / unelevated | 2 | 0 / 2 | 2 | 97.2 分钟 | 0%（0/2） | 5.0 |
| moonshotai/kimi-k3.1-pro | openrouter | codex_exec / unelevated | 1 | 1 / 0 | 0 | 6.0 分钟 | 100%（1/1） | 2.0 |

有效结果包括正常收敛、预算耗尽或协议暂停；执行中断若成功完成超过 4 次审计，计为有效未收敛，并进入收敛率分母。运行中、待输入及独立诊断重放不纳入。平均耗时和平均完成审计次数包含符合门槛的中断；中断耗时只计算到终止。

收敛率 = 收敛次数 / 全部有效测试次数；暂停按未收敛处理。审计门槛只计算成功完成且通过验证的审计，不计失败的审计调用。

同一 case3 v1、high、审计上限 8 轮；harness v2 对应协议 @5，v3 对应 @6 或 @7。原生 Codex 使用 unelevated；Antigravity 使用 isolated-mcp-only，不能视为同一 OS 沙盒或原生工具条件。@7 仅增加完整单层 JSON 围栏兼容，内部校验和收敛规则保持不变。执行条件分别列出并分组；各批次并发、CLI 和代码版本可能不同，模型别名不保证权重不变。

| run ID | 模型 | 执行条件 | 结果 | 原始状态 | 审计完成 / 启动 | 修复调用 | 时间 | 版本 | 证据 |
|---|---|---|---|---|---:|---:|---:|---|---|
| `run-4e15e1e82db2403aab37a29967392a7f` | DeepSeek V4.1 Flash 1017 | codex_exec / unelevated | 未收敛 | NON_CONVERGED | 8 / 8 | 6 | 96.0 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |
| `run-8a9fa5b3f8c34609af1292cd867457c0` | DeepSeek V4.1 Flash（10-05） | codex_exec / unelevated | 未收敛 | PAUSED | 6 / 6 | 6 | 50.7 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |
| `20261205T224655Z-steerline-pr196-9249f7ac` | Gemini 4 Hydrogen High | antigravity_cli / isolated-mcp-only | 收敛 | CONVERGED | 8 / 8 | 4 | 50.6 分钟 | @7 / v3 | [结果快照](case3-evidence/20261205T224655Z-steerline-pr196-9249f7ac.json) |
| `20261204T033534Z-steerline-pr196-698bd6bc` | Gemini 4 Neon High | antigravity_cli / isolated-mcp-only | 收敛 | CONVERGED | 4 / 4 | 2 | 55.1 分钟 | @7 / v3 | [结果快照](case3-evidence/20261204T033534Z-steerline-pr196-698bd6bc.json) |
| `run-8e03ce8a5f7a4cdda80ac0ac213ee3ac` | gpt-5.6-luna | codex_exec / unelevated | 未收敛 | PAUSED | 6 / 6 | 6 | 56.3 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |
| `run-321dc516c30e4cfca3d9dc3cb2d2438f` | gpt-5.6-sol | codex_exec / unelevated | 收敛 | CONVERGED | 4 / 4 | 2 | 22.7 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |
| `run-268df80aeaaa4a149c12ea6a4b93c82e` | gpt-6-astra | codex_exec / unelevated | 收敛 | CONVERGED | 2 / 2 | 0 | 3.5 分钟 | @6 / v3 | [历史汇总快照](case3-v2-v3-valid-results.json) |
| `run-a963a56d69814deaa95a086dcebc4896` | gpt-6-astra | codex_exec / unelevated | 收敛 | CONVERGED | 3 / 3 | 1 | 9.4 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |
| `run-6827eb102763484499ebe2697055cefd` | gpt-6-luna | codex_exec / unelevated | 收敛 | CONVERGED | 7 / 7 | 3 | 27.3 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |
| `run-f042c90c33eb4bb6a7d8505b67c40742` | gpt-6-luna | codex_exec / unelevated | 未收敛 | NON_CONVERGED | 8 / 8 | 6 | 30.7 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |
| `run-c845e2ead673474d8295998d73a03cbf` | gpt-6-sol | codex_exec / unelevated | 收敛 | CONVERGED | 3 / 3 | 1 | 16.5 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |
| `run-d34d76e1ed7c44328f582b18f70e708e` | gpt-6-sol | codex_exec / unelevated | 中断未收敛 | AGENT_ERROR | 6 / 7 | 4 | 38.9 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |
| `run-0b83ad63cb3c4027bbab380789004174` | gpt-6.1-sol | codex_exec / unelevated | 收敛 | CONVERGED | 2 / 2 | 0 | 4.4 分钟 | @6 / v3 | [历史汇总快照](case3-v2-v3-valid-results.json) |
| `run-c470ab93f02d440e8554b3637200809b` | gpt-6.1-sol | codex_exec / unelevated | 收敛 | CONVERGED | 2 / 2 | 0 | 3.4 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |
| `run-2d9f0906686f4bc1b19f6de053dfd0cd` | gpt-6.1-terra | codex_exec / unelevated | 收敛 | CONVERGED | 4 / 4 | 1 | 5.1 分钟 | @6 / v3 | [历史汇总快照](case3-v2-v3-valid-results.json) |
| `run-4ac57faf80524687995a5fba9b7709e4` | gpt-6.2-astra | codex_exec / unelevated | 未收敛 | PAUSED | 6 / 6 | 6 | 67.8 分钟 | @6 / v3 | [结果快照](case3-evidence/run-4ac57faf80524687995a5fba9b7709e4.json) |
| `run-d1ce03d002cd446d8923f0d1969aab68` | gpt-6.2-astra | codex_exec / unelevated | 未收敛 | PAUSED | 6 / 6 | 6 | 83.6 分钟 | @6 / v3 | [历史汇总快照](case3-v2-v3-valid-results.json) |
| `run-8bf91d0375344843a2ae3d7ad5d12e50` | gpt-6.2-sol | codex_exec / unelevated | 中断未收敛 | FIX_INVALID | 5 / 5 | 5 | 73.8 分钟 | @6 / v3 | [结果快照](case3-evidence/run-8bf91d0375344843a2ae3d7ad5d12e50.json) |
| `run-d5c2b5d09ea04302bec5b9083b9aa5c2` | gpt-6.2-sol | codex_exec / unelevated | 未收敛 | PAUSED | 6 / 6 | 6 | 80.1 分钟 | @6 / v3 | [历史汇总快照](case3-v2-v3-valid-results.json) |
| `run-dbefe9a6446c4d12986ad69f56d50624` | gpt-6.3-astra | codex_exec / unelevated | 未收敛 | PAUSED | 6 / 7 | 6 | 72.8 分钟 | @6 / v3 | [结果快照](case3-evidence/run-dbefe9a6446c4d12986ad69f56d50624.json) |
| `run-7a60d1220469445eb3a4a5bf530a5c9f` | minimax/minimax-m4 | codex_exec / unelevated | 中断未收敛 | AGENT_ERROR | 5 / 6 | 5 | 105.9 分钟 | @6 / v3 | [结果快照](case3-evidence/run-7a60d1220469445eb3a4a5bf530a5c9f.json) |
| `run-83c5f57d70954307bfd9f70aea0c240d` | minimax/minimax-m4 | codex_exec / unelevated | 中断未收敛 | AGENT_ERROR | 5 / 5 | 5 | 88.6 分钟 | @6 / v3 | [结果快照](case3-evidence/run-83c5f57d70954307bfd9f70aea0c240d.json) |
| `run-4523278275104ec0b760026fead6b5b9` | moonshotai/kimi-k3.1-pro | codex_exec / unelevated | 收敛 | CONVERGED | 2 / 2 | 0 | 6.0 分钟 | @5 / v2 | [历史汇总快照](spec-v5-harness2-case3-all-results.json) |

[数据台账](case3-history.json)记录所有已整理运行、来源、条件及中断原因；原始日志若未随仓库归档，在数据中明确标注。
