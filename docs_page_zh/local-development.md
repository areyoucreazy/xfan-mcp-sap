# 本地开发

在本地对着你自己的 SAP 运行 ARC-1 所需的一切 —— 一名开发者，一台笔记本电脑。

已经做过[快速上手](quickstart.md)了吗？本页是完整工具箱：所有安装方式、`.env` 模式、MCP 客户端配置、
安全配置档，以及面向仅支持 SSO 的本地部署系统的 cookie 提取器。

多用户 / 生产环境部署请见 [deployment.md](deployment.md)。

---

## 安装方式

选择你想安装和更新 ARC-1 的方式。可执行程序有一些限制，见下文。

### npx（零安装）

```bash
npx arc-1@latest --url https://your-sap-host:44300 \
                 --user YOUR_USER --password YOUR_PASS \
                 --client 100
```

npx 会在首次运行时下载并缓存。`@latest` 跟随 npm 的 latest 标签，该标签可能跨越次版本或主版本更新。适合试用。

Windows 上启动慢？试试[单文件可执行程序](#windows-安装与更新)。Claude Code 用户还可以[放宽启动时间](#claude-code-启动超时)。

### npm install -g（启动更快）

```bash
npm install -g arc-1
arc1 --url https://your-sap-host:44300 --user YOUR_USER --password YOUR_PASS --client 100
```

比 npx 快约 1s 启动。用 `npm install -g arc-1@latest` 更新。

### Docker（本地）

```bash
export ARC1_LOCAL_KEY=$(openssl rand -hex 32)
docker run -d --name arc1 -p 127.0.0.1:8080:8080 \
  -e ARC1_API_KEYS="$ARC1_LOCAL_KEY:admin" \
  -e SAP_URL=https://your-sap-host:44300 \
  -e SAP_USER=YOUR_USER \
  -e SAP_PASSWORD=YOUR_PASS \
  -e SAP_CLIENT=100 \
  ghcr.io/arc-mcp/arc-1:latest
```

默认在 `:8080` 上使用 HTTP Streamable。让 MCP 客户端连接 `http://localhost:8080/mcp`，并带上 `Authorization: Bearer <ARC1_LOCAL_KEY value>`。完整 Docker 参考 → [docker.md](docker.md)。

若要在 Docker 内使用 stdio 模式（Claude Desktop 会把 `docker run` 包进 MCP 配置），加上 `-e SAP_TRANSPORT=stdio`，并用 `docker run -i --rm` 代替 `-d`。

### 单文件可执行程序（无需 Node.js，无需 `node_modules`）

从 1.7.0 开始，每个 [GitHub Release](https://github.com/arc-mcp/arc-1/releases) 都为每个平台提供一个可执行程序，外加 `SHA256SUMS.txt`：

| 平台 | 文件 |
|---|---|
| Windows x64 | `arc-1-<version>-windows-x64.exe` |
| Linux x64 / arm64 | `arc-1-<version>-linux-x64`、`arc-1-<version>-linux-arm64` |
| macOS Apple Silicon / Intel | `arc-1-<version>-macos-arm64`、`arc-1-<version>-macos-x64` |

在 Linux 或 macOS 上，把下面的文件名换成你下载的那个，然后赋予其可执行权限并在该目录下运行：

```bash
chmod +x arc-1-1.7.0-linux-x64
./arc-1-1.7.0-linux-x64 --url https://your-sap-host:44300 --user YOUR_USER --password YOUR_PASS --client 100
```

npm 包会安装数千个文件，防病毒扫描器在首次启动时逐个检查；而可执行程序只是一个文件（[#957](https://github.com/arc-mcp/arc-1/issues/957)）。它用构建时的 Node.js 运行时执行同一份代码（一个 [Node SEA](https://nodejs.org/api/single-executable-applications.html)），因此除以下差异外行为与 npm 包一致：

- **SQLite 缓存** —— 原生的 `better-sqlite3` 插件无法嵌入，所以 `ARC1_CACHE=sqlite` 使用 Node 内置的 `node:sqlite`（会在 stderr 打印 `ExperimentalWarning`；stdout 不受影响）。缓存文件使用相同的 schema。
- **不可用** —— 只读的本地 UI（`public/ui`）没有嵌入，`ARC1_PLUGINS` 扩展在可执行程序中也未经验证。这些请用 npm 或 Docker。
- **首次启动仍可能很慢** —— Windows Defender 及类似工具会扫描每个新的可执行程序（约 100 MB）；启动时间取决于你的机器和安全策略。这些二进制文件没有发行者签名；请用 `SHA256SUMS.txt` 校验下载内容。公司的安全策略可能会拦截 Windows 可执行程序。macOS 可执行程序是 ad-hoc 签名的；如果 Gatekeeper 拦截了下载，运行 `xattr -d com.apple.quarantine <file>`。
- **更新** —— 下载并校验新文件；没有内置自动更新。见下面的 [Windows 步骤](#windows-安装与更新)。

也可以自己构建：`npm run build && npm run build:sea`（仅当前平台；产物在 `dist-sea/`），然后用 `npm run test:sea-smoke -- dist-sea/<file>` 检查。

自行构建需要 Node **22.23.4+**、**24.22.1+** 或 **26.12.1+**（对应这些主版本线）。
CI 使用最新的 Node 22 补丁版。构建和冒烟检查会拒绝更旧的运行时；冒烟日志会
报告可执行程序内部的 Node 版本。在你的电脑上更新 Node 并不会更新
已下载的可执行程序：要更新其内置运行时，请替换该可执行程序。

#### Windows 安装与更新

1. **下载** Windows x64 的 `.exe` 和 `SHA256SUMS.txt`，两者必须来自**同一个[官方发行版](https://github.com/arc-mcp/arc-1/releases)**。
2. **校验** —— 在你的下载目录中用 PowerShell 执行。把 `1.7.0` 换成你下载的版本：

    ```powershell
    (Get-FileHash .\arc-1-1.7.0-windows-x64.exe -Algorithm SHA256).Hash
    Select-String -Path .\SHA256SUMS.txt -SimpleMatch 'arc-1-1.7.0-windows-x64.exe'
    ```

    两个哈希值必须一致，忽略大小写。如果不一致，不要运行该文件。校验和只能发现下载损坏，它不是发行者签名。

3. **配置** 你的 MCP 客户端。把校验通过的文件移动并重命名为一个稳定路径，例如 `C:\Tools\arc-1\arc-1.exe`（先创建该目录）。在已有的服务器条目中，把 `npx` 命令替换掉，并去掉它的 `-y` 和 `arc-1@…` 参数：

    ```json
    {
      "command": "C:\\Tools\\arc-1\\arc-1.exe",
      "args": []
    }
    ```

    这个片段假设 SAP 设置写在 `env` 中：保留原有的那个块。如果你使用 `--url` 之类的 ARC-1 开关，把它们保留在 `args` 里。然后重启客户端。如果是首次安装，请使用下面的 [MCP 客户端配置](#mcp-客户端配置)，配合这条命令。

4. **更新** —— 先下载并校验下一个版本。停止**所有使用该文件的客户端和 ARC-1 进程**，把旧的可执行程序留作备份，在同一路径下替换它，然后重启。如果替换失败，继续使用旧文件，等它不再运行后再重试。

**需要自动更新？** 在 MCP 启动之外做这件事，避免下载拖慢连接。每次下载后都要校验，单独暂存，等程序停止后再替换可执行程序。多个客户端共用该文件时请串行更新；失败时保留正在使用的副本。

### git clone（贡献代码或从源码运行）

每次贡献之前，先查看 [idea roadmap](roadmap.md)，在开始前以及提交或更新 PR 前都要看。
记录有用的待办工作，收窄部分完成的想法，并在同一个 PR 中从概览和详情中
移除已完成的条目。在 PR 描述中写明受影响的 ID 或「无路线图影响」。
修复、文档、重构和研究同样适用。

涉及 SAP 或运行时的变更，应尽可能在真实的、已获授权的 SAP 测试系统上
通过 ARC-1 进行测试。请使用 [PR 模板](https://github.com/arc-mcp/arc-1/blob/main/.github/pull_request_template.md)
记录测试过的构建版本、SAP 版本、部署/认证路径、观察到的结果以及
未覆盖的场景。如果你没有访问权限，请说明原因以及仍需验证的内容；这并不
妨碍你贡献。仅改文档的变更可以把实机测试标为 N/A。

贡献者工具链（`lint-staged`）请使用 Node.js 22（22.22.1 或更高）或 24；已发布包的
运行时最低要求仍是 Node.js 22.19。

```bash
git clone https://github.com/arc-mcp/arc-1.git
cd arc-1
npm ci
cp .env.example .env       # then edit for your SAP system

# Pick one:
npm run dev                # stdio from source; restart after edits
npm run dev:http           # builds + runs HTTP streamable on 0.0.0.0:8080
npm run build && npm start # production-style: compile to dist/, run from there
```

**`npm ci` 报找不到 Python 或 Visual Studio。** 从 lockfile 安装时，
一个 [npm bug](https://github.com/npm/cli/issues/9837) 可能会对
`better-sqlite3` 13 运行 `node-gyp rebuild`，尽管它带有预编译的二进制文件。
这常见于没有构建工具链的 Windows 机器。
针对这个具体的失败，只在这一次安装中跳过安装脚本：

```powershell
npm ci --ignore-scripts
npm run build
node -e "const Database = require('better-sqlite3'); const db = new Database(':memory:'); console.log(db.prepare('SELECT 1 AS ok').get()); db.close()"
```

SQLite 检查应打印 `{ ok: 1 }`。如果失败，说明这个变通方案还不够；
请先解决原生模块的错误再继续。`--ignore-scripts` 会跳过**所有**安装
脚本，包括 Git hook 设置：提交前请先运行 `npm run prepare`。把这个标志
保留在受影响的安装命令上，不要全局设置。Windows 环境与结果的报告见
[#1038](https://github.com/arc-mcp/arc-1/issues/1038)。

| 脚本 | 作用 | 何时使用 |
|---|---|---|
| `npm run dev` | `tsx src/index.ts` —— 以 stdio 方式从源码运行。无需构建步骤；不监听文件，也不会自动重启。 | 迭代 stdio 模式的代码；配合 `node` 调试器使用。 |
| `npm run dev:http` | `npm run build && tsx src/index.ts --transport http-streamable` | 迭代 HTTP 模式的代码；测试 OAuth/XSUAA 流程；让远程 MCP 客户端指向你的笔记本电脑。 |
| `npm run build` | `tsc` 并把 AFF schema 复制到 `dist/`。 | 生成你随 Docker 分发、或以 `node dist/index.js` 调用的 `dist/index.js`。 |
| `npm start` | `node dist/index.js`（假定你先运行了 `npm run build`）。 | 等同于生产环境的本地运行；当你想测试与 CI 发布相同的产物时很有用。 |

这四个脚本都从仓库根目录（也就是它们的 CWD）读取 `.env`。CLI 参数和 shell 环境变量优先于 `.env` —— 见下面的[配置值从哪里来？](#配置值从哪里来)。

### 只读的本地 UI

对于 Claude Desktop、Claude Code、Cursor 或任何 stdio 客户端，加上 `ARC1_UI=local`（或传入 `--ui`），即可在 MCP 子进程旁边启动一个回环浏览器控制台：

```bash
npx arc-1@latest --ui --ui-open true \
  --url https://your-sap-host:44300 \
  --user YOUR_USER --password YOUR_PASS \
  --client 100
```

该辅助进程默认绑定 `127.0.0.1:8711`，并提供 `http://127.0.0.1:8711/ui/`。它是只读的：脱敏后的配置、安全/认证状态、功能状态、缓存元数据以及最近的脱敏审计事件。它绝不会暴露缓存的 ABAP 源码正文或变更控件。

---

## 使用 `.env` 文件

把 `.env.example` 复制为 `.env`，取消注释你需要的内容。优先级是 CLI > 环境变量 > `.env` > 默认值。

基本认证所需的最简 `.env`：

```bash
SAP_URL=https://your-sap-host:44300
SAP_USER=YOUR_USER
SAP_PASSWORD=YOUR_PASS
SAP_CLIENT=100
SAP_LANGUAGE=EN
```

**`npm run dev`、`npm start` 和 `arc1` CLI 会自动加载 `.env` 文件。** 如果 `npx` 的启动目录中存在 `.env`，它也会读取。Docker 需要显式的 `--env-file`/`-e` 设置，或者挂载一个文件。

包含所有选项的完整分组模板：见 [`.env.example`](https://github.com/arc-mcp/arc-1/blob/main/.env.example)。该文件按 Layer B（ARC-1 → SAP）和 Layer A（MCP 客户端 → ARC-1）分组，并内联记录了快速失败的规则。

### 配置值从哪里来？

ARC-1 按以下顺序从四个来源解析每个配置字段：**CLI 参数 > `process.env` > `.env` 文件（位于 CWD） > 内置默认值**。`.env` 文件由 dotenv 从运行进程的 CWD 加载，**绝不会覆盖 `process.env` 中已有的值** —— 它只补齐缺失的键。

`process.env` 里有什么，取决于你是如何启动 ARC-1 的：

- **在 shell 中执行 `npm run dev` / `npm start`** —— 你的 shell 导出的变量 + 仓库的 `.env`。shell 优先于 `.env`。
- **从 MCP 客户端执行 `npx arc-1`（stdio）** —— 你 `mcp.json` / `claude_desktop_config.json` 中的 `env` 块会成为子进程的环境。dotenv 还会检查子进程的工作目录；不要假设你的客户端会选哪个目录。
- **远程 HTTP —— MCP 客户端通过 `"url"` 连接** —— 只有服务器启动时的环境起作用。在 mcp.json 中把 `env:` 写在 `url:` 旁边**没有任何作用**。
- **Docker / BTP CF** —— `-e` 参数、`--env-file`、`cf set-env`、manifest 属性以及 `VCAP_SERVICES`。容器内没有 `.env`。

完整的分模式表格加调试提示：[Configuration Precedence](configuration-precedence.md)。

---

## MCP 客户端配置

所有使用 stdio 的 MCP 客户端工作方式都一样 —— 它们把 `npx arc-1` 作为子进程启动，并通过 stdin/stdout 传输 JSON-RPC。`env` 块是放凭据和安全开关的地方，例如 `SAP_ALLOW_WRITES`、`SAP_ALLOW_FREE_SQL` 和 `SAP_ALLOWED_PACKAGES`。

### Claude Desktop

`~/Library/Application Support/Claude/claude_desktop_config.json`（macOS）或 `%APPDATA%\Claude\claude_desktop_config.json`（Windows）。

```json
{
  "mcpServers": {
    "sap": {
      "command": "npx",
      "args": ["-y", "arc-1@latest"],
      "env": {
        "SAP_URL": "https://your-sap-host:44300",
        "SAP_USER": "YOUR_USER",
        "SAP_PASSWORD": "YOUR_PASS",
        "SAP_CLIENT": "100"
      }
    }
  }
}
```

如果想保持相同的本地配置，同时允许 SQL 和具名表预览但仍保持只读，在同一个 `env` 块中加入 `"SAP_ALLOW_DATA_PREVIEW": "true", "SAP_ALLOW_FREE_SQL": "true"`。

### Claude Code

项目级：在仓库根目录创建 `.mcp.json`，结构与上面相同。用户级：`~/.claude.json`，带一个 `mcpServers` 块。

#### Claude Code 启动超时

对于启动较慢的 Windows 环境，优先使用[可执行程序](#windows-安装与更新)，或提前用 npm 安装。npm/npx 包本身没有变化；新的 `@latest` 版本首次启动时可能需要再次下载/安装。

如果 Claude Code 启动时仍然超时，请在**启动 Claude Code 之前**在 PowerShell 中运行下面的命令，最多允许三分钟：

```powershell
$env:MCP_TIMEOUT = "180000"
claude
```

这只对该终端会话中的 Claude Code 生效。请把它放进 Claude Code 的环境变量，而不是 ARC-1 的 `.env` 或 MCP 服务器的 `env` 块。它改变的是启动截止时间，不是工具调用超时，也不是启动速度。Claude Code 目前文档中记录的默认值是 30 秒；参见它的[环境变量参考](https://code.claude.com/docs/en/env-vars)。

### Cursor

Cursor Settings → MCP —— 与 Claude Desktop 相同的 JSON 结构。

### VS Code / GitHub Copilot

在 `.vscode/mcp.json` 中使用本地 stdio 模式时，用 `servers`（Claude Desktop 用 `mcpServers`）：

```json
{
  "servers": {
    "sap": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "arc-1@latest"],
      "env": {
        "SAP_URL": "https://your-sap-host:44300",
        "SAP_USER": "YOUR_USER",
        "SAP_PASSWORD": "YOUR_PASS",
        "SAP_CLIENT": "100"
      }
    }
  }
}
```

对于长期运行的本地服务器，先按 Docker 示例中的方式生成 `ARC1_LOCAL_KEY`，然后把 ARC-1 作为 HTTP Streamable 服务器运行：

```bash
npx arc-1@latest --url https://host:44300 --user dev --password secret \
                 --client 100 --api-keys "$ARC1_LOCAL_KEY:admin" \
                 --transport http-streamable --http-addr 127.0.0.1:3000
```

然后在 VS Code 的 MCP 设置中：

```json
{
  "servers": {
    "sap": { "type": "http", "url": "http://localhost:3000/mcp", "headers": { "Authorization": "Bearer <ARC1_LOCAL_KEY value>" } }
  }
}
```

如果你想在 VS Code / Copilot 中获得只读的 SQL 访问，请修改启动 ARC-1 的命令，而不是 MCP 的 JSON。这段 JSON 只告诉 VS Code 已在运行的服务器在哪里：

```bash
SAP_ALLOW_DATA_PREVIEW=true SAP_ALLOW_FREE_SQL=true \
npx arc-1@latest --url https://host:44300 --user dev --password secret \
                 --client 100 --api-keys "$ARC1_LOCAL_KEY:admin" \
                 --transport http-streamable --http-addr 127.0.0.1:3000
```

> 本地回环请绑定 `127.0.0.1` 而不是 `0.0.0.0` —— 这样网络中的其他机器就无法访问你的实例。即使在回环地址上，HTTP 认证也是必需的；配置请见 [api-key-setup.md](api-key-setup.md)。

### Gemini CLI / Goose / OpenCode / 其他 stdio 客户端

模式相同：用同样的 `env` 块启动 `npx -y arc-1@latest`。使用各自客户端的配置语法即可；子进程命令是一样的。

### 让 MCP 客户端指向本地构建的实例

当你在迭代 ARC-1 本身（或只是想跳过 npx 下载）时，把客户端指向你的本地克隆即可。

**对已编译的 `dist/` 使用 Stdio** —— 最接近已发布包的做法。请先运行 `npm run build`。

```json
{
  "mcpServers": {
    "sap-local": {
      "command": "node",
      "args": ["/absolute/path/to/arc-1/dist/index.js"],
      "env": {
        "SAP_URL": "https://your-sap-host:44300",
        "SAP_USER": "dev",
        "SAP_PASSWORD": "secret",
        "SAP_CLIENT": "100"
      }
    }
  }
}
```

dotenv 从子进程的 CWD 读取 `.env`，而它可能与包含 `dist/index.js` 的目录不同。请通过 `env` 传入设置，或者在客户端支持时设置工作目录。

**对 `tsx` 使用 Stdio（无需构建步骤）** —— 迭代源码时很方便。

```json
{
  "mcpServers": {
    "sap-local": {
      "command": "npx",
      "args": ["tsx", "/absolute/path/to/arc-1/src/index.ts"],
      "env": { "SAP_URL": "…", "SAP_USER": "…", "SAP_PASSWORD": "…", "SAP_CLIENT": "100" }
    }
  }
}
```

**对长期运行的 `npm run dev:http` 使用 HTTP** —— 适合测试 OAuth/XSUAA，或让多个客户端共用一个实例。在终端中启动服务器：

```bash
cd /path/to/arc-1
ARC1_API_KEYS="$ARC1_LOCAL_KEY:admin" npm run dev:http -- --http-addr 127.0.0.1:3000  # reads .env from repo root
```

然后把任意 MCP 客户端指向该 URL：

```json
{
  "servers": {
    "sap-local": { "type": "http", "url": "http://localhost:3000/mcp", "headers": { "Authorization": "Bearer <ARC1_LOCAL_KEY value>" } }
  }
}
```

> 本地 HTTP 回环请绑定 `127.0.0.1`（而不是 `0.0.0.0`），这样网络中的其他机器就无法访问该实例。即使在回环地址上，HTTP 认证也是必需的；参见 [api-key-setup.md](api-key-setup.md)。

在 HTTP 模式下，mcp.json 中的 `env` 块**没有任何作用** —— 服务器启动 `npm run dev:http` 时已经有自己的环境了。改配置的方法是编辑 `.env`（或在 shell 中导出）并重启服务器。完整的分模式说明：[Configuration Precedence](configuration-precedence.md)。

---

## 安全开关

ARC-1 出厂即为只读。本地开发时，只通过正向选择启用的开关打开你需要的功能。

### 默认被阻止的操作

| 能力 | 默认值 | 选择启用的开关 |
|----------------------------|---------|---------------------------------------|
| 对象写入 | 关闭 | `SAP_ALLOW_WRITES=true` |
| 具名表预览 | 关闭 | `SAP_ALLOW_DATA_PREVIEW=true` |
| 自由 SQL | 关闭 | `SAP_ALLOW_FREE_SQL=true` |
| 传输变更 | 关闭 | `SAP_ALLOW_TRANSPORT_WRITES=true`（还需要 `SAP_ALLOW_WRITES=true`） |
| Git 变更 | 关闭 | `SAP_ALLOW_GIT_WRITES=true`（还需要 `SAP_ALLOW_WRITES=true`） |
| 对任意包的写入 | 仅 `$TMP` | `SAP_ALLOWED_PACKAGES='$TMP,Z*'`（用 `*` 表示任意） |

传输读取（list / get / check / history）和 Git 读取（list_repos / whoami / branches / ...）无需任何选择启用的开关即可使用 —— 只有变更操作会被拦截。
Git 的选择启用目前会开启受控的 abapGit 工作流以及 SAP 侧的 Git 出站；每个 gCTS 变更
在发出 HTTP 请求之前都会被隔离。没有权威后置条件的、已被接受的 abapGit 变更会返回
error/incomplete，因此重试前请先检查状态。

### 常见的本地起点

- **只是探索**（默认）：不需要任何配置。
- **表预览 + SQL**：`SAP_ALLOW_DATA_PREVIEW=true SAP_ALLOW_FREE_SQL=true`。
- **开发者**：`SAP_ALLOW_WRITES=true SAP_ALLOWED_PACKAGES='$TMP,Z*'` —— 可选再加上 `SAP_ALLOW_TRANSPORT_WRITES=true` 或 `SAP_ALLOW_GIT_WRITES=true`。
- **完整的本地开发**：全部 5 个 `SAP_ALLOW_*=true` + `SAP_ALLOWED_PACKAGES='*'`（在 shell 中给 `*` 加引号，以免被展开成文件名）。

如果你想在上述开关都设置之后仍然做细粒度拦截，请使用 `SAP_DENY_ACTIONS` —— 例如 `SAP_DENY_ACTIONS="SAPWrite.delete,SAPManage.flp_*"`。见 [authorization.md](authorization.md#高级拒绝动作)。

完整的权限模型和按用户的范围处理：[authorization.md](authorization.md)。生产环境加固：[security-guide.md](security-guide.md)。

---

## 仅支持 SSO 的本地部署系统：cookie 提取器

> ⚠️ **仅供开发者使用的逃生舱。** 单用户、短时会话，绝不可用于已部署/共享的实例。若 `SAP_PP_ENABLED=true`，该脚本会拒绝运行。

某些企业的本地部署 SAP 系统在 `/sap/bc/adt/` 上返回 HTML 登录页，而不接受 Basic Auth —— 通常是在强制使用 SAML2 / SPNEGO / X.509 / Kerberos SSO 时。你需要通过浏览器完成认证。

对于单开发者的本地回环，随附的提取器会打开一个临时浏览器配置供你登录 SAP，并把会话 cookie 写入一个 ARC-1 可以复用的文件：

```bash
npm run extract-sap-cookies -- --url https://your-sap-host:44300
```

它做什么：

1. 以启用远程调试（CDP）的方式启动 Chrome。
2. 你在浏览器窗口中完成正常的 SSO 登录（IdP 跳转、MFA，或者你们公司流程中的任何环节）。
3. 回到终端并按 Enter。脚本随后从 Chrome 中读取 SAP 会话 cookie（`SAP_SESSIONID_*`、`MYSAPSSO2`、`sap-usercontext`）。
4. 在 POSIX 系统上以 `0600` 模式把它们写入 `cookies.txt`。
5. 每次运行后（无论成功、出错、Ctrl+C 还是终端挂断）都会停止浏览器并删除临时配置目录。如果无法确认关闭或删除，stderr 上会给出一条警告并提供路径。请自行关闭浏览器并删除该目录，因为它可能存有有效的 SAP 和身份提供商会话 cookie。

然后把 ARC-1 指向该 cookie 文件：

```bash
export SAP_URL=https://your-sap-host:44300
export SAP_COOKIE_FILE=$PWD/cookies.txt
npx arc-1@latest
```

启动日志：

```
INFO: auth: MCP=[none] SAP=cookie (shared)
```

### 何时使用

- ✅ 仅支持 SSO 的本地部署 SAP，个人开发者的回环。
- ✅ 你的 IdP 强制要求 MFA / X.509 客户端证书，无法用脚本自动化。
- ❌ 多用户 / 已部署的 ARC-1 —— cookie 是单个用户的会话。
- ❌ BTP ABAP Environment —— 请使用 [service-key OAuth](btp-abap-environment.md)。
- ❌ 与 `SAP_PP_ENABLED=true` 组合使用 —— 提取器会拒绝运行，除非显式设置逃生舱开关 `SAP_PP_ALLOW_SHARED_COOKIES=true`，否则 ARC-1 在启动时就会失败。

### 限制

- Cookie 会过期（通常是几分钟到几小时）。重新运行脚本即可刷新。
- SAP 看到的是你登录的那个用户，而不是「MCP 调用方」—— 对个人开发没问题，对共享服务则是错的。
- 没有 refresh token —— 你拿到的是浏览器里已有的会话。

对于已部署的 ARC-1，若需要按用户的 SAP 身份，请使用**按用户的 BTP Destination**：本地部署的 SAP 用 Cloud Connector 主体传播，BTP ABAP Environment 用 `OAuth2UserTokenExchange`。见 [deployment.md](deployment.md)。

---

## 启动时的输出

ARC-1 每次启动都会在 stderr 打印一行认证摘要：

```
INFO: auth: MCP=[none] SAP=basic (shared)
INFO: auth: MCP=[api-key] SAP=cookie (shared)
INFO: auth: MCP=[oidc] SAP=pp (per-user) [disable-saml=on]
```

这一行告诉你哪些 Layer A / Layer B 方法处于生效状态。如果它与你的预期不符，这就是首先要排查的地方。

完整的认证参考（所有方法、组合方式、共存规则）：[enterprise-auth.md](enterprise-auth.md)。

---

## CLI 用法（MCP 之外）

有时你只是想用 shell 测试一个 ADT 端点，而不必启动完整的 MCP 服务器：

```bash
# Works off .env
npm run cli -- search ZCL_CUSTOMER
npm run cli -- source clas ZCL_CUSTOMER

# Verbose (shows every HTTP request)
SAP_VERBOSE=true npm run cli -- search ZCL_CUSTOMER
```

完整 CLI 参考 → [cli-guide.md](cli-guide.md)。

---

## 下一步

- **为团队部署** → [deployment.md](deployment.md)
- **所有开关** → [configuration-reference.md](configuration-reference.md)
- **配置值的来源** → [configuration-precedence.md](configuration-precedence.md)
- **认证内部机制与组合** → [enterprise-auth.md](enterprise-auth.md)
- **更新 ARC-1** → [updating.md](updating.md)
