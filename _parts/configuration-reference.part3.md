#### A1. 无认证

什么都不设置。仅限 Stdio。任何能向该进程管道输入 stdin 的人，都因其是派生者而「已认证」。

#### A2. API Key

| 参数 | 环境变量 | 作用 |
|---|---|---|
| `--api-keys` | `ARC1_API_KEYS` | 逗号分隔的 `key:profile` 对。每个 profile 映射到一组权限范围（read/write/data/sql/transports/git/admin）**以及**一个与服务器上限取交集的部分 SafetyConfig。有效的 profile：`viewer`、`viewer-data`、`viewer-sql`、`developer`、`developer-data`、`developer-sql`、`admin`。调用方发送 `Authorization: Bearer <key>`（或 `X-API-Key: <key>`）；ARC-1 查找该 key 并应用其 profile 的权限范围。 |
| `--allow-http-no-auth` | `ARC1_ALLOW_HTTP_NO_AUTH` | 不安全的本地/开发变通开关。除非显式设为 `true`，否则 HTTP 传输层在没有 API key、OIDC 或 XSUAA 认证时会拒绝启动。它绝不会覆盖 `SAP_XSUAA_AUTH=true`：缺少 XSUAA 绑定时仍会拒绝启动。绝不要在网络可达的实例上使用。 |

完整参考：[api-key-setup.md](api-key-setup.md)。单 key 的 `ARC1_API_KEY` 环境变量已在 v0.7 中移除 —— 参见 [updating.md](updating.md#v07-authorization-refactor-breaking-change)。

#### A3. OIDC / JWT

| 参数 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--oidc-issuer` | `SAP_OIDC_ISSUER` | — | OIDC 签发方 URL（如 Entra ID、Auth0）。ARC-1 从 `{issuer}/.well-known/openid-configuration` 获取 JWKS，并据此校验传入的 JWT。 |
| `--oidc-audience` | `SAP_OIDC_AUDIENCE` | — | 预期的 `aud` 声明。`aud` 不匹配的令牌会被拒绝。 |
| `--oidc-clock-tolerance` | `SAP_OIDC_CLOCK_TOLERANCE` | `0` | 检查 `exp`/`nbf`/`iat` 时容忍的时钟偏差秒数。如果你的认证服务器和 ARC-1 主机时钟有漂移，请设为 30–60。 |
| `--oidc-discovery` | `SAP_OIDC_DISCOVERY` | `true` | 在 `/.well-known/oauth-protected-resource[/mcp]` 提供 [RFC 9728](https://datatracker.ietf.org/doc/html/rfc9728) 受保护资源元数据，并把 `401` 的 `WWW-Authenticate` 质询指向它，以便 MCP 客户端自动发现你的 IdP。**对 Microsoft Entra ID 请设为 `false`**，否则若授权失败并报 `AADSTS9010010` / `AADSTS901002`：一旦元数据存在，MCP 客户端会发送 RFC 8707 的 `resource` 参数，而 Entra v2.0 不接受该参数。在 XSUAA 模式下被忽略（该模式发布自己的元数据），在仅 API key 模式下也被忽略（没有可公布的授权服务器）。 |
| `--oidc-scopes` | `SAP_OIDC_SCOPES` | — | 在受保护资源元数据中作为 `scopes_supported` 公布的权限范围，以逗号或空格分隔（Entra：`api://<client-id>/access_as_user`）。客户端在你的 IdP 处请求这些；未设置时从文档中省略。这些是 **IdP 的范围名称**，与 ARC-1 的 `read`/`write`/… 权限范围无关。需要 `SAP_OIDC_ISSUER`。 |

完整参考：[oauth-jwt-setup.md](oauth-jwt-setup.md)。

#### A4. XSUAA OAuth（BTP）

| 参数 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--xsuaa-auth` | `SAP_XSUAA_AUTH` | `false` | 为 `true` 时，ARC-1 从 `VCAP_SERVICES` 读取 XSUAA 凭据，用 XSUAA 的密钥校验传入的 JWT，并暴露 OAuth 元数据（RFC 8414）、Protected Resource Metadata（RFC 9728）以及 Dynamic Client Registration 端点。BTP CF 部署必需。如果 XSUAA 绑定缺失或不可读，HTTP 启动会失败 —— 即使同时配置了 API key 或 OIDC。 |
| `--user-package-authorization` | `ARC1_USER_PACKAGE_AUTHORIZATION` | `standard` | `standard` 或 `xsuaa-attribute`；为空或其他值会导致启动失败。`xsuaa-attribute` 会把每一次变更收窄到已验证的 XSUAA 用户属性 `arc1_packages` 中的包，该检查在 `SAP_ALLOWED_PACKAGES` 之外额外进行。属性缺失或格式错误会拒绝所有变更。要求 `SAP_XSUAA_AUTH=true`；在 `ARC1_MULTI_TARGET_ENDPOINTS=true` 时会被拒绝。API key 不受影响；在此模式下 OIDC 用户无法写入。启动行 `effective safety:` 会显示 `userPackages=<mode>`。参见[按用户包白名单](authorization.md#per-user-package-allowlist)。 |
| `--oauth-dcr-enabled` | `ARC1_OAUTH_DCR_ENABLED` | `true` | 允许新的 OAuth 客户端注册。设为 `false` 可移除 `/register` 及其发现元数据；已有客户端和手工创建的客户端仍需浏览器审批。 |
| `--oauth-dcr-redirect-uri-patterns` | `ARC1_OAUTH_DCR_REDIRECT_URI_PATTERNS` | 未设置（任意 HTTPS、回环 HTTP 和已知的原生 scheme） | 以逗号或空白分隔的重定向 URI glob（段内用 `*`，跨段用 `**`；路径/查询区分大小写）。显式设为空值会拒绝所有 DCR 重定向；移除该设置即可恢复默认值。审批仍是强制的。该策略不会吊销访问/刷新令牌；请在每个实例上做相同配置。设置后，`/register` 会以 `400 invalid_client_metadata` 拒绝其他所有返回地址，已有 `client_id` 也会失去不再匹配的返回地址，且无需轮换密钥。VS Code 的示例：`https://vscode.dev/redirect,https://insiders.vscode.dev/redirect,http://127.0.0.1/**,http://127.0.0.1:*/**,http://localhost:*/callback`。对于 BAS，请加上由目标客户端拥有的确切工作区回调 URL；共享的 SAP 平台通配符会允许其他租户。任何不匹配的 URI 都会拒绝整次注册，因此请包含客户端注册的每个 URI。手工的 XSUAA 客户端策略是另一回事。 |
| `--oauth-dcr-ttl-seconds` | `ARC1_OAUTH_DCR_TTL_SECONDS` | `0`（永不过期） | 动态注册的 OAuth `client_id`（Anthropic 式的无状态 DCR）的存活时间。默认 `0` = 永不过期：任何 TTL 下都没有按客户端吊销的机制，因此有限值只会造成周期性的 `invalid_client` 重新认证中断（某些客户端 —— Eclipse Copilot、Copilot CLI —— 不会自愈）。请设置正值以选择启用过期；正值会被限制在 `[60 s, 90 d]` 范围内。仅在启用 XSUAA 认证时才会读取。 |
| `--dcr-signing-secret` | `ARC1_DCR_SIGNING_SECRET` | 未设置（回退到 XSUAA 的 `clientsecret`） | 用于对 DCR `client_id` 做 HMAC 签名的专用机密。请设置此值（通常通过 `cf set-env`），以使缓存的 `client_id` 在会重建 XSUAA 绑定的 `cf deploy` 操作后依然有效。重新设置该值会使所有未完成的注册失效（显式吊销）。推荐：`openssl rand -base64 48`（≥32 字节）。若去除空白后的值短于 16 字节、值为空/仅含空白（会回退到旧模式而不是崩溃），或在未设置 `--xsuaa-auth=true` 的情况下设置（成为孤立的机密，未被使用），ARC-1 会在启动时发出软性的 `[warn]`。 |

完整参考：[xsuaa-setup.md](xsuaa-setup.md)。

---

## 授权与安全

ARC-1 以**完全限制**状态启动。下面的每一项能力都是正向选择启用项。按用户的权限范围（来自 JWT 或 API key profile）只能进一步收窄 —— 它们绝不会超出这些参数所允许的范围。这就是服务器上限。

!!! warning "数据预览和自由 SQL 需要明确的治理"
    `SAP_ALLOW_DATA_PREVIEW` 和 `SAP_ALLOW_FREE_SQL` 是技术门禁，而不是 API 策略许可。
    SAP 的 FAQ Q33 把业务数据读取和后端 SQL 排除在 ADT 预期的开发工具
    范围之外。除非特定用途在适用协议下有书面许可或 SAP 授权，否则请保持这些参数关闭。
    参见 [authorization.md](authorization.md#sap-api-policy-data-preview-and-free-sql-are-gated-for-a-reason)
    和 [SAP API 策略与架构对齐](sap-api-policy-and-architecture.md)。

### 能力开关

| 参数 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--allow-writes` | `SAP_ALLOW_WRITES` | `false` | 所有变更的总开关：`SAPWrite`（创建/更新/删除）、`SAPActivate`、包 CRUD、FLP 变更。为 `false` 时，无论调用方权限范围如何，每次变更类工具调用都会在安全层被拒绝。传输和 git 写入也需要它（在具体参数之外）。多目标固定 PP 写入复用此开关，并附加[目标门禁](multi-target-writes.md)。 |
| `--allow-data-preview` | `SAP_ALLOW_DATA_PREVIEW` | `false` | 启用 `SAPRead` 的表预览（`TABLE_CONTENTS`、`TABLE_QUERY`）以及 `SAPQuery` 的 `long_text` / `application_log` 操作。普通的对象/源码读取不需要此参数。 |
| `--allow-free-sql` | `SAP_ALLOW_FREE_SQL` | `false` | 启用 `SAPQuery` 的自由格式 SQL 操作。已保存的 SAPscript 文本使用单独的数据预览参数。 |
| `--blocked-data-sources` | `SAP_BLOCKED_DATA_SOURCES` | 为空（关闭） | **实验性。** 在 `SAPQuery`、`TABLE_QUERY` 和 `TABLE_CONTENTS` 上被拒绝的确切逗号分隔的表/CDS 标识，直接和间接都算。未设置、为空以及仅含 ASCII 空白都表示关闭；一旦非空，**每个逗号分隔的字段都是必填的**（`,` `,,,` `,USR02` `USR02,` `USR02,,PA0002` 都会导致启动失败）。条目在大小写折叠前按原始 ASCII 校验，然后转为大写、去除重复并保留首次出现的顺序，长度上限 128 个字符，绝不静默剥离。非空列表会在每次数据请求前启用严格 SQL 解析以及实时的 CDS/替代谱系检查；直接或间接匹配都会被拒绝，无法解析/不支持的谱系会 fail-closed。允许表的证明需要在调用方身份下固定读取 `DD02L` 和 `DDLDEPENDENCY` 元数据；元数据缺失或有歧义时会 fail-closed。缺少数据预览端点会返回 `DATA_POLICY_UNAVAILABLE`。参见[授权与角色](authorization.md#experimental-data-source-blocklist)。 |
| `--allow-transport-writes` | `SAP_ALLOW_TRANSPORT_WRITES` | `false` | 启用 `SAPTransport.create` / `release` / `release_recursive` / `delete` / `remove_object` / `reassign`。**需要 `SAP_ALLOW_WRITES=true`** —— 没有它，即使开启此参数传输变更也会失败，因为没有 `write` 权限范围的用户被视为无变更权限的用户。传输的*读取*（`list` / `get` / `diff` / `check` / `history` / `layers` / `targets`）仍然可用。 |
| `--allow-git-writes` | `SAP_ALLOW_GIT_WRITES` | `false` | 在 `SAP_ALLOW_WRITES=true` 的前提下，允许受门禁控制的 abapGit 变更以及可出网的 `external_info` 操作；调用方权限范围仍然适用，影响包的仓库操作会强制执行真实的服务端包白名单。某些已被接受的 abapGit 变更在没有权威后置条件时会刻意返回错误/不完整 —— 重试前请先检查状态。gCTS 读取仍可用，但在分阶段/预检/部署/确认/回滚契约实现之前，每一次 gCTS 变更都会在发出 HTTP 变更前被隔离。 |
| `--allowed-packages` | `SAP_ALLOWED_PACKAGES` | `$TMP` | **仅用于写入**的白名单。逗号分隔。四种模式： <ul><li>**精确** —— `ZFOO` 只匹配 `ZFOO`。</li><li>**前缀通配** —— `Z*` / `Y*` / `/COMPANY/*` 按字面前缀匹配。</li><li>**DEVCLASS 子树** —— `ZFOO/**` 匹配 `ZFOO` *以及*按 `TDEVC.PARENTCL` 确定的每个传递子包。ARC-1 在写入时通过向上遍历包的父包链来解析它（`GET /sap/bc/adt/packages/{name}`，每层一次请求），因此成本取决于包的深度，而不是允许子树的大小。调用方需要对被检查的包及其直到顶层包的每个祖先都有读取权限。任一层出现 403 都会拒绝写入。当包本身在该处找不到时，ARC-1 会读取一次规则的根：若找到根，说明该包未知并立即拒绝；若找不到（7.52 之前没有该资源的 release），ARC-1 回退到通过 `POST /sap/bc/adt/repository/nodestructure` 自顶向下展开子树。结果在内存中缓存 10 分钟，ARC-1 会在 `SAPManage.create_package` / `delete_package` / `change_package` 时使缓存失效。解析失败（网络、5xx、权限）会 fail-closed —— 写入被拒绝并呈现原始错误。命名空间可用：`/COMPANY/THING/**`。</li><li>**`*`** —— 不受限制（匹配任何内容）。</li></ul>对列表之外的包写入会在安全层失败。**读取永不受包门禁限制。** |
| `--allowed-transports` | `SAP_ALLOWED_TRANSPORTS` | `[]` | 高级用法：CTS ID 白名单。为空（默认）= 旧版不受限/无按传输过滤；`*` 表示显式的不受限。精确/前缀条目可以约束单 ID 变更，但刻意阻止 `release_recursive`：SAP 可能把并发的子任务附加/折叠进活动子树，因此只有空值或显式 `*` 才能授权该操作。仅当每个当前/并发子任务都是要释放的对象时才使用这两种方式。 |
| `--deny-actions` | `SAP_DENY_ACTIONS` | `[]` | 拒绝 `Tool`、`Tool.action`、`Tool.glob*`，或某个精确的已加载插件工具名（`Custom_<name>`）。例如，当插件提供该工具时设置 `SAP_DENY_ACTIONS=SAPWrite.delete,Custom_LaunchReport`。接受 CSV 字符串，或接受以 `/`、`./`、`../`、`~/` 开头的 JSON 数组文件路径，或 Windows 盘符（`C:\arc1\deny.json` / `C:/arc1/deny.json`）。被拒绝的工具和操作会从工具列表中隐藏，并在调用时被阻止。参见[高级拒绝操作](authorization.md#advanced-deny-actions)。 |
| `--check-before-write` | `SAP_CHECK_BEFORE_WRITE` | `false` | 为 `true` 时，ARC-1 会在保存前执行 ADT 服务端的 `checkruns` 语法检查。语法发现会作为非阻断性的反馈追加；检查请求失败会被忽略。两者都不会阻止保存。每次写入会多一次往返。激活仍是权威的检查 —— 这只是一个早期反馈选项。 |

### 配方

| 目标 | 设置这些参数 |
|---|---|
| 仅读取/搜索（默认） | 无 |
| 读取 + 表预览 | `SAP_ALLOW_DATA_PREVIEW=true` |
| 读取 + 表预览 + 自由 SQL | `SAP_ALLOW_DATA_PREVIEW=true SAP_ALLOW_FREE_SQL=true` |
| 已批准的数据/SQL 加上实验性的数据源刹车 | `SAP_ALLOW_DATA_PREVIEW=true SAP_ALLOW_FREE_SQL=true SAP_BLOCKED_DATA_SOURCES=USR02,PA0002` |
| 写入 `$TMP`/`Z*` | `SAP_ALLOW_WRITES=true SAP_ALLOWED_PACKAGES='$TMP,Z*'` |
| 写入限制在一个团队的 DEVCLASS 子树内 | `SAP_ALLOW_WRITES=true SAP_ALLOWED_PACKAGES='$TMP,ZFOO/**'`（使用 `TDEVC.PARENTCL` —— 子包名称无需共享前缀） |
| 写入 + CTS 传输 | `SAP_ALLOW_WRITES=true SAP_ALLOW_TRANSPORT_WRITES=true` |
| 写入 + Git 变更 | `SAP_ALLOW_WRITES=true SAP_ALLOW_GIT_WRITES=true` |
| 完整的本地开发（全部放开） | 所有 `SAP_ALLOW_*=true`、`SAP_ALLOWED_PACKAGES='*'` |
| 即使开启写入也阻止特定变更 | `SAP_DENY_ACTIONS=SAPWrite.delete,SAPManage.flp_*` |

含 `*` 或 `$TMP` 的包模式请用 shell 引号包裹：`-e SAP_ALLOWED_PACKAGES='*'` 或 `-e SAP_ALLOWED_PACKAGES='Z*,$TMP'`。在 `.env` 文件中则不需要额外引号。

!!! warning "实验性黑名单的边界"
    `SAP_BLOCKED_DATA_SOURCES` 是拒绝式的应急刹车，而不是隔离用的白名单：未被列出的每个数据源仍然可用。它只会收窄已经启用的能力 —— `SAP_ALLOW_DATA_PREVIEW` / `SAP_ALLOW_FREE_SQL` 门禁在*它之前*运行，因此它绝不可能启用数据访问。启用后，ARC-1 只接受其固定的 ABAP 解析器能证明是一条完整静态 `SELECT`/`WITH` 的 SQL；它会拒绝 ABAP 注释、主机/动态数据源、特权/客户端/连接子句、关联路径、`SELECT SINGLE`、调用方 `INTO` 目标、格式错误的语法、经典 DDIC 视图、CDS 表函数以及带过滤的 `TABLE_CONTENTS`。Join、union、子查询、CTE、参数化的 CDS 根以及层级数据源均受支持。请使用结构化的 `TABLE_QUERY` 做过滤读取。**黑名单模式会执行额外的 SAP 元数据请求，设计上就更慢**；它没有跨请求缓存，因此每个请求都会重新校验实时谱系，而元数据检查与后续的数据 POST 之间并非事务性原子。被直接屏蔽的数据源会在零次 SAP 调用的前提下被拒绝。在主体传播下，缺少元数据授权的调用方可能会对 SAP 本身允许的查询收到 `DATA_LINEAGE_UNRESOLVED`。屏蔽 ARC-1 内部使用的表会禁用读取它的功能（参见[授权与角色](authorization.md#experimental-data-source-blocklist)中的影响矩阵）。扩展的通用 `ctx.http.get()` 调用不在此边界内。该设置在多目标模式下是全局的。为空/未设置时保持现有行为，且不产生新的元数据调用。请把 SAP 角色和 CDS DCL 作为主要管控手段，并独立应用 SAP Note 3772411。

API key profile 说明：`developer`、`developer-data` 和 `developer-sql` profile 无论 `SAP_ALLOWED_PACKAGES` 如何，都刻意被限制为 `$TMP`。若要通过 API key 向 Z 包写入，请使用范围收窄的 `admin` key 配合较窄的服务端 `SAP_ALLOWED_PACKAGES`，或改用 OIDC/XSUAA 获得按用户的权限范围。

