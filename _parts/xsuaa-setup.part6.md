## 故障排除

### "AADSTS50011: Redirect URI mismatch"
先确定报告不匹配的 issuer。`AADSTS50011` 是 Microsoft Entra 的错误：IAM
所有者必须把错误中的 redirect URI 和应用 ID 与预期的 Entra 注册
做对比（[Microsoft 故障排除](https://learn.microsoft.com/en-us/troubleshoot/entra/entra-id/app-integration/error-code-aadsts50011-redirect-uri-mismatch)）。
修改 ARC-1 的 XSUAA 白名单无法修复那个上游注册。

如果是由 XSUAA 报告的不匹配，请把 ARC-1 的公开 `/oauth/callback` 与
生效的服务配置做对比，并按
[更新 xs-security.json](#updating-xs-securityjson)处理 MTA 或手动生命周期。不要
另加一个区域的通配符，也不要把裸的基础文件套用到由 MTA 管理的实例上来图省事。

如果 ARC-1 在 XSUAA 登录页之前就拒绝 `redirect_uri`，请检查客户端用的是
它 DCR 签发的 ID 还是共享的手动 ID。DCR 客户端必须发送精确注册的回调；
未注册的手动回调应改用 DCR。修改 XSUAA 配置无法修复这项检查。

### "Malformed redirect URIs detected"
对 XSUAA 实例执行 `cf create-service` 或 `cf update-service` 时失败，报错
`Error parsing xs-security.json data: Malformed redirect URIs detected. The following URIs are invalid: [cursor://…, vscode://…]`，
实例也没有被创建或更新。XSUAA 拒绝在
`oauth2-configuration.redirect-uris` 中使用 IDE 深链协议；仍然带有这些项的描述符会被整体拒绝。

对于由 MTA 管理的服务，用修正后的描述符重新构建并部署。对于手动管理的
服务，从其完整的 landscape 描述符中移除这些条目并重试创建/更新。
保留其现有的应用名、scope 和其他 OAuth 设置；不要用未经修改的
仓库模板替换它。ARC-1 把
OAuth 返回路由到它自己的 `/oauth/callback`，因此 XSUAA 只会看到那个 URL。客户端的真实
redirect URI，包括 Cursor 和 VS Code 的深链，是由 ARC-1 的运行时策略
通过 `@arc-mcp/xsuaa-auth` 校验的，而不是由 XSUAA 校验。

### "Token has no expiration time"
API key token 现在包含一个合成的过期时间（1 年）。如果你看到此错误，请确认运行的是最新版本的 ARC-1。

### "XSUAA credentials not found"
确认 `cf target`，并用 `cf services` 检查预期的绑定。对于由 MTA 管理的资源，
请与其所有者一起审查部署操作和描述符。[手动绑定](#step-2-bind-service-and-configure)
只适用于手动管理的应用；不要为了消除这个错误而挂上一个名字相近的 XSUAA 实例。

### "Insufficient scope" / "invalid_scope"
`invalid_scope` 本身不是诊断结论。对于未知或格式错误的 scope，以及超出授权的
scope，OAuth 都允许返回它（[RFC 6749](https://www.rfc-editor.org/rfc/rfc6749#section-4.1.2.1)）。
在改动角色或清除状态之前，请阅读确切的错误描述、所选端点和预期的应用身份。
不要分享完整的回调 URL、token 或绑定凭据。

| 证据 | 责任方与下一步检查 |
|---|---|
| scope 名被报告为无效/未知，例如带应用限定的 `user_attributes` | 应用/部署所有者：对比请求、端点元数据和生效的 XSUAA 描述符。修正不受支持的 scope/名称限定。不要凭空发明一个应用 scope，也不要授予 Admin 来压掉这个错误。 |
| 用户未被允许任何所请求的 scope | IAM 所有者：检查所需集合是否分配给了正确的应用身份，并包含绑定应用标识符对应的角色。仅做分配并不能证明这些角色存在。 |
| 集合存在但没有角色，或引用了旧的应用标识符 | IAM 和部署所有者：检查当前的角色模板和集合内容；使用下面所有者安全的修复方式。 |
| 邮箱已分配，但登录使用的是另一个 IdP 来源 | IAM 所有者：使用 [IdP 来源检查和 `--of-idp` 示例](authorization.md#i-have-two-marianexamplecom-users-in-btp-and-only-one-shows-the-role-i-changed)匹配应用登录身份。平台 CLI/cockpit 访问并不代表应用访问权限。 |
| 已确认当前角色/来源正确，但浏览器会话早于该变更 | 用户：如果失败页面提供 **Refresh access**，请使用它并重新开始 MCP 登录；否则按下面的恢复流程操作。 |
| 登录成功但仍保留旧的权限/工具 | 用户：使用登出/重新登录和下面的恢复流程，然后验证由此获得的访问权限并重新加载工具。重新连接或 token 刷新可能保留旧的授权。 |

回调很快或根本没有登录表单**并不能证明**权限已过期：SSO 也可能在没有交互表单的情况下
返回当前的授权失败。请保留清理过的错误码和请求关联信息交给责任方，而不是凭响应时间下结论。

#### 在已确认分配后刷新访问权限

管理员分配了角色集合之后，浏览器仍可能持有较旧的 XSUAA SSO
会话。在针对回环 MCP 回调的、符合条件的 `invalid_scope` 失败页面上，ARC-1 会提供
**Role assigned? Refresh access**。请在确认分配之后使用它，等待出现 **Access refreshed**，
然后回到 MCP 客户端重试登录。托管回调，或带有过期目标授权的成功登录，可能不会显示任何操作。
可能需要一次新的 IdP 登录；这无法修复未知的 scope 名。

该操作会调用 XSUAA 记录的 `/logout.do` 端点，使用 ARC-1 绑定的 `client_id` 和
一个固定的、在白名单内的 ARC-1 返回 URL。回调查询参数绝不用于选择登出主机或
重定向。MTA 在 ARC-1 的路由上注册 `/oauth/logged-out`。对于自定义域名或路径前缀，
请按[自定义公开 URL](#custom-public-url)所述包含那个公开 URL。

该操作会结束 XSUAA 浏览器 SSO 会话；它不会吊销已签发的 access token，也
不一定让你退出上游 IdP。如果 MCP 客户端保留了旧 token，请使用它的重新认证流程，
然后刷新其工具目录。当没有可用操作时，可用全新的隐私浏览器会话做对比，
或向部署所有者索取由绑定的 XSUAA 来源/客户端 ID 和精确的白名单内 ARC-1 `/oauth/logged-out` 返回 URL
拼出的登出链接。仅有这个返回页面并不是登出端点。仅在确有必要时，清除已确认的 XSUAA
域名的站点数据 —— 而不是清除所有浏览器 cookie。请在本地从预期的绑定中读取该域名，
不要把它的凭据复制进支持请求。

不要使用裸的 `<xsuaa-url>/logout` 或 `/logout.do` URL。XSUAA 要求提供应用客户端和白名单内的返回 URL，才能可靠地完成应用登出。

请验证由此获得的权限；新签发的 token 仍可能带有过期授权。对于经过过滤的
目标访问，请使用[角色变更与吊销检查](multi-target-administration.md#role-changes-and-revocation)，
包括随包提供的 access/refresh 生命周期以及客户的事件处理流程。

#### 与所有者一起修复缺失或过期的集合角色

在 **Security → Role Collections → 目标集合 → Roles** 中，把角色模板
和应用标识符与当前绑定的 XSUAA 应用做对比。例如，一个 Viewer
集合需要来自该应用的 `MCPViewer`，而不是一个名字相近的旧实例。角色和
集合是不同的对象；仅在 **Roles** 下存在模板不足以作为证据。

服务替换可能留下过期的引用。修复前，请记录集合的角色、
用户/组分配、IdP 映射和生命周期所有者。请由该所有者通过已批准的 MTA/IAM 流程
对齐当前角色，并验证一次全新的用户授权。不要把删除/重建集合或 XSUAA 当作通用的
登录修复手段：那会影响其他用户，并可能丢失分配或映射。仅重新部署并不能证明现有集合已被修复。
对于已确认的孤儿集合这种特殊情况，经所有者批准后替换，请参见
[角色与用户管理](btp-administration.md#role-and-user-administration)。

### "Invalid client_id"（Copilot Studio）
只要签名密钥保持稳定，DCR 注册就是无状态的，能在普通重启、push、restage 和横向扩容中存活。
请检查启动时的 `dcrSigningSource`，恢复预期的
`ARC1_DCR_SIGNING_SECRET`，或在有意进行密钥/绑定轮换后重新注册客户端。
手动 OAuth 仍是 Copilot Studio 更可预期的路径，因为它避免了动态
注册往返，而不是因为 ARC-1 把注册存在内存里。
