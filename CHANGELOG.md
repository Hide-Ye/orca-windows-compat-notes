# 维护日志

## 2026-12-08 · Codex Hook 反复要求审批

- 扩充现有 C02 条目，记录 Codex CLI `0.174.0-alpha.17` 如何将插件缓存内的 Git 索引计入内容指纹，以及核对发布文件、外置 Git 元数据、复核原有审批和回退布局的步骤。[案例与验证记录](docs/agents.md#c02-git-index)
- 修复当日核对了 Ponytail 的 219 个发布文件，并在真实 Orca 聊天中连续验证两轮，中间刷新了 Git 索引，Hook 失败和审批报错均为零。`SubagentStart` 的执行仍待单独验证。这次仓库更新仅涉及文档。
- **发布核验。** 2026-12-08 23:58（UTC+08:00），案例已推送到 GitHub 公开仓库的 `main`。通过匿名访问核对了分支提交，README、代理排障手册和本日志均与该提交逐字节一致。[本次文档提交](https://github.com/Hide-Ye/orca-windows-compat-notes/commit/c4a096000235eb97112e373376ff22f256a8d073)

## 2026-12-02 23:13（UTC+08:00）· GitHub 首次公开发布

- 已将首版 11 个文件发布到 [Hide-Ye/orca-windows-compat-notes](https://github.com/Hide-Ye/orca-windows-compat-notes) 的 `main` 分支。[首版提交 9cb53ca](https://github.com/Hide-Ye/orca-windows-compat-notes/commit/9cb53caefa66452b5610f44e7eb0ea78b306fd60)
- 以匿名请求确认仓库为公开、首页和 README 页面均可访问、远端分支指向首版提交。下载的 README 与维护日志均与该提交逐字节一致。

## 2026-12-02 · 首版内容与验证

- **范围。** 核对 Orca 项目下 8 个窗口，将重复故障合并为 22 个编号条目。记录覆盖 Windows 启动与存储、Codex、OpenCode/DeepSeek、Antigravity、Grok、GitHub CLI 和团队编排。相邻产品的问题另外列出。
- **交付。** 新增中文排障文档、独立英文上游 Issue 草稿、社区报告模板和 Python 标准库只读检查工具。工具只解析给定主库及其 WAL、SHM 的位置，不调用 SQLite。
- **实际验证。** Windows x64、Python 3.13.5。在合成文件上验证了原生目录、包缓存、缺失主库、目录冒充主库、同类位置下两个不同物理目录。自动化的文件符号链接案例因当前 Windows 账户权限跳过。在真实同机对照中，打包宿主读到两种物理目录，Explorer 启动的检查进程读到一个原生目录；两边分别返回 1 和 0。
- **待跟进。** 使用干净 Windows 账号和合成数据跑一次默认安装、实际更新、启动入口切换；复验未确认的排队消息回复和第三个 Hook 事件。
- **公开文件核验。** 检查了 22 个案例编号、7 份 Markdown 的站内链接和锚点，以及公开文件清单。忽略规则已针对认证文件、数据库、原始日志、可执行文件和未列入清单的文档做过检验。
