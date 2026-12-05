# Skills

ARC-1 在仓库的 [`skills/`](https://github.com/arc-mcp/arc-1/tree/main/skills) 目录中随附可复用的 agent skills。

本页是这些文件的已发布索引。权威副本保留在 `skills/` 中，以便用户可以直接把它们复制到 Claude、Copilot、Cursor、Codex 或其他助手，而无需抓取文档站点。

完整的源文件目录见 [`skills/README.md`](https://github.com/arc-mcp/arc-1/blob/main/skills/README.md)。

!!! tip "一起安装服务器和 skills"
    为 Copilot、VS Code、Cursor、Codex 及其他兼容客户端安装便携的
    [Agent Plugin](agent-plugin.md)。Claude Code 用户可以安装其
    [原生插件](install-in-claude.md#claude-code-插件服务器-skills)，它会添加一个安全的
    配置提示。当 ARC-1 已单独连接时，下面的按助手分类的复制说明仍然有用。

## Skills 是什么

Skills 是针对 ARC-1 常见 SAP 开发工作流的任务导向提示文件。它们不是服务器功能，也不需要在 ARC-1 本身中修改代码。它们把好的工具使用模式打包起来，让助手从一个更好的工作流开始。

典型用途：

- 根据自然语言描述创建 RAP 服务栈
- 实现 RAP 校验和确定逻辑
- 生成 ABAP Unit 或 CDS 单元测试
- 结合依赖上下文解释陌生的 ABAP 代码
- 分析此前的 ARC-1 聊天会话，评估提示和工具使用质量

## 使用 `skills` CLI 安装

最简单的安装方式是 [`skills`](https://github.com/vercel-labs/skills#readme) CLI。在你的助手能看到的常规本地项目目录中运行它：

```bash
# Preview available ARC-1 skills
npx skills add arc-mcp/arc-1 --list

# Install all ARC-1 skills into the current project
npx skills add arc-mcp/arc-1

# Install only for GitHub Copilot
npx skills add arc-mcp/arc-1 --agent github-copilot

# Install selected skills only
npx skills add arc-mcp/arc-1 \
  --agent github-copilot \
  --skill bootstrap-system-context \
  --skill generate-rap-service-researched

# Install globally for your user
npx skills add arc-mcp/arc-1 --agent github-copilot --global
```

该 CLI 了解 Copilot 兼容的路径，例如 `.agents/skills/<name>/` 和 `~/.copilot/skills/<name>/`。当受限的工作站无法运行 `npx` 时，你也可以手动复制 skill 目录。

## 如何使用

选择与你的助手匹配的集成方式：

- **Agent Plugins 1.0 客户端**：安装 [ARC-1 Agent Plugin](agent-plugin.md)，用一个包同时获得服务器和所有 skills
- **Claude Code**：安装[插件](install-in-claude.md#claude-code-插件服务器-skills)（推荐 —— 服务器 + skills），运行 `npx skills add arc-mcp/arc-1`，或把某个 skill 文件夹复制到 `.claude/skills/<name>/`
- **VS Code / CLI / 云端 agent 中的 GitHub Copilot**：安装到 `.agents/skills/<name>/`、`.github/skills/<name>/` 或 `~/.copilot/skills/<name>/`
- **Eclipse 中的 GitHub Copilot**：在常规本地 Eclipse 项目中安装到 `.agents/skills/<name>/`、`.github/skills/<name>/` 或 `~/.copilot/skills/<name>/`；使用 **Enable Skills** 和 `/skill:<name>` 斜杠菜单
- **Cursor**：安装到 `.agents/skills/<name>/` 或 `~/.cursor/skills/<name>/`
- **OpenAI Codex**：安装到 `.agents/skills/<name>/` 或 `~/.agents/skills/<name>/` —— 参见 [Codex skill 位置](https://learn.chatgpt.com/docs/build-skills)
- **通用工具**：把 markdown 粘贴到项目指令、系统提示或可复用模板中

这些 skills 假设：

- ARC-1 已连接且工作正常
- 当 skill 要求查阅 SAP 文档时，`mcp-sap-docs` 可用

## Eclipse 中使用 GitHub Copilot 与 ADT

这是一套容易遗漏的 Eclipse 专属配置。Eclipse Copilot 在 Agent Mode 中支持 Agent Skills，但这些 skills 不会列在 **Custom Agents** 偏好设置页面上。它们通过 `/skill:<name>` 斜杠菜单出现在聊天中，并且开启 **Enable Skills** 后可以丰富聊天上下文。

在同一个 Eclipse 工作区中保留一个普通的本地项目，把 `SKILL.md` 文件夹放在那里。自定义 agent 是另一项可选的 Copilot 功能，存放为 `.github/agents/<name>.agent.md`；当你想要一个具名的 ABAP 人格时它们很有用，但 ARC-1 skills 并不需要它们。

### 它有什么帮助

ARC-1 通过 MCP 为 Copilot 提供实时的 SAP 工具。Skills 则告诉 Copilot 如何使用这些工具完成可复用的 ABAP 工作流。

两者结合，Eclipse 中的 Copilot 可以：

- 在生成 ABAP 之前引导出真实的系统上下文
- 使用 RAP、CDS、单元测试、迁移和 Clean Core 工作流，而不是临时拼凑提示
- 在编辑前通过 ARC-1 读取活动或非活动的 ABAP 对象
- 把 lint、语法、ATC、激活和传输检查作为工作流的一部分运行
- 把企业的 ABAP 规范保存在有版本管理的 `SKILL.md` 文件中，而不是冗长的聊天提示里

Skills 是指导，不是强制边界。ARC-1 的安全标志、API 密钥配置文件、OIDC/XSUAA Scope、包白名单、SAP 授权以及人工复核，仍然决定着实际能发生什么。

### Eclipse 配置

1. 安装或更新 **GitHub Copilot for Eclipse**，登录并使用 **Agent Mode**。当前的 Copilot for Eclipse 支持 Agent Mode、MCP、Custom Agents 和 Agent Skills。Copilot 扩展需要 Eclipse 2024-09 或更高版本。
2. 创建一个普通的本地文件夹。按你的操作系统选择命令：

   ```bash
   # macOS / Linux
   mkdir -p ~/ADT_ECLIPSE_ARC1
   ```

   ```powershell
   # Windows PowerShell
   New-Item -ItemType Directory -Force "$env:USERPROFILE\ADT_ECLIPSE_ARC1"
   ```

3. 在 Eclipse 中选择 **File** → **Open Projects from File System...**，把该文件夹导入到与你的 ABAP 项目相同的工作区。在 macOS/Linux 上使用 `~/ADT_ECLIPSE_ARC1`，在 Windows 上使用 `%USERPROFILE%\ADT_ECLIPSE_ARC1`。
4. 如果以点开头的文件夹被隐藏，打开 Project Explorer 视图菜单，进入 **Filters and Customization**，禁用 `.* resources` 过滤器。
5. 在本地项目文件夹中打开终端并安装 skills：

   ```bash
   # macOS / Linux
   cd ~/ADT_ECLIPSE_ARC1
   npx skills add arc-mcp/arc-1 --agent github-copilot --list
   npx skills add arc-mcp/arc-1 --agent github-copilot
   ```

   ```powershell
   # Windows PowerShell
   Set-Location "$env:USERPROFILE\ADT_ECLIPSE_ARC1"
   npx skills add arc-mcp/arc-1 --agent github-copilot --list
   npx skills add arc-mcp/arc-1 --agent github-copilot
   ```

6. 在 Eclipse 中打开 **Window** → **Preferences** → **GitHub Copilot** → **Chat**，开启 **Enable Skills**。这控制着 Agent Skills 能否丰富聊天上下文。
7. 在 **Agent Mode** 中新建一个 Copilot Chat，输入 `/`，确认出现了诸如 `/skill:sap-unused-code` 或 `/skill:generate-rap-service` 这样的条目。用 `/skill:<name>` 显式使用某个 skill，或提出一个与某个 skill 描述相匹配的任务，让 Copilot 加载相关上下文。

![GitHub Copilot for Eclipse Agent Mode showing ARC-1 skills in the slash menu](images/eclipse-copilot-skill-slash-menu.png)

### 可选的自定义 Agent

只有当你想在 agent 选择器中使用一个具名的 ABAP/ARC-1 人格时，才需要自定义 agent。自定义 agent 位于 `.github/agents/<name>.agent.md`，从 **Window** → **Preferences** → **GitHub Copilot** → **Custom Agents** 管理。它们与 skills 相互独立；`/skill:*` 条目要正常工作并不需要创建自定义 agent。

`.github/agents/arc1-abap.agent.md` 示例：

```markdown
---
name: arc1-abap
description: SAP ABAP development in Eclipse ADT using ARC-1 MCP tools and ARC-1 workflow guidance.
---

Prefer ARC-1 MCP tools for SAP work when they are available:
SAPRead, SAPSearch, SAPContext, SAPLint, SAPDiagnose, SAPActivate,
SAPTransport, SAPWrite, SAPGit, SAPQuery, and SAPManage.

Before changing ABAP, read the existing object and relevant dependencies,
then run lint, syntax, ATC, activation, and transport checks appropriate to
the change. Treat ARC-1 server safety settings and SAP authorization as
authoritative.
```

### 可选的 Copilot 指令

如果你的团队还希望有常驻指令，请保持简短，并与详细的 skills 分开。Eclipse 提供了两个实用选项：

- **工作区指令**：打开 **Window** → **Preferences** → **GitHub Copilot** → **Custom Instructions**，勾选 **Enable workspace instructions**，并把一段简短的基线粘贴到工作区文本框中。这仅作用于本 Eclipse 工作区。
- **项目指令**：在本地 skills 项目中添加 `.github/copilot-instructions.md`。在 Custom Instructions 页面的 **Project** 表中，Eclipse 只列出包含该文件的已打开项目。

**Load custom instructions from** 下拉框控制哪些 Eclipse 项目把这些指令文件贡献到聊天上下文，例如工作区中的所有项目或仅被引用的项目。它并不安装或管理 Agent Skills。

`.github/copilot-instructions.md` 示例：

```markdown
When working on SAP ABAP with ARC-1, inspect available SKILL.md files under
.agents/skills, .github/skills, and user-scoped Copilot skill folders.
Use the skill whose frontmatter description matches the task.

Prefer this baseline:
- run bootstrap-system-context before work on an unfamiliar system
- read existing ABAP objects with ARC-1 before changing them
- prefer SAPLint, SAPDiagnose, SAPActivate, and SAPTransport checks before finalizing
- do not treat skills as permission; ARC-1 server safety settings and SAP authorization are authoritative
```

工作区或项目指令要保持简短。把详细的 ABAP、RAP、Clean Core 或公司规范放进独立的 skills，这样 Copilot 只在相关时才加载它们。

### Eclipse 中的 ARC-1 MCP

在 Copilot Chat 中选择 **Configure Tools...**，或打开 **Preferences** → **GitHub Copilot** → **MCP**。

使用下列 ARC-1 连接模式之一：

**本地快速上手式的 `npx` 配置** —— Eclipse 直接把 ARC-1 作为 MCP 服务器启动。这与[快速上手](quickstart.md)的本地形态相同，只是针对 Copilot 的 MCP 配置做了调整：

```json
{
  "servers": {
    "arc1-local": {
      "command": "npx",
      "args": ["-y", "arc-1@latest"],
      "env": {
        "SAP_URL": "https://your-sap-host:44300",
        "SAP_USER": "YOUR_USER",
        "SAP_PASSWORD": "YOUR_PASS",
        "SAP_CLIENT": "100"
      }
    }
  }
}
```

在 Windows 上，如果 Eclipse 无法解析 `npx`，请使用 `"command": "npx.cmd"` 或 `where.exe npx` 返回的绝对路径。

**BTP Cloud Foundry URL 登录** —— 当 ARC-1 以 XSUAA/OAuth 集中部署时使用。只配置 `/mcp` URL，让 Copilot 完成浏览器登录：

```json
{
  "servers": {
    "arc1-btp": {
      "url": "https://arc1-mcp-<space>.cfapps.<landscape>.hana.ondemand.com/mcp"
    }
  }
}
```

完整的服务器端配置细节，参见[快速上手](quickstart.md)、[BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)和[XSUAA 配置](xsuaa-setup.md)。

### 故障排查

- 添加或更新 skills 后，请使用新的 Agent Mode 会话。
- 检查本地 skills 文件夹是否已作为 Eclipse 项目导入，而不只是存在于磁盘上。
- 确认 **Window** → **Preferences** → **GitHub Copilot** → **Chat** 下的 **Enable Skills** 已开启。
- 在新的 Agent Mode 会话中输入 `/`，查找 `/skill:<name>` 条目。如果新添加的 skills 没有出现，关闭会话并重启 Eclipse。
- Skills 不会出现在 **Custom Agents** 表中；该表只用于 `.github/agents/<name>.agent.md`。
- 自定义指令与 skills 是分开的。工作区文本框或项目的 `.github/copilot-instructions.md` 只用于存放一段简短的常驻基线。
- 在 Windows 上，`~` 指的是你的用户配置文件；在 PowerShell 示例中使用 `$env:USERPROFILE`，在资源管理器路径中使用 `%USERPROFILE%`。
- 在工作区中保留一个本地 skills 项目，而不是把指令文件散落到许多 ABAP 项目中。
- 如果 XSUAA/OIDC 的 MCP 登录在 Eclipse 中失效，参见 [XSUAA 配置 → Eclipse GitHub Copilot](xsuaa-setup.md#eclipse-github-copilot)。

参考：[SAPDEV.EU 面向 ABAP 开发的 Agentic Skills](https://www.sapdev.eu/agentic-skills-for-abap-development/)、[GitHub Copilot for Eclipse](https://github.com/microsoft/copilot-for-eclipse)、[GitHub 更新日志：Eclipse 中的 Copilot skills 与 custom-instructions 偏好设置](https://github.blog/changelog/2026-06-02-github-copilot-in-eclipse-byok-skills-and-chat-updates/)、[GitHub 文档：Eclipse 中的 MCP](https://docs.github.com/en/copilot/how-tos/provide-context/use-mcp-in-your-ide/extend-copilot-chat-with-mcp)、[GitHub 文档：Eclipse 中的自定义 agent](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/cloud-agent/create-custom-agents-in-your-ide) 以及 [`skills` CLI](https://github.com/vercel-labs/skills#readme)。

## VS Code 中使用 GitHub Copilot 与 SAP ADT

SAP 的 **ABAP Development Tools for VS Code** 扩展为 VS Code 提供 ABAP 工作区、由语言服务器支持的编辑、激活、调试、ABAP Unit、ATC、传输工作流，以及 SAP 的 ADT MCP 服务器。ARC-1 skills 在此基础上增加了可复用的 agent 工作流：如何引导系统上下文、检查对象、生成 RAP/CDS 产物、运行检查和评审结果。

不要把详细的 ABAP 风格指南放进一个大型 Copilot 指令文件。把任务特定的工作流放进 `SKILL.md` 文件，并保持常驻指令简短。

### 推荐的工作区结构

使用一个多根工作区，同时包含：

- 一个用于存放 AI 资产的普通本地文件夹，例如 macOS/Linux 上的 `~/ADT_VSCODE_ARC1` 或 Windows 上的 `%USERPROFILE%\ADT_VSCODE_ARC1`
- 一个或多个由 SAP ADT 扩展添加的 ABAP 目标或包

在 VS Code 中：

1. 安装 **ABAP Development Tools for VS Code** 和 **GitHub Copilot**。
2. 使用命令面板命令 **ABAP: New Destination**。
3. 用 **ABAP: Add Package as Folder to Workspace...** 或 **ABAP: Add Destination as Folder to Workspace...** 把 ABAP 上下文加入工作区。
4. 用 **File** → **Add Folder to Workspace...** 添加一个普通本地文件夹。该文件夹存放 skills、指令、生成的 `system-info.md` 以及可选的本地 ABAP 镜像。
5. 用 **File** → **Save Workspace As...** 保存工作区，这样 VS Code 重新打开时会同时载入 ABAP 包/目标和本地 AI 文件夹。

本地文件夹配置示例：

```bash
# macOS / Linux
mkdir -p ~/ADT_VSCODE_ARC1
cd ~/ADT_VSCODE_ARC1
npx skills add arc-mcp/arc-1 --agent github-copilot --list
npx skills add arc-mcp/arc-1 --agent github-copilot
```

```powershell
# Windows PowerShell
New-Item -ItemType Directory -Force "$env:USERPROFILE\ADT_VSCODE_ARC1"
Set-Location "$env:USERPROFILE\ADT_VSCODE_ARC1"
npx skills add arc-mcp/arc-1 --agent github-copilot --list
npx skills add arc-mcp/arc-1 --agent github-copilot
```

VS Code Copilot 从 `.github/skills/<name>/SKILL.md`、`.claude/skills/<name>/SKILL.md` 或 `.agents/skills/<name>/SKILL.md` 发现项目 skills，从 `~/.copilot/skills/<name>/SKILL.md`、`~/.claude/skills/<name>/SKILL.md` 或 `~/.agents/skills/<name>/SKILL.md` 发现个人 skills。

在 Windows 上，这些个人路径位于你的用户配置目录下，例如 `%USERPROFILE%\.copilot\skills\<name>\SKILL.md`。

使用 **Chat: Open Customizations** 或在 Copilot Chat 中输入 `/skills` 来查看可用的 skills。添加或更新 skills 后，请新建一个 Agent Mode 会话。

### ARC-1 MCP 还是 SAP ADT MCP

本仓库中的 ARC-1 skills 是针对 `SAPRead`、`SAPWrite`、`SAPContext`、`SAPLint` 和 `SAPDiagnose` 等 ARC-1 工具名编写的。为获得最佳效果，使用这些 skills 时请把 ARC-1 配置为 VS Code 中的 MCP 服务器。

针对集中托管的 ARC-1 服务器，工作区中的 `.vscode/mcp.json`：

```json
{
  "inputs": [
    {
      "id": "arc1-api-key",
      "type": "promptString",
      "description": "ARC-1 API key",
      "password": true
    }
  ],
  "servers": {
    "arc1": {
      "type": "http",
      "url": "https://arc1.company.com/mcp",
      "headers": {
        "Authorization": "Bearer ${input:arc1-api-key}"
      }
    }
  }
}
```

本地 ARC-1 开发配合 SAP ADT for VS Code 仍然很有用。用 `openssl rand -hex 32` 生成一个密钥，并在服务器命令和客户端请求头中使用同一个值：

```bash
npx arc-1@latest \
  --transport http-streamable \
  --http-addr 127.0.0.1:3000 \
  --url https://your-sap-host:44300 \
  --user YOUR_USER \
  --password YOUR_PASS \
  --api-keys "YOUR_GENERATED_API_KEY:admin"
```

然后配置：

```json
{
  "servers": {
    "arc1-local": {
      "type": "http",
      "url": "http://127.0.0.1:3000/mcp",
      "headers": { "Authorization": "Bearer YOUR_GENERATED_API_KEY" }
    }
  }
}
```

SAP 随附的 ADT MCP 服务器是另一个独立的 MCP 接口。请遵循 SAP 的[配置 ADT MCP 服务器](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/configuring-adt-mcp-server-ed94320814734d97801f51a5b6deb802?locale=en-US)指南，然后在 Copilot 的工具选择器中启用其工具。当你希望 Copilot 通过 SAP 扩展管理的会话操作时，这很有用。ARC-1 skills 作为工作流指导仍然有帮助，但工具名和参数不同；如果你在不使用 ARC-1 的情况下使用 SAP 的 ADT MCP 服务器，请调整 skill 的措辞，或添加一条简短的 Copilot 指令，告诉 agent 把 ARC-1 的工具步骤转换为本工作区中已启用的 ADT MCP 工具。

同时启用 ARC-1 和 SAP ADT MCP 工具时，请在提示中明确说明：

> Use the ARC-1 skills and ARC-1 MCP tools for the workflow. Use the SAP ADT VS Code extension workspace for editor context and manual review.

### 精简的 VS Code 指令

本地 AI 文件夹中可选的 `.github/copilot-instructions.md`：

```markdown
For SAP ABAP work, prefer the available ARC-1 SKILL.md files.
Load the skill whose frontmatter description matches the task.

Use ARC-1 MCP tools for skill steps that mention SAPRead, SAPWrite,
SAPContext, SAPLint, SAPDiagnose, SAPActivate, SAPTransport, or SAPGit.
Use SAP ADT for VS Code workspace context for editor navigation and manual review.

Before creating or changing ABAP objects:
- bootstrap system context when the system is unfamiliar
- read existing objects before editing
- run lint/syntax/ATC/activation checks appropriate to the change
- keep tool auto-approval narrow; server safety settings and SAP authorization are authoritative
```

这是有意保持简短的。把 Clean ABAP、RAP、CDS、迁移和公司专属规范放进 skills，这样 Copilot 只在相关时才加载它们。

### 实用工作流

1. 打开已保存的 VS Code 工作区，其中包含本地 AI 文件夹和 ADT 包/目标文件夹。
2. 通过 SAP ADT 扩展登录到 ABAP 目标。
3. 在 **MCP: List Servers** 中启动或验证 ARC-1 MCP。
4. 在 Copilot Chat 中切换到 **Agent** 模式，只启用本任务所需的 MCP 工具。
5. 提出一个由 skill 支持的工作流请求，例如：

   > Use the ARC-1 `bootstrap-system-context` skill for this ADT workspace, then summarize which RAP/CDS generation skills fit this system.

6. 在 ADT 编辑器中评审生成的 ABAP，然后在接受结果之前运行激活、ABAP Unit、ATC 和传输检查。

### 故障排查

- 如果 skills 没有列出，请确认本地 AI 文件夹是已打开的 VS Code 工作区文件夹，并且 skills 位于 `.github/skills`、`.claude/skills`、`.agents/skills` 或受支持的用户文件夹下。
- 如果工作区只有 ABAP 包/目标文件夹，请添加一个普通本地文件夹来存放 Copilot 自定义项和生成的本地文件。
- 如果 Copilot 忽略某个新 skill，请新建一个 Agent Mode 会话或重新加载窗口。
- 如果 ARC-1 工具缺失，请运行 **MCP: List Servers**、启动服务器，并在更改服务器版本或工具模式后使用 **MCP: Reset Cached Tools**。
- 如果工具出现了，但 Copilot 在 schema 变更后拒绝了有效参数，请使用 **Developer: Reload Window**；仅重置 MCP 工具可能让其输入校验器仍处于缓存状态。参见[多目标故障排查](multi-target-setup.md#快速排障)。
- 如果 SAP ADT MCP 工具缺失，请检查 SAP ADT 扩展设置，然后在 Copilot 的工具选择器中启用 ADT MCP 工具。
- 避免默认启用每一个具备写入能力的工具。让 ARC-1 服务器安全标志、包白名单和 Copilot 工具审批与你正在工作的系统保持一致。

参考：[ABAP Development Tools for VS Code 市场页](https://marketplace.visualstudio.com/items?itemName=SAPSE.adt-vscode)、[SAP Help：ABAP Development Tools for VS Code](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/abap-development-tools-for-visual-studio-code)、[SAP Help：配置 ADT MCP 服务器](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/configuring-adt-mcp-server-ed94320814734d97801f51a5b6deb802?locale=en-US)、[VS Code Agent Skills](https://code.visualstudio.com/docs/agent-customization/agent-skills)、[VS Code MCP 服务器](https://code.visualstudio.com/docs/agent-customization/mcp-servers) 以及 [VS Code MCP 配置参考](https://code.visualstudio.com/docs/agents/reference/mcp-configuration)。

## 可用的 Skills

### 创建与生成

| Skill | 作用 | 最适合 |
|---|---|---|
| [generate-rap-service](https://github.com/arc-mcp/arc-1/blob/main/skills/generate-rap-service/SKILL.md) | 从自然语言描述创建完整的 RAP 服务栈，生成 UI/Web API 时考虑提供方契约 | 快速原型和标准 CRUD |
| [generate-rap-service-researched](https://github.com/arc-mcp/arc-1/blob/main/skills/generate-rap-service-researched/SKILL.md) | 先研究目标系统，再利用影响分析、修订历史、格式化程序设置和 SAP 文档规划并创建 RAP 栈 | 真实包中的生产级工作 |
| [generate-rap-logic](https://github.com/arc-mcp/arc-1/blob/main/skills/generate-rap-logic/SKILL.md) | 在已有行为池中实现 RAP 确定逻辑和校验，采用结构化类读取和感知 quickfix 的校验 | 栈创建之后填充业务逻辑 |
| [generate-cds-unit-test](https://github.com/arc-mcp/arc-1/blob/main/skills/generate-cds-unit-test/SKILL.md) | 使用 CDS Test Double Framework 生成 CDS 单元测试 | 含计算、连接、过滤或聚合的 CDS 实体 |
| [generate-abap-unit-test](https://github.com/arc-mcp/arc-1/blob/main/skills/generate-abap-unit-test/SKILL.md) | 生成带依赖分析和测试替身的 ABAP Unit 测试 | 含实际业务逻辑的类 |
| [generate-analytics-star-schema](https://github.com/arc-mcp/arc-1/blob/main/skills/generate-analytics-star-schema/SKILL.md) | 生成带立方体、维度和文本视图的 CDS 分析模型 | 嵌入式分析基础 |
| [generate-cds-analytical-query](https://github.com/arc-mcp/arc-1/blob/main/skills/generate-cds-analytical-query/SKILL.md) | 在已有立方体上生成分析查询投影 | 暴露可消费的 KPI 查询 |

### 分析与理解

| Skill | 作用 | 最适合 |
|---|---|---|
| [explain-abap-code](https://github.com/arc-mcp/arc-1/blob/main/skills/explain-abap-code/SKILL.md) | 读取 ABAP 对象，拉取依赖上下文，并从结构上进行解释 | 上手接入、调试和代码理解 |
| [debug-slow-sql](https://github.com/arc-mcp/arc-1/blob/main/skills/debug-slow-sql/SKILL.md) | 定位缓慢的 ABAP SQL 或 Fiori OData 请求的根因 —— sap-statistics 计时拆分（`odata_perf`）、CDS Show-SQL、SAPQuery 执行指标、ST05 跟踪控制 + ABAP profiler —— 并提出代价最小的修复方案 | 慢报表、OData/Fiori 列表、CDS 视图、查询超时 |
| [migrate-custom-code](https://github.com/arc-mcp/arc-1/blob/main/skills/migrate-custom-code/SKILL.md) | 运行面向迁移的检查并按优先级归类结果 | S/4HANA 迁移和 ABAP Cloud 就绪度 |
| [sap-migration-dossier](https://github.com/arc-mcp/arc-1/blob/main/skills/sap-migration-dossier/SKILL.md) | 编制范围可控的 ECC 到 S/4HANA 迁移档案，含清单、使用情况、ATC、Clean Core、依赖和 SAP 文档证据 | 包级或命名空间级的迁移规划 |
| [sap-object-documenter](https://github.com/arc-mcp/arc-1/blob/main/skills/sap-object-documenter/SKILL.md) | 批量把自定义对象文档化为 Markdown | 包上手接入和交接 |
| [sap-transport-overview](https://github.com/arc-mcp/arc-1/blob/main/skills/sap-transport-overview/SKILL.md) | 列出打开的传输、负责人和内容 | 发布规划和查找进行中的工作 |
| [sap-transport-review](https://github.com/arc-mcp/arc-1/blob/main/skills/sap-transport-review/SKILL.md) | 将传输变更或非活动草稿与更早的源码进行比对评审 | 激活或发布之前评审变更 |

### Clean Core 与自定义代码退役

| Skill | 作用 | 最适合 |
|---|---|---|
| [sap-clean-core-atc](https://github.com/arc-mcp/arc-1/blob/main/skills/sap-clean-core-atc/SKILL.md) | 审计自定义代码并把结果归入 Clean Core 等级 | ECC 到 S/4HANA Cloud 或 BTP 规划 |
| [sap-unused-code](https://github.com/arc-mcp/arc-1/blob/main/skills/sap-unused-code/SKILL.md) | 结合运行时使用情况和静态 where-used 分析 | 自定义代码退役的范围界定 |

### 传统迁移与 UI

| Skill | 作用 | 最适合 |
|---|---|---|
| [migrate-segw-to-rap](https://github.com/arc-mcp/arc-1/blob/main/skills/migrate-segw-to-rap/SKILL.md) | 把 SEGW OData V2 服务逆向还原为 RAP V4 产物 | S/4HANA 现代化改造 |
| [convert-ui5-to-fiori-elements](https://github.com/arc-mcp/arc-1/blob/main/skills/convert-ui5-to-fiori-elements/SKILL.md) | 针对 V4 服务生成 Fiori Elements V4 LROP 应用 | 注解驱动的标准 UI |
| [modernize-ui5-app](https://github.com/arc-mcp/arc-1/blob/main/skills/modernize-ui5-app/SKILL.md) | 把传统 UI5 自由格式 JavaScript 应用现代化为 UI5 TypeScript | 不适合 Fiori Elements 的自定义 UI5 应用 |

### 系统上下文与本地工作流

| Skill | 作用 | 最适合 |
|---|---|---|
| [bootstrap-system-context](https://github.com/arc-mcp/arc-1/blob/main/skills/bootstrap-system-context/SKILL.md) | 探测目标系统并写出本地 `system-info.md`，包含 SID、版本、已安装组件、功能开关和 lint 预设 | 面对陌生系统的会话第一步 —— 让后续提示基于真实约束 |
| [setup-abap-mirror](https://github.com/arc-mcp/arc-1/blob/main/skills/setup-abap-mirror/SKILL.md) | 利用 ARC-1 现有的读取能力，创建某个包或对象列表的本地 abapGit 式镜像 | 代码库上手接入、迁移前快照、为无法逐次调用 MCP 的工具提供 IDE 上下文 |

### 元技能与质量

| Skill | 作用 | 最适合 |
|---|---|---|
| [analyze-chat-session](https://github.com/arc-mcp/arc-1/blob/main/skills/analyze-chat-session/SKILL.md) | 复盘此前的 ARC-1 会话，找出低效的工具使用或提示模式 | 改进团队工作流和提示卫生 |

## 推荐起点

- 面对陌生系统开始会话时，先运行 `bootstrap-system-context` —— 它让后续每个提示都基于真实约束。
- bootstrap 之后运行 `setup-abap-mirror`，把某个包拉取为本地 abapGit 式文件，以便获得 IDE 上下文和 `git diff`。
- 当用户想要一份可共享的迁移审计报告，而不是仅聊天回答或单对象修复流程时，使用 `sap-migration-dossier`。
- 当目标是速度且设计直截了当时，从 `generate-rap-service` 开始。
- 当你要写入可传输的包，或团队约定很重要时，从 `generate-rap-service-researched` 开始。
- 在编辑陌生对象之前使用 `explain-abap-code`。
- 在生成或修改了不简单的行为之后，使用单元测试类 skills。

## 这些 Skills 所利用的近期 ARC-1 特性

- `SAPContext(action="impact")` 用于 RAP/CDS 复用和依赖分析
- `SAPRead(type="VERSIONS")` / `SAPRead(type="VERSION_SOURCE")` 用于更安全地编辑现有 RAP 栈
- `SAPTransport(action="history")` 用于获取当前对象锁定/分配状态（旧名称；候选列表并不是完整历史）
- `SAPLint(action="format" | "get_formatter_settings")` 用于 SAP 原生格式化
- `SAPRead` / `SAPWrite` 用于 `SKTD`，让 RAP 产物能附带 Markdown 文档
- 在可用时，`SAPGit` 用于感知 abapGit / gCTS 的包工作流

## 为什么文件保留在 `skills/` 中

把权威的 skill 文件保留在 `skills/` 中有两个好处：

- 它们可以随时作为纯提示资产复制给任意助手
- 文档可以解释并链接它们，而不必让已发布的站点成为唯一事实来源

这种分工让仓库对人和工具都保持实用。
