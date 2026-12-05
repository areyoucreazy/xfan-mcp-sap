## 进程与注册表生命周期

<a id="1-prepare-the-arc-1-application"></a>

### 启动契约

当 `ARC1_MULTI_TARGET_ENDPOINTS=true` 时，启动校验要求：

- `SAP_TRANSPORT=http-streamable` 且 `SAP_XSUAA_AUTH=true`；
- 使用 BTP CF 的 XSUAA、Destination 和 Connectivity 绑定，而不是服务密钥；
- `ARC1_CACHE=none`、`ARC1_TOOL_MODE=standard` 且 `ARC1_UI=off`；
- 不使用插件、共享 cookie 来源或 `SAP_PP_ALLOW_SHARED_COOKIES` 变通开关；以及
- 不使用直接的 `SAP_URL`、`SAP_USER` 或 `SAP_PASSWORD` 连接。

PrincipalPropagation 运行时始终强制使用严格的按用户 PP。BasicAuthentication 运行时仅在
`ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH=true` 时才被接受；该标志默认为 false，且
Basic 绝不会成为 PP 的回退方案。`SAP_PP_ENABLED` 和 `SAP_PP_STRICT` 仅控制可选的
单目标 `/mcp` 运行时；它们不会改变已发现目标的身份模式。

启用 Basic 多目标时，请保持恰好一个 CF 应用实例。其凭据生成
防护和被动认证健康状态都是进程本地的。仅支持 PP 的多目标部署保留
现有的扩缩容行为。

进程可以在零目标的情况下启动。这支持"先部署，再创建 Destination，最后
重启"的顺序。

### 可选的单目标 `/mcp`

这种混合拓扑要求使用**标准访问（`standard`）**。强制模式会在启动时的 Destination 查找或 SAP 探测之前
就拒绝独立的单目标连接
设置。当同时需要单目标访问时，请使用一个单独的应用和经过评审授权分配的 XSUAA
身份。也请评审共用当前 XSUAA 身份的其他
应用；该进程无法限制它们的端点。

显式配置的 `SAP_BTP_DESTINATION` 和可选的 `SAP_BTP_PP_DESTINATION` 可以在裸 `/mcp` 上保留一个
单目标。已发现的目标永远不会被分配到那里，也不会继承单目标的
Destination 名称或策略。

单目标端点保留其常规配置，包括可能的写入/包行为；
标准模式下发现的路由以及所有 aggregate/Basic 路由仍保持不可变更。进程级的多目标启动
约束——缓存关闭、标准工具、UI/插件/cookie/直接凭据关闭——同样会影响
单目标运行时。

!!! danger "在并置部署中使用最小权限"

    `MCPAdmin` 隐含所有 ARC-1 作用域。该令牌无法通过多目标路由写入，但它
    可能通过启用了写入的单目标 `/mcp` 进行写入、发布传输或操作 Git。不要仅为了常规的目标发现就
    授予 Admin。如果运维人员需要诊断能力，而普通用户需要可写的单目标端点，请优先使用单独的应用。

如果一个按用户/PP 的单目标 Destination 同时也被发现为公共目标路由，那么两个
端点都会保持可用，并且可能具有不同的实际策略。ARC-1 会记录警告，因为
这种重复通常并非有意为之。在 v1 中，共享 Basic 的 SAP 连接不能同时通过裸 `/mcp` 和多目标路由暴露；
ARC-1 会在启动时拒绝该配置。

在启用多目标模式期间，Copilot Studio 发往 `/authorize` 的 JSON-RPC 兼容流量始终使用不可变更的
aggregate 服务器。它不会选择并置的 `/mcp`，
即使该单目标端点已配置且可写。只有在单目标能力面是有意为之时，
才让客户端直连 `/mcp`。

### 发现、冲突与 256 个目标的上限

ARC-1 在启动时读取一份不可变的 BTP **子账号** Destination 快照。它也会读取
服务实例的 Destination 名称，但仅用于检测同名遮蔽；实例 Destination 不会
成为目标。

CF space 并非 Destination 清单的硬边界。如果两个 ARC-1 群体不得共享
子账号 Destination 可见性，请将它们隔离在不同的子账号或其他有意设置的
平台边界中。同名的实例 Destination 会被隔离，而不会通过常规 Destination Service 查找优先级
覆盖子账号目标。

只有包含 `arc1.*` 属性的 Destination 才会进入 ARC-1 的详细校验。只有当 `arc1.enabled=true`
且所有连接/身份字段都通过校验时，Destination 才处于活动状态。

冲突处理是确定性的，并且失败关闭：

- 同名 Destination 会被隔离所有已启用的声明方；已禁用或缺少标记的条目保持非活动状态；
- 多个已启用的 Destination 声明同一个公共目标 ID 时，隔离所有声明方；
- 被同名实例 Destination 遮蔽的子账号候选者会被排除；以及
- 在标准访问下，超过 256 个已启用候选者会导致一个都不启用——ARC-1 绝不会选择"前 256 个"。

无效但已启用的 Destination 也计入该标准访问上限。使用 `xsuaa-attribute` 时，上限是
**256 个 ARC 相关候选者总数**，包括已禁用、无效和缺少标记的条目；
大小写不敏感的 `arc1.*` 属性检测可防止通过错误的大小写拼写规避计数。
无关的 Destination 不计入。超出上限会使整个注册表不可用，且不会
产生部分可路由的快照。Destination 的顺序永远不会决定胜者。

强制模式还将**完整序列化后的 MCP ToolResult 限制为 512 KiB**，其中包括
转义后的文本包装层。放不下的启动目录会导致注册表不可用；输出
绝不静默截断。这些是安全上限，并不承诺一个含 256 项授权的企业级 JWT
能适配每个代理或 MCP 客户端。请从 50/100 个精确授权开始估算规模，并在扩大前测量实际的令牌/头部
和目录大小；线上规模验收仍在进行中。

当不同的系统复用真实的 SID/客户端时，请至少为其中一个设置 `arc1.target_alias`，使其
公共 ID 不同——例如保留 `A4H/001` 并新增 `A4H-2025/001`。你也可以为两者都设置别名以求对称。
两个描述文件都保留真实的 `sid: "A4H"` 和 `client: "001"`。重复检测使用
公共 ID。别名是模型可见的路由元数据，而不是授权边界；请优先使用
以真实 SID 开头且描述客观的别名。

<a id="3-restart-to-load-changes"></a>

### 重启、漂移检测、轮换与 CF 实例

创建、编辑、禁用或删除 Destination 不会改变运行中的快照。请使用
常规重启，使每个 CF 应用实例都加载新配置：

```bash
cf restart <arc1-app-name>
```

仅涉及 Destination 的变更不需要新的 MTAR 或 `cf deploy`。

在每次 SAP 调用之前，ARC-1 会在不使用 Destination 缓存的情况下解析所选 Destination，
并要求 Destination Service 的响应标识出子账号归属方。实例级的归属方
即使其安全配置匹配也会被拒绝。随后 ARC-1 会将安全连接、
公共别名和策略指纹与启动快照进行比较。不匹配会返回
`TARGET_CONFIG_CHANGED` 直到重启。PP 还会在每次调用时通过
Connectivity 服务校验当前用户 JWT。PP 或按用户 SAP 访问失败不会被缓存，因此映射和
授权修复可以立即重试。已确认的后端能力按目标保留，即使其他功能探测被拒绝。
完全无定论的探测会在后续调用中重试。
网关故障阻塞版本检测时，探测仍保持可重试状态，即使发现本身
可以正常工作。其他部分探测可能会以未知的功能或元数据结束。已发现目标的
功能探测不会等待在调用内重放 503；429 和数据库会话恢复保持原样。
已完成的部分探测不会自动重新检查未知能力；请重启以刷新它们。
被 SAP 禁用的源码搜索（`SADT_REST 020` 或 `SRIS_SEARCH 006`）会返回对象搜索指引，
而不会重复失败的搜索。在 Basis 启用它之后，请重启 ARC-1 以刷新目标的能力。
多目标端点不暴露 `SAPManage probe`。

Basic 的 `User`/`Password` 值被有意排除在该指纹之外。ARC-1 在进程级的按目标闸门内加载它们，
只存储带键的生成摘要，并对新的生成值使用一次后端
认证尝试。被拒绝的生成值会保持阻塞，以保护
SAP 账户；更改 Destination 凭据可以在不重启的情况下放行新的生成值。为了
实现零停机，请原子地切换到第二个经过评审的技术用户，并且仅在安全读取成功后才撤销原用户。
同一用户的密码变更可能存在短暂的停机窗口。

对于仅支持 PP 的扩缩容部署，请验证每个 CF 实例通过 admin `SAPTargets` 报告相同的注册表修订号。
要把一个已认证的 aggregate MCP 请求路由到某个实例，请使用
`X-CF-APP-INSTANCE: <app-guid>:<index>` 并比较修订号。请勿扩缩容启用了 Basic 的 v1 应用。

### 健康状态

`/health` 有意保持 HTTP 200，以避免 CF 崩溃循环。

| 健康组件 | 含义 |
|---|---|
| `multiTarget.status="ready"` | 注册表快照可用。零个活动目标和被单独隔离的 Destination 仍然是有效快照。 |
| `multiTarget.status="error"` | 发现失败，或按模式划分的候选者/结果大小上限使整个注册表失效。 |

在注册表整体失效期间，`/multi/mcp` 保持可达，以便管理员调用 `SAPTargets`。
在标准访问下，固定路由返回 HTTP 503，其他 aggregate 工具调用返回结构化的
注册表错误。强制模式会先检查调用方的目标授权：未授权的 ID 仍会返回
通用的固定路由 HTTP 404 或 aggregate 的 `TARGET_NOT_AVAILABLE`；只有已授权的 ID 才会到达固定路由的
503 或 aggregate 的 `MULTI_TARGET_REGISTRY_UNAVAILABLE` 结果。
管理目录比 `/health` 更细致地区分 `ready`、`degraded` 和 `error` 三种配置状态。

<a id="enabling-data-preview-or-sql"></a>
<a id="2-create-one-destination-per-systemclient"></a>
<a id="data-preview-and-sql-example"></a>
<a id="clone-destinations-safely"></a>

## Destination 策略操作

完整的字段表以及 minimal/SQL 示例见
[Destination 配置](multi-target-setup.md#destination-configuration)。运维规则如下：

- v1 中唯一受支持的键为 `arc1.enabled`、`arc1.allow_data_preview`、
  `arc1.allow_free_sql` 和可选的 `arc1.target_alias`；
- `arc1.target_alias` 只改变公共目标/固定路由；真实的 `sap-sysid` 和 `sap-client`
  仍是 SAP 的必需项，并在诊断中对管理员可见；
- 省略的数据/SQL 取值为 false，这两个开关相互独立；
- 未知的 `arc1.*` 键以及任何 write/package/transport/Git 键都会隔离该已启用的 Destination；
- `limitedByInstance: true` 表示某目标请求的数据或 SQL 超过了当前实例上限；
  源码读取仍保持活动状态；
- 更改任何目标字段或策略都需要重启，Basic 的 `User`/`Password` 轮换除外；以及
- v1 中没有 `arc1.config_version`，也没有全量写入的 Destination 配置文件。

描述信息会返回给用户和模型。请将它们视为不可信标签：其中不应包含提示、
指令、凭据、密钥、携带令牌的链接或敏感备注。

Destination 导出可能包含连接或认证材料。绝不要提交、附加、粘贴
或截取未脱敏的导出内容。如果必须共享示例，请移除 URL、位置 ID、
凭据、令牌、证书以及任何非必要的拓扑细节。
