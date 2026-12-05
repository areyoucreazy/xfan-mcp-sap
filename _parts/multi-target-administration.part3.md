### Basic 共享身份控制

BasicAuthentication 是兼容性选项，并非推荐的企业身份模型。
启用它会有意分离职责：部署负责人允许使用共享身份，
Destination 管理员控制凭据，XSUAA 控制哪些人可以调用 ARC-1，
而 SAP 只授权那个技术用户。

- 使用专用的通信/技术用户，并只授予已开放的读操作所需的最小 ADT 权限。
  绝不要使用 `SAP_ALL`。`S_ADT_RES` 允许的是 URI 前缀，而不是活动；
  即使是读性质的 POST 操作，也请单独追踪后端的授权检查。参见
  [SAP 授权指南](btp-destination-setup.md#startup-user-authorizations)。
- 不要仅仅因为该用户是技术用户，就给它分配面向整个开发者的、传输、激活或写入授权。
  多目标 v1 无法使用它们，而且它们会扩大凭据
  在 ARC-1 之外被滥用时的影响面。
- 优先按客户端和安全边界使用不同的技术用户。不要在互不相关的生产与非生产系统之间
  共享同一份凭据。
- 按照客户的策略在 SAP 中配置密码过期和账户锁定监控。
  对即将过期、用户被锁定、反复登录失败以及在已评审 ADT 路径之外的意外使用发出告警。
  ARC-1 审计记录会标识出人类 XSUAA 调用者；而 SAP 只记录
  共享的技术用户。
- 使用单独的 Cloud Connector 映射，主体类型为 None（API 中为 `NONE_RESTRICTED`），
  限制 ADT 路径，并使用到 SAP 的内部 HTTPS 连接。HTTP 内部跳转会暴露
  可复用的 Basic 密码；ARC-1 无法验证该映射协议。
- 确认 `/sap/bc/adt` 接受该技术用户的 HTTP Basic。ARC-1 会屏蔽 SAML 并拒绝
  2xx 的 HTML/SSO 登录页面；它无法让只支持 SSO 的 ICF 登录过程接受 Basic。
- 将 Destination 管理员的访问限制并审计为凭据管理员访问。
- 除非已获批准，否则请关闭数据/SQL；SAP 会把这些调用归属到技术用户。
- 保持恰好一个 CF 应用实例，并以非滚动方式部署。滚动/蓝绿替换
  即使期望数量为一，也可能临时产生第二个独立的闸门。Basic 目标
  会通过一个有界的进程本地闸门串行化请求时的 Destination 查找、
  凭据生成校验、金丝雀/功能处理以及分发。
- 为实现零停机轮换，请准备好第二个最小权限的技术用户，原子地同时
  更新 Destination 的 `User` 和 `Password`，通过固定路由和 aggregate
  路由执行安全读取，然后才撤销原用户。对于同一用户的密码变更，请接受可能出现的
  一致性/停机窗口：SAP 通常无法让两个密码同时有效。请通过
  成功的安全读取以及不存在共享认证异常来验证轮换；仅凭 aggregate 的健康计数
  并不能证明已使用新的凭据生成值。除非同时计划重启，否则不要在同一次轮换中
  更改其他 Destination 字段。

如果需要按用户归属的 SAP 身份、按目标区分的 SAP 授权或水平扩缩容，
请使用 Principal Propagation 或单独的 ARC-1 应用。

<a id="6-read-and-admin-saptargets-views"></a>

## `SAPTargets` 运维操作面

`SAPTargets` 是一个需要认证的 MCP 工具，仅在 `/multi/mcp` 上可用。不存在 `/targets`
HTTP 端点，也不存在公共目标清单。它会经过常规的作用域和 deny-action 检查、
请求 ID、审计事件，并在配置了 `ARC1_RATE_LIMIT` 时经过按用户的 MCP 限流器。

<a id="read-user"></a>

### 读取者视图

在标准访问下，只有当活动目标超过一个时，读取者才能看到该工具。不带参数调用时，它返回已接受的
公共 ID、描述和生效的 SAP 身份模式：

```json
[
  { "target": "A4H/100", "description": "A4H development client 100", "identity": "per-user" },
  { "target": "NPL/001", "description": "Read-only NPL client 001", "identity": "shared" }
]
```

可选的 `query` 是针对目标 ID 和描述的大小写不敏感过滤器。读取者结果
不会暴露 Destination 名称、URL、策略、被拒绝的条目、凭据或运行时
认证健康状态。`per-user` 表示 Principal Propagation；`shared` 表示每位调用者都使用该
Destination 的技术 SAP 用户。列出的目标表示已配置；这并不能证明当前
用户能够访问 SAP。

### 管理员用户

在零个、一个或多个活动目标以及注册表失效期间，管理员都能看到 `SAPTargets`。他们的
响应会包装公共目标列表，并添加经过密钥投影的注册表状态。

在标准访问下，不带 `query` 时，诊断信息包含有上限的一页非活动 ARC 相关 Destination 及其
排除原因。使用 `query` 时，诊断还会包含匹配的活动目标，并且可以
匹配目标 ID、活动目标描述、Destination 名称、状态、代码或安全消息。

`admin.sharedAuthentication` 包含 `not_checked`、`checking`、`healthy`、
`configuration_invalid`、`authentication_failed`、`authorization_failed` 和
`temporarily_unavailable` 的被动计数。在标准访问下，`exceptions` 中最多返回 8 行非正常目标，并带有
显式的总数/已返回/截断元数据；当该列表被截断时，请把 `query` 收窄到目标 ID。
读取 `SAPTargets` 从不执行 Destination 查找、SAP 登录、金丝雀或功能
探测；这只是实际请求期间最后观测到的进程本地状态。

当活动目标使用了别名时，匹配的管理诊断会将其公共 `target`
与真实的 `sid` 和 `client` 关联起来，并将已校验的值报告为 `arcConfig.targetAlias`。
读取者仍然只收到 `target`、`description` 和 `identity`。

```json
{
  "targets": [
    {
      "target": "NPL/001",
      "description": "Read-only NPL client 001",
      "identity": "shared"
    }
  ],
  "admin": {
    "state": "degraded",
    "source": "btp-subaccount",
    "loadedAt": "<timestamp>",
    "revision": "<sha256-hex>",
    "counts": {
      "scanned": 2,
      "unrelated": 0,
      "arcAdjacent": 0,
      "arcRelated": 2,
      "enabled": 2,
      "active": 1,
      "disabled": 0,
      "ignored": 0,
      "quarantined": 1
    },
    "sharedAuthentication": {
      "targets": 1,
      "statusCounts": { "healthy": 1 }
    },
    "diagnosticMode": "exceptions",
    "diagnosticOffset": 0,
    "diagnosticTotal": 1,
    "diagnosticReturned": 1,
    "diagnosticsTruncated": false,
    "destinations": [
      {
        "destinationName": "ARC1_INVALID_PP",
        "status": "quarantined",
        "code": "INVALID_SYSID",
        "message": "sap-sysid must match three uppercase alphanumeric characters and start with a letter.",
        "type": "HTTP",
        "proxyType": "OnPremise",
        "client": "100",
        "hasCloudConnectorLocationId": false,
        "arcConfig": { "enabled": true },
        "warnings": []
      }
    ]
  }
}
```

上述标准访问诊断信息按 50 行排序并分页。当存在 `diagnosticNextOffset` 时，请用相同的 `query` 并将 `offset` 设为该值再次
调用该工具。`offset` 仅限管理员使用，接受 0 到 1,000,000 之间的整数，
从而让每个匹配的 Destination 都可被访问，而不会产生一个无界的
结果。`query` 是可选的，长度上限为 160 个字符；多余参数会被拒绝。原始查询
文本不会写入审计事件。

`arcAdjacent` 统计那些包含 `sap-sysid` 或 `sap-client` 但没有
`arc1.*` 标记的子账号 Destination。它们的名字不会被返回。该计数有助于发现可能缺失的
`arc1.enabled=true`，同时不暴露无关的清单内容。

管理员输出绝不包含：

- Destination URL 或原始的 Destination Service 对象；
- 用户、密码、客户端密钥、令牌、SAML 断言或 Authorization 头部；
- Destination 查询/头部属性或证书；
- 原始的 Cloud Connector location ID；或
- 按用户的 SAP/PP 失败或推断出的可用性。

`hasCloudConnectorLocationId` 只是布尔值，修订号来自安全的规范化
配置。管理员响应仍属运维敏感信息：它会向 MCP 客户端/模型暴露内部 Destination
名称、拓扑标签、规范化策略和失败原因。请仅
在受信任的运维会话中使用，并在粘贴到 issue、pull request、聊天或
支持工单之前进行脱敏。

### 强制模式下的目录差异

只有显式启用的目标授权会改变这一契约；标准访问的分页和工具可见性保持不变。

**显示兼容性说明（两种模式均适用）：** Destination 标签在显示前会移除 Unicode 控制/格式
字符。普通标签不会变化。因此，一个此前可接受但包含
不可见格式字符的标签，在升级后其规范化描述、目标指纹
和已发布的 `registry.revision` 都可能发生变化。这是有意的显示层加固，而不是 IAM
授权或路由策略变更；修订号字符串是快照标识符，不是稳定的目标 ID。

| 受众 | 强制模式下的 `SAPTargets` |
|---|---|
| 读取者 | 仅当 aggregate 路由上已授权的活动目标超过一个时才可用。只返回这些目标的 ID、描述和身份标签。没有隐藏计数或被拒绝的清单。 |
| 管理员 | 在零个/一个/多个授权下均可用。返回所有活动目标并带 `granted` 布尔值，另有全部安全的活动/非活动诊断信息，以及 `admin.authorization` 摘要（`mode`、`grantMode`、`status`，以及适用时的精确授权计数）。不含原始授权列表。 |

在已授权的活动目标为零时，读取者会收到 `tools: []` 以及一条针对调用方的无目标
说明。在为一个时，SAP 工具模式中包含那一个精确目标，每次调用仍需指定，
但没有 `SAPTargets`。直接调用未列出的目录会返回 `UNKNOWN_TOOL`；它无法揭示
其他用户是否有更多目标。现有的 deny-actions 同样适用，包括对 Admin。

只接受可选的 `query`（最多 160 个字符）；`offset` 和其他参数会被
拒绝。在没有查询时，Admin 会获得完整的有上限清单，而不是一页异常项。
查询只过滤显示的行，不影响注册表总数或 aggregate 的 Basic 健康计数。每个匹配的
Basic 异常都会包含在内，不受标准访问的八行上限限制。相同的被动/无探测规则同样适用。

[候选者总数与序列化结果上限](#discovery-conflicts-and-the-256-target-ceiling)
使完整性成为可能。超大的快照是不可用，而不是部分活动。
当发现在上限处停止时，`countsComplete:false` 和 `arcRelatedAtLeast` 会明确标记
计数不完整；普通计数会被省略，而不是被编造出来。无效的诊断字段
会在显示前被清理/省略，而不会让无效的 Destination 变成有效。

<a id="7-understand-status-and-reason-codes"></a>

## 状态、警告与失败代码

| 代码 | 状态 / 运维操作 |
|---|---|
| `ACTIVE` | 目标已被路由。`limitedByInstance` 仍可能表明所请求的数据/SQL 被收窄了。 |
| `MISSING_DESCRIPTION` | 活动目标上的非致命警告；请添加有用且客观的标签。 |
| `ARC1_ENABLED_MISSING` | ARC 相关 Destination 没有标记；如果确实需要，请添加 `arc1.enabled=true`。 |
| `ARC1_DISABLED` | 目标被显式禁用；如果它应当处于活动状态，请设为 true 并重启。 |
| `ARC1_ENABLED_INVALID` | 请使用布尔值 `true` 或 `false`。 |
| `MISSING_NAME` / `INVALID_NAME` | 请添加或修正 Destination 名称。 |
| `MISSING_URL` / `INVALID_URL` | 请添加有效的 HTTP/HTTPS URL。 |
| `MISSING_SYSID` / `INVALID_SYSID` | 请按精确的三字符格式添加/修正 `sap-sysid`。 |
| `INVALID_TARGET_ALIAS` | 请移除别名，或使用 3–32 位大写字母/数字（可含内部连字符），以大写字母开头且不带客户端后缀。 |
| `MISSING_CLIENT` / `INVALID_CLIENT` | 请添加/修正三位的 `sap-client`。 |
| `UNSUPPORTED_TYPE` | 请使用 HTTP 类型的 Destination。 |
| `UNSUPPORTED_PROXY` | V1 要求 `OnPremise`。 |
| `UNSUPPORTED_AUTH` | 请使用 `PrincipalPropagation`，或显式允许的 `BasicAuthentication`。 |
| `BASIC_AUTH_DISABLED` | 由于 `ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH` 为 false/未设置，该 Basic Destination 被隔离。只有在接受共享身份边界之后才启用它。 |
| `BASIC_PREEMPTIVE_DISABLED` | 请移除 `Preemptive=false` 或将其设为 `true`，然后重启。 |
| `INVALID_LANGUAGE` | 请移除或更正 `sap-language`。 |
| `UNKNOWN_ARC1_PROPERTY` | 请移除或更正不受支持的 ARC-1 属性。 |
| `INVALID_POLICY` | 请将数据/SQL 属性设为 `true` 或 `false`。 |
| `UNSUPPORTED_V1_WRITE_CONFIG` | 写入属性需要目标过滤模式；不支持传输/Git 启用属性。请遵循[写入配置](multi-target-writes.md)。 |
| `DUPLICATE_TARGET` | 请为每个已启用的 Destination 指定唯一的公共目标 ID。共享真实 SID/客户端的系统需要在其中一个或两个 Destination 上设置别名；每个重复的声明方都会被隔离。 |
| `DUPLICATE_BASIC_CONNECTION` | 对每个物理 URL/客户端/Cloud Connector location，请保持恰好一个已启用的 Basic Destination。别名无法复制共享的 Basic 后端；为保留锁定保护，每个声明方都会被隔离。 |
| `DUPLICATE_DESTINATION_NAME` | 请移除重复的输入；每个已启用的声明方都会被隔离，所有声明方都保持不可路由。 |
| `SHADOWED_BY_INSTANCE` | 请移除/重命名同名的实例 Destination 或子账号候选者。 |
| `TARGET_LIMIT_EXCEEDED` | 请把已启用候选者（标准访问）或全部 ARC 相关候选者（强制模式）减少到 256 个或更少并重启；超出上限时它们都不处于活动状态。 |
| `CATALOG_SIZE_LIMIT_EXCEEDED` | 仅强制模式：完整的安全目录无法放入 512 KiB。请减少/评审清单并重启；不接受部分结果或部分快照。 |
| `REGISTRY_DISCOVERY_ERROR` | 请检查 Destination 绑定/令牌/网络的健康状态，然后重启。 |

`LIMITED_BY_INSTANCE` 不是原因代码。活动条目会保持 `code: "ACTIVE"`，并在其
请求的策略超过实例上限时设置 `limitedByInstance: true`。

<a id="8-troubleshoot-user-access"></a>
