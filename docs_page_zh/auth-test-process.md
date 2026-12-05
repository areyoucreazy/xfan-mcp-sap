# 认证测试流程

针对每种认证方式的分步验证。部署 arc1 之后运行这些测试，以确认所配置的方式按预期工作。

## 前置条件

```bash
# Build arc1
npm run build

# Run unit tests first (all must pass)
npm test
```

---

## API Key 配置

### 单元测试

```bash
# Run auth-related unit tests
npm test
```

### HTTP 档位清单冒烟测试

当本地 HTTP 授权测试服务器已运行且配置了四个 API key 档位时，运行：

```bash
npm run test:authz:http
```

默认假设：

- URL：`http://127.0.0.1:19081/mcp`（可用 `ARC1_AUTHZ_MCP_URL` 覆盖）
- Key：`viewer-key-local`、`sql-key-local`、`dev-key-local`、`admin-key-local`
- 服务端天花板：启用写操作、数据预览、SQL 和传输层写入；禁用 Git 写入

该脚本针对每个 Key 检查在线 MCP 的 `tools/list` 清单。它验证未授权的工具/操作在尝试任何
SAP 变更之前就已隐藏：

- `viewer`：没有 `SAPWrite`，没有 `SAPQuery`，没有 `TABLE_CONTENTS`，仅有传输层读取操作
- `viewer-sql`：`SAPQuery` 和 `TABLE_CONTENTS` 可见，无写操作
- `developer`：写操作和传输层变更可见，SQL 隐藏，Git 写操作隐藏
- `admin`：写操作、SQL 和传输层变更可见；当 `SAP_ALLOW_GIT_WRITES=false` 时 Git 写操作仍然隐藏

### 手工集成测试

**1. 带 API key 启动 arc1：**

```bash
npx arc-1@latest --url https://your-sap-host \
  --user DEVELOPER --password secret --client 001 \
  --transport http-streamable --http-addr 127.0.0.1:8080 \
  --api-keys 'test-key-12345:admin'
```

**2. 验证健康端点（无需认证）：**

```bash
curl -s http://localhost:8080/health
# Expected: HTTP 200; the response includes "status":"ok"
```

**3. 验证不带 API key 的请求被拒绝：**

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/mcp
# Expected: 401
```

**4. 验证带错误 API key 的请求被拒绝：**

```bash
curl -s -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer wrong-key" \
  http://localhost:8080/mcp
# Expected: 401
```

**5. 验证带正确 API key 的请求成功：**

```bash
curl -s -H "Authorization: Bearer test-key-12345" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  http://localhost:8080/mcp \
  -d '{"jsonrpc":"2.0","method":"tools/list","id":1}'
# Expected: 200 with JSON-RPC response containing tool list
```

**6. 验证 Bearer 前缀大小写不敏感：**

```bash
curl -s -H "Authorization: bearer test-key-12345" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  http://localhost:8080/mcp \
  -d '{"jsonrpc":"2.0","method":"tools/list","id":1}'
# Expected: 200 (same as above)
```

### 检查清单

- [ ] 健康端点在无认证情况下返回 200
- [ ] 缺少 Authorization 头 → 401
- [ ] 错误的 API key → 401
- [ ] 正确的 API key → 200 并返回工具列表
- [ ] 大小写不敏感的 "Bearer" 前缀可用
- [ ] MCP 客户端（VS Code/Cursor）能带 Authorization 头连接

---

## OAuth / JWT 配置

### 单元测试

```bash
npm test
```

### 手工集成测试

**前置条件：** 你需要一个 OIDC 身份提供方（Microsoft Entra ID、Keycloak、Cognito）。

**1. 带 OIDC 启动 arc1：**

```bash
npx arc-1@latest --url https://your-sap-host \
  --user DEVELOPER --password secret --client 001 \
  --transport http-streamable --http-addr 127.0.0.1:8080 \
  --oidc-issuer 'https://your-idp.example.com' \
  --oidc-audience 'your-audience'
```

**2. 验证 Protected Resource Metadata 端点：**

```bash
curl -s http://localhost:8080/.well-known/oauth-protected-resource/mcp | jq .
# Expected: JSON with "resource", "authorization_servers", "bearer_methods_supported"
# (the root path /.well-known/oauth-protected-resource serves the same document;
#  both are 404 when SAP_OIDC_DISCOVERY=false)
```

**3. 验证不带 token 的请求被拒绝，并指向元数据：**

```bash
curl -s -o /dev/null -D - http://localhost:8080/mcp | grep -i "^HTTP/\|www-authenticate"
# Expected: 401 + WWW-Authenticate: Bearer …, resource_metadata="http://localhost:8080/.well-known/oauth-protected-resource/mcp"
```

**4. 从你的 IdP 获取真实的 JWT：**

```bash
# Example for Azure CLI:
TOKEN=$(az account get-access-token --resource your-audience --query accessToken -o tsv)

```

对于其他提供方，请使用其交互式授权流程获取针对所配置受众的访问令牌；
参见 [OAuth / JWT 配置](oauth-jwt-setup.md)。

**5. 验证带有效 JWT 的请求成功：**

```bash
curl -s -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  http://localhost:8080/mcp \
  -d '{"jsonrpc":"2.0","method":"tools/list","id":1}'
# Expected: 200 with tool list
```

**6. 验证过期/无效 token 被拒绝：**

```bash
curl -s -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer invalid.jwt.token" \
  http://localhost:8080/mcp
# Expected: 401
```

**7. 检查身份归属：**

从 MCP 客户端发起一次被允许的读取请求，并检查其审计事件中记录了已认证的用户。
参见[日志分析](log-analysis.md)。仅仅列出工具并不能验证映射后的 SAP 身份。

### 检查清单

- [ ] Protected Resource Metadata 端点返回有效 JSON
- [ ] 缺少 token → 401
- [ ] 无效/过期 token → 401
- [ ] 有效 JWT → 200 并返回工具列表
- [ ] 从 JWT 声明中提取出用户名（检查日志）
- [ ] 来自所配置 issuer 的已签名 token 能通过 JWKS 校验被接受

---

## 主体传播配置

### 单元测试

```bash
npm test
```

### 手工集成测试

**前置条件：**
- OIDC 或 XSUAA 已配置且工作正常
- ARC-1 已部署在 BTP CF 上，具备 Destination + Connectivity 服务
- Cloud Connector 已连接并针对主体传播完成配置
- SAP 系统已配置 CERTRULE / VUSREXTID（参见[主体传播配置](principal-propagation-setup.md)）

**1. 为 ARC-1 配置 PP：**

在部署扩展中为 `arc1-mcp-server` 设置以下属性，使用实际的 destination 名称，
然后按[操作手册](btp-cloud-foundry-deployment.md)所述进行部署：

```yaml
properties:
  SAP_BTP_DESTINATION: SAP_TRIAL       # least-privileged Basic startup destination
  SAP_BTP_PP_DESTINATION: SAP_TRIAL_PP
  SAP_PP_ENABLED: "true"
  SAP_PP_STRICT: "true"
```

启动 destination 支持在用户 JWT 存在之前进行发现。请让它与
用户调用所用的 `PrincipalPropagation` destination 保持分离；参见[单目标 PP 配置](principal-propagation-setup.md#第-4-步配置-arc-1)。

**2. 验证 SAP 中的按用户身份：**

在 SAP 事务 `SM20`（安全审计日志）或 `SM04`（用户会话）中检查请求是以映射后的 SAP 用户执行的，
而非技术账号。

**3. 检查 ARC-1 日志：**

```bash
cf logs arc1-mcp-server --recent | grep -E "Principal propagation|per-user|BTP destination"
```

### 检查清单

- [ ] 已配置认证类型为 `PrincipalPropagation` 的 BTP Destination
- [ ] Cloud Connector 已启用主体传播
- [ ] 已配置 SAP 证书映射（CERTRULE / VUSREXTID）
- [ ] 经 JWT 认证的请求使用按用户 destination
- [ ] SAP 日志显示按用户身份（而非技术账号）
- [ ] 身份拓扑是明确的：推荐的严格 PP + 独立 API key 实例，或受支持的 `SAP_PP_STRICT=false` 混合模式

---

## BTP / Cloud Foundry

### 单元测试

```bash
npm test
```

### 手工集成测试

**在 BTP Cloud Foundry 上测试时：**

**1. 部署到 CF：**

按所选配置文件和 MTA 部署命令，遵循 [BTP Cloud Foundry 部署操作手册](btp-cloud-foundry-deployment.md)。

**2. 验证应用正在运行**（检查应用日志）：

```bash
cf logs arc1-mcp-server --recent | grep "BTP"
# Expected: Log messages showing parsed XSUAA and Destination bindings
```

**3. 验证健康状态：**

```bash
curl -i https://<your-cf-route>/health
# Expected: HTTP 200; the response includes "status":"ok"
```

### 检查清单

- [ ] BTP 配置 → OAuth 配置的转换可用
- [ ] 应用在 CF 上无错误启动
- [ ] 健康端点返回 200

---

## BTP ABAP Environment（服务密钥）

ARC-1 有两级 BTP ABAP 集成测试。两者都**仅限本地运行**：服务密钥提供方
通过浏览器 Authorization Code 流程认证，试用版实例会被
自动停止。未配置凭据时测试会跳过。配置见：[BTP ABAP Environment](btp-abap-environment.md)。

### 冒烟测试

核心连通性和 API 契约，不涉及仓库变更：连接 + CSRF token、系统信息
结构、读取一个已发布的类（`CL_ABAP_RANDOM`）、搜索已发布对象，以及确认经典
程序（`RSHOWTIM`）不可达。

```bash
TEST_BTP_SERVICE_KEY_FILE=~/.config/arc-1/btp-abap-service-key.json npm run test:integration:btp:smoke
# or: TEST_BTP_SERVICE_KEY='{"uaa":{…},…}' npm run test:integration:btp:smoke
```

### 扩展测试

交互式场景——浏览器 OAuth 登录、写操作（创建/更新/删除）、代码智能、
传输层以及限制行为。绝不要在 CI 中运行。

```bash
TEST_BTP_SERVICE_KEY_FILE=~/.config/arc-1/btp-abap-service-key.json npm run test:integration:btp
```

### 故障分类

| 类别 | 症状 | 原因 |
|---|---|---|
| **认证** | 401、token 交换失败 | Token 过期、服务密钥无效或已被吊销 |
| **连通性** | `ECONNREFUSED`、`ETIMEDOUT`、DNS 失败 | 实例已停止（试用版）、网络不可达 |
| **后端不可用** | 503、维护页面 | 平台维护或置备中 |
| **断言** | `expect` 不匹配 | API 契约变更——这是需要排查的真实回归 |

在改动配置之前先对故障进行分类。认证和连通性故障可能来自
实例生命周期、凭据、网络，或是 ARC-1 的回归；它们并非自动就是无害的。

### 租户假设

- 存在标准已发布对象（`CL_ABAP_RANDOM`、`IF_ABAP_RANDOM`）。
- 请查阅当前的 [BTP ABAP 前置条件](btp-abap-prerequisites.md)，了解试用版和免费层级的限制以及实例可用性。

### 检查清单

- [ ] 冒烟测试套件针对运行中的实例通过
- [ ] 浏览器登录完成，且 token 在后续调用中被复用
- [ ] `SAPManage probe` 报告 `systemType: "btp"`
- [ ] 写操作测试面向真实的开发包（不是 `ZLOCAL`/`$TMP`）

---

## 完整回归套件

运行所有测试：

```bash
# All unit tests
npm test

# Integration tests (requires SAP credentials)
npm run test:integration
```

---

## 快速冒烟测试

想在代码变更后快速检查是否一切正常：

```bash
npm test
# Expected: All tests pass, no failures
```
