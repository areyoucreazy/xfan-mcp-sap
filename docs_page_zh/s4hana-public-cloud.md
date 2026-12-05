# SAP S/4HANA Public Cloud 配置

ARC-1 通过 ADT 连接 **SAP S/4HANA Cloud Public Edition（开发者扩展性 / ABAP Cloud）**，且**仅使用主体传播**。

> **主体传播是访问 S/4HANA Public Cloud 上 ADT 的唯一受支持方式。**
> 既没有技术用户 / Basic 认证路径，也没有本地的服务密钥浏览器流程（不同于
> [BTP ABAP Environment](btp-abap-environment.md)）。ARC-1 必须运行在 **BTP Cloud Foundry** 上，并通过 `SAMLAssertion` BTP Destination
> 以**每个 MCP 用户自己的 S/4HANA Cloud 身份**行事——这与
> **SAP Business Application Studio（BAS）所用的 Destination 类型和配置完全相同**。

如果你已经为 ABAP 开发把 BAS 连接到你的 S/4HANA Cloud 系统，可以**复用那个
完全相同的 Destination**——只需把 ARC-1 指向它。Destination 配置遵循 SAP 教程
[Connect SAP Business Application Studio and SAP S/4HANA Cloud System](https://developers.sap.com/tutorials/abap-custom-ui-bas-connect-s4hc.html)。

> **不要设置 `SAP_DISABLE_SAML=true`。** 这个 SAML 禁用选项是给本地部署系统用的，会破坏
> S/4HANA Public Cloud 的认证。参见 [enterprise-auth.md](enterprise-auth.md)。

## 工作原理

```
MCP Client (user JWT — XSUAA / OIDC)
  │
  ▼
ARC-1 on BTP Cloud Foundry (/mcp)
  │  validates the user JWT, passes it to the Destination service as X-User-Token
  ▼
BTP Destination service (SAMLAssertion destination)
  │  mints a per-user SAML assertion (NameID = user email)
  ▼
ARC-1 sends:  Authorization: SAML2.0 <assertion>
              x-sap-security-session: create        (direct, Internet — no Cloud Connector)
  ▼
S/4HANA Cloud (Communication System = trusted SAML Bearer Assertion Provider)
  │  validates the assertion, maps the email to a business user
  ▼
ADT request runs as that individual S/4HANA Cloud user (their own authorizations apply)
```

因此，每个 MCP 用户在 S/4HANA Cloud 中都以自己的身份行事——没有共享的 SAP 凭据，具备完整的
按用户审计轨迹。SAP 在首次调用时返回一个安全会话 Cookie（`x-sap-security-session: create`），
ARC-1 的 Cookie 罐会在该会话的剩余部分复用它。

## 前置条件

- ARC-1 已部署在 **BTP Cloud Foundry** 上（`http-streamable` 传输层）——参见 [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)
- 基于 JWT 的 MCP 客户端认证可用（[XSUAA](xsuaa-setup.md) 或 [OIDC](oauth-jwt-setup.md)）
- 绑定到 ARC-1 的 **XSUAA** + **Destination** 服务实例（不需要 Connectivity 服务 / Cloud Connector——该系统面向互联网）
- 每个 MCP 用户都要有一个 S/4HANA Cloud 用户（业务用户），其**邮箱与 JWT 一致**，并持有一个具备 **ABAP 开发者（开发者扩展性）**授权的业务角色——与通过 BAS/ADT 开发所需的访问权限相同
- 对 S/4HANA Cloud 系统（通信管理）和 BTP 子账户的管理员权限

## 第 1 步：在 S/4HANA Cloud 上建立 SAML 信任

这与 BAS 的连接配置完全相同——遵循 SAP 教程
[Connect SAP Business Application Studio and SAP S/4HANA Cloud System](https://developers.sap.com/tutorials/abap-custom-ui-bas-connect-s4hc.html)。
概要：

1. **BTP 子账户 → Connectivity → Destination Trust**：选择 **Generate Trust**（如果还没有信任
   证书），然后 **Export** 导出子账户的签名证书（PEM）。
2. **S/4HANA Cloud → Communication Systems** 应用：创建一个系统（例如 `BAS_<subaccount-subdomain>`）：
   - **General → Technical Data**：启用 **Inbound Only**。
   - **General → Identity Provider / OAuth 2.0 / SAML**：把 **SAML Bearer Assertion Provider** 设为 **ON**，上传导出的 BTP 证书，并把 **SAML Bearer Issuer** 设为证书的 Subject CN。

开发者连接既不需要通信*排列*（arrangement），也不需要通信*用户*——
SAML 断言携带真实用户身份（邮箱），S/4HANA Cloud 会把它映射到业务用户。

## 第 2 步：创建 `SAMLAssertion` Destination

在 BTP 子账户中（**Connectivity → Destinations**）创建该 Destination——或者**复用你
现有的 BAS Destination**（名字形如 `<SYSTEM_ID>_SAML_ASSERTION` 的那个）。以下是来自
SAP 教程的取值：

| 属性 | 值 |
|---|---|
| **Name** | `<SYSTEM_ID>_SAML_ASSERTION`（你自己定——`SAP_BTP_PP_DESTINATION` 指向的就是它） |
| **Type** | `HTTP` |
| **URL** | 你的 S/4HANA Cloud 系统 URL，例如 `https://my<NNNNN>-api.s4hana.cloud.sap` |
| **Proxy Type** | `Internet` |
| **Authentication** | `SAMLAssertion` |
| **Audience** | S/4HANA Cloud 的 OAuth 2.0 SAML2 audience（系统的 SAML2 本地提供方名称） |
| **AuthnContextClassRef** | `urn:oasis:names:tc:SAML:2.0:ac:classes:PreviousSession` |
| **Client Key** | 留空（勾选「set empty」） |
| **Name ID Format** | `urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress` |

附加属性（面向 BAS；对 ARC-1 无害，如果复用 BAS Destination 就保留它们）：

| 属性 | 值 |
|---|---|
| `HTML5.DynamicDestination` | `true` |
| `HTML5.Timeout` | `60000` |
| `WebIDEEnabled` | `true` |
| `WebIDEUsage` | `odata_abap,dev_abap` |

还要启用 **Use default JDK truststore**，以便信任公开的 S/4HANA Cloud TLS 证书。

> ARC-1 只消费该 Destination 的 `SAMLAssertion` 认证流程——它把断言原样转发为
> `Authorization` 加上 `x-sap-security-session: create`。`WebIDE*` / `HTML5.*`
> 属性是 BAS 的提示信息，ARC-1 会忽略它们。

## 第 3 步：绑定 BTP 服务

ARC-1 只需要 **XSUAA**（MCP 客户端登录）和 **Destination**——不需要 Connectivity 服务，因为
云到云的调用没有 Cloud Connector：

对于手工的非 MTA 部署，请先创建
[XSUAA 配置](xsuaa-setup.md#step-1-create-xsuaa-service-instance)中描述的按路由划分的 XSUAA 文件。

```bash
cf create-service xsuaa application arc1-xsuaa -c xs-security.landscape.json
cf create-service destination lite arc1-destination
```

## 第 4 步：配置 ARC-1

```yaml
env:
  SAP_SYSTEM_TYPE: btp                       # ABAP Cloud tool surface from startup
  SAP_TRANSPORT: http-streamable
  SAP_XSUAA_AUTH: "true"                     # MCP clients authenticate via XSUAA OAuth
  SAP_PP_ENABLED: "true"                     # per-user principal propagation
  SAP_PP_STRICT: "true"                      # recommended: keep this instance JWT-only
  SAP_BTP_DESTINATION: <SYSTEM_ID>_SAML_ASSERTION  # startup target
  SAP_BTP_PP_DESTINATION: <SYSTEM_ID>_SAML_ASSERTION
services:
  - arc1-xsuaa
  - arc1-destination
```

对每个请求，ARC-1 校验 MCP 用户的 JWT，让 Destination 服务签发一份按用户的 SAML
断言，并把它发送到 S/4HANA Cloud。SAP 看到的是真实的终端用户，因此 SAP 端的授权
按用户生效。ARC-1 会识别 `ProxyType: Internet` 并**直接**连接——Cloud Connector
代理只用于本地部署的 Destination。

## 第 5 步：授予用户访问权

1. **BTP**——为每个 MCP 用户分配一个角色集合，授予其所需的 ARC-1 作用域（例如 `ARC-1 Developer`）；XSUAA 只会为用户实际持有的作用域签发令牌。
2. **S/4HANA Cloud**——对应的业务用户（与 JWT 邮箱相同）必须持有一个具备 **developer extensibility / ABAP development** 授权的业务角色。如果没有，即使 SAML 断言被接受，ADT 调用也会因登录/授权错误而失败。

## 预期能力（ABAP Cloud）

S/4HANA Public Cloud 的开发者扩展性就是 **ABAP Cloud**——与
[BTP ABAP Environment](btp-abap-environment.md#与本地部署的差异)相同的受限功能面：仅限已发布 API（C1）、
仅限 ADT（没有 SAP GUI）、`Z`/客户命名空间、产品特定的传输工作流，以及在
`SAPQuery` 中屏蔽 SAP 标准表（请使用已发布的 CDS 视图）。设置 `SAP_SYSTEM_TYPE=btp` 会在启动时就暴露 ABAP Cloud 的工具
定义；参见 [BTP ABAP Environment → What to Expect](btp-abap-environment.md#btp-abap-上的预期表现)。

## 验证

设置 `SAP_VERBOSE=true` 后发起任意工具调用（例如「search for ZCL_* classes」），并检查
ARC-1 日志：

- `Destination Service PP response`——列出该 Destination 返回的 SAML 认证令牌条目
- `BTP destination resolved (per-user) … hasSamlAssertion:true`
- `auth_pp_created … success:true`
- 一次被允许的 `SAPRead` 返回数据；请云管理员在产品提供的审计设施中佐证该用户。`SYSTEM.user` 不是后端身份证据

## 故障排查

### `auth_pp_created success:false … no SAML assertion returned`
该 Destination 没有返回 SAML 断言。检查该 Destination 的 `Authentication` 是否正好是
`SAMLAssertion`，BTP destination-trust 证书是否已上传到 S/4HANA Cloud 的
Communication System，以及 **SAML Bearer Assertion Provider** 是否为 **ON**。

### 断言被接受，但 ADT 返回 401 /「not successfully logged on」
SAML NameID（用户邮箱）没有映射到某个已授权的 S/4HANA Cloud 用户。确认存在一个
**邮箱与 JWT 相同**的业务用户，并且它持有一个 **developer（developer extensibility）**
业务角色。

### 只有在绑定了 Connectivity 服务时请求才失败/超时
互联网 Destination 必须直连。ARC-1 已经把 `ProxyType: Internet` 的 Destination
直接路由出去（connectivity 代理只用于 `OnPremise`）；请确认该 Destination 的 **Proxy Type**
是 `Internet`。

### 查看 SAP 原始的拒绝文本
`ARC1_LOG_HTTP_DEBUG=true` 不会在审计日志中暴露原始响应体：请求体仍会被脱敏，401/403 的响应体也会被省略。请使用状态码、失败阶段事件和请求 ID，然后请 SAP 管理员检查后端诊断信息。参见 [日志分析](log-analysis.md)。

## 参考

- SAP 教程——[Connect SAP Business Application Studio and SAP S/4HANA Cloud System](https://developers.sap.com/tutorials/abap-custom-ui-bas-connect-s4hc.html)（ARC-1 复用的 Destination + 信任配置）
- [主体传播配置](principal-propagation-setup.md)——深入讲解 ARC-1 的按用户认证（包括本地部署的 Cloud Connector 变体）
- [BTP Destination 配置](btp-destination-setup.md) · [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)
- [BTP ABAP Environment](btp-abap-environment.md)——紧密相关的 Steampunk 配置（`OAuth2UserTokenExchange`）
