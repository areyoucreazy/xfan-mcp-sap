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
行为记录在[表类型更新](tools.md#table-type-updates)一节。在被测试的 S/4HANA 2023 系统上，
约六分之一的表类型有这样的定义。

**重启方式。** SAP_BASIS 758 和 816 使用已存储的 `<ttyp:tableType>` 信封，在一次仅含描述的原生 PUT 中保留了九个复杂定义。在检查待处理草稿、对象身份以及已传输和已翻译的对象之后，用这一方式做有界的
更新。保留对未验证结构的拒绝，并单独为行或键的变更做资格认定。
[原生往返证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/abap-types/types/ttyp.md#native-description-only-updates--2026-12-01)。

