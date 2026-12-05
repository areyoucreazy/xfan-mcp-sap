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

