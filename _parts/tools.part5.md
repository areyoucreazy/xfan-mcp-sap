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

