# ARC-1 工具参考

ARC-1 中所有可用 MCP 工具的完整文档。

ARC-1 暴露 **12 个基于意图的工具**，面向 AI 智能体设计。ARC-1 不提供 200 多个独立工具（每种对象类型配每种操作一个），而是按*意图*归类，并用一个 `type` 参数做路由。这让 LLM 的工具选择保持简单，同时通过 CI 预算约束 schema 载荷，并提供面向紧凑上下文的 hyperfocused 单工具模式。

实验性的聚合多目标模式可以增加一个目录工具 `SAPTargets`。它不属于 12 个核心意图工具之一，也不会暴露在 `/mcp` 或固定（pinned）目标路由上。

**错误智能：** ARC-1 为许多 SAP ADT 失败补充了简洁、可执行的提示（例如锁冲突、入队问题、缺少授权，以及传输层/corrNr 问题）。提示中可能包含 SAP 事务引用，如 `SM12`（锁）、`SU53`（授权）和 `SE09`（传输检查），以加快排障速度。

## 较旧的 SAP 后端

工具是否可用取决于 SAP 后端和支持包，而不只是 ARC-1 版本。
SAP 为原生 ADT 特性记录了以下起始版本：

| 特性 | SAP 前置条件 |
| --- | --- |
| 数据预览 | SAP_BASIS 7.40 SP05 |
| SQL 控制台 | SAP_BASIS 7.40 SP08 |
| 原生数据元素编辑器 | SAP_BASIS 7.50 |
| 原生数据库表创建/编辑器 | SAP_BASIS 7.52 SP00 |

来源：[SAP 后端配置指南，第 7 页](https://help.sap.com/doc/2e65ad9a26c84878b1413009f8ac07c3/202210.000/en-US/config_guide_system_backend_abap_development_tools.pdf#page=7)、
[SAP ADT 特性矩阵](https://community.sap.com/t5/technology-blog-posts-by-sap/adt-feature-availability-matrix-for-as-abap-releases/ba-p/13027468)、
以及[建表](https://help.sap.com/docs/abap-cloud/abap-development-tools-user-guide/creating-database-tables)。
这些特性前置条件并不能证明每个端点都可用或已授权；
请检查所连接系统的发现结果和实际响应。在 SE11 中编辑某个对象
并不能说明它存在对应的原生 ADT HTTP API。发现过程可能宣称某条路由可用但实际失败。

`TABLE_CONTENTS` 使用原生 DDIC 预览。`SAPQuery` 和 `TABLE_QUERY` 需要自由格式 SQL
端点；若配置了 `SAP_BLOCKED_DATA_SOURCES`，其目录检查同样需要
自由格式 SQL，表预览才能继续。不可用的检查将失败关闭（fail closed）。

在较旧的系统上，列包需要已声明的包过滤；否则请使用
名称/类型搜索或 SAP 原生的包浏览器。ADT 返回的空 HTML 响应是
错误，而不是空查询结果或写入成功的证明。重试前请回读已尝试的更改。
ARC-1 1.6.0 包含以下修复：
[精确查找](https://github.com/arc-mcp/arc-1/pull/971)、
[包过滤](https://github.com/arc-mcp/arc-1/pull/999)、
以及[空响应/共享名称解析](https://github.com/arc-mcp/arc-1/pull/1007)。
原生 7.40 SP04 的确认进展仍在 [#1063](https://github.com/arc-mcp/arc-1/issues/1063) 中跟踪。

---

## SAPTargets（仅限聚合多目标）

列出可通过 `/multi/mcp` 选择的 SAP 目标。该工具不接受 `target` 参数，
也不会联系 SAP。列出某个目标只能证明 ARC-1 接受了它的配置；
并不能证明当前用户的 SAP 身份有权访问它。

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `query` | string | 否 | 对目标 ID 和描述的大小写不敏感过滤。管理员结果还会匹配 destination 名称、状态、代码和消息。最多 160 个字符。 |
| `offset` | integer | 否 | 仅管理员可用的诊断页偏移量。当有界结果被截断时，跟随 `diagnosticNextOffset`。 |

- 只有当激活目标超过一个时，阅读者才会看到 `SAPTargets`。其紧凑响应包含
  目标 ID、描述和 `identity`（`per-user` 或 `shared`）。
- 管理员在零个、一个或多个目标的情况下都能看到它，包括分页的、无密钥泄露的注册表和
  隔离区诊断。Destination URL、凭据、令牌、证书和原始 Cloud
  Connector 位置 ID 绝不返回。即使注册表发现失败，它仍然可用。
- 它不会列在 `/<SYSTEM>/<CLIENT>/mcp`、别名固定路由或显式配置的
  单目标 `/mcp` 路由上。

有关响应结构、隐私
边界和目标选择行为，请参阅[多系统设置](multi-target-setup.md#target-catalog-tool)。

---

## SAPRead

读取下面列出的受支持的 SAP ABAP 对象类型。

当你需要精确的实现行为、精确引用、单个方法体、grep 输出、未激活草稿、修订历史或元数据时，使用 `SAPRead`。对于业务目的、评审或测试设计，先用 `SAPContext(action="deps", type=..., name=...)` 获取可用的 KTD 和依赖契约，然后核对源码。对比文档化的需求与实际行为并报告不一致之处；不要把现有代码当成规范。如果缺少 KTD，用户或其他文档提供的需求依然有效；没有需求时，意图就无法验证。

要查看某个方法的参数，使用 `SAPRead(type="CLAS", name="CL_HTTP_CLIENT", method="CREATE_BY_URL", methodView="signature")`。
响应包含 `className`、`scope="own-declaration"`、`methodName`、`visibility`、
`signature`，以及所选声明子句的 1-based `startLine`/`endLine`。链式
`METHODS:` 声明会作为一条独立语句返回，保留多行参数
文本。支持抽象方法/仅声明方法。未知语法、重复声明、
重定义和接口别名会被拒绝；此时请按提示改用命名的接口或超类读取器。
版本选择和未激活源警告遵循普通源码读取的规则。
服务端仍在内部读取/解析 MAIN；节省的是返回给模型的上下文。

不要把 `method` 与 `format="structured"` 组合使用：这样现在会在联系 SAP 之前就报错。
不带 `method` 的显式结构化读取仍会返回整个结构化类。拼错的
方法体读取最多返回所选源码中附近五个已实现方法的建议，
并附带明确的 `SAPRead` 清单或 grep 后续提示（方法编辑失败时也用同一套）。
当清单识别出一个没有方法体的声明时，会单独报告，并针对自有全局 MAIN 声明给出
`methodView="signature"` 的条件提示。签名读取未命中时不提供拼写建议。该清单并非
完整的继承 API。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `type` | string | 是 | 对象类型（见下文；本地部署系统包含 `AUTH`、`FEATURE_TOGGLE`、`VERSIONS`、`VERSION_SOURCE`，两种部署都包含 `ENHO` 和 `ENHS`，以及由服务端驱动的对象 `DSFD`/`DESD`/`EVTB`/`EVTO`/`DTSC`/`CSNM`/`COTA`/`DTDC`/`UIAD`/`UIST`/`DRTY`/`APLO`/`SAJC`/`SAJT`/`RONT`/`NONT`/`TABL/DTI`/`UIPG`/`PCFN`（前提是系统声明支持它们 —— 取决于版本）。`DTIX/DF` 读取激活的 CDS 实体索引 DDL。 |
| `name` | string | 否 | 对象名称（例如 `ZTEST_PROGRAM`、`ZCL_ORDER`、`MARA`） |
| `action` | string | 否 | `"diff"` —— 返回本系统上两个源码版本之间的 unified diff（只有差异块，不是两份完整源码），使用 `from`/`to`。仅支持源码类型：`PROG, CLAS, INTF, FUNC, FUGR, INCL, DDLS, DCLS, BDEF, SRVD, DDLX, TABL`（CDS 视图是 `DDLS`；经典 DDIC `VIEW` 不支持 —— 它没有纯文本源码）。注意：SAP 只在传输*发布*时对版本做快照，所以 `from`/`to` 修订 ID 是稀疏的 —— `active` 与 `inactive`（待激活的更改）是最可靠的用法。 |
| `from` | string | 否 | 用于 `action="diff"`：OLD 侧 —— `"active"`（默认）、`"inactive"`、修订 ID（来自 VERSIONS 响应），或其规范化 source/revision URI。URI 输入与 `versionUri` 使用相同的端点、authority、路径遍历、查询、片段和控制字符检查。 |
| `to` | string | 否 | 用于 `action="diff"`：NEW 侧 —— 默认为 `"inactive"`。接受的取值与 `from` 相同。 |
| `fromLabel` | string | 否 | 用于 `action="diff"`：摘要和补丁头中 OLD 侧的可选显示标签，例如 `DNT-6-6: Validate discounts (DS7K900123)`。不影响源码解析。 |
| `toLabel` | string | 否 | 用于 `action="diff"`：摘要和补丁头中 NEW 侧的可选显示标签，例如 `active` 或 `inactive draft`。不影响源码解析。 |
| `format` | string | 否 | 输出格式：`"text"`（默认）、`"structured"` 或 `"editable"`（最新源码 + SHA-256，用于受保护的写入；见[源码前置条件](#source-preconditions)）。对 `action="diff"`，structured 返回机器可读的 diff 信封；对普通读取，structured 支持 CLAS 元数据和 DEVC 包列表（见下文）。 |
| `include` | string | 否 | 对 CLAS：`main`、`testclasses`、`definitions`、`implementations`、`macros`。与 `method=` 一起使用时，显式 include 会先选中该确切源码段（包括 `main`），然后再提取方法。对 DDLS：`elements`（提取 CDS 视图元素）。对 TEXT_ELEMENTS：`symbols`、`selections` 或 `headings` —— 文本池的一个部分；省略则返回整个 PROG/FUGR 文本池或 CLAS 符号。 |
| `method` | string | 否 | 对 CLAS：要读取的方法名（例如 `get_name`）、带限定符的局部类方法（例如 `lhc_travel~accept`），或 `*` 表示列出方法。未指定 `include=` 时，`lhc_*`/`lcl_*` 自动读取 `implementations`，`ltc_*` 读取 `testclasses`，其他名称读取 MAIN。 |
| `methodView` | string | 否 | `"signature"`：返回由全局 CLAS MAIN 源码拥有的一个方法声明，含参数子句和异常子句。需要不带限定的 `method` 名；不要用于现有的方法体读取。不支持 `method="*"`、局部方法、接口限定或继承的签名；仅支持省略/`main` include 以及纯文本格式。与 grep、行区间、diff 和 editable 读取不兼容。 |
| `grep` | string | 否 | 大小写不敏感的正则表达式；只返回匹配的源码行（外加 3 行上下文，并带行号）而不是整个对象 —— 对含源码的类型（`PROG, CLAS, INTF, FUNC, FUGR, INCL, DDLS, DCLS, BDEF, SRVD, SRVB, SKTD/KTD, DDLX, TABL, VIEW, TYPE`）做节省 token 的搜索。对 CLAS，匹配项会标注所属类/方法；可与 `include=` 结合以限定某个代码段，但不能与 `method=` 结合。对 FUGR，`grep` 隐含 `expand_includes`，并分别搜索每个 include：匹配项按 `=== <include> ===` 分组，行号按该 include 内部计数。对 PROG 和 INCL，除非 `expand_includes=true`，否则 `grep` 搜索对象本身；此时响应会列出展开后还将搜索的 include。当模式不是有效正则时，回退为字面搜索。 |
| `extensions` | string | 否 | `none`、`summary` 或 `sources`。对 TABL、PROG、INCL、FUNC、FUGR、CLAS、INTF 和 BDEF 的完整源码读取默认返回有界摘要；部分读取默认返回 none。Sources 会附加独立标注的扩展体和有界图。接口覆盖有限。见[扩展发现](#extension-discovery)。 |
| `enhancementContext` | object | 否 | 仅独立 INCL：`{type: "PROG"\|"FUGR"\|"CLAS", name: "..."}` 标识所属主对象。独立 include 插件发现必需；实际的子 include 继承其根上下文。 |
| `lineStart` | integer | 否 | 起始源码行（1-based，含）；需要 `lineEnd`。支持 PROG、CLAS、INTF、FUNC、INCL、DDLS、DCLS、BDEF、SRVD、DDLX、TABL 和 TYPE。CLAS 的 `include` 选择一个源码段。仅纯文本：不要与 grep、method、diff、结构化/editable 输出、签名或元素提取组合使用。草稿/版本提示会出现在带号源码之前。 |
| `lineEnd` | integer | 否 | 结束源码行（含）；需要 `lineStart`。会被截断到源码末尾；起始行超出源码则为错误。 |
| `expand_includes` | boolean | 否 | 对 PROG、INCL 和 FUGR，在一次有界调用中递归遍历 INCLUDE 语句。可与 `grep` 结合以搜索展开后的源码。对 FUGR，`grep` 隐含展开。见[程序 include 展开](#program-include-expansion)和[函数组源码搜索](#function-group-source-search)。 |
| `group` | string | 否 | 对 FUNC，以及对 `objectType="FUNC"` 的 VERSIONS 或 API_STATE：函数组名称；省略时通过搜索解析，包括带命名空间前缀的函数和 SAP_BASIS 750 的装饰性搜索名称。 |
| `versionUri` | string | 否 | 用于 VERSION_SOURCE：来自 VERSIONS 响应的规范化 source/revision URI（`revisions[].uri`）。只接受已知的源码端点形态；无关的 ADT 端点、绝对 URL、authority 变更、点号路径段、查询、片段、控制字符、编码后的反斜杠以及歧义的嵌套编码都会被拒绝。在带命名空间的 ABAP 对象名内部，编码斜杠仍然有效。 |
| `maxRows` | number | 否 | 用于 TABLE_CONTENTS/TABLE_QUERY：请求的行数上限（默认 100，上限 10,000）。宽结果在行数较少时就可能触及服务端的累计字节上限。即使 SAP 包含了预读行，ARC-1 也会限制返回的行数。 |
| `maxResults` | number | 否 | DEVC 结果上限（默认 200，上限 1–1000）。索引搜索会将其发送给 SAP；直接模式在本地应用，不减少 SAP 的响应。 |
| `packageScope` | string | 否 | DEVC：`"direct"` 使用有界的原生包浏览，不递归也不返回描述。索引搜索时省略。`objectType` 可选择已声明的文件夹，例如 `CLAS/OC`。 |
| `sqlFilter` | string | 否 | 旧版 TABLE_CONTENTS 条件。不要依赖它做可移植自动化：758 端点期望的是另一种 SELECT 形态的载荷，所以只有条件的过滤器在那里不可用（816 行为相同）。优先使用 TABLE_QUERY 的 `where`。在包括 TABLE_QUERY 在内的任何其他类型上，非空的 `sqlFilter` 都会在调用 SAP 之前被拒绝。 |
| `columns` | array | 否 | 用于 TABLE_QUERY：要投影的字段；省略则返回所有列。示例：`["MANDT","MATNR"]`。在非空情况下，其他类型会拒绝该参数。 |
| `where` | array | 否 | 用于 TABLE_QUERY：AND 连接的 `{field,op,value?}` 条件；在非空情况下，其他类型会拒绝该参数。操作符：`=`、`!=`、`<>`、`<`、`<=`、`>`、`>=`、`LIKE`、`NOT LIKE`、`IN`、`NOT IN`、`IS NULL`、`IS NOT NULL`、`STARTS_WITH`（字面前缀；`%` 和 `_` 不是通配符）。IN 的取值是逗号分隔的裸值；ARC-1 会为其加引号并转义。在 758 上请用 `<>`，因为被接受的 `!=` 会原样发送，SAP 会拒绝它。 |
| `source` | string | 否 | 仅 SYNTAX：待检查但不保存的建议源码。 |
| `objectType` | string | 否 | SYNTAX 必需：仓库类型（例如 CLAS、PROG、DDLS）。对 API_STATE：SAP 对象类型（CLAS、INTF、PROG、FUGR、FUNC 等）—— 省略时从名称自动识别；FUNC 还使用 `group` |
| `version` | string | 否 | 对象版本：`active`、`inactive` 或 `auto`。含源码的类型默认 `active`，但 SMBC 和[服务端驱动对象](#server-driven-object-writes)除外，在那里省略/`auto` 使用 SAP 的开发者视图（TABL/DTI 明确优先使用待处理源码），而显式的 `active`/`inactive` 必须由元数据确认。[TABL/DTT 设置](#technical-table-settings)同样优先待处理状态并校验显式版本。ENHO 使用开发者视图并拒绝显式版本选择。对 DTEL/ENQU 元数据，省略和 `auto` 使用 SAP 的开发者视图；显式的 `active` 或 `inactive` 会传给 SAP。见下文[激活与未激活源码](#active-vs-inactive-source)。 |
| `force_refresh` | boolean | 否 | 对源码读取：读取前同时绕过缓存的源码和未激活列表缓存。当你知道对象在 ARC-1 之外发生了条件 GET 无法捕获的更改时使用。 |
| `includeSignature` | boolean | 否 | 仅用于 `FUNC`。为 `true` 时，响应为 JSON `{source, signature: {importing[], exporting[], changing[], tables[], exceptions[], raising[]}, processingType?, updateTaskKind?}` —— 每个参数都解析为 `{kind, name, type, description?, byValue?, default?, optional?}`；`processingType` 报告 `normal`/`rfc`/`update`（这是一次元数据读取，因此如果该 GET 失败，可能改为附加 `propertiesError`）。默认 `false`（返回纯源码正文）。往返流程见 [SAPWrite 的 FUNC 说明](#sapwrite-for-func-create-update-with-structured-parameters)。 |

### CDS 实体索引

`SAPRead({"type":"DTIX/DF","name":"ZIDX_ORDER","version":"active"})` 返回索引的 `type`、
`name`、`package`、确认过的 `version`、来自 DDL 声明的 `ownerEntity`，以及未修改的
DDL（`source`）。它需要原生的 `dtixdf` 类别。省略版本或 `auto` 选择
active。显式请求 `inactive` 会被拒绝，因为当没有可见草稿时 SAP 可能替换为激活内容。
此读取已在 SAP_BASIS 921 SP03 上验证。

### 扩展发现

完整的 `SAPRead(type="TABL", name="DSH_MEAL")` 会保留原始源码块，并追加一个
独立的 `[extensions]` 块。它沿所有者的已声明 DDIC 增强关系，
列出追加标识，包括仅有值帮助/外键的追加。`extensions="none"`
返回旧版结果，不发起发现请求。`extensions="sources"` 追加有界的
include/append 图和独立正文，标注为 `representation=authored_source`。Include
出现位置、属性和后缀保持区分；正文在每次请求中只获取一次。
CLI 的 `source` 和 `read --flat` 会选择 `extensions="none"`，以便重定向的源码导出保留
其原始内容。通过 CLI 获取扩展上下文，请使用
`arc1-cli call SAPRead --json '{"type":"TABL","name":"DSH_MEAL","extensions":"sources"}'`。

当前实现已确认支持 SAP_BASIS 750 SP02、758 SP02 和 BTP 920 SP05 上的 DDIC 追加。源码
插件 XML 在这两个版本上均已确认。实时正向覆盖包括 750 上的 PROG 以及
758 上的 INCL、FUNC 和 FUGR；其他系列/版本组合尚未确认。
BDEF 扩展在 758 和 BTP SAP_BASIS 920 上经过源码验证；750 版本明确
未确认。BTP 920 还确认了 DDIC 追加、FUGR/类钩子和原生类标识。
它的 PROG/INCL 公共读取类型仍被现有 schema 排除；结构化类源码
访问返回 403，接口报告不支持的上下文。其他版本/系列组合
仍未确认。见 [BTP 确认情况](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-31-extension-test-gaps.md)。
CDS/DDLX 扩展和 BAdI 不在此特性范围内。

CLAS 将所选源码的钩子覆盖与所属类独立的原生 `EXTED_OBJ` 图结合起来。
Main 与局部代码段保持区分。即使钩子/源码响应为空，类也可能有结构性增强。
原生图边保留其方向和 ENHO 类型；仅凭类型无法确定增强技术。该原生提供方已在 758 和 BTP 920 上确认；750 的
不支持响应仍明确保留。钩子的线上格式在两个版本上均已确认。

类源码将渲染后的插件或撰写的 ENHO 正文保留为独立代码块。已确认的
激活源码失败可以使用生成 include 的确切激活修订版（`00000`，与 REPS
所有者和内容 URI 一致）。生成的源码可能省略实现名称；只有该返回源码
实际点名的方法 include 才会被跟随。它仍是一个带标注的表现形式，而不是
推断出的编辑目标。INTF 在已测试的 758 上的 ENV 回退是 `unsupported_context`；750 是不支持的
提供方。二者都不能证明接口扩展不存在。正向的接口覆盖未确认。
通过直接服务密钥/浏览器 OAuth 进行的只读 BTP 920 测试能发现结构化标识，
并返回主钩子示例的八个正文和三条替换边。对所测试的标识，结构化和所选
局部撰写源码返回 403；这些在没有生成回退的情况下保持被拒绝。
INTF 返回不支持的上下文。BTP 主体传播在此仍未确认。

BDEF 使用原生 WUL 候选索引，然后针对基础 BDEF 声明的实体
验证激活的 `extend behavior for` 语句。注释、字符串、普通引用和自环
均被排除。摘要最多检查两个候选；sources 使用共享的剩余额度，
并把验证过的正文标注为 `representation=authored_source`。候选遗漏保持明确。
即便索引被完全检查或为空，也无法证明全局不存在。例如，
`SAPRead(type="BDEF", name="DEMO_RAP_EXTENSIBLE", extensions="sources")` 在 758 上验证了
DEMO_RAP_EXTEND1 和 DEMO_RAP_EVENT_EXT。通用的 RAP/CDS 可用性并不能确认
750 上的行为扩展。冷启动的能力发现还会消耗可选的字节/时间预算。

方法、grep、行窗口和类 include 读取默认返回 none。部分
读取上显式指定模式描述的是其**所属对象/源码**，并不声称扩展正文匹配
基础过滤条件。未激活的基础读取报告 `unsupported_version`，且不会替换为激活的
扩展源码。未带版本的列表标注为 `provider_current`；显式读取激活源码的正文标注为 active。
这些是彼此独立的 SAP 观测结果，不是原子快照。

每个提供方都会报告其检查范围和覆盖情况。`not_advertised` 表示元数据中没有该关系；
`returned` 但没有标识，表示该提供方针对该范围返回了有效的空列表。
两者都不能证明全局不存在。切换适用性仍然未知，包括名称中提及 ON/OFF 的标识。
拒绝、不安全响应、限流和限额都会保留成功的基础部分加上已确认的部分覆盖。
调用方取消仍会向上传播。

| 基础读取后的发现预算 | Summary | Sources |
|---|---:|---:|
| 时间 | CLAS 为 5 秒；其他类型为 2 秒 | 12 秒 |
| 实际 SAP 发送次数，含 CSRF/重试 | 6 | 20 |
| 累计解码响应字节，流式 | 128 KiB | 256 KiB |
| 图/源码展开 | 8 个渲染标识，无嵌套读取 | 20 个节点，深度 5，80 条边 |
| 额外输出 | 2 KiB | 16 KiB |

所有隐藏读取都遵守调用方的客户端规则和 SAPRead 拒绝规则。原生 WUL/EXTED_OBJ 查询也
遵守 `SAPNavigate.relations`、整体 `SAPNavigate` 和 hyperfocused `SAP.navigate` 的拒绝规则。
被禁用的原生提供方仍保留基础部分和独立的类钩子。SAP 授权
失败仍会终止可选阶段。可选读取禁用瞬时重试。图、源码、
请求、字节、截止时间和输出的省略都保持可见，被截断的源码
正文有明确标记。没有源码会被拼接进 editable 基础文本。
这些是同时生效的上限：元数据、回退和 CSRF 发送都可能在遍历达到节点上限前
耗尽请求预算。

DDIC 扫描会屏蔽注释和字面量。嵌套注释语法未确认；嵌套或
未完成的扫描会报告覆盖不完整，而不是断言 include 图为空。

源码插件摘要在有根对象上使用已声明的 HOOK_IMPL 标识列表（若可用）。
该列表覆盖外部/具体实现，并说明未执行嵌套展开。
其他已确认的所选源码使用有界增强元素，不解码正文。
Sources 模式跟随实际 INCLUDE 语句并继承主对象上下文，保留
各个附件、嵌套、替换链和观察到的实现版本。它
把解码后的正文标注为 `representation=rendered_plugin_source`，并与
基础部分分开。750 的程序提供方可能未被声明；只有精确的 750 语法标记加上
已声明的源码才能启用已确认的旧版路由，并在覆盖情况中标注。

例如，在 750 上读取 `SAPRead(type="PROG", name="ENH_NESTED_DEMO", extensions="sources")`，
或在 758 上读取 `SAPRead(type="INCL", name="ENH_PROG_INCL_IMPLICIT_OPT", enhancementContext={type:"PROG",
name:"PROG_ENH_SUBOBJ_CHECK"}, extensions="sources")`。没有上下文时，独立 INCL
报告 `context_required`。函数组 main 为空只是该源码的观测结果；
F01 和其他 include 可能有插件。FUNC 示例是 SAPBC_GLOBAL_FIS 中的 SAPBC_GLOBAL_CANCEL_UPDATE
和 BDS_CONNECTIONS 中的 BDS_CONNECTION_CREATE：发现过程覆盖所选
函数及其实际 include，而非整个函数组。普通的 FUNC 正文会省略注入的代码。

`SAPContext(action="structure", type="TABL", name="...")` 使用同一个专用追加
提供方。它保留 include 树、关键 include 和重复后缀，添加发现
来源信息，并把展开限制在 20 次出现/深度 5，遵循 sources 预算。只有这个
显式工作流在专用提供方不可用/未声明时，才可以回退到经源码验证的 where-used 候选索引。该兼容性回退最多检查 12 个候选
并报告基于索引的覆盖情况；它绝不会在认证、限流、不安全响应或预算
失败后运行。自动摘要从不使用 where-used。源码展开停止时，已知子项仍标注为已截断。

