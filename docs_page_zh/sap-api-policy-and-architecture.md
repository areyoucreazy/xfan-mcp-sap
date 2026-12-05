# SAP API 策略与架构对齐

**如果你选择 ARC-1 这样的自定义 MCP 服务器，请以 SAP 的
[Third-Party MCP Access to SAP Solutions](https://architecture.learning.sap.com/docs/ref-arch/137800)
作为主要的架构与管控基线。** 它描述了 SAP 为客户自主运营的 MCP 访问所发布的路径，
包括部署在 SAP BTP 上的自定义服务器以及外部平台。

!!! tip "ARC-1 推荐的路径"
    从 SAP 的模式 2 开始：ARC-1 运行在 **带 XSUAA、严格主体传播、Destination Service、
    按需使用 Cloud Connector 以及 BTP Audit Log 的 BTP Cloud Foundry 上**。
    应用该架构的治理要求，并核实允许使用的 SAP API 和使用方式。
    技术配置从 [BTP：Start Here](btp-overview.md) 开始。

    SAP 的 **API Policy FAQ Q56 明确允许**在特定条件下的自定义和第三方 MCP 服务器；
    Q32 确认 Integration Suite 并非强制要求。遵循参考架构是
    实现 API 策略合规的一条可行路径，前提是底层的 API 访问、预期
    用法、运营管控和适用协议同时也满足 SAP 的要求。

    ARC-1 已经提供了其中许多管控。完全的一致性尚未确立：它的直接
    ADT 访问需要在 FAQ Q33 下得到具体澄清，并且某些架构要求
    仍然是部分满足或取决于部署方式。参见下文的评估。

**已核查的来源，2026-10-21：** API Policy **v.4.2026a**、SAP API Policy FAQ **v1.3，2026 年 6 月**、
参考架构 137800，以及当前的 Integration Suite 文档。该 FAQ 属于解释性材料，
并不修改协议；SAP 表示在冲突情况下以适用协议和产品文档
为准。本页是技术评估，不是 SAP 认证或法律意见。
来源出处和代码证据见
[当前调研档案](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-21-sap-api-policy-custom-mcp.md)。

## 1. 两个常被混为一谈的问题

| 问题 | 所需的证据 | ARC-1 的立场 |
|---|---|---|
| 部署是否遵循 SAP 的自定义 MCP 架构？ | 已实现的管控，以及对照参考文档 137800 的部署验证 | 已存在许多管控；身份、作用域、韧性和运营条件需要下文的资格认定。 |
| 这种 API 访问和预期用法是否被允许？ | 适用协议、API Policy、产品文档以及任何必要的 SAP 授权 | 自定义 MCP 是被认可的选项。ARC-1 的直接 ADT 客户端在 FAQ Q33 中并未被明确列为受背书的开发渠道。 |

这两项要求是共同起作用的。BTP 部署或通过安全检查，都不能授权
一个本来受限的端点或用法。同样地，自定义 MCP 也并非天然被禁止。
SAP Note [3690029](https://me.sap.com/notes/3690029) 也区分了 clean-core 质量和
升级稳定性与 API 策略许可；一项评估并不能确立另一项。

## 2. SAP 推荐的架构，以及 ARC-1 在其中的位置

参考架构描述了 **模式 1：外部 MCP 服务器** 和 **模式 2：部署在 SAP BTP 上的自定义
MCP 服务器**。它的决策指南明确指出，需要在 BTP 上掌控自定义代码
的团队应采用模式 2，并应用全部治理管控。两种模式都承担相同的
横切义务，并把运维、维护和安全留给部署方。

对于共享的 ARC-1 服务，我们推荐模式 2，因为 ARC-1 要与相关的 BTP
服务集成。BTP 托管减少了基础设施工作量，但它并不自动满足架构要求。
模式 1 同样是有文档的选项，由运维方提供并验证必要的
身份、机密、TLS、监控和流量管控。

| 部署方式 | 适配度与边界 |
|---|---|
| 带严格主体传播的 BTP CF | 推荐的 ARC-1 基线。MCP 认证和按用户的 SAP 凭据支持身份隔离；请核实下面关于 Agent 身份和作用域的额外要求。 |
| 外部 Docker/npm HTTP 服务 | 对应模式 1。把全部治理要求应用到所选平台上。 |
| 共享的 SAP Basic 身份 | 受支持的配置，但归属范围比 PP 更窄。MCP 用户可以被单独认证，而 SAP 看到的是共享账户。它不提供按用户的 SAP 传播。 |
| 本地 stdio | 一种本地开发者设置，使用操作系统/进程访问和 SAP 认证，没有 MCP HTTP 认证边界。它不是共享服务，本地/开发/测试使用也不构成 API 策略豁免。 |

### 当前的管控评估

这是对仓库的能力评估，并非表明某个具体部署已启用或测试了每一项
管控。

| SAP 架构关注点 | ARC-1 提供了什么 | 仍需关注什么 |
|---|---|---|
| 有意义的工具与输入校验 | 基于意图的 ABAP 工具、schema、上下文压缩和受保护的变更 | 这些服务于开发任务；它们并不能确立 API 许可或业务流程适用性。 |
| 认证与用户上下文 | HTTP XSUAA/OIDC/API key 认证；严格 PP 可保留 SAP 用户 | 核实身份提供方的信任和 SAP 映射。仅靠 XSUAA 并不能证明实现了 SAP 所描述的完整 Cloud Identity Services 流程。 |
| 新的下游凭据 | 依赖 Destination 的用户上下文交换；通过 Cloud Connector 的本地部署 PP | 不要把每一次交换都等同于 RFC 8693。为所选 Destination 核实 audience、用户上下文和权限。 |
| 已注册的 Agent 身份和每工具的最小作用域 | ARC-1 作用域限制工具；审计包含 `clientId` 和 `clientAgent` | 由调用方提供的 `clientAgent` 只是一个审计标签。受支持的 PP 流程并不建立已注册的 Cloud Identity Services Agent 身份，也不为每个工具建立单独收窄的 SAP 凭据。 |
| TLS 与机密 | 默认开启证书校验；Destination/服务绑定集成 | 核实已部署连接上的 TLS 1.2+、专用机密存储和轮换。仅凭环境变量和服务绑定无法证明这一点；PP 仍需要应用凭据。 |
| API 配额与消费方限制 | HTTP/IP 限制、可选的按用户工具限制，以及共享的 SAP 请求并发上限 | `ARC1_RATE_LIMIT=0` 默认关闭按用户限制。一个工具可以发出大量 SAP 请求；要对照下游配额和所有副本评估容量。 |
| 超时与熔断器 | SAP HTTP 超时和有界的重试路径 | 没有内置的熔断器。信号量不会阻止对不可用后端的重复流量。常规信号量等待也缺少队列截止时间。 |
| 横向扩展 | 无状态的 MCP HTTP 传输层 | 缓存、限流器和部分协调机制是进程本地的。共享 Basic 的多目标模式要求单实例。 |
| 审计、追踪与告警 | 脱敏的审计事件；转发有效的入站 W3C 追踪上下文 | 配置保留期、访问权限和可用的告警。追踪转发不会创建收集器，也不会生成缺失的追踪。OWASP 映射不等于认证。 |
| 生命周期 | 带版本的发布和 schema 回归检查 | 运维方需要做依赖更新、客户端兼容性检查，并在 SAP 指南或 MCP 发生变化时进行评审。 |

实现证据和后续调研参见
[部署最佳实践](deployment-best-practices.md)、[速率限制](rate-limiting.md)、
[安全指南](security-guide.md) 以及
[调研档案](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-21-sap-api-policy-custom-mcp.md)。

## 3. API 策略到底说了什么

请把 [API Policy](https://help.sap.com/doc/sap-api-policy/latest/en-US/API_Policy_latest.pdf)
与[官方 FAQ](https://www.sap.com/documents/2026/04/e2a0665e-4c7f-0010-bca6-c68f7e60039b.html)一起阅读。
以下要点是对相关条款的转述；它们不替代条款本身。

### 3.1 已发布与非已发布 API（§1.1、§1.2）

已发布 API 包括在 SAP Business Accelerator Hub **或产品特定文档**中标明的 API，
用于其文档所述的目的。仅未出现在 Hub 上并不具有决定性。
其他接口需要有文档化的许可或 SAP 授权；客户和合作伙伴必须
核实自己使用的端点。客户自行开发的 ABAP 示例并不会把 SAP 提供的 ADT
端点变成客户自有的接口。

**FAQ Q33 给出了具体的 ADT 指引。** 它把 ADT API 归类为内部接口，并把开发
使用限制在受背书的渠道上。其示例包括 SAP 的 Eclipse ADT、abapGit、SAP 提供的开发者
工具、使用 SAP 发布工具链的 CI/CD，以及基于有文档的
Eclipse Java SDK 构建的内部开发者实用工具。

ARC-1 是一个调用 ADT HTTP 端点的独立 TypeScript 客户端。FAQ 并未明确
把这条访问路径列为受背书的。SAP 使用相同端点的工具、ADT 发现、
仅限开发场景的定位，或 BTP 托管，都不能确立对 ARC-1 的授权。在采用之前，
请就这一具体渠道和预期的 Agent 式开发用途（including dev/test）向 SAP
寻求澄清。对于有单独文档的非 ADT API，请单独评估。

### 3.2 Agent 式与生成式 AI 访问（§2.2.2）

第 2.2.2 节限制了文档化、受背书路径之外的、由 Agent 驱动的 API 调用序列和系统化的大规模提取。
**FAQ Q32 和 Q56 确认了自定义工具和
自定义 MCP 服务器的有条件路径**；参考文档 137800 给出了应遵循的架构。这支持把自定义 MCP
作为一种设计选择，同时保留对端点和预期用途的条件。FAQ Q37 也
明确指出 BTP 托管不是豁免。

**业务数据访问需要格外谨慎。** FAQ Q33 把应用表读取、业务
数据导出、后端 SQL、运行时业务集成和 Agent 式业务数据工作流排除在
ADT 预期的开发工具范围之外。除非该具体用途在适用协议下有文档化的许可或 SAP 授权，
否则请保持 `SAP_ALLOW_DATA_PREVIEW` 和 `SAP_ALLOW_FREE_SQL`
关闭。内部批准、技术授权或 ARC-1 的某个开关都不是那份许可。
对于业务数据集成，请选择为该用途记录在案的已发布业务 API。
参见 [授权](authorization.md#sap-api-政策数据预览和自由-sql-被管控是有原因的)中的技术门禁。

### 3.3 不得规避 API 管控（§3）

MCP 包装层、网关、替代路由或协议都不得规避 SAP 的 API 管控或协议
限制。ARC-1 的安全上限、包门禁和审计支持治理，但并不改变
SAP 允许什么。扩展也需要同样的端点和用途评审。网络层面的变通方案同样需要
对照其实际影响的管控来评审；技术兼容性不等于绕过它的许可。

### 3.4 速率限制与系统健康（§2.1、§2.2.1）

请遵守 API 配额、有文档的目的以及系统安全/稳定性约束。配置
按消费方的限制，为下游请求扇出设定预算，并与 SAP 运维方一起评估并发规模。
把 ATC 和 ABAP Unit 这类产生工作负载的读取也包括进来。仅靠只读设置、行数上限或
工具调用上限，无法证明每个下游 API 配额都被遵守。

## 4. 关于 MCP 网关的问题

**Integration Suite 是一个选项，而不是每个合规自定义 MCP 部署的前提条件**
（FAQ Q32）。SAP 推荐其托管的 MCP 基础设施用于受管控的工具访问。其当前
文档也描述了
[把远程 MCP 服务器作为来源使用](https://help.sap.com/docs/SAP_INTEGRATION_SUITE/9519789d5664487f8b9cd89eba514477/742216d01dfd4c58ab22090068216638.html)：
Integration Suite 可以代理已有的 MCP 服务器并施加安全与流量策略。
我们此前 7 月的评估认为只有「API 到 MCP 的包装」有文档记载，这一点已被取代。

有文档的远程服务器路径要求 Streamable HTTP、互联网 Destination、Integration
Cell 和合适的服务计划。ARC-1 提供 Streamable HTTP，因此这是一个值得评估的集成
路径。**此处并未验证 ARC-1 通过该网关的互操作性。** 在推荐某个配置之前，请分别验证
发现和运行时认证、用户与 Agent 身份、作用域、工具可见性、
追踪/审计归属、配额、错误和传输行为。
共享的服务凭据不得悄悄替换按用户的 SAP 身份。加入网关
同样不能解决 FAQ Q33 关于 ADT 渠道的问题。

## 5. 我们的建议

1. **把参考文档 137800 作为自定义 MCP 的主要设计基线。** 对共享的
   ARC-1 部署，优先采用模式 2；当模式 1 的各项管控由部署方提供并验证时，模式 1 仍然有效。
2. **在实施的同时解决 API 许可问题。** 盘点实际端点和预期的
   操作。对 ARC-1，向 SAP 询问在 FAQ Q33 下，这个直接 ADT HTTP 客户端是否是针对所提
   AI 辅助开发工作流的授权渠道，以及在什么条件下。
   请把 SAP 的答复与部署记录一并保存。
3. **从严格 PP 和保守的工具暴露开始。** 核实每个用户的 SAP 身份和
   授权；把写入、数据预览、SQL 和扩展限制在明确允许的范围内。
   只读默认值可以降低暴露面，但并不能确立许可。
4. **补齐部署的管控缺口。** 核实 Cloud Identity Services 集成、下游
   凭据身份/作用域、机密、TLS、API 特定配额、停机处理和可用的告警。
   记录尚未解决的要求，而不是仅凭现有代码就标记为已满足。
5. **在有用处评估托管式治理。** 通过 Integration Suite 进行远程 MCP 代理现在
   已有文档记载。在采用之前请验证 ARC-1 的流程；直接的模式 2 并不需要它。
6. **部署或指南发生变化时重新核查。** 保留来源版本、适用
   协议、已测试的配置以及剩余缺口。运维方责任对两种模式都适用。

## 参考

- [SAP API Policy](https://help.sap.com/doc/sap-api-policy/latest/en-US/API_Policy_latest.pdf) — v.4.2026a，核查于 2026-10-21。
- [SAP API Policy FAQ](https://www.sap.com/documents/2026/04/e2a0665e-4c7f-0010-bca6-c68f7e60039b.html) — v1.3，2026 年 6 月；尤其是 Q32–37 和 Q56。
- [Third-Party MCP Access to SAP Solutions](https://architecture.learning.sap.com/docs/ref-arch/137800) — 主要的自定义 MCP 架构与管控基线。
- [Agent Identity](https://architecture.learning.sap.com/docs/ref-arch/140bdb) — 已注册的 Agent 和保留的用户上下文；请核实租户可用性。
- [把远程 MCP 服务器作为 Integration Suite 来源](https://help.sap.com/docs/SAP_INTEGRATION_SUITE/9519789d5664487f8b9cd89eba514477/742216d01dfd4c58ab22090068216638.html) — 当前的托管代理选项。
- [OAuth User Token Exchange](https://help.sap.com/docs/CP_CONNECTIVITY/cca91383641e40ffbe03bdc78f00f681/e3c333f9de6245fca326993f2397c13a.html) 和 [OAuth Token Exchange](https://help.sap.com/docs/CP_CONNECTIVITY/cca91383641e40ffbe03bdc78f00f681/f4d28ea5a6ce441fb3dacce0a55d7a35.html) — 两种不同的 Destination 认证类型。
- [SAP Note 3690029](https://me.sap.com/notes/3690029) — clean-core 集成与 API 策略之间的区别。
- [当前 ARC-1 调研与缺口评估](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-21-sap-api-policy-custom-mcp.md) — 证据、修正和后续范围。
