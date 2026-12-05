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
[缓存系统 → 依赖上下文](caching.md#dependency-context)。

### action="structure" —— DDIC include + append 结构（仅 TABL）

返回 DDIC 结构或透明表的 JSON 树。ARC-1 从 TABL 源码中解析内嵌的 include，
保留键 include、命名 occurrence 和后缀，并通过所有者公开的 ADT 增强关系发现 append
结构。由于 ADT 不在基表源码中输出 append 结构，因此不从基表源码解析 `.APPEND`。

当专用提供方不可用或未公开时，这个显式工作流最多可检查 12 个 where-used 候选项，
并在每个候选项的源码中验证 `extend type <base> with`。它会把该回退标注为基于索引的覆盖；
它绝不沿用认证、限流、不安全响应或预算失败的判断。索引为空并不能证明对象不存在。
树结构会保留未解析或被截断的子节点，并添加 `extensionDiscovery` 来源信息。
扩展共享 12 秒、20 次发送、256 KiB 的发现预算，并限制为 20 个 occurrence 和 5 层深度。覆盖状态与版本限定参见
[扩展发现](#extension-discovery)。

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
