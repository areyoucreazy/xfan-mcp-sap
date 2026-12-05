# 更新 ARC-1

## XSUAA 认证 1.2.1 —— refresh token 迁移

当把 ARC-1 从 `@arc-mcp/xsuaa-auth` 低于 **1.2.1** 的构建升级到
**1.2.1 或更高** 版本时，需要为每位用户安排一次全新的 MCP 登录。该库现在把
refresh token 绑定到签发它的客户端，并拒绝此前签发的裸 refresh token。
现有的 access token 在过期或被上游吊销之前仍然有效。

在恢复 OAuth 流量之前，先升级所有实例。混合版本无法共享新的
refresh token 格式，而旧实例仍然接受裸 refresh token。请保留
你现有的 `ARC1_DCR_SIGNING_SECRET`；本次迁移不需要轮换它，也不需要
更改 MCP 服务器 URL 或客户端注册。升级后，验证一次全新登录和 token 刷新。
未使用 XSUAA OAuth 代理的部署不受影响。

参见 [xsuaa-auth 1.2.1 升级说明](https://github.com/arc-mcp/xsuaa-auth/releases/tag/v1.2.1)。

## v1.11.0 —— 重命名的结果字段与审计内容

- **`SAPQuery` 结果字段。** 自由 SQL 结果中可选的 `totalRows` 现在是
  `sapReportedTotalRows`。它是 SAP 给出的诊断计数，而不是结果集大小。请用
  `rowsReturned` 获取行数，用新增的 `rowLimitReached` 判断 `maxRows` 是否
  截断了结果。请更新每一个读取 `totalRows` 的调用方。
- **审计事件。** 携带内容的参数（`source`、`content`、`oldContent`、
  `newContent`、`proposalUserContent`、`fixedValues`、`messages`、`shortTexts`、`parameters`）
  会以 `[REDACTED content <n> chars]` 的形式写入每一个审计汇。工具、动作、类型、名称、
  包、传输、用户和请求 ID 均保持不变。请调整那些匹配过参数摘录的日志查询或告警。
- **AMDP 特性开关。** `SAP_FEATURE_AMDP` 和 `--feature-amdp` 会被接受但忽略，
  并给出一次警告。请从你的配置中移除它们。
- **XSUAA OAuth 代理。** 参见上面的 refresh token 迁移。

## v1.10.0 —— HTTP 请求校验

MCP POST 请求必须包含 `Content-Type: application/json` 的 JSON。
没有可解析正文的请求现在返回 **415**，包括无正文的 POST。

JSON 和表单正文现在必须是不压缩的，包括已认证的 MCP 和 OAuth
请求。此前被 HTTP 框架接受的压缩正文现在会返回
**415**。升级前，请在自定义客户端或网关中禁用请求压缩。
MCP 方法、工具 Schema 和 OAuth 字段都不依赖请求压缩，因此这项
输入校验加固以次要版本发布。
响应压缩和出站 SAP 数据预览压缩是另外两回事。

## v1.5.0 —— 升级检查项

请先看 [1.5.0 升级检查清单](release-notes.md#150-upgrade-checklist)。
不需要新增任何服务器设置；升级后请刷新你的 MCP 客户端的工具列表。

### v1.5.0 —— XML 文本与缓存摘要

ARC-1 现在只解码一次 SAP XML 实体。如果你的扩展对 ARC-1 已解析的值再次解码，
请去掉这次多余解码；由你自己代码处理的原始 XML 不受影响。此前在 SAP 中以字面量
`&amp;` 保存的文本不会被自动修复 —— 请用预期的文本手动更新一次。

使用 `ARC1_CACHE=sqlite` 时，现有的 SRVB 摘要可能会保留编码后的文本，直到其 ETag 发生变化。
若要立即刷新，请停止所有共享该缓存的 ARC-1 进程，删除缓存文件，然后
重启。可用 `ARC1_CACHE_FILE` 指定路径，默认是进程工作目录下的 `.arc1-cache.db`。
这只会清空本地缓存，不会影响 SAP 源码；如果你没有看到陈旧摘要，就不需要这么做。

<a id="xsuaa-callback-hardening"></a>

## v1.4.0 —— XSUAA 回调加固

标准 MCP 客户端保持其 URL 和注册不变。请执行完整的 MTA 部署，让 XSUAA
和应用都收到受限策略。升级前，请针对你的部署查阅
[XSUAA 升级对照表](xsuaa-setup.md#升级现有部署)。
如果你在使用带旧默认路由的可选浏览器 UI，
请[先固定该路由](xsuaa-setup.md#保持现有-ui-url)以保持其地址不变。
自定义网关和手工创建的 XSUAA 服务需要注册其准确的公开回调；
依赖共享 client ID 访问任意 CF/BAS 回调的客户端应改用 DCR。

## v1.1.0 —— CLI/CI 加固的兼容性变更

CLI/CI 加固变更随 `1.1.0` 发布。其直接 CI 命令以及不可用的 Git 变更
路径此前并未确立为稳定、可用的契约，因此这些变更以次要版本发布。
已经试用过它们的流水线仍应审阅这些兼容性变更：

| 领域 | 变更 | 迁移方式 |
|---|---|---|
| SAPGit | 未实现的 `commit` 动作不再对外公布也不再被接受。所有 gCTS 变更名称仍在 HTTP 之前被隔离。被接受但无法验证的 abapGit 变更会返回错误/不完整，而不是乐观地返回成功。 | abapGit 提交请使用 `push`。重试任何不完整的变更之前，先查看仓库/远程状态。在分阶段导入/部署设计发布之前，不要依赖 gCTS 写入。 |
| SAPGit `description` | 仅限 gCTS 的 `description` 参数随不可用的 `commit` 动作一起移除；严格的输入校验现在会拒绝它。 | 从 SAPGit 调用方中删除 `description`。在适用场景下，使用 abapGit `push` 流程所支持的暂存提交说明。 |
| 递归 CTS release | `release_recursive` 要求 `SAP_ALLOWED_TRANSPORTS` 为 legacy 的不受限空值或显式的 `*`；精确/前缀列表无法安全地授权一棵可能新增并发任务的子树。成功现在会等待终态 CTS 证据；已 release 的任务可能从 SAP 的 organizer 树中被折叠掉，可通过其被接受的 release 或终态父节点确认。 | 使用带精确传输授权的单次 `release`，或在递归 release 时用 `*` 显式授权当前/并发的每个子项。当五分钟默认值不合适时，设置 `timeoutSeconds`。 |
| Git 出站 | `SAPGit.external_info` 现在需要 `git` scope 加上 `SAP_ALLOW_WRITES=true` 和 `SAP_ALLOW_GIT_WRITES=true`；Git URL 必须是 HTTPS 且不含凭据。 | 把凭据从 URL 中移出，并且只在确实要访问远程 Git 主机的那个实例上启用出站/写入开关。 |
| 修订与诊断链接 | 调用方提供的 ADT 链接被限制为规范的、针对具体端点的路径。 | 传入 ARC-1 或 SAP 返回的确切 revision/gateway/AUnit URI；任意的 `/sap/bc/adt/**` 路径、路径穿越和含糊的编码都会被拒绝。 |
| 专用 CI 检查 | 无法求值的 AUnit/ATC/diff/lint 证据退出码为 `3`；工具/SAP 失败退出码为 `1`；用法/配置校验退出码为 `2`。 | 在 JSON、JUnit 或 Checkstyle 报告之外保留进程退出码，并把退出码 `3` 视为不完整而非成功。 |
| 专用 lint 预设 | `arc1 lint` 现在使用 ARC-1 的 CLI 安全 abaplint 预设，而不再继承仓库特定的默认配置。当现有文件仅违反该预设之外的规则时，它们可能从红变绿。 | 当 CI 作业必须强制执行仓库特定的规则集时，请传入 `SAP_ABAPLINT_CONFIG`。 |
| CLI 解析 | 未知命令/选项、缺失的值和多余的位置参数现在都是用法错误，而不会再落到默认的服务器命令上。 | 修正拼错的命令，并为每个布尔开关显式传值，例如 `--allow-writes=true`。 |

通用的 `arc1 call` 命令保持 MCP `ToolResult` 语义。更严格的领域退出码适用于
专用的 `unittest`、`atc`、`diff` 和 `lint` 命令。

## v1.0 —— 从 0.9.x 升级

从 `1.0` 起 ARC-1 遵循[语义化版本](https://semver.org/)：对 MCP 工具
界面、配置或认证契约的破坏性变更需要主版本号递增。实验性且默认关闭的特性
在被提升之前不计入 —— 目前只有
[multi-target 模式](multi-target-setup.md)。

有四件事需要检查。整个 release 的逐项上下文见
[发布说明](release-notes.md#100-语义化版本承诺实验性多目标有界工具结果2026-07-31)。

| 变更内容 | 受影响者 | 处理方式 |
|---|---|---|
| **废弃的设置会中止启动** | 配置过缓存预热或未发布的 multi-destination 原型的任何人 | 移除 `ARC1_CACHE_WARMUP`、`ARC1_CACHE_WARMUP_PACKAGES`、`--cache-warmup`、`--cache-warmup-packages` 和 `SAP_BTP_DESTINATIONS` —— 详见下文的[缓存预热移除](#v10-缓存预热移除)和[multi-target 迁移](#v10-实验性-destination-discovered-multi-target-迁移)。把它们设为 `false` 并不够；该值不会被读取，存在本身就会触发 |
| **未知的工具参数会被拒绝** | 会发送多余键的 MCP 客户端和 agent 框架 | 现在 schema 之外的参数会返回校验错误，而不是被静默剥离。如果自定义客户端会把自己的键注入工具参数，请在升级前停止这样做 —— 此前调用会成功，只是悄悄忽略了它们 |
| **`SAPTransport(action="list")` 只返回表头** | 任何从 `list` 中读取对象列表的东西 | 传入 `summary=false` 可恢复此前的完整响应 |
| **XSUAA 描述文件新增了 jwt-bearer 授权** | BTP Cloud Foundry，且仅在你需要应用间传播时适用 | 完整的 MTA 重新部署（手工服务：应用对应路由的 `xs-security.landscape.json`）。现有绑定无需重新绑定即可继承它，且每条现有登录路径都保持可用 |

1.0 中没有其他需要处理的事项：工具界面有所扩展（过程化单元手术、FUNC 处理类型、
新的服务端驱动类型、`atc_variants`），其余都是修复。

## v1.0 —— 实验性 destination-discovered multi-target 迁移

未发布的 PR #543 原型设置 `SAP_BTP_DESTINATIONS` 会被有意拒绝。请用
`ARC1_MULTI_TARGET_ENDPOINTS=true` 替代它，为每个符合条件的 BTP 子账户 Destination 标记
`arc1.enabled=true`，并提供标准的 `sap-sysid` 和 `sap-client` destination 属性。
路由现在是 `/<SYSTEM-OR-ALIAS>/<CLIENT>/mcp` 和 `/multi/mcp`；以 Destination 名命名的路由以及
自动发现的默认 `/mcp` 别名都不存在。可选的 `arc1.target_alias` 用于区分
复用真实 SID/客户端的独立系统。按 Destination 的数据/SQL 策略存放在 `arc1.*`
Destination 属性中，而不是 `SAP_*_<DEST>` 环境变量。请先看
[多系统配置](multi-target-setup.md)，再看
[Multi-target 管理](multi-target-administration.md)以了解诊断与运维。

基础 `mta.yaml` 现在不绑定任何目标：所有单目标设置和实验性 multi-target
块都是注释示例。现有部署依然兼容，因为 ARC-1 仍会读取
相同的显式环境变量或 MTA 扩展值。在更新一个
此前依赖仓库模板中启用值的部署之前，请把这些值复制到你自己的
部署专用 `.mtaext` 或 CF 环境中。

## v1.0 —— 缓存预热移除

ARC-1 不再执行启动时的 TADIR 扫描，也不再维护全仓库范围的节点/边索引。常规的请求驱动内存/SQLite 缓存保留不变，而 `SAPContext(action="usages")` 现在会使用当前调用者的身份查询 SAP 的实时 where-used 索引。

升级前，请移除 `ARC1_CACHE_WARMUP`、`ARC1_CACHE_WARMUP_PACKAGES`、`--cache-warmup` 和 `--cache-warmup-packages`。只要存在任何已废弃的设置，ARC-1 都会故意拒绝启动，包括 `ARC1_CACHE_WARMUP=false`，这样陈旧的部署配置就会显形，而不是被静默忽略。

现有的 SQLite 文件无需手动迁移。首次打开时，ARC-1 会删除已废弃的 `nodes` 和 `edges` 表，同时保留源码、依赖图、已 release 的 API 元数据和函数组映射。

## v0.9.26 —— JWT 主体传播始终 fail closed

当主体传播失败时，ARC-1 不再把使用 JWT 认证的请求改为共享的 SAP 技术身份。
这堵上了 BTP Cloud Foundry 部署中的身份与审计边界缺口。

### 谁需要处理

- 设置了 `SAP_PP_ENABLED=true` 且把 `SAP_PP_STRICT=false` 以便在 JWT
  Destination、令牌交换或用户映射错误后回退的部署，必须在更新前修正该 PP 配置。
- 启用了 PP 但没有 Destination Service 运行时配置的自定义部署，现在对 JWT 请求会返回
  MCP 工具错误，而不是静默使用共享客户端。
- API 密钥 / 非 JWT 请求仍然使用共享客户端，除非显式设置 `SAP_PP_STRICT=true`。
- 随附发布的 BTP `mta.yaml` 在注释掉的严格 PP 示例中展示了 `SAP_PP_STRICT=true`。现有的
  混合部署可以通过显式设置 `SAP_PP_STRICT=false` 来保持受支持的混合运行；
  但把 API 密钥自动化拆分到独立的非 PP 实例仍然是建议做法，而不是
  硬性要求。

当仅运行时的 PP 映射损坏时，应用仍会启动，`/health` 仍会成功。
在把该版本滚动到生产环境之前，请在预发环境做一次使用 JWT 认证的 SAP 读取，并确认
SAP 记录的是预期的人类用户。不要把 `SAP_PP_STRICT=false` 当作 JWT 回退开关；
它现在只控制混合的 API 密钥 / 非 JWT 访问是否仍然可用。

推荐的生产拓扑是每个 ARC-1 实例对应一种 SAP 身份模型：面向人类用户的严格 PP 配合
JWT/XSUAA，以及面向 API 密钥自动化的独立非 PP 实例，配最小权限的技术身份。
当运维人员有意让一个实例同时承担两种身份模型时，混合模式仍完全受支持。

## v0.7 —— 授权重构（破坏性变更）

ARC-1 v0.7 围绕**单一事实来源**（`ACTION_POLICY`）、**正向选择启用**的安全开关和**按用户划分**的 scope 重写了授权层，在 BTP、OIDC 和 API 密钥认证模式下行为一致。**这是破坏性变更 —— 旧的环境变量会在启动时报错**，并指向本文。

### 为什么重构

- 旧模型把否定式配置（`readOnly`、`blockData`、`blockFreeSQL`）与正向启用（`enableGit`、`enableTransports`）混在一起。管理员反复地把其中一方配错。
- 操作码环境变量（`SAP_ALLOWED_OPS`、`SAP_DISALLOWED_OPS`）与布尔开关重叠 —— 管理员可能因拼写错误而误封读取。
- 六个 scope 与安全的分类缺陷导致 `SAPLint.set_formatter_settings` 跳过写授权、`SAPTransport.check` 要求写权限，以及 `SAPManage.flp_list_*` 尽管是读操作却要求写权限。
- `readOnly=true` 并**没有**阻止传输或 git 变更（隐性安全缺口）。
- 仅 `admin` scope 反而给出**最严格**的安全配置（违反直觉）。

### 变更内容

#### 环境变量 —— 旧 → 新

| 旧（已移除）             | 新                                                            | 说明                                                    |
| ------------------------- | -------------------------------------------------------------- | -------------------------------------------------------- |
| `SAP_READ_ONLY`           | `SAP_ALLOW_WRITES`（取反）                                  | `SAP_READ_ONLY=true` → `SAP_ALLOW_WRITES=false`           |
| `SAP_BLOCK_DATA`          | `SAP_ALLOW_DATA_PREVIEW`（取反）                            | 同上                                                     |
| `SAP_BLOCK_FREE_SQL`      | `SAP_ALLOW_FREE_SQL`（取反）                                | 同上                                                     |
| `SAP_ENABLE_TRANSPORTS`   | `SAP_ALLOW_TRANSPORT_WRITES`                                   | 传输的**读取**现在始终可用                  |
| `SAP_ENABLE_GIT`          | `SAP_ALLOW_GIT_WRITES`                                         | Git 的**读取**现在始终可用                        |
| `SAP_ALLOWED_OPS`         | `SAP_DENY_ACTIONS`（按工具限定；参见[授权文档](authorization.md#高级拒绝动作)） | 操作码模型已移除            |
| `SAP_DISALLOWED_OPS`      | `SAP_DENY_ACTIONS`                                             | 同上                                                     |
| `ARC1_PROFILE`            | 各个独立的 `SAP_ALLOW_*` 开关（参见[授权文档](authorization.md#配方)中的配方） | 服务器端 profile 概念已移除 |
| `ARC1_API_KEY`（单个）   | `ARC1_API_KEYS="key:profile"`（仅多密钥）                 | Profile 名称：`viewer` / `developer` / `admin` 等    |

#### CLI 开关别名 —— 旧 → 新

与环境变量相同的映射，采用连字符形式：`--read-only` → `--allow-writes`（取反）；`--block-data` → `--allow-data-preview`（取反）；`--profile` → 已移除（请使用显式开关）；`--api-key` → `--api-keys="key:profile"`；`--allowed-ops` / `--disallowed-ops` → `--deny-actions`。

#### Scope 模型

新增两个 scope：`transports`、`git`。`admin` 现在在提取时**隐含所有其他 scope**（此前为最严格）。

#### xs-security.json（BTP）

`MCPDeveloper` 角色模板现在打包了 `[read, write, transports, git]`。请重新部署 MTA，
或用其对应路由的文件更新手工维护的服务：

```bash
cf update-service arc1-xsuaa -c xs-security.landscape.json
```

被分配到 `ARC-1 Developer` 角色集合的用户，会在相应的服务器开关启用时自动获得传输 scope 以及受管控的
abapGit 变更/出站 scope。gCTS 变更仍在 HTTP 之前被隔离，无法验证的 abapGit 动作会返回错误/不完整。如果你想
实现「有 developer 但无 CTS/Git」，请创建自己的角色模板，只引用 `[read, write]`。

### 迁移步骤

#### 本地 / Docker

1. 打开你的 `.env`。
2. 按上表替换每个旧环境变量。记住：`SAP_READ_ONLY`/`SAP_BLOCK_*` 开关的极性会翻转（`true` → `false`，反之亦然）。
3. 如果你用过 `ARC1_PROFILE`，请从新的 [.env.example](https://github.com/arc-mcp/arc-1/blob/main/.env.example) 中挑选对应的配方。
4. 如果你用过单个 `ARC1_API_KEY`，请改用 `ARC1_API_KEYS="your-key:admin"`（或选择一个受限的 profile）。
5. 如果你用过 `SAP_ALLOWED_OPS` / `SAP_DISALLOWED_OPS`，请查看[deny actions 文档](authorization.md#高级拒绝动作)以了解对应的 `SAP_DENY_ACTIONS`。
6. 启动服务器。它要么成功启动（并输出新的 `effective safety: ...` 日志行），要么针对你遗漏的某个 legacy 变量报错并给出迁移提示。

#### BTP Cloud Foundry

1. 更新仓库中的 `xs-security.json`（ARC-1 v0.7 版本中已完成）。
2. 对于由 MTA 管理的服务，请继续执行下面的完整 MTA 部署。对于手工维护的服务，请用其对应路由的 `xs-security.landscape.json` 更新；单靠服务更新无法从 `mta.yaml` 创建角色集合。
3. 执行完整的 MTA 部署：`npm run btp:build-deploy-ext`（或 `mbt build && cf deploy mta_archives/arc1-mcp_*.mtar -e mta-overrides.mtaext`）。如果你还没有 `mta-overrides.mtaext`，请先从受版本控制的 `mta-overrides.mtaext.example` 复制一份。基础 `mta.yaml` 有意不绑定目标；该扩展会保留现有的单目标名称，或显式启用 multi-target 模式。
4. 在 BTP Cockpit 中，验证当前检出版本的[预期角色集合](btp-administration.md#角色与用户管理)存在且包含当前角色。现有分配会保留，但单靠 `cf update-service` 无法从 `mta.yaml` 创建集合。请只有意地分配新增的集合；除非已获批准，否则请让 All Targets 保持未分配状态。
5. 用开发者用户测试：现在 `SAPTransport(action=check)` 应当对只有 read scope 的用户成功；`SAPTransport(action=create)` 应当对 `ARC-1 Developer` 中的用户成功。

### 调试新模型

- `arc1 config show` 会打印解析后的生效安全配置，并标注每个字段的来源。当某个开关的行为不符合预期时，运行它。
- 启动日志包含一行 `effective safety: writes=YES data=NO ...` 摘要，以及针对无效组合的 `WARN: config contradiction: ...` 行（例如 `allowTransportWrites=true` 与 `allowWrites=false` 同时出现）。
- 每个被拒绝的动作在错误中都会包含具体层级：「Insufficient scope」= 第 2 层；「allowWrites=false」= 第 1 层；「denied by server policy」= `SAP_DENY_ACTIONS`。

完整模型参见[授权与角色](authorization.md)文档。

---

## 更新之前

1. **查看变更内容** —— 先看带注释的[发布说明](release-notes.md)：每个版本都附带其影响和所需的处理（通常无需处理）。原始的 [CHANGELOG.md](https://github.com/arc-mcp/arc-1/blob/main/CHANGELOG.md) 和 [Releases 页面](https://github.com/arc-mcp/arc-1/releases) 列出了每一个合并的 PR。
2. **固定到具体版本** —— 在生产环境中，请使用精确的版本标签（例如 `:1.11.0`），绝不要用 `:latest`。这样可以避免意外升级。 <!-- x-release-please-version -->
3. **先测试** —— 先更新开发/预发实例，再更新生产环境。确认 MCP 客户端仍能连接，工具也按预期工作。
4. **升级后阅读启动时的认证行** —— 一个没有漂移的实例在升级前后会记录相同的 `auth: MCP=[...] SAP=[...]` 摘要。如果不同，说明升级改动了你未曾预期的东西。

---

## npx / npm

使用 `@latest` 可跟随 npm 当前的 latest 标签。不带版本限定的 `npx arc-1` 可能使用已有的本地安装。要固定版本：

<!-- x-release-please-start-version -->
```bash
# Latest
npx arc-1@latest

# Pinned
npx arc-1@1.11.0

# Global install
npm install -g arc-1@1.11.0
```
<!-- x-release-please-end -->

验证：

```bash
arc1 --version  # global installation; for npx, use the same exact version specifier you launch
```

如果你在 MCP 客户端配置中固定了版本，请更新 `args`：

<!-- x-release-please-start-version -->
```json
{ "command": "npx", "args": ["-y", "arc-1@1.11.0"] }
```
<!-- x-release-please-end -->

---

## Docker（独立运行）

<!-- x-release-please-start-version -->
```bash
# 1. Pull the new image
docker pull ghcr.io/arc-mcp/arc-1:1.11.0

# 2. Stop & remove the running container
docker stop arc1 && docker rm arc1

# 3. Start with the new image (same env vars / config)
docker run -d --name arc1 -p 8080:8080 \
  --env-file .env \
  ghcr.io/arc-mcp/arc-1:1.11.0

# 4. Verify
docker logs arc1 | head -20
curl -s http://localhost:8080/health  # process health; also verify a safe SAP read from your client
```
<!-- x-release-please-end -->

**停机时间：** 停止和启动之间会有短暂中断。对于单目标或 PP 部署，在反向代理（nginx / Traefik）后面放两个容器可以缩短停机时间；在健康检查和安全读取检查通过后再切换流量。Shared-Basic multi-target 模式要求恰好一个实例，不能使用这种方式。

**回滚：** 用兼容的配置启动上一个经过评审的镜像；请替换下面的占位符。HTTP 认证保留在 `.env` 中。

```bash
docker stop arc1 && docker rm arc1
docker run -d --name arc1 -p 8080:8080 --env-file .env "ghcr.io/arc-mcp/arc-1:<previous-reviewed-version>"
```

---

<a id="updating-on-btp"></a>

## BTP Cloud Foundry

请使用
[BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)中描述的、经过评审的 MTA 和客户 `.mtaext`。部署前请先确定 SAP
身份模式；它决定了进程重叠是否安全。

| 模式 | 更新策略 |
|---|---|
| 单目标 | 当发布说明和有状态操作测试允许时，可以使用滚动方式 |
| Multi-target，仅 PP | 当新旧版本兼容时，可以使用滚动方式 |
| Multi-target 且含任意共享 Basic Destination | **非滚动的停止/部署/启动；恰好一个进程** |
| 混合 multi-target PP + Basic | Basic 的限制约束整个应用 |

在重试一次失败或被中断的部署之前，请检查 `cf mta-ops`。此前处于活动状态或
`ERROR` 的操作，可能让非交互式部署在等待确认时看起来像是卡住了。
请只中止本 MTA 对应的操作 ID，然后重试经过评审的部署：

```bash
cf mta-ops --mta <mta-id>
cf deploy -i <operation-id> -a abort
```

不要用 `-f` 绕过这项检查：请先查看该操作，并确认中止它对目标空间是
安全的。在 Windows 上，卡住的 `cf.exe` 可能会留下仍在运行的 `multiapps.exe`
子进程。请只终止已识别的卡住的调用及其子进程，然后再重试；
结束本地进程本身并不会中止服务器端的操作。
默认的版本规则 `SAME_HIGHER` 已经允许同版本重新部署。
回滚到旧版本需要 `--version-rule ALL`；请查阅
`cf deploy --help` 以了解你安装的插件。

### 单目标或仅 PP 的 multi-target

```bash
git fetch origin
git checkout <reviewed-tag-or-commit>
npm ci
npm run btp:validate
npm run btp:build-deploy-ext
cf app arc1-mcp-server
cf logs arc1-mcp-server --recent
```

组织的发布流水线在兼容性测试之后，可能对这些模式使用滚动/蓝绿部署。
请验证每个进程看到的是同一个 multi-target 注册表修订版本，并把
所有进程都纳入 SAP 并发计算。

### Multi-target 共享 Basic

锁定/凭据生成防护是进程本地的。滚动或蓝绿替换会
临时让新旧进程同时运行，因此不被允许，即使期望的实例数是一个。请使用维护窗口：

```bash
cf stop arc1-mcp-server
git checkout <reviewed-tag-or-commit>
npm ci
npm run btp:validate
npm run btp:build-deploy-ext
cf scale arc1-mcp-server -i 1
cf start arc1-mcp-server
cf app arc1-mcp-server
```

常规的 MTA 部署可能已经启动了应用。最终检查必须显示恰好一个期望的且正在
运行的进程，然后客户端才能重新连接。不要传入滚动策略，也不要对该模式使用蓝绿
MTA 部署。

### 验证与回滚

对每种模式：

1. 在启动日志中确认进程健康状态和确切的已部署版本；
2. 在安全描述文件变更后，检查所有预期的 XSUAA 角色集合/角色；
3. 角色变更之后，使用新的应用登录并验证生效的访问权限，而不只是刷新令牌
   （[角色变更流程](multi-target-administration.md#角色变更与撤销)）；
4. 对于 multi-target，检查 Admin 的 `SAPTargets` 和注册表修订版本；以及
5. 用只读试点用户做一次安全读取 —— 标准访问用普通 Viewer，过滤访问用
   精确目标的集合 —— 并在过滤模式下测试对未授权活动目标的拒绝。请从 SAP 侧的证据确认 SAP 用户；仅凭 `SAPRead SYSTEM` 并不能作为证明
   （[验证后端身份](principal-propagation-setup.md#验证后端身份)）。

请保留上一个经过评审的 MTAR、`.mtaext` 和 DCR 签名密钥。回滚时采用与更新
相同的策略，并显式允许使用旧的归档：

```bash
cf deploy <previous-reviewed.mtar> -e <previous-reviewed.mtaext> --version-rule ALL
```

共享 Basic 的回滚同样是停止/部署/启动，并且必须以一个进程结束。参见 [BTP 管理](btp-administration.md#按身份模式划分的部署与扩缩容)。

### 在更新过程中保持 MCP 客户端登录状态

只要 **OAuth DCR 签名密钥不变**，更新镜像对已连接的 MCP 客户端就是无感的 —— 它们会保留缓存的 `client_id` 并自行重连。你的部署方式决定了这一点：

- **签名密钥保持稳定：** 缓存的无状态 DCR `client_id` 在重启、
  推送、重新暂存、cell 替换和横向扩展之后仍然有效。
- **签名方回退到 XSUAA `clientsecret`：** 轮换该密钥的 MTA 重新部署/重新绑定
  同样会使 DCR 客户端失效。
- **配置了专用的 `ARC1_DCR_SIGNING_SECRET`：** XSUAA 绑定轮换不再吊销
  DCR 客户端。只有在有意做全局吊销时才轮换专用密钥。

**为了让 MTA 重新部署也无缝，请一次性设置稳定的 DCR 签名密钥**（通过 `cf set-env`，它能在部署中保留下来）：

```bash
cf set-env arc1-mcp-server ARC1_DCR_SIGNING_SECRET "$(openssl rand -base64 48)"
cf set-env arc1-mcp-server ARC1_OAUTH_DCR_TTL_SECONDS 0
cf restage arc1-mcp-server
```

此后签名密钥不再跟随会轮换的 `clientsecret`，因此没有任何部署会让客户端注册失效。参见[稳定的 DCR 签名密钥](xsuaa-setup.md#稳定的-dcr-签名密钥推荐)。

不要把密钥放进 MTAR 或客户扩展中，也不要在支持材料中粘贴未脱敏的 `cf env` 输出。
重启行为和缓存影响仍然是按模式区分的；multi-target 要求
`ARC1_CACHE=none`。

---

## git clone（开发）

```bash
git pull origin main
npm ci
npm run build
npm start    # or: npm run dev
```

---

## 更新后的监控

在配置未变的情况下，每个版本的表现都应完全相同。请验证：

1. **启动日志** —— 错误、废弃警告，以及 `auth:` 摘要行
2. **工具列表** —— MCP 客户端能看到预期的工具
3. **基本操作** —— 一次 `SAPRead` 或 `SAPSearch` 成功
4. **认证流程** —— 如果使用 OIDC / XSUAA，请验证一次基于令牌的请求
5. **包范围** —— 向允许的包写入，并确认对不允许的包的写入被拒绝

---

## 发布节奏

通过 [release-please](https://github.com/googleapis/release-please) 自动化：

- `feat:` 提交 → 次要版本递增
- `fix:` 提交 → 补丁版本递增
- `feat!:` / `BREAKING CHANGE:` → 主版本递增
- `chore:` / `docs:` / `ci:` → 不发布

同时发布到 **npm**（`arc-1`）和 **GHCR**（`ghcr.io/arc-mcp/arc-1`）。
