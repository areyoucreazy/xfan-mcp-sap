# 在 Claude 中安装

ARC-1 可接入各种 Claude 界面——但*如何*安装取决于你使用的**哪一个 Claude 应用**，以及
**ARC-1 服务器运行在哪里**（在你的机器上本地运行，还是远程运行在 BTP Cloud Foundry 上）。
先找到你对应的那一行，然后跳到那一节。

| 你使用… | ARC-1 运行… | 安装路径 | 是否包含 Skills？ |
|---|---|---|---|
| **Claude Desktop** | 本地（你的机器） | [一键 `.mcpb` —— 或手动编辑 JSON](#claude-desktop-一键安装mcpb) | — |
| **Claude Code** | 本地（`npx`，你的机器） | [插件](#claude-code-插件服务器-skills)（`/plugin install`） | ✅ 全部包含 |
| **claude.ai / Desktop / 移动端 / Cowork** | 远程（BTP Cloud Foundry） | [自定义连接器](#远程btp-cloud-foundry-自定义连接器)（URL + OAuth） | — |
| **Claude Code** | 远程（BTP Cloud Foundry） | [`claude mcp add --transport http`](#远程btp-cloud-foundry-自定义连接器) | 需单独添加 |

!!! info "MCPB 仅限本地；Skills 不在其中"
    `.mcpb` 包和远程连接器都只接入了**工具**。随附的 SAP
    [skills](skills.md)（RAP、CDS、ABAP Unit、clean-core、UI5 现代化）是*另一层*。
    **Claude Code 插件**把 MCP 服务器**和** skills 打包在一次安装中——所以对 Claude Code 来说，优先用插件。

---

## Claude Desktop —— 一键安装（`.mcpb`）

对于单个开发者、且 SAP 系统可从你笔记本访问的场景，这是最简单的路径。

1. 从 [Releases 页面](https://github.com/arc-mcp/arc-1/releases) 下载最新的
   **`arc-1-<version>.mcpb`**。若要在本地构建包，请遵循
   [发布指南](https://github.com/arc-mcp/arc-1/blob/main/docs/publishing-guide.md#6-claude-desktop-extensions)。
2. **双击**它，或者打开 Claude Desktop → **Settings → Extensions** 并把文件拖进去。
3. Claude 会提示你填写 SAP 连接信息。**URL、用户和密码**是必填项（密码保存在你的操作系统钥匙串中）。
   其余都是可选项，默认取安全的取值——客户端、语言、TLS，以及**安全开关**
   （Allow Writes、写入的**包范围**、数据预览、自由 SQL、传输和 Git 写入）。
   填好并启用该扩展。完整字段列表见
   [配置参考](configuration-reference.md)。
4. 问 Claude：*"使用 SAP 工具，显示报表 `RSPO0041` 的源码。"*——它应当调用
   `SAPRead`。

!!! note "这个包到底是什么"
    一个纯 JS、跨平台（macOS / Windows / Linux）的 stdio 服务器构建。它使用
    内存缓存（原生 SQLite 缓存被有意省略，以便同一个包在各处都能运行）。
    默认只读——在扩展设置中打开 **Allow Writes** 以启用变更操作
    （除非扩大包范围，写操作仍只会落在 `$TMP`）。如需 SQLite 缓存、多用户
    或 CI 使用，请改用 [Docker 镜像](docker.md)或部署到 [BTP](btp-cloud-foundry-deployment.md)。

### 或者直接手动编辑 JSON

跳过打包文件，直接编辑 `~/Library/Application Support/Claude/claude_desktop_config.json`（macOS）或
`%APPDATA%\Claude\claude_desktop_config.json`（Windows）：

```json
{
  "mcpServers": {
    "sap": {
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

默认只读；编辑后重启 Claude Desktop。要启用写入、SQL、数据预览或传输，
在 `env` 块中加入 `SAP_ALLOW_*` 开关——见
[启用写入](quickstart.md#启用写入sql-和数据预览)。

---

## Claude Code —— 插件（服务器 + skills）

对 Claude Code 而言，ARC-1 以单个**插件**的形式发布，托管在仓库内的 marketplace 中。一次
安装同时给你 **MCP 服务器** *和*所有 SAP skill。

```text
/plugin marketplace add arc-mcp/arc-1
/plugin install arc-1@arc-1
```

插件启用时，Claude Code 会提示你填写 SAP 连接信息（密码 → 操作系统钥匙串），
通过 `npx` 启动 `arc-1` MCP 服务器，并加载以 `/arc-1:<skill>` 为命名空间的 skills——例如
`/arc-1:generate-rap-service`。用 `/plugin` 管理它；更新后运行 `/reload-plugins`。

如果第一次 `npx` 启动超时，见 [Claude Code 启动超时](local-development.md#claude-code-启动超时)。

??? tip "只要服务器，还是只要 skills"
    - **只要 MCP 服务器**（无 skills、无插件）：`claude mcp add arc-1 --env SAP_URL=… --env
      SAP_USER=… --env SAP_PASSWORD=… -- npx -y arc-1@latest`——见
      [Claude Code MCP 文档](https://code.claude.com/docs/en/mcp)。
    - **只要 skills**（服务器已通过其他方式添加）：`npx skills add arc-mcp/arc-1`——
      跨 agent 的 CLI（Cursor、Copilot、Codex、Gemini CLI 等）见
      [skills README](https://github.com/arc-mcp/arc-1/tree/main/skills)。

---

## 远程（BTP Cloud Foundry）—— 自定义连接器

当 ARC-1 部署在 **BTP Cloud Foundry** 上时（多用户、按用户区分的 SAP 身份、XSUAA OAuth），
客户端通过 HTTP 连接到它，而不是在本地运行。此时**没有 `.mcpb`**——
MCPB 仅限本地。你通过 URL 连接一个**自定义连接器**。

=== "claude.ai / Desktop / 移动端 / Cowork"

    1. 打开 **Settings → Connectors → Add custom connector**。
    2. 粘贴你的服务器 URL：`https://<your-cf-app>/mcp`。
    3. 通过 OAuth（XSUAA）认证。对大多数客户端，ARC-1 的动态客户端注册会处理后续流程；
       如果你的客户端要求填写，请在 *Advanced settings* 下提供 OAuth Client ID / Secret。

    !!! warning "该端点必须可从互联网访问"
        Claude 是**从 Anthropic 的云端**连接你的服务器，而不是从你的设备。CF
        路由按设计是公开的，依靠 XSUAA OAuth + scopes 控制访问——但只绑定到内部网络的服务器对这些客户端不可用。

=== "Claude Code（远程）"

    ```bash
    claude mcp add --transport http arc-1 https://<your-cf-app>/mcp
    ```

    Claude Code 会打开浏览器进行 OAuth 登录。Skills 需单独添加：
    `npx skills add arc-mcp/arc-1`（见[上文](#claude-code-插件服务器-skills)）。

**部署配置**（XSUAA、Destination Service、Cloud Connector、按用户的主体传播）
参见 [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)、
[XSUAA 配置](xsuaa-setup.md)和[主体传播](principal-propagation-setup.md)。

---

## 我该选哪条路径？

- **想独自试用 ARC-1，对接一个可达的开发系统** → Claude Desktop `.mcpb`。零配置文件。
- **在 Claude Code 里做 ABAP 开发** → 用插件。你能拿到 skills，那是价值的大部分来源。
- **团队使用、受管控的访问、按用户的 SAP 身份、SSO** → 部署到 BTP CF 并通过自定义
  连接器接入。从[部署](deployment.md)开始。
- **仅支持 SSO 的 SAP（SAML / SPNEGO / X.509）且本地安装** → Basic Auth 不可用；请使用
  [cookie 提取器](local-development.md#仅支持-sso-的本地部署系统cookie-提取器)。

连接完成后，关于各项能力分别需要什么，请参阅[工具参考](tools.md)、[MCP 使用指南](mcp-usage.md)和
[授权模型](authorization.md)。
