#### B1. 基本认证

| 参数 | 环境变量 | 作用 |
|---|---|---|
| `--user` | `SAP_USER` | 在共享客户端的 ADT 请求中以 `Authorization: Basic` 发送的用户名。在 `SAP_PP_ENABLED=true` 时，除非显式设置了 `SAP_PP_STRICT=true`，API key / 非 JWT 请求仍可能使用这个技术型用户。JWT PP 请求失败时绝不会回退到这个身份。 |
| `--password` | `SAP_PASSWORD` | 上述用户名对应的密码。在 ARC-1 日志中会被脱敏；推荐使用环境变量，因为命令行 argv 在该脱敏边界之外。 |

单目标 HTTP 模式会在多次调用之间复用 SAP 登录 cookie。仅更改 SAP 密码
并不能确保下一次调用会重新认证；请遵循
[共享登录凭据轮换](security-guide.md#shared-sap-login-lifetime-and-credential-rotation)。

#### B2. Cookie 认证（仅开发用的 SSO 桥接）

| 参数 | 环境变量 | 作用 |
|---|---|---|
| `--cookie-file` | `SAP_COOKIE_FILE` | Netscape 格式的 cookie，在 401 恢复期间以及 CSRF 引导之前重新读取；cookie 变更会替换旧会话，为空/不可读的文件会保留最后已知的 cookie，而被锁定的有状态操作会保留其会话直到完成 —— 请刷新文件并重试调用，无需重启。 |
| `--cookie-string` | `SAP_COOKIE_STRING` | 内联 cookie（`k=v; k2=v2`），启动时读取一次。**无法热重载** —— 请用新值重启，或改用 `SAP_COOKIE_FILE`。 |

Cookie 认证不适用于生产环境。参见 [local-development.md → SSO cookie 提取器](local-development.md#sso-only-on-prem-cookie-extractor)。启动时，若设置了 `SAP_COOKIE_FILE`，认证预检不会阻塞，因此即使 cookie 即将在带外重新提取，服务器也会启动。按用户的 PP 客户端绝不会继承 cookie 状态 —— `cookieFile`/`cookieString` 会从按用户的配置中剥离。

#### B3. BTP ABAP Environment（直接 OAuth）

| 参数 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--btp-service-key-file` | `SAP_BTP_SERVICE_KEY_FILE` | — | BTP ABAP service key JSON 的路径。ARC-1 从中读取 `url` 和 `uaa`，并在首次使用时执行 OAuth 2.0 Authorization Code 流程（会打开浏览器）。这用于本地/交互式的 service key OAuth，而非无头 CF 的生产路径。 |
| `--btp-service-key` | `SAP_BTP_SERVICE_KEY` | — | 同上，但使用内联 JSON。已部署/共享的服务器应避免使用；对于 BTP CF + BTP ABAP，请改用带 `OAuth2UserTokenExchange` 的 BTP Destination。 |
| `--btp-oauth-callback-port` | `SAP_BTP_OAUTH_CALLBACK_PORT` | `0`（自动） | OAuth 回调监听器绑定的本地 TCP 端口。`0` 表示选取任意空闲端口。当你需要在 BTP 中注册固定的重定向 URI 时，请固定该端口。 |

完整参考：[btp-abap-environment.md](btp-abap-environment.md)。

#### B4. BTP Destination Service

| 环境变量 | 作用 |
|---|---|
| `SAP_BTP_DESTINATION` | ARC-1 读取以获取 SAP URL 和认证细节的 BTP Destination 名称。对 BasicAuth destination，这会创建共享的技术型客户端。对 BTP ABAP 的 `OAuth2UserTokenExchange` destination，当 `SAP_PP_ENABLED=true` 时它也可以是所用的按用户 destination。它会绕过 `SAP_URL` / `SAP_USER` / `SAP_PASSWORD` —— 设置了 destination 时这些会被忽略。 |
| `SAP_BTP_PP_DESTINATION` | 可选的、独立的按用户 destination 名称。当共享的启动流量和按用户流量必须经由不同 destination 路由时，请对本地部署的 `PrincipalPropagation` 使用它。未设置时，ARC-1 回退到 `SAP_BTP_DESTINATION`。仅适用于单目标的 `/mcp` 路由。 |
| `ARC1_MULTI_TARGET_ENDPOINTS` | 实验性，默认 `false`。为 `true` 时，发现标记为 `arc1.enabled=true` 的子账号 destination，并暴露固定的 `/<SID>/<CLIENT>/mcp` 以及无变更能力的 `/multi/mcp`。[作用域化的固定 PP 写入](multi-target-writes.md)需要现有的全局写开关、destination 限制和精确的写入授权。仅聚合的 `SAPTargets` 工具在存在多个活动目标时（或启用目标过滤时存在多个已授权的活动目标）向读取者提供紧凑的、带身份标签的目录，并向管理员提供经机密投影处理的例外/状态诊断信息，覆盖零个、一个、多个或注册表失败等情况；不存在独立的 HTTP 目录。需要 BTP CF 的 XSUAA/Destination/Connectivity 绑定、HTTP 传输层、`ARC1_CACHE=none`、标准工具模式，以及关闭 UI/插件/cookie。PrincipalPropagation 目标强制严格的按用户 PP。它绝不会把发现的目标分配给 `/mcp`。参见[多系统设置](multi-target-setup.md)。 |
| `ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH` | 实验性，默认 `false`。一项独立的部署上限，允许使用 `Authentication=BasicAuthentication` 的已标记多目标 destination。此类目标对每个有作用域的 XSUAA 调用方使用同一个共享的 SAP 技术身份，绝不作为 PP 回退使用，且在 v1 中要求恰好一个 CF 应用实例。Destination 的 `User`/`Password` 按请求解析，从所有保留/输出状态中省略，并且可以在不重启的情况下轮换；destination 的其他变更仍需重启才生效。只要需要按用户的 SAP 身份，就优先使用主体传播。 |
| `ARC1_MULTI_TARGET_AUTHORIZATION` / `--multi-target-authorization` | **可选；请查阅[何时使用](multi-target-authorization.md#when-to-use-it)和[版本可用性](multi-target-authorization.md#availability-and-readiness)。** `standard`（默认/未设置）表示**标准访问**。`xsuaa-attribute` 表示使用已验证用户 `arc1_targets` 的**目标过滤访问**；不是自动的 SAP 账户发现。这是仅被接受的两个值。空白会被去除；为空/未知值则失败。过滤要求多目标专用模式，拒绝独立的单目标设置，且在授权缺失/无效时绝不回退。管理员诊断不授予执行权。被强制执行的目录不分页（仅 `query`），总量上限为 256 个 ARC 相关候选项 / 512 KiB 完整结果。请使用受保护的 CF `.mtaext`，而非 `.env`。关闭过滤会扩大访问范围：请先获得安全审批，显式设置 `ARC1_MULTI_TARGET_AUTHORIZATION: standard`（删掉某一行可能保留已部署的值），并核验生效的环境/日志中的模式。参见[设置](multi-target-authorization.md)和[生命周期/回滚](multi-target-administration.md#target-authorization-lifecycle)。 |

完整参考：[btp-destination-setup.md](btp-destination-setup.md) · [multi-target-setup.md](multi-target-setup.md)。

#### B5. 主体传播

| 参数 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--pp-enabled` | `SAP_PP_ENABLED` | `false` | 启用 ARC-1 的按用户 destination 路径。对本地部署的 SAP，这会通过 Connectivity Service 和 Cloud Connector 解析一个 `PrincipalPropagation` destination。对 BTP ABAP Environment，这会解析一个 `OAuth2UserTokenExchange` destination 并使用返回的 ABAP bearer token。不启用它时，每次 SAP 调用都使用共享的技术型客户端。 |
| `--pp-strict` | `SAP_PP_STRICT` | 启用 PP 时为 `true` | JWT PP 失败始终返回错误，绝不切换到共享身份。显式设为 `true` 可拒绝非 JWT 调用；仅靠派生出的默认值并不能强制这种拒绝。显式 `true` 给出推荐的严格拓扑，并拒绝 API key / 非 JWT 工具调用。显式 `false` 则启用受支持的混合运行模式，其中 API key 使用共享客户端；它绝不会启用 JWT 回退。建议使用独立实例，但非强制要求。 |
| `--pp-allow-shared-cookies` | `SAP_PP_ALLOW_SHARED_COOKIES` | `false` | 变通开关。没有它时，把 `SAP_COOKIE_FILE`/`SAP_COOKIE_STRING` 与 `SAP_PP_ENABLED=true` 一起设置会在启动时失败（cookie 属于单个用户，而 PP 需要按用户）。设为 `true` 时，cookie 只保留在共享客户端上，PP 流量则完全不带 cookie 运行。 |

用于单目标 OIDC 调用方的实验性本地 SAML bearer 签发方（S/4HANA 2020+）：

| 参数 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--pp-saml-idp-key-file` | `SAP_PP_SAML_IDP_KEY_FILE` | 未设置 | PEM RSA 签名密钥；选择启用开关。请放在仓库之外并以只读方式挂载。 |
| `--pp-saml-idp-cert-file` | `SAP_PP_SAML_IDP_CERT_FILE` | 未设置 | 与之匹配、当前有效的 RSA X.509 证书，在 SAP SAML2 中受信任。启动时会签名并验证一个示例 assertion。 |
| `--pp-saml-issuer` | `SAP_PP_SAML_ISSUER` | 未设置 | 注册为 SAML Bearer Assertion Provider 的签发方/实体 ID。 |
| `--pp-saml-audience` | `SAP_PP_SAML_AUDIENCE` | 未设置 | SAP SAML2 本地 provider 名称。 |
| `--pp-saml-recipient` | `SAP_PP_SAML_RECIPIENT` | `SAP_URL` | Bearer assertion 的接收方。 |
| `--pp-saml-nameid-claim` | `SAP_PP_SAML_NAMEID_CLAIM` | **必填，无默认值** | 映射到 SAP NameID 的 OIDC JWT 声明。它必须由管理员控制。`email` 还要求布尔值 `email_verified=true`；格式错误、含控制字符或超过 256 个字符的值会 fail-closed。 |
| `--pp-saml-nameid-format` | `SAP_PP_SAML_NAMEID_FORMAT` | `email` | `email` 或 `unspecified`；对于 SAP 登录 ID 声明请使用后者。 |
| `--pp-saml-authn-context` | `SAP_PP_SAML_AUTHN_CONTEXT` | `PreviousSession` URI | SAML `AuthnContextClassRef`。 |
| `--pp-saml-ttl-seconds` | `SAP_PP_SAML_TTL_SECONDS` | `300` | Assertion 的存活秒数，限制在 30–3600 之间。 |

关于信任设置、密钥轮换和会话限制，请见[本地 SSO](local-sso-experimental.md)。

完整参考：[principal-propagation-setup.md](principal-propagation-setup.md)。

#### Layer B 附加项

| 参数 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--disable-saml` | `SAP_DISABLE_SAML` | `false` | 在每个 ADT 请求上发出 `X-SAP-SAML2: disabled` 头加上 `?saml2=disabled` 查询参数（SAP Note 3456236）。阻止本地部署系统在使用基本认证时重定向到 SAML IdP。**会破坏 BTP ABAP Environment 和 S/4 Public Cloud —— 仅在本地部署且强制 SAML 时启用。** |

### Layer A — MCP 客户端 → ARC-1

这些仅适用于 HTTP 传输层。Stdio 没有认证边界 —— 客户端*就是*派生者。

方法可组合：API Key + OIDC + XSUAA 的任意组合都有效，并且可以同时生效。

