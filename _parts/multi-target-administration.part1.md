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
授权，而不是扫描 SAP 账户。参见[何时使用](multi-target-authorization.md#when-to-use-it)。
在规划启用之前，请检查[可用性与就绪状态](multi-target-authorization.md#availability-and-readiness)。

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
| 分配/移除目标角色或集合 | 遵循[角色变更与撤销](#role-changes-and-revocation)：让用户重新登录应用，验证由此获得的访问权，然后重新加载 MCP 工具。仅刷新可能会保留已移除的授权。无需重启 Destination。 |
| 登录/目录仍显示旧访问权 | 使用[会话恢复流程](#role-changes-and-revocation)。**Refresh access** 链接仅出现在符合条件的 `invalid_scope` 页面上；使用过期目标授权成功登录时可能不会显示该链接。 |
| 重命名公共目标别名/客户端 ID | 协调 Destination 变更、精确的角色值、所有进程重启以及客户端重新登录。旧 ID 不会自动变成别名。 |
| 在同一公共 ID 下重新指向某个 Destination | 已有授权仍然匹配。在把那些授权路由到不同后端之前，必须取得 IAM/数据负责人的评审。 |
| 启用强制模式 | 部署经过评审的仅多目标扩展，在每个进程上验证实际生效的模式，并执行正向/反向用户验收测试。 |
| 禁用/回滚强制模式 | 取得安全负责人的批准，然后在归属的受保护 `.mtaext` 中显式设置 `ARC1_MULTI_TARGET_AUTHORIZATION: standard`，部署，并在每个服务进程上验证实际的 CF 环境和已记录的模式。这一安全降级会恢复更广泛的所有读取者访问；请核对该人群范围，绝不要把它当作自动的错误恢复手段。 |

真正未设置的运行时配置同样会选择 `standard`，但从 MTA
扩展中删除该行并不能可靠地取消已部署的 CF 值。请把显式的回滚值
保存在归属的扩展中；参见[配置持久性](configuration-precedence.md#restriction-lists-on-btp-mtaext-is-durable-cf-set-env-is-not)。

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
   XSUAA 登出链接。参见[会话恢复](xsuaa-setup.md#refresh-access-after-a-verified-assignment)。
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
[作用域/目标限制](authorization.md#opt-in-multi-target-grants)。

不要在支持工单中收集原始 JWT、完整的授权数组、IAS 组列表或凭据。
请记录生效的模式、应用/IdP 身份、请求 ID 以及安全的决策/状态计数。
CLI 平台登录并不能证明该应用的用户令牌拥有预期的授权。
