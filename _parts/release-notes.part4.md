### 你应预期的更严格保护

类、元数据和 RAP 编辑更好地保留已有草稿。空源码更新和无效的
方法可见性变更会被拒绝。有些调用即使没有写入结果现在也需要加锁。
参见[编辑行为](tools.md#sapwrite)和[RAP 限制](tools.md#rap-handler-scaffolding)。

- **表类型：** 不要仅为绕过拒绝而提供 `rowType`——那会把定义重置为
  标准表/键。请用 ADT/SE11 保留不受支持的设置。参见 [TTYP 更新](tools.md#table-type-updates)。
- **未确认的结果：** 所请求的版本、表子类型和删除都必须得到确认。
  重试之前请检查拒绝原因或不完整的结果。参见[读取版本](tools.md#active-vs-inactive-source)
  和[服务端驱动的写入](tools.md#server-driven-object-writes)。
- **扩展 POST 失败：** 重试之前请先确认业务结果；失败并不能证明
  什么都没发生。参见[重试行为](extensions.md#writing-non-adt-odataicf)。

其他修复改进了 XML/错误处理、被阻止源码的检查、功能组传输、
Windows 路径、依赖和测试工具。[变更日志](https://github.com/arc-mcp/arc-1/blob/main/CHANGELOG.md)
列出每一项变更；[授权](authorization.md#cost-and-what-this-is-not)和
[诊断](log-analysis.md)解释它们的运行要求。

??? note "完整变更清单"
    按结果分组；PR 链接提供实现和评审历史。

    **编辑与写入安全**

    - 类手术在 SAP 锁下读取当前草稿。（[#845](https://github.com/arc-mcp/arc-1/pull/845)）
    - 可选的源码哈希能发现过期编辑；空更新和不安全的 FUNC 回退会被拒绝。（[#853](https://github.com/arc-mcp/arc-1/pull/853)）
    - 元数据更新和 RAP 脚手架保留加锁前所做的变更。（[#879](https://github.com/arc-mcp/arc-1/pull/879)、[#857](https://github.com/arc-mcp/arc-1/pull/857)）
    - 在安全的情况下，TTYP 更新会保留被省略的描述和行类型。（[#891](https://github.com/arc-mcp/arc-1/pull/891)）
    - 支持继承的接口方法；无效的重定义可见性变更会被拒绝。（[#900](https://github.com/arc-mcp/arc-1/pull/900)、[#902](https://github.com/arc-mcp/arc-1/pull/902)、[#903](https://github.com/arc-mcp/arc-1/pull/903)）
    - FORM/MODULE 插入避免替换整个程序或 include。（[#880](https://github.com/arc-mcp/arc-1/pull/880)）
    - 表/结构写入会重新检查子类型并拒绝未经验证的路径。（[#873](https://github.com/arc-mcp/arc-1/pull/873)、[#874](https://github.com/arc-mcp/arc-1/pull/874)）
    - 服务端驱动的删除遵循声明的预检查，并在之后验证对象确实不存在。（[#847](https://github.com/arc-mcp/arc-1/pull/847)）
    - 扩展暴露经过评审的读取，并报告不确定的 POST/执行结果，不做瞬态重放。（[#886](https://github.com/arc-mcp/arc-1/pull/886)、[#887](https://github.com/arc-mcp/arc-1/pull/887)）

    **工具、读取与结果**

    - 只读语法检查接受已有对象或建议的源码。（[#855](https://github.com/arc-mcp/arc-1/pull/855)）
    - 应用日志、作业目录和作业模板获得仓库读/写支持。（[#876](https://github.com/arc-mcp/arc-1/pull/876)）
    - 锁对象获得读取、写入、批量创建和激活能力。（[#877](https://github.com/arc-mcp/arc-1/pull/877)）
    - 功能组 grep 搜索有界的 include 展开。（[#889](https://github.com/arc-mcp/arc-1/pull/889)、[#888](https://github.com/arc-mcp/arc-1/pull/888)）
    - 增强读取使用正确的钩子和旧版 BAdI 端点。（[#901](https://github.com/arc-mcp/arc-1/pull/901)）
    - 显式的服务端驱动读取版本会被核验；hyperfocused 调用接受版本。（[#846](https://github.com/arc-mcp/arc-1/pull/846)、[#856](https://github.com/arc-mcp/arc-1/pull/856)）
    - 泛用的服务端驱动调用使用已注册的对象路由。（[#849](https://github.com/arc-mcp/arc-1/pull/849)）
    - 被阻止源码的血缘检查使用活动目录，并覆盖池化/集群表。（[#848](https://github.com/arc-mcp/arc-1/pull/848)、[#863](https://github.com/arc-mcp/arc-1/pull/863)）
    - 传输检查/历史能解析功能模块和组所属的 include。（[#576](https://github.com/arc-mcp/arc-1/pull/576)）
    - SAP XML 文本只解码一次，避免元数据更新被双重转义。（[#890](https://github.com/arc-mcp/arc-1/pull/890)）
    - 格式错误的 SAP 错误不再让解析停滞；诊断有所改进，同时 abapGit 保护敏感细节。（[#893](https://github.com/arc-mcp/arc-1/pull/893)、[#894](https://github.com/arc-mcp/arc-1/pull/894)）

    **运维、依赖与测试**

    - 出站 SAP 请求拥有可配置的 User-Agent。（[#859](https://github.com/arc-mcp/arc-1/pull/859)、[#796](https://github.com/arc-mcp/arc-1/issues/796)）
    - 配置的日志级别开始生效；SAP 授权指引得到更正。（[#816](https://github.com/arc-mcp/arc-1/pull/816)）
    - 共享 HTTP 登录会被复用；CSRF 诊断改进了会话排障。（[#871](https://github.com/arc-mcp/arc-1/pull/871)、[#860](https://github.com/arc-mcp/arc-1/pull/860)）
    - 可选的 AppRouter URI、HTTP 和日志依赖已更新。（[#882](https://github.com/arc-mcp/arc-1/pull/882)、[#897](https://github.com/arc-mcp/arc-1/pull/897)）
    - 服务端 IP 地址与 URI 依赖得到修正。（[#883](https://github.com/arc-mcp/arc-1/pull/883)、[#899](https://github.com/arc-mcp/arc-1/pull/899)、[#898](https://github.com/arc-mcp/arc-1/pull/898)）
    - Windows 策略路径和测试排除项接受平台路径格式。（[#598](https://github.com/arc-mcp/arc-1/pull/598)、[#599](https://github.com/arc-mcp/arc-1/pull/599)）
    - 评测对话保留工具调用 ID 并正确对结果分组。（[#854](https://github.com/arc-mcp/arc-1/pull/854)）
    - 集成清理会一并删除互相引用的 DDLS 夹具。（[#872](https://github.com/arc-mcp/arc-1/pull/872)）

## 1.4.0 —— CDS 类型、更安全的写入与诊断（2026-09-23）

新增 CDS 类型编写、扩展报表执行以及分页的 ST22 诊断。
BTP/XSUAA 运维人员在部署前应阅读 [1.4.0 升级指引](updating.md#xsuaa-callback-hardening)。

| 变更 | 影响 | 措施 |
|---|---|---|
| CDS 类型编写（[#832](https://github.com/arc-mcp/arc-1/pull/832)） | 通过现有的服务端驱动引擎新增受发现机制控制的 `DRTY` 读取、创建、源码更新、删除和激活；已在 SAP_BASIS 758 和 816 上验证。 | 使用普通的 `define type` 源码，保存后激活。阅读 [SDO 限制与删除指引](tools.md#server-driven-object-writes)。 |
| 扩展报表执行（[#829](https://github.com/arc-mcp/arc-1/pull/829)） | 扩展可以调用 `ctx.run.programRun(name)` 运行活动的经典 ABAP 报表并返回其列表输出。不支持选择参数和变式。 | 可选：需要 `SAP_ALLOW_PLUGIN_EXECUTE=true`、`SAP_ALLOW_WRITES=true` 以及一个 `write` scope 的工具；参见[扩展](extensions.md)。 |
| XSUAA 重定向 URI（[#813](https://github.com/arc-mcp/arc-1/pull/813)） | `xs-security.json` 不再列出 XSUAA 现在会在 `cf create-service` 和 `cf update-service` 时拒绝的 `cursor://` 和 `vscode://` 重定向 URI（`Malformed redirect URIs detected`）。ARC-1 中的 IDE 回调校验保持不变。 | MTA：重新构建并重新部署。手动 XSUAA：在创建或更新服务之前从完整的 landscape 描述符中移除这些条目；保留其他设置。 |
| OAuth 回调加固（[#678](https://github.com/arc-mcp/arc-1/pull/678)） | XSUAA 回调被限制到你的部署。使用共享手动 client ID 的客户端不能再重定向到任意的 CF/BAS 租户。 | 在完整部署之前遵循[升级表](xsuaa-setup.md#upgrading-an-existing-deployment)：注册自定义的公开回调，保留已有的 UI 路由，并对自定义 CF/BAS 客户端使用 DCR。 |
| 连通性会话复用（[#807](https://github.com/arc-mcp/arc-1/pull/807)） | 整个有状态 SAP 操作（包括收尾请求）都保持同一个 Connectivity 代理客户端，避免客户端过早释放导致这些写入期间出现 `Service cannot be reached`。 | 升级已部署的服务器；无需更改配置。 |
| 服务端驱动的 where-used（[#809](https://github.com/arc-mcp/arc-1/pull/809)） | `SAPNavigate(action="references")` 现在会为 `DSFD` 等服务端驱动类型查询正确的对象 URI，避免程序查找带来的误导性空结果。 | `none` |
| 较旧的 ADT 后端（[#828](https://github.com/arc-mcp/arc-1/pull/828)） | 认证/CSRF 引导可回退到旧版发现。空的或异常的 CTS 响应现在会给出解释性错误，而不是声称没有传输或请求缺失。 | 无需更改配置。使用方必须处理 CTS 错误；引导成功并不等于在旧后端上支持每个工具。 |
| 过程式编辑 lint（[#597](https://github.com/arc-mcp/arc-1/pull/597)） | 在既未探测也未配置 release 时，`edit_unit` 对查找和写入前 lint 都使用解析器支持的上限，避免误拒未改动的现代语法。显式 release 和自定义 lint 设置仍然适用。 | `none`；参见 [lint 配置](configuration-reference.md)。 |
| 发布失败诊断（[#795](https://github.com/arc-mcp/arc-1/pull/795)） | 服务绑定发布失败后，不会因瞬态错误自动重放。有界的只读状态检查有助于解释发布是否成功；它不会修复或重新发布。 | 在采取进一步行动之前检查返回的状态。现有的 403 令牌刷新一次性重放保持不变。 |
| 未确认的创建（[#830](https://github.com/arc-mcp/arc-1/pull/830)） | 在结果含糊的瞬态失败之后，仓库、包、传输和 FLP 的创建不再自动重放。错误会说明该对象可能已经存在。 | 重复创建之前先读取或搜索该对象；报告的错误不能证明什么都没保存。 |
| 并发的过程式编辑（[#831](https://github.com/arc-mcp/arc-1/pull/831)） | `edit_unit` 在 SAP 锁下读取可编辑源码，保留草稿以及加锁前已完成的变更。类方法和类定义手术不在此次修复范围内。 | `none` |
| 有界的 ST22 历史（[#835](https://github.com/arc-mcp/arc-1/pull/835)） | dump 读取可以窗口化并分页获取超出 SAP 100 条响应上限的 feed，并报告覆盖范围限制。 | 检查返回的完整性和续接信息；参见[诊断](tools.md#sapdiagnose)。 |
| 并发的 HTTP 测试（[#836](https://github.com/arc-mcp/arc-1/pull/836)） | 本地测试让每个请求使用自己的服务器，避免测试之间端口互相干扰。生产行为没有变化。 | `none` |

## 1.3.0 —— CI、更安全的写入与运行时修复（2026-09-17）

新增质量门禁、有界关系、更安全的编写以及更清晰的部分结果证据。默认值
无需更改配置。

| 变更 | 影响 | 措施 |
|---|---|---|
| BTP 审计日志（[#802](https://github.com/arc-mcp/arc-1/pull/802)） | 恢复 mTLS 投递，并在优雅关闭时刷新待处理记录。 | 如果已启用，请验证 [X.509 绑定](btp-cloud-foundry-deployment.md#optional-btp-audit-log-sink)和投递。 |
| 运行时清理（[#803](https://github.com/arc-mcp/arc-1/pull/803)、[#806](https://github.com/arc-mcp/arc-1/pull/806)） | 有状态写入会关闭 SAP 会话。缓存的 BTP HTTP 304 响应不再导致服务器终止。 | 升级之后，移除任何 `ARC1_CACHE=none` 变通方案。 |
| SAP 7.50 数据策略（[#800](https://github.com/arc-mcp/arc-1/pull/800)） | 使用 `SAP_BLOCKED_DATA_SOURCES` 时，缺少所需血缘元数据的目标会以 `DATA_POLICY_UNAVAILABLE` 拒绝该读取；查询不会被执行。 | 更新枚举拒绝码的规则；绝不要通过清空黑名单来变通。 |
| ATC 与包 CI（[#772](https://github.com/arc-mcp/arc-1/pull/772)、[#779](https://github.com/arc-mcp/arc-1/pull/779)） | ATC 接受最多 20 个对象并给出明确的覆盖范围。`atc_ci` 和无害的 `unittest_ci` 会把关包集合；缺失或不完整的证据无法通过。 | 对象批次要求 `complete:true`；CI 相关内容见 [CLI 指南](cli-guide.md)。 |
| 更安全的写入（[#788](https://github.com/arc-mcp/arc-1/pull/788)、[#789](https://github.com/arc-mcp/arc-1/pull/789)、[#790](https://github.com/arc-mcp/arc-1/pull/790)） | 批次会在创建前校验全部输入。批量激活和 UIAD 写入会区分已确认的保存与未知结果，并把错误附加到受影响的对象上。 | 重试前检查结果；对 UIAD，先读取保留的描述符。 |
| 仓库发现（[#769](https://github.com/arc-mcp/arc-1/pull/769)、[#786](https://github.com/arc-mcp/arc-1/pull/786)、[#787](https://github.com/arc-mcp/arc-1/pull/787)） | 搜索遵循 `objectType`；包读取报告限制和未知的完整性。实验性的 `SAPNavigate.relations` 增加有界的实时关系。 | 不要把结果当作完整清单；查看[关系限制](live-relations.md)。 |
| KTD、文本池与 DTEL（[#749](https://github.com/arc-mcp/arc-1/pull/749)、[#750](https://github.com/arc-mcp/arc-1/pull/750)、[#766](https://github.com/arc-mcp/arc-1/pull/766)、[#768](https://github.com/arc-mcp/arc-1/pull/768)、[#774](https://github.com/arc-mcp/arc-1/pull/774)） | KTD 更新会合并被寻址的节点和短文本，并提供 `dryRun` 预览。程序/功能组文本池可写，部分 DTEL 更新会保留已存的元数据。 | 从 `SAPRead` 复制 KTD 节点名称；替换文本池的某一部分之前先读取它。 |
| SQL 与错误隐私（[#785](https://github.com/arc-mcp/arc-1/pull/785)、[#804](https://github.com/arc-mcp/arc-1/pull/804)） | 长的自由 SQL 会被安全地按行换行。`ARC1_MINIMAL_ERRORS` 还会脱敏已分类的 SQL 失败和内部黑名单拒绝。 | `none` |

**验证限制：** BTP UIAD 写入、BTP 包 CI 以及成功的本地部署 ATC CI 仍未
端到端验证。不完整的结果仍视为失败。

## 1.2.0 —— 有界的数据访问与部署加固（2026-09-03）

本次发布限制了数据预览的内存占用，新增可选的数据源黑名单，识别直连
系统，修复本地类的方法读取，并修补了可选的 BTP AppRouter。

| 变更 | 影响 | 措施 |
|---|---|---|
| 订阅 ARC-1 Updates 通讯 | 重大版本、升级和安全更新将通过邮件推送。 | [订阅 ARC-1 Updates](newsletter.md)。 |
| 限制数据预览内存（[#739](https://github.com/arc-mcp/arc-1/pull/739)） | 默认每次工具调用的数据预览响应体上限为 2 MiB，每个进程最多两个并发数据结果；`SAPQuery.maxRows` 上限为 10,000。超限结果返回 `DATA_RESPONSE_TOO_LARGE` 且不返回部分行，CF Node 的 old-space 现在随实例内存伸缩。 | 审查批处理和文件使用方。优先使用更少的行和列。要提高上限，请按 [RAM 容量表](btp-administration.md#data-preview-ram-sizing)同时规划内存和两个数据结果设置；Docker/直接推送部署还必须同步调整其数值型 `NODE_OPTIONS` 限制。 |
| 新增实验性数据源黑名单（[#740](https://github.com/arc-mcp/arc-1/pull/740)） | `SAP_BLOCKED_DATA_SOURCES` 可以拒绝精确的表或 CDS 实体，包括解析出的血缘。它只会收窄现有访问，并在启用时增加元数据请求。格式错误的 `TABLE_QUERY` 标识符现在会被拒绝。 | 默认 `none`。启用之前请阅读[授权与角色](authorization.md#experimental-data-source-blocklist)，并测试元数据访问和延迟。 |
| 识别直连系统（[#735](https://github.com/arc-mcp/arc-1/pull/735)） | `ARC1_SYSTEM_LABEL` / `--system-label` 为 MCP 指令添加一个单目标系统标签。在多目标模式下会被忽略。 | 可选：当客户端隐藏 `ARC1_SERVER_NAME` 时，设置一个稳定的标签，例如 `ERP production (read-only)`。 |
| 修复本地类的方法读取（[#744](https://github.com/arc-mcp/arc-1/pull/744)） | `SAPRead(type="CLAS", method=...)` 现在会为本地方法选择实现类或测试类 include。显式的 `include` 仍然优先。 | `none` |
| 修补可选的 BTP AppRouter（[#738](https://github.com/arc-mcp/arc-1/pull/738)） | 移除 `arc1-ui-router` 中一条认证前即可触发拒绝服务的路径。AppRouter 现在要求 Node.js 22.12 或更新版本；MCP 服务器未受影响。 | 如果你使用 `mta-ui-approuter.mtaext`，请重新构建并重新部署 MTAR。否则 `none`。 |
