### ARCH-02 —— 服务端驱动的源码状态版本核验

- **优先级 / 工作量 / 状态：** P3 / S / Ready
- **分类：** Architecture

**剩余缺口。** `SAPDiagnose object_state` 拒绝 DRTY。在 SAP_BASIS 758 和 816 上，元数据
能识别仅活动、仅非活动和分歧状态。相同的哈希也曾出现在两个
已确认的版本之间。在元数据和源码之间激活草稿会导致源码被替换。
在 `If-Match` 中重放 SAP 未加引号的 ETag 仍会返回被替换的源码。加引号的标签
未做测试。参见
[DRTY 资质认定](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-drty-object-state-qualification.md)。

**如何恢复。** 从 DRTY 开始。复用显式的版本元数据检查，并用元数据为源码读取
加括号，以检测版本变化或元数据 ETag。仅在元数据支持「缺失」时才报告版本缺失。
保留源码 ETag、UTF-8 字节长度和哈希，并
记录分开 GET 的限制。启用其他类型前先对其做资质认定。参见
[路由证据](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/completed/2026-09-25-server-driven-generic-routing.md)。

<a id="feat-59"></a>
### FEAT-59 —— 可嵌入的多租户服务器 API

- **优先级 / 工作量 / 状态：** P3 / L / Revisit on trigger
- **分类：** Architecture

**想法。** 为需要创建隔离的 ARC-1 服务器实例（带按租户配置、
生命周期和审计上下文）的宿主提供一个受支持的库 API。

**为何仍在保留。** 实验性的多目标 HTTP 路由包含固定
主体传播路由上的限定范围写入。聚合路由和共享 Basic 路由仍然只读。该路由
运行在托管服务器内部，而宿主仍缺少嵌入隔离租户实例的受支持 API。
[固定写入契约](multi-target-writes.md)。

**何时恢复。** 有具体的嵌入客户能够定义生命周期、隔离性、可写安全性和
升级要求。保持现有的多目标路由门禁。

<a id="feat-93"></a>
### FEAT-93 —— 更广泛的固定 PP 变更能力

- **优先级 / 工作量 / 状态：** P2 / L / Implementing (ADR-0011)
- **分类：** Architecture

**剩余缺口。** PR [#1080](https://github.com/arc-mcp/arc-1/pull/1080) 交付了限定范围的
CLAS/INTF 契约（ADR-0010）。[ADR-0011](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0011-broader-pinned-pp-mutations.md)
用单目标处理器加六项
多目标控制，取代了草案 PR [#1142](https://github.com/arc-mcp/arc-1/pull/1142) 中按资源适配器的设计。

- **已完成（其[方案](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-11-12-pinned-writes-shared-handlers.md)中的第 1 个 PR）：**
  除 `edit_content` 之外的所有 `SAPWrite` 动作，以及 `SAPActivate activate`，含 CLAS/INTF；
  ADR-0010 的适配器被移除。在 A4H 758（Cloud Connector PP）上的三次实跑发现并
  确认了四个缺陷的修复；最后一次运行通过了 15 项中的 14 项。在非对称列表下，
  包拒绝依然在实跑中成立。
- **仍未完成：** 预审展开，SAP 在七个夹具中从未产出过该结果（只有单元测试）。
- **后续各项，各自需要自己的准入键、测试和实跑证据：** 包与 CTS 管理
  （`checkTransport` 变为双向；`refactoring.ts`/`transport.ts` 中由请求体承载的请求）、SRVB
  发布，以及——仅应要求时——quickfix、格式化器设置、profiler trace 和 FLP。
- **排除：** Git、自定义插件以及聚合/Copilot/Basic 写入。

**何时恢复。** 负责人要求后续 PR，或某个夹具在实跑中复现出预审展开。不要添加按资源的适配器、
重复的写入开关或按类型的白名单；无法解析其包
或在 `corrNr` 之外承载请求的类型会在准入阶段被拒绝。
在扩展后的范围实现并经过实跑验证之前，该条目保持开放。

**前期工作。** [#906](https://github.com/arc-mcp/arc-1/pull/906)、
[备选方案评估](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-22-multi-target-write-strategy.md)
和 [V2 路线图](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/multi-target-v2-roadmap.md)
仍是设计历史；请对照当前限定范围的实现重新验证较早的缺口陈述。

## 认证、兼容性与安全

<a id="sec-16"></a>
### SEC-16 —— 客户端 ID 元数据文档（CIMD / SEP-991）

- **优先级 / 工作量 / 状态：** P1 / XL / Parked proposal
- **分类：** Auth / Compatibility

**想法。** 让 OAuth 客户端可以用一个受信任的 HTTPS 元数据文档 URL 来标识自己，
同时为仍需要它的客户端保留动态客户端注册（DCR）。在其出站抓取契约和
部署契约定稿之前，该功能保持默认关闭。

**为何搁置。** 已存在跨仓库的实现和威胁模型，MCP
2026-07-28 授权规范推荐 CIMD，同时为向后兼容保留 DCR。这项工作没有被合并，
需要维护者重新决策、安全评审、
依赖发布、rebase 以及实跑验收，而不是零散复制。

**如何恢复。**

1. 解决研究 PR 中记录的架构和信任策略问题。
2. 在改动 ARC-1 之前，评审 `@arc-mcp/xsuaa-auth` 中抗 SSRF 的解析器和缓存。
3. 先发布依赖，然后把 ARC-1 默认关闭的接线 rebase 过来。
4. 测试根路径和带路径前缀的部署、代理行为、真实的 CIMD 客户端、DCR 共存、
   有界缓存，以及不会泄露所抓取密钥的审计日志。

**前期工作。**

- [arc-1 PR #711 —— 威胁模型与架构研究](https://github.com/arc-mcp/arc-1/pull/711)
- [arc-1 PR #712 —— ARC-1 配置与元数据接线](https://github.com/arc-mcp/arc-1/pull/712)
- [xsuaa-auth PR #57 —— CIMD 解析器、抓取策略与缓存](https://github.com/arc-mcp/xsuaa-auth/pull/57)
- [MCP 授权规范](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)

关闭这些 PR 并不会关闭这个想法；这些链接作为设计和
实现证据予以保留。

<a id="sec-15"></a>
### SEC-15 —— 持久的 DCR 签名密钥生命周期

- **优先级 / 工作量 / 状态：** P2 / L / Needs research
- **分类：** Auth / Operations

**想法。** 为自托管和 Cloud Foundry 部署提供明确的、持久的生命周期，用于
无状态 DCR 客户端标识背后的 HMAC 密钥，包括轮换和多实例行为。

**为何仍在保留。** `ARC1_DCR_SIGNING_SECRET` 在运维人员自行管理时解决了稳定重新部署的问题，但
自动生成、存储和安全轮换仍然与部署相关。CIMD 可能大幅
减少 DCR 群体，因此在新增密钥服务之前应先度量剩余问题。

**何时恢复。** 我们知道哪些受支持的部署仍需要持久化 DCR，并且能够明确
轮换重叠期、失败行为和运维人员自有的密钥存储。参见
[研究笔记](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-07-31-durable-dcr-signing-key-lifecycle.md)
和
[PR #607](https://github.com/arc-mcp/arc-1/pull/607)。

<a id="compat-06"></a>
### COMPAT-06 —— 超出直连 SAP 客户端之外的出站代理策略

- **优先级 / 工作量 / 状态：** P2 / M / Needs research
- **分类：** Compatibility

**想法。** 识别哪些单独构造的出站客户端需要环境代理支持，
并为每一个定义路由和信任策略。

**为何仍在保留。** 直连 SAP 客户端对内置 ADT
操作、扩展的 `ctx.http` 调用以及 manifest 请求使用标准代理变量。按用户认证或使用
BTP 服务密钥的 ADT 请求、身份提供方请求、审计投递、浏览器发现，以及
扩展创建的 HTTP 客户端，各有自己的路由。
[直连 SAP 客户端代理配置](configuration-reference.md#tls-proxy-notes)

**何时恢复。** 某个部署能在特定出站客户端上复现故障。为其
重定向、TLS 和 `NO_PROXY` 行为做资质认定，在相关处还要覆盖 OAuth 元数据。保持 Destination
Service 和 Cloud Connector 的路由相互隔离。[最初的直连 ADT 方案](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/http-forward-proxy-env-support.md)

<a id="compat-07"></a>
