### 我该改哪个回调列表？

| 情形 | 处理方式 |
|---|---|
| 标准 MTA 部署或可选的浏览器 UI | 无需新增回调设置：部署会注册 ARC-1/AppRouter 的回调。已有安装：请先查看[升级对照表](#upgrading-an-existing-deployment)。 |
| 使用动态客户端注册（DCR）的新 MCP 客户端，包括 BAS workspace | 使用服务器 URL 连接。客户端会自动注册其确切的回调；当配置了 DCR 白名单时，它注册的每个回调都必须被允许。 |
| 受支持的手动客户端，例如 Copilot Studio | 遵循上面的客户端设置；其回调会被 ARC-1 接受。 |
| 配置为使用共享 XSUAA client ID 的其他客户端 | 优先使用它的 DCR 模式。修改 XSUAA 无法把它加入 ARC-1 内置的手动客户端策略。 |
| 外部网关/自定义 `ARC1_PUBLIC_URL` 或手工管理的部署 | 在部署自有的 XSUAA 配置中注册 ARC-1 确切的公开回调和登出 URL。 |

XSUAA 会校验第一次重定向到 ARC-1。ARC-1 会单独校验第二次重定向到
MCP 客户端：已知的手动回调使用内置策略；DCR 回调必须与其
注册内容完全一致。两层都不需要共享的 SAP 域名通配符。

## 客户端批准

自 ARC-1 1.8.0 起，每个新的 XSUAA 授权流程都会要求你先批准该 MCP
应用，然后才继续进入 SAP 登录。ARC-1 通过
`@arc-mcp/xsuaa-auth` 提供这个页面；它与 BTP/XSUAA 登录页是分开的。现有的
SSO 会话可以跳过登录提示，但无法跳过客户端批准。

### 需要检查什么

1. 从你打算使用的 MCP 应用（例如 VS Code）发起连接。
   检查浏览器中的地址是否为你组织预期的 ARC-1 地址。
2. 审阅应用名称、请求的权限以及完整的返回地址。
   ARC-1 并不校验名称。DCR 客户端提供自己的名称；手动模式的客户端
   （例如 Copilot Studio）可能显示一个通用名称（当前为 `MCP XSUAA Default Client`）。
   请检查客户端配置的返回地址；一个熟悉的名字并不能证明身份。
3. 只对你自己发起且信任的连接选择 **Approve and continue**。
   在同一个浏览器中完成身份提供方的登录，然后返回客户端。
   对于意外的请求，请选择 **Deny** 取消。

返回地址属于 MCP 客户端。桌面客户端可能使用 `localhost`、
`127.0.0.1`、`[::1]` 或类似 `vscode://` 的应用协议；托管客户端使用
HTTPS 回调。本地地址能解释浏览器返回到哪里，但并
不能证明是哪个应用接收它。请检查完整的地址，而不只是
高亮的主机名；不要仅凭应用名称来判断。

请求的 scope 名称描述的是客户端的请求，而不是一次新的 BTP 角色分配。
参见 [ARC-1 scope 与角色模板](authorization.md#btp-xsuaa-role-templates)。
如果客户端省略了 scope，访问权限可能包含为该 ARC-1 服务器分配给你的
账户的所有权限。批准不会提高服务器的安全上限、
不会授予 SAP 授权，也不会绕过针对 Destination 的限制。

### 什么时候会再次出现批准

批准是针对**每次新的浏览器授权流程**的，而不是针对每次工具调用或 SAP
Destination。正常的 refresh token 交换以及使用有效
令牌的传输重连都不会显示它。如果 VS Code 保留了可用的凭据，仅重启 VS Code
并不需要重新批准；但客户端仍可能选择开启新的流程。

当客户端开始新的授权流程时，你会再次看到批准，例如
登出之后、清除已保存的凭据之后、refresh token 过期或被吊销之后，
或重新配置连接之后。没有固定的每周或每月间隔：
它取决于客户端行为和你的 XSUAA 令牌策略。

这既适用于一个 ARC-1 应用服务一个 Destination 的情形，也适用于一个应用服务
多个 Destination 的情形。用现有有效令牌选择另一个目标本身
不会启动授权。单独配置的 MCP 连接可以各自
独立授权。多个 Cloud Foundry 实例在使用
相同公开 URL 和签名配置时共享这一行为。

没有受支持的开关可以抑制批准或永久记住它。
`ARC1_OAUTH_DCR_ENABLED=false` 会停止新的注册；已有客户端和手动客户端
仍然需要批准。**Deny** 只取消当前请求，不会吊销
此前签发的令牌。

### 请求过期与故障排查

批准请求在十分钟后过期。如果它过期或无效，请从 MCP 客户端重新发起
连接，并在同一个浏览器中完成流程。
不要反复提交旧的批准页面。

如果问题仍然存在，管理员应检查规范的公开 URL、
对 `Origin`、`Cookie` 和 `Set-Cookie` 的代理处理，以及该页面的 referrer 策略。
参见下面的[代理与扩缩容要求](#stateless-dcr)。不要移除
批准步骤，也不要为了绕开部署问题而放宽浏览器绑定。

视觉布局取决于随附的 `@arc-mcp/xsuaa-auth` 版本；本流程
说明同样适用于 ARC-1 1.8.0 中随附的最初批准页面。

## 无状态 DCR

ARC-1 以**无状态**设计实现 RFC 7591 动态客户端注册（DCR）：每个签发的 `client_id` 都是一个 HMAC 签名的令牌，自带其注册载荷（重定向 URI、授权类型等）。签名密钥派生自 XSUAA `clientsecret`，因此任何拥有相同服务绑定的进程都能校验任何曾经签发的 `client_id` —— **无需共享存储或持久状态**。

这意味着：

- DCR 注册能在 `cf restart`、`cf push`、`cf restage`、cell 疏散、OOM 自动恢复以及多实例横向扩展之后继续有效 —— 这些都不会让缓存的 `client_id` 失效。
- 每个新的授权流程都要求先做[客户端批准](#client-approval)，然后才能进行 XSUAA 登录，包括已有的 SSO 会话。refresh token 交换不会重复这一过程。
- 批准和回调使用彼此独立的、仅限主机名的 HttpOnly Cookie，有效期为十分钟。反向代理必须保留 `Origin` 和 `Cookie` 头，并把 `ARC1_PUBLIC_URL` 设为正确的公开 HTTPS origin 和路径前缀。仅在回环开发场景下支持 HTTP。
- 在 Cloud Foundry 之外，非回环的 HTTP 绑定地址是不够的：请把 `ARC1_PUBLIC_URL` 设为规范的 HTTPS URL。所有客户端都必须使用同一个 origin；其他路由可能会丢失批准 Cookie。代理必须保留 `Set-Cookie`，并且不得替换批准页面的 `Referrer-Policy: origin`。
- 进行 HTTP 开发时，请把 `localhost` 或 `127.0.0.1` 用作公开 issuer 主机。当前测试过的 MCP SDK 会拒绝 IPv6 HTTP issuer；IPv6 的客户端回调 URL 仍然受支持。
- 设置 `ARC1_OAUTH_DCR_REDIRECT_URI_PATTERNS` 可限制动态客户端允许注册哪些返回地址，例如限制为 VS Code（`https://vscode.dev/redirect`、`https://insiders.vscode.dev/redirect`、`http://127.0.0.1/**`、`http://127.0.0.1:*/**`）或由目标客户端拥有的确切 BAS workspace 回调 URL。不要使用共享的 SAP 平台通配符：它们会接纳其他租户。注册中的每个 URI 都必须匹配，且该设置不会改变手动的 XSUAA 客户端策略。其他注册会得到 `400 invalid_client_metadata`，而已有的 client ID 会失去列表之外的返回地址。路径和查询是大小写敏感的。请在每个实例上设置同样的策略。显式为空的设置会拒绝所有 DCR 重定向；移除它即可恢复默认值。白名单绝不会跳过客户端批准，也不会吊销已有的访问或刷新令牌。部署模板中为空的值会拒绝所有 DCR 重定向。放宽策略会恢复此前被过滤掉的返回地址；这不是永久吊销。较旧的 ARC-1 版本会忽略该设置，因此回滚可以移除这一限制。
- 设置 `ARC1_OAUTH_DCR_ENABLED=false` 可停止新的注册并去掉注册发现端点。已有的注册 ID 和手动的 XSUAA 客户端在经过批准后仍可使用。
- 在恢复登录之前升级每个实例。进行中的登录必须重新开始；旧的未绑定状态和裸的上游授权码会被拒绝。升级不会让已有的 client ID 和令牌失效。如果怀疑存在泄露，请使用有据可查的 XSUAA 事件响应控制手段并独立验证失效情况；仅轮换 DCR 签名密钥不会吊销上游令牌。
- 一次完成的批准会使用两次 `/authorize` 请求（页面和表单提交），两者都计入现有的按 IP 限制。确定限额时请考虑共享 IP 的流量。
- 默认有效期是 **`0` —— 永不过期**。在任何 TTL 下都没有按客户端吊销的机制（`client_id` 是无状态的 HMAC 令牌，不是存储行），因此有限的 TTL 只会造成周期性的 `invalid_client` 重新认证中断 —— 而且某些 MCP 客户端（Eclipse Copilot、Copilot CLI）无法自行从中恢复。可通过 `--oauth-dcr-ttl-seconds` / `ARC1_OAUTH_DCR_TTL_SECONDS` 配置；设置正值即可选择启用过期（会被限制在 `[60s, 90d]` 区间内）。吊销是全局性的，通过轮换签名密钥实现（见下文）。
- 有意不支持按客户端吊销。强制吊销要通过完整的密钥轮换实现（见下文）—— 请轮换 DCR 签名密钥（`ARC1_DCR_SIGNING_SECRET`）或重新绑定 XSUAA 服务。（更深一层的 `KDF_LABEL` 递增，`arc1-dcr/v1` → `v2`，同样会吊销一切，但它现在位于 `@arc-mcp/xsuaa-auth` 包中，而不是本仓库。）
- `/register`、`/authorize`、`/token`、`/revoke` 默认按 IP 限流（`ARC1_AUTH_RATE_LIMIT=20`/分钟/IP）。这消除了 CodeQL 告警 `js/missing-rate-limiting`。可通过该环境变量调整，或在已有上游代理提供限流时用 `=0` 关闭。参见[限流指南](rate-limiting.md)。

### 稳定的 DCR 签名密钥（推荐）

默认情况下，DCR 签名密钥派生自 XSUAA `clientsecret`。这很方便（无需管理密钥），但有一个微妙的副作用：**对 MTA 执行 `cf deploy` 会重建 XSUAA 服务绑定，从而轮换 `clientsecret`，因此让每个缓存的 `client_id` 失效**。用户会在每次重新部署后看到 `invalid_client`，并且必须重新注册他们的 MCP 客户端。

要把这两者解耦并在重新部署后继续可用，请设置一个专用的签名密钥：

```bash
SECRET=$(openssl rand -base64 48)
cf set-env arc1-mcp-server ARC1_DCR_SIGNING_SECRET "$SECRET"
cf restage arc1-mcp-server
```

如果设置了 `ARC1_DCR_SIGNING_SECRET` 却没有设置 `SAP_XSUAA_AUTH=true`，ARC-1 会向 stderr 输出一条 `[warn]` —— 该密钥只被 XSUAA OAuth 代理路径使用，因此这能把一种「密钥本会被闲置」的误配置暴露出来。

属性：
- `cf set-env` 设置的环境变量能在 `cf deploy` 之后保留（CF 不会重置它们，MTA 只会触碰 `mta.yaml` properties 中声明的环境变量）
- 重新设置该值（用新密钥执行 `cf set-env` 并 `cf restage`）是显式的吊销开关 —— 它会让旧密钥下签发的每个 `client_id` 失效
- 未设置时回退到 XSUAA `clientsecret`，保留 legacy 行为
- 为空或仅含空白字符的值按未设置处理（并给出 `[warn]`），因此配置错误的环境变量不会导致启动崩溃
- 短于 16 字节（128 位）的签名密钥会在启动时触发软警告；请用 `openssl rand -base64 48` 生成推荐的 ≥32 字节密钥

ARC-1 在启动 INFO 行中把生效的签名来源记录为 `dcrSigningSource: 'override' | 'xsuaa'` 以便观测 —— `'override'` 表示正在使用专用的 `ARC1_DCR_SIGNING_SECRET`，`'xsuaa'` 表示使用 legacy 的 `clientsecret` 回退。

**为什么这是最佳实践。** 通过 [RFC 7591 动态客户端注册](https://www.rfc-editor.org/rfc/rfc7591)签发的 `client_id`，其持久性完全取决于签名它的密钥 —— 在 ARC-1 的无状态设计中，签名密钥*就是*注册存储。把该密钥绑定到一个在部署时轮换的凭据（XSUAA `clientsecret`）会让每次重新部署都变成一次非预期的密钥轮换 —— 这正是 web 框架在其会话签名密钥（Django 的 `SECRET_KEY`、Rails 的 `secret_key_base`）每次发布都被重新生成时遇到的同一种失效模式：此前所有已签名的产物会悄无声息地全部失效。修复办法对于任何签名密钥都是标准做法 —— 把它从部署产物中外置，并在各版本之间保持稳定（[12-Factor Config](https://12factor.net/config)），只在你有意要轮换时才轮换（[OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)）。

