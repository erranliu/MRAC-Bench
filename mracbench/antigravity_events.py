"""Translate Antigravity stream-json into the shared harness v3 monitor."""

from .invocation_monitor import InvocationMonitor


class AntigravityMonitor(InvocationMonitor):
    def __init__(self, start, model, servers):
        super().__init__(start)
        self.model = model
        self.servers = servers
        self.thread_id = None
        self.result = None
        self.messages = {}
        self.completed_messages = set()
        self.protocol_error = None
        self.initialized = False

    def reject(self, reason):
        self.protocol_error = reason
        self.failed = True

    def observe(self, event, now):
        self.event_count += 1
        self.last_event = now
        kind = event.get("event")
        identity = event.get("conversation_id")
        if kind == "init":
            if self.initialized or not isinstance(identity, str) or not identity:
                self.reject("Missing or repeated Antigravity session identity")
            self.initialized = True
            self.thread_id = identity
            if event.get("init", {}).get("model") != self.model:
                self.reject("Antigravity selected a different model")
        elif kind == "step_update":
            step = event.get("step_update", {})
            if step.get("conversation_id") != self.thread_id:
                self.reject("Antigravity step belongs to a different session")
            index = str(step.get("step_index"))
            state = step.get("state")
            if step.get("step_type") == "agent_response":
                if type(step.get("step_index")) is not int or step["step_index"] < 0:
                    self.reject("Invalid Antigravity response step index")
                    return
                delta = step.get("text_delta", "")
                if not isinstance(delta, str):
                    self.reject("Invalid Antigravity response delta")
                    return
                self.messages[index] = self.messages.get(index, "") + delta
                if state == "DONE":
                    self.completed_messages.add(index)
                    # CLI result.response includes every response step in the turn,
                    # including progress messages before intervening tool calls.
                    self.final_message = "".join(
                        self.messages[key] for key in sorted(self.completed_messages, key=int)
                    )
            elif step.get("step_type") == "tool":
                info = step.get("tool_info", {})
                params = info.get("parameters", {})
                name = step.get("tool_name", info.get("name", ""))
                server, tool = params.get("ServerName"), params.get("ToolName")
                if name.startswith("mcp_"):
                    for candidate in self.servers:
                        prefix = f"mcp_{candidate}_"
                        if name.startswith(prefix):
                            server, tool = candidate, name[len(prefix) :]
                            break
                if server not in self.servers or (
                    name != "call_mcp_tool" and name != f"mcp_{server}_{tool}"
                ):
                    self.reject(f"Tool outside the scoped MCP profile: {name}")
                item = {"id": index, "type": "mcp_tool_call", "server": server, "tool": tool}
                if state in {"ACTIVE", "PENDING", "RUNNING"}:
                    super().observe({"type": "item.started", "item": item}, now)
                    self.event_count -= 1
                elif state in {"DONE", "ERROR", "CANCELLED"}:
                    item["status"] = "completed" if state == "DONE" else "failed"
                    super().observe({"type": "item.completed", "item": item}, now)
                    self.event_count -= 1
            elif step.get("step_type") == "error_message":
                self.failed = True
        elif kind == "result":
            if self.result is not None:
                self.reject("Multiple Antigravity results in a single invocation")
            self.result = event.get("result", {})
            if (
                not self.initialized
                or self.result.get("conversation_id") != self.thread_id
                or self.result.get("num_turns") != 1
            ):
                self.reject("Expected one fresh Antigravity turn")
            if self.result.get("status") != "SUCCESS":
                self.failed = True
            if any(
                text and index not in self.completed_messages
                for index, text in self.messages.items()
            ):
                self.reject("Antigravity response step did not complete")
            self.completed_at = now

    @property
    def final_text(self):
        value = (self.result or {}).get("response", "")
        return value if isinstance(value, str) else ""
