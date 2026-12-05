# ARC-1 日志分析指南

## 启用文件日志

设置 `ARC1_LOG_FILE` 环境变量以启用 JSON 行格式的审计日志：

```bash
# Local development
ARC1_LOG_FILE=/tmp/arc1-audit.jsonl npm run dev

# Docker
docker run --env-file .env -v /data/logs:/logs -e ARC1_LOG_FILE=/logs/arc1-audit.jsonl ghcr.io/arc-mcp/arc-1
# .env must include SAP connection settings and HTTP authentication, e.g. ARC1_API_KEYS

# BTP Cloud Foundry (in manifest.yml)
env:
  ARC1_LOG_FILE: /tmp/arc1-audit.jsonl
```

在 BTP Cloud Foundry 上，ARC-1 的 stderr 日志始终可通过 `cf logs arc1-mcp-server`
（实时）和 `cf logs arc1-mcp-server --recent`（缓冲）获取——不需要服务绑定。已废弃的
Application Logging Service（Kibana）**默认关闭**（SAP Note 3557260）；要重新启用见
[BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)，或使用 **SAP Cloud
Logging** 获得托管的可观测性栈。

## 日志级别

设置 `ARC1_LOG_LEVEL`（或 `--log-level`）为 `debug`、`info`、`warn` 或 `error`，以选择
记录器在 stderr 上打印的最低级别。默认为 `info`；
`SAP_VERBOSE=true` / `--verbose` 会强制使用 `debug`，即使已设置了其他级别。
Debug 包含 HTTP 请求和 CSRF 探测。请在 ARC-1 进程上设置该选项
并重启；在 CF 上，请使用 `.mtaext` 属性以获得持久设置。

在 `warn` 或 `error` 级别下，INFO 级别的工具调用审计事件在 stderr 上不可见。如果 stderr
是你唯一的审计目的地，请保持 `info`；或者配置一个独立的审计 sink。

文件审计输出独立于 stderr 级别；它记录的是已发出的审计事件，
而不是普通日志消息。E2E 运行会把它作为 `mcp-audit.ndjson` 保留在上传的日志目录中，
与 `mcp-server.log` 并列。CSRF 事件描述
每次探测：先 HEAD 400、后 GET 200 且拿到可用 token，是一个健康的回退。
如果两种有状态探测都返回 400，ARC-1 会不带会话头（`adtMode: unspecified`）重试一次发现 GET。
加锁和写请求仍是有状态的；
这种恢复无法修复丢失的 SAP 安全会话或锁。如果无头的 GET 也返回 400（`Service cannot be reached`），
请调查 [#1042](https://github.com/arc-mcp/arc-1/issues/1042)
和 [SAP_BASIS 816 的调查结论](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-09-27-sap-816-session-failures.md)。

## 事件类型

确切的事件清单和字段契约维护在
[安全指南：记录了什么](security-guide.md#记录哪些内容)中。重要的运维分组包括：

| 分组 | 事件 |
|-------|--------|
| 工具与 SAP HTTP 生命周期 | `tool_call_start`、`tool_call_end`、`http_request`、`http_csrf_fetch` |
| 授权与安全 | `auth_scope_denied`、`mcp_route_denied`、`safety_blocked`、`data_response_limited`、`auth_rate_limited`、`mcp_rate_limited` |
| 已选身份 | `auth_pp_created`、`auth_shared_created` |
| 多目标失败阶段 | `target_resolution_failed`、`pp_exchange_failed`、`shared_auth_failed`、`cloud_connector_access_denied`、`sap_service_unavailable`、`sap_authentication_failed`、`sap_authorization_failed`、`target_policy_denied` |
| 服务器/客户端协议 | `server_start`、OAuth/DCR 以及 CORS 事件 |

在可选启用的目标授权模式中，授权拒绝会包含 `targetAccessMode`、`grantMode`、
稳定的 `errorCode`，以及精确授权场景下的 `exactGrantCount`。这些是有界的运维
诊断信息，不是原始的授权列表。`targetAccessMode` 与 `Authorization` 头刻意区分开；
所有 sink 的凭据集中脱敏行为保持不变。

在一次已选定的多目标调用中，用 `requestId` 关联事件，用 `target`、`destination`
和 `identity` 标识所选的路由和身份模型。失败阶段事件还携带一个
安全的 `errorCode`；它们不包含 destination 凭据或 SAP 响应正文。

## 健康启动是什么样

部署（或本地运行）之后，**启动记录是确认 SAP
连通性和授权是否正常工作的最快方式**——在你发出任何工具调用之前。在 BTP Cloud Foundry 上，
用 `cf logs arc1-mcp-server --recent` 读取它（或在 BTP Cockpit 中该应用的 **Logs** 标签页）。

默认 `info` 级别下的健康启动看起来如下（真实输出，S/4HANA 2023 / ABAP
Platform 2025）：

```
INFO: [server_start] {"version":"0.9.x","transport":"stdio","allowWrites":...,"url":"http://your-sap:50000"}
INFO: ARC-1 starting {"version":"0.9.x","transport":"...","url":"..."}
INFO: SAP semaphore {"maxConcurrent":10,"scope":"server-wide"}
INFO: Object cache enabled {"mode":"auto",...}
INFO: ARC-1 MCP server running on stdio          # (or: "ARC-1 HTTP server started" on BTP)
INFO: Startup authentication/CSRF bootstrap succeeded; each tool still checks authorization. {"endpoint":"/sap/bc/adt/core/discovery"}
INFO: Authorization probe: object search access is available
INFO: Authorization probe: transport access is available
```

空的 HTTP 200 发现响应不算成功的引导。较旧的后端
可能使用 `/sap/bc/adt/discovery`；日志会记录提供 token 的那个端点。
如果两条路径都没有提供 token，启动会报告结果不确定，并保持 GET 读取可用。

### 两个绿灯信号

```
INFO: Authorization probe: object search access is available
INFO: Authorization probe: transport access is available
```

**这两行只确认了搜索和传输探测。** 如果你看到了它们，说明 ARC-1 到达了 SAP、
完成了认证，并且 SAP 用户可以检索仓库和读取传输——这是每次
工具调用赖以建立的基础。（在主体传播下预检会被跳过——每个用户在运行时认证——
所以你会看到 `Skipped startup auth preflight: principal propagation mode is enabled`；
按用户的授权探测随后会在该用户的首次调用时运行。)

相反，如果你看到下面两条中的任何一条：

```
WARN: Authorization probe: object search access denied — <reason>
INFO: Authorization probe: transport access is not available — <reason>
```

……请调查授权、端点可用性和报告的状态。单次探测失败并不能排除 ARC-1 本身或连通性方面的回归。搜索/读取需要 `S_DEVELOP` 和
`S_ADT_RES`。后者检查允许的 URI 前缀，且没有 `ACTVT` 字段。以 HTTP POST
实现的读取并不代表具备创建/修改授权；请单独追踪
后端在 `S_DEVELOP` 和其他对象上的检查。见
[SAP 授权指引](btp-destination-setup.md#启动用户的授权)。
另见[授权](authorization.md)和[主体传播](principal-propagation-setup.md)。

### “功能不可用”是正常现象，不是错误

ARC-1 在启动时探测可选能力（abapGit、RAP/CDS、UI5、HANA 信息、源码检索、
…）。你的系统不具备的任何能力只会返回 `404`（未安装 / ICF 服务未
激活）或 `400`——**这是预期结果，会被记录为数据而非错误。** 这些探测未命中
记录在 `debug` 级别，因此**不会**出现在默认的 `info` 级别。干净的启动中**没有**
来自探测的 `WARN` 行。

如果你用 `SAP_VERBOSE=true` 运行，你会看到它们——而且它们仍然无害：

```
DEBUG: [http_request] {"method":"GET","path":"/sap/bc/adt/abapgit/repos","statusCode":404,...}
DEBUG: [http_request] {"method":"GET","path":"/sap/bc/adt/ddic/ddl/sources","statusCode":400,...}
```

这些只是意味着 abapGit 未安装，以及 RAP 探测返回了预期的 `400`——ARC-1
会优雅地禁用这些功能并继续提供其余部分。重要的是最终确定的功能集，而不是
单个探测响应。

> 真正的问题看起来不一样：`WARN`/`error` 级别的 `auth_scope_denied`、认证
> 预检上的 `401`、`Authorization probe: … denied` 行，或 `Startup auth preflight failed`——这些
> 值得调查；而 `debug` 级别上的 `404` 探测未命中不是。

### MCP 客户端上的 OAuth scope 错误（不是 SAP 的问题）

另一类失败：MCP 客户端（Claude、Copilot 等）无法完成 OAuth 并报告
`invalid_scope` / scope 错误，尽管你的用户拥有正确的角色集合。请检查所请求的 scopes、当前的 XSUAA 配置、角色分配，以及缓存的客户端状态：

- 登出 MCP 客户端的 OAuth 会话并重新连接——或在同意步骤中使用全新的/无痕浏览器窗口。
  上一次部署的 XSUAA/DCR 客户端注册通常会被缓存。
- 确认角色集合是在**正确的身份提供方**下分配的。如果你的子账户
  使用自定义 IdP（例如 SAP IAS），要在*该 IdP 之下*把角色集合分配给用户
  （`--of-idp <your-idp>`），而不是默认的 SAP ID 服务——否则 JWT 中不会带有 ARC-1 scopes。
- 在重新部署并重建 XSUAA 服务之后，让客户端干净地重新登录一次；来自旧服务实例的缓存
  `client_id` 会持续产生 scope 错误，直到它们重新注册。

## 用 jq 分析日志

### 最近的错误

```bash
# All error-level audit events in this file (no time filter)
jq 'select(.level == "error")' arc1-audit.jsonl

# Failed tool calls with error details
jq 'select(.event == "tool_call_end" and .status == "error")' arc1-audit.jsonl

# Failed tool calls grouped by error class
jq -s '[.[] | select(.event == "tool_call_end" and .status == "error")] | group_by(.errorClass) | map({errorClass: .[0].errorClass, count: length})' arc1-audit.jsonl
```

### 多目标失败

```bash
# Every selected-target failure stage
jq 'select(.event as $e | ["target_resolution_failed", "pp_exchange_failed", "shared_auth_failed", "cloud_connector_access_denied", "sap_service_unavailable", "sap_authentication_failed", "sap_authorization_failed", "target_policy_denied"] | index($e))' arc1-audit.jsonl

# One public target across identity, policy, and SAP failure stages
jq 'select(.target == "A4H/100" and .errorCode? != null)' arc1-audit.jsonl

# Failure counts by safe error code
jq -s '[.[] | select(.errorCode? != null) | .errorCode] | group_by(.) | map({errorCode: .[0], count: length}) | sort_by(-.count)' arc1-audit.jsonl

# Successful shared-identity canaries, grouped by destination
jq -s '[.[] | select(.event == "auth_shared_created")] | group_by(.destination) | map({destination: .[0].destination, successes: length})' arc1-audit.jsonl
```

`target` 是公开的 SID/客户端或别名/客户端 ID，而 `destination` 是内部的 BTP
destination 名称。`identity` 区分 `per-user` 主体传播与 `shared` Basic
技术用户。把失败阶段事件与同一 `requestId` 的 `tool_call_end` 关联起来；不要
期望这些事件中包含原始的 SAP 响应正文。

### 不良/错误的工具调用（用于改进 LLM 反馈）

```bash
# Tool calls that returned client-visible handler errors (unknown tool/action, validation, etc.)
jq 'select(.event == "tool_call_end" and .status == "error" and .errorClass == "result-path")' arc1-audit.jsonl

# Tool calls blocked by safety (LLM tried a blocked operation)
jq 'select(.event == "tool_call_end" and .errorClass == "AdtSafetyError")' arc1-audit.jsonl

# Auth scope denials (LLM called a tool the user can't access)
jq 'select(.event == "auth_scope_denied")' arc1-audit.jsonl

# Error counts by class — errorMessage content is redacted before sink writes
jq -s '[.[] | select(.event == "tool_call_end" and .status == "error") | .errorClass] | group_by(.) | map({errorClass: .[0], count: length}) | sort_by(-.count)' arc1-audit.jsonl
```

### 慢操作

```bash
# Tool calls taking >5 seconds
jq 'select(.event == "tool_call_end" and .durationMs > 5000)' arc1-audit.jsonl

# HTTP requests taking >10 seconds
jq 'select(.event == "http_request" and .durationMs > 10000)' arc1-audit.jsonl

# Average duration by tool
jq -s '[.[] | select(.event == "tool_call_end")] | group_by(.tool) | map({tool: .[0].tool, avgMs: (map(.durationMs) | add / length | round), count: length})' arc1-audit.jsonl
```

### 按 Request ID 关联事件

每次工具调用都会生成一个唯一的 `requestId`（例如 `REQ-42`）。该次工具调用期间发出的所有 HTTP 请求共享同一个 ID：

```bash
# Trace a specific tool call through all its HTTP requests
jq 'select(.requestId == "REQ-42")' arc1-audit.jsonl

# Find tool calls that made many HTTP requests (potential performance issue)
jq -s '[.[] | select(.event == "http_request")] | group_by(.requestId) | map({requestId: .[0].requestId, httpCalls: length}) | sort_by(-.httpCalls) | .[:10]' arc1-audit.jsonl
```

### HTTP 层分析

```bash
# Failed HTTP requests (4xx/5xx)
jq 'select(.event == "http_request" and .statusCode >= 400)' arc1-audit.jsonl

# Non-authentication failures for which a redacted error-body placeholder was retained
jq 'select(.event == "http_request" and .errorBody != null)' arc1-audit.jsonl

# Most common ADT paths called
jq -s '[.[] | select(.event == "http_request") | .path] | group_by(.) | map({path: .[0], count: length}) | sort_by(-.count) | .[:10]' arc1-audit.jsonl
```

`errorBody` 查询刻意排除了 SAP 的 HTTP 401 和 403 响应。这些正文可能暴露
技术用户名、回显的登录材料或 SAP 安全细节，因此 ARC-1 即使在
`ARC1_LOG_HTTP_DEBUG=true` 时也会省略它们。请改用状态码、目标选定失败事件、`errorCode` 和
`requestId`。其他错误正文在写入 sink 前会被替换为仅含长度的脱敏占位符；
其内容绝不会出现在审计文件中。

### 用户活动

```bash
# Tool calls per user
jq -s '[.[] | select(.event == "tool_call_start" and .user != null)] | group_by(.user) | map({user: .[0].user, calls: length})' arc1-audit.jsonl

# What tools a specific user called
jq 'select(.event == "tool_call_start" and .user == "john.doe@company.com")' arc1-audit.jsonl
```

## BTP Audit Log Service

当部署在 BTP 上并绑定了 Audit Log Service 高级套餐时，ARC-1 会自动把
分类后的安全事件和工具调用事件转发到 BTP Audit Log Viewer。底层的 HTTP、启动和
 elicitation 事件仍留在 stderr/文件日志中。转发的事件分类如下：

- **security-events**：认证/目标/服务失败、scope 拒绝、安全拦截、共享身份使用
- **data-accesses**：读取 SAP 数据的工具调用（SAPRead、SAPSearch、SAPQuery）
- **data-modifications**：写入数据的工具调用（SAPWrite、SAPManage）
- **configuration-changes**：传输和激活操作（SAPTransport、SAPActivate）

在 BTP cockpit 的 **Instances and Subscriptions > Audit Log Viewer** 中查看这些。
若需程序化验证或定期审查，通过 Audit Log Retrieval
API 读取同样的记录；见[审计日志投递证据](btp-administration.md#审计日志投递证据)。工具调用
记录带有 `object.type = "MCP Tool Call"`，并在调用时在 `args` 中带脱敏参数（前 500 个字符，
截断时加上 `...`；源码和内容类参数仅以长度和 SHA-256 前缀出现）。完成记录带有结果。

## Docker 卷挂载示例

```bash
# Generate ARC1_LOCAL_KEY with `openssl rand -hex 32` before running.
# Run with persistent log file; the mounted directory must be writable by the container user.
docker run -d \
  -v /data/arc1-logs:/logs \
  -e ARC1_LOG_FILE=/logs/audit.jsonl \
  -e SAP_URL=http://sap:50000 \
  -e SAP_USER=admin \
  -e SAP_PASSWORD=secret \
  -e ARC1_API_KEYS="$ARC1_LOCAL_KEY:admin" \
  ghcr.io/arc-mcp/arc-1

# Tail logs in real-time
tail -f /data/arc1-logs/audit.jsonl | jq .

# Watch for errors only
tail -f /data/arc1-logs/audit.jsonl | jq 'select(.level == "error")'
```
