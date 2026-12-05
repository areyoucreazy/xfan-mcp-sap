# 配置优先级

ARC-1 如何在 CLI 参数、环境变量、`.env` 文件和默认值之间解析配置值 —— 以及通过 `npx`、本地克隆、Docker 或 BTP Cloud Foundry 运行时会有什么变化。

本页刻意保持简短。关于每个环境变量的完整作用，请见 [configuration-reference.md](configuration-reference.md)。

---

## 通用规则

对每个配置字段，ARC-1 按以下顺序查看四个来源，并使用第一个已设置的值：

```
CLI flag   >   process.env   >   .env file (in CWD)   >   built-in default
```

- **CLI flag** —— 如 `--allow-writes`、`--port`。优先级最高，永远胜出。
- **`process.env`** —— ARC-1 启动时运行进程中已有的任何环境变量。这包括 shell 导出、`docker run -e`、Cloud Foundry 环境，以及 `mcp.json` 的 `env` 块（因为 MCP 客户端会以该块作为环境来启动 ARC-1 子进程）。
- **`.env` 文件** —— 启动时由 [dotenv](https://github.com/motdotla/dotenv) 从 `process.cwd()` 加载（[src/index.ts:16](https://github.com/arc-mcp/arc-1/blob/main/src/index.ts#L16)）。**Dotenv 绝不覆盖 `process.env` 中已经设置的值** —— 它只补齐缺失的键。
- **内置默认值** —— 定义在 [src/server/config.ts](https://github.com/arc-mcp/arc-1/blob/main/src/server/config.ts) 中。

最后这一点是最多人忽略的：如果 `SAP_URL` 在你的 shell 里设置了，`.env` 里也有，那么 shell 的值胜出。把某个值放进 `.env` 并不「覆盖」任何东西 —— 它只是兜底。

---

## 各种部署模式下的差异

上面的规则是通用的。各模式之间不同的是 **`process.env` 从哪里来**，以及 **CWD 下是否真的存在 `.env`**。

| 模式 | `process.env` 来源 | CWD 下有 `.env` 吗？ | 实际生效者 |
|---|---|---|---|
| 在 shell 中执行 `npx arc-1` | shell 导出 | 有，如果启动目录中存在（而非包缓存中） | shell 导出 > CWD `.env` > 默认值 |
| 由 MCP 客户端启动的 `npx arc-1`（stdio） | 客户端子进程环境（来自 mcp.json / claude_desktop_config.json 的 `env` 块） | 若子进程 CWD 中存在则有 | mcp.json 的 `env` > CWD `.env` > 默认值 |
| 在本地克隆中执行 `npm run dev` / `npm start` | shell 导出 | 有，即仓库自带的 `.env` | shell 导出 > 仓库 `.env` > 默认值 |
| 由 MCP 客户端启动的 `node dist/index.js`（stdio） | 来自 mcp.json 的客户端子进程环境 | 若子进程 CWD 中存在则有（检查你的客户端启动目录） | mcp.json 的 `env` > `cwd` 下的 .env（若已设置） > 默认值 |
| 远程 HTTP —— 客户端通过 `"url"` 连接 | **服务器**启动时的环境（你启动服务器时设置的环境） | 服务器的 CWD | 服务器端环境 > 服务器的 `.env` > 默认值。**客户端侧的 mcp.json `env` 不起任何作用。** |
| `docker run -e KEY=VAL ...` | `-e` 参数 + `--env-file` | 镜像中没有；只有你绑定挂载时才有 | `-e` / `--env-file` > 默认值 |
| BTP Cloud Foundry（`cf push` / `cf deploy`） | `manifest.yml` / `mta.yaml` 的 `properties:` + `cf set-env` + 通过 `VCAP_SERVICES` 绑定的服务 | droplet 中没有；不随部署发布 | manifest/cf-set-env/VCAP > 默认值 |

### 最让人意外的那个：HTTP 模式

当 MCP 客户端通过 HTTP 连接到远程 ARC-1 实例时 —— 即客户端配置为

```json
{ "servers": { "sap": { "url": "https://arc1.example.com/mcp" } } }
```

—— **mcp.json 中的 `env` 块不会发送到服务器**。服务器启动时已经带着当时设置好的环境在运行（`docker run -e ...`、`cf set-env ...` 或你的 shell）。从客户端传过去的只有 URL 以及任何认证头（API key / OAuth token）。

如果你需要修改远程 ARC-1 上的某个配置值，请在服务器所在的位置修改并重启，而不是改 mcp.json。

---

## 如何排查「我到底用的是哪个值？」

ARC-1 启动时会记录一份有效配置摘要。最有用的几行是：

```
auth: MCP=[…] SAP=… (shared|per-user)
effective safety: writes=… data=… sql=… packages=[…] transports=… git=…
```

每个值在内部都会记录其来源（flag / env / .env / default）；`arc1 config show` CLI 命令（在与你的服务器相同的参数 / 环境下运行时）会打印每个字段解析出的值及其来源。当运行时行为与你以为 `.env` 里写的不一致时，就用它。

对于 BTP CF 部署，`cf env <app>` 会显示容器视角的最终环境（manifest 中的值、`cf set-env` 的值，以及绑定服务注入的 `VCAP_*`）。

---

## 常见坑

- **`.env` 没被读取。** Dotenv 从 `process.cwd()` 加载。如果你执行 `cd /tmp && arc1 …`，项目根目录下的 `.env` 会被忽略。要么 `cd` 进项目目录，要么使用绝对路径的环境变量。
- **Shell 导出遮蔽 `.env`。** 在 `~/.zshrc` 里 `export SAP_URL=…` 会悄无声息地胜过 `.env` 文件。请取消设置或修改该 shell 变量（或用 CLI 参数做一次性覆盖）；仅编辑 `.env` 无法覆盖已导出的值。
- **给 glob 模式加引号。** 作为命令行参数传入的未加引号模式可能被 shell 展开。请使用单引号：`SAP_ALLOWED_PACKAGES='*'` 或 `-e SAP_ALLOWED_PACKAGES='Z*,$TMP'`。在 `.env` 文件中则不需要额外引号。
- **在远程服务器上改 mcp.json。** 如上所述，`env` 块只在客户端*派生*（spawn）服务器时生效。对于基于 `url` 的远程连接，请在服务器侧修改配置。
- **容器里的 `.env` 文件。** `docker run` 不会读取宿主机的 `.env`。请使用 `--env-file path/to/.env` 或 `-e` 参数。
- **`ARC1_LOG_HTTP_DEBUG=1` 不起作用。** 大多数布尔环境变量接受 `"true"` 或 `"1"`，但这一个只接受 `"true"`（已知的不一致 —— 参见 [configuration-reference.md → 日志与可观测性](configuration-reference.md#日志与可观测性)中的说明）。

---

## BTP 上的限制列表：`.mtaext` 是持久状态，`cf set-env` 不是

`SAP_BLOCKED_DATA_SOURCES` 值得单独说明，因为弄错它会悄无声息地关闭一项安全控制。

ARC-1 把客户的 `.mtaext` 扩展描述符视为某个 landscape 的**持久目标状态**。
每一次 `cf deploy` 都会把应用环境向描述符链的方向调谐。直接执行
`cf set-env <app> SAP_BLOCKED_DATA_SOURCES ...` 会在重启应用后生效，且是**临时的**：
下一次 MTA 部署会把该属性调谐回描述符所声明的值。

| 你想要 | 这样做 |
|---|---|
| 在 BTP 上持久启用该黑名单 | 在 landscape 的 `.mtaext` 中设置该值 |
| 一个临时的应急刹车 | `cf set-env`，重启应用，然后把该值固化进 `.mtaext` |
| 禁用它 | 写入明确的空值 `SAP_BLOCKED_DATA_SOURCES: ""` |

基础的 `Dockerfile`、`mta.yaml`、`manifest.yml` 和 `manifest-btp-abap.yml` 都刻意发布了
`SAP_BLOCKED_DATA_SOURCES=""`。正是这一点让「单字段回滚」变得可靠：MTA 扩展
可以新增或覆盖属性，但永远不能移除属性，所以删掉某一行**不会**取消
已部署的值。如果基础文件省略了这个键，之前部署的非空值可能会
在一次本想清空它的部署中存活下来。

每次部署后请用 `arc1 config show` 或启动时的策略日志核验生效值 —— 该
日志会报告策略是否启用、包含多少条记录，以及一个可用于跨环境比对的指纹。

## 相关文档

- [配置参考](configuration-reference.md) —— 按用途分组的全部环境变量及其影响。
- [本地开发](local-development.md) —— `.env`、`npm run dev:http`、本地克隆的 MCP 客户端配置。
- [Docker 指南](docker.md) —— `-e`、`--env-file` 和 CA 证书挂载。
- [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md) —— `mta.yaml` 属性、`cf set-env`、`VCAP_SERVICES`。
