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
