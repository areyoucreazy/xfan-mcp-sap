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
| **请求大小** | MCP JSON 请求体默认上限为 **100 KiB**。管理员可将 `ARC1_MAX_HTTP_REQUEST_BYTES` 提升至 16 MiB；只提高代理限制没有任何作用。超限请求返回 413。压缩过的 JSON/表单请求体返回 415；请在客户端和网关上禁用请求压缩。请让代理限制和超时相互对齐，并在提高上限前查阅[请求准入与内存指南](configuration-reference.md#http-request-bodies)。 |

[API 密钥配置](api-key-setup.md#behind-a-reverse-proxy-nginx)指南中提供了 nginx 配置示例。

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
