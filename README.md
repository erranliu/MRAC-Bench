# MRAC Bench · Spec Track · Milestone 1

MRAC Bench 在固定任务与仓库快照上，让模型进行多轮独立审计和修复，并记录能否达到协议定义的收敛状态。评测结果同时反映模型的审计与修复能力，以及模型的防御偏好，也就是它倾向于把哪些风险列为需要修复的问题。

当前支持四个并存协议：默认的 `spec-mrac-v2@7` 原样复制输入 Spec，每轮结合固定仓库审计，所有发现直接进入修复，无裁决阶段；`spec-mrac-v1` 保留生成 implementation Spec 的旧流程；`spec-flow-simple-v1@14` 保留初始化审计后纯 Spec 冻结的流程，接受项进入修复，不支持 BLOCKED；`exec-mrac-v1` 按显式选定的 Spec 实施代码，对照完整 diff 审计并修复。两个现行 Spec flow 的修复阶段都在每次 run 专用的隔离项目 checkout 中直接编辑 Spec 文件。协议契约、选择与维护规则见 [并存协议管理](doc/Protocols.md)。

case 与 protocol 独立，在运行时组合。不传 `--protocol` 时使用运行层默认的 `spec-mrac-v2`；显式指定时使用所选协议。case 不需要协议字段，旧 case 中残留的 `protocol` 字段不参与选择。

v2 需要相同 Spec 字节和仓库基线上的两次独立、空 findings 审计才冻结。审计仅输出 `audit_id/findings`，不要求 checks 或证据覆盖率评审。每项发现都要修复，包括 P3。连续六轮出现 P0–P2，在第六轮修复完成时暂停；clean 或 P3-only 重置该计数。它没有 BLOCKED 状态，必要输入缺失时保留 FIX。显式总预算耗尽返回 `NON_CONVERGED`。

## 评测意义、局限与项目定位

对于 Spec 驱动开发，如果模型能在实际任务规模下发现并修复关键问题，MRAC 收敛就意味着可以在模型能力范围内，依靠自动审计和修复实现可靠交付。如果在给定流程和预算内不收敛，就无法依靠这套自动审计与修复流程，把交付物质量稳定提升到可交付的水平。

收敛结果同时受 Spec 规模、模型能力和模型防御偏好影响。Spec 越大，通常越难收敛。当 Spec 的规模超出模型的审计能力时，模型却可能因为漏掉问题而轻易收敛。

1. **审计能力太弱的模型反而可能更容易收敛。** 如果模型从第一轮开始就漏掉了实际存在的问题，连续两轮都没有报告发现，流程就可能判定收敛，即使问题仍然存在。
2. **模型能力接近时，防御偏好的影响会远大于能力差异。** 对同一风险，有的模型会要求加入防御性约束，有的模型会接受现有设计。这种判断差异会直接影响报告的问题数、修复轮数和最终能否收敛。

这个项目最初计划做成通用 benchmark。在这些局限解决之前，MRAC Bench 无法像通用 benchmark 那样给出一个可直接比较模型的单一结果，因此目前保留为个人实验工具。我们仍然认为，对于实际工作中某一特定规模的任务，模型能否达到 MRAC 收敛，关系到能否依靠自动审计和修复实现可靠交付，是 Spec 驱动开发中的关键指标。

## 快速开始

需要 Python 3.11+、Git、uv 和已登录的 Codex CLI。本实现已在 Windows 上使用 Codex CLI 0.145.0 验证；CLI 必须支持 `exec --ephemeral --ignore-user-config --ignore-rules --output-last-message` 等参数。

在本仓库根目录运行：

```bash
uv sync
codex --version
uv run python -m mracbench run --case psf__requests-1963 --protocol spec-mrac-v1 --model <model-name>
```

默认 OpenAI provider 下，模型名称必须是当前 Codex 账户可用的模型。建议显式指定 `--model`，以便准确记录实验条件。未指定时使用 Codex 内置默认模型，并在结果中记录 `model: null`；不会继承用户 config 中的模型或执行配置。外部 Responses provider 使用 `--provider-file` 和其服务支持的明确模型名，见[Provider 接入](doc/Providers.md)。

原生 Windows 也可使用官方 Antigravity CLI 执行 `spec-mrac-v2@7`（并兼容历史 @6），例如
`--agent-backend antigravity --model gemini-4-neon-high --reasoning-effort high`。
其 MCP 执行条件、独立运行与恢复方式见 [Antigravity 接入](doc/Antigravity.md)。

Spec @7 接受完整包裹 JSON 的单层 Markdown 代码围栏，再执行原有严格字段、ID 和
仓库证据校验；不提取混杂说明文字中的 JSON。历史 @6 及以前的输出接受规则保持不变。

内置 case 来自 [SWE-bench Lite](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Lite)，固定 Requests 的 commit `110048f9837f8441ea536804115e80b69f400277`。只需读取目标源码，不安装或运行目标仓库的依赖和测试。

`cases/steerline-pr196/` 保存 SteerLine PR #196 的初始 Spec 和三份固定附件，
仓库基线是实现前提交 `6dce3cf1abf293e18bd78f92677c72a3fa2f0210`。
可用源包 ID `steerline-pr196` 直接运行；注册时沿用显示名称 `case3`：

```powershell
uv run mracbench case register cases/steerline-pr196 --name case3 --request-id register-case3-v1
```

显示名称与源包 ID 分别保存；永久编号以注册返回值为准。

### 复现 case3 v1 的 Spec @6 / harness v3 high 测试

在 Windows PowerShell 中，从本仓库干净检出并切换到固定版本后运行：

```powershell
git checkout 440ef4636e9faf8b0554a85cb295b0964f0f17e9
uv sync --frozen --python 3.12.13
codex --version
uv run mracbench case register cases/steerline-pr196 --name case3 --request-id register-case3-v1
uv run mracbench run --managed --case case3 --case-version 1 --protocol spec-mrac-v2 --model gpt-6.2-sol --reasoning-effort high --windows-sandbox unelevated --max-rounds 8 --timeout 1800
```

将 `--model` 改为账户可用的模型即可复现对应模型的测试设置；例如
`gpt-6.2-astra`。需要已登录的 Codex CLI、模型访问权限和访问 GitHub 的网络；
上述 GPT-6.2 测试使用 `codex-cli 0.166.0`。固定版本包含协议 `spec-mrac-v2@6`
和 harness v3；运行记录的 `raw/<stage>/invocation.json` 可核对实际 harness 版本。
`--timeout` 是每次调用的秒数，第 8 轮只审计。上述命令用注册名称 `case3`，
无需假设新环境分配与其他机器相同的 `C000003` 编号。

同一输入、固定仓库基线和参数可以复现测试流程，但服务端模型更新、CLI、网络、
系统以及模型输出的随机性会影响结果；不能保证审计发现或收敛次数完全一致。
Windows Git 换行设置也可能使 Python 源文件字节哈希不同，虽然本次核对仅发现换行差异。

从其他项目制作 case：将 [casemaker.md](doc/casemaker.md) 交给该项目中的 AI，指定已定稿的 Spec 文件和实现前的仓库 commit。制作器原样封装 Spec，不从上下文补写需求；将生成的 case 目录复制到本仓库的 `cases/` 下即可。

`task.file` 指向固定输入文件（新 case 使用 `spec.md`），必填 `task.sha256` 为该文件原始字节的 SHA-256。loader 在启动 agent 前校验；缺失、格式错误或不匹配均返回 `CASE_ERROR`。已有 case 需补齐哈希。Spec 或基线变化时递增 case version；本仓库通过 `.gitattributes` 保留 case 文件的原始换行。

## 从 GitHub PR 制作候选 case

[pr-case 项目技能](.agents/skills/pr-case/SKILL.md) 提供 PR 链接 → 候选 Spec 和实现前基线 →
试跑 → 人工判断 → 入库或丢弃的流程。技能随仓库保存在 `.agents/skills/pr-case/`，
Codex 在本项目中发现并加载，无需安装到个人技能目录。在本项目的 Codex 聊天中输入：

```text
$pr-case https://github.com/owner/repo/pull/123
$pr-case https://github.com/owner/repo/pull/123 只用 gpt-6.1-sol，协议 spec-flow-simple-v1
```

默认 `gpt-5.6-luna` 和 `gpt-6.1-sol` 按顺序各完整试跑一次，默认协议为
`spec-mrac-v2`；指定模型列表替换默认列表，其他预算和超时沿用 Bench 默认值。
项目技能显式使用 `windows.sandbox="unelevated"`，新候选与旧候选重测都固定采用该实现，
并将设置记录在候选、试跑摘要及 run 配置中；审计和修复仍分别采用只读与 workspace-write。
每次试跑结束按本轮及各模型报告收敛/终态数量、总与平均完整 run 耗时、平均审计/修复轮数，
以及平均审计/修复调用耗时。均值标明有效样本数，不混入历史 run，不把未知值作为 0。
生成候选后直接试跑，结束后由用户判断：“保存”注册本次测试的输入 case 并清理；
“修改后再测”沿用候选；“不要了”丢弃；“清理临时 case”清理已停止的候选。

候选、调查仓库和运行产物集中放在 `<bench-home>/pr-case-scratch/`，不使用长期共享
仓库池。正式入库只保存 `case.yaml` 和输入 `spec.md`，其中记录 PR 来源链接；不额外
收集来源快照或验收报告。试跑失败保留现场，入库成功才自动清理；CONVERGED 不自动
触发入库。助手的 `create/list/test/save/clean` 命令和后续操作见技能说明。

## 配置

在制作或注册 case 前，可以直接试跑固定的 Spec 和实现前仓库快照：

```powershell
uv run mracbench trial --name candidate-pr --spec-file C:\inputs\spec.md --repository-url https://github.com/owner/repo.git --commit <完整实现前SHA> --model gpt-6-luna --reasoning-effort high
```

`trial` 默认使用 Spec flow（`spec-mrac-v2`），与普通 `run` 一致：每轮结合固定仓库
审计，所有 findings（含 P3）直接进入修复；同一 Spec 与基线上连续两次零 findings
才收敛，无独立裁决。仅显式指定 `--protocol spec-flow-simple-v1` 才运行 Simple flow。
它复用所选协议完整的审计、修复和冻结流程，不创建 `cases/` 包、不注册 case、
不分配 case 版本。输入按原始字节
保存在 run 的 `input/task.md` 和 `input/trial.yaml` 中，结果标记 `input_kind: trial`。
`--spec-path` 指定隔离修复 checkout 内的 Spec 路径（默认 `SPEC.md`）；引用约束可重复
传 `--related-spec <文件>`。输出目录、预算、超时、provider 以及暂停恢复规则与普通 run
一致。试跑结束后再决定是否用原始输入制作 case；修复后的 Spec 是 run 产物，不能自动
替代原始测试输入。需要固定 PR 初始状态时，应先核对最初 head 和实现前 parent SHA。

```bash
uv run python -m mracbench run \
  --case psf__requests-1963 \
  --protocol spec-mrac-v1 \
  --model <model-name> \
  --max-rounds 8 \
  --timeout 600
```

在 PowerShell 中可将命令写成一行。参数说明：

| 参数 | 含义 |
|---|---|
| `--case` | `cases/<id>/` 目录中的 case id |
| `--protocol` | 选择本次运行协议，默认 `spec-mrac-v2`；与 case 无关 |
| `--spec-file` | exec-mrac-v1 必填：显式选定的不可变执行 Spec；其他 run 协议不接受 |
| `--project-root` | case/protocol 所在项目根目录，默认当前目录 |
| `--model` | 传给每次 `codex exec` 的模型名 |
| `--provider-file` | 可选的 Responses provider YAML/JSON；凭证通过配置中的 env_key 从环境读取 |
| `--reasoning-effort` | 显式推理强度，保存并用于各阶段；不指定则使用 CLI/模型默认值 |
| `--max-rounds` | 覆盖最大 audit invocation 数，必须为正整数 |
| `--timeout` | 每次 agent invocation 超时秒数，必须为正整数 |
| `--runs-dir` | run 输出根目录，默认 `<project-root>/runs` |
| `--workspace-dir` | checkout 根目录，默认 `<project-root>/.workspaces`；exec 每个 run 有独立可写目录 |
| `--codex-executable` | Codex 可执行文件名称/路径，默认 `codex` |

v2 的总审计硬上限默认 8 轮，不读取 case 的历史轮数预算；显式 `--max-rounds` 可选择其他总预算。失败但已启动的 audit 也计入预算，clean 不重置累计轮数；@5 起第 8 轮审计完成即结束：满足双 clean 则 `CONVERGED`，否则 `NON_CONVERGED`，保存该轮全部 findings，不执行该轮修复，也不启动第 9 轮。resume 不扩充预算。历史 @2–@4 仍按其保存的预算完成最后一轮修复，不因新规则回写旧结果。两个旧 Spec 协议仍按命令参数 → case limits → protocol limits（默认 8）。exec-mrac-v1 每批固定 6 次 audit，耗尽后显式 resume 增加 6 次。超时优先级仍为命令参数 → case limits（默认 1800 秒）。连续 clean 固定要求 2 次。

运行退出码：`0` 为 `CONVERGED`，`1` 为 `NON_CONVERGED`，`2` 为配置/执行/校验错误，`3` 为 `PAUSED`；v2 另有 `5`（`NEEDS_INPUT`，阶段仍是 FIX）和 `6`（`ABORTED`）。当前协议不产生 BLOCKED；历史 spec-flow-simple-v1@1 的 BLOCKED 结果仅保留查看。v2 最少两次 audit 即可冻结。

运行 v2、查看状态和提供必要输入：

```powershell
uv run python -m mracbench run --case <case-id> --protocol spec-mrac-v2 --model gpt-5.6-luna --reasoning-effort high
uv run python -m mracbench status --run-dir C:\mrac-runs\<run-id>
uv run python -m mracbench resume --run-dir C:\mrac-runs\<run-id>
# 仅在有具体待答问题时提供 UTF-8 回答文件
uv run python -m mracbench resume --run-dir C:\mrac-runs\<run-id> --input-file C:\answers.md
uv run python -m mracbench report --run-dir C:\mrac-runs\<run-id>
```

v2 当前状态版本为 3。`resume` 使用保存的输入与协议快照，保持模型、基线和预算不变：暂停后继续新审计；未完成审计会被废弃并重新发起；FIX 保留所有待修复项。无新回答的 NEEDS_INPUT 只报告当前问题。历史 `spec-mrac-v2@1`（state 2）仅能 status/report，只读保留旧结果；@2/@3 的 state 3 运行继续按保存的协议快照恢复。spec-flow-simple-v1@4–@14（state 3）只支持 PAUSED 恢复；@1/state 1、@2/state 2 与 @3/state 3 的历史运行只读，不迁移旧 clean。

## 按 Spec 执行代码

```powershell
uv run python -m mracbench run --case <case-id> --protocol exec-mrac-v1 --spec-file C:\approved\spec.md --model gpt-5.6-luna --reasoning-effort high --runs-dir C:\mrac-runs --workspace-dir C:\mrac-workspaces
uv run python -m mracbench resume --run-dir C:\mrac-runs\<run-id>
```

exec 先在 `<workspace-dir>/exec/<run-id>/` 实施，然后独立只读审计 Spec + 完整产品 diff。
各阶段允许自行使用只读 Git 命令检查差异；普通 `git diff` 不含未跟踪文件，须同时
枚举并读取新增文件。prompt 提供 Spec、checkout 路径、基线 SHA 和候选 patch 路径/身份，
不提供完整文件清单。磁盘仅保存完整 patch 与候选身份元数据；校验时在内存计算整个
checkout（含 ignored 输出）的文件哈希，保留审计写入检测，不落盘完整文件清单。
所有发现（包括 P3）均需修复；相同 Spec、基线和代码候选连续两轮零问题才收敛。
第六轮有问题时保存问题并暂停，不执行该轮修复；继续时总额度增加六次，先修复再审计。
第六轮若是首次 clean，产品代码不变则继续保留。初次实施和修复不占 audit 预算。

Spec 原文、hash、每轮 patch、新增/删除/二进制文件、验证记录和续跑记录均保存。
默认协议仍是 spec-mrac-v2；只有显式选择 exec 才允许在独立 checkout 写代码。
运行器不自动提交、推送或向用户项目应用变更。完整边界见[协议管理文档](doc/Protocols.md)。

## 运行记录

结束时命令会打印 run id、终态和 `result.json` 的绝对路径。执行过程中可查看 `state.json`、`logs/runner.log` 和 raw 文件。

```text
runs/<run-id>/
  run.yaml                    # 有效配置、环境、输入哈希和仓库信息
  state.json                  # 最近一次阶段检查点；按协议支持暂停和未完成阶段恢复
  result.json                 # 最终状态、trajectory 和计数
  input/                      # case/task/protocol/prompts 原文快照
    repository-manifest.json  # checkout 文件内容哈希基线
  artifacts/
    spec.initial.md
    spec.round-01.md           # 第一次成功 repair 的完整正文
  audits/
    audit-01.json              # 通过校验的 audit
  raw/<stage>/
    request.txt               # 实际发送的完整 prompt
    stdout.txt                # Codex JSONL 事件流，执行时持续写盘
    stderr.txt                # 原始诊断输出，执行时持续写盘
    final.txt                 # 单独保存的最终回复
    invocation.json           # 命令、PID、时间、退出码、启动状态
    execution.json            # adapter 统一执行结果与可得 usage
    repository-before.json
    repository-after.json
  logs/
    runner.log
    repository.log
```

审计预算只统计已启动的 audit 调用，spec-flow-simple-v1 的仓库读取 preflight 不计 audit，初始化 audit 计入；repair 单独计数，仅有裁决的旧协议另外统计 review。v2 新运行按 reported_count/reported_by_severity 统计全部发现，不生成裁决记录。失败 audit 也有 trajectory 项，blocking 数为 `null`，状态为错误类型。调用未启动时保留 raw 错误记录但不计入 audit 轮数。无效 JSON 不会转换成 clean，也不会自动重试。

所有历史 spec 都保留；连续 clean 的两轮必须审计同一 artifact。最终结果附带 `final_artifact`，正常耗尽预算时也能查看最后一份 spec。

usage 的总 token/cost 当前记为 `null`；每次调用若有 Codex usage 则保存在 `execution.json`。墙钟时间有实际数值。

## 独立性与仓库保护

每个阶段使用新的 `codex exec`，不 resume 模型会话，不保留 session；Bench 的 PAUSED 恢复也会创建全新模型调用。调用忽略用户执行配置和规则文件，禁用 Web 搜索、多 agent 和 repository/user instruction 文档加载。各阶段输入通过明确的 JSON 字段或标记的文档数据块提供；metadata 和旧 audit 不进入 auditor prompt。spec-flow-simple-v1@4 起通过固定仓库只读 MCP 工具核验 HEAD、搜索源码并读取搜索结果；@7 起预检只校验工具事件，不要求模型重复输出 JSON；@9 允许用任意有效查询词搜索，只要求搜索所得源码行与后续读取吻合。@8 起 audit/review 接受单个末尾 JSON 代码块前有文字说明，内部 schema 和 ID 校验不变。Simple 的 init/review 可以调用仓库限定工具，冻结审计使用空工作目录；@12 起模型只接收当前 Spec，标识/hash 由 runner 保存。Simple @6–@9 的 repair 使用受限候选 MCP；@10 起与 v2 @3 起的 repair 改在本 run 复用的隔离项目 checkout 中直接编辑 Spec，runner 保存文件和 diff。v2 @4 的审计使用固定仓库只读 MCP 工具并核对实际 HEAD 和文件读取事件；不会自动加载本机用户规则。
原生 Windows 上，runner 默认显式为每次嵌套 CLI 调用设置 `windows.sandbox="elevated"`。这是因为 `--ignore-user-config` 也会略过用户配置中的 Windows 沙盒实现设置；只传 `--sandbox workspace-write` 会使当前环境的普通文件工具被策略拒绝。该设置保持各阶段原有的 read-only / workspace-write 沙盒边界。

Spec 协议采用 Codex read-only sandbox，并在调用前后检查 HEAD、Git 状态与文件内容哈希；包括忽略文件在内的新增/删除/修改均视为违规。exec 的 IMPLEMENT/FIX 使用 workspace-write，允许专属 checkout 的产品修改；AUDIT 只读并检查包括 ignored 文件在内的写入变化，所有阶段保护固定基线和 Git 控制状态。历史结果放在 checkout 外。隔离边界不等同于容器或严格的文件读取白名单：禁止读取父目录、历史 run 和外部来源也通过 protocol prompt 约束。

缓存以 URL 哈希和固定 SHA 区分，每次只 fetch 指定 commit。已污染的缓存不会自动 reset 或删除，下一次运行会返回 `REPOSITORY_ERROR`。排查后可选择新的 `--workspace-dir`。Spec 协议同一 checkout 的锁覆盖整个 run；exec 使用每个 run 独有的 checkout 和 run 锁。异常退出后残留锁需要确认原进程已结束再手动处理。M1 不支持 submodule 仓库。

只读检查发现改动时，`PROTOCOL_VIOLATION` 优先于 agent/解析错误；差异保存在对应阶段的 `repository-after.json`。普通 agent 错误为 `AGENT_ERROR`，策略拒绝为 `EXECUTION_POLICY_ERROR`，仓库读取预检失败为 `REPOSITORY_ACCESS_ERROR`，超时为 `TIMEOUT`，无效输出为 `PARSE_ERROR`；Simple @6 的无效候选和闭环缺证据分别为 `REPAIR_INVALID`、`CLOSURE_INVALID`。这些都不是正常未收敛。

## 多任务并行编排

新增独立持久化编排服务、Windows Supervisor、case 注册和集中 repo 管理。只读 run 跨批次复用固定 repo，可写 run 各自拥有 checkout；批次证据与单次证据分别放在同一个批次目录中。case 支持编号、名称及旧名称调用。

```powershell
uv run mracbench case register cases/psf__requests-1963 --name requests-1963 --request-id register-requests-v1 --bench-home C:\mrac-data
uv run mracbench batch submit examples/batch.yaml --request-id comparison-001 --bench-home C:\mrac-data
uv run mracbench orchestrator serve --total 4 --group codex-main=2 --bench-home C:\mrac-data
```

先按账户可用模型调整示例 YAML。提交可离线排队；恢复不扩预算，exec 暂停后显式 continue 才增加六次 audit。操作和清理规则见[使用说明](doc/Parallel%20Orchestration%20Guide.md)，设计依据见 [Spec](doc/Parallel%20Orchestration%20Spec.md) 和 [Plan](doc/Parallel%20Orchestration%20Plan.md)，验证与真实环境限制见[实施记录](doc/Parallel%20Orchestration%20Implementation%20Report.md)。

批次可在顶层声明 providers，由各 model_configs 选择。可以在同一批次比较 OpenAI 与 GLM-5.3-Flash；provider 和模型目录在提交时固定，恢复不会重读原配置文件。完整示例：[混合 provider 批次](examples/batch-providers.yaml)、[Z.AI 配置](examples/providers/zai.yaml)、[接入说明](doc/Providers.md)。

Windows sandbox 可通过单次运行的 `--windows-sandbox elevated|unelevated`，或 batch
中 `model_configs` 的 `windows_sandbox` 字段选择；默认仍为 `elevated`。
选项会固定在 batch settings 和运行记录中，恢复沿用该配置。Windows sandbox
启动失败会报告 `EXECUTION_ENVIRONMENT_ERROR`，不再作为未修改 Spec 的修复失败处理。

调用 harness v3 实时检测回合完成，沿用 30 秒进程收尾窗口和命令/MCP 工具的 300 秒上限，
增加未结束工具的年龄、类型、MCP 服务/工具名与收尾校验失败原因；不会放行未结束工具。
Spec @6 修复同时提供固定基线的仓库只读 MCP 与当前 Spec 的 UTF-8 读写 MCP，优先使用这些工具。
执行条件与历史结果兼容性见[调用监督说明](doc/ExecutionHarness.md)。

## 历史测试结果

- [case3 v1 · v2 / v3 历史成绩](doc/benchmarks/case3-history.md)：从可追溯台账生成，包含 Neon、Hydrogen @7 的 Antigravity 结果，以及完成超过四次审计后中断的有效未收敛结果；执行条件单列分组。

更新方式、收敛率口径及导入命令见 [case3 成绩台账说明](doc/benchmarks/case3-history-guide.md)。

- [case3 v1 · Sonnet 5.5 回复校验修复后重跑](doc/benchmarks/spec-v7-harness3-case3-sonnet55-rerun-results.md)：确认旧 `final_text_mismatch` 是适配器只比较末段回复造成的误报，修复并验证后重跑；本次回复匹配通过，但修复阶段因第三方额度耗尽中断，不计有效成绩。

- [case3 v1 · Antigravity Sonnet 5.5 / Hydrogen / Spec @7 / harness v3 / high](doc/benchmarks/spec-v7-harness3-case3-sonnet55-hydrogen-results.md)：各运行一次；Hydrogen 8 次审计、4 次修复后收敛，Sonnet 首次修复因最终回复不一致返回 `EXECUTION_ENVIRONMENT_ERROR`，不计入有效成绩。

- [case3 v1 · Antigravity / Spec @7 / harness v3 / high](doc/benchmarks/spec-v7-harness3-case3-antigravity-results.md)：围栏兼容调整后各重跑一次；Neon 4 次审计、2 次修复后收敛，Opus 5.5 因第三方模型额度 429 中断。

- [case3 v1 · Antigravity Opus 5.5 High / Spec @6 / harness v3](doc/benchmarks/spec-v6-harness3-case3-antigravity-opus55-results.md)：单次运行，第 1 次审计因 JSON 代码围栏返回 `AUDIT_INVALID`，未进入修复。

- [case3 v1 · Neon High / Spec @6 / harness v3](doc/benchmarks/spec-v6-harness3-case3-neon-results.md)：Antigravity MCP 执行条件下的单次运行，3 次审计、2 次修复，第 3 次因 JSON 代码围栏返回 `AUDIT_INVALID`。

- [case3 v1 · v2 / v3 合并有效成绩](doc/benchmarks/case3-v2-v3-valid-results.md)：15 次完整流程的模型汇总。
- [case3 v1 · Spec v6 / harness v3 成绩](doc/benchmarks/spec-v6-harness3-case3-results.md)：5 次正式运行及逐轮发现。

- [case3 v1 · Spec v5 / harness v2 有效流程成绩](doc/benchmarks/spec-v5-harness2-case3-valid-results.md)：10 条完整流程成绩，6 次收敛、4 次未收敛；附排除清单。

- [Spec v5 / harness v2：case3 MiniMax M3.1 Flash 第 2 次](doc/benchmarks/spec-v5-harness2-case3-minimax31flash-retry1-results.md)：原配置重试一次。

- [Spec v5 / harness v2：case3 GPT 七模型重跑（各 1 次）](doc/benchmarks/spec-v5-harness2-case3-gpt-repeat-oct24-results.md)：10 月 24 日重跑结果。

- [Spec v5 / harness v2：case3 Kimi K3（1 次）](doc/benchmarks/spec-v5-harness2-case3-kimi-k3-results.md)：OpenRouter 补测结果。

- [Spec v5 / harness v2：case3 Kimi K3.1 Pro 与 MiniMax M3.1 Flash（各 1 次）](doc/benchmarks/spec-v5-harness2-case3-kimi31pro-minimax31flash-results.md)：OpenRouter 补测结果。

- [Spec v5 / harness v2：case3 DeepSeek Flash 1017（1 次）](doc/benchmarks/spec-v5-harness2-case3-deepseek-flash-1017-results.md)：官方 1017 更新后的单次测试。

- [Spec v5 / harness v2：case3 GPT-6.1 Sol 与 GPT-6 Astra（各 1 次）](doc/benchmarks/spec-v5-harness2-case3-astra-61sol-results.md)：补测结果。

- [case3 v1 · Spec v5 / harness v2 / high 全部成绩](doc/benchmarks/spec-v5-harness2-case3-all-results.md)：20 次运行，6 次收敛、4 次未收敛、8 次调用错误、2 次待完成；按模型及发布版本统一汇总。

- [Simple v11：case 1 测试统计](doc/benchmarks/simple-v11-case1-results.md)：按模型和 thinking effort 汇总结果、耗时及平均修复轮次，附可复算的逐次运行数据。
- [Spec v4：case3 模型测试结果](doc/benchmarks/spec-v4-case3-results.md)：7 个模型各 2 次，按统一口径汇总收敛、未收敛、耗时和修复轮次；附完整逐次 JSON 快照。实际测试协议为历史 `spec-mrac-v2@4`。

- [Spec v4：case3 扩展实验（42 次）](doc/benchmarks/spec-v4-case3-results-expanded.md)：记录追加 28 次后的合并统计。
- [Spec v4：case3 外部模型实验（4 次）](doc/benchmarks/spec-v4-case3-external-results.md)：记录 GLM 和 DeepSeek 官方服务结果。
- [Spec v5 / harness v2：case3 超时配置复测（6 次）](doc/benchmarks/spec-v5-harness2-case3-timeout-retest-results.md)：记录执行监督调整后的复测。

## 验证与开发

```bash
uv run pytest -q
uv run ruff check mracbench mrac_contracts mrac_resources mrac_orchestrator tests scripts
uv run ruff format --check mracbench mrac_contracts mrac_resources mrac_orchestrator tests scripts
```

常规测试使用本地临时 Git 仓库、stub adapter 和临时 CLI 程序；不联网、不调用真实模型。测试覆盖输入校验、audit 解析、收敛状态机、runner 错误和不可变产物、仓库污染，以及真实子进程的输出分流、非零退出和超时终止。

代码入口与职责：

- `cases.py` / `protocol.py`：加载、校验与 prompt 构造。
- `repository.py`：固定 commit checkout、缓存锁和改动检测。
- `exec_flow.py` / `exec_repository.py` / `exec_audit.py`：可写执行、完整候选 patch、严格零问题审计和六轮续跑。
- `codex_exec.py`：Codex 进程调用；不理解 MRAC 阶段。
- `codex_command.py` / `codex_events.py`：独立构造 argv 和命令文件计划、解析 JSONL usage/session/错误；不启动进程。
- `audit.py`：audit JSON 与 spec 外层格式校验、收敛状态。
- `runner.py`：单 case 状态流转；仅依赖 adapter 接口。
- `configuration.py` / `workflows.py`：单次与受管运行共享有效配置解析和流程分发；`legacy_flow.py` 保存旧 generate/audit/repair 流程。
- `repository_flow.py` / `repository_audit.py`：v2 审计 findings 直接进入 FIX、暂停/输入/未完成审计恢复及历史只读报告。
- `simple_flow.py` / `simple_audit.py`：初始化/裁决/冻结流程、严格输出契约和暂停恢复。
- `execution.py` / `evidence.py`：共享调用，以及新协议不可变证据的排他创建、哈希登记和校验。
- `session.py`：共享协议检查点、run 锁和中断调用恢复。
- `transitions.py`：各协议审计/裁决后的纯状态转换与停止决策；流程模块负责调用、文件操作和检查点顺序。
- `revisions.py`：从保存的 workflow/version 选择不可变版本策略，集中管理历史输出契约、修复方式和 prompt 能力。
- `runs.py`：输入快照、阶段状态、日志和最终结果。

编排持久化集中于 `mrac_orchestrator.store.Store`。调度认领、attempt 完成、操作幂等及
资源事件导入通过 Store 接口写入，继续使用调用方原有事务；任务单条查询直接使用
`(batch_id, id)` 主键，不读取同批次其他任务的 JSON。冻结批次发布由 Store 原子提交。

Bench 不判断最终 Spec 的绝对正确性。Spec 解析只检查文档外层格式；内容正确性由各自 audit 协议测量。批次已支持矩阵和 repeat；任意损坏状态的自动恢复和其他 agent 实现尚未加入，恢复仍要求可校验的检查点。受管进程监督当前只验收 Windows 10/11。

设计依据：[Milestone 1 Spec](doc/MRAC%20Bench%20Spec%20Track%20v0.1%20Milestone%201%20Spec.md) · [Milestone 1 Plan](doc/MRAC%20Bench%20Spec%20Track%20v0.1%20Milestone%201%20Plan.md)。验收证据见 [实施与验收记录](doc/Milestone%201%20Implementation%20Report.md)。Codex 集成参考：[官方非交互模式文档](https://learn.chatgpt.com/docs/non-interactive-mode)。

## 修复后的测试统计

编排统计支持按 case 版本跨批次归集，包含 token 消耗与本地 API 单价预估费用：
`uv run mracbench stats report --case case1 --case-version 1`。
输出 JSON 后生成 Markdown，详见[按 case 版本统计](doc/Case%20Statistics%20Guide.md)。
每个 case 版本有独立报告文件；默认只更新最新注册版本，旧版本报告保留。

[Simple v13/v14：case1 统计](doc/benchmarks/simple-v13-v14-case1-results.md)汇总修复后的 10 次完整测试，并与 v11 同模型结果对照。

## 测试调查记录

[case1 Luna high：错误、未收敛与减负实验](doc/benchmarks/luna-error-burden-investigation.md)记录 20 次测试预算的分析、改动、结果和耗时。
