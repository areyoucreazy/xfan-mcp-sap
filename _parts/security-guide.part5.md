#### 启用方式

1. 在 `mta-overrides.mtaext` 中 `arc1-mcp-server` 模块的 properties 里加入你的地址：

    ```yaml
    ARC1_ALLOWED_CLIENT_IPS: "198.51.100.0/24,2001:db8:1234::/48"
    ```

2. 带上该扩展构建并部署 MTA，与其他任何
   [配置变更](btp-administration.md#change-and-restart-matrix)一样。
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
[`client_ip_rejected`](#what-gets-logged) 事件：

| `reason` | 含义 | 应对措施 |
|---|---|---|
| `not_allowed` | `clientIp` 中的地址不在列表中。 | 如果该调用方本应有访问权限，请把它加入列表。 |
| `missing_header` | 请求不是经由平台的公共路由器发来的。 | 通过内部路由来自其他应用的调用属于预期情况。参见[限制](#limits-of-the-allowlist)。 |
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
- 对于自签名叶证书，请与 Basis 核对其指纹，并在启动 ARC-1 之前设置 `NODE_EXTRA_CA_CERTS`。使用受认证的 DNS 名称，或使用列在 IP 主体备用名称中的 IP 地址。hosts 条目或 Docker 的 `--add-host` 可以把受认证的 DNS 名称映射到 SAP 地址。参见[配置参考](configuration-reference.md#self-signed-certificate-or-access-by-ip-address-without-sap_insecure)。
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
