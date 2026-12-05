## 配方

### 1. 只读和搜索

什么都不用设置。这就是默认状态。

### 2. 只读，带表预览和 SQL

```bash
SAP_ALLOW_DATA_PREVIEW=true
SAP_ALLOW_FREE_SQL=true
# Optional defense in depth; exact names, no wildcards:
SAP_BLOCKED_DATA_SOURCES=USR02,PA0002
```

在 HTTP 认证模式下，用户仍然需要 `data` / `sql` scope。

### 3. 沙箱上的本地开发人员

```bash
SAP_ALLOW_WRITES=true
SAP_ALLOWED_PACKAGES='$TMP,Z*'
```

仅在需要时添加：

```bash
SAP_ALLOW_TRANSPORT_WRITES=true
SAP_ALLOW_GIT_WRITES=true
SAP_ALLOW_DATA_PREVIEW=true
SAP_ALLOW_FREE_SQL=true
```

### 4. 带 API key 的团队服务器

```bash
SAP_TRANSPORT=http-streamable
SAP_ALLOW_WRITES=true
SAP_ALLOWED_PACKAGES='$TMP,Z*'
ARC1_API_KEYS='viewer-key:viewer,dev-key:developer,admin-key:admin'
```

只读用户用 `viewer`，`$TMP` 沙箱写入用 `developer`，`admin` 只给可信的操作人员。如果 `admin-key` 应当只写入 Z 包，请用 `SAP_ALLOWED_PACKAGES='Z*,$TMP'` 把服务器上限收窄。

### 5. 带按用户身份的 BTP/XSUAA

```bash
SAP_XSUAA_AUTH=true
SAP_PP_ENABLED=true
SAP_PP_STRICT=true
SAP_ALLOW_WRITES=true
SAP_ALLOW_TRANSPORT_WRITES=true
SAP_ALLOWED_PACKAGES='Z*,$TMP'
```

然后在 BTP Cockpit 中分配角色集合。服务器决定实例能做什么；XSUAA 决定哪个用户能做。

---

## 常见错误配置

| 现象 | 原因 | 修复 |
| ------- | --- | --- |
| 用户拥有 `write`，但写入因 `allowWrites=false` 失败 | 服务器上限仍未打开 | 设置 `SAP_ALLOW_WRITES=true` |
| 用户拥有 `transports`，但创建传输失败 | 变更操作还需要 `write`，且服务器需要两个写标志 | 授予 `write` + `transports`；设置 `SAP_ALLOW_WRITES=true` 和 `SAP_ALLOW_TRANSPORT_WRITES=true` |
| `SAP_ALLOW_TRANSPORT_WRITES=true`，但创建传输仍失败 | `SAP_ALLOW_WRITES=false` 仍会阻止所有变更 | 两个标志都设置 |
| `developer` API key 无法写入 `Z*` | 开发人员 API key 配置文件被限定在 `$TMP` | 改用 `$TMP`、使用受限的 `admin` key，或改用 XSUAA/OIDC |
| 你想让某个 API key 写入 `Z*` 但不具备完整 admin 权限 | API key 配置文件是固定的；不支持按 key 的自定义包上限 | 在配置得很窄的服务器上使用 `admin` key，或改用 XSUAA/OIDC |
| 设置 `SAP_ALLOW_FREE_SQL=true` 后 SQL 仍被阻止 | 用户缺少 `sql` scope | 授予 `sql`，或使用 `viewer-sql` / `developer-sql` |
| 设置 `SAP_ALLOW_DATA_PREVIEW=true` 后表预览仍被阻止 | 用户缺少 `data` scope | 授予 `data`；`sql` 也隐含 `data` |
| 包白名单对读取似乎无效 | ARC-1 的包白名单只对写操作生效 | 在 SAP 角色中实施读取限制 |
| `DATA_SOURCE_BLOCKED` | 直接或间接引用的表/CDS 别名匹配了实验性列表 | 改用允许的数据源，或仅在安全评审之后移除确切条目 |
| `DATA_SQL_UNSUPPORTED` / `DATA_LINEAGE_UNRESOLVED` | 严格 SQL 或实时血缘分析无法证明请求是安全的 | 改用一个受支持的静态数据源/`TABLE_QUERY`；查看报告的原因和依赖路径 |
| 动作在工具列表中消失了 | 用户 scope、服务器标志、后端特性或 `SAP_DENY_ACTIONS` 把它裁掉了 | 运行 `arc1 config show` 并检查启动时的特性日志 |

---

## 故障排查：是哪一层拦住了我？

| 错误片段 | 层级 | 该改什么 |
| -------------- | ----- | -------------- |
| `Insufficient scope: 'write' required` | 用户权限 | 授予 `write` scope / 配置文件 / 角色集合 |
| `Insufficient scope: 'data' required` | 用户权限 | 授予 `data` scope 或 `viewer-data` 配置文件 |
| `Insufficient scope: 'sql' required` | 用户权限 | 授予 `sql` scope 或 `viewer-sql` / `developer-sql` 配置文件 |
| `Insufficient scope: 'transports' required` | 用户权限 | 授予带 `transports` 的角色/配置文件 |
| `Insufficient scope: 'git' required` | 用户权限 | 授予带 `git` 的角色/配置文件 |
| `allowWrites=false blocks mutations` | 服务器上限 | 设置 `SAP_ALLOW_WRITES=true` |
| `allowTransportWrites=false` | 服务器上限 | 设置 `SAP_ALLOW_TRANSPORT_WRITES=true` 和 `SAP_ALLOW_WRITES=true` |
| `allowGitWrites=false` | 服务器上限 | 设置 `SAP_ALLOW_GIT_WRITES=true` 和 `SAP_ALLOW_WRITES=true` |
| `allowDataPreview=false` | 服务器上限 | 设置 `SAP_ALLOW_DATA_PREVIEW=true` |
| `allowFreeSQL=false` | 服务器上限 | 设置 `SAP_ALLOW_FREE_SQL=true` |
| `DATA_SOURCE_BLOCKED` / `DATA_SQL_UNSUPPORTED` / `DATA_LINEAGE_UNRESOLVED` / `DATA_POLICY_UNAVAILABLE` | 实验性数据源策略 | 遵循返回的路径/原因；不要仅仅为了让不受支持的查询跑通就关闭该列表 |
| `Operations on package ... are blocked` | 服务器/配置文件安全限制 | 调整 `SAP_ALLOWED_PACKAGES` 或 API key 配置文件的选择 |
| `denied by server policy (SAP_DENY_ACTIONS)` | 拒绝列表 | 移除或收窄拒绝模式 |
| `No authorization for object ...` / SAP 403 | SAP 授权 | 修复 SAP 用户角色 / PFCG / 包授权 |
| 只有 `SAPQuery` / `TABLE_QUERY` 出现裸 403，而未加过滤的 `TABLE_CONTENTS` 正常 | 可能是上游 WAF/请求体检查的误报 | 检查网关审计日志和命中的规则。优先采用范围很窄的 WAF 规则例外；如果安全责任人批准压缩请求体，请把 `SAP_GZIP_DATAPREVIEW_BODY=true` 作为默认关闭的兜底方案。 |
| `Legacy authorization config detected` | 迁移 | 按[更新](updating.md#v07-authorization-refactor-breaking-change)中的说明替换旧的 v0.6 环境变量 |

调试命令：

```bash
arc1 config show
arc1 config show --format=json
```

另外请阅读启动日志中的：

- `effective safety: ...` —— 最终的服务器上限
- `config contradiction: ...` —— 无法生效的标志，例如有传输写入却没有写操作
- `auth: MCP=[...] SAP=[...]` —— 生效的认证方式

WAF 那一行是一个指纹，而不是仅凭状态码就能得出的诊断。`SAPQuery` 和结构化的
`TABLE_QUERY` 都会把 SQL 文本 POST 到 `/sap/bc/adt/datapreview/freestyle`；未加过滤的
`TABLE_CONTENTS` 通常不向 `/sap/bc/adt/datapreview/ddic` POST 任何过滤体。如果同一个 SAP
身份直接访问成功、或在无请求体的对照调用中成功，却在带 SQL 的调用中收到网关风格的裸 403，
请对比网关访问日志和 SAP 访问日志，确定请求是在哪里被挡下的。不要仅仅为了让一个无法解释的
授权失败消失就启用 gzip。

### MCP 登录停在空白页 / "this site can't be reached" / "Missing required parameters … code, state, nonce"

一个可能的原因是 XSUAA 授权被拒绝，因此没有签发 `code`。例如，
`invalid_scope` 伴随 "this user is not allowed any of the requested scopes"，指向用户的
授权。被关闭的环回监听器会产生 `ERR_CONNECTION_REFUSED`，但仅凭这一现象
无法确定授权问题所在。

请在服务器日志中确认真实错误 —— 它落在 ARC-1 的回调上，而不是客户端上：

```bash
cf logs arc1-mcp-server --recent | grep '/oauth/callback?error='
# GET /oauth/callback?error=invalid_scope&error_description=[...] is invalid. This user is not allowed any of the requested scopes
```

从 v0.9.8 起，ARC-1 会在其 `/oauth/callback` 错误页面上渲染这个原因（而不是跳转到失效的环回地址），因此浏览器会直接显示原因。

针对 **"this user is not allowed any of the requested scopes"** 这条具体消息，请检查
集合中的角色以及下方所述的登录 IdP 来源。`invalid_scope` 也可能表示请求的 scope 未知或
格式错误；在更改角色或浏览器状态之前，请先查阅 [XSUAA 诊断表](xsuaa-setup.md#insufficient-scope-invalid_scope)。

<a id="role-assigned-but-login-still-fails"></a>

### "我改了用户的角色，但新的 scope 没有出现"

更改角色集合不会重写已经签发的 JWT。它们的声明在过期前保持不变；
XSUAA 浏览器会话也可能保留旧的权限。请检查实际的授权和令牌有效期，
而不是假定重连能刷新其中任何一个。

在确认角色变更之后：

1. 验证所需角色集合包含当前的应用角色，并且已在登录所用的 IdP 下完成分配。scope 名称未知属于配置问题，需要修复配置，而不是再加一个角色。
2. 如果符合条件的 `invalid_scope` 失败页面提供了 **Role assigned? Refresh access**，请选择它。ARC-1 会带着其绑定的 client ID 和一个固定的、在白名单中的返回 URL，让浏览器走一遍 XSUAA 登出。
3. 在 **Access refreshed** 之后，使用 MCP 客户端的登出/重新登录流程并重新加载其目录。仅重连或仅刷新令牌都可能保留旧的授权；可能需要一次新的身份提供方登录。
4. 如果没有任何操作可用（包括带着陈旧授权成功登录），请使用一个全新的隐私浏览窗口，或使用责任人提供的应用登出链接。请遵循 [XSUAA 会话恢复](xsuaa-setup.md#refresh-access-after-a-verified-assignment)，不要自创登出端点，也不要一刀切地删除 Cookie。

验证由此得到的授权和实际被允许/被拒绝的调用；新的令牌到期时间并不能证明
权限发生了变化。对于目标过滤，请遵循[吊销流程](multi-target-administration.md#role-changes-and-revocation)。
只在本地检查声明；不要把 bearer 令牌贴到网站、工单或聊天中。仅解码
声明并不能验证令牌，也不能证明 SAP 访问权限。

该恢复动作不会吊销已经签发给其他会话的访问令牌。不要从请求参数拼装登出 URL，
也不要使用任意重定向：XSUAA 应用登出要求重定向目标在白名单中，以防止开放重定向。

### "我在 BTP 中有两个 `marian@example.com` 用户，但只有一个显示了我改的角色"

BTP 可以为同一个邮箱保存多个身份 —— 每个 IdP 来源一个（`sap.default`、IAS 租户、自定义 IdP）。角色分配是按身份的。MCP 客户端通过某个特定的 IdP 登录，所以请检查你更新的确实是 OAuth 流程所使用的**同一个身份**。

在 BTP Cockpit → Users 中，你可以看到某个邮箱的所有身份及其 `Identity-Provider` 列。请在 IdP 与 OAuth 登录一致的那个身份上更新角色。

从 CLI 操作时，请在正确的来源下分配 —— `--of-idp` 是关键部分。在使用自定义 SAP Cloud Identity（IAS）租户的子账号上，应用登录使用的是**那个**来源（通常是 `sap.custom`），而**不是** `sap.default`：

```bash
# list the IdP origins (the IAS "business users" trust is the usual app-login IdP)
btp list security/trust --subaccount <subaccount-id>

# Example only: substitute the required collection and the verified origin from the trust list.
btp assign security/role-collection "ARC-1 Viewer (<space>)" --subaccount <subaccount-id> --to-user <email> --of-idp sap.custom
```

只在 `sap.default` 下分配、却通过另一个来源登录，是"not allowed any requested scopes"
错误的原因之一。不要假定每个 IAS 租户都用 `sap.custom`。

---
