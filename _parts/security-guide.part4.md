### 保留期限

- **文件接收端**：保留期限由运维人员负责。长期运行的部署请实现日志轮转（例如 logrotate）。
- **BTP Audit Log**：保留期限由 BTP Audit Log Service 按服务计划管理。
- **Stderr**：瞬时的，除非被容器运行时或日志聚合器捕获。

---

## 10. 密钥管理

以下文件和值绝不能提交到版本控制：

| 密钥 | 存储建议 |
|--------|----------------------|
| `.env` 文件 | 已列入 `.gitignore`。在生产环境中使用环境变量或挂载文件。 |
| SAP 密码（`SAP_PASSWORD`） | 通过环境变量、密钥管理服务或 `cf set-env` 注入。 |
| API 密钥（`ARC1_API_KEYS`） | 存储在密钥管理服务中（Vault、AWS Secrets Manager、Azure Key Vault）。 |
| BTP 服务密钥（`SAP_BTP_SERVICE_KEY`） | 仅用于本地 BTP ABAP 服务密钥 OAuth 或创建 BTP Destination。本地自动化需要时，优先使用挂载文件而非内联 JSON。 |
| Cookie 文件（`cookies.txt`） | 已列入 `.gitignore`。提取器会删除其临时浏览器配置文件。导出的文件保留在磁盘上（POSIX 下权限为 `0600`）。请限制访问权限并在用完后删除。 |
| XSUAA/Destination 服务凭据（`VCAP_SERVICES`） | 通过 BTP 服务绑定或密钥管理服务注入；绝不提交复制出来的服务凭据。 |

在容器化部署中，优先使用挂载的密钥（Kubernetes Secrets、CF 用户提供的服务），而不是环境变量，因为环境变量可能出现在进程列表或崩溃转储中。

---

## 11. 网络安全

### OAuth 回调服务器

OAuth 回调服务器（用于 BTP ABAP 浏览器登录）只绑定到 `127.0.0.1`，无法从网络访问。这可以防止网络邻近的攻击者拦截 OAuth 授权码。

### HTTP Streamable 传输层

当 ARC-1 以 `--transport http-streamable` 运行时，默认绑定地址为 `0.0.0.0:8080`。在生产环境中：

- 始终将 ARC-1 放在做 TLS 终止的反向代理或负载均衡器之后。
- 使用防火墙规则、安全组或 VPN 限制网络访问。
- 除非显式为本地/开发用途设置 `ARC1_ALLOW_HTTP_NO_AUTH=true` / `--allow-http-no-auth true`，
  否则 ARC-1 在没有 `--api-keys`、`--oidc-issuer` 或 `--xsuaa-auth` 时拒绝启动 HTTP 传输层。
- 使用 `--xsuaa-auth` 时，如果 XSUAA 绑定无法加载，ARC-1 同样拒绝启动 —— 它绝不回退到未认证的 `/mcp`。

### HTTP 安全响应头（helmet）

当 `--transport http-streamable` 生效时，每个 HTTP 响应（包括 `/health`、`/mcp`、OAuth 端点）都会通过 [helmet](https://helmetjs.github.io/) 携带一组精选的浏览器安全响应头。这些始终开启，没有关闭它们的开关。原生 MCP 客户端会忽略这些头 —— 它们的存在是为了在浏览器访问服务器时加强防护。

| 响应头 | 默认值 | 用途 |
|---|---|---|
| `Strict-Transport-Security` | `max-age=15552000; includeSubDomains` | 对该主机及其子域强制使用 HTTPS（180 天）。 |
| `Content-Security-Policy` | `default-src 'self'; script-src 'self'; style-src 'self' https: 'unsafe-inline'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'self'; upgrade-insecure-requests; …` | Helmet 的标准 CSP。启用 CORS 时，仅放宽 `style-src` 以允许浏览器 UI 使用内联样式；其余所有指令通过 `useDefaults: true` 完整保留。 |
| `Cross-Origin-Opener-Policy` | (未设置) | **已禁用。** Microsoft Copilot Studio 使用基于弹窗的 OAuth，依赖 `window.open()` / `postMessage` 来接收重定向结果。`/authorize` 上任何非默认的 COOP（包括 `same-origin-allow-popups`）都会把弹窗置于独立的浏览上下文组中，切断父窗口引用，并表现为「同意弹窗意外关闭」。Helmet 自带的 `same-origin` 有同样效果。ARC-1 不渲染任何能从跨源隔离中获益的 JS UI，因此去掉 COOP 没有代价。 |
| `Cross-Origin-Resource-Policy` | `same-origin`（默认）/ `cross-origin`（启用 CORS 时） | 设置 `ARC1_ALLOWED_ORIGINS` 后自动放宽，以便浏览器客户端跨源读取响应。 |
| `X-Content-Type-Options` | `nosniff` | 防止 MIME 类型混淆攻击。 |
| `X-Frame-Options` | `SAMEORIGIN` | 为不支持 CSP 的旧浏览器提供点击劫持防护。 |
| `Referrer-Policy` | `no-referrer` | 在出站导航中去除 Referer。 |
| `Origin-Agent-Cluster` | `?1` | 请求浏览器隔离该来源的代理集群。 |
| `X-DNS-Prefetch-Control`、`X-Download-Options`、`X-Permitted-Cross-Domain-Policies`、`X-XSS-Protection` | （helmet 默认值） | 传统/浏览器怪癖加固。 |

验证运行中部署的响应头：

```bash
curl -sI https://<your-app-url>/health | \
  grep -iE 'strict-transport|content-security|cross-origin|x-content-type|x-frame|referrer'
```

### 只读 UI 界面

`ARC1_UI` 是实验性功能，默认关闭。启用后，ARC-1 会在 `/ui` 提供静态 UI 资源，并在 `/ui/api/*` 下提供只读 JSON 端点。这些端点暴露经过净化的配置、安全/认证状态、功能状态、缓存数量/来源元数据以及近期的净化审计事件。它们不暴露变更控件、缓存的 ABAP 源码正文、请求/响应正文、OAuth 客户端 ID 或密钥。

在 HTTP 模式下，除非配置了管理员 API 密钥、OIDC 或 XSUAA 认证，否则 ARC-1 会拒绝 `ARC1_UI=web`；整个 `/ui/*` 子树都挂载在 bearer 认证之后，并要求 `admin` Scope。当 `ARC1_UI=off` 时，不挂载任何 UI 路由。在 BTP CF 上，浏览器用户应通过可选的 `arc1-ui-router` AppRouter（`mta-ui-approuter.mtaext`）进入，它会执行交互式 XSUAA 登录并将用户 JWT 转发给 ARC-1。在 stdio 模式下，`ARC1_UI=local` 只绑定到回环地址（`127.0.0.1`/`localhost`），并拒绝非回环地址。

### 面向浏览器型 MCP 客户端的 CORS（需显式启用）

CORS **默认关闭**。项目随附的四个 MCP 客户端 —— Claude Desktop、Cursor、VS Code Copilot、Copilot Studio —— 使用原生 HTTP 而非浏览器 fetch API，永远不会触发 CORS。只有当浏览器 UI（自定义 playground、嵌入式客户端、内部仪表盘）直接调用 `/mcp` 时才需要启用 CORS：

```bash
cf set-env arc1-mcp-server ARC1_ALLOWED_ORIGINS "https://your-ui.example.com,https://other.example.com"
cf restage arc1-mcp-server
```

配置规则：

- **逗号分隔，精确匹配。** 通配符模式（`*`、`https://*.example.com`）不会被展开：它们被当作字面字符串处理，无法匹配正常的浏览器来源。
- **与 `credentials: true` 配合使用。** ARC-1 发送 `Access-Control-Allow-Origin: <reflected origin>`（绝不会是 `*`）以及 `Access-Control-Allow-Credentials: true`。按浏览器策略，通配符形式与带凭据的请求不兼容。
- **允许的方法：** `GET`、`POST`、`DELETE`、`OPTIONS`。允许的请求头：`Content-Type`、`Authorization`、`mcp-session-id`、`mcp-protocol-version`、`last-event-id`。暴露的响应头：`mcp-session-id`。2026-07-28 现代期响应头（`Mcp-Method`/`Mcp-Name`/`Mcp-Param-*`）被有意省略 —— 参见 [ADR-0006](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0006-mcp-legacy-era-until-triggers.md)。
- **不允许的来源会被浏览器静默丢弃**，但 ARC-1 会在服务端发出 `cors_rejected` 审计事件，使配置错误的浏览器客户端可被观测到。参见 [§9 审计日志](#what-gets-logged)。
- **浏览器型 DCR 客户端**（少见）从外部来源访问 `POST /register` 或 `POST /authorize` 时，出于与原生浏览器 fetch 相同的理由必须列入白名单。OAuth 流程参见[无状态 DCR](xsuaa-setup.md#stateless-dcr)。

验证运行中部署的 CORS：

```bash
# Allowed origin → 204 + Allow-Origin reflected
curl -sI -X OPTIONS \
  -H "Origin: https://your-ui.example.com" \
  -H "Access-Control-Request-Method: POST" \
  https://<your-app-url>/mcp | \
  grep -i 'access-control\|vary'

# Disallowed origin → no CORS headers (and a cors_rejected audit event)
curl -sI -X OPTIONS \
  -H "Origin: https://evil.example.com" \
  -H "Access-Control-Request-Method: POST" \
  https://<your-app-url>/mcp | \
  grep -i 'access-control'   # expect: empty
```

### 客户端 IP 白名单（SAP BTP Cloud Foundry，需显式启用）

`ARC1_ALLOWED_CLIENT_IPS` 只允许你列出的网络地址在 SAP BTP Cloud
Foundry 上访问 ARC-1。在 ARC-1 查看任何凭据之前，其他所有调用方在除 `/health` 之外的所有路径上都会收到 `403`。它默认关闭。

该白名单是额外的一层，不能替代认证。被允许的调用方仍需登录，Scope 和安全上限依然适用。

- **应当使用**于本地客户端（Claude Desktop、Claude Code、VS Code、Cursor、Eclipse），它们通过办公网或 VPN 以已知的公网地址访问
  ARC-1。
- **不应当使用**于由供应商托管的客户端（Microsoft Copilot Studio、claude.ai 连接器等）。它们从供应商的云端发起调用，
  只列出你自己的地址会把它们挡在门外。
- **在 SAP BTP Cloud Foundry 之外**（Docker、Kubernetes、虚拟机），ARC-1 会拒绝带着白名单启动，
  因为那里的客户端可以自行设置该地址。请在反向代理或防火墙处做过滤。
