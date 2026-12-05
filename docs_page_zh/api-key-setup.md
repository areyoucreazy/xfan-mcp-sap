# API Key 配置

用 API Key 保护你集中部署的 arc1 MCP 服务器。这是保护远程 arc1 实例最简单的办法——无需外部身份提供方。

## 适用场景

- 快速的概念验证
- 用户可信的中小型团队
- 不需要按用户区分 SAP 身份
- 内部网络部署，希望不引入 IdP 也能按角色控制访问
- 所有用户共用同一个 SAP 服务账号

## 架构

```
┌──────────────────┐     Bearer API Key      ┌──────────────────┐     Basic Auth      ┌────────────┐
│  MCP Client      │ ──────────────────────► │  arc1 Server      │ ──────────────────► │  SAP ABAP  │
│  (IDE / Copilot) │   Authorization header  │  (centralized)   │   SAP_USER/PASS    │  System    │
└──────────────────┘                         └──────────────────┘                     └────────────┘
```

## 服务端配置

### 1. 生成 API Key

```bash
# Generate 32 random bytes, encoded as Base64
openssl rand -base64 32
# Example output: K7mQ3xR9vL2pN8wY5tJ6hB4cF1gD0eA=
```

### 2. 带 API Key 启动 arc1

```bash
# Using CLI flags
arc1 --url https://sap.example.com:44300 \
    --user SAP_SERVICE_USER \
    --password 'ServicePassword123' \
    --transport http-streamable \
    --http-addr 0.0.0.0:8080 \
    --api-keys 'K7mQ3xR9vL2pN8wY5tJ6hB4cF1gD0eA=:admin'

# Using environment variables
export SAP_URL=https://sap.example.com:44300
export SAP_USER=SAP_SERVICE_USER
export SAP_PASSWORD=ServicePassword123
export SAP_TRANSPORT=http-streamable
export SAP_HTTP_ADDR=0.0.0.0:8080
export ARC1_API_KEYS='K7mQ3xR9vL2pN8wY5tJ6hB4cF1gD0eA=:admin'
arc1
```

这样会以 ARC-1 的安全默认配置启动。`admin` 档位授予全部用户作用域，但不会打开服务端天花板。
如果该实例需要允许写操作、SQL、传输层或 Git，请显式添加相应的 `SAP_ALLOW_*` 开关。

### 3. 测试连接

```bash
# Should return 401 (no key)
curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/mcp

# Should return 200 (with key)
curl -s -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer K7mQ3xR9vL2pN8wY5tJ6hB4cF1gD0eA=" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","method":"tools/list","id":1}' \
  http://localhost:8080/mcp

# Health check (no auth required)
curl http://localhost:8080/health
```

## 多 Key 配置（基于角色的访问）

如果团队需要不同的访问级别，可用 `--api-keys` 为每个 Key 指定一个 [API key 档位](authorization.md#api-key-配置文件非-btp)：

### 1. 按角色生成 Key

```bash
VIEWER_KEY=$(openssl rand -base64 32)
DEV_KEY=$(openssl rand -base64 32)
SQL_KEY=$(openssl rand -base64 32)
```

### 2. 带各 Key 档位启动 arc1

```bash
# Using CLI flag
arc1 --url https://sap.example.com:44300 \
    --user SAP_SERVICE_USER \
    --password 'ServicePassword123' \
    --transport http-streamable \
    --allow-writes=true \
    --allow-data-preview=true \
    --allow-free-sql=true \
    --allow-transport-writes=true \
    --api-keys "$VIEWER_KEY:viewer,$DEV_KEY:developer,$SQL_KEY:developer-sql"

# Using environment variable
export SAP_ALLOW_WRITES=true
export SAP_ALLOW_DATA_PREVIEW=true
export SAP_ALLOW_FREE_SQL=true
export SAP_ALLOW_TRANSPORT_WRITES=true
export ARC1_API_KEYS="$VIEWER_KEY:viewer,$DEV_KEY:developer,$SQL_KEY:developer-sql"
arc1
```

档位映射保存在 ARC-1 服务端，而不在客户端配置中。如果你需要一个只读的 SQL Key，请在 `ARC1_API_KEYS` 中使用
`viewer-sql`，例如 `"$VIEWER_KEY:viewer,$SQL_KEY:viewer-sql,$DEV_KEY:developer"`。客户端仍然只发送
`Authorization: Bearer ...`，而更严格的服务端全局开关依然优先生效。

每个 Key 都会从其档位同时获得作用域（工具可见性）和安全限制。服务端天花板依然优先生效。

档位是 ARC-1 内置的固定名称。`ARC1_API_KEYS` 为每个 Key 选定一个档位；它不支持自定义的按 Key 作用域，
也不支持自定义的按 Key 包白名单。

| Key | 档位 | 能做什么 | 不能做什么 |
|-----|---------|--------|-----------|
| `$VIEWER_KEY` | `viewer` | 读取源码、搜索、导航、检查、诊断 | 写操作、数据预览、SQL、传输层、git |
| `$DEV_KEY` | `developer` | viewer 的全部能力 + 在 `$TMP` 中写源码 + 传输层变更 + 在服务端开关允许时使用受控的 abapGit 工作流/外发 | 数据预览、自由 SQL、`$TMP` 之外的写操作；gCTS 变更仍处于隔离状态 |
| `$SQL_KEY` | `developer-sql` | developer 的全部能力 + 数据预览 + 自由 SQL | `$TMP` 之外的写操作（服务端天花板依然适用） |

重要提示：`developer`、`developer-data` 和 `developer-sql` 这几个 API key 档位被有意限制在 `$TMP` 内。
不存在 `developer-z` 档位，也不存在 `key:developer:Z*` 这种语法。如果某个 Key 必须写入 `Z*` 包，
请使用权限收紧的 `admin` Key 并配合 `SAP_ALLOWED_PACKAGES='Z*,$TMP'`，或者改用 OIDC/XSUAA 实现按用户授权。

部分 abapGit 推送/分支操作会返回错误或结果不完整，因为该桥接没有提供权威的后置条件判定。
重试前请先检查仓库/远端状态；API key 档位不会削弱这一「失败即拒绝」的契约。

### 3. 测试各 Key 的访问权限

```bash
# Viewer key — should succeed for read operations
curl -X POST -H "Authorization: Bearer $VIEWER_KEY" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","method":"tools/list","id":1}' \
  http://localhost:8080/mcp

# Developer key — should show additional tools (SAPWrite, SAPActivate, etc.)
curl -X POST -H "Authorization: Bearer $DEV_KEY" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","method":"tools/list","id":1}' \
  http://localhost:8080/mcp
```

### 可用档位

| 档位            | 作用域                                                  | 说明                              |
|-------------------|---------------------------------------------------------|------------------------------------------|
| `viewer`          | `read`                                                  | 只读源码 + 搜索 + 导航     |
| `viewer-data`     | `read`, `data`                                          | 加上具名表预览                    |
| `viewer-sql`      | `read`, `data`, `sql`                                   | 加上自由 SQL                          |
| `developer`       | `read`, `write`, `transports`, `git`                    | 完整开发档位（写 + CTS + Git）       |
| `developer-data`  | `read`, `write`, `data`, `transports`, `git`            | 开发档位 + 数据预览                 |
| `developer-sql`   | `read`, `write`, `data`, `sql`, `transports`, `git`     | 开发档位 + 数据 + SQL                   |
| `admin`           | 全部 7 个作用域                                            | 管理员 —— 运行时隐含所有能力    |

每个档位还携带一份部分 SafetyConfig，与服务端天花板取交集（只收窄，绝不放大）。完整授权模型见 [authorization.md](authorization.md)。

## 客户端配置

### VS Code / Cursor

在 VS Code 中是 `.vscode/mcp.json`（`servers`）。Cursor 则使用 `.cursor/mcp.json`，键名是 `mcpServers`：

```json
{
  "servers": {
    "arc1": {
      "type": "http",
      "url": "https://arc1.company.com/mcp",
      "headers": {
        "Authorization": "Bearer K7mQ3xR9vL2pN8wY5tJ6hB4cF1gD0eA="
      }
    }
  }
}
```

### Copilot Studio

1. 打开你的代理的 **Tools → Add a tool → New tool → Model Context Protocol**（参见 [Microsoft 当前的向导](https://learn.microsoft.com/en-us/microsoft-copilot-studio/mcp-add-existing-server-to-agent)）。
2. 填写服务器名称和描述
3. URL：`https://arc1.company.com/mcp`
4. 认证方式：**API Key**
5. 头名称：`Authorization`
6. 头的值：`Bearer K7mQ3xR9vL2pN8wY5tJ6hB4cF1gD0eA=`

### Claude Desktop（通过 mcp-remote）

在 `claude_desktop_config.json` 中：

```json
{
  "mcpServers": {
    "arc1": {
      "command": "npx",
      "args": [
        "mcp-remote",
        "https://arc1.company.com/mcp",
        "--header",
        "Authorization: Bearer K7mQ3xR9vL2pN8wY5tJ6hB4cF1gD0eA="
      ]
    }
  }
}
```

## 生产部署

### Docker

```dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-alpine
WORKDIR /app
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/package.json ./
EXPOSE 8080
CMD ["node", "dist/index.js", "--transport", "http-streamable", "--http-addr", "0.0.0.0:8080"]
```

```bash
docker run -d \
  -e SAP_URL=https://sap.example.com:44300 \
  -e SAP_USER=SAP_SERVICE \
  -e SAP_PASSWORD=secret \
  -e SAP_TRANSPORT=http-streamable \
  -e SAP_HTTP_ADDR=0.0.0.0:8080 \
  -e ARC1_API_KEYS='your-api-key-here:admin' \
  -p 8080:8080 \
  arc1
```

### 部署在反向代理之后（nginx）

```nginx
server {
    listen 443 ssl;
    server_name arc1.company.com;

    ssl_certificate /etc/ssl/certs/arc1.crt;
    ssl_certificate_key /etc/ssl/private/arc1.key;

    location /mcp {
        proxy_pass http://localhost:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /health {
        proxy_pass http://localhost:8080;
    }
}
```

## 安全须知

- 生产环境务必使用 HTTPS（在反向代理或负载均衡器上做 TLS 终止）
- 把 API Key 存放在密钥管理器中，而不是明文配置文件里
- 定期轮换 Key
- 使用多 Key 时，审计日志会包含档位名称（例如 `api-key:viewer`），以识别使用的是哪个 Key
- 所有 API Key 用户共用同一个 SAP 身份——没有按用户的 SAP 审计日志
- 如需按用户的 SAP 认证，请使用 [OAuth / JWT](oauth-jwt-setup.md) + [主体传播](principal-propagation-setup.md)。
  建议将严格 PP 实例与 API key 实例分开部署，以获得更清晰的 SAP 身份和审计边界；不过也支持单个混合实例，
  只需显式设置 `SAP_PP_STRICT=false`。

## 限制

- 没有真正的用户身份——Key 标识的是角色，而非具体个人
- 无法做到按用户的 SAP 授权（所有 Key 都使用共享的 SAP 服务账号）
- 手动轮换 Key 需要更新所有使用该 Key 的客户端
- 不符合 MCP 规范的 OAuth（但所有主流客户端都能用）

## 下一步

→ [OAuth / JWT 配置](oauth-jwt-setup.md) —— 添加用户身份
→ [主体传播配置](principal-propagation-setup.md) —— 按用户的 SAP 认证
