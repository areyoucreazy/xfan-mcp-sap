### 共享 SAP 登录有效期与凭据轮换

单目标 HTTP 部署会在多次工具调用之间复用共享身份的 SAP 登录 Cookie 和 CSRF 令牌（#871）。每次调用仍会获得全新的对象/包缓存以及独立的
Scope 限制。JWT 主体传播客户端和多目标客户端不会获得这一共享传输层。

单目标的 Cloud Connector 主体传播在 `SAP-Connectivity-Authentication` 携带有效期已知的 JWT 时，会复用每位用户**自己的**登录。
不同的凭据或路由会获得独立的登录。复用最长持续十分钟或至凭据过期（以先到者为准）；该池最多保留 500 个条目。
其他 PP 认证模式和多目标路由保持请求级局部。在 stderr/文件审计日志中，成功的 `auth_pp_created` 事件会把 `transportReuse` 报告为
`pooled-new`、`pooled-reused` 或 `request-local`，不会暴露凭据。这里跟踪的是传输层，而非 SAP 登录：被复用的传输层在 SAP 结束会话后仍可能需要重新登录。

这减少了重复登录。SAP 的未使用会话上限与 [#1085](https://github.com/arc-mcp/arc-1/issues/1085) 中的症状相符，但该部署的根本原因仍需 SAP 侧确认。
在冷启动登录期间，其他调用会等待它的首个响应。会话重置可能中断另一次调用的 CSRF 引导；写入上下文仍保持独立。

**传输层续期：**一旦某个传输层已有十分钟，新的 HTTP 请求会获得一个替代品。已创建的请求仍保留旧的，
因此锁定/保存/解锁以及延迟返回的响应仍然匹配。传输层年龄使用单调时钟计算。续期可能增加认证/CSRF 请求和延迟；
具体量取决于工作负载。`ARC1_MAX_CONCURRENT` 限制的是并发的 SAP 请求数，而不是每分钟登录次数。Stdio 现有的传输层有效期不变。

**改密码不等于撤销会话。** 替换操作会丢弃运行时 Cookie 并重新读取 `SAP_COOKIE_FILE`，但可能重新加载同一个仍然有效的票据。
`SAP_COOKIE_STRING` 和在启动时解析出的 Destination 凭据不会热重载。SAP 可以在不校验随附 Basic 密码的情况下接受已配置的会话 Cookie 或 SSO 票据；
已存在的请求也可能超过十分钟才失效。因此续期并不是一个固定的凭据撤销截止时间。
参见 SAP 的 [HTTP 安全会话文档](https://help.sap.com/saphelp_gbt10/helpdata/en/c9/71e72f422b455993c47b132c408ef5/content.htm)。

对于计划中的技术用户凭据轮换，请更新 ARC-1 已配置的凭据或共享 Destination，并重启**每一个实例**，
使后续调用使用新配置。仍然有效的会话可能在续期前掩盖凭据过期；此后反复被拒绝的登录可能按 SAP 配置的策略锁死该技术账户。
普通请求可能会重试认证一次，而被拒绝的 CSRF 引导可能在首次尝试时就中止。

需要紧急撤销时，请先停止通过 ARC-1 的访问，并让 SAP 管理员终止受影响的 HTTP 安全会话（SM05），
按系统的事件处理流程处理未完成的 SSO 票据。重启 ARC-1 会丢弃其内存中的 Cookie；这并不能撤销已复制到别处的票据。
如果使用了开发用 SSO 桥接，也要一并替换已配置的 Cookie 文件/字符串。ARC-1 现有的 401 恢复不是撤销机制，
也不保证能自动恢复一次写入。对于主体传播，请在 SAP 中锁定该用户并终止其 HTTP 安全会话（SM05）。
仅解除映射可能留下已签发的 SSO 票据仍可使用；仅结束会话则允许仍被授权的用户重新登录。
也要撤销 BTP 侧的访问权；已签发的令牌和已准入的调用可能仍然有效。

SAP 推荐 `login/create_sso2_ticket=3` 以在不签发登录票据的情况下签发断言票据，但传统的 SSO 使用方可能需要 `2`。
请让 SAP 负责人单独评估该全局设置；更改签发方式不会撤销已有票据。参见
[SAP 的票据配置指南](https://help.sap.com/saphelp_scm700_ehp02/helpdata/en/4e/0a0e6dbce42287e10000000a15822b/content.htm)。

在多次调用中，SAP 看到的是共享的技术用户。请使用 ARC-1 的按调用审计记录做 MCP 用户归因，
或在 SAP 必须分别授权和审计每位人员时使用主体传播。

### Destination Service

BTP Destination Service 集中管理 SAP 连接信息和凭据。ARC-1 在运行时解析 Destination。
共享用户的 Destination 使用 `SAP_BTP_DESTINATION`，BTP ABAP 的按用户 Destination 使用 `OAuth2UserTokenExchange`。
当本地部署的共享启动 Destination 与 PrincipalPropagation Destination 必须分开时，使用 `SAP_BTP_PP_DESTINATION`。

如果 Cloud Connector 使用路径级白名单，请包含 ARC-1 功能所需的非 ADT OData 路由，尤其是：
- `/sap/opu/odata/UI2/PAGE_BUILDER_CUST` —— 用于 FLP 启动页管理（`SAPManage` 的 FLP 操作）
- `/sap/opu/odata/UI5/ABAP_REPOSITORY_SRV` —— 用于 UI5 ABAP Repository 元数据读取

详细的配置步骤：

- [XSUAA 配置](xsuaa-setup.md) —— 角色模板、角色集合、xs-security.json
- [主体传播配置](principal-propagation-setup.md) —— Cloud Connector、CERTRULE、按用户 Destination
- [BTP Destination 配置](btp-destination-setup.md) —— Destination Service 配置
- [授权与角色：BTP XSUAA 角色模板](authorization.md#btp-xsuaa-role-templates) —— 角色到 Scope 的映射

---

## 8a. 分层速率限制

ARC-1 内置三层相互独立的速率限制，各层针对不同的威胁：

- **第 1 层 —— HTTP 边缘**（按 IP，`express-rate-limit`）。OAuth 端点使用 `ARC1_AUTH_RATE_LIMIT`（默认 `20/min/IP`）。所有 MCP 路由形态共用同一个 MCP HTTP 值：未设置时取 `max(OAuth × 30, 600)`，而 `ARC1_MCP_HTTP_RATE_LIMIT` 可以替换该值，或用 `0` 显式禁用。中间件在 bearer 认证之前运行，返回带 `Retry-After` 和 RFC 9331 响应头的 HTTP `429`。
- **第 2 层 —— 按用户 MCP 配额**（按用户令牌桶，`rate-limiter-flexible`）。在 `handleToolCall` 顶部应用。防止某个开发人员失控的 LLM 独占共享信号量。返回带结构化 `retryAfter` 的 MCP 工具错误（而非 HTTP 429），以便代理循环正确退避。只有一个环境变量：`ARC1_RATE_LIMIT` —— **默认关闭**，多用户部署按需启用（典型：`60/min/user`）。
- **第 3 层 —— 面向 SAP 的共享信号量**（服务器级 FIFO 队列）。整个进程共用一个 `Semaphore`，所有 `AdtClient` 实例共享，包括按用户的 PP 客户端。将并发 SAP HTTP 请求数限制在 `ARC1_MAX_CONCURRENT`（默认 `10`）—— 是真正的服务器级限制，而非按用户。遵循 SAP/BTP 网关在 `429`/`503` 时给出的 `Retry-After`（重试一次，上限 60 秒）。超出的请求排队等待；不会拒绝。

三层都是按实例计算且在内存中的。对第 1 + 2 层而言，多实例攻击者的成本是 `N × limit` —— 这是无状态部署特性下可接受的权衡。

完整的运维视角（威胁模型、针对 `rdisp/wp_no_dia` 的容量测算、故障排查决策树、逐层退出方式），参见[速率限制指南](rate-limiting.md)。设计依据：[ADR-0004](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0004-layered-rate-limiting.md)。

## 9. 审计日志

ARC-1 通过三种接收端类型发出结构化审计事件。stderr 会以解析出的日志级别（`ARC1_LOG_LEVEL`，默认 `info`；`SAP_VERBOSE=true` 强制为 `debug`）或更高级别打印事件。
已配置的文件接收端接收所有审计级别，BTP Audit Log 接收端则独立于该级别转发下述安全/数据类别。如果 stderr 是你唯一的审计目的地，请保持 `info` 以保留工具调用事件。

| 接收端 | 启用方式 | 输出 |
|------|-----------|--------|
| **Stderr** | 始终启用 | 以 JSON 行输出到 stderr |
| **文件** | 设置 `--log-file` / `ARC1_LOG_FILE` | 以 JSON 行追加到文件 |
| **BTP Audit Log** | 从完整的 X.509 `auditlog` premium 绑定自动检测 | 分类的安全和数据事件发送到 BTP Audit Log Service v2 API |

Audit Log 要求服务实例和绑定两侧都使用 X.509。不完整的绑定会记录一条 `ERROR` 并被跳过；投递失败最多每分钟记录一次 `WARN`，不会导致工具调用失败。参见[配置](btp-cloud-foundry-deployment.md#optional-btp-audit-log-sink)和
[证书轮换](btp-administration.md#audit-log-certificate-rotation)。

### 记录哪些内容

| 事件 | 说明 |
|-------|-------------|
| `tool_call_start` | 工具名称和经集中脱敏的参数。源码和内容类参数（`source`、`content`、`oldContent`、`newContent`、`proposalUserContent`、`fixedValues`、`messages`、`shortTexts`、`parameters`，任何层级均包括 `batch_create` 对象）会被替换为 `[REDACTED content <n> chars]`，从不记录也从不哈希（摘要会让日志读取者能确认猜测的短值）。SQL 文本和过滤器仍会记录，但会被截断。 |
| `tool_call_end` | 工具、耗时、成功/错误状态、错误类别，以及集中脱敏后的结果大小/预览。 |
| `http_request` | SAP HTTP 方法、ADT 路径、状态和耗时。可选的调试请求体/响应头会经集中脱敏；认证响应体从不记录。 |
| `data_response_limited` | 成功或重试的响应超过了配置的数据预览字节上限。包含工具、上限/实际字节数、端点类别、排队等待时间、请求 ID，以及在适用时的所选目标/身份；绝不含 SQL 或响应体。 |
| `http_csrf_fetch` | 调试级别的 CSRF 探测响应：方法、端点、HTTP 状态、耗时、会话模式和上下文 Cookie 是否存在。`success` 表示该响应提供了可用令牌；探测失败也可能通过回退路径恢复。存在性包含重置标记；但它并不能证明上下文有效。不含令牌/Cookie 值或请求体。 |
| `auth_scope_denied` | 授权拒绝某次调用时的工具、所需 Scope 以及调用方拥有的 Scope。 |
| `mcp_route_denied` | 某个多目标 MCP 路由在工具分发前以 `403` 拒绝了已认证的调用方：`route`（`pinned-mcp`/`aggregate-mcp`）、`reason`（`missing_scope` 或 `user_token_required`）、已知时的用户/客户端 ID 以及请求 ID。绝不含目标、路径、令牌或请求体。 |
| `auth_pp_created` | 创建按用户的 Principal Propagation ADT 客户端时成功或失败。 |
| `auth_shared_created` | Basic 金丝雀检查之后共享技术用户认证成功。包含工具和 `identity: "shared"`。 |
| `target_resolution_failed` | 多目标 ID/注册表解析失败。包含工具和安全的 `errorCode`。 |
| `pp_exchange_failed` | SAP 调用之前的按用户 Destination/令牌交换失败。包含工具和安全的 `errorCode`。 |
| `shared_auth_failed` | 共享 Basic 凭据准备或金丝雀检查失败。包含工具和安全的 `errorCode`。 |
| `cloud_connector_access_denied` | Cloud Connector 未暴露或不允许所选目标。包含工具和安全的 `errorCode`。 |
| `sap_service_unavailable` | 必需的 SAP/ICF 服务处于非激活或不可用状态。包含工具和安全的 `errorCode`。 |
| `sap_authentication_failed` | SAP 拒绝了所选的按用户或共享身份。包含工具和安全的 `errorCode`。 |
| `sap_authorization_failed` | SAP 认证了该身份但拒绝了该操作。包含工具和安全的 `errorCode`。 |
| `target_policy_denied` | 实例/目标策略拒绝了所选目标的操作。包含工具和安全的 `errorCode`。 |
| `data_source_policy_decision` | 实验性数据源策略允许或拒绝了某次查询。包含决策 ID、直接数据源、策略指纹以及元数据工作计数器（包括拒绝之前解析的图节点）；拒绝记录还包含原因和 `executed=false`。允许记录在数据 POST 之前就记下授权，因此它并不声称已执行；请用随后的 `http_request` 事件检查提交情况和结果。 |
| `safety_blocked` | 安全上限阻断了某次操作；包含该操作和安全的原因。 |
| `server_start` | 服务器版本、传输层、写入上限、已配置目标 URL 的指示信息，以及可用时的进程 ID。 |
| `activation_preaudit_completed` | 两阶段 SAP 激活预审计的结果、引用计数和各阶段耗时。 |
| `oauth_client_registered` | 仅 XSUAA：铸造了新的 DCR `client_id`（`/register`）。包含 ID 长度、重定向 URI 数量和解析出的重定向主机。 |
| `oauth_client_registration_rejected` | 仅 XSUAA：DCR 注册被拒绝。包含客户端名称、可用时解析出的回调主机，以及原因；不含提交的路径、查询参数或凭据。 |
| `oauth_client_lookup_failed` | 仅 XSUAA：某个 `client_id` 解析失败。`reason` ∈ {`unknown_prefix`, `malformed`, `bad_signature`, `invalid_payload`, `expired`}。有助于发现伪造/探测行为。 |
| `oauth_redirect_uri_registered` | 仅 XSUAA：某个重定向 URI 在 `/authorize` 处匹配了手工客户端策略，并被加入 ARC-1 的内存客户端元数据。XSUAA 服务配置保持不变。 |
| `oauth_redirect_uri_rejected` | 仅 XSUAA：某个未获批准的重定向 URI 在 `/authorize` 处被拒绝；有助于检测拦截尝试或客户端配置错误。 |
| `cors_rejected` | 某个浏览器请求因其 `Origin` 头不在 `ARC1_ALLOWED_ORIGINS` 中而被拦截。包含 origin、方法、路径。有助于发现配置错误的浏览器客户端或探测行为。 |
| `client_ip_rejected` | [客户端 IP 白名单](#client-ip-allowlist-sap-btp-cloud-foundry-opt-in) 以 `403` 拒绝了某个请求。包含 `reason`（[含义](#when-a-request-is-refused)）、平台上报的地址（`clientIp`）、方法和路径。不会发送到 BTP Audit Log，因为无凭据的调用方可以随意触发它。 |
| `auth_rate_limited` | OAuth 或 `/mcp` 端点上的**第 1 层**速率限制拒绝（按 IP）。包含端点、IP、`limitPerMinute`。参见[速率限制指南](rate-limiting.md)。 |
| `mcp_rate_limited` | 按用户 MCP 工具配额上的**第 2 层**速率限制拒绝。包含用户、工具、`limitPerMinute`、`retryAfterMs`。MCP 客户端收到的是带 `retryAfter` 的工具错误（而非 HTTP 429）。 |

每条记录都包含 `timestamp`、`level` 和 `event`。同一次 MCP 工具调用内的事件共享同一个
`requestId`；已认证的调用在可用时还会加上 `user` 和 `clientId`。被选中的多目标
调用还会加上 `destination`、公开的 `target` 和 `identity`（`per-user` 或 `shared`）。Destination
凭据、bearer 令牌、Cookie、授权头以及其他密钥值在写入任何接收端之前都会经过集中脱敏。

OAuth 生命周期事件可通过 stderr（受日志级别约束）和已配置文件接收端获取。BTP Audit Log 接收端目前不转发这些事件。
