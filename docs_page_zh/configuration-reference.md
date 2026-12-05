# 配置参考

ARC-1 读取的每一个环境变量和 CLI 参数，按其所配置的内容以及运行时实际产生的作用分组。

本页是扁平化的参考。关于思维模型（三层授权、权限范围语义），请从[授权与角色](authorization.md)开始。关于在 `npx` / 本地 / Docker / BTP 下*取值来源*，请见[配置优先级](configuration-precedence.md)。

带内联注释的完整分组模板见 [`.env.example`](https://github.com/arc-mcp/arc-1/blob/main/.env.example)。

---

## 小节

1. [取值如何解析](#取值如何解析) —— 优先级摘要
2. [SAP 连接](#sap-连接) —— URL、client、语言、TLS、系统类型、ABAP release
3. [认证](#认证) —— Layer B（ARC-1 → SAP）与 Layer A（MCP 客户端 → ARC-1）
4. [授权与安全](#授权与安全) —— 允许哪些工具调用
5. [服务器运行时](#服务器运行时) —— 传输层、绑定地址、CORS、并发
6. [缓存](#缓存) —— 请求驱动的源码与依赖缓存
7. [日志与可观测性](#日志与可观测性) —— 日志文件、级别、格式、HTTP 调试
8. [ABAP 功能开关](#abap-功能开关) —— abapGit、gCTS、RAP、UI5、HANA、FLP
9. [代码质量门禁](#代码质量关卡) —— 写入前 lint/check、abaplint 配置、工具/模式模式
10. [扩展](#扩展feat-61) —— `ARC1_PLUGINS`、插件代码执行选择启用

---

## 取值如何解析

```
CLI flag   >   process.env   >   .env file (in CWD)   >   built-in default
```

`process.env` 涵盖 shell 导出、`docker run -e`、`cf set-env`，以及 mcp.json 中的 `env` 块（因为该块会成为 MCP 客户端派生出的子进程的环境）。`.env` 通过 dotenv 加载，且**只补齐尚未设置的键** —— 它绝不覆盖已有的环境值。

关于按部署模式划分的完整说明（npx vs 本地 vs Docker vs BTP，以及 mcp.json 的 `env` 对基于 `url` 的远程连接毫无作用这一坑），请见[配置优先级](configuration-precedence.md)。

**布尔值。** 大多数布尔参数接受 `"true"` 或 `"1"`。有一个例外：`ARC1_LOG_HTTP_DEBUG` 只接受 `"true"`（[已知不一致](#日志与可观测性)）。

**逗号分隔列表。** `SAP_ALLOWED_PACKAGES`、`SAP_ALLOWED_TRANSPORTS`、`SAP_DENY_ACTIONS`、`SAP_BLOCKED_DATA_SOURCES`、`ARC1_ALLOWED_ORIGINS` 和 `ARC1_ALLOWED_CLIENT_IPS` 按 `,` 切分并做 `.trim()`。请为对 shell 敏感的条目加引号（`*`、`$TMP`、通配符字符）：`-e SAP_ALLOWED_PACKAGES='Z*,$TMP'`。在 `.env` 文件中则不需要额外引号。

---

## SAP 连接

连通 SAP 系统所需的最低配置。这些都不影响允许哪些工具调用 —— 那属于[授权与安全](#授权与安全)一节。

| 参数 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--url` | `SAP_URL` | —（必填） | ARC-1 用于所有 ADT 调用的基础 URL。请包含 scheme 和端口（如 `https://host:44300`）。除非你使用 BTP Destination 或 service key（它们会提供 URL），否则为必填。 |
| `--client` | `SAP_CLIENT` | `100` | 登录 client 号。在每个 ADT 请求中以 `sap-client` 发送，并在认证期间作为 `client` 字段发送。值错误 → "Logon not possible (incorrect client)"。 |
| `--language` | `SAP_LANGUAGE` | `EN` | SAP 登录语言。影响消息文本、DDIC 短描述以及其他任何依赖语言的服务端响应。 |
| `--insecure` | `SAP_INSECURE` | `false` | 为 `true` 时，在 SAP HTTP 客户端上跳过 TLS 证书校验。**仅供开发** —— 在生产环境中会掩盖中间人攻击和 corp-CA 配置错误。 |
| `--gzip-datapreview-body` | `SAP_GZIP_DATAPREVIEW_BODY` | `false` | 用于反向代理/WAF 误拦合法 SQL 形状请求体的兼容回退。显式启用后，仅在确切的 ADT 集合路径 `/sap/bc/adt/datapreview/freestyle` 和 `/sap/bc/adt/datapreview/ddic` 上对非空 POST 请求体做 gzip 编码，并发送 `Content-Encoding: gzip`。请求解压已在 SAP_BASIS 758 和 816 上验证；可用的 750 测试系统会公布数据预览但不绑定它，因此在其他 release 上启用后请用一条查询做验证。ARC-1 绝不会自动启用 gzip 或以 gzip 重试。这不会启用数据预览/自由 SQL，也不会绕过 ARC-1 权限范围/SAP 授权，但它可能使这些请求体对扫描原始字节的 WAF 变得不透明；优先采用已获批准、范围收窄的网关规则例外，并仅在安全负责人批准后启用。在多目标模式下，这是一项全局服务器策略，因此适用于每个 destination。 |
| `--system-type` | `SAP_SYSTEM_TYPE` | `auto` | 强制 ARC-1 的 release/功能门禁表现得如同目标是 `btp`（Steampunk/Public Cloud）或 `onprem`。`auto`（默认）让 ARC-1 通过探针检测。当自动检测出错时（例如镜像系统）请覆盖此值。 |
| `--user-agent` | `SAP_USER_AGENT` | `arc-1/<version>` | 出站 SAP HTTP 的 User-Agent，包含 CSRF 引导以及有状态/代理请求。可选的部署标识；可打印 ASCII，最多 256 个字符，两端空格会被去除。未设置/为空则使用默认值。不会添加调用方身份。在多目标模式下适用于每个 destination。 |
| `--abap-release` | `SAP_ABAP_RELEASE` | — | 为需要 release 号的本地工具手动覆盖 `SAP_BASIS` release（如 abaplint 的语法功能门禁、感知 release 的错误提示以及转储列表的窗口说明）。示例：S/4HANA 2023 用 `758`，ABAP Platform 2025 用 `816`（SAP 把 75x 改号为 8xx）。ARC-1 的运行时探针在可用时仍然优先 —— 这只是回退。多目标转储列表会忽略该全局覆盖，并为所选目标解析 SAP_BASIS。 |

关于 SAP ICM 请求日志，Basis 团队可以在已有的
[HTTP 日志格式](https://help.sap.com/saphelp_em92/helpdata/en/48/442541e0804bb8e10000000a42189b/content.htm)中包含 `%{user-agent}i`。
例如，在本地环境配置中设置 `SAP_USER_AGENT=arc-1/team-dev`，
或在 CF `.mtaext` 属性中设置 `SAP_USER_AGENT: "arc-1/team-dev"`，然后重启/重新部署。
这用于标识 ARC-1 流量；它是发送方提供的、可伪造的元数据，绝不是授权
信号。请勿包含凭据或个人数据。此选项适用于 ARC-1 的 SAP HTTP 传输层，
不适用于认证库发起的 OAuth token 请求。代理头转发有单元测试覆盖；
端到端的 Cloud Connector 转发和 SAP ICM 日志捕获仍未经验证。

### TLS / 代理说明

对于直接配置的 `SAP_URL`，CLI 和 MCP 服务器会从进程环境读取 `HTTP_PROXY`、`HTTPS_PROXY` 和
`NO_PROXY`。小写形式优先。只设置 `HTTP_PROXY` 时，
它也会路由 HTTPS 请求。`NO_PROXY` 接受以逗号或空格分隔的主机名（可带端口），
而 `*` 会让所有主机绕过代理。每个代理值必须是绝对的 `http://` 或 `https://`
URL。ARC-1 不会以无法解析的值启动。ARC-1 对每个
跟随的重定向都套用相同的路由规则。[Undici 环境代理规则](https://github.com/nodejs/undici/blob/main/docs/docs/api/EnvHttpProxyAgent.md)

对于 HTTPS 的 SAP URL，代理会建立 CONNECT 隧道，ARC-1 在隧道内校验 SAP 证书。
`SAP_INSECURE=true` 会跳过 SAP 证书校验。HTTPS 代理使用自己的 TLS 连接
并保持 Node 常规的校验。要信任私有 CA，请在进程启动时设置 `NODE_EXTRA_CA_CERTS=/path/to/ca.pem`。
若使用明文 HTTP 的 SAP URL，代理可以读取 SAP 凭据、会话 cookie、ABAP
源码以及扩展的业务载荷。请尽可能对 SAP 使用 HTTPS。[Docker 证书挂载](docker.md#自签名证书或内部-ca-证书)

内置的 ADT 操作、使用 `ctx.http` 的代码扩展以及 manifest 请求共用直接
配置的 SAP 客户端的代理路由。这覆盖了扩展策略所允许的 OData 及其他 SAP ICF 路径。
扩展创建的 HTTP 客户端使用各自的路由。

这些变量不适用于通过 Destination Service 或 Cloud Connector 的连接，也不适用于
OAuth 元数据和 token 请求。按用户认证的 ADT 请求（主体传播，
包括本地 SAML bearer 签发方）或使用 BTP service key 的 ADT 请求同样在没有它们的情况下连接。
入站的 MCP 和 OAuth URL 通过服务器的反向代理设置来配置。

如果代理拒绝 HTTPS CONNECT，当 Undici 暴露该信息时，网络错误中会包含代理的 HTTP 状态。
HTTP 407 表示代理要求认证。请把代理凭据以百分号编码的形式放在代理
URL 中，如 `http://user:password@proxy.example:8080`。ARC-1 只会把它们作为 Basic
认证发送给代理。

#### 自签名证书，或在不使用 `SAP_INSECURE` 的情况下按 IP 地址访问

1. 信任该证书，或签发它的 CA：把 `NODE_EXTRA_CA_CERTS` 指向其 PEM 文件并
   重启 ARC-1。
2. 在 `SAP_URL` 中使用证书里有的主机名。如果该名称无法解析，请添加 hosts 条目
   （Docker：`--add-host <name>:<ip>`）。

证书链、名称和有效期仍会被检查。如果连接仍然失败，错误会指出原因：

| 错误包含 | 含义 |
|---|---|
| `DEPTH_ZERO_SELF_SIGNED_CERT` | 自签名证书不受信任：检查第 1 步。 |
| `UNABLE_TO_VERIFY_LEAF_SIGNATURE` / `SELF_SIGNED_CERT_IN_CHAIN` | 签发 CA 或某个中间证书不受信任：把它加入 PEM 文件。 |
| `ERR_TLS_CERT_ALTNAME_INVALID` | `SAP_URL` 中的主机名或 IP 不在证书中：检查第 2 步。 |

在 `ARC1_MINIMAL_ERRORS=true`（HTTP 模式下的默认设置）时，客户端只能看到错误码。

!!! danger "避免在隔离开发环境之外使用 `SAP_INSECURE=true`"
    `SAP_INSECURE=true` 会禁用所有 SAP TLS 校验 —— 它接受*任何*证书（从而掩盖中间人攻击），而不只是自签名证书，且开启时 ARC-1 不记录任何日志。随附的 `manifest.yml` / `mta.yaml` 保持其为 `"false"`；对于内部 CA，请改用 `NODE_EXTRA_CA_CERTS`，而不是禁用校验。

!!! warning "把数据预览 gzip 当作需要复核的 WAF 例外"
    单纯的 403 并不能证明是 WAF 拦截；被拒绝的 CSRF/会话组合也会产生同样的通用状态码。请在网关的审计日志中确认匹配到的规则，并优先采用收窄到确切认证 ADT 路由、方法、变量和规则的规则例外。当相关基础设施无法及时变更时，`SAP_GZIP_DATAPREVIEW_BODY=true` 是回退手段：它刻意改变线上表示形式，可能使扫描原始字节的请求体扫描器看不到 SQL/过滤文本。它不会改变 ARC-1 的 `SAP_ALLOW_DATA_PREVIEW`、`SAP_ALLOW_FREE_SQL`、用户权限范围或 SAP 授权检查。启动日志会暴露解析出的 gzip 状态，并在两个数据预览门禁使其无法生效时发出警告。

---

## 认证

ARC-1 有两个相互独立的认证边界：

- **Layer B** —— ARC-1 自身如何向 SAP 认证（cookie、基本认证、OAuth、主体传播……）。
- **Layer A** —— MCP 客户端如何向 ARC-1 认证（stdio 无认证，HTTP 用 API key / OIDC / XSUAA）。

完整的共存矩阵见 [enterprise-auth.md](enterprise-auth.md#共存矩阵)。下面是每个环境变量的作用。

携带凭据的参数出于兼容性仍保留，但不要在 argv 中传递密码、cookie 字符串、
API key、令牌或内联的 service key JSON：shell 历史、进程列表和 CI 日志都可能
保留它们。请使用下面展示的环境变量或受保护的文件形式，并由你的
密钥存储填充。

### Layer B — ARC-1 → SAP

请选择一种主要方法。组合相互冲突的方法（例如 basic + cookies + PP）会在启动时快速失败，除非设置了某个变通开关。

#### B1. 基本认证

| 参数 | 环境变量 | 作用 |
|---|---|---|
| `--user` | `SAP_USER` | 在共享客户端的 ADT 请求中以 `Authorization: Basic` 发送的用户名。在 `SAP_PP_ENABLED=true` 时，除非显式设置了 `SAP_PP_STRICT=true`，API key / 非 JWT 请求仍可能使用这个技术型用户。JWT PP 请求失败时绝不会回退到这个身份。 |
| `--password` | `SAP_PASSWORD` | 上述用户名对应的密码。在 ARC-1 日志中会被脱敏；推荐使用环境变量，因为命令行 argv 在该脱敏边界之外。 |

单目标 HTTP 模式会在多次调用之间复用 SAP 登录 cookie。仅更改 SAP 密码
并不能确保下一次调用会重新认证；请遵循
[共享登录凭据轮换](security-guide.md#共享-sap-登录有效期与凭据轮换)。

#### B2. Cookie 认证（仅开发用的 SSO 桥接）

| 参数 | 环境变量 | 作用 |
|---|---|---|
| `--cookie-file` | `SAP_COOKIE_FILE` | Netscape 格式的 cookie，在 401 恢复期间以及 CSRF 引导之前重新读取；cookie 变更会替换旧会话，为空/不可读的文件会保留最后已知的 cookie，而被锁定的有状态操作会保留其会话直到完成 —— 请刷新文件并重试调用，无需重启。 |
| `--cookie-string` | `SAP_COOKIE_STRING` | 内联 cookie（`k=v; k2=v2`），启动时读取一次。**无法热重载** —— 请用新值重启，或改用 `SAP_COOKIE_FILE`。 |

Cookie 认证不适用于生产环境。参见 [local-development.md → SSO cookie 提取器](local-development.md#仅支持-sso-的本地部署系统cookie-提取器)。启动时，若设置了 `SAP_COOKIE_FILE`，认证预检不会阻塞，因此即使 cookie 即将在带外重新提取，服务器也会启动。按用户的 PP 客户端绝不会继承 cookie 状态 —— `cookieFile`/`cookieString` 会从按用户的配置中剥离。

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
| `ARC1_MULTI_TARGET_AUTHORIZATION` / `--multi-target-authorization` | **可选；请查阅[何时使用](multi-target-authorization.md#何时使用)和[版本可用性](multi-target-authorization.md#可用性与就绪状态)。** `standard`（默认/未设置）表示**标准访问**。`xsuaa-attribute` 表示使用已验证用户 `arc1_targets` 的**目标过滤访问**；不是自动的 SAP 账户发现。这是仅被接受的两个值。空白会被去除；为空/未知值则失败。过滤要求多目标专用模式，拒绝独立的单目标设置，且在授权缺失/无效时绝不回退。管理员诊断不授予执行权。被强制执行的目录不分页（仅 `query`），总量上限为 256 个 ARC 相关候选项 / 512 KiB 完整结果。请使用受保护的 CF `.mtaext`，而非 `.env`。关闭过滤会扩大访问范围：请先获得安全审批，显式设置 `ARC1_MULTI_TARGET_AUTHORIZATION: standard`（删掉某一行可能保留已部署的值），并核验生效的环境/日志中的模式。参见[设置](multi-target-authorization.md)和[生命周期/回滚](multi-target-administration.md#目标授权生命周期)。 |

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

#### A1. 无认证

什么都不设置。仅限 Stdio。任何能向该进程管道输入 stdin 的人，都因其是派生者而「已认证」。

#### A2. API Key

| 参数 | 环境变量 | 作用 |
|---|---|---|
| `--api-keys` | `ARC1_API_KEYS` | 逗号分隔的 `key:profile` 对。每个 profile 映射到一组权限范围（read/write/data/sql/transports/git/admin）**以及**一个与服务器上限取交集的部分 SafetyConfig。有效的 profile：`viewer`、`viewer-data`、`viewer-sql`、`developer`、`developer-data`、`developer-sql`、`admin`。调用方发送 `Authorization: Bearer <key>`（或 `X-API-Key: <key>`）；ARC-1 查找该 key 并应用其 profile 的权限范围。 |
| `--allow-http-no-auth` | `ARC1_ALLOW_HTTP_NO_AUTH` | 不安全的本地/开发变通开关。除非显式设为 `true`，否则 HTTP 传输层在没有 API key、OIDC 或 XSUAA 认证时会拒绝启动。它绝不会覆盖 `SAP_XSUAA_AUTH=true`：缺少 XSUAA 绑定时仍会拒绝启动。绝不要在网络可达的实例上使用。 |

完整参考：[api-key-setup.md](api-key-setup.md)。单 key 的 `ARC1_API_KEY` 环境变量已在 v0.7 中移除 —— 参见 [updating.md](updating.md#v07-授权重构破坏性变更)。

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
| `--user-package-authorization` | `ARC1_USER_PACKAGE_AUTHORIZATION` | `standard` | `standard` 或 `xsuaa-attribute`；为空或其他值会导致启动失败。`xsuaa-attribute` 会把每一次变更收窄到已验证的 XSUAA 用户属性 `arc1_packages` 中的包，该检查在 `SAP_ALLOWED_PACKAGES` 之外额外进行。属性缺失或格式错误会拒绝所有变更。要求 `SAP_XSUAA_AUTH=true`；在 `ARC1_MULTI_TARGET_ENDPOINTS=true` 时会被拒绝。API key 不受影响；在此模式下 OIDC 用户无法写入。启动行 `effective safety:` 会显示 `userPackages=<mode>`。参见[按用户包白名单](authorization.md#按用户包白名单)。 |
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
    参见 [authorization.md](authorization.md#sap-api-政策数据预览和自由-sql-被管控是有原因的)
    和 [SAP API 策略与架构对齐](sap-api-policy-and-architecture.md)。

### 能力开关

| 参数 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--allow-writes` | `SAP_ALLOW_WRITES` | `false` | 所有变更的总开关：`SAPWrite`（创建/更新/删除）、`SAPActivate`、包 CRUD、FLP 变更。为 `false` 时，无论调用方权限范围如何，每次变更类工具调用都会在安全层被拒绝。传输和 git 写入也需要它（在具体参数之外）。多目标固定 PP 写入复用此开关，并附加[目标门禁](multi-target-writes.md)。 |
| `--allow-data-preview` | `SAP_ALLOW_DATA_PREVIEW` | `false` | 启用 `SAPRead` 的表预览（`TABLE_CONTENTS`、`TABLE_QUERY`）以及 `SAPQuery` 的 `long_text` / `application_log` 操作。普通的对象/源码读取不需要此参数。 |
| `--allow-free-sql` | `SAP_ALLOW_FREE_SQL` | `false` | 启用 `SAPQuery` 的自由格式 SQL 操作。已保存的 SAPscript 文本使用单独的数据预览参数。 |
| `--blocked-data-sources` | `SAP_BLOCKED_DATA_SOURCES` | 为空（关闭） | **实验性。** 在 `SAPQuery`、`TABLE_QUERY` 和 `TABLE_CONTENTS` 上被拒绝的确切逗号分隔的表/CDS 标识，直接和间接都算。未设置、为空以及仅含 ASCII 空白都表示关闭；一旦非空，**每个逗号分隔的字段都是必填的**（`,` `,,,` `,USR02` `USR02,` `USR02,,PA0002` 都会导致启动失败）。条目在大小写折叠前按原始 ASCII 校验，然后转为大写、去除重复并保留首次出现的顺序，长度上限 128 个字符，绝不静默剥离。非空列表会在每次数据请求前启用严格 SQL 解析以及实时的 CDS/替代谱系检查；直接或间接匹配都会被拒绝，无法解析/不支持的谱系会 fail-closed。允许表的证明需要在调用方身份下固定读取 `DD02L` 和 `DDLDEPENDENCY` 元数据；元数据缺失或有歧义时会 fail-closed。缺少数据预览端点会返回 `DATA_POLICY_UNAVAILABLE`。参见[授权与角色](authorization.md#实验性数据源黑名单)。 |
| `--allow-transport-writes` | `SAP_ALLOW_TRANSPORT_WRITES` | `false` | 启用 `SAPTransport.create` / `release` / `release_recursive` / `delete` / `remove_object` / `reassign`。**需要 `SAP_ALLOW_WRITES=true`** —— 没有它，即使开启此参数传输变更也会失败，因为没有 `write` 权限范围的用户被视为无变更权限的用户。传输的*读取*（`list` / `get` / `diff` / `check` / `history` / `layers` / `targets`）仍然可用。 |
| `--allow-git-writes` | `SAP_ALLOW_GIT_WRITES` | `false` | 在 `SAP_ALLOW_WRITES=true` 的前提下，允许受门禁控制的 abapGit 变更以及可出网的 `external_info` 操作；调用方权限范围仍然适用，影响包的仓库操作会强制执行真实的服务端包白名单。某些已被接受的 abapGit 变更在没有权威后置条件时会刻意返回错误/不完整 —— 重试前请先检查状态。gCTS 读取仍可用，但在分阶段/预检/部署/确认/回滚契约实现之前，每一次 gCTS 变更都会在发出 HTTP 变更前被隔离。 |
| `--allowed-packages` | `SAP_ALLOWED_PACKAGES` | `$TMP` | **仅用于写入**的白名单。逗号分隔。四种模式： <ul><li>**精确** —— `ZFOO` 只匹配 `ZFOO`。</li><li>**前缀通配** —— `Z*` / `Y*` / `/COMPANY/*` 按字面前缀匹配。</li><li>**DEVCLASS 子树** —— `ZFOO/**` 匹配 `ZFOO` *以及*按 `TDEVC.PARENTCL` 确定的每个传递子包。ARC-1 在写入时通过向上遍历包的父包链来解析它（`GET /sap/bc/adt/packages/{name}`，每层一次请求），因此成本取决于包的深度，而不是允许子树的大小。调用方需要对被检查的包及其直到顶层包的每个祖先都有读取权限。任一层出现 403 都会拒绝写入。当包本身在该处找不到时，ARC-1 会读取一次规则的根：若找到根，说明该包未知并立即拒绝；若找不到（7.52 之前没有该资源的 release），ARC-1 回退到通过 `POST /sap/bc/adt/repository/nodestructure` 自顶向下展开子树。结果在内存中缓存 10 分钟，ARC-1 会在 `SAPManage.create_package` / `delete_package` / `change_package` 时使缓存失效。解析失败（网络、5xx、权限）会 fail-closed —— 写入被拒绝并呈现原始错误。命名空间可用：`/COMPANY/THING/**`。</li><li>**`*`** —— 不受限制（匹配任何内容）。</li></ul>对列表之外的包写入会在安全层失败。**读取永不受包门禁限制。** |
| `--allowed-transports` | `SAP_ALLOWED_TRANSPORTS` | `[]` | 高级用法：CTS ID 白名单。为空（默认）= 旧版不受限/无按传输过滤；`*` 表示显式的不受限。精确/前缀条目可以约束单 ID 变更，但刻意阻止 `release_recursive`：SAP 可能把并发的子任务附加/折叠进活动子树，因此只有空值或显式 `*` 才能授权该操作。仅当每个当前/并发子任务都是要释放的对象时才使用这两种方式。 |
| `--deny-actions` | `SAP_DENY_ACTIONS` | `[]` | 拒绝 `Tool`、`Tool.action`、`Tool.glob*`，或某个精确的已加载插件工具名（`Custom_<name>`）。例如，当插件提供该工具时设置 `SAP_DENY_ACTIONS=SAPWrite.delete,Custom_LaunchReport`。接受 CSV 字符串，或接受以 `/`、`./`、`../`、`~/` 开头的 JSON 数组文件路径，或 Windows 盘符（`C:\arc1\deny.json` / `C:/arc1/deny.json`）。被拒绝的工具和操作会从工具列表中隐藏，并在调用时被阻止。参见[高级拒绝操作](authorization.md#高级拒绝动作)。 |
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
    `SAP_BLOCKED_DATA_SOURCES` 是拒绝式的应急刹车，而不是隔离用的白名单：未被列出的每个数据源仍然可用。它只会收窄已经启用的能力 —— `SAP_ALLOW_DATA_PREVIEW` / `SAP_ALLOW_FREE_SQL` 门禁在*它之前*运行，因此它绝不可能启用数据访问。启用后，ARC-1 只接受其固定的 ABAP 解析器能证明是一条完整静态 `SELECT`/`WITH` 的 SQL；它会拒绝 ABAP 注释、主机/动态数据源、特权/客户端/连接子句、关联路径、`SELECT SINGLE`、调用方 `INTO` 目标、格式错误的语法、经典 DDIC 视图、CDS 表函数以及带过滤的 `TABLE_CONTENTS`。Join、union、子查询、CTE、参数化的 CDS 根以及层级数据源均受支持。请使用结构化的 `TABLE_QUERY` 做过滤读取。**黑名单模式会执行额外的 SAP 元数据请求，设计上就更慢**；它没有跨请求缓存，因此每个请求都会重新校验实时谱系，而元数据检查与后续的数据 POST 之间并非事务性原子。被直接屏蔽的数据源会在零次 SAP 调用的前提下被拒绝。在主体传播下，缺少元数据授权的调用方可能会对 SAP 本身允许的查询收到 `DATA_LINEAGE_UNRESOLVED`。屏蔽 ARC-1 内部使用的表会禁用读取它的功能（参见[授权与角色](authorization.md#实验性数据源黑名单)中的影响矩阵）。扩展的通用 `ctx.http.get()` 调用不在此边界内。该设置在多目标模式下是全局的。为空/未设置时保持现有行为，且不产生新的元数据调用。请把 SAP 角色和 CDS DCL 作为主要管控手段，并独立应用 SAP Note 3772411。

API key profile 说明：`developer`、`developer-data` 和 `developer-sql` profile 无论 `SAP_ALLOWED_PACKAGES` 如何，都刻意被限制为 `$TMP`。若要通过 API key 向 Z 包写入，请使用范围收窄的 `admin` key 配合较窄的服务端 `SAP_ALLOWED_PACKAGES`，或改用 OIDC/XSUAA 获得按用户的权限范围。

### 内部分类（面向 ARC-1 开发者）

ARC-1 在内部使用 `OperationType` 枚举对每个 action 进行分类：Read、Search、Query、FreeSQL、Create、Update、Delete、Activate、Workflow、Test、Lock、Intelligence、Transport。这决定了 `checkOperation()` 处的安全检查。该枚举是**内部**的——管理员通过 `SAP_ALLOW_*` 标志和 `SAP_DENY_ACTIONS` 配置，而不是直接配置该枚举。

`(tool, action) → (scope, opType)` 的映射位于 [src/authz/policy.ts](https://github.com/arc-mcp/arc-1/blob/main/src/authz/policy.ts)。`npm run validate:policy` 会断言 `src/handlers/schemas.ts` 中的每个 action 都有对应的策略条目。

| Op 类型 | 面向管理员的标志 | 示例 action |
|---|---|---|
| Read | （始终允许） | `SAPRead`（TABLE_CONTENTS/TABLE_QUERY 除外）、`SAPSearch`、以及许多其他 |
| Search / Intelligence / Test / Lock | （始终允许） | `SAPSearch`、`SAPNavigate`、`SAPLint`、`SAPContext`、单元测试、内部 CRUD 锁 |
| Query | `SAP_ALLOW_DATA_PREVIEW` | `SAPRead(type=TABLE_CONTENTS/TABLE_QUERY)`、`SAPQuery(action=long_text/application_log)` |
| FreeSQL | `SAP_ALLOW_FREE_SQL` | `SAPQuery(action=sql)`；省略 action 同样表示 SQL |
| Create / Update / Delete / Activate / Workflow | `SAP_ALLOW_WRITES` | `SAPWrite`、`SAPActivate`、FLP 变更 |
| Transport | `SAP_ALLOW_WRITES` + `SAP_ALLOW_TRANSPORT_WRITES` | `SAPTransport.create`/`release`/`release_recursive`/`delete`/`remove_object`/`reassign` |

---

## 服务器运行时

ARC-1 自身监听 MCP 流量的方式。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--transport` | `SAP_TRANSPORT` | `stdio` | `stdio`（通过 stdin/stdout 的子进程）或 `http-streamable`（长驻 HTTP 服务器）。Docker 镜像默认将其覆盖为 `http-streamable`。 |
| `--server-name` | `ARC1_SERVER_NAME` | `arc-1` | 在 MCP `initialize` 握手中公布的服务器名称。运行多个 ARC-1 实例时，为每个直连实例指定唯一名称，这样客户端就能推导出目标专属的工具前缀，而不会产生数字碰撞后缀。 |
| `--system-label` | `ARC1_SYSTEM_LABEL` | 空 | 所连接 SAP 系统的可选可读标签（例如 `ERP production (read-only)`）。它会被规范化为单行，长度上限 160 个字符，并前置到单目标 MCP 指令中，这样即使客户端用不透明的连接器 ID 替换握手名称，模型仍能区分各实例。在多目标模式下会被忽略，该模式下以目标感知的指令为准。 |
| `--http-addr` | `ARC1_HTTP_ADDR` / `SAP_HTTP_ADDR` | `0.0.0.0:8080` | HTTP streamable 的绑定地址。使用 `127.0.0.1:3000` 可限制为仅本机。`SAP_HTTP_ADDR` 是旧的回退名称。 |
| `--max-http-request-bytes` | `ARC1_MAX_HTTP_REQUEST_BYTES` | `102400`（100 KiB） | 未压缩的 MCP JSON 正文的最大值，包含 Copilot 的 `/authorize` 别名；整数 1–16777216（16 MiB）。超限正文返回 JSON 413。其他 JSON/form 端点仍保持 100 KiB。准入与内存限制参见 [HTTP request bodies](#http-请求正文)。 |
| `--port` | `ARC1_PORT` | `8080` | 只需改端口时的更简单替代方案。若两者都设置，它优先于 `ARC1_HTTP_ADDR` 中的端口。有效范围 `1–65535`。 |
| `--ui[=MODE]` | `ARC1_UI` | `off` | 实验性的只读浏览器控制台。`off` 禁用它。`local` 在 `ARC1_UI_ADDR` 上启动一个回环 sidecar UI，供 stdio/Claude 类本地使用。`web` 在 HTTP 服务器上挂载 `/ui` 和 `/ui/api/*`，并要求管理员 API key、OIDC 或 XSUAA 认证。`true` 对 stdio 映射为 `local`，对 HTTP 映射为 `web`。 |
| `--ui-addr` / `--ui-port` | `ARC1_UI_ADDR` / `ARC1_UI_PORT` | `127.0.0.1:8711` | `ARC1_UI=local` 的绑定地址。本地模式必须保持在回环地址上；若要暴露给 Docker 或 CF，请使用 `ARC1_UI=web` 配合 `SAP_TRANSPORT=http-streamable`。 |
| `--ui-open` | `ARC1_UI_OPEN` | `false` | 启动后在系统浏览器中打开本地 sidecar UI。仅供开发机使用。 |
| `--allowed-origins` | `ARC1_ALLOWED_ORIGINS` | （空） | 面向**基于浏览器**的 MCP 客户端的逗号分隔 CORS 白名单。仅精确匹配（不允许通配符——响应会设置 `Access-Control-Allow-Credentials: true`）。预检请求允许 MCP 协议头（`mcp-session-id`、`mcp-protocol-version`、`last-event-id`）。为空则完全禁用 CORS。原生客户端（Claude Desktop / Cursor / VS Code Copilot / Copilot Studio）无需此设置。参见 [security-guide.md §11](security-guide.md#11-网络安全)。 |
| `--allowed-client-ips` | `ARC1_ALLOWED_CLIENT_IPS` | （空） | **仅限 SAP BTP Cloud Foundry。** 逗号分隔的 IPv4/IPv6 地址和 CIDR 网段，只有它们可以访问 ARC-1；其他所有调用方都会收到 `403`，`/health` 除外。为空则关闭；条目无效或列表不适用于 Cloud Foundry 时启动失败。它是认证之前的一层额外防护，不能替代认证。配置、规则与限制：[客户端 IP 白名单](security-guide.md#客户端-ip-白名单sap-btp-cloud-foundry需显式启用)。 |
| — | `ARC1_PUBLIC_URL` | （自动取自 `VCAP_APPLICATION`，否则为绑定主机:端口） | ARC-1 在 OAuth 元数据中公布的公开 URL（issuer、`authorize`/`token`/`register`/`revoke` URL、受保护资源元数据、`WWW-Authenticate` 头）。当 ARC-1 通过反向代理以不同主机名或基路径前缀访问时必须设置——否则 MCP 客户端会收到指向底层主机的元数据并绕过代理。支持路径前缀（例如 `https://gateway.example.com/arc1`）；well-known 端点也在该前缀下提供。尾部斜杠会被去除。与 XSUAA 配合使用时，还需注册[准确的公开回调](xsuaa-setup.md#自定义公开-url)。 |
| `--max-concurrent` | `ARC1_MAX_CONCURRENT` | `10` | 同时在途的 SAP HTTP 请求上限，**全服务器跨所有用户**（非按客户端计）。一个共享的 `Semaphore` 会管控每个 `AdtClient`，包括按用户的 PP 客户端。在 `429`/`503` 时遵循 `Retry-After`（上限 60 秒，仅重试一次）。请按 `rdisp/wp_no_dia` 评估容量。参见[限流指南](rate-limiting.md)。 |
| `--max-datapreview-response-bytes` | `ARC1_MAX_DATAPREVIEW_RESPONSE_BYTES` | `2097152`（2 MiB） | 一次完整工具调用中成功的数据预览响应累计配额，包含自动查询分块和内部表读取。按 UTF-8/字符串转换之前的解压传输字节计数。超出后失败并返回 `DATA_RESPONSE_TOO_LARGE`；请降低 `maxRows`、减少列数，或使用限定性且不重叠的键范围 `WHERE` 重试。`maxRows` 另有 10,000 的单独上限，但宽行可能远早于达到该字节上限。 |
| `--max-concurrent-data-results` | `ARC1_MAX_CONCURRENT_DATA_RESULTS` | `2` | 进程级数据结果调用并发上限，跨单目标、PP、pinned 和 aggregate 路由统一适用。FIFO 租约会一直持有到 SAP 取数、XML 解析、工具结果序列化和终态审计完成，而普通的源码/元数据读取不使用它。如果要提高字节配额，请先评估受限的峰值 RSS，并通常按比例调低此值。 |

两个数据结果相关的数值都必须是正的十进制安全整数。显式为空、格式错误、
小数、带符号、零、负数、指数形式或不安全的取值都会导致启动失败；`0` 不是
关闭开关。两者乘积会作为原始正文准入包络记录（默认 4 MiB），但
该乘积并非堆内存保证，因为 XML 解析和 JSON 序列化会放大内存占用。
在 BTP Cloud Foundry 上，调高任一数值之前请先参考
[数据预览内存估算模型与参数表](btp-administration.md#数据预览的内存容量规划)。

UI 属于实验性功能，默认关闭，且在 v1 中仅供查看：脱敏后的配置、安全/认证状态、功能探测状态、缓存计数/来源元数据，以及近期的脱敏审计事件。它不暴露写操作、配置变更、缓存变更、功能探测，也不暴露缓存的 ABAP 源码正文。在 HTTP 模式下，除非配置了管理员 API key、OIDC 或 XSUAA 认证，否则 ARC-1 会拒绝 `ARC1_UI=web`；并且每个 `/ui/*` 路由都要求带 `admin` scope 的 bearer token。当 `ARC1_UI=off` 时，不会挂载任何 `/ui` 静态或 API 路由。在 BTP CF 上，使用 `mta-ui-approuter.mtaext` 通过 SAP AppRouter 进行浏览器登录。

ARC-1 还通过 [helmet](https://helmetjs.github.io/) 为每个 HTTP 响应设置标准的浏览器安全头（HSTS、CSP、X-Frame-Options、COOP 等）。这些始终开启，没有关闭它们的标志。完整列表与理由参见[安全指南 §11](security-guide.md#11-网络安全)。

### HTTP 请求正文

MCP POST 请求要求提供 `application/json` 正文，并在 ARC-1 配置的限制内完成解析。
没有可解析正文的请求返回 JSON **415**。请发送非空的 JSON
消息以及标准的 `Content-Type` 头。

JSON 和 form 请求正文必须**不压缩**，包括已认证的 MCP 和
公开的 OAuth 请求。不支持的 `Content-Encoding` 返回 JSON **415**，
并附带 `Accept-Encoding: identity`；请改发纯 JSON 或 form 字段。这不会
改变响应压缩或出站的 `SAP_GZIP_DATAPREVIEW_BODY`。

在解析之前，JSON 请求会按其 `Content-Length` 预留额度，上限为配置的
限额。长度未知时预留全部限额。只有超过 100 KiB 的预留才计入共享的
32 MiB 预算；超出额度的请求收到带 `Retry-After` 的 **503**。
较小的已声明正文仍可用。准入先于编码检查执行，因此分块传输或
较大的编码请求可能在编码被拒绝之前、于容量已满时收到 503。

预留额度在响应完成或连接断开时结束。断开的工具调用可能
在调度完成前仍保留其输入，因此这是准入限额，而非
实时内存上限。较慢的未认证上传可能占用大正文容量：请
设置代理的正文/读取超时，并在提高限额前测量内存。

### 限流

三个限流旋钮分别覆盖 OAuth HTTP 边缘、MCP HTTP 边缘和按用户的 MCP 配额。
上面的 `ARC1_MAX_CONCURRENT` 是独立的 SAP 侧并发控制。威胁模型、
容量测算、共享的多目标配置档以及审计事件参考，请参见
[限流指南](rate-limiting.md)。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--auth-rate-limit` | `ARC1_AUTH_RATE_LIMIT` | `20` | **第 1 层 OAuth。** 对 `/register`、`/authorize`、`/token`、`/revoke` 以及回调请求的按 IP 每分钟上限。当 `ARC1_MCP_HTTP_RATE_LIMIT` 未设置时，MCP 上限仍按 `max(值 × 30, 600)` 推导。设为 `0` 可禁用 OAuth 限流（仅在带限流反向代理时使用）。 |
| — | `ARC1_MCP_HTTP_RATE_LIMIT` | 未设置（推导得出） | **第 1 层 MCP。** 进程级的按 IP 上限，由单目标、pinned、aggregate 和 Copilot JSON-RPC `/authorize` 流量共享。未设置时保持 `max(ARC1_AUTH_RATE_LIMIT × 30, 600)`；`0` 显式禁用该 MCP 边缘限流器；正整数则替换推导结果。 |
| `--rate-limit` | `ARC1_RATE_LIMIT` | `0`（禁用） | **第 2 层。** 按用户的 MCP 工具调用上限，单位为每分钟请求数。默认为**关闭**——第 2 层出厂即为禁用，多用户部署的运维人员通过设置正值来选择启用（典型值：`60` = 每用户持续 1 请求/秒）。用户键的查找顺序为 `userName → email → sub → preferred_username → clientId → '__anon__'`（`resolveRateLimitUserKey()`）。Stdio 模式（无用户身份）不受限。命中时：MCP 工具错误 `{error:'rate_limited',retryAfter,message}` + `mcp_rate_limited` 审计事件——**而非** HTTP 429（以保留 agent 循环的重试语义）。 |

---

## 缓存

ARC-1 通常用 ETag 对缓存的源码进行重新验证；一次激活可能会让其已提升的草稿在无需 GET 的情况下短暂可用，但在 `SAP_PP_ENABLED=true` 时绝不会如此（混合 PP/API key 实例同样如此）。参见[缓存安全](caching.md#安全)。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--cache` | `ARC1_CACHE` | `auto` | `auto` 表示所有传输方式都使用进程内内存缓存。`memory` = 仅进程内，重启后丢失。`sqlite` = 跨重启持久化，指向同一文件的多个进程共享，并且属于显式选择加入，因为它会静态存储源码正文。`none` = 完全禁用缓存（每次读取都打到 SAP）。 |
| `--cache-file` | `ARC1_CACHE_FILE` | `.arc1-cache.db` | `ARC1_CACHE=sqlite` 时的 SQLite 文件路径。首次使用时创建。 |

!!! warning "`ARC1_CACHE=sqlite` 会以明文静态存储 SAP 源码"
    默认的 `ARC1_CACHE=auto` 模式不会创建 SQLite 缓存文件。如果你显式设置 `ARC1_CACHE=sqlite`，缓存会在 `.arc1-cache.db` 中以未加密的形式保存完整的 ABAP 源码。ARC-1 会创建并修复缓存 DB 与文件审计接收端（`ARC1_LOG_FILE`），并设置仅所有者可读写的文件权限（`0600`），但这并不等于加密。对于涉及知识产权敏感的系统，请保持 `ARC1_CACHE=auto`/`memory` 或 `none`，或者把持久化文件放在加密卷上并限制访问权限。

---

## 日志与可观测性

ARC-1 的所有日志都输出到 **stderr**，以保持 stdout 专供 MCP JSON-RPC 使用。切勿在代码库内部使用 `console.log`。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--log-file` | `ARC1_LOG_FILE` | — | 额外的审计事件文件接收端路径。它接收所有审计级别，与 stderr 的详细程度无关。 |
| `--log-level` | `ARC1_LOG_LEVEL` | `info` | 取值为 `debug` / `info` / `warn` / `error` 之一。过滤 stderr 上的日志输出，包括审计事件。不影响文件接收端、UI 审计缓冲区或 BTP Audit Log 类别。`SAP_VERBOSE=true` / `--verbose` 会强制使用 `debug`。 |
| `--log-format` | `ARC1_LOG_FORMAT` | `text` | `text`（人类可读）或 `json`（每行一个 JSON 对象——便于投送到 ELK / Loki / CF 日志聚合器）。 |
| `--minimal-errors` | `ARC1_MINIMAL_ERRORS` | stdio 为 `false`，HTTP 为 `true` | 为 `true` 时，面向客户端的工具错误会隐藏 SAP 诊断细节，例如锁持有者、传输 ID、T100 变量和授权对象名称。HTTP 部署默认使用最小错误模式，因为它们通常被共享或可远程访问；stdio 则保留详细的本地诊断信息。服务端的审计日志仍保留请求关联信息和状态数据；如需完整诊断，请使用 SAP 原生日志或可信的管理员重试。仅在受信任的调试会话中才设置 `ARC1_MINIMAL_ERRORS=false`。 |
| `--verbose` | `SAP_VERBOSE` | `false` | 即使配置了其他日志级别，也强制输出 debug 级别的 stderr 日志。为 false 时适用 `--log-level` / `ARC1_LOG_LEVEL`（默认 `info`）。不改变文件或 BTP Audit Log 接收端的选择。 |
| — | `ARC1_LOG_HTTP_DEBUG` | `false` | 当值为 `"true"` 时，在 `http_request` 审计事件上捕获 HTTP 请求/响应正文字段和请求头。敏感请求头（`Authorization`、`Cookie`、CSRF token）会立即脱敏；载荷正文长度受限，并在写入接收端前统一脱敏。**不要在生产环境启用**——它仍会增大日志量并记录载荷大小/时序元数据。**布尔解析不一致：** 与其他布尔项不同，此项只接受字面字符串 `"true"`——`"1"` **不**生效。 |

---

## ABAP 功能开关

每个开关控制一项依赖 SAP 的功能。全部默认为 `auto`：单目标部署在启动时探测，而发现式的多目标在 SAP 工具调用期间按需探测。`off` 会跳过该功能的探测并将其禁用；`on` 会跳过探测并假定该功能可用。

依赖功能的处理程序会使用解析后的可用性，但并非每个不可用的 action 都会从工具列表中移除。功能开关不能替代实例的 action 策略或 Cloud Connector 资源映射。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--feature-abapgit` | `SAP_FEATURE_ABAPGIT` | `auto` | abapGit ADT 桥接（`/sap/bc/adt/abapgit/*`）。与 abapGit 通信的 `SAPGit` action 必需。 |
| `--feature-gcts` | `SAP_FEATURE_GCTS` | `auto` | gCTS Git 后端（`/sap/bc/cts_abapvcs/*`）。与 gCTS 通信的 `SAPGit` action 必需。 |
| `--feature-rap` | `SAP_FEATURE_RAP` | `auto` | RAP 行为定义、服务、草稿。对 BDEF/SRVD/SRVB 执行 `SAPWrite` 以及 RAP 专用的代码智能和预检工具所必需。 |
| `--feature-ui5` | `SAP_FEATURE_UI5` | `auto` | UI5 应用开发工具（通用）。 |
| `--feature-ui5repo` | `SAP_FEATURE_UI5REPO` | `auto` | UI5 ABAP Repository OData 服务，供 `SAPRead` 类型 `BSP_DEPLOY` 读取已部署应用的元数据。 |
| `--feature-flp` | `SAP_FEATURE_FLP` | `auto` | FLP `PAGE_BUILDER_CUST` OData 服务，供 `SAPManage` 的 FLP 目录/分组/磁贴读取和变更使用。 |
| `--feature-transport` | `SAP_FEATURE_TRANSPORT` | `auto` | CTS 传输端点。`SAPTransport` 必需（即使是读取）。 |
| `--feature-hana` | `SAP_FEATURE_HANA` | `auto` | 在系统特性中报告 HANA 可用性。 |

旧的 `--feature-amdp` 和 `SAP_FEATURE_AMDP` 仍被接受，但会给出警告并忽略。AMDP 类仍然使用常规的类工具。

`auto` 对每个功能只探测一个端点。HTTP 502/503/504 表示可用性未知；它
不会被缓存为该功能存在的证据。2xx 响应以及旧的未列出错误（包括 400/405/429/500）计为存在；
401/403/404 计为不可用。在单目标 `/mcp` 上，可用
`SAPManage` 配 `action: "features"` 检查缓存结果。发生启动期故障后，使用 `action: "probe"` 或重启
以刷新结果。发现式目标还会应用额外的
[认证控制](multi-target-administration.md#basic-共享身份控制)；
`SAPManage` 不属于它们的工具面。

HANA 检测还会检查已安装的 HANA/S/4HANA/BW/4HANA 组件。ADT 发现中的 NHI（Native HANA
Integration）集合**不能**证明存在 HANA：非 HANA 系统同样会
公布它们。当 HANA 探测和组件检查都未能确认时，`hana.available` 为
`false`，且消息显示 "not confirmed"；这并不标识实际的数据库。
对于元数据无法确认的已知 HANA 系统，请显式设置 `SAP_FEATURE_HANA=on`。
在已知的非 HANA 系统上使用 `off` 禁用该报告。此标志不会启用 SQL 或数据访问。

对于限制较严的 BTP Cloud Connector 映射，`gcts`、`flp` 和 `ui5repo` 的探测路径位于
`/sap/bc/adt` 之外。`examples/btp/` 下的三个跟踪配置档将这些功能设为 `off`；在
将它们改为 `auto` 或 `on` 之前，请参见
[Cloud Connector 路径参考](btp-destination-setup.md#cloud-connector-url-路径参考)。

---

## 代码质量关卡

可选的写入前校验层以及工具/Schema 选择。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--lint-before-write` | `SAP_LINT_BEFORE_WRITE` | `true` | 在每次 `SAPWrite` 之前对源码正文运行 `@abaplint/core`。语法错误会阻止写入；警告会追加到响应中（不阻止写入）。为 `false` 时跳过 lint——写入直接进入激活/保存往返流程。某些对象类型（例如带结构化签名的 `FUNC` 源码）无论此标志如何都豁免 lint。 |
| `--abaplint-config` | `SAP_ABAPLINT_CONFIG` | —（使用内置预设） | 自定义 `abaplint.jsonc` 的路径。未设置时，ARC-1 会根据探测到的系统类型构建预设配置（BTP 用 cloud-strict，本地部署用 relaxed）。自定义配置具有完全优先级。 |
| `--check-before-write` | `SAP_CHECK_BEFORE_WRITE` | `false` | 参见[授权与安全](#授权与安全)——在保存前增加一次服务端 ADT 语法检查往返。与 `lint-before-write` 属于不同层（该选项会访问 SAP，lint 在本地运行）。 |
| `--tool-mode` | `ARC1_TOOL_MODE` | `standard` | `standard` 暴露 12 个基于意图的工具（Schema 载荷受 CI 预算约束）。`hyperfocused` 暴露单个通用的 `sap` 工具（约 200 tokens），在内部完成所有分发。对于 token 严重受限的 LLM 客户端（例如 GPT-4o-mini、Copilot Studio），请使用 `hyperfocused`。 |
| `--schema-nullable-optionals` | `ARC1_SCHEMA_NULLABLE_OPTIONALS` | `auto` | 控制可选的 `SAPWrite` JSON Schema 字段是否输出为可空联合类型（`type: ["string","null"]`）。`auto` 目前解析为 `off`，并记录 MCP 客户端信息以供将来加入白名单。`off` 保持拒绝联合类型的客户端所需的便携式普通 Schema（GitHub Copilot IDE、Gemini CLI、Cursor/Foundry 风格的转换器）。`on` 是面向 OpenAI/Azure 严格模式函数 Schema 的显式兼容性逃生舱，这些 Schema 需要可空可选字段以避免编造枚举值（[#360](https://github.com/arc-mcp/arc-1/issues/360)）。仅在确认目标客户端接受可空联合类型后才使用 `on`；它可能导致受 [#520](https://github.com/arc-mcp/arc-1/issues/520) 影响的客户端出问题时。

解析器报错也可能反映 abaplint 语法不受支持。对于已存在的对象，请在改动 SAP 可接受的代码之前，
先用 `SAPRead(type="SYNTAX", objectType, name, source)` 检查完整的
候选源码。若确认是解析器缺陷，标准写入可在单次调用中使用 `lintBeforeWrite=false`；pinned 写入
需要管理员审核 lint 策略。若只想让 `parser_error` 变为提示性级别，管理员可以
在 `SAP_ABAPLINT_CONFIG` 指向的 JSON 文件中加入 `{"rules":{"parser_error":{"severity":"Warning"}}}`。
该文件必须存在于已部署的应用中。这是实例级设置，不会放宽结构性的
解析器错误。`SAP_CHECK_BEFORE_WRITE` 仍是非阻断性的反馈。

---

## IDE 导航

[VS Code 导航](ide-integration.md#vs-code-配合-sap-adt) 使用本地 SAP
ADT MCP 解析器，不需要 ARC-1 链接设置或目标映射头。下面的选项
仅用于 Eclipse 展示；它们绝不选择 SAP 连接，也不授予任何权限。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--ide-links` | `ARC1_IDE_LINKS` | `off` | `eclipse` 在单独的文本块中启用最多八个链接。HTTP 模式还要求每个请求带上 `Arc1-Ide-Client: eclipse`。源码/JSON 保持不变；不会产生额外的 SAP 调用。 |
| `--ide-system-id` | `ARC1_IDE_SYSTEM_ID` | — | 真实的三字符 SAP SID（大写、以字母开头），stdio/HTTP 下的单目标 Eclipse 链接必需。多目标使用所选目标的 `sap-sysid`，并拒绝全局值。SID 不保证与本地项目精确匹配。 |

---

## 扩展（FEAT-61）

加载你自己的 `Custom_*` 工具（[扩展框架](extensions.md)）。插件是**受信任的
进程内代码**——启用前请先阅读该页上的安全说明。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--plugins` | `ARC1_PLUGINS` | —（无） | 扩展插件的 **绝对本地路径**列表（CSV），在启动时加载。每个条目要么是 `.js` 代码插件（指向构建后的模块，例如 `/abs/dist/index.js`），要么是一个裸的 `*.tool.json` 清单。**不是** npm 包名；**不做** `$HOME`/shell 展开（请使用具体的绝对路径）。空条目会被去除并忽略。加载是**快速失败**的——插件格式错误、名称冲突或路径非绝对路径都会拒绝服务器启动；在 POSIX 上，非所有者/全局可写的文件也会被拒绝。Windows 部署依赖 Windows ACL 来保护插件路径。v1 中插件的读取是开放的（GET/HEAD）；非 ADT（OData/ICF）写入和具名类/报表执行是独立的、默认关闭的选择加入项（`SAP_ALLOW_PLUGIN_RAW_WRITES` / `SAP_ALLOW_PLUGIN_EXECUTE`）；ADT 对象写入仍属于 v2。 |
| `--allow-plugin-execute` | `SAP_ALLOW_PLUGIN_EXECUTE` | `false` | 选择加入：允许插件工具**执行 ABAP 类或报表**（`ctx.run.classRun` / `ctx.run.programRun`）。除非此值为 `true` **且** `SAP_ALLOW_WRITES=true` **且** 工具声明了 `write` scope，否则一律拒绝。使用独立开关，这样启用内置写入时绝不会悄悄授予插件代码执行能力。仅 `true`/`1` 会启用；`false`/空保持关闭。 |
| `--allow-plugin-raw-writes` | `SAP_ALLOW_PLUGIN_RAW_WRITES` | `false` | 选择加入：允许插件工具向**非 ADT** 路径（OData `/sap/opu/odata/…`、自定义 ICF `/sap/bc/http/…`）**写入**（`ctx.http.post`/`put`/`delete`）。除非此值为 `true` **且** `SAP_ALLOW_WRITES=true` **且** 工具声明了 `write` scope，否则一律拒绝。对 `/sap/bc/adt/…` 对象端点的写入**始终**被拒绝（原始写入不执行 `SAP_ALLOWED_PACKAGES` 约束——那属于 v2 的 `ctx.write` 词汇表）。`SAP_ALLOWED_PACKAGES` 不约束 OData/ICF 调用。仅 `true`/`1` 会启用。 |

---

## v0.7 中已移除（将导致启动失败）

ARC-1 会检测到这些旧标识符，并带着迁移提示退出。升级前请先替换：

| 已移除 | 替代方案 |
|---|---|
| `SAP_READ_ONLY` | `SAP_ALLOW_WRITES`（取值相反——设为 `true` 以启用写入） |
| `SAP_BLOCK_DATA` | `SAP_ALLOW_DATA_PREVIEW`（取值相反） |
| `SAP_BLOCK_FREE_SQL` | `SAP_ALLOW_FREE_SQL`（取值相反） |
| `SAP_ENABLE_TRANSPORTS` | `SAP_ALLOW_TRANSPORT_WRITES` + `SAP_ALLOW_WRITES=true` |
| `SAP_ENABLE_GIT` | `SAP_ALLOW_GIT_WRITES` + `SAP_ALLOW_WRITES=true` |
| `SAP_ALLOWED_OPS` / `SAP_DISALLOWED_OPS` | `SAP_DENY_ACTIONS` |
| `ARC1_PROFILE` | 各个 `SAP_ALLOW_*` 标志（参见[配方](#配方)） |
| `ARC1_API_KEY`（单个） | `ARC1_API_KEYS="key:profile"` |

完整迁移指南：[updating.md](updating.md#v07-授权重构破坏性变更)。

---

## 另请参见

- [配置优先级](configuration-precedence.md)——CLI 与环境变量与 `.env` 的关系，以及在 npx / 本地 / Docker / BTP 下有哪些差异。
- [授权与角色](authorization.md)——三层模型、scope 语义、能力要求。
- [企业认证](enterprise-auth.md)——第 A 层 / 第 B 层共存矩阵。
- [`.env.example`](https://github.com/arc-mcp/arc-1/blob/main/.env.example)——带行内注释的分组模板。
- 启动时的有效配置：ARC-1 在每次启动时都会记录 `auth: MCP=[…] SAP=[…]` 以及一行安全摘要。如有疑问，请先看这里。
