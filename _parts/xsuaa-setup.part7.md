### "Token validation failed: not a valid XSUAA, OIDC, or API key token"（Copilot Studio）
Copilot Studio 会缓存初次登录时拿到的 access token。XSUAA token 1 小时后过期，而 Copilot Studio 并不总会自动刷新它们 —— 连接器会一直发送过期的 token，ARC-1 会正确地拒绝它。

修复方式：重新认证该连接。在你的 bot 中，打开 **Test** → **Connections** → ARC-1 连接旁的 ⋮ → **Authenticate**，或者在连接器页面上删除并重新添加该连接。

### OAuth 流程挂起或返回 400
检查 XSUAA 客户端 ID 是否匹配。运行 `cf env <app-name>`，在 XSUAA 绑定凭据中查找 `clientid`。

### "Authorization Request Error" / XSUAA 登录失败
检查错误的 issuer 以及实际发送给 XSUAA 的 `redirect_uri`。它应当是 ARC-1 的
公开 `/oauth/callback`，而不是 MCP 客户端的回环 URL。请遵循上面的回调列表指导。

## 架构

```
MCP Client (Claude Desktop, Cursor, MCP Inspector)
  │
  ├── GET /.well-known/oauth-authorization-server  ──→  OAuth metadata
  ├── GET /authorize?client_id=...&redirect_uri=... ──→  Proxied to XSUAA login
  ├── POST /token (authorization_code exchange)     ──→  Proxied to XSUAA token endpoint
  │
  └── POST /mcp (Bearer token)
        │
        ├── requireBearerAuth middleware
        │     └── Chained verifier: XSUAA → OIDC → API key
        │
        └── MCP Server (per-request)
              └── ADT Client → SAP System
```
