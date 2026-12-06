"""Render the case3 ledger. The ledger, not the generated table, is authoritative."""

import argparse
import hashlib
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "doc/benchmarks/case3-history.json"
REPORT = ROOT / "doc/benchmarks/case3-history.md"
NORMAL = {"CONVERGED", "NON_CONVERGED", "PAUSED"}
INTERRUPTED = {
    "AGENT_ERROR",
    "AUDIT_INVALID",
    "FIX_INVALID",
    "PARSE_ERROR",
    "TIMEOUT",
    "EXECUTION_ENVIRONMENT_ERROR",
    "EXECUTION_POLICY_ERROR",
    "REPOSITORY_ACCESS_ERROR",
    "REPOSITORY_ERROR",
    "CASE_ERROR",
}


def execution_condition(row):
    conditions = row.get("conditions", {})
    agent = conditions.get("agent_type", "codex_exec")
    profile = conditions.get("execution_profile") or conditions.get("windows_sandbox", "unknown")
    return f"{agent} / {profile}"


def classification(r):
    status = r["raw_status"]
    if status == "CONVERGED":
        return "收敛"
    if status in {"NON_CONVERGED", "PAUSED"}:
        return "未收敛"
    if status in INTERRUPTED and r["completed_audits"] > 4:
        return "中断未收敛"
    return "排除"


def render(data):
    rows = data["runs"]
    ids = [r["run_id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate run_id in ledger")
    groups = defaultdict(list)
    for r in rows:
        for key in (
            "run_id",
            "model",
            "provider",
            "raw_status",
            "completed_audits",
            "attempted_audits",
            "wall_time_seconds",
            "harness_version",
            "protocol_version",
        ):
            if r.get(key) is None:
                raise ValueError(f"{r.get('run_id')}: missing {key}")
        if not 0 <= r["completed_audits"] <= r["attempted_audits"]:
            raise ValueError(f"{r['run_id']}: invalid audit counts")
        if classification(r) != "排除":
            groups[
                (r.get("display_model") or r["model"], r["provider"], execution_condition(r))
            ].append(r)
    included = [r for rs in groups.values() for r in rs]
    lines = [
        "# case3 v1 · harness v2 / v3 历史成绩",
        "",
        (
            f"有效测试 **{len(included)} 次**，其中完整流程 {sum(r['raw_status'] in NORMAL for r in included)} 次，"
            f"符合门槛的中断 {sum(classification(r) == '中断未收敛' for r in included)} 次。"
        ),
        "",
        "| 模型 | 来源 | 执行条件 | 有效次数 | 收敛 / 未收敛（含中断） | 中断 | 平均时间 | 收敛率 | 平均完成审计次数 |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for (model, provider, execution), rs in sorted(groups.items()):
        full = [r for r in rs if r["raw_status"] in NORMAL]
        c = sum(r["raw_status"] == "CONVERGED" for r in full)
        interrupted = sum(classification(r) == "中断未收敛" for r in rs)
        rate = f"{c / len(rs):.0%}（{c}/{len(rs)}）"
        lines.append(
            f"| {model} | {provider} | {execution} | {len(rs)} | {c} / {len(rs) - c} | {interrupted} | "
            f"{sum(r['wall_time_seconds'] for r in rs) / len(rs) / 60:.1f} 分钟 | {rate} | "
            f"{sum(r['completed_audits'] for r in rs) / len(rs):.1f} |"
        )
    lines += [
        "",
        (
            "有效结果包括正常收敛、预算耗尽或协议暂停；执行中断若成功完成超过 4 次审计，"
            "计为有效未收敛，并进入收敛率分母。运行中、待输入及独立诊断重放不纳入。"
            "平均耗时和平均完成审计次数包含符合门槛的中断；中断耗时只计算到终止。"
        ),
        "",
        (
            "收敛率 = 收敛次数 / 全部有效测试次数；暂停按未收敛处理。"
            "审计门槛只计算成功完成且通过验证的审计，不计失败的审计调用。"
        ),
        "",
        (
            "同一 case3 v1、high、审计上限 8 轮；harness v2 对应协议 @5，v3 对应 @6 或 @7。"
            "原生 Codex 使用 unelevated；Antigravity 使用 isolated-mcp-only，不能视为同一 OS 沙盒或原生工具条件。"
            "@7 仅增加完整单层 JSON 围栏兼容，内部校验和收敛规则保持不变。"
            "执行条件分别列出并分组；各批次并发、CLI 和代码版本可能不同，模型别名不保证权重不变。"
        ),
        "",
        "| run ID | 模型 | 执行条件 | 结果 | 原始状态 | 审计完成 / 启动 | 修复调用 | 时间 | 版本 | 证据 |",
        "|---|---|---|---|---|---:|---:|---:|---|---|",
    ]
    for r in sorted(included, key=lambda x: (x.get("display_model") or x["model"], x["run_id"])):
        evidence = r.get("evidence", "历史汇总快照")
        lines.append(
            f"| `{r['run_id']}` | {r.get('display_model') or r['model']} | {execution_condition(r)} | {classification(r)} | "
            f"{r['raw_status']} | {r['completed_audits']} / {r['attempted_audits']} | "
            f"{r.get('repair_rounds', '未知')} | {r['wall_time_seconds'] / 60:.1f} 分钟 | "
            f"@{r['protocol_version']} / v{r['harness_version']} | {evidence} |"
        )
    lines += [
        "",
        (
            "[数据台账](case3-history.json)记录所有已整理运行、来源、条件及中断原因；"
            "原始日志若未随仓库归档，在数据中明确标注。"
        ),
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="check generated report without changing it"
    )
    parser.add_argument("--add-run", type=Path, help="completed run directory to add")
    parser.add_argument("--metadata", type=Path, help="JSON metadata for --add-run")
    args = parser.parse_args()
    data = json.loads(LEDGER.read_text(encoding="utf-8"))
    if bool(args.add_run) != bool(args.metadata) or (args.check and args.add_run):
        parser.error("--add-run and --metadata must be used together, not with --check")
    if args.add_run:
        run = args.add_run
        result = json.loads((run / "result.json").read_bytes())
        meta = json.loads(args.metadata.read_bytes())
        for k in ("provider", "harness_version", "reasoning_effort", "concurrency", "conditions"):
            if meta.get(k) is None:
                raise ValueError(f"metadata missing {k}")
        if result["case_id"] != "steerline-pr196" or result["case_version"] != 1:
            raise ValueError("wrong case")
        if result["protocol_id"] != "spec-mrac-v2" or (
            result["protocol_version"],
            meta["harness_version"],
        ) not in {(5, 2), (6, 3), (7, 3)}:
            raise ValueError("wrong protocol or harness")
        initial = (run / "artifacts/spec.initial.md").read_bytes()
        if (
            hashlib.sha256(initial).hexdigest()
            != "63077ed93d2106435ff1c0a97170e0aa7efd4303d7c69be2fcd379de86e733be"
        ):
            raise ValueError("case input hash differs")
        conditions = meta["conditions"]
        if (
            meta["reasoning_effort"] != "high"
            or conditions.get("max_audit_rounds") != 8
            or conditions.get("timeout_seconds") != 1800
        ):
            raise ValueError("run conditions do not match the table")
        agent_type = result["agent"]["type"]
        if agent_type == "antigravity_cli":
            if (
                result["protocol_version"] not in {6, 7}
                or conditions.get("agent_type") != agent_type
                or conditions.get("execution_profile") != "isolated-mcp-only"
                or conditions.get("windows_sandbox") is not None
                or conditions.get("cli_version") != result["agent"]["version"]
            ):
                raise ValueError("Antigravity execution conditions do not match the run")
        elif (
            agent_type != "codex_exec"
            or conditions.get("agent_type", "codex_exec") != agent_type
            or conditions.get("execution_profile") not in {None, "unelevated"}
            or conditions.get("windows_sandbox") != "unelevated"
        ):
            raise ValueError("native Codex runs require unelevated sandbox")
        rid = result["run_id"]
        if not re.fullmatch(
            r"(?:run-[0-9a-f]{32}|[0-9]{8}T[0-9]{6}Z-[A-Za-z0-9_-]{1,64}-[0-9a-f]{8})", rid
        ):
            raise ValueError("invalid run_id")
        if any(r["run_id"] == rid for r in data["runs"]):
            raise ValueError("run_id already exists")
        completed = sum(1 for t in result["trajectory"] if t.get("audit"))
        if completed != len(list((run / "audits").glob("audit-*.json"))):
            raise ValueError("completed audits do not match saved audit files")
        invocations = [json.loads(p.read_bytes()) for p in run.glob("raw/*/invocation.json")]
        versions = {i.get("harness_version") for i in invocations if i.get("started")}
        if versions != {meta["harness_version"]}:
            raise ValueError("harness version does not match invocation records")
        if agent_type == "antigravity_cli" and any(
            i.get("agent_type") != agent_type
            or i.get("execution_profile") != conditions["execution_profile"]
            or i.get("model") != result["agent"]["model"]
            or i.get("reasoning_effort") != meta["reasoning_effort"]
            for i in invocations
            if i.get("started")
        ):
            raise ValueError("Antigravity invocation conditions do not match metadata")
        error = result.get("error") or {}
        row = {
            "run_id": rid,
            "batch_id": meta.get("batch_id"),
            "model": result["agent"]["model"],
            "provider": meta["provider"],
            "raw_status": result["status"],
            "attempted_audits": result["audit_rounds"],
            "completed_audits": completed,
            "repair_rounds": result["repair_rounds"],
            "wall_time_seconds": result["usage"]["wall_time_seconds"],
            "reasoning_effort": meta["reasoning_effort"],
            "protocol_version": result["protocol_version"],
            "harness_version": meta["harness_version"],
            "conditions": conditions,
            "concurrency": meta["concurrency"],
            "error_stage": error.get("stage"),
            "error_type": error.get("type"),
            "interruption_cause": meta.get("interruption_cause"),
            "evidence": f"[结果快照](case3-evidence/{rid}.json)",
            "source": "result.json（完整原始日志未随仓库归档）",
        }
        if meta.get("display_model"):
            row["display_model"] = meta["display_model"]
        data["runs"].append(row)
        render(data)  # validate before writing anything
        dest = LEDGER.parent / "case3-evidence" / f"{rid}.json"
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(run / "result.json", dest)
        LEDGER.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    output = render(data)
    if args.check:
        if not REPORT.exists() or REPORT.read_text(encoding="utf-8") != output:
            raise SystemExit("Report is stale; run python scripts/case3_results.py")
    else:
        REPORT.write_text(output, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
