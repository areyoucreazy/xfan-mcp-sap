# ARC-1 部署最佳实践

## 每个 SAP 系统一个实例

ARC-1 默认遵循**每个 SAP 后端一个实例**的模式。这是写入场景以及需要严格隔离安全性和
容量时的推荐模型，也与 Eclipse ADT、SAP Business Application Studio 和 SAP GUI 一致。
另一种[实验性多目标模式](multi-target-setup.md)提供跨 BTP 子账号 destination 的读取，
以及在应用 sprawl 才是更大运维风险时可开启的[限定范围的固定 PP 写入](multi-target-writes.md)。
独立实例能保留更强的运维隔离。

### 为什么一系统一实例？

| 关注点 | 一系统一实例 | 多后端网关 |
|---------|---------------|----------------------|
| **安全性** | 影响范围 = 一个系统 | 一次入侵 = 所有系统 |
| **认证** | 清晰：每个实例一条认证流程 | N 个 destination + N 条认证流程 |
| **安全闸门** | 按系统：`allowWrites`、`allowedPackages`、`denyActions` | 限定范围的固定 PP 写入需要精确的用户授权；destination 限制收紧实例上限 |
| **工具描述** | 按系统类型定制（BTP 与本地部署） | 必须对所有系统通用 |
| **审计日志** | 每个系统日志清晰 | 跨系统混杂 |
| **扩缩容** | 独立扩缩容 | 高负载系统影响所有实例 |

### 每个实例内的多用户

每个 ARC-1 实例通过主体传播（本地部署）或按用户的 BTP Destination 令牌交换（BTP ABAP）为**多个用户**提供服务。
MCP 客户端完成用户认证，ARC-1 再把该身份映射为一个 SAP 用户身份。

```
                    ┌─────────────────┐
                    │  MCP Client      │
                    │  (Claude, etc.)  │
                    └──┬──────────┬───┘
                       │          │
                       ▼          ▼
┌─────────────────────┐ ┌──────────────────────┐
│ arc1-ecc-dev        │ │ arc1-btp-dev         │
│ on-premise, PP      │ │ BTP ABAP, OAuth2 UTE │
│ allowWrites=true    │ │ allowWrites=true     │
│ 50 developers       │ │ 50 developers        │
└──────┬──────────────┘ └──────┬───────────────┘
       ▼                       ▼
┌──────────────┐      ┌──────────────────┐
│ SAP ECC Dev  │      │ BTP ABAP Env     │
└──────────────┘      └──────────────────┘
```

### 横向扩展：多于一个实例时有什么变化

就负载均衡而言，ARC-1 是无状态的 —— **任何实例都能处理任何请求**，不需要粘性会话，
没有会话存储（MCP HTTP 传输层以无状态模式运行，OAuth `client_id` 由 HMAC 派生而非存储）。
纳入版本管理的 `mta.yaml` 固定了 `instances: 1`；调高是安全的，但有四项状态是
**进程级**的，因此扩展时它们会被分摊（或失效）：

| 进程级状态 | N 个实例时的效果 | 应对方式 |
|---|---|---|
| `ARC1_RATE_LIMIT`（Layer 2，按用户）和 `ARC1_MCP_HTTP_RATE_LIMIT`（按 IP） | 每个实例独立计数 → 实际上限是配置值的 **N×** | 将配置值除以 N，或在路由器 / API 网关上强制执行真实上限 |
| `ARC1_MAX_CONCURRENT`（Layer 3 SAP 信号量） | 同上 —— SAP 并发请求总量是该值的 **N×** | 按 `N × ARC1_MAX_CONCURRENT` 对照 `rdisp/wp_no_dia` 估算，而不是按单实例的值 |
| 功能探测 + 源码 / ETag 缓存（`ARC1_CACHE=auto` → 内存） | 每个实例都是冷的；用户的缓存命中率大约下降 1/N，且每个实例都各自运行启动探测 | 接受按实例的缓存。SQLite 持久化是实例本地的；共享文件系统不是分布式缓存 |
| ADR-0007 共享 Basic 多目标保护 | **硬性要求：只能有一个实例。** 防止共享技术用户被锁定的 generation/lockout 保护是进程本地的 | 不要横向扩展。此模式按约定就是单实例 |

除非你已测出瓶颈在单个实例上，否则应先纵向扩容（每实例的内存 / CPU）再横向扩展 —— 单个 ARC-1 实例几乎总是在等 SAP，而不是等自己。

### 该监控什么

ARC-1 把结构化审计事件输出到 stderr（也可以输出到文件或 BTP Audit Log）；它本身不做报警。请把下列信号接入你的 APM / 日志平台：

| 信号 | 事件 / 字段 | 原因 |
|---|---|---|
| 错误率飙升 | `status: "error"` 的 `tool_call_end`，按 `errorClass` 分组 | 后端或授权回归会在用户报障之前就出现在这里 |
| 延迟劣化 | `tool_call_end.durationMs` 的 p95，以及 SAP 段的 `http_request.durationMs` | 区分「ARC-1 慢」和「SAP 慢」 |
| 认证失败 | `success: false` 的 `auth_pp_created`、`pp_exchange_failed`、`sap_authentication_failed` | destination / 信任配置损坏时会失败即关闭且悄无声息，直到有人去查 |
| 授权拒绝 | `auth_scope_denied`、`safety_blocked`、`target_policy_denied` | 突然增多意味着客户端配置错误，或模型在探测超出其范围的权限 |
| 限流饱和 | `mcp_rate_limited` | agent 循环失控；同时也是限流设得过紧的信号 |
| 归属 | 每个事件上的 `clientId`（已注册的 OAuth 客户端）、`clientAgent`（客户端软件）、`user` | 回答「哪个 agent，代表谁行动」—— 参见[追踪上下文与 agent 归属](#追踪上下文与-agent-归属) |

### 追踪上下文与 agent 归属

这些能力支持 SAP 关于[第三方 MCP 访问](https://architecture.learning.sap.com/docs/ref-arch/137800)的指导。
仍然只部分满足或取决于部署的要求，参见[控制项评估](sap-api-policy-and-architecture.md#当前的管控评估)：

- **W3C 追踪上下文透传。** 入站 MCP 请求上有效的 `traceparent`（及其 `tracestate`）会在每次出站 SAP 调用中原样转发，因此一条 trace 横跨 agent → ARC-1 → SAP。ARC-1 自己不运行 tracer，所以按 [W3C 规范](https://www.w3.org/TR/trace-context/) 它的行为是不参与型透传：它从不改写 `parent-id`，在客户端没有发起 trace 时**也从不创建 trace**。格式错误的值会被丢弃，而不是修复。ARC-1 自己的 `requestId` 无论如何都能关联它的日志。无需配置。
- **`clientAgent` 记录调用方 agent。** 在 stdio 上它是 MCP 握手中的 `clientInfo`（`name/version`）；在 HTTP 上传输层是无状态的，所以它是 `User-Agent` —— 尽力而为、由调用方可控，绝不作为授权输入。它出现在每个审计事件中、紧挨着 `clientId`（已注册的 OAuth 客户端），也出现在 BTP Audit Log 中。
- **已注册 agent 身份仍是缺口。** ARC-1 支持的主体传播流程通过依赖 destination 的交换获取按用户的 SAP 凭据。`clientAgent` 只是一个 ARC-1 审计标签；它无法建立 SAP 架构在下游凭据中要求的已注册 Cloud Identity Services agent 身份。工具 scope 也不能证明 SAP 凭据为每个工具单独收窄。请验证租户支持的身份流程；通过 `requestId`/`traceparent` 关联当前用户 / 客户端的审计记录。

### 示例：拥有多个 SAP 系统的大型企业

使用一份 `mta.yaml`，每个环境配一份不同的 `.mtaext` 文件。`.gitignore` 匹配所有 `mta-*.mtaext`，因此各环境的扩展文件（`mta-ecc-dev.mtaext`、`mta-ecc-prod.mtaext`、……）都留在本地 —— 只有 `mta-overrides.mtaext.example` 模板被纳入版本管理。每个环境复制一份：

```bash
cp mta-overrides.mtaext.example mta-ecc-dev.mtaext   # edit: writes enabled
cp mta-overrides.mtaext.example mta-ecc-prod.mtaext  # edit: read-only

# Build once
mbt build

# Target the DEV CF space first; reusing the same MTA ID in one space updates the existing app
# Deploy to dev — writes enabled
cf deploy mta_archives/arc1-mcp_*.mtar -e mta-ecc-dev.mtaext

# Target the separate PROD CF space before this command
# Deploy to prod — read-only
cf deploy mta_archives/arc1-mcp_*.mtar -e mta-ecc-prod.mtaext
```

> **Route URL：** 在每个 `.mtaext` 中固定一个 `host:`，让应用获得 MCP 客户端所连接的简短、可预期的 URL（`arc1-ecc-dev` → `https://arc1-ecc-dev.cfapps.<region>.hana.ondemand.com/mcp`）。如果不固定 host，部署服务会分配一个长且全局唯一的自动路由，只有部署之后用 `cf app <name>` 才能查到。这个 host 必须在*整个*共享的 `cfapps.<region>.hana.ondemand.com` 域上可用（按区域唯一，而非按子账号唯一），所以请使用与环境对应的名称。参见 `mta-overrides.mtaext.example` 中的 "Route host" 段落。

```
CF Apps:
┌──────────────────────────────────┐
│ arc1-ecc-dev                     │  ECC Dev, read+write, PP
│ allowWrites=true                 │
├──────────────────────────────────┤
│ arc1-ecc-prod                    │  ECC Prod, read-only, PP
│ allowWrites=false, allowFreeSQL=false │
├──────────────────────────────────┤
│ arc1-s4-dev                      │  S/4 Dev, read+write, PP
│ allowWrites=true                 │
├──────────────────────────────────┤
│ arc1-btp-dev                     │  BTP ABAP, read+write, OAuth2UserTokenExchange
│ SAP_SYSTEM_TYPE=btp              │
│ allowWrites=true                 │
└──────────────────────────────────┘
```

开发者的 MCP 客户端配置：

```json
{
  "mcpServers": {
    "sap-ecc-dev": {
      "type": "http",
      "url": "https://arc1-ecc-dev.cfapps.us10.hana.ondemand.com/mcp"
    },
    "sap-ecc-prod": {
      "type": "http",
      "url": "https://arc1-ecc-prod.cfapps.us10.hana.ondemand.com/mcp"
    },
    "sap-s4-dev": {
      "type": "http",
      "url": "https://arc1-s4-dev.cfapps.us10.hana.ondemand.com/mcp"
    },
    "sap-btp": {
      "type": "http",
      "url": "https://arc1-btp-dev.cfapps.us10.hana.ondemand.com/mcp"
    }
  }
}
```

LLM 从每个服务器看到各自独立的工具集。请明确标识目标系统；模型可能选错连接。

> **标识每个直连实例：** 默认情况下，每个 ARC-1 都会在 MCP `initialize` 握手中通告服务器名 `arc-1`。VS Code 等客户端会从通告的名称推导工具前缀，并在多个服务器通告同名时追加数字后缀。请在每个 `.mtaext` 中为每个实例设置唯一的 [`ARC1_SERVER_NAME`](configuration-reference.md#服务器运行时)（`arc1-ecc-dev`、`arc1-ecc-prod`、……），使工具前缀能标识目标系统。部分远程连接器客户端会把该名称替换为不透明的 ID；对这类客户端，还要设置 [`ARC1_SYSTEM_LABEL`](configuration-reference.md#服务器运行时)（例如 `ERP production (read-only)`），使同一身份在面向模型的服务器说明中可见。这是[原生多目标模式](multi-target-setup.md)的直连替代方案；后者从一个 ARC-1 部署暴露固定路由和聚合路由，并忽略单目标标签。

---

## 系统类型检测

ARC-1 会自动检测自己连接的是 BTP ABAP Environment 还是本地系统。

### 工作方式

首次执行 `SAPManage probe` 时，ARC-1 会读取 `/sap/bc/adt/system/components`（本来就要用它检测 ABAP release —— 零额外 HTTP 请求）。如果存在 `SAP_CLOUD` 组件，则为 BTP 系统；否则为本地部署。

### 手动覆盖

若希望在启动时就拿到正确的工具定义（首次探测之前），请设置：

```bash
# Environment variable
SAP_SYSTEM_TYPE=btp    # or: onprem, auto (default)

# CLI flag
--system-type btp
```

设置 `SAP_SYSTEM_TYPE=btp` 后，工具定义会在服务器启动时调整：
- SAPRead 从类型枚举中移除 PROG、INCL、VIEW、TRAN、TEXT_ELEMENTS、VARIANTS、SOBJ、AUTH、FEATURE_TOGGLE/FTG2、ENHO、VERSIONS 和 VERSION_SOURCE
- SAPWrite 从类型枚举中移除 PROG、INCL、FUNC 和 FUGR
- SAPQuery 的描述会警告 SAP 标准表已被屏蔽
- SAPTransport 的描述会说明 gCTS 行为
- SAPContext 从类型枚举中移除 PROG 和 FUNC

### BTP 上的变化

| 工具 | 变化 |
|------|-------------|
| **SAPRead** | 保留面向云端的类型：CLAS、INTF、已发布 / 自定义的 FUNC/FUGR、DDLS、DCLS、DDLX、BDEF、SRVD、SRVB、SKTD、TABL、DOMA、DTEL、TABLE_CONTENTS、TABLE_QUERY、DEVC、SYSTEM、COMPONENTS、MSAG、BSP/BSP_DEPLOY、API_STATE、INACTIVE_OBJECTS。移除仅限经典环境的类型，若 LLM 仍尝试使用它们则返回友好的错误。 |
| **SAPWrite** | 支持 CLAS、INTF、DDLS、DCLS、DDLX、BDEF、SRVD、SRVB、SKTD、TABL/TABL/DT/TABL/DS、DOMA、DTEL、MSAG。必须使用 ABAP Cloud 语法和自定义命名空间。 |
| **SAPQuery** | 警告 SAP 标准表（DD02L、TADIR 等）已被屏蔽。建议使用 CDS 视图。 |
| **SAPSearch** | 说明只返回已发布对象和自定义对象。 |
| **SAPTransport** | 说明 gCTS：发布 = Git push，而非 TMS 导出。 |
| **SAPContext** | 支持 CLAS、INTF 和 DDLS。可对 DDLS 做 CDS 影响分析。 |
| **SAPManage** | 在探测结果中返回 `systemType`。 |
| **SAPActivate** | 无变化。 |
| **SAPNavigate** | 说明已发布对象的范围。 |
| **SAPLint** | 无变化。 |
| **SAPDiagnose** | 无变化。 |

---

## 认证选项

### 本地开发

| 目标 | 认证 | 配置 |
|--------|------|--------|
| 本地 SAP | Basic Auth | `SAP_URL`、`SAP_USER`、`SAP_PASSWORD` |
| BTP ABAP Environment | 服务密钥 + 浏览器 OAuth | `SAP_BTP_SERVICE_KEY_FILE` |

### 部署在 BTP Cloud Foundry

| 目标 | 认证 | 配置 |
|--------|------|--------|
| 本地 SAP（经 Cloud Connector） | Principal Propagation | `SAP_BTP_DESTINATION`、`SAP_PP_ENABLED=true`、`SAP_PP_STRICT=true` |
| BTP ABAP Environment | Destination `OAuth2UserTokenExchange` | `SAP_BTP_DESTINATION`、`SAP_PP_ENABLED=true`、`SAP_PP_STRICT=true`、`SAP_SYSTEM_TYPE=btp` |

### 配置示例

**本地开发连接本地系统：**
```json
{
  "mcpServers": {
    "sap": {
      "command": "arc1",
      "env": {
        "SAP_URL": "http://sap-dev:50000",
        "SAP_USER": "DEVELOPER",
        "SAP_PASSWORD": "..."
      }
    }
  }
}
```

**本地开发连接 BTP ABAP：**
```json
{
  "mcpServers": {
    "sap-btp": {
      "command": "arc1",
      "env": {
        "SAP_BTP_SERVICE_KEY_FILE": "~/.config/arc-1/btp-service-key.json",
        "SAP_SYSTEM_TYPE": "btp"
      }
    }
  }
}
```

**部署在 CF 上连接本地系统（多用户）：**
```yaml
# manifest.yml
applications:
  - name: arc1-ecc-dev
    env:
      SAP_BTP_DESTINATION: SAP_ECC_DEV
      SAP_PP_ENABLED: true
      SAP_PP_STRICT: true
      SAP_TRANSPORT: http-streamable
      SAP_XSUAA_AUTH: true
```

---

## 安全建议

1. **生产系统使用 `SAP_ALLOW_WRITES=false`** —— 防止对象、transport 和 Git 变更
2. **敏感系统使用 `SAP_ALLOW_FREE_SQL=false`** —— 阻止任意 SQL 查询
3. **使用 `SAP_ALLOWED_PACKAGES=Z*,Y*,$TMP`** —— 把写操作限制在自定义代码包内（默认仅 `$TMP` —— 本地对象）
4. **明确选择 PP / API Key 身份拓扑** —— 推荐分别部署严格的 PP 实例和最小权限的 API Key 实例；受支持的混合实例需设置 `SAP_PP_STRICT=false`
5. **每个系统部署独立实例** —— 限制影响范围
6. **部署实例使用 XSUAA 认证** —— 带 scope 的正规 OAuth 2.0（read/write/data/sql/transports/git/admin）
7. **在生产环境显式设置 `SAP_SYSTEM_TYPE`** —— 确保从启动起工具定义就正确
8. **在 CA 签名的环境中保持 `SAP_INSECURE=false`** —— 纳入版本管理的 `mta.yaml` / `manifest.yml` 自带 `"false"`；只有在隔离的开发环境中、你有意接受所有 SAP 证书时才设为 `"true"`
9. **在多用户实例上设置 `ARC1_RATE_LIMIT`（例如 `60`）** —— 按用户的 MCP 配额默认关闭，因此一个失控的 agent 循环就能占满共享的 SAP 请求信号量
10. **在 XSUAA OAuth 实例上设置固定的 `ARC1_DCR_SIGNING_SECRET`** —— 否则 DCR 签名密钥会从 XSUAA `clientsecret` 派生，每次重建服务绑定的 `cf deploy` 都会轮换它，导致所有已缓存的 MCP `client_id` 失效。用户随后在每次重新部署后遇到 `invalid_client`，而某些客户端（Eclipse Copilot、Cursor）不手动清理缓存就无法恢复。用 `cf set-env arc1-mcp-server ARC1_DCR_SIGNING_SECRET "$(openssl rand -base64 48)"` 设置一次；参见[固定的 DCR 签名密钥](xsuaa-setup.md#稳定的-dcr-签名密钥推荐)

!!! note "包白名单为什么重要"
    ARC-1 把 SAP 中的内容（源码、注释、错误）喂给 LLM，LLM 再以用户身份发起工具调用。`SAP_ALLOWED_PACKAGES` 是遏制被提示词注入的模型写到其范围之外的兜底 —— 优先使用 DEVCLASS 子树（`ZTEAM/**`）而不是 `*`，这样即使模型被引导也能保持遏制。

---

## 安全加固

有关 TLS、请求头校验、令牌处理和生产环境封闭的完整安全加固清单，参见[安全指南](security-guide.md)。

如果你把 ARC-1 部署在 Cloud Foundry 之外的反向代理（nginx、Envoy 等）后面，请确保代理在转发给 ARC-1 之前剥离或清洗入站的 `X-Forwarded-*` 和 `Forwarded` 头。未清洗的转发头可能导致 SSRF 或认证绕过 —— 只要 ARC-1 或下游服务信任它们来做请求路由。

---

## 关键文件参考

| 文件 | 用途 | 需要定制？ |
|------|---------|-----------|
| `mta.yaml` | MTA 构建描述文件 —— 服务、保守的 `SAP_ALLOW_*` 默认值，以及不含活动 / 伪造的 destination。纳入版本管理。自带 `SAP_INSECURE: "false"`；对于内部 CA，优先使用 `NODE_EXTRA_CA_CERTS` 而不是关闭校验。 | 很少 —— 用 `.mtaext` 做覆盖 |
| `mta-overrides.mtaext.example` | 纳入版本管理的模板，记录所有可覆盖属性。 | 否 —— 复制为 `mta-overrides.mtaext`（已 gitignore）后编辑 |
| `mta-overrides.mtaext`（或任意 `mta-*.mtaext`） | 各环境的 MTA 扩展（真实 destination、安全标志）。**已 gitignore。** | 是 —— 取消注释并按你的环境填值 |
| `manifest.yml` | CF 部署清单（本地部署经 Cloud Connector） | 是 —— 修改 `SAP_URL`、destination 名称、安全标志 |
| `manifest-btp-abap.yml` | CF 部署清单（BTP ABAP 经按用户的 destination） | 是 —— 设置 destination 名称和安全标志；不要把 ABAP 服务密钥挂载进 ARC-1 |
| `Dockerfile` | 多阶段 Alpine 构建，记录所有环境变量 | 很少 —— 用环境变量做配置 |
| `.env.example` | 本地 `.env` 文件模板 | 是 —— 复制为 `.env` 后填写 |
| `xs-security.json` | XSUAA scope、角色和 localhost 开发回调 | 手工部署：复制为某个环境专用文件，并登记其精确的公开 `/oauth/callback` 和 `/oauth/logged-out` URL。MTA 会为默认路由注入这些值；[自定义路由需要覆盖](xsuaa-setup.md#自定义公开-url)。MCP 客户端回调在运行时 / DCR 中单独校验。 |
| `bin/arc1.js` | npm 全局 CLI 入口 | 否 |

## 不使用 Docker 部署

如果 Docker 镜像不满足你的需求（自定义证书、打补丁、合规要求），可以改用 CF 的 `nodejs_buildpack` 作为 Node.js 应用部署。完整指南参见 [BTP CF 部署](btp-cloud-foundry-deployment.md#不使用-docker-部署nodejs-buildpack)。

简要步骤：
1. `git clone` + `npm ci` + `npm run build`
2. 创建 `manifest-nodejs.yml`，其中包含 `buildpacks: [nodejs_buildpack]` 和 `command: node dist/index.js`
3. `cf push -f manifest-nodejs.yml`
4. 通过 `cf set-env` 设置机密

---

## BTP ABAP Environment 配置

参见 [BTP ABAP Environment 指南](btp-abap-environment.md)：
- 用 `OAuth2UserTokenExchange` 配置已部署的 ARC-1（推荐）
- 用服务密钥 + 浏览器 OAuth 配置本地 ARC-1
- 系统类型检测与工具适配

SAP 端准备工作参见 [BTP ABAP 前置条件](btp-abap-prerequisites.md)：
- 开通 BTP ABAP 实例
- 运行 "Prepare an Account for ABAP Development" booster 并分配 `SAP_BR_DEVELOPER`
- 创建用于本地 OAuth 或 destination 凭据的服务密钥

参见 [BTP CF 部署](btp-cloud-foundry-deployment.md)：
- 用 Docker 做 Cloud Foundry 部署
- Destination Service 与 Cloud Connector 配置
- Principal Propagation 配置
- 不使用 Docker 部署（Node.js buildpack）
