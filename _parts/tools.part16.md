### Quickfix 工作流

1. 运行 `SAPDiagnose(action="atc" ...)` 或 `SAPDiagnose(action="syntax" ...)`。
2. 对于 ATC 检查结果，检查 `hasQuickfix: true`。
3. 针对相应的行/列调用 `SAPDiagnose(action="quickfix", ...)`。
4. 选定一个提案并调用 `SAPDiagnose(action="apply_quickfix", ...)` 以获取增量。
5. 将完全一致的增量应用到原始缓冲区，保留空白字符。在通过 `SAPWrite(action="update" | "edit_method", ...)` 保存之前，
   审查每个受影响的对象并对编辑后的源码做语法检查。

---

## SAPManage

探测并报告 SAP 系统能力，查看对象缓存状态，管理包（DEVC）和
经典 FLP 生命周期操作，并设置对象的 API release 契约。

**动作：**
- `probe` —— 立即重新探测 SAP 系统（特性探测 + 授权检查 + ADT 发现刷新）。检测可选特性。
- `features` —— 获取上次探测缓存的特性状态（快速，无 SAP 往返）。
- `cache_stats` —— 返回由请求驱动的缓存统计：缓存的源码、legacy 依赖图行、已 release 的 API，以及按用户名的非活动列表会话缓存（`inactiveListCache.userCount`、`inactiveListCache.totalEntries`）。
- `create_package` —— 通过 `/sap/bc/adt/packages` 创建包（`DEVC`）。
- `delete_package` —— 通过锁定/删除/解锁删除一个包。
- `change_package` —— 将已有对象移动到另一个包（DEVC 重新分配）。
- `set_api_state` —— 将一个受支持的 API release 契约设置为 `RELEASED` 或 `NOT_RELEASED`。ARC-1
  读取该契约，仅转换其中可写的子集，写回后再读回。受支持的
  契约和可见性默认值来自 SAP，不会被 ARC-1 扩大。对于带 `name` 的 `objectType="FUNC"`，
  ARC-1 会通过搜索解析函数组；解析不到时传入 `objectUri`。
- `flp_list_catalogs` —— 列出 FLP 设计器目录。`flp_*` 动作面向经典的磁贴/目标映射模型，该模型自 S/4HANA 2023 起已废弃，且未被 Work Zone 内容暴露 v2 联邦化 —— 其后继是 Launchpad App Descriptor Item（`SAPRead type=UIAD`）。业务目录是另一套模型（`/UI2/FLPCM_CUST`），不在此管理。
- `flp_list_groups` —— 从 `/UI2/FLPD_CATALOG` 列出 FLP 组（`Pages`）。
- `flp_list_tiles` —— 列出目录中的磁贴/目标映射。
- `flp_create_catalog` —— 创建一个 FLP 设计器目录。
- `flp_create_group` —— 创建一个 FLP 组。
- `flp_create_tile` —— 在 FLP 目录中创建磁贴。
- `flp_add_tile_to_group` —— 将目录磁贴实例分配到某个组。
- `flp_delete_catalog` —— 删除一个 FLP 设计器目录。

**未确认的 FLP 创建：** 在 HTTP 429/5xx 或响应丢失之后，目录/组/磁贴的创建和磁贴分配
不会重放。SAP 可能已经创建了该条目；
再次创建之前请先查看它。目录、组和目录磁贴请使用 `flp_list_catalogs`、`flp_list_groups` 和
`flp_list_tiles`。这些动作不列出
组成员关系；请在 SAP Fiori Launchpad Designer 中查看某个组的磁贴。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `probe`、`features`、`cache_stats`、`create_package`、`delete_package`、`change_package`、`set_api_state`、`flp_list_catalogs`、`flp_list_groups`、`flp_list_tiles`、`flp_create_catalog`、`flp_create_group`、`flp_create_tile`、`flp_add_tile_to_group`、`flp_delete_catalog` |
| `name` | string | 否 | `create_package` 和 `delete_package` 必填（包名称） |
| `description` | string | 否 | `create_package` 必填（包描述） |
| `superPackage` | string | 否 | `create_package` 的父包。在 BTP 上必填（本地开发用 `ZLOCAL`）。在本地部署上可选（本地包用 `$TMP`）。 |
| `softwareComponent` | string | 否 | `create_package` 的可选软件组件。本地部署默认为 `LOCAL`，BTP 上默认为 `ZLOCAL`。 |
| `responsible` | string | 否 | 包负责人 ABAP 用户（XUBNAME，最长 12 个字符）。BTP 上默认为当前 ADT 用户，并可回退到同一客户端先前创建的对象的创建者。本地部署上默认为连接用户。若无法解析，请显式传入 ABAP 用户。 |
| `transportLayer` | string | 否 | `create_package` 的可选传输层 |
| `recordChanges` | boolean | 否 | 新包是否在传输请求中记录对象更改。默认值取决于软件组件/传输层上下文；字面为 LOCAL 的包默认为 false。 |
| `packageType` | string | 否 | `create_package` 的可选包类型：`development`、`structure`、`main`（默认：`development`） |
| `transport` | string | 否 | `create_package`/`delete_package`/`change_package` 的可选传输请求 ID（`corrNr`） |
| `objectName` | string | 否 | `change_package` 必填 —— 要移动的对象名称（例如 `ZCL_MY_CLASS`） |
| `objectType` | string | 否 | `change_package` 必填 —— ADT 对象类型（例如 `CLAS/OC`、`DDLS/DF`、`PROG/P`） |
| `objectUri` | string | 否 | `change_package` 可选 —— 该对象的 ADT URI。若未提供，则由 objectName + objectType 自动解析 |
| `oldPackage` | string | 否 | `change_package` 必填 —— 该对象当前的包 |
| `newPackage` | string | 否 | `change_package` 必填 —— 要把对象移到的目标包 |
| `apiState` | string | 否 | 用于 `set_api_state`：`RELEASED`（默认）或 `NOT_RELEASED`；可见性遵循 SAP 的契约默认值。 |
| `apiVisibility` | string[] | 否 | `set_api_state` 配合 `RELEASED`：对 `cloudDevelopment` 和/或 `keyUserApps` 的完整显式选择。`[]` 表示两者都不选；是否允许由 SAP 决定。省略则使用契约默认值。只读的原生标志会被遵守；即使是空操作也会校验确切的可见性。 |
| `contract` | string | 否 | 用于 `set_api_state`：`C0`–`C4`（默认 `C1`）。支持情况因类型/release 而异；请查看 `SAPRead(type="API_STATE")` 和 SAP 的受支持契约响应。 |
| `catalogId` | string | 否 | `flp_list_tiles`、`flp_create_tile`、`flp_add_tile_to_group` 必填 |
| `groupId` | string | 否 | `flp_create_group`、`flp_add_tile_to_group` 必填 |
| `domainId` | string | 否 | `flp_create_catalog` 必填 |
| `title` | string | 否 | `flp_create_catalog`、`flp_create_group` 必填 |
| `tileInstanceId` | string | 否 | `flp_add_tile_to_group` 必填 |
| `tile` | object | 否 | `flp_create_tile` 必填。字段：`id`、`title`、`semanticObject`、`semanticAction`，可选 `icon`、`url`、`subtitle`、`info` |

**已探测的特性：** `hana`、`abapGit`、`rap`、`ui5`、`transport`、`ui5repo`、`flp`。每个都返回 `available`（布尔值）、`mode`（auto/on/off）、`message` 和 `probedAt` 时间戳。

**cache_stats 输出：**
```json
{
  "enabled": true,
  "sourceCount": 42,
  "contractCount": 38,
  "apiCount": 0,
  "inactiveListCache": {
    "userCount": 1,
    "totalEntries": 3
  }
}
```

| 字段 | 说明 |
|-------|-------------|
| `enabled` | 缓存是否处于活动状态（`ARC1_CACHE=none` 时为 `false`） |
| `sourceCount` | 已缓存的源码条目数（随对象被读取而增长） |
| `contractCount` | legacy 依赖图行数；当前的 `SAPContext(deps)` 既不读取也不填充它们。不计入仅存在于内存中的解析记忆化。 |
| `apiCount` | 由请求填充的已 release API 元数据条目数 |
| `inactiveListCache` | 用户/会话草稿列表缓存的汇总计数 |

**示例：**
```
SAPManage(action="probe")       → discover system capabilities
SAPManage(action="features")    → get cached results (no SAP call)
SAPManage(action="cache_stats") → check request-driven cache state
SAPManage(action="create_package", name="ZRAP_TRAVEL", description="RAP Travel Demo")
SAPManage(action="create_package", name="ZRAP_TRAVEL", description="RAP Travel Demo", superPackage="ZRAP", softwareComponent="HOME", transportLayer="HOME", packageType="development", transport="K900123")
SAPManage(action="delete_package", name="ZRAP_TRAVEL")
SAPManage(action="change_package", objectName="ZCL_MY_CLASS", objectType="CLAS/OC", oldPackage="$TMP", newPackage="Z_PRODUCTION", transport="K900123")
SAPManage(action="set_api_state", name="ZCL_MY_CLASS", objectType="CLAS", contract="C1", apiState="RELEASED")
SAPManage(action="flp_list_catalogs")
SAPManage(action="flp_list_groups")
SAPManage(action="flp_list_tiles", catalogId="ZARC1_SALES")
SAPManage(action="flp_create_catalog", domainId="ZARC1_SALES", title="Sales Catalog")
SAPManage(action="flp_create_group", groupId="ZARC1_SALES_GRP", title="Sales Group")
SAPManage(action="flp_create_tile", catalogId="ZARC1_SALES", tile={"id":"tile_sales","title":"Sales","semanticObject":"SalesOrder","semanticAction":"display"})
SAPManage(action="flp_add_tile_to_group", groupId="ZARC1_SALES_GRP", catalogId="ZARC1_SALES", tileInstanceId="00O2TO3741QLWH4GV74AHMWQE")
```

**注意：** `probe`、`features` 和 `cache_stats` 动作是读操作，无需 `--allow-writes` 即可工作，在 HTTP 认证模式下仅需要 `read` scope。会修改数据的 SAPManage 动作需要 `write` scope 和可写的安全配置。
