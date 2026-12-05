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
[授权与角色](authorization.md#experimental-data-source-blocklist)。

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
