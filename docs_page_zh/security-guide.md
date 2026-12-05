# 安全最佳实践指南

面向 ARC-1 运维人员的综合性安全参考。本指南涵盖加固、认证、授权和事件响应。在适当的地方引用详细的配置指南，而非重复其内容。

为你的组织评审 ARC-1？请先阅读 **[安全评审](security.md)**。

---

## 1. 安全架构概览

ARC-1 在三层叠加的关卡上强制执行授权。所有相关关卡都必须放行，操作才能成功。

| 层级 | 检查内容 | 控制方 |
|-------|---------------|---------------|
| **服务器上限** | 诸如 `SAP_ALLOW_WRITES`、`SAP_ALLOW_FREE_SQL`、`SAP_DENY_ACTIONS` 的显式启用标志 | ARC-1 管理员 |
| **用户权限** | 来自 XSUAA/OIDC JWT 或 API 密钥配置文件的 Scope | BTP/IdP/ARC-1 管理员 |
| **SAP 授权** | SAP 授权对象（`S_DEVELOP`、`S_ADT_RES`、包授权等） | SAP Basis / 角色管理员 |

各项检查是叠加关系：服务器上限 AND 用户 Scope/配置文件 AND SAP 授权必须全部通过。任何一层阻断，操作都会失败。服务器安全配置是硬上限 —— 用户 Scope 只能进一步收紧，永远不能超出服务器配置的范围。

完整的模型、Scope 定义、API 密钥配置文件和 BTP 角色映射，参见 [授权与角色](authorization.md)。

---

## 2. 认证方式及各自适用场景

| 场景 | 传输层 | MCP 客户端认证 | 推荐指南 |
|----------|-----------|----------------|-------------------|
| 本地开发（单用户） | stdio | 无 | [本地开发](local-development.md) |
| 共享服务器（单一访问级别） | HTTP | 一个 `ARC1_API_KEYS` 条目 | [API 密钥配置](api-key-setup.md) |
| 团队服务器（基于角色的访问） | HTTP | 带配置文件的多个 API 密钥 | [API 密钥配置](api-key-setup.md) |
| 企业级（按用户身份） | HTTP | OIDC / JWT | [OAuth / JWT 配置](oauth-jwt-setup.md) |
| 企业级 + SAP 审计日志 | HTTP | OIDC / JWT + 主体传播 | [OAuth / JWT](oauth-jwt-setup.md) + [PP 配置](principal-propagation-setup.md) |
| BTP Cloud Foundry | HTTP | XSUAA OAuth | [XSUAA 配置](xsuaa-setup.md) |

启用 XSUAA 后，校验器可以串联 XSUAA、OIDC 和已配置的 API 密钥。推荐拓扑是分离的严格
PP 实例和 API 密钥实例。同时也支持单一混合实例：显式设置 `SAP_PP_STRICT=false`，
这样 JWT 调用走 PP，API 密钥调用走共享的 SAP 身份。

完整的决策指南和常见组合，参见 [认证概览](enterprise-auth.md)。

---

## 3. OIDC/JWT 配置检查清单

使用外部身份提供商（Entra ID、Okta、Keycloak 等）时，请配置以下环境变量或 CLI 标志：

| 变量 / 标志 | 是否必需 | 说明 |
|----------------|----------|-------------|
| `SAP_OIDC_ISSUER` / `--oidc-issuer` | **是** | OIDC 颁发者 URL。必须与令牌中的 `iss` 声明一致。 |
| `SAP_OIDC_AUDIENCE` / `--oidc-audience` | **是** | 期望的 `aud` 声明值。对于 Entra ID v2.0，这是原始的客户端 ID GUID；对于 v1.0，则是 `api://{client-id}`。 |
| `SAP_OIDC_CLOCK_TOLERANCE` / `--oidc-clock-tolerance` | 否 | 校验 `exp`/`nbf` 时允许的时钟偏差秒数。默认：0。服务器与 IdP 时钟漂移时有用。 |

校验检查清单：

- [ ] `SAP_OIDC_ISSUER` 与令牌中的 `iss` 声明完全一致（尾部斜杠有影响）。
- [ ] `SAP_OIDC_AUDIENCE` 与令牌中的 `aud` 声明一致（在本地检查；不要把生产环境的 bearer 令牌粘贴到公开的令牌解码器中）。
- [ ] OIDC 提供方在 `scope` 或 `scp` 声明中包含 ARC-1 Scope（`read`、`write`、`data`、`sql`、`transports`、`git`、`admin`）。不含 Scope 声明的令牌默认为只读访问。
- [ ] `{issuer}/.well-known/openid-configuration` 处的 OIDC 发现文档及其公布的 `jwks_uri` 可从 ARC-1 访问。
- [ ] 颁发者和 JWKS 的 TLS 证书受 Node.js 信任。`--insecure` 影响的是 SAP 连接，不影响 OIDC；需要时用 `NODE_EXTRA_CA_CERTS` 添加内部 CA。

ARC-1 按照 OAuth 2.0 受保护资源模型（RFC 9700）校验令牌：通过 JWKS 验签、颁发者匹配、受众匹配和过期检查。

---

## 4. API 密钥安全

### 密钥生成

始终使用具有足够熵的密码学随机密钥：

```bash
openssl rand -base64 32
```

### 按密钥划分的配置文件

用 `--api-keys` 为每个密钥指定一个配置文件（profile），其中含特定 Scope 和安全限制。旧的单一 `--api-key` 模式已被移除，因为它会让访问级别变得含糊不清。

```bash
arc1 --api-keys "$VIEWER_KEY:viewer,$DEV_KEY:developer,$SQL_KEY:developer-sql"
```

### 密钥轮换

- 按固定周期轮换密钥（建议每季度一次），一旦怀疑泄露立即轮换。
- 多密钥模式支持滚动轮换：先加入新密钥并分发，然后移除旧密钥。
- 审计日志中包含配置文件名（例如 `api-key:viewer`），可用于识别使用的是哪个密钥，帮助排查入侵事件。
- API 密钥轮换需要更新所有使用受影响密钥的客户端。

### 限制

API 密钥标识的是角色，而非个人。它不支持按用户的 SAP 审计日志。需要用户级身份时，请使用 OIDC 或 XSUAA。

完整的配置步骤，参见 [API 密钥配置](api-key-setup.md)。

---

## 5. 安全配置最佳实践

所有安全标志都是**显式启用型**（默认：`false` / 限制性）。只启用你真正需要的。

### SAP API 策略与数据访问关卡

SAP 的 API 策略 FAQ Q33 将业务数据读取和后端 SQL 置于 ADT 既定开发工具适用范围之外。API 策略还要求以有据可查、经认可的方式进行代理驱动的 API 调用序列和大规模数据提取。**[SAP API 策略与架构对齐](sap-api-policy-and-architecture.md)**
说明了推荐的自定义 MCP 架构，以及仍然存在的 ADT 通道和管控缺口。

ARC-1 有两项能力可能暴露业务数据或执行即席 SQL，必须先显式设置环境变量才能使用：

| 能力 | 环境变量 | 默认值 | 策略说明 |
| ---------- | ------- | ------- | ----------- |
| 表预览、[已保存的 SAPscript 文本](tools.md#stored-sapscript-long-texts) 和 [SLG1 消息](tools.md#已保存的应用日志actionapplication_log) | `SAP_ALLOW_DATA_PREVIEW=true` | `false`（关闭） | 读取应用数据；已认证调用方还需要 `data` Scope。 |
| 自由格式 ABAP SQL（`SAPQuery(action=sql)`） | `SAP_ALLOW_FREE_SQL=true` | `false`（关闭） | 执行即席 ABAP SQL；已认证调用方还需要 `sql` Scope。 |
| 精确的表/CDS 黑名单（实验性） | `SAP_BLOCKED_DATA_SOURCES=USR02,PA0002` | 空（关闭） | 基于实时 CDS/替代品血缘的纵深防御拒绝；未解析的请求一律失败关闭。不是白名单，也不能替代 SAP 授权。 |

**对于已有 SAP 文档说明或获 SAP 授权的特定数据访问用途：**这个更窄的技术配置文件去除了调用方自行编写的 SQL，
从而消除了最大的解析器和 SQL Console 攻击面。但它并不等于取得 API 策略许可：

```bash
SAP_ALLOW_DATA_PREVIEW=true
SAP_ALLOW_FREE_SQL=false
SAP_BLOCKED_DATA_SOURCES=USR02,PA0002
```

黑名单 + 自由 SQL 是一个技术上受支持的*进阶*配置文件，同样受 SAP 许可约束；它限制更少，并且要求调用方遵守严格的静态 SQL 子集。
无论采用哪种方式，都要独立应用 **SAP Note 3772411** —— 该功能默认关闭，本身不修复任何问题，而且 `SAP_ALLOW_WRITES=false` 也不能抵消通过存在漏洞的 SQL Console 主机表达式触发的数据库端变更。

**建议（包括开发/测试环境）：**除非特定用途在适用协议下有文档化的许可或 SAP 授权，否则两个标志都应保持关闭。内部审批或技术上的启用是不够的。保守的数据关卡能减少暴露面，但并不能为其余 ADT 开发操作确立许可。这些操作同样要对照 FAQ Q33 进行评审。

### 推荐的生产环境默认值

| 设置项 | 推荐值 | 理由 |
|------------------------------------|-------------|---|
| `SAP_ALLOW_WRITES` | `false`，除非确有写入需求 | 阻断所有变更 —— 对象写入、激活、传输写入、git 写入。 |
| `SAP_ALLOW_FREE_SQL` | 敏感系统上用 `false` | 阻断 `SAPQuery(action=sql)`。 |
| `SAP_ALLOW_DATA_PREVIEW` | `false`，除非需要应用数据 | 阻断表预览以及 `SAPQuery` 的 `long_text` / `application_log` 操作。 |
| `SAP_BLOCKED_DATA_SOURCES` | 数据访问已获批准时填写精确的敏感数据源；若目标系统缺少所需的目录元数据，则保持数据访问关闭 | 实验性功能、默认关闭的应急制动、设计上较慢（额外的 SAP 元数据调用、无缓存）。需要以调用方身份访问 `DD02L` 和 `DDLDEPENDENCY` 目录；任一缺失都会导致无法证明表血缘。缺少数据预览支持时返回 `DATA_POLICY_UNAVAILABLE`。血缘信息不支持时失败关闭，但所有未列出的数据源仍然可用。它不是白名单，不能替代 DCL，也不是 SAP Note 3772411 的修复方案。 |
| `SAP_ALLOWED_PACKAGES` | `$TMP` 或 `Z*,Y*,$TMP` | 将写入限制在自定义代码包内。支持前缀通配符（`Z*`）、精确匹配和 DEVCLASS 子树规则（`ZFOO/**` —— 即 `ZFOO` 及其所有传递子包）；子树解析在 SAP 出错时失败关闭。读取操作从不按包设限。 |
| `SAP_ALLOW_TRANSPORT_WRITES` | `false`，除非需要 CTS | 显式启用传输变更（`SAPTransport.create`/`release`/`delete`）。 |
| `SAP_ALLOW_GIT_WRITES` | `false`，除非需要 Git | 显式启用受管控的 abapGit 变更和 SAP 端 Git 外发。它不启用 gCTS 变更，后者仍在 HTTP 之前被隔离；已接受的 abapGit 变更若没有权威的后置条件确认，则返回不完整结果。 |
| `SAP_DENY_ACTIONS` | 用于细粒度阻断 | 例如 `SAPWrite.delete,SAPManage.flp_*` —— 覆盖 Scope 和标志检查。 |
| `SAP_PP_STRICT` | 生产环境的 PP 显式设为 `true` | 让 PP 实例仅接受 JWT。JWT PP 失败一律失败关闭；显式 `true` 还会拒绝 API 密钥 / 非 JWT 请求。 |

### API 密钥配置文件（非 BTP 多用户）

对于没有 XSUAA/OIDC 的 HTTP-streamable 部署，使用带按密钥配置文件名的 `ARC1_API_KEYS`。每个配置文件映射到一组 Scope **以及**一份与服务器上限取交集的部分 SafetyConfig。

| 配置文件           | Scope                                                  | 默认 `allowedPackages` |
|-------------------|---------------------------------------------------------|---------------------------|
| `viewer`          | `[read]`                                                | —                         |
| `viewer-data`     | `[read, data]`                                          | —                         |
| `viewer-sql`      | `[read, data, sql]`                                     | —                         |
| `developer`       | `[read, write, transports, git]`                        | `$TMP`                    |
| `developer-data`  | `[read, write, data, transports, git]`                  | `$TMP`                    |
| `developer-sql`   | `[read, write, data, sql, transports, git]`             | `$TMP`                    |
| `admin`           | 全部 7 个 Scope（隐含所有权限）                       | (不受限制)            |

用户的实际有效安全配置始终是以下三者的交集：(1) 服务器上限，(2) 其配置文件的部分安全配置，(3) 其 JWT Scope。按用户的配置只能收紧，绝不能放宽。

重要：API 密钥的 `developer*` 配置文件按设计被沙箱限制在 `$TMP`。如果某个密钥必须写入可传输的包，请使用作用域收得很紧的 `admin` 密钥并配合服务端收窄的 `SAP_ALLOWED_PACKAGES`，或者改用 OIDC/XSUAA 做按用户授权。

完整授权模型：[authorization.md](authorization.md)。

---

## 6. Scope 的影响

ARC-1 的 Scope 之间存在传递性授权，运维人员应当理解：

| 分配的 Scope | 实际授予的 Scope | 原因 |
|---------------|---------------------------|--------|
| `write` | `write` + `read` | 能写入的开发者同样能读取 |
| `sql` | `sql` + `data` | 能运行自由格式 SQL 的用户同样能预览表 |
| `admin` | 全部 7 个 Scope | 应急/运维配置文件，仍受服务器标志限制 |
| `read` | 仅 `read` | 无传递性授权 |
| `data` | 仅 `data` | 无传递性授权 |
| `transports` | 仅 `transports` | 专用的 CTS Scope；变更操作还需要 `write` |
| `git` | 仅 `git` | 专用的 Git Scope；变更操作还需要 `write` |

这意味着：

- 只分配 `write` 而不分配 `read` 是多余的 —— `write` 已包含 `read`。
- 只分配 `sql` 而不分配 `data` 是多余的 —— `sql` 已包含 `data`。
- 分配 `data` **不会**授予 `read`（源代码访问权限）—— 这是彼此独立的维度。
- 只分配 `transports` 或只分配 `git` 不足以执行变更 —— 还要授予 `write`。

Scope 模型区分了若干维度：**对象**（源代码：`read`/`write`）、**数据**（表内容：`data`/`sql`）以及**共享基础设施**（CTS 和 Git：`transports`/`git`）。开发者可能需要完整的源代码访问权限，却不能查询生产数据，反之亦然。

---

## 7. 反向代理要求

在 Cloud Foundry 之外将 ARC-1 部署在反向代理（nginx、HAProxy、Traefik 等）之后时：

| 要求 | 细节 |
|-------------|---------|
| **TLS 终止** | 在代理处终止 TLS。ARC-1 的 HTTP 监听器本身不处理 TLS。 |
| **请求头净化** | 从入站请求中剥离或覆盖 `X-Forwarded-For`、`X-Forwarded-Proto` 和 `X-Forwarded-Host`，防止伪造。这些头只能由代理设置。 |
| **代理请求头** | 向 ARC-1 转发 `Host`、`X-Real-IP` 和 `X-Forwarded-For`，以保证日志准确。 |
| **健康检查** | 暴露无需认证的 `/health`，供负载均衡器探测。 |
| **超时** | 将代理的读/写超时设置为至少 120 秒。部分 ADT 操作（激活、单元测试）可能耗时 30-60 秒。 |
| **请求大小** | MCP JSON 请求体默认上限为 **100 KiB**。管理员可将 `ARC1_MAX_HTTP_REQUEST_BYTES` 提升至 16 MiB；只提高代理限制没有任何作用。超限请求返回 413。压缩过的 JSON/表单请求体返回 415；请在客户端和网关上禁用请求压缩。请让代理限制和超时相互对齐，并在提高上限前查阅[请求准入与内存指南](configuration-reference.md#http-请求正文)。 |

[API 密钥配置](api-key-setup.md#部署在反向代理之后nginx)指南中提供了 nginx 配置示例。

---

## 8. BTP 专属安全

### XSUAA 角色集合

Scope 通过 BTP Cockpit 中的角色模板和角色集合分配给 BTP 用户。这七个 Scope（`read`、`write`、`data`、`sql`、`transports`、`git`、`admin`）映射到角色模板（`MCPViewer`、`MCPDeveloper`、`MCPDataViewer`、`MCPSqlUser`、`MCPAdmin`），这些模板再组合成角色集合用于分配。

### 主体传播

当 `SAP_PP_ENABLED=true` 时，每个 MCP 用户的 JWT 身份会通过 BTP Destination Service 传递到 SAP。对于本地部署的系统，这会经由 Connectivity Service + Cloud Connector 的主体传播路由；对于 BTP ABAP Environment，则使用诸如 `OAuth2UserTokenExchange` 的云到云 Destination。SAP 看到的是真实用户身份，用于授权检查和审计日志。JWT PP 失败一律失败关闭。推荐分离的严格 PP 实例和 API 密钥实例。显式设置 `SAP_PP_STRICT=false` 后，一个受支持的实例可以同时接受两者：JWT 调用走 PP，API 密钥调用走共享的技术性 SAP 身份。

实验性的多目标 v1 对 PP Destination 强制执行严格的主体传播。它还为只读不变的本地部署目标提供了一个单独的、默认关闭的 `BasicAuthentication` 例外。该例外要求 `ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH=true`、通过 XSUAA 认证的调用方、单个非滚动发布的 CF 进程、一个最小权限的技术性 SAP 用户，以及一个主体类型为 None、使用内部 HTTPS 的 Cloud Connector 映射。此时 SAP 只看到共享的技术用户，因此人员归因来自 ARC-1 审计记录而非 SAP。它绝不是 PP 的兜底方案，在需要按用户的 SAP 授权或横向扩展时不得使用。参见
[ADR-0007](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0007-shared-basic-identity-for-read-only-multi-target.md)
和[多系统配置](multi-target-setup.md)。

对于[限定范围的固定 PP 写入](multi-target-writes.md)，每次调用还需要全局写入上限、Destination 显式启用与限制、已验证的原始写入 Scope、读取访问授权以及精确的写入目标授权。Aggregate 和 Basic 连接保持只读不变。`MCPTargetDeveloper`
包含应用级功能 Scope：分配它之前要先启用目标过滤模式。
包限制并不能约束已编写的 ABAP 在被激活或由 ABAP Unit 运行时所做的事；
除非确实打算执行该操作，否则请保持 `SAPDiagnose.unittest` 被拒绝。

### 共享 SAP 登录有效期与凭据轮换

单目标 HTTP 部署会在多次工具调用之间复用共享身份的 SAP 登录 Cookie 和 CSRF 令牌（#871）。每次调用仍会获得全新的对象/包缓存以及独立的
Scope 限制。JWT 主体传播客户端和多目标客户端不会获得这一共享传输层。

单目标的 Cloud Connector 主体传播在 `SAP-Connectivity-Authentication` 携带有效期已知的 JWT 时，会复用每位用户**自己的**登录。
不同的凭据或路由会获得独立的登录。复用最长持续十分钟或至凭据过期（以先到者为准）；该池最多保留 500 个条目。
其他 PP 认证模式和多目标路由保持请求级局部。在 stderr/文件审计日志中，成功的 `auth_pp_created` 事件会把 `transportReuse` 报告为
`pooled-new`、`pooled-reused` 或 `request-local`，不会暴露凭据。这里跟踪的是传输层，而非 SAP 登录：被复用的传输层在 SAP 结束会话后仍可能需要重新登录。

这减少了重复登录。SAP 的未使用会话上限与 [#1085](https://github.com/arc-mcp/arc-1/issues/1085) 中的症状相符，但该部署的根本原因仍需 SAP 侧确认。
在冷启动登录期间，其他调用会等待它的首个响应。会话重置可能中断另一次调用的 CSRF 引导；写入上下文仍保持独立。

**传输层续期：**一旦某个传输层已有十分钟，新的 HTTP 请求会获得一个替代品。已创建的请求仍保留旧的，
因此锁定/保存/解锁以及延迟返回的响应仍然匹配。传输层年龄使用单调时钟计算。续期可能增加认证/CSRF 请求和延迟；
具体量取决于工作负载。`ARC1_MAX_CONCURRENT` 限制的是并发的 SAP 请求数，而不是每分钟登录次数。Stdio 现有的传输层有效期不变。

**改密码不等于撤销会话。** 替换操作会丢弃运行时 Cookie 并重新读取 `SAP_COOKIE_FILE`，但可能重新加载同一个仍然有效的票据。
`SAP_COOKIE_STRING` 和在启动时解析出的 Destination 凭据不会热重载。SAP 可以在不校验随附 Basic 密码的情况下接受已配置的会话 Cookie 或 SSO 票据；
已存在的请求也可能超过十分钟才失效。因此续期并不是一个固定的凭据撤销截止时间。
参见 SAP 的 [HTTP 安全会话文档](https://help.sap.com/saphelp_gbt10/helpdata/en/c9/71e72f422b455993c47b132c408ef5/content.htm)。

对于计划中的技术用户凭据轮换，请更新 ARC-1 已配置的凭据或共享 Destination，并重启**每一个实例**，
使后续调用使用新配置。仍然有效的会话可能在续期前掩盖凭据过期；此后反复被拒绝的登录可能按 SAP 配置的策略锁死该技术账户。
普通请求可能会重试认证一次，而被拒绝的 CSRF 引导可能在首次尝试时就中止。

需要紧急撤销时，请先停止通过 ARC-1 的访问，并让 SAP 管理员终止受影响的 HTTP 安全会话（SM05），
按系统的事件处理流程处理未完成的 SSO 票据。重启 ARC-1 会丢弃其内存中的 Cookie；这并不能撤销已复制到别处的票据。
如果使用了开发用 SSO 桥接，也要一并替换已配置的 Cookie 文件/字符串。ARC-1 现有的 401 恢复不是撤销机制，
也不保证能自动恢复一次写入。对于主体传播，请在 SAP 中锁定该用户并终止其 HTTP 安全会话（SM05）。
仅解除映射可能留下已签发的 SSO 票据仍可使用；仅结束会话则允许仍被授权的用户重新登录。
也要撤销 BTP 侧的访问权；已签发的令牌和已准入的调用可能仍然有效。

SAP 推荐 `login/create_sso2_ticket=3` 以在不签发登录票据的情况下签发断言票据，但传统的 SSO 使用方可能需要 `2`。
请让 SAP 负责人单独评估该全局设置；更改签发方式不会撤销已有票据。参见
[SAP 的票据配置指南](https://help.sap.com/saphelp_scm700_ehp02/helpdata/en/4e/0a0e6dbce42287e10000000a15822b/content.htm)。

在多次调用中，SAP 看到的是共享的技术用户。请使用 ARC-1 的按调用审计记录做 MCP 用户归因，
或在 SAP 必须分别授权和审计每位人员时使用主体传播。

### Destination Service

BTP Destination Service 集中管理 SAP 连接信息和凭据。ARC-1 在运行时解析 Destination。
共享用户的 Destination 使用 `SAP_BTP_DESTINATION`，BTP ABAP 的按用户 Destination 使用 `OAuth2UserTokenExchange`。
当本地部署的共享启动 Destination 与 PrincipalPropagation Destination 必须分开时，使用 `SAP_BTP_PP_DESTINATION`。

如果 Cloud Connector 使用路径级白名单，请包含 ARC-1 功能所需的非 ADT OData 路由，尤其是：
- `/sap/opu/odata/UI2/PAGE_BUILDER_CUST` —— 用于 FLP 启动页管理（`SAPManage` 的 FLP 操作）
- `/sap/opu/odata/UI5/ABAP_REPOSITORY_SRV` —— 用于 UI5 ABAP Repository 元数据读取

详细的配置步骤：

- [XSUAA 配置](xsuaa-setup.md) —— 角色模板、角色集合、xs-security.json
- [主体传播配置](principal-propagation-setup.md) —— Cloud Connector、CERTRULE、按用户 Destination
- [BTP Destination 配置](btp-destination-setup.md) —— Destination Service 配置
- [授权与角色：BTP XSUAA 角色模板](authorization.md#btp-xsuaa-角色模板) —— 角色到 Scope 的映射

---

## 8a. 分层速率限制

ARC-1 内置三层相互独立的速率限制，各层针对不同的威胁：

- **第 1 层 —— HTTP 边缘**（按 IP，`express-rate-limit`）。OAuth 端点使用 `ARC1_AUTH_RATE_LIMIT`（默认 `20/min/IP`）。所有 MCP 路由形态共用同一个 MCP HTTP 值：未设置时取 `max(OAuth × 30, 600)`，而 `ARC1_MCP_HTTP_RATE_LIMIT` 可以替换该值，或用 `0` 显式禁用。中间件在 bearer 认证之前运行，返回带 `Retry-After` 和 RFC 9331 响应头的 HTTP `429`。
- **第 2 层 —— 按用户 MCP 配额**（按用户令牌桶，`rate-limiter-flexible`）。在 `handleToolCall` 顶部应用。防止某个开发人员失控的 LLM 独占共享信号量。返回带结构化 `retryAfter` 的 MCP 工具错误（而非 HTTP 429），以便代理循环正确退避。只有一个环境变量：`ARC1_RATE_LIMIT` —— **默认关闭**，多用户部署按需启用（典型：`60/min/user`）。
- **第 3 层 —— 面向 SAP 的共享信号量**（服务器级 FIFO 队列）。整个进程共用一个 `Semaphore`，所有 `AdtClient` 实例共享，包括按用户的 PP 客户端。将并发 SAP HTTP 请求数限制在 `ARC1_MAX_CONCURRENT`（默认 `10`）—— 是真正的服务器级限制，而非按用户。遵循 SAP/BTP 网关在 `429`/`503` 时给出的 `Retry-After`（重试一次，上限 60 秒）。超出的请求排队等待；不会拒绝。

三层都是按实例计算且在内存中的。对第 1 + 2 层而言，多实例攻击者的成本是 `N × limit` —— 这是无状态部署特性下可接受的权衡。

完整的运维视角（威胁模型、针对 `rdisp/wp_no_dia` 的容量测算、故障排查决策树、逐层退出方式），参见[速率限制指南](rate-limiting.md)。设计依据：[ADR-0004](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0004-layered-rate-limiting.md)。

## 9. 审计日志

ARC-1 通过三种接收端类型发出结构化审计事件。stderr 会以解析出的日志级别（`ARC1_LOG_LEVEL`，默认 `info`；`SAP_VERBOSE=true` 强制为 `debug`）或更高级别打印事件。
已配置的文件接收端接收所有审计级别，BTP Audit Log 接收端则独立于该级别转发下述安全/数据类别。如果 stderr 是你唯一的审计目的地，请保持 `info` 以保留工具调用事件。

| 接收端 | 启用方式 | 输出 |
|------|-----------|--------|
| **Stderr** | 始终启用 | 以 JSON 行输出到 stderr |
| **文件** | 设置 `--log-file` / `ARC1_LOG_FILE` | 以 JSON 行追加到文件 |
| **BTP Audit Log** | 从完整的 X.509 `auditlog` premium 绑定自动检测 | 分类的安全和数据事件发送到 BTP Audit Log Service v2 API |

Audit Log 要求服务实例和绑定两侧都使用 X.509。不完整的绑定会记录一条 `ERROR` 并被跳过；投递失败最多每分钟记录一次 `WARN`，不会导致工具调用失败。参见[配置](btp-cloud-foundry-deployment.md#可选btp-审计日志-sink)和
[证书轮换](btp-administration.md#审计日志证书轮换)。

### 记录哪些内容

| 事件 | 说明 |
|-------|-------------|
| `tool_call_start` | 工具名称和经集中脱敏的参数。源码和内容类参数（`source`、`content`、`oldContent`、`newContent`、`proposalUserContent`、`fixedValues`、`messages`、`shortTexts`、`parameters`，任何层级均包括 `batch_create` 对象）会被替换为 `[REDACTED content <n> chars]`，从不记录也从不哈希（摘要会让日志读取者能确认猜测的短值）。SQL 文本和过滤器仍会记录，但会被截断。 |
| `tool_call_end` | 工具、耗时、成功/错误状态、错误类别，以及集中脱敏后的结果大小/预览。 |
| `http_request` | SAP HTTP 方法、ADT 路径、状态和耗时。可选的调试请求体/响应头会经集中脱敏；认证响应体从不记录。 |
| `data_response_limited` | 成功或重试的响应超过了配置的数据预览字节上限。包含工具、上限/实际字节数、端点类别、排队等待时间、请求 ID，以及在适用时的所选目标/身份；绝不含 SQL 或响应体。 |
| `http_csrf_fetch` | 调试级别的 CSRF 探测响应：方法、端点、HTTP 状态、耗时、会话模式和上下文 Cookie 是否存在。`success` 表示该响应提供了可用令牌；探测失败也可能通过回退路径恢复。存在性包含重置标记；但它并不能证明上下文有效。不含令牌/Cookie 值或请求体。 |
| `auth_scope_denied` | 授权拒绝某次调用时的工具、所需 Scope 以及调用方拥有的 Scope。 |
| `mcp_route_denied` | 某个多目标 MCP 路由在工具分发前以 `403` 拒绝了已认证的调用方：`route`（`pinned-mcp`/`aggregate-mcp`）、`reason`（`missing_scope` 或 `user_token_required`）、已知时的用户/客户端 ID 以及请求 ID。绝不含目标、路径、令牌或请求体。 |
| `auth_pp_created` | 创建按用户的 Principal Propagation ADT 客户端时成功或失败。 |
| `auth_shared_created` | Basic 金丝雀检查之后共享技术用户认证成功。包含工具和 `identity: "shared"`。 |
| `target_resolution_failed` | 多目标 ID/注册表解析失败。包含工具和安全的 `errorCode`。 |
| `pp_exchange_failed` | SAP 调用之前的按用户 Destination/令牌交换失败。包含工具和安全的 `errorCode`。 |
| `shared_auth_failed` | 共享 Basic 凭据准备或金丝雀检查失败。包含工具和安全的 `errorCode`。 |
| `cloud_connector_access_denied` | Cloud Connector 未暴露或不允许所选目标。包含工具和安全的 `errorCode`。 |
| `sap_service_unavailable` | 必需的 SAP/ICF 服务处于非激活或不可用状态。包含工具和安全的 `errorCode`。 |
| `sap_authentication_failed` | SAP 拒绝了所选的按用户或共享身份。包含工具和安全的 `errorCode`。 |
| `sap_authorization_failed` | SAP 认证了该身份但拒绝了该操作。包含工具和安全的 `errorCode`。 |
| `target_policy_denied` | 实例/目标策略拒绝了所选目标的操作。包含工具和安全的 `errorCode`。 |
| `data_source_policy_decision` | 实验性数据源策略允许或拒绝了某次查询。包含决策 ID、直接数据源、策略指纹以及元数据工作计数器（包括拒绝之前解析的图节点）；拒绝记录还包含原因和 `executed=false`。允许记录在数据 POST 之前就记下授权，因此它并不声称已执行；请用随后的 `http_request` 事件检查提交情况和结果。 |
| `safety_blocked` | 安全上限阻断了某次操作；包含该操作和安全的原因。 |
| `server_start` | 服务器版本、传输层、写入上限、已配置目标 URL 的指示信息，以及可用时的进程 ID。 |
| `activation_preaudit_completed` | 两阶段 SAP 激活预审计的结果、引用计数和各阶段耗时。 |
| `oauth_client_registered` | 仅 XSUAA：铸造了新的 DCR `client_id`（`/register`）。包含 ID 长度、重定向 URI 数量和解析出的重定向主机。 |
| `oauth_client_registration_rejected` | 仅 XSUAA：DCR 注册被拒绝。包含客户端名称、可用时解析出的回调主机，以及原因；不含提交的路径、查询参数或凭据。 |
| `oauth_client_lookup_failed` | 仅 XSUAA：某个 `client_id` 解析失败。`reason` ∈ {`unknown_prefix`, `malformed`, `bad_signature`, `invalid_payload`, `expired`}。有助于发现伪造/探测行为。 |
| `oauth_redirect_uri_registered` | 仅 XSUAA：某个重定向 URI 在 `/authorize` 处匹配了手工客户端策略，并被加入 ARC-1 的内存客户端元数据。XSUAA 服务配置保持不变。 |
| `oauth_redirect_uri_rejected` | 仅 XSUAA：某个未获批准的重定向 URI 在 `/authorize` 处被拒绝；有助于检测拦截尝试或客户端配置错误。 |
| `cors_rejected` | 某个浏览器请求因其 `Origin` 头不在 `ARC1_ALLOWED_ORIGINS` 中而被拦截。包含 origin、方法、路径。有助于发现配置错误的浏览器客户端或探测行为。 |
| `client_ip_rejected` | [客户端 IP 白名单](#客户端-ip-白名单sap-btp-cloud-foundry需显式启用) 以 `403` 拒绝了某个请求。包含 `reason`（[含义](#请求被拒绝时)）、平台上报的地址（`clientIp`）、方法和路径。不会发送到 BTP Audit Log，因为无凭据的调用方可以随意触发它。 |
| `auth_rate_limited` | OAuth 或 `/mcp` 端点上的**第 1 层**速率限制拒绝（按 IP）。包含端点、IP、`limitPerMinute`。参见[速率限制指南](rate-limiting.md)。 |
| `mcp_rate_limited` | 按用户 MCP 工具配额上的**第 2 层**速率限制拒绝。包含用户、工具、`limitPerMinute`、`retryAfterMs`。MCP 客户端收到的是带 `retryAfter` 的工具错误（而非 HTTP 429）。 |

每条记录都包含 `timestamp`、`level` 和 `event`。同一次 MCP 工具调用内的事件共享同一个
`requestId`；已认证的调用在可用时还会加上 `user` 和 `clientId`。被选中的多目标
调用还会加上 `destination`、公开的 `target` 和 `identity`（`per-user` 或 `shared`）。Destination
凭据、bearer 令牌、Cookie、授权头以及其他密钥值在写入任何接收端之前都会经过集中脱敏。

OAuth 生命周期事件可通过 stderr（受日志级别约束）和已配置文件接收端获取。BTP Audit Log 接收端目前不转发这些事件。

### 保留期限

- **文件接收端**：保留期限由运维人员负责。长期运行的部署请实现日志轮转（例如 logrotate）。
- **BTP Audit Log**：保留期限由 BTP Audit Log Service 按服务计划管理。
- **Stderr**：瞬时的，除非被容器运行时或日志聚合器捕获。

---

## 10. 密钥管理

以下文件和值绝不能提交到版本控制：

| 密钥 | 存储建议 |
|--------|----------------------|
| `.env` 文件 | 已列入 `.gitignore`。在生产环境中使用环境变量或挂载文件。 |
| SAP 密码（`SAP_PASSWORD`） | 通过环境变量、密钥管理服务或 `cf set-env` 注入。 |
| API 密钥（`ARC1_API_KEYS`） | 存储在密钥管理服务中（Vault、AWS Secrets Manager、Azure Key Vault）。 |
| BTP 服务密钥（`SAP_BTP_SERVICE_KEY`） | 仅用于本地 BTP ABAP 服务密钥 OAuth 或创建 BTP Destination。本地自动化需要时，优先使用挂载文件而非内联 JSON。 |
| Cookie 文件（`cookies.txt`） | 已列入 `.gitignore`。提取器会删除其临时浏览器配置文件。导出的文件保留在磁盘上（POSIX 下权限为 `0600`）。请限制访问权限并在用完后删除。 |
| XSUAA/Destination 服务凭据（`VCAP_SERVICES`） | 通过 BTP 服务绑定或密钥管理服务注入；绝不提交复制出来的服务凭据。 |

在容器化部署中，优先使用挂载的密钥（Kubernetes Secrets、CF 用户提供的服务），而不是环境变量，因为环境变量可能出现在进程列表或崩溃转储中。

---

## 11. 网络安全

### OAuth 回调服务器

OAuth 回调服务器（用于 BTP ABAP 浏览器登录）只绑定到 `127.0.0.1`，无法从网络访问。这可以防止网络邻近的攻击者拦截 OAuth 授权码。

### HTTP Streamable 传输层

当 ARC-1 以 `--transport http-streamable` 运行时，默认绑定地址为 `0.0.0.0:8080`。在生产环境中：

- 始终将 ARC-1 放在做 TLS 终止的反向代理或负载均衡器之后。
- 使用防火墙规则、安全组或 VPN 限制网络访问。
- 除非显式为本地/开发用途设置 `ARC1_ALLOW_HTTP_NO_AUTH=true` / `--allow-http-no-auth true`，
  否则 ARC-1 在没有 `--api-keys`、`--oidc-issuer` 或 `--xsuaa-auth` 时拒绝启动 HTTP 传输层。
- 使用 `--xsuaa-auth` 时，如果 XSUAA 绑定无法加载，ARC-1 同样拒绝启动 —— 它绝不回退到未认证的 `/mcp`。

### HTTP 安全响应头（helmet）

当 `--transport http-streamable` 生效时，每个 HTTP 响应（包括 `/health`、`/mcp`、OAuth 端点）都会通过 [helmet](https://helmetjs.github.io/) 携带一组精选的浏览器安全响应头。这些始终开启，没有关闭它们的开关。原生 MCP 客户端会忽略这些头 —— 它们的存在是为了在浏览器访问服务器时加强防护。

| 响应头 | 默认值 | 用途 |
|---|---|---|
| `Strict-Transport-Security` | `max-age=15552000; includeSubDomains` | 对该主机及其子域强制使用 HTTPS（180 天）。 |
| `Content-Security-Policy` | `default-src 'self'; script-src 'self'; style-src 'self' https: 'unsafe-inline'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'self'; upgrade-insecure-requests; …` | Helmet 的标准 CSP。启用 CORS 时，仅放宽 `style-src` 以允许浏览器 UI 使用内联样式；其余所有指令通过 `useDefaults: true` 完整保留。 |
| `Cross-Origin-Opener-Policy` | (未设置) | **已禁用。** Microsoft Copilot Studio 使用基于弹窗的 OAuth，依赖 `window.open()` / `postMessage` 来接收重定向结果。`/authorize` 上任何非默认的 COOP（包括 `same-origin-allow-popups`）都会把弹窗置于独立的浏览上下文组中，切断父窗口引用，并表现为「同意弹窗意外关闭」。Helmet 自带的 `same-origin` 有同样效果。ARC-1 不渲染任何能从跨源隔离中获益的 JS UI，因此去掉 COOP 没有代价。 |
| `Cross-Origin-Resource-Policy` | `same-origin`（默认）/ `cross-origin`（启用 CORS 时） | 设置 `ARC1_ALLOWED_ORIGINS` 后自动放宽，以便浏览器客户端跨源读取响应。 |
| `X-Content-Type-Options` | `nosniff` | 防止 MIME 类型混淆攻击。 |
| `X-Frame-Options` | `SAMEORIGIN` | 为不支持 CSP 的旧浏览器提供点击劫持防护。 |
| `Referrer-Policy` | `no-referrer` | 在出站导航中去除 Referer。 |
| `Origin-Agent-Cluster` | `?1` | 请求浏览器隔离该来源的代理集群。 |
| `X-DNS-Prefetch-Control`、`X-Download-Options`、`X-Permitted-Cross-Domain-Policies`、`X-XSS-Protection` | （helmet 默认值） | 传统/浏览器怪癖加固。 |

验证运行中部署的响应头：

```bash
curl -sI https://<your-app-url>/health | \
  grep -iE 'strict-transport|content-security|cross-origin|x-content-type|x-frame|referrer'
```

### 只读 UI 界面

`ARC1_UI` 是实验性功能，默认关闭。启用后，ARC-1 会在 `/ui` 提供静态 UI 资源，并在 `/ui/api/*` 下提供只读 JSON 端点。这些端点暴露经过净化的配置、安全/认证状态、功能状态、缓存数量/来源元数据以及近期的净化审计事件。它们不暴露变更控件、缓存的 ABAP 源码正文、请求/响应正文、OAuth 客户端 ID 或密钥。

在 HTTP 模式下，除非配置了管理员 API 密钥、OIDC 或 XSUAA 认证，否则 ARC-1 会拒绝 `ARC1_UI=web`；整个 `/ui/*` 子树都挂载在 bearer 认证之后，并要求 `admin` Scope。当 `ARC1_UI=off` 时，不挂载任何 UI 路由。在 BTP CF 上，浏览器用户应通过可选的 `arc1-ui-router` AppRouter（`mta-ui-approuter.mtaext`）进入，它会执行交互式 XSUAA 登录并将用户 JWT 转发给 ARC-1。在 stdio 模式下，`ARC1_UI=local` 只绑定到回环地址（`127.0.0.1`/`localhost`），并拒绝非回环地址。

### 面向浏览器型 MCP 客户端的 CORS（需显式启用）

CORS **默认关闭**。项目随附的四个 MCP 客户端 —— Claude Desktop、Cursor、VS Code Copilot、Copilot Studio —— 使用原生 HTTP 而非浏览器 fetch API，永远不会触发 CORS。只有当浏览器 UI（自定义 playground、嵌入式客户端、内部仪表盘）直接调用 `/mcp` 时才需要启用 CORS：

```bash
cf set-env arc1-mcp-server ARC1_ALLOWED_ORIGINS "https://your-ui.example.com,https://other.example.com"
cf restage arc1-mcp-server
```

配置规则：

- **逗号分隔，精确匹配。** 通配符模式（`*`、`https://*.example.com`）不会被展开：它们被当作字面字符串处理，无法匹配正常的浏览器来源。
- **与 `credentials: true` 配合使用。** ARC-1 发送 `Access-Control-Allow-Origin: <reflected origin>`（绝不会是 `*`）以及 `Access-Control-Allow-Credentials: true`。按浏览器策略，通配符形式与带凭据的请求不兼容。
- **允许的方法：** `GET`、`POST`、`DELETE`、`OPTIONS`。允许的请求头：`Content-Type`、`Authorization`、`mcp-session-id`、`mcp-protocol-version`、`last-event-id`。暴露的响应头：`mcp-session-id`。2026-07-28 现代期响应头（`Mcp-Method`/`Mcp-Name`/`Mcp-Param-*`）被有意省略 —— 参见 [ADR-0006](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0006-mcp-legacy-era-until-triggers.md)。
- **不允许的来源会被浏览器静默丢弃**，但 ARC-1 会在服务端发出 `cors_rejected` 审计事件，使配置错误的浏览器客户端可被观测到。参见 [§9 审计日志](#记录哪些内容)。
- **浏览器型 DCR 客户端**（少见）从外部来源访问 `POST /register` 或 `POST /authorize` 时，出于与原生浏览器 fetch 相同的理由必须列入白名单。OAuth 流程参见[无状态 DCR](xsuaa-setup.md#无状态-dcr)。

验证运行中部署的 CORS：

```bash
# Allowed origin → 204 + Allow-Origin reflected
curl -sI -X OPTIONS \
  -H "Origin: https://your-ui.example.com" \
  -H "Access-Control-Request-Method: POST" \
  https://<your-app-url>/mcp | \
  grep -i 'access-control\|vary'

# Disallowed origin → no CORS headers (and a cors_rejected audit event)
curl -sI -X OPTIONS \
  -H "Origin: https://evil.example.com" \
  -H "Access-Control-Request-Method: POST" \
  https://<your-app-url>/mcp | \
  grep -i 'access-control'   # expect: empty
```

### 客户端 IP 白名单（SAP BTP Cloud Foundry，需显式启用）

`ARC1_ALLOWED_CLIENT_IPS` 只允许你列出的网络地址在 SAP BTP Cloud
Foundry 上访问 ARC-1。在 ARC-1 查看任何凭据之前，其他所有调用方在除 `/health` 之外的所有路径上都会收到 `403`。它默认关闭。

该白名单是额外的一层，不能替代认证。被允许的调用方仍需登录，Scope 和安全上限依然适用。

- **应当使用**于本地客户端（Claude Desktop、Claude Code、VS Code、Cursor、Eclipse），它们通过办公网或 VPN 以已知的公网地址访问
  ARC-1。
- **不应当使用**于由供应商托管的客户端（Microsoft Copilot Studio、claude.ai 连接器等）。它们从供应商的云端发起调用，
  只列出你自己的地址会把它们挡在门外。
- **在 SAP BTP Cloud Foundry 之外**（Docker、Kubernetes、虚拟机），ARC-1 会拒绝带着白名单启动，
  因为那里的客户端可以自行设置该地址。请在反向代理或防火墙处做过滤。

#### 启用方式

1. 在 `mta-overrides.mtaext` 中 `arc1-mcp-server` 模块的 properties 里加入你的地址：

    ```yaml
    ARC1_ALLOWED_CLIENT_IPS: "198.51.100.0/24,2001:db8:1234::/48"
    ```

2. 带上该扩展构建并部署 MTA，与其他任何
   [配置变更](btp-administration.md#变更与重启矩阵)一样。
3. 从允许的网络和另一个网络（例如手机热点）分别不带凭据发送该请求：

    ```bash
    curl -s -o /dev/null -w '%{http_code}\n' -X POST https://<your-app-url>/mcp
    # allowed network: 401 (passed the allowlist, now needs credentials)
    # other network:   403
    ```

要关闭白名单，把该值设为 `""` 并重新部署。

#### 查找要允许的地址

ARC-1 看到的是你的流量离开网络时所用的公网地址，而不是某台笔记本电脑的地址。
你的网络团队知道这个地址。如果无法询问，可以让 ARC-1 报出来：

1. 设置占位值 `ARC1_ALLOWED_CLIENT_IPS: "192.0.2.1"`，它不匹配任何真实客户端。在它生效期间，
   没有人能访问 ARC-1。
2. 从客户端所在网络发送一个请求。
3. 从日志中拒绝记录里读取 `clientIp`，然后用它替换占位值：

    ```bash
    cf logs arc1-mcp-server --recent | grep client_ip_rejected
    # ... [client_ip_rejected] {"reason":"not_allowed","clientIp":"203.0.113.9","method":"POST","path":"/mcp"}
    ```

#### 请求被拒绝时

调用方收到 `403`，请求体为 `{"error":"Forbidden"}`。日志中会有一条带 `reason` 的
[`client_ip_rejected`](#记录哪些内容) 事件：

| `reason` | 含义 | 应对措施 |
|---|---|---|
| `not_allowed` | `clientIp` 中的地址不在列表中。 | 如果该调用方本应有访问权限，请把它加入列表。 |
| `missing_header` | 请求不是经由平台的公共路由器发来的。 | 通过内部路由来自其他应用的调用属于预期情况。参见[限制](#白名单的限制)。 |
| `invalid_header` | 平台上报的地址不是恰好一个。 | 在 SAP BTP Cloud Foundry 上不应出现。请检查客户端与 ARC-1 之间的环节。 |

#### 列表规则

- 条目之间用逗号分隔。每个条目是一个 IPv4 或 IPv6 地址，或一个诸如 `198.51.100.0/24` 的 CIDR 范围。
- IPv4 和 IPv6 要分开列出：`0.0.0.0/0` 不覆盖任何 IPv6 地址，`::/0` 不覆盖任何 IPv4
  地址。例外是：平台以 IPv6 记法上报的 IPv4 客户端（`::ffff:10.1.2.3`）两类条目都能匹配。
- 范围覆盖整个网络：`10.0.0.5/8` 意味着 `10.0.0.0/8`。
- 写错会让应用无法启动，错误信息会指出具体条目：多余逗号、主机名、端口或不可能的范围。

#### 白名单的限制

- **`/health` 对所有人保持开放**，因为 Cloud Foundry 的健康检查需要它。它只返回状态和版本，不含 SAP 数据。
- **它只保护公共路由。** 直接访问 ARC-1 的调用方，无论是通过内部路由（`apps.internal`）
  还是容器到容器网络策略，都可以自行设置该地址。不要以这种方式把 ARC-1 开放给你不信任的应用。
- **前置的代理就成为客户端。** 在企业反向代理、SAP API Management 或
  AppRouter（包括 `/ui` 可选的 `arc1-ui-router`）之后，ARC-1 看到的是代理的地址，
  而不是用户的地址。运行在 SAP BTP 上的代理通常从一个 SAP 按[区域](https://help.sap.com/docs/BTP/65de2977205c403bbc107264b8eccf4b/f344a57233d34199b2123b9620d0bb41.html)列出而非按应用列出的出口地址发起调用，
  因此允许它也会放行该区域中的其他应用。加入之前请先确认 `clientIp`。
- **它依赖单个平台响应头。** ARC-1 只从 `x-cf-true-client-ip` 获取地址，而 SAP BTP Cloud Foundry 会设置该头
  （[SAP 博客](https://community.sap.com/t5/technology-blog-posts-by-sap/ip-based-allow-listing-for-applications/ba-p/14140136)），
  而绝不从任何客户端都能自行设置的 `X-Forwarded-For` 获取。SAP 没有文档说明平台会覆盖客户端发送的值。
  在某个环境上的实测表明确实会覆盖
  （[安全模型中的 R24](https://github.com/arc-mcp/arc-1/blob/main/docs/security-model.md#r24--client-ip-allowlist-rests-on-the-platform-header)）。

### SAP 连接

- 尽可能对 SAP 连接使用 HTTPS（`SAP_URL=https://...`）。
- 在生产环境中避免使用 `--insecure` / `SAP_INSECURE=true`。如果 SAP 使用内部 CA，请在操作系统/Node.js 层面配置它（`NODE_EXTRA_CA_CERTS` 环境变量）。
- 对于自签名叶证书，请与 Basis 核对其指纹，并在启动 ARC-1 之前设置 `NODE_EXTRA_CA_CERTS`。使用受认证的 DNS 名称，或使用列在 IP 主体备用名称中的 IP 地址。hosts 条目或 Docker 的 `--add-host` 可以把受认证的 DNS 名称映射到 SAP 地址。参见[配置参考](configuration-reference.md#自签名证书或在不使用-sap_insecure-的情况下按-ip-地址访问)。
- BTP 本地部署经由 Cloud Connector 路由；BTP ABAP Environment 部署则通过 Destination 服务直接以 HTTPS 访问 ABAP Environment 端点。

---

## 12. 事件响应

### API 密钥泄露

1. **立即轮换**：从 `ARC1_API_KEYS` 中移除泄露的密钥并重启 ARC-1。
2. **审查审计日志**：搜索带有该泄露密钥配置文件的事件，评估影响范围。重点关注 `tool_call_start` 和 `tool_call_end` 事件。
3. **生成新密钥**：`openssl rand -base64 32`。分发给合法用户。
4. **检查损害**：如果该密钥有写入权限，请在 SAP 系统中（SM21、STMS）查看近期的传输请求和对象修改。

### BTP 服务密钥泄露

1. **在 BTP Cockpit 中重新生成**：删除泄露的服务密钥并创建一个新的。
2. **更新依赖的配置**：如果该密钥在本地使用，请替换服务密钥文件并重启。如果它用于创建 `OAuth2UserTokenExchange` Destination，请更新该 Destination 的客户端 ID/密钥。
3. **审查 BTP 审计日志**：检查是否有通过泄露凭据进行的未授权访问。

### JWT / OIDC 令牌泄露

1. **在 IdP 侧撤销**：禁用泄露的用户账户，或在身份提供商处轮换签名密钥。
2. **短期令牌限制暴露面**：JWT 令牌通常在几分钟到几小时内过期。请确认你的 IdP 的令牌有效期配置。
3. **检查 ARC-1 审计日志**：在 `tool_call_start` 事件之间关联用户身份。
4. **如果 PP 曾处于启用状态**：攻击者可能以该用户的身份在 SAP 中执行了操作。请检查 SAP 安全审计日志（SM20）中该用户的操作记录。

### Cloud Connector PP 信任链被攻破

这是本地部署 PP 最严重的事件场景 —— 被攻破的 Cloud Connector 主体传播信任链可以假冒任意 SAP 用户。

1. **立即撤销 CA**：从 SAP STRUST 中移除该 CA 证书。
2. **生成新的 CA**：创建新的密钥对，并把新证书导入 STRUST。
3. **更新 Cloud Connector**：轮换 Cloud Connector 的 PP 证书并验证主体模式规则。
4. **审计所有 SAP 活动**：审查入侵窗口期内所有用户的 SM20 记录。

---

## 13. 依赖与供应链安全

你能验证什么取决于你部署的具体产物，所以请使用对应产物的证据。扫描结果干净
意味着扫描器在当时没有发现它所认识的问题。它并不能证明不存在漏洞或恶意包。

### 各产物附带什么

| 产物 | 你可以检查什么 | 它不覆盖什么 |
|---|---|---|
| 从源码构建的 BTP | 你的提交和 lockfile，配合[下方命令](#从源码构建-btp) | 运行中的应用：Cloud Foundry 在暂存阶段会再次安装依赖 |
| npm 包 | [npm provenance](https://docs.npmjs.com/generating-provenance-statements) 以及 GitHub Release 上的 `arc-1-<version>-sbom.cdx.json`（尽力而为） | 你的安装：该包没有 lockfile，因此 `npm install arc-1@<version>` 可能解析出与 SBOM 所列不同的其他传递依赖版本 |
| Docker 镜像 | 镜像摘要，你可以自行扫描 | 签名的 provenance：BuildKit 的 attestation 未签名，`gh attestation verify` 查不到任何东西。没有镜像 SBOM |
| 单文件可执行程序 | GitHub Release 上的 `SHA256SUMS.txt` | 发布者身份：二进制文件没有代码签名，也没有 SBOM |
| MCPB 包 | 发布产物，构建时做过冒烟测试 | 没有签名，也没有包级 SBOM。构建移除了 `better-sqlite3`，因此 npm SBOM 与它并不完全一致 |
| 扩展 | 你自己的代码和依赖 | 它们运行在 ARC-1 进程内部，不在任何 ARC-1 清单中。参见[扩展](extensions.md) |

要实现可重复的安装，请保留你自己的 lockfile 并使用 `npm ci`，或按摘要固定 Docker 镜像。

### 从源码构建 BTP

`mta.yaml` 会执行 `npm ci` 和 `npm run build`，但不会把 `node_modules` 放进 MTAR。Node.js
buildpack 随后会在暂存阶段再次安装依赖。因此有两个阶段需要记录：
你的构建，以及暂存。

请在你所批准提交的一份干净检出上运行这些命令。它们只读取 lockfile，不安装任何东西。
`npm audit` 会把包名和版本发送到你配置的 npm 注册表。在出现 `high` 或 `critical` 级别
发现时，或审计本身失败时，它会以非零码退出。

```bash
git status --short   # must print nothing
git rev-parse HEAD
npm sbom --package-lock-only --omit=dev --sbom-format=cyclonedx --sbom-type=application > arc-1.cdx.json
npm audit --package-lock-only --audit-level=high

# Only if you deploy the optional AppRouter, which has its own lockfile:
npm sbom --package-lock-only --omit=dev --sbom-format=cyclonedx --sbom-type=application --prefix btp/approuter > approuter.cdx.json
npm audit --package-lock-only --audit-level=high --prefix btp/approuter
```

请将这些与你的构建记录一并保存：

- 提交以及任何本地补丁
- SBOM 和审计结果
- 构建所用的 Node、npm 和 MBT 版本
- MTAR 校验和（`sha256sum mta_archives/*.mtar`）
- 暂存日志中的 Stack、buildpack、Node 和 npm 版本

如果你还希望构建工具出现在 SBOM 中，请去掉 `--omit=dev`。这些命令描述的是 lockfile，
不是暂存后的应用：如果你需要已安装的依赖树或操作系统包，请用你所在平台的工具收集。
不要把 `cf env` 输出、服务密钥或其他
凭据放进记录里。

### CI 中运行的内容

| 控制项 | 位置 | 作用 |
|---|---|---|
| Dependabot —— 根 npm + BTP AppRouter npm + GitHub Actions + Docker | `.github/dependabot.yml` | 每周版本更新；安全更新在有公告发布时单独开 PR，不保证响应时限 |
| 通过 `audit-ci` 执行的 `npm audit` 检查 | `.github/workflows/test.yml`（根 + `btp/approuter`） | 在出现 `high` / `critical` 时让作业失败 |
| 禁用 npm install 钩子 | `.github/workflows/test.yml` + `release.yml`（`NPM_CONFIG_IGNORE_SCRIPTS`） | 依赖的生命周期脚本在 PR CI 和发布运行器上从不执行；显式的构建/测试命令仍然执行 |
| GitHub Dependency Review（PR 差异） | `.github/workflows/dependency-review.yml` | `Dependency security` 在任何依赖范围内新引入 `high` / `critical` 公告时失败；`Dependency licenses` 在被禁许可证时失败 |
| CodeQL SAST（JavaScript/TypeScript、Actions、Python） | GitHub 默认设置 | 发现结果出现在 Security 标签页和 PR 中 |
| Trivy 容器扫描 —— 开发推送 | `.github/workflows/docker.yml` | 不阻断；SARIF 上传到 Security 标签页 |
| Trivy 容器扫描 —— 定时任务 | `.github/workflows/security-scan.yml` | 在 amd64 + arm64 上出现 `HIGH` / `CRITICAL` 时定时任务失败；SARIF 会上传。它会重新构建镜像，因此对你已部署的镜像说明不了任何问题 |
| Trivy 容器扫描 —— 发布 | `.github/workflows/release.yml` | 扫描和 SARIF 上传不阻断；两者都不会拖住 Docker 产物 |
| 显式的 `GITHUB_TOKEN` 权限 | 所有工作流，按工作流或按作业 | 仅在作业需要发布或上传时才有写权限 |
| 第三方 action 的 SHA 固定 | `googleapis/release-please-action`、`docker/*`、`aquasecurity/trivy-action` | 缓解 `tj-actions/changed-files` 2025 供应链攻破类问题；大多数 GitHub 官方 action 仍使用版本标签 |
| npm provenance | `.github/workflows/release.yml`（`npm publish --provenance`） | 每个发布 tarball 都有 Sigstore 证明 |
| npm 生产 SBOM | `.github/workflows/release.yml`（`npm sbom --package-lock-only --omit=dev`） | 尽力而为、不阻断的 CycloneDX JSON 发布产物 |
| `SECURITY.md` 策略 | 仓库根目录 | 私有漏洞报告 + 尽力而为的响应目标 |

!!! warning "这些检查只报告问题，并不能阻止合并。"

    `main` 规则集要求有拉取请求，并阻止强制推送和删除分支，但它
    不要求任何状态检查或代码扫描结果（核查于 2026-11-01）。失败的检查在 PR 上
    是可见的，GitHub 仍然允许合并。可用
    `gh api repos/arc-mcp/arc-1/rules/branches/main` 复核。参见 [SEC-20](roadmap.md#sec-20)。

Docker BuildKit 在 Alpine 软件包仓库变化时不会自动使缓存的 `RUN apk upgrade` 失效。
因此 ARC-1 把 Dockerfile 的最后一个阶段命名为 `runtime`，每次 CI 镜像构建都使用
`no-cache-filters: runtime` 加上 `pull: true`。相对昂贵的原生模块构建阶段保持缓存，
而运行时的软件包升级会重新执行，可以获取新发布的操作系统安全修复。
这并不能修复你已部署的镜像：请迁移到新的摘要。

### 依赖审计策略

lockfile 现在把 `node-forge` 解析为 **1.4.3**，其中包含
[上游的 RSA 验证和 PEM Buffer 修复](https://github.com/digitalbazaar/forge/blob/v1.4.3/CHANGELOG.md)。
临时的 `GHSA-86w9-cpqp-85rv` 风险豁免已从 `audit-ci.json` 中移除。
高危/严重公告（包括该公告被重新引入）以及审计失败都会让 CI 作业失败。

临时的 `picomatch` 豁免也已移除：
[`GHSA-fc5q-39xc-vjpf`](https://github.com/advisories/GHSA-fc5q-39xc-vjpf) 已于
2026 年 11 月 18 日撤回，因为它并非安全问题。`audit-ci.json` 中没有任何公告豁免；
高危/严重发现和审计失败仍然是阻断性的。

运行 `npm run audit:ci` 和 `npm run audit:ci -- --directory btp/approuter` 可复现 PR
检查。两者都在保留现有的可选依赖省略的前提下审计生产依赖和开发依赖。
Dependency Review 中单独、按版本限定的 BSD 许可证选择并不属于漏洞豁免。
Dependabot、GitHub Dependency Review 和容器扫描仍保持启用。

### GitHub 原生安全功能（已验证启用）

这些开关位于仓库的 Settings → Code security 页面。通过 REST 暴露的扫描/更新设置已于 **2026-11-01** 复核；下面仅在 UI 中可见的分组更新和恶意软件告警设置仍保留 **2026-05-08** 的观察结果，需要管理员重新确认。

| 功能 | API 验证 | 状态 |
|---|---|---|
| Dependabot 告警 | `gh api repos/arc-mcp/arc-1/vulnerability-alerts -i \| head -1` → `HTTP/2.0 204` | ✅ 已启用 |
| Dependabot 安全更新 | `gh api repos/arc-mcp/arc-1 --jq '.security_and_analysis.dependabot_security_updates.status'` → `"enabled"` | ✅ 已启用 |
| Dependabot 版本更新 | 读取 `.github/dependabot.yml`（在仓库根目录）—— 与安全更新同时开启；在 [Insights → Dependency graph → Dependabot](https://github.com/arc-mcp/arc-1/network/updates) 中验证活动 | ✅ 已启用 |
| Dependabot 分组安全更新 | 在 Settings → Code security 中开启；没有公开的 REST 字段 —— 通过查看任何自动打开的安全 PR 来验证（按生态把多条公告合并为一个 PR） | ✅ 已启用 |
| Dependabot 恶意软件告警 | 在 Settings → Code security 中开启；没有公开的 REST 字段 —— 只能通过告警触发时的 Security 标签页验证 | ✅ 已启用 |
| 密钥扫描 | `gh api repos/arc-mcp/arc-1 --jq '.security_and_analysis.secret_scanning.status'` → `"enabled"` | ✅ 已启用 |
| 推送保护 | `gh api repos/arc-mcp/arc-1 --jq '.security_and_analysis.secret_scanning_push_protection.status'` → `"enabled"` | ✅ 已启用 |
| 私有漏洞报告 | `gh api repos/arc-mcp/arc-1/private-vulnerability-reporting --jq .enabled` → `true` | ✅ 已启用 |

未启用的可选开关（有意为之 —— 列在这里是为了让缺失有据可查，而非悄无声息）：

- `secret_scanning_non_provider_patterns` —— 自定义正则模式。默认关闭；只有在需要扫描项目特定的密钥格式时才值得开启（我们不需要）。
- `secret_scanning_validity_checks` —— 询问上游提供商泄露的令牌是否仍然有效。关闭是因为对这种规模的项目而言，噪音/价值权衡不值得；如果有效性 API 稳定下来且客户提出要求，可以重新评估。

用户账户层面的建议（无法通过仓库设置强制执行）：项目维护者还应在[用户级别](https://github.com/settings/security_analysis)开启推送保护，
它能捕获推送到维护者提交代码的*任何*仓库（包括 `arc-1` 的私有分叉）中的密钥。

### 作为运维人员验证整条链路

```bash
# Run these in a new, empty directory, on a machine without SAP credentials.

# 1. npm package — verify registry signatures and provenance of the installed tree.
# --ignore-scripts skips the native better-sqlite3 build: this is for inspection, not for running.
npm init -y
npm install --ignore-scripts --save-exact arc-1@<version>
npm audit signatures
# Expected: every package has a verified registry signature; some also have verified attestations.

# 2. npm package — download and inspect the production dependency SBOM
VERSION=<version>
gh release download "v${VERSION}" \
  --repo arc-mcp/arc-1 \
  --pattern "arc-1-${VERSION}-sbom.cdx.json"
jq -e --arg version "$VERSION" '
  .bomFormat == "CycloneDX" and
  .metadata.component.name == "arc-1" and
  .metadata.component.version == $version and
  .metadata.component.type == "application"
' "arc-1-${VERSION}-sbom.cdx.json"
# Expected: true

# 3. Installed npm dependency graph — review current advisories
npm audit --audit-level=high
# Nonzero exit means advisories at or above the threshold need review.

# 4. Docker image — scan the digest you deploy with the same scanner CI uses
trivy image ghcr.io/arc-mcp/arc-1@sha256:<digest> \
  --platform linux/amd64 \
  --severity HIGH,CRITICAL \
  --exit-code 1
# Nonzero exit means HIGH/CRITICAL findings need review.

# 5. View the full advisory history for the project
open https://github.com/arc-mcp/arc-1/security/advisories
```

发布 SBOM 只涵盖来自根 `package-lock.json` 的生产 npm 依赖图。它的
发布被有意设为**不阻断**。生成、校验或 GitHub 上传出错
仍然会在 `publish-npm-sbom` 作业中可见，但 `continue-on-error: true` 会阻止它让
npm、Docker、MCPB 或 MCP Registry 发布失败或被阻塞。维护者可以事后重新生成并补上
缺失的产物。

### 报告漏洞

参见 [`SECURITY.md`](https://github.com/arc-mcp/arc-1/blob/main/SECURITY.md)。首选渠道是 GitHub 的[私有漏洞报告](https://github.com/arc-mcp/arc-1/security/advisories/new)；备选是邮件。在维护者确认收到报告之前，请**不要**开公开 issue，也不要发到 SAP Community —— 那会绕过协调披露，并可能让已部署的实例面临风险。

### 未完成事项

针对其他产物的强制检查、Socket 策略和 SBOM 已作为路线图事项挂起，见
[SEC-20](roadmap.md#sec-20)、[SEC-21](roadmap.md#sec-21) 和 [SEC-22](roadmap.md#sec-22)。
