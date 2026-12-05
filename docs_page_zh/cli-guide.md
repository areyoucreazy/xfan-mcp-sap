# ARC-1 CLI 指南

`arc1` 既是 SAP 的直接命令行客户端，也是 ARC-1 MCP 服务器的启动器。直接
命令与 MCP 工具调用使用相同的模式、调度器、安全策略、功能证据和审计路径。

npm 包会安装三个等价的可执行名：`arc1`、`arc-1` 和 `arc1-cli`。本
指南使用 `arc1`。单独的 `arc1-source` 辅助工具为
[已有的 Codex MCP 连接](codex-file-source.md)准备本地文件；它不连接 SAP。

## 生成 Eclipse 链接配置

`arc1 config ide` 会打印一小段 JSON 片段，用于合并到某个已有的 MCP 服务器条目中。
它是离线的，并保留连接/认证设置。例如：

```bash
arc1 config ide --mcp-client eclipse --system-id A4H
arc1 config ide --mcp-client eclipse --endpoint https://YOUR-ARC1/A4H/001/mcp
```

关于 BTP 前置条件和 Eclipse 项目选择，请见 [IDE 集成](ide-integration.md)。
VS Code 使用 SAP ADT MCP，不需要生成 ARC-1 的链接设置。请使用 `--mcp-client`，而不是选择 SAP 登录客户端的 `--client` 参数。

## 可复现地安装

在 CI 中把包固定到一个已复核的版本。可复现的流水线中不要使用 `@latest`。

```bash
# Replace x.y.z with the release your project reviewed. On an unreleased branch,
# use its packed tarball or source checkout instead of an older registry version.
export ARC1_VERSION=x.y.z

# Global installation
npm install --global "arc-1@$ARC1_VERSION"
arc1 version

# No installation; npx downloads the exact version
npx --yes "arc-1@$ARC1_VERSION" version
```

请把 `x.y.z` 替换为你的项目已批准的确切版本。生命周期较长的流水线更适合使用包锁文件
或固定版本的容器摘要。

## 配置 SAP 连接

请用环境变量或受保护的 `.env` 文件来存放凭据：

```bash
export SAP_URL=https://sap.example.com
export SAP_CLIENT=001
export SAP_USER=ci_adt_user
export SAP_PASSWORD='use-your-secret-store-here'

arc1 search 'ZCL_ORDER*'
```

不要把密码、API key、cookie 字符串、service key JSON 或 Git token 放在命令行上。
虽然 `--password` 这类兼容参数仍然存在，但 argv 可能被保存在 shell 历史、
进程列表和 CI 日志中。请优先使用 `SAP_PASSWORD`、`ARC1_API_KEYS`、`SAP_COOKIE_FILE`
以及[配置参考](configuration-reference.md)中的其他环境变量/文件形式。

配置优先级为：

1. CLI 参数
2. 环境变量
3. `.env`
4. 默认值

已注册的全局参数放在直接子命令之前或之后都可以：

```bash
arc1 --client 001 search 'ZCL_*'
arc1 search 'ZCL_*' --client 001
```

布尔型配置参数需要显式取值，例如 `--allow-writes=true`。解析是
严格的：未知命令、未知选项、缺失取值和多余的位置参数都是用法
错误（退出码 `2`）。不带子命令时，有效的全局选项仍会选中默认的 `serve` 命令；
拼错的命令绝不会回退到服务器模式。唯一有意的透传是 `extract-cookies` 之后的所有内容，
该辅助工具会独立解析它们。

### 直接模式的认证边界

直接 SAP 命令目前支持一个用 Basic 凭据或 cookie 文件/字符串认证的 `SAP_URL` 目标。在发起 SAP 调用之前，ARC-1 会检查认证，然后用同一个客户端会话
收集目标本地的 ADT 功能证据。

直接命令不会引导这些仅服务器可用的模式：

- BTP service key OAuth 或 Destination Service
- 主体传播
- 实验性的多目标路由

这些模式请使用 HTTP MCP 服务器。本地帮助、版本、配置/工具模式检查以及 `lint`
都不需要 SAP 连接；即使配置了 `SAP_URL`，`lint` 也绝不执行 SAP I/O。

## 输出与退出码

通用的 `call` 命令保留 MCP 语义。它的 `--output json` 值是外层 MCP
`ToolResult` 信封（`content`、可选的 `isError`）；处理器的 JSON 本身在
`content[0].text` 中可能就是一个字符串。普通的成功工具调用退出 `0`，即使其领域载荷
包含测试失败、ATC 发现或非空差异。

在文本模式下，转储类命令可能追加历史窗口说明或授权说明。对于脚本，请
使用 `--output json` 并从 `content[0].text` 解析列表；说明位于后续块中。

无头质量操作 `SAPDiagnose.atc_ci` 和 `SAPDiagnose.unittest_ci`
也会评估其 CI 结果：`status: "completed"` 且 `fail: false` 时退出 `0`；
`fail: true`、工具错误，或结果字段缺失/格式错误/不完整时退出 `1`。
即使质量门禁失败，文本和 JSON 输出仍保留报告。这
不会改变 MCP 的 `isError`。ATC 使用请求的严重性阈值。AUnit 仅限无害项，未完成
或空的证据总是失败。使用 `includeReportXml:true` 可请求有界的 XML
报告；默认响应包含摘要和结果路径。这些操作
需要显式的包/包树以及常规的 ADT 访问权限；它们仅支持单目标。
`atc_ci` 需要 BTP ABAP Environment；在本地部署中，它在任何 SAP 请求之前就会被拒绝，
因此请在那里使用 `arc1 atc DEVC <package>`。

```bash
arc1 call SAPDiagnose --json '{"action":"atc_ci","packages":["ZFOO"]}' --output json
```

在 CI 中请使用专用的 `unittest`、`atc`、`diff` 和 `lint` 命令。它们仍然调用常规的 MCP
调度器，但会解释结构化结果并应用领域感知的退出规则。

| 退出码 | 含义 |
|---:|---|
| `0` | 调用和领域检查均成功。 |
| `1` | SAP/工具/传输失败、报告写入失败，或已完成的领域检查未通过门禁。 |
| `2` | CLI/配置/选项用法错误，包括未知工具或不支持的直接认证模式。 |
| `3` | 专用检查不完整或无法评估；绝不要把它当作通过。 |

`--report-file <path>` 会把选定的报告写入该文件而不是 stdout，并等到
文件关闭后才返回。省略它，或传入 `--report-file -`，即把报告写到 stdout。
目标文件的父目录必须已存在。诊断和审计日志仍输出到 stderr。报告
写入错误退出 `1`。
对于 `unittest --format junit`，当非零的 CI 策略结论尚未被 SAP 的 JUnit 计数器体现时，ARC-1 会补充一个诊断 testcase，
以免发布的报告看起来是绿的。

## 通用命令

### `serve`（默认）

启动 MCP 服务器。`arc1 serve` 和 `arc1` 等价。

```bash
# stdio transport (default)
arc1

# HTTP Streamable transport; keep the API key in the environment
export SAP_TRANSPORT=http-streamable
export ARC1_HTTP_ADDR=0.0.0.0:3000
export ARC1_API_KEYS='replace-with-secret:viewer'
arc1 serve
```

所有服务器参数和环境变量请见 [configuration-reference.md](configuration-reference.md)。

### `call`

直接调用任意已注册的 MCP 工具。重复使用 `--arg key=value`，或以内联方式提供一个 JSON 对象、从
文件提供、从 stdin 提供。`--arg` 的取值能识别布尔值、数字、`null`、对象和数组。

```bash
arc1 call SAPRead --arg type=CLAS --arg name=ZCL_ORDER

arc1 call SAPRead \
  --json '{"type":"CLAS","name":"ZCL_ORDER","version":"inactive"}'
arc1 call SAPRead --json args.json
printf '%s\n' '{"type":"PROG","name":"ZARC1_FOO"}' | arc1 call SAPRead --json -

# Outer MCP ToolResult envelope
arc1 call SAPManage --arg action=cache_stats --output json
```

与某个 JSON 属性同名的 `--arg` 会覆盖该属性。即使配置把某个已知工具从公布的工具列表中隐藏了，
它仍会走常规的安全策略；例如，被禁用的 `SAPWrite` 会返回正常的写门禁错误，
而不是「未知工具」。

### `tools`

列出在有效配置下公布的工具，或查看某个公布的模式：

```bash
arc1 tools
arc1 tools SAPRead
```

### `read` 和 `source`

`read` 是 `SAPRead` 的快捷方式：

```bash
arc1 read PROG ZTEST_REPORT
arc1 read CLAS ZCL_MY_CLASS --source-version inactive
arc1 read PROG ZARC1_FOO --source-version auto --output json
```

`--source-version` 接受 `active`（默认）、`inactive` 或 `auto`。参见 [SAPRead 的 active 与 inactive
source](tools.md#激活与未激活源码)。

`--flat` 是一个遗留的兼容参数，等价于传入 `format="text"`。普通的源码读取本来就
默认输出文本，因此它通常没有可见效果；它不会把元数据形状的对象类型
转换成源码。当你确实需要更大的结构化类结果时，请使用带 `format=structured` 的通用工具调用。

默认文本模式下的包读取（`read DEVC` 或 `call SAPRead` 且 `type=DEVC`）
会打印两个 JSON 文档：先是对象数组，然后是列出元数据。单次
`JSON.parse(stdout)` 无法解析该输出。对于脚本，请使用 `--output json` 并
解析外层 MCP 结果（`content[0].text` 包含数组，`content[1].text`
包含列出元数据），或者请求单个结构化文档：

```bash
arc1-cli call SAPRead --json '{"type":"DEVC","name":"ZMY_PACKAGE","format":"structured"}'
```

该结构化文档包含 `{objects, listing}`。列出元数据会报告
上限以及完整性的未知状态；ADT 搜索并非完整的包清单。

`source` 是 `read --flat` 的遗留别名：

```bash
arc1 source PROG ZTEST_REPORT
arc1 source CLAS ZCL_MY_CLASS
```

### `activate` 和 `syntax`

```bash
# SAPActivate; requires SAP_ALLOW_WRITES=true and an allowed package
export SAP_ALLOW_WRITES=true
export SAP_ALLOWED_PACKAGES='$TMP,ZCI/**'
arc1 activate CLAS ZCL_FOO

# Remote SAP syntax check (read-scoped)
arc1 syntax PROG ZTEST
```

对于批量激活和较少使用的选项，请使用 `call SAPActivate`。

### `search`

```bash
arc1 search 'ZCL_ORDER*'
arc1 search 'Z*TEST*' --max 20 --output json
```

`--max` 默认为 `50`。

### `sql`

执行 ADT 自由格式的 ABAP SQL 查询。这需要 `SAP_ALLOW_FREE_SQL=true` 以及相应的授权。
该端点接受单个 `SELECT`，而不是 ABAP 主程序语句：不要带 `INTO`、`APPENDING`、`PACKAGE SIZE`
以及 `UP TO ... ROWS` 之类的目标子句。ARC-1 会单独限制行数。

```bash
export SAP_ALLOW_FREE_SQL=true
arc1 sql "SELECT mandt, matnr FROM mara WHERE mandt = '001'"

# Set maxRows through the generic tool surface
arc1 call SAPQuery \
  --arg "sql=SELECT carrid, connid FROM sflight ORDER BY carrid ASCENDING" \
  --arg maxRows=10
```

请使用 ABAP SQL 的写法，例如 `alias~field` 和 `ASCENDING`/`DESCENDING`，而不要用 `alias.field`、`ASC`、
`DESC` 或 `LIMIT`。除非其数据访问用例已获明确批准，否则请保持自由 SQL 关闭。

在 `SAP_ALLOW_DATA_PREVIEW=true` 时，请优先使用带结构化 `columns`、
`where` 和 `maxRows` 的 `SAPRead(type="TABLE_QUERY")`。遗留的 `TABLE_CONTENTS` 路径适用于无过滤的样本；
即使 SAP 包含一行前瞻行，ARC-1 也会限制返回行数。它的仅条件过滤器不被
已测试的 758 后端接受：请用 TABLE_QUERY 做结构化过滤。在 758 上，请把不等价写作
`<>`；当前被接受的 `!=` 输入会原样发送，并被 SAP 拒绝。

对于已批准但以安全为先的部署，`SAP_BLOCKED_DATA_SOURCES=USR02,PA0002` 可启用
实验性的精确数据源黑名单。它在执行前会进行严格的 SQL 解析以及新鲜的实时 CDS/替代谱系
检查；不支持或无法解析的请求会被拒绝，并给出稳定的错误码、决策 id
和依赖路径。这会消耗元数据往返，设计上就更慢（无缓存）。它是
黑名单，不能替代 SAP 授权或生产环境的白名单。

`arc1 config show` 会打印精确的规范化条目及其来源 —— 它是一次显式的本地
管理员操作，因此与启动日志不同，它不会被脱敏。未设置、为空以及仅含空白都
表示关闭；一旦该值非空，每个逗号分隔的字段都是必填的，因此一个多余的分隔符
会导致启动失败，而不是悄无声息地禁用该策略。

## CI 检查命令

### `unittest`

以固定的**仅无害项**上限运行 ABAP Unit：

```bash
arc1 unittest CLAS ZCL_ORDER_TEST
arc1 unittest CLAS ZCL_ORDER_TEST --format json
arc1 unittest CLAS ZCL_ORDER_TEST --format junit --report-file reports/aunit.xml

# Exact package only (the default)
arc1 unittest DEVC ZORDER --format junit --report-file reports/aunit.xml

# Package plus its subpackages
arc1 unittest DEVC ZORDER --include-subpackages --format json

arc1 unittest CLAS ZCL_ORDER_TEST --coverage \
  --min-statement 80 --min-branch 60 --min-procedure 80 \
  --format junit --report-file reports/aunit.xml
```

选项：

| 选项 | 含义 |
|---|---|
| `--include-subpackages` | 仅对 `DEVC` 有效，包含该包子树。不使用它时，包范围是精确的。 |
| `--coverage` | 要求语句、分支和过程覆盖率都可度量。缺失/总计为零的指标会使检查不完整（退出 `3`），即使没有设置百分比阈值。 |
| `--min-statement <0..100>` | 隐含启用覆盖率，并在语句百分比低于该值时失败。 |
| `--min-branch <0..100>` | 隐含启用覆盖率，并在分支百分比低于该值时失败。 |
| `--min-procedure <0..100>` | 隐含启用覆盖率，并在过程百分比低于该值时失败。 |
| `--format text\|json\|junit` | 报告格式；默认 `text`。JSON 是结构化的领域结果，不是 `ToolResult`。 |
| `--report-file <path\|->` | 文件目标路径，或用 `-` 表示 stdout。 |
| `--timeout <seconds>` | AUnit 选择、执行和校验的端到端预算；默认 `300`，范围 `1..3600`。 |
| `--allow-empty` | 允许一个可靠的 `no_tests` 结果通过；它绝不会把 `incomplete` 变成成功。 |
| `--fail-on-skipped` | 当任一测试方法被报告为跳过时退出 `1`。 |

遗留的和公开的异步 ABAP Unit 请求都会启用无害测试，并显式禁用
危险和关键测试。没有任何 CLI 参数可以放宽该风险上限。短、
中、长的无害测试仍然合格。

对于 `DEVC`，原生 JUnit 使用 SAP 的包对象集合；遗留运行、覆盖率运行和佐证运行使用
解析出的包 `CLAS`、`PROG` 和 `FUGR` 根。包成员关系和 active 源码在
运行前后都会读取。选区发生变化、源码树不可读、对象 URI 无效，
或包搜索达到 1,000 行的上限，都会被报告为不完整的证据（退出 `3`），
绝不会报告为通过。精确范围使用各对象实际的包；`--include-subpackages` 是
显式的递归模式。

对于不带覆盖率的 JUnit，当该端点可用时 ARC-1 优先使用 SAP 原生的异步 JUnit 结果，
否则回退到生成的 JUnit 报告。覆盖率使用遗留的具备覆盖率能力的路径
并从修正后的结构化结果生成 JUnit。非方法级的告警仍作为诊断
证据，而不是伪造的测试用例。

领域退出码为：

- `0`：测试通过；`no_tests` 只有在 `--allow-empty` 下也通过；请求的可度量覆盖率
  达到了各自阈值。
- `1`：断言/错误、`--fail-on-skipped` 违规，或可度量覆盖率低于阈值。
- `3`：运行不完整、存在不允许风险/拒绝证据、无法评估的空运行、全部测试被跳过，
  或请求的覆盖率阈值的指标不可用/不可度量（`total=0`）。

不带最小值的 `--coverage` 不添加任何百分比阈值，但它仍是一个可度量性门禁：三个
指标都必须存在、结构完好且总计非零，否则命令退出 `3`。

### `atc`

```bash
# Default: fail on priority 1 findings
arc1 atc CLAS ZCL_ORDER

# Fail on priorities 1 or 2, emit Checkstyle
arc1 atc CLAS ZCL_ORDER --variant DEFAULT --max-priority 2 \
  --timeout 600 --format checkstyle --report-file reports/atc.xml
```

选项：

| 选项 | 含义 |
|---|---|
| `--variant <name>` | 绑定特定的 ATC 检查变体；省略则绑定系统配置的默认检查变体。未知名称会被拒绝。 |
| `--max-priority <1\|2\|3>` | 当发现的优先级小于或等于该值时失败；默认 `1`。 |
| `--timeout <seconds>` | ATC 执行和工作清单校验的总预算；默认 `300`，范围 `1..3600`。 |
| `--format text\|json\|checkstyle` | 报告格式；默认 `text`。 |
| `--report-file <path\|->` | 文件目标路径，或用 `-` 表示 stdout。 |

Checkstyle 把优先级 `1` 映射为 `error`，`2` 映射为 `warning`，`3` 及以上映射为 `info`。退出 `1` 表示 ATC
运行已完成并越过了所选阈值。退出 `3` 表示 ARC-1 无法证明完整性：SAP
遗漏或拒绝了对象集完整性标记、未报告任何已处理对象、返回了
格式错误的优先级，或者异步填充的工作清单在超时前未达到已完成的运行所报告的发现总数。
对于退出 `3`，ARC-1 不输出任何报告，
因为残缺的 Checkstyle/JSON/text 报告可能被误认为完整结果。

### `diff`

通过 `SAPRead(action="diff")` 比较 SAP 源码版本：

```bash
# Informational: exits 0 whether or not differences exist
arc1 diff CLAS ZCL_ORDER --from active --to inactive

# CI gate: exits 1 when differences exist
arc1 diff CLAS ZCL_ORDER --check --format json --report-file reports/diff.json
```

选项：

| 选项 | 含义 |
|---|---|
| `--from <version>` | 旧的一侧：`active`、`inactive`、修订 id，或 VERSIONS 返回的规范源码/修订 URI；默认 `active`。无关的 ADT 端点、绝对 URL、路径穿越/点号段、查询串、片段以及有歧义的编码都会被拒绝。 |
| `--to <version>` | 新的一侧；默认 `inactive`。 |
| `--from-label`, `--to-label` | 仅用于显示的标签；不会改变解析结果。 |
| `--include <name>` | 要比较的类包含。 |
| `--group <name>` | 相关 `FUNC` 修订所必需的函数组。 |
| `--check` | 当结构化结果包含差异时退出 `1`。 |
| `--fail-on-diff` | `--check` 的别名。 |
| `--format text\|json` | 报告格式；默认 `text`。 |
| `--report-file <path\|->` | 文件目标路径，或用 `-` 表示 stdout。 |

不带 `--check`/`--fail-on-diff` 时，非空差异仅作信息提示并退出 `0`。JSON 包含
`hasDifferences`、`identical`、新增/删除计数、标签以及统一 diff。格式错误或
内部自相矛盾的结构化证据会退出 `3` 且不输出报告。

### `lint`

通过 `SAPLint` 检查本地 ABAP 源文件，不涉及 SAP I/O：

```bash
arc1 lint zcl_order.clas.abap
arc1 lint zcl_order.clas.abap --fail-on warning --format json
arc1 lint zcl_order.clas.abap --format checkstyle --report-file reports/abaplint.xml
```

选项：

| 选项 | 含义 |
|---|---|
| `--format text\|json\|checkstyle` | 报告格式；默认 `text`。 |
| `--report-file <path\|->` | 文件目标路径，或用 `-` 表示 stdout。 |
| `--fail-on error\|warning\|info\|none` | 严重性阈值；默认 `error`。`none` 永远不会因发现而失败。 |

退出 `1` 表示至少有一项发现达到了阈值。正常完成的 lint 运行没有后端
不完整状态；但格式错误/无法评估的结构化证据仍会 fail-closed 为退出 `3`
且不输出报告。请用 `SAP_ABAP_RELEASE` 配置本地解析器，必要时还可使用
`SAP_ABAPLINT_CONFIG`/`--abaplint-config`。

## Git 和传输相关调用

没有专门的 `git` 或 `transport` 子命令；请直接使用它们的 MCP 工具：

```bash
# Read-only examples
arc1 call SAPTransport --arg action=list --arg summary=true --output json
arc1 call SAPTransport --arg action=get --arg id=A4HK900123 --output json
arc1 call SAPGit --arg action=list_repos --output json
arc1 call SAPGit --arg action=history --arg backend=gcts --arg repoId=ZARC1 --output json

# Mutations require the master switch plus the subsystem switch
export SAP_ALLOW_WRITES=true
export SAP_ALLOW_TRANSPORT_WRITES=true
export SAP_ALLOWED_TRANSPORTS=A4HK900123
arc1 call SAPTransport --arg action=release --arg id=A4HK900123 --output json

# Machine-readable terminal evidence for one release
arc1 call SAPTransport --json \
  '{"action":"release","id":"A4HK900123","resultFormat":"structured"}' --output json
```

传输释放只有在每个所选 ID 都有终态 CTS 证据时才成功。请求会以 `R` 或 `N` 状态读回；
在那些把已释放任务从 organizer 树中折叠出去的 SAP 版本上，任务还可通过其被接受的释放报告
或父节点达到终态来确认。`release_recursive`
会冻结原始的父/任务树。无法解释的消失、超时或未知状态是
错误，而不是乐观的成功。`resultFormat="structured"` 返回确认证据、
轮询次数和 SAP 报告；默认的 `legacy` 格式仍保持文本兼容。

校验预算默认为五分钟。可按调用用 `timeoutSeconds` 覆盖，例如
`{"action":"release","id":"A4HK900123","timeoutSeconds":120}`。

当 `SAP_ALLOWED_TRANSPORTS` 中含有限制性的精确项
或前缀项时，`release_recursive` 会被刻意拒绝。SAP 可能把并发的子任务附加/折叠进活动子树，因此这样的列表无法
原子性地授权每一个被释放的 ID。递归释放仅在使用遗留的空
白名单（无按传输限制）或显式 `*` 时可用，且只在管理员确实打算
授权父节点及其每一个当前或并发附加的子任务时才可用。限制性列表仍然
适用于单次 `release`。

gCTS 的**读取**操作可用，但所有 gCTS 变更目前在发送 HTTP
变更请求之前就会 fail-closed。安全的 gCTS 变更需要分阶段的免导入获取、受影响对象清单、
授权预检、显式部署、终态确认和回滚；这些工作已推迟。abapGit 变更仍单独受 `SAP_ALLOW_WRITES`、`SAP_ALLOW_GIT_WRITES`
和调用方权限范围约束；影响包的仓库操作还会额外强制执行真实的服务端
包白名单。子树范围的操作需要精确的 `<ROOT>/**` 模式或 `*`；精确根节点或
像 `Z*` 这样的宽泛前缀是不够的。

abapGit 的变更结果有意保守：

- `clone`/`pull` 若返回非空的桥接行，则为 `verified:false`：这些行和仓库读回
  是证据，而不是完整的导入/激活对账。空的包装结果属于错误/不完整
  结果。
- `push` 若没有选中的本地变更，则是一次已验证的空操作。被选中的 push 会被桥接
  接受，但返回错误/不完整，因为 ARC-1 没有权威的远程提交后置条件。
- `switch_branch` 和 `create_branch` 在被接受后返回错误/不完整，因为仓库
  读回无法证明已导入的对象或激活状态。
- `unlink` 只有在确认仓库中不存在时才成功；读回失败或对象仍存在则是
  错误/不完整。

不完整的 Git 结果可能意味着变更其实已经发生。不要盲目重试：请先检查
远程/仓库状态。最新的后置条件强化已由对抗性自动化
测试覆盖；最终的 A4H 通过没有发送 Git 变更，因此不声称这是最终的生产环境验证。

`SAPGit.external_info` 会执行 SAP 侧的出站访问，访问调用方指定的 URL。因此它需要
`git` 权限范围以及两个写入选择启用开关，尽管它返回的是远程元数据。Git 远程地址必须是
不含 userinfo 的绝对 HTTPS URL；`external_info` 还会拒绝 localhost 和字面量的
私有/链路本地地址。尚未提供感知 DNS 的解析/主机名白名单。请通过 stdin/文件中的受保护 JSON 提供
远程凭据，绝不要用字面量 argv 值。

## `extract-cookies`、`config` 和 `version`

```bash
arc1 extract-cookies --help
arc1 config show
arc1 config show --format json
arc1 version
```

`extract-cookies` 会启动一个浏览器，并写出供 `SAP_COOKIE_FILE` 使用的 Netscape 格式 cookie 文件。
运行中的进程会在认证恢复期间以及在有状态操作之外进行 CSRF 引导之前重新读取该文件；
`SAP_COOKIE_STRING` 无法热重载。

`config show` 会打印有效的安全策略以及每个值的来源。其输出有意
省略凭据值。

## 安全与 API 策略

ARC-1 以只读方式启动。SQL、数据预览、对象写入、传输写入和 Git 写入都是各自独立的
正向选择启用项。按用户的权限范围可以收窄服务器上限，但无法扩大它。请让包
和传输白名单保持狭窄，并使用 `SAP_DENY_ACTIONS` 做操作级别的排除。

ARC-1 主要使用 `/sap/bc/adt/*` 下的 ADT REST 端点。SAP 的 API 策略 FAQ Q33 把
ADT API 归类为内部接口，并将开发使用限制在受认可的渠道上；ARC-1 的独立 TypeScript
客户端并未被明确列为其中之一。请遵循自定义 MCP 架构，并按 [SAP API 策略与架构对齐](sap-api-policy-and-architecture.md)所述与 SAP 澄清
该渠道和预期用途，包括开发/测试环境。确定性的 CLI 本身并不能确立受认可的渠道，也不改变
该 API 的允许用途。请同时应用你所在组织的数据出口管控和自动化管控措施。
