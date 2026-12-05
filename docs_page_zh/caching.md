# 缓存系统

ARC-1 使用一个请求驱动的缓存来减少重复的 SAP ADT 操作，同时保持由 SAP 决定源码的新鲜度。它不会在启动时扫描或预加载仓库。

## 后端

| 模式 | 后端 | 生命周期 | 是否静态存储源码 |
|---|---|---|---|
| `auto` | 内存 | 当前进程 | 否 |
| `memory` | 内存 | 当前进程 | 否 |
| `sqlite` | SQLite | 跨重启保留 | 是 |
| `none` | 禁用 | — | 否 |

`auto` 在 stdio 和 HTTP 部署下都使用内存。只有当跨重启的持久化值得把源码正文写到磁盘上时，才选择 SQLite。

```bash
# Default: request-driven, process-local cache
ARC1_CACHE=auto npx arc-1

# Persistent cache
ARC1_CACHE=sqlite ARC1_CACHE_FILE=/var/lib/arc-1/cache.db npx arc-1

# No cache
ARC1_CACHE=none npx arc-1
```

## 缓存的数据

ARC-1 存储四类由请求推导而来的数据：

| 数据 | 键 | 新鲜度 |
|---|---|---|
| 源码 | 对象类型、名称以及 `active`/`inactive` 版本 | 通常在可用时用 SAP `ETag` 重新校验；参见下文的激活后例外 |
| 已解析的 ABAP 契约/依赖（仅内存） | 源码内容哈希、对象身份和解析器语言版本 | 在常规缓存/授权策略下于取回源码后查询；不做聚合复用 |
| 已发布的 API 元数据 | 对象名称和类型 | 按需填充 |
| 函数组映射 | 功能模块名称 | 按需填充；映射很少变化 |

按用户的非活动对象列表是一个独立的、仅内存的缓存，生命周期为 60 秒。它绝不写入 SQLite。

仓库级的节点和依赖边索引不属于常规缓存的一部分。`SAPContext(action="usages")` 和 `SAPNavigate(action="references")` 查询的是 SAP 的实时 where-used 索引。

## 源码新鲜度

源码条目包含正文、内容哈希、SAP `ETag` 和缓存时间戳。命中且带 `ETag` 时，ARC-1 会发送：

```http
If-None-Match: <etag>
```

| SAP 响应 | ARC-1 行为 |
|---|---|
| `304 Not Modified` | 返回缓存的源码并附带 `[cached:revalidated]`（SRVB JSON：一个 `"cached": "revalidated"` 字段） |
| `200 OK` | 替换正文和 `ETag`，然后返回最新源码 |
| `200 OK` 但无 `ETag` | 存储正文；下一次读取执行常规 GET |
| `404` 或 `410` | 逐出该条目并呈现 ADT 错误 |

源码没有通用的 TTL。通常 SAP 会对每次缓存的源码读取进行校验。在未启用主体传播的实例上成功激活之后，ARC-1 最多可以在 120 秒内把捕获到的草稿当作 active 返回，而无需 GET，以避免 SAP 激活后的读取延迟。在 `SAP_PP_ENABLED=true` 时，每次激活都改为失效而非提升草稿，包括通过共享客户端发起的 API key 调用，因此混合 PP/API key 的实例永远不会进入该窗口。`force_refresh=true` 可以为单次读取绕过该窗口。

### active 与 inactive 源码

带源码的 `SAPRead` 操作接受 `version`：

| 值 | 行为 |
|---|---|
| `active` | 读取已激活的源码；这是默认值 |
| `inactive` | 请求当前草稿 |
| `auto` | 查询调用方的非活动对象列表并选择合适的版本 |

`force_refresh=true` 会逐出该对象的两个版本，并在读取前刷新非活动对象列表。

## 依赖上下文

`SAPContext(action="deps")` 每次调用都会重建其依赖上下文。未变化的根对象
并不能证明它的依赖或其公开契约保持不变，而且不同的
`depth`/`maxDeps` 选项绝不能复用早先的聚合结果。

常规的依赖源码缓存保持不变：SAP 返回 `304` 之后，条件 GET 会复用未变化的正文。在主体传播下，现有的依赖载荷缓存绕过机制仍然有效。
已退役的聚合读写 API 和内存图存储已被移除。现有的 SQLite
聚合行/表结构为兼容性和缓存统计而原样保留；它们绝不进入
上下文结果。无需重置缓存或做数据库迁移。
`SAPRead` 对经 SAP 重新校验过的源码正文使用 `[cached:revalidated]`；SRVB JSON 则改为携带
`"cached": "revalidated"`。

未变化的 ABAP 源码不需要重复执行 CPU 密集的解析。ARC-1 按源码内容哈希、对象名称/类型和 ABAP 解析器
语言版本对公开契约提取和依赖名提取做记忆化。每个源码缓存属主都有一个仅内存的 LRU，
上限为 128 条目和 4 MiB 的序列化键/结果（不是精确的进程内存上限）。超限结果会绕过它。
已安装的解析器库版本在进程内固定，且不会持久化到 SQLite。
返回的契约是独立的副本；单独的全源码工作字段和 AST 不会被
保留。公开接口契约本身也可能包含完整的接口声明。

这节省的是解析，**不是 SAP 授权或新鲜度检查**。现有的源码缓存行为，
包括那个短暂的激活后一致性窗口，保持不变。主体传播下的
依赖调用以及 `ARC1_CACHE=none` 会绕过这种记忆化。内容、对象身份或
解析器语言版本发生变化即使用新的键。无需额外配置或开关。

[实验性实时关联](live-relations.md)与此独立：它们按需查询元数据，
不保留共享的关联结果，也不需要缓存或图数据库。

## 实时使用情况查询

`SAPContext(action="usages", type="CLAS", name="ZCL_ORDER")` 执行一次实时的 SAP where-used 查询。它在内存、SQLite 或无缓存下都能工作，并且以当前调用方的 SAP 身份运行。

省略 `type` 时，ARC-1 先解析出确切的对象名称。只有恰好匹配一个对象时查询才会继续；结果有歧义时返回一个有界的候选列表。提供 `type` 可以省掉这次额外的往返。

对于 CDS 影响范围分析，优先使用 `SAPContext(action="impact", type="DDLS", ...)`，因为它会加上上游依赖和识别 RAP 的分类。

## 失效

`SAPWrite` 和 `SAPActivate` 会为受影响对象失效 active 和 inactive 的源码条目，并刷新非活动对象状态。在 ARC-1 之外所做的修改会被下一次条件 GET 检测到；在激活后窗口期内，使用 `force_refresh=true` 以立即检查。

## 安全

`ARC1_CACHE=sqlite` 会以明文存储完整的 SAP 源码。ARC-1 以仅所有者可读的权限（`0600`）创建数据库，但这并不等于加密。对于敏感环境，请使用内存/无缓存，或者把 SQLite 放在加密卷上并限制备份访问。

常规的源码缓存命中会通过当前调用方的 SAP 客户端重新校验。激活后窗口期是例外：它没有按读取者的身份检查，因此在 `SAP_PP_ENABLED=true` 时 ARC-1 绝不会开启它，包括在混合 PP/API key 的实例上。实时使用情况查询使用当前调用方，而不是共享的预建索引。

## 统计与界面

`SAPManage(action="cache_stats")` 返回请求驱动的缓存计数：

```json
{
  "enabled": true,
  "apiCount": 0,
  "sourceCount": 42,
  "contractCount": 18,
  "inactiveListCache": {
    "userCount": 1,
    "totalEntries": 3
  }
}
```

只读 Web 界面会额外提供后端模式、持久化状态、源码清单摘要以及有界的脱敏活动计数器。它绝不返回缓存的源码正文。
`contractCount` 统计的是保留的旧聚合行，而不是新的仅内存解析记忆化。
新建的缓存通常报告为零；当前的依赖调用不会填充那张旧表。

## 从启动预热迁移

启动时的仓库预热及其节点/边表已被移除。首次打开已有的 SQLite 缓存时，ARC-1 只会删除已退役的 `nodes` 和 `edges` 表，保留正常的源码、依赖、API 和函数组条目。

升级前请移除这些已退役的设置：

- `ARC1_CACHE_WARMUP`
- `ARC1_CACHE_WARMUP_PACKAGES`
- `--cache-warmup`
- `--cache-warmup-packages`

如果仍存在任何已退役的设置，ARC-1 会在启动时失败并给出迁移指引，即使其值被设为 `false`。

## 故障排查

### 重复读取没有显示缓存标记

SAP 端点可能没有返回 `ETag`，或者 `ARC1_CACHE=none` 处于启用状态。请检查 `SAPManage(action="cache_stats")` 和缓存活动视图。

### SQLite 缓存无法跨重启保留

请使用绝对的 `ARC1_CACHE_FILE`，在容器中挂载持久化卷，并确保服务用户能够创建和更新该文件。

### 使用情况查询很慢

使用情况查询是实时的 SAP 操作，对被广泛使用的对象可能更慢。请提供对象 `type`，对 CDS 实体优先使用 CDS `impact`，并把服务器级的 SAP 并发量控制在可用的对话工作进程之下。

### 清除缓存

停止 ARC-1 并删除 SQLite 文件，或者在内存模式下重启。缓存数据都是推导出来的，会随常规请求重建。
