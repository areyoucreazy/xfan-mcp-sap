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
| `format` | string | 否 | 输出格式：`"text"`（默认）、`"structured"` 或 `"editable"`（最新源码 + SHA-256，用于受保护的写入；见[源码前置条件](#源码前置条件)）。对 `action="diff"`，structured 返回机器可读的 diff 信封；对普通读取，structured 支持 CLAS 元数据和 DEVC 包列表（见下文）。 |
| `include` | string | 否 | 对 CLAS：`main`、`testclasses`、`definitions`、`implementations`、`macros`。与 `method=` 一起使用时，显式 include 会先选中该确切源码段（包括 `main`），然后再提取方法。对 DDLS：`elements`（提取 CDS 视图元素）。对 TEXT_ELEMENTS：`symbols`、`selections` 或 `headings` —— 文本池的一个部分；省略则返回整个 PROG/FUGR 文本池或 CLAS 符号。 |
| `method` | string | 否 | 对 CLAS：要读取的方法名（例如 `get_name`）、带限定符的局部类方法（例如 `lhc_travel~accept`），或 `*` 表示列出方法。未指定 `include=` 时，`lhc_*`/`lcl_*` 自动读取 `implementations`，`ltc_*` 读取 `testclasses`，其他名称读取 MAIN。 |
| `methodView` | string | 否 | `"signature"`：返回由全局 CLAS MAIN 源码拥有的一个方法声明，含参数子句和异常子句。需要不带限定的 `method` 名；不要用于现有的方法体读取。不支持 `method="*"`、局部方法、接口限定或继承的签名；仅支持省略/`main` include 以及纯文本格式。与 grep、行区间、diff 和 editable 读取不兼容。 |
| `grep` | string | 否 | 大小写不敏感的正则表达式；只返回匹配的源码行（外加 3 行上下文，并带行号）而不是整个对象 —— 对含源码的类型（`PROG, CLAS, INTF, FUNC, FUGR, INCL, DDLS, DCLS, BDEF, SRVD, SRVB, SKTD/KTD, DDLX, TABL, VIEW, TYPE`）做节省 token 的搜索。对 CLAS，匹配项会标注所属类/方法；可与 `include=` 结合以限定某个代码段，但不能与 `method=` 结合。对 FUGR，`grep` 隐含 `expand_includes`，并分别搜索每个 include：匹配项按 `=== <include> ===` 分组，行号按该 include 内部计数。对 PROG 和 INCL，除非 `expand_includes=true`，否则 `grep` 搜索对象本身；此时响应会列出展开后还将搜索的 include。当模式不是有效正则时，回退为字面搜索。 |
| `extensions` | string | 否 | `none`、`summary` 或 `sources`。对 TABL、PROG、INCL、FUNC、FUGR、CLAS、INTF 和 BDEF 的完整源码读取默认返回有界摘要；部分读取默认返回 none。Sources 会附加独立标注的扩展体和有界图。接口覆盖有限。见[扩展发现](#扩展发现)。 |
| `enhancementContext` | object | 否 | 仅独立 INCL：`{type: "PROG"\|"FUGR"\|"CLAS", name: "..."}` 标识所属主对象。独立 include 插件发现必需；实际的子 include 继承其根上下文。 |
| `lineStart` | integer | 否 | 起始源码行（1-based，含）；需要 `lineEnd`。支持 PROG、CLAS、INTF、FUNC、INCL、DDLS、DCLS、BDEF、SRVD、DDLX、TABL 和 TYPE。CLAS 的 `include` 选择一个源码段。仅纯文本：不要与 grep、method、diff、结构化/editable 输出、签名或元素提取组合使用。草稿/版本提示会出现在带号源码之前。 |
| `lineEnd` | integer | 否 | 结束源码行（含）；需要 `lineStart`。会被截断到源码末尾；起始行超出源码则为错误。 |
| `expand_includes` | boolean | 否 | 对 PROG、INCL 和 FUGR，在一次有界调用中递归遍历 INCLUDE 语句。可与 `grep` 结合以搜索展开后的源码。对 FUGR，`grep` 隐含展开。见[程序 include 展开](#程序-include-展开)和[函数组源码搜索](#函数组源码搜索)。 |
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
| `version` | string | 否 | 对象版本：`active`、`inactive` 或 `auto`。含源码的类型默认 `active`，但 SMBC 和[服务端驱动对象](#服务端驱动对象写入)除外，在那里省略/`auto` 使用 SAP 的开发者视图（TABL/DTI 明确优先使用待处理源码），而显式的 `active`/`inactive` 必须由元数据确认。[TABL/DTT 设置](#技术表设置)同样优先待处理状态并校验显式版本。ENHO 使用开发者视图并拒绝显式版本选择。对 DTEL/ENQU 元数据，省略和 `auto` 使用 SAP 的开发者视图；显式的 `active` 或 `inactive` 会传给 SAP。见下文[激活与未激活源码](#激活与未激活源码)。 |
| `force_refresh` | boolean | 否 | 对源码读取：读取前同时绕过缓存的源码和未激活列表缓存。当你知道对象在 ARC-1 之外发生了条件 GET 无法捕获的更改时使用。 |
| `includeSignature` | boolean | 否 | 仅用于 `FUNC`。为 `true` 时，响应为 JSON `{source, signature: {importing[], exporting[], changing[], tables[], exceptions[], raising[]}, processingType?, updateTaskKind?}` —— 每个参数都解析为 `{kind, name, type, description?, byValue?, default?, optional?}`；`processingType` 报告 `normal`/`rfc`/`update`（这是一次元数据读取，因此如果该 GET 失败，可能改为附加 `propertiesError`）。默认 `false`（返回纯源码正文）。往返流程见 [SAPWrite 的 FUNC 说明](#sapwrite-用于-func带结构化参数的-create-update)。 |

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
| `SMBC` | 业务配置维护对象：原生 JSON，在 758/816 和 BTP 上可用。接受 `SMBC/TYP`。省略/`auto` 使用 SAP 的开发者视图；显式版本会被校验。支持传输 `check` 和 `history`。关于创建、更新和删除，见[服务端驱动对象写入](#服务端驱动对象写入)。 |
| `SOD1` | 受发现机制控制的 API 包读取，包括在 BTP ABAP Environment 上。返回 `{name, description, package, abbreviation, alias, namespace, type, isScopeDependent, tags, urls, assignments}`。`assignments` 数组列出指向该包的 API 包分配（SOD2）。关于本地部署写入，见 [API 包写入](#api-包写入sod1sod2)。 |
| `SOD2` | 受发现机制控制的 API 包分配读取，包括在 BTP ABAP Environment 上。不带 `include` 时返回元数据 JSON（API 对象、API 种类、已填写的 API 详情、标签）。`include="ord"` 返回 ORD 文档。`include="specs"` 按内容类型（`openapi`、`edmx`、`wsdl`、`asyncapi`、`sqlapi`、`rfc`）列出可用的资源定义。`include="<kind>"` 返回该文档。纯元素内容中的长 XML 行会在完整标签之间断行。混合内容保持在一起。JSON 在 token 之间断行。超过 100,000 字符时使用 `grep` 或 `lineStart`/`lineEnd`。每次读取对 SAP 解压后的包装内容允许最多 8 MiB。这就是 Eclipse 中的 "ORD Document" 和 "Resource Definition" 按钮。 |
| `SKTD` / `KTD` | 附加在 ABAP 对象上的知识传递文档。返回从 ADT XML 信封中解码的 Markdown，在需要路由时每个已记录节点一个 `## <node id>` 段落（BDEF 实体、savers、actions、functions 等）。以节点命名的标题 —— 其 id，或索引打印出的节点名 —— 是保留的路由语法；存储正文中发生冲突的标题会以一个前导 `\` 可逆地显示。在保留的 HTML 注释标记之后，响应列出已填充的逐节点短文本，以及每个可写节点的紧凑索引（ EVERY 节点），每项都按可解析回它的拼写给出（名称，或只有 id 能解析时用完整 id），空的列在 `empty (n):` 行上。在标记之上添加一个 `## <name>` 段落即可记录一个；使用 `shortTexts` 更新其短文本。多节点编辑请从完整的 `SAPRead` 结果开始；当 `## <object name>` 可能是可见的根标题时会被拒绝（该标题请用 `# <object name>`）。`SAPWrite` 会忽略标记及其下方的内容；可写 Markdown 仍遵循请求的 active/inactive 版本语义。已记录的非可写段落可以原样透传，而对其发起的编辑仍会被拒绝。`KTD` 是友好的别名；`SKTD` 仍是规范的 SAP 对象类型。 |
| `TABL` | DDIC TABL —— 同时涵盖透明表（T000 风格）和 DDIC 结构（BAPIRET2 风格）。返回类 CDS 源码。ARC-1 自动解析 URL：先尝试 `/sap/bc/adt/ddic/tables/{name}`，在 404 时回退到 `/sap/bc/adt/ddic/structures/{name}`。在已测试的 750 上，结构回退返回的 `define type` 不带表类别或交付类别；它是字段/类型源码，不是完整的表定义。没有单独的 `STRU` 类型 —— `TABL` 是二者的规范短类型，与 TADIR 的 `R3TR TABL` 和 abapGit 约定一致。 |
| `TABL/DTT` | 透明表的技术设置；`name` 是表名。返回工作状态、可编辑的 `source`，以及原生的存储/装载单元字段。见[技术表设置](#技术表设置)。 |
| `TTYP` | DDIC 表类型（本地部署以及已发现的 BTP）。返回 `name`、`description`、`package`、`rowType`、`rowTypeKind`、`rowTypeLength`、`rowTypeDecimals`、`accessType`、`keyKind`、`keyDefinition`、`keyAlias`、有序的 `keyComponents`、`secondaryKeysAllowed` 和 `secondaryKeys`。每个二级键包含 `name`、`access`、`definition`、有序的 `components`，以及在 SAP 中维护时的 `description`。`secondaryKeysAllowed` 报告 SAP 关于类型通用性的 Further Secondary Keys 设置。为 `notSpecified` 时，由主键决定该类型在二级键方面是否通用。`plainStandardTable` 描述访问方式、键和初始行数是否与[表类型更新](#表类型更新)所用的标准定义一致。 |
| `ENQU` | DDIC 锁对象（本地部署和 BTP；接受 `ENQU/DL`）。返回 `{name, description, package, version, allowRFC, primaryTable, secondaryTables, lockParameters, lockModules}` —— 表带有 `{tableName, lockMode}`，参数带有 `{parameterName, tableName, fieldName, parameterWanted}`，`lockModules` 列出生成的 `ENQUEUE_`/`DEQUEUE_` 函数模块。省略 `version` 返回 SAP 的开发者视图。通过 `SAPWrite(type="ENQU")` 写入 —— 见[锁对象写入](#锁对象写入enqu)。 |
| `VIEW` | DDIC 视图 |
| `DOMA` | 域元数据（结构化 JSON：数据类型、长度、固定值、值表） |
| `DTEL` | 数据元素元数据（结构化 JSON：类型、标签及其保留长度、搜索帮助及其参数、SET/GET 参数、变更文档和 bidi 标志，以及 `deactivateInputHistory`）。省略 `version` 和 `auto` 返回 SAP 的开发者视图，以便待处理草稿保持可见；显式的 `active` 或 `inactive` 传给 SAP。 |
| `SHLP` | 本地部署的搜索帮助接口元数据（接受 `SHLP/DH`）：仅激活状态、部分覆盖、说明、可选的包和带类型/导入导出标志的参数。选择方法/退出页眉、集合分配、位置/默认值和追加明确缺失。SAP 返回无名称的响应是错误，不是空定义。省略 format/version 或使用 `text`/`active`；inactive/auto 和源码选项会被拒绝。 |
| `AUTH` | 授权字段元数据（结构化 JSON：角色名、检查表、域、转换例程、组织层级信息） |
| `FEATURE_TOGGLE` | 特性开关状态（结构化 JSON：来自 SAP 开关框架的每系统开关状态）。在审计 Plan B 中由 `FTG2` 改名而来（docs/research/abap-types/types/ftg2.md）—— `FTG2` 仍是废弃别名，会输出 stderr 警告；请使用 `FEATURE_TOGGLE`。 |
| `ENHO` | 增强元数据；BAdI 实现类或钩子位置以及 ABAP 源码。见[增强读取](#增强读取)。 |
| `ENHS` | 激活的 BAdI 增强点及其定义（`ENHS/XSB`）。在具有 ADT 增强点服务的系统上，以结构化元数据返回每个定义的接口和过滤器。见[增强读取](#增强读取)。 |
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
| `TEXT_ELEMENTS` | `PROG`、`CLAS` 或 `FUGR` 的文本元素，用 `objectType` 选择；见[文本元素](#文本元素)。 |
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

### 原生事务定义

使用 `SAPRead(type="TRAN", name="<TRAN_CODE>", include="transaction_definition")`，且只传这三个
参数。结果给出原生名称、`TRAN/T` 类型、提供的说明、包
以及确认过的 `active` 版本。`source` 字段包含 SAP 原始 JSON 的文本形式。ARC-1 会检查
格式版本 `"1"` 信封和事务类型。实测样本是 BTP ABAP 2611（SAP_BASIS 921 SP03）上的一个对话框事务。

ARC-1 会在调用方的 ADT 发现中检查 `/sap/bc/adt/aps/iam/tran` 处的 `trant` 类别。
它读取 blues v2 元数据，并确认该对象声明了其 `/source/main` JSON 链接，然后才
读取定义。发现中省略该类别的系统会返回能力不可用
错误。只有当元数据确认激活版本时，读取器才接受 SAP 的默认视图。

在本地部署上，省略 `include` 或传入 `include="source"` 会返回经典的 VIT 元数据，
并保留现有的可选程序查找。在 BTP 上，必须使用显式的原生选择器。

### 函数组源码搜索

`SAPRead(type="FUGR", name="ZUTILS", grep="ENQUEUE_|AUTHORITY-CHECK")` 读取函数组
及其嵌套 include，然后返回带上下文的匹配行。不带 `grep` 的 `expand_includes=true`
会显示展开后的源码。两者都使用以函数池为根的[共享遍历器](#程序-include-展开)，
例如 `SAPLZUTILS`。客户 include 排在前面。客户
函数池会在末尾的 `[include expansion]` 备注中列出 SAP include，例如 `LSVIMTDT`。
每个 include 标题会指明其父对象和 INCLUDE 语句所在的行。Grep 匹配行
在匹配的源码内部编号，跨源码最多显示 100 行。

共享限制同样适用，包括源码读取 20 秒、展开文本 40,000 个源码字符。
部分搜索可能省略函数模块正文。读取已知函数模块请用
`SAPRead(type="FUNC", group="ZUTILS", name="Z_UTIL", grep="...")`。在本地部署上你还可以
直接读取 include：`SAPRead(type="INCL", name="LZUTILSU01", grep="...")`。
函数组的有效版本适用于每个源码。如果 `SAP_DENY_ACTIONS` 拒绝
`SAPRead.INCL`，则显式展开和 FUGR `grep` 在读取源码之前就会被拒绝。
普通的 FUGR 元数据读取仍然可用。

BTP 工具 schema 接受 FUGR `grep`。显式的 `expand_includes` 和独立 `INCL`
读取是本地部署的选项。嵌套 FUGR 源码获取已在本地部署上验证。

### 程序 include 展开

`SAPRead(type="PROG", name="ZREPORT", expand_includes=true)` 读取一个报表及其 INCLUDE
语句所命名的每个 include，递归进行，每个都置于一个指明来源和包含它的行号的
标题之下，例如 `=== zreport_f01 (ZREPORT line 12) ===`；`type="INCL"` 从
include 出发做同样的事。客户 include 先读，也包括在 SAP include 内部找到的；
在客户 include 和其他 include 内部，读取按找到 include 的顺序进行广度优先，因此
每次调用的顺序都相同。ARC-1 用 abaplint 解析器查找 INCLUDE
语句：链式（`INCLUDE: a, b.`）、`IF FOUND`、注释和
字面量都能处理，而 `INCLUDE TYPE`/`INCLUDE STRUCTURE` 属于类型 include，不予跟随。
带 `grep` 时，每个源码各自搜索，与函数组一样；不带
`expand_includes` 时，PROG 或 INCL 的 `grep` 只搜索对象本身，并列出展开本会读取但
它没有搜索的 include。

客户 include（`Z*`、`Y*`、`MZ*`、`SAPMZ*` 等）总是会读取。SAP include 只在 SAP 程序下读取
（读取 `SAPMV45A` 会读取其 SAP include，而一个 `Z` 报表只会列出
`LSVIMTDT` 而不读取它），`/NAMESPACE/` 的 include 只在同命名空间
的程序下读取，而 `<...>` 系统 include（`<ICON>`、`<LIST>` 等）从不读取。客户代码
仅按名称识别（`Z`/`Y` 及上述形式；客户命名空间无法仅凭名称
与 SAP 或合作伙伴的区分开）。因此，SAP 命名 include 中的客户代码，比如
`MV45AFZZ` 这样的用户出口或被修改过的 SAP include，都算作 SAP 代码：在 `Z`
程序下不会被读取，而在 SAP 程序下会与 SAP include 一起读取，位于客户 include 之后。
客户在 `Z` 程序下的自有命名空间会被列出，但不会被读取。增强实现不是
INCLUDE 语句，不属于展开范围。

读取在五层 include、80 个源码（包含程序本身，缺失的 `IF FOUND`
include 也计入上限）以及读取程序及其 include 的 20 秒处停止。
文本输出有 40,000 个源码字符的预算。Grep 会搜索使总数达到
4,000,000 字符或更多的整个源码块，然后不再获取更多 include。它返回
带上下文的匹配项。源码读取首先进行的未激活对象查找
（用于检测草稿）不计入这 20 秒。40,000 字符这个上限让响应在 MCP 客户端中保持内联：
注释密集的 SAP 代码每个 token 远低于四个字符，而一个结果上限为 25,000 token 的客户端会拒绝
`SAPMV45A` 的 81,000 字符展开，并把一个 62 KB 的展开保存到文件。
为适配文本预算而缩短的块以
`[... lines N-M not shown (character limit)]` 结尾。如果只有末尾空行导致块超预算，
ARC-1 会完整显示该块而不加缩短标记，并跳过后续的
include 读取。

末尾的 `=== [include expansion] ===` 备注会列出每个未完整显示的 include，
连同其 INCLUDE 语句所在的行，客户代码优先：因上限而未读的 include、
无法读取的 include（带 HTTP 状态）、不存在的 `INCLUDE ... IF FOUND` include、
循环，然后是其他命名空间的 include、SAP include 和系统 include。用
`SAPRead(type="INCL", name="...")` 读取其中任何一个，对被缩短的块用
`lineStart`/`lineEnd` 读取其余部分。每个 include 都遵循程序的版本规则：
`version="active"`（默认）把所有源码读为激活状态；`auto` 在你的未激活对象列表
列出某个源码时读取你未激活的草稿，否则读取激活源码；
`inactive` 向 SAP 请求每个源码的未激活版本，若不存在则取激活源码。
从你的草稿中读出的块在其标题中标记为 `(inactive draft)`。在
`SAP_DENY_ACTIONS` 拒绝 `SAPRead.INCL` 的地方，展开会被拒绝。

### 增强读取

`SAPRead(type="ENHS", name="/NS/ES_SPOT")` 返回激活的 BAdI 增强点、其
包以及 `badiDefinitions`。每个定义包含自己的接口、可用的使用字段
和过滤器声明。过滤器带有其原生类型代码和可用的检查元数据，
包括 SAP 提供时对应的被检查仓库对象。引用包含名称以及
可用的类型和 ADT URI。省略 `version`、`active` 和 `auto` 都选择激活的增强点。
显式的 `inactive`、源码 diff 和可编辑源码都不支持。ADT 增强点服务已在
SAP_BASIS 758 SP02、816 SP01 和 BTP ABAP 2611（921 SP03）上验证。SAPWrite 和 SAPActivate
不接受增强点。接口关系请在 Relation Explorer 可用时使用 `SAPNavigate(action="relations")`。

`SAPRead(type="ENHO", name="...")` 在本地部署系统上读取 BAdI 元数据和源码插件。
钩子实现还会返回 `source`、`enhancedObject`
和 `hookImplementations`（位置、程序/方法名、覆盖标志和
导航链接）。源码读取失败返回错误，而不是成功的部分元数据。

在 SAP 758 上，ARC-1 在读取元数据前通过仓库搜索解析确切的子类型；
这既需要搜索权限也需要读权限，BAdI 也不例外。SAP 仅以 `ENHO/XH` 列出的增强
（例如类增强）直接使用其激活的生成 include，因为即便是元数据探测
也可能倾倒内容。如果 release 未知，ARC-1 会尝试以调用方身份检测它；如果 SAP 仍报告没有，
`ENHO/XH` 读取会停止并给出重试/配置指引。这同样影响 7.50 上的 BAdI，SAP 将其列为
`ENHO/XH`。其他已知 release 保持 BAdI 优先的路由。
在这些路由上，已确认的"源码不可用"失败可以使用实现的生成
include（名称用 `=` 填充到 30 个字符再加 `E`）。普通的服务器错误、授权、
限流和网络失败都不允许该回退。ARC-1 要求
恰好一个激活修订版（`00000`），其 REPS/include 标识匹配且内容 URI 为规范形式；
缺失激活条目时绝不选择历史版本或未激活版本。源码返回时带有
`enhancementInclude` 来源标记和一个 `note`；技术、说明、包、增强对象和
钩子位置仍然不可用。该回退省略 `switchSupported`。
`SAPRead(type="INCL")` 在生成
include 的直接读取不可用时适用同样的检查，为源码加上来源前缀并保留草稿警告。
显式的未激活 include 读取不从修订版提供。两条路由除所请求的读取动作外，
都遵守 INCL、VERSIONS 和 VERSION_SOURCE 的拒绝规则。
有些其他增强实现仍会在 SAP 内部失败；当错误指向不可用的 ADT 路由时，请使用 SE80/SE19 或 Eclipse 的 SAP GUI
集成。只有 BAdI 实现
是可写的（[BAdI 实现写入](#badi-实现写入enho)）；不支持 ENHO 源码过滤
（`grep`、方法或行选择）。

原生 ENHO 读取使用 SAP 无版本的开发者视图：省略 `version` 或使用 `auto`。
修订版回退仅针对激活状态，且不检查待处理的 ENHO 草稿。
显式的 `active`/`inactive` 选择会被拒绝，因为其行为未针对
这些资源验证。元数据和源码是分开的两次读取，不是原子快照。

### 激活与未激活源码

对于普通 ABAP/CDS 源码读取，`version` 在激活源码和
调用方的未激活草稿之间做选择。[ENHO](#增强读取)和
[技术表设置](#技术表设置)有各自的规则；SMBC 和
服务端驱动类型遵循下方的开发者视图规则。

| `version` | 行为 |
|-----------|-----------|
| `active`（默认） | 读取最后激活的源码。如果用户有未激活的草稿（在 Eclipse/SE80 中创建，尚未激活），响应会带一行前缀提示标记该草稿，让 LLM 知道存在差异，并在适当时可以用 `version='inactive'` 重新读取。 |
| `inactive` | 直接读取用户的草稿。如果不存在草稿，SAP 会回退到激活源码，响应会带此前缀：*"No inactive draft exists for this object on the server. Returning the active version."* |
| `auto` | 通过缓存的未激活对象列表在客户端侧解析：存在草稿则返回草稿，否则返回激活版本。不加警告前缀（调用方明确选择了"给我看我的视图"）。 |

当 `version` 省略或为 `auto` 时，SMBC 和服务端驱动类型（如 DRTY、DESD、DTDC 和 UIAD）保持其开发者视图：
SAP 在有草稿时选择草稿，否则选择激活版本。它们绕过
源码和未激活列表缓存。显式的 `active`/`inactive` 会同时发送给元数据和源码；
如果元数据报告了另一个版本或没有版本，ARC-1 返回错误且不返回源码。这
包括以激活方式请求仅未激活的新对象，以及以未激活方式请求仅激活的对象。
在已验证的 816 系统上 UIAD 的保存立即激活，因此请使用 `active` 或 `auto`。
版本查询错误会向上传播；ARC-1 不会改用其他版本重试。这两次读取不是
针对并发激活的原子快照。

当 `version` 省略或设为 `auto` 时，DTEL/ENQU 元数据使用 SAP 无版本的开发者视图，因此
`SAPWrite` 之后的普通读取会返回待处理草稿。传入 `active` 请求最后激活的元数据，
或传入 `inactive` 显式请求草稿；没有草稿时 SAP 可能返回激活元数据。

```
SAPRead(type="CLAS", name="ZCL_ORDER")                          — active source (default)
SAPRead(type="CLAS", name="ZCL_ORDER", version="inactive")       — your draft
SAPRead(type="CLAS", name="ZCL_ORDER", version="auto")           — draft if it exists, else active
```

### 缓存行为

对于支持缓存的源码读取，ARC-1 使用 SAP 发出的 `ETag`；`format="editable"` 会绕过该缓存。下次读取时，ARC-1 发送 `If-None-Match`，由服务端自身确认内容是否最新：

- **`304 Not Modified`** → 缓存正文仍然权威；响应带 `[cached:revalidated]` 前缀；SRVB JSON 则带有 `"cached": "revalidated"` 字段。
- **`200 OK` 且带新正文和 ETag** → 缓存被替换；响应无前缀。
- **`404` / `410`** → 缓存条目失效，错误向上传播。

外部写入（Eclipse 激活、gCTS 拉取、abapGit 导入）通常会在下一次条件 GET 时被发现。在未启用主体传播的实例上，激活后最长 120 秒内，捕获到的草稿可能作为激活版本提供，而没有重新校验。在 `SAP_PP_ENABLED=true`（包括混合的 PP/API key 实例）下，激活则会触发失效；见[缓存安全](caching.md#安全)。要强制获取最新内容并为一次读取绕过缓存，请传入 `force_refresh: true`。

完整的缓存架构（按版本的缓存键、条件 GET、纯解析记忆化、未激活列表会话缓存、写入失效）记录在[缓存系统](caching.md)中。

---

## SAPSearch

按名称模式、精确的对象目录名称或 ABAP 源码文本搜索 ABAP 对象。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `query` | string | 否 | 搜索模式（例如 `ZCL_ORDER*`、`Z*TEST*`）、源码文本，或用于 `tadir_lookup` 的逗号/空白分隔的名称列表 |
| `maxResults` | number | 否 | 最大结果数（默认 100） |
| `searchType` | string | 否 | `object`（默认，名称搜索）、`tadir_lookup`（跨包精确对象查找）或 `source_code`（在 ABAP 源码中做文本搜索） |
| `names` | array | 否 | 用于 `tadir_lookup`：要跨包解析的精确对象名称 |
| `objectTypes` | array | 否 | 用于 `tadir_lookup`：可选的 ADT/TADIR 类型过滤器，例如 `TABL`、`DDLS`、`BDEF`、`SRVB`、`CLAS/OC` |
| `objectType` | string | 否 | 用于普通/对象搜索：SAP 会在 `maxResults` 之前应用该 ADT 类型过滤器；斜杠子类型如 `CLAS/OC` 保持完整。较旧的 release（在 7.50 上验证）可能忽略子类型部分。用于 `source_code`：按对象类型过滤。用于 `tadir_lookup`：单一类型过滤器 |
| `source` | string | 否 | 仅用于 `tadir_lookup`：`adt`（默认）、`db` 或 `both`。`db`/`both` 需要 `sql` 作用域和 `SAP_ALLOW_FREE_SQL=true`。见下文的 [TADIR 查找 `source` 模式](#tadir-查找-source-模式)。 |
| `packageName` | string | 否 | 用于 `source_code` 搜索：按包过滤 |

**返回：** 每条匹配的对象类型、名称、包和说明。只有当 ADT 对象 URI 确认了身份时，才会从名称中去掉诸如 ` (Class)` 的旧版类型标签。`tadir_lookup` 按请求的名称对精确匹配分组，并包含一个 `missing` 列表。源码搜索还会返回行号和代码片段。当 `source='both'` 揭示 ADT 视图与 DB 视图分歧时，响应会追加一个 `splitBrain: [name, ...]` 数组和一个 `warnings: [...]` 数组，解释每个分歧的名称。

源码搜索支持是按 SAP 目标学习的。已确认禁用的后端会返回对象搜索指引；用户授权失败不会为其他用户禁用它。Basis 启用源码搜索后，运行 `SAPManage(action="probe")` 或重启 ARC-1。

**示例：**
```
SAPSearch(query="ZCL_ORDER*")
SAPSearch(query="Z*INVOICE*", maxResults=20)
SAPSearch(searchType="tadir_lookup", names=["ZDM_PROJECT_D","ZR_DM_PROJECT"], objectTypes=["TABL","BDEF"])
SAPSearch(searchType="tadir_lookup", query="ZDM_PROJECT_D ZUI_DM_PROJECTS_O4")
SAPSearch(searchType="tadir_lookup", names=["ZR_OLD_VIEW"], source="both")   // detect TADIR ghosts after a failed delete
SAPSearch(query="SY-SUBRC", searchType="source_code")
SAPSearch(query="SELECT * FROM mara", searchType="source_code", objectType="CLAS", packageName="ZDEV")
```

**变音符号处理：** 包含非 ASCII 字符（ä、ö、ü、ß）的对象名称查询会自动音译为 ASCII 等价形式（AE、OE、UE、SS）。SAP 对象名称只允许 ASCII。源码搜索保留非 ASCII 字符。

**字段名：** 如果要搜索字段/列名（例如 MATNR、BUKRS），请改用 SAPQuery 查询 DD03L —— SAPSearch 只搜索对象名称。

**TADIR 查找：** 对于需要知道对象是否在任何地方存在（无论在哪个包）的重置/创建前置检查，请使用 `searchType="tadir_lookup"`。默认的 `source='adt'` 使用 ADT 仓库快速搜索，它避免了冗长的 `IN (...)` 解析器限制，并且在只读/只搜索配置下也能工作。该端点有意过滤掉无法解析为有效 workbench 资源的 TADIR 行，因此孤儿/幽灵条目（由中止的创建/删除循环留下）对默认路径不可见 —— 见下文的 source 模式章节。

对于对象搜索和 ADT 查找，`INCL` 同时包含独立 include（`PROG/I`）和函数组
include（`FUGR/I`）；显式子类型只保留该种类型。`INCL` 和 `FUGR/I` 最多搜索
1000 个未过滤的候选，因为 SAP 的类型过滤器可能漏掉函数组 include。宽泛的
对象搜索在达到该上限时会给出警告；必要时请收窄模式。`PROG/I` 保留 SAP 的
独立 include 过滤器；宽泛扫描独立 include 时优先用它。这不改变基于 SQL 的 `db` 查找。

### TADIR 查找 source 模式

| `source` | 底层调用 | 所需作用域 | 何时使用 |
|----------|-----------------|----------------|-------------|
| `adt`（默认） | `GET /sap/bc/adt/repository/informationsystem/search?operation=quickSearch&query=...`（每个名称一次） | `read` | 默认；仅限可由 workbench 解析的对象。按设计会跳过 TADIR 幽灵行。 |
| `db` | `POST /sap/bc/adt/datapreview/freestyle`，内容为 `SELECT pgmid, object, obj_name, devclass FROM tadir WHERE obj_name IN (…)` | `sql`（服务端：`SAP_ALLOW_FREE_SQL=true`） | 任意数量的名称只需一次往返 —— 对大列表快得多，而且能暴露 ADT 路径隐藏的孤儿 TADIR 行。 |
| `both` | 并行 `adt` + `db` 调用；按 `(base type, name)` 合并并去重 | `sql` | 显式的分裂脑检测。当两个来源不一致时（例如中止的创建/删除留下的 TADIR 幽灵）返回 `splitBrain: [name, ...]` 和一个 `warnings` 数组。 |

结果集中每条匹配都带有 `_origin: 'adt' | 'db'` 字段，调用方可以按来源着色或过滤行。`'db'` 路径还覆盖 ADT 信息系统不返回的旧版 SEGW 类型（`IWSV`/`IWMO`/`IWPR`）；对于无法通过单一 ADT 基础 URL 寻址的类型（例如函数模块，它们需要父函数组），URL 留空。

**源码搜索可用性：** 并非所有 SAP 系统都可用。需要启用 SICF 服务。若不可用，会回退并给出错误，建议改用 SAPQuery。

---

## SAPWrite

对于本地文件，请使用 [Codex 文件工作流](codex-file-source.md)，通过现有连接发送源码，
无需模型转录。

HTTP JSON 请求默认为 100 KiB。对于大源码写入，管理员可以设置 `ARC1_MAX_HTTP_REQUEST_BYTES`（最大 16 MiB）；见[请求限制](configuration-reference.md#http-请求正文)。压缩的 JSON/form 请求会收到 HTTP 415；请发送未压缩的。HTTP 413 表示字节上限；HTTP 503 表示共享输入预算已满，请客户端重试。更小的批次和方法/代码段编辑都能降低载荷和内存占用。数据预览的响应限制是独立的；stdio 不使用此解析器。

创建或更新 ABAP 源码。自动处理锁定/修改/解锁。

文本源码更新要求替换内容非空白。省略/空白的源码，以及被 SAPGUI 注释剥离
后归为空内容的 FUNC 输入，都会在加锁或写入之前被拒绝。仅签名的 FUNC
更新会在锁内读取现有正文；元数据更新和显式的文本符号清除
各自保持独立的行为。

> **NetWeaver < 7.51：** 旧版 release 不遵守基于 HTTP 的 ADT 写入所需的有状态会话，
> 因此在 SAP 系统上安装 `abapfs_extensions`
> 增强之前，写入会以 `423 invalid lock handle` 失败。这*不是* SAP Note 2727890（那是另一个
> 范围很窄的缺陷）。见 [SAP 试用环境设置 → 写入以 423 失败](sap-trial-setup.md)（423 故障排查章节）。S/4HANA（≥ 7.51）不受影响。

在 SAP_BASIS 7.50 上，当 ARC-1 为写入或激活检查新建的
`PROG` 的包时，较早的 404 可能残留。如果 SAP 仓库搜索找到了该程序，ARC-1 可以
从未激活元数据验证其包。如果查询无法验证包，
该操作会停止。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `create`、`update`、`delete`、`edit_method`、`edit_unit`、`add_unit`、`edit_content`（本地部署）、`edit_class_definition`、`add_method`、`edit_method_signature`、`delete_method`、`change_method_visibility`、`batch_create`、`scaffold_rap_handlers`、`generate_behavior_implementation`、`edit_text_symbols` 或 `generate`（见 [RAP 服务生成器](#rap-服务生成器)）。`edit_unit` 替换 PROG/INCL 中的一个 FORM 或 MODULE；`add_unit` 插入一个新的；见[过程单元手术](#过程单元手术)。类代码段手术动作（`edit_class_definition`、`add_method`、`edit_method_signature`、`delete_method`、`change_method_visibility`）是对全局类的节省 token 的编辑，无需重发 `/source/main`。见下方的[类代码段手术](#类段手术)。`edit_text_symbols` 写入 CLAS/PROG/FUGR 文本池的一部分 —— 见[文本元素](#文本元素)。 |
| `type` | string | 否 | `PROG`、`CLAS`、`INTF`、`FUNC`、`FUGR`、`INCL`、`DDLS`、`DCLS`、`DDLX`、`BDEF`、`SRVD`、`SRVB`、`SKTD`/`KTD`、`TABL`、`TTYP`、`TABL/DT`、`TABL/DS`、`TABL/DTT`（仅更新）、`DOMA`、`DTEL`、`ENQU`、`ENHO`（BAdI 实现）、`SOD1`/`SOD2`（API 包和分配，本地部署）、`MSAG`（用于单对象动作；可用性会根据 BTP 与本地部署调整），以及服务端驱动对象 `DESD`/`EVTB`/`DTSC`/`CSNM`/`EVTO`/`COTA`/`DSFD`/`DTDC`/`UIAD`/`UIST`/`DRTY`/`APLO`/`SAJC`/`SAJT`/`RONT`/`NONT`/`TABL/DTI`/`SMBC`/`UIPG`（见[服务端驱动对象写入](#服务端驱动对象写入)）。斜杠/大小写别名会自动规范化（例如 `CLAS/OC` 或 `clas` → `CLAS`；`KTD` → `SKTD`）。 |
| `group` | string | 否 | 用于 `FUNC`：父函数组名称。**FUNC 创建时必填**（FUGR 必须已存在 —— 先用 `SAPWrite type=FUGR` 创建）。FUNC 更新/删除时若省略则通过搜索自动解析。对 `INCL`：寻址该函数组内的结构化 include；`create`、`update`、`delete`、`edit_unit`、`add_unit` 和 `edit_content` 支持。编辑和激活时，当 SAP 返回唯一无歧义的结构化 include 匹配，ARC-1 会找到所属函数组。其他类型忽略此参数。 |
| `rowType` | string | 否 | `TTYP` 创建/更新：行类型 —— 内置 ABAP 类型（`STRING`、`I` 等）或诸如 `BAPIRET2` 的 DDIC 类型名。创建时必填。不带它的更新会在 ARC-1 能做到时保留已存储的行类型；见[表类型更新](#表类型更新)。 |
| `rowTypeKind` | string | 否 | 仅 `TTYP`：`builtin` 或 `structure`。省略时 ARC-1 从 `rowType` 推断；当 SAP 知道某个 ARC-1 未枚举的内置类型时请显式传入。行类型未变时，更新保留已存储的种类。 |
| `rowTypeLength` | integer | 否 | `TTYP` 创建/更新：内置行长度和小数位，包括批量条目。对 `CHAR`/`DEC` 等 DDIC 内置类型使用 `rowTypeKind="builtin"`。每项接受 0–999999；SAP 可能在保存时接受某个值，却在激活时拒绝或规范化它；请查看激活警告并回读激活的定义。仅当行名称和种类都不变时，省略的更新字段才保留其已存储值。字典行维度由 SAP 解析，无法在此设置。`length`/`decimals` 仍是 DOMA/DTEL 字段。 |
| `rowTypeDecimals` | integer | 否 | `TTYP` 内置小数位；校验和更新语义与 `rowTypeLength` 相同。显式的零会清除标度。 |
| `processingType` | string | 否 | 仅本地部署的 `FUNC` 创建：`normal`、`rfc`（远程启用）或 `update`。省略它以保持旧版的 SAP 默认行为。 |
| `updateTaskKind` | string | 否 | 当 `processingType="update"` 时必填：`startImmediate`（V1 可重启）、`immediateStartNoRestart`（V1 不可重启）或 `startDelayed`（V2）。对 normal/RFC 模块会被拒绝。 |
| `parameters` | array | 否 | FUNC 结构化签名：用于 importing/exporting/changing/tables/exceptions/raising 的 `{kind,name,type?,description?,byValue?,default?,optional?}` 行。ARC-1 构建并拼接这些子句；省略则以逐字方式发送 `source`。 |
| `name` | string | 否 | 对象名称（用于单对象动作） |
| `expectedSourceHash` | string | 对 `edit_content` 是 | `edit_content` 必需；其他情况可选。来自 `SAPRead(format="editable")` 的 SHA-256；在更新或类/过程编辑之前，拒绝在 SAP 锁内已变更的源码。对其他动作，省略/null/空白会禁用跨调用保护。见[源码前置条件](#源码前置条件)。 |
| `expectedResultHash` | string | 否 | 源码写入 `dryRun` 返回的 `resultHash`。需要同一次预览产生的 `expectedSourceHash`。写入会在 SAP 锁内重建该更改，若重建出的字节与预览出的不同（例如类结构或函数组元数据发生变化），则拒绝写入，不发 PUT。见[预览源码更改](#预览源码变更)。 |
| `source` | string | 否 | ABAP 源码。对于 `create`/`update`：完整源码正文。对于 `edit_method`：新的方法体。对于 `edit_unit`/`add_unit`：完整的替换/新增 `FORM … ENDFORM.` 或 `MODULE … ENDMODULE.` 块。对于不带 `include=` 的 `edit_class_definition`：**只有**新的全局 `CLASS … DEFINITION … ENDCLASS.` 块（约 10–80 行，而非完整类）。对于带 `include=` 的 `edit_class_definition`：该类局部 include 的**完整**替换正文；对 `include="testclasses"` 这通常同时包含局部 `CLASS ltc_* DEFINITION` 和 `CLASS ltc_* IMPLEMENTATION`。对于 `edit_method_signature`：**只有**某个方法的新 METHODS 子句（约 1–5 行）。`add_method`/`delete_method`/`change_method_visibility` 不使用它 —— 请改用 `method`/`visibility` 传入方法子句/名称和目标可见性。 |
| `include` | string | 否 | 对于 CLAS 写入动作 `update`、`edit_method` 和 `edit_class_definition`：写入类局部 include（`definitions`、`implementations`、`macros` 或 `testclasses`）而不是 `/source/main`。主类源码更新请省略此参数。`add_method`/`edit_method_signature`/`delete_method`/`change_method_visibility` 仅作用于全局类 `/source/main`，并拒绝 `include=`。Include 写入会创建未激活草稿；激活前请用 `SAPRead(version="inactive")` 验证。注意：带 `include=` 的 `edit_class_definition` 会跳过对称性拒绝策略（不做跨 include 校验；依靠 `SAPActivate` 捕获破坏）。**自动初始化：**整 include 写入（`update` 以及带 `include=` 的 `edit_class_definition`）会在目标 include 尚不存在时自动创建它 —— 尤其是新建类上的 `testclasses`（CCAU）。不需要单独的初始化步骤或用户提供的锁句柄；成功消息会说明 ARC-1 何时初始化了它。 |
| `textPart` | string | 否 | 对于 `edit_text_symbols`：要写入文本池的哪一部分 —— `symbols`（默认；带编号的 `TEXT-nnn` 字面量）、`selections`（报表的选择文本 —— `PARAMETERS`/`SELECT-OPTIONS` 旁的标签）或 `headings`（列表标题和列标题）。类只有 `symbols`；`PROG` 和 `FUGR` 三者都有。在 BTP 上，此动作要求 `type="CLAS"` 且仅支持 `symbols`（或省略该部分）。请先用 `SAPRead(type="CLAS", include="text_symbols")` 读取。 |
| `method` | string | 否 | 对于 `edit_method`/`edit_method_signature`/`delete_method`/`change_method_visibility`：方法名（例如 `"get_name"`、`"zif_order~process"`、`"lhc_project~approve_project"`）。对于 `add_method`：完整的 METHODS CLAUSE，ABAP 源码形式（例如 `"METHODS greet IMPORTING who TYPE string RETURNING VALUE(r) TYPE string."`）。 |
| `unit` | string | 否 | 对于本地部署的 `edit_unit`/`add_unit`：现有/新的不区分大小写的 FORM 或 MODULE 名称（例如 `"PROCESS_ORDERS"` 或 `"STATUS_0100"`）。 |
| `oldContent` | string | 对 `edit_content` 是 | 要替换的非空精确文本；它必须唯一匹配一次。需要来自 editable 读取的 `expectedSourceHash`。 |
| `newContent` | string | 对 `edit_content` 是 | 替换文本；`""` 表示删除该匹配。 |
| `visibility` | string | 否 | 对于 `add_method`：目标可见性段 —— `public`（默认）、`protected` 或 `private`。对于 `change_method_visibility`：目标可见性段（必填）。该段标题必须已存在于 DEFINITION 块中；否则 ARC-1 会拒绝并提示先使用 `edit_class_definition`。 |
| `abstract` | boolean | 否 | 对于 `add_method`：为 `true` 时，只把 METHODS 子句插入 DEFINITION —— 不向 IMPLEMENTATION 添加 `METHOD/ENDMETHOD` 桩。默认 `false`。 |
| `bdefName` | string | 否 | 对于 `scaffold_rap_handlers`：用于派生所需处理器签名的接口 BDEF 名称。对于 `generate_behavior_implementation`：可选覆盖；默认发现会读取类元数据的 `<class:rootEntityRef>` 来自动定位 BDEF。 |
| `autoApply` | boolean | 否 | 对于 `scaffold_rap_handlers`：为 `true` 时，创建缺失的 `lhc_*` 骨架，把缺失的签名和空方法桩注入行为池，并回写。`generate_behavior_implementation` 不使用它（总是应用；在那里用 `dryRun=true` 预览）。 |
| `targetAlias` | string | 否 | 对于 `scaffold_rap_handlers` 和 `generate_behavior_implementation`：可选的 RAP 实体别名过滤器（脚手架只处理一个别名/处理器类） |
| `activate` | boolean | 否 | 对于 `generate_behavior_implementation`：为 `true`（默认）时，在写入后对该类运行 `SAPActivate`。为 `false` 时只写入源码。与众所周知的 `Local classes of CL_ABAP_BEHAVIOR_HANDLER…` 陈旧激活耦合相符的激活失败**不会**抛出 —— 它们返回 `activation.success=false` 并附带引导性的恢复提示，以便刚写入的 CCDEF/CCIMP 源码仍然可用。 |
| `dryRun` | boolean | 否 | 预览但不写入。对于文本源码 `update` 和类/过程编辑（`edit_method`、`edit_class_definition`、`add_method`、`edit_method_signature`、`change_method_visibility`、`delete_method`、`edit_unit`、`add_unit`、`edit_content`）：不加锁，返回 unified diff、写入前检查结果、当前 `sourceHash` 以及写入将发送的字节的 `resultHash` —— 见[预览源码更改](#预览源码变更)。对于 `generate`，见 [RAP 服务生成器](#rap-服务生成器)。对于 `generate_behavior_implementation`：运行发现 + 交叉校验 + 脚手架规划，并返回报告，**不**写入也不激活。对于 SKTD/KTD 的 `update`：对 `source` 和 `shortTexts` 执行完全相同的校验，并报告哪些节点会改变、哪些保留文本，不发 PUT。`scaffold_rap_handlers` 只在 `autoApply=false` 时接受它（它自己的预览模式）。所有其他动作会拒绝 `dryRun` 而不是写入。 |
| `generator` | string | 否 | 对于 `generate`：`ui-service`（带 Fiori 预览的 OData V4 UI 服务）或 `webapi-service`（OData V4 Web API）。 |
| `description` | string | 否 | `create` 的对象说明（省略时默认为名称，最长 60 字符） |
| `package` | string | 否 | 新对象的包（默认 `$TMP`） |
| `transport` | string | 否 | 传输请求号。对于 `update` 和 `delete`，若省略，ARC-1 会自动使用 SAP 锁返回的更正号（如果有）。显式值优先。 |
| `lintBeforeWrite` | boolean | 否 | 为本次调用覆盖服务端 lint 设置（`false` 表示绕过写入前 lint） |
| `preflightBeforeWrite` | boolean | 否 | 为本次调用覆盖确定性的 RAP 前置检查（`false` 表示绕过 TABL/BDEF/DDLX/DDLS 静态检查） |
| `checkBeforeWrite` | boolean | 否 | 覆盖服务端的 SAP 侧写入前语法检查。为 true 时，诊断信息会追加但不会阻止写入；激活仍是决定性的。涵盖包括 `TABL` DDL 源码在内的源码类型，在解析出的表或结构 URI 处检查。 |
| `dataType` | string | 否 | DOMA/DTEL：ABAP 数据类型（`CHAR`、`NUMC`、`DEC` 等） |
| `length` | number | 否 | DOMA/DTEL：数据类型长度 |
| `decimals` | number | 否 | DOMA/DTEL：小数位 |
| `outputLength` | number | 否 | DOMA：输出长度 |
| `conversionExit` | string | 否 | DOMA：转换例程（例如 `ALPHA`） |
| `signExists` | boolean | 否 | DOMA：是否允许带符号的值 |
| `lowercase` | boolean | 否 | DOMA：是否允许小写字符 |
| `fixedValues` | array | 否 | DOMA：固定值范围。每个条目必填 `low`，可选 `high`（各最长 10 字符），以及可选的 `description`（最长 60）。超长条目在任何写入之前都会被拒绝，包括在 `batch_create` 中。 |
| `valueTable` | string | 否 | DOMA：值表引用（例如 `T001`） |
| `typeKind` | string | 否 | DTEL：`domain` 或 `predefinedAbapType` |
| `typeName` | string | 否 | DTEL：引用的域/类型名称（当 `typeKind="domain"` 时） |
| `domainName` | string | 否 | 引用域时 DTEL 对 `typeName` 的别名。 |
| `shortLabel` | string | 否 | DTEL：短字段标签 |
| `shortLength` | integer | 否 | DTEL：保留的短标签长度（0–10） |
| `mediumLabel` | string | 否 | DTEL：中字段标签 |
| `mediumLength` | integer | 否 | DTEL：保留的中标签长度（0–20） |
| `longLabel` | string | 否 | DTEL：长字段标签 |
| `longLength` | integer | 否 | DTEL：保留的长标签长度（0–40） |
| `headingLabel` | string | 否 | DTEL：标题字段标签 |
| `headingLength` | integer | 否 | DTEL：保留的标题长度（0–55） |
| `searchHelp` | string | 否 | DTEL：搜索帮助名称 |
| `searchHelpParameter` | string | 否 | DTEL：搜索帮助参数 |
| `setGetParameter` | string | 否 | DTEL：SET/GET 参数 ID |
| `defaultComponentName` | string | 否 | DTEL：默认组件名称 |
| `deactivateInputHistory` | boolean | 否 | DTEL：`true` 禁用使用该数据元素的字段的 SAP GUI 输入历史；`false` 表示不抑制它 |
| `changeDocument` | boolean | 否 | DTEL：变更文档标志 |
| `messages` | array | 否 | MSAG：消息条目（`[{number, shortText}]`），用于 `create`、`update` 或每个 `batch_create` 条目 —— `number` 是 1–3 位数字的字符串（`000`–`999`，例如 `"001"`；SAP 会把较短的值补齐到 3 位），其他任何值都会在第一次 SAP 调用之前被拒绝；`shortText` 是消息文本（最长 73 字符）。在 `update` 上条目按编号合并：它们添加或覆盖，从不删除省略的消息 |
| `deleteMessages` | string[] | 否 | 仅 MSAG 更新。删除已有的消息编号（1–3 位）。当编号互不相交时，可与 `messages` 组合使用。 |
| `serviceDefinition` | string | 否 | SRVB：引用的服务定义名称（SRVD）。SRVB 创建时必填。 |
| `bindingType` | string | 否 | SRVB：绑定类型（默认 `ODATA`） |
| `odataVersion` | string | 否 | SRVB OData 协议版本，`V2`（默认）或 `V4`；覆盖从 `bindingType` 推断出的值。 |
| `category` | string | 否 | SRVB：绑定类别（`0` = UI，`1` = Web API；默认 `0`） |
| `version` | string | 否 | SRVB：绑定元数据的服务版本（默认 `0001`） |
| `refObjectType` | string | 否 | SKTD/KTD 创建时必填：父 ADT 类型/子类型，例如 `DDLS/DF`、`BDEF/BDO`、`SRVD/SRV`、`DEVC/K`、`SMBC/TYP`（业务配置维护对象）、`RONT/ROT`（SAP 对象类型，前提是 SAP 支持在此父对象上使用 KTD），或 `SOD1`/`SOD2`（API 包 / API 包分配）。 |
| `refObjectName` | string | 否 | SKTD/KTD 创建：要记录的父对象名称；默认为 `name`。 |
| `refObjectDescription` | string | 否 | SKTD/KTD 创建：可选的父对象说明。省略或为空的值会让 XML 属性保持未设置。 |
| `shortTexts` | array | 否 | SKTD/KTD 更新/创建：`[{node, text}]`，其中 `node` 是 SAPRead 节点索引列出的任意名称或 id（与 `## <node>` 标题相同的解析规则；有歧义的名称会被拒绝并给出候选），`text` 最多 60 字符，`""` 表示清除。不带 `source` 也可用；标记为 `obligation="forbidden"` 的节点会被拒绝。 |
| `objects` | array | 否 | 用于 `batch_create`：有序的对象列表（见下文） |
| `activateAtEnd` | boolean | 否 | 仅用于 `batch_create`。默认 `false`（逐对象内联激活）。为 `true` 时，ARC-1 为每个对象写入未激活草稿，然后发出一次终结性的批量激活 —— SAP 的激活器在单次遍历中解析兄弟对象之间的交叉引用。相互依赖的对象请使用这个（组合链接的 DDLS、父对象引用尚未激活子对象的 RAP 行为栈）。部分失败语义不变：写入阶段的失败仍会中断循环，且只有已写入的子集会被批量激活。 |

**未确认的创建：** 仓库对象和包的创建、类 include 初始化，
以及传输创建在 HTTP 429/5xx 或响应丢失后不会自动重放。
即使 ARC-1 报告错误，SAP 也可能已经创建了对象。在决定
是否继续源码更新之前，请用 `SAPRead`/`SAPSearch`（包括 `version="inactive"`）检查其标识、
包和源码；绝不覆盖无关的已有对象。对于传输
请求，请先用 `SAPTransport` 列出并检查该请求，再创建另一个。批量
结果会保留未知的创建结果。既有的认证/CSRF 和 MIME 拒绝
恢复机制保持不变；读请求保持其重试行为。ARC-1 不会自动回滚或
完成结果不确定的创建。

**DDIC 元数据写入：** `DOMA`、`DTEL`、`MSAG` 和 `SRVB` 使用结构化 XML 载荷，**不**使用 `/source/main`。在 DTEL 创建时，省略的标签长度会从标签文本推导，或在标签缺失时默认为该字段的最大值；省略的 `deactivateInputHistory` 默认为 `false`。在 DTEL 更新时，省略的字段保留其已存储值，包括长度、历史标志、SET/GET 参数、变更文档和 bidi 标志，以及在搜索帮助未变时的搜索帮助参数。修改标签但不提供其长度时，会从该标签推导新的长度。每次 DTEL 创建都会发送一次后续的元数据 PUT，因为 SAP 的创建 POST 会丢掉说明、标签和自定义长度。`MSAG` 写入使用 `/sap/bc/adt/messageclass/` 端点，并接受由 `{number, shortText, longText?}` 条目组成的 `messages` 数组。`SRVB` 创建使用通配内容类型（`application/*`），SRVB 更新使用厂商类型（`application/vnd.sap.adt.businessservices.servicebinding.v2+xml`）。

**基于源码的 DDIC 写入：** `TABL`、`DDLS`、`DCLS`、`BDEF` 和 `SRVD` 通过 `/source/main` 写入源码。`SKTD`/`KTD` 则改为 GET 完整的 `<sktd:docu>` 信封，并以 v2 KTD 媒体类型 PUT 回，只修改寻址到的 Base64 长文本正文和已有的短文本属性。`TABL` 同时涵盖透明表（`TABL/DT`）和 DDIC 结构（`TABL/DS`）；读取可能从 `/ddic/tables/` 回退到 `/ddic/structures/`；写入会解析真实子类型，并在表端点不可用时拒绝透明表更新。`SKTD` 写入附加在某个支持 KTD 的 ABAP 对象上的 Markdown 知识传递文档；`KTD` 被接受为友好的别名。创建需要 `refObjectType`，并用 `name` 作为要记录的对象名称。ARC-1 支持对 ADT 父对象 URI 路由已验证的父类型的 KTD 创建，包括 `DDLS/DF`、`BDEF/BDO`、`SRVD/SRV`、`SRVB/SVB`、`DEVC/K`、`SMBC/TYP`（业务配置维护对象）和 `RONT/ROT`（SAP 对象类型）。对 `RONT/ROT`，ARC-1 会在创建前检查 SAP 的 KTD 校验。已测试的 816 系统支持它，已测试的 758 系统拒绝它。在已测试的 SAP_BASIS 758 和 816 系统上，`CLAS/OC`、`INTF/OI` 和 `PROG/P` 未注册到 KTD DOCUMENTATION 作用域；这些代码对象请使用 ABAP Doc。其他 SAP 注册的 KTD 父类型需要 ARC-1 父对象 URI 路由后才启用创建。

要记录一个现有的业务配置维护对象，请使用它的名称；
`refObjectDescription` 是可选的。创建或更新后请执行 KTD 激活：

```text
SAPWrite(action="create", type="KTD", name="Z_MY_CONFIGURATION", package="$TMP",
         refObjectType="SMBC/TYP", refObjectDescription="My business configuration",
         source="Documentation for maintaining this configuration.")
SAPActivate(type="KTD", name="Z_MY_CONFIGURATION")
SAPRead(type="KTD", name="Z_MY_CONFIGURATION")
```

这会写入该 BCMO 的 KTD。用
`SAPRead(type="SMBC", name=...)` 读取父对象的原生 JSON，用
`SAPWrite(action="create"|"update", type="SMBC", ...)` 创建或修改它
（见[服务端驱动对象写入](#服务端驱动对象写入)）；`SAPTransport` 支持它的 `check` 和 `history`。

**KTD 节点路由：** 把节点名称从 SAPRead 索引复制到 `## <node>` 段落或 `shortTexts[].node` 中。精确的完整 id 优先；大小写不敏感的 id 和名称必须唯一确定一个元素。若有多个元素匹配，请使用错误信息或索引中打印的精确完整 id。一次更新只合并被寻址的节点。创建/更新响应会列出变化的节点和保留为散文的标题。用 `dryRun=true` 在写入前查看该报告。含重复 id 的文档仍可通过 SAPRead、grep 和 SAPContext 读取；其读取上下文会说明写入不可用，因为这些元素无法分别寻址。

在完整的 SAPRead 结果中，请把编辑放在只读元数据标记之上。对于仅根节点的 H2 编辑，请保留该上下文，以便把根标题与可见的 Markdown 标题区分开。当只有根节点有文档时，只写正文而不带其路由 H2 也可以。普通的未匹配标题保持为散文并会被报告；节点形状的拼写错误会中止更新。给保留的散文标题加一个反斜杠前缀（`\## …`）可将其保留在当前节点内。

DOMA、DTEL、MSAG、SRVB 和 TTYP 的元数据更新，以及 SKTD/KTD 的节点编辑，
都会在取得 SAP 锁之后读取当前可编辑元数据，然后在该会话中合并并
保存。省略的受支持字段会保留。提供的集合
（例如 DOMA 固定值）仍会替换整个集合；扩展时请先读取。
SAP 按编号合并 MSAG 的 `messages` 并保留省略的消息。要删除 002，
请传入 `"deleteMessages": ["002"]`。ARC-1 会在保存前检查这些编号，并通过回读类来验证删除。
空的短文本算作文本编辑。SAP_BASIS 7.58 SP02 和 8.16 SP01
将其存为空，而 7.50 SP02 拒绝了它。SKTD 的 `dryRun` 在不加锁的情况下校验，且不会
预留预览状态。实时 SKTD 校验使用加锁的信封，因此无效的
节点编辑可能短暂占用锁，但绝不会写入。

#### 表类型更新

省略时，`TTYP` 更新会保留已存储的说明和行类型。在行类型
未变的情况下，它也会保留已存储的种类和省略的内置维度。例如，
`rowType="DEC", rowTypeKind="builtin", rowTypeLength=5, rowTypeDecimals=2` 会创建
一个 packed 行；只更新 `rowTypeDecimals=0` 会保留长度 5 并清除其标度。
更改行名称或种类会丢弃省略的维度，而不是把它们带到另一种类型上。

更新仍然会**替换定义的其余部分**：ARC-1 只写入一张带
非唯一标准主键的标准表。因此，在它无法原样写回已存储定义时，
它会拒绝不带 `rowType` 的更新：

- 引用行类型或范围行类型；
- 排序表、哈希表或索引表、键组件、唯一键或键别名；
- 二级键或初始行数。

`SAPRead` 把后两组报告为 `plainStandardTable: false`。传入 `rowType` 即接受这次
重写并重置这些设置。若要修改这类表类型而不丢失它们，请使用 ADT 或 SE11。

#### 经典二级索引

使用 `SAPRead(type="TABL", name="ZTABLE", include="indexes")` 列出原生索引
ID 和 URI。用 `SAPRead(type="TABL/DTI", name="ZTABLE~001")` 读取某个索引：
它返回元数据和 JSON `source`，优先使用待处理定义。显式的
`version="active"` 或 `"inactive"` 要求该版本存在。

`SAPWrite` 支持 `create`、`update` 和 `delete`，使用同样的 `TABLE~INDEX` 名称
（索引 ID：1–3 个字母/数字）。创建时继承表的实际包；提供的
`package` 必须匹配。请把完整的索引 JSON 作为 `source` 传入，而不是读取时的信封。
例如，在创建并激活带有 CLIENT 和 STATUS 字段的 `ZTABLE` 之后：

```json
{"formatVersion":"1","header":{"description":"Status lookup","originalLanguage":"en"},"uniqueIndex":false,"bufferIndexOnly":false,"textIndex":false,"indexFields":[{"fieldName":"CLIENT"},{"fieldName":"STATUS"}]}
```

更新会替换整个待处理定义。请先读取它并与其作者协调；
省略的字段不会被合并。SAP 可能把待处理的索引标记为 `new`。在创建时设置其
说明；已测试的源码 PUT 会忽略 `header.description` 的更改。请单独用
`SAPActivate(type="TABL/DTI", name="ZTABLE~001")` 激活。SAP 会校验字段和数据库
约束。索引创建可能因重复数据而失败，更改已有索引
可能需要数据库转换。ARC-1 不执行该转换。激活
警告意味着数据库状态**未经验证**，即使元数据说是激活的；重试前请
检查 ADT。ARC-1 把没有对象 URI 的警告视为适用于该批次中的每个索引。超时同样不能证明激活失败。

已在 SAP_BASIS 758、816 和 BTP ABAP 920 上针对经典透明表验证；
该集合在已测试的 750 上不存在。列示需要 read 作用域，而不是 SQL/数据预览
权限。写入保留常规的写入/包/传输开关。CDS 表实体
索引变体和 XINX 扩展索引不在覆盖范围内。

#### 服务端驱动对象写入

`DESD`、`EVTB`、`DTSC`、`CSNM`、`EVTO`、`COTA`、`DSFD`、`DTDC`、`UIAD`、`UIST`、`DRTY`、`APLO`、`SAJC`、`SAJT`、`RONT`、`NONT`、`SMBC` 和 `UIPG` 是**服务端驱动对象**。可用性取决于 SAP 声明了哪些集合。`SAPWrite` 支持对它们执行 `create`、`update` 和 `delete`；当 SAP 要求激活时请使用 `SAPActivate`：

- **`create`** 把该类型的元数据正文 POST 到该类型的集合（例如 `/sap/bc/adt/ddic/desd`），然后 —— 如果提供了 `source` —— 写入它。大多数类型会保持**未激活**；随后请执行 `SAPActivate(type=..., name=...)`。在 SAP 激活检查之前，保存的内容可能包含无效 DDL。在已验证的系统上，APLO 和 UIAD 的源码保存立即激活；见下方的验证契约。
- **`source` 格式按类型而定。**大多数类型接受 **AFF JSON** —— 例如 `{"formatVersion":"1","header":{"description":"…","originalLanguage":"en","abapLanguageVersion":"cloudDevelopment"}}` —— 会被解析校验（JSON 格式错误会给出清晰的错误），并以 `application/json` 写入 `…/source/main`。`DTSC`、`DSFD`、`DTDC` 和 `DRTY` 则接受 **DDL 文本**（`define static cache …`、`define scalar function …`、`define dynamic cache …`、`define type …`），以 `text/plain` 写入；发送错误的内容类型会被 SAP 硬性拒绝为 `415`，因此该风格按类型固定在 `SDO_REGISTRY` 中。ABAP 专用的写入前步骤（lint、RAP 前置检查、CDS 守卫）不适用。
- **`update`** 需要 `source`（按类型为 AFF JSON 或 DDL 文本）。更新和删除都针对对象的实际包遵守 `allowedPackages` 上限。
  返回 HTTP 200 或 204 的源码 PUT 确认保存成功。如果随后解锁失败，ARC-1 会报告
  两种结果并尝试使受影响的缓存条目失效。HTTP 202 表示已接受并进入处理流程，
  保存结果仍未确认。当保存未确认或解锁失败时，再次编辑前请先读取对象。
  如果解锁失败，还请检查是否仍有残留的锁。
- **`delete`** 在对象锁下检查 SAP 声明的删除前置检查，拒绝否定或不确定的结果。DELETE 被接受后，ARC-1 用一次全新的 GET 验证规范元数据确实不存在。对象仍然存在则报告为删除不完整；结果不可读则报告为未确认。这两种结果都不会触发自动恢复性的 DELETE。继续之前请在 ADT 中检查依赖关系和包条目。当 SAP 的前置检查列出该对象的知识传递文档（`SKTD`）时，ARC-1 会拒绝：请先用 `SAPWrite(action="delete", type="SKTD")` 删除 KTD，再删除对象。当前置检查列出 SAP 要求必须与之一并删除的任何其他对象时，ARC-1 也会拒绝；请在 ADT 中把两者都删除。如果发现不可用，则拒绝删除；已知但没有前置检查的目标保留其原有的删除路径并回读。该检查不会锁定依赖对象，也不保证依赖快照的原子性。
- **可用性受发现机制控制且按类型而定。**在未暴露某类型的系统上，写入会返回 ADT 不支持该对象的错误。大多数类型需要 8.16+，但 `EVTB`（RAP 事件绑定）、`DSFD`（CDS 标量函数定义）、`DTDC`（CDS 动态缓存）和 `DRTY`（CDS 类型）也随 S/4HANA 2023（758）发布 —— 它们的写入路径在那里经过实际验证（创建/更新/激活/读取/删除）。`APLO`、`SAJC` 和 `SAJT` 在 SAP_BASIS 758 和 816 上以及在 BTP ABAP Environment 试用系统上经过实际验证。APLO 的保存立即激活；作业目录和模板需要激活。`RONT` 和 `NONT` 在 SAP_BASIS 758 和 816 上支持创建、读取、更新、激活和删除。NetWeaver 7.50 不暴露其中任何一个。

| 类型 | 对象 | 说明 |
|------|--------|-------|
| `DESD` | CDS 逻辑外部 Schema | 独立创建 —— 参考往返类型。 |
| `EVTB` | RAP 事件绑定 | 也在 758 上可用。 |
| `EVTO` | RAP 事件对象 | 创建使用 blues **v2** 内容类型。 |
| `DTSC` | CDS 静态缓存（表实体缓冲） | 源码是 **DDL 文本**，不是 JSON。 |
| `CSNM` | 核心模式表示模型（CSN） | |
| `COTA` | 通信目标 | |
| `DSFD` | CDS 标量函数定义 | 源码是 **DDL 文本**，不是 JSON。也在 758 上可用。 |
| `DRTY` | CDS 类型（标量类型 / 枚举） | 源码是 **DDL 文本**，不是 JSON。单一子类型 `DRTY/STY` 同时涵盖标量类型和枚举，因此创建时不需要子类型路由。 |
| `UIAD` | Launchpad 应用描述符项（LADI） | 手工 Cloud 语言项支持创建/更新，包括在本地部署 816 上。变更前会运行完整源码校验和只读配置检查。生成的项遵循其应用部署生命周期。见下文。 |
| `UIPG` | Launchpad 页面模板 | 提供完整的 AFF JSON，其中 `generalInformation.title` 非空且最长 100 字符。ARC-1 在创建元数据中发送该标题，并在创建或更新前检查完整的源码 schema。保存会留下草稿。使用单对象的 `SAPActivate(type="UIPG", name=...)` 发布它。SAP 在激活时报告无效的可视化引用。激活失败后用 `SAPRead(version="active")` 获取已发布的页面。实时创作已在 816 SP01 上验证可视化重排序，在 BTP ABAP 2611 上验证段落重排序。 |
| `UIST` | Launchpad 空间模板 | 创建要求 `source.generalInformation.title` 非空且最多 100 字符。更新使用完整的 AFF 源码。读取当前定义，只改 `pages` 并保留同级字段。创建和更新都拒绝重复的页面名称并保存草稿。用 `SAPActivate(type="UIST", name=...)` 单独激活空间，然后读 `version="active"` 验证顺序。SAP 可能保存带有无效页面引用的草稿并在激活时拒绝它，从而保留先前的激活定义。 |
| `DTDC` | CDS 动态缓存 | **非 blues** 元数据格式（`<dtdc:dtdcSource>`）。源码是 **DDL 文本**（`define dynamic cache …`）。也在 758 上可用。 |
| `APLO` | 应用日志对象 | 带 `subobjects[]` 的 AFF JSON（AFF schema 要求；可以为空）。名称最大长度：**20**。创建/更新**立即**生效，无需 `SAPActivate` 或未激活草稿。ARC-1 在创建或锁定对象之前，会把提供的源码字段与 SAP 的 schema 做校验。超过 64 KiB 的 schema 查询会中止保存。如果 SAP 在该限制内返回 404 或 406，保存结果会请你比较已保存的源码。在贡献者的测试中，是包设置了语言版本。 |
| `SAJC` | 应用作业目录条目 | Blues **v2**；`adtcore:type` 就是裸的 `SAJC`（无子类型）。创建要求 `source.generalInformation.className` 指向一个已有的激活类。SAP 调用它的 `GET_PARAMETERS` 方法来派生参数；758 在 AFF 回读中省略 `parameters[]`。创建模板前先激活目录。一个被删除的目录曾在某个 BTP `ZLOCAL` 包中留下带删除标志的 `SUSH` 条目并阻塞了包的移除；见[清理证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-09-28-aplo-sajc-sajt-adt-contract.md)。 |
| `SAJT` | 应用作业模板 | Blues **v2**；裸 `SAJT`。创建要求 `source.generalInformation.catalogName` 指向一个激活的目录条目。在其目录之前删除模板；依赖关系的强制方式因 SAP release 而异。在 BTP 上，激活目录条目会启动异步发布步骤；在其完成之前删除目录会返回 400 "Publishing in process"。 |
| `RONT` | SAP 对象类型 | 提供 `name`，并为 `typeCategory` 使用确切的 AFF 拼写（例如 `technicalObject`）。在 758 和 816 上，无法识别的拼写会静默地存为 `businessObject`。先激活 RONT。删除 RONT 之前先删除它的 KTD 和所有节点类型。 |
| `NONT` | SAP 对象节点类型 | 设置 `name` 和 `sapObjectType`（所属的 RONT）。对于根节点，使用与 RONT 相同的名称并设置 `rootNode: true`。在 RONT 之后激活它。在 758 上，指向不存在 RONT 的节点会带警告激活。在 816 和 BTP ABAP Environment 2611 上，激活会拒绝缺失或未知的所有者，或根名称不匹配。被拒绝后请更新或删除该未激活节点。 |
| `SMBC` | 业务配置维护对象 | 源码是 `SAPRead(type="SMBC")` 返回的原生 JSON（服务配置、列表报表、对象页面、表设置）。`create` 先 POST 一个空壳，然后在提供 `source` 时写入它；`update` 完全替换源码。两者之后都要跟 `SAPActivate(type="SMBC", name=...)`。激活需要一个启用了草稿且没有其他 SMBC 使用的服务、一个带行为定义的 `rootEntitySet`，而 `skipRootEntity: true` 只用于单例根；SAP 只在激活时检查这些，不在保存时检查。在 BTP 上，`$TMP` 会被拒绝（缺少 `S_ABPLNGVS`）；请使用 `ZLOCAL` 下的云包。当服务和数据模型尚不存在时，ADT 中 SAP 的 `smbc` 对象生成器会与 SMBC 一并创建它们。保存前，ARC-1 会把源码与 SAP 为该对象（或在创建时为 `$new`）提供的 schema 做校验（类型、格式版本、允许值、未知属性和字符串长度）。schema 不匹配会中止写入。如果 schema 端点返回 404 或 406，结果会请你比较已保存的源码。其他 schema 获取错误会中止写入。SAP 会省略与其默认值相等的值（例如 `rowCountMode: "fixed"`），因此回读可能比发送的内容更短。`delete` 只移除 SMBC；它的 KTD 会保留并单独删除。也在 758 和 BTP 上可用。 |

- **读取版本：** 省略/`auto` 返回 SAP 的开发者视图，包含存在时的草稿。显式的 `active`/`inactive` 请求在 SAP 无法在元数据中确认该版本时返回错误。见 [SAPRead](#sapread)。
- **类型名称和其他工具：** 使用基础代码（例如 `DRTY`），而不是搜索结果中的斜杠代码（`DRTY/STY`）。通用的语法/ATC/传输辅助工具使用注册的 URL；SAP 仍可能返回不完整的 ATC 结果。`SAPDiagnose object_state` 和 `SAPRead action="diff"` 拒绝服务端驱动类型；请分别读取 `version="active"` 和 `version="inactive"` 来比较。[版本验证](roadmap.md#arch-02)对 `object_state` 仍然是必需的。SDO 不支持手术、`batch_create` 和 RAP 脚手架。

按依赖顺序创建作业对象：先激活实现了 `IF_APJ_DT_EXEC_OBJECT` 和
`IF_APJ_RT_EXEC_OBJECT` 的类，然后创建/激活 `SAJC`，再创建/激活 `SAJT`。在
`source` 中传入完整的 AFF JSON；在 758 上按要求，ARC-1 还会在 SAP 的创建元数据中发送类/目录引用。
例如，模板源码开头是：

```json
{"formatVersion":"1","header":{"description":"My job","originalLanguage":"en"},"generalInformation":{"catalogName":"ZMY_CATALOG"}}
```

这些工具维护仓库定义；它们不调度也不执行作业。

例如，用下面的 `source` 创建并激活销售订单对象类型。

```json
{"formatVersion":"1","header":{"description":"Sales order","originalLanguage":"en"},"typeCategory":"businessObject","name":"ZSALESORDER","objectTypeCode":"90100"}
```

然后用下面的 `source` 创建并激活它的根节点。

```json
{"formatVersion":"1","header":{"description":"Sales order","originalLanguage":"en"},"name":"ZSALESORDER","sapObjectType":"ZSALESORDER","rootNode":true}
```

**DRTY 创建/更新：** 使用规范的 `type="DRTY"`，配合普通的 `define type` 源码，例如：

```json
{"action":"create","type":"DRTY","name":"Z_ORDER_STATUS","package":"$TMP","source":"define type Z_ORDER_STATUS : abap.int1 enum { unknown = initial; open = 1; closed = 2; }"}
```

随后执行 `SAPActivate(type="DRTY", name="Z_ORDER_STATUS")`。

请先删除使用者再删除其 CDS 类型，并在之后验证其不存在。在 SAP_BASIS 8.16 上，SAP
曾接受删除一个被引用的类型却留下孤儿；见 [#839](https://github.com/arc-mcp/arc-1/issues/839)。

**UIAD 创建/更新：** 在 `source` 中提供完整的 AFF JSON。ARC-1 先检查目标对象的
匹配 schema，然后在元数据创建或加锁之前把确切的候选发送给 SAP。
schema 和语义错误会阻止写入；警告仍然是警告。不受支持的检查
会被报告为不可用。授权失败和瞬时前置检查失败会中止操作。
源码头中显式的语言版本在创建时会被采纳；仅元数据的创建
仍然受支持。根只读配置会阻止更新。对于生成的描述符，
请修改应用的 `manifest.json` 并重新部署；见 [SAP 的生命周期文档](https://help.sap.com/docs/BTP/65de2977205c403bbc107264b8eccf4b/1d9deef79d7d4936850b2d6343206ec8.html)。
结果会保留已确认或未知的 `metadata`/`source` 状态、原始的保存失败
以及任何解锁失败。重试前请读取对象。诊断信息最多显示 20 条消息，
错误优先，并附上总的 `messageCount`；`minimalErrors` 会隐藏 SAP 细节。

**函数组（`FUGR`）创建：** 向 `/sap/bc/adt/functions/groups` POST `<group:abapFunctionGroup … adtcore:type="FUGR/F">`，内容类型为 `application/vnd.sap.adt.functions.groups.v3+xml`。请提供 `package`，以及对非 `$TMP` 的包还需提供 `transport`。只有在其所有函数模块都已被删除之后，才能删除该 FUGR。

**函数模块（`FUNC`）创建 / 更新 / 删除（问题 [#250](https://github.com/arc-mcp/arc-1/issues/250)）：** 父 FUGR 必须已存在 —— 创建时请显式传入 `group`（或在更新/删除时通过搜索自动解析）。创建会向 `/sap/bc/adt/functions/groups/{group}/fmodules` POST `<fmodule:abapFunctionModule … adtcore:type="FUGR/FF">`，并带 `<adtcore:containerRef>`。该 FM 从父 FUGR 继承其包：省略 `package`，或提供与继承包完全一致的值作为断言。ARC-1 在创建包含的模块之前会解析并做安全检查真实的 FUGR 包，并拒绝显式的不匹配。源码中 SAPGUI 风格的 `*"…IMPORTING…"*` 参数注释块会在 PUT 前自动剥离，作为纵深防御（SAP 会以 `FUNC_ADT028` 拒绝它们），此时会追加一条警告。

执行语义属于函数模块元数据，而不是 ABAP 源码。要设置远程启用的模块，请设 `processingType="rfc"`。对于更新模块，请设 `processingType="update"` 并显式指定 `updateTaskKind`；V1 的"立即启动"是 `startImmediate`。这些字段仅适用于 FUNC 创建；源码更新不会改变处理属性。

ARC-1 在创建函数之后应用显式的处理类型，并在报告成功之前回读它。省略 `processingType` 会保留 SAP 的默认值。

如果后续的元数据或源码步骤失败，函数已经存在。继续之前请用
`SAPRead(type="FUNC", name=..., group=..., version="inactive", includeSignature=true)` 读取它；不要重复创建。
用 `SAPWrite(action="update", ...)` 修复源码。错误的处理属性需要在 SAP GUI 中修复，
或在检查后显式删除并重新创建。

#### 锁对象写入（ENQU）

`SAPWrite` 支持对 DDIC 锁对象执行 `create`、`update` 和 `delete`，适用于暴露 `/sap/bc/adt/ddic/lockobjects/sources` 的本地部署系统和 BTP 系统。`source` 是 **JSON，格式与 `SAPRead type="ENQU"` 返回的一致**。锁对象名称以 `E` 开头（客户对象通常是 `EZ…` 或 `EY…`）。可写键为 `primaryTable`、`secondaryTables`、`lockParameters` 和 `allowRFC`。提供的表条目必须带 `lockMode`；提供的参数条目必须带 `parameterWanted`，create 和 update 都一样。只读键（`name`、`description`、`package`、`version`、`lockModules`）会被忽略；短文本请用独立的 `SAPWrite.description` 参数修改。未知键——包括表和参数内部的未知键——一律拒绝。锁模式有 `E`（写，累积）、`S`（读，共享）、`X`（排他，非累积）或 `""`（仅用于关联其他表的表不加锁）。乐观模式 `O` 是运行时请求选项；SAP 不接受它作为定义默认值。

- **`create`** 需要 `primaryTable`。`lockParameters` 是可选的：省略时，SAP 会按锁表的每个键字段推导出一个参数（全部传给 `ENQUEUE_`；create 之后它们可能已经出现）。对象以**非激活**状态创建——接着调用 `SAPActivate(type="ENQU", name=…)`，它同时会生成 `ENQUEUE_<name>`/`DEQUEUE_<name>`。
- **`update`** 在 SAP 锁下读取开发者视图，然后合并所提供的顶层键。省略的键保留已有的非激活编辑。所提供的表条目和数组会整体替换对应值。更改表集合**需要**为新表显式给出 `lockParameters` 列表。update 时显式的空列表会被拒绝，因为 SAP 可以用 `parameterWanted=false` 重新推导出每个参数，从而扩大运行时锁的范围。除非你确实想改动，否则请保留 `SAPRead` 返回的列表。保存后要激活。
- **`delete`** 走标准的 锁定 → DELETE → 解锁 路径。

这些操作维护仓库定义，并在激活时生成功能模块；
它们不会调用这些模块，也不会对业务数据加锁。被引用的表必须已经存在。
`parameterWanted=false` 会使该键在使用时成为通用键，从而扩大受影响的行范围。
修改 `allowRFC` 会改变生成的接口；激活前请先检查现有调用方。
ABAP Cloud 代码使用 `CL_ABAP_LOCK_OBJECT_FACTORY` 获取运行时锁。

```json
{"action":"create","type":"ENQU","name":"EZ_ORDER","package":"$TMP","description":"Order lock",
 "source":"{\"primaryTable\":{\"tableName\":\"ZORDER\",\"lockMode\":\"E\"}}"}
```

创建、部分更新、表/参数变更、激活、批量创建、并发编辑和删除已在 SAP_BASIS 758/816 以及一个 BTP 920 试运行系统上验证。被测的 7.50 系统上不存在该集合。SAP 可能会规范化通过外键连接的参数；编辑前请回读已激活的定义。参见[线协议契约与证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-09-28-enqu-lock-object-adt-contract.md)。

#### API 包写入（SOD1、SOD2）

`SAPWrite` 支持对 API 包（`SOD1`）和 API 包分配（`SOD2`）执行 `create`、`update` 和 `delete`，适用于暴露 `/sap/bc/adt/aps/com/sod1` 和 `/sap/bc/adt/aps/com/sod2` 的本地部署系统。`source` 是 **JSON，格式与 `SAPRead` 返回的一致**，也可以只包含需要变更的字段。读取结果中的只读键（`name`、`package`、`assignments`、`apiKind`、`apiDetails`、`released`、`next`）会被跳过，并在结果中列出；未知键一律拒绝。保存后即为**激活**状态：Eclipse 从不激活这类对象，ARC-1 也不会。

| 类型 | 可写键 | create 所需 |
|---|---|---|
| `SOD1` | `description`, `abbreviation`, `alias`, `namespace`, `type`, `isScopeDependent`, `tags` `[{category, value}]`, `urls` `[{technicalName, displayName, value, version, text}]` | `abbreviation` |
| `SOD2` | `description`, `leadingBusinessObjectType`, `documentationLink`, `tags` | `apiPackage`（SOD1 名称）和 `apiObject` `{type, name, subType, subName}` |

- **`create`** 提交的是 Eclipse 所提交的最小文档；其余键由一次加锁的后续 update 保存。ARC-1 会先回读新建的 SOD2 分配，再保存额外字段。回读或后续保存失败时，会报告已确认创建。采取进一步动作前请先检查现有对象。API 引用在创建时固定。`subName` 原样传递：对于 OData V4，它是补齐到 36 个字符的服务组名后跟版本（`Z_UI_DEMO_O4` + 空格 + `0001`），与 Eclipse 的值帮助返回的形式一致。
- **`update`** 锁定对象，重新读取它，只替换所提供的元素并把文档写回；`tags` 和 `urls` 整体替换整个列表。`documentationLink` 写入到 Eclipse 的 “Documentation Link” 字段所使用的元素中；SAP 由它推导出展示出来的链接。
- **`delete`** 使用 SAP 的删除框架（先 `/sap/bc/adt/deletion/check`，再 `/deletion/delete`），与 Eclipse 一致，除非给出了 `transport`，否则使用 SAP 报告的传输请求。带知识转移文档（KTD）的对象会被拒绝：请先用 `SAPWrite(action="delete", type="SKTD", name=…)` 删除 KTD。SOD2 上出现元数据服务器错误之后，删除需要一条与该类型、名称和 URI 相匹配的唯一 ADT 仓库条目，以及一个被白名单接受的包。包删除被拒绝时，会在 SAP 提供的情况下列出当前分配。目录删除需要单目标连接，因为 SAP 把传输请求放在删除正文中。

`isScopeDependent` 只在 SOD1 元数据包含它时才出现。对 SOD2 而言，非空的 ORD 响应必须是一个 JSON 对象。SAP 内嵌的 “Service cannot be reached” 页面指向其内部的 ORD HTTP 服务。如果资源定义标签页返回 HTML，错误信息会指出该标签页，并列出可单独读取的任何有效同级种类。

用 `SAPWrite(action="create", type="SKTD", name=<同名>, refObjectType="SOD1"|"SOD2")` 为任一类型创建 KTD。`batch_create` 不接受这些类型。

```json
{"action":"create","type":"SOD2","name":"Z_UI_DEMO_O4_0001","package":"Z_DEMO_APIS","description":"Demo API",
 "source":"{\"apiPackage\":\"Z_DEMO_API_PACKAGE\",\"apiObject\":{\"type\":\"G4BA\",\"name\":\"Z_UI_DEMO_O4\",\"subType\":\"G4S\",\"subName\":\"Z_UI_DEMO_O4                        0001\"}}"}
```

线协议契约来自 SAP_BASIS 8.16 上 Eclipse ADT 3.60 的通信日志（[SOD1 证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/abap-types/types/sod1.md)）。

#### BAdI 实现写入（ENHO）

`SAPWrite` 支持对 BAdI 增强实现（`ENHO/XHB`）执行 `create`、`update` 和 `delete`，适用于
暴露 `/sap/bc/adt/enhancements/enhoxhb` 的系统。在 BTP 上只能实现为云开发发布（C1 且带 `useInSAPCloudPlatform`）的 BAdI，
且必须位于 ABAP Cloud 包中。源代码插件（`XHH`）和
其他增强技术保持只读。`source` 是 **JSON，格式与 `SAPRead type="ENHO"`
返回的一致**。可写键为 `enhancementSpot` 和 `badiImplementations`；每个条目有 `name`、
`badiDefinition`、`implementingClass`，以及可选的 `shortText`、`active`（默认 `true`）和 `default`
（默认 `false`）。只读键（`name`、`description`、`package`、`technology`、`switchSupported`）
会被忽略；短文本请用独立的 `SAPWrite.description` 参数修改。未知键一律
拒绝。一个增强实现只属于一个增强点。

- **`create`** 需要 `enhancementSpot` 和 BAdI 实现列表。与 Eclipse 一样，ARC-1 先 POST 空
  容器，然后用加锁的 PUT 保存实现；两者都携带传输请求。如果保存或
  解锁失败，对象已经存在，其最终状态未确认：先回读，
  必要时再用 `update`；不要重复 `create`。先创建并激活实现类，然后 `SAPActivate(type="ENHO", name=…)`。
- **`update`** 在 SAP 锁下读取开发者视图。提供的 `badiImplementations` 列表
  会替换已存储的列表；在已存在的条目中，省略的 `shortText`/`active`/`default`
  保留其存储值。增强点不能更改。
- **`delete`** 首先要求元数据确认技术为 `BADI_IMPL`，然后走标准的
  锁定 → DELETE → 解锁 路径。其他或未知的技术以及元数据读取失败都会中止删除。

**过滤器。** 对于依赖过滤器的 BAdI，每个条目可带一个可选的 `filter` 条件，写法与
`SAPRead` 显示的一致，例如 `"COUNTRY = 'BE' OR COUNTRY = 'NL'"` 或
`"(COUNTRY = 'DE' OR COUNTRY = 'AT') AND GENERIC_FILTER CP 'X*'"`。比较符有 `=`、`<>`、`<`、`<=`、`>`、
`>=`、`CP` 和 `NP`；AND 的结合优先于 OR；值要加引号（`''` 表示转义后的引号）。省略 `filter`
或原样传入它，会保持 SAP 已存储的过滤器不变；`"filter": ""` 表示删除它。ARC-1 会先读取增强点：
它会拒绝未在该增强点中定义的 BAdI，以及 BAdI 未声明的过滤器名称，
并把每个过滤器的类型和 DDIC 检查从 BAdI 定义复制过来。SAP 不支持在 AND 内部存放由不同过滤器组成的 OR，
例如 `(A = '1' OR B = '2') AND C = '3'`；ARC-1 会拒绝它，并要求改写为等价的
「AND 组之 OR」。在 AND 内部对同一个过滤器的取值做 OR 是允许的。针对
SAP 内部增强点的 Z/Y 创建会在 create 之前被拒绝，因为 SAP 会拒绝它，却仍然留下一条对象目录
记录。update 还会保留已存储的 `customizingLock` 和 `example` 属性。
ARC-1 把新的过滤器输入限制在 32,768 个字符和 32 层嵌套括号内；这是解析器限制，
不是 SAP 的过滤器语义。

SAP 只在激活时才检查该类是否实现了 BAdI 接口、以及过滤器的取值是否符合其 DDIC 检查：
这类写入会保存为非激活状态，并由 `SAPActivate` 报告错误。创建、更新、
过滤器、激活和删除已在 SAP_BASIS 816 的 `$TMP` 中以及一个带请求的可传输包中
验证。

```json
{"action":"create","type":"ENHO","name":"ZMY_ENH_APPROVAL_REASON","package":"$TMP","description":"Approval Reason BAdI",
 "source":"{\"enhancementSpot\":\"ES_SD_SLS_EXTEND\",\"badiImplementations\":[{\"name\":\"ZMY_BADI_APPROVAL_REASON\",\"badiDefinition\":\"SD_APM_SET_APPROVAL_REASON\",\"implementingClass\":\"ZCL_MY_APPROVAL_REASON\"}]}"}
```

该载荷遵循 SAP 的 GET 序列化方式，已在本地部署的 SAP_BASIS 816 上验证。参见
[线协议契约](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-07-enho-xhb-write-contract.md)。

#### SAPWrite 用于 FUNC：带结构化参数的 create / update

议题 [#252](https://github.com/arc-mcp/arc-1/issues/252) 增加了结构化的 FM 参数管理。传入一个 `parameters` 数组来声明功能模块的签名；ARC-1 会基于 ABAP 源码构造 `IMPORTING / EXPORTING / CHANGING / TABLES / EXCEPTIONS / RAISING` 子句，并在 PUT 之前把它拼接进源码主体。SAP ADT 只通过 `/source/main` 暴露参数（已在 a4h S/4HANA 2023 + NPL 7.50 SP02 上实测验证）——不存在单独的元数据端点。

每个参数：

| 字段 | 类型 | 说明 |
|-------|------|-------------|
| `kind` | string | 取 `importing`、`exporting`、`changing`、`tables`、`exceptions`、`raising` 之一。 |
| `name` | string | 参数/异常名称。输出时总是转为大写。 |
| `type` | string | 裸类型（`STRING`、`REF TO ZCL_X`），或显式的 `TYPE …` / `LIKE …` 子句（`LIKE` 已废弃）。对 IMPORTING/EXPORTING/CHANGING/TABLES 必填；对 EXCEPTIONS/RAISING 忽略。回读会保留 `LIKE`；普通的 `TYPE` 读回来是裸类型。TABLES 保留其前导关键字。 |
| `description` | string | importing/exporting/changing/tables 的可选短文本：1–60 个可打印字符，不能为空。用功能组的原始语言书写。 |
| `byValue` | boolean | 输出 `VALUE(name)` 包装。默认 `false`（按引用传递）。 |
| `default` | string | 原始 ABAP 字面量——仅用于 IMPORTING/CHANGING。原样输出（不做转义）。例如：`'X'`、`0`、`space`。 |
| `optional` | boolean | 输出 `OPTIONAL` 关键字。 |

像 `{kind: "importing", name: "IV_INPUT", type: "CHAR10", description: "Input value"}` 这样的参数
会写入与功能组原始语言一致的原生同步 ABAP Doc；DDIC 描述
不会自动复制。激活后使用 `SAPRead(includeSignature=true, force_refresh=true)` 从源码读取
其 `description`；这并不单独读取 SE37 元数据字段。原生 SE37
同步需要 SAP_BASIS 7.50+，已在 758 SP02 上验证。缺少 `description` 并不能
证明 SE37 文本是空的：只在 SE37 中维护的文本可能没有 ABAP Doc。

省略描述会保留正在编辑的源码中的文档；空描述会被
拒绝。省略 `source` 则编辑已存储的源码，或在完整的 `source` 中包含其文档。
只有主体的 `source` 会替换整个函数源码。签名编辑会保留前置注释和
主体，并删除被移除参数所附带的文档。有歧义的短文本标记会被
拒绝；此时请编辑不带 `parameters` 的完整 `source`。

示例——创建一个带类型化签名的 FM：

```jsonc
SAPWrite({
  action: "create",
  type: "FUNC",
  name: "Z_GREET",
  group: "ZARC1_FG",
  description: "Greet a user",
  parameters: [
    { kind: "importing", name: "IV_NAME",  type: "STRING", byValue: true, default: "'World'" },
    { kind: "exporting", name: "EV_GREET", type: "STRING", byValue: true },
    { kind: "raising",   name: "CX_ROOT" }
  ],
  source: "  ev_greet = |Hello { iv_name }|.\n"
})
```

`source` 的值只是 FM 主体——ARC-1 会把它包在 `FUNCTION Z_GREET …. ENDFUNCTION.` 中，并依据 `parameters` 输出签名子句。或者传入完整的 `FUNCTION/ENDFUNCTION` 源码，拼接器只会替换其中的签名区域。或者干脆省略 `source`，创建一个只有签名、主体为空的 FM。

往返验证：`SAPRead({type: "FUNC", name: "Z_GREET", group: "ZARC1_FG", includeSignature: true})` 返回：

```jsonc
{
  "source": "FUNCTION z_greet\n  IMPORTING\n    VALUE(iv_name) TYPE string DEFAULT 'World'\n  EXPORTING\n    VALUE(ev_greet) TYPE string\n  RAISING\n    cx_root.\n  ev_greet = |Hello { iv_name }|.\nENDFUNCTION.",
  "signature": {
    "importing": [ { "kind": "importing", "name": "IV_NAME", "type": "string", "byValue": true, "default": "'World'" } ],
    "exporting": [ { "kind": "exporting", "name": "EV_GREET", "type": "string", "byValue": true } ],
    "changing":  [],
    "tables":    [],
    "exceptions": [],
    "raising":   [ { "kind": "raising", "name": "CX_ROOT" } ]
  }
}
```

对于带 `parameters` 但不带 `source` 的更新，ARC-1 会在功能模块锁下读取当前的开发者视图源码，
只修改其签名，保留主体。源码读取失败、响应为空或 FUNCTION 外壳无法解析时，
会在写入前中止。可选的 `expectedSourceHash` 会针对同一份源码做
校验。

向后兼容：省略 `parameters` 时，现有的仅源码 PUT 路径照常运行。读取时省略 `includeSignature`，响应就是纯文本源码。

##### 回读处理类型

`SAPRead(type="FUNC", …, includeSignature=true)` 除解析出的签名外，还会报告 `processingType`，对更新模块还会报告
`updateTaskKind`——这样设置了这些属性的调用方可以验证它们是否生效。
这是一次元数据读取，因此该处失败只会给载荷加上 `propertiesError`，而不会破坏
签名读取。这些属性如何写入，请参见上面的 create 侧文档。

##### 功能组的结构化 include（`type="INCL"` 配合 `group=`）

`SAPWrite(type="INCL", group=<FUGR>)` 用于创建、更新和删除功能组的结构化 include（`LZ<GROUP>TOP` 全局数据、`F01` 子程序、`O01`/`I01` PBO/PAI 模块、`T99` 单元测试）：

```jsonc
SAPWrite({ action: "create", type: "INCL", name: "LZARC1_FGF01", group: "ZARC1_FG",
           description: "Subroutines", package: "$TMP" })
SAPWrite({ action: "update", type: "INCL", name: "LZARC1_FGF01", group: "ZARC1_FG",
           source: "FORM do_work.\nENDFORM.\n" })
```

- include 的**名称必须以 `L<GROUP>` 开头**，即在有命名空间时把 `L` 放在**命名空间之后**：功能组 `ZARC1_FG` → `LZARC1_FGF01`；功能组 `/ABC/NAME` → `/ABC/LNAMEB03`。ARC-1 在 create 和 delete 时都会在联系 SAP 之前检查这一点。
- **创建后请检查主程序。** 自动插入以及删除时注释掉的行为已在 SAP 7.50 和 758 上针对普通 `Z` 功能组验证。SAP 758 的 create 路径会抑制对「命名空间后以 `X` 开头」的功能组的插入；议题 [#904](https://github.com/arc-mcp/arc-1/issues/904) 还报告在 752 SP06 上没有自动插入，原因仍未查明。如果该行缺失，请用 `SAPWrite action=update type=FUGR` 补上（保留现有源码），然后激活。ARC-1 并不会显式请求插入。
- 创建结构化 include 时，ARC-1 会修剪并大写 XML 父引用中的 `group`。小写的父引用可能让 SAP 创建失败，即便请求 URL 指向了正确的功能组。
- include 继承功能组的包——SAP 在此忽略 `package`——因此 `allowedPackages` 是按**功能组的真实包**校验的，与之不符的 `package` 参数会被拒绝。在 update/delete 时，include 本身就是锁对象和包解析目标（其 `containerRef` 携带功能组的包）。
- 省略 `group=` 则指向独立的程序 include 集合，这同样适用于普通 include 名称。在那里使用 `L` 前缀的名称会被拒绝，并提示使用 `group=`——SAP 为功能组 include 保留了 `L*`，会返回 500，否则看起来会像是一次瞬时错误。

普通功能组的 create/delete 已在 NW 7.50 SP02 和 S/4HANA 2023 (758) 上验证。带命名空间的 create 在 752 SP06 上报告可用（前缀修正之后）；带命名空间的 delete 有回归测试覆盖，但仍在可写的客户命名空间中需要实测验证。

**对 GPT/OpenAI 可选字段「过度填充」的健壮性（议题 #360）。** GPT/OpenAI 的工具调用方（尤其是在 Structured Outputs / `strict` 模式下，这是 Responses API 的默认设置）倾向于过度填充可选字段——为每个未使用的可选字段输出 `null`、空字符串，或把布尔值字符串化成 `"false"` 这样的形式。ARC-1 在校验前会规范化这些情况：`null` 和空/纯空白字符串一律视为未提供（所有工具通用），可选布尔值既接受真正的 JSON 布尔值，**也**接受 `"true"/"false"/"1"/"0"/"yes"/"no"`（因此 `signExists="false"` 会被正确存为 `false`，绝不会被反转）。给工具作者的实用建议：**省略**你不需要的可选字段，而不是发送 `""`/`null`；`include` **仅适用于 CLAS**（用于 `update`/`edit_method`/`edit_class_definition`），对其他类型/动作会被忽略；`delete` 只需要 `type` 和 `name`（加上可选的 `transport`）。

**创建时拒绝混合大小写的对象名。** SAP TADIR 在每个版本上都是大写的；混合大小写的名称会造成静默损坏（例如名为 `Zc_MyView` 的 DDLS 在 TADIR 中注册为 `ZC_MYVIEW`，但源码主体仍保留混合大小写，让每个下游工具都困惑）。`SAPWrite(action="create"|"batch_create")` 在预检阶段就拒绝混合大小写的名称，并给出可操作的错误信息。对象*内部*的源码仍然可以使用混合大小写（例如 `define view entity Zc_MyView`）；只有 TADIR 对象名需要大写。

**BDEF 创建：** 使用 SAP 的 `blue:blueSource` XML 格式，内容类型为 `application/vnd.sap.adt.blues.v1+xml`。BDEF 对象以 `type="BDEF"` 创建，并需要一个包含行为定义的 `source` 参数。

**7.52 之前系统的版本门禁。** 若干 ADT 资源在 SAP_BASIS 7.52 之前根本不存在。ARC-1 不直接抛出原始的 `404`（其通用提示会错误地暗示该对象「未找到」），而是在探测完发现信息后提前拒绝并给出版本提示：

| 操作 | 缺失的资源 | 变通方案 |
|-----------|------------------|----------|
| `SAPWrite create type="TABL"/"TABL/DT"` | `/sap/bc/adt/ddic/tables` | SE11。改为通过 `/ddic/structures/` 写源码会把 `DD02L-TABCLASS` 翻成 `INTTAB`，损坏表结构 |
| `SAPWrite create type="DOMA"` | `/sap/bc/adt/ddic/domains` | SE11。引用该域的数据元素也会被一起阻塞 |
| `SAPWrite create type="TTYP"` | `/sap/bc/adt/ddic/tabletypes` | SE11 |
| `SAPWrite create type="ENQU"` | `/sap/bc/adt/ddic/lockobjects/sources` | SE11（在受测的 758/816 系统上存在；在受测的 7.50 上不存在） |
| `SAPWrite create type="ENHO"` | `/sap/bc/adt/enhancements/enhoxhb` | SE19 或 Eclipse ADT（在 758/816 上已公布；在 750 上只有 `enhoxh`） |
| `SAPManage action="create_package"` | `/sap/bc/adt/packages` | SE80 / SE21 |

端点缺失已在两台相互独立的 NW 7.50 系统上验证（一台开发版，一台 ECC EhP8 7.50 SP31 生产系统）；这四项在 S/4HANA 2023 (758) 和 ABAP Platform 2025 (816) 上均存在。结构（`TABL/DS`）、数据元素、功能组、功能模块和 include 在 7.50 上**确实可用**——注意那里的 DDIC 结构源码使用 `define type <name> { … }`，而不是 `define structure`。

这些门禁以 ADT 发现信息为依据，因此从未探测过的会话（例如一次性的 CLI 调用）不会被拦截——它会落到 SAP 自身的错误上。

**DDIC 保存诊断：** 对于 DDIC/RAP 工件（`TABL`、`DDLS`、`DCLS`、`BDEF`、`SRVD`、`SRVB`、`DDLX`、`DOMA`、`DTEL`）的 `SAPWrite` 保存失败，ARC-1 会用结构化诊断信息丰富错误：
- T100 消息标识符/变量（例如 `SBD_MESSAGES/007`、`V1..V4`）
- 可用时提供带行号的细节
- 对基于源码的 DDIC create（`TABL`、`DDLS`、`DCLS`、`BDEF`、`SRVD`、`SRVB`、`DDLX`）尽力给出非激活语法检查输出

这有助于定位确切失败的字段/注解，而不是盲目重试。

**CDS 依赖感知的 CRUD 提示（DDLS）：**
- `SAPWrite(action="update", type="DDLS", ...)` 会追加下游 where-used 影响分组，以及一份具体的重新激活顺序 + `SAPActivate(objects=[...])` 模板。
- `SAPWrite(action="delete", type="DDLS", ...)` 会用阻塞性依赖项丰富依赖类删除失败（例如 DDIC 消息 `039`）。当这些依赖项包含其他 DDLS 对象时，请在选择删除顺序前检查活动的依赖关系。对于互相引用的 DDLS，若后端支持，请在 Eclipse ADT 中同时选中两者并一起删除。
- 删除提示包含针对相互依赖的投影图的环打破指导（去掉重定向/组合子句，激活去掉后的版本，然后再删除）。
- 如果删除提示列出的依赖项刚刚已被删除，请把它当作可能过期的 SAP 活动依赖/索引状态，稍等片刻后重试，再做更彻底的清理。
- 如果 SAP 报告了删除依赖错误但当前的 where-used 结果为空，ARC-1 现在会补充过期活动依赖的提示：在最近的清理之后等待/重试，先激活已恢复/已剥离的源码，然后重新检查引用/锁。
- CDS 提示使用一次未加过滤的 ADT where-used 请求，并对其结果去重。
- 为空的 CDS 结果在 SAP 提供说明时保留其说明；仅有 HTTP 200 并不能证明该搜索被支持。
- 如果后端上 where-used 端点不可用，ARC-1 会保持 CRUD 动作行为不变，只添加一条简短的「影响不可用」说明，而不是让调用失败。

**Blue 框架的包处理：** `TABL` 和 `BDEF` 的 create 调用现在同时在 XML（`packageRef`）和 URL 查询（`_package=<pkg>`）中传递包，并在提供传输请求时一并传递（`corrNr`）。

**CDS 写入前校验：**

- **表实体版本门禁：** `define table entity` 语法要求 ABAP Cloud（BTP）或 SAP_BASIS >= 757 的本地部署 S/4HANA。在更老的系统上，ARC-1 会提前拒绝写入并给出可操作的信息，而不是让 SAP 以通用错误失败。
- **保留字警告：** 像 `position`、`value`、`type`、`data` 这样的 CDS 字段名可能是 CDS 保留字，会造成静默的 DDL 保存失败。ARC-1 会检测这些情况，并附上一条建议性警告（不阻断），提示可改用的替代名称。
- **空的 DDLS 源码：** 读取到一个存在但没有存储源码的 DDLS 时，ARC-1 会返回一条明确的警告，而不是静默的空内容。

**ARC-1 原生的写入前语义提示（TABL）：**

ARC-1 在 abaplint 检查之上叠加了一小组感知版本的 RAP 约定提示。它们只发出 `severity:'warning'`——写入不会被阻断。第一条提示暴露一个已知的草稿表反模式；后续提示将在 `src/lint/pre-write-hints.ts` 中遵循同样的模式。

- **`arc1-tabl-draft-admin-include`：** TABL 源码包含 `include sych_bdl_draft_admin_inc`，但缺少 SAP 规范的带名 include 前缀 `"%admin" : include sych_bdl_draft_admin_inc;`。裸写形式的 include 在大多数版本上仍能在 TABL 级别激活，但按 ABAP 关键字文档 [ABENBDL_DRAFT_TABLE](https://help.sap.com/doc/abapdocu_latest_index_htm/latest/en-US/ABENBDL_DRAFT_TABLE.html) 属于非规范写法，并会在某些草稿场景下破坏 BDEF 绑定。SAP 标准草稿表（例如 `BOTD_TAB_ROOT_D`）全都使用带名形式。该提示会出现在响应的 `warnings` 数组中，带 `rule: 'arc1-tabl-draft-admin-include'`。

**RAP 确定性预检校验：**

- 在对易于触发 RAP 的源码类型（`TABL`、`BDEF`、`DDLX`、`DDLS`）执行 `create`/`update`/`batch_create` 之前运行。
- 阻断存在确定性规则错误的写入（例如：`abap.curr` 缺少 `@Semantics.amount.currencyCode`、无效的 `authorization master ( none )`、在本地部署 7.5x 上不支持的 DDLX scope 注解）。
- 对非致命模式只发出警告级发现（例如：DDLS select 列表中显式写出 client）。
- 按调用覆盖：`preflightBeforeWrite=false`。

**批量创建：**

`batch_create` 通过一次工具调用按顺序创建并激活多个对象。对象按数组顺序处理——把依赖项放在前面（例如域在数据元素之前，TABL 在 DDLS 之前，DCLS 在 DDLS 之后，BDEF 在 CDS 视图之后）。数组中每个对象有：`type`（string，必填）、`name`（string，必填）、`source`（string，可选）、`description`（string，可选），可选的 `package` 和 `transport` 覆盖值，以及可选的 DOMA/DTEL 元数据字段。`FUNC` 条目还接受 `group`、`processingType`、`updateTaskKind` 和结构化的 `parameters`；当所有 FUNC 条目共享同一个功能组时，也可以在顶层一次性提供 `group`。条目级的 `package` 和 `transport` 会覆盖顶层值（对普通对象而言）。内嵌的 `FUNC` 始终继承其 FUGR 的包，因此要么省略它的包，要么使用完全一致的继承值作为断言。

一个批次最多接受 **100 个对象**。接近上限的批次可能耗时数分钟。当客户端请求超时较短时请选择更小的批次，并在重试超时的调用之前读取对象状态。在第一次 create 之前，ARC-1 会检查整个批次的受支持类型、大写名称、重复的对象标识、启用的源码 lint/RAP 检查、AFF 头有效性以及可构造的 create 元数据。包检查包含 FUNC 条目的实际父包；传输预检和 MSAG 请求检查也会在创建前运行。可预测的失败会以不创建任何对象的方式拒绝整个批次。不同的 DDLS 和 BDEF 对象可以同名；对同一个对象重复使用别名则不行。CLAS 和 INTF 共用一个名称空间。功能组结构化 include（以 `L` 开头的 `INCL` 名称）要求带 `group` 的单对象 create。

预检之后 SAP 运行时仍可能失败。执行在第一个失败处停止，并分别记录创建、源码/元数据写入和激活的状态。创建成功但随后写入或激活失败，仍计为已创建的对象。被拒绝或被中断的创建若没有回读，则报告为未知，因为错误并不能证明什么都没被持久化。请用 `SAPRead` 验证，然后显式地续做所需的写入或激活；批次不会覆盖已存在的对象，也不会回滚之前的创建。

成功的批次保持现有的单个文本块。批次预检和执行失败会返回一个人类可读的第一个文本块，外加第二个 JSON 块，内容为 `{ "batch": { "phase", "requested", "created", "creationUnknown", "completed", "failed", "skipped", "results" } }`。每条结果标识其从零开始计的 `index`、`type`、`name`、生效的 `packageName`、`status`、`creation`、`write`、`activation`，以及可选的 `failedPhase`/`error`。创建和写入使用 `not_attempted`、`confirmed` 或 `unknown`；写入还可以是 `not_required`。激活在明确的 SAP 激活错误时还可以是 `failed`。`skipped` 条目未被尝试。Schema/权限拒绝保持常规的错误响应。

消费方应单独检查 `isError`，并在存在第二个块时单独解析它；不要把两个块拼接后当作一个 JSON 值解析。`ARC1_MINIMAL_ERRORS=true` 会在两个块中隐藏源自 SAP 的诊断信息，同时保留阶段和计数信息。人类可读块概括较大的失败；清单保留所有条目并带有有界的诊断信息。未归属到具体条目的激活消息只在人类可读块中出现一次，而条目级错误只描述该对象本身。结果清单中不包含源代码。

**相互依赖对象的延迟激活（`activateAtEnd: true`）：** 默认情况下，每个对象依次经历 创建 → 写入源码 → 激活。这对线性依赖链有效，但当同级对象互相引用时就会失败（例如组合关联的 DDLS，其中父对象的 `composition [0..*] of ZR_CHILD` 引用了尚未激活的子对象）。设置 `activateAtEnd: true` 可在最后一次 `activateBatch` 调用之前先写入非激活草稿。SAP 的激活器会看到所提供的整个图结构。运行时的写入失败仍会中止循环，最终激活只针对已经写入的子集。如果整体激活失败，没有具体错误信息的对象保持 `unknown`；缺少对象级消息并不能证明已激活。已确认和不确定的变更会使受影响的缓存失效，即使整体流程失败也是如此。

<a id="rap-handler-scaffolding"></a>

**RAP 处理器脚手架**

`scaffold_rap_handlers` 从接口 BDEF 推导所需的行为池 `METHODS ... FOR ...` 签名，计算缺失的签名，并可选地创建缺失的本地处理器骨架，同时把声明和空的 `METHOD ... ENDMETHOD` 桩注入行为池类：

- 扫描 `source/main`、`includes/definitions` 和 `includes/implementations` 中的类段
- 在 `autoApply=true` 时，在 `includes/definitions` 中创建缺失的 `CLASS lhc_<alias> DEFINITION INHERITING FROM cl_abap_behavior_handler` 外壳，并在 `includes/implementations` 中创建对应的实现外壳
- 支持干跑列举（`autoApply=false`，默认）和写回模式（`autoApply=true`）
- 有助于从通用的行为池保存错误中恢复，为 action/determination/validation/authorization 处理器生成精确签名

两种脚手架动作在读取可编辑源码并推导变更之前，都会先获取类锁。
预览保持只读；未发生变更的变更调用和仅激活的重跑仍需要加锁。
单独的 include 写入不是原子的：保存或解锁出错后，重试之前请读取
当前的类段；前面的某个 include 可能已经被保存。

```
SAPWrite(action="batch_create", package="ZDEV", transport="K900123", objects=[
  {type:"TABL", name:"ZTRAVEL", source:"define table ztravel {...}"},
  {type:"DDLS", name:"ZI_TRAVEL", source:"define root view..."},
  {type:"DCLS", name:"ZI_TRAVEL_DCL", source:"define role..."},
  {type:"BDEF", name:"ZI_TRAVEL", source:"managed implementation..."},
  {type:"SRVD", name:"ZSD_TRAVEL", source:"define service..."},
  {type:"CLAS", name:"ZBP_I_TRAVEL", source:"CLASS zbp_i_travel..."},
  {type:"SRVB", name:"ZSB_TRAVEL_O4", serviceDefinition:"ZSD_TRAVEL", category:"0"}
])

SAPWrite(action="batch_create", objects=[
  {type:"TABL", name:"ZTRAVEL", package:"ZDEV", transport:"K900123", source:"define table ztravel {...}"},
  {type:"DDLS", name:"ZI_TRAVEL", package:"ZDEV", transport:"K900123", source:"define root view..."}
])

SAPWrite(action="create", type="TABL", name="ZTRAVEL", package="$TMP",
  source="@EndUserText.label : 'Travel'\ndefine table ztravel {\n  key client : abap.clnt;\n  key travel_id : abap.numc(8);\n  description : abap.char(256);\n}")

SAPWrite(action="create", type="DOMA", name="ZSTATUS", package="$TMP",
  dataType="CHAR", length=1,
  fixedValues=[{low:"A",description:"Active"},{low:"I",description:"Inactive"}])

SAPWrite(action="create", type="DTEL", name="ZSTATUS", package="$TMP",
  typeKind="domain", typeName="ZSTATUS",
  shortLabel="Status", shortLength=10,
  mediumLabel="Order Status", mediumLength=20,
  longLength=40, headingLength=55,
  deactivateInputHistory=true)

SAPWrite(action="create", type="SRVB", name="ZSB_TRAVEL_O4", package="$TMP",
  serviceDefinition="ZSD_TRAVEL", category="0")

SAPWrite(action="update", type="CLAS", name="ZBP_I_TRAVELREQ",
  include="implementations",
  source="CLASS lhc_travel IMPLEMENTATION.\nENDCLASS.")

SAPWrite(action="scaffold_rap_handlers", type="CLAS", name="ZBP_I_TRAVELREQ",
  bdefName="ZI_TRAVELREQ", autoApply=true)

# One-shot RAP behavior pool: discover BDEF + scaffold + activate in one call
SAPWrite(action="generate_behavior_implementation", type="CLAS", name="ZBP_DM_PROJECT")

# Same, with preview-only mode (returns the plan, does not write)
SAPWrite(action="generate_behavior_implementation", type="CLAS", name="ZBP_DM_PROJECT",
  dryRun=true, activate=false)
```

`generate_behavior_implementation` 是 Eclipse ADT 的 “Generate Behavior Implementation” Cmd+1 快速修复的可靠等价物。它通过类元数据的 `<class:rootEntityRef>` 元素自动发现 BDEF，交叉校验 MAIN 中的 `FOR BEHAVIOR OF <bdef>` 与 BDEF 中的 `managed implementation in class <class>` 是否一致，为每个必需的处理器搭建脚手架（创建缺失的 `lhc_<alias>` 骨架），在一次有状态锁内写入 CCDEF + CCIMP，并（默认）激活该类。它使用确定性的脚手架，不依赖 SAP 快速修复功能是否可用。


**传输请求行为：**

- **`update` 和 `delete`**：未显式提供 `transport` 时，ARC-1 会自动复用 SAP 对象锁中的更正号。这意味着对可传输对象的写入通常无需手动指定传输请求即可成功。
- **`create` 和 `batch_create`**：未提供传输请求时，ARC-1 会对非 `$TMP` 包执行一次**传输请求预检**。它会调用 SAP 的传输检查端点，以确定是否需要传输请求号：
  - 如果对象已被某个传输请求锁定，ARC-1 会自动使用该传输请求。
  - 如果包是本地包（例如 `$TMP`），则不需要传输请求——创建继续进行。
  - 如果确实**需要**传输请求但没有提供，ARC-1 会返回一条可操作的错误信息，列出已有的传输请求，并引导调用方先使用 `SAPTransport(action="list")` 或 `SAPTransport(action="create")`。
  - 如果预检失败（系统较老、权限不足），ARC-1 会继续执行，由 SAP 处理该错误。

**注意：** 默认不可用（只读模式）。用 `SAP_ALLOW_WRITES=true` / `--allow-writes=true` 启用。默认情况下写访问被限制在包 `$TMP`；要写入其他包，请设置 `SAP_ALLOWED_PACKAGES='$TMP,Z*'`（在 shell 中加引号，避免 `$TMP` 被展开）。

### RAP 服务生成器

`SAPWrite(action="generate")` 在一张数据库表上运行 SAP 自带的 RAP 服务生成器（ADT 的「生成 ABAP 存储库
对象」），一次调用即可创建整套对象栈。`ui-service` 会创建 CDS 视图
实体、行为定义、行为池、草稿表、元数据扩展、服务定义和
绑定（在 SAP_BASIS 7.58 上是 9 个对象；在 8.16 和 BTP 上是 14 个，额外包含访问控制、投影行为
类以及一个 SAP 对象类型和一个节点类型）。`webapi-service` 创建同样的内容，但不含草稿表和
元数据扩展（7.58 上 7 个，8.16 上 12 个）。

```text
SAPWrite(action="generate", generator="ui-service", type="TABL", name="ZTRAVEL", package="$TMP", dryRun=true)
# Rename: keys as in the dry run's "input" (7.58 shown; 8.16/BTP use serviceBindingName)
SAPWrite(action="generate", generator="ui-service", type="TABL", name="ZTRAVEL", package="$TMP",
  source='{"businessService":{"serviceBinding":{"name":"ZUI_TRAVEL_BOOKING"}}}')
```

- **先做干跑。** `dryRun=true` 会执行每一项检查并返回 SAP 计划创建的对象和
  生效的输入；不会创建任何东西。正式运行会把每个计划对象回读，并报告为
  `found`、`missing`、`wrong_package`、`wrong_transport` 或 `unknown`。ARC-1 从不删除任何东西。
- **重命名**写在 `source` 里：一个 JSON，只包含你想改动的干跑 `input` 中的键。
  SAP 未提议的键、`metadata`、表名以及 SAP 自己的簿记字段（`sessionId`、`…Orgn`）
  一律拒绝。
- **安全性。** 必须启用写入，且包必须包含在 `SAP_ALLOWED_PACKAGES` 中；这两项
  都在任何 SAP 请求之前检查，干跑也不例外。本地包（`$TMP`、`$` 开头的包、BTP 的 `ZLOCAL`
  子包）不需要传输请求；会记录变更的包需要一个已存在、可修改
  且通过 `SAP_ALLOWED_TRANSPORTS` 的传输请求（不是任务）。表必须已存在并已
  激活，SAP 的校验必须回答 `OK`，SAP 必须把每个对象都规划为创建，且每个
  计划对象都必须是新的。该运行只发送一次，绝不重放或重定向；任何非
  2xx 的应答都会连同回读结果一起报告为失败。可用
  `SAP_DENY_ACTIONS=SAPWrite.generate` 单独屏蔽该动作。
- **版本。** 已在 SAP_BASIS 7.58 和 8.16 以及 BTP ABAP Environment 上验证；7.50 没有
  生成器，会得到明确的拒绝。在 8.16 上，当默认名称已被占用时 SAP 会提议带后缀的名称，
  因此第二次运行会创建第二套对象栈；在 7.58 上 SAP 的校验会拒绝它。
- **运行之后，**用 `SAPActivate(action="publish_srvb")` 发布绑定，并用
  `SAPRead(type="SRVB", include="service_info")` 检查它。SAP 还会记录一个 `G4BA` 和一个 `SUSH` 对象，
  预览中并不会列出；在可传输包中它们会随请求一起传输。

### 源码前置条件

在编辑已有的文本源码之前，先读 `SAPRead(type=..., name=..., format="editable")`。
它从一个全新、未缓存的开发者视图读取中返回 JSON `{source, sourceHash}`：存在非激活草稿时返回该草稿，
否则返回活动源码。省略 `version`、`method`、`grep` 和
`action`；此模式对完整源码计算哈希，而不是格式化或抽取后的结果。

`edit_content` 要求提供该哈希。其他动作中，省略、null 或空白的哈希会关闭这层保护。写入时把返回的哈希原样作为 `expectedSourceHash` 传入。ARC-1 会获取 SAP 锁，
在不使用缓存的情况下重新读取可编辑源码，
并在写入前比较其 SHA-256。不匹配会拒绝写入并释放锁。请重新读取并核对已变更的源码后再重试；
不要只是拿到一个新哈希就重发过期的替换内容。

```text
SAPRead(type="PROG", name="ZREPORT", format="editable")
// Review source; save the returned sourceHash as H.
SAPWrite(action="edit_unit", type="PROG", name="ZREPORT", unit="process_data",
         source="FORM process_data. ... ENDFORM.", expectedSourceHash=H)
```

支持的类型：`PROG`、`INCL`、`CLAS`、`INTF`、`FUNC`、`DDLS`、`DCLS`、`BDEF`、`SRVD`、`DDLX`、`TABL`。
支持的 action：`update`、`edit_unit`、`add_unit`、`edit_content`，以及 CLAS 的手术类动作。
`TABL` 覆盖数据库表和结构（`TABL/DT`、`TABL/DS`）：可编辑读取对 DDL
源码计算哈希所用的资源，与 `SAPWrite` 为更新解析到的资源完全相同，
因此在写入本应被拒绝的地方（没有 `/sap/bc/adt/ddic/tables/` 的系统上的透明表、
NW 7.50/7.51），读取也会被拒绝。对于类局部方法，
请读取正确的 `include=implementations|testclasses|definitions|macros`，并在写入时使用同一个 include
（或匹配的方法前缀）。哈希覆盖整个该 include。对于功能组
include，请传入相同的 `group`；FUNC 可以自行解析其功能组，也接受显式传入。不受支持的
元数据、服务器驱动、创建/删除以及脚手架操作都会拒绝 `expectedSourceHash`。

**限制：** 除了 `edit_content`，出于兼容性考虑哈希是可选的。不带哈希的写入仍可能覆盖
自更早一次工具调用以来所做的更改；仅靠自动加锁并不能阻止这一点。受保护的单元编辑
还会拒绝其所在源码中其他位置的更改。哈希比较的是精确的 UTF-8 内容，
包括空白和行尾字符；它不记录编辑历史。读取不会持有锁，
也不会预留版本，之后恢复的相同源码具有相同的哈希。缺失的 include
无法通过受保护的写入初始化；必须先让其读取/前置条件成功。

### 预览源码变更

在文本源码的 `update` 或类/过程式编辑中加上 `dryRun=true`，可在写入之前
查看变更。ARC-1 会基于与 `SAPRead(format="editable")` 相同的未缓存可编辑读取，
把动作执行到最终源码这一步（包括在没有 `group` 时对 `L*` include 的功能组解析），
应用相同的拼接与拒绝规则，并运行相同的写入前检查（预检、
lint，以及按需进行的语法检查）。
它不加锁、不写入任何内容、也不激活任何东西。与 `SAPRead` 一样，预览不受
包白名单限制，而写入仍然受限；如果服务器的 `SAP_DENY_ACTIONS` 禁止该类型的 `SAPRead`，
也会在解析对象之前拒绝预览。ARC-1 会在运行语法检查之前校验任何提供的
源码哈希。

响应以 `Dry run for <TYPE> <NAME> — nothing was written.` 开头，随后是
`{"changed", "linesAdded", "linesRemoved", "sourceHash", "resultHash"}`、各项检查输出，以及
统一 diff。行尾会被归一化，末尾的行换行（SAP 保存时丢弃它）也会被
处理，因此单独任何一项都不算变更；两个哈希仍然覆盖确切的字节。拒绝或
无操作的应答（例如某个可见性已经就位）会与写入时的返回
完全一致。

要原样写入预览的变更，请去掉 `dryRun` 重复同一次调用，
并带上 `expectedSourceHash=sourceHash` 和 `expectedResultHash=resultHash`。在 SAP 锁下，写入
会重新读取源码、重建变更，并在源码已变更时
（参见[源码前置条件](#源码前置条件)）或重建出的字节与预览不同时（例如类结构或功能组的原始语言发生了变化）
拒绝写入，不发出 PUT。带不匹配的 `expectedSourceHash` 或 `expectedResultHash` 的
`dryRun` 同样会被拒绝。

```text
SAPWrite(action="edit_method", type="CLAS", name="ZCL_ORDER", method="validate",
  source="METHOD validate. ... ENDMETHOD.", dryRun=true)
// Show the diff for approval; keep sourceHash as S and resultHash as R.
SAPWrite(action="edit_method", type="CLAS", name="ZCL_ORDER", method="validate",
  source="METHOD validate. ... ENDMETHOD.", expectedSourceHash=S, expectedResultHash=R)
```

**限制：** 预览无法批准创建缺失的类 include（写入会在没有前置条件的情况下
创建它），因此会被拒绝。源码预览最多接受 1 MiB 的编辑输入、1 MiB 的建议源码，
以及每个源码、类结构或语法检查响应 1 MiB。diff 有工作量预算和 1,000 行的上限。
完整响应（包括检查结果）必须能放进 64 KiB。如果超出任一上限，ARC-1 会
拒绝这份不完整的预览，且不给出审批哈希。响应不包含结果源码；diff
和可编辑读取共同决定它，而 `resultHash` 锁定 ARC-1 实际发出的字节。保存时 SAP
会把行尾转换为 CRLF、去掉尾部空白并丢弃末尾的行换行，因此在整篇源码的 `update` 之后，
下一次可编辑读取的 `sourceHash` 可能与 `resultHash` 不同；不要用比较
两者来验证写入。

### 替换一小段源码文本

对于本地部署的程序、include 以及 DDIC 表/结构（`TABL`），先读 `format="editable"`，再传入它的 `sourceHash`：

```text
SAPWrite(action="edit_content", type="PROG", name="ZREPORT",
  oldContent="WRITE 'old'.", newContent="WRITE 'new'.",
  expectedSourceHash="<sourceHash from the editable read>")
```

该文本必须恰好匹配一次。如果出现两次，请使用更多上下文文本；使用
`newContent=""` 可将其删除。ARC-1 会在 SAP 锁下检查哈希、校验生成的
源码，并将其保存为草稿。如果源码已变更，请重新读取并重新准备这次编辑。
片段的行尾与源码一致；匹配范围之外的字节保持不变。
对 `TABL` 而言，生成的源码还要通过与整篇源码更新相同的 RAP 预检
（`preflightBeforeWrite=false` 可绕过它）。只要 `edit_content` 可用，TABL 的 `edit_content` 就可用
（`SAP_SYSTEM_TYPE=btp` 时不可用）。

对于 `LZGROUPTOP` 这类结构化 include，编辑和激活可以通过 SAP 搜索找到所属的功能组。
当搜索无法确认归属方时请提供 `group`；U01 式的功能模块
include 永远不会被自动解析。普通的 Z/Y include 无需查询。如果带功能组的写入拒绝了哈希，请用
同一个 `group` 重新读取。

针对具体动作的拒绝是相互独立的：`SAPWrite.update` 不会拒绝 `edit_content`。
使用 `SAPWrite.edit_content` 可只拒绝该动作，使用 `SAPWrite.edit_*` 可拒绝所有编辑动作。

### 过程单元手术

本地部署的 `action="edit_unit"` 可在 `PROG` 或 `INCL` 中替换某个具名的 `FORM…ENDFORM` 或 `MODULE…ENDMODULE` 块，而无需让调用方重发整个程序。`action="add_unit"` 使用同一套加锁读/写生命周期插入一个新块。ARC-1 会检查写入/包门禁，获取 SAP 锁，然后在那同一个有状态会话中读取当前可编辑源码。它使用 SAP 的默认源码版本（存在非激活草稿时用它，否则用活动源码），绕过源码缓存和非激活列表缓存。它用 abaplint 的结构树定位该块，校验所提供块的类型/名称和生成的源码，并在解锁前写入。这保留了加锁之前已完成的周边编辑；校验或读取失败时不会执行 PUT，而 ARC-1 总会尝试解锁。

请传入完整的替换块或新块，这样多行 FORM 签名和 MODULE 方向（`INPUT`/`OUTPUT`）保持明确。两个动作都按单元名大小写不敏感，保留 CRLF 源码文件，不触碰同级单元，也不自动激活。之后请运行 `SAPActivate`。功能组结构化 include 通过 `type="INCL", group="<FUGR>"` 支持；激活它们时使用相同的 `type`、`name` 和 `group`，这样 ARC-1 在每个受支持的版本上都能直接寻址该结构化 include。

```jsonc
{
  "action": "edit_unit",
  "type": "PROG",
  "name": "ZPROG_ORDERS",
  "unit": "PROCESS_ORDERS",
  "source": "FORM process_orders USING iv_force TYPE abap_bool.\n  \" new implementation\nENDFORM.",
  "transport": "DEVK900001"
}
```

要添加一个块，请在 `unit` 中传入它的新名称和完整源码。ARC-1 会追加
到所选源码的物理末尾；它绝不会移动末尾的 `INCLUDE`
语句或已有的单元头。块前后的整行注释（以及空行），
例如 `* --> TAG` / `* <-- TAG` 变更标记，会被原样写入；该单个块之外的任何其他
代码都会被拒绝。只有最外层的空行会被移除；缩进和
内部间距予以保留，行尾与目标一致。`edit_unit` 只替换该
块，所以请把标记保留在其中。已有的名称和不完整的结构会被
拒绝，且不执行 PUT。`SAP_DENY_ACTIONS=SAPWrite.edit_unit` 不会拒绝 `add_unit`；
当两个动作都需要被屏蔽时，请把两者都列出来（或列出 `SAPWrite`）。写入/包门禁
对两个动作都适用。

```jsonc
{
  "action": "add_unit",
  "type": "PROG",
  "name": "ZPROG_ORDERS",
  "unit": "VALIDATE_ORDERS",
  "source": "FORM validate_orders.\n  \" validation logic\nENDFORM."
}
```

名称检查只覆盖这段物理源码，不覆盖它所包含的源码。请选择用于完整处理块的
include（例如 F01 或 O01 include），而不是在另一个块内部被展开的那种。
添加 FORM/MODULE 既不会添加 `PERFORM` 调用，也不会改变屏幕流程逻辑。
请回读草稿并运行 `SAPActivate` 以校验整个程序。当插入依赖于此前的某个已审阅快照时，
请使用 `expectedSourceHash`。

`START-OF-SELECTION` 和 `AT SELECTION-SCREEN` 等事件块有意不支持：abaplint 不把它们暴露为有界的结构节点，因此基于名称的替换无法提供同等的安全保证。`FUNC` 同样不在范围内，因为每个功能模块都已有专用的 `/source/main` 资源，其中只包含该功能模块。

### 类段手术

[议题 #303](https://github.com/arc-mcp/arc-1/issues/303)。四个节省 token 的 `SAPWrite` 动作，用于编辑全局 ABAP 类而无需重发完整的 `/source/main` 主体。它们都要求 `type=CLAS`，并使用 SAP 已有的 `/sap/bc/adt/oo/classes/{name}/objectstructure` 端点定位要拼接的精确行范围——无需在客户端解析现有 ABAP 源码。

类手术的支撑模式：锁定类 → 必要时读取最新的可编辑源码和对应的 `/objectstructure` → 拼接 → PUT → 解锁。这些读取绕过源码缓存和非激活列表缓存，保留加锁之前已完成的草稿更改。不自动激活。随后由调用方运行 `SAPActivate`。对于 `edit_class_definition include=...`，ARC-1 直接整体替换类局部 include，并在 PUT 之前于同一个父类锁下自动初始化缺失的 include。

#### `action="edit_class_definition"` —— 整体替换 DEFINITION 块

不带 `include=` 时，只发送新的全局 `CLASS … DEFINITION … ENDCLASS.` 块（一个 20 个方法的类通常约 10–80 行）。ARC-1 会获取现有的 `/source/main`，把新的 DEFINITION 拼接到旧定义之上，再 PUT 回去。IMPLEMENTATION 块被原样保留。如果你在新的 `CLASS` 声明正上方包含 ABAP Doc（`"!`），它会替换所附的旧类文档；否则保留现有的类文档。

带 `include=definitions|implementations|macros|testclasses` 时，发送该局部 include 的完整替换主体。对于 ABAP Unit 测试，请指定 `include="testclasses"` 并编写本地 `ltc_*` 类；ARC-1 会在首次写入时自动创建缺失的 CCAU include。

**拒绝策略。** 在 PUT 之前，ARC-1 会把新的 DEFINITION 与当前类结构做差异比对。如果该差异会产生无法激活的草稿，调用会被拒绝，并给出指向正确工具的结构化错误：

- 新增了具体方法，但 IMPLEMENTATION 中没有对应的 `METHOD …. ENDMETHOD.` 块 → 「请使用 `add_method`」。
- 删除了某个方法，但 IMPLEMENTATION 中仍留有孤立的 METHOD/ENDMETHOD 块 → 「请使用 `delete_method`」。

对称性检查的豁免项（无需 IMPLEMENTATION）：`ABSTRACT METHODS`、`EVENTS`、`INTERFACES`、`ALIASES`。对于带 `include=` 的写入（CCDEF），拒绝策略会被跳过——不做跨 include 校验；请依靠 `SAPActivate` 来发现破坏。

```jsonc
// Drop FINAL from a class without touching any method
{
  "action": "edit_class_definition",
  "type": "CLAS",
  "name": "ZCL_ORDER",
  "source": "CLASS zcl_order DEFINITION PUBLIC CREATE PUBLIC.\n  PUBLIC SECTION.\n    METHODS process RETURNING VALUE(r) TYPE abap_bool.\n  PRIVATE SECTION.\n    DATA mv_id TYPE string.\nENDCLASS."
}
```

#### `action="add_method"` —— 原子地插入 DEFINITION + IMPLEMENTATION

在一次 PUT 中同时插入一条 METHODS 子句和一个空的 `METHOD <name>. ENDMETHOD.` 桩。默认目标是 `visibility=public`。目标段标题必须已经存在；如果缺失，ARC-1 会拒绝并提示先用 `edit_class_definition` 添加该段。

```jsonc
{
  "action": "add_method",
  "type": "CLAS",
  "name": "ZCL_ORDER",
  "method": "METHODS greet IMPORTING who TYPE string RETURNING VALUE(r) TYPE string.",
  "visibility": "public"
}
// → inserts METHODS greet ... in PUBLIC SECTION + empty METHOD greet. ENDMETHOD. in IMPLEMENTATION
```

传入 `abstract: true` 可跳过 IMPLEMENTATION 桩（用于抽象类中的 `METHODS x ABSTRACT.`）。

对于继承来的接口方法，请传入一个重定义子句，例如
`METHODS /IWBEP/IF_MGW_APPL_SRV_RUNTIME~GET_STREAM REDEFINITION.`（可选用
`FINAL REDEFINITION`）。保持 `visibility="public"`，并把 `abstract` 留为 false。
ARC-1 会插入声明和一个空实现；用
`edit_method` 填充方法体，然后激活。
SAP 会检查父类确实提供了
可重定义的方法。`edit_class_definition` 在检查缺失或孤立的实现时也会识别这些限定名。
像 `ZIF_SERVICE~/NS/RUN` 这样的命名空间组件也会被识别，但
abaplint 目前拒绝该语法。对于合法源码，请使用按次调用的
`lintBeforeWrite: false` 覆盖，并用 SAP 语法检查和激活来验证。

不要对类通过 `INTERFACES` 自行实现的接口使用 `REDEFINITION`。
任何缺失的方法体请用整篇源码的 `SAPWrite(action="update")` 补充，
并保留现有代码；`edit_method` 只能替换已经存在的方法体。

#### `action="edit_method_signature"` —— 替换一条 METHODS 子句

对方法声明做一次范围替换。IMPLEMENTATION 块不被触碰——任何主体不兼容都会在 `SAPActivate` 时暴露，与现有 `edit_method` 契约相同。在新的 `METHODS` 子句正上方包含 ABAP Doc（`"!`）可替换其所附文档；省略它则保留当前文档。

```jsonc
{
  "action": "edit_method_signature",
  "type": "CLAS",
  "name": "ZCL_ORDER",
  "method": "process",
  "source": "    METHODS process IMPORTING force TYPE abap_bool DEFAULT abap_false RETURNING VALUE(r) TYPE abap_bool."
}
```

#### `action="delete_method"` —— 原子地删除 DEFINITION + IMPLEMENTATION

在一次 PUT 中同时删除 METHODS 子句和 METHOD…ENDMETHOD 方法体。ABSTRACT 方法（无 IMPL）只删除 DEFINITION 行。

> ⚠️ **破坏性操作 —— 会丢弃方法体。** 不要用 `delete_method` + `add_method` 来改变方法的可见性：那会重建一个空桩并丢失实现。请改用 [`change_method_visibility`](#actionchange_method_visibility-在段之间移动方法保留方法体)，它只移动声明而不动方法体。

```jsonc
{
  "action": "delete_method",
  "type": "CLAS",
  "name": "ZCL_ORDER",
  "method": "deprecated_helper"
}
```

#### `action="change_method_visibility"` —— 在段之间移动方法（保留方法体）

把某个方法的 METHODS 子句从当前可见性段移动到目标段（`public` / `protected` / `private`）。与其直接相连的 ABAP Doc（`"!`）会随它一起移动；空行和普通注释标记着边界。它只改动 **DEFINITION**——IMPLEMENTATION 块（方法体）被原样保留。这是改变可见性的安全、节省 token 的方式：只发送方法名 + 目标段，而不必重发整个 DEFINITION（`edit_class_definition`），也避免了 `delete_method` + `add_method` 的数据丢失。

- 接口方法的重定义必须保持 public；移到 protected/private 会在保存前被拒绝。
- 幂等：如果方法已经在目标段中，则不做任何事（不写入）。
- SAP 标记为 `REDEFINITION` 的方法必须保留其继承来的可见性；移动它们会在保存前被拒绝，即使带 `lintBeforeWrite=false` 也是如此。如果现有草稿位于错误的段中，请检查父类声明并用 `edit_class_definition` 修正定义。
- 目标段标题必须已经存在；如果不存在，ARC-1 会拒绝并提示先用 `edit_class_definition` 添加它。

```jsonc
{
  "action": "change_method_visibility",
  "type": "CLAS",
  "name": "ZCL_ORDER",
  "method": "process",
  "visibility": "private"
}
// → METHODS process … clause moves from its current section to PRIVATE SECTION;
//   METHOD process. … ENDMETHOD. body in IMPLEMENTATION is untouched.
```

#### 跨版本说明

已在 a4h（S/4HANA 2023，内核 7.58）上端到端实测验证。底层的 `/objectstructure` 端点在 NW 7.50 SP02 上同样可用（读取已验证）；在该版本上方法被拆分到 `CLAS/OO`（定义）+ `CLAS/OM`（实现）元素中，并由解析器按名称合并。在未打补丁的 NW 7.50 开发版上写入可能触发 [SAP Note 2727890](https://launchpad.support.sap.com/#/notes/2727890)「ADT: fix unstable adt lock handle」——这是一个影响所有 ADT 写入的系统级缺陷，与本功能无关；ARC-1 会检测 423 状态码并给出提示。

### 技术表设置

`TABL/DTT` 读取并更新透明表的独立加锁设置。
在受测的 SAP_BASIS 758、816 和 BTP ABAP 920/921 上可用；在受测的 750 上不可用。
表的实际所属包决定更新和激活权限。

```javascript
SAPRead(type="TABL/DTT", name="ZORDERS")
SAPWrite(action="update", type="TABL/DTT", name="ZORDERS",
  source='{"dataClass":"APPL1","sizeCategory":2}')
SAPActivate(type="TABL/DTT", name="ZORDERS")
```

更新用的 `source` 是一个非空的部分 JSON 对象。请根据所选设置来构造它。支持的字段：

| 字段 | 取值 |
|-------|--------|
| `dataClass` | 原生数据类，例如 `APPL0`、`APPL1`、`APPL2`；SAP 会校验其含义 |
| `sizeCategory` | 整数 0–9 |
| `loggingEnabled` | `true` / `false` —— 「记录数据更改」；需要原生字段 |
| `loadUnit` | `"P"`（Page Preferred），用于已激活的列式存储表且其原生加载单元为空或已经是 `"P"` |
| `buffering.allowed` | `N` 禁止、`A` 允许但关闭、`X` 开启 |
| `buffering.type` | `""` 无、`P` 单记录、`G` 通用、`X` 完整 |
| `buffering.areaKeyFields` | 通用缓冲的前导键字段数量；否则为 0 |

请把彼此一致的缓冲设置一起发送，例如
`{"buffering":{"allowed":"X","type":"G","areaKeyFields":1}}`。
省略的字段、只读字段以及更早的非激活更改都会被保留。
保存不会激活，也不会校验每一项 SAP 约束。激活会应用
整份待处理的设置文档并验证其结果状态。新表
需要先执行 `SAPActivate(type="TABL", ...)`；设置不能独立创建/删除。
显式的 `version="active"`/`"inactive"` 读取会拒绝 SAP 返回的不同版本；省略 `version` 时
优先选择任何待处理的草稿（包括其他用户的草稿），
活动设置作为原生回退。

例如，`source='{"loggingEnabled":true}'` 会在激活后启用该表标志。
真正记录数据更改还需要系统配置文件参数
[`rec/client`](https://help.sap.com/saphelp_ewm900/helpdata/en/4d/b6a69336311dcee10000000a42189c/content.htm)；
ARC-1 不会修改该参数。日志设置的更新已在 SAP_BASIS 758 上验证。

对于 `source='{"loadUnit":"P"}'`，请在工作中的 `SAPRead` 里检查顶层
`storageType: "C"` 以及为空或为 `"P"` 的加载单元。加载单元已经设置时重复提交不会破坏该原生元素。
其他提供的设置仍会生效，并且如果文档不需要任何改动，ARC-1 会跳过保存。保存之后，
请单独激活 `TABL/DTT`
并读取 `version="active"` 以验证变更。存储类型是只读的。

`P` 是 SAP 的 Page Preferred [加载单元](https://help.sap.com/doc/abapdocu_latest_index_htm/latest/en-US/ABENDDIC_DATABASE_TABLES_LOAD_UNIT.html)。SAP 在创建数据库表时应用首选的加载单元，
因此已存在的表会保留当前的加载单元。

<a id="class-text-symbols"></a>

### 文本元素

通过 ADT 的 textelements 服务读取和写入对象的**文本池**。共三个子对象，
各有自己的媒体类型：`symbols`（带编号的 `'Text'(001)` 字面量）、
`selections`（报表的选择文本——即
`PARAMETERS`/`SELECT-OPTIONS` 旁的标签）和 `headings`（列表标题和列标题）。写入支持类的 `symbols`，以及
`PROG` 和 `FUGR` 的全部三个部分。选择文本要求程序/功能组源码中有选择屏幕字段。

```
SAPRead(type="CLAS", name="ZCL_ORDER", include="text_symbols")      — class text symbols
SAPRead(type="TEXT_ELEMENTS", name="ZHU_CREATE", objectType="PROG") — whole program pool
SAPRead(type="TEXT_ELEMENTS", name="ZHU_CREATE", objectType="PROG", include="selections")

SAPWrite(action="edit_text_symbols", type="CLAS", name="ZCL_ORDER",
         source="@MaxLength:20\n001=Order\n\n@MaxLength:30\n002=Order created\n")

SAPWrite(action="edit_text_symbols", type="PROG", name="ZHU_CREATE", textPart="selections",
         source="P_LGNUM=Warehouse\nP_WRKST=Work center\n")
```

- **正文格式：** `symbols` —— 每个符号一行 `@MaxLength:NN`，然后是 `NNN=text`，用空行
  分隔（共享或缺失的 `@MaxLength` 会被拒绝，返回 `406 "Text elements contain errors"`）。
  `selections` —— 每个字段一行 `PARAM=text`；`=` 之后的文本限制为 30 个字符，
  包括提供的字典标签。保留前面的 `@DDICReference` 行以保留字典引用；
  `PARAM=?...` 表示没有维护文本。`headings` —— `listHeader=` 加上 `columnHeader_N=` 行。
  SAP 会校验这些格式和长度。
- **替换而非合并：** 每次写入都会替换所选部分的全部内容。请先读取它，
  并保留任何你想留下的条目。结果中会列出被移除的文本和字典引用，
  并已在写锁下通过读取得到验证。请从之前完整的部分中恢复它们；重新读取无法恢复被移除的值。
  其他部分保持不变。显式的 `source=""` 会清空所选部分；省略/null 的 source 会被拒绝。
  不要把整池读取中的 `=== part ===` 标记当作 source 发送——请改用 `include=` 单独读取各个部分。
- **写入并请求激活整个文本池。** 这也会激活对
  其他文本部分的待处理编辑；它们的内容会被保留。无关的源码草稿保持非激活状态。如果一个 PROG
  从未被激活，请最后执行 `SAPActivate(type="PROG", name="...")` 来激活其文本。
  如果文本池激活失败，写入会返回错误；已保存的文本池可能仍处于非激活状态。
  在收到激活响应后，ARC-1 会读取文本池元数据并报告「已激活」「仍非激活」
  或「未验证」状态。非激活的 CLAS/FUGR 文本池和未验证状态会返回错误，同时
  保留已知的保存结果。在再次写入之前请在 ADT 中检查文本池或让用户参与；按部分读取
  无法确定文本池的状态。对一个已经为空且明确处于活动状态的 CLAS/FUGR 文本池执行完全空的 symbols 写入时，
  会在其锁下被跳过：否则 SAP 可能留下一个空的非激活文本池。已有的非激活草稿永远不会被跳过。
  定义所引用的符号可以消除 ATC 提示 *“Text symbol NNN not defined”*，而仅仅使用 `'Text'(001)` 字面量
  则会留下该提示；维护 `selections` 才能防止报表的选择屏幕显示原始的
  参数名。
- **删除带非激活文本池的 PROG 或 FUGR：** SAP 在删除其归属对象后可能留下一个单独保存的
  文本池草稿；重新创建同名对象会继承这个孤儿。
  `SAPWrite(action="delete")` 会锁定归属对象及其文本池，然后检查显式的
  非激活文本池元数据。非激活的文本池会阻止删除：请与其作者一起审阅它，
  并在重试前显式激活它。删除永远不会自动激活草稿；
  调用方的非激活对象列表无法确定不存在其他用户的草稿。
  新程序需要先完成首次归属激活才能删除。如果其源码无法编译
  而你打算丢弃它，请替换为 `REPORT <name>.`、激活，然后再删除。如果 SAP 在激活后仍留下一个空的 FUGR
  文本池处于非激活状态，请停止操作并让用户介入；没有经过验证的自动修复方案。干净的文本池和仅含源码的
  草稿可以在两个锁都保持持有的情况下删除。如果缓存的发现信息无法定论，
  删除会在持有归属锁的会话中做一次发现读取（最多五秒）。只有一份有效的、列出了该程序或功能组集合的目录
  才能确定其文本池集合不存在，从而允许仅删除归属对象（例如在 7.50 上）。没有该 API 时，
  在 SAP GUI 中保存的非激活文本草稿无法检查。发现信息无法定论和已公布服务失败都会保留文本池保护。
  要恢复较老的 PROG 孤儿，请重新创建并激活该程序，然后再删除。对于 FUGR
  孤儿，恢复取决于文本池状态；不要假设再激活一次就能修好它。
- **受发现机制约束。** CLAS 符号已在 758、816 和 BTP ABAP 上验证；PROG/FUGR 是
  本地部署的对象类型。该服务在受测的 NW 7.50 系统上
  不存在。集合的存在不要求已公布 Accept 类型。
  旧版发现目录读取使用客户端/语言标头。在 `SAP_DISABLE_SAML=true` 时，ARC-1 保留
  现有的 URL 绕过；在该模式下仍不支持依赖查询参数的 7.40 发现。
  当发现信息已加载时，ARC-1 会报告服务不可用，
  而不调用那个损坏的旧端点。没有发现信息时，SAP 实际返回的错误会浮现出来。
- **读取：** `objectType` 默认为 `PROG`；对这些对象请显式使用 `CLAS` 或 `FUGR`。
  整池读取会标出受支持部分的非空原始正文。SAP 可能返回空值的
  标题占位符。按部分的单独读取保留原始正文，并使用所请求部分的媒体
  类型。分段输出会附加一条提示，提醒按部分单独读/写并从写入 source 中去掉这些标记。
  某个部分失败会导致整次读取失败；HTTP 406 可能表示源码解析/一致性错误。
- **类的各部分：** 整类读取只获取 `symbols`。显式的 `include=selections` 或
  `include=headings` 读取返回 SAP 的原始响应（在已验证的系统上是空的选择正文和标题
  占位符）。类的写入仍然限于 `symbols`；尝试
  写入 `selections` 或 `headings` 会在 HTTP 请求之前被拒绝。

已在 A4H/758 上端到端实测验证：类符号，以及一次性的 `$TMP` 程序和功能组
选择屏幕（含符号、选择文本和标题）。测试覆盖了立即回读、
替换/清空、未变的同级部分、被拒绝的畸形正文、后续成功的
写入以及清理。

---

### 本地 IAM 业务目录与应用创建

`SAPWrite(action="create", type="SIA1", name="ZEXAMPLE_BC", package="ZLOCAL_DEMO", description="Demo catalog")` 在单目标 BTP ABAP Environment 连接上创建一个业务目录。ARC-1 会校验 SAP_BASIS 921 SP03 以及软件组件 `ZLOCAL` 中一个禁用变更记录的开发包。SAPWrite 返回成功之前，SAPRead 会校验新的目录 ID 和包。本地发布和删除请使用 SAP ADT。

在相同的包和版本检查下，`type="SIA6"` 会创建一个外部 IAM 应用（`EXT`）。ARC-1 会校验其存储的应用 ID、类型、包，以及为空的服务、授权和限制。初始发布状态由 SAP 设置。

对于 `type="SIA7"`，请提供一个新的分配名称和一个 JSON `source` 字符串，例如 `{"catalogId":"ZEXAMPLE_BC","appId":"ZEXAMPLE_EXT"}`。该目录必须尚未发布，外部应用必须没有服务、授权和限制。三个对象必须共享同一个已校验的本地包。ARC-1 会锁定两个被引用的对象，重新检查归属，然后校验已存储的分配和目录的成员列表。SAP 要求在创建时提供技术描述，并把它从存储的分配中省略。ARC-1 提供分配名称并返回两个被引用的 ID。SAP 可能在两次调用之间改变目录的发布状态。如果目录已经发布，ARC-1 会拒绝这条创建路径。请在 ADT 中检查目录及其本地发布状态。

## SAPActivate

激活 ABAP 对象。支持单对象激活或批量激活。

激活操作有五分钟的客户端预算，由初始请求、预审计确认和任何 ED064 回退共享。超时或取消会留下完成状态未确认；SAP 可能仍在继续工作。请先检查 `SAPRead(type="INACTIVE_OBJECTS")`，并用 `force_refresh=true` 读取该对象，然后再发起下一次激活。仅凭定义处于激活状态并不能证明依赖项的生成已经结束。ARC-1 在可用性错误或数据库会话错误之后不会重放激活。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 否 | `activate`（默认）、`publish_srvb` 或 `unpublish_srvb`。发布/取消发布会让一个 SRVB OData 绑定变为可用/不可用。 |
| `name` | string | 否 | 对象名称（用于单对象激活） |
| `type` | string | 否 | 对象类型（`PROG`、`CLAS`、`DDLS`、`DDLX`、`BDEF`、`SRVD`、`SRVB` 等） |
| `group` | string | 否 | `FUNC` 的父功能组或结构 `INCL` 的父程序；省略时会查找。也可以按批次条目分别设置。 |
| `version` | string | 否 | SRVB 发布/取消发布的服务版本（默认 `0001`）。 |
| `service_type` | string | 否 | SRVB 发布/取消发布的路由用 `odatav2` 或 `odatav4`；省略时从绑定元数据自动识别。 |
| `preaudit` | boolean | 否 | 向 SAP 请求激活前审计（默认：`true`）。设为 `false` 可跳过预审计以加快激活。 |
| `objects` | array | 否 | 批量场景：待一起激活的 `{type, name, group?}` 对象数组 |

不支持的对象类型会在 ARC-1 联系 SAP 之前中止单对象或批量激活。单个对象省略 type 时使用程序路由。

对于对象之间存在依赖的 RAP 技术栈，请使用批量激活（DDLS、BDEF、SRVD、DDLX、SRVB 必须一起激活）。批量响应包含每个对象的状态（`active`、`requested`、`warning`、`error`、`unknown`）。整体失败之后，没有自己错误的对象仍为 `unknown`；SAP 也可能取消了它们的激活。消息与对象 URI 或其源码/包含路径匹配，全局消息则单独出现。重试前请先读取处于激活/非激活状态的源码，再选择要重试的对象。

程序 `INCL` 在其主程序中激活：当包含元数据恰好指定一个主程序时，该主程序通过 `?context=` 传入（否则 SAP_BASIS 7.50 会拒绝并提示 "Select a master program"；7.58 和 8.16 会自行选定）。新的 include 和它的新主程序可以在一个批次里一起激活（也可以配合 `SAPWrite action="batch_create"` 和 `activateAtEnd: true`；不带它时每条记录在写入后立即被激活，因此第一次激活会失败，批次会在第二个对象创建之前停止）。一个 include 对应多个主程序时会原样发送，SAP 会拒绝它（7.58/8.16："used in multiple master programs"）；请改为激活其中一个主程序。

使用 `type="REPT"`（或原生别名 `PROG/PX`）来激活已有的程序文本池草稿，包括 `SAPRead(type="INACTIVE_OBJECTS")` 列出的草稿。它单独针对文本池（而不是程序源码）进行，支持单对象或批量激活。结果会显示 `requested`：如果该程序从未被激活，请先用 `SAPActivate(type="PROG", name="...")` 激活它的文本。会检查文本池的实际所属包，没有 ADT 文本元素服务的系统会被拒绝。普通的 `edit_text_symbols` 写入已经会自动请求文本池激活。

对于失败的 `DDLS` 激活，ARC-1 会追加 CDS 依赖影响分类，以及由使用位置结果推导出的具体批量重新激活模板。

对于失败的 `TABL` 激活（表和结构，单个、批量和 `SAPWrite batch_create`），SAP 通常只报告 `Nametab for table … cannot be generated`。此时 ARC-1 会在对象自己的 `/ddic/tables/` 或 `/ddic/structures/` URI 处检查非激活草稿，并追加指明字段、行号和列号的那些消息，跳过该对象激活时已经报告过的文本。该检查只补充 SAP 的逐对象状态，绝不改变它。如果检查无法运行，则返回原始激活错误并附一条简短说明。设置 `ARC1_MINIMAL_ERRORS=true` 时会跳过该检查。在 `SAPWrite update` 上使用 `checkBeforeWrite=true`，可以在保存前对提议的 TABL 源码执行同样的检查。`TTYP` 和 `DTEL` 不这样检查：它们的激活消息本身已经指明了原因。

在解析为 BTP 的目标系统上，版本 `0001` 的 OData V4 UI 绑定若返回缺少入站服务的英文原始错误，会触发一次全新的激活元数据读取。明确的已发布状态说明该绑定已经发布；未发布或未知状态仍是错误，并附带指引。SAP 的原始消息会保留。没有延迟、没有自动二次发布、没有激活或依赖修复。未能解析的目标类型不符合条件；仅凭 bearer 认证不足以作为 BTP 的证据。在决定是否再次发布之前，请检查未发布的绑定及其入站服务依赖。

所有 `publish_srvb` 调用（包括 V2/本地部署的调用）在可用性错误或数据库会话错误之后都不会自动重放 HTTP。429、5xx 或网络失败会留下完成状态未确认：请用 `SAPRead(type="SRVB", name="…")` 检查状态，然后再发布一次。最小错误模式保留 HTTP 状态码和请求关联指引，同时隐藏 SAP 细节。现有的认证/CSRF/内容协商处理保持不变：发布 POST 上的 403 仍会刷新 CSRF token 并重发一次，即使该 403 有其他原因。因此一次发布调用中仍可能包含多次协议发送。取消发布保持其现有的重试策略；激活同样按上文所述禁用了瞬态重放。

**示例：**
```
SAPActivate(type="CLAS", name="ZCL_ORDER")
SAPActivate(type="REPT", name="ZREPORT")
SAPActivate(type="INCL", name="LZFGTOP", group="ZFG")
SAPActivate(objects=[{type:"DDLS",name:"ZI_TRAVEL"},{type:"BDEF",name:"ZI_TRAVEL"},{type:"SRVD",name:"ZSD_TRAVEL"}])
SAPActivate(action="publish_srvb", type="SRVB", name="ZUI_TRAVEL_O4", service_type="odatav4")
```

**注意：** 默认不可用（只读模式）。用 `SAP_ALLOW_WRITES=true` / `--allow-writes=true` 启用。

---

## SAPNavigate

代码导航：查找定义、引用（使用位置）、代码补全和类层次结构。

[实验性 `relations` 动作](live-relations.md)为限定类型的 ABAP 对象类型增加了有界的关系网络。除非被拒绝或 SAP 发现机制已经确定该能力不存在，否则它会自动列出。调用仍需要确切的发现证据。下面的现有动作保持不变。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `definition`、`references`、`completion` 或 `hierarchy` |
| `uri` | string | 否 | 对象的源码 URI。对 `references`，如果提供了 `type`+`name` 则可省略。 |
| `type` | string | 否 | 对象类型（PROG、CLAS、INTF、FUNC 等）—— `references` 中 `uri` 的替代项。 |
| `name` | string | 否 | 对象名称 —— `references` 中 `uri` 的替代项。 |
| `objectType` | string | 否 | 对 `references`：只保留该 ADT 类型的结果，斜杠格式（`CLAS/OC`、`PROG/P`、`FUGR/FF`）。只有前缀（`CLAS`）匹配所有子类型。始终在本地过滤。 |
| `packages` | string[] | 否 | 对 `references`：1–20 个精确的包名，例如 `["$TMP"]。` 不支持通配符或隐式子包。 |
| `detail` | string | 否 | 对 `references`：`objects`（默认）、`positions` 或 `snippets`。详情最多展开 10 个原生节点。 |
| `maxResults` | number | 否 | 对 `references`：最大条目数（默认 100，最大 1000）。`total` 统计过滤条件下的每一条匹配。 |
| `line` | number | 否 | 行号（从 1 开始）。对 `references`，与 `column` 一起使用：搜索该位置的符号。 |
| `column` | number | 否 | ADT 游标列号（从 0 开始的整数） |
| `source` | string | 否 | 当前源码 |

**实验性 relations 参数（可用时）：**

在单目标标准模式下自动出现，除非 `SAP_DENY_ACTIONS` 或发现机制确定该能力不存在。这些行是对上表的补充或限定；现有动作行为不变。其他动作上的严格客户端「仅关系」占位符会被忽略。

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `definition`、`references`、`completion`、`hierarchy` 或 `relations`（可用时） |
| `type` | string | relations 必填 | `CLAS`、`INTF`、`DDLS`、`DCLS`、`TABL`、`TTYP`、`DTEL`、`DOMA`、`PROG`、`INCL`、`FUNC`、`FUGR`、`VIEW`、`ENHO`、`ENHS`、`MSAG`、`BDEF`、`SRVD`、`TRAN`、`SHLP`、`SKTD`、`ENQU`、`TYPE`、`EVTB`、`DSFD`。只有 BAdI 实现/spot 子类型对 ENHO/ENHS 是限定的。参见[类型专属限制](live-relations.md#合格的对象类型)。 |
| `name` | string | relations 必填 | 根对象名称，包括带命名空间的名字，例如 `/BOBF/CL_FRW_FACTORY`。 |
| `direction` | string | 否 | 对 `relations`：`outgoing`（默认，依赖）或 `incoming`（使用）。 |
| `depth` | integer | 否 | 对 `relations`：展开深度，1–3（默认 1）。原生边不能确定精确的调用距离。 |
| `maxResults` | integer | 否 | 对 `relations`：返回的最大节点数，含根节点，1–100（默认 50）。 |
| `expandPackages` | string[] | 否 | 对 `relations`：最多 8 个精确的包名，控制更深的展开。边界节点仍可见；不支持通配符。 |

对于 `relations`，只使用 `action`、`type`、`name` 以及上面那四个可选参数。其他导航参数（`uri`、`objectType`、`line`、`column`、`source`）会被拒绝。覆盖范围限制和示例见[实验性指南](live-relations.md)。

**references 动作（使用位置）：** 使用 SAP 的 Where-Used API，返回带包信息的引用条目。主端点不可用时，普通查找回退到较简单的引用 API。仅缺少原生范围端点本身并不要求这种回退。

返回的是一个分页信封 —— `{total, countMeaning, shown, truncated, hint?, searchedFor?, warning?, scopeFiltering?, usageDetails?, references}` —— 因为使用位置是无界的：`CL_ABAP_TYPEDESCR` 有 6,664 处引用（约 968K tokens，是上下文窗口的好几倍）。**`total` 统计的是分页前匹配的引用条目数，不是不同的使用者对象数，也不是运行时调用数。** `countMeaning` 字段明确说明了这一点。树/容器行以及指向同一个对象的多条引用都可能出现；即使页面既未截断也为空，也不能证明结果在全系统范围内是完整的。如果可选的接口实现者增强失败，原生结果会保留并附带一条 `warning`。没有 warning 并不能证明增强已经执行，也不能证明结果是完整的。

当发现机制声明了原生范围能力（在 2025 和 BTP 上已验证）时，`packages` 使用原生范围。否则包过滤在本地进行，完整的原生结果仍会跨线传输。`scopeFiltering` 对按包过滤的请求报告 `server` 或 `client`。`objectType` 过滤和分页始终在本地进行；仅按对象类型的查找保持现有的请求路径。包过滤会排除包容器行。可选的接口实现者增强会被跳过并给出 warning，因为该查找不提供包名。

`detail="positions"` 或 `"snippets"` 会增加 `usageDetails.usages`：对象、组件、URI、位置以及 SAP 的原始 `matches`（访问/等级）。Snippets 还包含最多 1,000 个字符的代码行，被截断时带 `snippetTruncated`。方法位置可以是相对于所命名组件的；请把 URI 和组件一起使用，不要把每一行都当作整个类的源码行。Snippets 来自 SAP 的工作区源码，其中可能包含未激活的编辑，与索引中的源码不同。

详情在一次请求中最多展开 10 个原生标识符。`identifiersAvailable`、`identifiersExpanded`、`unexpandedEntries`、`shown` 和 `truncated` 公开了这些限制；没有标识符的条目仍留在对象列表中，但无法展开。`identifiersWithoutUsages` 统计 SAP 未返回任何使用条目的已展开节点数。`maxResults` 限制每个返回列表的长度。原生请求序列有 30 秒的截止时间、8 MiB 的元数据预算，以及单独的 2 MiB snippet 预算。预算不足或授权失败会返回错误。缺少 snippet 能力会被明确报告；ARC-1 不会通过扫描源码来猜测使用位置。

没有位置时，`references` 搜索整个对象。带上 `line` 和 `column`（两者都是，ADT 游标坐标：行从 1 开始，列从 0 开始）时，会搜索 `uri` 背后源码中该位置的符号，例如某个类中的一个方法；`type`+`name` 的位置指向主源码。ARC-1 把游标作为 URI 片段 `#start=<line>,<column>` 发送，替换 `uri` 中已有的片段。当游标不在标识符上时，SAP 会静默地搜索整个对象。因此搜索会在 SAP 提供结果描述时返回 `searchedFor`：SAP 的结果描述，原文照录，说明搜索了什么，例如 `References for: /SCWM/CL_TM - CLEANUP (Method) [SID]`，或回退之后的 `References for: /SCWM/CL_TM (Class) [SID]`。措辞随版本而变。如果 SAP 省略该描述（包括在较旧的回退端点上），一条 `warning` 会说明无法确认所搜索的符号。没有给出坐标时，直接提供的 URI 片段会被保留。限定片段的搜索返回原生引用，不添加来自 SEOMETAREL 的整个接口实现者，除非 SAP 明确报告回退到该 URI 原始对象且 `referencedObjectIdentifier` 为空。标识符缺失或非空都会保持结果仅限原生：实现关系并不能证明对所选成员或源码中提到的另一个类型存在引用。

**hierarchy 动作：** 通过 `SEOMETAREL` 返回类继承链：超类（或 null）、实现的接口以及直接子类。需要 `name` 参数（类名）。它需要表预览（`SAP_ALLOW_DATA_PREVIEW=true` + `data` 作用域）或自由格式 SQL（`SAP_ALLOW_FREE_SQL=true` + `sql` 作用域）。ARC-1 在可用时使用 SQL，否则回退到具名表预览。

在不改变权限的前提下，可以用 `SAPRead(type="CLAS", name="ZCL_ORDER", grep="INTERFACES|INHERITING")` 检查全局类声明。省略 `include` 即读取 MAIN：`include="definitions"` 用于局部辅助类，而不是全局声明。这个回退不会枚举子类，也不能证明继承/实现清单是完整的。

**示例：**
```
SAPNavigate(action="definition", uri="/sap/bc/adt/programs/programs/ztest/source/main", line=10, column=5, source="...")
SAPNavigate(action="references", uri="/sap/bc/adt/oo/classes/zcl_order")
SAPNavigate(action="references", type="CLAS", name="ZCL_ORDER")
SAPNavigate(action="references", type="CLAS", name="ZCL_ORDER", packages=["ZORDERS"], detail="snippets")
SAPNavigate(action="references", type="CLAS", name="ZCL_ORDER", line=12, column=12)
SAPNavigate(action="references", type="CLAS", name="ZCL_ORDER", objectType="PROG/P")
SAPNavigate(action="completion", uri="/sap/bc/adt/programs/programs/ztest/source/main", line=10, column=15, source="...")
SAPNavigate(action="hierarchy", name="ZCL_ORDER")
```

对于 `definition`，请传入源码 URI 和当前源码文本，以及整数形式的 ADT 游标坐标：行从 1 开始，列从 0 开始。该行必须存在于提交的源码中，列可以到达行尾但不能越出行尾。请把游标放在标识符上。返回的目标坐标使用同样的约定。对象元数据 URI 以及 `type`+`name` 是不够的。源码可以包含未保存的更改；ARC-1 不会用它去替换后端读取的结果。返回的目标 URI 可能带有游标片段；显式的新行号/列号会替换该片段。

`completion` 接受相同的输入：源码 URI（SAP 会拒绝对象元数据 URI）、当前源码文本，以及紧跟在已输入前缀之后的 ADT 游标（例如在 `DAT` 之后为第 3 列）。ARC-1 把游标作为 URI 片段 `#start=<line>,<column>` 发送，替换 `uri` 中已有的片段。它返回 `{proposals: [{text}], complete, hint?}`：关键字和标识符都包含，按 SAP 的顺序排列。源码可以包含对已有 SAP 对象的未保存更改，例如只在提交文本中声明的变量；该对象必须已经存在。游标必须落在提交的源码范围内。`complete: false` 表示 SAP 没有确认完整性：一个宽泛的前缀可能还有更多匹配，但较老的后端在结果为空或位置无效时也会给出这个信号。请检查游标/源码，或收窄前缀。这个信号不是未显示提案的计数；空列表中没有返回的提案，但不能证明不存在匹配的标识符。

---

## SAPQuery

`SAPQuery` 为语义数据操作和自由式 ABAP SQL 提供了不同的路径。已保存的 SAPscript 文本用
`action="long_text"`，已知的 SLG1 日志用 `action="application_log"`；任意 ABAP SQL 查询用 `sql`。
受限操作需要 `data` scope 和 `SAP_ALLOW_DATA_PREVIEW=true`；自由式 SQL 需要 `sql` scope 和
`SAP_ALLOW_FREE_SQL=true`。全部默认关闭。受限的数据访问不会启用、也不要求自由 SQL。

**在数据预览已启用的情况下升级：** 符合条件的调用方同时获得两个受限操作。
用 `SAP_DENY_ACTIONS` 分别禁用 `SAPQuery.long_text` 或 `SAPQuery.application_log`。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 否 | 已存储的 SAPscript 用 `"long_text"`，已保存的 SLG1 消息用 `"application_log"`。省略它或用 `"sql"` 表示自由式 ABAP SQL。 |
| `longText` | object | 用于 `action="long_text"` | 必填请求：`mode="discover"` 配 `object`+`namePrefix`（可选 `id`、`language`、`limit`），`mode="read"` 配 `keys`，或 `mode="search"` 配 `keys`+`phrase`。 |
| `applicationLog` | object | 用于 `action="application_log"` | 精确的 `logNumber`，可选的 `maxRows`（默认 50，最大 100）、`offset`（默认 0，最大 5000）和 `severities`（1–5 个不重复的大写取值，来自 `A`、`E`、`W`、`I`、`S`）。 |
| `sql` | string | 用于自由式 SQL | ABAP SQL SELECT 语句；受限数据操作时不传。 |
| `maxRows` | number | 否 | 仅自由式 SQL：最大行数（默认 100，上限 10,000）。宽结果会更早触及服务端字节上限。 |

<a id="stored-sapscript-long-texts"></a>

### 已存储的 SAPscript 长文本（`action="long_text"`）

通过 ADT 读取**已保存的 SO10 和业务文档 SAPscript 文本**，采用 TypeScript 解码，
不使用 RFC，也不需要安装 ABAP 辅助程序。启用 `SAP_ALLOW_DATA_PREVIEW=true`；已认证的调用方
还需要 `data` scope，以及对 `STXH`、`STXL`、`TTXOB`、`TTXID` 和 `T002` 的 SAP 访问权限。
表黑名单和响应上限依然生效。
在 BTP ABAP 目标以及缺少所需数据预览端点的系统上，此操作不可用。
ARC-1 从 `TTXOB`/`TTXID` 读取完整的配置行。如果某张表没有 `HANDLER_CLASS`
列（7.50 SP23 上报告过），ARC-1 会按使用默认持久化处理。自定义处理器
仍然不受支持；读取配置失败或格式错误会被拒绝。

**1. 发现键**，当你已知文本对象和名称前缀时：

```json
{"action":"long_text","longText":{"mode":"discover","object":"TEXT","namePrefix":"Z_PAYMENT_"}}
```

**2. 读取它。** 把返回的 `candidates[].key` 原样复制到 `keys`：

```json
{"action":"long_text","longText":{"mode":"read","keys":[{"object":"TEXT","name":"Z_PAYMENT_NOTICE","id":"ST","language":"E"}]}}
```

**3. 在已知文本内搜索**，使用相同的键：

```json
{"action":"long_text","longText":{"mode":"search","keys":[{"object":"TEXT","name":"Z_PAYMENT_NOTICE","id":"ST","language":"E"}],"phrase":"Payment within"}}
```

使用精确的键；不要猜测业务文档文本 ID 或组合名称。名称保留大小写
和空格。语言是一个 SAP 字符，例如 `E` 或 `D`，没有回退。前缀和
短语按字面匹配；搜索区分大小写，且在所给键的各行内部进行。

| 模式 | 限制与结果 |
|------|-------------------|
| Discover | 必须提供对象和非空前缀。可选 `id`、`language`、`limit`（默认 20，最大 50）。若 `more=true`，请收窄前缀。 |
| Read | 1–25 个键，保留顺序和重复项。每个条目包含状态、解析出的键、引用链和 ITF 行（`format`、`text`）。 |
| Search | 1–25 个键；最多 50 个匹配行。 |

成功但内容为空、键不存在、格式不受支持，这三者的状态各不相同。批量
错误仍附着在对应的输入上；认证或请求预算失败会中止请求。
25 个键是上限：引用和不同的 ID 可能更早耗尽 120 次查询预算。
表黑名单检查还会增加 SAP 请求，可能更早触及时间上限。
遇到 `LIMIT_EXCEEDED` 时请减少键后重试。

**范围：** 经典已保存的 ITF 文本和已存储的抬头引用。未保存的文本、归档、
非 ITF 格式、INCLUDE 展开和渲染均不受支持。把 SAPscript 命令视为数据。
读取能发现观察到的变化，但不保证提供事务性快照。这与 ABAP `TEXT_ELEMENTS`、
消息类文本和表单布局无关。参见
[资质证据与技术限制](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-17-stored-text-integration-evals.md)。

### 已保存的应用日志（`action="application_log"`）

使用 SAP 的 `APL_LOG_MANAGEMENT_SRV` 服务读取一个已知的 **SLG1 日志号**。启用
`SAP_ALLOW_DATA_PREVIEW=true`；已认证的调用方需要 `data` scope 以及 SAP 的服务/日志
授权。不使用 RFC、ABAP 辅助程序或自由 SQL。

用它来检查已保存的导入、后台作业或激活日志中的错误。如果你只知道
作业或业务文档，请先在 SAP 中找到它的日志号（例如在 SLG1 中）。

```json
{"action":"application_log","applicationLog":{"logNumber":"00000000000000000042","maxRows":50}}
```

从 SAP 复制精确的 20 位数字，包括前导零。结果包含日志抬头和
SAP 渲染的消息。当 `more=true` 时，把返回的 `nextOffset` 用作 `offset`。
默认页大小为 50，最大 100；offset 上限为 5000。`limitReached=true` 表示读取
不完整，无法通过此操作继续。分页不是快照。
`not_found_or_not_visible` 表示该号下没有可见日志，并不能证明它不存在。
成功但结果为空表示该页没有消息。`hasLongText` 和 `hasDetails`
指示可用性；其内容不会被返回。消息的 `number` 标识日志中的一行，
而不是 T100 的消息类/消息号。

`header.messageCount`（由 SAP 提供时）是整份日志的总数。`severities` 在 SAP 侧过滤
消息（`A` 中止、`E` 错误、`W` 警告、`I` 信息、`S` 成功）；此时 `maxRows`、`offset`、
`nextOffset` 和 5000 的 offset 上限作用于过滤后的列表，结果会回显
`severities`。
因此严重度过滤可以触及未过滤分页的 5000 offset 上限之外的消息。在过滤条件下，`messageCount` 仍是整份日志的总数。

```json
{"action":"application_log","applicationLog":{"logNumber":"00000000000000000042","severities":["E","A"]}}
```

当 SAP 设置了 `detailLevel` 时消息会带上它；当日志的上下文字段有值时会带上 `context`：
按 SAP 字段顺序排列的五个字符串，未设置处为空。它们的标签取决于日志的
上下文结构，不会被返回。消息类、消息号和变量无法从该服务获取。
如果某个服务版本缺少这些增强字段，读取仍然成功，只是不含这些字段。
只有五个位置全部提供时才会返回上下文；字段类型格式错误会被拒绝。
省略 `severities`（或传 `null`）表示全部类型；显式传空数组会被拒绝。

此操作不会发现日志，也不会展开消息详情/长文本。它在 758 上通过资质验证；
其他版本需要启用并可访问该原生服务。BTP ABAP 目标以及配置了
`SAP_BLOCKED_DATA_SOURCES` 的部署不受支持。即使 ARC-1 只返回少量行，SAP 内部仍会加载
所选日志。要单独禁用此操作，请设置
`SAP_DENY_ACTIONS=SAPQuery.application_log`。

如果 SAP 返回 `No service found`（`/IWFND/MED/170`），请让 Basis 检查该服务在
`/IWFND/MAINT_SERVICE` 中的 Gateway 注册。该响应可能是 HTTP 403；它并不能证明
该用户缺少日志权限。ARC-1 不会激活服务，也不会绕过该错误。

### 自由式 SQL 行为

要把查询保存为原生的 SAP VS Code notebook，请使用
[notebook 编写指南和示例](sql-notebook-authoring.md)。

对于自由式 SQL，当 `SAP_BLOCKED_DATA_SOURCES` 非空时，SAPQuery 被限制为一条静态可证明的
`SELECT`/`WITH`。ARC-1 会提取每个 join/union/子查询/CTE 的数据源，并在发送查询前检查实时 CDS 以及 DDIC
替换血缘，即使 IN 列表分块把查询拆开，也只对整个请求授权一次。支持的：join、union、嵌套子查询、CTE、参数化的 CDS 根、
层级数据源、聚合。拒绝的：ABAP 注释、宿主表达式、`FOR ALL ENTRIES`、动态
数据源、`WITH PRIVILEGED ACCESS`、客户端覆盖、辅助连接、关联/列路径、
`SELECT SINGLE`、调用方 `INTO` 目标、多条语句、CDS 表函数、受访问控制
或扩展的 CDS 视图，以及含有已知或无法证明的隐式数据读取的函数。含有未经复核的函数调用的活动 CDS 数据源，
以及超出已复核的与表无关子集的直连 SQL 标量函数，同样会被拒绝。

结果有四种稳定代码 —— `DATA_SOURCE_BLOCKED`、`DATA_POLICY_UNAVAILABLE`、
`DATA_LINEAGE_UNRESOLVED` 和 `DATA_SQL_UNSUPPORTED` —— 每一种都意味着该 SAP 请求**没有
被执行**，每一种都带有 `executed=false` 和一个同样出现在服务端审计日志中的 `decisionId`。
默认为空列表，保持现有行为且不增加元数据调用；非空列表按设计会更慢。这个实验性黑名单不是白名单，也不能替代 SAP 授权或 CDS DCL。参见
[授权与角色](authorization.md#实验性数据源黑名单)。

自由式 SQL 使用 CRLF 行分隔符，并在 SAP 的 255 字符载荷行边界处安全换行，
生成的 IN 列表分块同样如此。无法安全拆分的长字面量或注释
会被拒绝。固定的每请求工作预算还会把原始 SQL 限制在 100,000 字符、
自动 IN 列表展开限制在 128 条语句（1,024 个值），完整的生成批次限制在 250,000
字符。超出限制的请求在访问 SAP 之前返回 `SQL_REQUEST_LIMIT_EXCEEDED`；
请把大的 IN 列表拆到多次较小的调用中。生成的 `TABLE_QUERY` 语句同样适用
100,000 字符的限制。

> **自我纠正的错误。** 未知的*表*会给出「你是不是想用……？」的建议；未知的*列*（在此处或在 `SAPRead type=TABLE_QUERY` 中）会给出该表实际的列清单（`Unknown column "X" on T000. Available columns: MANDT, MTEXT, …`），因此 agent 可以一次重试成功。尽力而为：如果列发现不可用（例如在较老的 NW 7.50 SP 上 `datapreview` 端点未绑定），则原样返回原始错误。

成功的数据预览响应体在整个工具调用范围内共享一个累计额度，
其中包括自动生成的 `IN` 列表分块。默认是 2 MiB 解压后的传输字节数，
在字符串转换之前计算。超出配置的额度会返回 `DATA_RESPONSE_TOO_LARGE`，
不返回部分行，也不自动重试。请用更小的 `maxRows`、更少的选择列，
或用限制性且互不重叠的键范围 `WHERE` 子句重新提交请求。
对于 `UNION`，降低 `maxRows` 未必能减少传输量；请用 `WHERE` 收窄每个分支。

**重要：** 使用的是 ADT 自由式 SQL 端点（`/sap/bc/adt/datapreview/freestyle`），语法为 ABAP SQL，而非标准 SQL：
- 限定字段用 `alias~field`（不是 `alias.field`；点号会终止 ABAP 语句）
- 用 `ASCENDING`/`DESCENDING`（不是 `ASC`/`DESC`）
- 用 `maxRows` 参数（不是 `LIMIT`）
- 支持 `GROUP BY`、`COUNT(*)`、`WHERE`。某些 ADT 后端（在 7.58 和 8.16 上验证过）在 COUNT(*) 是唯一被选表达式且同时存在 GROUP BY 时，会因生成的 TRY/CATCH 或嵌套缺少 ENDSELECT 而报错。请把分组列也一并选中，例如 `SELECT carrid, COUNT(*) AS cnt FROM sflight GROUP BY carrid`；这会增加结果列而不改变分组。ARC-1 会解释此失败，而不会改写或重试查询。
- ABAP SQL 聚合规则适用：未聚合的被选字段必须列在 `GROUP BY` 中

支持 JOIN、聚合和子查询。对于纯投影的 `SELECT`，ARC-1 会自动对最长的字面量 `IN (...)` 列表分块——即使查询中有多个 `IN` 子句——并合并结果行。带 `ORDER BY`、`GROUP BY`、`HAVING`、`DISTINCT`、`UNION` 或聚合的查询会整体发送，因为拼接各分块结果会改变其语义。如果某个后端在这类查询中拒绝了长列表，请手动拆分列表、合并结果，并在需要时在客户端重新排序。

`maxRows` 限制返回行数，包括 `UNION`。`rowsReturned` 是实际输出条数；
`rowLimitReached=true` 表示达到了上限，可能还有更多行；`false` 表示返回的行更少。
可选的 `sapReportedTotalRows` 是 SAP 的诊断计数，**不是结果集大小**。
它可能统计的是输入行，或在结果非空时仍报告为零。

该上限不约束 SAP 的工作量：SAP 可能另外计算一个无上限的计数，并在 `UNION` 时忽略其行数上限。
`queryExecutionTimeMs` 可能不包含那个计数查询。单元格值保持为字符串，包括填充空格和前导零。
在测试过的 758/816 后端上，仅含 COUNT 的查询在 `HAVING` 条件为假时可能错误地返回一行
包含零值；ARC-1 保留 SAP 的值，而不会猜测性地改写。

参见：[SAPQuery 自由式能力矩阵](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-04-21-sapquery-freestyle-capability-matrix.md)

**示例：**
```
SAPQuery(sql="SELECT carrid, COUNT(*) as cnt FROM sflight GROUP BY carrid ORDER BY cnt DESCENDING")
SAPQuery(sql="SELECT * FROM mara WHERE matnr LIKE 'Z%'", maxRows=50)
```

**注意：** 默认不可用（自由 SQL 被禁用）。用 `SAP_ALLOW_FREE_SQL=true` / `--allow-free-sql=true` 启用。用户还需要 `sql` scope（或 API key 配置文件 `viewer-sql`/`developer-sql`/`admin`）。

---

## SAPTransport

管理 CTS 传输请求（相当于 SE09/SE10）：列表、获取详情、**差异对比（查看传输改动了什么）**、创建、释放、删除、更改所有者、递归释放、检查传输请求依赖，以及查看对象当前的锁定/分配状态。查询该状态的旧动作名是 `history`，但它并不提供完整的传输历史。不带 `group` 的 include 需要精确的仓库标识；搜索未命中并不能证明它是独立的。如果回退方案无法核实其包或 CTS 持有者，`history` 会返回 `lockStatusUnknown: true` 并请求执行 CTS 检查。`check` 会拒绝有歧义或仅有任务的持有者。这些结果并不能证明对象可以自由编辑。`create` 使用 ADT 的 `CreateCorrectionRequest` 端点，在 NetWeaver 7.50+ 和 S/4HANA 上都可用。

在多目标 v1 中，`list`、`get`、`diff`、`check` 和 `history` 在所选目标的标识和读取策略下可用。传输变更操作仍然不可用。

### `action="diff"` —— 复核传输改动了什么

逐对象返回传输下写入的版本与其紧邻前一版本之间的统一差异。
LIMU 条目（方法、类 include）会汇总到其所属的类，
一个类会跨该传输实际触及的各个 include 进行差异对比。

每个部分都携带其差异背后的证据 —— 汇总之前先读 `baselineStatus`：

| `baselineStatus` | 含义 |
|---|---|
| `prior-revision` | 已归属到源部分对；在把单个 hunk 归因到具体改动之前，先检查 CTS 范围和历史完整性。 |
| `prior-revision-unverified` | 存在前一版本，但「之后」一侧只是推测出来的 —— 它可能属于另一次改动。 |
| `no-prior-snapshot` | 未找到前一版本；这**不能**证明对象是在本次传输中创建的。 |
| `baseline-ambiguous` | 基线时序缺失或不确定。候选 hunk **不是**创建的证据。 |
| `baseline-unavailable` | 没有可用的比较：缺少匹配的版本、读取失败或触及工作上限。绝不要把它报告为未变更。 |

没有可核验历史适配器的对象会返回一个 `inventoryReason`。缺失的类部分
仍然可见；`notCompared` 列出文本池和元数据等非源范围。已释放的
请求使用已归属的历史快照；未释放的请求使用活动源码，绝不使用草稿。
`nextOffset` 用于继续受限分页。各页会重新读取 SAP，并非原子快照。
过长的 hunk 会设置 `diffTruncated` 或 `hunksOmitted`；比较失败的条目带有不可用计数。
工作流、对象支持范围和限制参见[传输复核](review-workflows.md)。

格式错误的版本 Feed 在传输复核和 `SAPRead VERSIONS` 中都会明确失败；
合法的空 Atom feed 仍返回空历史。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `list`、`get`、`diff`、`create`、`release`、`delete`、`remove_object`、`reassign`、`release_recursive`、`check`、`history`、`layers` 或 `targets`（后两个仅在启用传输支持时才公布） |
| `id` | string | 否 | 传输请求 ID，例如 `A4HK900123`（用于 get/diff/release/delete/remove_object/reassign/release_recursive） |
| `offset` | number | 否 | 用于 `diff`：第一个要对比差异的对象的索引（默认 0）。与 `limit` 配合分页。 |
| `limit` | number | 否 | 用于 `diff`：每次调用的对象数（默认 20，最大 40 —— 与 SAP 自带的传输差异工具上限相同）。 |
| `description` | string | 否 | 传输描述文本（创建时必填） |
| `name` | string | 否 | 对象名称（用于 check/history/remove_object 动作，例如 `ZCL_ORDER`） |
| `package` | string | 否 | `check` 时必填。对于 Workbench 创建，SAP 用包来决定路线（默认 `$TMP`）。 |
| `requestType` | string | 否 | 创建 Workbench（`K`，默认）还是 Customizing（`W`）请求。 |
| `target` | string | 否 | 显式的创建目标（`C11`、`C11.021` 或 `/TRG/`）。SAP 会校验它；system.client/group 形式需要扩展传输控制，7.50 不支持设置目标的 ADT 动作。用 `action="targets"` 发现有效取值；绝不臆造。 |
| `transportLayer` | string | 否 | 可选的 Workbench 覆盖值，用于 SAP 的合并路线解析。通常省略，让包决定路线；用 `action="layers"` 发现有效取值。 |
| `user` | string | 否 | 要筛选的 SAP 用户名（用于 list）。默认为当前 SAP 用户。用 `*` 列出所有用户。 |
| `status` | string | 否 | 传输状态筛选（用于 list）。`D`=可修改（默认），`L`=可修改/受保护，`O`=释放已开始，`P`=释放准备，`R`=已释放，`N`=已释放且带导入保护，`*`=全部状态。 |
| `type` | string | 否 | `check`/`history`/`remove_object` 动作的对象类型（`PROG`、`CLAS`、`DDLS` 等）。对 `remove_object` 而言，它必须与 `get` 显示的 CTS/E071 对象类型完全一致（例如 `PROG`、`DEVC`）。不是 `create` 的请求类别：后者请用 `requestType`。 |
| `group` | string | 否 | `check`/`history` 中 `FUNC` 或组范围的 `INCL` 的父函数组。省略时，已存在的 FUNC 会通过搜索解析出其组；新建 FUNC 需要显式指定组。结构性 include 请传入组；独立的 INCL 则省略。 |
| `operation` | string | 否 | 用于 `check`：`create`（默认，发送 ADT 操作 `I`）或 `modify`（发送空的修改操作）。 |
| `pgmid` | string | 否 | `remove_object` 的程序 ID：`R3TR`（整个对象）或 `LIMU`（子对象）。`remove_object` 必填 —— 仅凭对象类型无法确定 `pgmid`。 |
| `owner` | string | 否 | 新所有者的 SAP 用户名（reassign 时必填） |
| `recursive` | boolean | 否 | 递归应用到子任务（用于 delete/reassign）。`release_recursive` 始终递归。 |
| `removeLockedObjects` | boolean | 否 | 用于 delete：当 SAP 会因请求包含被锁定对象而拒绝时，先从每个任务中移除被锁定对象条目再删除。这会改动请求内容。 |
| `summary` | boolean | 否 | 用于 `diff`，为 true 时省略 hunk。用于 `list`，**默认 `true`** —— 仅表头：省略每个传输（及任务）的 `objects[]`，保留 `id`/`description`/`owner`/`status`/`target` 以及一个 `objectCount`。传 `false` 可获得完整的对象列表（大约大 5 倍）。 |
| `maxResults` | number | 否 | 列表最大行数或 check/history 的分配候选数（默认值：list/history 为 50，check 为 10；最大 1000）。 |
| `resultFormat` | string | 否 | 用于 `release`/`release_recursive`：`legacy` 文本（默认）或 `structured` JSON，包含结果、逐 ID 的确认证据、轮询、耗时和 SAP 报告。 |
| `timeoutSeconds` | number | 否 | 用于 `release`/`release_recursive`：终态验证预算；默认 `300`，范围 `1..1800`。 |

**动作：**

- **`list`** —— 列出传输请求。默认为当前用户、可修改（状态 D）、全部类型（Workbench、Customizing、Transport of Copies）。返回分页信封 `{total, shown, truncated, transports}` —— `total` 是全部积压量，因此即使页面被截断也会报告它。默认返回汇总形式（丢弃对象列表，保留 `objectCount`）：可以低成本扫描，然后用 `get` 完整获取你想要的那一个；传 `summary=false` 可获得对象列表。按 `maxResults` 分页（默认 50，最大 1000）。实测：55 个请求从 104 KB / 约 26K token 降到 23 KB / 约 5.7K token。
- **`get`** —— 获取传输详情，包含任务和对象。
- **`create`** —— 需要 `description`。Workbench（`K`，默认）在三个测试版本上都使用 `CreateCorrectionRequest`（当省略 `target` 时）。Customizing（`W`）在 7.58 和 8.16 上使用组织器的 `newrequest` 动作。为特定目标设置 `target`，或省略它以发送空目标。在没有路线的系统上这会生成本地请求。默认路线行为未经验证。只有 Workbench 请求接受 `package` 和 `transportLayer`。在 7.50 上，请在 SE09/SE10 中创建 Customizing 请求。
- **`release`** —— 释放单个请求或任务，然后验证终态 CTS 证据。请求必须被回读为 `R` 或 `N`；已释放的任务可能从 SAP 的组织器树中消失，此时只有在收到已接受的释放报告后才确认。超时、未知状态或无法解释的消失都是错误。用 `resultFormat="structured"` 获取收敛证据。
- **`delete`** —— 删除一个传输。用 `recursive=true` 先删除任务。`removeLockedObjects=true` 会在必要时先从每个任务中剥离被锁定的条目；它不是演练选项。
- **`remove_object`** —— 从请求中移除单个对象，同时**保留该请求**（SE09/SE10 的「从请求中移除」操作）。需要完整的 CTS 对象键 `pgmid` + `type` + `name`（仅凭对象类型无法确定 `pgmid` —— 例如 `COMM` 在 `R3OB` 和 `LIMU` 下都有效）。ARC-1 从请求的对象列表中解析该条目，并通过 ADT 的 `removeobject` 操作移除它；对象本身**不会**被删除。在 SAP_BASIS 7.58/8.16 上功能正常；在 NW 7.5x 上后端会忽略 `removeobject`（HTTP 400）—— 这类请求请在 SE09/SE10 中清理。
- **`reassign`** —— 更改传输所有者。需要 `owner`。用 `recursive=true` 也覆盖任务。
- **`release_recursive`** —— 冻结原有的父任务/任务树，先释放其中未释放的任务，再释放父级，并验证每个被冻结的 ID。请求必须被回读为终态 `R` 或 `N`；被 SAP 从树中折叠掉已释放任务，通过已接受的任务释放或终态父级来确认。无法解释的消失、超时或未知状态都是错误。在限制性的精确/前缀 `SAP_ALLOWED_TRANSPORTS` 下，此动作会被拒绝；只有旧的空白名单或显式的 `*` 才能授权一个可能新增并发子项的活子树。仅当所有当前/并发子项都打算被释放时才使用。 
- **`check`** —— 检查在特定包中创建或修改对象是否需要传输。要求提供 `type`、`name` 和 `package`；`operation` 默认为 `create`。返回是否需要传输、是否需要新建分配、本地包状态、受限的候选请求、SAP 诊断信息，以及任何已存在的锁及其所有者/任务详情。**不需要** `--allow-transport-writes` —— 这是只读的预检查。
- **`history`** —— 查询对象当前传输状态的旧动作名。给定 `type` + `name` 后，它最多返回当前持有对象锁的那个请求（`relatedTransports`），以及对象可能被分配到的受限 `candidateTransports`。候选**不**包含该对象，也不是历史/冲突证据。完整历史需要经授权的 E071/E070 数据流程，因为标准 ADT 端点只暴露当前的分配状态。只读；不需要 `--allow-transport-writes`。
- **`layers`** —— 列出传输层及其可解析出的目标。只读值帮助，用于 `create.transportLayer`；依赖版本。
- **`targets`** —— 列出有效的传输目标（Transportziel / TR_TARGET）。只读值帮助，用于 `create.target`；依赖版本。

**Check 动作输出：**
```json
{
  "operation": "create",
  "package": "ZDEV",
  "transportRequired": true,
  "transportAssignmentRequired": true,
  "isLocal": false,
  "deliveryUnit": "HOME",
  "result": "S",
  "existingTransportTotal": 1,
  "existingTransportsShown": 1,
  "existingTransports": [
    { "id": "A4HK900123", "description": "My transport", "owner": "DEVELOPER" }
  ],
  "existingTransportsTruncated": false,
  "summary": "Package \"ZDEV\" requires a transport assignment for object creation."
}
```

**当前对象传输状态输出（旧动作名 `history`）：**
```json
{
  "object": { "type": "CLAS", "name": "ZCL_ORDER", "uri": "/sap/bc/adt/oo/classes/zcl_order" },
  "relatedTransports": [],
  "candidateTransports": [
    { "id": "A4HK900124", "description": "Refactor", "owner": "DEVELOPER" }
  ],
  "candidateTotal": 1,
  "candidateTruncated": false,
  "summary": "Object ZCL_ORDER has no active lock; 1 transport(s) available for assignment."
}
```

当对象当前被锁定时，会出现 `lockedTransport`，`relatedTransports` 包含那一个
父请求，而 `candidateTransports` 为空。

**list 的默认值：** 不带参数时，`list` 返回当前 SAP 用户可修改的传输（状态 D），
覆盖所有传输类型（Workbench、Customizing、Transport of Copies）。查询参数遵循 sapcli 的 `workbench_params()` 模式（`requestType=KWT`、`requestStatus`）。

**协议兼容性：** ARC-1 使用启动时的 ADT 服务发现（`/sap/bc/adt/discovery`）来主动选择端点 MIME 类型，
并针对端点使用特定的 CTS 媒体类型，另加一次重试的 406/415 回退作为纵深防御。

**注意：** 传输变更操作（`create`、`release`、`release_recursive`、`reassign`、`delete`、`remove_object`）需要 `write` + `transports` scope，并且需要同时设置 `SAP_ALLOW_WRITES=true` 和 `SAP_ALLOW_TRANSPORT_WRITES=true`。`list`、`get`、`diff`、`check`、`history`、`layers` 和 `targets` 是只读动作，无需 `--allow-transport-writes`。

---

## SAPGit

基于 Git 的 ABAP 仓库工作流，后端自动选择：**gCTS** 可用时优先使用，否则 ARC-1 使用 **abapGit ADT 桥**。gCTS 在 ARC-1 中目前是只读的；它的变更类操作在任何修改性的 HTTP 请求发出之前就按 fail-closed 方式失败。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `list_repos`、`whoami`、`config`、`branches`、`external_info`、`history`、`objects`、`check`、`stage`、`clone`、`pull`、`push`、`switch_branch`、`create_branch`、`unlink` |
| `backend` | string | 否 | 可选的后端覆盖：`gcts` 或 `abapgit` |
| `repoId` | string | 否 | 仓库 ID/键（大多数仓库范围的操作都需要） |
| `url` | string | 否 | 远程 Git URL（`clone` 需要，abapGit 的 `external_info` 也需要） |
| `branch` | string | 否 | 分支名称（用于切换/创建分支） |
| `package` | string | 否 | ABAP 包（在按包绑定的后端上，clone/create 需要） |
| `transport` | string | 否 | 传输请求（取决于后端） |
| `commit` | string | 否 | 提交 SHA（gCTS 按 commit 执行 `pull`） |
| `message` | string | `push` 时必填 | abapGit `push` 的提交信息 |
| `objects` | array | 否 | 用于 abapGit `push`，要提交的变更对象（`[{type,name}]`）；省略则推送全部本地变更 |
| `user` | string | 否 | 远程 Git 用户名 |
| `password` | string | 否 | 远程 Git 密码 |
| `token` | string | 否 | abapGit 远程令牌；未同时给出 `user` 时，以 `x-access-token` 为用户名通过 basic auth 发送（GitHub 惯例）。gCTS 的变更操作，包括携带凭据的仓库创建，都处于隔离状态。 |
| `limit` | number | 否 | 历史查询的数量上限（gCTS） |

**后端支持矩阵：**

- **两个后端均支持：** `list_repos`
- **gCTS 只读：** `whoami`、`config`、`branches`、`history`、`objects`
- **仅 abapGit：** `external_info`、`check`、`stage`、`clone`、`pull`、`push`、`switch_branch`、`create_branch`、`unlink`
- **当前处于隔离状态的 gCTS 变更操作名：** `clone`、`pull`、`switch_branch`、`create_branch`、`unlink`

**安全与范围规则：**

- 仓库/配置读取需要 `read` 作用域（HTTP 认证模式）。
- abapGit 变更操作（`clone`、`pull`、`push`、`stage`、`switch_branch`、`create_branch`、`unlink`）需要 `git` 作用域、`SAP_ALLOW_WRITES=true` 和 `SAP_ALLOW_GIT_WRITES=true`。
- `external_info` 同样需要上述变更开关。虽然它只返回元数据，SAP 仍会向调用方选定的远程 URL 发起出站网络访问。所有远程 URL 必须是不含 userinfo 的绝对 HTTPS 地址；`external_info` 还会拒绝 localhost 以及字面量形式的私有/链路本地地址。基于 DNS 的解析和主机名白名单仍属后续工作。
- 按包绑定的 clone 以及导入、导出、切换分支或解绑类的仓库操作，都会针对服务端真实的包强制执行配置的白名单。调用方传入的包无法扩大这个边界。白名单必须包含精确的仓库子树模式（`<ROOT>/**`）或 `*`；精确的根条目，或 `Z*` 这类宽泛前缀，对这些覆盖整棵子树的操作来说并不够用。
- 每一项 gCTS 变更操作同样处于隔离状态，即使写开关已启用，也会在 HTTP 变更之前返回错误。在 ARC-1 能够不依赖导入完成 stage、盘点受影响对象、预检授权、显式部署、确认终态并支持回滚之前，安全的变更支持仍然推后。

**abapGit 私有仓库：** 传入 `user` + `password`，或者只传 `token`。ARC-1 会在每一次触及远程的调用——`external_info`、`clone`、`pull`、`check`、`stage`、`push`、`switch_branch`、`create_branch`——上，把它们作为 abapGit ADT 后端所读取的 `Username` / base64 编码的 `Password` 头转发给桥接。ARC-1 在 debug 日志中会对 `Password` 头做脱敏。它还会检查错误、仓库检查结果以及 clone/pull 的对象消息，看其中是否出现当前请求所发送的凭据值，并可能省略与之匹配的诊断文本。当桥接没有报告任何拒绝时，clone 或 pull 的对象消息共享 64 KiB 的检查预算。较短的凭据值单独出现时，可能与普通词语撞车。被省略的详情请到 SAP 中查看。在 CLI 自动化中，请从受保护的 JSON 输入或由密钥支撑的流程加载凭据。

**变更证据与重试契约：**

- abapGit 的 `clone`/`pull` 响应报告的是桥接对象行和仓库回读，而不是完整的导入/激活对账结果。非空的对象行会带 `verified:false` 返回；空的包装表示不完整/错误结果，绝不能证明导入成功。
- 未选中任何本地变更时的 `push` 是已验证的空操作。选定的 push 被接受后，ARC-1 会返回 error/incomplete（`accepted:true`、`verified:false`），因为桥接没有暴露权威的远程提交后置条件。
- `switch_branch` 和 `create_branch` 同样在被接受之后返回 error/incomplete：仓库回读不能证明对象已导入或已激活。
- `unlink` 只有在回读确认仓库已不存在之后才算成功。回读失败或仓库仍然存在，都属于 error/incomplete。

对于上述这些不完整结果，变更操作可能已经发生。**不要盲目重试**；先检查远程/仓库的状态。最新一轮后置条件加固经过对抗性单元测试，但最终的 A4H 环节没有发送任何 Git 变更，因此不作为最终的线上验证。

**abapGit push** 先执行 stage，然后提交你选中的对象：ARC-1 调用 stage 端点，保留与 `objects` 匹配的对象（及其文件列表），再连同你的 `message` 一起发回。作者和提交者取自 abapGit 为该仓库保存的 git 用户，因此不需要身份参数。没有匹配本地变更的 push 会报告为空操作，而不是产生一次空提交；选定的 push 适用上面「已接受但不完整」的契约。

**示例：**
```
SAPGit(action="list_repos")
SAPGit(action="whoami", backend="gcts")
SAPGit(action="config", backend="gcts")
SAPGit(action="history", backend="gcts", repoId="ZARC1", limit=20)
SAPGit(action="external_info", backend="abapgit", url="https://github.com/abapGit-tests/CLAS.git")
SAPGit(action="switch_branch", repoId="000000000006", branch="main", backend="abapgit")
SAPGit(action="clone", backend="abapgit", package="$TMP", url="https://github.com/org/repo.git")
SAPGit(action="clone", backend="abapgit", package="$TMP", url="https://github.com/org/private.git", token="ghp_…")
SAPGit(action="stage", backend="abapgit", repoId="000000000001")
SAPGit(action="push", backend="abapgit", repoId="000000000001", message="Add order validation")
```

---

## SAPContext

在本地系统检索场景下，`SAPContext(type="SHLP", name="SCUSTOM")`（或 `action="deps"`）返回与 `SAPRead` 相同的活动部分接口元数据。它不做 KTD 查询、源码压缩或依赖遍历。其他 action 以及传入的源码都不支持。响应会声明缺失的定义字段，并让生效的翻译语言保持未知。要同时禁用这两个入口，就同时拒绝 `SAPRead.SHLP` 和 `SAPContext.SHLP`。

获取依赖 API 契约、CDS 影响、DDIC 结构或实时的 where-used 证据。

`action="deps"` 在对象存在知识转移文档（`SKTD`/`KTD`）时会先返回该文档，然后返回压缩过的、源自源码的依赖契约。涉及业务目的、评审或测试设计时，从这里入手，再用 `SAPRead` 验证实现。规格测试的预期应基于需求：边界测试在出现不符时应当失败，而不是把 bug 固化成预期行为。需求也可能来自用户或其他文档；没有需求，意图就无法核实。若只需要精确行为或已知参考，单独使用有针对性的 `SAPRead` 可能就够用；契约不等于实现。

SAPContext 有四种模式，由 `action` 参数控制：

**快速判断规则：**

- *「我改动 `<CDS view>` 会破坏什么？」* / *「谁在消费 `I_*`？」* / *「`<DDLS>` 的影响范围」* → **`action="impact"`**
- *「这次改动需要哪些依赖 API？」* → **`action="deps"`**（默认）
- *「谁在调用 `<object>`？」* → **`action="usages"`**（实时 SAP where-used）
- *「哪些 include/append 扩展了这张表？」* → **`action="structure"`**

> **不要**通过 `SAPQuery` 查询 `DDDDLSRC`、`ACMDCLSRC`、`DDLXSRC_SRC` 或 `SRVDSRC_SRC` 来自行拼装 CDS 影响分析。这类文本扫描会产生子串匹配噪音和包组节点。`action="impact"` 使用 SAP 的 where-used 索引，返回去重并按 RAP 分类的结果。

### action="deps"（默认）—— 依赖上下文

如果目标对象有 KTD，则优先返回 KTD，随后返回一组有限选取的、源自源码的依赖项的公共 API 契约（方法签名、接口定义、类型声明）。它不是完整的 SAP 原生关系清单，也不能证明运行时调用。Token 的节省量取决于源码和所选契约。

**每个依赖项会提取出哪些内容：**
- **类：** 仅提取 `CLASS DEFINITION` 中的 `PUBLIC SECTION`。`PROTECTED`、`PRIVATE` 段以及 `CLASS IMPLEMENTATION` 会被剥离。
- **接口：** 完整的接口定义（接口本身就是公共契约）。
- **函数模块：** 仅 `FUNCTION` 签名块（`IMPORTING`/`EXPORTING` 参数）。函数体被剥离。

**过滤与选择。** ABAP 提取器会排除内置对象以及选定的 SAP 标准前缀，
如 `CL_ABAP_*`、`IF_ABAP_*` 和 `CX_SY_*`。当某个对象的候选项超过 `maxDeps` 时，
它会为种类已知的名称预留名额：字面量函数名、显式 OO 引用
（`INTERFACES`、`INHERITING FROM`、静态调用、`RAISING` 和 `CATCH` 类、带限定的类型
`owner=>type`），以及符合类和接口命名约定的类型名（`CL_`、`IF_`、
`CX_`，可选地以 `Z` 或 `Y` 开头，包括命名空间内的形式，例如 `/DEMO/ZIF_SERVICE`），例如出现在 `TYPE REF TO`、`NEW` 或
`CAST` 之后。其他裸类型名可以使用剩余名额。在每一组内，自定义名称（`Z*`、
`Y*`）优先，其后按字母顺序选取。查找失败会占用其名额。在被分析源码中声明的类
或接口，以及动态 `CALL FUNCTION` 的变量操作数，都不是仓库名称，永远不会被查找。

**依赖检测：** 使用 `@abaplint/core` AST 解析来查找 `TYPE REF TO`、`NEW`、`CAST`、`INHERITING FROM`、`INTERFACES`、`CALL FUNCTION`、`RAISING`、`CATCH` 以及静态方法调用（`=>`）。

函数模块体支持经典签名和 ADT 内联签名；签名中的参数类型
不参与依赖提取。解析器仍可尝试为 DDIC 体类型读取类。
读取失败意味着该对象的实际仓库类型和可用性未经验证。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 否 | `"deps"`（默认）、`"usages"`、`"impact"` 或 `"structure"` |
| `type` | string | deps/structure 必填，即使提供 source；impact/usages 可选 | 对象类型：`CLAS`、`INTF`、`PROG`、`FUNC`、`DDLS`、`TABL` |
| `name` | string | 必填，即使提供 source | 对象名称（例如 `ZCL_ORDER`） |
| `source` | string | 否 | 直接提供源码，而不从 SAP 获取 |
| `includeKtd` | boolean | 否 | 仅用于 `action="deps"`。默认为 `true`；当对象存在 KTD（`SKTD`/`KTD`）时把它放在最前面。设为 `false` 可跳过 KTD 查询。提供 `source` 时该参数被忽略。 |
| `group` | string | 否 | `FUNC` 类型必填。函数组名称。 |
| `maxResults` | number | 否 | 用于 `usages`：最大条目数（默认 100）；用于 `impact`：每个下游分类的最大条目数（默认 50），硬上限 1000。汇总数量仍是不封顶的计数。 |
| `maxDeps` | number | 否 | 最多解析的依赖项数量（默认 20） |
| `depth` | number | 否 | 依赖深度：1 = 仅直接依赖（默认），2 = 依赖的依赖，3 = 最大 |
| `includeIndirect` | boolean | 否 | 仅用于 `action="impact"`（DDLS）：包含间接下游的 where-used 条目（默认 `false`） |
| `siblingCheck` | boolean | 否 | 仅用于 `action="impact"`：执行同级元数据扩展一致性分析（默认 `true`） |
| `siblingMaxCandidates` | number | 否 | 仅用于 `action="impact"`：最多比较的同级 DDLS 候选项（默认 `4`，硬上限 `10`） |

**示例：**
```
SAPContext(type="CLAS", name="ZCL_ORDER")
SAPContext(type="CLAS", name="ZCL_ORDER", depth=2, maxDeps=10)
SAPContext(type="INTF", name="ZIF_ORDER", source="<already fetched source>")
SAPContext(action="deps", type="CLAS", name="ZCL_ORDER")
SAPContext(action="structure", type="TABL", name="BAPIRET2")
```

**输出格式：**
```
* === Knowledge Transfer Document for ZCL_ORDER ===

# ZCL_ORDER

Business intent and object notes from the KTD.

* === Dependency context for ZCL_ORDER (3 deps resolved) ===
* Source-derived dependency contracts; not complete dependency coverage or runtime evidence.

* --- ZIF_ORDER (intf, 4 methods) ---
INTERFACE zif_order PUBLIC.
  METHODS create IMPORTING order TYPE t_order.
  ...
ENDINTERFACE.

* --- ZCL_ITEM (clas, 3 methods) ---
CLASS zcl_item DEFINITION PUBLIC.
  PUBLIC SECTION.
    METHODS get_price RETURNING VALUE(result) TYPE p.
    ...
ENDCLASS.

* Coverage is not complete: source-derived, filtered and depth/count-limited; deeper unexpanded work is not counted.
* Stats: 5 root candidates after filtering; 2 root candidates not fetched; across explored levels: 3 resolved, 0 failed.
```

根候选项与递归尝试的范围不同：不要用全层级的 resolved/failed 总数去减根总数。"Not fetched" 只统计未尝试的根名称；
更深层未展开的工作属于未知。依赖读取失败并不能证明该名称不存在其他类型的 SAP 对象。
请先用 `SAPSearch` 确定其类型，再换用其他读取器重试。对于普通 DDIC 读取，省略 `format` 或使用 `"text"`；`"structured"` 仅适用于 CLAS。

如果对象没有 KTD，或者后端对 KTD 文档返回 404/410，ARC-1 会静默省略 KTD 段落，仍照常返回依赖上下文。KTD 读取的其他错误会照常报出。

依赖上下文在每次调用时重新计算；根哈希无法校验已变更的依赖项。
常规的 ETag 校验源码缓存仍然保留，因此未变更的依赖体仍可使用 `304`
响应。纯粹的契约/依赖解析在获取源码后按内容哈希复用；
主体传播的依赖调用会绕过该记忆化。旧的聚合式 `[cached]`
快捷方式不再使用。参见
[缓存系统 → 依赖上下文](caching.md#依赖上下文)。

### action="structure" —— DDIC include + append 结构（仅 TABL）

返回 DDIC 结构或透明表的 JSON 树。ARC-1 从 TABL 源码中解析内嵌的 include，
保留键 include、命名 occurrence 和后缀，并通过所有者公开的 ADT 增强关系发现 append
结构。由于 ADT 不在基表源码中输出 append 结构，因此不从基表源码解析 `.APPEND`。

当专用提供方不可用或未公开时，这个显式工作流最多可检查 12 个 where-used 候选项，
并在每个候选项的源码中验证 `extend type <base> with`。它会把该回退标注为基于索引的覆盖；
它绝不沿用认证、限流、不安全响应或预算失败的判断。索引为空并不能证明对象不存在。
树结构会保留未解析或被截断的子节点，并添加 `extensionDiscovery` 来源信息。
扩展共享 12 秒、20 次发送、256 KiB 的发现预算，并限制为 20 个 occurrence 和 5 层深度。覆盖状态与版本限定参见
[扩展发现](#扩展发现)。

**示例：**
```json
{
  "name": "ZMCP_SHR_STRU",
  "type": "TABL",
  "includeExtensions": true,
  "tree": {
    "structure": "ZMCP_SHR_STRU",
    "attribute": null,
    "kind": "root",
    "children": [
      { "structure": "ZMCP_SHR_STRU_INC", "attribute": null, "kind": "include", "children": [] },
      { "structure": "ZOK_S_APPEND", "attribute": null, "kind": "append", "children": [] }
    ]
  },
  "summary": {
    "totalNodes": 3,
    "includes": 1,
    "appends": 1,
    "cyclic": 0,
    "unresolved": 0,
    "truncated": 0
  }
}
```

### action="impact" —— CDS 上游 + 下游影响（仅 DDLS）

返回单个 JSON 载荷，包含：
- **upstream** —— 来自 CDS AST 提取的依赖项（`tables`、`views`、`associations`、`compositions`）
- **downstream** —— 归入 RAP 相关分类的 where-used 使用方（`projectionViews`、`bdefs`、`serviceDefinitions`、`serviceBindings`、`accessControls`、`metadataExtensions`、`abapConsumers`、`documentation` 等）
- **consistencyHints**（增量）：当同一包中的同级 DDLS 变体 DDLX 覆盖不对称时给出人类可读的提示
- **siblingExtensionAnalysis**（增量）：关于同级候选项过滤和元数据扩展计数的结构化详情

用它回答：「如果我改动这个 CDS 视图，会破坏什么？」

**示例：**
```
SAPContext(action="impact", type="DDLS", name="ZI_ARC1_I33_ROOT")
SAPContext(action="impact", type="DDLS", name="ZI_ARC1_I33_ROOT", includeIndirect=true)
SAPContext(action="impact", type="DDLS", name="ZI_ARC1_I33_ROOT", siblingCheck=false)
SAPContext(action="impact", type="DDLS", name="ZI_ARC1_I33_ROOT", siblingMaxCandidates=6)
```

**输出（结构）：**
```json
{
  "name": "ZI_ARC1_I33_ROOT",
  "type": "DDLS",
  "upstream": {
    "tables": [{ "name": "ZTABL_ARC1_I33" }],
    "views": [],
    "associations": [],
    "compositions": []
  },
  "downstream": {
    "projectionViews": [{ "name": "ZI_ARC1_I33_PROJ", "type": "DDLS/DF" }],
    "bdefs": [],
    "serviceDefinitions": [],
    "serviceBindings": [],
    "accessControls": [],
    "metadataExtensions": [],
    "abapConsumers": [],
    "tables": [],
    "documentation": [],
    "other": [],
    "summary": { "total": 1, "direct": 1, "indirect": 0, "byBucket": { "projectionViews": 1 } }
  },
  "summary": { "upstreamCount": 1, "downstreamTotal": 1, "downstreamDirect": 1 },
  "consistencyHints": [
    "Possible sibling metadata-extension inconsistency: ..."
  ],
  "siblingExtensionAnalysis": {
    "stem": "ZI_ARC1_I33_ROOT",
    "maxCandidates": 4,
    "consideredCandidates": 2,
    "checkedCandidates": [
      { "name": "ZI_ARC1_I33_ROOT2", "packageName": "ZARC1", "metadataExtensions": 1, "downstreamTotal": 3 }
    ]
  }
}
```

同级分析是尽力而为且有边界的。任何同级搜索或同级 where-used 的失败都会作为警告返回，而主要的影响分析结果仍然成功。

### action="usages" —— 反向依赖查找

查询 SAP 实时 where-used 索引，找出依赖目标的对象（即「谁调用/使用了它？」）。该查找使用当前调用者的 SAP 身份，可在内存、SQLite 或无缓存模式下工作。`SAPNavigate(action="references")` 使用同样的实时查找，但直接返回面向导航的结果。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `"usages"` |
| `name` | string | 是 | 要查找的对象名称（例如 `ZCL_ORDER`、`ZIF_ORDER`） |
| `type` | string | 否 | 对象类型。已知时建议填写；否则 ARC-1 执行精确名称解析，仅在只有一个无歧义匹配时才继续。 |

**示例：**
```
SAPContext(action="usages", type="INTF", name="ZIF_ORDER")
```

**输出：**
```json
{
  "name": "ZIF_ORDER",
  "resolvedObject": {
    "type": "INTF",
    "name": "ZIF_ORDER",
    "uri": "/sap/bc/adt/oo/interfaces/zif_order"
  },
  "usageCount": 2,
  "countMeaning": "Reference entries, not distinct objects or runtime calls; not a complete inventory.",
  "shown": 2,
  "truncated": false,
  "usages": [
    { "name": "ZCL_ORDER", "type": "CLAS/OC", "uri": "/sap/bc/adt/oo/classes/zcl_order" },
    { "name": "ZCL_ORDER_EXTENDED", "type": "CLAS/OC", "uri": "/sap/bc/adt/oo/classes/zcl_order_extended" }
  ],
  "source": "live",
  "fallbackUsed": false
}
```

`usages` 是分页的（`maxResults`，默认 100，最大 1000），因为对常见对象执行 where-used
查找没有上限 —— `CL_ABAP_TYPEDESCR` 会返回 6,644 条引用。**`usageCount` 统计的是分页前的引用
条目数，而不是不同对象数或运行时调用数**（`shown` 是当前页长度）。
`countMeaning` 解释该计数的含义；可选的 `warning` 会报告接口实现者信息补全失败，
但不会丢弃原生结果。没有警告并不能证明覆盖完整。
对于仅有类的结果，使用 `SAPNavigate(action="references", objectType="CLAS/OC", type=..., name=...)`；
`SAPContext.usages` 没有结果类型过滤器。`usages` 和 `impact` 都会在提供时保留 SAP 的搜索
说明，保留在 `searchedFor` 中，包括不受支持位置的说明。导航使用的是 `total` 和 `references`，而不是
`usageCount` 和 `usages`。`SAPContext(action="impact")` 会限制每个下游分类的条目数，而 `summary`
保留未切分的分类计数，这并不保证覆盖了全部系统依赖。

如果精确名称解析找到多种对象类型，ARC-1 会返回一份有界的候选列表并要求提供 `type`，而不是猜测。

---

## SAPLint

对 ABAP 源码运行本地 abaplint 规则。系统感知：根据检测到的系统类型自动选择云端或本地部署规则。SAP 语法检查请用 `SAPRead(type="SYNTAX")`；ATC 或单元测试请用 SAPDiagnose。

在 multi-target v1 中，只列出并接受离线的 `lint`、`lint_and_fix` 和 `list_rules` 动作。
`format` 以及格式化程序设置类动作会访问或修改 SAP，因此仍不可用。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `lint`、`lint_and_fix`、`list_rules`、`format`、`get_formatter_settings` 或 `set_formatter_settings` |
| `source` | string | 否 | ABAP 源码（用于 `lint`、`lint_and_fix` 和 `format`） |
| `name` | string | 否 | 对象名称（用于文件名检测） |
| `indentation` | boolean | 否 | PrettyPrinter 缩进开关（用于 `set_formatter_settings`） |
| `style` | string | 否 | PrettyPrinter 关键字风格：`keywordUpper`、`keywordLower`、`keywordAuto` 或 `none`（用于 `set_formatter_settings`） |
| `rules` | object | 否 | 规则覆盖：`{ "rule_name": false }` 禁用规则，`{ "rule_name": { "severity": "Warning" } }` 配置规则 |

**动作：**

- **`lint`** —— 检查 ABAP 源码中的问题。返回错误和警告及其行/列位置。
- **`lint_and_fix`** —— 检查并自动修复所有可修复的问题（关键字大小写、过时语句等）。返回修复后的源码以及剩余无法修复的问题。
- **`list_rules`** —— 列出所有可用规则及其当前配置（预设、启用/禁用状态、严重性）。无需源码。
- **`format`** —— 通过 SAP ADT PrettyPrinter，使用 SAP 系统的全局格式化程序设置对 ABAP 源码进行美化输出。返回格式化后的源码文本。
- **`get_formatter_settings`** —— 读取 SAP 全局 PrettyPrinter 设置（缩进 + 关键字风格）。
- **`set_formatter_settings`** —— 更新 SAP 全局 PrettyPrinter 设置。至少提供 `indentation` 或 `style` 之一。需要 `write` scope 且 `SAP_ALLOW_WRITES=true`。

**系统感知预设：**

lint 规则会根据检测到的 SAP 系统自动配置：
- **BTP/云端**：`cloud_types`（Error）、`strict_sql`（Error）、`obsolete_statement`（Error）—— 强制执行 ABAP Cloud 约束
- **本地部署**：`cloud_types`（禁用）、`obsolete_statement`（Warning）—— 更宽松，允许经典 ABAP

使用 `SAPLint(action="list_rules")` 查看生效配置：

- `presetSource`：`probe`、`config` 或 `default`（假定为本地部署）。
- `abapVersion`：SAP release，或 `unknown`；`abapVersionSource` 为 `probe`、`config` 或 `unknown`。
- `syntaxVersion`：自定义配置之后的实际解析器设置，例如 `v758` 或
  `{ "release": "Newest", "language": "Cloud" }`。它与 SAP release 不同。
- `warnings`：使用该生效语法解释未知 release 的检查结果。没有检测到或
  配置 release 时，独立的本地部署 lint 默认为 v702；Cloud 和自定义语法设置可能不同。

缓存的探测结果优先于 lint 的配置回退。探测本身遵循显式的
`SAP_SYSTEM_TYPE` 覆盖，并保留其 `config` 来源。自定义的
`SAP_ABAPLINT_CONFIG` 可以覆盖 lint 语法，而不会改变所报告的 SAP release。

**写入前校验：**

启用 `--lint-before-write` 时（默认：true），SAPWrite 会在写入 SAP 前自动运行 lint 规则的严格子集。解析器错误和云端约束违规会阻止写入。风格问题（关键字大小写、缩进）绝不阻止写入。写入被阻止的错误会包含该次检查实际使用的 `abaplint syntax`，包括自定义语法覆盖。

`edit_unit` 和 `add_unit` 会对结果中的完整源码进行校验，包括未改动的 FORM。当探测和配置都未提供 release 时，这两个动作用于单元查找和写入前校验的语法上限为本地部署解析器上限（当前为 v758）。
这是一种按操作生效的语法回退，而不是检测到的 SAP release；此时独立的 `SAPLint list_rules` 仍会报告它自己的 v702 回退。
已知的探测/配置 release 以及自定义 lint 语法覆盖仍具有优先权。当检测不可用时，请将 `SAP_ABAPLINT_CONFIG` 对应的 `SAP_ABAP_RELEASE` 配置为已验证的目标 release。若 SAP 接受了本地 lint 拒绝的语句，请在改动有效源码之前先核对这些设置；格式错误的替换仍会被阻止，并且在排查不一致期间应保持 lint 启用。

**执行模式说明：**

`lint`、`lint_and_fix` 和 `list_rules` 在 ARC-1 本地运行。`format` 和 `*_formatter_settings` 动作会调用 SAP 系统（ADT PrettyPrinter 端点）。

**自定义配置：**

使用 `--abaplint-config /path/to/abaplint.jsonc` 加载自定义规则。该文件使用 [abaplint 配置格式](https://abaplint.org)：

```jsonc
{
  // Override specific rules
  "rules": {
    "line_length": { "severity": "Error", "length": 80 },
    "abapdoc": true,           // re-enable a disabled rule
    "obsolete_statement": false // disable a rule
  },
  // Optional: override syntax version
  "syntax": { "version": "v757" }
}
```

配置文件中的规则会合并到自动检测到的预设（云端/本地部署）之上。通过 `rules` 参数进行的单次调用覆盖优先于配置文件。

**响应结构：**

- **`lint`** 返回：`[{ rule, message, line, column, endLine, endColumn, severity }]`
- **`lint_and_fix`** 返回：`{ fixedSource, appliedFixes, fixedRules, remainingIssues }` —— 请使用 `fixedSource` 作为修正后的代码
- **`list_rules`** 返回：`{ preset, presetSource, abapVersion, abapVersionSource, syntaxVersion, enabledRules, disabledRules, rules, disabledRuleNames, warnings }` —— 如上所述的生效配置与来源
- **`format`** 返回：纯文本（格式化后的 ABAP 源码）
- **`get_formatter_settings`** 返回：`{ indentation, style }`
- **`set_formatter_settings`** 返回：`{ indentation, style }`（合并后的生效设置）

**示例：**
```
SAPLint(action="lint", source="DATA lv_test TYPE string.\nlv_test = 'hello'.")
SAPLint(action="lint_and_fix", source="data lv_x type i.\nadd 1 to lv_x.", name="ZCL_TEST")
SAPLint(action="list_rules")
SAPLint(action="format", source="report ztest. data lv type string.")
SAPLint(action="get_formatter_settings")
SAPLint(action="set_formatter_settings", style="keywordLower")
SAPLint(action="lint", source="...", rules={"line_length": {"severity": "Error", "length": 80}})
```

---

## SAPDiagnose

服务端代码分析与运行时诊断：语法检查、ABAP 单元测试、ATC 检查、CDS
测试用例脚手架、活动/非活动对象状态、短转储（ST22）、ABAP profiler trace
布防/列表/分析、SM02 消息、Gateway 错误、本地部署的 STUSERTRACE 授权跟踪、
OData 性能探针（`sap-statistics`）、CDS Show-SQL，以及 ST05 trace 控制。

multi-target v1 在现有的 `read` scope 下包含 `atc` 和 `unittest`。它们不会修改
仓库对象，但会执行 SAP 工作负载，并可能创建临时工作列表/结果；
管理员可以用 `SAP_DENY_ACTIONS` 禁用它们。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `syntax`、`unittest`、`unittest_ci`、`atc`、`atc_ci`、`atc_variants`、`atc_exemption_proposal`、`cds_testcases`、`dumps`、`feed_schema`、`traces`、`trace_start`、`trace_requests`、`trace_cancel`、`system_messages`、`gateway_errors`、`object_state`、`quickfix`、`apply_quickfix`、`odata_perf`、`cds_sql`、`sql_trace_state`、`set_sql_trace_state`、`sql_trace_directory` 或 `authorization_trace` |
| `name` | string | 否 | 对象或包名称（unittest/object_state/quickfix/apply_quickfix 必填，以及不带对象的 syntax/atc；`cds_testcases` 和 `cds_sql` 则为 CDS 实体 / DDLS 源名称） |
| `objects` | array | 否 | ATC 或 syntax：1–20 个 `{type,name}` 条目，替代顶层的 `name`、`type` 或 `url`。Syntax 仅支持 `CLAS`、`INTF`、`PROG`、`DDLS`。ATC 支持 `CLAS`、`INTF`、`PROG`、`FUGR`、`DDLS`、`DCLS`、`BDEF`、`DDLX`、`SRVD`、`SRVB`、`TABL`、`DTEL`、`DOMA`。`TABL` 涵盖表和结构（`TABL/DT` 与 `TABL/DS` 别名）。名称和类型别名会被规范化。ATC 重复项只执行一次；syntax 重复项会被拒绝。不做包展开，也不做逐项的系统选择。`PROG` 仅限本地部署。 |
| `url` | string | 否 | 用于 `odata_perf`：要探测的相对主机的 OData 路径（取自 Fiori 应用的 Network 标签页），例如 `/sap/opu/odata4/sap/.../Entity?$filter=...`。必须是 ARC-1 所连接 SAP 系统上的路径 —— 绝对 URL 会被拒绝。 |
| `type` | string | 否 | 对象类型。`unittest` 支持 `CLAS`、`PROG`、`FUGR` 和 `DEVC`（包）；其他动作接受各自文档中说明的 ADT 类型。 |
| `sourceUri` | string | 否 | quickfix/apply_quickfix 使用的精确 ADT 源码 URI；默认为 type/name 对应的主源码。类内 include 请使用该参数。 |
| `version` | string | 否 | 用于 syntax：`active`（默认）或 `inactive`。 |
| `coverage` | boolean | 否 | 用于 `unittest`：在同一次额外往返中，还返回该对象的语句/分支/过程覆盖率，以及 `methodsBelowFull`（语句覆盖率低于 100% 的方法，最差的排在前面）。默认 false。 |
| `includeSubpackages` | boolean | 否 | 用于 `type="DEVC"` 的 `unittest`：`true` 包含包的整个子树；省略或 `false` 则仅选择实际所属包为 `name` 的对象。其他类型/动作接受省略或 `false`（包括客户端传入的 `"false"`），但拒绝 `true`。 |
| `resultFormat` | string | 否 | 用于 `unittest`：`legacy`（默认）、`structured` 或 `junit`；JUnit 在可用时使用 SAP 的公共异步 AUnit 端点，否则从 legacy 结果生成 JUnit。用于 `atc`：`legacy` 或 `structured`；`junit` 会被拒绝，因为 ATC 的 JUnit 输出尚未实现。其他动作拒绝该参数。专用 CLI 检查会自动选择其所需格式。 |
| `timeoutSeconds` | number | 否 | 用于 `unittest` 或 `atc`：执行与校验的时间预算；默认 `300`，范围 `1..3600`。超时属于证据不完整，绝不等于通过。用于 `atc_ci` / `unittest_ci`：总时间预算，默认 `600`，范围 `1..3600`。 |
| `source` | string | 否 | 当前源码（`quickfix` 和 `apply_quickfix` 必填） |
| `line` | number | 否 | 源码行号（`quickfix` 和 `apply_quickfix` 必填） |
| `column` | number | 否 | 源码列号（`quickfix` 和 `apply_quickfix` 可选，默认 `0`） |
| `proposalUri` | string | 否 | 来自 `quickfix` 响应的 quickfix 提案 URI（`apply_quickfix` 必填） |
| `proposalUserContent` | string | 否 | 来自 `quickfix` 响应的不透明提案状态（`apply_quickfix` 必填） |
| `proposalAffectedObjects` | array | 否 | quickfix 返回的可选受影响对象行。应用多对象提案时请保留每个 URI 并包含当前内容。 |
| `id` | string | 否 | 要取消的转储 ID、profiler trace ID 或已布防的 trace 请求 ID。列表类动作请省略。 |
| `detailUrl` | string | 否 | 用于 Gateway 错误详情：规范化的相对主机路径 `/sap/bc/adt/gw/errorlog/...`。绝对 URL、路径穿越、编码分隔符和非规范化编码都会被拒绝。 |
| `errorType` | string | 否 | 通过 `id` 而非 `detailUrl` 请求详情时所需的 Gateway 错误类型，例如 `Frontend Error`。 |
| `user` | string | 否 | 转储、运行时信息源或 `authorization_trace` 的 SAP 用户过滤条件 |
| `filters` | array | 否 | 仅用于转储列表：目标公开的 `{attribute, operator, values}` 条件，以 AND 组合；最多八个条件，包含 `user` |
| `authObject` | string | 否 | 用于 `authorization_trace`：过滤到单个授权对象，例如 `S_TCODE` |
| `from` | string | 否 | `dumps`/`system_messages`/`gateway_errors` 的时间下界。 |
| `to` | string | 否 | `dumps`/`system_messages`/`gateway_errors` 的时间上界。 |
| `onlyFailures` | boolean | 否 | 用于 `authorization_trace`：只返回被拒绝的检查（`RC <> 0`） |
| `maxResults` | number | 否 | 最大结果数（转储/信息源默认 50，`authorization_trace` 和 `traces` 命中列表默认 100；有安全上限） |
| `sections` | array | 否 | 详情模式下的转储章节 ID，例如 `["kap0","kap3","kap8"]`；省略则使用聚焦的默认值。 |
| `includeFullText` | boolean | 否 | 仅用于转储详情：包含完整的格式化文本块。默认 false 以限制 token 消耗。 |
| `worklistId` | string | 否 | 现有的结构化 ATC 工作列表 ID，`atc_exemption_proposal` 必填 |
| `markerId` | string | 否 | 所选检查结果的精确 `quickfixInfo`，`atc_exemption_proposal` 必填 |
| `variant` | string | 否 | ATC 检查变体名称（`atc` / `atc_ci`；`atc_variants` 的名称过滤条件） |
| `packages` | array | 否 | `atc_ci` / `unittest_ci` 的对象集合：显式的包名称（1..40 个字符）。两个列表合计最多 50 个条目。 |
| `packageTrees` | array | 否 | `atc_ci` / `unittest_ci` 的对象集合：包及其子包。 |
| `configuration` | string | 否 | `atc_ci`：可选的 ATC 配置名称。 |
| `includeReportXml` | boolean | 否 | CI 类动作：包含 XML 报告，总量上限 256 KiB（默认 false）。 |
| `failOnSeverity` | string | 否 | `atc_ci`：`error`（默认）、`warning` 或 `info` |
| `sqlOn` | boolean | 否 | 用于 `set_sql_trace_state`：`true` 布防 ST05 SQL trace，`false` 解除布防（可与 `user` 组合，过滤到单个 SAP 用户） |
| `analysis` | string | 否 | 用于 trace 详情：`hitlist`、`statements` 或 `dbAccesses` |
| `traceUser` | string | 否 | 用于 `trace_start`/`trace_requests`：被跟踪/列举其匹配执行的 SAP 用户；默认为连接用户。 |
| `processType` | string | 否 | 用于 `trace_start`：`any`、`http`（默认）、`dialog`、`batch` 或 `rfc`。 |
| `objectType` | string | 否 | 用于 `trace_start`：`any`、`url`、`transaction`、`report` 或 `functionModule`；省略时从 `processType` 推断。 |
| `maxExecutions` | number | 否 | 用于 `trace_start`：要捕获的匹配执行次数（默认 1）。 |
| `expiresHours` | number | 否 | 用于 `trace_start`：已布防请求到期前的小时数（默认 24）。 |
| `sqlTrace` | boolean | 否 | 用于 `trace_start`：捕获 SQL/数据库访问（默认 true；`dbAccesses` 分析需要它）。 |
| `aggregate` | boolean | 否 | 用于 `trace_start`：聚合捕获的 trace（默认 true）。 |
| `description` | string | 否 | 已布防 trace 请求的可选标签。 |

**动作：**

- **`syntax`** —— 在一次检查请求中检查显式的 `objects` 列表（非活动版本会为每个程序额外增加一次元数据读取；参见[批量语法检查](#批量检查多个对象的语法错误)）。对于单个对象，请优先使用 [SAPRead 语法检查](#只读语法检查)。`version` 默认为 active；inactive 检查的是已保存的草稿。对单个对象而言，可选的 `source` 会检查未保存的文本而不写入。返回带行号、列号和消息的错误/警告；`checked:false` 表示未执行校验。
- **`unittest`** —— 为单个 `CLAS`、`PROG` 或 `FUGR`，或为整个 `DEVC` 包运行 ABAP 单元测试，最大风险等级固定为 **harmless**（`dangerous=false`、`critical=false`），并启用全部三种时长类别。包范围默认精确匹配；`includeSubpackages=true` 明确包含子树。原生 JUnit 使用 SAP 的包对象集合；legacy、覆盖率和佐证运行则使用解析出的可执行根。ARC-1 会在运行前后读取包成员和活动源码。成员/源码发生变化、源码不可读、对象 URI 无效以及 1,000 行的包搜索上限都属于证据不完整，绝不等于通过。返回按测试类/方法划分的结果，含状态、警告消息和执行时间。风险等级被拒绝属于跳过/证据不完整，而不是测试通过。传入 `coverage=true` 还会通过第二次到覆盖度测量端点的 ADT 往返返回 **语句 / 分支 / 过程** 覆盖率（各自为 `{executed, total, percent}`）以及 **`methodsBelowFull`** —— 语句覆盖率低于 100% 的方法，最差的排在前面 —— 输出变为 `{tests, coverage}`。这是尽力而为的结果 —— 如果覆盖度端点不可用，测试仍会返回并附带 `coverageNote`。使用 `resultFormat="structured"` 可获得明确的结果/完整性证据，使用 `resultFormat="junit"` 可获得原生/生成的 JUnit；后者仍会将公共端点结果与一次 harmless 的 legacy 运行做对账，以免缺失的风险警告把结果染成绿色。
- **`unittest_ci`** —— 面向显式包/包树的单目标 CI 适配器。在一个截止时间内，对每个包运行现有的仅 harmless 的原生 AUnit API，并加上 legacy 与活动源码对账。空结果集、全跳过、缺失测试或其他不完整的证据都会设置 `fail:true` 和 `status:"incomplete"`；失败也会设置 `fail:true`。返回总数和逐包结果。没有危险测试或失败绕过开关。需要 API 可用性和常规的 ADT 源码访问权限。使用已配置的 SAP 身份；BTP API 授权可能需要 `SAP_COM_0735`。
- **`atc`** —— 运行 ATC（ABAP Test Cockpit）检查。返回检查结果，含优先级、检查标题、消息、URI、行号，以及 quickfix 元数据（`quickfixInfo`、`hasQuickfix`）。可选的 `variant` 参数用于自定义检查变体。**请省略它 —— ARC-1 会绑定系统配置的检查变体**（来自 ATC customizing 的 `systemCheckVariant`）—— SAP 本身会把空的 `checkVariant` 映射到字面名为 `DEFAULT` 的 Code Inspector 变体，这通常不是系统实际配置的变体。未知的 `variant` 名称会被**拒绝**，而不是被静默替换（否则 SAP 会运行 `DEFAULT` 且仍返回 HTTP 200）。`resultFormat="structured"` 会报告实际绑定的变体以及 `variantSource`（`requested` \| `systemDefault` \| `sapFallback`，最后者表示 `/atc/customizing` 不可用）。在提供异步 ATC 运行的系统上，ARC-1 会沿 SAP 的运行状态资源等待到 `Completed` 再取回工作列表；无法识别的非失败状态会继续轮询，而不会被误判为终态失败。较旧的同步系统会退回到在完整工作列表响应上静默十秒的间隔，并排除 SAP 易变的根时间戳，因此同步回退的正常收敛大约多花十秒。不安全或缺失的异步状态位置绝不会被跟随；ARC-1 会改为保留任何已收敛的工作列表检查结果，但仍标记结果为不完整。失败和超时路径出于同样原因会做最后一次尽力而为的工作列表读取。结构化结果会把成功的生命周期证据标识为 `completionEvidence`（`asyncRunCompleted` \| `legacyWorklistSettled`），并暴露 `runStatus`。同步的 `<worklistRun>` 正文可以提供具名的信息性 `findingStatistics`（`errors`、`warnings`、`infos`、`total`）以及 `runInfos`；现代的异步 HTTP 201 响应正文为空，因此这些字段为 `null` 和 `[]`。已废弃的 `expectedFindingCount` 字段仍作为 `findingStatistics.total` 的别名保留以兼容响应，但它不驱动 `truncated` 或 `complete`。`truncated` 为兼容性而保留，在 SAP 暴露独立可靠的截断信号之前始终为 `false`。`variantSource` 也可能是 `"requestedUnverified"`，表示你指定了某个变体但变体列表不可达，ARC-1 因而无法确认 SAP 是否遵守了该变体。默认（非 `structured`）载荷包含 `findings`、`variant` 和 `variantSource`；不完整的默认结果是以错误形式返回的，其 JSON 正文仍包含任何已找回的检查结果。当自动化必须区分完整运行与缺失/错误的对象集合完整性标记、零对象结果、格式错误的对象/检查结果证据、被取消/超时的运行，或尚未收敛的 legacy 工作列表时，请使用 `resultFormat="structured"`。
- **`atc_ci`** —— 单目标 ATC CI API（`/sap/bc/adt/api/atc/runs`）。在启动前会探测可用性，并校验每个选定的包以及非空的选择。默认变体为 `ABAP_CLOUD_DEVELOPMENT_DEFAULT`；请设置目标上可用的变体。按 `failOnSeverity`（默认 error）评估所有 Checkstyle 检查结果，最多返回 200 条并附带 `truncated`。只有在校验选择之后，空但有效的 Checkstyle 才算通过。本地超时返回不完整证据，并附带运行路径和最后的状态/进度；重试前请先查看已有的运行。API 可达并不能证明后台作业能启动。BTP 授权可能需要 `SAP_COM_0901`。ARC-1 在 BTP ABAP Environment 上支持该 CI 服务；已知的本地部署目标会在发出任何 SAP 请求之前被拒绝。测试过的 816 部署从未调度其请求的运行；758 在一次短暂检查中也一直处于 `Not Yet Started`。请在该系统上用 `atc`、`type="DEVC"` 检查包，它包含子包。如果系统类型未知且运行在 60 秒内始终处于 `Not Yet Started`，ARC-1 会返回 `incomplete` 并给出该提示。已知的 BTP 目标以及已有进展的运行会保留完整超时。请先查看保留的运行再启动另一个；ARC-1 不会取消它。当检测不可用时，`SAP_SYSTEM_TYPE=btp` 可显式选择 BTP 行为。

两个 CI 动作都不包含在 multi-target 模式中。软件组件的选择要推迟到其范围和完整性可被验证之后。`includeReportXml=true` 只在 256 KiB 总上限内包含 XML（默认 false）：`atc_ci.reportXml` 或 `unittest_ci.results[].reportXml`；更大的报告会明确省略，但保留结果路径。这些动作使用常规的 ARC-1 认证/发现/CSRF，不提供通信用户绕过。本实现尚未验证 BTP 通信安排（communication arrangement）的完成情况。

- **ATC 对象批量** —— `objects` 对所选对象使用一个原生工作列表。如果已完成的运行遗漏了某些对象，ARC-1 会尝试再发一个只包含这些对象的批次，使用相同的已确认变体、SAP 身份和原始超时。在 legacy 系统上，如果剩余时间不足以覆盖最短的十秒收敛窗口，则跳过校验。失败、格式错误、超时或变体未确认的运行不会触发该校验。首次运行的检查结果在校验失败时依然保留。不会进行逐对象重试，也不会自动分块。20 条的上限在去重之前适用；更大的选择必须显式拆分。DDIC 的 `TABL`、`DTEL` 和 `DOMA` 使用 ATC 的 R3TR 对象引用，因此表和结构的选择不需要编辑器/子类型查找，也不依赖 `/ddic/tables` 的可用性。SAP 在某个检查变体下仍可能遗漏活动的 DDIC 对象；这些仍属未知/不完整。`FUNC` 和 `INCL` 不在批量契约范围内；`DEVC` 仍可通过现有的单对象/包调用使用。

  批量响应始终包含 `complete`、有序的 `coverage`、扁平的 `findings` 和独立的 `runs` 元数据。每个 coverage 条目包含规范的 `type`、`name`、输入 `uri`、`status`（`reported` 或 `notReported`）、可为空的 `findingCount` 以及 `worklistId`。缺失的记录意味着**未知**，而不是干净，也不是该对象不存在的证据。只有在完整运行中来自唯一对象记录的零值才会被报告。检查结果携带其所属的 `object`（`type` 和 `name`）和 `worklistId`，包括定位在类 include 中的检查结果。检查结果的 `uri` 仍是其实际源码位置；请求的对象根 URI 可在 coverage 中获取。属于其他受支持根标识的检查结果（包括首次运行中重复的对象）不计入该运行的批量贡献。落在受支持根类型之外的记录（例如函数模块和 include）可能属于被请求的容器：ARC-1 会保留它们的检查结果并把该运行标记为不完整、覆盖计数未知，而不是猜测归属或报告该容器干净。每次运行的总数描述整个返回的工作列表，`excludedFindingCount` 只记录实际被排除的检查结果。未分配、无归属或自相矛盾的证据仍属不完整。`requestedObjectCount` 包含重复项；`uniqueObjectCount` 和 `reportedObjectCount` 不包含。`verificationAttempted` 记录是否尝试了第二次运行。两次运行观测到的是不同的执行时刻，因此检查期间请保持源码稳定；这不是原子快照。默认/legacy 的不完整批量会返回工具错误；结构化调用方必须先检查 `complete === true`，再评估检查结果优先级。现有的单对象输出保持不变。通用 CLI 通过 `arc1-cli call SAPDiagnose --json batch.json` 接受同样的 JSON。

- **`atc_exemption_proposal`** —— 基于 SAP_BASIS 758 或 816 上一次已完成的单对象本地 ATC 运行，准备一份豁免提案。请通过同一个 ARC-1 进程用 `resultFormat="structured"` 运行 `atc`。使用其现有的 `worklistId` 和所选检查结果的 `quickfixInfo` 作为 `markerId`。ARC-1 最多保留 256 条近期已完成运行的关联，不持久化检查结果或标记。重启之后、被路由到不同副本之后，或关联被逐出之后，请重复执行结构化 ATC。HTTP 调用需要认证。OIDC 调用方可以用同一签发方和同一主体刷新令牌。其他 HTTP 调用方使用同一个已验证的凭据。SAP 自身的授权规则仍然适用。结果报告 `available`、`sapStatus`、受影响对象，以及 SAP 提供提案时的包和限制选项。豁免申请、审批和已存储对象的访问是彼此独立的 SAP 操作。集中/委管模式、BTP 和 multi-target 不在此动作覆盖范围内。
- **`atc_variants`** —— 列出本系统提供的 ATC 检查变体，以及系统默认变体（即未传 `variant` 时 `atc` 绑定的那个）。只读。`variant` 参数同时充当可选的名称过滤条件（`*` = 全部；例如 `variant="ABAP_CLOUD*"`）。返回 `{ systemDefault, filter, count, variants: [{ name, description }] }`。用它来发现传给 `action="atc"` 的确切 `variant` 字符串。
- **`cds_testcases`** —— 获取 SAP 为某个 CDS 实体推荐的 ABAP Unit 测试用例（CDS Test Double Framework）。需要 `name`（CDS 实体 / DDLS 源名称；不需要 `type`）。每个可测试语义返回一条建议 —— 整个视图（`semanticType: "NONE"`）、每个计算字段（`"CALCULATION"` + `calculatedField`），以及 `"CAST"`/`"JOIN"`/`"CASE"` 表达式 —— 每条都带建议的 `testMethod` 名称和 `description`，外加用于搭建 `cl_cds_test_environment` 测试类的 `hint`。**只读。** 仅在 **SAP_BASIS 8.16+（ABAP Platform 2025 / S/4HANA 2025）** 上可用 —— 受发现机制控制，因此较旧的 release 会返回明确的「需要 8.16+」提示。AI 驱动的测试数据/测试方法*生成*（Joule for Developers）有意**不**暴露。

- **服务端驱动类型：** 语法/ATC 以及传输检查/历史使用已注册的 URL；ATC 可能仍不完整。ABAP Unit 和 ATC 批量会拒绝这些类型。`object_state` 在能够验证版本标识之前拒绝这些类型。

- **`object_state`** —— 比较单个对象的活动与非活动源码版本。对于 `CLAS`，ARC-1 会检查主源码、定义、实现、宏和 testclasses include（每个类最多 10 个并行读取；大量扫描类时改为顺序调用）。返回 ETag、字节长度、SHA-256 哈希和差异标记，而不返回完整源码。适用于诊断活动类与非活动类 include 不一致导致的激活失败。服务端驱动类型会被拒绝，因为 SAP 可能用一个版本替换另一个；仅凭哈希相同无法证明版本标识。对这些类型请使用带显式 `version` 的 `SAPRead`。
- **`quickfix`** —— 为特定源码位置获取 SAP quickfix 提案（`name`、`type`、`source`、`line`、可选的 `column`）。类/接口必须已存在于 SAP；不要求激活，也不要求保存所提供的编辑。返回包含 `uri`、`type`、`name`、`description`、`userContent` 的提案条目。
- **`apply_quickfix`** —— 应用一个提案（`proposalUri` + `proposalUserContent`）并返回文本增量（范围 + 替换内容）。该类/接口必须仍然存在。请保留返回的空白字符，审查受影响对象，并对编辑后的缓冲区做语法检查：SAP 可能建议不完整的类型。这不会写入源码；请用 `SAPWrite` 持久化。
- **`dumps`** —— 列出短转储（ST22），最新优先，支持 `user`、`from`、`to`、`maxResults` 和可选的类型化 `filters`。带 `id` 时：读取完整详情，包括错误类型、异常、程序、调用栈和格式化输出；详情模式下拒绝使用 filters。SAP_BASIS 7.50 没有 ADT 转储详情资源：在该版本上，详情就是来自 SAP 转储信息源的摘要（头部、发生了什么、错误分析、终止点、源码摘录、活动调用），标记为 `origin: "feed-summary"`，默认整体返回。该信息源在 7.50 上只覆盖最近 24 小时；变量值和更早的转储仍留在 ST22 中。低于 7.53 的版本可能适用该限制（其时间窗已在 7.50 上验证）。超出该范围的请求会在未变的 JSON 数组之后附带第二个文本块，给出按 SAP 时钟推算的有效起始时间。在那里空列表也可能意味着缺少 ST22 授权。
- **`feed_schema`** —— 可选地发现支持的转储属性/操作符；仅接受 `action`。已知过滤条件可以直接调用。
- **`traces`** —— 列出 ABAP profiler trace。不带 `id`：返回 trace 列表，含状态、运行时长（µs）和 `isAggregated`。带 `id` + `analysis`：`hitlist` = 带命中次数和毛/净时间（µs）的热点，按 SAP 的净时间排序取前 100 条（`maxResults` 最大 5000 可返回更多）；`statements` = 调用序列，仅适用于非聚合的 trace（在 7.50–8.16 上观察到：SAP 会略去耗时 0 µs 的调用，且这些行不带 `hitCount`，因此请从 `hitlist` 获取调用次数）；`dbAccesses` = 带访问次数、缓冲命中次数、访问时间（µs）和调用程序的表。
  每次 `statements` 读取的解码响应字节预算为 4 MiB，包含所有尝试和重试。若读取超出预算，请改用 `hitlist` 查找热点，或在 SAP ADT 中打开调用序列。
- **`trace_start`** —— 为下一次匹配执行布防一个 ABAP profiler 请求。默认为连接用户发起的下一个 HTTP 请求，并开启 SQL 捕获。这会改变 SAP 的 trace 请求状态，需要 `write` scope 且 `SAP_ALLOW_WRITES=true`；复现负载后，通过 `traces` 读取结果。
  捕获上限在 `aggregate=false` 时为 256 KB，使用默认聚合时为 100 KB。
- **`trace_requests`** —— 列出已布防的 profiler 请求，可选按 `traceUser` 过滤。只读。
- **`trace_cancel`** —— 按 `id` 取消一个已布防的 profiler 请求。会修改数据；需要 `write` scope 且 `SAP_ALLOW_WRITES=true`。
- **`system_messages`** —— 列出 SM02 系统消息，可选使用 `from`/`to`、`user` 和 `maxResults` 信息源过滤条件。只读。
- **`gateway_errors`** —— 列出本地部署的 `/IWFND/ERROR_LOG` 条目；使用返回的规范化 `detailUrl` 请求详情，或使用 `id` 加 `errorType`。只读。
- **`odata_perf`** —— 诊断 Fiori/OData 请求*为何*缓慢。传入 `url`（应用中 Network 标签页里相对主机的 OData 路径）；ARC-1 会带上 `?sap-statistics=true` 对其执行 GET 请求并用挂钟计时器计量，然后返回服务端的时间分解（`gwtotal`、`gwapp`、`gwappdb` = 数据库时间、`gwfw`/`gwhub` = 框架、`icfauth` = 认证），以及一个 `verdict`，把你引导到占主导的成本项（`db` → 检查 CDS 查询 / `cds_sql` / ST05；`app` → ABAP profiler `traces`；`framework` → 元数据/首次调用；`auth` → ICF/DCL）。只读 GET；像数据预览一样受开关控制（`SAP_ALLOW_DATA_PREVIEW`）。该 OData 服务必须位于 ARC-1 所连接的同一 SAP 主机上。较旧的 release（例如 NW 7.50）可能只报告一个 `gwhub` 总数而没有逐组件分解 → verdict 会如实说明，而不是猜测。
- **`authorization_trace`** —— 从 `SUAUTHVALTRC` 读取长期的本地部署 **STUSERTRACE** 跟踪，通过 `TOBJ` 解码位置字段的值，并返回用户、应用程序、授权对象、结果码、被检查的值、ABAP 代码位置和首次出现的时间戳。可选的 `user`、`authObject`、`onlyFailures` 和 `maxResults` 可缩小读取范围；在有上限的结果集内，条目按最新优先排序。需要 `data` scope、`SAP_ALLOW_DATA_PREVIEW=true`，以及对 `SUAUTHVALTRC` 和 `TOBJ` 的 SAP 表读取授权；绝不需要自由 SQL。这不是 SU53 的实时最近失败缓冲区：它只包含启用 `auth/auth_user_trace` 期间记录的检查，ARC-1 也无法切换该 profile 参数。因此每次响应都报告 `traceState.status="unknown"`，并警告已持久化的行并不能证明跟踪当前处于活动状态；空响应还会附带 RZ11/profile 激活指引。请在 RZ11 中确认当前值：`N` 表示未激活，`F` 表示只记录 STUSERTRACE 中维护的过滤条件（推荐；至少需要一个过滤条件），`Y` 表示记录所有用户/应用程序类型。RZ11 的动态修改在重启前一直有效；当所有应用服务器实例都必须参与时，请选择 **Change on All Servers**，并通过已批准的 Basis profile 工作流维护 `DEFAULT.PFL` 以获得持久设置。ABAP Cloud 用户应使用 *Display Authorization Trace* Fiori 应用。
- **`cds_sql`** —— 显示 CDS 视图编译出的原生 SQL（ADT 的 "Show SQL Create Statement"）。传入 `name`（CDS DDL 源 / DDLS，例如 `I_CURRENCY`）。返回 `CREATE VIEW` 语句 —— 即慢速实体背后的联接/扫描。只读。已在 NW 7.50、S/4HANA 2023（758）和 ABAP Platform 2025（816）上验证；在 7.50 上该语句是经典的 DB `VIEW`。
- **`sql_trace_state`** —— 读取当前的 ST05 trace 状态（按应用服务器分别列出 SQL/缓冲区/入队/RFC/HTTP/APC/AMC/认证的开或关，以及当前过滤条件）。只读。
- **`set_sql_trace_state`** —— 布防或解除布防 ST05 SQL trace。需要 `sqlOn`（`true` = 布防，`false` = 解除布防）；可选的 `user` 把 trace 过滤到单个 SAP 用户。会修改服务器 trace 状态 → 需要 `SAP_ALLOW_WRITES`。工作流：布防 → 复现慢请求 → 用 `sql_trace_directory` 获取记录查看器链接。
- **`sql_trace_directory`** —— 返回在哪里读取记录下来的 SQL。ADT 没有 SQL 记录端点；SAP 通过 `/st05/trace/directory` 返回 **Technical Monitoring Cockpit 的 "SQL Trace Analysis" 深层链接** —— ARC-1 返回该 URL（在浏览器中打开；需要 `/sap/bc/stmc` SICF 服务处于活动状态）。只读。*（更丰富的 ADT 原生记录读取器是 ABAP Cross Trace API —— 计划中的后续工作。）*

**示例：**
```
SAPDiagnose(action="syntax", type="CLAS", name="ZCL_ORDER")
SAPDiagnose(action="unittest", type="CLAS", name="ZCL_ORDER")
SAPDiagnose(action="unittest", type="CLAS", name="ZCL_ORDER", coverage=true, resultFormat="structured")
SAPDiagnose(action="unittest", type="DEVC", name="ZORDER", resultFormat="structured")
SAPDiagnose(action="unittest", type="DEVC", name="ZORDER", includeSubpackages=true, resultFormat="junit")
SAPDiagnose(action="unittest_ci", packages=["ZFOO"], includeReportXml=true)
SAPDiagnose(action="atc", type="PROG", name="ZTEST_REPORT", variant="DEFAULT", resultFormat="structured")
SAPDiagnose(action="atc", objects=[{type:"CLAS",name:"ZCL_ORDER"},{type:"INTF",name:"ZIF_ORDER"}])
// DDIC selection example: choose an applicable variant and inspect complete/coverage; omitted objects stay unknown.
SAPDiagnose(action="atc", objects=[{type:"TABL",name:"ZORDER"},{type:"DTEL",name:"ZORDER_ID"},{type:"DOMA",name:"ZORDER_ID"}], resultFormat="structured")
SAPDiagnose(action="atc_exemption_proposal", worklistId="<worklist-id>", markerId="<finding-quickfixInfo>")
SAPDiagnose(action="atc_ci", packages=["ZFOO"], failOnSeverity="error", timeoutSeconds=600)
SAPDiagnose(action="cds_testcases", name="I_CURRENCY")              — SAP-suggested unit-test cases for a CDS view (8.16+)
SAPDiagnose(action="object_state", type="CLAS", name="ZBP_DM_PROJECT")
SAPDiagnose(action="quickfix", type="CLAS", name="ZCL_ORDER", source="<current_source>", line=42, column=1)
SAPDiagnose(action="apply_quickfix", type="CLAS", name="ZCL_ORDER", source="<current_source>", line=42, column=1, proposalUri="/sap/bc/adt/quickfixes/...", proposalUserContent="<opaque_state>")
SAPDiagnose(action="dumps")
SAPDiagnose(action="dumps", user="DEVELOPER", maxResults=10)
SAPDiagnose(action="dumps", from="2026-09-15", to="2026-09-20T23:59:59Z")
SAPDiagnose(action="dumps", maxResults=500)  # SAP serves 100 per request; ARC-1 pages the rest
SAPDiagnose(action="dumps", id="20260409_123456_DUMP_ID")
SAPDiagnose(action="traces")
SAPDiagnose(action="traces", id="TRACE123", analysis="hitlist")
SAPDiagnose(action="traces", id="TRACE123", analysis="dbAccesses")
SAPDiagnose(action="trace_start", processType="http", objectType="url", maxExecutions=1, description="Reproduce slow OData")
SAPDiagnose(action="trace_requests", traceUser="DEVELOPER")
SAPDiagnose(action="trace_cancel", id="REQUEST123")
SAPDiagnose(action="system_messages", maxResults=20)
SAPDiagnose(action="gateway_errors", maxResults=20)
SAPDiagnose(action="odata_perf", url="/sap/opu/odata4/sap/zui_mup/.../SerialNumbers?$filter=...")  — where did the time go (DB vs ABAP vs framework)
SAPDiagnose(action="authorization_trace", user="AUTH_TEST", onlyFailures=true, maxResults=20) — denied STUSERTRACE checks (on-prem; data-preview gated)
SAPDiagnose(action="cds_sql", name="I_CURRENCY")                    — the native SQL CREATE VIEW behind a CDS entity
SAPDiagnose(action="sql_trace_state")                               — is the ST05 SQL trace on? for whom?
SAPDiagnose(action="set_sql_trace_state", sqlOn=true, user="DEVELOPER") — arm the SQL trace for one user (needs SAP_ALLOW_WRITES)
SAPDiagnose(action="sql_trace_directory")                           — get SAP's SQL Trace Analysis deep-link to read the records
```

### 批量检查多个对象的语法错误

用显式的存储对象列表调用 `SAPDiagnose`：

```json
{
  "action": "syntax",
  "objects": [
    { "type": "CLAS", "name": "ZCL_ORDER" },
    { "type": "DDLS", "name": "ZI_ORDER" }
  ],
  "version": "active"
}
```

- 最多 20 个不同的类、接口、程序或 CDS 定义。程序仅限本地部署。
- `active` 是默认值；`inactive` 请求检查草稿。对于未保存的文本或其他对象类型，
  请使用现有的单对象 `SAPRead(type="SYNTAX", objectType, name, source?)`。
- 每个对象为 `passed`、`failed` 或 `not-checked`。当报告缺失、含糊或无归属时，
  整体结果为 `incomplete`；请检查逐对象的检查结果，包括已知失败。
- 一次原生检查请求（`inactive` 时每个程序额外一次元数据读取），共享 30 秒
  截止时间；检查和元数据读取各有 512 KiB 的响应正文上限。不做自动的
  单对象重试。批量检查时省略顶层 `name`、`type`、`url` 和 `source`。
- 这检查的是执行时刻存储的源码。它不能证明历史传输快照、
  激活成功或源码哈希。即使语法通过，SAP 也可能报告警告。

类/接口/程序/CDS 批量在 A4H/001 上以只读方式测试过（此前记录的 758 SP02），
其中包括一个已存在的非活动错误和一个不存在的程序。线上 BTP/PP 和其他 release 尚未
限定。[计划与证据](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-10-19-bounded-syntax-checks.md)。

### 定位某个运行时错误

已知过滤条件时直接调用列表接口：

```json
{
  "action": "dumps",
  "from": "2026-10-17",
  "to": "2026-10-17T23:59:59Z",
  "maxResults": 20,
  "filters": [{ "attribute": "runtimeError", "operator": "equals", "values": ["MESSAGE_TYPE_X"] }]
}
```

如果 SAP 未公开某个属性/操作符，该调用会返回错误，而不会列出未过滤的
转储。`SAPDiagnose({"action":"feed_schema"})` 有助于挑选受支持的过滤条件；
没有强制的发现步骤。每次带过滤条件的调用都会针对所选目标进行校验。

| 契约 | 行为 |
|---|---|
| 组合 | 扁平 AND，最多八个条件，包含非空的 legacy `user`；不支持 OR 或嵌套表达式 |
| 取值 | 按公开说明为一个或两个值。字符串：1–128 个 ASCII 字母/数字或 `_ / $ . -`（不含空格）。拒绝通配符、空白和查询分隔符。日期时间：有效的 UTC `YYYYMMDDHHMMSS`。 |
| 分页 | 沿用现有的包含式 `from`/`to`、去重和 500 行上限；每一页都保留过滤条件。同一秒内重复翻页仍会报错。 |
| 预算 | 带过滤的列表：30 秒，schema/page 正文累计 2 MiB。独立 schema：15 秒 / 256 KiB。无共享 schema 缓存。 |
| 兼容性 | 常规的列表/详情调用保持其请求行为。`filters: []` 按省略处理。`user` 与过滤条件组合时必须满足更严格的字符串规则。 |
| 策略 | 两个动作都要求 read scope。禁用 `SAPDiagnose.feed_schema` 会隐藏显式发现；允许的 `dumps` 仍会在内部校验自己的过滤条件。 |

该提取在 A4H/001 上经过了线上限定（最后记录的 SAP_BASIS 758 SP02）。其他目标、
属性和操作符需要各自限定；仅有公开的元数据并不能证明语义匹配。[验证与遗留差距](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-17-dump-filter-extraction.md)。

### Quickfix 工作流

1. 运行 `SAPDiagnose(action="atc" ...)` 或 `SAPDiagnose(action="syntax" ...)`。
2. 对于 ATC 检查结果，检查 `hasQuickfix: true`。
3. 针对相应的行/列调用 `SAPDiagnose(action="quickfix", ...)`。
4. 选定一个提案并调用 `SAPDiagnose(action="apply_quickfix", ...)` 以获取增量。
5. 将完全一致的增量应用到原始缓冲区，保留空白字符。在通过 `SAPWrite(action="update" | "edit_method", ...)` 保存之前，
   审查每个受影响的对象并对编辑后的源码做语法检查。

---

## SAPManage

探测并报告 SAP 系统能力，查看对象缓存状态，管理包（DEVC）和
经典 FLP 生命周期操作，并设置对象的 API release 契约。

**动作：**
- `probe` —— 立即重新探测 SAP 系统（特性探测 + 授权检查 + ADT 发现刷新）。检测可选特性。
- `features` —— 获取上次探测缓存的特性状态（快速，无 SAP 往返）。
- `cache_stats` —— 返回由请求驱动的缓存统计：缓存的源码、legacy 依赖图行、已 release 的 API，以及按用户名的非活动列表会话缓存（`inactiveListCache.userCount`、`inactiveListCache.totalEntries`）。
- `create_package` —— 通过 `/sap/bc/adt/packages` 创建包（`DEVC`）。
- `delete_package` —— 通过锁定/删除/解锁删除一个包。
- `change_package` —— 将已有对象移动到另一个包（DEVC 重新分配）。
- `set_api_state` —— 将一个受支持的 API release 契约设置为 `RELEASED` 或 `NOT_RELEASED`。ARC-1
  读取该契约，仅转换其中可写的子集，写回后再读回。受支持的
  契约和可见性默认值来自 SAP，不会被 ARC-1 扩大。对于带 `name` 的 `objectType="FUNC"`，
  ARC-1 会通过搜索解析函数组；解析不到时传入 `objectUri`。
- `flp_list_catalogs` —— 列出 FLP 设计器目录。`flp_*` 动作面向经典的磁贴/目标映射模型，该模型自 S/4HANA 2023 起已废弃，且未被 Work Zone 内容暴露 v2 联邦化 —— 其后继是 Launchpad App Descriptor Item（`SAPRead type=UIAD`）。业务目录是另一套模型（`/UI2/FLPCM_CUST`），不在此管理。
- `flp_list_groups` —— 从 `/UI2/FLPD_CATALOG` 列出 FLP 组（`Pages`）。
- `flp_list_tiles` —— 列出目录中的磁贴/目标映射。
- `flp_create_catalog` —— 创建一个 FLP 设计器目录。
- `flp_create_group` —— 创建一个 FLP 组。
- `flp_create_tile` —— 在 FLP 目录中创建磁贴。
- `flp_add_tile_to_group` —— 将目录磁贴实例分配到某个组。
- `flp_delete_catalog` —— 删除一个 FLP 设计器目录。

**未确认的 FLP 创建：** 在 HTTP 429/5xx 或响应丢失之后，目录/组/磁贴的创建和磁贴分配
不会重放。SAP 可能已经创建了该条目；
再次创建之前请先查看它。目录、组和目录磁贴请使用 `flp_list_catalogs`、`flp_list_groups` 和
`flp_list_tiles`。这些动作不列出
组成员关系；请在 SAP Fiori Launchpad Designer 中查看某个组的磁贴。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `probe`、`features`、`cache_stats`、`create_package`、`delete_package`、`change_package`、`set_api_state`、`flp_list_catalogs`、`flp_list_groups`、`flp_list_tiles`、`flp_create_catalog`、`flp_create_group`、`flp_create_tile`、`flp_add_tile_to_group`、`flp_delete_catalog` |
| `name` | string | 否 | `create_package` 和 `delete_package` 必填（包名称） |
| `description` | string | 否 | `create_package` 必填（包描述） |
| `superPackage` | string | 否 | `create_package` 的父包。在 BTP 上必填（本地开发用 `ZLOCAL`）。在本地部署上可选（本地包用 `$TMP`）。 |
| `softwareComponent` | string | 否 | `create_package` 的可选软件组件。本地部署默认为 `LOCAL`，BTP 上默认为 `ZLOCAL`。 |
| `responsible` | string | 否 | 包负责人 ABAP 用户（XUBNAME，最长 12 个字符）。BTP 上默认为当前 ADT 用户，并可回退到同一客户端先前创建的对象的创建者。本地部署上默认为连接用户。若无法解析，请显式传入 ABAP 用户。 |
| `transportLayer` | string | 否 | `create_package` 的可选传输层 |
| `recordChanges` | boolean | 否 | 新包是否在传输请求中记录对象更改。默认值取决于软件组件/传输层上下文；字面为 LOCAL 的包默认为 false。 |
| `packageType` | string | 否 | `create_package` 的可选包类型：`development`、`structure`、`main`（默认：`development`） |
| `transport` | string | 否 | `create_package`/`delete_package`/`change_package` 的可选传输请求 ID（`corrNr`） |
| `objectName` | string | 否 | `change_package` 必填 —— 要移动的对象名称（例如 `ZCL_MY_CLASS`） |
| `objectType` | string | 否 | `change_package` 必填 —— ADT 对象类型（例如 `CLAS/OC`、`DDLS/DF`、`PROG/P`） |
| `objectUri` | string | 否 | `change_package` 可选 —— 该对象的 ADT URI。若未提供，则由 objectName + objectType 自动解析 |
| `oldPackage` | string | 否 | `change_package` 必填 —— 该对象当前的包 |
| `newPackage` | string | 否 | `change_package` 必填 —— 要把对象移到的目标包 |
| `apiState` | string | 否 | 用于 `set_api_state`：`RELEASED`（默认）或 `NOT_RELEASED`；可见性遵循 SAP 的契约默认值。 |
| `apiVisibility` | string[] | 否 | `set_api_state` 配合 `RELEASED`：对 `cloudDevelopment` 和/或 `keyUserApps` 的完整显式选择。`[]` 表示两者都不选；是否允许由 SAP 决定。省略则使用契约默认值。只读的原生标志会被遵守；即使是空操作也会校验确切的可见性。 |
| `contract` | string | 否 | 用于 `set_api_state`：`C0`–`C4`（默认 `C1`）。支持情况因类型/release 而异；请查看 `SAPRead(type="API_STATE")` 和 SAP 的受支持契约响应。 |
| `catalogId` | string | 否 | `flp_list_tiles`、`flp_create_tile`、`flp_add_tile_to_group` 必填 |
| `groupId` | string | 否 | `flp_create_group`、`flp_add_tile_to_group` 必填 |
| `domainId` | string | 否 | `flp_create_catalog` 必填 |
| `title` | string | 否 | `flp_create_catalog`、`flp_create_group` 必填 |
| `tileInstanceId` | string | 否 | `flp_add_tile_to_group` 必填 |
| `tile` | object | 否 | `flp_create_tile` 必填。字段：`id`、`title`、`semanticObject`、`semanticAction`，可选 `icon`、`url`、`subtitle`、`info` |

**已探测的特性：** `hana`、`abapGit`、`rap`、`ui5`、`transport`、`ui5repo`、`flp`。每个都返回 `available`（布尔值）、`mode`（auto/on/off）、`message` 和 `probedAt` 时间戳。

**cache_stats 输出：**
```json
{
  "enabled": true,
  "sourceCount": 42,
  "contractCount": 38,
  "apiCount": 0,
  "inactiveListCache": {
    "userCount": 1,
    "totalEntries": 3
  }
}
```

| 字段 | 说明 |
|-------|-------------|
| `enabled` | 缓存是否处于活动状态（`ARC1_CACHE=none` 时为 `false`） |
| `sourceCount` | 已缓存的源码条目数（随对象被读取而增长） |
| `contractCount` | legacy 依赖图行数；当前的 `SAPContext(deps)` 既不读取也不填充它们。不计入仅存在于内存中的解析记忆化。 |
| `apiCount` | 由请求填充的已 release API 元数据条目数 |
| `inactiveListCache` | 用户/会话草稿列表缓存的汇总计数 |

**示例：**
```
SAPManage(action="probe")       → discover system capabilities
SAPManage(action="features")    → get cached results (no SAP call)
SAPManage(action="cache_stats") → check request-driven cache state
SAPManage(action="create_package", name="ZRAP_TRAVEL", description="RAP Travel Demo")
SAPManage(action="create_package", name="ZRAP_TRAVEL", description="RAP Travel Demo", superPackage="ZRAP", softwareComponent="HOME", transportLayer="HOME", packageType="development", transport="K900123")
SAPManage(action="delete_package", name="ZRAP_TRAVEL")
SAPManage(action="change_package", objectName="ZCL_MY_CLASS", objectType="CLAS/OC", oldPackage="$TMP", newPackage="Z_PRODUCTION", transport="K900123")
SAPManage(action="set_api_state", name="ZCL_MY_CLASS", objectType="CLAS", contract="C1", apiState="RELEASED")
SAPManage(action="flp_list_catalogs")
SAPManage(action="flp_list_groups")
SAPManage(action="flp_list_tiles", catalogId="ZARC1_SALES")
SAPManage(action="flp_create_catalog", domainId="ZARC1_SALES", title="Sales Catalog")
SAPManage(action="flp_create_group", groupId="ZARC1_SALES_GRP", title="Sales Group")
SAPManage(action="flp_create_tile", catalogId="ZARC1_SALES", tile={"id":"tile_sales","title":"Sales","semanticObject":"SalesOrder","semanticAction":"display"})
SAPManage(action="flp_add_tile_to_group", groupId="ZARC1_SALES_GRP", catalogId="ZARC1_SALES", tileInstanceId="00O2TO3741QLWH4GV74AHMWQE")
```

**注意：** `probe`、`features` 和 `cache_stats` 动作是读操作，无需 `--allow-writes` 即可工作，在 HTTP 认证模式下仅需要 `read` scope。会修改数据的 SAPManage 动作需要 `write` scope 和可写的安全配置。
