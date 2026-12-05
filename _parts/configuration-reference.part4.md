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
| `--max-http-request-bytes` | `ARC1_MAX_HTTP_REQUEST_BYTES` | `102400`（100 KiB） | 未压缩的 MCP JSON 正文的最大值，包含 Copilot 的 `/authorize` 别名；整数 1–16777216（16 MiB）。超限正文返回 JSON 413。其他 JSON/form 端点仍保持 100 KiB。准入与内存限制参见 [HTTP request bodies](#http-request-bodies)。 |
| `--port` | `ARC1_PORT` | `8080` | 只需改端口时的更简单替代方案。若两者都设置，它优先于 `ARC1_HTTP_ADDR` 中的端口。有效范围 `1–65535`。 |
| `--ui[=MODE]` | `ARC1_UI` | `off` | 实验性的只读浏览器控制台。`off` 禁用它。`local` 在 `ARC1_UI_ADDR` 上启动一个回环 sidecar UI，供 stdio/Claude 类本地使用。`web` 在 HTTP 服务器上挂载 `/ui` 和 `/ui/api/*`，并要求管理员 API key、OIDC 或 XSUAA 认证。`true` 对 stdio 映射为 `local`，对 HTTP 映射为 `web`。 |
| `--ui-addr` / `--ui-port` | `ARC1_UI_ADDR` / `ARC1_UI_PORT` | `127.0.0.1:8711` | `ARC1_UI=local` 的绑定地址。本地模式必须保持在回环地址上；若要暴露给 Docker 或 CF，请使用 `ARC1_UI=web` 配合 `SAP_TRANSPORT=http-streamable`。 |
| `--ui-open` | `ARC1_UI_OPEN` | `false` | 启动后在系统浏览器中打开本地 sidecar UI。仅供开发机使用。 |
| `--allowed-origins` | `ARC1_ALLOWED_ORIGINS` | （空） | 面向**基于浏览器**的 MCP 客户端的逗号分隔 CORS 白名单。仅精确匹配（不允许通配符——响应会设置 `Access-Control-Allow-Credentials: true`）。预检请求允许 MCP 协议头（`mcp-session-id`、`mcp-protocol-version`、`last-event-id`）。为空则完全禁用 CORS。原生客户端（Claude Desktop / Cursor / VS Code Copilot / Copilot Studio）无需此设置。参见 [security-guide.md §11](security-guide.md#11-network-security)。 |
| `--allowed-client-ips` | `ARC1_ALLOWED_CLIENT_IPS` | （空） | **仅限 SAP BTP Cloud Foundry。** 逗号分隔的 IPv4/IPv6 地址和 CIDR 网段，只有它们可以访问 ARC-1；其他所有调用方都会收到 `403`，`/health` 除外。为空则关闭；条目无效或列表不适用于 Cloud Foundry 时启动失败。它是认证之前的一层额外防护，不能替代认证。配置、规则与限制：[客户端 IP 白名单](security-guide.md#client-ip-allowlist-sap-btp-cloud-foundry-opt-in)。 |
| — | `ARC1_PUBLIC_URL` | （自动取自 `VCAP_APPLICATION`，否则为绑定主机:端口） | ARC-1 在 OAuth 元数据中公布的公开 URL（issuer、`authorize`/`token`/`register`/`revoke` URL、受保护资源元数据、`WWW-Authenticate` 头）。当 ARC-1 通过反向代理以不同主机名或基路径前缀访问时必须设置——否则 MCP 客户端会收到指向底层主机的元数据并绕过代理。支持路径前缀（例如 `https://gateway.example.com/arc1`）；well-known 端点也在该前缀下提供。尾部斜杠会被去除。与 XSUAA 配合使用时，还需注册[准确的公开回调](xsuaa-setup.md#custom-public-url)。 |
| `--max-concurrent` | `ARC1_MAX_CONCURRENT` | `10` | 同时在途的 SAP HTTP 请求上限，**全服务器跨所有用户**（非按客户端计）。一个共享的 `Semaphore` 会管控每个 `AdtClient`，包括按用户的 PP 客户端。在 `429`/`503` 时遵循 `Retry-After`（上限 60 秒，仅重试一次）。请按 `rdisp/wp_no_dia` 评估容量。参见[限流指南](rate-limiting.md)。 |
| `--max-datapreview-response-bytes` | `ARC1_MAX_DATAPREVIEW_RESPONSE_BYTES` | `2097152`（2 MiB） | 一次完整工具调用中成功的数据预览响应累计配额，包含自动查询分块和内部表读取。按 UTF-8/字符串转换之前的解压传输字节计数。超出后失败并返回 `DATA_RESPONSE_TOO_LARGE`；请降低 `maxRows`、减少列数，或使用限定性且不重叠的键范围 `WHERE` 重试。`maxRows` 另有 10,000 的单独上限，但宽行可能远早于达到该字节上限。 |
| `--max-concurrent-data-results` | `ARC1_MAX_CONCURRENT_DATA_RESULTS` | `2` | 进程级数据结果调用并发上限，跨单目标、PP、pinned 和 aggregate 路由统一适用。FIFO 租约会一直持有到 SAP 取数、XML 解析、工具结果序列化和终态审计完成，而普通的源码/元数据读取不使用它。如果要提高字节配额，请先评估受限的峰值 RSS，并通常按比例调低此值。 |

两个数据结果相关的数值都必须是正的十进制安全整数。显式为空、格式错误、
小数、带符号、零、负数、指数形式或不安全的取值都会导致启动失败；`0` 不是
关闭开关。两者乘积会作为原始正文准入包络记录（默认 4 MiB），但
该乘积并非堆内存保证，因为 XML 解析和 JSON 序列化会放大内存占用。
在 BTP Cloud Foundry 上，调高任一数值之前请先参考
[数据预览内存估算模型与参数表](btp-administration.md#data-preview-ram-sizing)。

UI 属于实验性功能，默认关闭，且在 v1 中仅供查看：脱敏后的配置、安全/认证状态、功能探测状态、缓存计数/来源元数据，以及近期的脱敏审计事件。它不暴露写操作、配置变更、缓存变更、功能探测，也不暴露缓存的 ABAP 源码正文。在 HTTP 模式下，除非配置了管理员 API key、OIDC 或 XSUAA 认证，否则 ARC-1 会拒绝 `ARC1_UI=web`；并且每个 `/ui/*` 路由都要求带 `admin` scope 的 bearer token。当 `ARC1_UI=off` 时，不会挂载任何 `/ui` 静态或 API 路由。在 BTP CF 上，使用 `mta-ui-approuter.mtaext` 通过 SAP AppRouter 进行浏览器登录。

ARC-1 还通过 [helmet](https://helmetjs.github.io/) 为每个 HTTP 响应设置标准的浏览器安全头（HSTS、CSP、X-Frame-Options、COOP 等）。这些始终开启，没有关闭它们的标志。完整列表与理由参见[安全指南 §11](security-guide.md#11-network-security)。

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

