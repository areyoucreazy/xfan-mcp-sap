# ARC-1 想法路线图

**最后复核：** 2026-12-01

本页是 ARC-1 的想法存放区。它记录**目前尚未实现**但值得做的工作，以免
它们消失，但它不是交付排期，也不回答“我们接下来该做什么？”。
列出某个想法并不承诺会把它做出来。

本页刻意不包含「已完成」章节。当某个想法已交付、被否决或已被另一项能力
完全涵盖时，请把它从本页移除。Git 历史仍是存档。

## 如何使用本页

- 在开 issue 或开始设计工作之前，按 ID、分类或关键词搜索。
- 在投入某一项之前，先读它的状态和恢复触发条件。
- 在实现之前，重新验证当前的产品、SAP 端点、MCP 规范以及链接的证据。
  一个搁置的想法可能已经过时。
- 每个可独立使用的成果只保留一行和一个详细章节。避免大而全的条目。
- 当新信息改变某个想法时，更新其优先级、工作量、分类、状态和证据。

### 每次变更都要保持同步

贡献者和编码 agent 在开始和结束一项变更之前都会查阅本页，
其中包括修复、文档、重构和研究。请在同一个 PR 中更新路线图：

- **以后要做的新工作：** 添加一个聚焦的想法，写明缺失的成果、证据或 PR 链接、
  优先级、工作量、分类、状态以及恢复它的条件。当已有条目涵盖同一成果时复用它；
  在分配未使用的 ID 之前先查看 Git 历史。
- **部分完成：** 只描述剩余的工作，并在概览和详情中重新评估标签。
- **完成：** 一旦成果已实现并验证，就移除概览行和详细章节。发布历史保留在[发布说明](release-notes.md)中。
- **PR 关闭但未实现：** 保留这个未完成的想法及其 PR 链接。

在 PR 描述中记录受影响的 ID，或在核查后写上「No roadmap impact」。
PR 模板包含这一检查项；无关的变更不需要改动路线图。

### 标签

优先级表达的是潜在价值或紧迫性，**而不是执行顺序**：

| 优先级 | 含义 |
|---|---|
| **P1** | 重要的战略、安全或兼容性缺口；定期复核 |
| **P2** | 今天已有可接受的变通方案或部分覆盖的实质性改进 |
| **P3** | 推测性的、小众的或被阻塞的想法；保留到其明确的触发条件出现 |

工作量是粗略的端到端估算，包含研究、实现、测试、文档和
评审：**XS**（数小时）、**S**（1–2 天）、**M**（3–5 天）、**L**（1–2 周）、**XL**（2–4 周）。
它不是承诺。

| 状态 | 含义 |
|---|---|
| **Ready** | 缺口和可信的实现方向已经明确 |
| **Needs research** | 成果有用，但契约或设计尚未得到充分验证 |
| **Blocked** | 缺少某个明确的外部或技术前置条件 |
| **Revisit on trigger** | 在该项说明发生了什么变化之前不要投入 |
| **Contributor-driven** | 有用的有界工作，只要有人补齐缺失的证据即可推进 |
| **Parked proposal** | 已存在大量前期工作，但在复活之前需要重新决策和评审 |

## 概览

该表格按分类分组，便于把它当作想法清单浏览，而不会暗示工作
顺序。

| ID | 想法 | 优先级 | 工作量 | 状态 | 分类 |
|---|---|---:|---:|---|---|
| [ARCH-01](#arch-01) | 发现驱动的端点路由 | P1 | M | Needs research | Architecture |
| [ARCH-02](#arch-02) | 服务端驱动的源码状态版本核验 | P3 | S | Ready | Architecture |
| [FEAT-59](#feat-59) | 可嵌入的多租户服务器 API | P3 | L | Revisit on trigger | Architecture |
| [FEAT-93](#feat-93) | 更广泛的固定 PP 变更能力 | P2 | L | Implementing (ADR-0011) | Architecture |
| [SEC-16](#sec-16) | 客户端 ID 元数据文档（CIMD / SEP-991） | P1 | XL | Parked proposal | Auth / Compatibility |
| [SEC-15](#sec-15) | 持久的 DCR 签名密钥生命周期 | P2 | L | Needs research | Auth / Operations |
| [COMPAT-06](#compat-06) | 超出直连 SAP 客户端之外的出站代理策略 | P2 | M | Needs research | Compatibility |
| [COMPAT-07](#compat-07) | CDS 视图实体替换血缘 | P2 | S | Needs research | Compatibility |
| [COMPAT-26](#compat-26) | CDS join 结果包装器血缘 | P3 | S | Needs research | Compatibility |
| [COMPAT-27](#compat-27) | 在数据源黑名单下验证 DCL 谓词血缘 | P2 | M | Needs research | Compatibility |
| [COMPAT-28](#compat-28) | 在数据源黑名单下验证扩展 CDS 视图血缘 | P2 | M | Needs research | Compatibility |
| [COMPAT-16](#compat-16) | API 发布目录清理 | P2 | S | Needs research | Compatibility |
| [COMPAT-17](#compat-17) | 直连包浏览器的发布覆盖范围 | P2 | S | Needs research | Compatibility |
| [COMPAT-18](#compat-18) | 7.50 上缓存未命中之后的 ADT 读取 | P2 | S | Needs research | Compatibility |
| [COMPAT-19](#compat-19) | 其余 BTP IDE 导航的资质认定 | P1 | S | Needs environment | Compatibility |
| [COMPAT-20](#compat-20) | AI 编辑的规范 ADT 编辑器身份 | P2 | M | Needs research | Compatibility |
| [COMPAT-21](#compat-21) | Eclipse Copilot 链接与精确的项目选择 | P2 | M | Needs research | Compatibility |
| [COMPAT-12](#compat-12) | 存在其他用户文本草稿时的删除 | P3 | S | Needs research | Compatibility |
| [COMPAT-15](#compat-15) | 空的非活动文本池恢复 | P2 | M | Needs research | Compatibility |
| [SEC-14](#sec-14) | DNS 重绑定与 Host 头加固 | P3 | M | Revisit on trigger | Security |
| [SEC-17](#sec-17) | 认定更多 abapGit 凭据回显格式 | P3 | M | Revisit on trigger | Security |
| [SEC-18](#sec-18) | SQL 和 CDS 函数的隐式数据读取 | P2 | M | Needs research | Security |
| [SEC-29](#sec-29) | 对 SAP 响应解析器做模糊测试 | P3 | S | Needs research | Security |
| [SEC-20](#sec-20) | 在 `main` 上要求依赖和 CodeQL 安全检查 | P1 | XS | Ready | Security |
| [SEC-21](#sec-21) | Socket 策略校准 | P3 | S | Revisit on trigger | Security |
| [SEC-22](#sec-22) | Docker 镜像、MCPB 包和可执行文件的 SBOM | P3 | S | Revisit on trigger | Security |
| [SEC-28](#sec-28) | 预期的 SAP 目标固定（系统、client、用户） | P3 | S | Needs research | Security |
| [SEC-19](#sec-19) | 已注册的 agent 身份与下游工具 scope | P2 | L | Needs research | Auth / Security |
| [SEC-23](#sec-23) | 本地 SAML bearer：更宽的校验 | P2 | M | Experimental | Auth / Security |
| [SEC-30](#sec-30) | 直连 SAP HTTPS 的客户端证书 | P3 | M | Revisit on trigger | Auth / Security |
| [SEC-24](#sec-24) | 直连 SAP 连接的证书固定 | P3 | M | Revisit on trigger | Security |
| [SEC-25](#sec-25) | OIDC 身份的按用户包列表 | P3 | M | Revisit on trigger | Auth / Security |
| [SEC-26](#sec-26) | 来自 XSUAA 属性的按用户动作限制 | P2 | M | Needs research | Auth / Security |
| [SEC-27](#sec-27) | 显示调用方包列表的工具描述 | P3 | S | Revisit on trigger | Auth / Security |
| [COMPAT-22](#compat-22) | Integration Suite 远程 MCP 发现与跨用户校验 | P2 | M | Needs research | Compatibility |
| [COMPAT-24](#compat-24) | 读取已删除对象时统一返回未找到 | P3 | S | Needs research | Compatibility |
| [FEAT-03](#feat-03) | 超越 BAdI 实现的增强编写 | P2 | L | Needs research | ABAP authoring |
| [FEAT-85](#feat-85) | 设置包和对象的 ABAP 语言版本 | P1 | M | Needs research | ABAP authoring |
| [FEAT-108](#feat-108) | 创建 RAP 服务定义扩展 | P2 | M | Needs research | ABAP authoring |
| [FEAT-101](#feat-101) | 业务配置生成器（`smbc`） | P2 | M | Needs research | ABAP authoring |
| [FEAT-102](#feat-102) | 生成器列表与更多 SAP 生成器 | P3 | M | Needs research | ABAP authoring |
| [FEAT-05](#feat-05) | 安全的重命名与提取重构 | P3 | L | Needs research | Developer workflow |
| [FEAT-21](#feat-21) | ABAP F1 文档 | P3 | S | Needs research | Developer workflow |
| [FEAT-106](#feat-106) | 在一个 BSP 应用中搜索文本 | P2 | S | Needs research | Developer workflow |
| [FEAT-30](#feat-30) | ABAP cleaner 集成 | P3 | L | Revisit on trigger | Developer workflow |
| [FEAT-66](#feat-66) | 破坏性动作的交互式确认 | P3 | L | Blocked | Safety / UX |
| [FEAT-75](#feat-75) | 将互相引用的对象作为一个集合删除 | P2 | S | Ready | Developer workflow |
| [FEAT-76](#feat-76) | 参数化的扩展服务调用 | P2 | M | Needs research | Integration |
| [FEAT-77](#feat-77) | 扩展的已验证只读 POST 操作 | P2 | M | Needs research | Integration |
| [FEAT-22](#feat-22) | 安全的 gCTS 变更工作流 | P3 | L | Needs research | Integration |
| [FEAT-107](#feat-107) | 推送前预览序列化后的 abapGit 文件 | P2 | M | Needs research | Integration |
| [FEAT-34](#feat-34) | 超越文本符号的翻译工作流 | P3 | L | Needs research | Localization |
| [FEAT-62](#feat-62) | 事务定义编写 | P3 | M | Blocked | Object coverage |
| [FEAT-70](#feat-70) | 更多表技术设置 | P3 | S | Needs research | Object coverage |
| [FEAT-72](#feat-72) | CDS 索引草稿、生命周期和 XINX 读取 | P3 | M | Blocked | Object coverage |
| [FEAT-73](#feat-73) | 更多服务端驱动的对象类型 | P3 | S | Needs research | Object coverage |
| [FEAT-99](#feat-99) | 其余 JSON 服务端驱动类型的 schema 检查 | P3 | S | Needs research | Object coverage |
| [FEAT-109](#feat-109) | IAM 发布与更多编写覆盖 | P3 | M | Needs research | Object coverage |
| [FEAT-100](#feat-100) | API 包及其分配的值帮助 | P3 | S | Needs research | Object coverage |
| [FEAT-78](#feat-78) | 保留并编辑表类型定义 | P2 | M | Needs research | Object coverage |
| [FEAT-09](#feat-09) | 跨 Trace 结果读取器 | P2 | M | Needs research | Diagnostics |
| [FEAT-69](#feat-69) | 更广泛的语法批处理资质认定 | P3 | S | Needs research | Diagnostics |
| [FEAT-105](#feat-105) | 为 include 语法检查指定调用方命名的主程序 | P3 | S | Revisit on trigger | Diagnostics |
| [FEAT-71](#feat-71) | 字典激活日志 | P3 | M | Needs research | Diagnostics |
| [FEAT-91](#feat-91) | 校验旧版 dump 用户过滤器 | P2 | S | Needs research | Diagnostics |
| [FEAT-74](#feat-74) | 认定 dump 过滤器的匹配行为 | P2 | S | Needs research | Diagnostics |
| [FEAT-94](#feat-94) | 在更多 release 上验证 dump feed 窗口 | P3 | S | Needs environment | Diagnostics |
| [FEAT-50](#feat-50) | ADT 类型探测的夹具覆盖 | P3 | XS each | Contributor-driven | Diagnostics |
| [FEAT-32](#feat-32) | 稳定的数据预览分页 | P3 | M | Needs research | Data access |
| [FEAT-86](#feat-86) | 更多存储文本档案与持久化 | P3 | M | Needs research | Data access |
| [FEAT-87](#feat-87) | 在常规数据查询中保留重复空格 | P2 | S | Needs research | Data access |
| [FEAT-88](#feat-88) | 应用日志发现与更广泛的资质认定 | P3 | M | Needs research | Data access |
| [FEAT-89](#feat-89) | 更多类型化的数据簇用例 | P3 | M | Needs research | Data access |
| [FEAT-95](#feat-95) | 废弃 TABLE_CONTENTS 的 sqlFilter | P3 | S | Needs research | Data access |
| [FEAT-98](#feat-98) | 原生 CDS 预览路由 | P3 | S | Revisit on trigger | Data access |
| [FEAT-90](#feat-90) | 超越源码的历史传输范围 | P2 | M | Needs research | Developer workflow |
| [FEAT-36](#feat-36) | 类型信息 | P3 | S | Blocked | Code intelligence |
| [FEAT-79](#feat-79) | 感知 DDIC 的依赖上下文 | P2 | M | Needs research | Code intelligence |
| [FEAT-96](#feat-96) | 有界的类概览与大读取策略 | P2 | M | Needs research | Code intelligence |
| [FEAT-97](#feat-97) | 完整的 SHLP 定义与生效追加 | P3 | M | Needs research | Object coverage |
| [FEAT-42](#feat-42) | 更多 CI 输出格式 | P3 | XS | Revisit on trigger | CI |
| [OPS-02](#ops-02) | 有界的深度健康检查 | P3 | S | Needs research | Operations |
| [OPS-05](#ops-05) | SAP Cloud Logging 与 OpenTelemetry | P2 | L | Revisit on trigger | Operations |
| [OPS-06](#ops-06) | 超越单目标 Cloud Connector PP 的按用户 SAP 会话复用 | P2 | M | Needs research | Operations |
| [OPS-07](#ops-07) | 已签名的单文件可执行程序 | P3 | M | Revisit on trigger | Operations |
| [OPS-08](#ops-08) | SAP 故障隔离与队列截止时间 | P2 | M | Needs research | Operations |
| [FEAT-07](#feat-07) | 原生 TLS 监听器 | P3 | M | Revisit on trigger | Operations |
| [DOC-02](#doc-02) | Basis 管理员手册 | P2 | M | Ready | Documentation |

## Architecture

<a id="arch-01"></a>
### ARCH-01 —— 发现驱动的端点路由

- **优先级 / 工作量 / 状态：** P1 / M / Needs research
- **分类：** Architecture

**想法。** 在 SAP 支持多条路由的地方，使用 ADT 发现来选择读取端点。

**为何仍在保留。** 普通的单身份 TABL 源码读取现在会使用声明的旧版
structures 服务，前提是它与 SAP_BASIS 750 SP02 的发现契约相符。DOMA、DDLX、BDEF 和
SRVB 仍使用各自的原生集合路径。ENHO 有按子类型区分的读取器和 release
保护。进一步的路由变更需要兼容替代方案的证据，或者误路由的证据。

**如何恢复。** 当确认了具体的误路由及其安全的原生
替代方案时，重新审视其余的家族。发现不可用时保持现有行为，并至少在两个 release 上
以调用方的 SAP 身份验证替代方案。
参见[最初的路由方案](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-05-08-discovery-driven-endpoint-routing.md)。

<a id="arch-02"></a>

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
[直连 SAP 客户端代理配置](configuration-reference.md#tls-代理说明)

**何时恢复。** 某个部署能在特定出站客户端上复现故障。为其
重定向、TLS 和 `NO_PROXY` 行为做资质认定，在相关处还要覆盖 OAuth 元数据。保持 Destination
Service 和 Cloud Connector 的路由相互隔离。[最初的直连 ADT 方案](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/http-forward-proxy-env-support.md)

<a id="compat-07"></a>

### COMPAT-07 —— CDS 视图实体替换血缘

- **优先级 / 工作量 / 状态：** P2 / S / Needs research
- **分类：** Compatibility

**剩余缺口。** [#848](https://github.com/arc-mcp/arc-1/pull/848) 通过 `DDLDEPENDENCY OBJECTTYPE=VIEW`
映射基于 DDIC 的替换 SQL 视图。SAP 也允许 CDS 视图实体替换；
这些目前未映射，会失败关闭。

在 [#912](https://github.com/arc-mcp/arc-1/issues/912) 之后的图遍历中，直接 CDS 视图实体和
事务投影视图已被处理。在 758 SP02 和 816 SP01 上的只读检查
发现每个系统各有两个活动的表替换，两者都是经典的。由于两种 CDS 形式都有 `STOB`
行，视图实体映射需要独立证明目标种类。SAP 激活代码
印证了实体名称形式。参见[目录证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-compat-07-replacement-catalog.md)。

**如何恢复。** 一个使用 CDS 视图实体替换的实况表、经过核验的 `VIEWREF`/`STOB` 身份，
以及在扩大目录 join 之前的图别名/黑名单回归测试。

<a id="compat-26"></a>
### COMPAT-26 —— CDS join 结果包装器血缘

- **优先级 / 工作量 / 状态：** P3 / S / Needs research
- **分类：** Compatibility

**剩余缺口。** 在实验性数据源黑名单启用时，包含 `TYPE=RESULT` 节点的 CDS 依赖图
会被当作不支持的种类而拒绝。SAP 在 join 后的视图周围发出这个匿名包装器，
而通过它读取的关联目标也会受影响；`/SSB/CORE_DD_TILE` 在
758 和 816 上都有一个。参见
[抓取笔记](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-cds-set-operation-lineage.md#remaining-unsupported-shape)。

**如何恢复。** 一份用户报告，或展示该包装器可能具有哪些关系和内容的抓取记录。
像对待集合操作数一样校验其确切形态，把它的来源传入常规检查，并
对未知种类保持失败关闭。

<a id="compat-27"></a>
### COMPAT-27 —— 在数据源黑名单下验证 DCL 谓词血缘

- **优先级 / 工作量 / 状态：** P2 / M / Needs research
- **分类：** Compatibility

**剩余缺口。** 当前的黑名单拒绝带访问控制的 CDS 视图。SAP 的 SQL 依赖
图能识别 DCL 对象，但可能省略其谓词所用的关联目标和用户自定义 aspect 来源。
仅凭图血缘就放行这类视图，可能通过结果行是否存在而暴露被封锁的源。失败关闭的拒绝
保护了边界，但限制了标准视图的可用性。

**如何恢复。** 在有代表性的 750/758/816 系统上抓取活动的 DCL 源码以及关联/aspect 解析结果。
在放行某个视图之前，证明其每个谓词来源及其嵌套血缘；
保持不完整的 DCL 元数据失败关闭。

<a id="compat-28"></a>
### COMPAT-28 —— 在数据源黑名单下验证扩展 CDS 视图血缘

- **优先级 / 工作量 / 状态：** P2 / M / Needs research
- **分类：** Compatibility

**剩余缺口。** 当活动的 DDLS 元数据声明了视图扩展时，当前的黑名单会拒绝该 CDS 视图。
仅凭 SQL 依赖图无法证明所有扩展来源或表达式，
因此从图中放行基础视图可能漏掉被封锁的表。该拒绝守住了策略
边界，但限制了对扩展视图的访问。

**如何恢复。** 在有代表性的 750/758/816 系统上抓取扩展元数据、活动源码和依赖图。
在放行基础视图之前，证明每个扩展贡献者及其嵌套
血缘；保持不完整的扩展元数据失败关闭。

<a id="compat-16"></a>
### COMPAT-16 —— API 发布目录清理

- **优先级 / 工作量 / 状态：** P2 / S / Needs research
- **分类：** Compatibility

**剩余缺口。** 在 816 和 BTP 上，最初的「C4 在 C1 之后」测试在 C4 仍处于 RELEASED 状态时
删除了它的类：可见性不匹配的错误掩盖了已应用的发布。
负责人已不存在，但仍残留一条 APIS 目录条目。[#967](https://github.com/arc-mcp/arc-1/pull/967)
现在会披露实际状态和撤销说明。对 816 和 BTP 的全新验证表明，
在删除前撤销每个已发布的契约不会留下目录条目；对旧残留的受支持
恢复仍未得到证明。删除后空的 API_STATE
并不能证明撤销发生在删除之前。参见[方案](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-10-09-api-release-visibility.md)。

**如何恢复。** 在一次性可丢弃的类上隔离原生的已发布契约删除行为，
并为已存在的 APIS 残留建立受支持的 ADT 修复。核验负责人
和目录状态，保留用户意图，绝不编辑目录行，也不给删除
添加自动撤销。已存在的 BTP SUSH 条目是另一份证据。

<a id="compat-12"></a>
### COMPAT-12 —— 存在其他用户文本草稿时的删除

- **优先级 / 工作量 / 状态：** P3 / S / Needs research
- **分类：** Compatibility

**剩余缺口。** 在声明了文本池服务的地方，程序和功能组
删除会持有负责人和文本池锁，并拒绝显式的非活动文本池元数据；它绝不
自动激活草稿。经过验证的发现机制可以在没有该服务的
旧系统上允许仅负责人删除，在那里无法检查非活动的 SAP GUI 文本草稿。
调用方的非活动 feed 不是归属或缺失检查。
剩余的资质认定涉及两个用户、记录传输和主体
传播，包括共享请求之外的草稿以及竞争的锁。参见
[跨用户删除证据](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-10-09-cross-user-text-delete.md)。

**如何恢复。** 两个已授权的 SAP 测试身份：以一个用户保存草稿，
以另一个用户尝试 PROG/FUGR 删除，共享传输请求内部和外部都要做，
包括锁竞争和主体传播。确定 feed 可见性、
SAP 的激活/删除授权以及现有保护机制的行为；
保留按用户身份、包检查和原生授权。避免静默地
激活或丢弃另一个用户的草稿。

<a id="compat-15"></a>
### COMPAT-15 —— 空的非活动文本池恢复

- **优先级 / 工作量 / 状态：** P2 / M / Needs research
- **分类：** Compatibility

**剩余缺口。** 空的 CLAS/FUGR 文本池即便收到成功的
激活响应和空的非活动对象 feed，也可能仍处于非活动状态（758/816；CLAS 还包括 BTP）。
写入会报告明确的文本池状态，并跳过已被证明处于活动、且已为空的符号
保存。它们不会修复已有草稿。清除一个从未激活过的非空草稿
仍可能产生这种状态；仅靠符号无法确立整个文本池为空。

**如何恢复。** 一个受支持的原生修复，或一个经过资质认定的整池前置条件，
用于在活动/工作版本以及所有部分之间拒绝这个危险的清除操作。
保留草稿和按用户授权；不要添加占位文本，也不要自动写入
目录行。参见
[状态方案](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-10-12-text-pool-state.md)。

<a id="compat-17"></a>
### COMPAT-17 —— 直连包浏览器的发布覆盖范围

- **优先级 / 工作量 / 状态：** P2 / S / Needs research
- **分类：** Compatibility

**剩余缺口。** 原生 740 SP04 和包专属的拒绝仍未验证。
显式的 `packageScope=direct` 已在 750 SP02、758 SP02、816 SP01
和 BTP ABAP Environment 921 SP03 上完成实跑资质认定。一个经过独立验证的空包和一个
缺失的名称在 758 和 921 上产生了完全相同的零字节根，因此现有的
结果歧义错误对两者都适用。参见
[资质认定记录](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-direct-package-browser-qualification.md)。

**如何恢复。** 在 740 SP04 上提供脱敏的原生根/展开证据，或提供
同一身份下的原生信号，以确立受限权限下的空包可见性。保留直接范围、
client 预算和未知的完整性。参见 [#1065](https://github.com/arc-mcp/arc-1/issues/1065)、
[最初的研究](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-22-legacy-package-browser.md)
（[研究 PR #1071](https://github.com/arc-mcp/arc-1/pull/1071)）和
[实现方案](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-10-22-direct-package-browser.md)。

<a id="compat-18"></a>
### COMPAT-18 —— 7.50 上缓存未命中之后的 ADT 读取

- **优先级 / 工作量 / 状态：** P2 / S / Needs research
- **分类：** Compatibility

**证据。** 7.50 的 ICM 会为缺少 `sap-cache-control` 的那个确切 URL 缓存 404
（默认 60 秒）。发送 `+0` 的 7.58 或 8.16 系统则不会缓存这些未命中。
[#1266](https://github.com/arc-mcp/arc-1/pull/1266) 用一个重试提示关闭了已报告的
[消息类案例](https://github.com/arc-mcp/arc-1/issues/1261)。
[7.50 程序复测](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-prog-inactive-package-lookup.md)验证了
一个 `PROG` 可以在默认包元数据 URL 仍返回 404 的情况下拥有已保存的源码。
ARC-1 现在在这种情形下使用原生的非活动元数据来核实程序所属的包。

**剩余缺口。** 源码 URL 本身先前的一次未命中仍可能延迟程序源码读取。
其他对象家族，包括消息类，仍可能反复收到元数据 404。
如果两个程序元数据 URL 都有缓存的未命中，包检查仍会拒绝该操作。

**如何恢复。** 在一次真正的未命中之后，为受影响的特定端点认定一种原生的替代读取方式。
核验所请求的版本并回读已保存的对象。在元数据授权变更的地方，
保留失败关闭的包检查。

<a id="compat-19"></a>

### COMPAT-19 —— 其余 BTP IDE 导航的资质认定

- **优先级 / 工作量 / 状态：** P1 / S / Needs environment
- **分类：** Compatibility

**剩余缺口。** A4H/100 有成功的发现/源码样本，但反复出现 120 秒的源码
读取超时，在原来的 0.9.27 上也能复现。第二用户的 SAP 身份、一个已知但未授权的
实况 `xsuaa-attribute` 目标，以及仅 PP 的多实例路由仍未做资质认定。

**已验证。** 公共路由 OAuth、固定/聚合 PP 和共享 Basic 读取、请求内
Eclipse 首选项、重启/令牌刷新，以及实际的 Copilot → SAP ADT MCP → VS Code 打开。
[证据与超时追踪锚点](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-verification.md#historical-btp-matrix)。

**如何恢复。** 追踪 client-100 的 SAP/Connectivity 源码路径，获得第二个已授权身份
和一个被拒绝目标的账户，然后测试一个隔离的仅 PP 多实例部署。保持现有的
共享 Basic 测试应用只在一个实例上运行。保留必需的聚合 `target`；过期的 Copilot 校验器
恢复方式为重新加载窗口并使用稳定、独立的条目。

<a id="compat-20"></a>
### COMPAT-20 —— AI 编辑的规范 ADT 编辑器身份

- **优先级 / 工作量 / 状态：** P2 / M / Needs research
- **分类：** Compatibility

**剩余缺口。** 规范打开并不能确立脏缓冲区复用、Keep/Undo、保存、
校验、传输或激活与 [ABAP Bridge](https://github.com/arc-mcp/arc1-abap-bridge) 的对等性。
本地 ADT 会话恢复、同名/同类型冲突、include 和其他客户端也都需要资质认定。

**已验证。** 简化运行时 `7b00407a` 通过了固定/聚合 BTP 读取、SAP 名称/类型
解析、精确 URI 编码、点击接口/CDS 打开以及一个显式的缺失对象停止案例。
早期的原生错误重试失败；指令无法强制跨服务器行为。
[当前验收](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-verification.md#final-simplified-runtime-acceptance)。

**如何恢复。** 诊断本地会话登出；在一次性对象上测试脏缓冲区和每种编辑/保存操作。
一个本地选择器可以保存每位开发者已确认的连接/目标映射；
SAP 的首个匹配 SID 回退无法核实后端/client。ARC-1 中不再保留 VS Code 映射设置。
[决策与最初需求](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-decisions.md)。

<a id="compat-21"></a>
### COMPAT-21 —— Eclipse Copilot 链接与精确的项目选择

- **优先级 / 工作量 / 状态：** P2 / M / Needs research
- **分类：** Compatibility

**剩余缺口。** 直接点击 Eclipse Copilot 以及精确的项目/后端匹配。用户截图
显示选择器和源码，但无法确定是直接链接还是相邻的 HTTP 交接链接发起的。
相同的 SID/client 可能描述不同的后端；ARC-1 无法强制选择器行为。

**已验证。** 本地 `npx`、HTTP/BTP 固定/聚合读取、首选项转发、渲染、
重启恢复以及 CLAS/INTF/PROG/DDLS 的原生对话框打开。隔离的 Claude 插件首选项
替换通过；已安装的 ARC-1 UI 和 Desktop 打开仍未做资质认定。
带命名空间的 Eclipse 打开未经验证。实况 HTTP 证据使用了已退役的合并 `on` 模式；
当前的 `eclipse`-only 模式已有自动化覆盖，仍待一次新鲜的实况 Eclipse 运行。

**如何恢复。** 启用 `adt` 处理器，并手动点击一个只含直接
链接的新答案。在更丰富的链接或配套方案之前，先对项目名称权威来源、冲突、
缺失/云项目和其他操作系统做资质认定。保持按客户端选择启用；
在制定最低客户端策略之前，插件下拉菜单暂缓。
[选项与证据限制](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-decisions.md#eclipse-contract-and-unresolved-selection)。

<a id="sec-14"></a>
### SEC-14 —— DNS 重绑定与 Host 头加固

- **优先级 / 工作量 / 状态：** P3 / M / Revisit on trigger
- **分类：** Security

**想法。** 为那些 ARC-1 在没有可信反向代理的情况下即可被访问的自托管 HTTP 部署，
增加显式的主机名/来源强制校验。

**为何仍在保留。** 之前在
[PR #500](https://github.com/arc-mcp/arc-1/pull/500) 中的实现被推迟。强制认证和
推荐的反向代理部署降低了当前的紧迫性，但它们并没有让这一类
加固普遍失去意义。

**何时恢复。** ARC-1 支持或记录了一种暴露的自托管拓扑，且该拓扑无法依赖
可信代理。把此前的工作 rebase 过来，并重新评估转发头部的信任，而不是假定
旧补丁仍然正确。

<a id="sec-17"></a>
### SEC-17 —— 认定更多 abapGit 凭据回显格式

- **优先级 / 工作量 / 状态：** P3 / M / Revisit on trigger
- **分类：** Security

**已验证。** [#894](https://github.com/arc-mcp/arc-1/pull/894) 覆盖了可识别的凭据
标签、敏感 URL 和未解析的编码。合成调度器测试现在覆盖了错误中的请求内
值匹配、仓库检查以及 HTTP 200 的 clone/pull 对象诊断。

**剩余缺口。** 真实的 SAP 回显未经验证。嵌在单词中的短值以及任意
变换都超出了匹配规则的范围。匹配到一个常见单词可能遗漏普通细节。

**何时恢复。** 某份私下报告的、已脱敏的 SAP 诊断指出了当前覆盖之外的
回显格式，或某种遗漏干扰了正常使用。用惰性
夹具建模该形态，并验证它对普通诊断的影响。

<a id="sec-18"></a>
### SEC-18 —— SQL 和 CDS 函数的隐式数据读取

- **优先级 / 工作量 / 状态：** P2 / M / Needs research
- **分类：** Security

**剩余缺口。** SQL 依赖图遗漏了货币/单位换算
函数所读取的 Customizing 表；在 750、758 和 816 上都能复现。直接的 SQL 时区函数同样可能
暴露被封锁的 `TTZCU` 值。当前的黑名单检查会拒绝活动 CDS 源码中已知的隐式依赖和
未经评审的函数调用，并在直接 SQL 中只允许经过评审的、与表无关的标量
函数。后端隐式读取的完整集合尚未得到证明。参见此前的
[CDS 元数据证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-04-issue-912-cds-lineage.md#separately-tracked-limitations)。

**如何恢复。** 研究权威的函数依赖元数据，或在有代表性的 release 上确定一份经过正面审计的
函数子集。对新的或未证明的隐式读取函数保持
失败关闭；不要从当前图或猜测的表列表推断出完整的血缘。

<a id="sec-29"></a>
### SEC-29 —— 对 SAP 响应解析器做模糊测试

- **优先级 / 工作量 / 状态：** P3 / S / Needs research
- **分类：** Security

**想法。** 为读取 SAP 响应的解析器做基于属性或模糊测试：`src/adt/xml-parser.ts`、
feed/dump 解析器、错误文本提取以及有界响应处理。vibing-steampunk 的模糊测试
在其解码器中发现了三处无界分配（v2.59.0）。

**为何仍在保留。** ARC-1 测试的是来自实况的夹具以及有针对性的格式错误、超大和
对抗性输入。CI 测试套件缺少有界的模糊测试或基于属性的解析器作业。
[错误与文本解析器测试](https://github.com/arc-mcp/arc-1/blob/main/tests/unit/adt/errors.test.ts)、
[响应预算测试](https://github.com/arc-mcp/arc-1/blob/main/tests/unit/adt/http.test.ts)、
[vibing-steampunk v2.59.0](https://github.com/oisee/vibing-steampunk/releases/tag/v2.59.0)。

**如何恢复。** 挑选一个小型、维护良好的库（例如 fast-check），为每次运行设定边界，使 CI
耗时保持平稳，从 XML 错误和 feed 解析器开始，并把每一个发现都变成固定的
回归夹具。

<a id="sec-20"></a>
### SEC-20 —— 在 `main` 上要求依赖和 CodeQL 安全检查

- **优先级 / 工作量 / 状态：** P1 / XS / Ready
- **分类：** Security

**剩余缺口。** 安全检查会在 PR 上报告，但没有规则集要求它们执行。一个报红的
`Dependency security` 检查或一个高危的 CodeQL 发现都不会阻止合并。`main` 规则集只有
删除、非快进和 PR 规则（核查于 2026-11-01）。

**如何恢复。** 为默认分支添加一个包含两条规则的规则集：

- 来自 GitHub Actions 的必需状态检查 `Dependency security`（集成 ID `15368`）。不要开启
  「require branches to be up to date」：那会在每个开放的 PR 上强制重新合并并跑完整 CI。
- 一条针对 CodeQL 的 `code_scanning` 规则，安全告警级别为 `high_or_higher`，一般告警级别为
  `none`。不要改为要求 `CodeQL` 状态检查。

启用之前，在普通 PR、发布 PR 和 Dependabot PR 上观察合并面板：

- 发布 PR 只有在维护者批准后才会运行其工作流：
  [#1093](https://github.com/arc-mcp/arc-1/pull/1093) 从未运行 Dependency Review，
  [#1079](https://github.com/arc-mcp/arc-1/pull/1079) 运行了。必需检查会一直等到那时。
- 尽管每次分析都通过了，`CodeQL` 在 #1079 上仍为 `neutral`。请确认这不会阻塞合并。
- [GitHub 豁免 Dependabot PR](https://docs.github.com/en/code-security/concepts/code-scanning/merge-protection#exceptions-and-limitations)
  —— 由默认设置分析的 PR 不受代码扫描规则约束，因此那里只有 `Dependency security` 适用。

之后，验证一个无害的失败检查会被拒绝，并更新
[第 13 节](security-guide.md#13-依赖与供应链安全)中的警告。

<a id="sec-21"></a>

### SEC-21 — Socket 策略校准

- **优先级 / 工作量 / 状态：** P3 / S / 触发时再议
- **类别：** 安全

**尚未解决的缺口。** Socket GitHub App 会对每个 PR 报告结果，但 ARC-1 尚未验证其
仪表板策略在真实依赖变更上是否会拦截任何东西。

**何时重启。** 客户要求拦截恶意包，或 SEC-20 已就位且把 Socket 加进去会有帮助时。
先在真实依赖 PR 上复核结果，拦截已知恶意软件，并把安装脚本、网络访问这类行为信号
保留为警告，因为正常包也会触发它们。此后才能把
`Socket Security: Pull Request Alerts` 加入必需检查项。

<a id="sec-22"></a>
### SEC-22 — Docker 镜像、MCPB 捆绑包和可执行文件的 SBOM

- **优先级 / 工作量 / 状态：** P3 / S / 触发时再议
- **类别：** 安全

**尚未解决的缺口。** 发布流程只针对根 npm 生产依赖图发布 SBOM。它没有描述
镜像中的 Alpine 包、移除 `better-sqlite3` 之后的 MCPB，也没有描述可执行文件。
定时扫描还会重建镜像，因此对已发布的摘要说明不了任何问题。

**何时重启。** 部署这些制品之一的客户需要其清单时。从构建产物生成各自的
SBOM，保持发布流程不做门禁，不要复用 npm 的 SBOM。

<a id="sec-28"></a>
### SEC-28 — 预期的 SAP 目标固定值（系统、客户端、用户）

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 安全

**想法。** 提供一组可选设置，指明单目标实例必须连到哪个 SAP 系统 ID、客户端以及
（共享 Basic 场景下的）用户。ARC-1 会在转发第一个工具操作前验证实际连上的身份，
并在已认证的 SAP 会话变化时重新检查。出现不匹配就拒绝该调用。vibing-steampunk 以
`--expect` 的形式提供这一能力（v2.60.0，
[对比说明](https://github.com/arc-mcp/arc-1/blob/main/docs/compare/01-vibing-steampunk.md)）。

**为何仍未实现。** 单目标模式信任已配置的 `SAP_URL`/Destination。
`ARC1_IDE_SYSTEM_ID` 和 `ARC1_SYSTEM_LABEL` 只是标签而非校验，因此主机名拼错、
`.mtaext` 被复制，或 Destination 被改指向另一个系统，都不会被发现。多目标会校验并使用
Destination 上配置的 `sap-sysid` 和 `sap-client` 来做路由和请求配置
（[注册表](https://github.com/arc-mcp/arc-1/blob/main/src/server/destination-registry.ts)，
[运行时](https://github.com/arc-mcp/arc-1/blob/main/src/server/multi-target-runtime.ts)）。
它把解析出的 Destination 与其描述符比对。但没有任何检查会把这些配置值与实际连上的
SAP 后端所报告的身份做比较。

**重启方式。** ARC-1 已经能从 `GET /sap/bc/adt/core/http/systeminformation` 读取
`userName`（[辅助代码](https://github.com/arc-mcp/arc-1/blob/main/src/adt/system-information.ts)）。
[BTP 包责任人检查](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-btp-package-responsible.md)
已验证了用户名。在 SAP_BASIS 7.58 上做的一次独立只读 HTTPS Basic 检查返回了非空的
用户名以及系统 ID 和客户端两个字段。两次检查都没有触发身份不匹配。较旧的后端可能缺少
该资源。[abap-adt-api v10.0.0 的实现](https://github.com/marcellourbani/abap-adt-api/commit/f9ea76f)
在该响应上定义了 `systemID` 和 `client` 类型。验证 SAP 返回这两个字段，且它们
能标识 7.50、7.58、8.16 和 BTP 上实际连上的后端。必要时另找一个廉价的只读来源。
[sapcli](https://github.com/jfilak/sapcli/blob/87e7701/sap/adt/system.py) 也读取
`systemID`，并为系统元数据使用独立的 Atom feed。已配置的逻辑系统名在系统复制之后仍
可能保留原 SID。必须取自实际连上的系统的身份。[vibing-steampunk #382](https://github.com/oisee/vibing-steampunk/issues/382)
记录了不匹配问题。为按用户的 PP 定义行为（只检查 SID/客户端），把任何缓存的校验限定在
已认证的 SAP 会话范围内，并以一条点名预期值与实际值、但不含
任何机密信息的错误来失败关闭。

<a id="sec-19"></a>
### SEC-19 — 注册的 Agent 身份与下游工具作用域

- **优先级 / 工作量 / 状态：** P2 / L / 需要调研
- **类别：** 认证 / 安全

**想法。** 调研一种受支持的凭据流，能携带已注册的 Cloud Identity Services
Agent 身份和原始用户上下文，并对所调用的工具收窄下游权限。

**为何仍未实现。** SAP 参考文档 137800 要求具备这些属性。ARC-1 的 PP 流程保留了用户上下文，
但 `clientAgent` 只是一个审计标签，MCP 工具作用域也不会按工具收窄 SAP 凭据。
参见[2026-10-21 的证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-21-sap-api-policy-custom-mcp.md)。

**重启方式。** 需要租户/版本特定的 SAP 文档，以及一个支持所需 Agent 注册、
委托和作用域契约的测试租户。在不扩大现有 PP 或多目标例外的前提下，
验证用户/Agent 归属和失败关闭行为。不要凭空发明 IAS 部署
要求，也不要宣称这解决了另一个独立的 ADT 通道权限问题。

<a id="sec-23"></a>
### SEC-23 — 本地 SAML Bearer：扩大校验范围

- **优先级 / 工作量 / 状态：** P2 / M / 实验性
- **类别：** 认证 / 安全

**尚未解决的缺口。** 实验性的单目标 OIDC 签发方会为显式配置、由管理员控制的
NameID 声明签发一份短生命周期的 SAML bearer 断言。SAP 在 SAML2 中信任其证书。
[部署指南](local-sso-experimental.md)、[ADR-0011](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0011-local-saml-bearer-issuer.md)、
[已完成的设计计划](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/completed/2026-11-14-local-saml-bearer-pp-experimental.md)
和安全风险登记表描述了本 PR 的范围。

在 A4H 758/001 上，20 次顺序 SAML 读取创建了 20 条 `SECURITY_CONTEXT` 记录，每次调用一条。
使用同一 Cookie 的 SAP 登出会立即移除孤立记录；随后有界的自动清理通过了
50 次顺序读取加 10 次并行读取和 6 次更新，测试用户的记录数
立即以及 10 秒后都回到基线。对于这一实测的会话压力场景，不再需要按用户复用会话。
IAS 令牌作用域/声明映射和最终构建 816 上的覆盖仍未验证。
A4H 758 接受了一个无关的 Recipient；R25 记录了这一可接受的剩余风险以及按目标的密钥
要求。

**何时重启。** 受支持的部署在登出后仍遭遇 SAP 会话压力、IAS 可用于
端到端测试，或其他 S/4HANA 版本需要做资格认定时。任何未来的
会话复用都必须绑定到已验证的用户和凭据生命周期，考虑过期
与吊销，绝不跨用户，也绝不回退到 `SAP_USER`。

<a id="sec-30"></a>
### SEC-30 — 直连 SAP HTTPS 的客户端证书

- **优先级 / 工作量 / 状态：** P3 / M / 触发时再议
- **类别：** 认证 / 安全

sapcli 可以用证书和私钥进行出站 HTTPS。ARC-1 已经支持通过 Cloud Connector 的受管主体传播。提供给直连的客户端证书会引入另一套 SAP 身份和密钥生命周期。[sapcli 实现](https://github.com/jfilak/sapcli/commit/858d6a6)、[ARC-1 企业认证](enterprise-auth.md)。

**何时重启。** 直连部署需要证书认证，并且能提供测试身份、信任链和轮换流程时。在续期和过期过程中演示证书映射到哪个 SAP 用户。在添加配置之前，先在目标部署中完成按用户隔离的资格认定。

<a id="sec-24"></a>
### SEC-24 — 直连 SAP 连接的证书固定

- **优先级 / 工作量 / 状态：** P3 / M / 触发时再议
- **类别：** 安全

**想法。** 提供一个 `SAP_TLS_PINNED_SHA256` 设置，按 SHA-256 指纹接受且仅接受一张 SAP 证书，
这是[#1272](https://github.com/arc-mcp/arc-1/issues/1272) 中针对自签名系统
（通过 IP 地址访问）提出的需求。

**为何仍未实现。** 文档给出的路径无需代码即可覆盖该场景：用 `NODE_EXTRA_CA_CERTS`
信任导出的证书，并以证书中的名称访问该系统
（[配置参考](configuration-reference.md#自签名证书或在不使用-sap_insecure-的情况下按-ip-地址访问)）。
在 Node 22 上用 undici 8.12.4 做本地探测，发现实现时有两个陷阱：

- 对自签名或不受信任的证书，`checkServerIdentity` 不会被调用。在 `rejectUnauthorized: false`
  加上一个返回错误的 `checkServerIdentity` 的情况下，请求仍然以 HTTP 200 通过。固定值必须
  在自定义 undici 连接器中于握手之后检查。
- 在恢复的 TLS 会话上，`getPeerCertificate()` 返回空证书。连接器需要
  `maxCachedSessions: 0`，并且必须把缺失证书视为不匹配。

**何时重启。** 用户反馈其环境中既无法使用受信任证书，
也无法添加 hosts 记录时。

<a id="sec-25"></a>

### SEC-25 — OIDC 身份的按用户包列表

- **优先级 / 工作量 / 状态：** P3 / M / 触发时再议
- **类别：** 认证 / 安全

**想法。** 除了从 XSUAA 属性 `arc1_packages` 读取，也从一个经过验证的 OIDC 声明（例如 Entra ID 组或应用角色映射）读取按用户的包列表。

**为何仍未实现。** 第一个版本（[#1307](https://github.com/arc-mcp/arc-1/issues/1307)）仅支持 XSUAA。使用 `ARC1_USER_PACKAGE_AUTHORIZATION=xsuaa-attribute` 时，OIDC 用户不带任何属性，因而无法写入。声明来源需要自己的契约，涵盖声明名称、跨组的并集、大小限制和吊销，并且需要至少来自一个身份提供方的实测证据。

**何时重启。** 通过 OIDC 认证的部署需要按用户收窄包范围时。

<a id="sec-26"></a>
### SEC-26 — 来自 XSUAA 属性的按用户操作限制

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 认证 / 安全

**想法。** 从一个经过验证的 XSUAA 属性按用户收窄 `SAP_DENY_ACTIONS`，这样共享实例上的一个组比另一个组获得更少的工具操作（例如不允许删除或不允许传输操作），而无需第二个实例。

**为何仍未实现。** 从[#1307](https://github.com/arc-mcp/arc-1/issues/1307) 延后，该议题只覆盖包。作用域对此来说太粗，而 XSUAA 会跨角色并集属性值，因此来自一个角色的黑名单会被没有该属性的角色抵消。设计必须决定在这种并集语义下采用允许还是拒绝语义，以及工具列表如何反映结果。

**何时重启。** 某个部署需要在一个实例上按用户组区分操作集合，并且一种白名单设计能在并集语义下成立时。

<a id="sec-27"></a>
### SEC-27 — 在工具描述中显示调用者的包列表

- **优先级 / 工作量 / 状态：** P3 / S / 触发时再议
- **类别：** 认证 / 安全

**想法。** 在按用户包列表生效后，在 `SAPWrite` 描述中显示调用者的有效包而不是服务器列表，这样模型就不会提出被用户授权拒绝的包。

**为何仍未实现。** 从[#1307](https://github.com/arc-mcp/arc-1/issues/1307) 延后。工具描述由服务器配置构建，并被工具定义快照冻结；按用户的描述还会为每个会话消耗 schema 预算。

**何时重启。** 授权被收窄的用户反馈反复出现因描述导致的写入被拒时。

<a id="compat-22"></a>
### COMPAT-22 — Integration Suite 远程 MCP 发现与跨用户验证

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 兼容性

**想法。** 在只读网关路由上完成原生工具发现、双用户授权和目标 VS Code 助手的资格认定。参见[免费试点与可重复测试](https://github.com/arc-mcp/arc-1/blob/main/docs/research/sap-mcp-gateway-retest.md)。

**为何仍未实现。** v0.9.27 的免费试点从一份独立的 schema 目录导入了一个工具。
v1.10.1 的复测从版本特定的快照发布了全部十二个标准工具。VS Code
以同一开发者的读作用域调用了全部十二个。九个成功，其中 Git 是在特性探测之后成功的，ARC-1 因作用域不足拒绝了三个。A4H 工作负载统计确认了类读取上该开发者映射到的 ABAP 用户。两次运行在目录发现时使用 Basic 认证，在运行时使用 JWT bearer 交换。原生受保护发现、同步以及第二个用户的 ABAP 授权判定仍需要实测证据。
参见[来源与验证边界](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-21-sap-api-policy-custom-mcp.md#remote-mcp-gateway-validation-boundary)。

**重启方式。** 在免费试点可用期间，由一名运维人员完成助手、刷新、工具过滤、错误和配额的资格认定。使用一名 SAP 权限不同的开发者做跨用户身份与拒绝验证。当 SAP 记录了受支持的凭据或租户的选择器发生变化时，重复原生发现与同步。测试新功能前对照操作手册核查路线图交付状态和免费版可用性。不要用共享凭据悄悄替换 PP，也不要把传输成功当作 ADT 权限。该网关对自定义 MCP 是可选的。
注册的 Agent 身份仍见 [SEC-19](#sec-19)。

<a id="compat-24"></a>
### COMPAT-24 — 读取已删除对象时统一返回「未找到」

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 兼容性

**想法。** 对每一种 `SAPRead` 类型，都以相同方式报告已删除或缺失的对象，使调用方仅凭读取即可验证一次删除。

**为何仍未实现。** [首次固定写入资格认定](https://github.com/arc-mcp/arc-1/pull/1226)
在 758 上发现删除后的结果各不相同。只读控制在 758/816 上验证了 FUNC 源码和
元数据响应。在 750 上，FUNC 元数据缺少结构化的 FL/110 键。750 的 FUGR
回退已经报告未找到。在 758/816 上，FUGR 结构 422 表示生成的主程序
缺失，而该函数组在 Function Builder 目录中可以有独立条目。
省略函数组的 FUNC 读取和 758 上的 ENHO 依赖仓库搜索，搜索无命中时无法确认存在性。
DDLX/SKTD 区分了观察到的 750 ADT 路由失败与 758/816 上确认的不存在。
其他 404 会报告存在性无法确认。
[原生观察](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-function-builder-read-absence.md)。

**重启方式。** 为 758/816 的 FUGR 422 验证一个独立的同组存在性结果。
为尚未解决的 FUNC 和 ENHO 子类型读取，找到与语言无关的 750 FUNC 缺失信号和授权的原生查找途径。
对 DDLX/SKTD，覆盖更多版本、受限的 SAP 角色以及保留修订历史的对象被删除后的版本化结果。固定写入检查清单
仍然要求用 `SAPSearch` 精确佐证。

## 开发者工作流

<a id="feat-03"></a>
### FEAT-03 — 超出 BAdI 实现的增强编写

- **优先级 / 工作量 / 状态：** P2 / L / 需要调研
- **类别：** ABAP 编写

**想法。** 把受保护的增强编写扩展到 BAdI 实现之外：源代码插件
（`ENHO/XHH`）、增强点以及 BAdI 定义。

**为何仍未实现。** `SAPWrite type="ENHO"` 在本地部署和 BTP 上创建、更新和删除 BAdI 实现
（`ENHO/XHB`），包括带 `useInSAPCloudPlatform` 的已发布 BAdI，以及过滤
值。`SAPRead type="ENHS"` 读取活动的增强点及其定义。钩子、类和增强点的编写尚无经过验证的创建/更新契约。

**证据。** SAP 为 ENHO v2 源代码插件发布了 AFF 表示形式。它提供了
源码和元数据的文件格式。原生 ADT 的创建和更新契约仍需
资格认定。[SAP AFF 变更](https://github.com/SAP/abap-file-formats/commit/4ad378d8)。

**重启方式。** 对钩子：为一个源代码插件抓取真实 ADT 流量，然后遵循 XHB
模式（发现门禁、包门禁、回读；证据：
`docs/research/2026-10-07-enho-xhb-write-contract.md`）。

<a id="feat-85"></a>
### FEAT-85 — 设置包和对象的 ABAP 语言版本

- **优先级 / 工作量 / 状态：** P1 / M / 需要调研
- **类别：** ABAP 编写

**想法。** 让 `SAPManage` 创建/修改带有 ABAP 语言版本的包，并让 `SAPWrite` 在本地部署上设置或
修改对象的版本：在传统包中任何对象都可以切换为 ABAP for Cloud
Development；在 ABAP Cloud 包中每个对象都必须是 ABAP Cloud。

**为何仍未实现。** ARC-1 在本地部署上从不发送语言版本：`buildPackageXml` 省略了
`pak:languageVersion`（ADT 报告它可编辑；"ABAP for Cloud Development" 是 `5`），而对象创建
会继承包的默认值。更新会保留已存储的版本（ENHO 会重新发送它，见
[PR #939](https://github.com/arc-mcp/arc-1/pull/939)）。ENHO 复测时必须在
Eclipse 中切换其云包（`docs/research/2026-10-07-enho-xhb-write-contract.md`）。

**重启方式。** 抓取 Eclipse 在版本变更时保存包和对象属性的过程，确认哪些
对象类型把 `adtcore:abapLanguageVersion` 暴露为可写，并在任何写入之前拒绝在 ABAP
Cloud 包中使用传统版本。

<a id="feat-108"></a>

### FEAT-108 — 创建 RAP 服务定义扩展

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** ABAP 编写

扩展 RAP 服务的开发者需要一个能暴露额外实体的扩展对象。ARC-1 创建普通的 SRVD 对象时使用 `srvd:srvdSourceType="S"`。sapcli 为扩展序列化 `X` 并测试其创建信封。ARC-1 在 BTP 上的实测证据覆盖的是普通定义。[ARC-1 创建 XML](https://github.com/arc-mcp/arc-1/blob/46d969fb4/src/handlers/write-helpers.ts)、[SRVD 实测资格认定](https://github.com/arc-mcp/arc-1/blob/46d969fb4/docs/research/2026-06-27-btp-rap-create-verification.md)、[sapcli 扩展变更](https://github.com/jfilak/sapcli/commit/79269041d1747e6c2142693860e21ea9e935f847)。

**重启方式。** 在一个一次性的、可扩展的基础服务上抓取 ADT 扩展。验证 SAP 如何识别基础对象，回读扩展源码和类型，激活它，并确认所暴露的实体。为不符合条件的基础对象记录结果，并在暴露写入之前检查部分创建后的清理情况。

<a id="feat-05"></a>
### FEAT-05 — 安全的重命名与提取重构

- **优先级 / 工作量 / 状态：** P3 / L / 需要调研
- **类别：** 开发者工作流

**想法。** 提供可预览、由 SAP 后端支撑的重命名和提取方法重构，并给出明确的影响
证据。

**为何仍未实现。** 包移动已经存在，不再属于本议题的范围。重命名和
提取的影响面比文本编辑大得多，需要可信的预览、冲突
处理、激活策略以及部分失败的说明。

在[#993 的 URI 修正](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-13-quickfix-exact-uri.md)之后，声明式快速修复的差异信息可以正常工作；仅有 provider URI 并不意味着流程不受支持。但这并不构成对重命名/提取的资格认定。

**重启方式。** 证明相关的 ADT 重构契约确实存在，并设计以预览优先的输出，
绝不悄无声息地执行多对象变更。

<a id="feat-21"></a>
### FEAT-21 — ABAP F1 文档

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 开发者工作流

**想法。** 根据当前代码上下文，返回某个符号或关键字的简明 SAP 文档。

**为何仍未实现。** [F1 实测探测](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-abap-f1-documentation.md)
在 SAP_BASIS 7.50、7.58 和 8.16 上发现的是浏览器 HTML。关键字未命中和没有帮助信息的位置
同样返回 HTTP 200，只是页面内容随版本不同。原生搜索命中在 7.58 和 8.16 上超过 64 KiB。
Eclipse 使用单独的命令获取代码元素信息。

**证据。** abap-adt-api v10.1.0 和 fr0ster v25.0.0 发现原生的关键字文档
资源，并跟踪关键字查询和主题链接。它们的实现使用的是 HTML 接口。
[abap-adt-api 实现](https://github.com/marcellourbani/abap-adt-api/commit/09a34de)，
[fr0ster 实现](https://github.com/fr0ster/mcp-abap-adt/pull/404)。

**重启方式。** 在两个受支持的版本上验证一个由发现接口声明的、结构化的关键字结果，
包括明确的「无结果」信号和实测的响应边界。如果 SAP 暴露了独立的契约，
则单独验证上下文相关的标识符文档。

<a id="feat-106"></a>
### FEAT-106 — 在一个 BSP 应用内搜索文本

- **优先级 / 工作量 / 状态：** P2 / S / 需要调研
- **类别：** 开发者工作流

追踪组件 ID 或 OData 服务名的维护者可能知道已部署的 UI5 应用，却没有文件名。ARC-1 可以列出目录并读取指定文件。Dassian 在应用中搜索文本文件并返回匹配的路径。它的实现可以在结果计数处停下，并静默跳过读取失败，因此「无匹配」结果可能不完整。[ARC-1 BSP 读取资格认定](https://github.com/arc-mcp/arc-1/pull/727)、[Dassian 实现](https://github.com/DassianInc/dassian-adt/blob/9da9e31b/src/handlers/BspHandlers.ts)。

**重启方式。** 在一个小应用和一个大应用上，把列出和读取与有界搜索做手工对比。测量 ADT 调用数、字节数和匹配数，包括一次无匹配搜索。测试大小写混排和带命名空间的路径、嵌套目录、二进制文件以及不可读的文件。当达到文件、字节或时间限制时，报告部分覆盖情况。

<a id="feat-30"></a>
### FEAT-30 — ABAP cleaner 集成

- **优先级 / 工作量 / 状态：** P3 / L / 触发时再议
- **类别：** 开发者工作流

**想法。** 把 ABAP cleaner 提议作为一项明确的、可审查的格式化/重构操作来提供。

**为何仍未实现。** 已有相关研究，但 Java 运行时、配置档管理、进程沙箱、
版本控制以及源码差异契约会带来相当可观的运维负担。SAP Pretty Printer
和 abaplint 已经覆盖了常见的低成本场景。

**何时重启。** 用户反复提出需求，足以支撑这一运行时依赖，且有维护者同意
提供支持。在设计集成之前，重新评估当前的 [SAP ABAP cleaner](https://github.com/SAP/abap-cleaner) CLI 和
许可证。

<a id="feat-66"></a>
### FEAT-66 — 破坏性操作的交互式确认

- **优先级 / 工作量 / 状态：** P3 / L / 已阻塞
- **类别：** 安全 / 体验

**想法。** 在破坏性操作之前立即在协议内请求确认，同时保留
全部服务端授权和安全门禁。

**为何仍未实现。** 依据其
[MCP 兼容性决策](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0006-mcp-legacy-era-until-triggers.md)，ARC-1 保持在 SDK v1。
拟议的基于拉取的确认流程需要兼容的 SDK 和已验证的客户端支持。
确认还必须在重试中存活下来，且不产生重复的变更操作。

**何时解除阻塞。** ADR 的迁移触发条件被满足，且受支持的客户端已验证
确认交互体验。实现之前先设计意图绑定、过期、幂等性和非交互式拒绝。
在获取 ADT 锁之前完成确认。

<a id="feat-75"></a>
### FEAT-75 — 把相互引用的对象作为一个集合删除

- **优先级 / 工作量 / 状态：** P2 / S / 就绪
- **类别：** 开发者工作流

**想法。** 让 `SAPWrite` 在一次 ADT 批量删除请求中删除一个有界的对象集合，这样 RAP
组合的父对象及其 `association to parent` 子对象就能被删除，而无需改动源码。

**为何仍未实现。** 通过 `SAPWrite` 删除其中任何一方，在 758 和 816 上都会返回 400（DDIC 039）。
Eclipse ADT 可以把相互引用的 DDLS 一起删除。ARC-1 目前把原生的
集合请求用于集成场景下的清理。[#872](https://github.com/arc-mcp/arc-1/pull/872)，
[SAP ADT 发布说明](https://help.sap.com/docs/abap-cloud/abap-development-tools-user-guide/version-3-2)。

**证据。** 在 SAP_BASIS 758 SP02 和 816 SP01 上，ADT 声明了 v1 的 `/deletion/check` 和
`/deletion/delete`。对于 `$TMP` 中一个活动的测试组合，只检查父对象返回
`isDeletable=false` 并带一个外部强引用。在一次请求中同时检查两者时，每个都被标记为
可删除，外部引用为零，未包含对象，传输记录关闭。删除响应按请求顺序的逆序返回
两个 URI，`isDeleted=true`。之后元数据对两者都返回 404。750 SP02 两个端点都未声明。ABAP 环境（921 SP03）
在一次只读发现探测中声明了这两个端点。

**重启方式。** 商定一个有界的单目标 `SAPWrite` 操作。在精确集合预检之前解析并校验每个实际
所属的包，拒绝额外对象和传输记录，并
按 URI 匹配 `isDeleted` 结果。对丢失或含糊的结果保持「未知」，避免重放删除请求。复用 `deleteObjectSet` 中的请求结构（`tests/integration/crud-harness.ts`）。

<a id="feat-90"></a>
### FEAT-90 — 超出源码范围的历史传输作用域

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 开发者工作流

**尚未解决的缺口。** 源码差异审查不覆盖字典对象、文本池、函数组源码、元数据、
删除和 Customizing 键。要把这些缺口明确列出；当前的元数据不是
历史证据。

**证据。** [#1008](https://github.com/arc-mcp/arc-1/pull/1008) 把实现范围收窄到
有界的 MCP 源码审查。新的 A4H/001 探测发现了 DOMA/DTEL/TTYP 历史馈送，但其
声明的内容 URI 返回 HTTP 403「Request version … is not supported」，即使用完全声明的媒体类型也是如此。[研究与对象族矩阵](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-18-transport-review-mcp.md)。

**重启方式。** 一次真实的审查需要选定一个具体的缺失对象族，且一次只读探测要返回
两个可获取的历史载荷、传输归属以及原生内容契约。
从该对象族入手；不要用通用序列化器、猜测的 URL 或 ABAP/RFC 辅助代码兜底。

## 集成与本地化

<a id="feat-76"></a>
### FEAT-76 — 参数化的扩展服务调用

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 集成

**尚未解决的缺口。** [#884](https://github.com/arc-mcp/arc-1/issues/884) 需要为自定义报表/SmartForms 函数提供结构化的参数
和结果。现有的 `ctx.run` 操作是「名称进、文本出」；原始 HTTP 需要显式的写授权。贡献者提供的通用 SOAP 6.20
端点已废弃，扩展辅助代码也没有验证过受支持的绑定。

**重启方式。** 需要一份脱敏的绑定 WSDL，以及来自某个受授权的受支持服务的无害请求/响应/故障样本，
包括表格和空值行为、认证路由和重试
语义。只有当该契约支持时才从一个小巧的、与传输无关的编解码器入手；具名执行器还需要显式的操作授权和有界的结果。保持
单目标身份和写上限。执行仍仅限扩展，
参见 [ADR-0009](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0009-abap-execution-and-rfc-belong-in-extensions.md)；
不要加入内置的报表/类执行或直接 RFC 调用。
[调研](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-09-29-plugin-post-rfc.md)。

<a id="feat-77"></a>
### FEAT-77 — 已验证的只读 POST 操作（面向扩展）

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 集成

**尚未解决的缺口。** [#885](https://github.com/arc-mcp/arc-1/issues/885) 有一个有效的只读服务
用例，但仅按路径放行同样会授权 SOAP 和批处理端点上的写请求体。
专用的只读端点（例如扩展示例中的 LISA POST）是更窄的候选。
已验证的只读 GET 服务已经可以通过 `ctx.http.get` 工作；目前没有实现只读 POST 放行，
也没有实现函数名纯度声明。

**重启方式。** 需要一个狭窄的操作，其非变更语义经过验证，且请求契约
在访问网络之前就拒绝其他操作、变更集和动态报表/函数分发。确定其数据需要 `read`、`data` 还是 `sql` 作用域；定义响应上限、
审计和安全重试行为。必须有一个经 SAP 负责人审阅的服务和授权的实测来
支撑这一声明。不要用宽泛的 URL/前缀或通配符 FM 放行来绕过上限。
[调研](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-09-29-plugin-post-rfc.md)。

<a id="feat-22"></a>
### FEAT-22 — 安全的 gCTS 变更工作流

- **优先级 / 工作量 / 状态：** P3 / L / 需要调研
- **类别：** 集成

**想法。** 增加一小批 gCTS 变更操作，其成功可以被可靠地验证。

**为何仍未实现。** 读操作和保守的 abapGit 工作流已经存在；原先宽泛的
「gCTS/abapGit 集成」议题因此已经过时。gCTS 变更仍然有风险，因为
各后端和异步后置条件差异很大。

**证据。** sapcli 在提交之前会验证具名对象存在于仓库中，
并提供所选集合的预览。后端完成与恢复仍需单独
做资格认定。[sapcli 实现](https://github.com/jfilak/sapcli/commit/1f113ad)。

**重启方式。** 选定一个由客户支撑的操作，在目标版本上抓取真实契约，
要求沿用现有的 Git 写门禁，并定义可验证的后置条件和恢复行为。

<a id="feat-107"></a>
### FEAT-107 — 推送前预览序列化后的 abapGit 文件

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 集成

共享仓库的团队希望看到某个所选对象会提交哪些改动。ARC-1 可以为推送选择对象。桥接的文件读取器接受仓库键、文件名和本地或远程版本。它按基本名读取文件表，并把字节转换为文本。因此缺失的一行可能看起来像一个空文本文件，而两个目录可能包含相同的基本名。[用户工作流与 758 桥接检查](https://github.com/arc-mcp/arc-1/issues/1316#issuecomment-7325189864)、[桥接实现](https://github.com/abapGit/ADT_Backend/blob/da0c291257f53e88cc821e9d60992525f682cc41/src/zcl_abapgit_res_repo_files.clas.abap)。

**重启方式。** 在装有桥接的授权仓库上，验证两侧都能对应到同一个所选对象和路径。演练重复的基本名、新增、删除、空文件和二进制文件、权限差异以及有界下载。既要测量仓库的工作量，也要测量差异的大小。如果任何一侧存在歧义，就报告无法预览。按传输分段暂存和按 hunk 提交需要桥接具备不同的能力。

<a id="feat-34"></a>
### FEAT-34 — 超出文本符号的翻译工作流

- **优先级 / 工作量 / 状态：** P3 / L / 需要调研
- **类别：** 本地化

**想法。** 为文本符号和消息类维护之外的资产，增加语言感知的翻译状态跟踪和编辑，
例如由 OTR 支撑的文本。

**为何仍未实现。** 程序/类/函数文本元素和消息类已经有较好的
覆盖，因此原先笼统的「翻译支持」条目夸大了缺口。

**重启方式。** 从一个具体的翻译者工作流入手，确定权威的语言和
回退行为，然后在两个版本上验证读/写 API。

## 对象覆盖

<a id="feat-62"></a>
### FEAT-62 — 事务定义编写

- **优先级 / 工作量 / 状态：** P3 / M / 已阻塞
- **类别：** 对象覆盖

**想法。** 通过原生 ADT 对象生命周期编写一个事务变体。

**为何仍未实现。** [显式的定义读取](tools.md#原生事务定义)
已在 BTP ABAP 2611（SAP_BASIS 921 SP03）上针对一个已有的对话框事务完成验证。被测试的 7.50、
7.58 和 8.16 系统保留传统元数据，不声明原生类别。创建
及其生命周期仍需实测资格认定。

**何时解除阻塞。** 维护者就一个变体达成一致，在能力足够的
系统上准备好一个自有的一次性夹具，并且原生创建、传输、回读和清理契约都可以被验证。

<a id="feat-70"></a>
### FEAT-70 — 更多的表技术设置

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 对象覆盖

**想法。** 为 `TABL/DTT` 验证存储类型更新和更多的装载单元转换。
受支持的装载单元转换把一个已激活的列存表从
空原值改为 Page Preferred（`P`）。表 DDL 注解不在此缺口范围内。

**为何仍未实现。** SAP 按版本和表来决定哪些设置可编辑。每增加一种
转换，都需要原生证据和激活回读，ARC-1 才会暴露它。

**重启方式。** 一个具体用例，以及目标版本上原生的可编辑字段证据；验证激活、传输记录以及对其他待处理设置的保留。
参见[已实现的契约](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-12-table-technical-settings.md)。

<a id="feat-72"></a>

### FEAT-72 — CDS 索引草稿、生命周期与 XINX 读取

- **优先级 / 工作量 / 状态：** P3 / M / 已阻塞
- **类别：** 对象覆盖

**尚未覆盖的范围。** 为 `DTIX/DF` 的非活动读取、CDS 实体索引的变更
生命周期以及独立的 XINX 扩展索引读取契约做资格认定。活动的 `DTIX/DF` 读取
已在 SAP_BASIS 921 SP03 上覆盖。对仅支持活动的夹具显式发起非活动 GET，返回的
却是活动版本。参见[读取契约](https://github.com/arc-mcp/arc-1/issues/1327)
和[传统索引证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-12-table-indexes.md)。

**何时解除阻塞。** 获得一个带有可见的、独立的非活动索引草稿的 CDS 表实体，
以及一个自有夹具用于包与传输记录的资格认定、保存和数据库激活。
对于 XINX，获得一个可读的种子对象并抓取其原生身份和表示形式。

<a id="feat-73"></a>
### FEAT-73 — 更多服务端驱动的对象类型

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 对象覆盖

**想法。** 先加入 CDS 切面（DRAS）读取，并单独为标量函数实现
引用（DSFI）做资格认定。

**为何仍未实现。** DRAS 读取和独立的原生生命周期已在 SAP_BASIS
816 SP01 上验证。BTP 921 SP03 也返回了可读的切面。758 上声明了切面集合，但
其中的搜索没有找到实例。DSFI 在 758、816 和 BTP 上返回 AFF JSON。它声明的
元数据媒体类型在 758 和 816 之间不同，其独立的草稿和激活
生命周期仍未验证。
[ADT 证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-dras-dsfi-adt-contract.md)

**重启方式。** 商定一个只读的 DRAS 范围并测量其 schema 开销。要求
后端确认版本，并单独测试变更和激活准入。对任何
DRAS 编写变更，为依赖关系和传输记录做资格认定。对 DSFI，为
独立草稿及其与标量函数定义和实现的关系做资格认定。

<a id="feat-99"></a>
### FEAT-99 — 其余 JSON 服务端驱动类型的 Schema 检查

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 对象覆盖

**想法。** 把更多 AFF-JSON 服务端驱动类型（例如 DESD、EVTB、COTA、SAJC）的 `update` 源码，与 SAP 在 `<object>/schema` 下提供的 schema 做校验。

**为何仍未实现。** SMBC、UIPG 和 APLO 都能针对 SAP 的源码 schema 校验。SAP 静默丢弃了
一个超出 schema 的 SMBC 枚举值和一个[未知的 APLO 子对象字段](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-09-28-aplo-sajc-sajt-adt-contract.md#aplo-source-schema)。
其余类型仍需逐个资格认定。

**重启方式。** 对每种类型，先确认元数据中的 `objecttypeschema` 链接和媒体类型，然后测试
一个非法值和一次活动源码不变的往返。如果为创建启用该检查，则单独为创建做资格认定。
在证据充分时复用注册表设置。

<a id="feat-109"></a>
### FEAT-109 — IAM 发布与更多编写覆盖

- **优先级 / 工作量 / 状态：** P3 / M / 需要调研
- **类别：** 对象覆盖

SAP BTP ABAP Environment 把 SIA1 目录、SIA6 应用和 SIA7 目录成员记录为仓库对象。Eclipse 分别发布目录和应用。在 SAP_BASIS 921 SP03 上，一个一次性的目录从未发布变为已发布，一个空的外置应用在首次读取时已报告为已发布。目录成员列表独立确认了该分配。在另一个夹具上，原生读取显示在两次公开调用之间从未发布变为已发布，测试期间并没有显式的发布请求。[SAP 编辑器工作流](https://help.sap.com/docs/sap-btp-abap-environment/abap-environment/iam-app-creation-and-settings)。

**重启方式。** 对于发布，用一个没有运行时消费者的目录，识别生成的全部目录和角色模板制品、它们的包归属、失败恢复和安全移除方式。对于带服务的应用，用一个一次性的服务做资格认定并检查每一个生成的授权制品。在把写入扩展到另一个版本或 SAP 产品之前，在原生主体下重复冲突、锁、成员保留和清理测试。传输记录的变更需要用一次性的记录包、一个自有可修改的请求和独立的 CTS 回读单独做资格认定。[目录创建](https://github.com/arc-mcp/arc-1/issues/1389) · [IAM 应用创建](https://github.com/arc-mcp/arc-1/issues/1390) · [分配创建](https://github.com/arc-mcp/arc-1/issues/1391)。

<a id="feat-100"></a>
### FEAT-100 — API 包与分配的值帮助

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 对象覆盖

**想法。** 提供 Eclipse 编辑 API 包（SOD1）和 API 包分配（SOD2）时使用的值帮助：按类别的标签值（`/sap/bc/adt/aps/com/sod1/tagvaluehelp/values`）、包类型，以及分配向导的 API 对象查找（`apiobjecttype`、`tadir`、`odatav4groupservice`、`leadingbusinessobjecttype`、`$apidetails`）。

**为何仍未实现。** ARC-1 在保存被拒之后才报告 SAP 的发现结果。编辑器的值帮助能让调用方在保存前就选定值。原生包类型和标签类别列表以及有界的 TADIR 查找已在 7.58、8.16 和 BTP ABAP Environment 上验证。抽样的标签值列表以及缺失组的 OData V4 子对象响应均为空。参见 [SOD1 证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/abap-types/types/sod1.md) 和 [SOD2 证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/abap-types/types/sod2.md)。

**重启方式。** 从 Eclipse 向导抓取一个非空的标签值列表和一个内容完整的 OData V4 子对象响应。确定哪些已验证的选项可以在已有的错误提示中解释清楚，哪些需要一个选择器。

<a id="feat-101"></a>
### FEAT-101 — 业务配置生成器（`smbc`）

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** ABAP 编写

**想法。** 把 `SAPWrite(action="generate")` 扩展到 SAP 的维护对象生成器 `smbc`，它为一个 Customizing 表构建一个 Fiori 表维护应用（SMBC、TOBJ、草稿表、CDS 视图、访问控制、行为、服务）。

**为何仍未实现。** 第一个版本只覆盖两个 RAP 服务生成器。已关闭的 PR [#1122](https://github.com/arc-mcp/arc-1/pull/1122) 在 SAP_BASIS 8.16 上运行了 `smbc`（24 个对象、34 秒），发现不带 `corrNr` 的运行会落到该用户另一个未结请求上、传输对象在 TADIR 中显示为 `<name>T`、该运行会添加预览中未列出的 `SUSH`、`STOB` 和 `G4BA` 对象，并且输入有一个 `overwriteExistingObjects` 标志。在 8.16 上该标志还决定 SAP 自身的存在性检查，而 SAP 的错误路径会先尝试删除生成的应用再失败（`CL_MBC_GENERATOR`），因此部分失败的行为与 RAP 服务生成器不同。在 7.58 上该生成器位于 `/sap/bc/adt/bct/generators/smbc` 下，媒体类型也不同，从未运行过。

**重启方式。** 在一个一次性的 Customizing 表上抓取 7.58 的运行过程，把 `smbc` 以自己的路径根加入 `src/adt/service-generator.ts` 的生成器表，固定 `overwriteExistingObjects=false`，扩展回读以支持 `T` 后缀和额外的 `STOB` 对象，并在启用之前测试部分失败和 SAP 的清理。证据：[研究记录](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-11-22-rap-service-generators.md)。

<a id="feat-102"></a>
### FEAT-102 — 生成器列表与更多 SAP 生成器

- **优先级 / 工作量 / 状态：** P3 / M / 需要调研
- **类别：** ABAP 编写

**想法。** 列出一个系统提供的生成器（例如 `SAPRead type="GENERATORS"`），并运行更多的生成器，例如 SAP_BASIS 8.16 列出的 CSN、分析或扩展字段生成器。

**为何仍未实现。** 在 8.16 上用 `fetchAllGenerators=true` 能列出十个生成器；在 7.58 上若没有引用对象则一个也列不出。#1122 的列表在 8.16 上返回约 14,000 个字符，主要是媒体类型和长描述，而且每个生成器都有自己的输入契约。模型只能使用 ARC-1 已验证的生成器，因此仅有列表帮助不大。SAP 自家的 MCP 服务器为其庞大的目录提供了通用的 list/schema/run 三件套（`abap_objects_generator_*`）；ARC-1 支持两个稳定的选择，并保持该操作小巧。

**重启方式。** 某一个生成器的具体使用场景、一份紧凑的列表（id、标题、适用的对象类型、ARC-1 是否能运行它）、该生成器在其随附发布版本上的抓取响应，以及一项评估，证明这份列表比工具描述里的一句话更能帮助模型。

<a id="feat-78"></a>
### FEAT-78 — 保留并编辑表类型定义

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 对象覆盖

**尚未解决的缺口。** 更新时保留并编辑访问类型、键、初始行数以及引用行或范围
行。如有需要，在读取时暴露初始行数和范围结构名。

**为何仍未实现。** `SAPRead` 列出已存储的访问类型、主键和次键。
`SAPWrite` 构建的是带非唯一标准键的标准表。显式的 `rowType` 仍然
会替换定义的其余部分。对于没有 `rowType` 的复杂定义，现有的拒绝
行为记录在[表类型更新](tools.md#表类型更新)一节。在被测试的 S/4HANA 2023 系统上，
约六分之一的表类型有这样的定义。

**重启方式。** SAP_BASIS 758 和 816 使用已存储的 `<ttyp:tableType>` 信封，在一次仅含描述的原生 PUT 中保留了九个复杂定义。在检查待处理草稿、对象身份以及已传输和已翻译的对象之后，用这一方式做有界的
更新。保留对未验证结构的拒绝，并单独为行或键的变更做资格认定。
[原生往返证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/abap-types/types/ttyp.md#native-description-only-updates--2026-12-01)。

## 诊断、数据与代码智能

<a id="feat-09"></a>
### FEAT-09 — Cross Trace 结果读取器

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 诊断

**想法。** 通过 ADT 读取并总结已完成的 Cross Trace 记录。

**为何仍未实现。** 一次 758 上的临时追踪确认单个原生头信息即可提供记录计数
和时间戳。录制仍在进行时也可能出现追踪头信息，而 SAP 的显示
权限可能包含其他用户拥有的追踪。即使内容被禁用，记录元数据也可能携带消息、属性
和调用栈。

**重启方式。** 在目标 ARC-1 路由上验证当前的 ABAP 会话身份、本地录制来源以及完成
契约。先从对一个追踪 ID 的字节受限、白名单化的摘要开始。
[实测资格认定](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-cross-trace-result-qualification.md)。

<a id="feat-74"></a>
### FEAT-74 — Dump 过滤匹配资格认定

- **优先级 / 工作量 / 状态：** P2 / S / 需要调研
- **类别：** 诊断

**尚未解决的缺口。** 为 dump
列表实现了有界的类型化过滤和可选的 schema 发现，并在 A4H/001 上验证了运行时的正/负匹配以及合成的跨天/分页对照。
其他版本/认证路由以及声明的属性/运算符尚未做资格认定。通配符和
空白字符串值仍被拒绝。模型成功率仍不稳定；早期的失败会被保留。

**重启方式。** 一个具体的目标或过滤任务。在扩大取值范围或宣称支持之前，
先在该目标上验证一次正匹配和一次负匹配，包括日期边界和调用者身份。
保持 schema 发现为可选，并保持常规的列表/详情行为不变。
[提取与证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-17-dump-filter-extraction.md)。

<a id="feat-69"></a>
### FEAT-69 — 更广泛的语法批量检查资格认定

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 诊断

**尚未解决的缺口。** 通过 `SAPDiagnose syntax` 实现了显式的 CLAS/INTF/PROG/DDLS 列表，
带有有界的请求和逐对象证据。A4H/001 确立了原生批量契约；
其他版本、实测的 BTP/PP 以及更多类型族尚未做资格认定。

**重启方式。** 一个具体的目标/类型需求，并与它原生的单对象检查做对比。
传输集成还需要策略、失败隔离和源码对账：
当前源码的检查永远不能证明历史传输快照。也不做自动收集器或
隐藏的原始 HTTP 调度。[计划](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-10-19-bounded-syntax-checks.md)。

<a id="feat-105"></a>
### FEAT-105 — 为 include 语法检查指定主程序

- **优先级 / 工作量 / 状态：** P3 / S / 触发时再议
- **类别：** 诊断

**想法。** 为 `SAPRead type="SYNTAX"` / `SAPDiagnose action="syntax"` 增加一个可选参数，指定
检查 `INCL` 时所使用的主程序，以 `?context=` 发送，正如
[#1305](https://github.com/arc-mcp/arc-1/issues/1305) 中所提议的。

**为何仍未实现。** 当 SAP 只列出一个主程序时，ARC-1 使用 include 元数据所指定的主程序，
否则返回 `checked:false` 以及最多五个候选。由调用方指定主程序只在
多程序的情况下才有帮助：SAP 会用自己的主程序列表校验 `?context=`，并拒绝任何
其他程序（「主程序 X 对 include Y 无效」），即使该程序包含 `INCLUDE` 但从未被
生成过（8.16，`SAPMS38M`）。已存储代码和草稿代码可以通过主程序本身来检查。
`SAPActivate` 存在同样的缺口：有多个主程序的 include 会被拒绝，而来自 SAP 列表的显式
`?context=` 在 7.58 和 8.16 上可以激活它。
`SAPRead` 和 `SAPDiagnose` 的 schema 已经处于
`scripts/ci/check-tool-schema-budget.ts` 的描述数量预算上限，因此新增参数还需要提高预算并更新快照。

**何时重启。** 用户需要检查一个有多个主程序的 include 的未保存文本时。只接受
SAP 列表中的程序，并复用 `src/handlers/syntax.ts` 中的元数据路径。

<a id="feat-71"></a>
### FEAT-71 — 字典激活日志

- **优先级 / 工作量 / 状态：** P3 / M / 需要调研
- **类别：** 诊断

**尚未解决的缺口。** [#1011](https://github.com/arc-mcp/arc-1/pull/1011) 验证了在 758 上可读的、已声明的
DOMA 日志。已保存的日志没有经过验证的「最近一次尝试」关联。两次模型评估
尽管有明确说明仍误读了历史证据；其他类型/版本尚未做资格认定。
`TABL` 激活失败现在会追加 SAP 对非活动草稿的检查结果（字段、行、列；在 7.54 上已验证），
而 `TTYP`/`DTEL` 激活本身已经指明了原因，因此这些场景不需要日志。

**重启方式。** 一个保留不确定性的具体历史日志工作流，或独立的
原生关联证据。保持该实验为延后状态，绝不要把已保存的消息标为
最近一次激活的证明。[失败对照](https://github.com/arc-mcp/arc-1/blob/5725fab6515f7a410e3e488003ae1a7aa3d8c249/docs/research/2026-10-17-diagnostic-main-decision.md)。

<a id="feat-91"></a>
### FEAT-91 — 校验旧的 dump 用户过滤器

- **优先级 / 工作量 / 状态：** P2 / S / 需要调研
- **类别：** 诊断

**尚未解决的缺口。** 旧的仅用户路径仍会把它裁剪后的值插入查询语法。
类型化过滤调用会校验该值，但常规调用保持既有行为。该提取
新增的是兼容性测试，而不是在没有证据的情况下改变 SAP 用户名或通配符语义。

**重启方式。** 验证受支持的用户名字符和匹配语义，然后在旧路径上添加一个狭窄的
校验器，且不做 schema 发现。保留「先失败后解析」的语法测试和一次实测的
正匹配。[最初发现](https://github.com/arc-mcp/arc-1/blob/5725fab6515f7a410e3e488003ae1a7aa3d8c249/docs/research/adt-vscode-1.2/evidence/diagnostics-review/claude-review-1.md)。

<a id="feat-94"></a>
### FEAT-94 — 在更多版本上验证 dump 馈送窗口

- **优先级 / 工作量 / 状态：** P3 / S / 需要环境
- **类别：** 诊断

**尚未解决的缺口。** 来自低于 7.53 的 SAP_BASIS 版本的 dump 列表带有一条说明，提示旧的馈送
处理程序可能已把它们截断到 24 小时。各版本对应的类来自 SAP Note 的更正
说明；窗口本身只在 7.50（24 小时）和 7.58（2000 天）上读过。7.31、7.40、
7.51 和 7.52 运行同一个旧类，7.53–7.57 和 8.16 运行较新的那个，均未验证。一个
既不向探测也不向调用者自己的读取报告其版本、且没有
`SAP_ABAP_RELEASE` 的目标，不会得到这条说明。

**重启方式。** 在上述某个版本上的目标：读出其
dump 馈送处理程序中的 `compute_timestamp_from` 调用，或者列出早于一天的 dump 并与 ST22 对比。只在该证据基础上
调整版本阈值。[机制与版本表](https://github.com/arc-mcp/arc-1/blob/main/docs/dev-guide.md#dump-detail-on-sap_basis-750)。

<a id="feat-50"></a>
### FEAT-50 — ADT 类型探测夹具覆盖

- **优先级 / 工作量 / 状态：** P3 / 每个夹具 XS / 贡献者驱动
- **类别：** 诊断

**想法。** 增加录制的 ADT 类型可用性探测夹具集，来自回放测试中
未覆盖的 SAP 产品线和授权配置。

**为何仍未实现。** 探测分类器需要来自更多
环境（含云和受限授权配置）的真实发现和端点响应。现有合成夹具用于测试
分支，但无法替代版本特定的证据。

**重启方式。** 按照
[夹具贡献指南](https://github.com/arc-mcp/arc-1/blob/main/docs/probe-adt-types.md)，
对比现有夹具集，并贡献脱敏抓取和针对所观察结论的回放断言。既往背景：
[issue #162](https://github.com/arc-mcp/arc-1/issues/162)、
[PR #163](https://github.com/arc-mcp/arc-1/pull/163) 和
[PR #170](https://github.com/arc-mcp/arc-1/pull/170)。

<a id="feat-32"></a>

### FEAT-32 — 稳定的数据预览分页

- **优先级 / 工作量 / 状态：** P3 / M / 需要调研
- **类别：** 数据访问

**想法。** 支持对大表预览的有界续页，同时不暗示 ADT
自由 SQL 支持可靠的通用 `OFFSET`。

**为何仍未实现。** 结果上限保护了内存，但调用方无法请求下一个稳定页。
相关的 ADT 端点不支持偏移量分页，而且没有排序键时它是不稳定的。

**重启方式。** 为具名表预览设计键集分页，前提是能证明存在唯一排序。
拒绝有歧义的表，保留全部数据预览门禁，并包含一个仅返回 schema 的模式（如果
它能复用同一套安全契约）。

<a id="feat-86"></a>
### FEAT-86 — 更多的存储文本配置文件与持久化

- **优先级 / 工作量 / 状态：** P3 / M / 需要调研
- **类别：** 数据访问

**尚未解决的缺口。** `SAPQuery(action="long_text")` 覆盖了受保护的发现、有序读取、存储的表头
引用，以及已通过资格认定的 FF06/4103 传统 ITF 配置的
有界短语搜索（[实现与证据](https://github.com/arc-mcp/arc-1/pull/1012)）。其他容器/代码页
配置文件、传统 ITCRF 引用以及非 ITF/STXB 文本仍不受支持。没有 ADT 预览端点的
750 系统仍不受支持。内存、归档、自定义/升级持久化以及表单
布局需要各自的 API 证据；它们无法从普通表字节推断出来。

**重启方式。** 一个具体的不受支持的客户案例，以及为该配置文件或持久化路径
独立生成的 SAP 预言机夹具。保留精确的键、带类型的错误、当前用户
身份、数据门禁/黑名单、累计预算以及内容脱敏的审计日志。匹配成功的
重读不是快照；不透明的压缩器尾部也不具备认证性。把
[#1000](https://github.com/arc-mcp/arc-1/issues/1000) 的配套服务选项扩展保持为仅限扩展，
并与本读取器分开，与 FEAT-76 一样。
读取器中不应有 RFC 或动态执行的 ABAP 兜底
（[ADR-0009](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0009-abap-execution-and-rfc-belong-in-extensions.md)）。

<a id="feat-87"></a>
### FEAT-87 — 在通用数据查询中保留重复空格

- **优先级 / 工作量 / 状态：** P2 / S / 需要调研
- **类别：** 数据访问

**尚未解决的缺口。** 被测试的 816 ADT 预览处理程序会压缩 SQL
字面量内部的重复空格。通用的 `TABLE_QUERY` 和自由 SQL 谓词因此可能匹配到一个不同的键。
存储文本读取器保留自己的字面量；通用查询路径仍需修复。
该行为与版本相关：在 7.58 上（2026-11-16），对包含 19 个内部空格的 `STXL`
`TDNAME` 做 `TABLE_QUERY` 相等匹配返回了 37 行，空格数正好是 19，没有一行是
1、2、18、20 或 31 个空格。

**重启方式。** 针对前导、内部和尾随空格，在相等、LIKE 和 IN 谓词上做实测的正例和反例。
保留既有的查询语义和安全门禁；在推广存储文本的变通方案之前先确认
后端语法。

<a id="feat-88"></a>
### FEAT-88 — 应用日志发现与更广泛的资格认定

- **优先级 / 工作量 / 状态：** P3 / M / 需要调研
- **类别：** 数据访问

**尚未解决的缺口。** 精确的 `SAPQuery(application_log)` 读取使用 SAP 的原生 OData 服务；
受限用户的允许/拒绝检查在 7.58 上通过。严重性过滤、全量日志消息计数、
明细级别和位置上下文值都可用。仍然缺少：按对象/时间范围查找日志、
按严重性的计数以及上下文字段标签（原生 `HeaderSet` 两者都提供，
但会增加第三次请求，而其受限用户行为未经测试）、长文本/明细正文、
BTP ABAP、主体传播以及更多活跃服务版本。原生服务不
暴露消息类、编号或变量；这些只存在于 BALDAT 中，因而仍被排除。正向
`$top` 限制的是输出，而非 SAP 的全量日志负载。在没有单独
的授权和资源开销证据之前，不要加入 `/$count`、宽泛的文本搜索或 BALDAT
兜底。
早期受限用户检查覆盖的是未过滤的读取；严重性过滤仍需其
自己的受限用户允许/拒绝资格认定。

**重启方式。** 一个具体的支持工作流，以及目标环境上的一个活跃服务。
在扩展该工具之前，先为原生过滤器、时区、DCL/BAdI 限制和分页做资格认定；
对于 `HeaderSet`，先做受限用户测试。
参见[原生读取器调研](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-18-application-log-native-reader.md)。

<a id="feat-89"></a>
### FEAT-89 — 更多的类型化数据簇用例

- **优先级 / 工作量 / 状态：** P3 / M / 需要调研
- **类别：** 数据访问

**尚未解决的缺口。** [PR #844](https://github.com/arc-mcp/arc-1/pull/844) 还提出了 INDX/自定义
簇、DDIC 布局和传统格式。已存储的 SAPscript 文本和原生应用日志读取
不能替代这些能力。大范围集成被延后：拟议的解析器需要
独立的分配/行/深度限制、精确的分片标识，以及经过资格认定的编码/布局
语义。在有现成的专用原生 API 时优先使用它们。

**重启方式。** 一个无法使用现有 API 的具名客户工作流，
外加跨相关版本/平台的脱敏原生夹具和期望值。保留数据门禁、黑名单、
当前用户身份和有界输出；核心中不做 RFC 或执行 ABAP 的兜底（ADR-0009）。

<a id="feat-95"></a>
### FEAT-95 — 废弃 TABLE_CONTENTS 的 sqlFilter

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 数据访问

**尚未解决的缺口。** `TABLE_CONTENTS` 把 `sqlFilter` 作为裸条件发送给 DDIC 数据预览。
被测试的 758 和 816 系统拒绝这类请求体，报「Only SELECT statement is allowed」；
ARC-1 引导调用方改用 `TABLE_QUERY` 的 `where`。有文档记录的 750 测试系统对两个数据预览
集合都返回 404，因此它无法在其他 750 系统上裁定兼容性。DDIC
预览确实接受完整的 `SELECT`，但在 758 和 816 上它会执行该语句所命名的任何表，
并忽略 `ddicEntityName`，因此把条件包装成 `SELECT` 会让 TABLE_CONTENTS 变成
数据源分析器和 `allowFreeSQL` 门禁之外的自由 SQL。

**重启方式。** 一条废弃路径，或者一个具名的、启用了预览且接受仅含条件
请求体的目标。任何保留的支持都需要证据表明该请求体无法选中其他表或绕过
自由 SQL 门禁。检查 SELECT 前缀守卫时也要考虑 Unicode 大小写折叠。不要为 DDIC 预览
用调用方文本拼装 `SELECT`。

<a id="feat-98"></a>
### FEAT-98 — 原生 CDS 预览路由

- **优先级 / 工作量 / 状态：** P3 / S / 触发时再议
- **类别：** 数据访问

**想法。** 通过 `/sap/bc/adt/datapreview/cds` 读取 CDS 实体数据，供那些被授予该路由
但未被授予 `/datapreview/freestyle` 的 SAP 用户使用（[#1194](https://github.com/arc-mcp/arc-1/issues/1194)）。已关闭的草案
[#1198](https://github.com/arc-mcp/arc-1/pull/1198) 为无参数的活跃 DDLS 增加了 `SAPRead type=CDS_PREVIEW`：
它解析 CDS 实体，自行构造 SELECT，并保留数据预览门禁
和黑名单。参数和关联路径会进一步扩展它。

**为何仍未实现。** 该路由并没有更窄的授权。在 SAP_BASIS 758 和 816 上，`/cds` 和 `/ddic` 会执行任何
SELECT 请求体，无论 `ddlSourceName` 或 `ddicEntityName` 指定了什么。在 758 上，`/cds` 和 `/freestyle` 都通过
`CL_ADT_DP_OPEN_SQL_HANDLER` 执行它，该处理器会为 SELECT 读取的每一张表或视图检查授权，
而 `TABLE_QUERY` 返回了相同的行和 DCL 过滤结果。在 `SAP_ALLOW_FREE_SQL=false` 的情况下授予 `/freestyle`
覆盖的是同样的读取。

**何时重启。** 受限用户的授权跟踪显示 `/cds` 对同一个 SELECT 返回了 `/freestyle`
拒绝的行，或 SAP 把 `/cds` 的 SQL 请求体限制为 `ddlSourceName` 中的视图时。
从已关闭 PR 的分支开始。

<a id="feat-36"></a>
### FEAT-36 — 类型信息

- **优先级 / 工作量 / 状态：** P3 / S / 已阻塞
- **类别：** 代码智能

**想法。** 在源码位置返回推断或声明的 ABAP 类型信息。

**为何仍未实现。** 在可用系统上尚未找到可靠的端点。本地
重建类型只会不完整地复制一个编译器。

**何时解除阻塞。** ADT 发现暴露了一个受支持的端点，并且能在真实
对象和版本上得到演示。

<a id="feat-79"></a>

### FEAT-79 — 感知 DDIC 的依赖上下文

对于 DDIC 查找，abap-adt-api 可以要求精确名称和可用的 ADT URI。这些选项为验证一个裸类型名指的是哪个对象提供了参考。[上游实现](https://github.com/marcellourbani/abap-adt-api/commit/dbcccf2)。

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 代码智能

**尚未解决的缺口。** `SAPContext(deps)` 现在为显式的 OO 和字面量
函数引用预留了有界的查找槽位。在 `maxDeps=5` 时，`SU_USER/BAPI_USER_GET_DETAIL` 在 SAP_BASIS 750 SP02 和 758 SP02 上返回五个类契约。
裸的正文类型仍可能命中类端点，而且
压缩器没有 DDIC 契约。声明在另一个全局类的另一个 include 中的本地类
仍算作显式引用，并导致其查找失败。函数模块签名参数
类型仍在依赖提取之外。[函数体解析器和最初复现用例](https://github.com/arc-mcp/arc-1/pull/911)

**重启方式。** 为有歧义的正文类型验证有界的对象种类解析和有用的 DDIC 契约，
然后在两个版本上为签名类型引用做资格认定。在同一上限下复查所尝试的候选和
契约，包括失败的读取和按用户的源码授权。

<a id="feat-96"></a>
### FEAT-96 — 有界的类概览与大读取策略

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 代码智能

**尚未解决的缺口。** 一个可选的有界类概览和一套可预测的大源码响应策略
或许有助于发现未知成员。在改变既有的全量源码读取之前，先明确完整性、
续接以及可选/默认行为。更广泛的本地/接口/继承签名解析
还需要明确的归属和歧义规则。既有的具名方法、grep、范围和自有 MAIN
签名读取覆盖了聚焦的请求；它们并不能确立一套完整的继承 API。

**证据。** [聚焦读取的实现与实测数据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-29-read-token-quick-wins/README.md)
把返回给模型的上下文与 SAP 传输量区分开来。10 月 31 日的 BTP/HTTP 资格认定和
严格模型轨迹也暴露了在方法正文已足够之后仍会发生的无谓后续读取；
一次仅改措辞的实验并未改善该样本，评审后的五用例运行仍然
未能满足仅实现的调用预算。当成员
已知时，「先取元数据」反而增加一次调用，而单靠缓存并不会缩小返回的源码。

SAP 的 ADT MCP 为单个类或接口 include 提供符号映射。fr0ster 还支持程序事件和例程大纲。以单 include 场景作为对比基线，并同时度量返回文本和后端传输量。[SAP 工具清单](https://community.sap.com/t5/technology-blog-posts-by-sap/abap-development-tools-mcp-server-major-update-available/bc-p/14509150/highlight/true)、[fr0ster 的部分源码读取](https://github.com/fr0ster/mcp-abap-adt/pull/414)。

**重启方式。** 在有代表性的类和
客户端之间比较相同的「已完成未知成员发现」任务，包括重试和发现调用。
在加入默认上限或自动概览之前，先证明有实际价值的改进。保留源码/可编辑哈希、版本以及按用户的缓存
边界和显式的全量读取。

<a id="feat-97"></a>
### FEAT-97 — 完整的 SHLP 定义与生效的追加

- **优先级 / 工作量 / 状态：** P3 / M / 需要调研
- **类别：** 对象覆盖

**尚未解决的缺口。** 原生活动的部分 SHLP 元数据可通过 SAPRead 和 SAPContext 获取。
选择方法/出口表头、集体赋值、参数位置/默认值、非活动内容
以及生效追加的来源仍然不可用。这个有界读取器不需要 SQL 或执行。

**重启方式。** 一个具体的完整定义用例、一个独立的完整定义预言机，
以及覆盖开关/接口语义的正向追加夹具。保留数据/SQL 权限，并
把执行/导出扩展排除在核心之外。BTP 和实测的受限用户/PP 资格认定仍
是各自独立的证据要求。参见[原生证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/abap-types/types/shlp.md) 和
[实现计划](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-10-29-shlp-native-metadata.md)。

## CI 与运维

<a id="feat-42"></a>
### FEAT-42 — 更多的 CI 输出格式

- **优先级 / 工作量 / 状态：** P3 / XS / 触发时再议
- **类别：** CI

**想法。** 为需要该格式的 CI 平台，在 `arc1-cli check` 中增加 JUnit 或 Code Climate 输出。

**为何仍未实现。** 文本、JSON 和 Checkstyle 已经覆盖了当前的工作流。更多序列化器
成本很低，但在没有消费方的情况下会带来维护负担。

**何时重启。** 某个受支持的 CI 集成无法消费现有格式时；只增加它
特定的格式，并配一个黄金文件测试。

<a id="ops-02"></a>
### OPS-02 — 有界的深度健康检查

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 运维

**想法。** 增加一个可选的健康探测，检查已配置的 SAP 目标并报告一个有界的、
不含机密的失败类别。

**为何仍未实现。** `/health` 刻意只证明进程存活。深度检查可能消耗
SAP 容量，在临时维护期间失败，并且需要一套认证策略。

**重启方式。** 定义独立的就绪语义、短超时、速率限制或缓存，
以及绝不暴露 SAP 响应或凭据的输出。

<a id="ops-05"></a>
### OPS-05 — SAP Cloud Logging 与 OpenTelemetry

- **优先级 / 工作量 / 状态：** P2 / L / 触发时再议
- **类别：** 运维

**想法。** 通过兼容 OpenTelemetry 的路径导出结构化日志、追踪和指标，并
记录 SAP Cloud Logging 集成方式。

**为何仍未实现。** ARC-1 有结构化日志和审计接收端，但没有受支持的 OTel 流水线或
Cloud Logging 绑定。运维日志和 BTP Audit Log 接收端用途不同；
加入 Cloud Logging 必须保持审计契约。

**何时重启。** 生产运维人员需要 Cloud Logging，或需要迁移现有的
Application Logging 部署时。在实现之前先明确所需的信号、保留期、服务绑定和
导出器支持。

<a id="ops-06"></a>
### OPS-06 — 单目标 Cloud Connector PP 之外按用户复用 SAP 会话

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 运维

**想法。** 在那些每次工具调用都要重新登录的路由上，跨 MCP HTTP 请求复用按用户的 SAP 会话：多目标 PP 客户端，以及返回
Bearer 令牌（OAuth2UserTokenExchange）、SAMLAssertion 或没有可用 JWT 过期时间的凭据的单目标 PP Destination。

**为何仍未实现。** HTTP 模式为每个请求构建一个 MCP Server。共享的单目标传输层
以及自 [#1085](https://github.com/arc-mcp/arc-1/issues/1085) 起的单目标 Cloud Connector PP
传输层（以精确的按用户凭据和路由为键）会被复用，直到十分钟或 JWT
过期。受影响的部署仍需确认其报告的 400 响应的成因。
多目标客户端和 Bearer/SAMLAssertion PP 路由仍是按请求构建的，
因此每次工具调用都要重新登录并重新获取 CSRF 令牌。在 SAP_BASIS 816 上这类突发流量与
新建的有状态上下文失败相吻合（`400 Session not found`）；参见
[调研](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-09-27-sap-816-session-failures.md)。
SAMLAssertion 请求还会发送 `x-sap-security-session: create`，因此那处的复用需要自己的
证据。

**何时重启。** 多目标或 Bearer/SAMLAssertion PP 部署报告 `400 Session not found`，
或负载下有状态关闭失败，或 SAP 登录量成为运维关注点时。按 SAP 身份和令牌生命周期为
任何缓存设定键，保持用户隔离，保持 ADR-0007 的请求级 Basic
凭据，并保持 ADR-0010 的逐调用漂移检查。复用单目标的边界和吊销
说明，见
[安全模型 R21](https://github.com/arc-mcp/arc-1/blob/main/docs/security-model.md#r21-shared-login-credential-freshness)。

<a id="ops-07"></a>

### OPS-07 — 已签名的单文件可执行程序

- **优先级 / 工作量 / 状态：** P3 / M / 触发时再议
- **类别：** 运维

**想法。** 补上每个发布随附的未签名 Node SEA 可执行程序所欠缺的部分：代码
签名/公证、内嵌的 UI 资源、`ARC1_PLUGINS` 支持，以及 Windows arm64 目标。

**为何仍未实现。** 这些可执行程序免去了数千文件的杀毒扫描，但未签名的
Windows 二进制文件在首次启动时仍会被扫描一次，而 SEA 构建既不内嵌 UI 资源，
也不校验插件加载。签名需要一套该项目不具备的证书和密钥管理。

**何时重启。** 用户反馈即便有校验和仍被 SmartScreen/Defender 拦截，或有了受支持的
`windows-11-arm` 运行器时。先确定签名身份和密钥保管方式；在宣称支持之前，
先在 SEA 中验证插件加载。

<a id="ops-08"></a>
### OPS-08 — SAP 故障隔离与队列截止时间

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 运维

**想法。** 为 SAP 调用定义按目标的熔断器行为和有界的队列等待。

**为何仍未实现。** SAP 参考文档 137800 要求提供故障保护。ARC-1 有 HTTP 超时、有界的
重试路径和并发准入，但没有内置的熔断器；常规的信号量等待
缺少队列截止时间。完全没有结论的功能探测（包括 HTTP 502/503/504）会在
后续对该目标的调用中重复。这些探测和信号量都不会抑制故障流量。
参见[当前的缺口评估](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-21-sap-api-policy-custom-mcp.md)。

**重启方式。** 定义瞬时故障分类、目标隔离、恢复探测、队列
截止时间和可操作的错误。测试停机/恢复时不要重放不确定的写入，不要把
一个用户的授权拒绝当作系统停机，也不要让一个失败的目标阻塞健康的目标。
在决定熔断器放在哪一层之前，先比较应用层和网关层的控制。

<a id="feat-07"></a>
### FEAT-07 — 原生 TLS 监听器

- **优先级 / 工作量 / 状态：** P3 / M / 触发时再议
- **类别：** 运维

**想法。** 让独立的 HTTP 服务器直接终结 TLS，并记录证书
加载和轮换行为。

**为何仍未实现。** 反向代理或平台路由器是受支持的、也是功能更强的默认方案。
只有在运维人员无法部署它们时，原生 TLS 才有意义。

**何时重启。** 某种真实的受支持拓扑需要直接终结时。明确证书链
加载、加密密钥处理、重载/轮换、HTTP 到 HTTPS 的行为，以及集成测试。

## 文档

<a id="doc-02"></a>
### DOC-02 — Basis 管理员手册

- **优先级 / 工作量 / 状态：** P2 / M / 就绪
- **类别：** 文档

**想法。** 创建一个简短的、以 Basis 管理员为先的入口，把现有的部署、角色、
主体传播、Cloud Connector、证书、传输和故障排查材料串联起来。

**为何仍未实现。** 这些事实分散在若干准确的页面里，但 Basis 管理员仍然
得自行推断归属顺序和证据交接关系。这是整合和评审，而不是
第二份部署操作手册。

**重启方式。** 从权威页面构建一个按角色划分的索引和检查清单，然后请一名
独立的 Basis 管理员验证术语和交接步骤。把配置细节
留在它们现有的唯一事实来源中。
