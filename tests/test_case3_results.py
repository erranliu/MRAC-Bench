"""Exercise case3 imports without altering the published ledger or running a model."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest


@pytest.fixture
def ledger_import(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "case3_results", root / "scripts/case3_results.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    ledger = tmp_path / "case3-history.json"
    ledger.write_text('{"runs": []}', encoding="utf-8")
    monkeypatch.setattr(module, "LEDGER", ledger)
    monkeypatch.setattr(module, "REPORT", tmp_path / "report.md")
    run = tmp_path / "run"
    (run / "artifacts").mkdir(parents=True)
    (run / "artifacts/spec.initial.md").write_bytes(
        (root / "cases/steerline-pr196/spec.md").read_bytes()
    )
    (run / "audits").mkdir()
    (run / "audits/audit-01.json").write_text("{}", encoding="utf-8")
    (run / "raw/audit-01").mkdir(parents=True)
    result = {
        "run_id": "20261204T033534Z-steerline-pr196-698bd6bc",
        "case_id": "steerline-pr196",
        "case_version": 1,
        "protocol_id": "spec-mrac-v2",
        "protocol_version": 7,
        "agent": {"type": "antigravity_cli", "model": "gemini-4-neon-high", "version": "1.5.23"},
        "status": "CONVERGED",
        "audit_rounds": 1,
        "repair_rounds": 0,
        "trajectory": [{"audit": "audits/audit-01.json"}],
        "usage": {"wall_time_seconds": 120},
    }
    metadata = {
        "provider": "antigravity",
        "harness_version": 3,
        "reasoning_effort": "high",
        "concurrency": 1,
        "conditions": {
            "agent_type": "antigravity_cli",
            "execution_profile": "isolated-mcp-only",
            "windows_sandbox": None,
            "cli_version": "1.5.23",
            "max_audit_rounds": 8,
            "timeout_seconds": 1800,
        },
    }
    invocation = {
        "started": True,
        "harness_version": 3,
        "agent_type": "antigravity_cli",
        "execution_profile": "isolated-mcp-only",
        "model": "gemini-4-neon-high",
        "reasoning_effort": "high",
    }

    def execute():
        for path, data in (
            (run / "result.json", result),
            (tmp_path / "metadata.json", metadata),
            (run / "raw/audit-01/invocation.json", invocation),
        ):
            path.write_text(json.dumps(data), encoding="utf-8")
        monkeypatch.setattr(
            sys,
            "argv",
            ["case3_results", "--add-run", str(run), "--metadata", str(tmp_path / "metadata.json")],
        )
        module.main()
        return json.loads(ledger.read_text(encoding="utf-8"))["runs"]

    return module, result, metadata, invocation, execute


def test_import_antigravity_preserves_evidence_and_checks_report(ledger_import, monkeypatch):
    module, result, metadata, _, execute = ledger_import
    rows = execute()
    assert rows[0]["conditions"] == metadata["conditions"]
    assert rows[0]["protocol_version"] == 7
    snapshot = module.LEDGER.parent / "case3-evidence" / f"{result['run_id']}.json"
    assert snapshot.read_bytes() == (module.LEDGER.parent / "run/result.json").read_bytes()
    before = module.LEDGER.read_bytes(), snapshot.read_bytes(), module.REPORT.read_bytes()
    with pytest.raises(ValueError, match="already exists"):
        execute()
    assert before == (module.LEDGER.read_bytes(), snapshot.read_bytes(), module.REPORT.read_bytes())
    monkeypatch.setattr(sys, "argv", ["case3_results", "--check"])
    module.main()


@pytest.mark.parametrize("version,harness", [(5, 2), (6, 3)])
def test_native_import_remains_supported(ledger_import, version, harness):
    _, result, metadata, invocation, execute = ledger_import
    result.update(run_id="run-" + "a" * 32, protocol_version=version)
    result["agent"]["type"] = "codex_exec"
    metadata["conditions"] = {
        "windows_sandbox": "unelevated",
        "max_audit_rounds": 8,
        "timeout_seconds": 1800,
    }
    metadata["provider"] = "openai"
    metadata["harness_version"] = invocation["harness_version"] = harness
    assert execute()[0]["protocol_version"] == version


@pytest.mark.parametrize(
    "key,value",
    [("windows_sandbox", "unelevated"), ("execution_profile", "native"), ("cli_version", "0.0")],
)
def test_rejects_mislabeled_antigravity_conditions(ledger_import, key, value):
    module, _, metadata, _, execute = ledger_import
    metadata["conditions"][key] = value
    with pytest.raises(ValueError, match="execution conditions"):
        execute()
    assert json.loads(module.LEDGER.read_text())["runs"] == []
    assert not module.REPORT.exists()


@pytest.mark.parametrize("key,value", [("model", "other-model"), ("execution_profile", "native")])
def test_rejects_invocation_mismatch(ledger_import, key, value):
    _, _, _, invocation, execute = ledger_import
    invocation[key] = value
    with pytest.raises(ValueError, match="invocation conditions"):
        execute()


def test_render_keeps_execution_profiles_separate(ledger_import):
    module, _, _, _, execute = ledger_import
    rows = execute()
    native = dict(rows[0], run_id="run-" + "b" * 32, conditions={"windows_sandbox": "unelevated"})
    report = module.render({"runs": rows + [native]})
    assert "有效测试 **2 次**" in report
    assert "antigravity_cli / isolated-mcp-only | 1 |" in report
    assert "codex_exec / unelevated | 1 |" in report
