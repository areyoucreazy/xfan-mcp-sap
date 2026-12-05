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
  匹配，并包含来自 [Cloud Connector URL 路径参考](btp-destination-setup.md#cloud-connector-url-路径参考)的所需 ADT 资源路径；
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

请使用[部署操作手册中的多 PP 配置档案](btp-cloud-foundry-deployment.md#多目标仅-pp-配置文件)。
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
只有在有意采用[可选的单目标 `/mcp`](multi-target-administration.md#可选的单目标-mcp)并置路由时
才配置它们。
选择加入的目标授权会拒绝这种混合拓扑；请保持仅多目标。

在把共享部署开放给多个用户之前，请使用
[共享容量与限流](multi-target-administration.md#共享容量与限流)选择一个正向的按用户上限。

<a id="2-build-and-deploy-once"></a>

### 3. 构建并部署一次

请继续遵循[规范的部署操作手册](btp-cloud-foundry-deployment.md#4-创建环境扩展)，
完成对实际 landscape 扩展的校验和部署。不要复制其他模板，
也不要因为跟随了本参考链接就再部署一次。

对于启用了 Basic 的 v1 部署，请不要使用滚动、蓝绿或并行的应用进程
替换：即使期望数量为一，也可能临时运行两个独立的凭据防护。
请使用[非滚动更新流程](btp-administration.md#共享-basic-的非滚动式更新)，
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

为了获得稳定的 MCP OAuth 客户端注册，还请按 [XSUAA 配置](xsuaa-setup.md#稳定的-dcr-签名密钥推荐)中的说明设置持久化的 DCR 签名密钥。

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

### 5. 重启以发现 Destination

```bash
cf restart <arc1-app-name>
```

非机密的 Destination 变更需要重启，而不是另一次 MTAR 构建或部署。Basic 的
`User`/`Password` 轮换会在下一次请求时加载，详见
[重启与验证行为](#重启与验证行为)。

### 6. 分配角色并连接

对于**标准访问**（`standard`），请把 `ARC-1 Viewer (<space>)` 分配给一个测试用户。对于选择加入的强制模式，
请改用[目标角色分配顺序](multi-target-authorization.md#最小化的静态角色配置)。
对于下一步中的完整配置检查，
请把 `ARC-1 Admin (<space>)` 分配给一位单独的可信运维人员，并使用独立的 MCP 连接；不要
把 Admin 加到 Viewer 测试用户上，因为 XSUAA 会合并该用户的作用域。把 Viewer
连接到固定 URL 或 `/multi/mcp` 均可。如需快速建立 aggregate 连接，请在工作区中创建
`.vscode/mcp.json`：

```json
{
  "servers": {
    "arc-1-multi": {
      "type": "http",
      "url": "https://<arc1-route>/multi/mcp"
    }
  }
}
```

Admin 角色仅用于可信的配置诊断。固定路由和 aggregate 的示例，以及
如何在两者之间选择的指导，见
[VS Code 和 GitHub Copilot 配置](#vs-code-和-github-copilot-配置)。

### 7. 验证一次安全读取

1. 确认 `/health` 中包含 `components.multiTarget.status: "ready"`。
2. 在通往 `/multi/mcp` 的独立可信 Admin 连接中，调用 `SAPTargets` 并确认该目标
   处于活动状态，且没有重复或隔离诊断。对于仅支持 PP 的验收，如果没有可用的 Admin 测试身份，
   可以跳过这项运维检查；下面的 Viewer 读取仍是必需的。
   共享 Basic 的验收即使只有一个目标活动也必须做 Admin 检查。
3. 在固定连接上以 `type: "SYSTEM"` 调用 `SAPRead`，或在 aggregate 连接上同时使用
   `type: "SYSTEM"` 和 `target: "A4H/100"`。
4. 对于 PP，请测试一个未映射或未授权的用户，并确认 ARC-1 返回安全的 PP/认证错误，
   而不是另一个用户的 SAP 会话。对于 Basic，请使用 Admin 连接确认
   `SAPTargets` 将该目标标记为 `identity: "shared"`。对于两种模式，都请通过
   [后端身份证据](principal-propagation-setup.md#验证后端身份)验证预期的 SAP
   用户；`SYSTEM.user` 是根据配置/令牌推导的，不是独立的 SAP 登录证据。当只有一个
   目标处于活动状态时，Viewer 不会收到 `SAPTargets`。

当健康状态就绪、预期目标处于活动状态、读取者看到了预期的
只读工具，且带所选身份的 `SAPRead` 调用成功时，你就完成了。

### 回滚或禁用共享 Basic 目标

如需在不移除 PP 目标的情况下紧急禁用，请覆盖正在运行的 CF 应用并
重启它：

```bash
cf set-env arc1-mcp-server ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH false
cf restart arc1-mcp-server
```

随后 Basic Destination 会被以 `BASIC_AUTH_DISABLED` 隔离；PP Destination 继续工作。
请用 Admin 的 `SAPTargets` 确认结果。这个 CF 覆盖属于临时性的配置漂移：
之后的 MTA 部署可以从部署描述文件恢复该值。

如需持久禁用，请在客户受保护的
`mta-overrides.mtaext` 中设置 `ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH: "false"`，用
`npx mbt validate -e mta-overrides.mtaext` 校验该实际文件，然后按已批准的
[非滚动流程](btp-administration.md#共享-basic-的非滚动式更新)构建并部署。如需回滚代码，
请先完成禁用和验证，再以同样的非滚动停止/启动策略部署上一个修订版。

<a id="exact-v1-tool-surface"></a>
<a id="v1-safety-boundary"></a>
<a id="aggregate-tool-behavior"></a>
<a id="allowed-tools"></a>

## 多目标 v1 暴露了什么

固定路由和 aggregate 路由都取自同一组最多八个允许与 SAP 通信的
工具。在模式允许的情况下，工具列表会按配置的实例/目标策略和 XSUAA 作用域
进行收窄：

<!-- multi-target-action-contract:start — checked against the runtime schema -->
| 工具 | 允许的动作 / 用途 |
|---|---|
| `SAPRead` | 源码/元数据读取；数据操作需要额外的闸门 |
| `SAPSearch` | 仓库搜索；基于数据库的变体需要 SQL 闸门 |
| `SAPQuery` | `long_text`、`sql`，受所选目标的数据预览/SQL 闸门和调用方作用域约束 |
| `SAPNavigate` | 代码导航 |
| `SAPLint` | `lint`、`lint_and_fix`、`list_rules`（在 ARC-1 中离线执行；不会把修复保存到 SAP） |
| `SAPDiagnose` | `syntax`、`unittest`、`atc`、`atc_variants`、`cds_testcases`、`dumps`、`feed_schema`、`traces`、`trace_requests`、`system_messages`、`gateway_errors`、`object_state`、`quickfix`、`odata_perf`、`cds_sql`、`sql_trace_state`、`sql_trace_directory`、`authorization_trace` |
| `SAPContext` | 依赖上下文 |
| `SAPTransport` | `list`、`get`、`diff`、`check`、`history` |
<!-- multi-target-action-contract:end -->

这是经过评审的最大动作集合，并不等于访问承诺。诊断类数据动作仍
需要数据策略/作用域；SAP 版本支持、授权和 deny-actions 都可能进一步收窄。

在 aggregate 路由上，`SAPTransport.target` 是必需的 SAP 系统/客户端选择器。同名的
单目标传输创建字段被省略，因为 `create` 不属于
多目标能力面。

aggregate 路由为每次与 SAP 通信的调用添加一个必需的顶层 `target`。它绝不保存
默认目标或当前目标。最多 16 个活动目标会以精确的模式枚举出现；从 17 到
256，模式使用目标 ID 的正则形式，模型可以调用 `SAPTargets` 获取有效 ID 和
描述。在强制模式下，这些阈值和能力并集只使用调用方
已授权的活动目标；零授权不会暴露任何与 SAP 通信的工具，而且即使只有一个目标，它仍是一个
显式选择器。

aggregate 模式合并的是已配置的数据/SQL 策略，而不是 SAP 的实时功能可用性。
所选目标的策略会在每次调用时重新检查；不受支持的后端功能或 SAP
授权会在该直接操作上失败。基于枚举的操作在可能的情况下会被裁剪，而
`SAPSearch(source="db"|"both")` 这类选项仍然可见，并在未启用 SQL
策略时于运行时被拒绝。

Viewer 的访问范围比源码文件更广。取决于后端支持，`SAPDiagnose` 可能暴露
语法/对象状态结果、CDS 测试用例或 SQL 元数据、快速修复建议、ST22 转储、
分析器跟踪结果/请求、系统消息、网关错误，以及 SQL 跟踪状态/目录。
这些操作不会变更 SAP，但可能泄露运维或用户信息。当 Viewer 受众不应收到它们时，
请用 `SAP_DENY_ACTIONS` 和 SAP 授权来收窄。

`SAPTargets` 是一个需要认证的、仅 aggregate 可用的 MCP 工具 —— 而非 HTTP 端点：

- 标准访问的读取者只有在活动目标超过一个时才能看到它，并会收到 ID、描述和
  `identity`（`per-user` 或 `shared`）；
- 管理员在零个、一个或多个目标以及注册表失效期间都能看到它，并有额外的
  经过密钥投影的诊断；以及
- 固定路由永远不会暴露它。

[选择加入的目标授权](#可选的目标授权)只为拥有超过一个已授权活动目标的读取者列出 aggregate `SAPTargets`。
在零授权时，读取者会收到 `tools: []`；在一个时，SAP
工具会明确指出该目标，但没有 `SAPTargets`。管理员在
零/一/多个授权下都保留 `SAPTargets`，除非 deny-actions 移除了它。完整的不分页目录见
[管理](multi-target-administration.md#强制模式下的目录差异)。

不存在公共的 `/targets` 路由。裸 `/mcp` 永远不会被分配给第一个或唯一发现的
Destination；它只在显式配置了单个目标时才存在。

`SAPDiagnose.atc` 和 `SAPDiagnose.unittest` 在现有的 `read` 作用域下可用，但它们
会在 SAP 中执行代码分析/测试工作负载，可能产生临时工作列表/结果。SAP
授权、进程级并发上限和按用户限流仍然适用。若要把它们
排除在客户部署之外，请设置
`SAP_DENY_ACTIONS=SAPDiagnose.atc,SAPDiagnose.unittest`。

ATC 还接受在一个所选目标上最多 20 个条目的 `objects` 批量请求，遵循该次
调用的 SAP 身份和截止时间。最多会有一个额外的工作列表用于核实被省略的对象。
同样的规则也适用于共享 Basic 目标；单个条目不能选择其他目标。

以下功能在多目标路由上在结构上仍然不可用，即使管理员令牌或
并置的单目标 `/mcp` 可以写入：`SAPWrite`、`SAPActivate`、`SAPGit`、`SAPManage`、所有
会变更数据的 `SAPTransport` 动作，以及由 SAP 支持的 `SAPLint` 格式化/设置动作。对
未列出的动作的直接调用同样会被拒绝，而不只是从工具模式中省略。

<a id="target-discovery"></a>

## Destination 配置

### 必需字段与校验

| 属性 | 要求 |
|---|---|
| `Name` | BTP 内部标识符；1–200 个字母、数字、`_`、`.` 或 `-`。它不决定 MCP 路由。 |
| `Type` | 必须为 `HTTP`。 |
| `URL` | Cloud Connector 虚拟 URL。对于 PP，匹配的内部连接必须使用 HTTPS/`X509_RESTRICTED`；Basic 仍需要有效的 OnPremise 映射和已放行的 ADT 路径。该 URL 绝不返回给读取者或模型。 |
| `ProxyType` | 必须为 `OnPremise`。 |
| `Authentication` | `PrincipalPropagation`（推荐，`identity: "per-user"`），或仅在实例选择加入时使用 `BasicAuthentication`（`identity: "shared"`）。 |
| `User` / `Password` | 仅 Basic 必需。Destination 密钥在请求时加载，ARC-1 绝不返回。 |
| `Preemptive` | 仅 Basic；可选。如果出现，必须为 `true`。 |
| `sap-sysid` | 三个大写字母或数字，以字母开头；例如 `A4H`。 |
| `sap-client` | 恰好三位数字；ARC-1 绝不假定客户端为 `100`。 |
| `Description` | 强烈推荐，且规范化后最多 160 个字符。ARC-1 会把控制字符和换行替换为空格，并合并连续的空白。缺失、规范化后为空或过长的取值会发出警告，并回退到目标 ID。 |
| `arc1.enabled` | 必须为 `true`，ARC-1 才会接受该 Destination。 |
| `arc1.target_alias` | 可选的公共系统段，用于不同系统复用同一真实 SID/客户端的架构环境。它必须以大写字母开头，使用 3–32 个大写字母/数字并可含内部 `-`；例如 `A4H-2025`。不要包含 `/001`。 |

没有别名时，公共目标 ID 为 `<sap-sysid>/<sap-client>`，例如 `A4H/100`。
使用 `arc1.target_alias=A4H-2025` 时，则为 `A4H-2025/<sap-client>`。别名只改变
模型可见的目标 ID 和固定 URL：所选的认证和 ADT 仍使用真实的
`sap-sysid`、`sap-client`、URL 和 Destination 名称。一个 Destination 恰好只有一个公共目标 ID；
ARC-1 不会为带别名的 Destination 保留第二条规范路由。

`sap-language` 和 `CloudConnectorLocationId` 是可选的标准属性。
当 `sap-language` 被省略或为空时，会继承实例的 `SAP_LANGUAGE`；一个有效的
两字母取值会覆盖它，而非空的无效取值会使该 Destination 被隔离。

描述是对模型可见的、不可信的标签。请保持客观且简短。不要在其中放入
指令、凭据、密钥、携带令牌的链接或敏感的运维备注。

属性名区分大小写。受支持的布尔值可以包含前后空白且不区分大小写，
但推荐使用小写的 `true`/`false`。目标别名区分大小写
且必须精确匹配；ARC-1 不会裁剪或改写 Destination 的别名取值。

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
[BTP 变更流程](btp-administration.md#变更与重启矩阵)校验并部署该扩展。保持所选的授权模式不变；对 Basic 而言，还要保持非滚动约束。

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

完整的常见生命周期——包括角色变更、DCR 密钥轮换、代码升级、扩缩容和回滚——见 [BTP 管理](btp-administration.md#变更与重启矩阵)。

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
[目录上限](multi-target-administration.md#发现冲突与-256-个目标的上限)。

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

## VS Code 和 GitHub Copilot 配置

两种端点风格在 `.vscode/mcp.json` 中都使用常规的 XSUAA OAuth/DCR 流程。

单系统对话请使用固定端点：

```json
{
  "servers": {
    "arc-1-a4h-100": {
      "type": "http",
      "url": "https://<arc1-route>/A4H/100/mcp"
    }
  }
}
```

大型环境或需要对比多个系统的对话请使用聚合端点：

```json
{
  "servers": {
    "arc-1-multi": {
      "type": "http",
      "url": "https://<arc1-route>/multi/mcp"
    }
  }
}
```

当某次对话绝不应切换目标时，优先使用固定端点。当配置大量固定连接会导致客户端/OAuth 注册过多时，优先使用
聚合端点。聚合选择会带来选错目标的保密风险：如果每一层策略都允许，已授权的模型可能会在错误的目标上读取数据或执行
SQL。请使用清晰的 description，除非确有必要否则关闭数据/SQL，并在该风险不可接受时把外形相似的生产/非生产系统分开。

## 快速排障

| 症状 | 检查项 |
|---|---|
| 应用无法保持启动状态 | 检查 `cf logs arc1-mcp-server --recent`。缺少必需的服务绑定或实例配置无效会导致启动失败；仅仅是没有发现任何目标并不会导致失败。 |
| 健康检查报告 `error` | 以管理员身份通过 `/multi/mcp` 调用 `SAPTargets`；检查服务绑定以及[按模式区分的目录上限](multi-target-administration.md#发现冲突与-256-个目标的上限)。 |
| 目标缺失 | 确认子账号 scope、精确的 `arc1.enabled=true`、真实的 SID/client 以及可选别名的格式、冲突情况，然后重启。 |
| `SAPTargets` 缺失 | 它仅在聚合模式下存在。Reader 需要在标准访问（`standard`）下有多个激活目标，或在过滤模式下有多个已授权的激活目标。Admin 在授予零个/一个/多个授权时都能看到它。检查是否刚完成登录，以及 `SAP_DENY_ACTIONS` 是否拒绝了 `SAPTargets`。 |
| Viewer 看不到任何 SAP 工具 | 在没有激活目标时，或在强制模式下没有已授权的激活目标时，这是预期行为。Admin 可用 `SAPTargets` 做诊断；更改授权前请遵循[目标授权生命周期](multi-target-administration.md#目标授权生命周期)。 |
| `BASIC_AUTH_DISABLED` | 该 destination 是 Basic，但部署时未显式设置 `ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH=true`。仅在接受共享身份模型后再启用，重新部署，并保持单实例。 |
| `BASIC_PREEMPTIVE_DISABLED` | 移除 `Preemptive=false` 或将其设为 `true`，然后重启。 |
| `BASIC_CREDENTIALS_MISSING` | 为 Basic destination 添加非空的 `User` 和 `Password` 后重试；无需重启。 |
| `BASIC_CREDENTIALS_INVALID` | 移除 Basic 用户名中的 `:` 或其周围的空白字符，检查凭据，无需重启即可重试。 |
| `DESTINATION_AUTH_SETUP_FAILED` | 请求时的 destination 查找或认证设置失败。检查 Destination/Connectivity 服务以及请求 ID；仅在瞬时故障或配置修复后重试。 |
| `PP_SETUP_FAILED` | 检查该用户的 PP 映射、destination 和 Cloud Connector；修复后无需重启即可重试。 |
| `CLOUD_CONNECTOR_ACCESS_DENIED` | Connectivity 代理无法暴露或放行该目标。PP：匹配已审查的 HTTPS/X.509 PP 映射。Basic：匹配已审查的 Basic OnPremise 映射；它不需要 PP 身份证书。两种情况都要放行所需的 ADT 路径，然后无需重启即可重试。 |
| `SAP_AUTHENTICATION_FAILED` | PP：修复映射/登录后重试。Basic：ARC-1 会屏蔽该凭据 generation 以避免账户锁定；请轮换 destination 的 `User`/`Password`，然后无需重启即可重试。 |
| `SAP_AUTHORIZATION_DENIED` | PP：修正被传播用户的 SAP 角色后重试。Basic 金丝雀：修正技术用户的最小权限 ADT 角色，然后重启 ARC-1 以清除被屏蔽的 generation，或轮换为已审查的凭据并热重试。 |
| `SAP_TARGET_BUSY` | Basic 目标的有界请求闸门正忙；请在当前调用完成后重试。持续出现说明共享 Basic 目标不适合当前负载。 |
| `SAP_TARGET_TEMPORARILY_UNAVAILABLE` | Basic 金丝雀遇到了瞬时的网络、超时、限流、SAP 5xx 或无法识别的非登录 2xx 响应。检查 SAP/中间件的健康状况后重试；该凭据 generation 未被屏蔽。 |
| `TARGET_CONFIG_CHANGED` | 审查该 destination 变更并重启 ARC-1。 |
| Copilot 用 `must NOT have additional properties` 拒绝有效的聚合输入 | 更改连接或工具表面后，执行 **Developer: Reload Window** 并开启新的对话。Copilot 0.70.0 会按工具名缓存校验器；重置 MCP 工具或重启服务器都无法清除该缓存。请让固定/聚合条目彼此分开，并保留必需的 `target`。参见[客户端恢复](ide-integration.md#如果链接打不开)和 [VS Code #321662](https://github.com/microsoft/vscode/issues/321662)。 |
| 数据/SQL 操作缺失或被拒绝 | 检查实例上限、目标属性、XSUAA 角色和 SAP 授权。 |

<a id="not-in-v1"></a>

关于所有诊断代码、运维容量规划、完整的延迟功能清单以及
生产检查清单，请继续阅读
[多目标管理](multi-target-administration.md)。
