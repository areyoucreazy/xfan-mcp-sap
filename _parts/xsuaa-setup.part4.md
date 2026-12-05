### 服务绑定轮换

XSUAA 的 `clientsecret` 始终是一个上游 OAuth 凭据。只有在 `ARC1_DCR_SIGNING_SECRET` 未设置时，它才同时作为 DCR 的签名来源。在这种回退配置下，重新绑定 XSUAA 会使所有 DCR 注册失效。在推荐的专用签名密钥方案下，重新绑定/轮换**不会**吊销 DCR 客户端；要全局吊销 DCR，请有意识地轮换 `ARC1_DCR_SIGNING_SECRET`。

轮换 XSUAA 绑定：

```bash
cf unbind-service arc1-mcp-server arc1-xsuaa
cf bind-service   arc1-mcp-server arc1-xsuaa
cf restage        arc1-mcp-server
```

执行完这一串命令后，DCR 的影响取决于当前生效的签名来源：

- 当 `dcrSigningSource: 'xsuaa'` 时，此前签发的每个 DCR `client_id` 都会失效，因为生效的签名密钥变了。客户端必须重新注册；缓存的 access/refresh 行为取决于客户端和 token 的生命周期。
- 当 `dcrSigningSource: 'override'` 时，本地 DCR 注册仍然有效，因为专用签名密钥没有变化。上游 XSUAA 凭据轮换仍可能要求重新进行一次 OAuth 登录，但这不是 DCR 吊销事件。

只要**生效签名密钥**发生变化，DCR 状态就会全局失效：在专用密钥部署中轮换 `ARC1_DCR_SIGNING_SECRET`，或在回退方案下轮换/重新绑定 XSUAA 凭据。例行重启、不重新绑定的 push、restage 以及 cell 迁移，在该密钥保持稳定时都会保留 DCR 状态。

### 恢复卡住的客户端

客户端连接一段时间后，可能会出现两种错误之一。它们看起来相似，但**失效的对象不同，因此处理方式也不同**：

| 错误 | 过期的是什么 | 缓存的 token 还能用吗？ | 修复方式 |
|-------|--------------|---------------------------|-----|
| `invalid_token` / "not a valid XSUAA, OIDC, or API key token" | **access token** | 不能 —— 已过期 | **重启客户端** —— 冷启动会重新执行认证 |
| `invalid_client` / `Invalid client_id` | **DCR 注册** | 通常能 —— 所以工具调用仍可继续 | **清除缓存的注册** —— 仅靠重启无法解决，因为客户端一直使用仍然有效的 token，从不重新注册 |

**两种都要预防**：针对 `invalid_client`，设置稳定的 [`ARC1_DCR_SIGNING_SECRET`](#stable-dcr-signing-key-recommended) + `ARC1_OAUTH_DCR_TTL_SECONDS=0`，这样重新部署就不会轮换签名密钥。针对 `invalid_token`，`xs-security.json` 中 `refresh-token-validity` 的默认值是 **30 天**，因此闲置会话能存活得久得多。

**客户端行为各不相同。** Claude Desktop 和 MCP Inspector 通常会自行重新注册，很少暴露上述任一错误。**VS Code、Cursor 和 Eclipse GitHub Copilot 会缓存 DCR 注册，可能一直卡在 `invalid_client`**，直到你手动清除 —— 各客户端的处理步骤见下文。（Eclipse 目前还没有按服务器执行的 "restart MCP" / 重新认证操作 —— [copilot-for-eclipse#237](https://github.com/microsoft/copilot-for-eclipse/issues/237)。）

#### Eclipse GitHub Copilot

**针对 `invalid_token`**（会话已过期或长时间闲置 —— 实际上等同于已登出）：**退出并重新打开 Eclipse**。冷启动时它会重新执行登录 —— 会出现 *"… wants to authenticate"* 对话框 —— 你就回来了。

**针对 `invalid_client`**（服务器的签名密钥轮换了，例如一次 MTA `cf deploy`）：**重启通常帮不上忙** —— Copilot 会一直使用仍然有效的 access token 且从不重新注册，因此过期的 `client_id` 只会在下次被强制登录时才再次出现。你必须清除它缓存的注册，让它再次调用 `/register`。**退出 Eclipse**，然后删除它唯一的缓存文件：

```bash
# macOS / Linux — clears cached MCP logins; you re-authorize each server once
rm ~/.config/github-copilot/copilot-eclipse.db
```
```powershell
# Windows (PowerShell)
Remove-Item "$env:LOCALAPPDATA\github-copilot\copilot-eclipse.db"
```

> **Citrix / VDI / 漫游配置文件：** `%LOCALAPPDATA%` 通常**不是**字面意义上的 `C:\Users\<you>\AppData\Local` —— 配置文件被重定向到容器中，因此该文件位于另一个路径下。请在会话内解析该变量而不是靠猜（先关闭 Eclipse）：
> ```powershell
> Get-ChildItem $env:USERPROFILE, $env:LOCALAPPDATA, $env:APPDATA -Recurse -Filter copilot-eclipse.db -Force -ErrorAction SilentlyContinue | Select FullName
> ```

重新打开 Eclipse → 使用该服务器 → 它会全新注册并提示你登录。删除该文件影响很小：

- ✅ 唯一的代价：重新授权你的 MCP 服务器一次（每个服务器一次浏览器登录）。
- ❌ 它**不会**让你退出 GitHub Copilot 本身 —— 那是一个独立的 `auth.db`。
- ❌ 它**不会**动你的代码、工作区、Eclipse 偏好设置或 MCP 服务器列表 —— 只清除缓存的 MCP 认证。

> 想保留*其他* MCP 服务器的登录状态？用 `sqlite3` CLI 只删除这个服务器的行（缓存以服务器 URL 为键）：
> ```bash
> sqlite3 ~/.config/github-copilot/copilot-eclipse.db \
>   "DELETE FROM state WHERE key LIKE 'dynamicAuthProvider:%your-app.cfapps%';"
> ```

> 自查：健康的 ARC-1 `client_id` 形如 `arc1-eyJ2Ijox…`（约 280+ 字符）。短的 `arc1-<8 位十六进制>` id 属于无状态存储之前的历史格式，总会被拒绝 —— 用同样的方式清除它。

#### Cursor

Cursor 同样会缓存其注册，在 `invalid_client` 时可能不会重新注册。通过**移除该 MCP 服务器条目、重启 Cursor、再重新添加**来重置。设置了稳定签名密钥（见上文）后，你只需要做这一次。

#### VS Code

VS Code 把 DCR 注册缓存在**它自己的机密存储中，以 OAuth issuer URL 为键** —— 因此对于 `invalid_client`（签名密钥轮换），**退出登录、_Restart Server_、以及在 `mcp.json` 中删除或重命名该服务器都_无法_清除它**（退出登录只会丢弃 access token，注册仍然保留；issuer URL 从不改变）。要清除注册本身：

1. 命令面板（`Ctrl`/`Cmd`+`Shift`+`P`）→ **"Authentication: Remove Dynamic Authentication Providers"**。
2. 勾选 ARC-1 条目 —— 可能存在**多个**过期条目；把它们全部移除，然后点 **OK**。
3. **Restart Server**（`arc-1-…` 条目的操作菜单）→ 触发任意工具 → VS Code 会注册一个新的 `client_id` 并再次提示你登录。

有关「账户」菜单中的认证控制项，参见 [Manage MCP servers in VS Code](https://code.visualstudio.com/docs/agent-customization/mcp-servers)；过期凭据的清理进展记录在 [microsoft/vscode#269379](https://github.com/microsoft/vscode/issues/269379)。

> **找到了恢复 Eclipse、VS Code 或 Cursor MCP 登录的更简单方法？** MCP 客户端的行为仍在演进 —— 请[提交 issue 或 PR](https://github.com/arc-mcp/arc-1/issues/new)，以便把这些文档记录为已知最简单的修复方式。

### 基于浏览器的 DCR 客户端（少见）

当浏览器对 ARC-1 发起跨域请求时，CORS 会生效。原生或服务端的 MCP 传输不受此限制，但 MCP Inspector 等浏览器工具可能根据其配置使用代理或直接的浏览器请求。对于直接的浏览器请求，请把精确的 origin 加入 `ARC1_ALLOWED_ORIGINS`。完整配置参见 [Security headers & CORS](security-guide.md#cors-for-browser-based-mcp-clients-opt-in)。

### 审计事件

DCR 生命周期会与工具调用一起被记录到审计流中：

- `oauth_client_registered` —— `info`：生成了新的 `client_id`；载荷包含签发的 id、客户端名称、redirect URI 数量、解析出的回调 host 以及 id 长度（用于跟踪 URL 预算回退）。
- `oauth_client_registration_rejected` —— `warn`：某次注册被拒绝；包含客户端名称、解析出的回调 host（若可获得）和拒绝原因，但不含提交的路径、查询参数或凭据。
- `oauth_client_lookup_failed` —— `warn`（`expired` 时为 `info`）：某个 `client_id` 解析失败；`reason` 为 `unknown_prefix` / `malformed` / `bad_signature` / `invalid_payload` / `expired` 之一。有助于发现伪造/探测行为。
- `oauth_redirect_uri_registered` —— `info`：某个 redirect URI 匹配了 ARC-1 的手动客户端策略，
  并在 `/authorize` 时被加入 ARC-1 针对该客户端的内存元数据。这不会
  更新 XSUAA 的服务配置。

这些事件走审计流水线，在配置的日志级别下输出到 stderr，启用文件 sink 时也会写入文件。BTP Audit Log sink 目前不转发 OAuth 生命周期事件；如需这些记录，请收集 stderr 或文件日志。
