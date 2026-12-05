# 限流指南

这是 ARC-1 限流机制的唯一事实来源。在做任何调优之前，请从头到尾读完本文。

---

## 1. ARC-1 为什么限流

100 名开发者在 Eclipse 上以人类速度打字。而 100 名开发者在用 LLM 驱动 ARC-1 时，每 1–3 秒就会触发一批工具调用。ARC-1 产生的请求总速率可能是**等效 Eclipse 工作负载的 10–50 倍**——而吸收两者的还是同一批 SAP 对话工作进程池。

有三层闸门对这股流量进行限制，每一层应对一种不同的威胁：

| | 第 1 层 —— HTTP 边缘 | 第 2 层 —— 按用户 MCP 配额 | 第 3 层 —— 面向 SAP 的信号量 |
|---|---|---|---|
| **防护对象** | OAuth 暴力破解 / `/mcp` 探测 | 单个开发者独占槽位 | SAP 工作进程耗尽 |
| **依据键** | 来源 IP | 已认证用户（`userName`/`clientId`） | （全局） |
| **机制** | `express-rate-limit` 固定窗口计数器 | `rate-limiter-flexible` 令牌桶 | FIFO `Semaphore` |
| **命中时** | HTTP `429` + `Retry-After` | 带 `retryAfter` 的 MCP 工具错误 | 排队等待；只有操作本身提供取消/截止时间时才生效 |
| **审计事件** | `auth_rate_limited` | `mcp_rate_limited` | `http_request` 状态 429/503 |
| **环境变量** | `ARC1_AUTH_RATE_LIMIT`（OAuth）+ 可选 `ARC1_MCP_HTTP_RATE_LIMIT`（MCP） | `ARC1_RATE_LIMIT` | `ARC1_MAX_CONCURRENT` |

```
   ┌──────────────────────────────────────────────────────────┐
   │ Layer 1 — HTTP edge (per-IP)                             │
   │   OAuth: /register /authorize /token /revoke              │
   │          /oauth/callback                                 │
   │   MCP: /mcp, pinned, aggregate, Copilot path             │
   │   ARC1_AUTH_RATE_LIMIT + ARC1_MCP_HTTP_RATE_LIMIT        │
   └──────────────────────────────────────────────────────────┘
                              │
   ┌──────────────────────────────────────────────────────────┐
   │ Layer 2 — Per-user MCP quota (token bucket)              │
   │   Applied inside handleToolCall                          │
   │   ARC1_RATE_LIMIT (default 0 — Layer 2 OFF; opt in)      │
   └──────────────────────────────────────────────────────────┘
                              │
   ┌──────────────────────────────────────────────────────────┐
   │ Layer 3 — SAP-bound shared semaphore (FIFO queue)        │
   │   ONE Semaphore for the whole process, all clients share │
   │   Honors Retry-After on 429/503                          │
   │   ARC1_MAX_CONCURRENT (default 10, server-wide)          │
   └──────────────────────────────────────────────────────────┘
                              │
                       SAP work processes
```

## 2. 用大白话讲清速率与并发设置

这就是你全部的可调项。通过环境变量、CLI 标志或 `.env` 设置取值。

**默认值刻意做成不对称的。** 第 1 层和第 3 层默认开启 —— 第 1 层是因为它关闭了一个 CodeQL HIGH 告警，能在不影响正常流量的情况下保护 OAuth 攻击面；第 3 层是因为它正是引发整个特性的那个 bug 修复（按 PP 用户分摊信号量）。**第 2 层默认关闭**，因为按用户配额是共享部署中由运维方做的选择。第 1 层也可能以 HTTP 429 中断工作。排队取消取决于具体操作，如下文所述。多用户环境下的运维方通过设置 `ARC1_RATE_LIMIT>0` 来开启。参见 [ADR-0004](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0004-layered-rate-limiting.md)。

### `ARC1_AUTH_RATE_LIMIT` —— 第 1 层（默认 `20`）

**它限制什么。** 每个来源 IP 每分钟发往 OAuth 端点（`/register`、`/authorize`、`/token`、`/revoke`、`/oauth/callback`）的请求数。当 `ARC1_MCP_HTTP_RATE_LIMIT` 未设置时，MCP HTTP 流量保持其历史上的独立推导上限（`max(值 × 30, 600)/分钟/IP`）。

**Copilot Studio 说明。** Copilot Studio 会把 MCP JSON-RPC 请求体 POST 到 `/authorize` 而不是 `/mcp`（该客户端一个有文档说明的特性）。这些请求会跳过容量较小的 OAuth 桶，消耗与单目标 `/mcp`、固定路由和 `/multi/mcp` 相同的进程级 MCP 桶。正常的 OAuth `/authorize` 请求仍使用 OAuth 上限。因此，交替使用两种端点风格不会成倍放大某个 IP 的有效 MCP 配额。

**命中时会发生什么。** 返回 HTTP `429 Too Many Requests`，并带上 `Retry-After` 以及 RFC 9331 的 `RateLimit-Limit, remaining, reset` 头。每次拒绝发出一个 `auth_rate_limited` 审计事件。

**审计端点标签。** OAuth 拒绝会保留其具体的端点标签，例如 `/register`、
`/authorize` 或 `/token`。共享 MCP 桶对来自单目标 `/mcp`、固定路由、`/multi/mcp`
以及发往 `/authorize` 的 Copilot JSON-RPC 的拒绝，统一使用固定的审计标签 `/mcp`。该标签
标识的是哪个限流桶触发了拒绝，而不是原始的 MCP 请求路径。

**何时调优。**
- 如果你用同一个 IP 对 OAuth 攻击面运行自动化安全扫描器或压测，请调高该值。
- 只有在上游反向代理已经对该攻击面限流时，才设为 `0`。
- 把该值设为 `0` 并不会禁用独立的 MCP 桶。只有当上游代理同时保护了每一条 MCP 路由时，才把
  `ARC1_MCP_HTTP_RATE_LIMIT=0` 也一并设置。
- 按端点区分的逻辑写在代码里（而非环境变量），以便运维界面保持只有一个旋钮。如果按端点的逻辑需要调整，那就是 [src/server/http.ts](https://github.com/arc-mcp/arc-1/blob/main/src/server/http.ts) 中的一处代码改动。

### `ARC1_MCP_HTTP_RATE_LIMIT` —— 第 1 层 MCP 覆盖（默认未设置）

一个进程级的按 IP 桶值会应用于单目标 `/mcp`、每一条固定和聚合的
多目标 MCP 路由，以及发往 `/authorize` 的 Copilot JSON-RPC。未设置时保持
`max(ARC1_AUTH_RATE_LIMIT × 30, 600)`。设为正整数可替换该推导值。设为 `0`
则只禁用 MCP HTTP 边缘限流器；OAuth 端点仍由
`ARC1_AUTH_RATE_LIMIT` 独立控制。

### `ARC1_RATE_LIMIT` —— 第 2 层（默认 `0` —— 禁用）

**第 2 层默认关闭。** 当用户超出配额时，它返回一个 MCP 工具错误。单用户 stdio 部署不需要它；多用户 PP / OIDC 部署会用 `ARC1_RATE_LIMIT=60`（或适合该团队的任意配额——参见下方的容量预设）显式开启。理由参见 [ADR-0004](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0004-layered-rate-limiting.md)。

**启用后它限制什么。** 每个已认证用户每分钟的 MCP 工具调用数。Stdio 模式（无
`authInfo`）完全豁免 —— 没有可作为键的用户身份，而且 stdio
本就是为单用户设计的。联系 SAP 的多目标请求在通过目标/scope/策略校验之后、
但在未缓存的按用户 Destination 查找或任何 SAP 功能
探针之前消耗该配额；因此超配额的请求不会执行任何 BTP 或 SAP 工作。仅聚合的 `SAPTargets`
目录同样消耗该按用户配额，但不会执行 Principal Propagation、Destination 查找
或 SAP 请求。

**用户键推导**会从最具体的身份 claim 开始依次遍历，这样共享同一个 OAuth `azp`（应用 ID）的用户绝不会塌缩进同一个桶：

1. `extra.userName` —— XSUAA 登录名（`SecurityContext.getLogonName()`）。
2. `extra.email` —— XSUAA 邮箱或任何填充了该 claim 的 OIDC token。
3. `extra.sub` —— OIDC subject。在同一个签发者内保证按用户唯一。**这是 OIDC 的关键一跳** —— 没有它，同一个 OAuth 应用上的不同用户都会共享 `clientId = azp`。
4. `extra.preferred_username` —— 有时会在 OIDC token 上设置。
5. `clientId` —— 最后手段。对 OIDC 来说是 `azp`，对 API key 来说是 `api-key:<profile>`。落到这里意味着使用该客户端/profile 的所有人共享一个桶；请据此调整 `ARC1_RATE_LIMIT`，或调整认证配置使更靠前的候选值被填充。
6. `'__anon__'` —— 没有可用身份的 token。匿名流量共享的桶；生产部署应配置认证，使这一分支永远不会被触及。

**命中时会发生什么。** 一个 MCP **工具错误**（不是 HTTP 429），带有结构化内容：
```json
{ "error": "rate_limited", "retryAfter": 47, "message": "Rate limit exceeded (60/min per user). Retry after 47 seconds." }
```
`retryAfter` 的单位是**秒**，向上取整。LLM 客户端会把它呈现为一次工具失败，agent 循环则通过自身的重试策略退避。每次拒绝发出一个 `mcp_rate_limited` 审计事件。

**为什么不用 HTTP 429？** 因为 MCP 传输承载的是工具结果，而不是 HTTP 状态码。在 HTTP 层返回 429 意味着*"整个 MCP 会话失败"*，而不是*"这一次工具调用失败"* —— 第 1 层已经做了前者；第 2 层需要让这一次调用失败，以便 agent 重试它。

**何时调优。**
- 如果单个用户有正当的高负载批处理工作，请调高该值（60/分钟 = 持续 1/秒，并允许令牌桶补充带来的突发容忍度）。
- 对于单用户部署，或你信任上游客户端自我限速时，设为 `0`。

### `ARC1_MAX_CONCURRENT` —— 第 3 层（默认 `10`）

**它限制什么。** 同时在途的 SAP HTTP 请求数，**在所有用户范围内全服务器共享**。超出的请求在 FIFO 队列中等待。只有当操作自身提供取消或截止时间时才适用（例如有界数据预览和 ATC/AUnit）。普通的源码读取和写入没有队列超时；它们的获取超时从获得槽位之后才开始。启用主体传播时，一个共享信号量在所有按用户客户端之间强制执行该上限，而不是每个用户 `10`。

**命中时会发生什么。** 新请求进入等待。不会发出 429。等待时间取决于在途请求释放槽位的速度。

**遵守 Retry-After。** 对于允许自动重放的操作，当 SAP 或上游网关（Web Dispatcher、BTP API Management）返回带 `Retry-After` 头的 `429`/`503` 时，ARC-1 会等待其指定的时长（限制在 `[0, 60_000]` 毫秒内）并重试一次。审计事件包含 `source: header` 或 `source: fallback`，以便你看出等待是来自服务器还是我们自己的抖动下限。禁止重放的创建和执行路径不会对不确定的失败进行重试；重复这些操作前请先检查状态。

**何时调优。** 请使用下方的容量计算公式。

### 数据结果内存准入（默认值：2 MiB 和 `2` 次调用）

这是一条独立的资源安全边界，而不是第四层请求速率配额。
`ARC1_MAX_DATAPREVIEW_RESPONSE_BYTES` 限制一次工具调用中成功返回的数据预览响应体的累计大小；
`ARC1_MAX_CONCURRENT_DATA_RESULTS` 限制整个进程中处于
获取/解析/序列化/审计阶段的此类调用的数量。普通的源码和元数据读取不使用
这第二个信号量。

默认的原始响应体准入乘积是 `2 MiB × 2 = 4 MiB`。它不是进程内存保证：
XML 对象图和 JSON 序列化会放大原始字节数。如果批处理/文件消费方需要
更大的响应额度，请针对真实的行形态测量峰值 RSS，并通常按比例降低数据结果
并发数。两个设置都要求正整数；`0` 并不会禁用它们。

## 3. 依据 `rdisp/wp_no_dia` 的容量计算

SAP 侧的硬上限是对话工作进程数，可通过 SAP profile 参数 `rdisp/wp_no_dia` 配置。用事务 `RZ11` → 搜索 `rdisp/wp_no_dia` 找到你系统的取值。

**经验法则：** 为 ARC-1 集群总量预留约 60% 的对话工作进程。剩下的 40% 留给 Eclipse、SAPGUI、批处理用户以及应对突发的余量。

**公式：**
```
ARC1_MAX_CONCURRENT = floor(0.6 × wp_no_dia / N_instances)
```

**算例。** `rdisp/wp_no_dia=40` 的 SAP 系统，负载均衡器后有两个 ARC-1 实例：
```
ARC1_MAX_CONCURRENT = floor(0.6 × 40 / 2) = 12 per instance
```

这把集群限制在 24 个并发 SAP HTTP 请求。它并不预留工作进程：会话、异步检查和其他客户端都可能消耗额外容量。请在代表性负载下与 Basis 一起验证该分配。

**BTP ABAP Environment / Steampunk。** 平台会强制执行自己的配额（BTP API Management 策略和平台侧限流）。请从默认的 `ARC1_MAX_CONCURRENT=10` 或每实例更低的、经 Basis 认可的值开始，并关注带 `statusCode=429` 和 `source: header` 的 `http_request` 审计事件 —— 那说明网关正在主动对你限流。请降低上限直到这些事件消失。

## 4. 按团队规模推荐设置

把这些直接复制到 `.env` 或你的部署环境块中。

### 小团队（≤5 名开发者，开发沙箱）—— 或单用户

默认值即可，无需任何操作。第 2 层保持关闭 —— 一个用户不会跟自己产生噪声邻居问题，而且第 3 层已经限制了 SAP 负载。
```bash
# (no rate-limit env vars set — defaults apply)
# ARC1_AUTH_RATE_LIMIT=20       Layer 1 OAuth ON (per-IP)
# ARC1_MCP_HTTP_RATE_LIMIT=     MCP cap derived from OAuth setting
# ARC1_RATE_LIMIT=0             Layer 2 OFF (per-user fairness — opt in below)
# ARC1_MAX_CONCURRENT=10        Layer 3 ON (server-wide SAP semaphore)
```

### 中等团队（5–20 名开发者，共享沙箱）

噪声邻居问题在这里变得真实 —— 请显式开启第 2 层。`60/分钟/用户` = 每用户持续 1 请求/秒，符合典型的 LLM agent 工作负载。
```bash
ARC1_MAX_CONCURRENT=15
ARC1_RATE_LIMIT=60              # ← enable Layer 2 here
# Layer 1 default is fine — OAuth surface doesn't scale with developer count
```

### 大型团队（20–100 名开发者，负载均衡器后有多个 ARC-1 实例）

使用上文的容量计算公式。`wp_no_dia=60`、四个实例的示例：
```bash
ARC1_MAX_CONCURRENT=9      # floor(0.6 × 60 / 4)
ARC1_RATE_LIMIT=120        # 2/sec/user sustained
# ARC1_AUTH_RATE_LIMIT=20  # default still fits
```

<a id="multi-target-shared-beta-btp-cf"></a>

### 多目标共享 beta（BTP CF）

多目标路由在每个 ARC-1 进程内共享一个 SAP 信号量。并发容量应依据该进程
能够触达的最受限的 SAP 目标来计算——而不是依据目标数量或预期用户数。对
每一个 SAP 目标，安全的集群约束为：

```text
sum(ARC1_MAX_CONCURRENT for every ARC-1 process that can reach the target)
  <= floor(0.6 × target rdisp/wp_no_dia)
```

如果所有相关进程的限值相同，可化简为：

```text
ARC1_MAX_CONCURRENT
  <= minimum across targets of
     floor(0.6 × target rdisp/wp_no_dia / ARC-1 processes that can reach that target)
```

请把所有能打到该后端的部署中的所有进程都算进去，而不只是当前正在配置的
这个部署的 CF 实例。同一 SID 上多个 SAP client 的客户端可能共享同一个
对话工作进程池；请与 Basis 确认该拓扑和最终预算。从默认的
`10` 或更低的值开始，只有在计算结果、压测和 SAP 遥测都支持这一变更时
才调高。当不同后端容量差异较大、需要不同上限时，请把目标拆分到不同的部署中。

这些共享 beta 的限流取值是针对企业出口突发流量和按用户公平性的起点；
它们不会提高 SAP 的并发预算：

| 预期活跃用户数 | `ARC1_AUTH_RATE_LIMIT` | `ARC1_MCP_HTTP_RATE_LIMIT` | `ARC1_RATE_LIMIT` |
|---:|---:|---:|---:|
| 1–5 | 30 | 1,000 | 120 |
| 6–20 | 60 | 3,000 | 120 |
| 21–50 | 120 | 7,500 | 180 |
| 51–100 | 240 | 20,000 | 180 |

OAuth 取值用于吸收来自共享企业出口的登录和重连突发。每个固定 URL 都可能
触发另一套 OAuth/DCR 流程，因此当一个用户需要访问许多目标时，请优先使用
聚合模式。MCP HTTP 取值是粗粒度的滥用上限；`ARC1_RATE_LIMIT` 提供按用户的
公平性；并发才是对后端的保护。请依据审计和延迟证据同时调优这三者。

## 5. 审计事件

| 事件 | 层级 | 含义 | 处理方式 |
|-------|-------|---------|------------|
| `auth_rate_limited` | 1 | 某个 OAuth 或 MCP HTTP 端点触达了其按 IP 上限。 | 检查事件端点后，OAuth 调整 `ARC1_AUTH_RATE_LIMIT`，MCP 流量调整 `ARC1_MCP_HTTP_RATE_LIMIT`。 |
| `mcp_rate_limited` | 2 | 某个用户触达了按用户配额。他们的 LLM 陷入了紧密的重试循环或在执行繁重的批处理。 | 检查用户行为。如果是正当的 → 调高 `ARC1_RATE_LIMIT`。如果是失控循环 → 说明该上限正在按设计发挥作用。 |
| `http_request` 状态 `429` | 3 | SAP 或 BTP 网关对我们限流；符合条件的请求在遵守 `Retry-After` 后重试。 | 如果频繁出现 → 调低 `ARC1_MAX_CONCURRENT`。你跑得太热了。 |
| `http_request` 状态 `503` | 3 | SAP 不可用或过载；只有可重放的请求才会重试。 | 与 429 相同 —— 调低并发上限。请用 SAP 事务 `SM50` 交叉核对。 |
| `data_response_limited` | 数据结果内存准入 | 某次工具调用超过了配置的数据预览响应上限；没有返回任何部分行。 | 减少行数/列数，或使用互不重叠且受限的键范围。只有在做过峰值 RSS 测试之后才调高字节上限，并通常配合更低的数据结果并发。 |

**`requestId` 关联说明。** 第 2 层（`mcp_rate_limited`）和第 3 层（`http_request`）事件包含 `requestId` 字段，你可以在审计日志中把它们与完整的工具调用生命周期（`tool_call_start` / `tool_call_end`）关联起来。第 1 层（`auth_rate_limited`）在 Express 中间件层触发，**早于**任何 MCP 请求上下文的建立，因此**不带** `requestId` —— 请改用 `ip` + 时间戳来关联第 1 层事件。

## 6. 排障决策树

> *"我的 MCP 客户端返回 HTTP 429。"*
**第 1 层。** 检查 `auth_rate_limited` 审计事件中的 `endpoint`。对于 `/register`、
`/authorize` 或 `/token` 等 OAuth 端点，请调整 `ARC1_AUTH_RATE_LIMIT`。`endpoint="/mcp"`
的事件意味着共享 MCP 桶拒绝了来自单目标 `/mcp`、固定路由、`/multi/mcp` 或
发往 `/authorize` 的 Copilot JSON-RPC 的流量；请调整 `ARC1_MCP_HTTP_RATE_LIMIT`。只有当上游代理保护着同一攻击面时，才把相关值设为 `0`。
如果该 IP 不明，那多半是
滥用——请勿改动限流器。

> *"我的 MCP 客户端返回一个带 `\"error\":\"rate_limited\"` 的工具错误。"*
**第 2 层。** 检查受影响用户的 `mcp_rate_limited` 审计事件。如果他们是在做正当的批处理工作，请调高 `ARC1_RATE_LIMIT`。不要仅仅因为*有任何* `mcp_rate_limited` 事件触发就调高它 —— 那正是该上限在重试风暴中履行职责。

> *"SAP 事务 `SM50` 显示来自 ARC-1 的工作进程耗尽。"*
**第 3 层**太宽松了。调低 `ARC1_MAX_CONCURRENT`。请使用容量计算公式。

> *"SAP 事务 `SM21` 显示 ICM 线程耗尽。"*
ARC-1 并不是唯一的消费者。要么在 SAP profile 层（`icm/max_threads`）调整，要么进一步调低 `ARC1_MAX_CONCURRENT`，做个更守规矩的邻居。

> *"我的审计日志里有很多带 `source: header` 的 `http_request` 429 事件。"*
某个网关（SAP Web Dispatcher / BTP API Management）正在主动对 ARC-1 限流。你跑得太热了。调低 `ARC1_MAX_CONCURRENT`。

> *"审计日志里有 `source: fallback` 的 `http_request` 429。"*
没有 `Retry-After` 头 —— 网关只返回了一个裸 429。处理方式与 `source: header` 相同（调低并发上限），但网关没有告诉你该等多久。

## 7. 逐层禁用

| 层级 | 如何禁用 |
|-------|----------------|
| 1 OAuth | `ARC1_AUTH_RATE_LIMIT=0`。仅当上游反向代理已经对每个 OAuth 端点限流时使用。 |
| 1 MCP | `ARC1_MCP_HTTP_RATE_LIMIT=0`。仅当上游反向代理已经对每条 MCP 路由限流时使用。禁用 OAuth 限流并不会禁用这个桶。 |
| 2 | `ARC1_RATE_LIMIT=0`。用于单用户部署，或上游客户端会自我限速的场景。 |
| 3 | 没有开关。调低上限可以限制得更狠；调高上限可以放行更多。该上限的存在是为了保护 SAP 不被 ARC-1 拖垮，而不是相反 —— 绝不要把它设得不成比例地高。 |

## 8. 多实例注意事项

三层全部使用**按实例的内存状态**——没有 Redis，没有共享存储。在负载均衡器后有 `N` 个实例时：

- **第 1 层**：集群最多可以接纳每个进程本地桶的 N 倍。OAuth 路径有各自按端点的上限；MCP 使用 `ARC1_MCP_HTTP_RATE_LIMIT` 或其推导值。这不是协调过的全局上限。
- **第 2 层**：有效上限是每用户 `N × ARC1_RATE_LIMIT`，**仅当负载均衡器不是粘性会话时**。如果是粘性的，每个用户被固定到一个实例上，per-instance 上限就是有效上限。
- **第 3 层**：每个实例有自己的上限。请用容量计算公式按每实例 `floor(target / N)` 来测算。

采用按实例的理由记录在 [ADR-0004](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0004-layered-rate-limiting.md) 中 —— 按实例保留了 PR #212（无状态 DCR）带来的无状态部署特性。

## 9. 运维检查清单

对于开发者超过 5 人的部署，请在部署时走一遍这份清单：

1. 通过 SAP 事务 `RZ11` 找到 `rdisp/wp_no_dia`。
2. 计算 `ARC1_MAX_CONCURRENT = floor(0.6 × wp_no_dia / N_instances)`。请在部署环境中显式设置它 —— 不要依赖默认值。
3. **开启第 2 层**，用 `ARC1_RATE_LIMIT=60`（每用户持续 1 请求/秒）。第 2 层默认关闭 —— 多用户部署必须由你显式开启。如果你的开发者会运行繁重的批处理工具调用，请选更高的值；如果你见过某个用户把其他人饿死，请选更低的值。
4. 决定第 1 层。默认的 `20/分钟/IP` 足够，除非你有安全扫描器或压测工具，其 IP 会触达该上限。
5. 第一周关注 `auth_rate_limited`、`mcp_rate_limited` 和 `http_request`（statusCode 429/503）。如果是误报就调高，是 SAP 过载就调低。
6. 如果你运行在 BTP ABAP 环境，还要关注 `statusCode: 429` 且 `source: header` 的 `http_request` —— 那说明 BTP API Management 网关在对你限流，意味着第 3 层太宽松。

## 10. CodeQL 与合规

第 1 层关闭了 `/authorize` 上的 CodeQL 告警 `js/missing-rate-limiting`（GitHub Security UI 中的 #12 号告警，此前以理由*"在 SEC-05 中跟踪"*被忽略）。本项发布后，该告警会在下次扫描时自动关闭。

## 相关文档

- [配置参考](configuration-reference.md) —— ARC-1 读取的每个环境变量的平铺参考
- [安全指南](security-guide.md) —— 更完整的安全模型和全部审计事件列表
- [架构](architecture.md) —— 请求流程和层级顺序
- [ADR-0004 分层限流](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0004-layered-rate-limiting.md) —— 设计理由和被否决的替代方案
