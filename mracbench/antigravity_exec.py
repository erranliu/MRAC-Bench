"""Official Antigravity CLI, isolated per stage and limited to benchmark MCP tools.

Windows uses USERPROFILE for the disposable configuration home while the official
CLI signs in through the current user's OS credential manager. No token extraction,
proxy, private API, or global configuration mutation is involved.
"""

import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from .antigravity_events import AntigravityMonitor
from .codex_exec import HARNESS_VERSION, kill_tree, send_prompt
from .models import AgentResult, BenchError
from .repository_mcp import TOOLS as REPOSITORY_TOOLS
from .runs import utc_now, write_json
from .spec_file_mcp import TOOLS as SPEC_TOOLS

TOOL_NAMES = {
    "mrac_repository": [t["name"] for t in REPOSITORY_TOOLS],
    "mrac_spec_file": [t["name"] for t in SPEC_TOOLS],
}
AGENT = """---
name: mrac-bench
description: Execute the supplied MRAC benchmark stage with its scoped MCP tools.
mainAgent: true
subagent: false
tools: []
---
Follow the supplied benchmark stage instructions. Use only its provided MCP tools.
Do not delegate, access the network, or read other conversations or workspaces.
"""


def session_config(request):
    if request.output_schema is not None:
        raise ValueError("Antigravity MCP profile does not accept a transport output schema")
    if not request.model or "orchestrator" in request.model.lower():
        raise ValueError("Antigravity requires an explicit single model, not an orchestrator")
    if request.reasoning_effort and not request.model.endswith("-" + request.reasoning_effort):
        raise ValueError("Antigravity model slug must pin the requested reasoning effort")
    if not request.mcp_servers or set(request.mcp_servers) - TOOL_NAMES.keys():
        raise ValueError("Antigravity currently supports only the repository/Spec MCP profile")
    if request.readonly and "mrac_spec_file" in request.mcp_servers:
        raise ValueError("Read-only Antigravity stages cannot expose Spec editing")
    servers = {}
    for name, config in request.mcp_servers.items():
        servers[name] = {
            "command": config["command"],
            "args": config.get("args", []),
            "timeoutSeconds": config.get("tool_timeout_sec", 45),
            "enabledTools": TOOL_NAMES[name],
            "tools": {tool: {"eager": True, "background": "off"} for tool in TOOL_NAMES[name]},
        }
    settings = {
        "agentMode": "",
        "toolPermission": "request-review",
        "artifactReviewPolicy": "always-proceed",
        "useG1Credits": False,
        "permissions": {
            "allow": [f"mcp({name}/*)" for name in servers],
            "deny": [
                "read_file(*)",
                "write_file(*)",
                "command(*)",
                "read_url(*)",
                "execute_url(*)",
            ],
        },
    }
    return settings, {"mcpServers": servers}


class AntigravityExecAdapter:
    agent_type = "antigravity_cli"
    provider = None
    windows_sandbox = None
    execution_profile = "isolated-mcp-only"

    def __init__(
        self,
        executable="agy",
        command=None,
        *,
        completion_grace_seconds=30,
        tool_timeout_seconds=300,
    ):
        self.executable = executable
        self._command = command
        self.completion_grace_seconds = completion_grace_seconds
        self.tool_timeout_seconds = tool_timeout_seconds
        if completion_grace_seconds <= 0 or tool_timeout_seconds <= 0:
            raise ValueError("Completion grace and tool timeout must be positive")

    def command(self):
        if self._command:
            return list(self._command)
        found = shutil.which(self.executable)
        if not found:
            raise FileNotFoundError(f"Antigravity executable not found: {self.executable}")
        if Path(found).suffix.lower() in {".cmd", ".bat", ".ps1"}:
            raise ValueError("Use the native Antigravity CLI executable")
        return [found]

    def validate_protocol(self, protocol):
        if protocol.id != "spec-mrac-v2" or protocol.version not in {6, 7}:
            raise BenchError("CASE_ERROR", "Antigravity supports spec-mrac-v2@6/@7 only")

    def version(self):
        try:
            p = subprocess.run(
                [*self.command(), "--version"],
                env={**os.environ, "AGY_CLI_DISABLE_AUTO_UPDATE": "1"},
                capture_output=True,
                encoding="utf-8",
                timeout=10,
                check=False,
            )
            return p.stdout.strip() if p.returncode == 0 else None
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

    def run(self, request):
        start = time.monotonic()
        raw = request.raw_dir
        raw.mkdir(parents=True, exist_ok=True)
        result = AgentResult()
        monitor = None
        process = None
        forced_cleanup = False
        invocation = {
            "started_at": utc_now(),
            "started": False,
            "cwd": str(request.workspace),
            "model": request.model,
            "reasoning_effort": request.reasoning_effort,
            "readonly": request.readonly,
            "timeout_seconds": request.timeout_seconds,
            "harness_version": HARNESS_VERSION,
            "agent_type": self.agent_type,
            "execution_profile": self.execution_profile,
            "ignore_user_config": True,
            "apps_enabled": False,
            "native_tools_enabled": False,
            "multi_agent_enabled": False,
            "completion_grace_seconds": self.completion_grace_seconds,
            "tool_timeout_seconds": self.tool_timeout_seconds,
        }
        prompt = request.prompt
        (raw / "request.txt").write_text(prompt, encoding="utf-8")
        for name in ("stdout.txt", "stderr.txt", "final.txt"):
            (raw / name).write_bytes(b"")
        try:
            settings, mcp = session_config(request)
            write_json(raw / "antigravity-settings.json", settings)
            write_json(raw / "antigravity-mcp.json", mcp)
            (raw / "antigravity-agent.md").write_text(AGENT, encoding="utf-8")
            if os.name != "nt":
                raise ValueError(
                    "Antigravity profile isolation is currently supported on Windows only"
                )
            with tempfile.TemporaryDirectory(prefix="mrac-agy-") as temporary:
                root = Path(temporary)
                workspace, profile = root / "workspace", root / "user"
                workspace.mkdir()
                config = profile / ".gemini" / "config"
                (config / "agents").mkdir(parents=True)
                write_json(config / "mcp_config.json", mcp)
                (config / "agents" / "mrac-bench.md").write_text(AGENT, encoding="utf-8")
                settings_path = root / "settings.json"
                write_json(settings_path, settings)
                command = [
                    *self.command(),
                    "--agent",
                    "mrac-bench",
                    "--model",
                    request.model,
                    "--settings",
                    str(settings_path),
                    "--disable-slash-commands",
                    "--input-format",
                    "stream-json",
                    "--output-format",
                    "stream-json",
                ]
                if request.reasoning_effort:
                    command += ["--effort", request.reasoning_effort]
                env = os.environ.copy()
                for key in (
                    "ANTIGRAVITY_CONVERSATION_ID",
                    "ANTIGRAVITY_PROJECT_ID",
                    "ANTIGRAVITY_LS_ADDRESS",
                    "ANTIGRAVITY_CSRF_TOKEN",
                    "GEMINI_API_KEY",
                    "GEMINI_BASE_URL",
                ):
                    env.pop(key, None)
                for key in list(env):
                    if key.startswith("AGY_LLM_GATEWAY_"):
                        env.pop(key)
                env.update(
                    USERPROFILE=str(profile),
                    AGY_CLI_DISABLE_AUTO_UPDATE="1",
                    PYTHONDONTWRITEBYTECODE="1",
                )
                invocation.update(
                    command=command, process_cwd=str(workspace), isolated_user_profile=str(profile)
                )
                with (raw / "stdout.txt").open("wb") as out, (raw / "stderr.txt").open("wb") as err:
                    process = subprocess.Popen(
                        command,
                        cwd=workspace,
                        env=env,
                        stdin=subprocess.PIPE,
                        stdout=out,
                        stderr=err,
                        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
                    )
                    result.started = True
                    invocation.update(started=True, pid=process.pid)
                    launched = time.monotonic()
                    invocation["startup_seconds"] = round(launched - start, 3)
                    monitor = AntigravityMonitor(launched, request.model, request.mcp_servers)
                    message = (
                        json.dumps(
                            {"event": "user", "message": {"content": prompt}}, ensure_ascii=False
                        )
                        + "\n"
                    )
                    writer = threading.Thread(
                        target=send_prompt, args=(process, message), daemon=True
                    )
                    writer.start()
                    next_progress = launched
                    while process.poll() is None:
                        current = time.monotonic()
                        monitor.read(raw / "stdout.txt", current)
                        if current >= next_progress:
                            invocation["progress"] = monitor.snapshot(current)
                            write_json(raw / "invocation.json", invocation)
                            next_progress = current + 1
                        completed = monitor.completed_at
                        overdue = monitor.overdue_tool(current, self.tool_timeout_seconds)
                        reason = None
                        if monitor.protocol_error:
                            result.error_type = "EXECUTION_ENVIRONMENT_ERROR"
                            result.error_message = monitor.protocol_error
                            reason = "invalid_event_stream"
                        elif completed is not None and (
                            current - completed >= self.completion_grace_seconds
                            or current - launched >= request.timeout_seconds
                        ):
                            forced_cleanup = True
                            reason = "process_remained_after_completed_turn"
                        elif completed is None and overdue is not None:
                            result.error_type = "EXECUTION_ENVIRONMENT_ERROR"
                            result.error_message = (
                                f"Tool {overdue} exceeded {self.tool_timeout_seconds} seconds"
                            )
                            reason = "tool_timeout"
                        elif completed is None and current - launched >= request.timeout_seconds:
                            result.error_type = "TIMEOUT"
                            result.error_message = (
                                f"Agent exceeded {request.timeout_seconds} seconds"
                            )
                            reason = "invocation_timeout"
                        if reason:
                            invocation["cleanup_reason"] = reason
                            kill_tree(process)
                            break
                        time.sleep(0.05)
                    writer.join(timeout=1)
                    result.exit_code = process.returncode
                monitor.read(raw / "stdout.txt", time.monotonic())
                finished = time.monotonic()
                result.final_text = monitor.final_text
                result.usage = (monitor.result or {}).get("usage")
                (raw / "final.txt").write_text(result.final_text, encoding="utf-8")
                invocation["thread_id"] = monitor.thread_id
                invocation["completion_validation"] = monitor.verification(result.final_text)
                if result.error_type is None:
                    if result.exit_code != 0 and not forced_cleanup:
                        result.error_type = "AGENT_ERROR"
                        result.error_message = (monitor.result or {}).get(
                            "error"
                        ) or f"Antigravity exited with code {result.exit_code}"
                    elif not monitor.verifies(result.final_text):
                        result.error_type = "EXECUTION_ENVIRONMENT_ERROR"
                        result.error_message = (
                            monitor.protocol_error
                            or "Antigravity final response or tool completion could not be verified"
                        )
                    elif forced_cleanup:
                        invocation["validated_completed_turn"] = True
                invocation["teardown_seconds"] = round(time.monotonic() - finished, 3)
        except (OSError, ValueError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
            if process is not None and process.poll() is None:
                kill_tree(process)
                result.exit_code = process.returncode
            result.error_type = "AGENT_ERROR"
            result.error_message = str(exc) or "Run interrupted"
        finally:
            result.duration_seconds = time.monotonic() - start
            result.stdout = (raw / "stdout.txt").read_text(encoding="utf-8", errors="replace")
            result.stderr = (raw / "stderr.txt").read_text(encoding="utf-8", errors="replace")
            if monitor:
                invocation["progress"] = monitor.snapshot(time.monotonic())
            invocation.update(
                ended_at=utc_now(),
                exit_code=result.exit_code,
                duration_seconds=result.duration_seconds,
                forced_cleanup=forced_cleanup,
                error_type=result.error_type,
                error_message=result.error_message,
            )
            result.metadata = invocation
            write_json(raw / "invocation.json", invocation)
        return result
