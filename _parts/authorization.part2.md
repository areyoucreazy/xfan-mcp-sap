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
