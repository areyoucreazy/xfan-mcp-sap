# 部署

让多个人使用 ARC-1 —— 共享团队服务器、BTP Cloud Foundry，或多个 MCP 客户端共同访问的托管实例。

如果只是单人开发、在自己的笔记本上使用，请改用 [local-development.md](local-development.md)。

---

## 决策树

**谁向 SAP 认证？**

| 答案 | 选择的 SAP 认证方式 | 按用户的 SAP 审计？ |
|---|---|---|
| 所有人共用一个服务账号 | Basic Auth | ❌ 共享身份 |
| 由 Destination Service 解析（本地部署经 Cloud Connector） | BTP Destination | 取决于 destination 类型 |
| Destination 使用 `PrincipalPropagation` + Cloud Connector | **Principal Propagation** | ✅ 按用户 |
| BTP CF 应用连接 BTP ABAP Environment | Destination `OAuth2UserTokenExchange` | ✅ 按用户 |
| BTP CF 应用连接 S/4HANA Public Cloud（开发者扩展） | Destination `SAMLAssertion`（与 BAS 相同） | ✅ 按用户（仅 PP） |
| 本地开发者连接 BTP ABAP Environment | BTP 服务密钥 OAuth + 浏览器登录 | ✅ 单个本地用户；非无头 |

**谁向 ARC-1（MCP 端点）认证？**

| 答案 | 选择的 MCP 认证方式 |
|---|---|
| 所有人共用一个令牌 | API Key |
| IdP 签发的 JWT（Entra ID、Okta、Keycloak、Cognito、…） | OIDC |
| 运行在带 XSUAA 的 BTP CF 上 | XSUAA OAuth |
| 以上几种混用 | 三者都用 —— 它们可以串联，参见 [enterprise-auth.md](enterprise-auth.md#共存矩阵) |

**ARC-1 部署在哪里？**

| 答案 | 路径 |
|---|---|
| 任意 VM / 容器主机上的 Docker | [Docker 部署](#任意-vm-上的-docker) |
| BTP Cloud Foundry，单个本地 SAP 目标 | BTP Cloud Foundry 部署 —— [single-PP](btp-cloud-foundry-deployment.md#单目标只读-pp-配置文件) 或 [single-Basic](btp-cloud-foundry-deployment.md#单目标只读共享-basic-配置文件) |
| BTP Cloud Foundry，多个本地 SAP 系统 / Client | [多系统配置](multi-target-setup.md) |
| BTP Cloud Foundry，BTP ABAP 后端 | [BTP CF + BTP ABAP](#btp-cloud-foundry-btp-abap-environment) |
| BTP Cloud Foundry，S/4HANA Public Cloud 后端 | [S/4HANA Public Cloud（PP via SAMLAssertion）](s4hana-public-cloud.md) |

---

## 任意 VM 上的 Docker

在任意装有 Docker 的主机上运行已发布的镜像。适用于主机可访问的本地 SAP，或主机能路由到 `*.abap.*.hana.ondemand.com` 的 BTP ABAP。

### 共享服务账号 + API Key

```bash
export ARC1_LOCAL_KEY=$(openssl rand -hex 32)
docker run -d --name arc1 --memory=512m -p 8080:8080 \
  -e NODE_OPTIONS=--max-old-space-size=384 \
  -e SAP_URL=https://your-sap-host:44300 \
  -e SAP_USER=SVC_ARC1 -e SAP_PASSWORD=... \
  -e SAP_CLIENT=100 \
  -e ARC1_API_KEYS="$ARC1_LOCAL_KEY:admin" \
  -e SAP_ALLOW_WRITES=true -e SAP_ALLOW_TRANSPORT_WRITES=true \
  -e SAP_ALLOWED_PACKAGES='Z*,$TMP' \
  ghcr.io/arc-mcp/arc-1:latest
```

MCP 客户端连接 `http://host:8080/mcp` 时会带上 `Authorization: Bearer <ARC1_LOCAL_KEY value>`。

### 共享服务账号 + 按用户 OIDC

在 ARC-1（Layer A）之上叠加按用户身份，同时仍然共用一个 SAP 用户（Layer B）：

```bash
docker run -d --name arc1 -p 8080:8080 \
  -e SAP_URL=https://your-sap-host:44300 \
  -e SAP_USER=SVC_ARC1 -e SAP_PASSWORD=... \
  -e SAP_OIDC_ISSUER=https://login.microsoftonline.com/{tenant}/v2.0 \
  -e SAP_OIDC_AUDIENCE={client-id-guid} \
  ghcr.io/arc-mcp/arc-1:latest
```

这个示例只为 MCP 端点开启 OIDC 校验。它**不会**放宽服务器的安全上限：ARC-1 默认仍是只读、无 SQL、无指定表预览、无 transport 写入，且写入被限制在 `$TMP`，除非你显式设置 `SAP_ALLOW_*` 安全标志。

如果这个共享服务器需要允许开发工作，把以下标志加到同一条 `docker run` 命令中：

```bash
-e SAP_ALLOW_WRITES=true -e SAP_ALLOW_TRANSPORT_WRITES=true \
-e SAP_ALLOWED_PACKAGES='Z*,$TMP'
```

按用户的 JWT scope 和 API Key 配置文件处于那个服务器上限**之下** —— 它们只能收紧，不能放宽。当 `SAP_ALLOW_WRITES=false` 时，即使拥有 `write` scope 的用户仍不能修改对象。完整模型：[authorization.md](authorization.md#能力要求)。所有标志：[configuration-reference.md](configuration-reference.md)。

ARC-1 审计日志显示真实的 MCP 用户；SAP 审计日志显示共享的服务账号。这是权衡 —— 在无法使用 PP 时是很好的折中。
在这种共享用户模式下，ARC-1 在启动时检查认证和 CSRF 引导。它先尝试 core discovery，当核心资源缺失或没有返回可用令牌时，回退一次到 `/sap/bc/adt/discovery`。HTTP 401/403 会阻止 SAP 工具调用并给出修复提示，避免反复失败的登录。修复启动时的认证失败后，需要重启 ARC-1 以清除该阻止状态。其他引导失败无法判定，不会阻止 GET 读取；引导成功也不代表每个工具都获得了授权或后端支持。

**完整参考：**
- [docker.md](docker.md) —— 镜像标签、构建、端口、排障
- [api-key-setup.md](api-key-setup.md) —— 一条或多条带配置文件的 API Key 条目
- [oauth-jwt-setup.md](oauth-jwt-setup.md) —— 使用 Entra ID / Okta / Keycloak 的 OIDC
- [security-guide.md](security-guide.md) —— 生产环境加固清单

---

## 带主体传播的 BTP Cloud Foundry

这是配合本地 SAP 实现按用户 SAP 身份推荐的部署路径。XSUAA 识别 MCP 用户；
Destination 和 Connectivity 服务加上 Cloud Connector 传播该身份；
SAP 证书映射与授权决定最终访问权限。

如果只有一个目标且可以接受共享的 SAP 身份，请使用
[single-Basic 配置](btp-cloud-foundry-deployment.md#单目标只读共享-basic-配置文件)。
在该拓扑中，XSUAA 同样是 MCP 认证层。

如果你还没决定用单目标、多目标、BTP ABAP 还是 S/4HANA Public Cloud，
请从 [SAP BTP 文档地图](btp-overview.md) 开始。

### 你需要准备

- 带 Cloud Foundry 空间的 BTP 子账号
- 安装在你的网络中、并映射你的本地 SAP 的 Cloud Connector
- BTP Destination Service，含类型为 `HTTP`、认证方式为 `PrincipalPropagation` 的 destination
- 用于 MCP 客户端认证的 BTP XSUAA
- 可选：BTP Audit Log Service

### 形态

```
MCP client (user JWT) → XSUAA validates → ARC-1 on CF
                                              │
                                              ▼
                                    Destination Service (PP)
                                              │
                                              ▼
                                     Cloud Connector
                                              │
                                              ▼
                                   On-prem SAP (real user)
```

### 配置

使用仓库中的 MTA 和客户自有的扩展文件，而不是一连串未被版本管理的
`cf set-env` 命令：

```yaml
modules:
  - name: arc1-mcp-server
    properties:
      SAP_BTP_DESTINATION: "MY_SAP_STARTUP"
      SAP_BTP_PP_DESTINATION: "MY_SAP_PP"
      SAP_PP_ENABLED: "true"
      SAP_PP_STRICT: "true"
```

这次首次部署保持只读。先验证 PP 身份和安全读取，再分别审批开启数据、SQL、
写入、transport、Git 或更宽的包匹配规则。

!!! warning "主体传播默认失败即关闭"
    当 `SAP_PP_ENABLED=true` 时，JWT 主体传播失败会返回错误，而不是回退到共享服务账号。建议分别部署严格的 PP 实例和 API Key 实例，但也支持通过显式设置 `SAP_PP_STRICT=false` 的方式运行单个混合实例；此时 API Key 调用使用共享的 SAP 身份。参见 [Principal Propagation 配置](principal-propagation-setup.md)。

启动摘要：

```
INFO: auth: MCP=[xsuaa] SAP=pp (per-user)
```

**完整参考：**
- [btp-cloud-foundry-deployment.md](btp-cloud-foundry-deployment.md) —— 标准的 MTA 部署、拓扑选择、验证与交接
- [btp-administration.md](btp-administration.md) —— 角色、机密、变更、扩缩容、升级、回滚与客户验收
- [principal-propagation-setup.md](principal-propagation-setup.md) —— Cloud Connector 配置、destination 类型、证书链
- [btp-destination-setup.md](btp-destination-setup.md) —— destination 属性与认证模式参考
- [xsuaa-setup.md](xsuaa-setup.md) —— `xs-security.json`、scope、角色集合

---

## BTP Cloud Foundry + BTP ABAP Environment

ARC-1 部署在 CF 上，后端是 BTP ABAP（Steampunk）系统。不需要 Cloud Connector —— 两侧都在 BTP 上。

SAP 认证采用**通过带 `OAuth2UserTokenExchange` 的 BTP Destination 的 OAuth2**。ABAP 服务密钥用于创建 destination 的 OAuth 客户端配置，但不会挂载进 ARC-1，ARC-1 也不运行本地浏览器流程。每次请求中，XSUAA 认证 MCP 用户，Destination 服务把该用户令牌换成 ABAP 上下文的 bearer 令牌，SAP 看到的是真实的 ABAP 用户。

对于手工的非 MTA 部署，先创建 [XSUAA 配置](xsuaa-setup.md#step-1-create-xsuaa-service-instance)中描述的、按路由区分的 XSUAA 文件。

```bash
cf create-service xsuaa application arc1-xsuaa -c xs-security.landscape.json
cf create-service destination lite arc1-destination
# Create destination ABAP_PP with Authentication=OAuth2UserTokenExchange
cf set-env arc1-mcp-server SAP_SYSTEM_TYPE btp
cf set-env arc1-mcp-server SAP_XSUAA_AUTH true
cf set-env arc1-mcp-server SAP_PP_ENABLED true
cf set-env arc1-mcp-server SAP_PP_STRICT true
cf set-env arc1-mcp-server SAP_BTP_DESTINATION ABAP_PP
```

**完整参考：** [btp-abap-environment.md](btp-abap-environment.md)。

---

## 加固清单

对任何对网络可见的部署，在开门放行之前：

!!! danger "安全上限是你抵御提示词注入的兜底"
    ARC-1 把 SAP 中的内容（源码、注释、错误文本）喂给 LLM，LLM 再以用户身份发起后续工具调用 —— 一条被投毒的 ABAP 注释就是一种攻击。`SAP_ALLOW_WRITES=false` 和收紧的 `SAP_ALLOWED_PACKAGES` 是*无论模型做出什么决定都依然有效*的控制手段；开启写入或 `*` 是有意识的风险决策，不是图方便。

- [ ] TLS 由反向代理或平台终止（公共端口上绝不使用 HTTP）
- [ ] 已配置 `ARC1_API_KEYS` 或 OIDC / XSUAA —— 绝不在没有 Layer A 认证的情况下以 HTTP 模式运行
- [ ] `SAP_ALLOW_WRITES=false`，除非你有意识地开启了写入
- [ ] `SAP_ALLOWED_PACKAGES` 设置为具体的白名单，而不是 `*`
- [ ] `SAP_ALLOW_DATA_PREVIEW=false` 且 `SAP_ALLOW_FREE_SQL=false`，除非确有需要
- [ ] `SAP_ALLOW_TRANSPORT_WRITES=false`，除非你需要 CTS 管理
- [ ] `SAP_ALLOW_GIT_WRITES=false`，除非你需要受控的 abapGit 变更 / SAP 侧 Git 出站。检测到 gCTS 时读取仍然可用，
      但 gCTS 变更无论该标志如何都会被隔离。
- [ ] PP / API Key 拓扑明确：推荐使用严格的独立实例，或受支持的 `SAP_PP_STRICT=false` 混合模式
- [ ] 多用户实例设置 `ARC1_RATE_LIMIT`（例如 `60`）—— 按用户的 MCP 配额**默认关闭**，因此一个失控的 agent 循环就能占满共享的 SAP 请求信号量
- [ ] `SAP_INSECURE=false`（默认值）—— 内置的 `manifest.yml` / `mta.yaml` 默认就是 `"false"`；在 CA 签名的环境中保持如此
- [ ] 使用 cookie：`SAP_PP_ENABLED=true` 与 cookie 同时设置？→ 除非显式设置 `SAP_PP_ALLOW_SHARED_COOKIES=true` 这道逃生口，否则会拒绝启动
- [ ] 已配置审计日志落地（文件或 BTP Audit Log Service）—— 载荷正文和结果预览在集中处脱敏，但日志仍包含身份、路径、状态、大小和时序元数据；请限制权限并设置轮转
- [ ] 在对 IP 敏感的环境中，`ARC1_CACHE=memory`/`none` 或使用加密卷 —— SQLite 缓存以明文形式把 SAP 源码存放在 `.arc1-cache.db`
- [ ] 镜像固定到精确版本（例如 `:1.11.0`），不要用 `:latest` <!-- x-release-please-version -->
- [ ] 已演练更新流程 → [updating.md](updating.md)

完整生产环境加固指南：[security-guide.md](security-guide.md)。

---

## 共存规则

ARC-1 在启动时遇到不安全的组合会快速失败。完整表格见[共存矩阵](enterprise-auth.md#共存矩阵)。最常踩坑的几种：

| 组合 | 结果 |
|---|---|
| `SAP_PP_ENABLED=true` + `SAP_COOKIE_FILE` / `SAP_COOKIE_STRING` | ❌ 启动错误（除非 `SAP_PP_ALLOW_SHARED_COOKIES=true`） |
| `SAP_BTP_SERVICE_KEY` + cookie | ❌ 启动错误 |
| `SAP_BTP_SERVICE_KEY` + `SAP_PP_ENABLED=true` | ❌ 启动错误 |
| `SAP_DISABLE_SAML=true` + BTP | ⚠️ 警告，继续运行（会破坏 BTP ABAP / S/4 Public Cloud） |

---

## 下一步

- **所有标志** → [configuration-reference.md](configuration-reference.md)
- **认证内部机制** → [enterprise-auth.md](enterprise-auth.md)
- **更新已有部署** → [updating.md](updating.md)
- **多系统环境的最佳实践** → [deployment-best-practices.md](deployment-best-practices.md)
