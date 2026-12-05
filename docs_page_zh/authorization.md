# 授权与角色

本页说明如何在 ARC-1 中决定**谁能做什么**。

目标很简单：管理员无需阅读代码就能回答以下问题：

- 我该在服务器上设置哪个环境变量？
- 用户需要哪个角色、作用域或 API key 档位？
- 一个请求为什么被拦截？

如需所有开关的平铺列表，请用[配置参考](configuration-reference.md)。如需 v0.6 到 v0.7 的迁移表，请用[升级](updating.md#v07-授权重构破坏性变更)。

---

## 一图看懂模型

ARC-1 有三道彼此独立的关卡。只有当所有相关关卡都放行时，请求才会成功。

| 关卡 | 问题 | 由谁设置 | 示例 |
| ---- | -------- | ------ | ------- |
| **1. 服务端天花板** | 该能力在这个 ARC-1 实例上启用了吗？ | ARC-1 管理员，环境变量 / CLI | `SAP_ALLOW_WRITES=true` |
| **2. 用户权限** | 允许这个用户使用该能力吗？ | XSUAA 角色、OIDC 作用域或 API key 档位 | `write` 作用域、`developer` key |
| **3. SAP 授权** | SAP 用户具备后端授权吗？ | SAP Basis / 角色管理员 | `S_DEVELOP`、`S_ADT_RES`、包授权 |

请把它理解为**与（AND）**，绝不是**或（OR）**：

```text
Effective permission = server ceiling AND user permission AND SAP authorization
```

用户作用域永远无法扩大服务端权限。即使 ARC-1 已经放行，SAP 认证仍可能拦截请求。

---

## 默认值

在没有设置任何安全开关的情况下，ARC-1 以最安全且有用的模式启动：

| 能力 | 默认 |
| ---------- | ------- |
| 读取/搜索/导航/检查/诊断 | 开启，在 HTTP 认证模式下受用户 `read` 作用域和 SAP 认证约束 |
| 对象写入 / 激活 / 包变更 / FLP 变更 | 关闭 |
| 具名表预览 | 关闭 |
| 自由格式 SQL | 关闭 |
| 传输层写入 | 关闭 |
| Git 写入 | 关闭 |
| 写入包白名单 | 若之后启用写操作，则为 `$TMP` |

重要细节：

- 读取不受 ARC-1 的包管控。读取级别的限制请使用 SAP 授权。
- `SAP_ALLOWED_PACKAGES` 天花板适用于针对对象**真实**包（从 ADT 元数据解析，失败即拒绝）的**每一项**变更操作：创建/更新/删除/方法手术、**激活**（`SAPActivate`，单个和批量）以及 **`change_package`**（由移动操作的真实源包把关，绝不使用调用方传入的 `oldPackage`）。即使 `SAP_ALLOW_WRITES=true`，激活草稿或移动对象时，若包在白名单之外也会被拒绝。服务绑定的发布/取消发布同样会在变更前解析并检查该绑定所在的包。
- 当后端具备相应功能时，传输层和 Git 的**读取**操作即可用。传输层/Git 的**写入**操作需要额外的显式开启。
- `SAP_ALLOW_WRITES=false` 会拦截所有变更操作，包括激活、传输层写入和 Git 写入。

---

## SAP API 政策：数据预览和自由 SQL 被管控是有原因的

SAP 的 API Policy FAQ Q33 把业务数据读取和后端 SQL 置于 ADT 预期
开发工具范围之外。API Policy 还对由代理驱动的 API 调用序列和大规模
提取设置了条件，要求走已文档化、受认可的路径。关于自定义 MCP 的架构路径以及
ADT 渠道这一独立问题，参见 **[SAP API Policy & Architecture Alignment](sap-api-policy-and-architecture.md)**。

ARC-1 的默认设置让风险最高的数据路径保持关闭。有两个服务端开关直接对应可能暴露业务数据
或执行临时 SQL 的能力，且默认都为关闭：

| 开关 | 默认 | 它启用了什么 | 治理说明 |
| ---- | ------- | --------------- | ----------------- |
| `SAP_ALLOW_DATA_PREVIEW=true` | `false`（关闭） | `SAPRead` 表预览以及 `SAPQuery` 的 `long_text` / `application_log` 操作 | 读取应用数据；需要 `data` 作用域。 |
| `SAP_ALLOW_FREE_SQL=true` | `false`（关闭） | `SAPQuery(action=sql)`——自由格式 ABAP SQL | 执行临时 ABAP SQL；需要 `sql` 作用域。 |

在两个开关都保持默认时，下方能力矩阵中的数据/SQL 行都是无法触及的。
除非特定用途在适用协议下有明确的许可或 SAP 授权，否则请保持这些开关关闭。
仅凭内部审批、SAP 技术授权和 ARC-1 开关并不能确立这种许可，在开发/测试环境中同样如此。
同时请遵守内部数据保护规定。

`data` 和 `sql` 用户作用域（以及 `viewer-data`、`viewer-sql`、`developer-data`、`developer-sql` 这些 API key 档位）
只有在对应的服务端开关打开之后才有用。授予用户 `data` / `sql` **不会**扩大服务端天花板。

## 实验性数据源黑名单

!!! warning "实验性，默认关闭，仅限管理员使用"
    `SAP_BLOCKED_DATA_SOURCES` 是该功能唯一的公开字段，而 `--blocked-data-sources`
    只是同一个字段的 CLI 写法——并不是第二种模式。没有启用开关、白名单、
    缓存选项、策略模式或 destination 属性，也没有任何 MCP 工具参数能够启用、削弱
    或绕过它。它是一个**拒绝用的紧急刹车，而不是白名单**：你没有列出的每一个源
    都仍然可达。

```bash
SAP_BLOCKED_DATA_SOURCES=USR02,PA0002,SCARR
```

### 取值语法

| 取值 | 含义 |
|---|---|
| 未设置 | 关闭 |
| `""` | 关闭 |
| 仅含 ASCII 空白字符 | 关闭 |
| `USR02,PA0002` | 生效，含两条记录 |
| `,` · `,,,` · `,USR02` · `USR02,` · `USR02,,PA0002` | **启动报错** |
| `SCARR*` · `TABL:SCARR` · `!SCARR` · `'SCARR'` · `US R02` | **启动报错** |

空白表示关闭，这样随附的 Docker 镜像和 MTA 描述符可以携带一个可见的空默认值，
运维方也只需一个字段就能回滚。但只要该值非空，**每一个逗号分隔的字段都是必需的**——
多余的分隔符会导致启动失败，而不是悄悄缩短或禁用某项安全控制。
条目会去除 ASCII 空白、在大小写折叠**之前**按原始 ASCII 校验、
转为大写，并按首次出现顺序去重。只接受 `A-Z a-z 0-9 _ / $`，
且至少包含一个字母或数字，长度上限 128 字符；绝不会静默剥离任何内容。
非 ASCII 输入会被拒绝而不是做大小写折叠，因此 `uſr02` 不会变成
`USR02`。配置只在启动时读取——修改需要重启或重新部署。

在多目标部署中，这一份服务端全局列表适用于所有被选中的目标。
某个 destination 或调用方无法为某一个系统移除条目；当不同系统需要不同列表时，
请使用彼此独立的 ARC-1 实例。

启动错误会指明变量名（或 CLI 开关）以及出错的 token 位置，且不会打印
无关的环境内容。

### 请求是如何被判定的

对于处在固定 SQL 工作预算之内的请求，执行关卡按以下顺序运行：

1. **能力关卡**——`checkOperation(Query|FreeSQL)`，即 `SAP_ALLOW_DATA_PREVIEW` /
   `SAP_ALLOW_FREE_SQL`，再加上调用方的 `data`/`sql` 作用域。
2. **黑名单策略**——即本功能。它只能*收窄*已经启用的能力；
   永远不能启用或扩大数据访问。
3. **所请求的数据查询。** 策略评估本身可能会读取元数据。

由于能力关卡最先运行，把两个数据开关都关掉就意味着任何受管控的数据请求
都完全无法触及——无论来自外部*还是*内部——而且启动时就会说明这一点。
过大的 SQL 输入可能在客户端的能力检查之前就触及固定的本地工作预算；
此时调用方的作用域已经检查过，并且不会向 SAP 发出任何请求。

在列表生效的情况下，一次逻辑请求只会被判定一次：

- 直接精确匹配会被拒绝，且**零次 SAP 调用**；
- 否则自由 SQL 会在本地解析，每个直接数据源通过精确 ADT 搜索解析，
  CDS 根节点通过 SAP 的活动 SQL 依赖图展开，DDIC 替换链则通过活动的
  `DD02L`/`DDLDEPENDENCY` 目录行跟踪；
- 每个节点的每个仓库/实体/数据库别名都会与该列表比对；
- 每个 CDS 节点都需要活动的 DDLS 元数据，以及声明了依赖图中那个实体名称的完整源码响应。
  如果缺少这项证明、某个函数存在未证明的数据依赖，或该视图带有扩展或 DCL 访问控制分支，
  ARC-1 就会拒绝该请求；
- IN 列表分块**不会**重新判定：所有分块的并集一次性授权，随后才执行
  那些已授权的语句。

无论有没有黑名单，自由 SQL 的输入上限为 100,000 个字符，自动
IN 列表分块上限为 128 条语句（1,024 个值），每个请求生成字符总数上限为 250,000。更大的
请求会在策略分析或访问 SAP 之前返回 `SQL_REQUEST_LIMIT_EXCEEDED`。

经典 CDS 视图、CDS 视图实体（包括根实体）以及事务性投影视图
共享相同的血缘检查。它们的图必须能标识出所请求的数据源，并展开到经过证明的
终端表。无子节点的视图，或 SAP 报告为没有数据库对象的视图（例如瞬态
分析查询），都会被拒绝。在策略放行查询之后，SAP 的 SQL 限制依然适用。
对于可识别的 CDS `UNION`、`UNION ALL`、`EXCEPT` 和 `INTERSECT` 图，检查覆盖每一个
操作数，包括分组操作数及其嵌套的数据源。无法识别的布局一律拒绝。
在 816 和 ABAP Environment 上，直接的 CDS 表实体以及带有
未命名 `FROM`/`INNER_JOIN` 叶节点的视图依赖，还额外需要新鲜的活动 DDLS 元数据
来证明确切的表实体名称和种类。实体/DDLS 别名、不可用的
元数据以及其他未分类的图形结构仍然被拒绝。这项证明每个图最多涉及
64 个额外标识，且从不被缓存。活动的 DDLS 检查限制为每个请求最多 64 个不同数据源，
每个数据源最多 1,000,000 个字符。其元数据和源码读取
共享一个独立的每请求预算 `ARC1_MAX_DATAPREVIEW_RESPONSE_BYTES`，因此不会占用
查询的结果预算。它不会绕过原生
SAP 授权，也不允许 CDS 关联路径。

CDS 视图实体的**替换对象**仍属于另一个独立的、不受支持的目录映射场景。

### 失败代码

| 代码 | 含义 |
|---|---|
| `DATA_SOURCE_BLOCKED` | 精确匹配到了一条已配置的规则，无论是直接匹配还是传递匹配。 |
| `DATA_POLICY_UNAVAILABLE` | 固定的替换目录请求返回 `404`；所需的数据预览元数据不可用。 |
| `DATA_LINEAGE_UNRESOLVED` | 无法证明标识、依赖图或替换血缘。 |
| `DATA_SQL_UNSUPPORTED` | 该语句超出了严格认可的 SQL 语法。 |

这四种都意味着所请求的数据查询**未被执行**；元数据读取可能已经发生。每一种都带有
`executed=false` 以及一个不透明的 `decisionId`，该 ID 也会出现在审计日志中。

### 有意不支持的部分

在列表生效时，以下内容会被拒绝而不是靠猜测处理：

- ABAP 注释（`"` 到行尾、第一列为 `*` 的）——解析器会剥离它们，因此被检查的内容
  并不是 SAP 实际收到的内容；
- 主机表达式和主机变量（`@`、`@( … )`）、`FOR ALL ENTRIES`；
- 动态数据源 `FROM (name)`、`WITH PRIVILEGED ACCESS`、`CLIENT SPECIFIED`/`USING CLIENT`、
  `CONNECTION …`、provider 语法；
- CDS 关联和列路径；
- `SELECT SINGLE`、调用方提供的 `INTO`/`APPENDING`、多条语句、DML；
- CDS 表函数——实时 SAP 不会在图中暴露它们的 AMDP `USING` 血缘；
- 带访问控制谓词的 CDS 视图——DCL 条件可以读取 SQL 依赖图中省略的关联目标和方面
  数据源（[COMPAT-27](roadmap.md#compat-27)）；
- 带活动视图扩展的 CDS 视图——SQL 图无法证明所有扩展的数据源
  （[COMPAT-28](roadmap.md#compat-28)）；
- 存在已知或未证明的隐式数据依赖的 SQL 和 CDS 函数，包括
  `CURRENCY_CONVERSION`、`UNIT_CONVERSION` 和 `ABAP_SYSTEM_TIMEZONE`；
- 含未经审阅的函数调用的活动 CDS 数据源，即使依赖图中只有
  被允许的表节点；
- 位于已审阅的「与表无关」子集之外的直接 SQL 标量函数；新的解析器函数
  在其依赖被检查之前仍会被拒绝；
- 无法证明完整血缘的经典/生成的 DDIC 视图；
- 带 `sqlFilter` 的 `TABLE_CONTENTS`——请改用结构化的 `TABLE_QUERY` `where`/`columns`。

调用方 SQL 支持 join、union、嵌套子查询、CTE、参数化的 CDS 根节点、层次
数据源和聚合。

### 对 ARC-1 自身功能的影响

ARC-1 在一个注册表中声明其内部元数据来源。屏蔽某个来源会禁用
依赖它的功能：

| 被屏蔽的来源 | 受影响的功能 | 行为 |
|---|---|---|
| `DD02L` + `DDLDEPENDENCY` | 黑名单替换血缘 | 在访问目录之前被拒绝；没有这两者策略无法证明表血缘 |
| `TADIR` | `SAPSearch(tadir_lookup, source="db"\|"both")` | 被拒绝；请改用 `source="adt"` 重试（后者看不到孤立的 TADIR 行） |
| `SEOMETAREL` | `SAPNavigate(action="hierarchy")` | 被拒绝；请使用 `SAPRead(type="CLAS", include="definitions")` |
| `SEOMETAREL` | 接口实现者的 where-used 增强 | 返回原生结果，**并附带明确的不完整警告** |
| `TSTC` | `SAPRead(type="TRAN")` 程序名 | 返回元数据**并附带警告**，但不给出程序名 |
| `SWOTLV` | `SAPRead(type="SOBJ")` | 被拒绝；ARC-1 中没有替代方案 |
| `STXH`、`STXL`、`TTXOB`、`TTXID` 或 `T002` | `SAPQuery(action="long_text")` | 所需的文本存储/配置；当被访问的来源被屏蔽时拒绝 |
| 任何已配置的黑名单 | `SAPQuery(action="application_log")` | 隐藏并拒绝：原生服务退出会导致无法证明完整的表血缘 |
| `SUAUTHVALTRC` + `TOBJ` | `SAPDiagnose(authorization_trace)` | 被拒绝——两者都是必需的；没有解码后的字段名而只给位置值会造成误导 |

可选的增强信息始终会给出警告，而不是静默返回更少的内容。

### 开销，以及它不是什么

**黑名单模式会执行额外的 SAP 元数据请求，设计上就是更慢。** 每个 CDS 节点
都需要活动 DDLS 元数据和源码读取，以检视扩展和函数调用。v1 中没有跨请求缓存：
每个请求都会重新验证实时血缘，因此策略变更或 CDS
激活会立即生效，不会复用任何过时的判定。被直接屏蔽的来源
仍然开销低廉且完全在本地完成。检查与查询是两个独立的 SAP 请求，因此这一对请求并不
具有事务原子性（仍存在 TOCTOU 窗口）。

替换证明在每个发行版本上，对每个不同的表使用一次固定的目录查询。
对于受支持的基于 DDIC 的替换，`DD02L.VIEWREF` 标识出该 SQL 视图；活动的
`DDLDEPENDENCY` 把它映射到其 DDLS 来源。
行缺失/歧义、错误标志或未映射的替换都会失败关闭。图必须能标识出
该 SQL 视图，并且两个标识都要与黑名单比对。不会使用 DDL 来源资源或发行版本号
来推断不存在替换。

池表和簇表（常见于较老的非 HANA ECC 系统）无法承载
[替换对象](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abenddic_database_tables_poclure.htm)。
同一条目录行必须显示没有替换元数据，并给出物理表池或簇
（`DD02L.SQLTAB`）的名称；该容器会作为表的血缘节点与黑名单比对。屏蔽
诸如 `RFBLG` 这样的容器因此会屏蔽存放在其中的每个逻辑表（`BSEG`、`BSEC`、`BSET`），
而只屏蔽某一个逻辑表则让其兄弟表仍可读取。直接查询物理容器
会保持未解析状态并失败关闭。这项策略检查不会授予 SAP 权限，
也不会解除 SAP 对池表/簇表的 SQL 限制。

经典 DDIC 视图和 CDS 视图实体的替换不受支持，会失败关闭。
这些是策略层面的限制，而不是 SAP 无法查询这些对象的证据。

这项私有查询读取授权元数据，无法递归地为自身授权。它只在
外层的 Query/FreeSQL 能力和调用方作用域检查之后、在同一个 SAP 身份下运行，
并对两张目录表都做直接屏蔽检查。它只针对一个确切名称选取固定的元数据字段，
最多两行，共享调用方的累计响应预算，并且绝不把目录
行返回给模型。不存在调用方可控的绕过。调用方自己对这些表的查询仍会
接受完整的常规血缘检查。

该策略需要 `/sap/bc/adt/datapreview/freestyle`；若缺少它，需要目录元数据的
请求会返回 `DATA_POLICY_UNAVAILABLE`。缺少针对目录、图、活动 DDLS 元数据
或活动 DDLS 源码读取的 SAP 授权同样会失败关闭，即使原始查询本来是允许的。
750 SP02 测试系统对该预览端点返回 `404`，因此它能验证拒绝，但无法
在列表生效时提供允许的表查询；758 SP02 和 816 SP01 测试系统则暴露了该端点。

v1 的范围之外：通用的扩展 `ctx.http.get()` 调用**不受**此策略管控，因此
插件可以读取被屏蔽的来源。对象源码、dump 和 trace 同样在这个边界之外。
如果你需要这成为完整的数据边界，就不要启用不受信任的插件。

这不能替代 CDS DCL。带 DCL 分支的视图在列表生效时会被拒绝，因为
它们的谓词数据源无法由此策略证明。SAP 在用作 SQL 入口点的实体上评估访问控制，
而不是从被包装的实体继承。黑名单也**不能**修复
**SAP Note 3772411**：一个默认关闭的功能什么也修不了，而 `SAP_ALLOW_WRITES=false` 也
无法消除通过存在漏洞的 SQL Console 主机表达式触发的数据库端变更。
请自行打补丁或应用 SAP 的变通方案。

SAP 依赖图可能省略隐式的 Customizing 表读取。直接 SQL 仅允许
一个与表无关的标量函数的已审阅子集；活动 CDS 数据源会针对已知的
转换/时区函数族做筛查。这并不能证明 CDS 筛查覆盖了每个函数
或后端依赖。参见
[SEC-18](roadmap.md#sec-18)。不要把该图当作数据库可能读取的每一张表的完整说明。

### 查看生效的策略

确切名称只出现在管理员界面上：`arc1 config show`、本地运维 UI，以及
已认证的管理员作用域 Web UI。常规启动日志和未认证的 `/health` 端点
不会显示任何名称——启动日志只包含是否启用、数量和一个确定性指纹。该指纹
**仅用于配置漂移检测和关联**：它按设计不加盐，候选名称
空间小且可猜测，绝不能把它当作在保护列表内容。

---

<a id="capability-matrix"></a>

## 能力要求

用这张表回答：「这个操作要能运行，必须先满足什么条件？」对于 HTTP 认证，用户需要表中列出的作用域或 `admin`。

| 能力 | 用户需要 | 服务端需要 | 说明 |
| ---------- | ---------- | ------------ | ----- |
| 读取对象源码 / 元数据 | `read` | 无 | `SAPRead`、大多数 `SAPContext`、元数据读取 |
| 搜索对象 | `read` | 无 | `SAPSearch` |
| 导航 / 代码智能 | `read` | 无 | 查找定义、引用、补全。类层次结构是下面的例外。 |
| 类层次结构（`SAPNavigate.hierarchy`） | `data` 或 `sql` 加 `read` | `SAP_ALLOW_DATA_PREVIEW=true` 或 `SAP_ALLOW_FREE_SQL=true` | 通过表预览或 SQL 读取 `SEOMETAREL` |
| 检查 / 本地格式化 / 诊断 | `read` | 无 | 单元测试可以执行代码，但不会变更仓库对象 |
| 更新 SAP PrettyPrinter 设置 | `write` | `SAP_ALLOW_WRITES=true` | `SAPLint.set_formatter_settings` 会修改全局格式化程序设置 |
| 读取传输层信息 | `read` | 无 | `SAPTransport.list`、`get`、`diff`、`check`、`history` |
| 读取 Git 信息 | `read` | 无 | Git 功能存在时的 `SAPGit.list_repos`、`history`、`objects` 等 |
| 预览具名表内容 | `data` | `SAP_ALLOW_DATA_PREVIEW=true` | `sql` 隐含 `data` |
| 读取已保存的 SAPscript 长文本 | `data` | `SAP_ALLOW_DATA_PREVIEW=true` | `SAPQuery(action=long_text)`；不需要自由 SQL |
| 读取已保存的 SLG1 消息 | `data` | `SAP_ALLOW_DATA_PREVIEW=true` | `SAPQuery(action=application_log)`；适用原生 SAP 授权；存在任何表黑名单时不可用 |
| 授权跟踪（`SUAUTHVALTRC`） | `data` | `SAP_ALLOW_DATA_PREVIEW=true` | `SAPDiagnose action=authorization_trace`；本地部署仅支持 STUSERTRACE 只读 |
| 执行自由 SQL | `sql` | `SAP_ALLOW_FREE_SQL=true` | 在生产系统上风险很高 |
| 应用精确来源黑名单（实验性） | 现有的 `data`/`sql` 作用域 | `SAP_BLOCKED_DATA_SOURCES=...` | 进一步收窄受管控的数据读取；不能启用访问，未解析的血缘会被拒绝 |
| 创建 / 更新 / 删除对象 | `write` | `SAP_ALLOW_WRITES=true` | 适用 `SAP_ALLOWED_PACKAGES`；支持精确（`ZFOO`）、前缀（`Z*`）和 DEVCLASS 子树（`ZFOO/**`）模式。子树解析在 SAP 出错时失败关闭。 |
| 激活对象 | `write` | `SAP_ALLOW_WRITES=true` | 激活是一项变更 |
| 包 / FLP 变更 | `write` | `SAP_ALLOW_WRITES=true` | FLP 列出操作是读取；FLP 创建/删除操作是写入 |
| 创建 / 发布 / 删除传输层 | `write` + `transports` | `SAP_ALLOW_WRITES=true` + `SAP_ALLOW_TRANSPORT_WRITES=true` | `SAP_ALLOWED_TRANSPORTS` 可进一步限制 CTS ID |
| 受控的 abapGit 变更 / SAP 侧 Git 外发 | `write` + `git` | `SAP_ALLOW_WRITES=true` + `SAP_ALLOW_GIT_WRITES=true` | 绑定包的操作还需要子树授权。已接受的推送/分支操作可能返回不完整；重试前请先检查。目前所有 gCTS 变更都在发起 HTTP 之前被隔离。 |

传输层和 Git 这两行为何同时列出 `write` 和专门作用域：ARC-1 的安全层会为没有 `write` 的用户关闭所有变更。
专门的 `transports` / `git` 作用域决定在具备通用写权限之后，谁可以使用这些写入族。

传输层变更检查清单：

1. 用户拥有 `write` 作用域。
2. 用户拥有 `transports` 作用域。
3. 服务端设置 `SAP_ALLOW_WRITES=true`。
4. 服务端设置 `SAP_ALLOW_TRANSPORT_WRITES=true`。
5. `SAP_DENY_ACTIONS` 没有拒绝该具体操作。
6. SAP 后端授权允许该 SAP 用户创建、发布、删除或重新指派 CTS 请求。

工具 schema 会被裁剪，以隐藏那些无法通过 ARC-1 关卡的操作。请把 schema 可见性视为一个辅助信号，而不是独立的授权层。

---

## 在哪里设置

| 你想改变…… | 改这个 | 不要改这个 |
| --------------------- | ----------- | ------------------ |
| 这个 ARC-1 实例所能做的一切 | 服务端环境变量 / CLI 开关（`SAP_ALLOW_*`、`SAP_ALLOWED_PACKAGES`、`SAP_DENY_ACTIONS`）。在 BTP 上，用 `mta-overrides.mtaext`、`cf set-env`、`manifest.yml` 或 MTA 属性来设置。 | 用户 JWT 作用域 |
| 某个 BTP 用户能做什么 | XSUAA 角色集合分配 | 服务端环境变量；它们改变的是整个 ARC-1 实例，而不是某个用户 |
| 某个特定 API key 能做什么 | `ARC1_API_KEYS="key:profile"` | 仅服务端开关 |
| 某个 OIDC 用户能做什么 | JWT 中的 `scope` / `scp` 声明 | MCP 客户端 JSON |
| SAP 最终允许什么 | SAP 角色 / 授权对象 | ARC-1 作用域 |

服务端配置的优先级为：

```text
CLI flag > environment variable > .env file > built-in default
```

BTP 上为何不用 `.env`？`.env` 主要是在本地/开发环境设置同一套服务端配置的方式。
在 BTP 上，请改用 `mta-overrides.mtaext`（推荐——按环境分别覆盖，被 gitignore，
在 `cf deploy -e ...` 时应用；从受版本控制的 `mta-overrides.mtaext.example` 模板复制）、
`cf set-env`、`manifest.yml` 或 MTA 属性。这些取值仍然是**服务端天花板**，
会影响该 ARC-1 实例的每一位用户。要改变某一个 BTP 用户的访问权限，
请调整其 XSUAA 角色集合分配。

使用 `arc1 config show` 可以查看最终解析出的服务端策略以及每个字段的来源。

---

## 用户 scope

存在七种 scope：

| Scope | 含义 | 隐含 |
| ----- | ------- | ------- |
| `read` | 读取源码、搜索、导航、lint、诊断 | - |
| `write` | 对象/包/激活/FLP 变更 | `read` |
| `data` | 具名表预览、已保存的 SAPscript 文本和 SLG1 消息 | - |
| `sql` | 自由格式 SQL | `data` |
| `transports` | CTS 传输变更 | - |
| `git` | 受控的 abapGit 变更、SAP 侧 Git 出站，以及当前被隔离的 gCTS 变更所用的预留授权边界 | - |
| `admin` | 所有 ARC-1 scope | 其他所有 scope |

只分配 `transports` 或只分配 `git` 对变更操作没有意义，因为传输/Git 写入还需要 `write`。出厂的 `developer` 配置文件和 BTP `MCPDeveloper` 角色都同时包含 `write`、`transports` 和 `git`。

---

## BTP XSUAA 角色模板

BTP 部署请从这里开始。API key 配置文件适用于 API key 调用方；它们可以与 XSUAA/OIDC 共存于同一个 HTTP 端点上。

BTP 用户通过角色集合获得 scope。出厂的 `xs-security.json` 包含以下角色模板：

| 角色模板 | Scope |
| ------------- | ------ |
| `MCPViewer` | `read` |
| `MCPDataViewer` | `data` |
| `MCPSqlUser` | `data`, `sql` |
| `MCPDeveloper` | `read`, `write`, `transports`, `git` |
| `MCPAdmin` | 全部 7 种 |
| `MCPPackageDeveloper` | `read`、`write`，加上 `arc1_packages` 属性 —— 见[按用户包白名单](#按用户包白名单) |

常用角色集合：

| 角色集合 | 实际生效的 scope |
| --------------- | ---------------- |
| `ARC-1 Viewer` | `read` |
| `ARC-1 Data Viewer` | `read`, `data` |
| `ARC-1 Viewer + SQL` | `read`, `data`, `sql` |
| `ARC-1 Developer` | `read`, `write`, `transports`, `git` |
| `ARC-1 Developer + Data` | `read`, `write`, `data`, `transports`, `git` |
| `ARC-1 Developer + SQL` | `read`, `write`, `data`, `sql`, `transports`, `git` |
| `ARC-1 Admin` | 全部 7 种 |

> 已部署的集合名称带 CF space 后缀 —— 例如 `ARC-1 Developer (dev)` —— 因为 `mta.yaml` 从 `${space}` 占位符派生它们，这样同一个 mtar 就能运行在一个子账号的多个 space 中。请分配与你的 space 相匹配的那个。参见 [XSUAA 设置](xsuaa-setup.md)。

想要一个能写代码但不能做传输或使用 Git 的开发人员？创建一个只含 `read` + `write` 的自定义角色模板，然后更新 XSUAA 服务。或者保持出厂角色不变，在服务器范围内关闭 `SAP_ALLOW_TRANSPORT_WRITES` / `SAP_ALLOW_GIT_WRITES`。

若要给某一位 BTP 用户授予 SQL，请为该用户分配一个包含 `MCPSqlUser` 的角色集合（例如 `ARC-1 Viewer + SQL` 用于只读 SQL，或 `ARC-1 Developer + SQL` 用于完整开发人员访问）。**不要**为某一个用户去改服务器环境变量。ARC-1 实例必须已经设置 `SAP_ALLOW_FREE_SQL=true`；不存在 `SAP_ALLOW_SQL` 这个标志。

BTP Cockpit 中的分配步骤参见 [XSUAA 设置](xsuaa-setup.md)。

### 可选的多目标授权

[受限范围的固定目标 PP 写操作](multi-target-writes.md)还额外需要带精确 `arc1_write_targets` 的 `MCPTargetDeveloper`、原始写 scope 以及 Destination/服务器同意。Admin 不是绕过机制。

**可选的目标授权**只在部署责任方选择 `ARC1_MULTI_TARGET_AUTHORIZATION=xsuaa-attribute` 时
才增加一层独立的目标边界。缺省/`standard` 意味着**标准访问** —— 这是一种受支持的选择，
所有读取者都可以看到/尝试已配置的清单，而 SAP 仍会检查他们的访问权限。过滤是可选的，
对于按团队划分不同成员的大型环境尤其有用。它遵循 IAM 授权，而不是自动
发现存在哪些 SAP 账号。[规范的设置与就绪检查](multi-target-authorization.md)
涵盖可用性、启用和验收；在分配受限用户之前请先查阅。

附加的 `MCPTargetReadAccess` 角色模板提供 `read` 以及所需的 `arc1_targets` 值，
**没有任何默认授权**。一个静态群组可以包含多个精确的公开 ID，例如
`A4H/001` 和 `A4H/100`；无需改动 IAS。单独的 `MCPAllTargetReadAccess` 模板
通过未分配的 `ARC-1 All Targets (<space>)` 集合提供 `read` 和字面量 `*`。
这有意包含未来的目标。现有的功能模板/集合保持不变。

```text
eligible operation = global functional scopes × union of granted targets
                   ∩ instance ceiling ∩ selected destination policy ∩ SAP authorization
```

XSUAA 不会保留每个角色中的能力/目标配对。目标 A 上具有的 SQL 能力，
与另一个授予 B 的角色组合后，会让 SQL 在 A 和 B 上都具备资格（只要下游策略允许）。
data 和 Admin 同理。如果某个用户需要在 A 上用 SQL、但在 B 上只能读源码，
请使用具有不同 XSUAA 身份的独立应用；关闭 B 的 Destination SQL
开关会限制所有人，而不只是该用户。

Admin 授予完整的安全目录诊断权限，**但不授予在未授权目标上的执行权限**。请选择精确的
操作人员授权，或有意添加 All Targets。缺失/格式错误的授权绝不会关闭生效机制；
部分通配符和 XSUAA Unrestricted 都不受支持。只有经过验证的受支持 XSUAA 用户令牌
才能进入受管控的路由；机器令牌、API key 或通用 OIDC 令牌都不是替代方案。
目标授权不会创建 SAP 用户、不能证明 PP 访问权限，也不会启用多目标写操作。

### 按用户包白名单

单目标 BTP 部署可以用 XSUAA 属性 `arc1_packages` 按用户收窄写操作。除非部署设置 `ARC1_USER_PACKAGE_AUTHORIZATION=xsuaa-attribute`，否则它处于关闭状态，而这又要求 `SAP_XSUAA_AUTH=true`，并且与 `ARC1_MULTI_TARGET_ENDPOINTS=true` 同时启用会被拒绝。

每个属性值都是 `SAP_ALLOWED_PACKAGES` 语法中的一条规则：精确匹配（`ZMIG`、`$TMP`、`/NS/PKG`）、前缀（`ZFI*`、`/NS/*`）或子树（`ZMIG/**`）。包名遵循 SAP 的包名语法，包括连字符。值会被转为大写；值内部的逗号不是分隔符，而会使该值格式错误。每次变更操作都会把对象的真实包与**两份**列表核对：服务器 `SAP_ALLOWED_PACKAGES` 上限和用户的规则。服务器的 `ZROOT/**` 加上用户的 `ZFI*`，只允许 `ZROOT` 之下且以 `ZFI` 开头的包。用户列表绝不会放宽服务器列表。

```text
write allowed = server ceiling ∩ union of the user's arc1_packages values ∩ SAP authorization
```

| 情况 | 效果 |
|---|---|
| 值有效 | 只在同时匹配两份列表的包中允许变更 |
| 其他值都有效，但其中含字面量 `*` | 不做按用户收窄；服务器列表仍然生效 |
| 属性缺失、格式错误，或任何值无效（`ZA*,ZB*`、`**`、`Z*X`） | 每次变更操作都带着各自的理由被拒绝；读取仍然可用 |
| `admin` scope | 不是绕过手段。请给管理员一个值为 `*` 的角色 |
| API key | 不变；适用 API key 配置文件 |
| OIDC 令牌、客户端凭据令牌 | 没有属性，因此在开关打开期间没有写操作 |

出厂的 `MCPPackageDeveloper` 角色模板提供 `read` 和 `write`，并引用 `arc1_packages` 但没有默认值。请按用户群组基于它创建带静态值的角色，例如 `ZMIG/**`，并把它放入一个角色集合。传输和 Git 能力仍来自现有角色，因为 XSUAA 会在所有已分配角色之间求 scope 的并集。

- **跨角色求并集。** XSUAA 把用户持有的所有角色的值作为一个列表发送。一个同时拥有 `ZMIG/**` 角色和 `*` 角色的用户是不受限制的。要收窄某个用户，就要移除更宽泛的那个角色。
- **吊销不是立即生效的。** 当前访问令牌在过期前仍然有效（出厂描述符中为 1 小时）。移除角色后的一次刷新，如果被移除的角色只贡献了属性值，仍可能带上旧值；出厂的刷新令牌有效期为 30 天，被收窄的用户可以一直保留旧列表，直到重新登录。如果被移除的角色还贡献了 scope，刷新会失败，用户必须重新登录。
- **不被该列表收窄的：** 传输动作（`SAPTransport`）、FLP 变更和扩展工具没有包检查。在授权有效时它们遵循服务器标志和 scope；授权缺失或格式错误时，它们和其他所有变更一样被拒绝。
- 工具描述中列出的仍是服务器的包列表，而不是用户的。
- 启动行 `effective safety: … userPackages=xsuaa-attribute` 确认了模式；仅凭 `cf env` 只能看到请求了什么。
- 已通过主体传播在 SAP_BASIS 816 上（BTP Cloud Foundry、Cloud Connector）以及在 SAP_BASIS 758 上用基本认证测试过。由身份提供方提供的值未经测试。

---

## API key 配置文件（非 BTP）

对于由 key 认证的 HTTP 调用方，请使用 API key 配置文件。它们可以与 XSUAA/OIDC 共存；显式的严格 PP 会拒绝非 JWT 的工具调用：

```bash
ARC1_API_KEYS="viewer-key:viewer,dev-key:developer,admin-key:admin"
```

每个配置文件授予 scope，对开发人员配置文件还会额外施加一道安全上限。最终结果仍要与服务器上限求交集。

配置文件是内置于 ARC-1 的固定名称。`ARC1_API_KEYS` 只是选择下表中的某一个配置文件；它**不**允许你给某个 key 附加自定义 scope 或自定义包白名单。

| 配置文件 | Scope | 配置文件附加的安全限制 |
| ------- | ------ | -------------------- |
| `viewer` | `read` | 不写操作、不数据预览、不 SQL、不传输、不 Git |
| `viewer-data` | `read`, `data` | 不写操作、不 SQL、不传输、不 Git |
| `viewer-sql` | `read`, `data`, `sql` | 不写操作、不传输、不 Git |
| `developer` | `read`, `write`, `transports`, `git` | 写操作限定在 `$TMP`，不数据预览、不 SQL |
| `developer-data` | `read`, `write`, `data`, `transports`, `git` | 写操作限定在 `$TMP`，不 SQL |
| `developer-sql` | `read`, `write`, `data`, `sql`, `transports`, `git` | 写操作限定在 `$TMP` |
| `admin` | 全部 7 种 scope | 无文件配置包的限制；服务器上限仍然生效 |

关键影响：

- 一个 `developer` key 只能写入 `$TMP`，即使服务器允许 `Z*`。
- 由于 API key 配置文件是固定的，因此不存在 `developer-z` 配置文件，也不存在 `key:developer:Z*` 语法。
- 要给某个 API key 授予可传输包的写权限，请在一台 `SAP_ALLOWED_PACKAGES` 受限的服务器上使用权限范围很窄的 `admin` key，或者改用 OIDC/XSUAA 实现真正的按用户角色。
- 配置文件无法覆盖服务器。如果 `SAP_ALLOW_WRITES=false`，那么每个 API key 实际上都是只读的。

示例：一个共享沙箱，配一个 viewer key 和一个 `$TMP` developer key：

```bash
SAP_TRANSPORT=http-streamable
SAP_ALLOW_WRITES=true
SAP_ALLOW_TRANSPORT_WRITES=true
SAP_ALLOW_GIT_WRITES=false
SAP_ALLOWED_PACKAGES='$TMP,Z*'
ARC1_API_KEYS='viewer-key:viewer,dev-key:developer'
```

在该示例中，`dev-key:developer` 只能写入 `$TMP`。服务器还允许 `Z*`，但配置文件把该 key 收窄到了 `$TMP`。

---

## 高级拒绝动作

`SAP_DENY_ACTIONS` 是细粒度的拒绝列表。它在 scope 和标志检查之后生效，而且始终优先。

用它实现诸如"开发人员可以写，但不能删除"这类规则。

| 形式 | 含义 | 示例 |
| ---- | ------- | ------- |
| `Tool` | 拒绝该工具的每个动作 | `SAPGit` |
| `Tool.action` | 恰好拒绝该动作 | `SAPWrite.delete` |
| `Tool.glob*` | 工具内部的通配 | `SAPManage.flp_*` |
| `Custom_<name>` | 按精确名称拒绝整个插件工具 | `Custom_LaunchReport` |

插件拒绝规则匹配 `^Custom_[A-Za-z0-9_-]+$` 且区分大小写。在配置的
插件加载之后，ARC-1 会检查每个被拒绝的工具名称是否已注册，若工具缺失则拒绝启动。请使用不带
动作后缀或通配符的精确名称。跨工具的通配符（如 `*.delete`）同样会被拒绝。

```bash
# Inline CSV
SAP_DENY_ACTIONS='SAPWrite.delete,SAPManage.flp_*'

# Or a JSON file path
SAP_DENY_ACTIONS='./deny-actions.json'  # ["SAPWrite.delete", "SAPManage.flp_*"]
```

在 Windows 上，带盘符的绝对路径两种分隔符都可以接受（`C:\arc1\deny-actions.json`
或 `C:/arc1/deny-actions.json`）。对于相对路径，请用 `./deny-actions.json`，不要用裸文件名。

如果某个拒绝项引用了未知的工具/动作、语法无效，或指向不可读的文件，ARC-1 会快速失败。
这是有意为之：拼错的安全配置不应悄悄启动。

当某项拒绝必须同时覆盖标准调用和 hyperfocused 调用时，请使用意图层级的拒绝规则
（例如 `SAPRead.INCL`）。像 `SAP.read` 这样的规则只适用于 hyperfocused 包装器；
直接的意图调用会针对该意图工具的规则进行校验。

拒绝 `SAPRead.INCL` 也会拒绝 PROG、INCL 和 FUGR 读取时的 include 展开，包括
FUGR 的 `grep`（它隐含展开）；普通的 FUGR 元数据读取仍然允许。

---

## 配方

### 1. 只读和搜索

什么都不用设置。这就是默认状态。

### 2. 只读，带表预览和 SQL

```bash
SAP_ALLOW_DATA_PREVIEW=true
SAP_ALLOW_FREE_SQL=true
# Optional defense in depth; exact names, no wildcards:
SAP_BLOCKED_DATA_SOURCES=USR02,PA0002
```

在 HTTP 认证模式下，用户仍然需要 `data` / `sql` scope。

### 3. 沙箱上的本地开发人员

```bash
SAP_ALLOW_WRITES=true
SAP_ALLOWED_PACKAGES='$TMP,Z*'
```

仅在需要时添加：

```bash
SAP_ALLOW_TRANSPORT_WRITES=true
SAP_ALLOW_GIT_WRITES=true
SAP_ALLOW_DATA_PREVIEW=true
SAP_ALLOW_FREE_SQL=true
```

### 4. 带 API key 的团队服务器

```bash
SAP_TRANSPORT=http-streamable
SAP_ALLOW_WRITES=true
SAP_ALLOWED_PACKAGES='$TMP,Z*'
ARC1_API_KEYS='viewer-key:viewer,dev-key:developer,admin-key:admin'
```

只读用户用 `viewer`，`$TMP` 沙箱写入用 `developer`，`admin` 只给可信的操作人员。如果 `admin-key` 应当只写入 Z 包，请用 `SAP_ALLOWED_PACKAGES='Z*,$TMP'` 把服务器上限收窄。

### 5. 带按用户身份的 BTP/XSUAA

```bash
SAP_XSUAA_AUTH=true
SAP_PP_ENABLED=true
SAP_PP_STRICT=true
SAP_ALLOW_WRITES=true
SAP_ALLOW_TRANSPORT_WRITES=true
SAP_ALLOWED_PACKAGES='Z*,$TMP'
```

然后在 BTP Cockpit 中分配角色集合。服务器决定实例能做什么；XSUAA 决定哪个用户能做。

---

## 常见错误配置

| 现象 | 原因 | 修复 |
| ------- | --- | --- |
| 用户拥有 `write`，但写入因 `allowWrites=false` 失败 | 服务器上限仍未打开 | 设置 `SAP_ALLOW_WRITES=true` |
| 用户拥有 `transports`，但创建传输失败 | 变更操作还需要 `write`，且服务器需要两个写标志 | 授予 `write` + `transports`；设置 `SAP_ALLOW_WRITES=true` 和 `SAP_ALLOW_TRANSPORT_WRITES=true` |
| `SAP_ALLOW_TRANSPORT_WRITES=true`，但创建传输仍失败 | `SAP_ALLOW_WRITES=false` 仍会阻止所有变更 | 两个标志都设置 |
| `developer` API key 无法写入 `Z*` | 开发人员 API key 配置文件被限定在 `$TMP` | 改用 `$TMP`、使用受限的 `admin` key，或改用 XSUAA/OIDC |
| 你想让某个 API key 写入 `Z*` 但不具备完整 admin 权限 | API key 配置文件是固定的；不支持按 key 的自定义包上限 | 在配置得很窄的服务器上使用 `admin` key，或改用 XSUAA/OIDC |
| 设置 `SAP_ALLOW_FREE_SQL=true` 后 SQL 仍被阻止 | 用户缺少 `sql` scope | 授予 `sql`，或使用 `viewer-sql` / `developer-sql` |
| 设置 `SAP_ALLOW_DATA_PREVIEW=true` 后表预览仍被阻止 | 用户缺少 `data` scope | 授予 `data`；`sql` 也隐含 `data` |
| 包白名单对读取似乎无效 | ARC-1 的包白名单只对写操作生效 | 在 SAP 角色中实施读取限制 |
| `DATA_SOURCE_BLOCKED` | 直接或间接引用的表/CDS 别名匹配了实验性列表 | 改用允许的数据源，或仅在安全评审之后移除确切条目 |
| `DATA_SQL_UNSUPPORTED` / `DATA_LINEAGE_UNRESOLVED` | 严格 SQL 或实时血缘分析无法证明请求是安全的 | 改用一个受支持的静态数据源/`TABLE_QUERY`；查看报告的原因和依赖路径 |
| 动作在工具列表中消失了 | 用户 scope、服务器标志、后端特性或 `SAP_DENY_ACTIONS` 把它裁掉了 | 运行 `arc1 config show` 并检查启动时的特性日志 |

---

## 故障排查：是哪一层拦住了我？

| 错误片段 | 层级 | 该改什么 |
| -------------- | ----- | -------------- |
| `Insufficient scope: 'write' required` | 用户权限 | 授予 `write` scope / 配置文件 / 角色集合 |
| `Insufficient scope: 'data' required` | 用户权限 | 授予 `data` scope 或 `viewer-data` 配置文件 |
| `Insufficient scope: 'sql' required` | 用户权限 | 授予 `sql` scope 或 `viewer-sql` / `developer-sql` 配置文件 |
| `Insufficient scope: 'transports' required` | 用户权限 | 授予带 `transports` 的角色/配置文件 |
| `Insufficient scope: 'git' required` | 用户权限 | 授予带 `git` 的角色/配置文件 |
| `allowWrites=false blocks mutations` | 服务器上限 | 设置 `SAP_ALLOW_WRITES=true` |
| `allowTransportWrites=false` | 服务器上限 | 设置 `SAP_ALLOW_TRANSPORT_WRITES=true` 和 `SAP_ALLOW_WRITES=true` |
| `allowGitWrites=false` | 服务器上限 | 设置 `SAP_ALLOW_GIT_WRITES=true` 和 `SAP_ALLOW_WRITES=true` |
| `allowDataPreview=false` | 服务器上限 | 设置 `SAP_ALLOW_DATA_PREVIEW=true` |
| `allowFreeSQL=false` | 服务器上限 | 设置 `SAP_ALLOW_FREE_SQL=true` |
| `DATA_SOURCE_BLOCKED` / `DATA_SQL_UNSUPPORTED` / `DATA_LINEAGE_UNRESOLVED` / `DATA_POLICY_UNAVAILABLE` | 实验性数据源策略 | 遵循返回的路径/原因；不要仅仅为了让不受支持的查询跑通就关闭该列表 |
| `Operations on package ... are blocked` | 服务器/配置文件安全限制 | 调整 `SAP_ALLOWED_PACKAGES` 或 API key 配置文件的选择 |
| `denied by server policy (SAP_DENY_ACTIONS)` | 拒绝列表 | 移除或收窄拒绝模式 |
| `No authorization for object ...` / SAP 403 | SAP 授权 | 修复 SAP 用户角色 / PFCG / 包授权 |
| 只有 `SAPQuery` / `TABLE_QUERY` 出现裸 403，而未加过滤的 `TABLE_CONTENTS` 正常 | 可能是上游 WAF/请求体检查的误报 | 检查网关审计日志和命中的规则。优先采用范围很窄的 WAF 规则例外；如果安全责任人批准压缩请求体，请把 `SAP_GZIP_DATAPREVIEW_BODY=true` 作为默认关闭的兜底方案。 |
| `Legacy authorization config detected` | 迁移 | 按[更新](updating.md#v07-授权重构破坏性变更)中的说明替换旧的 v0.6 环境变量 |

调试命令：

```bash
arc1 config show
arc1 config show --format=json
```

另外请阅读启动日志中的：

- `effective safety: ...` —— 最终的服务器上限
- `config contradiction: ...` —— 无法生效的标志，例如有传输写入却没有写操作
- `auth: MCP=[...] SAP=[...]` —— 生效的认证方式

WAF 那一行是一个指纹，而不是仅凭状态码就能得出的诊断。`SAPQuery` 和结构化的
`TABLE_QUERY` 都会把 SQL 文本 POST 到 `/sap/bc/adt/datapreview/freestyle`；未加过滤的
`TABLE_CONTENTS` 通常不向 `/sap/bc/adt/datapreview/ddic` POST 任何过滤体。如果同一个 SAP
身份直接访问成功、或在无请求体的对照调用中成功，却在带 SQL 的调用中收到网关风格的裸 403，
请对比网关访问日志和 SAP 访问日志，确定请求是在哪里被挡下的。不要仅仅为了让一个无法解释的
授权失败消失就启用 gzip。

### MCP 登录停在空白页 / "this site can't be reached" / "Missing required parameters … code, state, nonce"

一个可能的原因是 XSUAA 授权被拒绝，因此没有签发 `code`。例如，
`invalid_scope` 伴随 "this user is not allowed any of the requested scopes"，指向用户的
授权。被关闭的环回监听器会产生 `ERR_CONNECTION_REFUSED`，但仅凭这一现象
无法确定授权问题所在。

请在服务器日志中确认真实错误 —— 它落在 ARC-1 的回调上，而不是客户端上：

```bash
cf logs arc1-mcp-server --recent | grep '/oauth/callback?error='
# GET /oauth/callback?error=invalid_scope&error_description=[...] is invalid. This user is not allowed any of the requested scopes
```

从 v0.9.8 起，ARC-1 会在其 `/oauth/callback` 错误页面上渲染这个原因（而不是跳转到失效的环回地址），因此浏览器会直接显示原因。

针对 **"this user is not allowed any of the requested scopes"** 这条具体消息，请检查
集合中的角色以及下方所述的登录 IdP 来源。`invalid_scope` 也可能表示请求的 scope 未知或
格式错误；在更改角色或浏览器状态之前，请先查阅 [XSUAA 诊断表](xsuaa-setup.md#insufficient-scope-invalid_scope)。

<a id="role-assigned-but-login-still-fails"></a>

### "我改了用户的角色，但新的 scope 没有出现"

更改角色集合不会重写已经签发的 JWT。它们的声明在过期前保持不变；
XSUAA 浏览器会话也可能保留旧的权限。请检查实际的授权和令牌有效期，
而不是假定重连能刷新其中任何一个。

在确认角色变更之后：

1. 验证所需角色集合包含当前的应用角色，并且已在登录所用的 IdP 下完成分配。scope 名称未知属于配置问题，需要修复配置，而不是再加一个角色。
2. 如果符合条件的 `invalid_scope` 失败页面提供了 **Role assigned? Refresh access**，请选择它。ARC-1 会带着其绑定的 client ID 和一个固定的、在白名单中的返回 URL，让浏览器走一遍 XSUAA 登出。
3. 在 **Access refreshed** 之后，使用 MCP 客户端的登出/重新登录流程并重新加载其目录。仅重连或仅刷新令牌都可能保留旧的授权；可能需要一次新的身份提供方登录。
4. 如果没有任何操作可用（包括带着陈旧授权成功登录），请使用一个全新的隐私浏览窗口，或使用责任人提供的应用登出链接。请遵循 [XSUAA 会话恢复](xsuaa-setup.md#在已确认分配后刷新访问权限)，不要自创登出端点，也不要一刀切地删除 Cookie。

验证由此得到的授权和实际被允许/被拒绝的调用；新的令牌到期时间并不能证明
权限发生了变化。对于目标过滤，请遵循[吊销流程](multi-target-administration.md#角色变更与撤销)。
只在本地检查声明；不要把 bearer 令牌贴到网站、工单或聊天中。仅解码
声明并不能验证令牌，也不能证明 SAP 访问权限。

该恢复动作不会吊销已经签发给其他会话的访问令牌。不要从请求参数拼装登出 URL，
也不要使用任意重定向：XSUAA 应用登出要求重定向目标在白名单中，以防止开放重定向。

### "我在 BTP 中有两个 `marian@example.com` 用户，但只有一个显示了我改的角色"

BTP 可以为同一个邮箱保存多个身份 —— 每个 IdP 来源一个（`sap.default`、IAS 租户、自定义 IdP）。角色分配是按身份的。MCP 客户端通过某个特定的 IdP 登录，所以请检查你更新的确实是 OAuth 流程所使用的**同一个身份**。

在 BTP Cockpit → Users 中，你可以看到某个邮箱的所有身份及其 `Identity-Provider` 列。请在 IdP 与 OAuth 登录一致的那个身份上更新角色。

从 CLI 操作时，请在正确的来源下分配 —— `--of-idp` 是关键部分。在使用自定义 SAP Cloud Identity（IAS）租户的子账号上，应用登录使用的是**那个**来源（通常是 `sap.custom`），而**不是** `sap.default`：

```bash
# list the IdP origins (the IAS "business users" trust is the usual app-login IdP)
btp list security/trust --subaccount <subaccount-id>

# Example only: substitute the required collection and the verified origin from the trust list.
btp assign security/role-collection "ARC-1 Viewer (<space>)" --subaccount <subaccount-id> --to-user <email> --of-idp sap.custom
```

只在 `sap.default` 下分配、却通过另一个来源登录，是"not allowed any requested scopes"
错误的原因之一。不要假定每个 IAS 租户都用 `sap.custom`。

---

## 参考

- [配置参考](configuration-reference.md) —— 每个标志和环境变量
- [API key 设置](api-key-setup.md) —— 非 BTP 的基于角色的 API key
- [XSUAA 设置](xsuaa-setup.md) —— BTP 角色集合和 OAuth
- [OAuth / JWT 设置](oauth-jwt-setup.md) —— 外部 IdP scope
- [主体传播设置](principal-propagation-setup.md) —— 按用户的 SAP 身份
- [安全指南](security-guide.md) —— 生产环境加固
- [更新](updating.md) —— 从 v0.6 迁移
- [Cloud Foundry UAA: Session Management](https://docs.cloudfoundry.org/api/uaa/index.html#session-management) —— `/logout.do` 的参数和行为
- [SAP: Configure Redirect URLs for Browser Logout](https://help.sap.com/docs/btp/sap-business-technology-platform/configure-redirect-urls-for-browser-logout) —— 登出重定向的白名单
