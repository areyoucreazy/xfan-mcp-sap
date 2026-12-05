# 认证概览

ARC-1 有两个相互独立又彼此配合的认证关注点：

1. **MCP 客户端 → ARC-1**：AI 客户端（Claude、Cursor、Copilot Studio）如何向 ARC-1 证明自己的身份？
2. **ARC-1 → SAP**：ARC-1 如何向 SAP 系统认证？

这是两个分开的层次。请从下面的矩阵中选择受支持的组合；某些 SAP 认证模式无法共存。本指南帮助你了解可选方案、选出正确的组合，并找到详细的配置说明。

关于用户认证之后**能做什么**（scopes、角色、安全控制），请参见[授权与角色](authorization.md)。

```
┌─────────────┐      MCP Client Auth       ┌─────────┐      SAP Auth        ┌─────────────┐
│  AI Client  │ ──────────────────────────► │  ARC-1  │ ──────────────────► │ SAP System  │
│  (Claude,   │  API Key, OIDC/JWT,        │  Server │  Basic Auth,        │ (ABAP, BTP) │
│   Cursor)   │  or XSUAA OAuth            │         │  Service Key,       │             │
└─────────────┘                            └─────────┘  Destination, or PP └─────────────┘
```

---

## 选择你的方案

### 快速决策指南

启动后，检查服务器的第一行 INFO 日志：`auth: MCP=[...] SAP=[...]`。这是当前生效配置的最权威摘要。

| 你的情况 | MCP 客户端 → ARC-1 | ARC-1 → SAP | 配置指南 |
|----------------|-------------------|-------------|-------------|
| **本地开发**（单用户，`npx`） | 无需 | Basic Auth | [快速上手](quickstart.md) |
| **本地开发 + 仅 RFC/SAProuter 访问** | 无需 | 本地 ADT-to-RFC 桥接 | [本地桥接](#本地-adt-to-rfc-桥接仅支持-rfcsaprouter-的本地系统) |
| **共享服务器**（团队，快速起步） | API Key | Basic Auth | [API Key 配置](api-key-setup.md) |
| **团队服务器**（基于角色的访问） | 多个 API Key | Basic Auth | [API Key 配置](api-key-setup.md) |
| **企业级**（按用户身份） | OIDC / JWT | Basic Auth（共享用户） | [OAuth / JWT 配置](oauth-jwt-setup.md) |
| **企业级 + SAP 审计日志** | OIDC / JWT | Principal Propagation | [OAuth / JWT](oauth-jwt-setup.md) + [PP 配置](principal-propagation-setup.md) |
| **BTP Cloud Foundry + 本地部署 SAP，按用户身份** | XSUAA OAuth | 经由 Destination Service / Cloud Connector 的 Principal Propagation | [BTP 部署](btp-cloud-foundry-deployment.md) — 单一 PP profile |
| **BTP Cloud Foundry + 本地部署 SAP，共享身份** | XSUAA OAuth | 经由 Cloud Connector 的 Basic destination | [BTP 部署](btp-cloud-foundry-deployment.md) — 单一 Basic profile |
| **BTP CF 多目标只读网关** | XSUAA OAuth | Principal Propagation（推荐），在 PP 不可用的目标上显式使用共享 Basic destination | [多系统配置](multi-target-setup.md) |
| **BTP Cloud Foundry + BTP ABAP Environment** | XSUAA OAuth | 按用户 destination（`OAuth2UserTokenExchange`） | [BTP ABAP 配置](btp-abap-environment.md) |
| **BTP ABAP Environment**（本地） | 无需（stdio） | 服务密钥浏览器 OAuth | [BTP ABAP 配置](btp-abap-environment.md) |

### 推荐：每个实例只用一种 SAP 身份模型

在生产环境中，推荐的基线做法是让每个 ARC-1 实例只使用一种 SAP 身份模型：

- **按用户实例：** XSUAA/OIDC JWT + `SAP_PP_ENABLED=true` + 显式设置 `SAP_PP_STRICT=true`。
  在这种拓扑下，每次工具调用都以被传播的自然人身份到达 SAP。
- **自动化/共享实例：** API key + `SAP_PP_ENABLED=false` + 一个专用的、权限最小化的
  技术型 SAP 用户或 destination。为它单独设定安全上限、程序包白名单和路由。

PP 和 API key 也可以在同一个受完全支持的实例中共存。显式设置 `SAP_PP_STRICT=false`；
JWT 调用走 PP，API key 调用走共享的技术型 SAP 身份。如果更希望有更清晰的审计、授权、
运维归属和凭据边界，仍建议使用分开的实例，但分离并非强制要求。

实验性的多目标模式有一处单独评审过的共享身份例外：一个受 XSUAA 保护的应用可以同时包含
严格 PP 目标和显式启用的 Basic destination。每个目标保持一种固定的身份模式；Basic
永远不会替代失败的 PP。Basic 目标被标记为 `shared`，要求
`ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH=true`，并且必须恰好只有一个 CF 应用实例且采用
非滚动部署。参见[多系统配置](multi-target-setup.md)和[多目标管理](multi-target-administration.md)。

### 需要考虑什么

**有多少用户？**

- **单用户**（本地开发）：不需要 MCP 客户端认证。对 SAP 使用 Basic Auth。
- **小团队**（共享服务器）：API Key 最简单。如需区分角色，使用[多个 API key](api-key-setup.md#多-key-配置基于角色的访问)并为每个 key 配置 profile。
- **企业级**（用户多、有合规要求）：使用 OIDC 或 XSUAA。按用户 token 可启用按用户的 [scopes 和角色](authorization.md)。

**你是否需要按用户的 SAP 身份？**

- **不需要**（大多数场景）：ARC-1 以单个共享用户连接 SAP。配置更简单，但所有操作在日志中都显示为同一个 SAP 用户。
- **需要**（审计、合规）：使用按用户的 BTP Destination 路径。对本地部署的 SAP，这意味着经由 Connectivity Service + Cloud Connector 做 [Principal Propagation](principal-propagation-setup.md)。对 BTP ABAP Environment，按 [BTP ABAP 配置](btp-abap-environment.md)所述使用 `OAuth2UserTokenExchange`。每个 MCP 用户都映射到各自对应的 SAP 用户。

**ARC-1 运行在哪里？**

- **本地**（npx、npm）：MCP 客户端通过 stdio 连接。无需网络认证。
- **远程服务器 / Docker**：MCP 客户端通过 HTTP 连接。需要 MCP 客户端认证（API Key 或 OIDC）。
- **SAP BTP Cloud Foundry**：XSUAA 负责 MCP 客户端认证。Destination Service 以及（对本地部署系统而言）Connectivity Service / Cloud Connector 负责 SAP 连通性。

---

## MCP 客户端认证（客户端 → ARC-1）

这些方法决定 ARC-1 以 HTTP 服务器方式运行时谁能与它通信。本地 stdio 连接不需要。

### 无认证（本地 / stdio）

在本地通过 `npx` 或 `npm` 使用 ARC-1 时，MCP 客户端通过 stdio（标准输入/输出）连接。不需要网络认证 —— 安全性依赖于用户操作系统的访问控制。

**优点：** 零配置，开箱即用。
**缺点：** 没有按用户身份。没有授权 scope —— 只适用[服务器上限](authorization.md#在哪里设置)。
**何时使用：** 本地开发、个人使用。

### API Key

一个共享的密钥 token。配置简单，不需要外部 IdP。支持**多个 key 及其各自的 profile**，用于基于角色的访问控制。

**优点：** 最简单的服务器认证。适配任何 MCP 客户端。不需要 IdP。按 key 的 profile 无需外部认证提供方即可实现基于角色的访问。
**缺点：** key 标识的是角色而非具体用户。没有按用户的 SAP 审计日志。轮换 key 需要更新客户端。
**何时使用：** 中小团队、POC、VPN 后面的内部服务器。多 key 模式非常适合有 2–3 个访问层级的团队服务器。
**前置条件：** 生成随机 key，配置服务器和客户端。

**配置：** [API Key 配置](api-key-setup.md)

### OIDC / JWT（外部身份提供商）

通过任意 [OpenID Connect](https://openid.net/specs/openid-connect-core-1_0.html) 提供商（Microsoft Entra ID、Google、Okta、Keycloak、Auth0 等）做按用户认证。用户使用其企业身份登录。token 携带按用户的 [scopes](authorization.md#用户-scope)，用于细粒度授权。

**优点：** 按用户身份。按用户 scope。可对接现有的企业 IdP。标准协议。
**缺点：** 需要 OIDC 提供商。token 刷新取决于 MCP 客户端和提供商；ARC-1 负责校验所出示的 token。初始配置更复杂。
**何时使用：** 已有身份基础设施的企业部署。
**前置条件：** 一个已完成应用注册的 OIDC 提供商。在 IdP 中配置 scope 以匹配 ARC-1 的 scope 模型。

**配置：** [OAuth / JWT 配置](oauth-jwt-setup.md)

### XSUAA OAuth（SAP BTP）

SAP 自带的、面向 BTP 应用的 OAuth 服务。与 OIDC 类似，但使用的是 SAP 的 [Authorization and Trust Management Service](https://help.sap.com/docs/btp/sap-business-technology-platform/what-is-sap-authorization-and-trust-management-service)。Scopes 和角色在 BTP Cockpit 中管理。

**优点：** 原生 BTP 集成。Scopes 和角色在 BTP Cockpit 中管理。支持[角色集合](authorization.md#btp-xsuaa-角色模板)，便于用户管理。MCP 客户端可自动发现 OAuth 配置。
**缺点：** 仅在 BTP 上可用。配置比 API Key 更复杂。
**何时使用：** BTP Cloud Foundry 部署。
**前置条件：** 带有 XSUAA 服务实例的 BTP 子账户。

每次新的浏览器授权流程，在 XSUAA 登录之前都会先显示 ARC-1 的[客户端批准页](xsuaa-setup.md#客户端批准)，
即使已有 SSO 会话也一样。请核对未经验证的客户端名称、返回地址和所请求的权限。
正常的 token 刷新和 MCP 调用不会重复要求批准；相关指南会说明重新连接、多目标部署
和请求过期的情况。

**配置：** [XSUAA 配置](xsuaa-setup.md)

---

## SAP 认证（ARC-1 → SAP）

这些方法决定 ARC-1 如何向 SAP 系统证明自己的身份。

### Basic 认证

每个发往 SAP 的 HTTP 请求都带上用户名和密码。最简单的 SAP 认证方式。

**优点：** ARC-1 配置简单。适用于其 ADT ICF 服务接受所选客户端和用户的 HTTP Basic 的本地部署系统。
**缺点：** 凭据存储在配置中。所有 MCP 用户共用同一个 SAP 用户。没有按用户的审计日志。
**何时使用：** 本地开发，或明确接受共享用户的服务器。在 BTP CF 上，应把凭据放在 Basic destination 中，而不是应用配置里。Basic 不是 Principal Propagation 的兜底方案，也不是 BTP ABAP Environment 的常规路径。
**前置条件：** 一个具有相应权限的 SAP 用户（参见[授权与角色](authorization.md#一图看懂模型)）。

```bash
arc1 --url http://sap:50000 --user DEVELOPER --password secret
```

### Cookie 认证

复用浏览器会话的会话 cookie。适合一次性会话。

**优点：** 无需存储凭据。复用已有的浏览器会话。
**缺点：** cookie 会过期（通常 30 分钟）。需要手动操作。
**何时使用：** 利用已有的 SAP GUI/Fiori 会话进行快速的一次性会话。

```bash
arc1 --url http://sap:50000 --cookie-file cookies.txt
```

### 本地 ADT-to-RFC 桥接（仅支持 RFC/SAProuter 的本地系统）

ARC-1 通过 HTTP 讲 ADT。如果你的笔记本无法访问 SAP 的 ADT HTTP(S) 端点，但 Eclipse ADT 可以通过 RFC/SAProuter 工作，你可以运行一个本地桥接，它暴露一个回环 HTTP 端点，并通过 RFC 转发 ADT REST 请求。一个开源选项是 [`enricoandreoli/adt-rfc-bridge`](https://github.com/enricoandreoli/adt-rfc-bridge)，它通过 SAP 的 `SADT_REST_RFC_ENDPOINT` 转发请求。

**优点：** 让仅支持 HTTP 的本地 ADT 客户端能够对接仅支持 RFC/SAProuter 的系统。当 RFC ADT 路径已可用时，无需改动 ARC-1 代码，也无需在 SAP 侧安装任何东西。
**缺点：** 仅限本地的变通方案。需要 SAP NW RFC SDK + PyRFC。SAP 看到的是桥接中配置的 RFC 用户，而不是 ARC-1 传播的最终用户。在团队/企业部署中，它无法替代 BTP Destination Service、Cloud Connector 或 Principal Propagation。
**何时使用：** 单个本地开发者、直接的 ADT HTTP(S) 被阻断，且同一用户/客户端的 Eclipse ADT 已能通过 RFC/SAProuter 工作。

**配置：** 参见[详细 SAP 认证参考 -> 本地 ADT-to-RFC 桥接](#3-本地-adt-to-rfc-桥接本地-rfcsaprouter-变通方案)。

### OAuth2 / 服务密钥（BTP ABAP Environment，本地交互式）

在本地开发 SAP BTP ABAP Environment 时，ARC-1 可以使用服务密钥进行 OAuth2 认证。它会自动处理 token 生命周期（刷新、重试）。首次使用需要交互式的浏览器登录，并把回调绑定到本地回环地址，因此这不是部署/共享服务器路径。

**优点：** 安全的 OAuth 流程。自动刷新 token。适用于 BTP ABAP 系统。
**缺点：** 需要从 BTP Cockpit 获取服务密钥。首次使用需要交互式登录。
**何时使用：** 单个本地开发者通过 stdio 连接 BTP ABAP Environment（Steampunk）系统。
**前置条件：** 带服务密钥的 BTP ABAP 实例。参见 [BTP ABAP 配置](btp-abap-environment.md)。

```bash
arc1 --btp-service-key-file /path/to/service-key.json
```

### Principal Propagation / 按用户 Destination（按用户的 SAP 身份）

最完整的认证模型。每个 MCP 用户的身份通过 BTP Destination Service 流入 SAP，因此每个请求都以真实的 SAP 用户运行 —— 而不是共享的技术账号。对本地部署的 SAP，destination 路径使用 Connectivity Service + Cloud Connector 的 principal propagation。对 BTP ABAP Environment，destination 路径使用 `OAuth2UserTokenExchange` 并发送 ABAP 上下文 bearer token。

**优点：** 对基于 JWT 的调用提供按用户的 SAP 授权与审计。该请求路径上没有共享的 SAP 密码；单目标本地部署的启动 destination 仍需要单独的技术凭据。
**缺点：** 配置最复杂。本地部署需要 BTP + Cloud Connector + CERTRULE。BTP ABAP 需要正确配置的 OAuth user-token-exchange destination。客户端侧需要 JWT/XSUAA。
**何时使用：** 需要审计合规、按用户 SAP 授权或满足监管要求的企业部署。
**前置条件：** BTP Cloud Foundry 和 Destination Service。本地部署系统还需添加 Connectivity Service、Cloud Connector 以及 SAP 证书映射。

**配置：** [Principal Propagation 配置](principal-propagation-setup.md)

```
MCP Client ──XSUAA/OIDC JWT──► ARC-1 ──user token──► BTP Destination ──► SAP
```

> **本地部署：在 principal propagation 下创建程序包。** 传播过去的身份是一个
> 邮箱，而 ABAP 用户名（`XUBNAME`）只有 12 个字符。对每种对象类型，ARC-1
> 只需在创建请求体中省略"责任人"，SAP 会自动指定被传播的用户。
> 程序包创建是唯一的例外 —— SAP 在那里要求一个真实存在的用户名 ——
> 所以要显式传入：`SAPManage(action="create_package", …, responsible="<your SAP
> user name>")`。参见 [#636](https://github.com/arc-mcp/arc-1/issues/636)。

### BTP Destination Service

适用于通过集中管理的 destination 连接 SAP 系统的 BTP 部署。Destination Service 负责连接信息、凭据，并可选地负责按用户的 token 交换 / principal propagation。

**优点：** 集中化的连接管理。支持 Cloud Connector 的本地部署路由以及 BTP ABAP 的 `OAuth2UserTokenExchange`。
**缺点：** 仅限 BTP。本地部署路由还需要 Connectivity Service 和 Cloud Connector。
**何时使用：** 通过 Cloud Connector 连接本地部署 SAP，或通过 `ProxyType=Internet` 连接 BTP ABAP Environment 的 BTP Cloud Foundry 应用。
**前置条件：** BTP Destination Service 实例。仅本地部署目标才需要添加 Cloud Connector。

**配置：** [BTP Destination 配置](btp-destination-setup.md)

对于实验性的多目标 v1，仍推荐使用 PrincipalPropagation。只有在单独的、默认关闭的实例
上限下，才会接受 `Authentication=BasicAuthentication` 的 destination。XSUAA 仍然负责
认证自然人并施加 ARC-1 的 scope，但 SAP 看到的是该 destination 的共享技术用户。
Basic 目标保持不可变更，没有 PP/Basic 兜底，且要求只有一个 CF 应用实例，不允许
滚动/蓝绿重叠。Destination 凭据在请求时解析，ARC-1 绝不返回它们。
参见[多系统配置](multi-target-setup.md)。

---

## 常见组合

### 本地开发者

```
stdio (no MCP auth) → Basic Auth to SAP
```

最简单的配置。单用户。默认只读访问，或设置 `SAP_ALLOW_WRITES=true`（以及 `SAP_ALLOWED_PACKAGES='$TMP,Z*'`）以启用开发者写入。

### 带基于角色访问的团队服务器

```
API Keys with profiles (MCP auth) → Basic Auth to SAP
```

配置很快。为不同角色使用不同的 key（例如评审用 viewer key、开发用 developer key）。所有用户共用一个 SAP 用户。每个 key 都强制执行其 profile 的 scope 和安全限制。

### 带按用户控制的企业级

```
OIDC (MCP auth) → Basic Auth (shared SAP user)
```

按用户的 scope 控制每个人在 ARC-1 中能做什么，但所有请求使用同一个 SAP 用户。当不需要按用户的 SAP 身份时，这是合适的选择。

### 带完整审计日志的企业级

```
OIDC or XSUAA (MCP auth) → Principal Propagation (per-user SAP identity)
```

黄金标准。ARC-1 中按用户的 scope + 按用户的 SAP 授权 + 完整审计日志。本地部署目标需要 BTP + Cloud Connector 配置；BTP ABAP 目标使用云到云的 `OAuth2UserTokenExchange` destination。

### BTP Cloud Foundry（生产环境）

```
XSUAA (MCP auth) → BTP Destination Service → Cloud Connector → On-premise SAP
```

完整的 BTP 技术栈。角色集合在 BTP Cockpit 中管理。PP 可选，但为满足审计合规建议启用。

### BTP Cloud Foundry + BTP ABAP Environment

```
XSUAA (MCP auth) → BTP Destination Service (OAuth2UserTokenExchange) → BTP ABAP Environment
```

无头、原生 BTP 的配置。不需要 Cloud Connector。该 destination 用用户的 XSUAA token 换取 ABAP bearer token，因此 SAP 侧的授权按用户生效。

---

## 配置指南

| 指南 | 涵盖内容 |
|-------|---------------|
| [API Key 配置](api-key-setup.md) | MCP 客户端的共享 token 认证 |
| [OAuth / JWT 配置](oauth-jwt-setup.md) | 按用户的 OIDC 认证（Microsoft Entra ID、Okta、Keycloak） |
| [XSUAA 配置](xsuaa-setup.md) | 带角色集合的 SAP BTP OAuth |
| [Principal Propagation 配置](principal-propagation-setup.md) | 经由 Cloud Connector 的按用户 SAP 身份 |
| [BTP Destination 配置](btp-destination-setup.md) | BTP 到本地部署 SAP 的连通性 |
| [BTP ABAP Environment](btp-abap-environment.md) | BTP ABAP 的本地服务密钥 OAuth 和已部署的按用户 destination 配置 |
| [认证测试流程](auth-test-process.md) | 每种认证方式的验证清单 |
| [授权与角色](authorization.md) | Scopes、角色、安全配置 |

---

## 详细 SAP 认证参考

以下各节提供每种 SAP 认证方式的配置细节。对大多数用户来说，上面的配置指南已经够用 —— 本参考用于高级配置或排障。

---

## 1. Basic 认证

最简单的方式。每个 HTTP 请求都带上用户名和密码。

```bash
# CLI flags
arc1 --url https://sap-host:443 --user DEVELOPER --password 'ABAPtr2023#00'

# Environment variables
export SAP_URL=https://sap-host:443
export SAP_USER=DEVELOPER
export SAP_PASSWORD='ABAPtr2023#00'
arc1

# .env file (auto-loaded)
SAP_URL=https://sap-host:443
SAP_USER=DEVELOPER
SAP_PASSWORD='ABAPtr2023#00'
```

**何时使用：** 本地开发、沙箱系统、带密钥的 CI/CD 流水线。
**安全性：** 密码在配置/环境中是明文。不适用于生产环境的多用户部署。

---

## 2. Cookie 认证

复用浏览器会话的会话 cookie（MYSAPSSO2、SAP_SESSIONID）。

```bash
# From a cookie file (Netscape format or key=value)
arc1 --url https://sap-host:443 --cookie-file cookies.txt

# From a cookie string
arc1 --url https://sap-host:443 --cookie-string "MYSAPSSO2=abc123; SAP_SESSIONID_A4H_001=xyz"
```

**何时使用：** 你手头有浏览器 cookie 的一次性会话。
**安全性：** 会话 cookie 会过期（通常 30 分钟）。无法规模化。

---

## 3. 本地 ADT-to-RFC 桥接（本地 RFC/SAProuter 变通方案）

ARC-1 通常把 ADT REST 请求直接发往 SAP 的 HTTP(S) 端点（`/sap/bc/adt/...`）。某些本地/客户网络允许通过 RFC/SAProuter 使用 Eclipse ADT，但不允许到 SAP ICM 端口的原始 HTTP(S) 路由。在这种情况下，你可以运行一个本地 ADT-to-RFC 桥接，并把 ARC-1 指向该桥接的 localhost URL。

一个开源选项是 [`enricoandreoli/adt-rfc-bridge`](https://github.com/enricoandreoli/adt-rfc-bridge)。它在 `127.0.0.1` 上接受常规的 ADT HTTP 请求，通过 PyRFC 经由 `SADT_REST_RFC_ENDPOINT` 转发，并把响应转换回 HTTP。

仅在以下条件全部成立时使用：

- 直接访问 SAP 的 ADT HTTP(S) 被阻断或不可用。
- 本地的 RFC/SAProuter 访问可用。
- 同一 SAP 用户和客户端的 Eclipse ADT 已经可以工作。
- 你是在本地为一个用户运行 ARC-1。

常规部署不需要这个。如果 ARC-1 作为托管服务器运行，优先使用 BTP Destination Service + Cloud Connector，并在 SAP 必须看到真实最终用户时使用 Principal Propagation。

### 桥接启动

按照桥接的 README 安装和配置。桥接使用 `RFC_*` 变量进行真实的 SAP RFC 登录，例如：

```bash
BRIDGE_PORT=8410
RFC_ASHOST=10.0.0.1
RFC_SYSNR=00
RFC_CLIENT=100
RFC_USER=YOUR_USER
RFC_PASSWD=YOUR_PASS
RFC_SAPROUTER=/H/router.example.com/S/3299
export BRIDGE_PORT RFC_ASHOST RFC_SYSNR RFC_CLIENT RFC_USER RFC_PASSWD RFC_SAPROUTER
python adt_rfc_bridge.py
```

然后把 ARC-1 指向该桥接：

```bash
SAP_URL=http://127.0.0.1:8410
SAP_USER=YOUR_USER
SAP_PASSWORD=YOUR_PASS
SAP_CLIENT=100
export SAP_URL SAP_USER SAP_PASSWORD SAP_CLIENT
export ARC1_MAX_CONCURRENT=1
arc1
```

对于 Claude Desktop，在 `env` 块中使用同样的 `SAP_URL` 值：

```json
{
  "mcpServers": {
    "sap": {
      "command": "npx",
      "args": ["-y", "arc-1@latest"],
      "env": {
        "SAP_URL": "http://127.0.0.1:8410",
        "SAP_USER": "YOUR_USER",
        "SAP_PASSWORD": "YOUR_PASS",
        "SAP_CLIENT": "100",
        "ARC1_MAX_CONCURRENT": "1"
      }
    }
  }
}
```

**安全性与行为说明：**

- ARC-1 的安全闸门依然生效：写入、SQL、表预览、传输和程序包白名单仍需显式启用。
- SAP 看到的是桥接中配置的 RFC 用户。这不是 ARC-1 的 Principal Propagation。
- 每个 SAP 用户/客户端/端口运行一个桥接。
- 桥接文档说明它使用无状态的 RFC 调用，无法保留每一种 ADT 锁/写入/激活流程。请把这条路径上的 ARC-1 写入视为未经验证；有状态操作请使用直接的 HTTPS 或 Eclipse。
- 让桥接只绑定 `127.0.0.1`；不要把它暴露为共享服务。
- 推荐 `ARC1_MAX_CONCURRENT=1`，因为该桥接复用一条串行化的 RFC 连接。
- SAP 用户需要 `SADT_REST_RFC_ENDPOINT` 的 RFC 授权，以及常规的 ADT 资源授权。

---

## 4. BTP ABAP Environment（本地服务密钥 + 浏览器 OAuth）

适用于本地 SAP BTP ABAP Environment 开发。ARC-1 使用服务密钥走 OAuth2 Authorization Code 流程，配合交互式浏览器登录。对于已部署的 BTP CF 服务器，请使用 [BTP ABAP Environment](btp-abap-environment.md#推荐带按用户-destination-的-btp-部署) 中的按用户 destination 配置。

### 从服务密钥文件读取

```bash
arc1 --btp-service-key-file /path/to/service-key.json
```

或者内联传入：

```bash
arc1 --btp-service-key '{"uaa":{"url":"...","clientid":"...","clientsecret":"..."},"url":"https://..."}'
```

服务密钥 JSON 从 SAP BTP Cockpit 下载，长这样：

```json
{
  "url": "https://my-system.abap.eu10.hana.ondemand.com",
  "systemid": "DEV",
  "uaa": {
    "url": "https://my-tenant.authentication.eu10.hana.ondemand.com",
    "clientid": "sb-clone-abc123",
    "clientsecret": "secret-value"
  }
}
```

**Token 生命周期：** ARC-1 会打开浏览器完成初次 OAuth 登录，然后在内存中自动缓存并刷新 token。

**参考：**
- [SAP BTP：创建服务密钥](https://help.sap.com/docs/btp/sap-business-technology-platform/creating-service-keys)
- [BTP ABAP Environment 配置](btp-abap-environment.md)

---

## 5. BTP Destination Service

适用于通过 Cloud Connector 连接本地部署 SAP 系统，或通过 `OAuth2UserTokenExchange` 连接 BTP ABAP Environment 的 BTP Cloud Foundry 部署。

```bash
export SAP_BTP_DESTINATION=SAP_TRIAL
```

Destination Service 负责连接信息、凭据、Cloud Connector Principal Propagation，以及 BTP ABAP 的 `OAuth2UserTokenExchange` destination。参见 [BTP Destination 配置](btp-destination-setup.md)。

---

## 6. 按用户 Destination（BTP Destination）

通过 BTP Destination Service 为经过 JWT 认证的用户提供按用户的 SAP 身份。

```bash
export SAP_BTP_DESTINATION=SAP_TRIAL
export SAP_BTP_PP_DESTINATION=SAP_TRIAL_PP
export SAP_PP_ENABLED=true
export SAP_PP_STRICT=true
```

**工作原理：** ARC-1 把用户的 JWT 传给 BTP Destination Service，后者解析出按用户的 destination。对本地部署的 SAP，Cloud Connector 通过客户端证书传播用户身份，SAP 再通过 CERTRULE / VUSREXTID 把该证书映射为一个 SAP 用户。对 BTP ABAP Environment，该 destination 用用户 token 换取 ABAP bearer token。

**兜底行为：**
- JWT 的 PP 失败总是直接报错，不回退到共享客户端
- 推荐的显式 `SAP_PP_STRICT=true` 会拒绝 API key / 非 JWT 的工具调用
- 显式的 `SAP_PP_STRICT=false` 会启用受支持的混合模式，但并不启用 JWT 兜底；
  仍建议使用分开的实例，而不是强制要求

本地部署的 Cloud Connector 配置参见 [Principal Propagation 配置](principal-propagation-setup.md)，云到云的 `OAuth2UserTokenExchange` 配置参见 [BTP ABAP Environment](btp-abap-environment.md#推荐带按用户-destination-的-btp-部署)。

---

## 自定义 TLS 信任

当 SAP 系统使用由内部 CA（非 Let's Encrypt 这类公共 CA）签发的 TLS 服务器证书时，
通过 `NODE_EXTRA_CA_CERTS` 添加该 CA 证书。在隔离的开发测试中，`--insecure true` 会
关闭 SAP 连接上的校验；它不会改变 OIDC issuer/JWKS 的信任关系。

```bash
# Skip TLS verification (development only)
arc1 --url https://sap-host:443 --user DEV --password pass --insecure true

# Mount custom CA (production)
NODE_EXTRA_CA_CERTS=/path/to/internal-ca.crt arc1 --url https://sap-host:443 ...
```

---

## 禁用 SAML（高级，需显式启用）

有些本地部署的 AS ABAP 系统把 SAML 配置为默认的 ICF 认证方式，即使 Basic / cookie
认证同样可用。ARC-1 可以通过请求头（首选）或 URL 查询参数，要求 SAP 跳过
SAML 重定向：

```bash
export SAP_DISABLE_SAML=true
```

设置后，每个 ADT 请求都会带上 `X-SAP-SAML2: disabled`（SAP Note 3456236）
和 `?saml2=disabled`（SAP KBA 2577263）。**绝不要在 BTP ABAP Environment
或 S/4HANA Public Cloud 上启用它** —— 这些系统要求 SAML，禁用会导致登录失败。
如果你把 `SAP_DISABLE_SAML=true` 与 `SAP_SYSTEM_TYPE=btp` 同时使用，ARC-1 会发出警告。

### HTML 登录页检测

与 SAML 开关无关，ARC-1 会检测 SAP 在 ADT 端点上返回登录 HTML 页的情况
（200 OK + `Content-Type: text/html`）。ARC-1 不会尝试把 HTML 当作 XML 解析，而是
抛出清晰的 `401 — ADT call returned HTML login page` 错误，
并指出常见原因（cookie 过期、Basic 凭据错误、缺少
S_ADT_RES 授权、仅支持 SSO 的系统需要 `SAP_DISABLE_SAML=true`）。

---

## 配置参考

### 所有与认证相关的标志

| 标志 | 环境变量 | 说明 |
|------|---------|-------------|
| **MCP 客户端认证** | | |
| `--api-keys` | `ARC1_API_KEYS` | 多个带 profile 的 API key（`key:profile,...`） |
| `--oidc-issuer` | `SAP_OIDC_ISSUER` | OIDC issuer URL |
| `--oidc-audience` | `SAP_OIDC_AUDIENCE` | 期望的 token audience（设置 `--oidc-issuer` 时**必填**） |
| `--xsuaa-auth` | `SAP_XSUAA_AUTH` | 启用 XSUAA OAuth 代理（`true`/`false`） |
| **SAP 认证** | | |
| `--user` | `SAP_USER` | SAP 用户名（basic auth） |
| `--password` | `SAP_PASSWORD` | SAP 密码（basic auth） |
| `--cookie-file` | `SAP_COOKIE_FILE` | cookie 文件路径 |
| `--cookie-string` | `SAP_COOKIE_STRING` | cookie 字符串 |
| `--btp-service-key` | `SAP_BTP_SERVICE_KEY` | 内联的 BTP 服务密钥 JSON |
| `--btp-service-key-file` | `SAP_BTP_SERVICE_KEY_FILE` | BTP 服务密钥文件路径 |
| `--btp-oauth-callback-port` | `SAP_BTP_OAUTH_CALLBACK_PORT` | OAuth 回调端口（0=自动） |
| — | `SAP_BTP_DESTINATION` | BTP Destination 名称（共享，或 BTP ABAP 按用户 destination） |
| — | `SAP_BTP_PP_DESTINATION` | BTP PP Destination 名称（按用户） |
| — | `ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH` | 默认关闭的多目标上限，允许共享 Basic destination；要求只有一个 CF 实例，且永不启用 PP 兜底 |
| `--pp-enabled` | `SAP_PP_ENABLED` | 启用 ARC-1 的按用户 destination 路径 |
| `--pp-strict` | `SAP_PP_STRICT` | JWT 的 PP 出错时始终 fail closed；显式 `true` 给出推荐的严格拓扑，显式 `false` 则支持 PP/API key 混合运行 |
| `--pp-allow-shared-cookies` | `SAP_PP_ALLOW_SHARED_COOKIES` | 仅为共享客户端允许 PP + cookie 认证（高级逃生通道） |
| `--pp-saml-*` | `SAP_PP_SAML_*` | 实验性的本地 SAML bearer issuer：显式 NameID claim、RSA 密钥/证书、issuer、audience，可选的 recipient/context/TTL。[配置](local-sso-experimental.md) |
| `--disable-saml` | `SAP_DISABLE_SAML` | 通过 `X-SAP-SAML2` + `saml2=disabled` 禁用 SAML 重定向（高级） |
| `--insecure` | `SAP_INSECURE` | 跳过 TLS 校验 |

## 共存矩阵

**层 A**（MCP 客户端 → ARC-1）的方法总是可以组合。**层 B**（ARC-1 → SAP）的方法在很大程度上互斥 —— 下面的矩阵列出有效组合。

| 层 B 组合 | 状态 | 原因 |
|---|---|---|
| 仅 Basic | ✅ | 标准的本地部署方式 |
| 仅 Cookie | ✅ | 本地部署 SSO 开发闭环 |
| Basic + Cookie | ✅ | ARC-1 同时发送两个请求头 —— 由 SAP 自行选择 |
| 仅直接使用服务密钥 bearer（BTP ABAP） | ✅ | 本地 BTP ABAP Environment 浏览器 OAuth |
| 仅 Destination | ✅ | BTP Cloud Foundry，共享用户 |
| Destination + PP 且显式 `SAP_PP_STRICT=true` | ✅ 推荐 | BTP CF 上的企业标准；JWT 工具调用使用一种按用户的 SAP 身份模型 |
| Destination + PP + API key 且 `SAP_PP_STRICT=false` | ✅ 支持 | JWT 调用按用户，API key 调用使用共享技术身份；为获得更清晰的边界，建议使用分开的实例 |
| PP + Cookie | ❌ fail-fast | cookie 会泄漏到按用户的请求中 |
| PP + Cookie + SAP_PP_ALLOW_SHARED_COOKIES=true | ⚠️ 允许但会告警 | cookie 只保留在共享客户端上 |
| Bearer + Cookie | ❌ fail-fast | 两种层 B 方法冲突 |
| 直接使用服务密钥 bearer + PP | ❌ fail-fast | `SAP_BTP_SERVICE_KEY` 是本地交互式 OAuth，不能与 `SAP_PP_ENABLED=true` 组合 |
| Destination 换取的 bearer + PP | ✅ | BTP ABAP 已部署路径：`SAP_BTP_DESTINATION` + `SAP_PP_ENABLED=true` + destination `OAuth2UserTokenExchange` |
| 本地 SAML bearer + OIDC + PP（单目标） | ✅ 实验性 | JWT 调用方会获得一份新签发的断言；不绑定 BTP。需要显式的受信任 NameID claim 以及 S/4HANA 2020+。 |
| 本地 SAML bearer + 多目标或 XSUAA | ❌ fail-fast | 此路径仅支持 OIDC，且仅限单目标。 |
| 多目标 PP + Basic destination | ⚠️ 显式的只读例外 | XSUAA 仍是自然人的授权层；Basic 目标使用共享 SAP 身份，需要默认关闭的上限，并强制只有一个 CF 实例 |

### SAP 认证共存规则

ARC-1 在启动时强制执行以下层 B 约束：

1. `SAP_PP_ENABLED=true` 与 `SAP_COOKIE_FILE` / `SAP_COOKIE_STRING` 同时存在会 fail fast，除非设置 `SAP_PP_ALLOW_SHARED_COOKIES=true`。
2. `SAP_BTP_SERVICE_KEY` 与 `SAP_COOKIE_FILE` / `SAP_COOKIE_STRING` 同时存在会 fail fast。
3. `SAP_BTP_SERVICE_KEY` 与 `SAP_PP_ENABLED=true` 同时存在会 fail fast。
4. `SAP_DISABLE_SAML=true` 与 `SAP_SYSTEM_TYPE=btp` 同时存在会发出警告（启动继续）。
5. 设置了 `ARC1_DCR_SIGNING_SECRET` 却未设置 `SAP_XSUAA_AUTH=true` 会发出警告（启动继续，该密钥未被使用 —— 只被 XSUAA OAuth 代理路径消费）。
6. 本地 SAML issuer 需要 `SAP_PP_ENABLED=true`、OIDC issuer/audience、SAP URL、签名密钥、匹配的证书、issuer、audience 以及显式的 NameID claim。它拒绝多目标和 XSUAA 模式。JWT 出错时绝不回退到 `SAP_USER`；只有在 `SAP_PP_STRICT=false` 时 API key 调用才会使用它。

MCP 客户端认证（API Key、OIDC、XSUAA）在技术上与 SAP 认证相互独立。ARC-1 支持在
一个实例中同时使用 API key 和 PP，并显式设置 `SAP_PP_STRICT=false`；JWT 调用使用按用户的
SAP 身份，API key 调用使用共享身份。当希望每个端点只用一种 SAP 身份模型时，
建议将严格的 PP 与 API key 分成不同实例。

### 未实现的功能

旧版文档中的以下标志在当前的 ARC-1 代码库中**并不存在**：

- `--client-cert` / `--client-key` / `--ca-cert`（本地 mTLS）
- `--service-key` / `--oauth-url` / `--oauth-client-id` / `--oauth-client-secret`（通用 OAuth）
- `--oidc-username-claim` / `--oidc-user-mapping`（用户名映射）
- `--pp-ca-key` / `--pp-ca-cert` / `--pp-cert-ttl`（本地临时证书生成）

!!! warning "Audience 是必填项"
    设置 `--oidc-issuer` 时，必须同时设置 `--oidc-audience`。在没有显式 audience 的情况下，ARC-1 会拒绝启动，以防 token 混淆攻击。

---

## 排障

### OIDC token 校验失败

**"key ID not found in JWKS"**
- token 可能使用了轮换过的签名密钥。ARC-1 使用校验器的远程 JWKS 缓存与刷新机制；请检查密钥的可用性和 issuer 的可达性。
- 确认 `--oidc-issuer` URL 正确（必须与 `iss` claim 一致）

**"JWT audience mismatch"** 或 **"OIDC audience is required"**
- 设置 `SAP_OIDC_ISSUER` 时 `SAP_OIDC_AUDIENCE` 是强制的 —— 没有它 ARC-1 不会启动
- 对 Entra ID v2.0 token（`requestedAccessTokenVersion: 2`），`aud` claim 是原始的客户端 ID GUID
- 对 Entra ID v1.0 token（默认），`aud` claim 是 `api://{client-id}`
- 把 `SAP_OIDC_AUDIENCE` 设为与你的 token 实际包含的值一致
- 检查方法：`az account get-access-token --scope "api://{client-id}/access_as_user" --query accessToken -o tsv | jwt decode -`（或粘贴到 jwt.ms）

**"JWT issuer mismatch"**
- Microsoft Entra ID v2.0 issuer 格式：`https://login.microsoftonline.com/{tenant-id}/v2.0`
- Microsoft Entra ID v1.0 issuer 格式：`https://sts.windows.net/{tenant-id}/`
- 在应用清单中设置 `requestedAccessTokenVersion: 2` 以获得 v2.0 token

### Power Platform / Copilot Studio OAuth 错误

**"AADSTS50011"（回复地址不匹配）**
- 每个 Power Automate 连接器都会生成一个唯一的重定向 URI
- 从连接器的 Security 选项卡 → Umleitungs-URL 中复制确切的 URI
- 把它加入 Entra ID 应用注册的 Authentication → Web → Redirect URIs

**"AADSTS90009"（为自身申请 token，请使用 GUID）**
- 当应用为自己申请 token 时（客户端 ID = 资源），Resource URL 必须是原始的 GUID
- 把 Resource URL 从 `api://...` 改为仅使用客户端 ID 的 GUID

**"AADSTS90008"（必须要求 Microsoft Graph 访问权限）**
- 添加来自 Microsoft Graph 的 `User.Read` 委托权限
- 授予管理员同意：`az ad app permission admin-consent --id {client-id}`

**"Anmelden nicht möglich" / 登录弹窗打开后立即关闭**
- 确认连接器中的 Tenant ID 是真实的租户 GUID，而不是 `common`
- 确认已设置 Resource URL（不是空值）
- 确认重定向 URI 已注册到应用注册中

### Principal propagation 请求未使用预期的 SAP 用户

- 确认已设置 `SAP_PP_ENABLED=true`
- 确认 `SAP_BTP_PP_DESTINATION` 在 BTP Cockpit 中的认证类型是 `PrincipalPropagation`
- 确认 Cloud Connector 与后端证书映射的配置
- 查看 Cloud Connector 日志中的 PP 错误

固定的多目标对象写入需要严格 PP 和精确的写入授权；参见
[写入配置](multi-target-writes.md)。共享的 Basic 例外从不允许写入。
