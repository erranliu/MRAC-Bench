import os
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from mracbench.antigravity_events import AntigravityMonitor
from mracbench.antigravity_exec import AGENT, AntigravityExecAdapter, session_config
from mracbench.models import AgentRequest, BenchError


@pytest.mark.parametrize("version,accepted", [(5, False), (6, True), (7, True), (8, False)])
def test_supported_protocol_revisions(version, accepted):
    adapter = AntigravityExecAdapter()
    protocol = SimpleNamespace(id="spec-mrac-v2", version=version)
    if accepted:
        adapter.validate_protocol(protocol)
    else:
        with pytest.raises(BenchError, match="supports spec-mrac-v2"):
            adapter.validate_protocol(protocol)


def init(monitor, model="gemini-4-neon-high"):
    monitor.observe({"event": "init", "conversation_id": "fresh-id", "init": {"model": model}}, 1)


def step(monitor, index, state, kind="tool", **fields):
    monitor.observe(
        {
            "event": "step_update",
            "step_update": {
                "conversation_id": "fresh-id",
                "step_index": index,
                "state": state,
                "step_type": kind,
                **fields,
            },
        },
        2 + index,
    )


def finish(monitor, response="完成\n", **fields):
    step(monitor, 5, "ACTIVE", "agent_response", text_delta="完")
    step(monitor, 5, "DONE", "agent_response", text_delta="成\n")
    monitor.observe(
        {
            "event": "result",
            "result": {
                "conversation_id": "fresh-id",
                "num_turns": 1,
                "status": "SUCCESS",
                "response": response,
                **fields,
            },
        },
        10,
    )


def test_eager_and_lazy_mcp_events_share_harness_completion_and_diagnostics():
    monitor = AntigravityMonitor(0, "gemini-4-neon-high", {"mrac_repository": {}})
    init(monitor)
    step(monitor, 1, "ACTIVE", tool_name="mcp_mrac_repository_repository_head")
    assert monitor.snapshot(4)["pending_tool_diagnostics"][0]["server"] == "mrac_repository"
    assert monitor.overdue_tool(304, 300) == "1"
    step(monitor, 1, "DONE", tool_name="mcp_mrac_repository_repository_head")
    info = {"parameters": {"ServerName": "mrac_repository", "ToolName": "repository_read"}}
    step(monitor, 2, "ACTIVE", tool_name="call_mcp_tool", tool_info=info)
    step(monitor, 2, "ERROR", tool_name="call_mcp_tool", tool_info=info)
    finish(monitor)
    assert monitor.verifies(monitor.final_text)
    assert monitor.snapshot(11)["failed_tools"] == 1
    assert not monitor.pending


@pytest.mark.parametrize(
    "failure", ["model", "session", "pending", "error", "mismatch", "multiple"]
)
def test_invalid_or_unfinished_turn_never_passes_completion(failure):
    monitor = AntigravityMonitor(0, "gemini-4-neon-high", {"mrac_repository": {}})
    init(monitor, "wrong" if failure == "model" else "gemini-4-neon-high")
    if failure == "pending":
        step(monitor, 1, "ACTIVE", tool_name="mcp_mrac_repository_repository_read")
    finish(
        monitor,
        response="different" if failure == "mismatch" else "完成\n",
        status="ERROR" if failure == "error" else "SUCCESS",
        conversation_id="other-id" if failure == "session" else "fresh-id",
        num_turns=2 if failure == "multiple" else 1,
    )
    assert not monitor.verifies(monitor.final_text)


def test_native_tool_or_unknown_server_is_a_protocol_error():
    monitor = AntigravityMonitor(0, "gemini-4-neon-high", {"mrac_repository": {}})
    init(monitor)
    step(monitor, 1, "ACTIVE", tool_name="invoke_subagent")
    assert monitor.protocol_error


@pytest.mark.parametrize("response", ["进度。\n最终。", "最终。", "进度。\n篡改。"])
def test_response_reconstructs_all_completed_steps_in_step_order(response):
    monitor = AntigravityMonitor(0, "gemini-4-neon-high", {"mrac_repository": {}})
    init(monitor)
    step(monitor, 2, "ACTIVE", "agent_response", text_delta="进")
    step(monitor, 2, "DONE", "agent_response", text_delta="度。\n")
    step(monitor, 3, "DONE", tool_name="mcp_mrac_repository_repository_head")
    step(monitor, 10, "DONE", "agent_response", text_delta="最终。")
    monitor.observe(
        {
            "event": "result",
            "result": {
                "conversation_id": "fresh-id",
                "num_turns": 1,
                "status": "SUCCESS",
                "response": response,
            },
        },
        20,
    )
    assert monitor.final_message == "进度。\n最终。"
    assert monitor.verifies(monitor.final_text) == (response == "进度。\n最终。")


def test_unfinished_response_step_does_not_pass_using_an_earlier_complete_message():
    monitor = AntigravityMonitor(0, "gemini-4-neon-high", {"mrac_repository": {}})
    init(monitor)
    step(monitor, 1, "DONE", "agent_response", text_delta="进度。")
    step(monitor, 2, "ACTIVE", "agent_response", text_delta="未完成")
    monitor.observe(
        {
            "event": "result",
            "result": {
                "conversation_id": "fresh-id",
                "num_turns": 1,
                "status": "SUCCESS",
                "response": "进度。",
            },
        },
        20,
    )
    assert not monitor.verifies(monitor.final_text)
    assert "did not complete" in monitor.protocol_error


def request(tmp_path):
    return AgentRequest(
        "test",
        tmp_path,
        tmp_path / "raw",
        10,
        "gemini-4-neon-high",
        reasoning_effort="high",
        mcp_servers={
            "mrac_repository": {
                "command": sys.executable,
                "args": ["-m", "mracbench.repository_mcp"],
            }
        },
    )


def test_config_enforces_single_model_readonly_and_only_eager_scoped_mcp(tmp_path):
    req = request(tmp_path)
    settings, mcp = session_config(req)
    assert "command(*)" in settings["permissions"]["deny"]
    assert "read_file(*)" in settings["permissions"]["deny"]
    assert settings["permissions"]["allow"] == ["mcp(mrac_repository/*)"]
    assert all(tool["eager"] for tool in mcp["mcpServers"]["mrac_repository"]["tools"].values())
    assert "tools: []" in AGENT and "subagent: false" in AGENT
    for changed in [
        replace(req, model=None),
        replace(req, model="gemini-pro-orchestrator-neon"),
        replace(req, reasoning_effort="xhigh"),
        replace(req, mcp_servers={"external": {}}),
        replace(req, mcp_servers={"mrac_spec_file": {}}),
    ]:
        with pytest.raises(ValueError):
            session_config(changed)


@pytest.mark.skipif(os.name != "nt", reason="Windows profile isolation")
@pytest.mark.parametrize(
    "mode", ["success", "multi-message", "hang", "pending", "missing", "failure", "tool-timeout"]
)
def test_real_subprocess_stream_supervision_and_profile_isolation(tmp_path, mode):
    stub = tmp_path / "stub.py"
    stub.write_text(
        """import json, os, sys, time
from pathlib import Path
if '--version' in sys.argv:
 print('test-agy'); raise SystemExit
root=Path(os.environ['USERPROFILE'])
assert root.name == 'user'
assert not (root/'.gemini'/'GEMINI.md').exists()
agent=(root/'.gemini'/'config'/'agents'/'mrac-bench.md').read_text()
assert 'tools: []' in agent
assert json.loads((root/'.gemini'/'config'/'mcp_config.json').read_text())['mcpServers']
assert len(sys.stdin.readlines()) == 1
def emit(e): print(json.dumps(e), flush=True)
emit({'event':'init','conversation_id':'new-session','init':{'model':'gemini-4-neon-high'}})
def tool(state):
 emit({'event':'step_update','step_update':{'conversation_id':'new-session','step_index':2,
 'state':state,'step_type':'tool','tool_name':'mcp_mrac_repository_repository_head'}})
mode=MODE
if mode == 'multi-message':
 emit({'event':'step_update','step_update':{'conversation_id':'new-session','step_index':1,
 'state':'DONE','step_type':'agent_response','text_delta':'progress; '}})
 tool('ACTIVE'); tool('DONE')
if mode in ('pending','tool-timeout'): tool('ACTIVE')
if mode == 'tool-timeout': time.sleep(20)
if mode != 'missing':
 emit({'event':'step_update','step_update':{'conversation_id':'new-session','step_index':3,
 'state':'DONE','step_type':'agent_response','text_delta':'complete'}})
 emit({'event':'result','result':{'conversation_id':'new-session','num_turns':1,
 'status':'ERROR' if mode=='failure' else 'SUCCESS',
 'response':('progress; ' if mode=='multi-message' else '')+'complete',
 'usage':{'input_tokens':20,'output_tokens':2}}})
if mode == 'hang': time.sleep(20)
""".replace("MODE", repr(mode)),
        encoding="utf-8",
    )
    adapter = AntigravityExecAdapter(
        command=[sys.executable, str(stub)], completion_grace_seconds=0.1, tool_timeout_seconds=0.2
    )
    result = adapter.run(request(tmp_path))
    assert result.started
    if mode in {"success", "multi-message", "hang"}:
        assert result.success, result.error_message
        assert result.final_text == (
            "progress; complete" if mode == "multi-message" else "complete"
        )
        assert result.usage == {"input_tokens": 20, "output_tokens": 2}
        assert result.metadata["thread_id"] == "new-session"
        if mode == "hang":
            assert result.metadata["validated_completed_turn"] is True
    else:
        assert result.error_type == "EXECUTION_ENVIRONMENT_ERROR"
    assert result.metadata["harness_version"] == 3
    assert not Path(result.metadata["isolated_user_profile"]).exists()
    assert (tmp_path / "raw" / "invocation.json").is_file()
