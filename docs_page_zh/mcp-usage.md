# AI 智能体的 MCP 使用指南

**目标读者：** 使用本 MCP 服务器进行 ABAP 开发的 AI 助手（Claude、GPT 等）。

**目的：** 面向机器阅读的参考，用于说明最优的工具使用模式、工作流与最佳实践。

---

## 关键限制（请先阅读！）

### SQL 查询限制（SAPQuery）

SAPQuery 的 SQL 动作使用 ADT 自由式端点（`/sap/bc/adt/datapreview/freestyle`），采用 **ABAP SQL 语法**，而非标准 SQL。
ABAP SQL 作为一门语言支持 JOIN 和子查询，但在某些后端版本上，自由式端点的解析器仍可能拒绝看似合法的 SQL。

| 特性 | 状态 | 语法 |
|---------|--------|--------|
| `ORDER BY col` | **可用** | `ORDER BY field_name` |
| `ORDER BY col ASCENDING` | **可用** | ABAP 关键字 |
| `ORDER BY col DESCENDING` | **可用** | ABAP 关键字 |
| `ORDER BY col ASC` | **失败** | SQL 标准语法 —— 不支持 |
| `ORDER BY col DESC` | **失败** | SQL 标准语法 —— 不支持 |
| `LIMIT n` | **失败** | 改用 `maxRows` 参数 |
| `GROUP BY` | **可用** | `GROUP BY field_name` |
| `COUNT(*)` | **可用** | 聚合函数可用 |
| `WHERE` | **可用** | 标准条件 |

**ABAP SQL 规则：** 如果使用了聚合函数（`COUNT`、`SUM` 等），则每个未聚合的查询字段也必须出现在 `GROUP BY` 中。

**解析器差异：** 类似 `Only one SELECT statement is allowed` 或 `"INTO" is invalid ...` 的错误来自端点解析，而不一定是 ABAP SQL 语言本身的限制。请改写为单条 SELECT 语句，并去掉 ABAP 目标子句（`INTO`、`APPENDING`、`PACKAGE SIZE`）。

参考：[SAPQuery 自由式能力矩阵](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-04-21-sapquery-freestyle-capability-matrix.md)

**正确示例：**
```sql
SELECT carrid, COUNT(*) as cnt FROM sflight GROUP BY carrid ORDER BY cnt DESCENDING
```

**错误示例（会失败）：**
```sql
SELECT carrid, COUNT(*) as cnt FROM sflight GROUP BY carrid ORDER BY cnt DESC
```

### 对象类型覆盖范围（SAPRead）

| 对象类型 | 读取 | 说明 |
|-------------|:----:|-------|
| PROG（程序） | **Y** | 完全支持 |
| CLAS（类） | **Y** | 包含：定义、实现、测试类 |
| INTF（接口） | **Y** | 完全支持 |
| FUNC（函数模块） | **Y** | 需要 `group`（函数组） |
| FUGR（函数组） | **Y** | 返回 JSON 元数据 |
| INCL（包含） | **Y** | 读取源码；受支持的写入使用 `SAPWrite` |
| DDLS（CDS DDL 源） | **Y** | CDS 视图定义 |
| BDEF（行为定义） | **Y** | RAP 行为定义 |
| SRVD（服务定义） | **Y** | RAP 服务定义 |
| KTD / SKTD | **Y** | 知识传递文档；`KTD` 是规范名称 `SKTD` 的友好别名 |
| TABL（表定义） | **Y** | 表结构 |
| VIEW（DDIC 视图） | **Y** | 数据字典视图 |
| TABLE_CONTENTS | **Y** | 旧版预览；ARC-1 会限制返回的行数。结构化过滤优先使用 `TABLE_QUERY` |
| DEVC（包） | **Y** | 包内容 |
| SYSTEM | **Y** | ADT 发现集合以及已配置/由令牌推导出的用户；不是 SID、版本或 SAP 身份凭据 |
| COMPONENTS | **Y** | 已安装的软件组件 |
| MSAG | **Y** | 消息类文本（规范 TADIR R3TR 类型；废弃别名：`MESSAGES`） |
| TEXT_ELEMENTS | **Y** | 程序、类或函数组的文本元素（`objectType`） |
| VARIANTS | 有限 | 没有已测试的版本提供该资源；SAP_BASIS 750、758 和 816 返回错误 |

对于已保存的 SO10 和业务单据 SAPscript 文本，使用 `SAPQuery(action="long_text")`。
它需要 `SAP_ALLOW_DATA_PREVIEW=true` 和 `data` 作用域。参见
[长文本示例与限制](tools.md#stored-sapscript-long-texts)。

---

## 工具选择决策树

```mermaid
flowchart TD
    START[Need to work with ABAP?]

    START --> READ{Read or Write?}

    READ -->|Read| RTYPE{What type?}
    RTYPE -->|Understand object first| SC[SAPContext action=deps]
    RTYPE -->|Exact source/method/grep| SR[SAPRead type,name]
    RTYPE -->|Table data| TD{Need SQL?}
    TD -->|Simple| SR2[SAPRead type=TABLE_CONTENTS]
    TD -->|Complex| SQ[SAPQuery]
    RTYPE -->|Saved SAPscript long text| SLT[SAPQuery action=long_text]
    RTYPE -->|Find objects| SS[SAPSearch]
    RTYPE -->|System info| SR3[SAPRead type=SYSTEM]

    READ -->|Write| WTYPE{Local or transportable package?}
    WTYPE -->|Local $TMP| SW[SAPWrite]
    WTYPE -->|Transportable| ST[SAPTransport check → SAPWrite with transport]
    READ -->|Activate| SA[SAPActivate]
    READ -->|Navigate| SN[SAPNavigate]
    READ -->|Diagnose| SD[SAPDiagnose]
```

---

## 快速参考

### 读取对象

| 任务 | 工具 | 参数 |
|------|------|------------|
| 先理解类/对象 | `SAPContext` | `action=deps, type=CLAS, name=ZCL_TEST` |
| 读取程序 | `SAPRead` | `type=PROG, name=ZTEST` |
| 读取类 | `SAPRead` | `type=CLAS, name=ZCL_TEST` |
| 读取类定义 | `SAPRead` | `type=CLAS, name=ZCL_TEST, include=definitions` |
| 读取类测试 | `SAPRead` | `type=CLAS, name=ZCL_TEST, include=testclasses` |
| 读取接口 | `SAPRead` | `type=INTF, name=ZIF_TEST` |
| 读取函数模块 | `SAPRead` | `type=FUNC, name=Z_FM, group=ZFUGR` |
| 读取函数组 | `SAPRead` | `type=FUGR, name=ZFUGR` |
| 读取 CDS 视图 | `SAPRead` | `type=DDLS, name=ZDDL_VIEW` |
| 只读取 KTD | `SAPRead` | `type=KTD, name=ZCL_TEST` |
| 读取消息类 | `SAPRead` | `type=MSAG, name=ZMSG`（废弃别名：`type=MESSAGES`） |
| 读取表结构 | `SAPRead` | `type=TABL, name=MARA` |
| 读取表数据 | `SAPRead` | `type=TABLE_QUERY, name=MARA, columns=["MATNR"], maxRows=10` |
| 读取/发现/搜索已保存的 SAPscript 文本 | `SAPQuery` | `action=long_text, longText={mode, ...}` |
| **读取用户的草稿** | `SAPRead` | `type=CLAS, name=ZCL_TEST, version=inactive` |
| **显示开发人员视图**（有草稿则用草稿，否则用激活版本） | `SAPRead` | `type=CLAS, name=ZCL_TEST, version=auto` |
| **单次读取绕过缓存** | `SAPRead` | `type=PROG, name=ZTEST, force_refresh=true` |
| 列出所有待处理草稿（当前用户） | `SAPRead` | `type=INACTIVE_OBJECTS` |
| 系统信息 | `SAPRead` | `type=SYSTEM` |
| 已安装组件 | `SAPRead` | `type=COMPONENTS` |

**缓存与新鲜度：** SAPRead 的源码结果通常会被缓存，并通过 `If-None-Match` 向 SAP 重新验证。带有 `[cached:revalidated]` 前缀的响应（SRVB JSON：一个 `"cached": "revalidated"` 字段）表示 SAP 确认缓存的响应体仍然是最新的；仅凭前缀并不能证明这是一次新鲜抓取。在未启用主体传播的实例上，一次激活操作可能让其捕获的草稿在最长 120 秒内无需 GET 即可取用；使用 `force_refresh=true` 可绕过该时间窗口。启用 `SAP_PP_ENABLED=true` 时（包含 PP/API 密钥混合的实例），激活操作则会使缓存失效；参见[缓存安全](caching.md#安全)。当激活版本存在未激活的草稿（由同一用户在 Eclipse/SE80 中创建）时，响应会前置一行提示（SRVB JSON：一个 `warning` 字段），以便你知道在需要草稿时考虑使用 `version='inactive'`。完整机制参见[缓存系统](caching.md)。

### 搜索

| 任务 | 工具 | 参数 |
|------|------|------------|
| 按名称查找对象 | `SAPSearch` | `query=ZCL_ORDER*` |
| 使用通配符查找 | `SAPSearch` | `query=Z*TEST*, maxResults=20` |

### 写入

| 任务 | 工具 | 参数 |
|------|------|------------|
| 创建新对象（本地） | `SAPWrite` | `action=create, type=PROG, name=ZTEST, source=...` |
| 在传输包中创建 | `SAPWrite` | `action=create, type=PROG, name=ZTEST, source=..., package=ZDEV, transport=A4HK900123` |
| 检查传输需求 | `SAPTransport` | `action=check, type=CLAS, name=ZCL_TEST, package=ZDEV` |
| 更新已有对象 | `SAPWrite` | `action=update, type=CLAS, name=ZCL_TEST, source=...` |
| 删除对象 | `SAPWrite` | `action=delete, type=PROG, name=ZTEST` |
| 激活 | `SAPActivate` | `name=ZCL_TEST, type=CLAS` |

### 查询

| 任务 | 工具 | 参数 |
|------|------|------------|
| 简单查询 | `SAPQuery` | `sql="SELECT * FROM t000"` |
| 带过滤的查询 | `SAPQuery` | `sql="SELECT * FROM sflight WHERE carrid = 'LH'"` |
| 聚合 | `SAPQuery` | `sql="SELECT carrid, COUNT(*) as cnt FROM sflight GROUP BY carrid ORDER BY cnt DESCENDING"` |
| 已保存的 SAPscript 文本 | `SAPQuery` | `action="long_text", longText={mode:"read", keys:[...]}`；[示例](tools.md#stored-sapscript-long-texts) |

---

## 常见工作流

### 0. 连通性预检（在并行批处理之前）

```
Step 1: SAPRead(type="SYSTEM")
        → If this fails, stop batching and fix connectivity first

Step 2: Run parallel/large investigation batches only after SYSTEM succeeds
```

### 1. 理解一个类

```
Step 1: SAPContext(action="deps", type="CLAS", name="ZCL_ORDER")
        → Returns the object's KTD when available plus compressed dependency context

Step 2: SAPRead(type="CLAS", name="ZCL_ORDER", method="*")
        → Use only if you need exact method list/signatures after context

Step 3: SAPRead(type="CLAS", name="ZCL_ORDER", include="testclasses")
        → Use only if test implementation is relevant to the change
```

### 2. 读取 CDS 视图及其依赖

```
Step 1: SAPContext(action="deps", type="DDLS", name="ZRAY_00_I_DOC_NODE_00")
        → Returns KTD when available plus CDS upstream dependency context

Step 2: SAPRead(type="DDLS", name="ZRAY_00_I_DOC_NODE_00")
        → Use if you need exact CDS source after context
```

### 2b. 诊断同级 DDLS 注解不匹配

当某个 DDLS 变体显示出预期的 UI 字段，而另一个同级变体没有时，先对失败的视图运行影响分析：

```
Step 1: SAPContext(action="impact", type="DDLS", name="ZI_SALESDATA3")
        → Review downstream.metadataExtensions and consistencyHints

Step 2: If consistencyHints mention sibling mismatch,
        inspect siblingExtensionAnalysis.checkedCandidates
        → Identify sibling DDLS names with DDLX coverage

Step 3: Read the missing extension target directly
        SAPRead(type="DDLX", name="ZI_SALESDATA3")
        → Confirm whether DDLX is missing vs. misconfigured
```

如果同级检查在大包上成本过高，可以限制或关闭它：

```
SAPContext(action="impact", type="DDLS", name="ZI_SALESDATA3", siblingMaxCandidates=3)
SAPContext(action="impact", type="DDLS", name="ZI_SALESDATA3", siblingCheck=false)
```

### 3. 理解错误消息

```
Step 1: SAPRead(type="MSAG", name="ZRAY_00")
        → Returns JSON with all messages
        (Deprecated alias `type="MESSAGES"` still accepted for one minor.)
```

### 4. 在可传输包中创建对象

传输需求取决于包和后端。请使用下面的检查，而不是从包名推断。ARC-1 会自动检测并返回指引，但最佳工作流是：

```
Step 1: SAPTransport(action="check", type="CLAS", name="ZCL_ORDER", package="ZDEV")
        → Returns whether a transport is needed, existing transports, any locked transport

Step 2: (if transport needed) SAPTransport(action="list")
        → Returns modifiable transports for the current user
        OR
        SAPTransport(action="create", description="Create ZCL_ORDER class")
        → Creates a new transport and returns the transport ID

Step 3: SAPWrite(action="create", type="CLAS", name="ZCL_ORDER", source="...", package="ZDEV", transport="A4HK900123")
        → Creates the object in the transportable package with the transport number
```

**捷径：** 如果你跳过检查步骤，ARC-1 的预检会检测到缺失的传输并返回可操作的错误，其中会列出已有传输 —— 然后你可以选一个重试。

**批量创建：** 同一流程也适用于 `batch_create`。当所有对象共享同一个 `package` 和 `transport` 时，在顶层提供它们；当混合批次需要按项覆盖时，则为每个对象分别设置 `package`/`transport`。

```
SAPWrite(action="batch_create", package="ZDEV", transport="A4HK900123", objects=[
  {type:"DDLS", name:"ZI_TRAVEL", source:"..."},
  {type:"BDEF", name:"ZI_TRAVEL", source:"..."},
  {type:"CLAS", name:"ZBP_I_TRAVEL", source:"..."}
])
```

在需要跨包检测已有对象的重置/创建工作流之前，优先使用精确的对象目录查找，而不是冗长的自由式 TADIR SQL：

```
SAPSearch(searchType="tadir_lookup",
  names=["ZDM_PROJECT_D","ZR_DM_PROJECT","ZUI_DM_PROJECTS_O4"],
  objectTypes=["TABL","BDEF","SRVB"])
```

### 5. 排查运行时错误

```
Step 1: SAPDiagnose(action="dumps", user="DEVELOPER")
        → Returns list of short dumps

Step 2: SAPDiagnose(action="dumps", id="<dump_id>")
        → Returns full dump with stack trace
```

### 6. RAP 技术栈创建（CDS + BDEF + SRVD）

创建一个 RAP（RESTful ABAP Programming）业务对象技术栈。顺序很重要 —— 先建依赖。

**版本考量：** 表实体、视图实体和 RAP 的版本要求各不相同。请检查目标系统的能力与 ABAP 文档；仅凭 SAP_BASIS 版本号并不能证明支持。在较老的系统上请使用受支持的 DDIC/CDS 模型。

```
Step 1: Check system capabilities
        SAPRead(type="COMPONENTS")
        SAPManage(action="probe")
        → Check installed release and feature evidence; confirm syntax support on the target

Step 2: Create a root CDS view over an existing, supported persistence table
        SAPWrite(action="create", type="DDLS", name="ZI_TRAVEL",
          source="define root view entity ZI_Travel as select from ztravel { ... }")

Step 3: Create behavior definition
        SAPWrite(action="create", type="BDEF", name="ZI_TRAVEL",
          source="managed implementation in class ZBP_I_TRAVEL unique;\ndefine behavior for ZI_TRAVEL\n{ ... }")

Step 4: Create service definition
        SAPWrite(action="create", type="SRVD", name="ZSD_TRAVEL",
          source="define service ZSD_Travel { expose ZI_Travel; }")

Step 5: Create behavior implementation class
        SAPWrite(action="create", type="CLAS", name="ZBP_I_TRAVEL",
          source="CLASS zbp_i_travel DEFINITION PUBLIC ABSTRACT FINAL...")

Step 6: Activate all objects
        SAPActivate(objects=[{type:"DDLS",name:"ZI_TRAVEL"},{type:"BDEF",name:"ZI_TRAVEL"},{type:"SRVD",name:"ZSD_TRAVEL"},{type:"CLAS",name:"ZBP_I_TRAVEL"}])
```

**或者对更简单的流程使用批量创建：**
```
SAPWrite(action="batch_create", package="$TMP", objects=[
  {type:"DDLS", name:"ZI_TRAVEL", source:"define root view entity..."},
  {type:"BDEF", name:"ZI_TRAVEL", source:"managed implementation..."},
  {type:"SRVD", name:"ZSD_TRAVEL", source:"define service..."},
  {type:"CLAS", name:"ZBP_I_TRAVEL", source:"CLASS zbp_i_travel..."}
])
```

---

## 错误处理

### SAPQuery 错误

| 错误 | 原因 | 解决方案 |
|-------|-------|----------|
| `"DESC" is not allowed` | 使用了 SQL 的 `DESC` | 改用 `DESCENDING` |
| `"ASC" is not allowed` | 使用了 SQL 的 `ASC` | 改用 `ASCENDING` |
| `LIMIT not recognized` | 使用了 SQL 的 `LIMIT` | 改用 `maxRows` 参数 |

### SAPWrite 错误

| 错误 | 原因 | 解决方案 |
|-------|-------|----------|
| Package requires transport | 非 `$TMP` 包且未提供传输 | 使用 `SAPTransport(action="list")` 或 `SAPTransport(action="create")` 获取传输 ID，然后通过 `transport` 参数传入 |
| Package not in allowed list | 包不在 `--allowed-packages` 中 | 管理员必须把该包加入白名单 |
| "define table entity" rejected | 语法在目标版本或语言版本上不可用 | 检查目标支持情况；改用受支持的 DDIC/CDS 模型 |
| CDS reserved keyword | 字段名如 `position`、`value`、`type` | 重命名字段（例如 `playing_position`、`field_value`） |

### SAPRead 错误

| 错误 | 原因 | 解决方案 |
|-------|-------|----------|
| 404 Not Found | 对象不存在 | 先用 SAPSearch 检查名称 |
| Missing `group` | FUNC 缺少函数组 | 提供 `group` 参数 |
| Empty DDLS source | DDLS 存在但没有源码 | 通过 SAPWrite 写入源码 |
| Startup auth preflight failed (401/403) | 共享技术凭据无效，或用户缺少 ADT 授权 | 修正 `SAP_USER`/`SAP_PASSWORD`/`SAP_CLIENT`（或 Destination/服务密钥认证），然后重启 ARC-1。工具调用被有意阻断，以避免反复登录失败 |

### 服务器错误（5xx）

| 错误 | 原因 | 解决方案 |
|-------|-------|----------|
| 500 Internal Server Error | SAP 应用错误 | 检查 `SAPDiagnose(action="dumps")`；重试写操作前先检查状态，因为 SAP 可能已经应用了变更 |
| 502 Bad Gateway | 代理/网关问题 | 通过 `SAPRead(type="SYSTEM")` 检查 SAP 系统的可用性 |
| 503 Service Unavailable | 服务器过载或正在重启 | 退避后重试并检查可用性。重试前请检查变更结果 |

---

## 性能提示

### Token 优化

| 操作 | Token 数 | 更优替代方案 |
|-----------|--------|-------------------|
| SAPRead 读取整个类（500 行） | ~2,500 | SAPContext（压缩后）~500 |
| 先 SAPRead 再 SAPRead deps | ~5,000 | SAPContext 加 depth=2 ~800 |

### 搜索策略

1. **从 SAPSearch 开始：** 按名称模式查找对象
2. **在原始读取之前使用 SAPContext：** 对于“这个对象是做什么的？”，`SAPContext(action="deps")` 会先返回 KTD + 依赖契约
3. **有选择地使用 SAPRead：** 只有在上下文告诉你哪些部分重要之后，才读取确切的源码/方法
4. **限制 SAPQuery 结果：** 使用 `maxRows` 防止响应过大

---

## 总结：何时使用什么

```mermaid
flowchart TD
    Q1{What do you need?}

    Q1 -->|Read source| SAPRead
    Q1 -->|Find objects| SAPSearch
    Q1 -->|Make changes| SAPWrite
    Q1 -->|Activate| SAPActivate
    Q1 -->|Query data| SAPQuery
    Q1 -->|Code quality| SAPLint
    Q1 -->|Go to def| SAPNavigate
    Q1 -->|Debug/dumps| SAPDiagnose
    Q1 -->|Transports| SAPTransport
    Q1 -->|Dependency context| SAPContext
    Q1 -->|System features| SAPManage
```

---

**维护方：** ARC-1 项目
