# ARC-1 —— SAP ADT MCP 服务器

**面向企业级场景的 AI 客户端与 SAP 系统之间的代理。**

ARC-1 是一个 TypeScript MCP 服务器（以 npm 包和 Docker 镜像分发），实现了 [Model Context Protocol (MCP)](https://modelcontextprotocol.io/)，
并把 AI 工具调用转换为 [SAP ABAP Development Tools (ADT)](https://help.sap.com/docs/abap-cloud/abap-development-tools-user-guide/about-abap-development-tools) REST API 请求。它可与 Claude、GitHub Copilot、VS Code 以及任何兼容 MCP 的客户端一起工作。

!!! info "正在为你的组织评估 ARC-1？"

    [安全评审](security.md)涵盖数据流向、适用谁的权限，以及你的团队必须做出的决策。

!!! tip "紧跟 ARC-1 的进展"

    获取主要版本、升级与安全说明、实用指南，以及偶尔的问卷（你的反馈会影响后续方向）。[订阅 ARC-1 更新 →](newsletter.md)

## 为什么选择 ARC-1？

作为**管理员**，你可以通过正向启用的开关控制 AI 能做什么、不能做什么：

- 默认拒绝一切变更操作；写入、传输写入、git 写入、数据预览和自由 SQL 都需要管理员分别显式启用
- 包白名单把写入限制在 `$TMP`、`Z*` 或任意指定模式
- `SAP_DENY_ACTIONS` 可单独屏蔽某些动作（例如 `SAPWrite.delete`），供需要更精细控制的管理员使用
- 每次工具调用都会带用户身份被审计；按用户的 scope（通过 XSUAA 角色集合、OIDC JWT 或 API key 配置文件）可进一步收紧
- **分层限流**开箱即用——按 IP 分离的 OAuth 和 MCP HTTP 边缘桶、
  可选的按用户 MCP 配额，以及一个服务器全局的面向 SAP 的信号量，并遵守 `Retry-After`。
  见[限流指南](rate-limiting.md)。

## 快速上手

```bash
# Run directly with npx (no install needed)
npx arc-1@latest --url https://your-sap-host:44300 --user YOUR_USER --password YOUR_PASSWORD

# Or install globally
npm install -g arc-1
arc1 --url https://your-sap-host:44300 --user YOUR_USER --password YOUR_PASSWORD

# Or use Docker
docker run --rm -i -e SAP_URL=https://host:44300 -e SAP_USER=dev -e SAP_PASSWORD=secret \
  -e SAP_TRANSPORT=stdio ghcr.io/arc-mcp/arc-1
```

### BTP ABAP Environment

在本地 SAP BTP ABAP（Steampunk）开发中，请使用服务密钥而不是用户名/密码：

```bash
SAP_BTP_SERVICE_KEY_FILE=/path/to/service-key.json arc1
```

浏览器会打开用于登录（OAuth 2.0 Authorization Code 流程）。对于已部署的 BTP Cloud Foundry 服务器，请改用带 `OAuth2UserTokenExchange` 的 BTP Destination；它是无头的，并且保留按用户的 SAP 身份。两条路径都见 **[btp-abap-environment.md](btp-abap-environment.md)**。

## 连接你的客户端

### Claude Desktop

添加到 `~/Library/Application Support/Claude/claude_desktop_config.json`（macOS）或 `%APPDATA%\Claude\claude_desktop_config.json`（Windows）：

```json
{
  "mcpServers": {
    "sap": {
      "command": "npx",
      "args": ["-y", "arc-1@latest"],
      "env": {
        "SAP_URL": "https://your-sap-host:44300",
        "SAP_USER": "your-username",
        "SAP_PASSWORD": "your-password",
        "SAP_CLIENT": "100"
      }
    }
  }
}
```

**ARC-1 默认只读**——不写入、不自由 SQL、不表格预览、不传输变更。要改变这一点，请编辑启动 ARC-1 的同一个 `env` 块。例如，`SAP_ALLOW_DATA_PREVIEW=true SAP_ALLOW_FREE_SQL=true` 会让服务器保持只读，但启用 SQL 和指定表预览。下面的示例展示了一个宽访问变体（写入 + SQL + 传输 + 所有包）：

```json
{
  "mcpServers": {
    "sap": {
      "command": "npx",
      "args": ["-y", "arc-1@latest"],
      "env": {
        "SAP_URL": "https://your-sap-host:44300",
        "SAP_USER": "your-username",
        "SAP_PASSWORD": "your-password",
        "SAP_CLIENT": "100",
        "SAP_ALLOW_WRITES": "true", "SAP_ALLOW_DATA_PREVIEW": "true", "SAP_ALLOW_FREE_SQL": "true", "SAP_ALLOW_TRANSPORT_WRITES": "true",
        "SAP_ALLOWED_PACKAGES": "*"
      }
    }
  }
}
```

选择能完成你工作的最轻量组合。常见起点：

- **只读/只检索**：什么都不用加——默认已经是只读。
- **读取 + 数据预览 + SQL**：`SAP_ALLOW_DATA_PREVIEW=true`、`SAP_ALLOW_FREE_SQL=true`。
- **开发者（写入 $TMP/Z*）**：`SAP_ALLOW_WRITES=true`、`SAP_ALLOWED_PACKAGES='$TMP,Z*'`，可选 `SAP_ALLOW_TRANSPORT_WRITES=true` 以支持 CTS。

三层模型和完整的[能力要求](authorization.md#能力要求)见 [authorization.md](authorization.md)。

### Claude Code

把 `.mcp.json` 添加到你的项目根目录：

```json
{
  "mcpServers": {
    "sap": {
      "command": "npx",
      "args": ["-y", "arc-1@latest"],
      "env": {
        "SAP_URL": "https://your-sap-host:44300",
        "SAP_USER": "your-username",
        "SAP_PASSWORD": "your-password",
        "SAP_CLIENT": "100"
      }
    }
  }
}
```

### GitHub Copilot / VS Code

在本地 stdio 模式下，使用与上面相同的 `npx` 命令形式。VS Code 的工作区 `.vscode/mcp.json` 使用这种 `servers` 形式：

```json
{
  "servers": {
    "sap": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "arc-1@latest"],
      "env": {
        "SAP_URL": "https://your-sap-host:44300",
        "SAP_USER": "your-username",
        "SAP_PASSWORD": "your-password",
        "SAP_CLIENT": "100"
      }
    }
  }
}
```

在本地 HTTP Streamable 模式下，请生成一个 API key，启动服务器，并在客户端中配置
同一个 key。用于共享访问时，请按[部署](deployment.md)所述使用 HTTPS。

```bash
export ARC1_LOCAL_KEY="$(openssl rand -hex 32)"
export ARC1_API_KEYS="$ARC1_LOCAL_KEY:admin"
SAP_URL=https://host:44300 SAP_USER=dev SAP_PASSWORD=secret \
  npx arc-1@latest --transport http-streamable --http-addr 127.0.0.1:3000
```

添加到 VS Code / Copilot 的 MCP 配置：

```json
{
  "servers": {
    "sap": {
      "type": "http",
      "url": "http://127.0.0.1:3000/mcp",
      "headers": { "Authorization": "Bearer YOUR_GENERATED_API_KEY" }
    }
  }
}
```

在 VS Code / Copilot 的 HTTP 模式下，安全开关要放在 ARC-1 的启动命令上，而不是 MCP JSON 里。示例：`SAP_ALLOW_DATA_PREVIEW=true SAP_ALLOW_FREE_SQL=true npx arc-1@latest --transport http-streamable ...`

HTTP Streamable 也是 **Copilot Studio**（Microsoft Power Platform 集成）使用的传输方式。

### 其他 MCP 客户端

所有支持 stdio 的 MCP 客户端都能开箱即用——只需把命令指向 `npx arc-1`。

## 工具

ARC-1 通过 MCP 提供 12 个基于意图的工具，为 Copilot Studio 之类的 AI agent 而设计。

针对问题选择证据：需要精确行为或已知引用时用有针对性的 `SAPRead`。
对于业务目的、评审或测试设计，先用 `SAPContext(action="deps", type=..., name=...)`
获取可用的 KTD 和依赖契约，然后把文档化的需求与源码做对比。
没有文档化的需求，意图就无法验证。契约和元数据关系都不能证明运行时行为。
实验性的[实时关系](live-relations.md)在可用时会自动提供有界的仓库邻域；
不需要额外的数据库。

完整参考：**[tools.md](tools.md)**

## 测试与 CI

- **数千个单元测试**可在本地运行，无需访问 SAP（`npm test`）；确切的冻结树计数属于
  发布/PR 证据，而不属于这个长期存在的着陆页。
- **默认的集成 + E2E 通道**在内部 PR 上针对 A4H 2025 SAP 目标运行，并在 GitHub Actions 中手动触发
- **手动慢速 SAP 配置**覆盖广泛的 where-used、RAP 全栈和递归 CTS 传输检查（`test:integration:slow`、`test:e2e:slow`、GitHub **SAP Slow Tests** 工作流）
- **BTP 测试**仅在本地运行（`npm run test:integration:btp`、`npm run test:integration:btp:smoke`）
- **可靠性遥测 + 覆盖率**作为信息性 CI 信号收集

## 管理员控制（安全）

默认安全——只读、无 SQL、无数据预览、无传输写入、无 Git 写入。写入被限制在 `$TMP`。

每项能力都是一个独立的正向启用开关：

- **什么都不加**：读取 / 检索 / 导航 / lint / 诊断开箱即用。
- `SAP_ALLOW_DATA_PREVIEW=true` + `SAP_ALLOW_FREE_SQL=true`：启用指定表预览和自由 SQL。
- `SAP_ALLOW_WRITES=true` + `SAP_ALLOWED_PACKAGES='$TMP,Z*'`：启用对 `$TMP` 和 `Z*` 包的对象写入。
- 加入 `SAP_ALLOW_TRANSPORT_WRITES=true` 以支持 CTS 传输变更。加入
  `SAP_ALLOW_GIT_WRITES=true` 以启用受控的 abapGit 变更和 SAP 侧的 Git 出站；gCTS 读取
  可用，但每一次 gCTS 变更在 HTTP 之前都仍处于隔离状态。有些被接受的 abapGit 动作
  在不存在权威后置条件时会返回错误/不完整——重试前请先检查状态。

三层模型（服务器开关 + 用户 scope + SAP 授权）在 [authorization.md](authorization.md) 中有描述。完整的开关参考见：[configuration-reference.md](configuration-reference.md)。

## SAP API 策略与数据访问

对于像 ARC-1 这样的自定义 MCP 服务器，请以 SAP 的
[第三方 MCP 访问参考架构](https://architecture.learning.sap.com/docs/ref-arch/137800)
作为主要的设计与管控基线。SAP 的 FAQ 允许在一定条件下使用自定义 MCP 服务器；
并不强制要求 Integration Suite。我们首选的共享部署是带严格主体
传播的 BTP。**[SAP API 策略与架构对齐](sap-api-policy-and-architecture.md)**说明了
这条路径、仍存在的管控缺口，以及 ARC-1 直连 ADT 客户端所需的具体 FAQ Q33 澄清。
架构对齐和仅托管在 BTP 上并不等于完全合规。

ARC-1 的默认值有意保持保守：不写入、不指定表预览、不自由 SQL、不传输变更、不 Git 变更。两项能力尤其敏感，默认**关闭**，需要显式通过环境变量启用：

| 能力 | 启用用的环境变量 | 默认值 | 为什么设门槛 |
| ---------- | ----------------- | ------- | --------------- |
| 表预览、[已保存的 SAPscript 文本](tools.md#stored-sapscript-long-texts)和 [SLG1 消息](tools.md#已保存的应用日志actionapplication_log) | `SAP_ALLOW_DATA_PREVIEW=true` | `false`（关闭） | 读取应用数据；已认证调用方还需要 `data` scope。 |
| 自由 ABAP SQL（`SAPQuery(action=sql)`） | `SAP_ALLOW_FREE_SQL=true` | `false`（关闭） | 执行即席 ABAP SQL；已认证调用方还需要 `sql` scope。 |

FAQ Q33 把业务数据读取和后端 SQL 归到 ADT 预期开发工具范围之外。
除非具体用途在适用协议下有据可查的许可或 SAP 授权，否则请保持这些开关关闭。
技术上的启用和内部审批并不能提供这样的许可。

## 文档

| 文档 | 说明 |
|-----|-------------|
| [quickstart.md](quickstart.md) | **从这里开始**——npx + Claude Desktop 配置 |
| [release-notes.md](release-notes.md) | 已发布的变更和升级说明 |
| [roadmap.md](roadmap.md) | 待考虑的想法和未来可能性 |
| [local-development.md](local-development.md) | 完整的本地开发——npx/npm/Docker/git、`.env`、SSO cookie 提取器、MCP 客户端配置 |
| [deployment.md](deployment.md) | 多用户部署——虚拟机上的 Docker、BTP Cloud Foundry、BTP ABAP |
| [configuration-reference.md](configuration-reference.md) | 每个开关和环境变量，一张表搞定 |
| [updating.md](updating.md) | 更新流程（npx / Docker / BTP / git） |
| [enterprise-auth.md](enterprise-auth.md) | 认证内部机制——Layer A / Layer B、共存矩阵 |
| [authorization.md](authorization.md) | Scopes、角色、安全配置文件 |
| [tools.md](tools.md) | 完整工具参考（12 个基于意图的工具） |
| [mcp-usage.md](mcp-usage.md) | AI agent 使用指南与工作流模式 |
| [architecture.md](architecture.md) | 含 Mermaid 图的系统架构 |
| [caching.md](caching.md) | 请求驱动的对象缓存——通过 `ETag`/`If-None-Match` 做服务端校验、活跃/非活跃源码视图、依赖解析复用，以及实时反向依赖查询 |
| [security.md](security.md) | 安全评审问题与可复制的决策记录 |
| [security-guide.md](security-guide.md) | 生产环境的安全加固清单 |
| [cli-guide.md](cli-guide.md) | CLI 命令与配置 |
| [docker.md](docker.md) | 完整的 Docker 参考 |
| [btp-abap-environment.md](btp-abap-environment.md) | BTP ABAP Environment——本地服务密钥 OAuth 和已部署的按用户 destination 配置 |
| [btp-cloud-foundry-deployment.md](btp-cloud-foundry-deployment.md) | BTP Cloud Foundry MTA 部署的规范说明和只读验收操作手册 |
| [btp-overview.md](btp-overview.md) | 在 SAP BTP 拓扑选择和正确的配置/文档顺序上从这里开始 |
| [btp-administration.md](btp-administration.md) | BTP 配置归属、角色、密钥、生命周期、扩缩容、回滚和交接 |
| [multi-target-setup.md](multi-target-setup.md) | 构建、部署、配置并验证实验性的只读多系统模式 |
| [multi-target-administration.md](multi-target-administration.md) | 多目标诊断、注册表生命周期、容量和安全运维 |
| [operations.md](operations.md) | 面向 BTP、Docker、更新、日志、限制、缓存、认证测试和事件处理的运维任务地图 |
| [sap-trial-setup.md](sap-trial-setup.md) | SAP BTP 试用版配置 |
| [blog-series.md](blog-series.md) | 长篇博客系列——面向 ABAP 开发的 AI、ARC-1 设计、BTP / Copilot Studio / Joule 实操 |

## 许可

MIT —— [GitHub 仓库](https://github.com/arc-mcp/arc-1)
