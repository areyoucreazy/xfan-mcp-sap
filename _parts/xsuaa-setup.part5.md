## 更新 xs-security.json

对于由 MTA 管理的服务，请修改经过评审的源描述符/扩展，并遵循常规的 MTA 部署流程，
使其生效的应用名、角色和配置保持一致。
不要把 MTA 合并后的配置替换成裸的基础文件来图省事。

对于**手动管理**的服务，其所有者可以添加已批准的 redirect URI 或 scope，并应用
对应的描述符：

```bash
# Edit the landscape-specific file used at creation, retaining its callback URLs.
# Then update the service:
cf update-service arc1-xsuaa -c xs-security.landscape.json
```

现有绑定和服务密钥会继承 `oauth2-configuration` 的变化 —— 无需重新绑定。

2026 年 9 月之前拍摄的 `xs-security.json` 副本可能仍列有 `cursor://` 和 `vscode://`
redirect URI。请在 `cf update-service` 之前移除它们；否则 XSUAA 会拒绝整个更新
（参见[故障排除](#malformed-redirect-uris-detected)）。

### 自定义公开 URL

如果 `ARC1_PUBLIC_URL=https://gateway.example.com/arc1`，请把这个资源覆盖合并到
设置该属性的同一个 landscape 扩展中。路径前缀是这两个 URL 的一部分：

```yaml
resources:
  - name: arc1-xsuaa
    parameters:
      config:
        oauth2-configuration:
          redirect-uris:
            - https://gateway.example.com/arc1/oauth/callback
            - https://gateway.example.com/arc1/oauth/logged-out
```

把这个块合并进你现有的 `resources:` 条目；不要替换掉扩展的其余部分。
扩展映射是递归合并的，而 `redirect-uris` 会整体替换该列表。`mta.yaml` 中的授权与
token 生命周期仍然生效；请保留任何有意为之的客户覆盖。
标准 UI 部署辅助命令会添加 AppRouter 回调并保留这个列表。如果
AppRouter 本身使用外部网关，还要加上它精确的公开 `/login/callback`。

普通的后端 `host:`/`domain:` 覆盖不需要额外修改回调。对于使用
显式 `routes:` 的后端，请把 `ARC1_PUBLIC_URL` 设为用户连接所用的路由，并使用上面
那份精确的回调列表：MTA 的 `${default-url}` 不会跟随显式路由列表。

### 升级现有部署

对于把 `@arc-mcp/xsuaa-auth` 升级到 **1.2.1 或更高版本**的构建，还要遵循
[refresh-token 迁移](updating.md#xsuaa-auth-121-refresh-token-migration)：在恢复 OAuth 流量之前
升级所有实例，并让用户完成一次全新登录。

标准 MCP 客户端保留其服务器 URL 和注册。没有新的环境变量、
服务、重新绑定或角色分配。像任何重新部署一样，请保留
[稳定的 DCR 签名密钥](#stable-dcr-signing-key-recommended)。回调策略的兼容性变化在于：使用共享 XSUAA
客户端 ID 的客户端不能再重定向到任意的 SAP CF/BAS 主机；请改用该客户端的 DCR 模式。

部署前，逐条检查适用于你安装情况的每一行：

| 现有配置 | 升级操作 |
|---|---|
| 仓库中的 MTA、普通 CF 后端路由、无浏览器 UI | 用你现有的 landscape 扩展部署更新后的 MTAR。无需修改回调。 |
| 可选的浏览器 UI，且扩展中没有显式路由 | 部署前先[固定当前 UI 路由](#keep-an-existing-ui-url)，以保持书签可用。 |
| UI 使用显式 `host`/`domain`、`hosts`/`domains` 或 `routes` | 保留这些设置，并使用下面的 UI 部署命令；该辅助命令会注册匹配的 UI 回调。 |
| 网关、后端 `routes` 或自定义 `ARC1_PUBLIC_URL` | 保留公开 URL，并按[自定义公开 URL](#custom-public-url)添加其精确回调。 |
| 已有的 `redirect-uris` 覆盖 | 把共享域通配符替换为精确的 ARC-1 回调和登出 URL。保留任何必需的 AppRouter 回调。该覆盖优先于新的默认值。 |
| 手动管理的 XSUAA | 其所有者按[上文](#updating-xs-securityjson)所述更新 landscape JSON，保留其应用名、scope、授权和生命周期，然后部署更新后的 ARC-1 应用。 |
| 不使用 XSUAA 认证 | 无需迁移回调。 |

对于由 MTA 管理的安装，请使用更新后的描述符和你现有的扩展，遵循
[常规更新流程](updating.md#updating-on-btp)。XSUAA 和应用都要更新：只 push 或 restage
应用会留下旧的 XSUAA 策略。对于可选的 UI，用 `npm run btp:build-ui-ext` 构建，按部署操作手册
检查产物，然后运行 `npm run btp:deploy-ui-ext`。该命令根据你的
`mta-overrides.mtaext` 生成 `mta-ui-deploy.mtaext`；请编辑源扩展，因为生成的文件会被覆盖。

部署后，验证一次全新的 MCP 登录、一次安全读取和登出。如果使用 UI，也要在其现有 URL
验证一次全新登录。如果 XSUAA 报告 redirect 无效，把被拒绝的 URL 与精确的注册列表
对比并修正该 URL；不要恢复共享域通配符。

**蓝绿部署：** `${default-url}` 在测试期间可能指向临时空闲路由。
保持稳定的公开 `ARC1_PUBLIC_URL` 并显式注册其精确回调。如果你还要
在空闲 URL 上测试 OAuth，请在测试期间注册那些精确的临时回调，测试
结束后移除它们。完成切换前请同时检查测试路由和生产路由。

#### 保持现有 UI URL

升级**之前**先读取当前路由：

```bash
cf app arc1-ui-router
```

把它合并进 `mta-overrides.mtaext` 中现有的 `arc1-ui-router` 模块。例如，若
显示的路由为 `old-ui.cfapps.eu10.hana.ondemand.com`：

```yaml
modules:
  - name: arc1-ui-router
    parameters:
      host: old-ui
      domain: cfapps.eu10.hana.ondemand.com
```

请使用你自己空间中的实际路由；不要照抄示例主机名。如果你已经使用
`routes:` 或复数形式的 `hosts:`/`domains:`，请保留它们，而不是新增一个冲突的单数 host。
UI 辅助命令会保留这些设置并注册匹配的 `/login/callback` URL。显式
路由必须使用真实主机名，而不是模块本地的 `${default-url}`/`${default-uri}` 占位符。

没有路由覆盖时，本次升级后可选的 UI 会在 CF 域名下使用 `arc1-ui-${space-guid}`。
这会改变旧的默认 UI URL；固定当前路由即可避免这一变化。MCP
后端 URL 不受影响。

## 从另一个 BTP 应用调用 ARC-1

上面的设置覆盖的是**在 MCP 客户端前的人类用户**（Claude、Cursor、Eclipse）通过
浏览器登录的场景。另一种情况是另一个 BTP 应用 —— 一个 AI 助手后端、一个 CAP 服务、
一个 Fiori 应用 —— 其用户已经通过 XSUAA 登录，并且希望**以他们的身份**调用 ARC-1，
而无需让他们再走一次 OAuth 登录。

这就是 `jwt-bearer` token 交换：调用方用它用户的 JWT 换出一个受众为 ARC-1 的 token。
`xs-security.json` 开启它：

```json
{
  "oauth2-configuration": {
    "grant-types": ["authorization_code", "refresh_token", "urn:ietf:params:oauth:grant-type:jwt-bearer"]
  }
}
```

这只是描述符的相关片段，不能替代它的其他设置。

**交换是针对 ARC-1 自己的 OAuth 客户端进行的**，因此这个授权项属于 ARC-1 的描述符 ——
而不是调用方的。请在 ARC-1 的 XSUAA 实例上创建服务密钥，并把其凭据交给
使用方：

```bash
cf create-service-key arc1-xsuaa consumer-key
cf service-key arc1-xsuaa consumer-key       # → clientid, clientsecret, url
```

**每个使用方使用单独的密钥。** 在默认的 `binding-secret` 凭据类型下，每个密钥
都携带自己的 secret，与运行中应用的绑定不同 —— 因此某个使用方的密钥可以单独轮换
或吊销而不影响 ARC-1 本身，并且它绝不会暴露应用自己的凭据（除非你设置了
`ARC1_DCR_SIGNING_SECRET`，否则这些凭据还用于签署 DCR `client_id` —— 参见
[稳定的 DCR 签名密钥](#stable-dcr-signing-key-recommended)）。

然后你既可以让 Destination 服务来做（无需代码 —— 推荐）：

| Destination 属性 | 值 |
|---|---|
| `Authentication` | `OAuth2JWTBearer` |
| `URL` | `https://<arc1-host>/mcp` |
| `tokenServiceURL` | `<服务密钥中的 url>/oauth/token` |
| `clientId` / `clientSecret` | 来自服务密钥 |

…也可以自己发起 POST 交换：

```http
POST <xsuaa-url>/oauth/token
Authorization: Basic <arc1-clientid>:<arc1-clientsecret>
Content-Type: application/x-www-form-urlencoded

grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer&assertion=<the user's JWT>
```

返回的 token 受众为 `arc1-mcp!t…`，并且只携带**该用户的 ARC-1
角色集合所授予的 scope**（步骤 3）—— 交换传递的是身份，绝不扩大授权。
在 `/mcp` 上以 `Authorization: Bearer …` 提交它。

x509 同样可用：用 `-c '{"credential-type":"x509"}'` 创建密钥，并通过 mTLS 针对
`certurl` 主机进行交换。`xs-security.json` 中无需声明 `credential-types`。

SAP 自己的这套流程指南 —— 结构相同，只是 ARC-1 被换成了一个通用的 "Business Logic Application" ——
见 [How grant-types keep your application secure, Exercise 3](https://community.sap.com/t5/technology-blog-posts-by-sap/how-grant-types-keep-your-application-secure-exercise-3/ba-p/13525513)。
请注意，`grant-types` 本身并未出现在 SAP 记录的 `oauth2-configuration` 属性表中；
它是真实存在且被 broker 认可的，只是没有文档。

!!! warning "这不会带来什么"
    - **没有无头技术用户。** `client_credentials` 是被刻意排除在白名单之外的 ——
      没有办法签发出背后没有人的 ARC-1 token。
    - **仅限同一个子账户。** 另一个子账户中的调用方会失败并收到
      `Unable to map issuer`（[#434](https://github.com/arc-mcp/arc-1/issues/434)）—— 该 issuer 在那里不受信任。
    - **用户仍需要角色集合。** 为没有任何 ARC-1 集合的用户交换得到的 token
      能通过认证，但没有任何授权。

## 配置参考

| 变量 | 说明 | 默认值 |
|----------|-------------|---------|
| `SAP_XSUAA_AUTH` | 启用 XSUAA OAuth 代理 | `false` |

服务绑定后，XSUAA 凭据会自动从 `VCAP_SERVICES` 加载。无需手动配置凭据。

## 认证共存是如何工作的

启用 XSUAA 认证后，链式 token 校验器会依次尝试三种方式：

1. **XSUAA JWT** —— 由 `@sap/xssec` 针对 XSUAA JWKS 校验（离线，带缓存）
2. **通用 OIDC JWT** —— 由 `jose` 针对 OIDC issuer JWKS 校验（如果设置了 `SAP_OIDC_ISSUER`）
3. **API Key** —— 与 `ARC1_API_KEYS` 条目做简单的字符串匹配

第一个校验成功的方法胜出。这意味着：
- MCP 原生客户端（Claude Desktop、Cursor、MCP Inspector）通过自动发现使用 XSUAA OAuth
- Copilot Studio 通过 Manual 模式使用 XSUAA OAuth（如果单独配置了通用 OIDC，例如 Entra ID，则使用通用 OIDC）
- API key 认证继续可用，用于测试和 Joule Studio
