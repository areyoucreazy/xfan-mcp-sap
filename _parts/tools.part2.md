### 只读语法检查

要执行 SAP 语法检查，优先使用 `SAPRead(type="SYNTAX", objectType="CLAS", name="ZCL_ORDER")`。
保存草稿后使用 `version="inactive"`，或传入 `source` 以检查建议文本而不
保存它。省略则检查激活版本。对程序和 include，`version="inactive"`
会先读取元数据，并在没有用户草稿时检查激活源码；对函数
组，它检查你自己的草稿，否则检查激活版本。SAP 的 include 和函数组检查
看不到其他用户的 include 或函数模块草稿；`FUNC` 检查可以。该对象必须已存在；`checked:false`
表示 SAP 未做校验，即使没有任何原生检查结果也一样。使用 `source` 时，ARC-1 先
读取对象元数据，并在 SAP 返回 `404` 时返回 `checked:false`：对于不存在的
程序，SAP 否则会把文本当作没有程序属性的独立 include 来检查
（定点运算关闭），并报告诸如每个 `@` 主机变量这样的伪错误。这不会激活或
执行代码。结果与兼容的 `SAPDiagnose(action="syntax", type=..., name=...)` 路径一致。
不在 `/ddic/tables/` 下的 `TABL` 会在 `/ddic/structures/` 处检查。SAP_BASIS 7.50/7.51 没有
`/ddic/tables/`，并在那里把透明表列为结构，因此当发现过程未声明
`/ddic/tables/` 时，只检查仓库搜索命中的 `TABL/DS`；其他任何情况都返回
`checked:false`（把透明表当结构检查会产生伪错误）。

空的原生 `<checkRunReports/>` 响应同样意味着 `checked:false`：SAP 没有提供
检查证据。较旧的仅消息响应格式仍支持空的成功结果。

只有 `type`、`objectType`、`name`、`version` 和 `source` 适用。`name` 和 `objectType` 必填；
`version="auto"`、include/方法选择、diff 以及非默认输出格式都会被拒绝。
无害的严格客户端填充值（false 标志、空数组、`format="text"`、`maxResults=0`）会被忽略。
为空或仅含空白的 `source` 会被规范化为省略，与旧版路径一致；要用未保存源码做检查，请
提供非空文本。内联 JSON 的服务端驱动对象可能返回未处理而非检查结果。

`INCL` 检查在 include 的主程序中运行，SAP 要求如此（"Select a master program"）。
ARC-1 读取 include 的元数据，并像 Eclipse 那样把其中指定的主程序作为 `?context=` 传入：
函数组 include 在其组中检查，程序 include 在其唯一的主
程序中检查。如果 SAP 列出多个主程序，结果为 `checked:false` 并最多给出五个；如果
它一个也没列出（未使用的 include，或 SAP 从未生成过的主程序），结果也是
`checked:false`。此时请改为检查包含它的程序、函数组或类；那会检查
已存储的代码，而不是未保存的 `source`。
如果 include 有已保存的草稿，无论 `version` 是什么，SAP 都会检查该草稿（7.50、7.58 和
8.16），正如检查主程序本身时一样。

`FUNC` 检查通过搜索解析父函数组。如果该有界查询无法
解析，结果为 `checked:false`。创建或编辑
函数后请使用 `version="inactive"`；默认检查其激活版本，而该版本可能仍是一个空壳。SAP 可能在同一组的
其他模块中报告错误；请使用每条消息的 URI 定位问题。对于提供的 FUNC 源码，请使用 `SAPRead` 返回的
ADT 风格签名；来自 SAP GUI 的 `*"` 注释行会被拒绝，因为 SAP 可能会
静默地检查已存储代码而非提供的文本。

标准 `SAPRead` 工具声明 `readOnlyHint:true`；是否影响审批由客户端决定。
`SAPDiagnose` 仍属混合型，hyperfocused 的 `SAP` 仍无注解。针对 `SAPDiagnose` 或
`SAPDiagnose.syntax` 的现有 `SAP_DENY_ACTIONS` 规则（包括 hyperfocused 的 `SAP.diagnose`）也会阻止此别名。`SAPRead.SYNTAX` 可以单独阻止该别名。

**支持的类型：**

| 类型 | 说明 |
|------|-------------|
| `PROG` | 程序源码 |
| `CLAS` | 类源码 |
| `INTF` | 接口源码 |
| `FUNC` | 函数模块源码。在 SAP_BASIS 758 和 816 上，当同一模块的元数据以 SAP 消息 FL/110 确认存在时，Function Builder 的源码失败会报告未找到。 |
| `FUGR` | 函数组结构（函数模块 + includes）。使用 `/functions/groups/{g}/objectstructure`，在未提供该路径的版本（NW 7.50/7.51）上回退到通用的 `/repository/objectstructure`。 |
| `INCL` | Include 源码 |
| `DDLS` | CDS 视图源码 |
| `DCLS` | CDS 访问控制源码（CDS 视图的授权规则） |
| `DDLX` | CDS 元数据扩展（Fiori Elements 的 UI 注解） |
| `BDEF` | 行为定义 |
| `SRVD` | 服务定义 |
| `SRVB` | 服务绑定（结构化 JSON：OData 版本、绑定类型、发布状态） |
| `SIA1` | 激活的业务目录仓库定义。返回 JSON，包含 `type`、`name`、`package` 以及 `definition` 中原样的 SAP XML。需要当前身份的原生 `sia1` 集合。省略 `version` 或使用 `active` 或 `auto`。SAP ADT 单独加载目录的应用列表。关于本地发布和业务角色设置，见 [SAP Help](https://help.sap.com/docs/sap-btp-abap-environment/abap-environment/iam-app-creation-and-settings)。 |
| `SIA7` | 激活的业务目录 IAM 应用分配。按分配名称读取。JSON 包含 `type`、`name`、`package`、`assignmentId`、`catalogId`、`appId` 以及原样的 `definition` XML。这些 ID 标识存储的仓库关系。本地发布由 SAP 单独处理。版本和发现检查遵循 SIA1。 |
| `SIA6` | IAM 应用仓库定义，前提是 SAP 声明了 `sia6` 类别。返回 JSON，包含 `type`、`name`、`package`、`appType` 和 `definition`。`definition` 原样保存 SAP XML，包括 `content/services/service`、`content/auths/auth` 及其嵌套的授权项，以及 `content/restrictions/restriction`。空元素与省略的元素保持区分。省略 `version` 或使用 `active` 或 `auto`。显式 `inactive` 会被拒绝。如果 ADT 发现超出响应限制，ARC-1 会在请求定义之前停止，并引导你与 SAP 管理员一起检查发现响应。 |
| `SRVC` | 服务消费模型属性（接受 `SRVC/SVM`）。返回 JSON，包含标识、包、实际仓库版本，以及可用的消费者和源描述符。省略版本或 `auto` 使用 SAP 的开发者视图。显式的 `active` 或 `inactive` 必须与返回的版本一致。需要 SRVC 发现集合和 v6 属性响应。当 SAP 列出了该集合但没有 POST 媒体类型时，由 v6 GET 决定可用性。 |
| `TYPE` / `TYPE/DG` | 读取经典 `TYPE-POOLS` 语句背后的 ABAP 声明。例如，`SAPRead({"type":"TYPE","name":"ABAP","grep":"abap_bool"})` 在交付的类型组中搜索。省略 `version` 表示激活源码。`auto` 选择 SAP 为调用方报告的版本。显式的 `active` 或 `inactive` 必须与原生 `TYPE/DG` 元数据一致。当 SAP 选择了草稿时，ARC-1 在获取源码后会重新检查其元数据。如果草稿消失或其源码链接报告 ETag 已变更，读取将返回错误。类型组名称最多五个字符，除非带命名空间；更长的名称会在调用 SAP 之前被拒绝，因此请改用 `TABL`、`TTYP`、`DTEL` 或 `DOMA` 读取字典类型。该读取在元数据和源码之间共允许 4 MiB。源码超过 100,000 字符时，请使用 `grep` 或 `lineStart` 和 `lineEnd`。 |
| `XSLT` / `XSLT/VT` | XSLT 程序和 Simple Transformation，前提是 SAP 暴露了 ADT transformation 集合。返回 JSON，包含 `name`、原生 `type`、`version`、`package`、`description` 和 `transformationType`。完整的 ADT `text/plain` 响应在 `source` 中提供原样的 XML。显式版本必须与 SAP 的元数据一致。省略 `version` 或 `auto` 使用 SAP 的开发者视图。该只读操作允许最多 8 MiB 的 ADT 元数据与源码合计。 |
| `SMBC` | 业务配置维护对象：原生 JSON，在 758/816 和 BTP 上可用。接受 `SMBC/TYP`。省略/`auto` 使用 SAP 的开发者视图；显式版本会被校验。支持传输 `check` 和 `history`。关于创建、更新和删除，见[服务端驱动对象写入](#server-driven-object-writes)。 |
| `SOD1` | 受发现机制控制的 API 包读取，包括在 BTP ABAP Environment 上。返回 `{name, description, package, abbreviation, alias, namespace, type, isScopeDependent, tags, urls, assignments}`。`assignments` 数组列出指向该包的 API 包分配（SOD2）。关于本地部署写入，见 [API 包写入](#api-package-writes-sod1-sod2)。 |
| `SOD2` | 受发现机制控制的 API 包分配读取，包括在 BTP ABAP Environment 上。不带 `include` 时返回元数据 JSON（API 对象、API 种类、已填写的 API 详情、标签）。`include="ord"` 返回 ORD 文档。`include="specs"` 按内容类型（`openapi`、`edmx`、`wsdl`、`asyncapi`、`sqlapi`、`rfc`）列出可用的资源定义。`include="<kind>"` 返回该文档。纯元素内容中的长 XML 行会在完整标签之间断行。混合内容保持在一起。JSON 在 token 之间断行。超过 100,000 字符时使用 `grep` 或 `lineStart`/`lineEnd`。每次读取对 SAP 解压后的包装内容允许最多 8 MiB。这就是 Eclipse 中的 "ORD Document" 和 "Resource Definition" 按钮。 |
| `SKTD` / `KTD` | 附加在 ABAP 对象上的知识传递文档。返回从 ADT XML 信封中解码的 Markdown，在需要路由时每个已记录节点一个 `## <node id>` 段落（BDEF 实体、savers、actions、functions 等）。以节点命名的标题 —— 其 id，或索引打印出的节点名 —— 是保留的路由语法；存储正文中发生冲突的标题会以一个前导 `\` 可逆地显示。在保留的 HTML 注释标记之后，响应列出已填充的逐节点短文本，以及每个可写节点的紧凑索引（ EVERY 节点），每项都按可解析回它的拼写给出（名称，或只有 id 能解析时用完整 id），空的列在 `empty (n):` 行上。在标记之上添加一个 `## <name>` 段落即可记录一个；使用 `shortTexts` 更新其短文本。多节点编辑请从完整的 `SAPRead` 结果开始；当 `## <object name>` 可能是可见的根标题时会被拒绝（该标题请用 `# <object name>`）。`SAPWrite` 会忽略标记及其下方的内容；可写 Markdown 仍遵循请求的 active/inactive 版本语义。已记录的非可写段落可以原样透传，而对其发起的编辑仍会被拒绝。`KTD` 是友好的别名；`SKTD` 仍是规范的 SAP 对象类型。 |
| `TABL` | DDIC TABL —— 同时涵盖透明表（T000 风格）和 DDIC 结构（BAPIRET2 风格）。返回类 CDS 源码。ARC-1 自动解析 URL：先尝试 `/sap/bc/adt/ddic/tables/{name}`，在 404 时回退到 `/sap/bc/adt/ddic/structures/{name}`。在已测试的 750 上，结构回退返回的 `define type` 不带表类别或交付类别；它是字段/类型源码，不是完整的表定义。没有单独的 `STRU` 类型 —— `TABL` 是二者的规范短类型，与 TADIR 的 `R3TR TABL` 和 abapGit 约定一致。 |
| `TABL/DTT` | 透明表的技术设置；`name` 是表名。返回工作状态、可编辑的 `source`，以及原生的存储/装载单元字段。见[技术表设置](#technical-table-settings)。 |
| `TTYP` | DDIC 表类型（本地部署以及已发现的 BTP）。返回 `name`、`description`、`package`、`rowType`、`rowTypeKind`、`rowTypeLength`、`rowTypeDecimals`、`accessType`、`keyKind`、`keyDefinition`、`keyAlias`、有序的 `keyComponents`、`secondaryKeysAllowed` 和 `secondaryKeys`。每个二级键包含 `name`、`access`、`definition`、有序的 `components`，以及在 SAP 中维护时的 `description`。`secondaryKeysAllowed` 报告 SAP 关于类型通用性的 Further Secondary Keys 设置。为 `notSpecified` 时，由主键决定该类型在二级键方面是否通用。`plainStandardTable` 描述访问方式、键和初始行数是否与[表类型更新](#table-type-updates)所用的标准定义一致。 |
| `ENQU` | DDIC 锁对象（本地部署和 BTP；接受 `ENQU/DL`）。返回 `{name, description, package, version, allowRFC, primaryTable, secondaryTables, lockParameters, lockModules}` —— 表带有 `{tableName, lockMode}`，参数带有 `{parameterName, tableName, fieldName, parameterWanted}`，`lockModules` 列出生成的 `ENQUEUE_`/`DEQUEUE_` 函数模块。省略 `version` 返回 SAP 的开发者视图。通过 `SAPWrite(type="ENQU")` 写入 —— 见[锁对象写入](#lock-object-writes-enqu)。 |
| `VIEW` | DDIC 视图 |
| `DOMA` | 域元数据（结构化 JSON：数据类型、长度、固定值、值表） |
| `DTEL` | 数据元素元数据（结构化 JSON：类型、标签及其保留长度、搜索帮助及其参数、SET/GET 参数、变更文档和 bidi 标志，以及 `deactivateInputHistory`）。省略 `version` 和 `auto` 返回 SAP 的开发者视图，以便待处理草稿保持可见；显式的 `active` 或 `inactive` 传给 SAP。 |
| `SHLP` | 本地部署的搜索帮助接口元数据（接受 `SHLP/DH`）：仅激活状态、部分覆盖、说明、可选的包和带类型/导入导出标志的参数。选择方法/退出页眉、集合分配、位置/默认值和追加明确缺失。SAP 返回无名称的响应是错误，不是空定义。省略 format/version 或使用 `text`/`active`；inactive/auto 和源码选项会被拒绝。 |
| `AUTH` | 授权字段元数据（结构化 JSON：角色名、检查表、域、转换例程、组织层级信息） |
| `FEATURE_TOGGLE` | 特性开关状态（结构化 JSON：来自 SAP 开关框架的每系统开关状态）。在审计 Plan B 中由 `FTG2` 改名而来（docs/research/abap-types/types/ftg2.md）—— `FTG2` 仍是废弃别名，会输出 stderr 警告；请使用 `FEATURE_TOGGLE`。 |
| `ENHO` | 增强元数据；BAdI 实现类或钩子位置以及 ABAP 源码。见[增强读取](#enhancement-reads)。 |
| `ENHS` | 激活的 BAdI 增强点及其定义（`ENHS/XSB`）。在具有 ADT 增强点服务的系统上，以结构化元数据返回每个定义的接口和过滤器。见[增强读取](#enhancement-reads)。 |
| `VERSIONS` | ABAP 对象的修订历史。返回 JSON：`{ object: { name, type }, revisions: [{ id, author, timestamp, transport?, uri }] }`。可选 `include` 用于 CLAS，`group` 用于 FUNC。仅本地部署。 |
| `VERSION_SOURCE` | 特定修订版处的源码。传入来自 VERSIONS 响应的 `versionUri`。返回原始源码文本。仅本地部署。 |
| `DESD` | CDS 逻辑外部 Schema —— **服务端驱动对象**（通用 AFF 读取）。返回 JSON：解析后的 `blue:blueSource` 元数据（名称、类型、说明、包、语言、版本等）+ AFF JSON 源码。需要 SAP_BASIS 8.16+（ABAP Platform 2025），受发现机制控制。 |
| `EVTB` | RAP 事件绑定 —— 服务端驱动对象。JSON 元数据 + AFF JSON 源码（`boName`、`boOperation`、`events[]`）。在 S/4HANA 2023（758）**以及** 8.16+ 上可用。 |
| `EVTO` | RAP 事件对象 —— 服务端驱动对象。8.16+。 |
| `DTSC` | CDS 静态缓存（表实体缓冲）—— 服务端驱动对象。JSON 元数据 + **DDL 文本**源码（`define static cache …`）。8.16+。 |
| `CSNM` | 核心模式表示模型（CSN）—— 服务端驱动对象。8.16+。 |
| `COTA` | 通信目标 —— 服务端驱动对象。8.16+。 |
| `DSFD` | CDS 标量函数定义 —— 服务端驱动对象。JSON 元数据 + **DDL 文本**源码（`define scalar function …`）。在 S/4HANA 2023（758）和 8.16+ 上可用。 |
| `UIAD` | Launchpad 应用描述符项（LADI）—— 服务端驱动对象。受发现机制控制；在 8.16 和受支持的 758 回移版本上可用。它是已废弃的磁贴/目标映射模型的后继者，也是 SAP Build Work Zone 内容暴露 v2 联邦所统一的单元。AFF JSON 源码携带 `generalInformation`（appType、catalogId、transaction）、`navigation`（targetMappingId、semanticObject、action、form factors）和 `tiles[]`。可通过在所属包上执行 `SAPRead type=DEVC` 查找名称（列示为 `UIAD/TYP` —— 传入不带限定的 `UIAD`）。 |
| `UIPG` | Launchpad 页面模板 —— blues v2 元数据以及带标题、有序段落和可视化的 AFF JSON。接受原生子类型 `UIPG/TYP`。读取需要已声明的集合。已在 SAP_BASIS 816 SP01 和 BTP ABAP 2611 上验证。 |
| `UIST` | Launchpad 空间模板（`UIST/TOP`）。返回带有序 `source.pages` 的 AFF JSON。用 `version="active"` 取已发布的定义，用 `version="inactive"` 取已保存的草稿。在 SAP 声明 `uisttop` 的地方可用。 |
| `DTDC` | CDS 动态缓存 —— 服务端驱动对象，具有自己的元数据格式（`<dtdc:dtdcSource>`，而非 `blue:blueSource`）。JSON 元数据 + **DDL 文本**源码（`define dynamic cache …`）。在 S/4HANA 2023（758）和 8.16+ 上可用。 |
| `DRTY` | CDS 类型 —— 服务端驱动对象。JSON 元数据 + **DDL 文本**源码（`define type …`）。同时涵盖标量类型和枚举类型；两者都报告 `DRTY/STY`。 |
| `APLO` | 应用日志对象 —— 服务端驱动对象。AFF JSON 源码：`header` + `subobjects[]`（AFF schema 要求；可以为空）（`name`、`description`）。名称最多 20 个字符。保存立即生效。已在 SAP_BASIS 758 和 816 上验证。 |
| `SAJC` | 应用作业目录条目 —— 服务端驱动对象（blues v2）。AFF JSON 源码：`generalInformation.className`（实现 `IF_APJ_DT_EXEC_OBJECT`/`IF_APJ_RT_EXEC_OBJECT` 的类）+ `parameters[]`。SAP 从类派生参数；758 在其 AFF 回读中不暴露该列表。已在 758 和 816 上验证。 |
| `SAJT` | 应用作业模板 —— 服务端驱动对象（blues v2）。AFF JSON 源码：`generalInformation.catalogName` + `parameters.singleValueParameters[]` / `valueRangesParameters[]`（默认值）。已在 758 和 816 上验证。 |
| `RONT` | SAP 对象类型 —— 服务端驱动对象（blues v2）。AFF JSON 源码：`typeCategory`（`businessObject`、`technicalObject` 等）、`name`、`objectTypeCode`、`interfaceBehaviorDefinition`。 |
| `NONT` | SAP 对象节点类型 —— 服务端驱动对象（blues v2）。AFF JSON 源码：`name`、`sapObjectType`（所属的 RONT）、`rootNode`。 |
| `PCFN` | 预定义字段启用。只读元数据以及原生 AFF JSON，含持久化、预定义字段和相关视图。接受原生拼写 `PCFN/PCF`。省略 `version` 或使用 `auto` 取 SAP 的开发者视图。显式的 `active` 和 `inactive` 需要在 SAP 元数据中确认。元数据和源码合计响应上限为 2 MiB。实例读取已在 SAP_BASIS 758 SP02 和 816 SP01 上验证。BTP ABAP 2611（921 SP03）声明了该集合和完整 schema，实例读取仍待可见的测试夹具。已测试的 750 SP02 系统未声明该集合。 |
| `TRAN` | 本地部署的经典事务元数据。当 ADT 声明 `trant` 时，使用 `include="transaction_definition"` 取激活的原生定义。BTP 必须使用该 include。 |
| `SOBJ` | BOR 业务对象（列出方法，或用 `method` 参数读取特定方法） |
| `BSP` | BSP/UI5 文件存储。不带 `name` 时列出应用；带 `name="<app>"` 和可选的大小写敏感 `include="<path>"` 时浏览或读取。`name="<app>/<path>"` 也被接受。 |
| `API_STATE` | API 发布状态（clean core 合规 —— 契约状态 C0-C4、后继信息） |
| `TABLE_CONTENTS` | 旧版表预览。适合获取无过滤的样本；过滤和精确行数上限取决于后端（见上文参数）。确定性的结构化投影/过滤请优先使用 `TABLE_QUERY`。启用实验性的 `SAP_BLOCKED_DATA_SOURCES` 后，只支持无过滤的请求 —— `sqlFilter` 会返回 `DATA_SQL_UNSUPPORTED`，因此请使用 `TABLE_QUERY`。 |
| `TABLE_QUERY` | 通过数据预览进行结构化的表/CDS 查询（`columns`、`where`、`maxRows`）；需要数据预览开关。已配置的实验性来源黑名单会在执行前检查直接和传递的激活 CDS/替代血缘。 |
| `DEVC` | 包内容 |
| `SYSTEM` | ADT 发现集合以及已配置/由令牌推导出的用户（`{user, collections}`）。它不返回 SID、release、kernel，也不证明 SAP 登录身份；已安装的 release 请用 `COMPONENTS`。 |
| `COMPONENTS` | 已安装的软件组件 |
| `MSAG` | 消息类元数据（结构化 JSON，每条消息含 `number`、`shortText`、`longText`）。`MSAG` 是规范的 TADIR R3TR 短类型（在审计 Plan B 中新增 —— docs/research/abap-types/types/msag.md）。 |
| `MESSAGES` | `MSAG` 的废弃别名。仍被接受但会输出 stderr 警告；今后请使用 `MSAG`。 |
| `TEXT_ELEMENTS` | `PROG`、`CLAS` 或 `FUGR` 的文本元素，用 `objectType` 选择；见[文本元素](#text-elements)。 |
| `VARIANTS` | 程序变式，仅在 SAP 提供该 ADT 资源的地方可用。没有任何已测试的 release 提供：SAP_BASIS 750、758 和 816 都返回错误，而不是空列表。ARC-1 不提供表数据替代方案。 |
| `INACTIVE_OBJECTS` | 列出调用方所有待激活的对象（无需 `name`）。返回丰富的元数据：`name`、`type`、`uri`、`description?`、`user`、`deleted`、`transport`、`parentTransport`。 |

对 `DDLX` 和 `SKTD`/`KTD`，在匹配的 404 之后，SAPRead 会在所选 SAP 连接上检查已安装组件。
SAP_BASIS 758 或 816 的本地部署系统，当同一对象的 Workbench 版本列表返回明确的 WB_VERSIONING/001
且带有 `sap-cache-control: +0` 时，可以返回信息性的
不存在。在已验证的本地部署 750 上，它把观察到的 ADT 路由响应报告为路由错误。
其他 404 会让存在性保持未确认，包括检查被拒绝或
请求的对象状态无法确定的情况。

对于全局类声明（`INTERFACES`、`INHERITING FROM`）或其实现，
请读取 MAIN：省略 `include` 或使用 `include="main"`。`definitions` 和 `implementations`
包含**局部辅助类**，而不是拆开后的全局声明和实现。
空的局部 include 不意味着全局类没有声明。要做有针对性的
检查，请例如使用 `SAPRead(type="CLAS", name="ZCL_ORDER", grep="INTERFACES|INHERITING")`。
这检查源码声明；它不枚举子类，也不证明运行期调用。

**包列表（DEVC）：**

默认的索引列表要求 SAP 声明 `packageName` 快速搜索过滤器；否则 ARC-1 会拒绝它，因为较旧的搜索提供方可能返回无关对象。该过滤器不可用时，请使用下面的显式直接模式。

`SAPRead(type="DEVC", name="ZPKG")` 把 JSON 数组保留在第一个文本块
中，并追加第二个 JSON 文本块，包含 `listing` 元数据。使用
`format="structured"` 可得到单个 JSON 对象 `{objects: [...], listing: {...}}`。
已有的第一块数组消费者以及公共客户端的 `getPackageContents`
数组 API 保持其契约。在 JSON 解析前拼接文本块的消费者
应改用结构化格式。

`listing` 报告 `returned`、`effectiveLimit`（默认 200，上限 1–1000）、
`limitReached`、`possiblyTruncated`、`completeness: "unknown"`、`total: null`、
`coverage: "adt-search"`，以及一段说明性的 `note`。达到上限意味着
可能存在截断；但它不能证明还有更多对象。低于上限时，
`possiblyTruncated: false` 只表示未达到请求的上限。ADT
搜索可能遗漏仓库类型，因此即使结果为空也不是完整清单的证据。
这里没有continuation token，也没有编造的总数。达到
上限时请提高上限（最高 1000）或使用有针对性的搜索。

对于没有该过滤器的系统，或只需直接内容时：

```json
{"type":"DEVC","name":"ZPKG","packageScope":"direct","format":"structured"}
```

直接模式列出包自身的对象和直接子包；它绝不
访问那些子包。说明会被省略，因为原生树状文本可能
缺失或错位。添加 `objectType: "CLAS/OC"`（或其他精确的已声明
文件夹类型）以缩小请求；`DEVC/K` 只列出直接子包。
返回的对象类型可能与其文件夹类型不同。未知的选择器
会返回已声明的选项。

响应结构不变。直接模式的 `listing` 增加了 `scope: "direct"`、
`coverage: "adt-nodestructure"` 和 `unexpandedTypes`（包括因收窄而
省略的文件夹）。当达到结果上限或仍有文件夹未展开时，`possiblyTruncated` 为真。
完整性和总数仍然未知。

每次调用有一次根读取和至多一次展开：16 个文件夹 ID、2 MiB 的
累计响应数据、10 秒，以及包括 CSRF/重试在内的八次 HTTP 发送。
`maxResults` 只限制返回的条目数；要减少 SAP 的响应，请使用 `objectType` 或更小的包。
请求失败返回错误，而不是部分结果。
取消无法撤销已启动的后端工作。ARC-1 不为 `$TMP` 发送用户过滤；
SAP 是否包含其他用户的本地对象尚未验证。

空的树返回明确错误，因为包可能是空的、
缺失的或不可访问的。在 758 SP02 和 921 SP03 上，已验证的空包和
缺失的包名都返回 HTTP 200 且树为零字节。返回没有对象的
展开也会失败。普通读取范围和所选 SAP
身份照常适用；写包开关不变。

直接模式已在 SAP_BASIS 750 SP02、
758 SP02 和 816 SP01 上用直接 Basic 认证验证，并在 SAP BTP ABAP
Environment 921 SP03 上用直接命名用户 OAuth 验证。原生 740 SP04 以及受限 SAP 权限下的包级可见性
仍未验证。[COMPAT-17 确认情况](roadmap.md#compat-17)

**结构化类格式：**

在 CLAS 类型上使用 `format="structured"` 时，响应是一个 JSON 对象，包含：
- `metadata` —— 类元数据（说明、语言、类别、包、fixPointArithmetic、abapLanguageVersion）
- `main` —— 主类源码
- `testclasses` —— 测试类源码（没有则为 null）
- `definitions` —— 局部定义（或 null）
- `implementations` —— 局部实现（或 null）
- `macros` —— 宏（或 null）

当需要理解类结构或把测试代码与生产代码分开时，这很有用。

**示例：**
```
SAPRead(type="PROG", name="ZTEST_REPORT")
SAPRead(type="CLAS", name="ZCL_ORDER", include="testclasses")
SAPRead(type="CLAS", name="ZCL_ORDER", format="structured")  — JSON with metadata + decomposed source
SAPRead(type="CLAS", name="ZCL_ORDER", method="*")           — list all methods
SAPRead(type="CLAS", name="ZCL_ORDER", method="get_name")    — read a specific method
SAPRead(type="CLAS", name="ZBP_TRAVEL", method="lhc_travel~accept") — auto-route a RAP handler to implementations
SAPRead(type="CLAS", name="ZCL_ORDER", method="setup", include="testclasses") — extract one method from an explicit include
SAPRead(type="CLAS", name="ZCL_ORDER", grep="select.*from")  — matching lines only, annotated by method
SAPRead(type="CLAS", name="ZCL_ORDER", include="text_symbols") — maintained text pool (see Text elements)
SAPRead(type="PROG", name="ZTEST_REPORT", grep="WRITE")      — search source, returns matches + context
SAPRead(type="PROG", name="ZTEST_REPORT", expand_includes=true) — the whole report with its includes (TOP, F01, …), bounded
SAPRead(type="PROG", name="ZTEST_REPORT", expand_includes=true, grep="AUTHORITY-CHECK") — matches in every include
SAPRead(type="PROG", name="ZTEST_REPORT", lineStart=40, lineEnd=55) — raw line window, e.g. around an ATC finding
SAPRead(type="DDLS", name="ZI_TRAVEL", include="elements")   — extract CDS view elements
SAPRead(type="DCLS", name="ZI_TRAVEL_DCL")       — CDS access control source
SAPRead(type="DDLX", name="ZC_TRAVEL")          — metadata extension with UI annotations
SAPRead(type="XSLT", name="Z_XML_MAP", version="active") — transformation metadata and verbatim XML source
SAPRead(type="SRVB", name="ZUI_TRAVEL_O4")       — service binding metadata as JSON
SAPRead(type="SRVC", name="ZAPI_MODEL", version="active")  — service consumption model properties as JSON
SAPRead(type="SRVB", name="ZUI_TRAVEL_O4", include="service_info")  — service versions, publish state, URL path relative to the SAP host, entity sets and navigations (OData V2/V4). Unpublished services report no URL or entity sets, with a note; not cached
SAPRead(type="KTD", name="ZCL_ORDER")            — read the object's Knowledge Transfer Document as Markdown
SAPRead(type="FUGR", name="ZUTILS", expand_includes=true)    — function group with bounded include expansion
SAPRead(type="FUGR", name="ZUTILS", grep="ENQUEUE_")         — matches per include, not the whole include tree
SAPRead(type="TABL", name="BAPIRET2")            — DDIC structure (auto-resolved to /structures/)
SAPRead(type="TABL", name="T000")                — transparent table definition
SAPRead(type="DOMA", name="BUKRS")               — domain metadata with fixed values
SAPRead(type="DTEL", name="MANDT")               — data element metadata with labels
SAPRead(type="AUTH", name="BUKRS")               — authorization field metadata
SAPRead(type="FEATURE_TOGGLE", name="ABC_TOGGLE")  — feature toggle states (FTG2 still works as deprecated alias)
SAPRead(type="MSAG", name="SY")                    — message class (MESSAGES still works as deprecated alias)
SAPRead(type="ENHO", name="ZMY_BADI_IMPL")       — BAdI metadata; hook implementations also return source
SAPRead(type="VERSIONS", name="ZARC1_TEST_REPORT") — list object revisions with revision URIs
SAPRead(type="VERSIONS", name="ZCL_X", include="definitions") — list revisions for CLAS definitions include
SAPRead(type="VERSION_SOURCE", versionUri="/sap/bc/adt/programs/programs/ZARC1_TEST_REPORT/source/main/versions/20260410185851/00000/content") — fetch source at one revision
SAPRead(type="CLAS", name="ZCL_ORDER", action="diff")                       — diff active vs your inactive draft (pending changes)
SAPRead(type="CLAS", name="ZCL_ORDER", action="diff", from="00001", to="active") — diff a revision against the active version
SAPRead(type="CLAS", name="ZCL_ORDER", action="diff", from="00001", to="active", fromLabel="DNT-6-6 (DS7K900123)", toLabel="active") — readable diff headers
SAPRead(type="TRAN", name="SE38")                — classic transaction metadata (on-premises)
SAPRead(type="TRAN", name="ZEXAMPLE_TRAN", include="transaction_definition") — active native definition
SAPRead(type="SOBJ", name="BUS2032")             — list BOR object methods
SAPRead(type="BSP")                              — list all BSP/UI5 apps
SAPRead(type="BSP", name="ZAPP", include="WebContent") — browse a case-sensitive repository path
SAPRead(type="BSP", name="/UI2/USHELL/chips")   — browse a namespaced app with an appended path
SAPRead(type="API_STATE", name="CL_SALV_TABLE")              — check if class is released for ABAP Cloud
SAPRead(type="API_STATE", name="IF_HTTP_CLIENT")              — check interface release state
SAPRead(type="API_STATE", name="MARA", objectType="TABL")     — check table with explicit type
SAPRead(type="API_STATE", name="Z_MY_FM", objectType="FUNC") — function module; group resolved via search, or pass group="ZFG"
SAPRead(type="TABLE_CONTENTS", name="MARA", maxRows=10) — legacy unfiltered preview; SAP may return 11 rows
SAPRead(type="TABLE_QUERY", name="MARA", columns=["MANDT","MATNR"], where=[{field:"MANDT",op:"=",value:"001"}], maxRows=10)
SAPRead(type="SYSTEM")
SAPRead(type="INACTIVE_OBJECTS")                 — list objects pending activation
```

对单个 SAP 目标上使用共享登录的普通 `TABL` 源码读取，当发现过程声明了旧版媒体类型且省略表集合时，
ARC-1 优先使用旧版 structures 服务。SAP_BASIS 750 SP02 可以通过该服务
把表的字段和类型声明返回为 `define type`。在未探测或结论不明的发现情况下，ARC-1 先尝试
表端点，并在 HTTP 404 时回退到 structures 端点。

数据预览的单元格都是字符串，并保留 SAP 的空白，包括前导空格和数字
填充。`SAPQuery.executedQueryString` 保留 SAP 的 SQL 回显；它不是所提交请求的抓取结果。

对 758 上的 `TABLE_QUERY`，不等比较请用 `op:"<>"`。虽然当前输入 schema 也接受
`!=`，但 ARC-1 会原样发送，而该后端会拒绝它；规范化正在作为专项
后续事项跟踪。

