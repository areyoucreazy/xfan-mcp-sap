### 复用相同 SID 和 client 的系统

独立安装的 SAP 系统可能具有相同的真实 SID 和 client。例如，S/4HANA 2023 试用系统和 ABAP Platform 2025 试用系统可能都是 `A4H/001`。请至少为其中一个系统指定一个不同的公共别名，同时保持两个 SAP 身份真实无误。本示例保留现有的 2023 目标，仅为 2025 增加别名：

```properties
# 2023 destination
sap-sysid=A4H
sap-client=001
Description=S/4HANA 2023 test system (A4H client 001)
arc1.enabled=true
```

```properties
# 2025 destination
sap-sysid=A4H
sap-client=001
Description=ABAP Platform 2025 test system (A4H client 001)
arc1.enabled=true
arc1.target_alias=A4H-2025
```

这样就变成了 `A4H/001` 和 `A4H-2025/001`。当没有必须保持稳定的现有路由时，你也可以把两个系统都别名为 `A4H-2023` 和 `A4H-2025`。别名是一个选择标签，本身既不是 ACL，也不表示 SAP 拥有不同的 SID。当启用目标授权时，授权记录引用的是公共别名/client ID，因此更改别名也需要重新审查 IAM 授权。更改别名需要重启 ARC-1 并让客户端重新连接；此后旧的固定 URL 会返回与任何未知目标相同的已认证 404。

<a id="4-opt-individual-targets-into-data-or-sql"></a>

### 可选的数据预览与 SQL 权限

数据预览和自由格式 SQL 可能暴露业务数据。仅在获得批准、且符合你的 SAP 协议与内部数据保护规则后才启用它们。首先提升实例上限：

```yaml
modules:
  - name: arc1-mcp-server
    properties:
      SAP_ALLOW_DATA_PREVIEW: "true"
      SAP_ALLOW_FREE_SQL: "true"
```

先应用应用层上限：把所需的 `SAP_ALLOW_*` 属性添加到同一个 `mta-overrides.mtaext`，然后按照
[BTP 变更流程](btp-administration.md#change-and-restart-matrix)校验并部署该扩展。保持所选的授权模式不变；对 Basic 而言，还要保持非滚动约束。

此应用环境变更需要部署；仅重启 destination 无法启用该上限。部署成功后，再添加下面的目标属性并重启 ARC-1，使 destination 快照包含这些属性。

然后只对需要该能力的目标进行开启：

```properties
Name=ARC1_BWQ_200_PP
Type=HTTP
URL=http://bwq-abap.internal:50001
ProxyType=OnPremise
Authentication=PrincipalPropagation
sap-sysid=BWQ
sap-client=200
Description=BW quality analytics client 200
arc1.enabled=true
arc1.allow_data_preview=true
arc1.allow_free_sql=true
```

数据/SQL 开关彼此独立。缺失的属性即视为 false。基础的 `arc1.*` 键为：

- `arc1.enabled`
- `arc1.allow_data_preview`
- `arc1.allow_free_sql`
- `arc1.target_alias`（可选的公共路由标识；不是能力开关）

按目标过滤的部署还支持 `arc1.allow_writes`、`arc1.allowed_packages` 和 `arc1.allowed_transports`，详见[固定 PP 写入约定](multi-target-writes.md)。在标准模式下，这些属性会隔离该 destination。Transport/Git 的启用属性以及未知的 `arc1.*` 属性一律失败关闭。不存在 `arc1.config_version` 属性。

每次敏感调用都必须通过所有层级：

```text
effective capability = multi-target v1 ceiling
                     ∩ ARC-1 application ceiling
                     ∩ selected destination opt-in
                     ∩ XSUAA user scope
                     ∩ selected SAP identity authorization
```

实例上限为 `true` 只会让某项能力变得「可用」，并不意味着对所有目标都启用。在 `/multi/mcp` 上，某个工具可能因为有一个目标允许它而被列出，但每次调用都会重新检查所选目标，并可能返回 `TARGET_POLICY_DENIED`。

### 谨慎克隆已审查的 destination

BTP Cockpit 可以以 JSON、YAML 或 Properties 格式导出和导入 destination。这对于复制一份已审查的模板很有用，但 destination 导出内容可能包含连接或认证材料。绝不要提交、附带、粘贴或截取未脱敏的导出内容。克隆时请逐一审查 `Name`、`URL`、SID、client、description、认证/Cloud Connector 设置，以及两个 ARC-1 策略开关，然后再导入。

<a id="5-assign-the-existing-xsuaa-role-collections"></a>
<a id="authentication-and-visibility"></a>

## XSUAA 角色与目标可见性

标准访问（`standard`，默认值）使用现有的全局角色集合；不要求每个目标对应一个角色。

| 角色集合 | 对多目标路由的影响 |
|---|---|
| `ARC-1 Viewer (<space>)` | 允许无变更的读取和诊断；仅当激活的目标多于一个时才会列出紧凑的 `SAPTargets`，并标明每个目标是 `per-user` 还是 `shared`。 |
| `ARC-1 Data Viewer (<space>)` | 在 Viewer 权限基础上，增加由 destination/实例启用的数据预览操作。 |
| `ARC-1 Viewer + SQL (<space>)` | 在 Viewer/数据权限基础上，增加由 destination/实例启用的 `SAPQuery`。 |
| `ARC-1 Admin (<space>)` | 扩展的 `SAPTargets` 诊断；多目标路由上仍然没有变更操作。 |

开发者角色集合包含读取 scope，但无法解锁多目标变更。角色分配不会创建 SAP 用户或 Principal Propagation 映射。对 Basic 目标而言，它也不会改变 destination 的共享技术用户。`SAPTargets` 列出的是已配置的目标，而不是已验证的 SAP 访问权限；只有当实际发起 SAP 调用时，ARC-1 才会知晓这一点。在标准访问模式下，该目录不会按用户的目标授权记录过滤。

### 可选的目标授权

如需按用户过滤目标，请遵循[限制对系统和 client 的访问](multi-target-authorization.md)。该文档涵盖此功能的就绪状态、静态角色的配置顺序、完整示例和验收检查。它对拥有不同团队访问权限的大型环境尤其有用；它过滤的是 IAM 分配的目标，而不是去发现 SAP 账户。静态角色不需要新的 IAS 配置。现有部署保持标准访问（`standard`），除非运维人员明确选择启用。在仍有可达应用使用标准访问时，不要分配受限用户。

### 首次登录时的 OAuth scopes

聚合路由仅公布无变更的 `read`、`data`、`sql` 和 `admin` scopes。固定路由只有在全局写入开关和按目标过滤模式都启用时才会增加 `write`。它们不会强制要求初始授权为只读。因此，像 VS Code 和 Cursor 这类通用 MCP 客户端会请求公布的 scope 集合，而 XSUAA 只签发登录用户角色集合所允许的子集。随后 ARC-1 会从该 token 中裁剪工具和操作：

```text
Viewer             -> read
Data Viewer        -> read, data
Viewer + SQL       -> read, data, sql
Admin              -> read, data, sql, admin
```

有效的 token 必须包含 `read`，ARC-1 才能解析固定路由或暴露聚合传输。角色变更需要退出登录并重新连接，因为现有的 refresh grant 无法添加最初未授予的 scope。

!!! note "写入需要固定连接"

    按照[写入固定 SAP 目标](multi-target-writes.md)中的说明了解 destination 限制、精确的写入授权以及全新读写登录。聚合连接绝不会公布或执行写入。多目标路由上不会公布 Transport/Git 管理 scopes。

!!! danger "并行的单目标 `/mcp`"

    此拓扑仅在使用标准访问（`standard`）时受支持；强制模式会在启动时拒绝它。`MCPAdmin` 隐含所有 ARC-1 scope。标准模式下的多目标路由仍然无变更，但同一个 token 可能允许在启用了写入的单目标 `/mcp` 上执行写入、transport 或 Git 操作。
    只把 Admin 授予受信任的运维人员；当可写的单目标端点必须与多目标共存时，优先使用独立的 ARC-1 应用。

其他授权层级请参见[授权与角色](authorization.md)和
[Principal Propagation 配置](principal-propagation-setup.md)。

<a id="6-restart-after-destination-changes"></a>
<a id="7-verify-the-deployment"></a>
<a id="health"></a>
<a id="startup-and-destination-changes"></a>

## 重启与验证行为

ARC-1 在进程启动时加载一份不可变的 destination 快照。

| 变更 | 必需操作 |
|---|---|
| 创建、禁用或删除 destination | `cf restart <arc1-app-name>` |
| 更改 SID/client、description、连接、认证或 `arc1.*` 策略 | `cf restart <arc1-app-name>` |
| 仅轮换 Basic 的 `User`/`Password` | 无需重启。下一次请求会加载新的 generation。若需零停机，请原子地切换到第二个已审查的技术用户，并在安全读取成功之后再撤销旧用户。同一用户的密码变更可能存在短暂的一致性/停机窗口，因为 SAP 通常无法同时保持两个密码有效。 |
| 修复 PP SAP 用户、CERTRULE、PP 映射或 PP SAP 授权 | 无需重启；立即重试。PP 失败不会被缓存。 |
| 修复共享 Basic 用户的金丝雀 ADT 授权 | 重启 ARC-1、等待 15 分钟让临时封禁过期，或在重试前轮换为已审查的凭据。若该变更影响到已缓存的功能证据，则需重启或轮换；仅等待不会刷新该缓存。 |
| 更改 XSUAA 角色 | 重新登录/重新连接以获取新的 token。 |
| 通过 MTA/CF 环境更改 ARC-1 应用上限 | 应用该环境/部署变更，并按需重启或重新 stage。 |

完整的常见生命周期——包括角色变更、DCR 密钥轮换、代码升级、扩缩容和回滚——见 [BTP 管理](btp-administration.md#change-and-restart-matrix)。

在请求时，ARC-1 会绕过 SDK 缓存再次解析所选 destination。如果其安全配置与启动时的快照不再一致，该调用将返回 `TARGET_CONFIG_CHANGED`，直至重启。Basic 的 `User` 和 `Password` 值被刻意排除在这个安全指纹之外，每次请求都会加载，这正是仅轮换凭据无需重启的原因。

`/health` 保持公开并返回 HTTP 200，以免 Cloud Foundry 对该应用反复崩溃重启。相关的多目标字段为：

```json
{
  "status": "ok",
  "components": {
    "multiTarget": { "status": "ready" }
  }
}
```

`ready` 表示快照有效，且激活目标数为零或各条目被单独隔离。
`error` 表示注册表发现或目录上限导致整个注册表
不可用。在该故障期间，`/multi/mcp` 仍可用于管理员的 `SAPTargets`。标准
固定路由返回 HTTP 503，其他聚合工具返回结构化的注册表错误。
强制模式会先检查调用方的授权记录：未授权的 ID 会保留通用的固定 HTTP 404 或
聚合 `TARGET_NOT_AVAILABLE`；已授权的 ID 会到达 HTTP 503 或 `MULTI_TARGET_REGISTRY_UNAVAILABLE`。
标准模式统计已启用的候选项；
强制模式则对所有 ARC 相关候选项和完整结果设限。参见
[目录上限](multi-target-administration.md#discovery-conflicts-and-the-256-target-ceiling)。

<a id="target-catalog-tool"></a>
<a id="admin-catalog"></a>

Reader 调用 `SAPTargets` 时只会收到已接受的 ID、description 和生效的身份模式：

```json
[
  { "target": "A4H/100", "description": "A4H development client 100", "identity": "per-user" },
  { "target": "NPL/001", "description": "Read-only NPL client 001", "identity": "shared" }
]
```

关于完整的管理员输出、标准访问的分页与强制模式下的不分页视图、原因代码、PP-only 多实例修订检查、Basic 被动健康检查
以及故障处理，
参见[多目标管理](multi-target-administration.md)。

<a id="8-connect-vs-code-or-github-copilot"></a>
<a id="client-examples"></a>
