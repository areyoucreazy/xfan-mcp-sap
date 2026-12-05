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

