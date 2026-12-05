#### `action="delete_method"` —— 原子地删除 DEFINITION + IMPLEMENTATION

在一次 PUT 中同时删除 METHODS 子句和 METHOD…ENDMETHOD 方法体。ABSTRACT 方法（无 IMPL）只删除 DEFINITION 行。

> ⚠️ **破坏性操作 —— 会丢弃方法体。** 不要用 `delete_method` + `add_method` 来改变方法的可见性：那会重建一个空桩并丢失实现。请改用 [`change_method_visibility`](#actionchange_method_visibility-move-a-method-between-sections-body-preserved)，它只移动声明而不动方法体。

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

