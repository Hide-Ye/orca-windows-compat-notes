# Codex、DeepSeek、Antigravity 和 Grok

在 Bot 出现 `Failed` 时，先看错误发生在哪一步。找不到程序、协议握手失败、选不到模型、网络超时和发送后被限额，各自需要不同的验证。下文的 ACP 指 Agent Client Protocol，即 Orca 与部分代理进程之间的协议。

<a id="c01"></a>
## C01　Ponytail 市场更新时报 Filename too long

Windows 上，Codex 临时检出的目录层级太深，Git 写入对象时失败。先查看 Orca 使用的 Git 以及当前配置来源。案例在当前 Windows 用户范围启用 Git for Windows 的长路径支持，然后以 Orca 实际使用的 Codex 账户重试市场更新，最终返回零错误，检出版本与预期一致。

```powershell
git config --show-origin --get core.longpaths
# 确认为此错误，并记录原值后，再设置当前用户的 Git
git config --global core.longpaths true
```

该设置影响这个 Windows 用户的其他 Git 项目。需要撤销时恢复原值；原先没有用户级配置才移除该项。

<a id="c02"></a>
## C02　SessionStart 和 UserPromptSubmit 要求重新批准

**错误线索**是 `plugin contents changed; hook approval required`。先确认 Orca 启动的 Codex 子进程实际使用哪个 `CODEX_HOME`，再从该环境查看 `hooks/list` 返回的插件路径、命令指纹、内容指纹和信任状态。同一句报错在本机有过两种成因。

### 市场更新后，Hook 脚本发生变化

市场配置固定了一个提交，但插件清单的安装源仍跟随 `main`。重新检出后，实际加载的脚本内容有变化，原审批不再适用。

核对实际加载的版本、脚本变更和触发事件，由账户所有者在对应的 Orca 管理账户中批准这些脚本。本案批准了 `SessionStart`、`UserPromptSubmit` 和 `SubagentStart`。前两项在新会话中实际触发，Codex 能回复；第三项仅核对信任状态。下次内容变化仍需重新审查。排障时应保留针对具体脚本的审批范围。[本案涉及的公开插件变更](https://github.com/DietrichGebert/ponytail/commit/ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10)

<a id="c02-git-index"></a>
### 插件版本相同，每次调用仍提示重新批准

2026-12-08，Windows 上的 Codex CLI `0.174.0-alpha.17` 和 Ponytail `5.3.3` 出现此问题。Orca 使用共享的 Codex 配置。三个 Hook 的命令指纹都与原审批一致，但插件内容指纹已经不同，运行时把三项标为 `modified`。

**原因。** 对照已批准的提交 `ebd8654` 逐一核验，219 个发布文件均匹配，仅有正常的 Windows 文本换行转换。这个版本的 Codex 也把插件缓存里的 `.git` 目录计入内容指纹。在测试副本中，只改变 Git 索引就能复现指纹变化。最初触发这台机器报错的那一次具体写入没有记录。[该版 Codex 的指纹实现](https://github.com/openai/codex/blob/rust-v0.174.0-alpha.17/codex-rs/hooks/src/engine/plugin_fingerprint.rs)

**修复办法。** 以下处理适用于已经核实发布文件与批准版本一致、且安装缓存内确有完整 `.git` 目录的情形。

1. 在插件更新和 Git 写入都结束后，保留插件工作树，将这份缓存的 Git 元数据移到缓存目录之外，在原位留下标准 `.git` 文本指针（`gitdir: <外置目录>`）。在工作树执行 `git rev-parse HEAD` 确认仍是已批准的提交，用 `git rev-parse --absolute-git-dir` 确认元数据已经外置。
2. 从 Codex 重新读取内容指纹，经核验后更新原先已批准的三个 Hook。本机分别更新了实际使用的共享配置和 Orca 管理账户的已有审批。测试中，刷新外置 Git 索引后指纹稳定，修改测试脚本仍会改变指纹。
3. 如需回退布局，先确认版本和指针目标，等待 Git 停止写入，归档指针后把对应元数据目录移回原位，再复核审批。正式升级若改变脚本，重新审查新版本。

**实际验证。** 使用 Orca 子进程的环境和启动参数建立临时会话，`SessionStart`、`UserPromptSubmit` 都报告 `completed`。随后在运行中的 Orca 新建自检聊天，第一轮收到预期回复，刷新 Git 索引后在同一聊天发送第二轮，也收到预期回复。两轮合计 **0 次 Hook 失败、0 次审批报错**。独立进程读回两个账户的三项状态均为 `trusted`；其中 `SubagentStart` 本次只核对了状态，未触发子代理执行。

<a id="c03"></a>
## C03　Codex 提示另一个终端仍持有此对话，整群像是卡死

本机关闭了共用 Codex 服务，两个进程可以同时运行。账户的 `sessions`、`archived_sessions` 和 `thread-writer-locks` 目录仍通过 Windows 连接点共享。两端恢复同一个原生会话 ID 时，第二个写入者收到 `already has an active writer`。如果 Codex 又是群组默认接单者，其他成员可能根本没收到派工。

**要续原话题**，先让持有者正常结束该会话，保存其他工作后再考虑完全退出持有者；然后在 Orca 只重试该成员。**要两端同时工作**，使用不同会话；需要继承上下文时可从分支继续。原群曾在锁释放或换用独立会话后实际回复。另一次在测试副本上保持原写入者运行，同时成功创建分支并两次重新打开，保留了原上下文。本机最终选择继续共享历史，原会话同时写入的限制仍然存在。应保留有效会话锁。历史里的红色旧记录也不代表重试仍在失败。[Codex 同类写入锁报告](https://github.com/openai/codex/issues/37450)

<a id="d01"></a>
## D01　DeepSeek 提示 OpenCode 启动失败，或 OpenCode 版本不兼容

初装时已有的 OpenCode 版本低于当时 Orca 的聊天要求。给 Orca 配置兼容版本后曾收到真实 DeepSeek 回复。后来的另一次故障则是 Agents 设置指向的 `opencode.exe` 在原生 Windows 目录中不存在，同名文件只在包缓存中可见。此时 Orca 显示“你的消息未发送”。

在与 Orca 相同的启动环境核对配置的绝对路径，查版本，再做 ACP `initialize`。本机将已核对的同版本 OpenCode 1.19.6 放回配置位置，校验文件摘要后握手通过。新安装应选官方可信来源和当前 Orca 支持的版本。如果握手后转为模型错误，继续 D02。

<a id="d02"></a>
## D02　OpenCode 能启动，DeepSeek 却报 model not found

本案的 Bot 使用独立的 `XDG_DATA_HOME`。实际运行环境里缺少该账户的 DeepSeek 提供商凭据，且已有的空闲 ACP 进程缓存了旧状态。用户自己终端中能列出模型，只说明终端的账户可用。

在目标 Bot 的账户和工作目录中核对提供商、模型 ID、凭据存储位置。通过该账户的登录流程恢复认证，正常重建该 Bot 的空闲子进程。然后逐层验收：

| 检查 | 本案结果 | 证明的范围 |
| --- | --- | --- |
| `opencode models deepseek` | 目标模型可见 | 这个运行环境发现了提供商 |
| ACP 建立测试会话、`session/set_model` | 选中当时配置的 `deepseek/deepseek-flash` | Bot 可通过 ACP 选择模型 |
| DeepSeek 模型列表 API | 认证请求 HTTP 200，列表含目标模型 | 账号可读取该模型列表 |

较早一次切换 API 账号后曾在群里实收回复。最近一次路径修复验证到模型选择和 API 列表，原队列的消息待用户重试。对正在进行的操作应先核对消息是否已发送，避免重复执行。

**其他接入方式。** 当时版本还列出终端型 DeepSeek Harness，Claude Code 也可单独配置 DeepSeek 的 Anthropic 兼容接口。这两条路需要各自配置，现有 OpenCode 对话的连续性没有在替代路径上验证。[Orca 支持的代理](https://orca.dev/docs/agents/supported) · [DeepSeek 官方 Claude Code 接入指南](https://api-docs.deepseek.com/quick_start/agent_integrations/claude_code/)

<a id="d03"></a>
## D03　DeepSeek 能聊天，底栏却没有余额，或显示 OpenCode Go 刷新失败

OpenCode Go 的订阅读数、DeepSeek 直连 API 余额以及 Bot 的认证是三项独立信息。先确认该 Bot 实际使用的提供商；直连账户可用 DeepSeek 的余额接口核对。社区 DeepSeek Balance 插件有自己的凭据存储，即使 Bot 已登录，插件仍可能显示占位符。密钥应由账户持有人在插件的专用输入框填写。

案例验证了余额接口和插件运行；当次配置记录止于面板等待保存。后续截图中可见余额数字，但没有记录用户具体何时保存或切换了哪个账号。排障材料只需记录查询是否成功。[DeepSeek 余额接口](https://api-docs.deepseek.com/api/get-user-balance) · [Orca 插件说明](https://orca.dev/plugins/gyach/orca-deepseek-balance)

<a id="a01"></a>
## A01　Gemini 在群里一直没回复，也没有红色报错

当时 Antigravity 获取 Google 模型列表反复超时，独立 CLI 的最短请求也遇到同样的问题。已配置的本机代理端口没有程序监听，而群聊没有呈现底层超时。核对 Orca 子进程继承的代理地址，用 `Test-NetConnection` 对实际代理主机和端口测试，恢复预期网络连接后只重试 Gemini。该次排查定位到端口无监听，后续其他轮次收过 Gemini 回复；这次网络配置调整本身缺少同条件回包记录。

<a id="a02"></a>
## A02　更新后 Antigravity 额度入口消失

Orca 在 1.4.280 移除了内置 Antigravity 额度读取。聊天接入、用量查询和底部状态栏可独立变化。该版本可以在 Antigravity 交互终端查看 `/usage`，或使用其界面提供的模型设置页。本机后来启用了社区插件，用户手动刷新时能看到额度。选用插件前应核对所运行的命令、所需权限和对应版本的上游支持范围。[Orca 移除额度实现的 PR](https://github.com/stablyai/orca/pull/50137)

<a id="a03"></a>
## A03　底栏 AG 100%，Gemini 详情却还有剩余

原插件取所有模型组和时间窗口的**最高已用比例**。另一个模型组耗尽时，底栏也会显示 100%。本地显示补丁只选择 Gemini，并分别显示周窗口和 5 小时窗口的**剩余比例**；计算为 `100 − 已用比例`，缺读数显示 `—`。底栏只展示一行摘要，点开后可看各窗口明细。已在实际面板手动刷新并核对两项剩余读数。对照时同时看模型组、时间窗、已用或剩余、最近刷新时间。

<a id="a04"></a>
## A04　额度插件还在，点刷新却报 spawn agy ENOENT

Orca 的插件进程无法用 `PATH` 找到 `agy`。在 Settings → Plugins 中给实际启用的额度插件设置 `agyPath`，指向本机可信、可运行的 `agy.exe`。本机也核对了同功能的另一份插件处于停用状态。使用 CLI 1.5.22 后，真实面板手动刷新成功，周和 5 小时窗口都有读数。后续若 CLI 安装在带版本号的临时路径，应重新核对该路径。

<a id="a05"></a>
## A05　额度已正常，原生聊天却提示 Antigravity couldn't restart

在 Orca 1.4.287 上，原生聊天使用自己的 `agy` 发现逻辑。当时 Agents 页的自定义命令已保存，原生聊天仍未发现 CLI。检查 `orca account list --agent antigravity --json` 的 `agyInstalled`、`chatUsesAgy`、`chatAgySignedOut`，再在原生环境检查标准安装位置和程序版本。公开问题中只摘录这几个字段。

本机将已经验证过的同版 CLI 放到该版本识别的 `%LOCALAPPDATA%\agy\bin\agy.exe`，核对复制前后 SHA-256。此后 Orca 报告已安装、聊天使用 agy、账号已登录。ACP 握手成功，两条原会话分别通过 `session/resume` 恢复。最近一条排队消息的模型回复仍待用户重试。额度插件成功刷新只验证 A04。[Google Antigravity ACP 文档](https://antigravity.google/docs/cli/acp)

<a id="g01"></a>
## G01　Grok 出现“已暂停或不可用”，群组也没有自动换人

案例中用户主动暂停了 Grok，额度刷新也曾显示当前窗口耗尽。这两个状态可以同时存在。先在 Bot 设置中确认是否暂停，再单独刷新额度或查重置时间。恢复预算不能自动解除人为暂停。本人希望暂停时，保留其状态并让群组选择可用成员；如果整群都不启动，另查默认接单者是否卡在 C03。旧记录验证了额度刷新和其他成员回包，Grok 按当时设置继续暂停。
