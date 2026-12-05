# 快速上手

使用 Basic Auth 和一份 JSON 配置，把 ARC-1 接入你的 SAP 系统——用你选择的 MCP 客户端——Claude Code 或 GitHub Copilot（VS Code / Eclipse）。在用 Claude Desktop？参见[在 Claude 中安装](install-in-claude.md)。

如果这条路径不适合你——纯 SSO 的 SAP、Docker、BTP、团队服务器——请直接跳到：

- **[本地开发](local-development.md)** —— 完整的本地开发（npx / npm / Docker / git clone）、`.env` 模式、SSO cookie 提取器
- **[部署](deployment.md)** —— 多用户 / 生产环境（Docker、BTP Cloud Foundry、BTP ABAP）

---

## 前置条件

- Node.js 22.19 或更高版本
- 对 SAP 系统的网络访问（最好是开发/沙箱系统）
- 一个具备 ADT 授权的 SAP 用户 + 密码

不需要全局安装 npm 包。

---

## 1. 启动 ARC-1

```bash
npx arc-1@latest --url https://your-sap-host:44300 \
                 --user YOUR_USER --password YOUR_PASS \
                 --client 100
```

你应该会看到类似这样的启动行：

```
INFO: auth: MCP=[none] SAP=basic (shared)
INFO: ARC-1 MCP server running on stdio
```

按 `Ctrl+C` 停止。启动成功只说明进程在运行；第 3 步中的读取才验证 SAP 访问。请使用 Basis 团队提供的主机名和端口（`44300` 只是示例）。如果读取失败，请检查 TLS、client 号、凭据和 ADT 授权。

!!! warning "`--insecure` 需要显式值"
    请传入 `--insecure true`（或 `--insecure=true`），**而不是**裸写 `--insecure`。该标志需要取值。
    已发布的 CLI 会把裸写的 `--insecure` 报为缺少取值的用法错误。
    其他布尔标志（`--allow-writes true` 等）以及 `SAP_INSECURE=true`
    环境变量同理。

### 如果无法直连 ADT HTTP(S)

ARC-1 通常连接 SAP 的 ADT HTTP(S) 端点。对于本地系统中 Eclipse ADT 可以通过 RFC/SAProuter 工作、但到 ICM 端口的原始 HTTP(S) 路由被阻断的情况，请运行一个本地 ADT 到 RFC 桥接器，并把 `SAP_URL` 指向该桥接器。一个开源选项是 [`enricoandreoli/adt-rfc-bridge`](https://github.com/enricoandreoli/adt-rfc-bridge)：

```bash
# After starting the bridge on port 8410
SAP_URL=http://127.0.0.1:8410 \
SAP_USER=YOUR_USER SAP_PASSWORD=YOUR_PASS SAP_CLIENT=100 \
ARC1_MAX_CONCURRENT=1 \
npx arc-1@latest
```

这是本地开发的变通方案，正常部署并不需要。细节和注意事项：[认证概览 -> 本地 ADT 到 RFC 桥接](enterprise-auth.md#3-本地-adt-to-rfc-桥接本地-rfcsaprouter-变通方案)。

---

## 2. 接入你的 MCP 客户端

ARC-1 使用 stdio，因此每个客户端都启动同一个 `npx arc-1@latest` 子进程——只有**配置文件和顶层键不同**。在下面选你的客户端；三者都默认只读，[启用写入](#启用写入sql-和数据预览)一节覆盖了可选开启的标志。

=== "Claude Code"

    在项目根目录创建 `.mcp.json`（提交到仓库以便与团队共享）—— 或者用 `~/.claude.json` 作为用户级作用域。Claude Code 使用 `mcpServers` 结构：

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

    或者从命令行添加：`claude mcp add --scope user sap --env SAP_URL=… --env SAP_USER=… --env SAP_PASSWORD=… --env SAP_CLIENT=100 -- npx -y arc-1@latest`。不要把机密写进要提交的 `.mcp.json` —— 请使用用户级作用域或 shell 环境变量。

    !!! tip "想要 SAP skills，或者在用 Claude Desktop？"
        Claude Code **插件**把本服务器**和** SAP skills（RAP、CDS、ABAP Unit、clean-core、UI5）打包在一次安装中。为此 —— 也为了 Claude Desktop（`.mcpb` 或直接 JSON）—— 请参见 **[在 Claude 中安装](install-in-claude.md)**。

=== "GitHub Copilot — VS Code"

    在工作区创建 `.vscode/mcp.json`（或者在命令面板执行 **MCP: Open User Configuration** 做全局配置）。`.vscode/mcp.json` 格式使用 `servers`。VS Code 也支持使用 `mcpServers` 的可移植 `.mcp.json`；参见 [VS Code 配置参考](https://code.visualstudio.com/docs/agent-customization/mcp-servers)。下面的示例针对 `.vscode/mcp.json`：

    ```json
    {
      "servers": {
        "sap": {
          "type": "stdio",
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

    打开 Copilot Chat，把模式选择器切换到 **Agent**，`SAP*` 工具就会出现在工具选择器（🛠）中。任何时候都可以用 **MCP: List Servers** 管理服务器。

=== "GitHub Copilot — Eclipse"

    需要 [Eclipse 2024-09 或更高版本](https://docs.github.com/en/copilot/how-tos/provide-context/use-mcp-in-your-ide/extend-copilot-chat-with-mcp?tool=eclipse)以及最新的 **GitHub Copilot** 插件。点击状态栏的 **GitHub Copilot** 图标 → **Edit Preferences** → 展开 **GitHub Copilot** → **MCP**，粘贴配置，然后点 **Apply and Close** —— 立即生效。Eclipse 与 VS Code 使用相同的 `servers` 结构：

    ```json
    {
      "servers": {
        "sap": {
          "type": "stdio",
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

    在 **Agent** 模式下打开 Copilot Chat；`SAP*` 工具即可使用。

### 你刚刚得到了什么 —— 默认只读

| 能力 | 结果 |
|---|---|
| 写入 | 关闭 |
| 自由格式 SQL | 关闭 |
| 指定表预览 | 关闭 |
| Transport / Git 写入 | 关闭 |
| 包范围 | 如果你之后启用写入，则为 `$TMP` |

这四项是最基本的要求。任何 ARC-1 设置都可以放在这个 `env` 块中 —— TLS、请求语言、缓存、限流、认证等等。所有受支持变量及其默认值和优先级，请参见 **[配置参考](configuration-reference.md)**（连接类变量见 [SAP 连接](configuration-reference.md#sap-连接)）。

其他 stdio 客户端启动的是同一条命令，但使用各自的配置格式 —— 参见 [local-development.md](local-development.md#mcp-客户端配置)。

### 启用写入、SQL 和数据预览

以上全是只读。每项能力都需要单独显式开启 —— 把你需要的标志加到**同一个 `env` 块**中，在任何客户端上都一样。对于你愿意修改的开发/沙箱系统上的完整本地开发：

```json
{
  "SAP_ALLOW_WRITES": "true",
  "SAP_ALLOW_DATA_PREVIEW": "true",
  "SAP_ALLOW_FREE_SQL": "true",
  "SAP_ALLOW_TRANSPORT_WRITES": "true",
  "SAP_ALLOWED_PACKAGES": "*"
}
```

| 能力 | 结果 |
|---|---|
| 写入 | 开启 |
| 自由 SQL | 开启 |
| 指定表预览 | 开启 |
| Transport | 开启 |
| 包范围 | `*`（所有包） |

只想要表预览 + SQL 而保持只读？只添加 `SAP_ALLOW_DATA_PREVIEW` 和 `SAP_ALLOW_FREE_SQL`。完整模型见 [authorization.md](authorization.md#能力要求)；每个标志的默认值和优先级见[配置参考](configuration-reference.md#授权与安全)。

---

## 3. 试一次读取

在你的 MCP 客户端（Claude Code，或 **Agent** 模式下的 Copilot）中提问：

> Using the SAP tools, show me the source of report `RSPO0041`.

助手应当调用 `SAPRead` 并返回 ABAP 源码。

---

## 下一步

- **你的 SAP 使用 SSO（SAML / SPNEGO / X.509）？** Basic Auth 不可用。参见 [local-development.md → 纯 SSO 本地部署](local-development.md#仅支持-sso-的本地部署系统cookie-提取器)。
- **在 BTP 上运行或为团队部署？** → [deployment.md](deployment.md)。
- **想理解授权模型** → [authorization.md](authorization.md)。**完整标志参考** → [configuration-reference.md](configuration-reference.md)。
