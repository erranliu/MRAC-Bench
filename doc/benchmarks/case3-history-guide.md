# case3 v1 历史成绩台账

`case3-history.json` 是输入台账，`case3-history.md` 是生成结果。范围为 case3 v1、`spec-mrac-v2@5` / harness v2 或 `@6` / harness v3、high、unelevated、8 轮审计上限和 1800 秒单次调用上限。不同并发与代码版本保留在每条记录中，不代表完全相同的实验条件。

正常 `CONVERGED` 计收敛，`NON_CONVERGED` 与 `PAUSED` 计未收敛。审计完成数大于 4 的执行错误计为有效的中断未收敛，也计入收敛率分母。未完成的审计调用不计入完成次数；待输入、未结束和独立诊断重放不算中断成绩。时间及完成审计数的均值包含有效中断，故为停止时的观测值。

## 导入新运行

先准备元数据 JSON，值必须从批次冻结配置和真实执行记录核对：

```json
{
  "provider": "openrouter",
  "batch_id": "B-示例",
  "harness_version": 3,
  "reasoning_effort": "high",
  "concurrency": 2,
  "conditions": {
    "cli_version": "codex-cli 版本",
    "code_sha256": "实际代码身份哈希",
    "windows_sandbox": "unelevated",
    "max_audit_rounds": 8,
    "timeout_seconds": 1800
  },
  "interruption_cause": null
}
```

运行以下命令；传入 run 目录及元数据文件的实际路径：

```powershell
python scripts/case3_results.py --add-run <run目录> --metadata <元数据.json>
python scripts/case3_results.py --check
```

导入校验 case 输入哈希、协议和 harness、审计证据数量、主要条件及 run ID 去重；然后保存 `result.json` 快照、追加台账并重新生成表。导入前须人工核对元数据和结果快照中是否有不应公开的信息。只读的 `--check` 用于检查表是否与台账一致。统计口径改动应更新脚本、本文和表，并重新生成结果。

旧批次的汇总快照保存在现有的 `spec-v5-harness2-case3-all-results.json` 和 `case3-v2-v3-valid-results.json` 中，其中包含审计发现数量及调用状态，但完整原始日志不在本仓库。最新运行的结果快照保存在 `case3-evidence/`，原始日志仍在运行机器。台账是当前可核实的历史清单；若发现其他历史批次，应核对条件、审计证据和 run ID 后再导入，不能假定现有清单穷尽所有历史运行。
