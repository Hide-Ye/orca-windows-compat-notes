# Orca Windows 兼容性案例与补丁说明

Windows 上双击 Orca 没反应、升级后群聊突然空白、Bot 消息一直排队，这些现象可能发生在不同环节。本仓库整理了一台 Windows x64 电脑上的排障记录，早期案例涉及 Orca 1.4.273 至 1.4.287，后续补充了 1.4.306 的 Codex 会话案例。每项记录都说明如何识别故障、试过哪些修复、验证到哪一步。读者可用随附工具只读比较 SQLite 文件的位置。

**最值得先查的是启动入口。** 在同一台机器上，对同一个逻辑路径运行检查，Windows 资源管理器下的进程看到主库、WAL 和 SHM 全在原生 Roaming，打包桌面宿主下的进程却看到主库在包缓存，另两个文件在原生 Roaming。看到空工作区时，先定位实际读到的文件，再决定是否恢复备份。[复现实测与处理步骤](docs/windows.md#w05)

## 按症状查找

| 我看到什么 | 先查什么 |
| --- | --- |
| 初装或更新后终端服务起不来，双击没反应，有两个图标 | [随包依赖、快捷方式、失效的版本路径、运行登记 W01–W04](docs/windows.md#w01) |
| 出现欢迎向导、群组消失、个别会话找不到 | [物理资料目录 W05](docs/windows.md#w05) · [SQLite 及编排库恢复 W06](docs/windows.md#w06) · [OpenCode 历史库 W07](docs/windows.md#w07) |
| Codex 插件更新失败、Hook 反复要求审批、群聊提示仍被占用 | [Git 长路径 C01](docs/agents.md#c01) · [脚本更新后的审批 C02](docs/agents.md#c02) · [版本相同仍反复报错](docs/agents.md#c02-git-index) · [会话写入锁 C03](docs/agents.md#c03) |
| Codex 能选到新模型，旧聊天却报元数据缺失或模型不可用 | [用相同账号和模型对照新旧聊天，安全恢复原会话 C04](docs/agents.md#c04) |
| DeepSeek 未发送、找不到模型、底栏余额空白 | [OpenCode 版本与路径 D01、Bot 凭据 D02、余额 D03](docs/agents.md#d01) |
| Gemini 不回复、额度消失或显示 100%、Antigravity 无法重启 | [网络 A01、额度入口与口径 A02–A03、两个独立的 CLI 设置 A04–A05](docs/agents.md#a01) |
| Grok 尚未启动，队友也没接单 | [暂停与配额 G01](docs/agents.md#g01) · [默认接单者的写入锁 C03](docs/agents.md#c03) |
| Orca 找不到 GitHub CLI、协调者自己做完、技能列表缺项 | [GitHub 登录 I01、群组规则 I02、技能发现 I03](docs/integrations.md#i01) |

## 快速检查历史文件的位置

在下载的仓库根目录用 Windows PowerShell 和 Python 3.9 或更高版本运行。参数是本机实际使用的主库路径，以下是案例中的默认配置。

```powershell
py -3 tools/db_origin.py "$env:APPDATA\orca\profiles\local-default\profile-state.db"
```

输出仅包含 `main`、`wal`、`shm` 的位置类别和目录比较结果。目录不同会返回 `split`。缺少 WAL/SHM 在正常关闭后也很常见。这项检查只观察当前启动环境。如何做对照、如何解释退出码以及何时保全数据库，见[历史目录排查步骤](docs/windows.md#w05)。

维护者可运行 `py -3 -B -m unittest discover -s tests -v` 复验工具。测试使用临时文件；创建文件符号链接的用例在 Windows 未授予相应权限时会跳过。

## 案例来源与使用范围

整理时核对了同一 Codex Orca 项目下当前及归档聊天清单，共定位 8 个窗口。安装配置、故障主线、故障分支 3 个窗口有排障记录；另 5 个窗口涉及头像制作和设置，已有应用回读验收。分支里重复的事件只记一次。公开条目使用通用症状和诊断结果，保留历史版本。邻近的 T3 Code 问题见[项目窗口中其他记录](docs/integrations.md#scope)。

这些是社区维护的案例与只读检查工具。仓库提供的程序不会启动 Orca、写数据库或安装补丁。文中标明了本机实测、替身测试和待复验项；默认安装在干净 Windows 账号下经历完整升级仍待复现。

[上游 Orca](https://github.com/stablyai/orca) · [可提交的英文 Issue 草稿](docs/upstream-profile-issue.md) · [维护日志](CHANGELOG.md) · [MIT 许可证](LICENSE)
