# Principal Propagation 配置

通过 BTP Destination Service 和 Cloud Connector，让每个 MCP 用户的 SAP 请求都以他自己的身份完成认证。多目标仅 PP 部署不需要共享的 SAP 密码。当前的单目标 `/mcp` 拓扑还会额外使用一个最小权限的 Basic destination，用于启动时的目标解析和功能发现；已认证的工具调用仍然仅走 PP，绝不回退到该身份。

请与 Connector、Basis 和 IAM 的负责人共同确认目标系统/client、后端用户和应用身份。[可选的工作表](btp-setup-worksheet.md)可以记录这一交接。

## 何时使用

- 需要按用户进行 SAP 授权的企业环境
- 合规/审计要求（谁在 SAP 里做了什么）
- 不同用户应当具有不同 SAP 权限时
- 不需要共享启动身份的多目标仅 PP 部署

## 架构

```
MCP Client (JWT)
  │
  ▼
ARC-1 (/mcp or a multi-target route)
  │  validates JWT (OIDC or XSUAA)
  │  passes X-User-Token to Destination Service
  ▼
BTP Destination Service
  │  resolves per-user destination (PrincipalPropagation type)
  ▼
Connectivity Proxy
  │
  ▼
Cloud Connector
  │  propagates user identity via client certificate
  ▼
SAP ICM
  │  CERTRULE / VUSREXTID maps certificate to SAP user
  ▼
SAP user session (per-user)
```

该图展示的是一次已认证的工具请求。对于单目标 `/mcp`，独立的 Basic
启动 destination 会在终端用户 JWT 出现之前建立 URL/client 配置。它不
属于这条请求路径，也绝不会在 PP 失败后作为回退。

## 前置条件

- 基于 JWT 的 MCP 认证可用（[OIDC 配置](oauth-jwt-setup.md)或 [XSUAA 配置](xsuaa-setup.md)）
- ARC-1 已部署到 BTP Cloud Foundry
- Destination + Connectivity 服务实例已绑定到 ARC-1 应用
- Cloud Connector 已连接到你的 BTP 子账号
- SAP 系统可从 Cloud Connector 访问

## 快速路径：对每个 SAP 系统重复以下步骤

主体传播有若干层级，但只要按这个顺序配置，可重复的设置步骤就很短：

| 步骤 | 配置内容 | 完成标志 |
|------|-----------|-------------------|
| 1 | 选择一个稳定的 Cloud Connector 虚拟主机/端口，以及一个稳定的 SAP 内网 DNS 名称/HTTPS 端口。 | SAP 服务器证书的 DNS SAN 中包含该内网 DNS 名称。 |
| 2 | 在 Cloud Connector 中配置系统证书、CA 证书、身份提供商信任，以及诸如 `CN=${email}` 的主题模式。 | 为真实用户生成的示例证书包含预期的主题和签发者。 |
| 3 | 添加一个 HTTPS 映射并启用严格的用户证书传播，暴露 `/sap/bc/adt` 及其全部子路径，并把 SAP 服务器证书或其签发 CA 加入后端信任存储。 | Cloud Connector 的内部连接检查在不回退到系统证书的情况下成功。 |
| 4 | 在 SAP 中，于活动的 SSL Server Standard PSE 里信任 Cloud Connector 的系统证书签发者和用户证书 CA。 | 证书在 ICM 或系统重启后依然存在。 |
| 5 | 启用该 SAP kernel 支持的客户端证书生效配置和受信任反向代理 profile 设置。 | ICM 启动时不会出现未知或未激活的 profile 参数。 |
| 6 | 在 SU01 中维护该用户准确的传播邮箱地址。 | 该值与邮箱 claim 完全一致，包括拼写。 |
| 7 | 在 CERTRULE 中把示例证书的 Subject/CN 映射到 E-Mail，并把规则限制为 Cloud Connector CA 签发者。 | CERTRULE 同时显示 **Certificate mapped with rule ...** 和 **Mapped email exists**，且指向预期的 SAP 用户。 |
| 8 | 创建子账号 `PrincipalPropagation` destination；多目标模式下还要添加 ARC-1 属性。单目标 `/mcp` 还需创建其显式命名的最小权限 Basic 启动 destination。 | 保存的 URL 与 Cloud Connector 虚拟主机/端口完全一致，且 client 明确。 |
| 9 | 重启 ARC-1，执行一次安全读取，然后与 Basis 一起[验证后端身份](#验证后端身份)。 | 读取成功与关联的 SAP 用户/client 证据分别记录在案。 |

一个 Cloud Connector CA 和主题模式可以服务多个 SAP 系统。每个 SAP 系统仍需要
自己的 HTTPS 信任、ICM/profile 设置、CERTRULE 映射和 SAP 用户。每个 SAP 系统/client 也
需要自己的 BTP destination 和 Cloud Connector 映射。

对于 SAP ABAP Platform Trial 容器，
[试用指南](sap-trial-setup.md#通过-cloud-connector-实现主体传播)列出了
容器特有的取值和坑。

### 已知可用的路由形态

虚拟名称和内网名称用途不同，不必相等：

```text
BTP destination URL:  http://s4d-pp:50101
                            │ virtual host/port
Cloud Connector:      s4d-pp:50101
                            │ HTTPS + X509_RESTRICTED
SAP internal endpoint: s4d.internal.example:50001
SAP HTTPS certificate: DNS SAN = s4d.internal.example
```

BTP destination URL 可以使用 `http://`，因为它寻址的是 Cloud Connector 的虚拟映射。
从 Cloud Connector 到 SAP 的连接必须使用 HTTPS，这样才能出示并校验传播的客户端证书。

## 第 1 步：创建 BTP Destination

在 BTP Cockpit（**Connectivity > Destinations**）中，为每个需要按用户访问的 SAP
系统/client 创建一个子账号 destination：

| 属性 | 值 |
|----------|-------|
| Name | `ARC1_A4H_100_PP`（名称由你决定） |
| Type | HTTP |
| URL | `http://<cloud-connector-virtual-host>:<virtual-port>` |
| Proxy Type | OnPremise |
| Authentication | PrincipalPropagation |
| `sap-client` | SAP client，例如 `100` |

对于[多目标 v1](multi-target-setup.md)，还要设置 `sap-sysid`、`Description` 和
`arc1.enabled=true`。每个系统/client 一个 PP destination 就足够了；不需要 Basic 认证的技术用户
destination。

对于当前的单目标本地部署 `/mcp` 运行时，请同时配置
`SAP_BTP_DESTINATION=<least-privileged-startup-destination>` 和
`SAP_BTP_PP_DESTINATION=<principal-propagation-destination>`。启动 destination 提供
URL/client，并在 JWT 存在之前支持功能发现；请从
[启动用户授权](btp-destination-setup.md#启动用户的授权)中的版本相关角色证据开始。在 `SAP_PP_ENABLED=true` 和
`SAP_PP_STRICT=true` 下，已认证的工具调用只使用 PP destination；PP 失败绝不会回退
到启动用户。参见 [BTP Destination 参考](btp-destination-setup.md#按用户-pp-mcp)。

## 第 2 步：配置 Cloud Connector

1. 把 Cloud Connector 连接到同一个 BTP 子账号，并在 **Principal Propagation** 下同步该子账号的身份
   提供商。把目标身份提供商标记为受信任。
2. 在 **Configuration > On Premises** 下，配置两份不同的证书：
   - **系统证书**，用于把 Cloud Connector 认证为受信任的反向代理；
   - **CA 证书**，用于签发短期的按用户证书。
3. 添加一条主题模式规则，例如 `CN=${email}`，并为一个
   真实用户生成示例证书。请使用每一个被接受的 XSUAA 用户 token 中都存在且稳定的 claim。
4. 添加系统映射，其虚拟主机/端口必须与 BTP destination 完全一致。云端
   URL 可以是 HTTP，但映射到 SAP 的内网连接必须是 HTTPS。
5. 选择严格的用户 X.509 证书传播，不回退到系统证书。在较新的
   Cloud Connector 版本上，选择 **X.509 Certificate** 并保持 **System Certificate for Logon**
   未勾选。在较旧版本上，选择 **X.509 Certificate (strict usage)**，其内部
   表示有时为 `X509_RESTRICTED`。常规模式允许回退到系统
   证书，不适用于 ARC-1 的 PP 路由。
6. 让 SAP HTTPS 证书对该映射的内网主机名有效。优先使用出现在证书 DNS SAN 中的
   DNS 名称：当内网主机是 IP 字面量时，某些 Cloud Connector 主机名校验路径不接受 IP SAN。不要通过关闭
   后端证书检查来解决名称不匹配。Cloud Connector 默认不信任任何后端证书：请把该
   证书的签发 CA（或自签名证书本身）加入 **Configuration > On Premises** 下的 **Backend Trust Store**
   允许列表。

<a id="required-cloud-connector-resource-paths"></a>

### Cloud Connector 资源路径

对于仅 ADT 的初始 profile，暴露 `/sap/bc/adt` 并使用 **Path and all sub-paths**。这些
profile 会禁用 gCTS、FLP 和 UI5 Repository 探针。
[Cloud Connector URL 路径参考](btp-destination-setup.md#cloud-connector-url-路径参考)
负责说明可选路径、功能设置和探针行为。在所选拓扑支持的工具范围内启用额外
能力时请查阅它。除非有其他有文档说明的集成需要，否则避免暴露 `/`。

## 第 3 步：配置 SAP 系统

SAP 系统必须信任 Cloud Connector 的证书并把它们映射到 SAP 用户。

### 证书信任（STRUST）

在 SAP 的 **SSL Server Standard** PSE 中，导入流程两部分所需的信任锚：

1. Cloud Connector 系统证书的**直接签发 CA**（若系统证书为自签名，则导入系统证书
   本身）；以及
2. 签发短期用户证书的 Cloud Connector CA 证书。

对于企业 PKI，请确定系统证书的**实际签发者**；
它可能是一个中间 CA。在所报告的部署中，只信任
根证书和用户证书 CA 会导致双向认证失效，直到
加入系统证书的签发中间 CA 才恢复正常。请遵循 SAP 的
[ABAP 信任流程](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/configure-principal-propagation-for-https)
并在活动 PSE 的证书列表中核实签发者。不要导入
无关的 CA，也不要假定每个 `502` 都是这个原因。请对每个后端系统
重复信任与用户映射验证。

保存 PSE 并核实活动的 ICM 进程正在使用它。容器镜像或启动作业可能在重启时重建
PSE；若如此，请让修复持久化，并在真正重启后再次测试。

### 证书映射（CERTRULE 或 VUSREXTID）

配置证书主题如何映射到 SAP 用户：

- **CERTRULE**（事务 `/nCERTRULE`）：基于规则的映射（例如把主题 CN 映射到用户的
  邮箱地址）
- **VUSREXTID**（通过 SM30 维护表 `VUSREXTID`）：显式的用户到证书主题映射

`login/certificate_mapping_rulebased = 1` 选择 CERTRULE；此时在 SM30 中针对 `VUSREXTID` 会提示
证书登录是基于规则的。对于显式的 `VUSREXTID` 条目，请把该参数设为 `0`。

对于 `CN=${email}`，每个 SAP 用户在 SU01 中都需要完全相同的邮箱值。请先把示例用户
证书导入 CERTRULE 并在那里测试规则，然后再测试 ARC-1。

请使用由 Cloud Connector 配置生成、且将服务该目标的**示例终端用户证书** ——
而不是 CA 证书、Cloud Connector 系统证书或 SAP TLS 服务器
证书。那些具有不同的信任/传输用途。类似 `2025.der` 的文件名并不能
证明适用性：请把它的实际主题和签发 CA 与目标连接器
配置做比对。此映射测试只使用公钥证书；绝不导入私钥。
在目标 SAP client 中，核实该规则解析到预期的后端用户名。CERTRULE 的绿色
状态是映射证据，而不是实际 ARC-1 请求使用了该 client/用户的证明。

对于常见的 `CN=${email}` 配置，CERTRULE 规则为：

| CERTRULE 字段 | 值 |
|----------------|-------|
| Certificate Entry | Subject |
| Certificate Attribute | CN |
| Logon As | E-Mail |
| Subject Filter | `CN=*` |
| Issuer Filter | Cloud Connector 用户证书 CA 的确切签发者 DN |

保存规则，选中导入的示例证书，并确认 CERTRULE 把它解析到
预期的 SAP 用户。不要创建没有签发者限制的通配 `CN=*` 规则：它可能允许来自
无关受信任 CA 的证书参与 SAP 用户映射。

在某个 SAP_BASIS 750 系统上，**Generate** 加上手动输入的 `CN=*, *`
主题过滤器会触发 `SUSR_CERT116`；把该字段留空则保存为 `CN=*`。
如果遇到这种情况，请保留显式的签发者约束，检查已保存的
规则，并在启用访问前测试示例证书。如果 GUI 拒绝编辑，请让 Basis
负责人更正或重建受影响的规则；不要删除无关规则，也不要用没有签发者限制的通配规则替换它们。

### ICM 参数

核实以下 profile 参数（事务 `/nRZ11` 显示生效值，包括默认值）：

| 参数 | 值 | 用途 |
|-----------|-------|---------|
| `icm/HTTPS/verify_client` | `1`（默认） | 接受客户端证书 |
| HTTPS `icm/server_port_<n>` | `..., VCLIENT=1` | 向 Cloud Connector 请求客户端证书 |
| `login/certificate_mapping_rulebased` | `1` | 启用 CERTRULE 映射 |
| `icm/trusted_reverse_proxy_<n>` | 确切的系统证书主题和签发者 | 只信任来自 Cloud Connector 的 `SSL_CLIENT_CERT` |

请针对目标 kernel 验证 profile，而不是盲目照抄参数，也不要
在其中留下未知参数。`login/certificate` 和 `login/certificate_mapping` 并不需要：
SAP_BASIS 750、758 和 816 系统都报告它们未知，因此若存在请删除。

反向代理 DN 必须精确匹配。请按 SAP 显示 DN 的方式书写，CN 在前，
各属性之间以逗号加空格分隔：

```ini
icm/trusted_reverse_proxy_0 = SUBJECT="CN=scc-system, OU=IT, O=Example, C=XX", ISSUER="CN=Example Issuing CA, O=Example, C=XX"
```

OpenSSL 的默认输出按相反顺序列出属性。下面的命令从
Cloud Connector 系统证书打印出 SAP 的形式：

```bash
openssl x509 -in <system-certificate>.pem -noout -subject -issuer -nameopt RFC2253 | sed 's/,/, /g'
```

较长的 profile 值在导入 RZ10 时可能被截断；SAP 在
[KBA 2215040](https://userapps.support.sap.com/sap/support/knowledge/en/2215040)中有说明。
贡献者在 SAP_BASIS 758 上观察到 128 字符的截断。请把
预期的完整 DN 与持久化的 profile 以及生效的 RZ11/SMICM 值做比对；
仅仅 GUI/历史记录显示被缩短，并不能说明 ICM 实际在用什么。
请让 Basis 负责人按照完整 SAP 文章（需要登录）中的版本相关更正来处理，
同时保留主题和签发者。另请参见
[KBA 3371621](https://userapps.support.sap.com/sap/support/knowledge/en/3371621)
了解常见的 Cloud Connector ICM 参数错误。

不要仅仅为了 ARC-1 就强制使用 SSL 证书登录，也不要替换已有的 ICF 登录流程；
单目标应用可能仍依赖 Basic 认证。在经过实机验证的 SAP_BASIS 758 和 816 系统上
不需要改动 SICF，750 的配置同样保留了其已有的 ICF
流程。如果在 Cloud Connector 已生成用户证书后 SAP 仍返回 `401`，
请核实受影响的 ICF 服务允许 **Logon with SSL Certificate**，同时保留
现有的兼容流程。

## 第 4 步：配置 ARC-1

```bash
export SAP_BTP_DESTINATION=SAP_TRIAL
export SAP_BTP_PP_DESTINATION=SAP_TRIAL_PP
export SAP_PP_ENABLED=true
# Recommended production topology: accept only JWT-backed per-user tool calls.
export SAP_PP_STRICT=true
```

对于多目标 v1，destination 发现机制会取代两个 destination 名称变量。启用
`ARC1_MULTI_TARGET_ENDPOINTS=true`，设置 `ARC1_CACHE=none`，并用
`arc1.enabled=true` 标记每个 PP destination。被发现的 PP target 会各自强制启用严格的按用户 PP。
`SAP_PP_ENABLED` 和 `SAP_PP_STRICT` 只管一个可选的并行单目标 `/mcp`；在未配置该端点时，
基础 MTA 中的安全取值不会生效。

### 哪些改动需要重启？

| 变更 | 必需操作 |
|--------|-----------------|
| 添加/删除 destination，或更改其 `arc1.*`、路由、client 或 description 属性 | 重启 ARC-1 的 CF 应用。多目标发现在启动时进行。无需重新构建或重新部署。 |
| 更改 Cloud Connector 映射、资源允许列表、身份提供商信任或主题模式 | 保存 Cloud Connector 配置后重试；不需要重启 ARC-1。 |
| 更改 SU01 邮箱或 CERTRULE/VUSREXTID 映射 | 保存后立即重试；不需要重启 ARC-1。 |
| 更改 STRUST 证书信任 | 保存 PSE 并确保活动的 ICM 进程已加载它。可能需要 reload/重启 ICM。 |
| 更改 ICM 或 SAP profile 参数 | 激活 profile，并按该参数要求重启受影响的 ICM/SAP 实例。 |

这种分离让后续系统的接入变得很快：部署一次 ARC-1，各 SAP/Cloud Connector
配置独立完成，创建各自的 destination，并在 destination 集合就绪后
一次性重启 CF 应用。

### 行为

- **JWT 请求** → ARC-1 使用按用户的 destination（`SAP_BTP_PP_DESTINATION`），并把 JWT 作为 `X-User-Token` 传递
- **PP 失败** → 返回错误，不回退到其他 SAP 身份
- **API key / 非 JWT 请求** → 被拒绝，因为显式设置了 `SAP_PP_STRICT=true`

对于必须使用 API key 的自动化场景，建议使用一个单独的 ARC-1 实例，配置 `SAP_PP_ENABLED=false` 并使用
最小权限的技术型 SAP 身份。这不是强制要求：如需受支持的混合运行，
可设置 `SAP_PP_STRICT=false`，此时 JWT 调用走 PP，API key 调用走
共享 SAP 身份。

## 云端目标：S/4HANA Public Cloud 与 BTP ABAP（无需 Cloud Connector）

上述步骤描述的是通过 Cloud Connector 的**本地部署**传播（destination 类型
`PrincipalPropagation`）。对于通过互联网访问的**云端**目标，没有 Cloud Connector ——
ARC-1 直接连接，按用户身份承载在 destination 的 auth token 中。请选择目标
支持的 destination `Authentication` 类型：

| 目标 | Destination `Authentication` | `ProxyType` | ARC-1 发送的按用户凭据 |
|--------|------------------------------|-------------|---------------------------------|
| **S/4HANA Public Cloud**（开发者扩展） | `SAMLAssertion` | `Internet` | `Authorization: SAML2.0 …` + `x-sap-security-session: create` —— 与 **BAS 使用的是同一套流程** |
| S/4HANA Public Cloud / BTP ABAP（已配置 OAuth 客户端） | `OAuth2SAMLBearerAssertion` | `Internet` | `Authorization: Bearer …` |
| BTP ABAP，同一子账号 | `OAuth2UserTokenExchange` | `Internet` | `Authorization: Bearer …` |

对以上所有情况，你只需要绑定 **Destination + XSUAA** 服务实例（不需要 Connectivity
服务 / Cloud Connector）。ARC-1 会检测到 `ProxyType: Internet` 并直接连接 ——
Connectivity 代理**仅**用于 `OnPremise` destination。

关于完整的 **S/4HANA Public Cloud** 逐步说明（`SAMLAssertion` destination + S/4HC SAML 信任，
与 BAS 配置相同，另加 ARC-1 配置），请参阅专门指南：
**[SAP S/4HANA Public Cloud 配置](s4hana-public-cloud.md)**。

> `OAuth2SAMLBearerAssertion` 是 SAP *推荐* 的替代方案（SDK 会对直接使用
> `SAMLAssertion` 发出警告），但它需要在 S/4HC 侧配置 OAuth 2.0 客户端/通信安排。
> `SAMLAssertion` 复用了 BAS 已经建立的 SAML 信任，因此通常是配置量更少的路径。
> 无论哪种方式，都请保持 `SAP_DISABLE_SAML` **不设置/false** —— 在 S/4HANA Public Cloud 上绝不禁用 SAML。

!!! warning "JWT 主体传播始终失败关闭"
    在 `SAP_PP_ENABLED=true` 时，JWT 请求在出现 PP 错误后绝不会回退到共享服务账号。`SAP_PP_STRICT=false` 为 API key / 非 JWT 请求启用受支持的共享客户端访问；它不会改变失败 JWT 请求的身份。建议（而非强制）分开部署仅 PP 实例和 API key 实例。

### 所有 PP 相关配置

| 标志 | 环境变量 | 默认值 | 说明 |
|------|---------|---------|-------------|
| `--pp-enabled` | `SAP_PP_ENABLED` | `false` | 启用主体传播 |
| `--pp-strict` | `SAP_PP_STRICT` | 启用 PP 时为 `true` | JWT PP 错误始终失败关闭。显式设为 `true` 会拒绝非 JWT 调用；仅靠派生出的默认值并不能强制这种拒绝。显式 `true` 给出推荐的严格拓扑并拒绝 API key / 非 JWT 工具调用。显式 `false` 为非 JWT 调用启用受支持的混合模式，但绝不会启用 JWT 回退。 |
| `--pp-allow-shared-cookies` | `SAP_PP_ALLOW_SHARED_COOKIES` | `false` | 逃生舱 —— 允许 cookie 与 PP 共存（cookie 只保留在共享客户端上） |
| — | `SAP_BTP_DESTINATION` | — | 混合模式下用于启动工作和 API key 调用的共享 destination |
| — | `SAP_BTP_PP_DESTINATION` | — | 按用户的 PP destination 名称 |

> **认证安全（SEC-09）：** 如果 `SAP_PP_ENABLED=true` 与 `SAP_COOKIE_FILE` / `SAP_COOKIE_STRING` 同时使用，ARC-1 会在启动时快速失败 —— 按用户会话不得继承共享 cookie。只有在你接受 cookie 会保留在混合模式下用于 API key 调用的共享客户端上时，才设置 `SAP_PP_ALLOW_SHARED_COOKIES=true`。按用户认证绝不继承共享的 Basic/cookie 凭据。参见[共存矩阵](enterprise-auth.md#共存矩阵)。

## 第 5 步：测试

每次只测试一个边界。Destination Service 响应成功或 ARC-1 的
`auth_pp_created` 日志证明按用户客户端已创建，但还不能证明 SAP 已接受该
证书。

1. **在 ARC-1 之前**，核实两项基础设施检查：
   - Cloud Connector 的内部连接检查在没有主机名或信任错误的情况下成功。
   - 生成的示例证书在 CERTRULE 中映射到目标用户。

2. **检查日志**（在一次 JWT 认证的请求之后）：
   ```bash
   cf logs arc1-mcp-server --recent | grep -E "Principal propagation|per-user|BTP destination"
   ```

3. 使用下文的[后端身份验证流程](#验证后端身份)检查 **SAP**。

4. 为每个目标运行下面这套简短的 MCP 冒烟测试阶梯：
   1. `SAPRead` 配合 `type: "SYSTEM"` —— 检查发现访问权限；其 user 字段不是 SAP 登录证据。
   2. `SAPRead` 配合 `type: "COMPONENTS"` —— 证明普通的 ADT 读取可用。
   3. `SAPSearch` 查找一个已知对象 —— 证明 POST 形式的 ADT 读取可用。
   4. 仅当 destination 明确启用了相应 scope 时，才可选地测试表数据或 SQL。

利用失败边界避免改动无关层级：

| 观察到的结果 | 已证明的边界 | 下一步检查 |
|---|---|---|
| Connectivity/Cloud Connector 返回 `502` 且服务器证书无效 | 尚未触及用户映射 | 修复 SAP HTTPS 证书和内网主机匹配 |
| Cloud Connector 生成用户证书后 SAP 返回 `401` | 网络和 token 到证书的转换正常 | 检查 STRUST、受信任反向代理、ICF 登录、CERTRULE 和 SU01 |
| 登录成功后 SAP 返回 `403` | 认证已通过 | 检查被传播用户的 SAP 授权 |
| `SAPRead SYSTEM` 成功 | ADT 发现可读 | 用下面的 SAP 用户/client 证据关联这次实际请求 |

### 验证后端身份

`SAPRead(SYSTEM).user` 来自配置的身份或 token claim。它不是 SAP
的「我是谁」响应。CERTRULE 的绿色结果证明示例证书映射成功，而不是实际 ARC-1 请求
使用了哪个身份。

1. 与 Basis 确认预期的 SAP 用户名/client，并记录应用测试身份。
2. 通过所选的 ARC-1 端点/目标执行一次已知对象读取。记录其时间/时区、
   目标、结果以及可用时的请求关联 ID；不要把 token 写入记录。
3. 请 Basis 把该请求与 SAP 端显示实际用户名和
   client 的证据关联起来。如果相关事件已被记录，请使用
   [SM20 审计分析](https://help.sap.com/saphelp_em92/helpdata/en/4d/41bcc4aa601c86e10000000a42189b/content.htm)
   并收窄时间和用户选择，检查匹配的登录详情。同用户的 SAP GUI
   会话或无关事件是不够的。审计覆盖范围取决于系统所配置的
   [事件过滤器](https://help.sap.com/docs/ABAP_PLATFORM_NEW/025d1fb2f02c42c097f04f45df09106a/4d42b2f89b88122be10000000a42189b.html)；
   没有匹配事件只能说明无法定论，不能证明 PP 失败。
4. 如果现有证据无法识别该请求，请把身份记为**未验证**，并请
   Basis 提供一种经批准、有范围限制的验证方法。不要开启宽泛的跟踪、不要授予 SAP_ALL、
   不要创建 ABAP helper，也不要把扩大数据/SQL 访问权限当作自动设置步骤。

请对每个 client 重复此过程。在验收记录中，请把安全读取成功、
后端身份和否定访问结果分开记录。

## 排障

### JWT 请求意外使用了共享 SAP 用户

当前的 ARC-1 版本绝不会把失败的 JWT 主体传播请求路由到共享客户端。如果某个请求出现在共享 SAP 用户下，请先核实 MCP 客户端在受支持的混合模式下确实是用 JWT 而不是 API key 认证的。

1. 核实已设置 `SAP_PP_ENABLED=true`
2. 核实 BTP Cockpit 中 `SAP_BTP_PP_DESTINATION` 的认证类型是 `PrincipalPropagation`
3. 检查 Cloud Connector 日志中的主体传播错误
4. 核实 JWT 包含有效的用户身份

### SAP 对被传播的用户返回 401

1. **检查 STRUST：** 活动的 SSL Server PSE 是否信任系统证书的
   直接签发者（若自签名则是证书本身）？参见[证书信任](#证书信任strust)。
2. **检查代理信任：** 生效的 `icm/trusted_reverse_proxy_<n>` 是否包含
   Cloud Connector 系统证书的完整主题/签发者 DN 对？
   在 [ICM 参数](#icm-参数)中核实生效值，包括可能发生的截断。
3. **检查证书映射：** CERTRULE 或 VUSREXTID 是否把证书主题映射到有效的 SAP 用户？
4. **检查用户存在：** SAP 用户是否存在且未锁定？
5. **检查 Cloud Connector 映射：** 对于本操作手册中 Basic
   启动认证与被传播用户证书的组合，请保持 **System Certificate
   for Logon** 未勾选（Cloud Connector 2.15+）。系统证书仍然建立
   mTLS 信任。启用它可能导致选择证书登录而非启动 Basic
   凭据；当同一映射服务于登录要求不同的其他应用时，请遵循 SAP 的
   [ICF 访问指南](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/configure-principal-propagation-for-https)。

### SAP 返回 502「未完成双向认证」

使用 Cloud Connector 连接检查和 ICM trace 核实双向 TLS。
确认生效的 HTTPS 端口请求了客户端证书（此 Basic + PP 配置为 `VCLIENT=1`），
且其活动的 SSL Server PSE 信任系统证书的直接签发者。所报告的案例缺少该签发中间
CA。参见[证书信任](#证书信任strust)和 SAP 的
[HTTPS 传播配置](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/configure-principal-propagation-for-https)。
如果 TLS 成功但 SAP 返回 401，请按上文
[SAP 对被传播的用户返回 401](#sap-对被传播的用户返回-401)中的代理信任和用户映射检查执行。

### Cloud Connector 问题

1. 检查 Cloud Connector 日志（All/Payload trace）
2. 核实 `icm/trusted_reverse_proxy` 参数与 Cloud Connector 系统证书匹配
3. 确保在 Cloud Connector 访问控制中启用了主体传播

### Cloud Connector 和 ICM 消息

| 消息 | 出现位置 | 原因 | 修复 |
|---------|---------|-------|-----|
| `Invalid server certificate`（HTTP 502） | Cloud Connector | SAP 服务器证书与映射的内网主机不匹配 | 提供 DNS SAN 为该内网主机名的证书（[第 2 步](#第-2-步配置-cloud-connector)） |
| `Unable to generate authorization token` | Cloud Connector | Cloud Connector 无法签发用户证书 | 检查主题模式、已同步且受信任的身份提供商以及 CA 证书 |
| `variable 'mail' not available in context` | Cloud Connector | 主题模式使用了 token 未提供的变量 | 使用 `CN=${email}` |
| `Will not use certificate for authentication` | Cloud Connector | 映射仍使用系统证书登录 | 在映射中取消勾选 **System Certificate for Logon** |
| `received via HTTPS without certificate` | ICM trace（`dev_icm`） | ICM 未请求或未收到 Cloud Connector 客户端证书 | 给 HTTPS 端口加上 `VCLIENT=1`，并在活动的 SSL Server PSE 中信任其直接签发者（若自签名则信任证书本身） |
| `intermediary is NOT trusted` | ICM trace（`dev_icm`） | `icm/trusted_reverse_proxy_<n>` 与系统证书不匹配 | 按 SAP 的 DN 形式复制主题和签发者（[ICM 参数](#icm-参数)） |
| HTML 页面 `401 Logon failed` | SAP 响应 | 代理信任或用户映射失败 | 参见 [SAP 对被传播的用户返回 401](#sap-对被传播的用户返回-401) |

## 不支持的内容

ARC-1 **不**支持本地临时生成 X.509 证书。以下标志并不存在：

- `--pp-ca-key`、`--pp-ca-cert`、`--pp-cert-ttl`
- `--client-cert`、`--client-key`
- `--oidc-username-claim`、`--oidc-user-mapping`

主体传播只能通过 BTP Destination Service + Cloud Connector 实现。

## SAP 文档参考

- [Authenticating Users Against On-Premise Systems](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/authenticating-users-against-on-premise-systems) — 通过 Cloud Connector 的主体传播
- [Setting Up Trust Between Identity Provider and SAP](https://help.sap.com/docs/btp/sap-business-technology-platform/principal-propagation) — BTP 主体传播概览
- [CERTRULE - Rule-Based Certificate Mapping (SAP Note 2275087)](https://me.sap.com/notes/2275087) — 基于规则的证书到用户映射
- [Cloud Connector - Principal Propagation](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/configuring-principal-propagation) — Cloud Connector 主体传播配置
- [Routing via Destination (BTP ABAP Environment)](https://help.sap.com/docs/ABAP_ENVIRONMENT/250515df61b74848810389e964f8c367/97d7a02cd6fd4f579fd96f41ee0d0c1d.html) — 同一子账号 → `OAuth2UserTokenExchange`；不同子账号 → `OAuth2SAMLBearerAssertion`

> 本页覆盖的是通过 Cloud Connector 的**本地部署**主体传播。对于**云到云**的 BTP ABAP Environment（无 Cloud Connector），请参见 [btp-abap-environment.md](btp-abap-environment.md) —— 其中包括[跨子账号注意事项](btp-abap-environment.md#跨子账号时主体传播失败)。
