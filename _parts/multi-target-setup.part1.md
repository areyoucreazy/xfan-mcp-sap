# 多系统配置（多目标）

有序的部署流程请使用 [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)；
本页是其中的多目标参考，涵盖设置、Destination、端点和安全读取，
而不是之后要再执行一遍的第二次部署。常见的角色、密钥、
重启、升级、扩缩容和交接流程见
[BTP 管理](btp-administration.md)。

!!! note "默认关闭；除非单独启用，否则只读"

    多目标 v1 仅适用于从源码构建的 SAP BTP Cloud Foundry 部署。它
    通过 XSUAA 为本地部署（on-premise）的 SAP 系统提供服务。推荐使用 Principal Propagation。另有一个
    默认关闭的 BasicAuthentication 选项，适用于必须使用共享
    技术身份的只读系统。[受限范围的固定 PP 写入](multi-target-writes.md)是单独的选择加入项；aggregate
    和 Basic 路由仍保持不可变更。传输/Git 管理不可用。离线
    SAPLint、只读的传输检查、ATC 和 ABAP Unit 可用；ATC 和 Unit 会执行
    SAP 工作负载，并不是被动的元数据读取。

一个 ARC-1 应用最多可服务 256 个从 BTP 子账号
Destination 中发现的 SAP 系统/客户端目标。启用该模式会同时创建两种端点风格：

<a id="why-two-endpoint-styles"></a>

| 端点 | 使用场景 |
|---|---|
| `https://<arc1-route>/A4H/100/mcp` | 对话必须固定在某一个 SAP 系统/客户端上。不会添加 `target` 参数；工具/动作仍会按策略和作用域裁剪。 |
| `https://<arc1-route>/multi/mcp` | 一个 MCP 连接需要触达多个目标。每次 SAP 调用都必须带 `target`。 |

```text
                         ┌─ /A4H/100/mcp ── A4H client 100
MCP client ─ ARC-1/XSUAA ├─ /A4H/200/mcp ── A4H client 200
                         ├─ /A4H-2025/001/mcp ─ A4H 2025 client 001 (route alias)
                         └─ /multi/mcp ───── explicit target on every call
                                      │
                                      └─ selected identity per target
                                         ├─ PrincipalPropagation → per-user SAP identity
                                         └─ BasicAuthentication → shared SAP identity
```

固定 URL 本身只是目标选择的防护手段，而不是按目标的授权边界。在
默认的**标准访问**模式（`ARC1_MULTI_TARGET_AUTHORIZATION=standard`）下，每位拥有全局 ARC-1 read 作用域的用户，只要知道其 ID，就可以尝试每一个被接受的固定路由。
是否调用成功由被传播的
SAP 身份和授权决定。使用 BasicAuthentication 时，该
身份对每位已授权调用者都是同一个技术用户。当必须在不启用目标授权的情况下限制目标清单本身时，请使用独立的 ARC-1 应用。或者，
[选择加入的目标授权](multi-target-authorization.md)可以在不改变现有部署的情况下增加一道 IAM 边界。
标准访问仍是受支持的选择，
并非已废弃的模式。当团队需要在较大的架构环境中使用不同的子集时，过滤最为有用；
它使用的是管理员分配的授权，而不是自动的 SAP 账户发现。

### 选择 SAP 身份模型

| 决策 | Principal Propagation | BasicAuthentication |
|---|---|---|
| SAP 身份 | 按 XSUAA 用户 | 每个 Destination 一个共享技术用户 |
| 推荐用法 | 企业/默认场景，尤其在需要归属追溯或不同 SAP 权限时 | 适用于 PP 不可用且可接受共享只读访问的不可变更系统的兼容性场景 |
| CF 扩缩容/部署 | 可以正常进行无状态扩缩容 | 恰好一个进程；在 v1 中请使用非滚动的停止/启动部署 |
| Destination 密钥 | 没有可复用的 SAP 密码 | 可复用的 `User`/`Password`；Destination 管理员即凭据管理员 |
| SAP 审计归属 | 人类 SAP 用户 | 技术用户；需将 ARC-1 的请求/审计记录与 XSUAA 调用者关联起来 |
| 多目标写入 | 带目标过滤授权和精确写入授权的[受限固定写入](multi-target-writes.md) | 绝不支持 |

除非共享身份的取舍被明确接受，否则请选择 PP。当需要
按用户的 SAP 授权、SAP 内部的人类归属追溯或 CF 水平扩缩容时，请不要使用 Basic。

<a id="before-you-start"></a>

## 快速上手

这条路径从不可变更的 Viewer 角色开始。它包含源码/元数据访问和被允许的
只读诊断；数据预览和自由式 SQL 是后面单独介绍的选择加入项。
它保留标准的目标可见性。如果必须把用户限制在选定目标上，
请在**分配用户之前**选择[选择加入的配置路径](multi-target-authorization.md)，而不是在
完成标准角色分配步骤之后再去选择。其就绪状态和切换要求也同样适用。

该顺序跨越了不同的职责归属：

| 步骤 | 典型负责人 |
|---|---|
| MTA 覆盖、部署、路由、重启 | CF Space Developer |
| PP 信任/映射和 SAP 授权 | Cloud Connector 与 SAP Basis/安全管理员 |
| 子账号 Destination | Destination Administrator |
| 角色集合和测试用户 | User and Role Administrator |
| MCP 连接与安全读取验收 | ARC-1 服务负责人/用户 |

### 1. 检查前置条件

你需要：

- 一个 SAP BTP Cloud Foundry 子账号；
- 仓库的 `mta.yaml` 所绑定的 XSUAA、Destination 和 Connectivity 服务的
  entitlement 和配额；
- Node.js 22.19 或更高版本、npm、CF CLI、`cf deploy` 所用的 CF MultiApps 插件，以及 `mbt`；
- 一个指向目标 org 和 space 的 CF CLI 会话；
- 为每个本地部署目标准备的 SAP Cloud Connector 映射，其虚拟主机和端口与 Destination 完全
  匹配，并包含来自 [Cloud Connector URL 路径参考](btp-destination-setup.md#cloud-connector-url-path-reference)的所需 ADT 资源路径；
- 对于 PrincipalPropagation 目标：一条内部 HTTPS 映射，带有严格的用户证书
  传播（通常表示为 `X509_RESTRICTED`），并且通过 Cloud Connector 到该 SAP 客户端的
  [Principal Propagation](principal-propagation-setup.md)工作正常；
- 对于 BasicAuthentication 目标：一个专用的最小权限 SAP 技术用户、在子账号 Destination 中
  存储/轮换其凭据的权限、一条主体类型为 **None**（API 中为 `NONE_RESTRICTED`）的独立 Cloud Connector 映射，
  以及一个为该用户接受 HTTP Basic 的 ADT ICF 登录过程；
- 从源码构建 ARC-1、部署 MTAR 以及管理子账号 Destination 的权限；以及
- 一位能够分配部署所生成的 ARC-1 角色集合的身份管理员。

<a id="1-enable-the-mode-in-the-mta-override"></a>

### 2. 在部署覆盖中启用该模式

请使用[部署操作手册中的多 PP 配置档案](btp-cloud-foundry-deployment.md#multi-target-pp-only-profile)。
如果 `mta-overrides.mtaext` 已经存在，请比较并调整它；不要用模板覆盖它。
该配置档案包含超出下面最低要求的保守安全设置。本片段解释的是
必需的模式设置，而不是完整配置档案或已有扩展的替代品：

```yaml
modules:
  - name: arc1-mcp-server
    properties:
      ARC1_MULTI_TARGET_ENDPOINTS: "true"
      ARC1_CACHE: none
```

基础 MTA 已经配置了 HTTP 传输、XSUAA、关闭 UI 以及关闭变更上限。
应用默认值提供标准工具模式。`ARC1_CACHE=none` 是必需的，因为常规的
缓存默认值对多目标 v1 并不适用。

仅支持 PP 的部署请保持在这个最低配置。如果至少有一个目标必须使用共享 Basic 身份，
请添加下面这个独立的上限，并保持 CF 应用恰好一个实例：

```yaml
modules:
  - name: arc1-mcp-server
    parameters:
      instances: 1
    properties:
      ARC1_MULTI_TARGET_ENDPOINTS: "true"
      ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH: "true"
      ARC1_CACHE: none
```

该标志允许 Basic Destination；它不会把 PP Destination 转换过来，也不提供回退。

对于纯多目标的部署，请保持 `SAP_BTP_DESTINATION` 和 `SAP_BTP_PP_DESTINATION` 未设置。
只有在有意采用[可选的单目标 `/mcp`](multi-target-administration.md#optional-single-target-mcp)并置路由时
才配置它们。
选择加入的目标授权会拒绝这种混合拓扑；请保持仅多目标。

在把共享部署开放给多个用户之前，请使用
[共享容量与限流](multi-target-administration.md#shared-capacity-and-rate-limits)选择一个正向的按用户上限。

<a id="2-build-and-deploy-once"></a>

### 3. 构建并部署一次

请继续遵循[规范的部署操作手册](btp-cloud-foundry-deployment.md#4-create-the-landscape-extension)，
完成对实际 landscape 扩展的校验和部署。不要复制其他模板，
也不要因为跟随了本参考链接就再部署一次。

对于启用了 Basic 的 v1 部署，请不要使用滚动、蓝绿或并行的应用进程
替换：即使期望数量为一，也可能临时运行两个独立的凭据防护。
请使用[非滚动更新流程](btp-administration.md#non-rolling-update-for-shared-basic)，
它保证最多只有一个进程处于活动状态；或者先取消
`ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH`，重启直到 Basic 目标被隔离，然后才使用
常规的部署策略。部署完成后，请验证 `cf app arc1-mcp-server` 报告 `1/1`。

应用可以在零目标的情况下启动。这让部署能在 Destination 配置之前完成。
完整的 BTP 服务和路由流程请见
[BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)。

请确认 CLI 仍指向目标 org 和 space，然后复制 `cf app` 显示的应用路由，
供下面的客户端配置使用：

```bash
cf target
cf app arc1-mcp-server
```

请使用 `routes:` 下列出的值作为 `<arc1-route>`。不要从
`cf target` 复制 CF API 端点。

为了获得稳定的 MCP OAuth 客户端注册，还请按 [XSUAA 配置](xsuaa-setup.md#stable-dcr-signing-key-recommended)中的说明设置持久化的 DCR 签名密钥。

<a id="3-create-one-destination-per-sidclient"></a>

### 4. 为每个目标创建一个最小化的 Destination

在 BTP Cockpit 中，打开 **Connectivity > Destinations**，在**子账号**层级
为每个 SID/客户端创建一个 Destination：

```properties
Name=ARC1_A4H_100_PP
Type=HTTP
URL=http://a4h-abap.internal:50001
ProxyType=OnPremise
Authentication=PrincipalPropagation
sap-sysid=A4H
sap-client=100
Description=A4H development client 100
arc1.enabled=true
```

面向 Destination 的连接和内部的 Cloud Connector 连接是两者分开的。对于这个 v1 配置，
请在 BTP Destination 中使用 `http://<virtual-host>:<virtual-port>`。在 Cloud Connector 中，该虚拟主机和端口
必须解析到一条**带有 X.509 的内部 HTTPS 映射（`X509_RESTRICTED`）**
以及所需的 ADT 路径。示例中的虚拟端口 `50001` 只是约定俗成；它不必等于
SAP 后端端口。在 Destination 中设置 `Authentication=PrincipalPropagation` 并不会
把 HTTP/`NONE_RESTRICTED` 的 Cloud Connector 映射转换成 HTTPS/`X509_RESTRICTED`。

在较新的 Cloud Connector 版本上，请选择 X.509 用户证书传播并禁用
系统证书登录回退。较旧的版本可能把它标记为 **X.509 Certificate (strict
usage)**，或表示为 `X509_RESTRICTED`。

对于源码读取，`arc1.enabled=true` 是唯一必需的 ARC-1 专有 Destination 属性。
Principal Propagation 仍是推荐选择，因为 SAP 能看到真实的人类用户。

如果 PP 不可用且上面启用了部署标志，请改用 Basic Destination：

```properties
Name=ARC1_NPL_001_BASIC
Type=HTTP
URL=http://npl-abap.internal:50000
ProxyType=OnPremise
Authentication=BasicAuthentication
User=ARC1_READER
Password=<strong-generated-ASCII-password>
Preemptive=true
sap-sysid=NPL
sap-client=001
Description=Read-only NPL client 001 (shared technical identity)
arc1.enabled=true
```

`Preemptive` 可以省略；如果出现，必须为 `true`。请使用仅具备已启用读操作
所需 SAP 权限的通信/技术用户 —— 绝不要使用对话管理员
或 `SAP_ALL`。请优先按 SAP 客户端和安全边界使用不同的技术用户。用户名不得
包含 `:` 或前后空白；建议使用强 ASCII 凭据。每位有作用域的
XSUAA 调用者都以那一个 SAP 用户的身份到达此目标，因此在需要人类归属追溯时，
请把 SAP 活动与 ARC-1 审计记录关联起来。

Basic 仍然使用 OnPremise 的 Cloud Connector 隧道和相同的受限 ADT 资源路径，
但它不使用 PP 身份证书或 CERTRULE 映射。请把它指向一条单独评审过的
映射，其主体类型为 **None**（Cloud Connector API 中为 `NONE_RESTRICTED`），而不是 PP 的
`X509_RESTRICTED` 映射。在生产环境中，Cloud Connector 到 SAP 之间的内部链路请使用 HTTPS。HTTP
内部映射会在该内部跳转上以明文发送可复用的 Basic 技术用户密码，
即使 BTP 到 Cloud Connector 的隧道是受保护的；ARC-1 无法通过 Destination Service
验证该内部协议。

SAP `/sap/bc/adt` 的 ICF 登录过程必须为该技术用户接受 HTTP Basic。ARC-1
在此路径上屏蔽 SAML，并把 2xx 的 HTML/SSO 登录页面视为认证失败来拒绝；
它无法让只支持 SSO 的 ICF 服务接受 Basic。

V1 每个物理 URL/客户端/Cloud Connector location 只接受一个 Basic Destination。别名并不
允许同一个共享 Basic 后端被注册两次；每个重复的声明方都会被
隔离。共享 Basic 连接也不能同时通过裸 `/mcp`
和多目标路由访问。严格 PP 的 `/mcp` 仍保持兼容，因为它从不通过
共享的启动凭据进行分发。V1 不运行技术用户启动探测。
功能证据是从一次已授权的调用中获得的。PP 和 Basic 目标可以共存，但两者之间
绝不存在回退。
