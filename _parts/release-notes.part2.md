## 1.9.0 —— OAuth 注册策略与更清晰的审批

本次发布要求 `@arc-mcp/xsuaa-auth` 1.2.0 或更高版本。在启用下面的可选策略之前，
请先升级所有实例，然后在每个实例上配置相同的值。

| 变更 | 影响 | 措施 |
|---|---|---|
| DCR 返回地址白名单（[#1091](https://github.com/arc-mcp/arc-1/pull/1091)） | `ARC1_OAUTH_DCR_REDIRECT_URI_PATTERNS` / `--oauth-dcr-redirect-uri-patterns` 限制新注册以及现有 client ID 中的返回地址。不设置时保留默认准入规则；显式设置为空值则拒绝所有 DCR 回调。 | 按照[配置参考](configuration-reference.md#a4-xsuaa-oauth-btp)：允许目标客户端注册的所有回调，使用客户端自有的精确 BAS 回调，并避免部署模板中出现空值。 |
| 更清晰的审批页与指引（[#1091](https://github.com/arc-mcp/arc-1/pull/1091)、[#1092](https://github.com/arc-mcp/arc-1/pull/1092)） | 文案更短，目标详情更易读，支持键盘焦点和响应式样式。每一段新的授权流程仍然需要审批；令牌刷新不会重复审批。不存在同意豁免。 | 阅读[客户端审批](xsuaa-setup.md#client-approval)。只批准你在可信客户端中发起的连接；应用名称是自行声明的。 |
| 注册错误与审计（[#1091](https://github.com/arc-mcp/arc-1/pull/1091)） | 不允许的回调现在返回 `400 invalid_client_metadata`，而不是服务器错误。即使新策略未设置，带凭据或片段的回调 URL 也会被拒绝。拒绝会发出 `oauth_client_registration_rejected`。 | 修正不兼容的客户端回调。为 OAuth 生命周期事件收集 stderr/文件审计日志；BTP 审计日志落点不会转发它们。 |
| 依赖维护（[#1089](https://github.com/arc-mcp/arc-1/pull/1089)） | 将锁定的 `ip-address` 依赖更新到 10.7.4。 | 无。 |
| 一致的 include 读取拒绝（[#1094](https://github.com/arc-mcp/arc-1/pull/1094)） | `SAPRead.INCL` 可作为拒绝规则，同时也会阻止 FUGR include 展开，包括 `grep` 隐含的展开。普通的 FUGR 元数据读取仍然可用。 | 使用该拒绝规则的运维人员应预期展开后的 FUGR 读取会被拒绝。 |

**策略限制：** 手动 XSUAA 客户端使用单独的回调策略。收紧 DCR
白名单不会撤销访问令牌或刷新令牌。放宽它可以恢复此前被过滤的
回调；回滚到更旧的 ARC-1 版本会移除该限制。升级后，
请先检查正常的浏览器审批和 MCP 重连，再应用更窄的策略。

独立的 [node-forge 风险豁免](security-guide.md)仍然限定在
2026 年 10 月 28 日 00:00（Europe/Berlin）；本次发布并未修复该依赖问题。

## 1.8.0 —— OAuth 同意与限定范围的 SAP 工作流（2026-10-23）

XSUAA 运维人员：在恢复登录之前请先升级所有实例，并重启正在进行中的
登录。升级后请刷新你的 MCP 客户端工具列表。

| 变更 | 影响 | 措施 |
|---|---|---|
| OAuth 客户端审批（[#1088](https://github.com/arc-mcp/arc-1/pull/1088)） | 每一次新的浏览器授权流程都需要显式的客户端审批，包括已有的 SSO 会话和手动客户端。令牌刷新不会重复审批。已注册的 client ID 仍可使用。 | 阅读[客户端审批](xsuaa-setup.md#client-approval)，配置规范的公开 HTTPS `ARC1_PUBLIC_URL`（含任何路径前缀），并查看[代理与限流要求](xsuaa-setup.md#stateless-dcr)。 |
| 限定范围的多目标写入（[#1080](https://github.com/arc-mcp/arc-1/pull/1080)） | 固定的 strict-PP 路由支持单独启用的 CLAS/INTF 写入。聚合路由和共享 Basic 路由仍然不可变更。 | 按照[写入配置](multi-target-writes.md)：全局写入开关、destination 限制和精确的写入授权三者缺一不可。 |
| IDE 导航（[#1025](https://github.com/arc-mcp/arc-1/pull/1025)） | 新增 SAP ADT MCP 导航和可选的 Eclipse 链接，不改变源码/JSON 结果。 | 按照[IDE 集成](ide-integration.md)；Eclipse 链接需要显式配置。 |
| 直接包浏览（[#1081](https://github.com/arc-mcp/arc-1/pull/1081)） | 显式的 `packageScope="direct"` 列出有界的直接内容和直接子包，不做递归。完整性仍然未知。 | 在索引化的包搜索不可用时使用[直接模式](tools.md#sapread)；必要时按声明的 `objectType` 收窄。 |
| 表设置与预览（[#1087](https://github.com/arc-mcp/arc-1/pull/1087)、[#1074](https://github.com/arc-mcp/arc-1/pull/1074)） | `TABL/DTT` 可以更新原生的 `loggingEnabled`；即使 SAP 返回了前瞻行，TABLE_CONTENTS 仍会强制执行所请求的行数上限。 | 激活日志变更并检查 SAP 的 `rec/client` 设置；参见[技术设置](tools.md#technical-table-settings)。 |
| 诊断（[#1084](https://github.com/arc-mcp/arc-1/pull/1084)、[#1076](https://github.com/arc-mcp/arc-1/pull/1076)） | 网关 HTML 空白解析效率更高；包预检失败仍保留关于缺失元数据 API 的不确定性。 | 把未经验证的包视为未经验证，而不是它不存在的证据。 |
| Cloud Foundry 与 PP 会话（[#1082](https://github.com/arc-mcp/arc-1/pull/1082)、[#1086](https://github.com/arc-mcp/arc-1/pull/1086)） | CF 上传保留必需的已编译公共模块；单目标 Cloud Connector PP 复用有界的按用户会话，减少重复登录。 | 查看[会话与事件限制](security-guide.md)；多目标路由保留请求内传输。 |

**OAuth 升级说明：** `ARC1_OAUTH_DCR_ENABLED=false` 只禁用新的注册。
本次升级**不会**使现有的访问令牌或刷新令牌失效；任何事件响应相关的失效操作
都需要独立核实。独立的 [node-forge 风险豁免](security-guide.md)仍然
限定在 2026 年 10 月 28 日 00:00（Europe/Berlin）。

## 1.7.0 —— 应用数据、诊断与更安全的编写（2026-10-22）

刷新你的 MCP 客户端工具列表。现有的数据预览权限同样会启用下面的新数据动作；升级前请先查看这些退出选项。

| 变更 | 影响 | 措施 |
|---|---|---|
| 保存的文本与日志（[#1012](https://github.com/arc-mcp/arc-1/pull/1012)、[#1024](https://github.com/arc-mcp/arc-1/pull/1024)） | `SAPQuery.long_text` 读取已保存的经典 SAPscript 文本；`application_log` 按日志号读取 SLG1 消息。两者都需要数据预览权限和数据 scope；BTP ABAP 不支持。 | 若要排除其中之一，把 `SAPQuery.long_text` 或 `SAPQuery.application_log` 加入 `SAP_DENY_ACTIONS`。参见[数据动作](tools.md#sapquery)。 |
| 诊断（[#1020](https://github.com/arc-mcp/arc-1/pull/1020)、[#1029](https://github.com/arc-mcp/arc-1/pull/1029)、[#1019](https://github.com/arc-mcp/arc-1/pull/1019)） | 使用声明的条件过滤 dump；最多可对 20 个已存对象做语法检查。缺失的报表仍未检查。 | 检查不完整的结果；参见[语法批处理](tools.md#check-several-objects-for-syntax-errors)。 |
| 引用与传输评审（[#1026](https://github.com/arc-mcp/arc-1/pull/1026)、[#1022](https://github.com/arc-mcp/arc-1/pull/1022)、[#1008](https://github.com/arc-mcp/arc-1/pull/1008)） | 按包过滤的引用以及请求位置/代码片段；追加查找避免了无效的预检。传输 diff 保留缺失历史和非源码的缺口。 | 按照[有界评审](review-workflows.md)；空结果不能证明不存在。 |
| 源码与元数据读取（[#1037](https://github.com/arc-mcp/arc-1/pull/1037)、[#1017](https://github.com/arc-mcp/arc-1/pull/1017)） | 程序/include 读取支持有界的嵌套展开；缓存的 SRVB 元数据仍是有效 JSON。 | 请求 `expand_includes`；检查被省略的源码。 |
| ABAP 文档（[#1049](https://github.com/arc-mcp/arc-1/pull/1049)、[#1051](https://github.com/arc-mcp/arc-1/pull/1051)、[#1055](https://github.com/arc-mcp/arc-1/pull/1055)、[#1015](https://github.com/arc-mcp/arc-1/pull/1015)） | 类/方法编辑会替换所提供的文档，并在可见性变更时随之移动。FUNC 参数接受简短描述；KTD 父级描述变为可选。 | 用原语言编写功能文本；检查原生同步之前先激活。 |
| 激活与连通性（[#1050](https://github.com/arc-mcp/arc-1/pull/1050)、[#1046](https://github.com/arc-mcp/arc-1/pull/1046)、[#1043](https://github.com/arc-mcp/arc-1/pull/1043)） | 激活允许五分钟。有状态 CSRF 发现增加了兼容性重试；冷客户端启动减少了闲置的 SAP 会话。 | 超时/取消之后，重试前请检查非活动对象并刷新源码：完成情况不确定。 |
| 独立下载（[#1027](https://github.com/arc-mcp/arc-1/pull/1027)） | 可选的可执行文件为 Windows、Linux 和 macOS 打包了 Node.js。 | 校验和；查阅[未签名二进制、SQLite 与扩展限制](local-development.md)。 |
| 依赖与安装（[#1054](https://github.com/arc-mcp/arc-1/pull/1054)、[#1059](https://github.com/arc-mcp/arc-1/pull/1059)、[#1060](https://github.com/arc-mcp/arc-1/pull/1060)、[#1052](https://github.com/arc-mcp/arc-1/pull/1052)） | 更新 follow-redirects、Hono 及其 Node 适配器；记录 Windows 原生构建的变通方案。node-forge 公告仍未解决。 | 查看[10 月 28 日到期的豁免](security-guide.md)和[Windows 说明](local-development.md)。 |
| 测试证据（[#1013](https://github.com/arc-mcp/arc-1/pull/1013)、[#1016](https://github.com/arc-mcp/arc-1/pull/1016)、[#1058](https://github.com/arc-mcp/arc-1/pull/1058)） | 改进发布前置条件、拒绝回归测试和脱敏的 where-used 诊断。 | `none` |

## 1.6.0 —— 可选的目标访问与更安全的编写（2026-10-17）

没有新的强制设置；升级后请刷新你的 MCP 客户端工具列表。

| 变更 | 影响 | 措施 |
|---|---|---|
| 按用户的目标访问（[#677](https://github.com/arc-mcp/arc-1/pull/677)） | 在 BTP 多系统模式下，选择启用的 `ARC1_MULTI_TARGET_AUTHORIZATION=xsuaa-attribute` 会把读取者发现和调用限制到 IAM 分配的目标，而不是自动发现的 SAP 账户。默认的 `standard` 保持访问不变。 | 从[静态 XSUAA 角色](multi-target-authorization.md)开始；IAS 是可选的。 |
| BAdI 实现（[#939](https://github.com/arc-mcp/arc-1/pull/939)） | 创建、更新和删除 `ENHO/XHB`，包括过滤器。ABAP Cloud 需要已发布的 BAdI。 | 按照[BAdI 写入限制](tools.md#badi-implementation-writes-enho)。 |
| 表类型（[#963](https://github.com/arc-mcp/arc-1/pull/963)、[#966](https://github.com/arc-mcp/arc-1/pull/966)） | 在 ABAP Cloud 上编写表类型并设置内置的行长度/小数位。 | 激活后回读；[键限制](tools.md#table-type-updates)依然存在。 |
| 表管理（[#979](https://github.com/arc-mcp/arc-1/pull/979)、[#980](https://github.com/arc-mcp/arc-1/pull/980)） | 更新技术设置，并在 SAP 暴露相应接口时管理经典二级索引。 | 查看[设置](tools.md#technical-table-settings)和[索引激活限制](tools.md#classic-secondary-indexes)。 |
| API 可见性（[#967](https://github.com/arc-mcp/arc-1/pull/967)） | `apiVisibility` 显式选择云开发/关键用户可见性；省略则保留 SAP 的默认值。 | `none` |
| 文本池（[#965](https://github.com/arc-mcp/arc-1/pull/965)、[#976](https://github.com/arc-mcp/arc-1/pull/976)、[#977](https://github.com/arc-mcp/arc-1/pull/977)、[#978](https://github.com/arc-mcp/arc-1/pull/978)） | 类符号在 ABAP Cloud 上可用。写入会报告被移除的文本，避免不安全的重试/空保存草稿，并验证文本池激活。 | 在重试未经验证的保存之前，阅读[文本池恢复指引](tools.md#text-elements)。 |
| 源码与元数据读取（[#585](https://github.com/arc-mcp/arc-1/pull/585)、[#971](https://github.com/arc-mcp/arc-1/pull/971)、[#973](https://github.com/arc-mcp/arc-1/pull/973)、[#994](https://github.com/arc-mcp/arc-1/pull/994)） | 读取包含边界的源码窗口、SMBC 配置和仅 v1 的服务绑定元数据；精确查找能识别带装饰的名称。 | 为一个窗口同时提供 `lineStart` 和 `lineEnd`。 |
| 快速修复（[#995](https://github.com/arc-mcp/arc-1/pull/995)） | 保留建议的 URL/替换空白，并在评估之前拒绝缺失的类/接口。 | [评审并对差异做语法检查](tools.md#quickfix-workflow)；用 `SAPWrite` 保存。 |
| 修订版源码（[#998](https://github.com/arc-mcp/arc-1/pull/998)） | 在较旧的 SAP 系统上，修订版 feed 返回可用的源码 URL。 | `none` |
| 缺失程序的错误（[#1002](https://github.com/arc-mcp/arc-1/pull/1002)） | 在 NetWeaver 7.50 上，缺失程序会保留搜索指引，而不是给出无关的类 include 写入建议。 | `none` |
| 源码搜索能力（[#1006](https://github.com/arc-mcp/arc-1/pull/1006)） | 尽管出现了无关的用户授权失败，仍保留每个目标已确认的支持情况；被禁用的搜索会返回对象搜索指引。 | Basis 启用源码搜索后，重启 ARC-1；单目标实例还可以使用 `SAPManage action="probe"`。 |
| 旧版 ADT 响应（[#1007](https://github.com/arc-mcp/arc-1/pull/1007)） | 拒绝把空 HTML 当作数据/写入成功；在 CSRF 刷新后保留旧版媒体类型回退，并返回经 URI 确认的搜索名称。 | 在重试无效响应之前，回读已尝试的变更。原生 7.40 SP04 的确认仍待完成。 |
| 包列表（[#999](https://github.com/arc-mcp/arc-1/pull/999)） | 拒绝没有声明按包过滤搜索的系统，避免包结果中出现无关对象。 | 在受影响的系统上，使用名称/类型搜索或 SAP 原生的包浏览器。 |
| 查询结果（[#983](https://github.com/arc-mcp/arc-1/pull/983)、[#984](https://github.com/arc-mcp/arc-1/pull/984)） | 数据预览的单元格保留原生空白；SQL 使用 CRLF 分帧。报告者[已在 7.40 SP22 上验证 CRLF 修复](https://github.com/arc-mcp/arc-1/issues/955#issuecomment-6143358475)。 | 如果你的使用方需要去除空白，请显式裁剪单元格。 |
| 本地源码文件（[#981](https://github.com/arc-mcp/arc-1/pull/981)） | Codex 可以通过现有的 ARC-1 连接发送本地源码，无需模型转录。 | 使用[文件工作流](codex-file-source.md)。 |
| 更大的 HTTP 写入（[#972](https://github.com/arc-mcp/arc-1/pull/972)） | `ARC1_MAX_HTTP_REQUEST_BYTES` 允许从 100 KiB 可选地提高到最多 16 MiB。 | 提高之前请先查看[准入与内存限制](configuration-reference.md#http-request-bodies)。 |
| 文档与测试（[#997](https://github.com/arc-mcp/arc-1/pull/997)） | 澄清配置与安全指引；强化实时工作流检查与清理。 | `none` |
| 传输归属（[#1003](https://github.com/arc-mcp/arc-1/pull/1003)） | 重新分配会同时向旧版和较新的 CTS 处理器提供归属者，修复了 NetWeaver 7.50 上的空用户错误。 | `none` |
| BTP 测试夹具（[#1001](https://github.com/arc-mcp/arc-1/pull/1001)） | 让父级所属的表索引不进入独立创建夹具；记录 BTP 预览行数上限的注意事项。 | `none` |

已知的依赖风险：SAP SDK 依赖链中仍包含受
[GHSA-86w9-cpqp-85rv](https://github.com/advisories/GHSA-86w9-cpqp-85rv) 影响的 `node-forge`。部署前请重新核查该公告。
