# 面向 MCP 原生客户端的 XSUAA OAuth

本指南介绍如何配置 BTP XSUAA 认证，使 MCP 原生客户端（Claude Desktop、Cursor、VS Code、MCP Inspector）在连接 ARC-1 时能够通过 OAuth 完成认证。

**正在更新已有安装？** 请先看[升级对照表](#升级现有部署)，
以保持现有客户端设置和 UI URL 继续可用。

## 概述

MCP 原生客户端使用 RFC 8414 的 OAuth 发现机制，在 MCP 服务器的 URL 上查找授权端点。ARC-1 使用 MCP SDK 的 `ProxyOAuthServerProvider` 把 OAuth 流程代理到 XSUAA。

**认证流程：**

1. 客户端通过 `/.well-known/oauth-authorization-server` 发现 OAuth
2. 客户端把用户重定向到 ARC-1 的 `/authorize` 端点
3. ARC-1 代理到 XSUAA 的登录页
4. 登录后，XSUAA 返回授权码
5. 客户端通过 ARC-1 的 `/token` 端点用授权码换取令牌
6. 客户端在 MCP 请求中发送 Bearer 令牌

**共存：** XSUAA OAuth 与 API 密钥和通用 OIDC 认证（例如 Entra ID、Okta 或 Keycloak）共存。所有已配置的方法都通过链式的令牌校验器在同一 `/mcp` 端点上工作。

## 前置条件

- 带 XSUAA entitlement 的 SAP BTP Cloud Foundry 账户
- 已安装并登录的 CF CLI
- 已部署到 BTP CF 的 ARC-1（参见 [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)）

<a id="step-1-create-xsuaa-service-instance"></a>

## 第 1 步：确定 XSUAA 的生命周期归属方

**使用仓库自带的 MTA 部署？** 它已经创建/绑定了 XSUAA 并启用了
`SAP_XSUAA_AUTH`。不要创建第二个服务，也不要再次绑定。请先检查 `cf target`，然后在目标空间中
执行 `cf services` 和 `cf app <app-name>`。记录已绑定的 XSUAA 实例和
它的应用标识符；只在必要时本地查看凭据，切勿把它们粘贴到
聊天窗口或工单中。对于常规的功能角色，请继续到[第 3 步](#第-3-步分配角色集合)。
如需按目标做限制，请在完成本检查后回到[目标访问流程](multi-target-authorization.md)；
它要求在分配受限用户之前先验证强制执行已生效。

MTA 会自动在其部署路由上注册 ARC-1 的 `/oauth/callback` 和 `/oauth/logged-out`。
可选的 UI 扩展还会注册 AppRouter 的 `/login/callback`。
不需要为每个客户端添加 XSUAA 条目。对于配置了 `ARC1_PUBLIC_URL` 的外部网关或路径
前缀，请参考[自定义公开 URL 示例](#自定义公开-url)。

**使用手工管理的应用或客户自有服务？** 请先确定归属方。下面的创建
命令仅用于新建的、手工管理的 XSUAA 实例。对于已有实例，请检查
它并商定描述文件的更新，而不是重建它。MTA 与手工的生命周期变更
不能争夺归属权。参见[配置归属](btp-administration.md#配置归属)。

### 手工路径：仅在需要新建实例时执行

`xs-security.json` 模板定义了 scope、角色和本地开发回调。
复制它，并加上 ARC-1 可公开访问的两个确切 URL：

```bash
cp xs-security.json xs-security.landscape.json
```

在复制出的文件中，把 `oauth2-configuration.redirect-uris` 设为你实际的公开 URL：

```json
{
  "oauth2-configuration": {
    "redirect-uris": [
      "https://arc1.example.com/oauth/callback",
      "https://arc1.example.com/oauth/logged-out"
    ]
  }
}
```

把该属性合并进复制出的描述文件；这个片段不是完整的 XSUAA 描述文件。

仅在本地使用时才保留模板中的 localhost 条目；
如果用到可选的 AppRouter，请添加其确切的 `/login/callback`。切勿信任整个共享域名，
例如 `*.hana.ondemand.com` 或 `*.applicationstudio.cloud.sap`。

保存编辑后的文件，然后创建新服务：

```bash
cf create-service xsuaa application arc1-xsuaa -c xs-security.landscape.json
```

对于已有的客户自有服务，请保留其其他设置和必需的回调，并
遵循[更新 xs-security.json](#更新-xs-securityjson)。

> **`oauth2-configuration.redirect-uris` 只接受 HTTP(S) URL。** XSUAA 在那里会拒绝 IDE 协议，
> 例如 `cursor://` 和 `vscode://`，而且该拒绝会导致整个创建或更新失败 —— 参见
> [故障排查](#malformed-redirect-uris-detected)。IDE 回调不属于这个列表：ARC-1
> 会把自己的 `/oauth/callback` 发送给 XSUAA，并由它自行校验客户端的重定向 URI。

随附的 `xs-security.json` 定义了 7 个 scope：

| Scope          | 说明                                                    | 管控                                                                                        |
|----------------|----------------------------------------------------------------|----------------------------------------------------------------------------------------------|
| `read`         | 读取 SAP 对象、搜索、导航、lint、诊断             | `SAPRead`、`SAPSearch`、`SAPNavigate`、`SAPContext`、`SAPLint`、`SAPDiagnose`、SAPManage/SAPTransport/SAPGit 的读操作 |
| `write`        | 创建 / 更新 / 删除 / 激活 ABAP 对象               | `SAPWrite`、`SAPActivate`、`SAPManage` 的包和 FLP 变更操作                               |
| `data`         | 预览表并读取已保存的 SAPscript 文本                  | `SAPRead(type=TABLE_CONTENTS/TABLE_QUERY)`、`SAPQuery(action=long_text)`                      |
| `sql`          | 执行自由格式 SQL 查询                                  | `SAPQuery(action=sql)`；同时隐含 `data`                                                  |
| `transports`   | 创建 / release / 删除 CTS 传输                       | `SAPTransport.create`/`release`/`delete`                                                     |
| `git`          | 授权受管控的 abapGit 变更/出站操作；gCTS 变更仍被隔离 | `SAPGit.external_info`/`clone`/`pull`/`push`/branch/unlink 操作，需先通过服务器开关          |
| `admin`        | 在运行时隐含所有其他 scope                            | 全部                                                                                   |

MTA 定义了下面这七个已有的功能角色集合（可在 BTP Cockpit 中分配）。
启用目标授权支持后，MTA 一共定义 **八个集合**，额外增加了一个
独立的、未分配的 All Targets 集合。它授予 `read` 和字面量 `*`，包括未来的
目标；除非明确批准，否则请保持其未分配。它不会改变这七项功能
分配，也不会自动启用强制执行。上面的手工
`create-service` 命令只读取 `xs-security.landscape.json`；它不会应用
`mta.yaml` 中的集合。手工归属方必须创建所需集合并添加当前应用
角色，然后才能分配用户。

| 角色集合           | Scope                                                   | 使用场景                                  |
|---------------------------|----------------------------------------------------------|-------------------------------------------|
| ARC-1 Viewer              | `read`                                                   | 只读 SAP 访问                      |
| ARC-1 Developer           | `read`、`write`、`transports`、`git`                     | 完整开发者（写入 + CTS + Git）        |
| ARC-1 Data Viewer         | `read`、`data`                                           | 只读 + 表预览                 |
| ARC-1 Viewer + SQL        | `read`、`data`、`sql`                                    | 只读 + 表预览 + 自由格式 SQL |
| ARC-1 Developer + Data    | `read`、`write`、`data`、`transports`、`git`             | 开发者 + 数据预览                  |
| ARC-1 Developer + SQL     | `read`、`write`、`data`、`sql`、`transports`、`git`      | 开发者 + 数据 + 自由格式 SQL          |
| ARC-1 Admin               | 全部 7 个                                                    | 管理访问                     |

> **多空间部署。** `mta.yaml` 从部署时的 `${space}`
> 占位符推导 XSUAA 的 `xsappname` 和这些角色集合名称，因此同一个 mtar 可以并行部署到
> 同一子账户下的多个空间中。因此这些集合在 cockpit 中会带上
> 空间后缀 —— 例如空间 `dev` 中的 `ARC-1 Viewer (dev)`。请把用户分配到
> *你的*空间对应的集合（第 3 步）。除非被覆盖，路由使用 CF 生成的默认主机；
> 请从 `cf app <app-name>` 读取实际路由，而不要根据空间去猜。
>
> **迁移已有实例：** 把其当前的 `xsappname`、集合和路由
> 与经过评审的部署做比较。如果集合/应用标识符发生变化，请重新分配用户；
> 只有在实际路由变化时才更新 MCP 客户端 URL。请在多次重新部署之间保持
> [稳定的 DCR 签名密钥](#稳定的-dcr-签名密钥推荐)。
>
> 对于手工管理的服务，用
> `cf update-service arc1-xsuaa -c xs-security.landscape.json` 应用其 landscape 文件只更新 scope 和角色
> 模板。它**不会**创建 `mta.yaml` 中声明的角色集合。在采用 MTA 之前请先商定生命周期归属方，
> 然后在 **Security → Role Collections** 中验证全部七个功能集合都已存在，
> 且包含预期的角色。同时验证第八个 All Targets 集合，
> 并默认保持其未分配。这一点对较旧的部署尤其重要：
> 在 **Roles** 下看到 `MCPViewer`、`MCPDataViewer` 或 `MCPSqlUser` 并
> 不表示对应的可分配角色集合已经存在。

**想要一个受限的开发者**（可以写代码，但不能传输或推送到 Git）？请在 `xs-security.json` 中用仅有 `[read, write]` scope 定义你自己的角色模板，重新部署并分配它 —— 或者在服务器上使用 `SAP_DENY_ACTIONS`。

**想要一个只限于特定包的开发者**？请在单目标实例上设置 `ARC1_USER_PACKAGE_AUTHORIZATION=xsuaa-attribute`，用随附的 `MCPPackageDeveloper` 模板创建带静态 `arc1_packages` 取值的角色（例如 `ZMIG/**`），并分配它，而不是更宽泛的开发者角色。管理员需要一个带取值 `*` 的角色。多个角色的 scope 和属性取值是取并集的，因此同时持有 `*` 角色的用户不会被收窄。有关吊销延迟，参见[按用户的包白名单](authorization.md#按用户包白名单)。

角色集合只是用户权限的管控点。服务器开关仍必须允许相应的能力：例如，`ARC-1 Developer` 中的用户在 ARC-1 实例没有同时设置 `SAP_ALLOW_WRITES=true` 和 `SAP_ALLOW_TRANSPORT_WRITES=true` 的情况下，仍然无法创建传输。

如需按用户做目标过滤 —— 在共享网关为不同团队提供服务时最有用 —— 请遵循
[静态群组配置](multi-target-authorization.md)，而不是再走一遍 XSUAA
服务创建流程。该指南涵盖版本可用性、设置检查，以及
`MCPTargetReadAccess` 模板（必需的 `arc1_targets`，无默认角色）和
`MCPAllTargetReadAccess`（显式 `*` 默认值）。手工管理的服务仍需要由归属方
创建对应的集合；MTA 拥有其额外的 `ARC-1 All Targets (<space>)` 集合。
更新时不要把 all-target 角色放进已经分配的功能集合中。
对于限定范围的固定写入，`MCPTargetDeveloper` 增加 `read`/`write`，并同时要求
`arc1_targets` 和精确的 `arc1_write_targets`；请遵循[写入指南](multi-target-writes.md)。分配此角色前请先部署并验证
`xsuaa-attribute` 强制执行。它的功能 scope 是应用级的：
在标准/单目标模式下，这些属性不会限制那些 scope。若期望目标隔离，不要在多个应用之间复用它的角色
集合。系统不会创建默认的开发者角色或分配。
由 IAS 馈入的目标取值仍是可选的，并需要各自进行在线的令牌/并集/刷新验证。
静态目标角色不需要改动 IAS。当所有
读取者都可以看到/尝试每个目标时，保留标准访问（`standard`）是受支持的；两种模式都不会自动发现用户的 SAP 账户。

!!! note "分配最小权限的集合"
    `ARC-1 Developer` 打包了 `transports` + `git` —— 分配它就等于在匹配的服务器开关打开时授权 CTS 变更以及受管控的
    abapGit 变更/出站操作族。它并**不会**让 gCTS
    变更变为可用：那些变更仍在 HTTP 之前被隔离。某些被接受的 abapGit 变更在没有权威后置条件时会返回
    不完整。审阅者请分配 `ARC-1 Viewer`（只读）；若要在**不**授予传输/Git 的情况下授予代码写入权限，请使用上面仅有 `[read, write]` 的模板。

完整的三层授权模型参见 [authorization.md](authorization.md)。

### 目标属性与 OAuth scope

`arc1_targets`、`arc1_write_targets` 和 `arc1_packages` 是 XSUAA 角色属性，而不是 OAuth scope。未加限定的 `user_attributes`
确实作为独立的 [Cloud Foundry UAA scope](https://docs.cloudfoundry.org/api/uaa/version/78.11.0/)而存在，
但 ARC-1 获取这些 XSUAA 角色属性并不需要它。不要把这两个名字中的任何一个加入
ARC-1 请求的 scope，也不要自造 `$XSAPPNAME.user_attributes`；那个带应用限定的 scope
并未由 ARC-1 声明。请请求所选路由所公布的 scope。当全局写入
和目标过滤授权同时启用时，所有语法上固定的路由都会公布 `write`，
包括未知目标，因此公开元数据不会泄露目标的存在。实际写入仍
需要通过每一道 PP/Destination/用户管控。聚合元数据保持不可变更。

<a id="step-2-bind-service-and-configure"></a>

## 第 2 步：手工路径 —— 绑定服务并配置

对于已完成的仓库 MTA 部署，请跳过这些改动。对于手工管理的应用，请把
示例中的应用/服务名称替换为经过评审的名称，并在修改之前确认 `cf target`。

```bash
# Bind XSUAA to your app
cf bind-service arc1-mcp-server arc1-xsuaa

# Enable XSUAA auth
cf set-env arc1-mcp-server SAP_XSUAA_AUTH true

# Restage to pick up changes
cf restage arc1-mcp-server
```

在日志中验证 XSUAA 已启用：

```bash
cf logs arc1-mcp-server --recent | grep XSUAA
# Should show:
# INFO: XSUAA credentials loaded {"xsappname":"arc1-mcp-<space>!t..."}
# INFO: XSUAA OAuth proxy enabled {"xsappname":"arc1-mcp-<space>!t..."}
# INFO: ARC-1 HTTP server started {"auth":"XSUAA OAuth proxy"}
```

## 第 3 步：分配角色集合

若要使用过滤后的 multi-target 访问，请遵循[目标角色流程](multi-target-authorization.md#最小化的静态角色配置)
而不是本节：分配受限用户之前先验证强制执行；单独的 Viewer 没有任何目标授权。

下面的 Viewer 示例适用于单目标或标准 multi-target 访问。

1. 打开 **BTP Cockpit** → **Security** → **Role Collections**
2. 找到随附的、属于你空间的集合 —— 名称带有空间后缀，例如 "ARC-1 Viewer (<space>)"、"ARC-1 Developer (<space>)"、…… "ARC-1 Admin (<space>)"（参见上面的多空间说明）
3. 点击该角色集合 → **Edit** → **Users** 标签页
4. 添加你的 BTP 用户（邮箱地址）
5. 保存

**请在把 MCP URL 分发出去之前完成分配。** 分配会创建影子用户，因此对从未登录过的用户同样有效 —— 请使用上面的 **Users** 标签页，或：

```bash
btp assign security/role-collection "ARC-1 Viewer (<space>)" \
  --subaccount <subaccount-id> --to-user <email> --of-idp <origin-key>
```

请为该任务选择最小权限的集合（通常是源码读取验收用 Viewer），
不要仅仅为了让登录可用就选 Admin。请使用**应用**身份提供方的 origin；平台
CLI/cockpit 的登录并不能证明用户的应用分配情况。

在首次登录前完成分配，可以避免一种可能出现的会话陈旧情形。如果用户是在授权之前
登录的，他们可能需要执行 **Role assigned? Refresh access** 并重新进行一次 MCP 登录。删除 Cookie
不是必需的设置步骤。首先使用 [`invalid_scope` 决策表](#insufficient-scope-invalid_scope)
区分无效的请求 scope 与缺失的授权或陈旧的客户端状态。

## 第 4 步：验证 OAuth 发现

从 `cf app <app-name>` 读取路由；不要从空间推导它，也不要抄其他区域的
主机名。如果使用自定义公开 URL，就用那个经过评审的 URL。把下面客户端
示例中的 `<arc1-route>` 替换成同一个主机。

```bash
ARC1_URL="https://<arc1-route>"
curl -fsS "$ARC1_URL/.well-known/oauth-authorization-server" | jq .
```

预期响应：
```json
{
  "issuer": "https://<arc1-route>/",
  "authorization_endpoint": "https://<arc1-route>/authorize",
  "token_endpoint": "https://<arc1-route>/token",
  "scopes_supported": ["read", "write", "data", "sql", "transports", "git", "admin"],
  "response_types_supported": ["code"],
  "code_challenge_methods_supported": ["S256"],
  "grant_types_supported": ["authorization_code", "refresh_token"]
}
```

上面的示例是单目标 `/mcp` 的授权界面。配置客户端之前请
选择端点：

| 端点 | ARC-1 公布的受保护资源 scope | 说明 |
|---|---|---|
| `/mcp` | `read`、`write`、`data`、`sql`、`transports`、`git`、`admin` | 实际授权和应用上限仍会裁剪工具/操作 |
| `/<SYSTEM>/<CLIENT>/mcp` | `read`、`data`、`sql`、`admin`；在启用全局写入和目标过滤授权时也包括 `write` | 对未知目标使用相同的元数据；仍需 PP、Destination 策略和精确的用户写入授权 |
| `/multi/mcp` | `read`、`data`、`sql`、`admin` | 不可变更的聚合路由；SAP 调用需要 `target` |

XSUAA 只返回分配给该用户的 scope。公布完整的不可变更集合并不等于
授予 Admin、data 或 SQL。它让 OAuth 客户端能够请求到可用的令牌，同时角色集合仍然是
授权来源。在上述配置下，固定路由可能公布 `write`；聚合路由则永远不会。所有 multi-target 路由
在透露某个固定目标是否存在之前，仍要求先具备 `read`。

## 第 5 步：配置 MCP 客户端

单目标请使用 `/mcp`，绑定目标的对话请使用固定的 `/<SYSTEM>/<CLIENT>/mcp` URL，
当模型需要在多个目标之间选择时使用 `/multi/mcp`。不要仅仅为了绕开某个 OAuth 错误
就用其中一个替换另一个：端点选择是安全与工具
契约的一部分。multi-target 客户端示例也见于
[多系统配置](multi-target-setup.md#vs-code-和-github-copilot-配置)。

### Claude Desktop

添加到 `claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "arc1-sap": {
      "url": "https://<arc1-route>/mcp"
    }
  }
}
```

Claude Desktop 会自动通过 `/.well-known/oauth-authorization-server` 发现 OAuth 并提示登录。

### Cursor

在 Cursor 设置 → MCP Servers 中，添加：

```json
{
  "arc1-sap": {
    "url": "https://<arc1-route>/mcp"
  }
}
```

### MCP Inspector

连接到：
```
https://<arc1-route>/mcp
```

检查器会执行 OAuth 发现并重定向到 XSUAA 登录。

**注意：** 检查器的 DCR 注册会绑定其确切的回环回调，包括
`127.0.0.1` 或 `[::1]`。XSUAA 会重定向到 ARC-1 的回调代理，因此检查器的回调
不需要在 XSUAA 中有条目。

### Copilot Studio（手动 OAuth —— 推荐）

为获得最可预测的 Copilot Studio 互操作性，请使用 **Manual** OAuth 模式。普通的 ARC-1
重启不会丢失无状态的 DCR 注册；之所以推荐手动模式，是因为它避免了
一次额外的动态注册往返，而某些 Copilot Studio 配置无法干净地重试该往返。

1. 在 Copilot Studio 中添加一个 MCP 服务器连接
2. 选择 **Manual** OAuth 类型
3. 填写：
   - **Client ID：** 来自 `cf env <app-name>` 的 XSUAA `clientid`（例如 `sb-arc1-mcp-<space>!t627062`）
   - **Client secret：** 来自 `cf env <app-name>` 的 XSUAA `clientsecret`
   - **Authorization URL：** `https://<app-route>/authorize`
   - **Token URL template：** `https://<app-route>/token`
   - **Refresh URL：** `https://<app-route>/token`
   - **Scopes：** 对于单目标开发，请请求已批准的 scope（例如
     `read write`）；对于聚合 multi-target，请请求 `read data sql admin`；符合条件的固定 PP 连接也请求 `write`。让 XSUAA 只返回
     分配给登录用户的 scope。ARC-1 会自动用 XSUAA 的 xsappname 限定名称。
4. 保存 —— Copilot Studio 会生成一个重定向 URL
5. ARC-1 自动接受该重定向 URL（为 XSUAA 客户端进行动态重定向 URI 注册）

**为什么推荐手动模式：** 手动模式把连接固定到永久的 XSUAA 服务绑定 `clientid`，
从而完全绕开 DCR。动态发现（DCR）同样可用 —— `client_id` 现在是无状态的，能在 `cf restart`/`cf push`/cell 疏散后继续有效（参见下面的[无状态 DCR](#无状态-dcr)）—— 但 Copilot Studio 在首次连接时会额外增加一次 `/register` 往返，而某些配置无法干净地重试它。手动模式是更可预期的路径。

**重定向 URI：** Copilot Studio 使用 `https://global.consent.azure-apim.net/redirect/*`。
ARC-1 内置的手动客户端策略会自动接受这一固定主机回调族。
它不属于 XSUAA 的回调列表。

### 我该改哪个回调列表？

| 情形 | 处理方式 |
|---|---|
| 标准 MTA 部署或可选的浏览器 UI | 无需新增回调设置：部署会注册 ARC-1/AppRouter 的回调。已有安装：请先查看[升级对照表](#升级现有部署)。 |
| 使用动态客户端注册（DCR）的新 MCP 客户端，包括 BAS workspace | 使用服务器 URL 连接。客户端会自动注册其确切的回调；当配置了 DCR 白名单时，它注册的每个回调都必须被允许。 |
| 受支持的手动客户端，例如 Copilot Studio | 遵循上面的客户端设置；其回调会被 ARC-1 接受。 |
| 配置为使用共享 XSUAA client ID 的其他客户端 | 优先使用它的 DCR 模式。修改 XSUAA 无法把它加入 ARC-1 内置的手动客户端策略。 |
| 外部网关/自定义 `ARC1_PUBLIC_URL` 或手工管理的部署 | 在部署自有的 XSUAA 配置中注册 ARC-1 确切的公开回调和登出 URL。 |

XSUAA 会校验第一次重定向到 ARC-1。ARC-1 会单独校验第二次重定向到
MCP 客户端：已知的手动回调使用内置策略；DCR 回调必须与其
注册内容完全一致。两层都不需要共享的 SAP 域名通配符。

## 客户端批准

自 ARC-1 1.8.0 起，每个新的 XSUAA 授权流程都会要求你先批准该 MCP
应用，然后才继续进入 SAP 登录。ARC-1 通过
`@arc-mcp/xsuaa-auth` 提供这个页面；它与 BTP/XSUAA 登录页是分开的。现有的
SSO 会话可以跳过登录提示，但无法跳过客户端批准。

### 需要检查什么

1. 从你打算使用的 MCP 应用（例如 VS Code）发起连接。
   检查浏览器中的地址是否为你组织预期的 ARC-1 地址。
2. 审阅应用名称、请求的权限以及完整的返回地址。
   ARC-1 并不校验名称。DCR 客户端提供自己的名称；手动模式的客户端
   （例如 Copilot Studio）可能显示一个通用名称（当前为 `MCP XSUAA Default Client`）。
   请检查客户端配置的返回地址；一个熟悉的名字并不能证明身份。
3. 只对你自己发起且信任的连接选择 **Approve and continue**。
   在同一个浏览器中完成身份提供方的登录，然后返回客户端。
   对于意外的请求，请选择 **Deny** 取消。

返回地址属于 MCP 客户端。桌面客户端可能使用 `localhost`、
`127.0.0.1`、`[::1]` 或类似 `vscode://` 的应用协议；托管客户端使用
HTTPS 回调。本地地址能解释浏览器返回到哪里，但并
不能证明是哪个应用接收它。请检查完整的地址，而不只是
高亮的主机名；不要仅凭应用名称来判断。

请求的 scope 名称描述的是客户端的请求，而不是一次新的 BTP 角色分配。
参见 [ARC-1 scope 与角色模板](authorization.md#btp-xsuaa-角色模板)。
如果客户端省略了 scope，访问权限可能包含为该 ARC-1 服务器分配给你的
账户的所有权限。批准不会提高服务器的安全上限、
不会授予 SAP 授权，也不会绕过针对 Destination 的限制。

### 什么时候会再次出现批准

批准是针对**每次新的浏览器授权流程**的，而不是针对每次工具调用或 SAP
Destination。正常的 refresh token 交换以及使用有效
令牌的传输重连都不会显示它。如果 VS Code 保留了可用的凭据，仅重启 VS Code
并不需要重新批准；但客户端仍可能选择开启新的流程。

当客户端开始新的授权流程时，你会再次看到批准，例如
登出之后、清除已保存的凭据之后、refresh token 过期或被吊销之后，
或重新配置连接之后。没有固定的每周或每月间隔：
它取决于客户端行为和你的 XSUAA 令牌策略。

这既适用于一个 ARC-1 应用服务一个 Destination 的情形，也适用于一个应用服务
多个 Destination 的情形。用现有有效令牌选择另一个目标本身
不会启动授权。单独配置的 MCP 连接可以各自
独立授权。多个 Cloud Foundry 实例在使用
相同公开 URL 和签名配置时共享这一行为。

没有受支持的开关可以抑制批准或永久记住它。
`ARC1_OAUTH_DCR_ENABLED=false` 会停止新的注册；已有客户端和手动客户端
仍然需要批准。**Deny** 只取消当前请求，不会吊销
此前签发的令牌。

### 请求过期与故障排查

批准请求在十分钟后过期。如果它过期或无效，请从 MCP 客户端重新发起
连接，并在同一个浏览器中完成流程。
不要反复提交旧的批准页面。

如果问题仍然存在，管理员应检查规范的公开 URL、
对 `Origin`、`Cookie` 和 `Set-Cookie` 的代理处理，以及该页面的 referrer 策略。
参见下面的[代理与扩缩容要求](#无状态-dcr)。不要移除
批准步骤，也不要为了绕开部署问题而放宽浏览器绑定。

视觉布局取决于随附的 `@arc-mcp/xsuaa-auth` 版本；本流程
说明同样适用于 ARC-1 1.8.0 中随附的最初批准页面。

## 无状态 DCR

ARC-1 以**无状态**设计实现 RFC 7591 动态客户端注册（DCR）：每个签发的 `client_id` 都是一个 HMAC 签名的令牌，自带其注册载荷（重定向 URI、授权类型等）。签名密钥派生自 XSUAA `clientsecret`，因此任何拥有相同服务绑定的进程都能校验任何曾经签发的 `client_id` —— **无需共享存储或持久状态**。

这意味着：

- DCR 注册能在 `cf restart`、`cf push`、`cf restage`、cell 疏散、OOM 自动恢复以及多实例横向扩展之后继续有效 —— 这些都不会让缓存的 `client_id` 失效。
- 每个新的授权流程都要求先做[客户端批准](#客户端批准)，然后才能进行 XSUAA 登录，包括已有的 SSO 会话。refresh token 交换不会重复这一过程。
- 批准和回调使用彼此独立的、仅限主机名的 HttpOnly Cookie，有效期为十分钟。反向代理必须保留 `Origin` 和 `Cookie` 头，并把 `ARC1_PUBLIC_URL` 设为正确的公开 HTTPS origin 和路径前缀。仅在回环开发场景下支持 HTTP。
- 在 Cloud Foundry 之外，非回环的 HTTP 绑定地址是不够的：请把 `ARC1_PUBLIC_URL` 设为规范的 HTTPS URL。所有客户端都必须使用同一个 origin；其他路由可能会丢失批准 Cookie。代理必须保留 `Set-Cookie`，并且不得替换批准页面的 `Referrer-Policy: origin`。
- 进行 HTTP 开发时，请把 `localhost` 或 `127.0.0.1` 用作公开 issuer 主机。当前测试过的 MCP SDK 会拒绝 IPv6 HTTP issuer；IPv6 的客户端回调 URL 仍然受支持。
- 设置 `ARC1_OAUTH_DCR_REDIRECT_URI_PATTERNS` 可限制动态客户端允许注册哪些返回地址，例如限制为 VS Code（`https://vscode.dev/redirect`、`https://insiders.vscode.dev/redirect`、`http://127.0.0.1/**`、`http://127.0.0.1:*/**`）或由目标客户端拥有的确切 BAS workspace 回调 URL。不要使用共享的 SAP 平台通配符：它们会接纳其他租户。注册中的每个 URI 都必须匹配，且该设置不会改变手动的 XSUAA 客户端策略。其他注册会得到 `400 invalid_client_metadata`，而已有的 client ID 会失去列表之外的返回地址。路径和查询是大小写敏感的。请在每个实例上设置同样的策略。显式为空的设置会拒绝所有 DCR 重定向；移除它即可恢复默认值。白名单绝不会跳过客户端批准，也不会吊销已有的访问或刷新令牌。部署模板中为空的值会拒绝所有 DCR 重定向。放宽策略会恢复此前被过滤掉的返回地址；这不是永久吊销。较旧的 ARC-1 版本会忽略该设置，因此回滚可以移除这一限制。
- 设置 `ARC1_OAUTH_DCR_ENABLED=false` 可停止新的注册并去掉注册发现端点。已有的注册 ID 和手动的 XSUAA 客户端在经过批准后仍可使用。
- 在恢复登录之前升级每个实例。进行中的登录必须重新开始；旧的未绑定状态和裸的上游授权码会被拒绝。升级不会让已有的 client ID 和令牌失效。如果怀疑存在泄露，请使用有据可查的 XSUAA 事件响应控制手段并独立验证失效情况；仅轮换 DCR 签名密钥不会吊销上游令牌。
- 一次完成的批准会使用两次 `/authorize` 请求（页面和表单提交），两者都计入现有的按 IP 限制。确定限额时请考虑共享 IP 的流量。
- 默认有效期是 **`0` —— 永不过期**。在任何 TTL 下都没有按客户端吊销的机制（`client_id` 是无状态的 HMAC 令牌，不是存储行），因此有限的 TTL 只会造成周期性的 `invalid_client` 重新认证中断 —— 而且某些 MCP 客户端（Eclipse Copilot、Copilot CLI）无法自行从中恢复。可通过 `--oauth-dcr-ttl-seconds` / `ARC1_OAUTH_DCR_TTL_SECONDS` 配置；设置正值即可选择启用过期（会被限制在 `[60s, 90d]` 区间内）。吊销是全局性的，通过轮换签名密钥实现（见下文）。
- 有意不支持按客户端吊销。强制吊销要通过完整的密钥轮换实现（见下文）—— 请轮换 DCR 签名密钥（`ARC1_DCR_SIGNING_SECRET`）或重新绑定 XSUAA 服务。（更深一层的 `KDF_LABEL` 递增，`arc1-dcr/v1` → `v2`，同样会吊销一切，但它现在位于 `@arc-mcp/xsuaa-auth` 包中，而不是本仓库。）
- `/register`、`/authorize`、`/token`、`/revoke` 默认按 IP 限流（`ARC1_AUTH_RATE_LIMIT=20`/分钟/IP）。这消除了 CodeQL 告警 `js/missing-rate-limiting`。可通过该环境变量调整，或在已有上游代理提供限流时用 `=0` 关闭。参见[限流指南](rate-limiting.md)。

### 稳定的 DCR 签名密钥（推荐）

默认情况下，DCR 签名密钥派生自 XSUAA `clientsecret`。这很方便（无需管理密钥），但有一个微妙的副作用：**对 MTA 执行 `cf deploy` 会重建 XSUAA 服务绑定，从而轮换 `clientsecret`，因此让每个缓存的 `client_id` 失效**。用户会在每次重新部署后看到 `invalid_client`，并且必须重新注册他们的 MCP 客户端。

要把这两者解耦并在重新部署后继续可用，请设置一个专用的签名密钥：

```bash
SECRET=$(openssl rand -base64 48)
cf set-env arc1-mcp-server ARC1_DCR_SIGNING_SECRET "$SECRET"
cf restage arc1-mcp-server
```

如果设置了 `ARC1_DCR_SIGNING_SECRET` 却没有设置 `SAP_XSUAA_AUTH=true`，ARC-1 会向 stderr 输出一条 `[warn]` —— 该密钥只被 XSUAA OAuth 代理路径使用，因此这能把一种「密钥本会被闲置」的误配置暴露出来。

属性：
- `cf set-env` 设置的环境变量能在 `cf deploy` 之后保留（CF 不会重置它们，MTA 只会触碰 `mta.yaml` properties 中声明的环境变量）
- 重新设置该值（用新密钥执行 `cf set-env` 并 `cf restage`）是显式的吊销开关 —— 它会让旧密钥下签发的每个 `client_id` 失效
- 未设置时回退到 XSUAA `clientsecret`，保留 legacy 行为
- 为空或仅含空白字符的值按未设置处理（并给出 `[warn]`），因此配置错误的环境变量不会导致启动崩溃
- 短于 16 字节（128 位）的签名密钥会在启动时触发软警告；请用 `openssl rand -base64 48` 生成推荐的 ≥32 字节密钥

ARC-1 在启动 INFO 行中把生效的签名来源记录为 `dcrSigningSource: 'override' | 'xsuaa'` 以便观测 —— `'override'` 表示正在使用专用的 `ARC1_DCR_SIGNING_SECRET`，`'xsuaa'` 表示使用 legacy 的 `clientsecret` 回退。

**为什么这是最佳实践。** 通过 [RFC 7591 动态客户端注册](https://www.rfc-editor.org/rfc/rfc7591)签发的 `client_id`，其持久性完全取决于签名它的密钥 —— 在 ARC-1 的无状态设计中，签名密钥*就是*注册存储。把该密钥绑定到一个在部署时轮换的凭据（XSUAA `clientsecret`）会让每次重新部署都变成一次非预期的密钥轮换 —— 这正是 web 框架在其会话签名密钥（Django 的 `SECRET_KEY`、Rails 的 `secret_key_base`）每次发布都被重新生成时遇到的同一种失效模式：此前所有已签名的产物会悄无声息地全部失效。修复办法对于任何签名密钥都是标准做法 —— 把它从部署产物中外置，并在各版本之间保持稳定（[12-Factor Config](https://12factor.net/config)），只在你有意要轮换时才轮换（[OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)）。

### 服务绑定轮换

XSUAA 的 `clientsecret` 始终是一个上游 OAuth 凭据。只有在 `ARC1_DCR_SIGNING_SECRET` 未设置时，它才同时作为 DCR 的签名来源。在这种回退配置下，重新绑定 XSUAA 会使所有 DCR 注册失效。在推荐的专用签名密钥方案下，重新绑定/轮换**不会**吊销 DCR 客户端；要全局吊销 DCR，请有意识地轮换 `ARC1_DCR_SIGNING_SECRET`。

轮换 XSUAA 绑定：

```bash
cf unbind-service arc1-mcp-server arc1-xsuaa
cf bind-service   arc1-mcp-server arc1-xsuaa
cf restage        arc1-mcp-server
```

执行完这一串命令后，DCR 的影响取决于当前生效的签名来源：

- 当 `dcrSigningSource: 'xsuaa'` 时，此前签发的每个 DCR `client_id` 都会失效，因为生效的签名密钥变了。客户端必须重新注册；缓存的 access/refresh 行为取决于客户端和 token 的生命周期。
- 当 `dcrSigningSource: 'override'` 时，本地 DCR 注册仍然有效，因为专用签名密钥没有变化。上游 XSUAA 凭据轮换仍可能要求重新进行一次 OAuth 登录，但这不是 DCR 吊销事件。

只要**生效签名密钥**发生变化，DCR 状态就会全局失效：在专用密钥部署中轮换 `ARC1_DCR_SIGNING_SECRET`，或在回退方案下轮换/重新绑定 XSUAA 凭据。例行重启、不重新绑定的 push、restage 以及 cell 迁移，在该密钥保持稳定时都会保留 DCR 状态。

### 恢复卡住的客户端

客户端连接一段时间后，可能会出现两种错误之一。它们看起来相似，但**失效的对象不同，因此处理方式也不同**：

| 错误 | 过期的是什么 | 缓存的 token 还能用吗？ | 修复方式 |
|-------|--------------|---------------------------|-----|
| `invalid_token` / "not a valid XSUAA, OIDC, or API key token" | **access token** | 不能 —— 已过期 | **重启客户端** —— 冷启动会重新执行认证 |
| `invalid_client` / `Invalid client_id` | **DCR 注册** | 通常能 —— 所以工具调用仍可继续 | **清除缓存的注册** —— 仅靠重启无法解决，因为客户端一直使用仍然有效的 token，从不重新注册 |

**两种都要预防**：针对 `invalid_client`，设置稳定的 [`ARC1_DCR_SIGNING_SECRET`](#稳定的-dcr-签名密钥推荐) + `ARC1_OAUTH_DCR_TTL_SECONDS=0`，这样重新部署就不会轮换签名密钥。针对 `invalid_token`，`xs-security.json` 中 `refresh-token-validity` 的默认值是 **30 天**，因此闲置会话能存活得久得多。

**客户端行为各不相同。** Claude Desktop 和 MCP Inspector 通常会自行重新注册，很少暴露上述任一错误。**VS Code、Cursor 和 Eclipse GitHub Copilot 会缓存 DCR 注册，可能一直卡在 `invalid_client`**，直到你手动清除 —— 各客户端的处理步骤见下文。（Eclipse 目前还没有按服务器执行的 "restart MCP" / 重新认证操作 —— [copilot-for-eclipse#237](https://github.com/microsoft/copilot-for-eclipse/issues/237)。）

#### Eclipse GitHub Copilot

**针对 `invalid_token`**（会话已过期或长时间闲置 —— 实际上等同于已登出）：**退出并重新打开 Eclipse**。冷启动时它会重新执行登录 —— 会出现 *"… wants to authenticate"* 对话框 —— 你就回来了。

**针对 `invalid_client`**（服务器的签名密钥轮换了，例如一次 MTA `cf deploy`）：**重启通常帮不上忙** —— Copilot 会一直使用仍然有效的 access token 且从不重新注册，因此过期的 `client_id` 只会在下次被强制登录时才再次出现。你必须清除它缓存的注册，让它再次调用 `/register`。**退出 Eclipse**，然后删除它唯一的缓存文件：

```bash
# macOS / Linux — clears cached MCP logins; you re-authorize each server once
rm ~/.config/github-copilot/copilot-eclipse.db
```
```powershell
# Windows (PowerShell)
Remove-Item "$env:LOCALAPPDATA\github-copilot\copilot-eclipse.db"
```

> **Citrix / VDI / 漫游配置文件：** `%LOCALAPPDATA%` 通常**不是**字面意义上的 `C:\Users\<you>\AppData\Local` —— 配置文件被重定向到容器中，因此该文件位于另一个路径下。请在会话内解析该变量而不是靠猜（先关闭 Eclipse）：
> ```powershell
> Get-ChildItem $env:USERPROFILE, $env:LOCALAPPDATA, $env:APPDATA -Recurse -Filter copilot-eclipse.db -Force -ErrorAction SilentlyContinue | Select FullName
> ```

重新打开 Eclipse → 使用该服务器 → 它会全新注册并提示你登录。删除该文件影响很小：

- ✅ 唯一的代价：重新授权你的 MCP 服务器一次（每个服务器一次浏览器登录）。
- ❌ 它**不会**让你退出 GitHub Copilot 本身 —— 那是一个独立的 `auth.db`。
- ❌ 它**不会**动你的代码、工作区、Eclipse 偏好设置或 MCP 服务器列表 —— 只清除缓存的 MCP 认证。

> 想保留*其他* MCP 服务器的登录状态？用 `sqlite3` CLI 只删除这个服务器的行（缓存以服务器 URL 为键）：
> ```bash
> sqlite3 ~/.config/github-copilot/copilot-eclipse.db \
>   "DELETE FROM state WHERE key LIKE 'dynamicAuthProvider:%your-app.cfapps%';"
> ```

> 自查：健康的 ARC-1 `client_id` 形如 `arc1-eyJ2Ijox…`（约 280+ 字符）。短的 `arc1-<8 位十六进制>` id 属于无状态存储之前的历史格式，总会被拒绝 —— 用同样的方式清除它。

#### Cursor

Cursor 同样会缓存其注册，在 `invalid_client` 时可能不会重新注册。通过**移除该 MCP 服务器条目、重启 Cursor、再重新添加**来重置。设置了稳定签名密钥（见上文）后，你只需要做这一次。

#### VS Code

VS Code 把 DCR 注册缓存在**它自己的机密存储中，以 OAuth issuer URL 为键** —— 因此对于 `invalid_client`（签名密钥轮换），**退出登录、_Restart Server_、以及在 `mcp.json` 中删除或重命名该服务器都_无法_清除它**（退出登录只会丢弃 access token，注册仍然保留；issuer URL 从不改变）。要清除注册本身：

1. 命令面板（`Ctrl`/`Cmd`+`Shift`+`P`）→ **"Authentication: Remove Dynamic Authentication Providers"**。
2. 勾选 ARC-1 条目 —— 可能存在**多个**过期条目；把它们全部移除，然后点 **OK**。
3. **Restart Server**（`arc-1-…` 条目的操作菜单）→ 触发任意工具 → VS Code 会注册一个新的 `client_id` 并再次提示你登录。

有关「账户」菜单中的认证控制项，参见 [Manage MCP servers in VS Code](https://code.visualstudio.com/docs/agent-customization/mcp-servers)；过期凭据的清理进展记录在 [microsoft/vscode#269379](https://github.com/microsoft/vscode/issues/269379)。

> **找到了恢复 Eclipse、VS Code 或 Cursor MCP 登录的更简单方法？** MCP 客户端的行为仍在演进 —— 请[提交 issue 或 PR](https://github.com/arc-mcp/arc-1/issues/new)，以便把这些文档记录为已知最简单的修复方式。

### 基于浏览器的 DCR 客户端（少见）

当浏览器对 ARC-1 发起跨域请求时，CORS 会生效。原生或服务端的 MCP 传输不受此限制，但 MCP Inspector 等浏览器工具可能根据其配置使用代理或直接的浏览器请求。对于直接的浏览器请求，请把精确的 origin 加入 `ARC1_ALLOWED_ORIGINS`。完整配置参见 [Security headers & CORS](security-guide.md#面向浏览器型-mcp-客户端的-cors需显式启用)。

### 审计事件

DCR 生命周期会与工具调用一起被记录到审计流中：

- `oauth_client_registered` —— `info`：生成了新的 `client_id`；载荷包含签发的 id、客户端名称、redirect URI 数量、解析出的回调 host 以及 id 长度（用于跟踪 URL 预算回退）。
- `oauth_client_registration_rejected` —— `warn`：某次注册被拒绝；包含客户端名称、解析出的回调 host（若可获得）和拒绝原因，但不含提交的路径、查询参数或凭据。
- `oauth_client_lookup_failed` —— `warn`（`expired` 时为 `info`）：某个 `client_id` 解析失败；`reason` 为 `unknown_prefix` / `malformed` / `bad_signature` / `invalid_payload` / `expired` 之一。有助于发现伪造/探测行为。
- `oauth_redirect_uri_registered` —— `info`：某个 redirect URI 匹配了 ARC-1 的手动客户端策略，
  并在 `/authorize` 时被加入 ARC-1 针对该客户端的内存元数据。这不会
  更新 XSUAA 的服务配置。

这些事件走审计流水线，在配置的日志级别下输出到 stderr，启用文件 sink 时也会写入文件。BTP Audit Log sink 目前不转发 OAuth 生命周期事件；如需这些记录，请收集 stderr 或文件日志。

## 更新 xs-security.json

对于由 MTA 管理的服务，请修改经过评审的源描述符/扩展，并遵循常规的 MTA 部署流程，
使其生效的应用名、角色和配置保持一致。
不要把 MTA 合并后的配置替换成裸的基础文件来图省事。

对于**手动管理**的服务，其所有者可以添加已批准的 redirect URI 或 scope，并应用
对应的描述符：

```bash
# Edit the landscape-specific file used at creation, retaining its callback URLs.
# Then update the service:
cf update-service arc1-xsuaa -c xs-security.landscape.json
```

现有绑定和服务密钥会继承 `oauth2-configuration` 的变化 —— 无需重新绑定。

2026 年 9 月之前拍摄的 `xs-security.json` 副本可能仍列有 `cursor://` 和 `vscode://`
redirect URI。请在 `cf update-service` 之前移除它们；否则 XSUAA 会拒绝整个更新
（参见[故障排除](#malformed-redirect-uris-detected)）。

### 自定义公开 URL

如果 `ARC1_PUBLIC_URL=https://gateway.example.com/arc1`，请把这个资源覆盖合并到
设置该属性的同一个 landscape 扩展中。路径前缀是这两个 URL 的一部分：

```yaml
resources:
  - name: arc1-xsuaa
    parameters:
      config:
        oauth2-configuration:
          redirect-uris:
            - https://gateway.example.com/arc1/oauth/callback
            - https://gateway.example.com/arc1/oauth/logged-out
```

把这个块合并进你现有的 `resources:` 条目；不要替换掉扩展的其余部分。
扩展映射是递归合并的，而 `redirect-uris` 会整体替换该列表。`mta.yaml` 中的授权与
token 生命周期仍然生效；请保留任何有意为之的客户覆盖。
标准 UI 部署辅助命令会添加 AppRouter 回调并保留这个列表。如果
AppRouter 本身使用外部网关，还要加上它精确的公开 `/login/callback`。

普通的后端 `host:`/`domain:` 覆盖不需要额外修改回调。对于使用
显式 `routes:` 的后端，请把 `ARC1_PUBLIC_URL` 设为用户连接所用的路由，并使用上面
那份精确的回调列表：MTA 的 `${default-url}` 不会跟随显式路由列表。

### 升级现有部署

对于把 `@arc-mcp/xsuaa-auth` 升级到 **1.2.1 或更高版本**的构建，还要遵循
[refresh-token 迁移](updating.md#xsuaa-认证-121-refresh-token-迁移)：在恢复 OAuth 流量之前
升级所有实例，并让用户完成一次全新登录。

标准 MCP 客户端保留其服务器 URL 和注册。没有新的环境变量、
服务、重新绑定或角色分配。像任何重新部署一样，请保留
[稳定的 DCR 签名密钥](#稳定的-dcr-签名密钥推荐)。回调策略的兼容性变化在于：使用共享 XSUAA
客户端 ID 的客户端不能再重定向到任意的 SAP CF/BAS 主机；请改用该客户端的 DCR 模式。

部署前，逐条检查适用于你安装情况的每一行：

| 现有配置 | 升级操作 |
|---|---|
| 仓库中的 MTA、普通 CF 后端路由、无浏览器 UI | 用你现有的 landscape 扩展部署更新后的 MTAR。无需修改回调。 |
| 可选的浏览器 UI，且扩展中没有显式路由 | 部署前先[固定当前 UI 路由](#保持现有-ui-url)，以保持书签可用。 |
| UI 使用显式 `host`/`domain`、`hosts`/`domains` 或 `routes` | 保留这些设置，并使用下面的 UI 部署命令；该辅助命令会注册匹配的 UI 回调。 |
| 网关、后端 `routes` 或自定义 `ARC1_PUBLIC_URL` | 保留公开 URL，并按[自定义公开 URL](#自定义公开-url)添加其精确回调。 |
| 已有的 `redirect-uris` 覆盖 | 把共享域通配符替换为精确的 ARC-1 回调和登出 URL。保留任何必需的 AppRouter 回调。该覆盖优先于新的默认值。 |
| 手动管理的 XSUAA | 其所有者按[上文](#更新-xs-securityjson)所述更新 landscape JSON，保留其应用名、scope、授权和生命周期，然后部署更新后的 ARC-1 应用。 |
| 不使用 XSUAA 认证 | 无需迁移回调。 |

对于由 MTA 管理的安装，请使用更新后的描述符和你现有的扩展，遵循
[常规更新流程](updating.md#updating-on-btp)。XSUAA 和应用都要更新：只 push 或 restage
应用会留下旧的 XSUAA 策略。对于可选的 UI，用 `npm run btp:build-ui-ext` 构建，按部署操作手册
检查产物，然后运行 `npm run btp:deploy-ui-ext`。该命令根据你的
`mta-overrides.mtaext` 生成 `mta-ui-deploy.mtaext`；请编辑源扩展，因为生成的文件会被覆盖。

部署后，验证一次全新的 MCP 登录、一次安全读取和登出。如果使用 UI，也要在其现有 URL
验证一次全新登录。如果 XSUAA 报告 redirect 无效，把被拒绝的 URL 与精确的注册列表
对比并修正该 URL；不要恢复共享域通配符。

**蓝绿部署：** `${default-url}` 在测试期间可能指向临时空闲路由。
保持稳定的公开 `ARC1_PUBLIC_URL` 并显式注册其精确回调。如果你还要
在空闲 URL 上测试 OAuth，请在测试期间注册那些精确的临时回调，测试
结束后移除它们。完成切换前请同时检查测试路由和生产路由。

#### 保持现有 UI URL

升级**之前**先读取当前路由：

```bash
cf app arc1-ui-router
```

把它合并进 `mta-overrides.mtaext` 中现有的 `arc1-ui-router` 模块。例如，若
显示的路由为 `old-ui.cfapps.eu10.hana.ondemand.com`：

```yaml
modules:
  - name: arc1-ui-router
    parameters:
      host: old-ui
      domain: cfapps.eu10.hana.ondemand.com
```

请使用你自己空间中的实际路由；不要照抄示例主机名。如果你已经使用
`routes:` 或复数形式的 `hosts:`/`domains:`，请保留它们，而不是新增一个冲突的单数 host。
UI 辅助命令会保留这些设置并注册匹配的 `/login/callback` URL。显式
路由必须使用真实主机名，而不是模块本地的 `${default-url}`/`${default-uri}` 占位符。

没有路由覆盖时，本次升级后可选的 UI 会在 CF 域名下使用 `arc1-ui-${space-guid}`。
这会改变旧的默认 UI URL；固定当前路由即可避免这一变化。MCP
后端 URL 不受影响。

## 从另一个 BTP 应用调用 ARC-1

上面的设置覆盖的是**在 MCP 客户端前的人类用户**（Claude、Cursor、Eclipse）通过
浏览器登录的场景。另一种情况是另一个 BTP 应用 —— 一个 AI 助手后端、一个 CAP 服务、
一个 Fiori 应用 —— 其用户已经通过 XSUAA 登录，并且希望**以他们的身份**调用 ARC-1，
而无需让他们再走一次 OAuth 登录。

这就是 `jwt-bearer` token 交换：调用方用它用户的 JWT 换出一个受众为 ARC-1 的 token。
`xs-security.json` 开启它：

```json
{
  "oauth2-configuration": {
    "grant-types": ["authorization_code", "refresh_token", "urn:ietf:params:oauth:grant-type:jwt-bearer"]
  }
}
```

这只是描述符的相关片段，不能替代它的其他设置。

**交换是针对 ARC-1 自己的 OAuth 客户端进行的**，因此这个授权项属于 ARC-1 的描述符 ——
而不是调用方的。请在 ARC-1 的 XSUAA 实例上创建服务密钥，并把其凭据交给
使用方：

```bash
cf create-service-key arc1-xsuaa consumer-key
cf service-key arc1-xsuaa consumer-key       # → clientid, clientsecret, url
```

**每个使用方使用单独的密钥。** 在默认的 `binding-secret` 凭据类型下，每个密钥
都携带自己的 secret，与运行中应用的绑定不同 —— 因此某个使用方的密钥可以单独轮换
或吊销而不影响 ARC-1 本身，并且它绝不会暴露应用自己的凭据（除非你设置了
`ARC1_DCR_SIGNING_SECRET`，否则这些凭据还用于签署 DCR `client_id` —— 参见
[稳定的 DCR 签名密钥](#稳定的-dcr-签名密钥推荐)）。

然后你既可以让 Destination 服务来做（无需代码 —— 推荐）：

| Destination 属性 | 值 |
|---|---|
| `Authentication` | `OAuth2JWTBearer` |
| `URL` | `https://<arc1-host>/mcp` |
| `tokenServiceURL` | `<服务密钥中的 url>/oauth/token` |
| `clientId` / `clientSecret` | 来自服务密钥 |

…也可以自己发起 POST 交换：

```http
POST <xsuaa-url>/oauth/token
Authorization: Basic <arc1-clientid>:<arc1-clientsecret>
Content-Type: application/x-www-form-urlencoded

grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer&assertion=<the user's JWT>
```

返回的 token 受众为 `arc1-mcp!t…`，并且只携带**该用户的 ARC-1
角色集合所授予的 scope**（步骤 3）—— 交换传递的是身份，绝不扩大授权。
在 `/mcp` 上以 `Authorization: Bearer …` 提交它。

x509 同样可用：用 `-c '{"credential-type":"x509"}'` 创建密钥，并通过 mTLS 针对
`certurl` 主机进行交换。`xs-security.json` 中无需声明 `credential-types`。

SAP 自己的这套流程指南 —— 结构相同，只是 ARC-1 被换成了一个通用的 "Business Logic Application" ——
见 [How grant-types keep your application secure, Exercise 3](https://community.sap.com/t5/technology-blog-posts-by-sap/how-grant-types-keep-your-application-secure-exercise-3/ba-p/13525513)。
请注意，`grant-types` 本身并未出现在 SAP 记录的 `oauth2-configuration` 属性表中；
它是真实存在且被 broker 认可的，只是没有文档。

!!! warning "这不会带来什么"
    - **没有无头技术用户。** `client_credentials` 是被刻意排除在白名单之外的 ——
      没有办法签发出背后没有人的 ARC-1 token。
    - **仅限同一个子账户。** 另一个子账户中的调用方会失败并收到
      `Unable to map issuer`（[#434](https://github.com/arc-mcp/arc-1/issues/434)）—— 该 issuer 在那里不受信任。
    - **用户仍需要角色集合。** 为没有任何 ARC-1 集合的用户交换得到的 token
      能通过认证，但没有任何授权。

## 配置参考

| 变量 | 说明 | 默认值 |
|----------|-------------|---------|
| `SAP_XSUAA_AUTH` | 启用 XSUAA OAuth 代理 | `false` |

服务绑定后，XSUAA 凭据会自动从 `VCAP_SERVICES` 加载。无需手动配置凭据。

## 认证共存是如何工作的

启用 XSUAA 认证后，链式 token 校验器会依次尝试三种方式：

1. **XSUAA JWT** —— 由 `@sap/xssec` 针对 XSUAA JWKS 校验（离线，带缓存）
2. **通用 OIDC JWT** —— 由 `jose` 针对 OIDC issuer JWKS 校验（如果设置了 `SAP_OIDC_ISSUER`）
3. **API Key** —— 与 `ARC1_API_KEYS` 条目做简单的字符串匹配

第一个校验成功的方法胜出。这意味着：
- MCP 原生客户端（Claude Desktop、Cursor、MCP Inspector）通过自动发现使用 XSUAA OAuth
- Copilot Studio 通过 Manual 模式使用 XSUAA OAuth（如果单独配置了通用 OIDC，例如 Entra ID，则使用通用 OIDC）
- API key 认证继续可用，用于测试和 Joule Studio

## 故障排除

### "AADSTS50011: Redirect URI mismatch"
先确定报告不匹配的 issuer。`AADSTS50011` 是 Microsoft Entra 的错误：IAM
所有者必须把错误中的 redirect URI 和应用 ID 与预期的 Entra 注册
做对比（[Microsoft 故障排除](https://learn.microsoft.com/en-us/troubleshoot/entra/entra-id/app-integration/error-code-aadsts50011-redirect-uri-mismatch)）。
修改 ARC-1 的 XSUAA 白名单无法修复那个上游注册。

如果是由 XSUAA 报告的不匹配，请把 ARC-1 的公开 `/oauth/callback` 与
生效的服务配置做对比，并按
[更新 xs-security.json](#更新-xs-securityjson)处理 MTA 或手动生命周期。不要
另加一个区域的通配符，也不要把裸的基础文件套用到由 MTA 管理的实例上来图省事。

如果 ARC-1 在 XSUAA 登录页之前就拒绝 `redirect_uri`，请检查客户端用的是
它 DCR 签发的 ID 还是共享的手动 ID。DCR 客户端必须发送精确注册的回调；
未注册的手动回调应改用 DCR。修改 XSUAA 配置无法修复这项检查。

### "Malformed redirect URIs detected"
对 XSUAA 实例执行 `cf create-service` 或 `cf update-service` 时失败，报错
`Error parsing xs-security.json data: Malformed redirect URIs detected. The following URIs are invalid: [cursor://…, vscode://…]`，
实例也没有被创建或更新。XSUAA 拒绝在
`oauth2-configuration.redirect-uris` 中使用 IDE 深链协议；仍然带有这些项的描述符会被整体拒绝。

对于由 MTA 管理的服务，用修正后的描述符重新构建并部署。对于手动管理的
服务，从其完整的 landscape 描述符中移除这些条目并重试创建/更新。
保留其现有的应用名、scope 和其他 OAuth 设置；不要用未经修改的
仓库模板替换它。ARC-1 把
OAuth 返回路由到它自己的 `/oauth/callback`，因此 XSUAA 只会看到那个 URL。客户端的真实
redirect URI，包括 Cursor 和 VS Code 的深链，是由 ARC-1 的运行时策略
通过 `@arc-mcp/xsuaa-auth` 校验的，而不是由 XSUAA 校验。

### "Token has no expiration time"
API key token 现在包含一个合成的过期时间（1 年）。如果你看到此错误，请确认运行的是最新版本的 ARC-1。

### "XSUAA credentials not found"
确认 `cf target`，并用 `cf services` 检查预期的绑定。对于由 MTA 管理的资源，
请与其所有者一起审查部署操作和描述符。[手动绑定](#step-2-bind-service-and-configure)
只适用于手动管理的应用；不要为了消除这个错误而挂上一个名字相近的 XSUAA 实例。

### "Insufficient scope" / "invalid_scope"
`invalid_scope` 本身不是诊断结论。对于未知或格式错误的 scope，以及超出授权的
scope，OAuth 都允许返回它（[RFC 6749](https://www.rfc-editor.org/rfc/rfc6749#section-4.1.2.1)）。
在改动角色或清除状态之前，请阅读确切的错误描述、所选端点和预期的应用身份。
不要分享完整的回调 URL、token 或绑定凭据。

| 证据 | 责任方与下一步检查 |
|---|---|
| scope 名被报告为无效/未知，例如带应用限定的 `user_attributes` | 应用/部署所有者：对比请求、端点元数据和生效的 XSUAA 描述符。修正不受支持的 scope/名称限定。不要凭空发明一个应用 scope，也不要授予 Admin 来压掉这个错误。 |
| 用户未被允许任何所请求的 scope | IAM 所有者：检查所需集合是否分配给了正确的应用身份，并包含绑定应用标识符对应的角色。仅做分配并不能证明这些角色存在。 |
| 集合存在但没有角色，或引用了旧的应用标识符 | IAM 和部署所有者：检查当前的角色模板和集合内容；使用下面所有者安全的修复方式。 |
| 邮箱已分配，但登录使用的是另一个 IdP 来源 | IAM 所有者：使用 [IdP 来源检查和 `--of-idp` 示例](authorization.md#我在-btp-中有两个-marianexamplecom-用户但只有一个显示了我改的角色)匹配应用登录身份。平台 CLI/cockpit 访问并不代表应用访问权限。 |
| 已确认当前角色/来源正确，但浏览器会话早于该变更 | 用户：如果失败页面提供 **Refresh access**，请使用它并重新开始 MCP 登录；否则按下面的恢复流程操作。 |
| 登录成功但仍保留旧的权限/工具 | 用户：使用登出/重新登录和下面的恢复流程，然后验证由此获得的访问权限并重新加载工具。重新连接或 token 刷新可能保留旧的授权。 |

回调很快或根本没有登录表单**并不能证明**权限已过期：SSO 也可能在没有交互表单的情况下
返回当前的授权失败。请保留清理过的错误码和请求关联信息交给责任方，而不是凭响应时间下结论。

#### 在已确认分配后刷新访问权限

管理员分配了角色集合之后，浏览器仍可能持有较旧的 XSUAA SSO
会话。在针对回环 MCP 回调的、符合条件的 `invalid_scope` 失败页面上，ARC-1 会提供
**Role assigned? Refresh access**。请在确认分配之后使用它，等待出现 **Access refreshed**，
然后回到 MCP 客户端重试登录。托管回调，或带有过期目标授权的成功登录，可能不会显示任何操作。
可能需要一次新的 IdP 登录；这无法修复未知的 scope 名。

该操作会调用 XSUAA 记录的 `/logout.do` 端点，使用 ARC-1 绑定的 `client_id` 和
一个固定的、在白名单内的 ARC-1 返回 URL。回调查询参数绝不用于选择登出主机或
重定向。MTA 在 ARC-1 的路由上注册 `/oauth/logged-out`。对于自定义域名或路径前缀，
请按[自定义公开 URL](#自定义公开-url)所述包含那个公开 URL。

该操作会结束 XSUAA 浏览器 SSO 会话；它不会吊销已签发的 access token，也
不一定让你退出上游 IdP。如果 MCP 客户端保留了旧 token，请使用它的重新认证流程，
然后刷新其工具目录。当没有可用操作时，可用全新的隐私浏览器会话做对比，
或向部署所有者索取由绑定的 XSUAA 来源/客户端 ID 和精确的白名单内 ARC-1 `/oauth/logged-out` 返回 URL
拼出的登出链接。仅有这个返回页面并不是登出端点。仅在确有必要时，清除已确认的 XSUAA
域名的站点数据 —— 而不是清除所有浏览器 cookie。请在本地从预期的绑定中读取该域名，
不要把它的凭据复制进支持请求。

不要使用裸的 `<xsuaa-url>/logout` 或 `/logout.do` URL。XSUAA 要求提供应用客户端和白名单内的返回 URL，才能可靠地完成应用登出。

请验证由此获得的权限；新签发的 token 仍可能带有过期授权。对于经过过滤的
目标访问，请使用[角色变更与吊销检查](multi-target-administration.md#角色变更与撤销)，
包括随包提供的 access/refresh 生命周期以及客户的事件处理流程。

#### 与所有者一起修复缺失或过期的集合角色

在 **Security → Role Collections → 目标集合 → Roles** 中，把角色模板
和应用标识符与当前绑定的 XSUAA 应用做对比。例如，一个 Viewer
集合需要来自该应用的 `MCPViewer`，而不是一个名字相近的旧实例。角色和
集合是不同的对象；仅在 **Roles** 下存在模板不足以作为证据。

服务替换可能留下过期的引用。修复前，请记录集合的角色、
用户/组分配、IdP 映射和生命周期所有者。请由该所有者通过已批准的 MTA/IAM 流程
对齐当前角色，并验证一次全新的用户授权。不要把删除/重建集合或 XSUAA 当作通用的
登录修复手段：那会影响其他用户，并可能丢失分配或映射。仅重新部署并不能证明现有集合已被修复。
对于已确认的孤儿集合这种特殊情况，经所有者批准后替换，请参见
[角色与用户管理](btp-administration.md#角色与用户管理)。

### "Invalid client_id"（Copilot Studio）
只要签名密钥保持稳定，DCR 注册就是无状态的，能在普通重启、push、restage 和横向扩容中存活。
请检查启动时的 `dcrSigningSource`，恢复预期的
`ARC1_DCR_SIGNING_SECRET`，或在有意进行密钥/绑定轮换后重新注册客户端。
手动 OAuth 仍是 Copilot Studio 更可预期的路径，因为它避免了动态
注册往返，而不是因为 ARC-1 把注册存在内存里。

### "Token validation failed: not a valid XSUAA, OIDC, or API key token"（Copilot Studio）
Copilot Studio 会缓存初次登录时拿到的 access token。XSUAA token 1 小时后过期，而 Copilot Studio 并不总会自动刷新它们 —— 连接器会一直发送过期的 token，ARC-1 会正确地拒绝它。

修复方式：重新认证该连接。在你的 bot 中，打开 **Test** → **Connections** → ARC-1 连接旁的 ⋮ → **Authenticate**，或者在连接器页面上删除并重新添加该连接。

### OAuth 流程挂起或返回 400
检查 XSUAA 客户端 ID 是否匹配。运行 `cf env <app-name>`，在 XSUAA 绑定凭据中查找 `clientid`。

### "Authorization Request Error" / XSUAA 登录失败
检查错误的 issuer 以及实际发送给 XSUAA 的 `redirect_uri`。它应当是 ARC-1 的
公开 `/oauth/callback`，而不是 MCP 客户端的回环 URL。请遵循上面的回调列表指导。

## 架构

```
MCP Client (Claude Desktop, Cursor, MCP Inspector)
  │
  ├── GET /.well-known/oauth-authorization-server  ──→  OAuth metadata
  ├── GET /authorize?client_id=...&redirect_uri=... ──→  Proxied to XSUAA login
  ├── POST /token (authorization_code exchange)     ──→  Proxied to XSUAA token endpoint
  │
  └── POST /mcp (Bearer token)
        │
        ├── requireBearerAuth middleware
        │     └── Chained verifier: XSUAA → OIDC → API key
        │
        └── MCP Server (per-request)
              └── ADT Client → SAP System
```
