# BTP Destination 参考

用本页来选择并配置 ARC-1 所使用的 BTP destination。这是一份属性
参考，不是第二份主体传播流程。关于 Cloud Connector 证书、SAP
信任、CERTRULE、SU01、ICM/SICF 以及端到端测试，请遵循
[主体传播设置](principal-propagation-setup.md)。

对于有序的应用部署，请先从
[BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)开始。对于实验性的多系统
路由，请遵循[多系统设置](multi-target-setup.md)。

## 认证模式

| Destination/认证模式 | SAP 身份 | 代理 | 推荐用途 |
|---|---|---|---|
| `BasicAuthentication` | 共享的技术型 SAP 用户 | 通常为 `OnPremise` | 单目标启动/共享运行；默认关闭的多目标例外 |
| `PrincipalPropagation` | 映射到 SAP 的人类 XSUAA 用户 | `OnPremise` | 推荐的本地部署按用户路径 |
| `OAuth2UserTokenExchange` | 交换到 BTP ABAP 的人类用户 | `Internet` | 同一子账号内的 BTP ABAP Environment |
| `OAuth2SAMLBearerAssertion` | 通过所配置信任交换的人类用户 | `Internet` | 支持的云端/跨子账号拓扑 |
| `SAMLAssertion` | 通过该 destination 的 SAML assertion 的人类用户 | `Internet` | 其指南中描述的 S/4HANA Public Cloud 设置 |

多目标 v1 只接受 `OnPremise` 的 `PrincipalPropagation`，或被明确允许的
`BasicAuthentication`，并且始终要求 XSUAA。它不接受 API key、直接 OIDC、云端
目标，也不支持跨子账号/SaaS 发现。

## Destination 层级与可见性

BTP 有全局账号、子账号和服务实例三种 destination 作用域。ARC-1 多目标 v1
只发现**子账号层级**的候选项。它读取实例层级的 destination 名称仅为
检测遮蔽：如果某个实例 destination 与某个子账号候选项同名，ARC-1 会
隔离该候选项，而不是依赖常规的查找优先级。

请在 **BTP Cockpit → 目标子账号 → Connectivity →
Destinations** 中创建多目标 destination。仅针对某一个服务实例创建的 destination 不会成为目标。

子账号可见性还意味着同一子账号中的另一个合适应用也可能
解析到该 destination。第二个 CF space 并不是 destination 清单的硬性边界。
在需要强隔离的清单场景中，请使用独立的子账号。

## 单目标 destination

### 共享 Basic `/mcp`

创建一个 HTTP destination：

```properties
Name=A4H_100_BASIC
Type=HTTP
URL=http://a4h-basic:50000
ProxyType=OnPremise
Authentication=BasicAuthentication
User=<least-privileged-sap-user>
Password=<managed-secret>
sap-client=100
```

在客户 `mta-overrides.mtaext` 中 `arc1-mcp-server` 的 `modules[].properties` 下，把
应用指向它，并显式关闭从基础 MTA 继承的 PP 默认值：

```yaml
SAP_BTP_DESTINATION: "A4H_100_BASIC"
SAP_PP_ENABLED: "false"
SAP_PP_STRICT: "false"
```

受版本管理的
[单 Basic 配置](btp-cloud-foundry-deployment.md#单目标只读共享-basic-配置文件)
提供了完整的只读扩展和 destination 模板。ARC-1 在启动时解析该 destination
作为单目标。即使该 destination 使用虚拟的 `http://` URL，
Cloud Connector 与 SAP 之间也应使用内部 HTTPS。

使用主体类型为 **None** 的 Cloud Connector 映射。让 Basis 确认 ADT ICF
服务接受所选 SAP client 和技术型用户的 HTTP Basic；仅靠 destination 密码
无法让一个仅支持 SSO 的服务接受 Basic。该拓扑不需要 PP destination，
也不需要 CERTRULE 中的用户证书映射。

这是一个共享的 SAP 身份。XSUAA 仍能向 ARC-1 标识 MCP 调用方，但 SAP 审计看到的
是技术型用户。请使用专用的最小权限用户；绝不要仅图省事就使用管理员账户或
`SAP_ALL`。

### 按用户 PP `/mcp`

当前的单目标本地部署拓扑使用两个显式的 destination：

```properties
# Startup target/feature discovery
Name=A4H_100_STARTUP
Type=HTTP
URL=http://a4h-basic:50000
ProxyType=OnPremise
Authentication=BasicAuthentication
User=<least-privileged-startup-user>
Password=<managed-secret>
sap-client=100
```

```properties
# Authenticated MCP requests
Name=A4H_100_PP
Type=HTTP
URL=http://a4h-pp:50100
ProxyType=OnPremise
Authentication=PrincipalPropagation
sap-client=100
```

配置如下：

```yaml
SAP_BTP_DESTINATION: "A4H_100_STARTUP"
SAP_BTP_PP_DESTINATION: "A4H_100_PP"
SAP_PP_ENABLED: "true"
SAP_PP_STRICT: "true"
```

Basic destination 在最终用户 JWT 存在之前初始化单目标。它不是 PP
回退方案。严格模式拒绝非 JWT 的工具调用方，PP 请求失败时也绝不会切换到
共享身份。这两个 destination 可以使用不同的 Cloud Connector 虚拟映射/location
ID，但它们必须代表预期的同一个 SAP 系统/client。

请按[主体传播设置](principal-propagation-setup.md)完成证书链和映射。

### 启动用户的授权

对于**启用了 `SAP_PP_ENABLED=true` 且显式设置 `SAP_PP_STRICT=true` 的单目标 PP**，
启动 destination 为功能发现提供技术型身份。
JWT 工具调用使用被传播的用户；它们绝不会回退到该技术型用户。
这种划分并不适用于非 PP 部署或混合 API key 模式。多目标
PP 有自己的按目标发现流程，不需要启动用的 Basic destination。

在 SAP_BASIS 750 上做的 `STAUTHTRACE` 发现，以下这个仅显示的角色
足以满足已启用的启动探针。请把它当作一个经过测试的起点，
而不是每个版本或功能配置的通用最小值：

| 对象 | 字段 | 观测到的值 |
|---|---|---|
| `S_ADT_RES` | `URI` | `/sap/bc/adt/*` |
| `S_DEVELOP` | `ACTVT` | `03` |
| `S_DEVELOP` | `DEVCLASS`, `OBJTYPE`, `OBJNAME`, `P_GROUP` | `*` |

`S_ADT_RES` 只有 `URI` 字段，没有 `ACTVT` 字段；它控制允许的
资源前缀。以 HTTP POST 实现的读取并不意味着具备创建/变更
权限。后台活动通过 `S_DEVELOP` 和
其他授权对象单独检查；请用该 trace 来识别它们。参见 SAP 的
[角色与授权概念](https://help.sap.com/docs/SAP_NETWEAVER_AS_ABAP_FOR_SOH_740/c238d694b825421f940829321ffa326a/4ec2c02e6e391014adc9fffe4e204223.html)。

`S_DEVELOP` 通配符允许较宽泛的仓库显示，仍受其他 SAP
授权检查约束。任何获取到启动凭据的人都可以在 ARC-1 之外行使
该访问权；请相应保护 destination 密码。在那次 trace 中，
通用的 ADT 检查使用了空的对象字段，BSP 探针检查的是应用显示权限。
请让 SAP 授权负责人针对你所在版本运行的探针来验证任何更窄的角色。
过窄的角色可能在共享的
启动缓存中把功能标记为不可用，并在下一次探针/重启之前限制被传播用户的工具范围。
更正角色后，请重启 ARC-1 并核验工具范围。
端点可用并不证明每个操作都已获授权。

在 758 SP04 上，有报告称一个仅显示的启动用户会收到带空 `<app:accept/>` 元素的
域、表类型和锁对象集合列表
（[#950](https://github.com/arc-mcp/arc-1/issues/950)）。ARC-1 保留这些列出的路径
用于端点存在性检查，不会凭空杜撰媒体类型。该报告没有
确定 `/ddic/tables` 或 `/packages` 是否为该用户列出；从发现中省略的路径仍会未通过其存在性门禁。
在把缺失的路径解释为版本限制之前，请先检查原始的
启动发现结果。
SAP 758 和 816 会向无权创建该对象类型的用户隐去 Workbench 集合的媒体类型。
因此，针对服务器驱动类型和表技术设置的检查会把「有列表但无媒体类型」的集合视为
未知并仍然发出请求，交由 SAP 判定。
MIME 协商使用可用的声明或其既有的回退机制；SAP 会检查
每个被传播用户的授权。不要仅仅为了填充发现阶段的媒体类型
就授予启动写权限。

该 trace 中还包含对 `S_USER_GRP`、`S_TRANSPRT`、`S_SYS_RWBO`、
`S_ADMI_FCD`、`S_DYNLGPTS` 以及变更/执行活动的拒绝检查。不要仅仅为了
让启动 trace 干净就授予这些权限：有些检查是可选的，或发生在
仍能返回可用发现信息的端点内部。

要验证，请把 `STAUTHTRACE` 过滤到该技术型用户，记录所有检查，启动 ARC-1，
然后停止 trace 并把被拒绝的检查与 `SAPManage(action="features")` 对照，
后者返回缓存的探针结果而不发起 SAP 调用。单个探针日志需要
`SAP_VERBOSE=true`；在默认的 INFO 级别下不可见。
另请用一个被传播的开发者账户单独验证实际的工具。`SU53`
只显示最后一次失败的检查，不能替代这份 trace。请把写和
执行权限排除在这个仅用于启动的角色之外。

## 多目标 destination

每个 SAP 系统/client 创建一个子账号 destination。PP 是推荐的模板：

```properties
Name=ARC1_A4H_100_PP
Type=HTTP
URL=http://a4h-pp:50100
ProxyType=OnPremise
Authentication=PrincipalPropagation
sap-sysid=A4H
sap-client=100
Description=A4H development client 100
arc1.enabled=true
```

可选的目标本地策略：

```properties
arc1.allow_data_preview=true
arc1.allow_free_sql=true
```

这些属性只能在应用上限之下收窄或选择启用某些能力。数据预览
需要 `SAP_ALLOW_DATA_PREVIEW=true`；自由格式 SQL 另外还需要
`SAP_ALLOW_FREE_SQL=true`，再加上与之匹配的 XSUAA 用户权限范围和 SAP 授权。没有任何 destination
属性能在多目标 v1 中启用写入。

如果同一个 ARC-1 注册表中复用了相同的物理 SAP SID/client，请使用公开别名：

```properties
sap-sysid=A4H
sap-client=001
arc1.target_alias=A4H-2025
```

公开目标变为 `A4H-2025/001`；真实的 SAP 身份仍是 `A4H/001`。别名是
3–32 位大写字母/数字加内部连字符，且必须以字母开头。每个公开目标
必须唯一。

对于共享 Basic 例外，只改认证/凭据字段，并启用
[多系统设置](multi-target-setup.md)中描述的应用层上限：

```properties
Authentication=BasicAuthentication
User=<dedicated-read-only-technical-user>
Password=<managed-secret>
Preemptive=true
```

任何 Basic 目标都会强制整个多目标应用恰好运行一个非滚动进程。
Basic 绝不是 PP 的回退方案。请使用单独的主体类型为 None 的 Cloud Connector 映射和
内部 HTTPS；确认 ADT ICF 服务为该用户接受 HTTP Basic。

## 多目标字段约定

属性名区分大小写。

| 属性 | 约定 |
|---|---|
| `Name` | 必填；1–200 位字母、数字、`_`、`.` 或 `-`；表示 destination 身份，而非公开路由 |
| `Type` | 必须为 `HTTP` |
| `URL` | 有效的 `http://` 或 `https://` 虚拟 URL |
| `ProxyType` | v1 中必须为 `OnPremise` |
| `Authentication` | `PrincipalPropagation`，或被明确允许的 `BasicAuthentication` |
| `sap-sysid` | 必填的真实 SID：恰好 3 位大写字母数字，且以字母开头 |
| `sap-client` | 必填：恰好 3 位数字；绝不从 URL 或名称推断 |
| `Description` | 强烈建议填写客观的单行标签；缺失时会告警并回退 |
| `arc1.enabled` | 必填的 ARC-1 选择启用标记：精确布尔值 `true` |
| `arc1.target_alias` | 可选的公开系统选择器，3–32 位大写/数字/内部连字符字符 |
| `arc1.allow_data_preview` | 可选的精确布尔值；目标本地的 data 选择启用 |
| `arc1.allow_free_sql` | 可选的精确布尔值；目标本地的 SQL 选择启用 |
| `sap-language` | 可选的两字母语言代码 |
| `CloudConnectorLocationId` | 可选的标准路由属性；在 `SAPTargets` 中绝不以原值暴露 |
| `User` / `Password` | 仅 Basic 必填；按受保护的请求解析，且绝不在诊断中返回 |
| `Preemptive` | 仅 Basic；可省略或设为 `true` |

未知/大小写错误的 `arc1.*` 键、格式错误的布尔值，以及任何写入/包/传输/Git 属性
都会隔离该 destination。已启用的候选项即使无效也计入 256 的上限。
超过 256 个已启用的候选项会禁用整个注册表，而不是提供部分集合。

重复的 destination 名称、重复的公开目标、重复的 Basic 物理连接，以及
实例/子账号名称遮蔽都会以失败告终。请通过已认证的
Admin `SAPTargets` 工具查看确切的原因代码；不存在 HTTP `/targets` 端点。

Description 会展示给用户和模型。请保持其客观，且不含提示语、指令、
凭据、内部事件记录或带令牌的链接。

## Destination 导入/导出

BTP Cockpit 可以把选定的 destination 导出为 JSON、YAML 或 properties，也能再次导入。
这对于复制一份已复核的字段结构很有用，但导出材料可能包含 URL、
location ID、用户名、密码、证书或 OAuth 配置。

在共享或提交模板之前：

1. 移除 `User`、`Password`、令牌、客户端密钥、证书和认证头；
2. 替换客户的 URL、location ID 和拓扑标签；
3. 复核 `sap-sysid`、`sap-client`、description 以及每一个 `arc1.*` 键；
4. 在子账号层级创建/导入它；以及
5. 重启 ARC-1 并在把路由交给用户之前检查 Admin `SAPTargets`。

不要批量克隆 destination 并依赖其名称来选择 client。`sap-client` 是必填项，
每一份导入的副本都必须独立复核。

## Cloud Connector Location ID

如果多个 Cloud Connector 连接到该子账号，请设置：

```properties
CloudConnectorLocationId=LOC1
```

它必须与预期的 Cloud Connector 匹配。单目标的启动和 PP destination 可以有
不同的 location ID。多目标 Admin 诊断只暴露该属性是否存在，
而不暴露其原值。

## Cloud Connector URL 路径参考

请使用限制性的资源映射：

| URL 路径 | 策略 | 用途 |
|---|---|---|
| `/sap/bc/adt` | 该路径及其所有子路径 | 单目标和多目标模式下的核心 ADT 操作 |
| `/sap/bc/cts_abapvcs` | 该路径及其所有子路径 | 可选的单目标 gCTS 操作和 `SAP_FEATURE_GCTS=auto` 探针 |
| `/sap/opu/odata/UI2/PAGE_BUILDER_CUST` | 该路径及其所有子路径 | 可选的单目标 FLP 管理和 `SAP_FEATURE_FLP=auto` 探针 |
| `/sap/opu/odata/UI5/ABAP_REPOSITORY_SRV` | 该路径及其所有子路径 | 可选的 UI5 Repository 元数据读取（`SAPRead` 类型 `BSP_DEPLOY`）和 `SAP_FEATURE_UI5REPO=auto` 探针 |

`examples/btp/` 下受版本管理的三个配置设置了 `SAP_FEATURE_GCTS=off`、`SAP_FEATURE_FLP=off` 和
`SAP_FEATURE_UI5REPO=off`，因此仅 ADT 的部署只需要 `/sap/bc/adt`。没有这些
覆盖时，即使用户只请求 ADT 操作，`auto` 也会向功能端点发送 GET 请求。
单目标在启动时探测；发现的多目标在 SAP
工具调用期间按需探测。对于已有的仅 ADT 部署，请把三个标志都在模块的
`.mtaext` 属性中设为 `"off"` 并重新部署。启用某项可选能力时，请在获批后添加其确切的资源
路径，并把对应标志改为 `auto` 或 `on`。多目标 v1 排除了
`SAPGit` 和 `SAPManage`，因此在那里保持 gCTS 和 FLP 探针关闭。其可选的 `SAPRead` 类型
`BSP_DEPLOY` 使用 UI5 Repository 路径，属于这份初始的仅 ADT 配置之外。

单目标的可选探针返回 401/403/404 会把该功能标记为不可用；但这本身
并不能说明 MCP 连接为何失败。单 Basic 启动
认证/CSRF 引导期间的 401/403 会阻断共享的 SAP 工具调用，需要修复后
重启。请检查错误中报告的端点：引导从 `/sap/bc/adt/core/discovery` 开始，
在较老的系统上也可以使用 `/sap/bc/adt/discovery`。发现的 Basic 目标另有一道
[认证守卫](multi-target-administration.md#basic-共享身份控制)，
在任何 SAP 401 之后（包括特性探针引起的）都可能阻断共享凭据。在把错误当作
预期的可选功能缺失之前，请诊断确切失败的请求路径和所在层级。

不要仅仅为了让排障更方便就暴露 `/`。Cloud Connector 的路径匹配是
区分大小写的。Cloud Connector 到 SAP 的内部连接应使用 HTTPS，并保持常规的
主机名/证书校验。

对于 PP，请选择严格的用户证书传播，不使用系统证书回退。在较新的
Cloud Connector 版本中，这是一项 X.509 映射，并禁用了单独的系统证书登录选项；
较老的版本可能把它标注为 “X.509 Certificate (strict usage)” 或表示为
`X509_RESTRICTED`。

## BTP ABAP Environment

对于同一子账号内的 BTP ABAP Environment，请使用
[BTP ABAP Environment](btp-abap-environment.md)中描述的生成的
`OAuth2UserTokenExchange` destination。它使用 `ProxyType=Internet`；该目标不需要 Connectivity
服务或 Cloud Connector。

`OAuth2UserTokenExchange` 是身份区域交换，通常要求 ARC-1 与 ABAP
Environment 位于同一子账号。跨子账号设计需要不同的信任/认证
流程；不要通过原样复制同子账号 destination 来「修复」它们。

## 重启行为

| 变更 | 操作 |
|---|---|
| 应用配置中的单目标 destination 名称 | 更新已复核的 `.mtaext` 并部署 |
| 单目标 destination 内容，包括 Basic 凭据 | 重启每个应用实例；它在启动时被解析 |
| 多目标 destination 的增删或非机密字段 | `cf restart arc1-mcp-server` |
| 仅多目标 Basic 的 `User`/`Password` | 无需重启；下一次受保护的请求即可 |
| PP 证书映射或 SAP 授权 | 重试即可；无需重启 ARC |

多目标注册表行为是 ARC-1 的启动快照决策，不是 Destination Service 的
要求。完整的变更矩阵请见 [BTP 管理](btp-administration.md#变更与重启矩阵)。

## 故障排查

| 症状 | 可能的边界 |
|---|---|
| destination 未出现在多目标注册表中 | 层级错误、标记缺失/大小写错误、字段无效、重复/遮蔽，或超过 256 |
| `TARGET_CONFIG_CHANGED` | 某个非机密字段与启动时不同；请复核并重启 |
| PP 设置成功但 SAP 返回 `401` | STRUST/受信任代理/ICF/CERTRULE/SU01，而非 destination 发现 |
| 登录后 SAP 返回 `403` | 被传播用户/技术型用户的 SAP 授权 |
| Basic destination 返回 SSO HTML | ADT ICF 不接受 Basic；ARC-1 会拒绝该登录页 |
| 单目标 ADT 正常但某个可选探针报告 `401`/`403`/`404` | 检查该探针的映射、服务激活和 SAP 授权；仅 ADT 时把未使用的功能保持为 `off` |
| 单目标 Basic 密码已更改但调用仍被阻断 | 核验 destination 凭据并重启每个应用实例；该 destination 在启动时被解析 |
| 多目标 Basic 密码已更改但调用仍被阻断 | 核验两个字段都已保存；下一次受保护的请求会检测到凭据代次变化 |
| Connectivity 暴露错误 | 虚拟主机/location/资源路径不匹配 |

请使用请求 ID，按 路由 → XSUAA → 注册表 → Destination/Connectivity → Cloud
Connector → SAP 认证 → SAP 授权 → ARC-1 策略 的顺序诊断。不要把全部 Cloud Connector
路径放宽，也不要授予 SAP/ARC-1 Admin 权限来绕过较低层的错误。

## 官方参考

- [SAP: Destination Service](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/destination-service)
- [SAP: Access Destinations Editor](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/access-destinations-editor)
- [SAP: Set Up Trust for Principal Propagation](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/set-up-trust-for-principal-propagation)
- [SAP: Configure Accessible Resources](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/configure-accessible-resources)
