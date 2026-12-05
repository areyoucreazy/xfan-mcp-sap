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
| `type` | string | relations 必填 | `CLAS`、`INTF`、`DDLS`、`DCLS`、`TABL`、`TTYP`、`DTEL`、`DOMA`、`PROG`、`INCL`、`FUNC`、`FUGR`、`VIEW`、`ENHO`、`ENHS`、`MSAG`、`BDEF`、`SRVD`、`TRAN`、`SHLP`、`SKTD`、`ENQU`、`TYPE`、`EVTB`、`DSFD`。只有 BAdI 实现/spot 子类型对 ENHO/ENHS 是限定的。参见[类型专属限制](live-relations.md#qualified-object-types)。 |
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
