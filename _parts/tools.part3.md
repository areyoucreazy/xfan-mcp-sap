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
会显示展开后的源码。两者都使用以函数池为根的[共享遍历器](#program-include-expansion)，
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
是可写的（[BAdI 实现写入](#badi-implementation-writes-enho)）；不支持 ENHO 源码过滤
（`grep`、方法或行选择）。

原生 ENHO 读取使用 SAP 无版本的开发者视图：省略 `version` 或使用 `auto`。
修订版回退仅针对激活状态，且不检查待处理的 ENHO 草稿。
显式的 `active`/`inactive` 选择会被拒绝，因为其行为未针对
这些资源验证。元数据和源码是分开的两次读取，不是原子快照。

