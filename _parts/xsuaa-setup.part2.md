## 第 3 步：分配角色集合

若要使用过滤后的 multi-target 访问，请遵循[目标角色流程](multi-target-authorization.md#minimal-static-role-setup)
而不是本节：分配受限用户之前先验证强制执行；单独的 Viewer 没有任何目标授权。

下面的 Viewer 示例适用于单目标或标准 multi-target 访问。

1. 打开 **BTP Cockpit** → **Security** → **Role Collections**
2. 找到随附的、属于你空间的集合 —— 名称带有空间后缀，例如 "ARC-1 Viewer (<space>)"、"ARC-1 Developer (<space>)"、…… "ARC-1 Admin (<space>)"（参见上面的多空间说明）
3. 点击该角色集合 → **Edit** → **Users** 标签页
4. 添加你的 BTP 用户（邮箱地址）
5. 保存

**请在把 MCP URL 分发出去之前完成分配。** 分配会创建影子用户，因此对从未登录过的用户同样有效 —— 请使用上面的 **Users** 标签页，或：

```bash
btp assign security/role-collection "ARC-1 Viewer (<space>)" \
  --subaccount <subaccount-id> --to-user <email> --of-idp <origin-key>
```

请为该任务选择最小权限的集合（通常是源码读取验收用 Viewer），
不要仅仅为了让登录可用就选 Admin。请使用**应用**身份提供方的 origin；平台
CLI/cockpit 的登录并不能证明用户的应用分配情况。

在首次登录前完成分配，可以避免一种可能出现的会话陈旧情形。如果用户是在授权之前
登录的，他们可能需要执行 **Role assigned? Refresh access** 并重新进行一次 MCP 登录。删除 Cookie
不是必需的设置步骤。首先使用 [`invalid_scope` 决策表](#insufficient-scope-invalid_scope)
区分无效的请求 scope 与缺失的授权或陈旧的客户端状态。

## 第 4 步：验证 OAuth 发现

从 `cf app <app-name>` 读取路由；不要从空间推导它，也不要抄其他区域的
主机名。如果使用自定义公开 URL，就用那个经过评审的 URL。把下面客户端
示例中的 `<arc1-route>` 替换成同一个主机。

```bash
ARC1_URL="https://<arc1-route>"
curl -fsS "$ARC1_URL/.well-known/oauth-authorization-server" | jq .
```

预期响应：
```json
{
  "issuer": "https://<arc1-route>/",
  "authorization_endpoint": "https://<arc1-route>/authorize",
  "token_endpoint": "https://<arc1-route>/token",
  "scopes_supported": ["read", "write", "data", "sql", "transports", "git", "admin"],
  "response_types_supported": ["code"],
  "code_challenge_methods_supported": ["S256"],
  "grant_types_supported": ["authorization_code", "refresh_token"]
}
```

上面的示例是单目标 `/mcp` 的授权界面。配置客户端之前请
选择端点：

| 端点 | ARC-1 公布的受保护资源 scope | 说明 |
|---|---|---|
| `/mcp` | `read`、`write`、`data`、`sql`、`transports`、`git`、`admin` | 实际授权和应用上限仍会裁剪工具/操作 |
| `/<SYSTEM>/<CLIENT>/mcp` | `read`、`data`、`sql`、`admin`；在启用全局写入和目标过滤授权时也包括 `write` | 对未知目标使用相同的元数据；仍需 PP、Destination 策略和精确的用户写入授权 |
| `/multi/mcp` | `read`、`data`、`sql`、`admin` | 不可变更的聚合路由；SAP 调用需要 `target` |

XSUAA 只返回分配给该用户的 scope。公布完整的不可变更集合并不等于
授予 Admin、data 或 SQL。它让 OAuth 客户端能够请求到可用的令牌，同时角色集合仍然是
授权来源。在上述配置下，固定路由可能公布 `write`；聚合路由则永远不会。所有 multi-target 路由
在透露某个固定目标是否存在之前，仍要求先具备 `read`。

## 第 5 步：配置 MCP 客户端

单目标请使用 `/mcp`，绑定目标的对话请使用固定的 `/<SYSTEM>/<CLIENT>/mcp` URL，
当模型需要在多个目标之间选择时使用 `/multi/mcp`。不要仅仅为了绕开某个 OAuth 错误
就用其中一个替换另一个：端点选择是安全与工具
契约的一部分。multi-target 客户端示例也见于
[多系统配置](multi-target-setup.md#vs-code-and-github-copilot-configuration)。

### Claude Desktop

添加到 `claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "arc1-sap": {
      "url": "https://<arc1-route>/mcp"
    }
  }
}
```

Claude Desktop 会自动通过 `/.well-known/oauth-authorization-server` 发现 OAuth 并提示登录。

### Cursor

在 Cursor 设置 → MCP Servers 中，添加：

```json
{
  "arc1-sap": {
    "url": "https://<arc1-route>/mcp"
  }
}
```

### MCP Inspector

连接到：
```
https://<arc1-route>/mcp
```

检查器会执行 OAuth 发现并重定向到 XSUAA 登录。

**注意：** 检查器的 DCR 注册会绑定其确切的回环回调，包括
`127.0.0.1` 或 `[::1]`。XSUAA 会重定向到 ARC-1 的回调代理，因此检查器的回调
不需要在 XSUAA 中有条目。

### Copilot Studio（手动 OAuth —— 推荐）

为获得最可预测的 Copilot Studio 互操作性，请使用 **Manual** OAuth 模式。普通的 ARC-1
重启不会丢失无状态的 DCR 注册；之所以推荐手动模式，是因为它避免了
一次额外的动态注册往返，而某些 Copilot Studio 配置无法干净地重试该往返。

1. 在 Copilot Studio 中添加一个 MCP 服务器连接
2. 选择 **Manual** OAuth 类型
3. 填写：
   - **Client ID：** 来自 `cf env <app-name>` 的 XSUAA `clientid`（例如 `sb-arc1-mcp-<space>!t627062`）
   - **Client secret：** 来自 `cf env <app-name>` 的 XSUAA `clientsecret`
   - **Authorization URL：** `https://<app-route>/authorize`
   - **Token URL template：** `https://<app-route>/token`
   - **Refresh URL：** `https://<app-route>/token`
   - **Scopes：** 对于单目标开发，请请求已批准的 scope（例如
     `read write`）；对于聚合 multi-target，请请求 `read data sql admin`；符合条件的固定 PP 连接也请求 `write`。让 XSUAA 只返回
     分配给登录用户的 scope。ARC-1 会自动用 XSUAA 的 xsappname 限定名称。
4. 保存 —— Copilot Studio 会生成一个重定向 URL
5. ARC-1 自动接受该重定向 URL（为 XSUAA 客户端进行动态重定向 URI 注册）

**为什么推荐手动模式：** 手动模式把连接固定到永久的 XSUAA 服务绑定 `clientid`，
从而完全绕开 DCR。动态发现（DCR）同样可用 —— `client_id` 现在是无状态的，能在 `cf restart`/`cf push`/cell 疏散后继续有效（参见下面的[无状态 DCR](#stateless-dcr)）—— 但 Copilot Studio 在首次连接时会额外增加一次 `/register` 往返，而某些配置无法干净地重试它。手动模式是更可预期的路径。

**重定向 URI：** Copilot Studio 使用 `https://global.consent.azure-apim.net/redirect/*`。
ARC-1 内置的手动客户端策略会自动接受这一固定主机回调族。
它不属于 XSUAA 的回调列表。
