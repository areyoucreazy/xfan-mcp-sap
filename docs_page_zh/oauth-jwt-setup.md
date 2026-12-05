# OAuth / JWT 配置

使用 OAuth 2.1 与外部身份提供商（Microsoft Entra ID、Cognito、Okta、Keycloak）为 MCP 客户端做认证。ARC-1 会校验 JWT bearer token 并提取用户身份。

## 何时使用

- 已有 IdP 的企业环境
- 当你需要知道是谁在发起请求时
- 有审计日志要求时
- 当与通过 BTP Destination principal propagation 实现的按用户 SAP 认证结合使用时

## 架构

```
                                 ┌─────────────────────┐
                                 │  Identity Provider   │
                                 │  (Entra ID / Cognito)│
                                 └──────┬──────────────┘
                                        │ OIDC tokens
┌──────────────────┐     JWT Bearer     │     ┌──────────────────┐     Basic Auth      ┌────────────┐
│  MCP Client      │ ──────────────────►├────►│  arc1 Server      │ ──────────────────► │  SAP ABAP  │
│  (IDE / Copilot) │   Authorization    │     │  validates JWT    │   service account  │  System    │
└──────────────────┘                    │     └──────────────────┘                     └────────────┘
                                        │
                          ┌─────────────┘
                          │ JWKS keys
                          │ (verifier cache)
```

## 身份提供商配置

### Microsoft Entra ID (Azure AD)

1. **创建应用注册：**
   - Azure Portal → Microsoft Entra ID → App registrations → New registration
   - 名称：`ARC-1 SAP MCP Server`
   - 支持的账户类型：**单一租户**（`Accounts in this organizational directory only`）
   - 重定向 URI：留空（将在创建 Copilot Studio 连接器后设置）

2. **公开 API：**
   - App registration → Expose an API → 设置 Application ID URI（接受默认的 `api://{client-id}`）
   - 添加一个 scope：`access_as_user` — 类型：`Admins and users`，显示名称：`Access ARC-1`

3. **将 Token 版本设为 v2.0：**
   - App registration → Manifest → 设置 `"requestedAccessTokenVersion": 2`
   - 或通过 Azure CLI：
     ```bash
     # Get the object ID of the service principal's associated app
     az ad app show --id {client-id} --query id -o tsv
     # Patch the API application to use v2.0 tokens
     az rest --method PATCH \
       --url "https://graph.microsoft.com/v1.0/applications/{object-id}" \
       --body '{"api":{"requestedAccessTokenVersion":2}}'
     ```
   - **为什么：** v2.0 token 使用原始 client ID 作为 `aud` claim，而 v1.0 使用 `api://...` URI。OIDC 校验器需要一个一致的 audience 值。

4. **添加 Microsoft Graph User.Read 权限：**
   - App registration → API permissions → Add a permission → Microsoft Graph → Delegated → `User.Read`
   - 为你的组织点击 **Grant admin consent**
   - 或通过 Azure CLI：
     ```bash
     az ad app permission add --id {client-id} \
       --api 00000003-0000-0000-c000-000000000000 \
       --api-permissions e1fe6dd8-ba31-4d61-89e7-88639da4683d=Scope
     az ad app permission admin-consent --id {client-id}
     ```
   - **为什么：** Power Platform 的 OAuth 连接器要求该权限。

5. **创建客户端密钥：**
   - 在 CLI 示例中使用 `--append` 以保留已有凭据（[Azure CLI 参考](https://learn.microsoft.com/en-us/cli/azure/ad/app/credential#az-ad-app-credential-reset)）。
   - App registration → Certificates & secrets → New client secret
   - 立即复制密钥值（它不会再次显示）
   - 或通过 Azure CLI：
     ```bash
     az ad app credential reset --append --id {client-id} --display-name "PowerAutomate" --years 2
     ```

6. **记下这些值：**
   - **Application (client) ID** — 同时用作 Client ID 和 audience
   - **Directory (tenant) ID** — 例如 `9ef3a122-4319-496a-a394-a7318c2d0a7e`
   - **Client secret** — 来自第 5 步
   - **Issuer URL：** `https://login.microsoftonline.com/{tenant-id}/v2.0`

### AWS Cognito

1. 创建 User Pool
2. 创建 App Client
3. 配置域名
4. Issuer URL：`https://cognito-idp.{region}.amazonaws.com/{pool-id}`

### Keycloak

1. 创建 Realm
2. 创建 Client（confidential）
3. Issuer URL：`https://keycloak.company.com/realms/{realm}`

## 服务器配置

### 以 OIDC 校验启动 arc1

> **`SAP_OIDC_AUDIENCE` 是必填项。** 设置 `--oidc-issuer` 时必须同时提供 `--oidc-audience`。ARC-1 在没有显式 audience 时会拒绝启动，以防 token 混淆攻击。

```bash
arc1 --url https://sap.example.com:44300 \
    --user SAP_SERVICE_USER \
    --password 'ServicePassword123' \
    --transport http-streamable \
    --http-addr 0.0.0.0:8080 \
    --oidc-issuer 'https://login.microsoftonline.com/{tenant-id}/v2.0' \
    --oidc-audience '{client-id-guid}'
```

### 环境变量

```bash
export SAP_URL=https://sap.example.com:44300
export SAP_USER=SAP_SERVICE_USER
export SAP_PASSWORD=ServicePassword123
export SAP_TRANSPORT=http-streamable
export SAP_HTTP_ADDR=0.0.0.0:8080
export SAP_OIDC_ISSUER='https://login.microsoftonline.com/{tenant-id}/v2.0'
export SAP_OIDC_AUDIENCE='{client-id-guid}'
export SAP_OIDC_CLOCK_TOLERANCE='5'                  # seconds, optional (default: 0 — no tolerance)
```

> **注意：** `SAP_OIDC_AUDIENCE` 必须与你 token 中 `aud` claim 的精确值一致。对 Entra ID v2 access token，这通常是原始的 client ID GUID。请用来自你租户的真实 token 进行验证。

### ARC-1 权限是如何推导出来的

OIDC 回答的是**MCP 调用方是谁**。它本身并不授予写入权限，也不会覆盖 ARC-1 的安全设置。

ARC-1 在每次请求上组合三样东西：

1. 用户 JWT 中 `scope` 或 `scp` claim 里的 scopes。对 ARC-1 而言，这些是 `read`、`write`、`data`、`sql`、`transports`、`git` 和 `admin`。
2. 服务器的安全配置，例如 `SAP_ALLOW_WRITES`、`SAP_ALLOW_DATA_PREVIEW`、`SAP_ALLOW_FREE_SQL`、`SAP_ALLOW_TRANSPORT_WRITES`、`SAP_ALLOW_GIT_WRITES`、`SAP_ALLOWED_PACKAGES` 和 `SAP_DENY_ACTIONS`。
3. SAP 用户自身的授权，它在 ARC-1 放行请求之后仍然会执行。

这些闸门之间是 **AND** 关系，不是 OR：

- 如果 token 有 `write` 但服务器以 `SAP_ALLOW_WRITES=false` 运行，写入仍被阻止。
- 如果 token 有 `sql` 但服务器保持 `SAP_ALLOW_FREE_SQL=false`，自由 SQL 仍被阻止。
- 如果 token 完全没有 `scope` 或 `scp` claim，ARC-1 会回退到只读访问并记录一条警告。

对于共享的开发服务器，常见的配置是：

```bash
export SAP_ALLOW_WRITES=true
export SAP_ALLOW_TRANSPORT_WRITES=true
export SAP_ALLOW_GIT_WRITES=true
export SAP_ALLOWED_PACKAGES='Z*,$TMP'
```

这些是 ARC-1 进程上的服务器端变量。如果你想要一个只读但带 SQL + 指定表预览的共享服务器，只设置 `SAP_ALLOW_DATA_PREVIEW=true SAP_ALLOW_FREE_SQL=true`，并保持 `SAP_ALLOW_WRITES=false`。**不要**把这些服务器端策略决定写进 `.vscode/mcp.json`；那个文件只告诉客户端该调用哪个 MCP URL。

然后让你的 IdP 按用户分配 JWT scopes：

- `read` 给评审人员
- `read write` 给开发人员
- `read write transports` 给允许创建/发布 CTS 请求的用户
- `read write git` 给允许执行受管控的 abapGit 变更/外发操作的用户（该 scope 也预留了
  gCTS 变更边界，但当前的 gCTS 变更在发出 HTTP 之前就已被隔离）
- `read write data sql` 只给应当通过 ARC-1 访问 SAP 数据的用户

Transport 和 Git 变更同时需要 `write` 和专用的 `transports` / `git` scope。只授予 `transports` 或只授予 `git` 是不够的，因为 ARC-1 会对没有 `write` 的用户禁用所有变更操作。

完整的标志/profile 参考：[configuration-reference.md](configuration-reference.md)。完整的 scope 与角色模型：[authorization.md](authorization.md)。

## 客户端配置

### VS Code（配合 OAuth）

VS Code 原生支持 MCP OAuth。在 `.vscode/mcp.json` 中配置：

```json
{
  "servers": {
    "arc1": {
      "type": "http",
      "url": "https://arc1.company.com/mcp"
    }
  }
}
```

VS Code 将会：
1. 在 `/.well-known/oauth-protected-resource/mcp` 处发现 Protected Resource Metadata（根路径也会提供）
2. 从 `authorization_servers` 中找到授权服务器（你的 IdP）
3. 打开浏览器进行 OAuth 登录
4. 自动发送 Bearer token

同一套发现机制也服务于 Claude Desktop / Claude.ai 自定义连接器和 `mcp-remote`，它们没有
手动指定授权服务器的入口。请设置 `SAP_OIDC_SCOPES`，让客户端知道该请求哪些 IdP scope ——
参见下文的[自动发现](#自动发现rfc-9728)，其中也包括 Entra ID 的注意事项。

### Microsoft Copilot Studio / Power Automate

Copilot Studio 现在可以通过其 Tools 页面直接添加 MCP 服务器；请遵循 [Microsoft 当前的 MCP 配置方式](https://learn.microsoft.com/en-us/microsoft-copilot-studio/mcp-add-existing-server-to-agent)。下面的 Power Automate 步骤适用于维护已有的自定义连接器时，该连接器负责获取 OAuth token。

#### 第 1 步：创建自定义连接器

1. 前往 [Power Automate](https://make.powerautomate.com/) → **Custom connectors** → **New custom connector** → **Create from blank**
2. **General 选项卡：**
   - 连接器名称：`ARC-1 SAP MCP`
   - 主机：`your-arc1-server.cfapps.us10-001.hana.ondemand.com`（或你的服务器主机名）
   - Base URL：`/`

#### 第 2 步：配置 Security 选项卡

3. **Security 选项卡** → 身份验证类型：**OAuth 2.0**
   - 身份提供商：**Azure Active Directory**
   - 启用 **Dienstprinzipal-Unterstützung**（服务主体支持）
   - **Client ID：** `{client-id}`（来自 Entra ID 应用注册）
   - **Client secret：** `{client-secret}`（来自 Entra ID 应用注册）
   - **Authorization URL：** `https://login.microsoftonline.com`
   - **Tenant ID：** `{tenant-id}`（你真实的 tenant ID — **不要**用 `common`）
   - **Resource URL：** `{client-id}`（原始 GUID，**不要**用 `api://...`）
   - **Scope：** `api://{client-id}/access_as_user offline_access`

> **⚠️ 关键：** **Tenant ID** 必须是你真实的 tenant GUID，而不是 `common`。使用 `common` 会导致单租户应用失败。
>
> **⚠️ 关键：** **Resource URL** 必须是原始的 client ID GUID（例如 `aa34a3d1-...`），而不是 `api://` URI。当应用为自己申请 token 时，Entra ID 要求 GUID 格式。

#### 第 3 步：创建定义

4. **Definition 选项卡** → 创建一个 action：
   - Summary：`InvokeServer`
   - Operation ID：`InvokeServer`
   - Verb：**POST**
   - URL：`https://your-arc1-server.example.com/mcp`
5. 点击 **Connector aktualisieren**（更新连接器）

#### 第 4 步：把重定向 URI 加入 Entra ID

6. 创建连接器后，复制 Security 选项卡底部显示的 **Umleitungs-URL**（重定向 URL）
   - 形如：`https://global.consent.azure-apim.net/redirect/crc25-5farc-2d1-20...`
7. 前往 Azure Portal → App registration → **Authentication** → Add platform → **Web**
   - 添加第 6 步中的重定向 URI
   - 注册你的连接器所显示的确切回调；不要添加无关的回调。

   如果使用 CLI，请包含所有必须保留的已有回调：`--web-redirect-uris` 会替换整个列表。
   ```bash
   az ad app update --id {client-id} \
     --web-redirect-uris \
       "https://global.consent.azure-apim.net/redirect/your-connector-specific-uri"
   ```

#### 第 5 步：创建连接

8. 点击 **Verbindung erstellen**（创建连接）
9. 会弹出 Microsoft 登录窗口 — 用你的组织账号登录
10. 授予所请求的权限（登录并读取用户配置文件）

#### Copilot Studio 排障

| 错误 | 原因 | 修复 |
|-------|-------|-----|
| `AADSTS50011`（回复地址不匹配） | 重定向 URI 未注册 | 把该连接器专用的重定向 URI 加入应用注册 |
| `AADSTS90009`（为自身申请 token） | Resource URL 使用了 `api://` 格式 | 把 Resource URL 改为原始的 client ID GUID |
| `AADSTS90008`（未同意，必须要求 Graph） | 缺少 `User.Read` 权限 | 添加 Microsoft Graph `User.Read` 并授予管理员同意 |
| `AADSTS65001`（未授予同意） | 应用未获授权 | 执行 `az ad app permission admin-consent --id {client-id}` |
| `Anmelden nicht möglich`（无法登录） | Tenant ID 为 `common` 或 Resource URL 为空 | 把 Tenant ID 设为实际 GUID；把 Resource URL 设为 client ID |
| OAuth 弹窗打开后立即关闭 | 可能有多种原因 | 检查 Tenant ID、Resource URL 和重定向 URI 注册情况 |

### 手动 token 测试

```bash
# Get a token from your IdP (example with Azure CLI)
# First, authorize Azure CLI for your app:
az ad app update --id {client-id} --set "api.preAuthorizedApplications=[{\"appId\":\"04b07795-8ddb-461a-bbee-02f9e1bf7b46\",\"delegatedPermissionIds\":[\"your-scope-id\"]}]"

# Login with the scope
az login --scope "api://{client-id}/access_as_user"

# Get a token
TOKEN=$(az account get-access-token --scope "api://{client-id}/access_as_user" --query accessToken -o tsv)

# Test against arc1
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}' \
  https://your-arc1-server.example.com/mcp
```

## 自动发现（RFC 9728）

设置 `SAP_OIDC_ISSUER` 后，ARC-1 会发布 OAuth 2.0 Protected Resource Metadata ——
这是 MCP 客户端无需逐个配置就能找到你的 IdP 的机制。ARC-1 始终只是一个纯粹的资源服务器：它
声明授权服务器*在哪里*，自己不签发任何 token。

```bash
curl -s https://arc1.company.com/.well-known/oauth-protected-resource/mcp | jq .
```
```json
{
  "resource": "https://arc1.company.com/mcp",
  "authorization_servers": ["https://login.microsoftonline.com/<tenant-id>/v2.0"],
  "bearer_methods_supported": ["header"],
  "resource_name": "ARC-1 SAP MCP Server",
  "scopes_supported": ["api://<client-id>/access_as_user"]
}
```

- 该文档在 RFC 9728 的路径插入 URL（`…/oauth-protected-resource/mcp`）处提供，也在
  根路径回退处提供，并且在 base-path 代理之后于 `ARC1_PUBLIC_URL` 前缀处提供。`/mcp` 上的
  每个 `401` 都带有指向它的 `resource_metadata="…"`。
- 使用 base-path 代理时，还要把主机根路径的 `/.well-known/oauth-protected-resource*` 路径路由到
  ARC-1：SDK 客户端可能会把 well-known 路径插到公共 base path 之前（例如
  `https://gateway.example.com/.well-known/oauth-protected-resource/arc1/mcp`）。如果该路由没有
  到达 ARC-1，网关会在 ARC-1 有机会提供带前缀的文档之前返回自己的 `404`/`502`。
- URL 来自 `ARC1_PUBLIC_URL`（或 CF 路由），绝不来自请求的 `Host` 头。当 ARC-1 位于反向代理
  之后时，请设置 `ARC1_PUBLIC_URL`。
- 只有在你设置了 `SAP_OIDC_SCOPES` 时才会出现 `scopes_supported`。客户端会在你的 IdP 处确切
  请求这些 scope，因此它们必须是**你的 IdP 的** scope 名称 —— ARC-1 无法从 `SAP_OIDC_AUDIENCE` 推导出它们。
- ARC-1 **不**提供 `/.well-known/oauth-authorization-server`：它不是授权服务器。
  客户端从 issuer 读取你自己的 IdP 元数据（Entra 在
  `{issuer}/.well-known/openid-configuration` 处响应）。

### Microsoft Entra ID 注意事项 —— `AADSTS9010010`

一旦存在 protected-resource 元数据，MCP 客户端就会在 `/authorize` 和 `/token` 上发送 [RFC 8707](https://www.rfc-editor.org/rfc/rfc8707.html)
的 `resource` 参数 —— MCP 规范要求这样做。**Entra ID v2.0 不接受
该参数**，并会返回 `AADSTS9010010: The resource parameter provided in the request doesn't match with
the requested scopes`（或 `AADSTS901002: The 'resource' request parameter is not supported`）。已在
真实租户上验证：完全相同的请求去掉 `resource` 后可以成功。

如果你的 Entra 登录以这种方式失败，请关闭发现：

```bash
SAP_OIDC_DISCOVERY=false
```

此后客户端不再发送 `resource` 参数，手动路径重新可用：把客户端直接指向你的 IdP 的
元数据（Claude Code：`authServerMetadataUrl` → `https://login.microsoftonline.com/<tenant-id>/v2.0/.well-known/openid-configuration`）。
没有这种覆盖入口的客户端（Claude Desktop / Claude.ai 连接器、`mcp-remote`）在该
配置下无法连接。忽略未知授权参数的 IdP —— 常见情况 —— 不受影响；保持
默认即可。

#### 如果你现在就需要在 Entra 后面使用 Claude.ai / Claude Desktop 连接器

以 Entra 为后端的连接器还会遇到另一个独立的客户端侧故障 —— 发现和登录都成功，但
授权码从未被兑换
（[anthropics/claude-ai-mcp#506](https://github.com/anthropics/claude-ai-mcp/issues/506)）。该讨论串中报告
并被独立确认的变通方案是 **token-broker 模式**：在你前面运行自己的最小
OAuth 2.1 授权服务器，以机密客户端的方式私下联合到 Entra。该
连接器始终只与你的 AS 通信（静态预注册客户端、无 DCR、`/authorize` + `/token` 位于
主机根路径），因此连接器的 bug 和 Entra 的 `resource`/DCR 限制都不适用。

ARC-1 无需为此做任何改动 —— 它仍然只是一个纯粹的资源服务器，校验你的 broker
所附带的 Entra token。如果走这条路，有两个 ARC-1 特有的注意点：

- **让 broker 拥有发现能力。** 它就是客户端必须被引导到的授权服务器，因此由它提供
  protected-resource 元数据；在 ARC-1 上设置 `SAP_OIDC_DISCOVERY=false`，以免被透传的请求
  用一份指向 Entra 而不是指向它的文档来响应。
- **保留用户身份。** broker 必须通过面向用户的流程获取 Entra token。走
  `client_credentials` 捷径会把每个 MCP 用户都压缩成同一个身份 —— ARC-1 的审计日志、按用户
  scopes 和 Destination principal propagation 都以 token 中的用户为依据，它们全都会退化
  为同一个共享用户。

权衡一下它的代价：这是你要自己构建、运维和保护的一个额外的面向互联网的组件，它持有
你租户的机密客户端凭据。

## 工作原理

1. MCP 客户端不带 token 发送请求
2. ARC-1 返回 `401`，并带有 `WWW-Authenticate: Bearer resource_metadata="..."`
3. 客户端获取 Protected Resource Metadata
4. 客户端发现 IdP 授权服务器
5. 客户端执行 OAuth 2.1 Authorization Code + PKCE 流程
6. 客户端在每次请求上发送 `Authorization: Bearer <jwt>`
7. ARC-1 通过 JWKS 校验 JWT 签名（缓存 1 小时）
8. arc1 检查 issuer、audience、过期时间
9. ARC-1 从配置的 claim 中提取用户名
10. 请求继续处理（SAP 认证仍通过服务账号完成）

## 安全说明

- JWT 签名通过 JWKS 以密码学方式校验
- JWKS 密钥缓存 1 小时（自动刷新）
- Token 必须同时具备正确的 issuer 和 audience（`SAP_OIDC_AUDIENCE` 是必填项）
- ARC-1 永远不会看到用户密码（登录由 IdP 处理）
- 除非你同时配置了 BTP Destination principal propagation / 按用户 destination 交换，否则 SAP 仍使用共享服务账号
- 如果你的环境中 IdP 与 ARC-1 服务器之间存在时钟漂移，请设置 `SAP_OIDC_CLOCK_TOLERANCE`（单位为秒），为 token 的 `exp`/`nbf` 检查留出宽限期

## 参考

- [MCP Specification - Authorization](https://modelcontextprotocol.io/specification/2025-06-18/basic/authorization) — MCP 服务器的 OAuth 2.1 认证，包含 Protected Resource Metadata
- [RFC 9728 - OAuth Protected Resource Metadata](https://datatracker.ietf.org/doc/html/rfc9728) — 授权服务器的自动发现
- [Microsoft Entra ID - App Registrations](https://learn.microsoft.com/en-us/entra/identity-platform/quickstart-register-app) — Microsoft Entra 应用配置
- [AWS Cognito User Pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools.html) — AWS IdP 配置
- [Keycloak - Creating a Realm](https://www.keycloak.org/docs/latest/server_admin/#configuring-realms) — 开源 IdP 配置

## 下一步

→ [Principal Propagation 配置](principal-propagation-setup.md) — 按用户的 SAP 认证
