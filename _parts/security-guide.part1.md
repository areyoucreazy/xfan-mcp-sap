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
| 表预览、[已保存的 SAPscript 文本](tools.md#stored-sapscript-long-texts) 和 [SLG1 消息](tools.md#saved-application-logs-actionapplication_log) | `SAP_ALLOW_DATA_PREVIEW=true` | `false`（关闭） | 读取应用数据；已认证调用方还需要 `data` Scope。 |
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
