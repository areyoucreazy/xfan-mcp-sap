# 多目标管理

!!! note "默认关闭，共享应用"

    Aggregate 和 Basic 路由保持不可变更（mutation-free）。[受限范围的固定 PP 写入](multi-target-writes.md)
    需要单独的 Destination 和精确的用户授权。一个应用仍然是一个共享进程。

本页是运维人员的安全边界、注册表行为、诊断、容量与事件处理参考。部署请遵循
[BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)，Destination/端点参考请见[多系统配置](multi-target-setup.md)。
对于受限用户，请在分配角色之前先选择[目标访问配置](multi-target-authorization.md)。
BTP 通用配置归属、XSUAA 集合生命周期、DCR 密钥、升级、扩缩容、
回滚、日志以及
客户交接等内容见 [BTP 管理](btp-administration.md)。

本页区分**标准访问**（配置值 `standard`）与**目标过滤访问**
（`xsuaa-attribute`，也称为强制模式）。标准访问是受支持的，并非已废弃：
当所有读取者都可以看到/尝试共享清单时，请选择它。过滤是可选功能，使用的是 IAM
授权，而不是扫描 SAP 账户。参见[何时使用](multi-target-authorization.md#何时使用)。
在规划启用之前，请检查[可用性与就绪状态](multi-target-authorization.md#可用性与就绪状态)。

<a id="administration-model"></a>
<a id="4-configure-xsuaa-roles"></a>
<a id="5-choose-an-endpoint-style"></a>
<a id="vs-codegithub-copilot-pinned-target"></a>
<a id="vs-codegithub-copilot-aggregate-target"></a>

## 运维模型

职责有意地分散给不同的管理员：

| 归属方 | 控制内容 | 安全影响 |
|---|---|---|
| ARC-1 部署负责人 | ARC-1 应用环境，通常通过 MTA 部署 | 启用该模式并设置数据与 SQL 的应用级上限。 |
| BTP Destination 管理员 | 每个 SAP 连接对应一个子账号 Destination | 定义真实的 SID/客户端、可选的公共路由别名、连接、标签，以及更精细的数据/SQL 启用项。 |
| 身份管理员 | XSUAA 角色与集合 | 授予全局能力；在启用目标授权的情况下，还负责分配精确的目标群体或显式的全目标访问权。 |
| Cloud Connector 管理员 | 虚拟映射、主体模式、信任关系与暴露的路径 | 将选定的 Destination 安全地带到目标 SAP 后端。 |
| SAP/Basis 管理员 | PP 映射或共享技术用户，以及 SAP 授权 | 决定所选的按用户或共享 SAP 身份能否访问某个客户端和操作。 |

只有当所有适用层级都允许时，请求才会成功：

```text
multi-target v1 ceiling
∩ ARC-1 instance ceiling
∩ selected destination policy
∩ XSUAA user scope
∩ target grant (only when xsuaa-attribute enforcement is enabled)
∩ selected SAP identity authorization
```

任何层级都不能扩大前一层的作用。`MCPAdmin` 无法绕过 SAP 授权，也无法在没有精确写入授权
和全部已配置写入闸门的情况下授予固定写入。Aggregate 和 Basic 路由始终拒绝变更操作。PrincipalPropagation 目标为 `per-user`；显式启用的
BasicAuthentication 目标为 `shared`，对每个有作用域的
XSUAA 调用者使用同一个 SAP 技术用户。

### OAuth 授权行为

Aggregate 受保护资源元数据声明 `read`、`data`、`sql` 和 `admin`，并且
初始的 401 不会强制要求某个固定作用域。通用 MCP 客户端会请求这一组不可变更的作用域；
XSUAA 将其与已认证用户被分配的角色集合求交集，ARC-1 再根据得到的令牌筛选
工具/动作面。一个没有全局 read 的已验证令牌在解析路由成员资格之前仍会收到 403。

这使得在不支持可靠 MCP 作用域提升（step-up）的客户端中，角色变更会在登出/重新连接后才可见。
这也意味着受信任的 Admin 在首次登录时就会获得所有已分配的不可变更作用域。
请据此对待令牌，并使其生命周期保持较短。只有在全局写入和目标过滤模式都启用时，
固定目标的元数据才会额外声明 `write`。执行仍需要
[精确的写入授权、PP 与 Destination 限制](multi-target-writes.md)；传输/Git 管理
仍不可用。

固定路由可以减少误切换目标，但它本身并不是访问控制规则。在标准访问下，
拥有全局 read 的用户可以尝试每一条被接受的固定路由。强制模式则会先检查目标授权。
Aggregate 路由引入了一个额外的错误目标风险：
模型可能选择另一个已授权的系统并在那里读取数据或执行 SQL。除非已获批准，请关闭数据/SQL，
使用有区分度的事实性描述，并在该风险不可接受时隔离外观相似的系统。

### 何时使用独立实例更安全

在以下情况下，请使用一个 ARC-1 实例并为每个目标配置独立的 MCP 连接：

- 需要超出[受限范围的固定 PP 能力面](multi-target-writes.md)的写入类型/动作、传输管理或 Git 变更；
- 需要在不启用目标授权的情况下获得按目标划分的可见性，或同一用户在不同目标上拥有不同
  能力；
- 不同的 XSUAA 租户、子账号或身份提供商；
- 强制的性能、维护或故障隔离；
- 独立的生产与非生产安全边界；或
- 需要比"共享进程 + 按请求目标校验"更强的安全边界。

多目标 v1 减少了应用蔓延；它不会在一个进程内部创建独立的安全或容量
域。

### SQL 与客户端隔离

目标授权用于选择一个已授权的 Destination 和 SAP 登录客户端；它们**不是 SQL
行/客户端隔离策略**。在后端允许的情况下，自由式 ABAP SQL 可以覆盖隐式客户端处理
（`USING CLIENT` 或依赖版本的显式客户端语法），而且与客户端无关的
表没有按客户端分区。SAP 本身不建议在普通
业务应用中显式访问客户端；参见 [SAP 的客户端处理指南](https://help.sap.com/doc/abapdocu_816_index_htm/8.16/en-US/ABENCLIENT_HANDLING_GUIDL.html)。

如果客户要求每一行返回数据都必须属于所选客户端，请关闭自由式 SQL。
对于该要求，请使用经过单独评审、具备显式数据授权的后端服务；
不要把目标授权、PP 身份或关键字黑名单当作行隔离的证据。这一
限制早于目标授权就已存在。该功能并未引入 SQL 解析器/行安全引擎。

### 目标授权生命周期

#### 启用与回滚

要启用目标授权，请遵循[静态群体配置](multi-target-authorization.md)：
先准备好尚未分配的角色，启用并验证 `ARC1_MULTI_TARGET_AUTHORIZATION=xsuaa-attribute`，
然后再分配受限用户。目标角色包含全局 `read`，因此把它们分配给一个可达的
标准访问实例会暴露其所有目标。现有部署在该属性缺失时保持标准访问；
显式设置为 `standard` 效果相同。只有受信任的
部署运维人员可以更改此策略。请把选定值保存在受保护的 landscape
扩展中，而不只是临时的 `cf set-env` 覆盖。

| 变更 | 运维操作 |
|---|---|
| 分配/移除目标角色或集合 | 遵循[角色变更与撤销](#角色变更与撤销)：让用户重新登录应用，验证由此获得的访问权，然后重新加载 MCP 工具。仅刷新可能会保留已移除的授权。无需重启 Destination。 |
| 登录/目录仍显示旧访问权 | 使用[会话恢复流程](#角色变更与撤销)。**Refresh access** 链接仅出现在符合条件的 `invalid_scope` 页面上；使用过期目标授权成功登录时可能不会显示该链接。 |
| 重命名公共目标别名/客户端 ID | 协调 Destination 变更、精确的角色值、所有进程重启以及客户端重新登录。旧 ID 不会自动变成别名。 |
| 在同一公共 ID 下重新指向某个 Destination | 已有授权仍然匹配。在把那些授权路由到不同后端之前，必须取得 IAM/数据负责人的评审。 |
| 启用强制模式 | 部署经过评审的仅多目标扩展，在每个进程上验证实际生效的模式，并执行正向/反向用户验收测试。 |
| 禁用/回滚强制模式 | 取得安全负责人的批准，然后在归属的受保护 `.mtaext` 中显式设置 `ARC1_MULTI_TARGET_AUTHORIZATION: standard`，部署，并在每个服务进程上验证实际的 CF 环境和已记录的模式。这一安全降级会恢复更广泛的所有读取者访问；请核对该人群范围，绝不要把它当作自动的错误恢复手段。 |

真正未设置的运行时配置同样会选择 `standard`，但从 MTA
扩展中删除该行并不能可靠地取消已部署的 CF 值。请把显式的回滚值
保存在归属的扩展中；参见[配置持久性](configuration-precedence.md#btp-上的限制列表mtaext-是持久状态cf-set-env-不是)。

在任何降级之前，请评审整个读取者人群，包括通过
新目标角色获得 `read` 的用户。在每位剩余读取者都被批准访问所有
已配置目标之前，请保持路由关闭。仅移除集合并不会使已签发的令牌或过期的
刷新/SSO 会话失效。不要仅凭 IAM 分配差异或经过了一小时就重新开放；
请按照客户的撤销流程验证实际生效的访问权。优先在启用强制模式的前提下向前修复，
而不是靠扩大访问权来恢复服务。

#### 角色变更与撤销

1. 让 IAM 核实预期应用的分配情况与 IdP 来源，包括所有贡献目标/能力的集合。
   为试点变更取值时，请使用专门的测试群体。
2. 启动 MCP 客户端的**登出/重新认证**流程，而不只是重新连接或刷新令牌。
   刷新可能会签发一个带旧权限的新令牌。
3. 如果 ARC-1 展示了符合条件的 `invalid_scope` 失败页面，请使用 **Role assigned? Refresh access**，
   然后重新开始登录。如果登录成功但访问权仍是旧的，可能没有该链接：
   请尝试使用新的隐私浏览窗口，或向部署负责人索取该应用配置的
   XSUAA 登出链接。参见[会话恢复](xsuaa-setup.md#在已确认分配后刷新访问权限)。
   确认邮箱和 IdP 来源。直接打开 ARC-1 的 `/oauth/logged-out` 只会显示一个
   确认页面；它不会清除 XSUAA 会话。
4. 验证新会话实际允许/拒绝的调用以及按调用方汇总的授权情况，然后
   重新加载客户端的工具。不要仅凭新的令牌过期时间或登录表单就推断授权已更新。
   将旧令牌/刷新相关的观察与新认证会话的结果分开记录。

已签发的令牌会保留其旧授权直到过期；更改角色、登出或
重启 ARC-1 都不会撤销每一个未失效的令牌。实测还表明，刷新和复用的
SSO 会签发带有已移除授权的新令牌。**本功能不提供即时撤销。**
缺失/无效的授权会失败关闭，但过期的有效授权在相关访问结束前仍然有效。

随附的 `mta.yaml` 和 `xs-security.json` 设置了 `token-validity: 3600`（**1 小时**）和
`refresh-token-validity: 2592000`（**30 天**）。后者长于 SAP 文档记载的默认值
604800 秒（7 天）；参见 [XSUAA 描述文件配置](https://help.sap.com/docs/authorization-and-trust-management-service/authorization-and-trust-management/application-security-descriptor-configuration-syntax)。
这些是配置好的令牌有效期，**不是一小时或三十天的撤销保证**。IAM
和部署负责人必须评审他们实际生效的设置、刷新/SSO 行为以及可接受的
撤销窗口；缩短这些设置是一项需要单独评审的变更，而不是追溯性撤销。
在紧急遏制场景下，请使用安全负责人的事件处理流程（例如关闭 ARC-1
路由）。Basis 可以限制 PP 目标所映射的 SAP 用户/授权，但必须验证
其对活动 SAP 会话的影响；这不会移除 ARC-1 的清单授权，也不适用于共享的 Basic 用户。

说明、`tools/list` 和目录都是按调用方区分的。ARC-1 对强制模式下的 MCP 响应
（包括流式输出）发出 `Cache-Control: private,
no-store`。不要添加共享代理缓存；
MCP 客户端仍可能保留自己的工具目录，因此在身份或授权
变更后请重新连接/重新加载。服务端检查始终具有权威性，即使客户端尝试使用旧的或隐藏的目标。

Admin 在没有目标授权的情况下也能看到完整的安全清单，但**无法在未授权的目标上执行操作**。
可以为运维测试调用授予一个特定群体，或刻意分配单独的
All Targets 集合。功能权限适用于完整的授权并集；参见
[作用域/目标限制](authorization.md#可选的多目标授权)。

不要在支持工单中收集原始 JWT、完整的授权数组、IAS 组列表或凭据。
请记录生效的模式、应用/IdP 身份、请求 ID 以及安全的决策/状态计数。
CLI 平台登录并不能证明该应用的用户令牌拥有预期的授权。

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
[Destination 配置](multi-target-setup.md#destination-配置)。运维规则如下：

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

### Basic 共享身份控制

BasicAuthentication 是兼容性选项，并非推荐的企业身份模型。
启用它会有意分离职责：部署负责人允许使用共享身份，
Destination 管理员控制凭据，XSUAA 控制哪些人可以调用 ARC-1，
而 SAP 只授权那个技术用户。

- 使用专用的通信/技术用户，并只授予已开放的读操作所需的最小 ADT 权限。
  绝不要使用 `SAP_ALL`。`S_ADT_RES` 允许的是 URI 前缀，而不是活动；
  即使是读性质的 POST 操作，也请单独追踪后端的授权检查。参见
  [SAP 授权指南](btp-destination-setup.md#启动用户的授权)。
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

[候选者总数与序列化结果上限](#发现冲突与-256-个目标的上限)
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

## 用户访问失败与重试

ARC-1 会报告已证实的失败阶段，而不会暴露原始的 SAP 响应：

| 错误 | 含义与应对 |
|---|---|
| 通用的目标不可用/被拒绝 | 强制模式有意不区分未知 ID 和未授权 ID。请使用受信任的 Admin 会话和请求 ID 来诊断；绝不要通过探测其他 ID 作为变通手段。 |
| `TARGET_GRANT_MISSING` / `TARGET_GRANT_MALFORMED` / `TARGET_GRANT_LIMIT_EXCEEDED` | 安全的 Admin/审计决策：检查正确应用的角色来源/取值、缺失与 Unrestricted 属性的区别、精确的 ID 格式以及 256 个唯一授权的上限。IAM 修复后重新登录；不会回退到标准模式。 |
| `TARGET_NOT_GRANTED` | 仅供运维审计：用户的有效授权集合中不包含所请求的目标。调用方仍会收到通用的不可用/被拒绝响应；该代码并不能证明目标存在。请将这一 ARC-1 决策与下游的 PP/SAP 失败区分开。 |
| `BASIC_CREDENTIALS_MISSING` | 权威的请求时 Find 结果中没有可用的 `User`/`Password`。请修复 Destination 并重试，无需重启。 |
| `BASIC_CREDENTIALS_INVALID` | Basic 用户名中包含 `:` 或前后空白。请更正 Destination 并重试，无需重启。 |
| `DESTINATION_AUTH_SETUP_FAILED` | Destination Find 或 Basic 请求客户端准备在进入 ADT 之前安全地失败了。请检查请求 ID 和 Destination/Connectivity 的健康状态；仅在属于瞬时故障或完成修复后重试。 |
| `PP_SETUP_FAILED` | Destination/Connectivity 查找或令牌交换在 ADT 分发之前失败。请修复 PP/Cloud Connector 并立即重试。 |
| `CLOUD_CONNECTOR_ACCESS_DENIED` | BTP Connectivity 在 SAP 处理 ADT 请求之前返回了明确的暴露拒绝。PP 目标必须匹配经过评审的 HTTPS/X.509 PP 映射。Basic 目标需要一个单独评审的主体类型为 None（`NONE_RESTRICTED`）的 OnPremise 映射，并且不使用 PP 身份证书。请放行所需的 ADT 路径，然后重试。 |
| `SAP_AUTHENTICATION_FAILED` | PP：SAP 返回了登录/401 行为，必须修复映射/登录。Basic：SAP 拒绝了共享凭据的生成值。ARC-1 不会在 15 分钟内重试该生成值，但未更改的错误凭据在超时后或进程重启后可以再尝试一次。请及时更新 Destination 凭据，不要把该阻塞当作永久性的。 |
| `SAP_AUTHORIZATION_DENIED` | SAP 返回了结构化的授权拒绝。PP：请修复所传播用户的角色并重试；如果 SAP 在写操作上以 5xx 形式返回该错误，`retryable` 为 `false`，必须在任何重放之前回读该对象。Basic 金丝雀：请修复技术用户的最小权限 ADT 角色，然后重启、等待 15 分钟解除临时阻塞，或轮换凭据。 |
| `SAP_SERVICE_INACTIVE` | 目标 ICF/ADT 服务处于非活动状态或以该形式不可达，而不仅仅是用户角色问题。 |
| `SAP_REQUEST_FAILED` | 解析之后的网络错误或 SAP 5xx 阻止了请求，但并未证明存在认证失败。请检查 `retryable`：读操作在检查 Cloud Connector/SAP 健康状态后可以重试一次。失败的写操作（任何非 read/data/sql 动作）为 `retryable: false`，因为 ARC-1 无法确认 SAP 是否已应用它：请先回读该对象，包括其非活动版本，再进行任何重试。结构化的 SAP 拒绝（创建时对象已存在、对象被锁定、不支持该操作、类测试 include 未初始化）同样为 `retryable: false`，只给出通用消息，不含 SAP 文本。 |
| `SAP_TARGET_BUSY` | Basic 目标的有界串行队列已满或等待超时。请在活动请求完成后重试；如果持续出现，请拆分/负载隔离该目标。 |
| `SAP_TARGET_TEMPORARILY_UNAVAILABLE` | Basic 金丝雀遇到了网络问题、超时、429、SAP 5xx 或无法识别的非登录 2xx 响应。该凭据生成值并未被污染；请检查 SAP/中间设备的健康状态，然后重试。 |
| `TARGET_POLICY_DENIED` | 数据/SQL 未在每个 ARC-1 策略层上启用。 |
| `TARGET_CONFIG_CHANGED` | 某个非机密的 Destination 字段不再与启动快照匹配。请评审并重启。仅轮换 Basic 的 `User`/`Password` 不会导致该错误。 |

对于读取者工具列表为空的情况，请在 `initialize` 或 `tools/list`（包括 Copilot 别名）期间
检查带有 `tool: "aggregate-mcp"` 的 `target_resolution_failed` 审计事件。
安全的 `errorCode` 可以区分缺失、格式错误和超限授权，而不会记录原始
属性取值。一个命名了非活动/未知目标的相关有效授权并不属于格式错误。
一个无效值会拒绝**整个**授权集合，即使其中同时存在 `*`；末尾的不间断
空格属于无效，不会被静默去除。请在 IAM 中重新输入精确的 ASCII ID，并遵循
[角色变更流程](#角色变更与撤销)后再重试。Admin 目录摘要
描述的是调用方 Admin 的授权，而不是其他用户的令牌。

PP 设置成功并不证明 SAP 登录成功。PP/按用户访问失败有意不做
缓存：在 Basis 修复映射或授权之后，用户可以在同一对话中说"现在再试一次"。
Basic 失败的处理有意不同：被拒绝的凭据生成值会保持
阻塞 15 分钟，包括一组数量有限的最近更换过的生成值。已更改的
凭据可以立即继续；进程重启也会清除该阻塞。未更改的错误
凭据在超时后可以再尝试一次，因此 SAP 账户锁定监控仍然是
必要的。更改 XSUAA 角色需要新的 OAuth 令牌/登录。

HTTP 中间件在工具分发之前强制执行 XSUAA。审计事件会区分下游目标
解析、生效的身份模式、适用时的 PP 交换、Basic 凭据生成
状态、Cloud Connector 暴露拒绝、SAP 认证、SAP 授权以及执行。原始的
认证正文和密钥会被抑制。对于 Basic
目标，SAP 只看到技术用户，因此人类归属需要依赖 ARC-1 的请求/审计记录。SAP 本身是否记录每次
登录尝试取决于 SAP 的安全配置。

<a id="9-size-the-shared-instance"></a>

## 共享容量与限流

每个 CF 应用实例上，所有目标以及可选的单目标路由共享同一个 `ARC1_MAX_CONCURRENT` 信号量。
默认值 10 意味着整个进程最多十个并发 SAP 请求 —— 而不是每个目标十个。
仅凭 Destination 数量并不足以证明需要更高的取值；预期活跃用户数和 SAP
对话工作进程容量才是。请注意，繁忙的目标可能临时占用全部槽位。

对于仅支持 PP 的部署，每个额外的 CF 进程都会创建另一个信号量，因此水平
扩缩容会成倍放大某个目标上可能承受的负载。启用了 Basic 的多目标 v1 必须保持在一个
CF 进程上，因为它的凭据生成保护是进程本地的。请按最受约束的 SAP 目标来规划
集群规模，并计入其他部署中所有能访问到它的 ARC-1 进程。如果差异很大的 SAP 容量需要不同的上限，
请把这些目标拆分到独立的 ARC-1 部署中。

权威公式和共享 beta 的限流起点见
[多目标共享 beta（BTP CF）](rate-limiting.md#多目标共享-betabtp-cf)。不要根据
用户数或 Destination 数量推导 `ARC1_MAX_CONCURRENT`。`ARC1_RATE_LIMIT` 默认为关闭；
多目标在它为零时会记录警告，因此请从文档给出的正向按用户限流开始，
并根据审计和延迟证据进行调优。

在多目标模式下，ATC 和 ABAP Unit 对现有的 `read` 角色可用，这是为了与单目标授权保持兼容。
它们在 ARC-1 的仓库边界上不可变更，但会执行
SAP 工作负载（ABAP Unit 目前涵盖所有风险级别以及短、中、长三种时长）。
在向客户发布之前，请与 Basis 一起评审这一点。请使用正向限流和按 SAP 规模设定的并发
上限，或通过
`SAP_DENY_ACTIONS=SAPDiagnose.atc,SAPDiagnose.unittest` 禁用其中之一或两者。在共享的 Basic 目标上，
该工作负载和 SAP 侧的归属属于 Destination 的技术用户，尽管 ARC-1 会审计人类
调用者。

在共享的 Basic 目标上，一个传输差异页面可能会占用串行化的目标通道约
20 秒；多个排队的页面可能超过 30 秒的获取超时。请使用
`ARC1_RATE_LIMIT` 控制频率，或使用 `SAP_DENY_ACTIONS=SAPTransport.diff` 禁用它。

<a id="10-operational-checklist"></a>

## 运维检查清单

- [ ] 该功能已显式启用。Aggregate/Basic 路由保持不可变更；任何固定 PP 写入都满足[写入检查清单](multi-target-writes.md)。
- [ ] XSUAA、Destination 和 Connectivity 绑定均健康。
- [ ] 每个目标都有明确意图的身份：严格的 Principal Propagation，或显式启用且模式之间无回退的 Basic。
- [ ] PP Destination 匹配 HTTPS/`X509_RESTRICTED` 映射和 CERTRULE 设置；Basic Destination 匹配单独的主体类型为 None 的映射，使用内部 HTTPS 和支持 Basic 的 ADT ICF 登录过程。所有所需的 ADT 路径均已放行。
- [ ] Basic 使用最小权限的技术用户（不是 `SAP_ALL`）、经过评审的强凭据、密码过期/账户锁定监控、经审计的 Destination 管理，以及恰好一个非滚动的 CF 实例。
- [ ] 每个目标都有有效的真实 SID、客户端、客观的描述、`arc1.enabled=true`，并且在其 SID/客户端被复用时拥有唯一有效的路由别名。
- [ ] 数据/SQL 仅在实例层和目标层都确有需要的地方获得批准并启用。
- [ ] 没有任何目标包含未知的或与写入相关的 `arc1.*` 键。
- [ ] 每个进程上的生效授权模式都与部署决策一致。强制模式下不存在破坏该边界的独立单目标连接或共享身份应用。
- [ ] 已启用候选者数量（标准访问）或 ARC 相关候选者总数（强制模式）不超过 256；强制模式的完整目录可放入 512 KiB。
- [ ] 如果选择启用，精确/互斥用户、显式全目标、缺失/格式错误授权、无执行权限的 Admin、刷新和客户端目录等检查均已通过；IAM 已评审全局能力 × 目标的并集。
- [ ] Admin 的 `SAPTargets` 中没有重复、遮蔽、隔离或意外的策略收窄。
- [ ] 仅支持 PP 的扩缩容部署在每个实例上报告相同的注册表修订号；启用了 Basic 的部署恰好有一个实例。
- [ ] 已测试查看者、未映射用户、SAP 未授权、PP 故障、Destination 变更，以及（如果启用）Basic 凭据轮换/锁定保护等场景。
- [ ] 日志、审计接收点、工单和截图中不含 Destination 密钥或原始 SAP 正文。
- [ ] 速率和并发上限已与 Basis 评审。
- [ ] 如果无法接受错误目标读取，外观相似的生产/非生产系统已被隔离。
- [ ] Admin 作用域被限制在受信任的运维会话中，尤其是在可写的 `/mcp` 旁边时。

<a id="deferred-features"></a>

## v1 中推迟的功能

- 更广泛的多目标写入动作/类型、传输管理和 Git 变更；
- 完整的单目标写入对等能力；
- 超出受限精确对象写入授权范围的能力配对；
- 持久化的按用户目标可用性；
- 通过 API 密钥或直接 Entra/IAS OIDC 访问多目标路由；
- SaaS 订户/提供商和跨子账号发现；
- S/4HANA Public Cloud/SAML 断言目标；
- 每个目标第二个技术/设计时 Destination；
- 缓存模式、插件、可选 UI 和 hyperfocused 模式；
- 由 SAP 支持的 lint 格式/设置、传输拓扑（`layers`/`targets`）以及所有传输
  变更；
- 浏览器 HTML 目录或 cookie/会话登录；
- 按目标的并发预留；以及
- 不重启即可刷新 Destination。

仓库维护者可以在
`docs/plans/destination-discovered-multi-target-v1.md` 和
`docs/adr/0006-experimental-read-only-multi-target.md` 中找到架构、测试矩阵和灰度发布契约。Basic 共享身份例外由
`docs/adr/0007-shared-basic-identity-for-read-only-multi-target.md` 定义。
