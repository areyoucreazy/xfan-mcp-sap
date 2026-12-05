# BTP ABAP 环境设置

如何把 ARC-1 指向 **SAP BTP ABAP 环境**（Steampunk）。SAP 侧的基础工作 —— 配置实例、ABAP 开发 booster、开发人员角色、服务密钥 —— 属于前提条件，不在本页范围内：见 [SAP 侧前提条件](btp-abap-prerequisites.md)。

有两种连接方式，二者不可互换：

| | **部署在 BTP Cloud Foundry 上**（推荐） | **本地服务密钥**（开发用） |
|---|---|---|
| SAP 身份 | 每位 MCP 用户自己的 SAP 用户（`OAuth2UserTokenExchange`） | 任何通过浏览器登录的人 —— 单一身份 |
| 登录 | 无头；由 Destination 服务交换用户的 JWT | 首次调用时打开浏览器（OAuth Authorization Code + PKCE） |
| 传输层 | `http-streamable`，多用户 | 笔记本上的 `stdio` |
| 无头 / 共享服务器 | ✅ | ❌ OAuth 回调绑定到环回地址 |
| Cloud Connector | 不需要 —— ABAP 环境面向互联网 | 不需要 |
| 设置 | [推荐：带按用户 Destination 的 BTP 部署](#推荐带按用户-destination-的-btp-部署) | [本地开发：服务密钥 + 浏览器登录](#本地开发服务密钥-浏览器登录) |

部署路径是 ARC-1 预期的使用方式 —— 一个集中管理的 BTP 原生服务，在 SAP 中以每位用户的身份行事（见[部署最佳实践](deployment-best-practices.md)）。服务密钥只在笔记本上使用。

!!! danger "使用 BTP ABAP 时不要设置 `SAP_DISABLE_SAML=true`"
    SAML/SAML2 禁用选项（SEC-09）是给本地部署系统准备的，会破坏 BTP ABAP /
    S/4HANA Public Cloud 的认证。参见 [enterprise-auth.md](enterprise-auth.md)。

## 开始之前

- ABAP 系统已就绪且 Eclipse ADT 可以登录 —— [SAP 侧前提条件](btp-abap-prerequisites.md)。
- ABAP 实例的一个**服务密钥**（两条路径都需要：直接使用，或作为 Destination 的 OAuth 客户端）。
- 已安装 ARC-1：`npm install -g arc-1`、`npx arc-1`，或 Docker 镜像 `ghcr.io/arc-mcp/arc-1`。
- 对于部署路径：ARC-1 部署在 Cloud Foundry 上，且**与 ABAP 环境位于同一子账号** ——
  见 [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md) 以及
  [跨子账号注意事项](#跨子账号时主体传播失败)。

## 推荐：带按用户 Destination 的 BTP 部署

部署在 Cloud Foundry 上的 ARC-1 会校验 MCP 用户的 XSUAA 令牌，Destination 服务把它交换成
ABAP 上下文令牌（`OAuth2UserTokenExchange`），每次 ADT 调用都以该用户身份运行 —— 因此 SAP 自身的
授权按用户生效，且不存在技术型 SAP 用户。这是直接的云到云调用：无需 Cloud Connector，也无需 Connectivity 服务。

SAP 为必须在用户上下文中调用另一个应用的应用记录了这一交换过程
（[OAuth User Token Exchange Authentication](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/oauth-user-token-exchange-authentication)）。

### 1. 绑定 BTP 服务

对于下文的手工 manifest 路径，请先准备好 [XSUAA 设置](xsuaa-setup.md#step-1-create-xsuaa-service-instance)中的路由专用文件。

```bash
cf create-service xsuaa application arc1-xsuaa -c xs-security.landscape.json
cf create-service destination lite arc1-destination
```

如果这些服务已由 MTA 纳管，请保留其生命周期，转而配置其模块属性，不要重复创建，也不要切换到手工 manifest。

### 2. 创建按用户 Destination

Destination 的 OAuth 客户端就是 ABAP 实例**自己的**服务密钥（`uaa` 段）。在 cockpit 中创建
（**Connectivity → Destinations**），或在创建 Destination 服务实例时以声明式方式创建
（`cf create-service destination lite arc1-destination -c dest.json`）：

```json
{ "init_data": { "instance": {
  "existing_destinations_policy": "update",
  "destinations": [{
    "Name": "ABAP_PP",
    "Type": "HTTP",
    "URL": "https://<guid>.abap.<region>.hana.ondemand.com",
    "ProxyType": "Internet",
    "Authentication": "OAuth2UserTokenExchange",
    "tokenServiceURL": "https://<subdomain>.authentication.<region>.hana.ondemand.com/oauth/token",
    "clientId": "<service-key uaa.clientid>",
    "clientSecret": "<service-key uaa.clientsecret>"
  }]
}}}
```

`URL` 就是服务密钥中的 `url` —— **`.abap.`** API 主机，绝不是 `.abap-web.` Fiori 主机。
`ProxyType: Internet` 让 ARC-1 绕开 Cloud Connector 代理。在 cockpit 中，同样的字段显示为
*Token Service URL*、*Client ID* 和 *Client Secret*
（[属性参考](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/oauth-user-token-exchange-authentication)）。

!!! warning "`OAuth2UserTokenExchange` 要求位于同一子账号"
    这是在*同一个身份区域*内进行的 XSUAA→XSUAA 交换：ARC-1 与 ABAP 环境必须位于
    **同一个 BTP 子账号**。跨子账号时 Destination 服务会失败并报
    `Token header claim [kid] references unknown signing key`，每次工具调用都返回
    `Principal propagation failed` —— 两种受支持的修复方案见[故障排查](#跨子账号时主体传播失败)。

### 3. 配置 ARC-1

```yaml
env:
  SAP_SYSTEM_TYPE: btp          # ABAP Cloud tool surface from startup
  SAP_TRANSPORT: http-streamable
  SAP_XSUAA_AUTH: "true"        # MCP clients authenticate via XSUAA OAuth
  SAP_PP_ENABLED: "true"        # per-user principal propagation
  SAP_PP_STRICT: "true"         # recommended: reject API-key / non-JWT tool calls
  SAP_BTP_DESTINATION: ABAP_PP
services:
  - arc1-xsuaa
  - arc1-destination
```

仓库自带一份现成的 manifest：[`manifest-btp-abap.yml`](https://github.com/arc-mcp/arc-1/blob/main/manifest-btp-abap.yml)
（`cf push -f manifest-btp-abap.yml`）。先以只读方式运行，验收通过后再放宽安全上限 ——
见 [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)。

### 4. 授予用户访问权

1. **BTP** —— 在 **Security → Role Collections / Users** 下，为每位 MCP 用户分配包含其所需 ARC-1 scope
   的角色集合（例如 `ARC-1
   Developer`）；XSUAA 只会为用户持有的 scope 签发令牌。参见[授权与角色](authorization.md)。
2. **ABAP** —— 同一用户在 ABAP 环境中需要 `SAP_BR_DEVELOPER` 业务角色
   （[前提条件，第 3 步](btp-abap-prerequisites.md#3-分配开发人员角色)）。

### 5. 验证

设置 `SAP_VERBOSE=true`，发起一次工具调用并检查 `cf logs arc1-btp-abap --recent`：

```
BTP destination resolved  destination:ABAP_PP  ppEnabled:true
PP: using destination-exchanged Bearer token (OAuth2UserTokenExchange)
[auth_pp_created] success:true  user:<the MCP user>
```

`auth_pp_created success:false` 表示 PP 设置失败。请结合 Destination
Service 诊断信息关联该请求；面向客户端的错误和审计日志可能会脱敏或省略敏感细节。

## 本地开发：服务密钥 + 浏览器登录

与 Eclipse ADT 使用的 OAuth 2.0 Authorization Code 流程相同：ARC-1 打开浏览器，你完成登录，
令牌缓存在内存中。在使用 `stdio` 的笔记本上没问题；但**不**适用于已部署或共享的
服务器，因为回调监听器绑定到环回地址。

### 配置 ARC-1

```bash
# Keep the key outside the repo
mkdir -p ~/.config/arc-1
cp ~/Downloads/service-key.json ~/.config/arc-1/btp-service-key.json
chmod 600 ~/.config/arc-1/btp-service-key.json

SAP_BTP_SERVICE_KEY_FILE=~/.config/arc-1/btp-service-key.json SAP_SYSTEM_TYPE=btp arc1
```

其他选择：`SAP_BTP_SERVICE_KEY='{"uaa":{…},"url":"…"}'`（内联 JSON，仅适用于短期的本地环境）
或 CLI 参数 `--btp-service-key-file` / `--btp-service-key`。

### MCP 客户端配置

在客户端的 stdio 服务器条目中设置两个环境变量 —— 文件其余部分沿用你客户端的常规格式
（[在 Claude 中安装](install-in-claude.md)、[本地开发](local-development.md#mcp-客户端配置)）：

```json
{
  "mcpServers": {
    "arc-1-btp": {
      "command": "npx",
      "args": ["-y", "arc-1"],
      "env": {
        "SAP_BTP_SERVICE_KEY_FILE": "/path/to/service-key.json",
        "SAP_SYSTEM_TYPE": "btp"
      }
    }
  }
}
```

Docker 的做法相同（挂载密钥后使用 `-e SAP_BTP_SERVICE_KEY_FILE=…`），但只适用于本地交互式运行，
且你的浏览器必须能够访问容器的回调端口。

### 首次登录

发起任意工具调用；浏览器会打开 BTP 登录页（IAS、SAP ID 服务、Entra ID 等），
认证完成后该调用即返回结果。ARC-1 使用带 PKCE 的 Authorization Code 流程，并对照绑定在 `localhost`
上的回调监听器校验 `state`（`SAP_BTP_OAUTH_CALLBACK_PORT`，默认自动分配），
随后在每次 ADT 调用时发送 `Authorization: Bearer <token>` —— CSRF 和 Cookie 的行为与本地部署一致。
令牌有效期由颁发方决定。ARC-1 会在可能时刷新过期的访问令牌；
若缺少刷新令牌或刷新令牌被拒绝，则需要重新用浏览器登录。当无法启动浏览器时，授权 URL 会输出到 stderr ——
只有在那个浏览器仍能访问环回回调时才可用，这排除了大多数远程主机。

### 冒烟测试

用上面的服务密钥配置启动 MCP 服务器，连接一个 stdio MCP 客户端，让它调用 `SAPSearch(query="ZCL_*")`。浏览器登录会在结果返回前完成。
`arc1 search` 之类的 CLI 直接命令不支持服务密钥 OAuth。也不能改用 `client_credentials` 令牌：ADT 需要
用户上下文，会返回 401。

## 系统类型：`SAP_SYSTEM_TYPE=btp`

务必设置。它会在**启动时**调整工具定义，而不是等第一次 `SAPManage probe` 之后才调整，
这样 LLM 永远不会看到 ABAP 环境并不存在的类型。不设置的话，ARC-1 会自动探测（默认 `auto`），
第一次 `tools/list` 仍可能列出本地部署类型。

## BTP ABAP 上的预期表现

| 工具 | 在 ABAP 环境上 |
|---|---|
| `SAPRead` | CLAS, INTF, FUNC, FUGR, DDLS, DCLS, DDLX, BDEF, SRVD, SRVB, SMBC, SKTD/KTD, TABL, [TABL/DTT 设置](tools.md#技术表设置), TTYP, DOMA, DTEL, ENQU, ENHO, MSAG, DEVC, TABLE_CONTENTS, TABLE_QUERY, SYSTEM, COMPONENTS, BSP/BSP_DEPLOY, API_STATE, INACTIVE_OBJECTS，以及需要探测开关才启用的服务端驱动类型（DESD, DTSC, CSNM, EVTB, EVTO, COTA, DSFD, DTDC, UIAD, DRTY, APLO, SAJC, SAJT, RONT, NONT, [TABL/DTI 索引](tools.md#经典二级索引)）。已移除：PROG, INCL, VIEW, TRAN, SOBJ, TEXT_ELEMENTS, VARIANTS, AUTH, FEATURE_TOGGLE/FTG2, VERSIONS, VERSION_SOURCE. |
| `SAPWrite` | CLAS, INTF, DDLS, DCLS, DDLX, BDEF, SRVD, SRVB, SKTD/KTD, TABL（+ `TABL/DT`、`TABL/DS`）、TABL/DTT（仅更新）、TTYP, DOMA, DTEL, MSAG, ENQU, ENHO（C1 已发布 BAdI 的 BAdI 实现），以及服务端驱动类型。`edit_text_symbols` 只写类的文本符号；用 `SAPRead(type="CLAS", include="text_symbols")` 读取它们。`SAP_SYSTEM_TYPE=btp` 时不提供 `edit_unit` / `add_unit` / `edit_content`。仅限 ABAP Cloud 语言版本和客户命名空间。 |
| `SAPContext` | CLAS, INTF, DDLS, TABL —— `action="impact"` 用于 CDS 影响范围分析。 |
| `SAPSearch` / `SAPNavigate` | 可用；范围为已发布的 SAP 对象以及自定义 Z/Y 对象。经典程序和 INCLUDE 不可搜索。 |
| `SAPQuery` | 自由格式 SQL 需要 `SAP_ALLOW_FREE_SQL=true`（表/CDS 预览需要 `SAP_ALLOW_DATA_PREVIEW=true`）。自定义表和已发布的 CDS 实体（`I_LANGUAGE`、`I_COUNTRY` 等）可用；SAP 标准表（`MARA`、`TADIR`、`DD02L` 等）被阻止 —— 报错会提示改用 CDS 视图。 |
| `SAPTransport` | 可用，但 `release` 会触发 gCTS Git 推送，而不是 TMS 导出 —— 这是软件组件模型，参见教程 [Transport a Software Component Between two Systems](https://developers.sap.com/tutorials/abap-environment-gcts..html)。 |
| `SAPActivate` / `SAPLint` | 不变。`SAPLint` 的 lint 在客户端执行；格式化和格式化程序设置会调用 SAP。 |
| `SAPDiagnose` | ATC 可用，除非你传入 `variant`，否则使用系统默认的检查变体（`ABAP_CLOUD_DEVELOPMENT_DEFAULT`）。 |
| `SAPManage` | `probe` 报告 `systemType: "btp"`。 |

当 ADT 公开相应集合时，`SAPRead` 支持 API 包（`SOD1`）和 API 包分配（`SOD2`）。
元数据以及 SOD2 的 OpenAPI/EDMX 已在 SAP_BASIS 921 SP03 上验证。
一个分配可以带空的 ORD 槽位。API 包写入仅限本地部署。

## 在 BTP 上写入对象

创建/更新已在 ABAP 环境上实测通过（`CLAS create → activate → read → delete`）。
当系统类型为 `btp` 时，ARC-1 会自动输出**符合云端要求的**创建体：去掉
本地部署用的 `adtcore:masterSystem` / `adtcore:responsible`，并加上
`abapLanguageVersion="cloudDevelopment"`；owner 取自你的 JWT。

| 对象族 | 状态 |
|---|---|
| CLAS, INTF, DDIC（DOMA, DTEL, TABL, MSAG） | 实测通过 |
| RAP 技术栈 —— BDEF, SRVD, SRVB 创建 | 实测通过；SRVB 的 `update` 也可（完整的元数据替换会合并到已有绑定之上，因此只改描述会保留已绑定的 `serviceDefinition`） |
| 服务端驱动对象（DESD, DTSC, CSNM, EVTB, EVTO, COTA） | 实测通过；其最小化的 `blue:blueSource` 请求体按构造就不带 owner/system 属性 |
| DSFD, DTDC, DRTY | 已注册且具备 `btp` 能力，但仅在本地部署 7.58 / 8.16 上实测通过；与其他服务端驱动类型一样受探测开关控制 |
| APLO, SAJC, SAJT | 在 920 上实测了创建/读取/更新/删除；APLO 保存后立即激活，SAJC/SAJT 需要激活。目录删除可能返回“Publishing in process”；检查并在发布完成后重试。早期 APLO 的一次 403 `S_ABPLNGVS` 在全新对象上未能复现。删除过的目录在一个 `ZLOCAL` 包中残留了 `SUSH` 目录条目，导致该包无法删除；SAP 官方修复方案仍未确认。参见[证据与清理限制](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-09-28-aplo-sajc-sajt-adt-contract.md)。 |
| RONT, NONT（SAP 对象类型，节点类型） | 在 BTP ABAP 环境上可创建、更新、激活和删除，包括 RONT 上的 KTD；参见[契约说明](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-31-ront-nont-adt-contract.md) |
| ENQU（锁对象） | 在 BTP 试用系统上实测通过：创建、激活、更新、读取、删除 |
| UIAD（启动台应用描述符项） | 实践中只能读取 —— SAP 在本地部署上拒绝 `create`（"LADI edits need the ABAP Cloud language version"）；在 ABAP 环境上写入尚未验证 |

两个前提条件：

1. **启用写操作** —— `SAP_ALLOW_WRITES=true`。
2. **指向真实的开发包** —— 不能是 `$TMP`（此处不存在），也不能是结构包
   `ZLOCAL`。请在 `ZLOCAL` 下创建一个开发子包
   （[前提条件，第 6 步](btp-abap-prerequisites.md#6-开发包仅写操作)），然后
   放行它：

   ```bash
   SAP_ALLOW_WRITES=true
   SAP_ALLOWED_PACKAGES=Z*          # or the exact package, e.g. ZARC1_DEV
   ```

!!! note "在 BTP 上创建包"
    `SAPManage(action="create_package")` 在 `systemType=btp` 时输出符合云端要求的请求体：它把
    包嵌套在结构包 `superPackage`（例如 `ZLOCAL`）之下，把软件组件设为 `ZLOCAL`，
    并以**内部 ABAP 用户**作为 `responsible` 发送。省略该参数则使用当前 ADT
    用户的内部名称，包括在全新会话中首次创建时。若 ADT 系统信息不可用，
    ARC-1 会使用同一客户端此前创建云端对象时得到的 `createdBy`。
    你也可以显式传入 `responsible="<internal user>"`。SAP 在此处拒绝 IAS 邮箱地址。

## 与本地部署的差异

该系统是 **ABAP Cloud**：受限于 "ABAP for Cloud Development"，只允许 C1 已发布的 API，仅支持 ADT
（不支持 SAP GUI），使用 `Z`/`Y` 命名空间，以及以 gCTS 软件组件取代经典 TMS —— SAP 的
[ABAP Cloud Development Model](https://help.sap.com/docs/abap-cloud/abap-cloud/abap-cloud-in-nutshell)
是权威参考。它对 ARC-1 意味着什么：

- 平台没有概念的类型会从工具 Schema 中移除 —— 见
  [预期表现](#btp-abap-上的预期表现)。
- 数据访问仍受常规开关约束（`SAP_ALLOW_DATA_PREVIEW`、`SAP_ALLOW_FREE_SQL`），而且
  即使你启用了它们，后端仍会阻止访问 SAP 标准表。
- `SAPTransport release` 是 Git 推送，因此以传输为形态的工作流行为有所不同。

## 配置参考

### 已部署的 BTP CF Destination

| 变量 / 参数 | 说明 |
|---|---|
| `SAP_BTP_DESTINATION` | `Authentication=OAuth2UserTokenExchange` 的 Destination。在启动时解析；变更需要重启。 |
| `SAP_BTP_PP_DESTINATION` | 可选，单独指定按用户 Destination 的名称；缺省回退到 `SAP_BTP_DESTINATION`。 |
| `SAP_PP_ENABLED=true` / `--pp-enabled` | 启用按用户 Destination 路径 |
| `SAP_PP_STRICT=true` / `--pp-strict` | 推荐；拒绝 API key / 非 JWT 的工具调用。仅当要在同一实例中同时运行 PP 和 API key 时才设为 `false`（此时 API key 调用使用共享身份）。 |
| `SAP_XSUAA_AUTH=true` / `--xsuaa-auth` | MCP 客户端通过 XSUAA OAuth 认证 |
| `SAP_SYSTEM_TYPE=btp` / `--system-type btp` | 启动时即使用 ABAP Cloud 工具定义 |

### 本地服务密钥 OAuth

| 变量 / 参数 | 说明 |
|---|---|
| `SAP_BTP_SERVICE_KEY_FILE` / `--btp-service-key-file` | 服务密钥 JSON 的路径 |
| `SAP_BTP_SERVICE_KEY` / `--btp-service-key` | 内联服务密钥 JSON |
| `SAP_BTP_OAUTH_CALLBACK_PORT` / `--btp-oauth-callback-port` | OAuth 回调使用的环回端口（默认：自动） |
| `SAP_SYSTEM_TYPE` / `--system-type` | `auto`（默认）、`btp`、`onprem` |

完整的选项语义：[配置参考](configuration-reference.md#b3-btp-abap-environment直接-oauth)。

## 故障排查

### 跨子账号时主体传播失败

**现象：** MCP 登录正常，但每次工具调用都失败，报 `Principal propagation failed:
Destination Service auth token error … Token header claim [kid] references unknown signing key`（或
`Unable to map issuer: No identity provider found for issuer …`），审计日志显示
`auth_pp_created success:false`。

**原因：** ARC-1 的 XSUAA 与 ABAP 环境位于**不同的 BTP 子账号**。XSUAA 令牌
以子账号为作用域，因此 ABAP 环境的 XSUAA 不信任来自另一个
子账号的签名密钥。该问题在 [#434](https://github.com/arc-mcp/arc-1/issues/434) 中被端到端复现；ARC-1
会透出 Destination 服务自身的错误。

**修复 —— 二选一**（SAP 的规则见 [Routing via Destination](https://help.sap.com/docs/ABAP_ENVIRONMENT/250515df61b74848810389e964f8c367/97d7a02cd6fd4f579fd96f41ee0d0c1d.html)：
同一子账号 → `OAuth2UserTokenExchange`，不同子账号 → `SAMLAssertion`）：

1. **同一子账号（最简单）：** 把 ARC-1 部署到 ABAP 环境的子账号中，并保持
   destination 不变。这就是 ARC-1 的单实例单系统模型。
2. **不同子账号：** 把 destination 切换为 `SAMLAssertion`（或
   `OAuth2SAMLBearerAssertion`），并在 ABAP 环境的子账号中把源子账号的 Destination 服务注册为受信任的
   IdP —— 参见
   [OAuth SAML Bearer Assertion Authentication](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/oauth-saml-bearer-assertion-authentication)
   和 [User Propagation via SAML 2.0 Bearer Assertion Flow](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/user-propagation-via-saml-2-0-bearer-assertion-flow)。
   ARC-1 无需改动 —— 它同时消费 assertion 和 Destination
   服务返回的 bearer 令牌（这与 S/4HANA Public Cloud 使用的代码路径相同，已在后者而非在
   ABAP 环境上验证）。

### 登录成功后仍返回 401

令牌已签发但被 SAP 拒绝 —— 通常是缺少 `SAP_BR_DEVELOPER` 业务角色
（[前提条件](btp-abap-prerequisites.md#3-分配开发人员角色)）。BTP 角色集合不能
替代它。

### 特定 ADT 端点返回 403

登录正常，但某个端点不行：业务角色缺少该授权，或者跨系统
场景（例如远程 ATC）需要通信排列。参见
[SAP 侧故障排查表](btp-abap-prerequisites.md#故障排查sap-侧)。

### 浏览器打开了但登录失败 / 浏览器始终不打开

确认服务密钥是当前有效的（不确定就在 cockpit 中重新创建），且其 `uaa.url`
与系统所在区域一致。当 ARC-1 无法启动浏览器时，它会把授权 URL 打到日志 ——
只有在那个浏览器仍能访问环回回调时，复制粘贴才有效，这排除了大多数远程
和无头主机。在那些环境中请改用[已部署的 destination 路径](#推荐带按用户-destination-的-btp-部署)。

### `curl` 能连通但 ARC-1 不行

用 `--verbose` / `SAP_VERBOSE=true` 运行并阅读 stderr：它会显示解析出的 URL、OAuth 流程
以及每个 ADT 请求。检查服务密钥路径可读，并确认 URL 是 `.abap.` API
主机。

### 免费套餐系统上出现超时 / `ECONNREFUSED`

免费套餐实例会自动停止；请从 Landscape Portal 重启
（[前提条件](btp-abap-prerequisites.md#1-配置实例)）。

## 参考

- [SAP 侧前提条件](btp-abap-prerequisites.md) —— 配置实例、booster、开发人员角色、服务密钥
- [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md) · [BTP Destination 设置](btp-destination-setup.md) · [主体传播](principal-propagation-setup.md)
- [S/4HANA Public Cloud](s4hana-public-cloud.md) —— 同系列的 ABAP Cloud 设置（`SAMLAssertion`）
- SAP：[OAuth User Token Exchange Authentication](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/oauth-user-token-exchange-authentication) · [Routing via Destination](https://help.sap.com/docs/ABAP_ENVIRONMENT/250515df61b74848810389e964f8c367/97d7a02cd6fd4f579fd96f41ee0d0c1d.html)
- 针对 BTP ABAP 系统测试 ARC-1（贡献者）：[认证测试流程](auth-test-process.md#btp-abap-environment服务密钥)
- 设计背景：[BTP ABAP Environment connectivity report](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/completed/2026-04-01-btp-abap-environment-connectivity.md)
