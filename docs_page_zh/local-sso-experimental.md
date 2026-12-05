# 实验性本地 SSO：无需 BTP 的按用户 SAP 身份

> **实验性，需显式启用。** 在你的安全团队批准签名密钥信任之前，请只在已授权的测试系统上
> 使用本功能。见 [ADR-0011](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0011-local-saml-bearer-issuer.md) 和
> [安全风险登记表](https://github.com/arc-mcp/arc-1/blob/main/docs/security-model.md)。

该功能让自托管的 ARC-1（Docker 或 npm）借助 OIDC
身份提供方和 ABAP 系统上的一条信任条目获得按用户的 SAP 身份：

```
MCP client ──OIDC login──▶ Keycloak (or another OIDC IdP)
    │  Bearer <JWT>
    ▼
ARC-1 (Docker)   validates issuer + audience, maps scopes, reads the configured NameID claim
    │  Authorization: SAML2.0 <assertion signed by ARC-1, NameID = e-mail>
    ▼
ABAP system      SAML2 "SAML Bearer Assertion Provider" trusts ARC-1's certificate,
                 maps the e-mail to the SU01 user, runs the call as that user
```

SAP 端使用一个有文档的 ABAP Platform 功能：[用于主体传播的 SAML Bearer Assertion](https://help.sap.com/docs/ABAP_PLATFORM_NEW/e815bb97839a4d83be6c4fca48ee5777/236960c96324416c8ed84b2666212d49.html)
（S/4HANA 2020 及更高版本）。面向 MCP 的一侧则是 ARC-1 已有的
OIDC 支持加上新增的 `SAP_PP_SAML_*` 设置。

最终构建仅在 SAP_BASIS 758 上验证过，且仅用 Keycloak 做过验证。原
贡献者在更早的构建上验证过 SAP_BASIS 816；那并不构成最终构建的覆盖范围。

## 前置条件

- 装有 Compose v2 的 Docker Desktop 或 Docker Engine，以及包含此功能的构建。
- 一个可从你的机器通过 HTTPS 访问的 ABAP 系统，S/4HANA 2020 或更高版本，并有一个能在目标客户端上运行
  事务 `SAML2`、`SICF` 和 `SU01` 的用户。
- 你机器上的 `openssl`（Windows 上的 Git Bash 自带）。
- 支持 OAuth 的 MCP 客户端：Claude Code 或 VS Code（GitHub Copilot）。Copilot Studio 和其他
  云端客户端无法访问 `localhost`。

## 1. 构建实验性镜像

```bash
docker build -t arc1-saml-experimental .
```

## 2. 创建工作文件夹

把 [`examples/local-sso/`](https://github.com/arc-mcp/arc-1/tree/main/examples/local-sso) 复制到仓库
之外的某个文件夹，例如 `~/.config/arc-1/local-sso/`。其中包含基础的 `compose.yaml`、
`compose.saml.yaml` 覆盖文件、一个 Keycloak realm、一个环境变量示例和一个密钥生成器。

```bash
cp arc1-local.env.example arc1-local.env     # SAP_URL, SAP_USER, SAP_PASSWORD, SAP_CLIENT, ARC1_API_KEYS
```

共享的 `SAP_USER` 仍然是必需的：ARC-1 用它做启动时的发现以及 API key 调用。
传播调用绝不会回退到它。

## 3. 生成签名密钥和 IdP 元数据

```bash
./gen-saml-idp.sh                 # also works in Git Bash on Windows
```

这会写出 `saml/arc1-saml-idp.key`、`saml/arc1-saml-idp.crt` 和
`saml/arc1-local-saml-idp-metadata.xml`。该密钥是 ARC-1 签署断言所用的；
持有它的人可以以任何被联合身份映射的用户登录 ABAP 系统。请像保管
SAP 密码一样保管它。元数据文件是你要上传到 SAML2 的内容；它只包含实体 ID
`arc1-local-saml-idp` 和证书。

## 4. 用 Keycloak 作为本地身份提供方

realm 文件 `keycloak/arc1-realm.json` 会在每次 Keycloak 启动时导入，其中包含：

- 客户端 scope `read write data sql transports git`，ARC-1 从 token 的 `scope` claim 中读取它们；
- 一个 realm 默认 scope `arc1`，它为每个客户端的 token 添加受众 `arc1-local`、不可变的 `sub`、`email`、
  `preferred_username` 以及布尔型 `email_verified` claim；
- 匿名动态客户端注册，仅限于重定向 URI 位于 `localhost`、
  `127.0.0.1` 或 `vscode.dev` 的客户端。Claude Code 和 VS Code 就是这样自行注册的；
- 一个预注册的公共客户端 `arc1-local`，启用了 password grant 以供 curl 测试；
- 一个测试用户。请替换 `REPLACE_ME@example.com` 和密码。该邮箱必须等于此人应当成为的 SAP 用户的 SU01 邮箱。
  在本示例中 Keycloak 要求邮箱验证，且只有管理员
  才能编辑邮箱属性。

在配置 SAP 用户映射之前先选定 NameID claim：

| OIDC 提供方 | 用作 NameID 的 claim | 验证情况 |
|---|---|---|
| Keycloak | 仅管理员可编辑的已验证 `email`，或自定义的管理员设置属性 | 已验证 `email` 在 SAP_BASIS 758 上可用；自定义属性未测试 |
| Entra ID | 管理员可控的稳定 claim；绝不用 `email` | 未测试。Entra 的 `email` 可能由用户编辑，仅靠验证并不足够。 |
| SAP Cloud Identity Services | 管理员可控的稳定 claim | 未测试。它的 token 不带 `scope` claim；使用前请单独验证 ARC-1 的 scope 映射。 |

IdP 管理员仍然可以把一个已验证的身份指派给另一个账户；请保护好
这项权限并对所选 claim 的变更做审计。
在 A4H 758/001 上，一个管理员设置的重名邮箱且 `email_verified=false` 的情形会在
SAP 认证之前就被 ARC-1 拒绝；这并不能阻止 IdP 管理员指派
一个已验证的身份。

请替换 `compose.saml.yaml` 中的 `KC_BOOTSTRAP_ADMIN_PASSWORD`。Keycloak 以开发模式运行且不带数据
卷：你在 `http://localhost:8180/admin/` 管理控制台中所做的任何更改都会在下次
重建时丢失。请改为直接编辑 JSON。

**为什么 issuer 是 `http://localhost:8180`。** Claude Code 和 VS Code 所用的 MCP SDK 拒绝
把凭据发往 `http` 的 token 端点，除非主机字面上就是 `localhost`、`127.0.0.1` 或
`::1`。`.localhost` 别名会被拒绝。在 ARC-1 容器内部，`localhost` 会指向容器
自身，因此该覆盖文件加入了一个小型 `socat` 边车，它与 ARC-1 共享网络命名空间，并把
回环端口 8180 转发给 Keycloak。同一个 issuer URL 因而在你的机器上和容器内部都
可用，ARC-1 也能从中获取签名密钥。

## 5. `compose.saml.yaml` 中的设置

| 设置 | 模板中的值 | 含义 |
|---|---|---|
| `ARC1_PUBLIC_URL` | `http://localhost:8091` | 在 OAuth 受保护资源元数据中公布；客户端会将它与自己调用的 URL 做比较 |
| `SAP_PP_ENABLED` / `SAP_PP_STRICT` | `true` / `false` | 启用按用户身份；同时保留 API key 可用（严格模式会拒绝非 JWT 调用方） |
| `SAP_OIDC_ISSUER` / `SAP_OIDC_AUDIENCE` | `http://localhost:8180/realms/arc1` / `arc1-local` | Token 校验 |
| `SAP_PP_SAML_IDP_KEY_FILE` / `_CERT_FILE` | `/home/arc1/saml` 下的路径 | 签名密钥对，以只读方式挂载 |
| `SAP_PP_SAML_ISSUER` | `arc1-local-saml-idp` | SAML Issuer；必须等于元数据实体 ID |
| `SAP_PP_SAML_AUDIENCE` | **需替换** | ABAP 系统的 SAML2 本地 provider 名称（第 6 步） |
| `SAP_PP_SAML_NAMEID_CLAIM` / `_FORMAT` | 明确设为 `email` / `email` | 哪个 JWT claim 成为 NameID 以及采用何种格式；`email` 要求布尔型 `email_verified=true`。请使用管理员可控的 claim；`unspecified` 可映射到 SAP 登录名。 |
| `SAP_PP_SAML_RECIPIENT` | 未设置（= `SAP_URL`） | `SubjectConfirmationData/@Recipient` |
| `SAP_PP_SAML_TTL_SECONDS` | `300` | 断言有效期，限制在 30–3600 之间 |

密钥、证书、issuer、audience 和 NameID claim 必须与
`SAP_PP_ENABLED=true` 和一个 OIDC issuer 一起提供。多目标和 XSUAA 模式会被拒绝。启动时会签署
并校验一个示例断言；密钥无效、证书过期或不匹配都会中止启动。
如果 `SAP_INSECURE=true`，ARC-1 会在启动时警告：一个被截获的断言在
过期之前就是一份 bearer 凭据。

## 6. ABAP 系统上的信任（事务 SAML2）

请在目标客户端上完成。**为每个 SAP 目标使用各不相同的签名密钥和证书。**
SAML2 本地 provider 名称必须在所有信任任何 ARC-1 证书的系统中保持唯一。
在创建它们的 ARC-1 信任之前，检查并重命名被复制的系统；系统副本可能会重复本地
provider 名称。provider 类别很重要：只有 **SAML Bearer Assertion Provider**
才会消费 HTTP `Authorization` 头中发送的断言。Web-SSO 的"Identity Providers"列表
和"OAuth 2.0 Identity Providers"列表对它都会返回裸的 `401`。

1. `SICF`：激活 `/sap/bc/saml2`、`/sap/public/bc/sec/saml2` 和 `/sap/bc/webdynpro/sap/saml2`。
2. `SAML2` → **Enable SAML 2.0 Support** → **Create SAML 2.0 Local Provider**。你输入的名称就是
   `SAP_PP_SAML_AUDIENCE` 的值。不要使用该向导的上传选项；它期望的是另一个系统的本地 provider 导出，
   并会以 "Selected file does not contain PSEs to be imported" 失败。
3. **Trusted Providers** 标签页 → *Show:* **SAML Bearer Assertion Providers** → **Add** →
   **Upload Metadata File** → `saml/arc1-local-saml-idp-metadata.xml` → Finish。
4. 选中该 provider → **Edit** → **Identity Federation** → **Add**：NameID 格式 **E-mail**，用户 ID
   来源为 e-mail。保存，然后 **Enable**。
5. `SU01`：给每个 SAP 用户填写与其 IdP 账户相同的邮箱地址。SAP 要求每个地址
   只对应一个用户。

把本地 provider 名称填入 `SAP_PP_SAML_AUDIENCE` 并启动全部组件：

```bash
docker compose -f compose.yaml -f compose.saml.yaml up -d
docker logs arc1 | grep -E "SAML bearer issuer|OIDC JWKS"
```

## 7. 连接 MCP 客户端

**Claude Code**

```bash
claude mcp add --transport http -s user arc1-sso http://localhost:8091/mcp
```

启动一个新的 `claude` 会话（已在运行的会话不会加载新服务器），运行 `/mcp`，选择
`arc1-sso` 并在打开的 Keycloak 页面上登录。不要传 `--client-id`：动态注册
已启用，而预注册客户端选项在我们的测试中跳过了发现流程，把浏览器导向了
ARC-1 而不是 Keycloak。

**VS Code（GitHub Copilot）**

添加到用户级 `mcp.json`（命令面板 → *MCP: Open User Configuration*）：

```json
"arc1-sso": { "type": "http", "url": "http://localhost:8091/mcp" }
```

从 *MCP: List Servers* 启动服务器并接受登录提示。VS Code 会自行向
Keycloak 注册并打开同一个登录页面。

**curl（无浏览器）** 使用预注册客户端和 password grant：

```bash
TOKEN=$(curl -s -X POST http://localhost:8180/realms/arc1/protocol/openid-connect/token \
  -d client_id=arc1-local -d grant_type=password -d scope=openid \
  -d username=developer -d password=REPLACE_ME | jq -r .access_token)
curl -s -X POST http://localhost:8091/mcp -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"SAPRead","arguments":{"type":"CLAS","name":"CL_ABAP_CHAR_UTILITIES","lineStart":1,"lineEnd":5}}}'
```

## 8. 验证 SAP 看到的是正确的用户

- ARC-1 的日志每次调用会显示一个 `auth_pp_created` 事件，带有 `destination=local-saml-bearer` 和
  `user` 中的邮箱。API key 调用不会产生该事件。
- 通过传播后的连接在 `$TMP` 中创建任意对象并读取其属性：SAP 会把该
  SU01 用户记录为 `responsible` 和 `changedBy`。在调用运行期间，事务 `SM04` 和 `SM05` 会在该用户名下列出该 HTTP 会话。
- 共享的 `SAP_USER` 只应出现在启动时的发现和 API key 调用中。

## 故障排查

| 症状 | 原因 | 修复方法 |
|---|---|---|
| Keycloak 登录成功，随后出现 "Refusing to send credentials to non-https token endpoint" | issuer 主机不是字面上的 `localhost`、`127.0.0.1` 或 `::1` | 保持 `KC_HOSTNAME` 和 `SAP_OIDC_ISSUER` 为 `http://localhost:8180`；socat 边车让它在容器内部也能访问 |
| 登录期间浏览器显示 ARC-1 的 "Not found. Use /mcp …" 页面 | 客户端跳过了发现流程，把 ARC-1 当成了授权服务器 | 从 Claude Code 条目中移除 `--client-id`；让客户端动态注册 |
| Keycloak 对注册请求返回 `Host not trusted` | 重定向 URI 主机不在 realm 的可信主机策略中 | 在 realm JSON 的 `trusted-hosts` 中加入该主机，然后重建 Keycloak |
| ARC-1 记录 "no usable email claim" 或 `email_verified` 错误 | token 缺少已验证的 `email` | 验证 Keycloak 用户的邮箱；检查 `arc1` scope mapper 和账户策略 |
| 签名校验通过，但 SAP 返回 `401` 且无详细信息 | provider 被添加在 "Identity Providers" 或 "OAuth 2.0 Identity Providers" 下，或该客户端未启用 SAML2 | 把它添加到 **SAML Bearer Assertion Providers** 下；检查 `SICF` 节点；拒绝原因见 `SEC_DIAG_TOOL` |
| "Selected file does not contain PSEs to be imported" | 在 Local Provider 向导中上传了元数据 | 手动创建本地 provider；在 Trusted Providers 下上传元数据 |
| 登录成功但 SAP 以错误用户或无用户身份运行调用 | SU01 邮箱缺失、不一致，或被两个用户共用 | 让 SU01 邮箱唯一且与 IdP 邮箱一致 |
| ARC-1 因 `SAP_PP_SAML_*` 相关消息拒绝启动 | 设置组不完整，或缺少 `SAP_PP_ENABLED`/`SAP_OIDC_ISSUER` | 像模板那样把它们一起设置 |

## 安全说明与限制

- 签名密钥可以断言 SAML2 信任中映射的每个用户。请把它存放在仓库之外，
  只授予 ARC-1 进程文件读取权限，并以只读方式挂载。请把它当作 root 凭据对待。
- 此处的 Keycloak 是运行在回环地址上、走明文 HTTP 的开发模式测试 IdP。它不是 IAS 的替代品，
  且绝不能暴露到 `127.0.0.1` 之外。
- ARC-1 的 scopes 来自 token 且只起限制作用；传播用户的 SAP 授权仍然
  适用。`SAP_PP_STRICT=false` 让 API key 在按用户身份之外仍然可用；设为 `true` 则
  拒绝每一个非 JWT 调用方。
- 每次本地 SAML 工具调用都会创建一个 SAP 安全会话，ARC-1 在调用结束后会尽力
  登出。如果登出失败，SAP 会在 `http/security_session_timeout` 之后让会话过期。
- `http/security_context_cache_size` 是每个应用服务器的缓存容量，不是每用户的
  会话上限（见 [SAP 的 HTTP 安全会话文档](https://help.sap.com/saphelp_snc700_ehp01/helpdata/en/bb/1bcf2122fd4a76948816b1342f20d7/content.htm?no_cache=true)、
  [KBA 3083426](https://userapps.support.sap.com/sap/support/knowledge/en/3083426)）。
- A4H 7.58/001 会拒绝错误的受众和不受信任的签名证书，但会接受一个
  `SubjectConfirmationData/@Recipient` 不相关的断言。不要依赖这个 SAP 版本
  来强制校验 Recipient。每个 SAP 目标一套签名密钥/证书，以及在所有信任 ARC-1 证书的系统中
  唯一的 SAML2 本地 provider 名称，都是必需的，系统副本之后同样如此。
- NameID claim 不得允许终端用户编辑。Entra 的 `email` claim 即使在 `email_verified=true`
  也不适合做这种映射；请改用管理员可控的稳定 claim。

## 轮换签名密钥

1. 用 `gen-saml-idp.sh` 在一个私有目录中生成新的 RSA 密钥和证书。旧
   密钥仅保留用于回滚，直到切换验证完成。
2. 在 SAP 事务 SAML2 中，用新证书替换受信任的 SAML bearer provider 证书
   （如果你的 SAP 配置允许重叠，也可以同时暂存两份证书）。记下
   issuer 和本地 provider 名称；它们仍须与 ARC-1 的设置一致。
3. 用新的密钥和证书替换密钥挂载，然后重启 ARC-1。它的启动
   自检必须通过。以一个一次性用户发起读取调用，并确认 SAP 看到的是该用户。
4. 验证完成后从 SAML2 中移除旧证书并销毁旧密钥副本。如果无法重叠，
   请安排一个简短的切换窗口，因为信任变更后旧断言将会失效。
