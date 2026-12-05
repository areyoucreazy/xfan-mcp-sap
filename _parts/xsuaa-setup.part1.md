# 面向 MCP 原生客户端的 XSUAA OAuth

本指南介绍如何配置 BTP XSUAA 认证，使 MCP 原生客户端（Claude Desktop、Cursor、VS Code、MCP Inspector）在连接 ARC-1 时能够通过 OAuth 完成认证。

**正在更新已有安装？** 请先看[升级对照表](#upgrading-an-existing-deployment)，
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
聊天窗口或工单中。对于常规的功能角色，请继续到[第 3 步](#step-3-assign-role-collections)。
如需按目标做限制，请在完成本检查后回到[目标访问流程](multi-target-authorization.md)；
它要求在分配受限用户之前先验证强制执行已生效。

MTA 会自动在其部署路由上注册 ARC-1 的 `/oauth/callback` 和 `/oauth/logged-out`。
可选的 UI 扩展还会注册 AppRouter 的 `/login/callback`。
不需要为每个客户端添加 XSUAA 条目。对于配置了 `ARC1_PUBLIC_URL` 的外部网关或路径
前缀，请参考[自定义公开 URL 示例](#custom-public-url)。

**使用手工管理的应用或客户自有服务？** 请先确定归属方。下面的创建
命令仅用于新建的、手工管理的 XSUAA 实例。对于已有实例，请检查
它并商定描述文件的更新，而不是重建它。MTA 与手工的生命周期变更
不能争夺归属权。参见[配置归属](btp-administration.md#configuration-ownership)。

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
遵循[更新 xs-security.json](#updating-xs-securityjson)。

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
> [稳定的 DCR 签名密钥](#stable-dcr-signing-key-recommended)。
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

**想要一个只限于特定包的开发者**？请在单目标实例上设置 `ARC1_USER_PACKAGE_AUTHORIZATION=xsuaa-attribute`，用随附的 `MCPPackageDeveloper` 模板创建带静态 `arc1_packages` 取值的角色（例如 `ZMIG/**`），并分配它，而不是更宽泛的开发者角色。管理员需要一个带取值 `*` 的角色。多个角色的 scope 和属性取值是取并集的，因此同时持有 `*` 角色的用户不会被收窄。有关吊销延迟，参见[按用户的包白名单](authorization.md#per-user-package-allowlist)。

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

