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

