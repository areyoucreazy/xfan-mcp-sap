# 配置参考

ARC-1 读取的每一个环境变量和 CLI 参数，按其所配置的内容以及运行时实际产生的作用分组。

本页是扁平化的参考。关于思维模型（三层授权、权限范围语义），请从[授权与角色](authorization.md)开始。关于在 `npx` / 本地 / Docker / BTP 下*取值来源*，请见[配置优先级](configuration-precedence.md)。

带内联注释的完整分组模板见 [`.env.example`](https://github.com/arc-mcp/arc-1/blob/main/.env.example)。

---

## 小节

1. [取值如何解析](#how-values-are-resolved) —— 优先级摘要
2. [SAP 连接](#sap-connection) —— URL、client、语言、TLS、系统类型、ABAP release
3. [认证](#authentication) —— Layer B（ARC-1 → SAP）与 Layer A（MCP 客户端 → ARC-1）
4. [授权与安全](#authorization-and-safety) —— 允许哪些工具调用
5. [服务器运行时](#server-runtime) —— 传输层、绑定地址、CORS、并发
6. [缓存](#caching) —— 请求驱动的源码与依赖缓存
7. [日志与可观测性](#logging-and-observability) —— 日志文件、级别、格式、HTTP 调试
8. [ABAP 功能开关](#abap-feature-toggles) —— abapGit、gCTS、RAP、UI5、HANA、FLP
9. [代码质量门禁](#code-quality-gates) —— 写入前 lint/check、abaplint 配置、工具/模式模式
10. [扩展](#extensions-feat-61) —— `ARC1_PLUGINS`、插件代码执行选择启用

---

## 取值如何解析

```
CLI flag   >   process.env   >   .env file (in CWD)   >   built-in default
```

`process.env` 涵盖 shell 导出、`docker run -e`、`cf set-env`，以及 mcp.json 中的 `env` 块（因为该块会成为 MCP 客户端派生出的子进程的环境）。`.env` 通过 dotenv 加载，且**只补齐尚未设置的键** —— 它绝不覆盖已有的环境值。

关于按部署模式划分的完整说明（npx vs 本地 vs Docker vs BTP，以及 mcp.json 的 `env` 对基于 `url` 的远程连接毫无作用这一坑），请见[配置优先级](configuration-precedence.md)。

**布尔值。** 大多数布尔参数接受 `"true"` 或 `"1"`。有一个例外：`ARC1_LOG_HTTP_DEBUG` 只接受 `"true"`（[已知不一致](#logging-and-observability)）。

**逗号分隔列表。** `SAP_ALLOWED_PACKAGES`、`SAP_ALLOWED_TRANSPORTS`、`SAP_DENY_ACTIONS`、`SAP_BLOCKED_DATA_SOURCES`、`ARC1_ALLOWED_ORIGINS` 和 `ARC1_ALLOWED_CLIENT_IPS` 按 `,` 切分并做 `.trim()`。请为对 shell 敏感的条目加引号（`*`、`$TMP`、通配符字符）：`-e SAP_ALLOWED_PACKAGES='Z*,$TMP'`。在 `.env` 文件中则不需要额外引号。

---

## SAP 连接

连通 SAP 系统所需的最低配置。这些都不影响允许哪些工具调用 —— 那属于[授权与安全](#authorization-and-safety)一节。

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
源码以及扩展的业务载荷。请尽可能对 SAP 使用 HTTPS。[Docker 证书挂载](docker.md#self-signed-or-internal-ca-certificates)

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

完整的共存矩阵见 [enterprise-auth.md](enterprise-auth.md#coexistence-matrix)。下面是每个环境变量的作用。

携带凭据的参数出于兼容性仍保留，但不要在 argv 中传递密码、cookie 字符串、
API key、令牌或内联的 service key JSON：shell 历史、进程列表和 CI 日志都可能
保留它们。请使用下面展示的环境变量或受保护的文件形式，并由你的
密钥存储填充。

### Layer B — ARC-1 → SAP

请选择一种主要方法。组合相互冲突的方法（例如 basic + cookies + PP）会在启动时快速失败，除非设置了某个变通开关。

