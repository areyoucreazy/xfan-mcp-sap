### 激活与未激活源码

对于普通 ABAP/CDS 源码读取，`version` 在激活源码和
调用方的未激活草稿之间做选择。[ENHO](#enhancement-reads)和
[技术表设置](#technical-table-settings)有各自的规则；SMBC 和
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

外部写入（Eclipse 激活、gCTS 拉取、abapGit 导入）通常会在下一次条件 GET 时被发现。在未启用主体传播的实例上，激活后最长 120 秒内，捕获到的草稿可能作为激活版本提供，而没有重新校验。在 `SAP_PP_ENABLED=true`（包括混合的 PP/API key 实例）下，激活则会触发失效；见[缓存安全](caching.md#security)。要强制获取最新内容并为一次读取绕过缓存，请传入 `force_refresh: true`。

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
| `source` | string | 否 | 仅用于 `tadir_lookup`：`adt`（默认）、`db` 或 `both`。`db`/`both` 需要 `sql` 作用域和 `SAP_ALLOW_FREE_SQL=true`。见下文的 [TADIR 查找 `source` 模式](#tadir-lookup-source-modes)。 |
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

HTTP JSON 请求默认为 100 KiB。对于大源码写入，管理员可以设置 `ARC1_MAX_HTTP_REQUEST_BYTES`（最大 16 MiB）；见[请求限制](configuration-reference.md#http-request-bodies)。压缩的 JSON/form 请求会收到 HTTP 415；请发送未压缩的。HTTP 413 表示字节上限；HTTP 503 表示共享输入预算已满，请客户端重试。更小的批次和方法/代码段编辑都能降低载荷和内存占用。数据预览的响应限制是独立的；stdio 不使用此解析器。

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
| `action` | string | 是 | `create`、`update`、`delete`、`edit_method`、`edit_unit`、`add_unit`、`edit_content`（本地部署）、`edit_class_definition`、`add_method`、`edit_method_signature`、`delete_method`、`change_method_visibility`、`batch_create`、`scaffold_rap_handlers`、`generate_behavior_implementation`、`edit_text_symbols` 或 `generate`（见 [RAP 服务生成器](#rap-service-generator)）。`edit_unit` 替换 PROG/INCL 中的一个 FORM 或 MODULE；`add_unit` 插入一个新的；见[过程单元手术](#procedural-unit-surgery)。类代码段手术动作（`edit_class_definition`、`add_method`、`edit_method_signature`、`delete_method`、`change_method_visibility`）是对全局类的节省 token 的编辑，无需重发 `/source/main`。见下方的[类代码段手术](#class-section-surgery)。`edit_text_symbols` 写入 CLAS/PROG/FUGR 文本池的一部分 —— 见[文本元素](#text-elements)。 |
| `type` | string | 否 | `PROG`、`CLAS`、`INTF`、`FUNC`、`FUGR`、`INCL`、`DDLS`、`DCLS`、`DDLX`、`BDEF`、`SRVD`、`SRVB`、`SKTD`/`KTD`、`TABL`、`TTYP`、`TABL/DT`、`TABL/DS`、`TABL/DTT`（仅更新）、`DOMA`、`DTEL`、`ENQU`、`ENHO`（BAdI 实现）、`SOD1`/`SOD2`（API 包和分配，本地部署）、`MSAG`（用于单对象动作；可用性会根据 BTP 与本地部署调整），以及服务端驱动对象 `DESD`/`EVTB`/`DTSC`/`CSNM`/`EVTO`/`COTA`/`DSFD`/`DTDC`/`UIAD`/`UIST`/`DRTY`/`APLO`/`SAJC`/`SAJT`/`RONT`/`NONT`/`TABL/DTI`/`SMBC`/`UIPG`（见[服务端驱动对象写入](#server-driven-object-writes)）。斜杠/大小写别名会自动规范化（例如 `CLAS/OC` 或 `clas` → `CLAS`；`KTD` → `SKTD`）。 |
| `group` | string | 否 | 用于 `FUNC`：父函数组名称。**FUNC 创建时必填**（FUGR 必须已存在 —— 先用 `SAPWrite type=FUGR` 创建）。FUNC 更新/删除时若省略则通过搜索自动解析。对 `INCL`：寻址该函数组内的结构化 include；`create`、`update`、`delete`、`edit_unit`、`add_unit` 和 `edit_content` 支持。编辑和激活时，当 SAP 返回唯一无歧义的结构化 include 匹配，ARC-1 会找到所属函数组。其他类型忽略此参数。 |
| `rowType` | string | 否 | `TTYP` 创建/更新：行类型 —— 内置 ABAP 类型（`STRING`、`I` 等）或诸如 `BAPIRET2` 的 DDIC 类型名。创建时必填。不带它的更新会在 ARC-1 能做到时保留已存储的行类型；见[表类型更新](#table-type-updates)。 |
| `rowTypeKind` | string | 否 | 仅 `TTYP`：`builtin` 或 `structure`。省略时 ARC-1 从 `rowType` 推断；当 SAP 知道某个 ARC-1 未枚举的内置类型时请显式传入。行类型未变时，更新保留已存储的种类。 |
| `rowTypeLength` | integer | 否 | `TTYP` 创建/更新：内置行长度和小数位，包括批量条目。对 `CHAR`/`DEC` 等 DDIC 内置类型使用 `rowTypeKind="builtin"`。每项接受 0–999999；SAP 可能在保存时接受某个值，却在激活时拒绝或规范化它；请查看激活警告并回读激活的定义。仅当行名称和种类都不变时，省略的更新字段才保留其已存储值。字典行维度由 SAP 解析，无法在此设置。`length`/`decimals` 仍是 DOMA/DTEL 字段。 |
| `rowTypeDecimals` | integer | 否 | `TTYP` 内置小数位；校验和更新语义与 `rowTypeLength` 相同。显式的零会清除标度。 |
| `processingType` | string | 否 | 仅本地部署的 `FUNC` 创建：`normal`、`rfc`（远程启用）或 `update`。省略它以保持旧版的 SAP 默认行为。 |
| `updateTaskKind` | string | 否 | 当 `processingType="update"` 时必填：`startImmediate`（V1 可重启）、`immediateStartNoRestart`（V1 不可重启）或 `startDelayed`（V2）。对 normal/RFC 模块会被拒绝。 |
| `parameters` | array | 否 | FUNC 结构化签名：用于 importing/exporting/changing/tables/exceptions/raising 的 `{kind,name,type?,description?,byValue?,default?,optional?}` 行。ARC-1 构建并拼接这些子句；省略则以逐字方式发送 `source`。 |
| `name` | string | 否 | 对象名称（用于单对象动作） |
| `expectedSourceHash` | string | 对 `edit_content` 是 | `edit_content` 必需；其他情况可选。来自 `SAPRead(format="editable")` 的 SHA-256；在更新或类/过程编辑之前，拒绝在 SAP 锁内已变更的源码。对其他动作，省略/null/空白会禁用跨调用保护。见[源码前置条件](#source-preconditions)。 |
| `expectedResultHash` | string | 否 | 源码写入 `dryRun` 返回的 `resultHash`。需要同一次预览产生的 `expectedSourceHash`。写入会在 SAP 锁内重建该更改，若重建出的字节与预览出的不同（例如类结构或函数组元数据发生变化），则拒绝写入，不发 PUT。见[预览源码更改](#preview-a-source-change)。 |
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
| `dryRun` | boolean | 否 | 预览但不写入。对于文本源码 `update` 和类/过程编辑（`edit_method`、`edit_class_definition`、`add_method`、`edit_method_signature`、`change_method_visibility`、`delete_method`、`edit_unit`、`add_unit`、`edit_content`）：不加锁，返回 unified diff、写入前检查结果、当前 `sourceHash` 以及写入将发送的字节的 `resultHash` —— 见[预览源码更改](#preview-a-source-change)。对于 `generate`，见 [RAP 服务生成器](#rap-service-generator)。对于 `generate_behavior_implementation`：运行发现 + 交叉校验 + 脚手架规划，并返回报告，**不**写入也不激活。对于 SKTD/KTD 的 `update`：对 `source` 和 `shortTexts` 执行完全相同的校验，并报告哪些节点会改变、哪些保留文本，不发 PUT。`scaffold_rap_handlers` 只在 `autoApply=false` 时接受它（它自己的预览模式）。所有其他动作会拒绝 `dryRun` 而不是写入。 |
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
（见[服务端驱动对象写入](#server-driven-object-writes)）；`SAPTransport` 支持它的 `check` 和 `history`。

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

