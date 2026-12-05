# arc1 的 Docker 指南

arc1 以 Docker 镜像（同时也是 npm 包）的形式发布，通过 **HTTP streamable**
（Docker 镜像中的默认传输层）提供 MCP 服务。这让你可以轻松地把它作为长期运行、
端口可访问的容器来运行，多个 MCP 客户端都能连接，而不必为每个会话启动新进程。

> **仍然支持 stdio 模式。** 传入 `-e SAP_TRANSPORT=stdio` 并使用
> `docker run -i` 即可回到经典的基于管道的传输层。

---

## 目录

1. [快速上手](#快速上手)
2. [预构建镜像（GHCR）](#预构建镜像ghcr)
3. [构建镜像](#构建镜像)
4. [arc1 在 Docker 中的运行方式](#arc1-在-docker-中的运行方式)
   - [响应内存的容量规划](#响应内存的容量规划)
5. [把配置传入 Docker](#把配置传入-docker)
   - [环境变量与 env 文件](#环境变量与-env-文件)
   - [容器内的 Cookie 文件](#容器内的-cookie-文件)
   - [代理、TLS 与网络](#代理tls-与网络)
6. [MCP 客户端集成](#mcp-客户端集成)
   - [Claude Desktop](#claude-desktopstdio-回退)
   - [Gemini CLI / 其他 Agent](#gemini-cli-其他-agent)
7. [更新镜像](#更新镜像)
8. [安全须知](#安全须知)
9. [故障排查](#故障排查)

---

## 快速上手

> **无需 Docker Hub。** 每次发布时，预构建镜像都会自动推送到
> [GitHub Container Registry (GHCR)](https://github.com/arc-mcp/arc-1/pkgs/container/arc-1)。用
> `docker pull ghcr.io/arc-mcp/arc-1:latest` 拉取它们。

### HTTP streamable（默认，推荐）

Docker 镜像默认使用 `SAP_TRANSPORT=http-streamable`，监听 `0.0.0.0:8080`。启动容器、映射端口，
然后让任意 MCP 客户端连接到 `http://localhost:8080/mcp`。

```bash
# Generate once and keep the value for the MCP client
export ARC1_LOCAL_KEY=$(openssl rand -hex 32)

# Start arc1 as a persistent HTTP MCP server
docker run -d --rm \
  --memory=512m \
  -p 127.0.0.1:8080:8080 \
  -e NODE_OPTIONS=--max-old-space-size=384 \
  -e ARC1_API_KEYS="$ARC1_LOCAL_KEY:admin" \
  -e SAP_URL=https://host:44300 \
  -e SAP_USER=developer \
  -e SAP_PASSWORD=secret \
  ghcr.io/arc-mcp/arc-1:latest

# Verify it is up
curl -s http://localhost:8080/health   # process health; does not verify SAP access
```

实验性的只读 UI 默认关闭。HTTP 模式要求真实的 HTTP 认证才会启动，例如
`-e ARC1_UI=web -e ARC1_API_KEYS="$ADMIN_KEY:admin"`。所有 `/ui/*` 路由都需要 `admin` 范围的
bearer token，因此以浏览器为主的用法应当通过本地的或企业的反向代理，由它完成登录并转发
bearer token。如果要在笔记本上直接配合 Claude 式的 stdio 客户端使用，请优先选择
`ARC1_UI=local`。该 UI 只显示元数据，不会返回缓存的 ABAP 源码正文。

### stdio 模式（经典，基于管道）

```bash
docker run -i --rm -e SAP_TRANSPORT=stdio \
  -e SAP_URL=https://host:44300 \
  -e SAP_USER=developer \
  -e SAP_PASSWORD=secret \
  ghcr.io/arc-mcp/arc-1:latest
```

> **stdio 模式必须加 `-i`。** MCP 通过 stdin/stdout 通信。
> 不加 `-i`，MCP 客户端就无法通过 stdin 发送请求。

---

## 预构建镜像（GHCR）

官方镜像由 GitHub Actions 自动构建并推送到 **GitHub Container Registry** —— 无论拉取还是发布，
都不需要 Docker Hub 账号。

### 镜像位置

```
ghcr.io/arc-mcp/arc-1
```

### 可用标签

| 标签 | 示例 | 说明 |
|---|---|---|
| `latest` | `ghcr.io/arc-mcp/arc-1:latest` | 每次推送到 main（开发构建）以及每次发布时都会更新 |
| `x.y.z` | `ghcr.io/arc-mcp/arc-1:x.y.z` | 精确版本（不可变，发布时创建） |
| `x.y` | `ghcr.io/arc-mcp/arc-1:x.y` | 同一小版本内的最新补丁（发布时创建） |

**`latest`** 会在每次推送到 `main` 时重新构建，因此它总是反映最新的代码 —— 包括尚未发布的改动。
生产环境请使用带版本号的标签。把下面命令中的 `x.y.z` 替换为你的团队已复核过的发布版本；
`x.y` 表示它的主版本/次版本标签。

### 拉取

```bash
# Latest (includes unreleased changes from main)
docker pull ghcr.io/arc-mcp/arc-1:latest

# Pinned version (recommended for production/team use)
docker pull ghcr.io/arc-mcp/arc-1:x.y.z
```

### 支持的平台

每个镜像都是覆盖以下平台的多平台清单：

| 平台 | 架构 |
|---|---|
| `linux/amd64` | x86-64 服务器，大多数 CI 运行器 |
| `linux/arm64` | Apple Silicon（原生 Linux 虚拟机）、AWS Graviton |

Docker 会自动为你的主机选择合适的变体。

### GitHub Actions：自动发布

`.github/workflows/docker.yml` 会在推送到 `main` 和手动运行时发布 `latest`。
`.github/workflows/release.yml` 中的 `publish-docker` 作业会在 release-please 创建发布时
发布带版本号的镜像。两者都在原生运行器上构建 amd64 和 arm64，并把它们的摘要合并成
一个多平台清单；它们不使用 QEMU。

**不需要额外的密钥。** 该工作流使用内置的 `GITHUB_TOKEN`，权限为 `packages: write`。
这个 token 在所有 GitHub Actions 运行中都自动可用。

```yaml
permissions:
  contents: read
  packages: write
```

### 手动重新发布（workflow_dispatch）

运行 **Actions → Docker (dev) → Run workflow**，从选定的 ref 重新构建 `latest`。
该工作流没有版本标签覆盖项，也不会重新发布带版本号的发布镜像。

### 可见性

GHCR 容器包的可见性与仓库可见性是分开配置的。仓库可以是公开的，而包仍然是私有的。
当镜像需要被匿名拉取，或需要作为 Docker 元数据发布到 MCP Registry 时，
请把 `ghcr.io/arc-mcp/arc-1` 包的可见性设为 public；否则需要认证（`docker login ghcr.io`）。

---

## 构建镜像

### 从源码构建

```bash
# Version comes from the checked-out package.json
docker build -t arc1 .
```

Dockerfile 没有 `VERSION`、`COMMIT` 或 `BUILD_DATE` 构建参数。如果需要自定义镜像元数据，
请使用 Docker 的 `--label` 选项。

### 多平台构建（用于分发）

```bash
docker buildx build \
  --platform linux/amd64,linux/arm64 \
  -t ghcr.io/yourorg/arc1:x.y.z \
  --push .
```

> **构建说明：** 镜像使用 `node:22-alpine` 作为构建器。运行时镜像是
> `node:22-alpine`，只安装了生产依赖。
> `better-sqlite3` 在 `npm install` 期间需要本地编译。

---

## arc1 在 Docker 中的运行方式

### HTTP streamable（默认）

Docker 镜像默认使用 **MCP streamable HTTP 传输层**，监听 `0.0.0.0:8080`。
这是容器化部署推荐使用的模式：

```
MCP Client (Claude Desktop, Cursor, etc.)
  │
  │  HTTP POST http://localhost:8080/mcp
  │
  ├─► docker container (long-lived, -d)
  │         │
  │    JSON-RPC over HTTP (streaming)
  │         │
  └─────────┴─► container keeps running; multiple clients can connect
```

与 stdio 模式的主要差异：
- **暴露 8080 端口** —— 用 `-p 127.0.0.1:8080:8080` 做映射。
- **`-d`（分离）模式可用** —— 容器会在会话之间保持存活。
- **不需要 `-i` 参数** —— 不使用 stdin。
- **多个客户端**可以同时连接到同一个容器。

### stdio 模式（经典）

设置 `SAP_TRANSPORT=stdio` 即可回到基于管道的模型：MCP 客户端把容器作为子进程启动：

```
MCP Client
  │
  ├─► docker run -i --rm -e SAP_TRANSPORT=stdio -e SAP_URL=... arc1
  │         │
  │    JSON-RPC over stdin/stdout
  │         │
  └─────────┴─► stdio session ends when client disconnects
```

### 传输层 / 地址选项

| 环境变量 | CLI 参数 | 镜像中的默认值 | 说明 |
|---|---|---|---|
| `SAP_TRANSPORT` | `--transport` | `http-streamable` | `stdio` 或 `http-streamable` |
| `ARC1_HTTP_ADDR`（旧名 `SAP_HTTP_ADDR`） | `--http-addr` | `0.0.0.0:8080` | http-streamable 的监听地址 |
| `ARC1_UI` | `--ui` | `off` | 实验性的只读控制台。`web` 会把它挂载在 `/ui`，并要求 HTTP 认证加 admin 范围；`local` 会在容器内启动一个回环 sidecar，通常没什么用，除非你特意转发该端口 |
| `ARC1_UI_ADDR` | `--ui-addr` | `127.0.0.1:8711` | `ARC1_UI=local` 时 sidecar 的绑定地址 |

### 响应内存的容量规划

数据预览的字节配额和数据结果并发保护在 Docker 中同样适用。镜像在 `tini` 下直接
启动 `node dist/index.js`；它不使用 Cloud Foundry Node.js buildpack，因此 `OPTIMIZE_MEMORY`
和 buildpack 提供的 `MEMORY_AVAILABLE` 策略都不适用。请给容器设定明确的内存上限，
并且在需要可预期的 V8/本地余量时，在同一份部署定义中设置一个数值形式的 old-space 上限：

```bash
docker run -d --rm \
  --memory=512m \
  -e NODE_OPTIONS=--max-old-space-size=384 \
  -e ARC1_MAX_DATAPREVIEW_RESPONSE_BYTES=2097152 \
  -e ARC1_MAX_CONCURRENT_DATA_RESULTS=2 \
  ... \
  ghcr.io/arc-mcp/arc-1:latest
```

如果要用不同的容器上限，请从 old-space 约为内存的 75% 起步（例如 1 GiB 时用 768 MiB），
其余部分留给本地 HTTP 缓冲区、XML 输入和序列化。对于这两个 ARC-1 上限，请使用
[数据预览内存容量模型](btp-administration.md#数据预览的内存容量规划)，
然后按完整配置的并发量对最宽的已批准结果做压测。请把 `--memory`、数值形式的 `NODE_OPTIONS`
以及两项数据结果设置放在一起使用；与随包发布的 MTA buildpack 路径不同，
这里的数值型 Docker 配置不会随之后的内存覆盖自动调整。

---

## 把配置传入 Docker

所有 ARC-1 环境变量、CLI 参数和安全配方都在 [configuration-reference.md](configuration-reference.md) 中。
本页只覆盖 Docker 相关的部分：如何把这些配置传入容器。

### 环境变量与 env 文件

!!! note "Docker 中的取值来自哪里？"
    镜像默认不包含 `.env` 文件。Dotenv 只有在你把它挂载到容器的工作目录时才会读取它。用 `-e KEY=VAL` 或 `--env-file path/to/file.env` 显式传值。镜像名之后的参数会替换它原本的 `CMD`；请包含可执行文件，例如 `… arc1 node dist/index.js --allow-writes true`。这些 CLI 参数会覆盖环境变量。按模式划分的完整说明见：[配置优先级](configuration-precedence.md)。

简短示例用 `-e`，列表变长后改用 `--env-file`。在 HTTP 模式下，请在对应文件中加入
`ARC1_API_KEYS=<generated-key>:admin` 或其他已配置的 HTTP 认证方式：

```bash
# Keep connection/auth settings in .env, add extra safety opt-ins at runtime
docker run -d --rm \
  -p 127.0.0.1:8080:8080 \
  --env-file .env \
  -e SAP_ALLOW_WRITES=true -e SAP_ALLOW_TRANSPORT_WRITES=true \
  ghcr.io/arc-mcp/arc-1:latest
```

对于本地开发中「全部打开」的路径：

```bash
docker run -d --rm \
  -p 127.0.0.1:8080:8080 \
  --env-file .env \
  -e SAP_ALLOW_WRITES=true -e SAP_ALLOW_DATA_PREVIEW=true -e SAP_ALLOW_FREE_SQL=true -e SAP_ALLOW_TRANSPORT_WRITES=true \
  -e SAP_ALLOWED_PACKAGES='*' \
  ghcr.io/arc-mcp/arc-1:latest
```

把凭据和稳定的连接设置保留在 `.env` 中；临时的覆盖用 `-e` 叠加。

关于 `SAP_ALLOW_WRITES`、`SAP_ALLOW_TRANSPORT_WRITES`、`SAP_DENY_ACTIONS`、
`SAP_ALLOWED_PACKAGES` 等的实际作用，请查阅 [configuration-reference.md](configuration-reference.md)。
现成的只读、沙箱和开发者配方位于 [configuration-reference.md → Recipes](configuration-reference.md#配方)。
该页展示的是原始的 `ENV=value` 值：在 `.env` 和 `--env-file` 中可以原样使用，
但通过 `-e` 传入时，请对 shell 敏感的包模式加引号。

如果通过 `-e SAP_ALLOWED_PACKAGES=...` 传入 `*` 或 `$TMP` 这类包模式，请使用单引号，
以免 shell 对它们做展开：`-e SAP_ALLOWED_PACKAGES='*'` 或 `-e SAP_ALLOWED_PACKAGES='Z*,$TMP'`。

### 容器内的 Cookie 文件

把 Netscape 格式的 cookie 文件挂载进容器，并用 `SAP_COOKIE_FILE` 引用它：

```bash
docker run -i --rm -e SAP_TRANSPORT=stdio \
  -e SAP_URL=https://host:44300 \
  -e SAP_COOKIE_FILE=/cookies/cookies.txt \
  -v /path/to/local/cookies.txt:/cookies/cookies.txt:ro \
  ghcr.io/arc-mcp/arc-1:latest
```

cookie 文件必须使用 *Edit This Cookie* 或 *Cookie-Editor* 等浏览器扩展导出的 Netscape 格式。

> **绝不要把凭据写进镜像**，不要在下游 Dockerfile 中用 `ENV` 固化它们。
> 始终在运行时通过 `-e` 或 `--env-file` 传入。
### 代理、TLS 与网络

#### 自签名证书或内部 CA 证书

对于使用自签名证书的 SAP 系统，要么跳过校验（仅限开发环境），要么把你的 CA 加入镜像：

```bash
# Option 1: skip verification (NOT for production)
-e SAP_INSECURE=true

# Option 2: mount your CA certificate
docker run -i --rm -e SAP_TRANSPORT=stdio \
  -e SAP_URL=https://internal-sap:44300 \
  -e SAP_USER=user -e SAP_PASSWORD=pass \
  -e NODE_EXTRA_CA_CERTS=/usr/local/share/ca-certificates/company-ca.crt \
  -v /etc/ssl/certs/company-ca.crt:/usr/local/share/ca-certificates/company-ca.crt:ro \
  arc1
```

若要永久解决，请扩展镜像：

```dockerfile
FROM ghcr.io/arc-mcp/arc-1:latest
USER root
COPY company-ca.crt /usr/local/share/ca-certificates/
RUN update-ca-certificates
ENV NODE_EXTRA_CA_CERTS=/usr/local/share/ca-certificates/company-ca.crt
USER arc1
```

#### HTTP/HTTPS 代理

要让直接配置的 `SAP_URL` 走对外代理，请向 Docker 传入 `-e HTTP_PROXY` 和 `-e HTTPS_PROXY`。
传入 `-e NO_PROXY` 可以让选定的主机或端口保持直连。例如，可以先在宿主 shell 中导出这些变量，
再用相应参数运行 Docker。请使用 HTTPS 的 SAP URL，让 SAP 凭据、ABAP 源码和扩展载荷
都留在 TLS 隧道内。使用直接配置的 SAP 客户端的内置工具和扩展共享它的路由；
BTP Destination Service 和 Cloud Connector 有各自的路由。[代理优先级与 TLS](configuration-reference.md#tls-代理说明)

#### 连接同一 Docker 主机上的 SAP 系统

使用主机网络或 `host.docker.internal`（Docker Desktop）：

```bash
# Linux — host network mode
docker run -i --rm -e SAP_TRANSPORT=stdio --network host \
  -e SAP_URL=http://localhost:50000 \
  -e SAP_USER=user -e SAP_PASSWORD=pass \
  arc1

# Docker Desktop (Mac/Windows)
-e SAP_URL=http://host.docker.internal:50000
```

#### 连接另一个 Docker 网络中的 SAP 系统

```bash
docker network create sap-net

docker run -i --rm -e SAP_TRANSPORT=stdio \
  --network sap-net \
  -e SAP_URL=http://sap-container:50000 \
  -e SAP_USER=user -e SAP_PASSWORD=pass \
  arc1
```

---

## MCP 客户端集成

### HTTP streamable（推荐）

使用快速上手中生成的密钥，启动一次容器，然后把支持 HTTP 的 MCP 客户端指向 `http://localhost:8080/mcp`：

```bash
docker run -d --name arc1 \
  -p 127.0.0.1:8080:8080 \
  -e SAP_URL=https://my-sap-system:44300 \
  -e SAP_USER=developer \
  -e SAP_PASSWORD=secret \
  -e ARC1_API_KEYS="$ARC1_LOCAL_KEY:admin" \
  ghcr.io/arc-mcp/arc-1:latest
```

例如，在 `.mcp.json` 中配置 Claude Code，并把 `<generated-key>` 替换为该密钥：

```json
{
  "mcpServers": {
    "arc1": {
      "type": "http",
      "url": "http://localhost:8080/mcp",
      "headers": { "Authorization": "Bearer <generated-key>" }
    }
  }
}
```

> 其他客户端有各自的 HTTP 配置格式。对于 Claude Desktop，请使用下面的本地 stdio 配置，
> 或使用[远程连接器配置](install-in-claude.md#远程btp-cloud-foundry-自定义连接器)；
> 云连接器无法访问你笔记本上的 `localhost`。

### Claude Desktop（stdio 回退）

对于运行在笔记本上的 Docker 服务器，请覆盖传输层以使用 stdio：

```json
{
  "mcpServers": {
    "arc1": {
      "command": "docker",
      "args": [
        "run", "-i", "--rm",
        "-e", "SAP_URL=https://my-sap-system:44300",
        "-e", "SAP_USER=developer",
        "-e", "SAP_PASSWORD=secret",
        "-e", "SAP_TRANSPORT=stdio",
        "ghcr.io/arc-mcp/arc-1:latest"
      ]
    }
  }
}
```

对于生产系统（只读本来就是默认的 —— 不需要额外参数）：

```json
{
  "mcpServers": {
    "arc1-prod": {
      "command": "docker",
      "args": [
        "run", "-i", "--rm",
        "-e", "SAP_URL=https://prod-sap:44300",
        "-e", "SAP_USER=readonly_user",
        "-e", "SAP_PASSWORD=secret",
        "-e", "SAP_TRANSPORT=stdio",
        "ghcr.io/arc-mcp/arc-1:latest"
      ]
    }
  }
}
```

> **提示：** 请用 `--env-file` 代替逐个 `-e` 参数，以免凭据出现在配置文件里。
> 引用 env 文件的绝对路径：
>
> ```json
> "args": ["run", "-i", "--rm", "-e", "SAP_TRANSPORT=stdio", "--env-file", "/Users/me/.arc1-prod.env", "ghcr.io/arc-mcp/arc-1:latest"]
> ```

### Gemini CLI / 其他 Agent

容器运行起来之后，支持 HTTP MCP 的客户端可以直接连接到 `http://localhost:8080/mcp`。
只支持 stdio 的客户端请使用 `docker run -i` 加上 `-e SAP_TRANSPORT=stdio`。
各 Agent 专用的配置示例见 [local-development.md → MCP client configuration](local-development.md#mcp-客户端配置)。

---

## 更新镜像

关于覆盖所有部署模式（Docker、BTP、npm）的完整更新指南，请见 **[updating.md](updating.md)**。

### 快速参考

```bash
# Pull a specific version (recommended for production)
docker pull ghcr.io/arc-mcp/arc-1:x.y.z

# Pull latest (includes unreleased changes from main)
docker pull ghcr.io/arc-mcp/arc-1:latest

# Stop, remove, restart with new image
docker stop arc1 && docker rm arc1
docker run -d --name arc1 -p 127.0.0.1:8080:8080 --env-file .env ghcr.io/arc-mcp/arc-1:x.y.z

# Verify version
docker run --rm ghcr.io/arc-mcp/arc-1:x.y.z node dist/cli.js --version
```

### 固定版本（推荐）

在生产或团队共享环境中，请始终固定到具体的版本标签，而不是 `latest`：

```
ghcr.io/arc-mcp/arc-1:x.y.z
```

这可以确保每位团队成员无论何时拉取镜像，使用的是同一个二进制文件。
最新版本请查看 [GitHub releases 页面](https://github.com/arc-mcp/arc-1/releases)。

### 从源码重新构建

```bash
git pull
docker build -t arc1:latest .
```

### 自动保持最新

希望镜像自动更新的团队，可以使用
[Renovate](https://docs.renovatebot.com/) 或
[Dependabot](https://docs.github.com/en/code-security/dependabot) 之类的工具，
在发布新的 `ghcr.io/arc-mcp/arc-1` 镜像标签时自动提交 PR。

---

## 安全须知

1. **绝不要把凭据写进镜像。** 始终在运行时通过 `-e` 或 `--env-file` 传入
   `SAP_USER`、`SAP_PASSWORD`、`SAP_COOKIE_FILE`。

2. **保护好你的 `.env` 文件。** 如果使用 `--env-file`，请确保文件权限受限
   （`chmod 600`），并且把它加入 `.gitignore`。

3. **默认已经是只读的。** 写入、自由 SQL、表预览、传输和 Git 各自都是默认关闭的，
   需要你主动启用（`SAP_ALLOW_WRITES`、`SAP_ALLOW_FREE_SQL`、
   `SAP_ALLOW_DATA_PREVIEW`、`SAP_ALLOW_TRANSPORT_WRITES`、`SAP_ALLOW_GIT_WRITES`）。
   只在你愿意被修改的系统上启用它们，并让写入配合严格的 `SAP_ALLOWED_PACKAGES`。
   ARC-1 把驻留在 SAP 中的内容喂给 LLM，由 LLM 发起工具调用 —— 包白名单是防止
   被提示词注入的模型写到范围之外的最后一道防线。

4. **容器以非 root 用户运行**（Alpine 中的 `arc1:arc1`）。HTTP 模式监听 8080 端口；
   请限制对外发布的接口，并要求 HTTP 认证。

5. **Cookie 文件包含会话令牌。** 请以只读方式（`:ro`）挂载它们，
   并尽可能使用短生命周期的会话。

6. **使用 `SAP_INSECURE=false`（默认值）。** 只在没有任何敏感数据的隔离开发环境中
   才把它设为 `true` —— 它会完全关闭 SAP TLS 校验（接受任何证书，掩盖中间人攻击），
   而且没有启动警告。随包的 `manifest.yml` / `mta.yaml` 中写的是 `"false"`；
   在由 CA 签名的环境中请保持该默认值。

7. **SQLite 缓存以明文存储 SAP 源码。** 默认的 `auto` 缓存位于内存中，
   但显式设置 `ARC1_CACHE=sqlite` 会创建 `.arc1-cache.db`，其中包含完整的 ABAP 源码，
   未加密；如果挂载了卷，它还会持久化。ARC-1 会以仅所有者可写的权限（`0600`）
   创建和修复缓存数据库及文件审计 sink 文件，但这并不等于加密。对于有 IP 敏感性要求的环境，
   请保持 `ARC1_CACHE=auto`/`memory` 或 `none`，或者使用加密卷。

---

## 故障排查

### 容器立即退出

在 **stdio 模式**下，请使用 `-i` 并设置 `SAP_TRANSPORT=stdio`，以便 MCP 客户端能通过
stdin/stdout 通信。不要把 stdio 服务器分离运行。在默认的 HTTP 模式下，支持分离的 `-d` 运行方式；
请查看 `docker logs` 中的配置或认证错误。

<a id="sap-url-is-required-error"></a>
### 未配置 SAP 连接

在没有 `SAP_URL` 或 BTP 连接时，ARC-1 会警告没有可用的 SAP 连接；仅此并不会让进程停止。
Destination 和 BTP 服务密钥模式会各自单独解析端点。直接模式下，请传入 `SAP_URL`：

```bash
docker run -i --rm -e SAP_URL=https://host:44300 ... arc1
```

### TLS 证书错误

```
UNABLE_TO_VERIFY_LEAF_SIGNATURE
SELF_SIGNED_CERT_IN_CHAIN
```

要么添加你的 CA 证书（见 [网络 / TLS](#代理tls-与网络)），
要么在非生产环境中使用 `SAP_INSECURE=true`。

### `authentication required` 错误

要区分 MCP 认证和 SAP 认证。HTTP 客户端需要配置 API key 或 OAuth token。
如果是 SAP 侧的失败，请检查启动时的认证摘要中所选的方式，并移除非预期的 cookie 或
Basic 设置；见[认证优先级](enterprise-auth.md)。

### 开启详细日志

加上 `-e SAP_VERBOSE=true`，即可看到启动时的各项决策，包括检测到了哪些功能、
哪些安全规则处于启用状态。日志输出到 stderr，不会干扰 stdout 上的 MCP 通信。

```bash
docker run -i --rm -e SAP_TRANSPORT=stdio \
  -e SAP_URL=https://host:44300 \
  -e SAP_USER=user -e SAP_PASSWORD=pass \
  -e SAP_VERBOSE=true \
  arc1 2>arc1-debug.log
```

### 工具没有出现在 AI 客户端中

1. 检查功能开关 —— 处于 `auto` 模式的功能可能因为未检测到对应的 SAP 组件而被关闭。
   可以用 `SAP_FEATURE_RAP=on` 之类的方式强制开启。
2. 检查 `SAP_DENY_ACTIONS` —— 拒绝规则会把匹配的操作从工具列表中隐藏，
   并在调用时再次阻止它们。
