# Agent 插件

ARC-1 除了 Claude Desktop 的 `.mcpb` 扩展之外，还以 [Agent Plugins 1.0](https://agent-plugins.org/)
包的形式提供。一次安装即包含 ARC-1 MCP 服务器和本仓库中随附的全部 SAP 开发技能。

便携包的载体就是仓库根目录：

```text
arc-1/
├── plugin.json       # Agent Plugins 1.0 identity and metadata
├── mcp.json          # portable stdio MCP server definition
└── skills/           # Agent Skills discovered on demand
```

兼容的客户端包括 VS Code 中的 GitHub Copilot、Copilot CLI 和 Copilot 应用、Cursor、
ChatGPT/Codex，以及 [Agent Plugins 项目](https://agent-plugins.org/compatible-clients)列出的其他客户端。
各客户端对组件的支持程度不一；ARC-1 使用的是 1.0 版本的两个便携组件，即 Agent Skills 和 stdio MCP。

## 可选的编辑器关联

Claude Code 插件和 Desktop 套件包含按连接划分的编辑器偏好设置。在普通聊天或终端使用场景下，
请将 **Eclipse links (off, eclipse)** 保持为 `off`。要在 Eclipse 中打开，请将 `eclipse` 设为开启，
并填入真实的三位 SAP SID；当存在重复 SID 时，请确认打开的项目与你的后端一致。
VS Code 则使用本地的 SAP ADT MCP 解析器。
这些设置仅对该插件服务器生效。便携的 Agent Plugin 没有客户端专属的设置表单；在需要的地方会提供
独立的 MCP 条目。

此功能需要包含 [PR #1025](https://github.com/arc-mcp/arc-1/pull/1025) 的构建版本。
有关设置以及已测试客户端的局限，请参见 [IDE 集成](ide-integration.md)。

## 为你的客户端选择合适的包

| 包 | 最适用场景 | 配置体验 |
|---|---|---|
| **Agent Plugin** | Copilot、VS Code、Cursor、Codex 及其他 Agent Plugins 客户端 | 服务器 + 技能；把 ARC-1 配置放进由客户端管理的插件数据目录 |
| **Claude Code 插件** | Claude Code | 服务器 + 技能；Claude 会提示填写设置，并把密码存入操作系统钥匙串 |
| **Claude Desktop `.mcpb`** | Claude Desktop | 捆绑服务器；Desktop 会显示配置表单 |

Agent Plugin 是一种目录/仓库格式，而不是又一种 `.mcpb` 式的归档包。安装与市场分发由各个兼容客户端自行管理。

## 安装

本地以 stdio 方式使用需要 Node.js 22.19 或更高版本，且 `npx` 需位于可执行文件路径中。MCP 条目
显式使用 `arc-1@latest`，这样全局安装的过期 `arc-1` 命令就不会遮蔽当前的 npm 发布版本。

### GitHub Copilot CLI

ARC-1 的仓库同时也是一个单插件市场：

```bash
copilot plugin marketplace add arc-mcp/arc-1
copilot plugin install arc-1@arc-1
copilot plugin list
```

当前版本的 VS Code 同样能发现这个已安装的插件。在 VS Code 中，你也可以改用
**Chat: Install Plugin From Source** 并输入：

```text
https://github.com/arc-mcp/arc-1
```

在 Cursor 中，可通过 **Customize**、团队市场或[文档中的本地插件目录](https://cursor.com/docs/plugins#test-plugins-locally)
把该仓库作为 Agent Plugin 安装。

## 在本地测试检出

用本地检出验证插件元数据和技能，分支上的改动也能一并测试。MCP 条目仍会运行已发布的 `arc-1@latest` 包；
要测试服务器端的改动，请遵循[本地开发](local-development.md#git-clone贡献代码或从源码运行)。
两种设置方式都不会把 SAP 凭据存进检出目录。

### VS Code

把检出目录添加到用户设置或工作区设置，然后运行 **Developer: Reload Window**：

```json
{
  "chat.plugins.enabled": true,
  "chat.pluginLocations": {
    "/absolute/path/to/arc-1": true
  }
}
```

打开 **Chat: Open Customizations** → **Plugins** 以及 **MCP: List Servers**。确认：

- ARC-1 以 Agent Plugin 出现，版本取自根目录的 `plugin.json`。
- 该插件贡献了全部随附技能，以及一个名为 `arc-1` 的 MCP 服务器。
- 服务器来源就是该插件，其启动命令为 `npx -y arc-1@latest`。

### Cursor

在 Cursor 文档规定的本地插件目录中注册该检出，然后重启 Cursor 或运行
**Developer: Reload Window**：

```bash
mkdir -p ~/.cursor/plugins/local
ln -s /absolute/path/to/arc-1 ~/.cursor/plugins/local/arc-1
```

在替换已有的 `~/.cursor/plugins/local/arc-1` 路径之前，请先检查其内容。打开
**Customize** → **Plugins**、**Skills** 和 **MCP Servers**，确认版本一致、全部随附技能齐备，
并且存在 `arc-1` 服务器。

### 预期结果

MCP 服务器无需 `.env` 也能完成握手；在此阶段 ARC-1 只暴露其安全默认值所允许的工具。
在配置 `${PLUGIN_DATA}/.env` 之前，出现缺少 SAP 配置的提示是预期现象。这把故障分成三类：

1. 如果 ARC-1 没有出现在 **Plugins** 中，请检查本地路径、根目录 `plugin.json`、插件是否启用，
   以及窗口是否重新加载过。
2. 如果技能出现了但 MCP 服务器没有，请检查 Node.js 和 `npx` 是否在 IDE 的可执行文件路径中，
   然后查看 MCP 输出中的模式错误或进程启动错误。
3. 如果 MCP 服务器在运行但 SAP 调用失败，说明插件加载已成功；请分别排查
   `${PLUGIN_DATA}/.env`、网络/TLS、认证以及 SAP 授权。

测试期间请临时禁用任何手工配置的 ARC-1 MCP 服务器。ID 相同的已有服务器可能会遮蔽插件服务器，
而名称不同的服务器则会暴露重复的 ARC-1 工具，使测试结果变得含糊。首次启动 `arc-1@latest`
还可能需要几秒钟，因为 npm 需要解析该包。

测试结束后，如果不再需要，请移除 `chat.pluginLocations` 条目和本地 Cursor 符号链接：

```bash
unlink ~/.cursor/plugins/local/arc-1
```

## 配置便携 MCP 服务器

Agent Plugins 1.0 没有定义便携的密码提示、OAuth 声明或凭据引用。因此 ARC-1 不把凭据放进
`mcp.json`，而是以客户端提供的 `${PLUGIN_DATA}` 目录作为工作目录来启动服务器。该目录在插件更新之间
持续保留，ARC-1 会在启动时加载其中的 `.env` 文件。

1. 找到已安装插件的持久数据目录。在 Copilot CLI 中：

   ```bash
   copilot mcp get arc-1 --json --show-secrets
   ```

   从结果中读取 `env.PLUGIN_DATA`。（在 Copilot 的诊断输出里，`cwd` 仍保留便携的 `${PLUGIN_DATA}` 标记。）
   VS Code 会自动发现同一份 Copilot CLI 安装。若使用独立的 VS Code 或 Cursor 安装，请用该客户端的
   MCP 诊断功能定位传给 ARC-1 进程的 `PLUGIN_DATA` 目录。

2. 创建 `<PLUGIN_DATA>/.env`，写入本次安装的连接信息与安全策略：

   ```dotenv
   SAP_URL=https://your-sap-host:44300
   SAP_USER=YOUR_USER
   SAP_PASSWORD=YOUR_PASSWORD
   SAP_CLIENT=100
   SAP_LANGUAGE=EN
   SAP_INSECURE=false

   # Mutations and sensitive reads remain off unless explicitly enabled.
   SAP_ALLOW_WRITES=false
   SAP_ALLOW_DATA_PREVIEW=false
   SAP_ALLOW_FREE_SQL=false
   ```

3. 在操作系统支持的情况下，把该文件权限限制为仅你自己可访问，然后重启或切换插件的 MCP 服务器：

   ```bash
   chmod 600 <PLUGIN_DATA>/.env
   ```

不要把凭据放进 `plugin.json`、`mcp.json`、已提交的工作区文件或已安装的插件根目录。根目录可能在更新时被替换；
`${PLUGIN_DATA}` 才是标准化的可写持久位置。有关 SSO cookie、BTP 服务密钥、功能开关和完整安全配置面，
请参见[配置](configuration-reference.md)。

!!! note "托管式或云端代理中的 ARC-1"
    如果你的客户端应使用集中托管的 ARC-1 端点，请用客户端原生的 MCP 配置禁用或覆盖插件本地的
    `arc-1` 服务器，同时继续使用随附的技能。对于 Copilot 云端代理，请通过 GitHub Agents 的
    密钥/变量配置远程或仓库级 MCP 连接，并确保运行器能够访问 SAP；本地笔记本上的 `.env`
    无法传递到云端代理。

## 验证

对于 Copilot CLI，以下命令应当显示带版本信息的插件元数据、全部随附技能，以及一个本地
`arc-1` MCP 服务器：

```bash
copilot plugin list
copilot mcp list
copilot mcp get arc-1
```

连接之后，用 `SAPRead` 请求一个已知程序或类的源码，以验证 SAP 访问是否正常。

ARC-1 默认是只读的。安装成功并不会授予 SAP 权限，也不会开启写操作、表数据预览、自由 SQL、
传输层变更或 Git 变更。这些仍由 ARC-1 的服务端设置以及所连接 SAP 用户的授权控制。

## 更新与卸载

```bash
copilot plugin update arc-1
copilot plugin uninstall arc-1
```

客户端会在更新之间保留 `${PLUGIN_DATA}`，也可能在卸载时将其删除。若你打算用同样的设置重新安装，
请在卸载前备份本地的 `.env`。
