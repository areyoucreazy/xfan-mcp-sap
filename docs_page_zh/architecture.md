# ARC-1 架构

本页面向管理员、集成方以及未来的维护者，说明 ARC-1 是如何拼装起来的。
重点在于用户请求所走的运行时路径、保护 SAP 的安全管控，
以及扩展服务器时需要查看的代码区域。

如需查阅所有开关的平铺列表，见[配置参考](configuration-reference.md)。
如需确切的工具输入，见[工具参考](tools.md)。如需授权方面的做法，
见[授权与角色](authorization.md)。

## 当前模型

| 领域 | 当前架构 |
| ---- | -------------------- |
| 运行时 | 基于 Node.js 22.19+ 的 TypeScript MCP 服务器，以 npm 包和 Docker 镜像分发。 |
| 核心实现 | 现有 SAP API 加 TypeScript；不内置报表/类执行、直接 RFC 或自定义 ABAP 辅助程序。这类能力属于扩展。用户 ABAP 开发和专门的 ATC/Unit 工作流仍受支持。参见 [ADR-0009](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0009-abap-execution-and-rfc-belong-in-extensions.md)。 |
| MCP 传输层 | 面向本地客户端的 `stdio`，以及面向托管/服务器部署的 `http-streamable`。 |
| 工具面 | 标准模式暴露 12 个基于意图的工具。Hyperfocused 模式暴露一个 `SAP` 工具。 |
| SAP 访问 | `/sap/bc/adt/*` 下的 ADT REST API，外加用于 UI5、Git、FLP 和诊断的若干 OData/工具端点。 |
| MCP 认证 | HTTP 模式支持 API key 档位、OIDC JWT 和 XSUAA OAuth 代理模式。Stdio 依赖本地进程信任。 |
| SAP 身份 | 共享 SAP 凭据、BTP ABAP 服务密钥 OAuth、BTP Destination，或按用户的主体传播。 |
| 安全 | 服务端的选择性开启标志构成天花板。用户作用域和 SAP 授权只能进一步收窄。 |
| 缓存 | 默认对所有传输层使用由请求驱动的内存缓存；SQLite 持久化需显式开启。通过 `If-None-Match` / `ETag` 做服务端校验的新鲜度判断（激活后有一段短时例外）。参见[缓存系统](caching.md)。 |
| 可观测性 | 结构化日志和审计事件输出到 stderr，可选文件 sink，以及可选的 BTP Audit Log sink。 |

## 高层架构

```mermaid
flowchart TB
    subgraph Clients["MCP clients"]
        Claude[Claude / Claude Code]
        IDE[Cursor / VS Code / Gemini CLI]
        Copilot[Copilot Studio]
        Other[Other MCP clients]
    end

    subgraph Transport["ARC-1 transport"]
        Stdio[stdio]
        HTTP[Streamable HTTP<br/>/mcp + /health]
    end

    subgraph Auth["HTTP auth layer"]
        ApiKey[API-key profiles<br/>ARC1_API_KEYS]
        OIDC[OIDC JWT validation<br/>issuer + audience + JWKS]
        XSUAA[XSUAA OAuth proxy<br/>MCP auth endpoints + PRM]
    end

    subgraph Server["MCP server"]
        ListTools[Tool listing<br/>feature-aware + scope-pruned]
        Handler[Tool call handler<br/>policy + Zod + audit]
        Tools[12 intent tools<br/>or 1 hyperfocused SAP tool]
    end

    subgraph Policy["Authorization and safety"]
        ActionPolicy[ACTION_POLICY<br/>scope + operation type]
        Deny[SAP_DENY_ACTIONS]
        Safety[Safety config<br/>allow* flags + allowlists]
    end

    subgraph Runtime["Runtime services"]
        Cache[Cache layer<br/>memory / SQLite]
        Probe[Startup probes<br/>features + discovery map]
        Audit[Audit sinks<br/>stderr / file / BTP Audit Log]
    end

    subgraph ADT["SAP client layer"]
        Facade[AdtClient facade<br/>read/search/query]
        Modules[ADT modules<br/>CRUD, devtools, codeintel,<br/>diagnostics, transport, Git, FLP]
        HttpClient[ADT HTTP client<br/>CSRF, cookies, sessions,<br/>MIME negotiation, retries]
    end

    subgraph SAP["SAP landscape"]
        ADTAPI[SAP ADT REST API]
        BTP[BTP Destination / Connectivity / Cloud Connector]
        ABAP[BTP ABAP Environment OAuth]
    end

    Claude & IDE & Copilot & Other --> Stdio
    Claude & IDE & Copilot & Other --> HTTP
    HTTP --> Auth
    Auth --> Server
    Stdio --> Server
    ListTools --> Tools
    Handler --> ActionPolicy --> Deny --> Safety
    Handler --> Cache
    Handler --> Audit
    Handler --> Facade --> Modules --> HttpClient
    Probe --> ListTools
    Probe --> HttpClient
    Cache --> Facade
    HttpClient --> ADTAPI
    HttpClient --> BTP --> ADTAPI
    HttpClient --> ABAP --> ADTAPI
```

## 请求流程

一次工具调用在有意设计下会被把关多次。ARC-1 尽可能提前拦截，
随后 SAP 仍会用 SAP 用户身份执行最终的授权检查。

```mermaid
sequenceDiagram
    participant Client as MCP client
    participant HTTP as HTTP auth layer
    participant Server as MCP server
    participant Policy as ACTION_POLICY + denyActions
    participant Safety as Effective safety config
    participant Handler as Intent handler
    participant ADT as ADT client
    participant SAP as SAP system

    Client->>HTTP: POST /mcp tool call
    alt HTTP auth configured
        HTTP->>HTTP: API key match or JWT validation
        HTTP-->>Server: authInfo with scopes
    else stdio or explicitly enabled unauthenticated HTTP
        HTTP-->>Server: no authInfo
    end

    Server->>Server: Startup auth preflight check
    alt Principal propagation enabled and JWT available
        Server->>Server: Create per-user ADT client from BTP Destination
    end

    Server->>Server: Normalize args (strip null/empty GPT-pollution, drop inapplicable include)
    Server->>Policy: Check required scope and SAP_DENY_ACTIONS
    Policy-->>Server: allow or deny
    Server->>Server: Zod input validation
    Server->>Safety: Derive effective safety from server ceiling + user scopes/profile
    Server->>Handler: Route by tool and action/type
    Handler->>ADT: High-level operation
    ADT->>ADT: checkOperation/checkPackage/checkTransport/checkGit
    ADT->>SAP: ADT HTTP request
    SAP-->>ADT: SAP response or SAP auth error
    ADT-->>Handler: Parsed result
    Handler-->>Server: Tool result
    Server-->>Client: MCP result
```

重要不变量是：

```text
Effective permission = server safety ceiling AND user scope/profile AND SAP authorization
```

用户角色永远无法扩大该 ARC-1 实例被配置为允许的范围。
如果 `SAP_ALLOW_WRITES=false`，即使拥有 `admin` 作用域也没有任何用户可以写入。

### 请求流程中的限流层

三层限流在不同阶段把关请求流程：

- **第 1 层** 在任何认证中间件之前运行于 HTTP 边缘（`express-rate-limit` 按 IP 作用于 `/register`、`/authorize`、`/token`、`/revoke`、`/mcp`）。匿名探测会在任何实际工作发生前被 HTTP `429` 拒绝。
- **第 2 层** 在 `handleToolCall` 顶部运行，在 `authInfo` 可用之后、作用域/Zod/安全检查之前。按用户的令牌桶返回一个 MCP 工具错误（而非 HTTP 429），以便 LLM 代理循环退避。
- **第 3 层** 是 ADT HTTP 客户端内部的服务端全局 `Semaphore`——为所有用户（共享 + 按用户 PP）限制并发 SAP 请求数。遵循 SAP 或 BTP 网关在 `429`/`503` 时返回的 `Retry-After`。

参见[限流指南](rate-limiting.md)和 [ADR-0004](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0004-layered-rate-limiting.md)。

## 工具列出流程

工具列出是动态的。用户应把暴露出的 schema 视为服务器
当前的能力视图，而不是从文档抄来的静态契约。

```mermaid
sequenceDiagram
    participant Client as MCP client
    participant Server as MCP server
    participant Probe as Startup probe cache
    participant Tools as Tool definitions
    participant Policy as Scope/deny pruning

    Client->>Server: tools/list
    Server->>Probe: Read cached features (never waits)
    Probe-->>Server: Features + ADT discovery map, or nothing yet
    Server->>Tools: Build standard or hyperfocused tool schema
    alt authInfo present
        Server->>Policy: Remove actions/types missing scope or denied by policy
    end
    Server-->>Client: Available tools and input schemas
    opt stdio, once the startup probe finishes
        Server-->>Client: notifications/tools/list_changed
        Client->>Server: tools/list (now feature-adjusted)
    end
```

`tools/list` 绝不会阻塞等待 SAP。MCP 客户端会按自己的节奏取消它（Cline 大约在
5 秒时取消），而针对真实系统的功能探针可能耗时更久，这此前会让那些
客户端完全拿不到任何工具。在探针结果就绪之前，答案仅基于配置构建，
并且是探针所得工具面的**超集**——可能列出某个最终发现该系统并不支持的工具，
但绝不会遗漏任何工具。服务器会声明 `tools.listChanged`，并在 stdio 下于发现完成时发出
`notifications/tools/list_changed`，以便客户端重新获取收窄后的
列表。忽略该通知的客户端会保留超集，不受支持的调用则以类型化错误失败。
在 HTTP 下每个请求都会构建自己的服务器，因此它的首次 `tools/list` 已经反映了
缓存的探针结果。

工具 schema 也会适应后端和配置：

- `ARC1_TOOL_MODE=standard` 暴露意图工具。
- `ARC1_TOOL_MODE=hyperfocused` 暴露一个带 `action` 路由器的 `SAP` 工具。
- BTP 模式会隐藏或改写 BTP ABAP Environment 中不可用的经典对象类型。
- 写操作仅在相关服务端开关启用时出现。
- `SAPGit` 仅在检测到 gCTS 或 abapGit、或被强制开启时出现。
- `SAPTransport` 出现，除非传输层功能被强制关闭。

## 工具面

标准模式把大量 ADT 端点归组为 12 个基于意图的工具。

| 工具 | 意图 | 说明 |
| ---- | ------ | ----- |
| `SAPRead` | 读取 ABAP 对象、DDIC 元数据、系统信息、UI5/BSP 文件、API 状态、修订版本。 | `TABLE_CONTENTS` 需要数据预览权限。 |
| `SAPSearch` | 对象搜索和源码搜索。 | 源码搜索取决于后端支持。 |
| `SAPWrite` | 创建、更新、删除、方法手术、RAP 批量/脚手架操作。 | 仅在写操作启用时注册。 |
| `SAPActivate` | 激活对象以及发布/取消发布服务绑定。 | 仅在写操作启用时注册。 |
| `SAPNavigate` | 定义、引用、补全、层次结构。 | 某些 ADT 读取端点使用 POST。 |
| `SAPQuery` | 已保存的 SAPscript 长文本或自由格式 ABAP SQL。 | 长文本需要 `data` 作用域 + `SAP_ALLOW_DATA_PREVIEW`；SQL 需要 `sql` 作用域 + `SAP_ALLOW_FREE_SQL`。两个开关默认关闭。 |
| `SAPContext` | 依赖上下文、使用情况和 CDS 影响分析。 | 使用情况查询 SAP 的实时 where-used 索引。 |
| `SAPLint` | 本地 abaplint、格式化、格式化程序设置、写入前校验辅助工具。 | 修改格式化程序设置需要写权限。 |
| `SAPDiagnose` | 语法、单元测试、ATC、无头 CI ATC/AUnit、快速修复、dump、trace、网关错误、系统消息。 | 诊断读取仍可能执行后端检查。 |
| `SAPManage` | 功能探针、缓存统计、包、包移动、FLP 目录/组/磁贴操作。 | 读操作在只读模式下依然可见。 |
| `SAPTransport` | CTS 列出/获取/检查/历史以及变更操作。 | 写操作需要显式开启传输层写入。 |
| `SAPGit` | gCTS/abapGit 读取和受控的 abapGit 工作流；gCTS 变更处于隔离状态，无法核验的已接受 abapGit 变更会返回不完整。 | 由检测到的后端支持情况做功能门控。 |

Hyperfocused 模式把一个 `SAP` action 映射到相同的底层处理函数：

| `SAP` action | 委派给 |
| ------------ | ------------ |
| `read` | `SAPRead` |
| `search` | `SAPSearch` |
| `query` | `SAPQuery` |
| `write` | `SAPWrite` |
| `activate` | `SAPActivate` |
| `navigate` | `SAPNavigate` |
| `context` | `SAPContext` |
| `lint` | `SAPLint` |
| `diagnose` | `SAPDiagnose` |
| `transport` | `SAPTransport` |
| `git` | `SAPGit` |
| `manage` | `SAPManage` |

被委派到的具体工具/操作仍然执行真实的策略。实验性的实时关系和多目标模式需要标准工具；
它们无法通过 hyperfocused 模式获得。

## 认证与 SAP 身份

ARC-1 有两个彼此独立的认证问题：

| 问题 | 层次 | 当前选项 |
| -------- | ----- | --------------- |
| 谁在调用 ARC-1？ | MCP 客户端认证 | API key 档位、OIDC JWT、XSUAA OAuth 代理，或在可信的本地模式下不认证。 |
| ARC-1 在 SAP 中是谁？ | SAP 认证 | Basic 凭据、cookie、BTP ABAP 服务密钥 OAuth、BTP Destination，或主体传播。 |

### HTTP 认证模式

```mermaid
flowchart TD
    Request[HTTP /mcp request] --> AuthMode{Configured auth?}
    AuthMode -->|API keys| ApiKey[Exact bearer token match<br/>profile -> scopes + profile safety]
    AuthMode -->|OIDC| OIDC[JWT verify<br/>issuer + audience + JWKS]
    AuthMode -->|XSUAA| XSUAA[MCP OAuth proxy<br/>authorize/token/register metadata]
    AuthMode -->|None| Open[Startup refused unless<br/>ARC1_ALLOW_HTTP_NO_AUTH=true]

    ApiKey --> AuthInfo[authInfo.scopes]
    OIDC --> AuthInfo
    XSUAA --> AuthInfo
    Open --> NoAuth[No authInfo]

    AuthInfo --> ScopeCheck[Scope-aware runtime checks]
    NoAuth --> SafetyOnly[Server safety + SAP auth only]
```

API key 和 OIDC 模式要求客户端向
`/mcp` 发送 `Authorization: Bearer ...`。XSUAA 模式还通过 SDK 的认证
路由暴露 MCP OAuth 端点，其中包括针对 `/mcp` 的受保护资源元数据。在 `SAP_XSUAA_AUTH=true` 时，
如果 XSUAA 绑定无法加载，启动也会被拒绝。

### SAP 身份模式

```mermaid
flowchart TD
    ToolCall[Tool call] --> PP{Principal propagation?}
    PP -->|Enabled + JWT| UserDest[Lookup BTP Destination<br/>with X-User-Token]
    UserDest --> PerUser[Per-user ADT client<br/>SAP sees end user]
    PP -->|Disabled or permitted non-JWT request| Shared[Shared ADT client]
    UserDest -->|Lookup/auth failure| Refuse[Reject request]

    Shared --> SharedAuth{Shared SAP auth}
    SharedAuth --> Basic[Basic username/password]
    SharedAuth --> Cookie[Cookie file/string]
    SharedAuth --> Dest[BTP Destination]
    SharedAuth --> ServiceKey[BTP ABAP service-key OAuth]

    PerUser --> SAP[SAP ADT authorization]
    Basic --> SAP
    Cookie --> SAP
    Dest --> SAP
    ServiceKey --> SAP
```

启用主体传播后，如果 ARC-1 无法
构建按用户的 SAP 客户端，JWT 请求始终以失败关闭（fail closed）告终。除非显式设置 `SAP_PP_STRICT=true`，
否则 API key / 非 JWT 请求会继续走共享客户端，因为它们不进入 JWT PP 路径。
这种混合拓扑是受支持的。推荐拓扑设置 `SAP_PP_STRICT=true`，
并把 API key 自动化放在独立的非 PP 实例上运行，使用技术性 SAP 身份。

## 安全系统

服务端安全配置是该实例的硬天花板。它采用正向的选择性开启，
并且默认从最严格状态开始。

```mermaid
flowchart TD
    Request[Validated tool action] --> Denied{SAP_DENY_ACTIONS match?}
    Denied -->|Yes| BlockD[Blocked]
    Denied -->|No| Mutating{Mutation?}
    Mutating -->|Yes| Writes{SAP_ALLOW_WRITES=true?}
    Writes -->|No| BlockW[Blocked]
    Writes -->|Yes| Family{Transport/Git/Data/SQL family?}
    Mutating -->|No| Family

    Family -->|Table preview| Data{SAP_ALLOW_DATA_PREVIEW=true?}
    Family -->|Free SQL| Sql{SAP_ALLOW_FREE_SQL=true?}
    Family -->|Transport write| Transport{SAP_ALLOW_TRANSPORT_WRITES=true?}
    Family -->|Git write| Git{SAP_ALLOW_GIT_WRITES=true?}
    Family -->|Object/package write| Package{Package allowed?}
    Family -->|Plain read/search/nav| OK[Execute]

    Data -->|No| BlockData[Blocked]
    Sql -->|No| BlockSql[Blocked]
    Transport -->|No| BlockTransport[Blocked]
    Git -->|No| BlockGit[Blocked]
    Package -->|No| BlockPkg[Blocked]

    Data -->|Yes| OK
    Sql -->|Yes| OK
    Transport -->|Yes| OK
    Git -->|Yes| OK
    Package -->|Yes| OK
```

运行时策略集中在 `src/authz/policy.ts`。它把每个工具
action/type 映射到用户作用域和内部操作类型。`src/handlers/dispatch.ts`
在输入校验之前检查该策略，而 `src/server/server.ts`
在 `tools/list` 期间用同一套策略裁剪工具 schema。

## ADT 客户端与 HTTP 层

ADT 客户端层有意按领域拆分，以免主客户端门面
变成一个巨大的文件。

| 领域 | 主要文件 | 职责 |
| ---- | ---------- | -------------- |
| 客户端门面 | `src/adt/client.ts` | 读/搜索/查询方法以及共享客户端的构建。 |
| HTTP 传输 | `src/adt/http.ts` | CSRF token、cookie、有状态会话、认证头、重试、并发限制、MIME 协商。 |
| CRUD | `src/adt/crud.ts` | 锁定/创建/更新/删除/解锁流程。 |
| 激活与检查 | `src/adt/devtools.ts` | 语法、激活、preaudit 握手、单元测试、ATC、快速修复、PrettyPrinter。 |
| 代码智能 | `src/adt/codeintel.ts` | 定义、引用、where-used、补全。 |
| 诊断 | `src/adt/diagnostics.ts` | dump、trace、网关错误、系统消息。 |
| 传输层 | `src/adt/transport.ts` | CTS 列出/获取/检查/创建/发布/删除/重新指派/历史。 |
| Git | `src/adt/gcts.ts`、`src/adt/abapgit.ts` | gCTS 和 abapGit 操作。 |
| BTP | `src/server/server.ts`、`src/adt/oauth.ts`、`@arc-mcp/xsuaa-auth` | Destination Service、Connectivity 代理、BTP ABAP 服务密钥 OAuth。 |
| UI 工具 | `src/adt/ui5-repository.ts`、`src/adt/flp.ts` | UI5 仓库和 FLP 目录/组/磁贴操作。 |
| 解析 | `src/adt/xml-parser.ts` | ADT XML 和 Atom 响应解析。 |

所有 ADT 端点在发起 HTTP 请求前都必须由 `checkOperation()` 把关。
在相关场景下，写路径还会使用包、传输层或 Git 专属的检查。

有状态变更模式对锁定、修改和解锁使用同一个 ADT 会话：

```mermaid
sequenceDiagram
    participant Handler as SAPWrite handler
    participant HTTP as ADT HTTP client
    participant SAP as SAP ADT

    Handler->>HTTP: withStatefulSession()
    HTTP->>SAP: Lock object
    SAP-->>HTTP: Lock handle
    HTTP->>SAP: Modify source/metadata with lock handle
    SAP-->>HTTP: Update response
    HTTP->>SAP: Unlock object
    SAP-->>HTTP: Unlock response
    HTTP-->>Handler: Done
```

## 缓存、探针与审计

这些服务是横切式的，而不是绑定在某个工具上。

| 服务 | 主要文件 | 作用 |
| ------- | ---------- | ------------ |
| 缓存 | `src/cache/*` | 存储由请求派生的源码（按版本、带 SAP `ETag`）、以哈希为键的解析后契约/依赖名称、已发布的 API 元数据、功能组映射，以及按用户名的非活动对象列表。源码读取通常使用 `If-None-Match`；激活例外参见[缓存新鲜度](caching.md#源码新鲜度)。 |
| 实时 where-used | `src/handlers/where-used.ts` | 以当前调用者身份解析对象并查询 SAP 当前的 where-used 索引，用于 `SAPNavigate(references)` 和 `SAPContext(usages)`。 |
| 功能探针 | `src/adt/features.ts`、`src/probe/*` | 检测后端支持情况并构建用于工具 schema 和 MIME 协商的 ADT 发现映射。 |
| 上下文压缩 | `src/context/*` | 提取公开契约、CDS 依赖、方法级切片和紧凑的依赖上下文。 |
| 检查 | `src/lint/*` | 构建 ABAP lint 配置并运行本地 lint/格式化/写入前校验。 |
| AFF 校验 | `src/aff/*` | 为选定的创建/批量创建路径校验 ABAP File Format 元数据。 |
| 审计 | `src/server/audit.ts`、`src/server/sinks/*` | 发出工具、认证、HTTP、elicitation、激活和服务器生命周期审计事件。 |

## 部署模式

| 模式 | 传输层 | 典型 SAP 认证 | 最适合 |
| ------- | --------- | ---------------- | -------- |
| 本地开发者 | `stdio` | Basic 凭据、cookie 或 BTP ABAP 服务密钥 | 单个开发者使用本地 MCP 客户端。 |
| 共享 HTTP 服务器 | `http-streamable` | 共享的 Basic/cookie/destination 凭据 | 团队沙箱或受控的内部服务。 |
| 企业级 HTTP | `http-streamable` | OIDC/XSUAA 用于 MCP 认证，加上共享的 SAP 认证 | 带按用户 ARC-1 作用域的集中式 ARC-1。 |
| 带 SAP 身份的企业级 | `http-streamable` | XSUAA/OIDC 加上按用户的 BTP Destination 路径 | SAP 能看到真实终端用户；审计链路最强。 |
| BTP ABAP 本地 | `stdio` | 服务密钥 OAuth 配合浏览器登录/token 刷新 | 单个开发者直连 SAP BTP ABAP Environment。 |
| BTP ABAP on CF | `http-streamable` | XSUAA 加上 Destination `OAuth2UserTokenExchange` | 集中管理、无头、带按用户 SAP 身份的 BTP ABAP 访问。 |

使用 Destination Service 和 Cloud Connector 的 BTP Cloud Foundry 大致如下：

```mermaid
flowchart LR
    Client[MCP client] -->|"HTTPS + bearer token"| ARC1[ARC-1 on BTP CF]
    ARC1 -->|"Destination lookup"| DS[Destination Service]
    ARC1 -->|"Connectivity proxy"| CS[Connectivity Service]
    CS -->|"Secure tunnel"| CC[Cloud Connector]
    CC -->|"HTTP/HTTPS"| SAP[On-prem SAP ABAP]
```

启用主体传播时，ARC-1 使用用户的
JWT 执行 destination 查询，以便 Connectivity 技术栈能把用户身份传播到 SAP。

对于部署在 Cloud Foundry 上的 BTP ABAP Environment，同一条按用户 destination 路径改用
`OAuth2UserTokenExchange` 代替 Cloud Connector。Destination 服务
返回一个 ABAP 上下文的 bearer token，ARC-1 把该 token 发送给 ADT。

## 从哪里开始改代码

| 变更 | 从这里开始 |
| ------ | ---------- |
| 新增工具 action/type | `src/handlers/schemas.ts`、`src/authz/policy.ts`、`src/handlers/tools.ts`、`src/handlers/dispatch.ts` 以及对应的工具处理模块 |
| 新增 ADT 读取 | `src/adt/client.ts`，必要时在 `src/adt/xml-parser.ts` 中加解析器，处理函数在 `src/handlers/read.ts` |
| 新增变更操作 | `src/adt/` 中的领域模块，`src/adt/safety.ts` 中的安全检查，路由在 `src/handlers/write.ts`（或对应的工具处理函数） |
| 新增作用域或安全行为 | `src/authz/policy.ts`、`src/adt/safety.ts`、`src/server/server.ts` |
| 新增 HTTP 认证行为 | `src/server/http.ts`、`src/server/xsuaa.ts` |
| 新增 SAP 身份/BTP 行为 | `src/server/server.ts`、`src/adt/oauth.ts`、`@arc-mcp/xsuaa-auth` |
| 新增缓存行为 | `src/cache/*`、`src/context/*` |
| 新增诊断能力 | `src/adt/diagnostics.ts`、`src/handlers/diagnose.ts`、`src/handlers/tools.ts` |

新增 action 时，请保持这四个事实来源文件相互对齐：

1. `src/handlers/schemas.ts` 中的输入 schema
2. `src/authz/policy.ts` 中的用户/安全策略
3. `src/handlers/tools.ts` 中的工具描述/schema
4. 对应工具模块中的运行时处理函数（`src/handlers/read.ts`、`write.ts` 等——由 `src/handlers/dispatch.ts` 路由）

然后运行：

```bash
npm run validate:policy
npm run typecheck
npm test
```
