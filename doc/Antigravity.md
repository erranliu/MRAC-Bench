# Antigravity CLI 执行器

原生 Windows 支持通过官方 `agy` CLI 运行 `spec-mrac-v2@7`，并兼容历史 @6。需要已登录的
Antigravity 账号、账号可用的明确模型 slug，以及原生 `agy.exe`。
不抽取登录 token，不转发私有接口，不使用 Responses provider。

```powershell
uv run mracbench run --case steerline-pr196 --protocol spec-mrac-v2 --agent-backend antigravity --antigravity-executable C:\tools\agy.exe --model gemini-4-neon-high --reasoning-effort high --max-rounds 8 --timeout 1800
```

`steerline-pr196` 是本仓库保存的 case3 v1 源包。运行前可对照注册包核对原始
Spec SHA-256、基线 commit 和附件哈希。当前入口为独立 `run` / `trial`；
受管运行和批次仍使用 Codex。恢复自动从保存的 agent type 选择执行器：

```powershell
uv run mracbench resume --run-dir C:\runs\<run-id> --antigravity-executable C:\tools\agy.exe
```

恢复仍要求相同执行器版本；模型、强度、协议和预算沿用原快照。
不支持在 Antigravity 下选择 @6/@7 以外的协议修订、Orchestrator 或 Responses provider。
强度必须与 slug 后缀一致，不允许静默回退。

## 执行条件与证据

每个阶段创建全新的官方 CLI 进程、会话、空工作目录和临时配置用户目录。
子进程 `USERPROFILE` 指向该临时目录，官方 CLI 通过当前 Windows 用户的
凭证管理器自动登录。既有用户配置、规则、插件、hooks 和会话不会复制进去。
不修改本机全局设置、PATH 或用户规则。临时配置目录在调用后清理，不把认证
状态复制到 run 证据；模型 prompt 和原始 stream-json 单独保存。

执行条件标记为 `antigravity_cli` / `isolated-mcp-only`：自定义主执行器的
`tools: []` 不加载原生工具，指定的仓库、Spec MCP 自动注入；通过 eager
配置向模型提供完整工具 schema。权限同时拒绝原生文件访问、命令和网络，
仅允许本阶段提供的 MCP 服务。审计只有只读仓库服务，修复增加限定到单份
Spec 的读写服务。模型在临时空目录中工作，源码读取、修改目标仍由原始
bench MCP 服务限定；固定仓库和修复 checkout 的前后校验保持原实现。

沿用 harness v3 的 `InvocationMonitor`：将官方 `init`、`step_update` 和
`result` 事件转换为完成及工具监督信号。记录真实会话 ID，要求独立审计身份。
单次调用必须恰好一个回合，init 模型必须匹配指定 slug；按数值步骤顺序拼接所有
已完成的 `agent_response` 文本（包括工具调用之间的进度说明），与 `result.response`
核对一致，不添加分隔符或改写原始文本。未完成的非空回复步骤也会拒绝。
未结束工具、错误事件、缺失回复或模型不匹配不会算成功。
完成后保留 30 秒收尾窗口，外层工具上限为 300 秒；MCP 服务配置的 45 秒
调用上限保留，Antigravity 将同一上限也用于连接。整轮超时仍由 `--timeout`
控制。所有强制清理、失败原因、工具年龄和调用 usage 都进入运行证据。

每轮额外保存 `antigravity-settings.json`、`antigravity-mcp.json` 和
`antigravity-agent.md`。`invocation.json` 保存 harness 版本、实际命令、隔离
配置及真实工作目录、执行 profile、会话 ID、工具监督和最终回复校验。
额度耗尽不自动启用付费 AI credits（`useG1Credits: false`）。
版本查询和阶段调用均关闭 CLI 自动更新，以免初始化时改变执行版本。

Spec @7 允许完整包裹 JSON 的单层代码围栏，解包后仍执行原有严格 schema 和
audit ID 校验；说明文字、多块、嵌套围栏和非法 JSON 继续拒绝。`needs_input`
采用相同规则，不能同时提交部分 Spec 修改。原始回复不改写，历史 @6 继续使用
原纯 JSON 规则。这个变化属于协议修订，外层 harness 仍为 v3。

这是所选模型 + Antigravity 的 MCP 执行条件。harness v3 指 bench 外层监督语义，
不表示 Antigravity 与 Codex 的原生系统提示词、工具集合或 OS 沙盒完全相同。
比较成绩时必须保留 agent type 与 execution profile，不能合并成相同执行条件。

官方接口参考：[headless](https://antigravity.google/docs/cli/headless/)、
[MCP eager tools](https://antigravity.google/docs/mcp)、
[自定义主执行器](https://antigravity.google/docs/subagents)、
[权限规则](https://antigravity.google/docs/permissions/)。
