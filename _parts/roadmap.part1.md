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
