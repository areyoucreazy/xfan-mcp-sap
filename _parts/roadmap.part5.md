### SEC-21 — Socket 策略校准

- **优先级 / 工作量 / 状态：** P3 / S / 触发时再议
- **类别：** 安全

**尚未解决的缺口。** Socket GitHub App 会对每个 PR 报告结果，但 ARC-1 尚未验证其
仪表板策略在真实依赖变更上是否会拦截任何东西。

**何时重启。** 客户要求拦截恶意包，或 SEC-20 已就位且把 Socket 加进去会有帮助时。
先在真实依赖 PR 上复核结果，拦截已知恶意软件，并把安装脚本、网络访问这类行为信号
保留为警告，因为正常包也会触发它们。此后才能把
`Socket Security: Pull Request Alerts` 加入必需检查项。

<a id="sec-22"></a>
### SEC-22 — Docker 镜像、MCPB 捆绑包和可执行文件的 SBOM

- **优先级 / 工作量 / 状态：** P3 / S / 触发时再议
- **类别：** 安全

**尚未解决的缺口。** 发布流程只针对根 npm 生产依赖图发布 SBOM。它没有描述
镜像中的 Alpine 包、移除 `better-sqlite3` 之后的 MCPB，也没有描述可执行文件。
定时扫描还会重建镜像，因此对已发布的摘要说明不了任何问题。

**何时重启。** 部署这些制品之一的客户需要其清单时。从构建产物生成各自的
SBOM，保持发布流程不做门禁，不要复用 npm 的 SBOM。

<a id="sec-28"></a>
### SEC-28 — 预期的 SAP 目标固定值（系统、客户端、用户）

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 安全

**想法。** 提供一组可选设置，指明单目标实例必须连到哪个 SAP 系统 ID、客户端以及
（共享 Basic 场景下的）用户。ARC-1 会在转发第一个工具操作前验证实际连上的身份，
并在已认证的 SAP 会话变化时重新检查。出现不匹配就拒绝该调用。vibing-steampunk 以
`--expect` 的形式提供这一能力（v2.60.0，
[对比说明](https://github.com/arc-mcp/arc-1/blob/main/docs/compare/01-vibing-steampunk.md)）。

**为何仍未实现。** 单目标模式信任已配置的 `SAP_URL`/Destination。
`ARC1_IDE_SYSTEM_ID` 和 `ARC1_SYSTEM_LABEL` 只是标签而非校验，因此主机名拼错、
`.mtaext` 被复制，或 Destination 被改指向另一个系统，都不会被发现。多目标会校验并使用
Destination 上配置的 `sap-sysid` 和 `sap-client` 来做路由和请求配置
（[注册表](https://github.com/arc-mcp/arc-1/blob/main/src/server/destination-registry.ts)，
[运行时](https://github.com/arc-mcp/arc-1/blob/main/src/server/multi-target-runtime.ts)）。
它把解析出的 Destination 与其描述符比对。但没有任何检查会把这些配置值与实际连上的
SAP 后端所报告的身份做比较。

**重启方式。** ARC-1 已经能从 `GET /sap/bc/adt/core/http/systeminformation` 读取
`userName`（[辅助代码](https://github.com/arc-mcp/arc-1/blob/main/src/adt/system-information.ts)）。
[BTP 包责任人检查](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-btp-package-responsible.md)
已验证了用户名。在 SAP_BASIS 7.58 上做的一次独立只读 HTTPS Basic 检查返回了非空的
用户名以及系统 ID 和客户端两个字段。两次检查都没有触发身份不匹配。较旧的后端可能缺少
该资源。[abap-adt-api v10.0.0 的实现](https://github.com/marcellourbani/abap-adt-api/commit/f9ea76f)
在该响应上定义了 `systemID` 和 `client` 类型。验证 SAP 返回这两个字段，且它们
能标识 7.50、7.58、8.16 和 BTP 上实际连上的后端。必要时另找一个廉价的只读来源。
[sapcli](https://github.com/jfilak/sapcli/blob/87e7701/sap/adt/system.py) 也读取
`systemID`，并为系统元数据使用独立的 Atom feed。已配置的逻辑系统名在系统复制之后仍
可能保留原 SID。必须取自实际连上的系统的身份。[vibing-steampunk #382](https://github.com/oisee/vibing-steampunk/issues/382)
记录了不匹配问题。为按用户的 PP 定义行为（只检查 SID/客户端），把任何缓存的校验限定在
已认证的 SAP 会话范围内，并以一条点名预期值与实际值、但不含
任何机密信息的错误来失败关闭。

<a id="sec-19"></a>
### SEC-19 — 注册的 Agent 身份与下游工具作用域

- **优先级 / 工作量 / 状态：** P2 / L / 需要调研
- **类别：** 认证 / 安全

**想法。** 调研一种受支持的凭据流，能携带已注册的 Cloud Identity Services
Agent 身份和原始用户上下文，并对所调用的工具收窄下游权限。

**为何仍未实现。** SAP 参考文档 137800 要求具备这些属性。ARC-1 的 PP 流程保留了用户上下文，
但 `clientAgent` 只是一个审计标签，MCP 工具作用域也不会按工具收窄 SAP 凭据。
参见[2026-10-21 的证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-21-sap-api-policy-custom-mcp.md)。

**重启方式。** 需要租户/版本特定的 SAP 文档，以及一个支持所需 Agent 注册、
委托和作用域契约的测试租户。在不扩大现有 PP 或多目标例外的前提下，
验证用户/Agent 归属和失败关闭行为。不要凭空发明 IAS 部署
要求，也不要宣称这解决了另一个独立的 ADT 通道权限问题。

<a id="sec-23"></a>
### SEC-23 — 本地 SAML Bearer：扩大校验范围

- **优先级 / 工作量 / 状态：** P2 / M / 实验性
- **类别：** 认证 / 安全

**尚未解决的缺口。** 实验性的单目标 OIDC 签发方会为显式配置、由管理员控制的
NameID 声明签发一份短生命周期的 SAML bearer 断言。SAP 在 SAML2 中信任其证书。
[部署指南](local-sso-experimental.md)、[ADR-0011](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0011-local-saml-bearer-issuer.md)、
[已完成的设计计划](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/completed/2026-11-14-local-saml-bearer-pp-experimental.md)
和安全风险登记表描述了本 PR 的范围。

在 A4H 758/001 上，20 次顺序 SAML 读取创建了 20 条 `SECURITY_CONTEXT` 记录，每次调用一条。
使用同一 Cookie 的 SAP 登出会立即移除孤立记录；随后有界的自动清理通过了
50 次顺序读取加 10 次并行读取和 6 次更新，测试用户的记录数
立即以及 10 秒后都回到基线。对于这一实测的会话压力场景，不再需要按用户复用会话。
IAS 令牌作用域/声明映射和最终构建 816 上的覆盖仍未验证。
A4H 758 接受了一个无关的 Recipient；R25 记录了这一可接受的剩余风险以及按目标的密钥
要求。

**何时重启。** 受支持的部署在登出后仍遭遇 SAP 会话压力、IAS 可用于
端到端测试，或其他 S/4HANA 版本需要做资格认定时。任何未来的
会话复用都必须绑定到已验证的用户和凭据生命周期，考虑过期
与吊销，绝不跨用户，也绝不回退到 `SAP_USER`。

<a id="sec-30"></a>
### SEC-30 — 直连 SAP HTTPS 的客户端证书

- **优先级 / 工作量 / 状态：** P3 / M / 触发时再议
- **类别：** 认证 / 安全

sapcli 可以用证书和私钥进行出站 HTTPS。ARC-1 已经支持通过 Cloud Connector 的受管主体传播。提供给直连的客户端证书会引入另一套 SAP 身份和密钥生命周期。[sapcli 实现](https://github.com/jfilak/sapcli/commit/858d6a6)、[ARC-1 企业认证](enterprise-auth.md)。

**何时重启。** 直连部署需要证书认证，并且能提供测试身份、信任链和轮换流程时。在续期和过期过程中演示证书映射到哪个 SAP 用户。在添加配置之前，先在目标部署中完成按用户隔离的资格认定。

<a id="sec-24"></a>
### SEC-24 — 直连 SAP 连接的证书固定

- **优先级 / 工作量 / 状态：** P3 / M / 触发时再议
- **类别：** 安全

**想法。** 提供一个 `SAP_TLS_PINNED_SHA256` 设置，按 SHA-256 指纹接受且仅接受一张 SAP 证书，
这是[#1272](https://github.com/arc-mcp/arc-1/issues/1272) 中针对自签名系统
（通过 IP 地址访问）提出的需求。

**为何仍未实现。** 文档给出的路径无需代码即可覆盖该场景：用 `NODE_EXTRA_CA_CERTS`
信任导出的证书，并以证书中的名称访问该系统
（[配置参考](configuration-reference.md#self-signed-certificate-or-access-by-ip-address-without-sap_insecure)）。
在 Node 22 上用 undici 8.12.4 做本地探测，发现实现时有两个陷阱：

- 对自签名或不受信任的证书，`checkServerIdentity` 不会被调用。在 `rejectUnauthorized: false`
  加上一个返回错误的 `checkServerIdentity` 的情况下，请求仍然以 HTTP 200 通过。固定值必须
  在自定义 undici 连接器中于握手之后检查。
- 在恢复的 TLS 会话上，`getPeerCertificate()` 返回空证书。连接器需要
  `maxCachedSessions: 0`，并且必须把缺失证书视为不匹配。

**何时重启。** 用户反馈其环境中既无法使用受信任证书，
也无法添加 hosts 记录时。

<a id="sec-25"></a>
