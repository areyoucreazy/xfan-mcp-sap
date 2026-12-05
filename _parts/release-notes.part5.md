## 1.1.2 —— ATC 完整性遵循 SAP 的运行生命周期（2026-08-31）

| 变更 | 影响 | 措施 |
|---|---|---|
| 更正 ATC 完成证据（[#729](https://github.com/arc-mcp/arc-1/pull/729)） | ARC-1 会跟随 SAP 的异步 ATC 运行直到 `Completed`，而不是拿信息性计数器与可见发现做比较。结构化结果会暴露运行状态和完成证据。 | `none` —— 此前报告为不完整的运行现在可能成功完成。 |

## 1.1.1 —— 你得到的就是你要求的范围（2026-08-20）

| 变更 | 影响 | 措施 |
|---|---|---|
| 绑定已配置的 ATC 变式（[#708](https://github.com/arc-mcp/arc-1/pull/708)） | 省略 `variant` 现在会使用系统默认值；未知的变式会报错而不是回退到 `DEFAULT`。结果包含 `variant` 和 `variantSource`。 | 请为已存的 ATC 发现数量重新建立基线，因为更正后的变式可能改变结果。 |
| 不再轮询已结束的 ATC 工作列表（[#710](https://github.com/arc-mcp/arc-1/pull/710)） | 已结束的运行会立即返回。不完整的运行仍报告 `complete:false`，`arc1-cli atc` 仍以 `3` 退出。 | `none` |
| 对传输列表遵循 `user=*`（[#706](https://github.com/arc-mcp/arc-1/pull/706)） | `SAPTransport(action="list", user="*")` 现在返回所有可见的归属者，并保留 SAP 的排序。 | 列表会更大；用 `user=<name>` 收窄。 |

## 1.1.0 —— 一个诚实的 CLI，面向 SAP CI 工作流（2026-08-18）

CLI 现在与 MCP 服务器共用配置、认证、授权、安全和审计路径。

| 变更 | 影响 | 措施 |
|---|---|---|
| 加固 CLI 自动化（[#703](https://github.com/arc-mcp/arc-1/pull/703)） | 新增稳定的 `unittest`、`atc`、`diff` 和离线 `lint` 命令。退出码为 `0` 通过、`1` 评估/工具失败、`2` CLI/配置错误、`3` 证据不完整。不可用或不确定的 Git 操作不再报告成功。 | 在 CI 中固定版本，保留退出码，并把 `3` 视为不完整。移除 `SAPGit.commit` 的调用方。参见[更新 → v1.1.0](updating.md#v110-clici-hardening-compatibility-changes)。 |
| 新增传输源码 diff（[#671](https://github.com/arc-mcp/arc-1/pull/671)） | `arc1 diff` 和 `SAPTransport(diff)` 会比较请求的各个修订版（包括类 include），同时把非源码对象保留为清单。 | `none` |
| 为被 WAF 拦截的数据预览新增可选 gzip（[#694](https://github.com/arc-mcp/arc-1/pull/694)） | 只对受影响的数据预览请求体做 gzip；它不会放宽访问控制。 | 优先做有范围的 WAF 修复。如果无法做到且日志确认了问题，请设置 `SAP_GZIP_DATAPREVIEW_BODY=true`。 |
| 更正 ADT 源码搜索（[#683](https://github.com/arc-mcp/arc-1/pull/683)） | 源码搜索现在使用实时的 ADT 契约，并能区分服务被禁用与授权缺失。 | `none` |
| 更正 `TABLE_QUERY` 的 IN/NOT IN 指引（[#691](https://github.com/arc-mcp/arc-1/pull/691)） | ARC-1 会为逗号分隔的值加引号并转义。 | 传入 `values: "T000,T001"`，不要传已加引号的值。 |
| 修补传递依赖（[#672](https://github.com/arc-mcp/arc-1/pull/672)） | 更新 `fast-uri`、`ip-address`、`hono` 和 `postcss` 的修补版本。 | `none` |
| SAP 跳过语法检查时失败关闭（[#681](https://github.com/arc-mcp/arc-1/pull/681)） | `notProcessed` 响应现在返回 `checked:false`，而不是空的无错结果。 | 使用方必须同时检查 `checked` 和 `hasErrors`。 |
| 修复 CSRF/会话配对与 7.50 表函数（[#680](https://github.com/arc-mcp/arc-1/pull/680)、[#693](https://github.com/arc-mcp/arc-1/pull/693)） | Bearer 认证的请求会把令牌与其会话 cookie 保持在一起；CDS 表函数在 SAP_BASIS 750 上仍可写。 | `none` |

## 1.0.2 —— 补全 1.0.1 发布（2026-08-03）

该包与 1.0.1 完全相同。本次发布完成了 SBOM 和 MCP Registry 发布，并修复了
发布工作流的门禁（[#669](https://github.com/arc-mcp/arc-1/pull/669)）。无需任何操作。

## 1.0.1 —— 三处完全不可用的修复（2026-08-03）

如果你使用严格 schema 客户端、Windows 插件或 FLP 磁贴列表，请升级。

| 变更 | 影响 | 措施 |
|---|---|---|
| 接受不适用的 FUNC 元数据（[#665](https://github.com/arc-mcp/arc-1/pull/665)） | 修复 1.0.0 引入的回归问题：该版本拒绝了来自填满每个 schema 字段的客户端的所有 `SAPWrite` 调用。 | `none`；在 1.0.0 上，可设置 `ARC1_SCHEMA_NULLABLE_OPTIONALS=on` 作为变通方案。 |
| 在 Windows 上加载插件（[#662](https://github.com/arc-mcp/arc-1/pull/662)） | 不再让 POSIX 权限检查在启动时拒绝每一个 Windows 插件路径。 | `none` |
| 修复 FLP 磁贴列表（[#663](https://github.com/arc-mcp/arc-1/pull/663)） | 使用 Pages 关联，避免每次 `flp_list_tiles` 调用都产生 SAP 短 dump。 | `none` |
| 更正 CTS 传输检查（[#659](https://github.com/arc-mcp/arc-1/pull/659)） | 正确解析候选请求、锁和致命诊断；新增 `operation=create|modify`。传输创建仍然仅限 Workbench。 | `none` |

## 1.0.0 —— 语义化版本承诺、实验性多目标、有界工具结果（2026-07-31）

ARC-1 采用语义化版本，新增实验性的只读多目标路由，限制过大的工具结果，
并扩展 ABAP 编写能力。升级之前必须移除缓存预热设置。

| 变更 | 影响 | 措施 |
|---|---|---|
| 新增实验性多目标端点（[#579](https://github.com/arc-mcp/arc-1/pull/579)、[#628](https://github.com/arc-mcp/arc-1/pull/628)） | BTP CF 可以暴露固定的系统路由和聚合的 `/multi/mcp` 路由。该模式不可变更且默认关闭。 | 只有在阅读[多系统配置](multi-target-setup.md)和[多目标管理](multi-target-administration.md)之后，才设置 `ARC1_MULTI_TARGET_ENDPOINTS=true`。 |
| 限制工具结果并拒绝未知参数（[#583](https://github.com/arc-mcp/arc-1/pull/583)） | 为大结果添加上限和截断元数据，使传输列表默认只含头部，压缩 JSON，并拒绝未知的顶层工具参数。 | 修复会发送未知参数的调用方。需要传输对象列表时请传 `summary=false`。 |
| 移除缓存预热（[#573](https://github.com/arc-mcp/arc-1/pull/573)） | 移除全仓库范围的预热索引；相关使用现在查询 SAP 的实时索引。当已退役的设置残留时，ARC-1 会拒绝启动。 | 移除 `ARC1_CACHE_WARMUP`、`ARC1_CACHE_WARMUP_PACKAGES`、`--cache-warmup`、`--cache-warmup-packages` 和 `SAP_BTP_DESTINATIONS`。已有的 SQLite 源码缓存会自动迁移。 |
| 扩展 ABAP 编写（[#571](https://github.com/arc-mcp/arc-1/pull/571)、[#637](https://github.com/arc-mcp/arc-1/pull/637)、[#634](https://github.com/arc-mcp/arc-1/pull/634)、[#612](https://github.com/arc-mcp/arc-1/pull/612)、[#604](https://github.com/arc-mcp/arc-1/pull/604)） | 新增 `edit_unit`、FUGR 结构 include CRUD、功能模块处理元数据以及 DTDC/DSFD 支持。 | `none` |
| 新增 UIAD 读取与 ATC 变式发现（[#642](https://github.com/arc-mcp/arc-1/pull/642)、[#611](https://github.com/arc-mcp/arc-1/pull/611)） | 新增 `SAPRead type="UIAD"` 和 `SAPDiagnose action="atc_variants"`；服务端驱动类型受发现机制控制。 | `none` |
| 改进 OAuth 发现与部署身份（[#632](https://github.com/arc-mcp/arc-1/pull/632)、[#606](https://github.com/arc-mcp/arc-1/pull/606)） | 在 OIDC 模式下发布 RFC 9728 元数据并新增 `ARC1_SERVER_NAME`。 | 为多个实例设置唯一的服务器名称。如果发现返回 `AADSTS9010010`，Entra ID 用户可能需要 `SAP_OIDC_DISCOVERY=false`。 |
| 启用应用对应用的主体传播（[#605](https://github.com/arc-mcp/arc-1/pull/605)） | 允许 `OAuth2JWTBearer` 令牌交换，同时保留用户身份和现有的授权限制。 | 重新部署 MTA；手动服务应应用其路由专属的 `xs-security.landscape.json`。 |
| 改进运行时与协议可靠性（[#638](https://github.com/arc-mcp/arc-1/pull/638)、[#639](https://github.com/arc-mcp/arc-1/pull/639)、[#646](https://github.com/arc-mcp/arc-1/pull/646)、[#648](https://github.com/arc-mcp/arc-1/pull/648)、[#613](https://github.com/arc-mcp/arc-1/pull/613)、[#631](https://github.com/arc-mcp/arc-1/pull/631)、[#601](https://github.com/arc-mcp/arc-1/pull/601)） | 修复 PP 对象创建、启动时的工具列表、类 include 传输写入、AUnit 告警解析、递归的发布对账、cookie 重载以及浏览器 MCP 预检。 | `none` |
| 新增链路追踪与发布 SBOM（[#641](https://github.com/arc-mcp/arc-1/pull/641)、[#633](https://github.com/arc-mcp/arc-1/pull/633)、[#625](https://github.com/arc-mcp/arc-1/pull/625)） | 转发入站的 W3C 追踪上下文、记录 agent 身份、发布 npm 依赖 SBOM，并监控 AppRouter 依赖。 | `none` |

新增配置：`ARC1_SERVER_NAME`、`ARC1_MULTI_TARGET_ENDPOINTS`、
`ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH`、`SAP_OIDC_DISCOVERY`、`SAP_OIDC_SCOPES` 和
`ARC1_MCP_HTTP_RATE_LIMIT`。默认值仍具有限制性；参见[配置](configuration-reference.md)。

主要的工具面变更：`SAPWrite.edit_unit`；DTDC、DSFD 和 UIAD 类型；`SAPDiagnose.atc_variants`；
`SAPActivate.group`；结果上限；`/multi/mcp` 上的 `SAPTargets`；紧凑 JSON 结果；以及 MCP 服务器指令。

完整升级清单：[更新 → v1.0](updating.md#v10-upgrading-from-09x)。

## 0.9 版本线 —— 从 ADT 工具面到可部署的托管服务（2026-05-08 → 2026-07-13）

`0.9` 版本线扩展了编写能力、诊断、部署选项和安全边界。该表格只保留
用户可见的要点和措施；每一项合并的变更请见 [CHANGELOG.md](https://github.com/arc-mcp/arc-1/blob/main/CHANGELOG.md)。

| 版本 | 日期 | 要点 | 措施 |
|---|---|---|---|
| 0.9.27 | 2026-07-13 | 仅发布流程修复（[#568](https://github.com/arc-mcp/arc-1/pull/568)）。 | `none` |
| 0.9.26 | 2026-07-13 | 新增 `authorization_trace`；HTTP 默认返回最小化错误；`ARC1_CACHE=auto` 现在使用内存而非 SQLite（[#560](https://github.com/arc-mcp/arc-1/pull/560)、[#552](https://github.com/arc-mcp/arc-1/pull/552)、[#557](https://github.com/arc-mcp/arc-1/pull/557)）。 | 若需要持久化，请设置 `ARC1_CACHE=sqlite`。授权追踪需要数据访问权限。 |
| 0.9.25 | 2026-07-02 | 新增类文本符号编辑；DCR client ID 默认不再过期（[#541](https://github.com/arc-mcp/arc-1/pull/541)、[#540](https://github.com/arc-mcp/arc-1/pull/540)）。 | 在 BTP 上设置稳定的 `ARC1_DCR_SIGNING_SECRET`。 |
| 0.9.24 | 2026-06-30 | 修复未正确终止的 `add_method` 声明，并移除不兼容的 MCPB 签名块（[#539](https://github.com/arc-mcp/arc-1/pull/539)、[#537](https://github.com/arc-mcp/arc-1/pull/537)）。 | 如果某个宿主拒绝了 MCPB，请重新下载。 |
| 0.9.23 | 2026-06-29 | 启用 BTP ABAP 对象/包创建、diff 标签以及激活后的最新读取（[#522](https://github.com/arc-mcp/arc-1/pull/522)、[#534](https://github.com/arc-mcp/arc-1/pull/534)）。 | 使用常规的云子包，不要用 `$TMP` 或 `ZLOCAL` 结构包。 |
| 0.9.22 | 2026-06-26 | 新增 S/4HANA Public Cloud、`SAPContext.structure`、`odata_perf.clientWaitMs`，并默认使用可移植 schema（[#524](https://github.com/arc-mcp/arc-1/pull/524)、[#526](https://github.com/arc-mcp/arc-1/pull/526)）。 | 仅对经过测试的严格 schema 客户端设置 `ARC1_SCHEMA_NULLABLE_OPTIONALS=on`。 |
| 0.9.21 | 2026-06-25 | 强制要求 HTTP 认证和严格 PP；加固安全；新增 TTYP、API 发布、RAP 扩展、FUGR include、覆盖率、性能/追踪诊断以及传输预检查（[#487](https://github.com/arc-mcp/arc-1/pull/487)）。 | 配置 HTTP 认证。快速修复需要 `write`；`odata_perf` 需要数据访问权限；传输发布之前先激活对象。 |
| 0.9.20 | 2026-06-22 | 新增默认关闭的 UI 控制台和受控的非 ADT 插件写入，以及 SKTD 支持（[#485](https://github.com/arc-mcp/arc-1/pull/485)、[#474](https://github.com/arc-mcp/arc-1/pull/474)）。 | 仅在确有需要时启用 UI 或原始插件写入；先审计插件。 |
| 0.9.19 | 2026-06-18 | 抽出 XSUAA/PP 认证，新增 `Custom_*` 插件，并校验三位数的 SAP client（[#456](https://github.com/arc-mcp/arc-1/pull/456)、[#454](https://github.com/arc-mcp/arc-1/pull/454)）。 | 把 client 补齐到三位数；只启用经过审计的插件。 |
| 0.9.18 | 2026-06-16 | 新增源码 diff 和仅头部的传输列表；减少探测日志噪音（[#445](https://github.com/arc-mcp/arc-1/pull/445)、[#448](https://github.com/arc-mcp/arc-1/pull/448)）。 | `none` |
| 0.9.17 | 2026-06-15 | 新增 `SAPTransport.remove_object`；修复通过 Cloud Connector 的条件请求（[#432](https://github.com/arc-mcp/arc-1/pull/432)、[#440](https://github.com/arc-mcp/arc-1/pull/440)）。 | `none` |
| 0.9.16 | 2026-06-12 | 在方法手术之前初始化类测试 include（[#429](https://github.com/arc-mcp/arc-1/pull/429)）。 | `none` |
| 0.9.15 | 2026-06-12 | 新增一步式 Claude 安装，并让空的环境变量值回退到安全默认值（[#425](https://github.com/arc-mcp/arc-1/pull/425)、[#427](https://github.com/arc-mcp/arc-1/pull/427)）。 | 审查那些有意传入空值的部署。 |
| 0.9.14 | 2026-06-11 | 强制 SRVB 包门禁，隔离 PP 缓存，加固 grep 正则，并修复 MSAG 语言元数据（[#394](https://github.com/arc-mcp/arc-1/pull/394)）。 | `none` |
| 0.9.13 | 2026-06-09 | 限制结果上限，并加固 abapGit、OAuth 重定向和传输删除（[#388](https://github.com/arc-mcp/arc-1/pull/388)）。 | `none` |
| 0.9.12 | 2026-06-09 | 新增服务端驱动对象和 CDS 测试用例；补上 scope/包/授权缺口并修复布尔解析（[#356](https://github.com/arc-mcp/arc-1/pull/356)、[#352](https://github.com/arc-mcp/arc-1/pull/352)、[#363](https://github.com/arc-mcp/arc-1/pull/363)）。 | 为 30 天刷新令牌设置重新应用 `xs-security.json`。数据读取仍需要 `data` scope。 |
| 0.9.11 | 2026-06-05 | 新增 SAP_BASIS 816 兼容性，并让较新的 ABAP 语法不再阻塞写入（[#350](https://github.com/arc-mcp/arc-1/pull/350)）。 | `none` |
| 0.9.10 | 2026-06-05 | 在带安全 scope 的客户端中保留 TABL 写入 URL 缓存（[#335](https://github.com/arc-mcp/arc-1/pull/335)）。 | `none` |
| 0.9.9 | 2026-06-04 | 新增扩展的 FUGR 读取、传输目标、正确的 ATC 变式绑定和已配置的主语言（[#341](https://github.com/arc-mcp/arc-1/pull/341)、[#339](https://github.com/arc-mcp/arc-1/pull/339)、[#336](https://github.com/arc-mcp/arc-1/pull/336)）。 | 如果创建的对象必须使用其他主语言，请检查 `SAP_LANGUAGE`。 |
| 0.9.8 | 2026-06-01 | 修复 VS Code 中的 XSUAA OAuth state 处理（[#325](https://github.com/arc-mcp/arc-1/pull/325)）。 | `none` |
| 0.9.7 | 2026-05-30 | 新增类段手术、对象 grep、`TABLE_QUERY`、包子树规则和无头 BTP 用户令牌交换（[#307](https://github.com/arc-mcp/arc-1/pull/307)、[#316](https://github.com/arc-mcp/arc-1/pull/316)、[#309](https://github.com/arc-mcp/arc-1/pull/309)）。 | `TABLE_QUERY` 需要数据访问权限。基于层级的包 scope 请用 `ZFOO/**`。 |
| 0.9.6 | 2026-05-27 | 新增分层限流并修复 DDIC 路由（[#276](https://github.com/arc-mcp/arc-1/pull/276)）。 | 多用户部署可选设置 `ARC1_RATE_LIMIT`。 |
| 0.9.5 | 2026-05-11 | 新增 TADIR 查找源码模式、延迟批量激活、稳定的 DCR 密钥和正确的 RAP include 位置（[#270](https://github.com/arc-mcp/arc-1/pull/270)、[#267](https://github.com/arc-mcp/arc-1/pull/267)）。 | `db`/`both` 查找需要 `sql`；在 BTP 上设置 `ARC1_DCR_SIGNING_SECRET`。 |
| 0.9.4 | 2026-05-10 | 新增本地类方法编辑、RAP 实现生成、结构化 FUNC 参数、TADIR 查找、对象状态诊断和发布覆盖（[#261](https://github.com/arc-mcp/arc-1/pull/261)、[#260](https://github.com/arc-mcp/arc-1/pull/260)）。 | 仅当探测结果不正确时才设置 `SAP_ABAP_RELEASE`。 |
| 0.9.3 | 2026-05-09 | 新增 FUGR/FUNC 写入和 Viewer+SQL XSUAA 角色集合（[#251](https://github.com/arc-mcp/arc-1/pull/251)、[#246](https://github.com/arc-mcp/arc-1/pull/246)）。 | 为新的角色集合重新应用 `xs-security.json`。 |
| 0.9.2 | 2026-05-08 | 仅发布流程（[#244](https://github.com/arc-mcp/arc-1/pull/244)）。 | `none` |
| 0.9.1 | 2026-05-08 | 修复描述和 XML 实体；从 Docker 运行时移除 npm（[#242](https://github.com/arc-mcp/arc-1/pull/242)、[#240](https://github.com/arc-mcp/arc-1/pull/240)）。 | 不要指望运行时镜像里有 `npm`。 |
| 0.9.0 | 2026-05-08 | 移除臆造的 ADT 别名，把 `STRU` 合并进 `TABL`，并把 `FTG2` 重命名为 `FEATURE_TOGGLE`（[#223](https://github.com/arc-mcp/arc-1/pull/223)、[#219](https://github.com/arc-mcp/arc-1/pull/219)、[#224](https://github.com/arc-mcp/arc-1/pull/224)）。 | 使用规范类型：`FUGR/FF`、`VIEW/DV`、`TRAN/T`、`TABL`、`FEATURE_TOGGLE` 和 `MSAG`。 |
