# 发布说明

用本页查看每次发布的影响和需要采取的措施。完整的 PR 列表见
[CHANGELOG.md](https://github.com/arc-mcp/arc-1/blob/main/CHANGELOG.md)。

迁移相关见[更新](updating.md)，配置项见[配置](configuration-reference.md)，
MCP 工具面见[工具参考](tools.md)。

## 如何阅读本页

- **变更** —— 用户可见的变更，链接到对应的 PR。
- **影响** —— 对运维人员或工具使用者的影响。
- **措施** —— 需要做什么；`none` 表示无需任何操作。

ARC-1 从 `1.0` 起遵循[语义化版本](https://semver.org/)。默认关闭的实验性功能
（目前是[多目标模式](multi-target-setup.md)）仍可能在次要版本中发生变化。

从 `1.0.0` 起以及每个 `0.9` 版本都单独列出。`0.1`–`0.8` 做了汇总，其中重要的
`0.7.0` 授权迁移保留在下方。

<!-- Prefer a main-bound PR; use the release branch only for final preparation after its inputs land.
     release-please rebuilds that branch from main with `force: true`, so a commit added there is
     lost the next time a feat:/fix: merges. See .claude/commands/release-notes.md. -->

## 1.11.0 —— 安全修复、RAP 服务生成器与更多对象类型（2026-11-22）

为安全修复而升级。在 XSUAA 部署上，请为每位用户安排一次全新的 MCP 登录，
重命名 `SAPQuery` 使用方中的 `totalRows`，并刷新你的 MCP 客户端工具列表。

### 安全与升级措施

| 变更 | 影响 | 措施 |
|---|---|---|
| 安全修复（[692b8d4](https://github.com/arc-mcp/arc-1/commit/692b8d46c2fa905e6488456f587bf3f26f25065c)，GHSA-r7hv-jxhp-8xh8） | 精心构造的 `SAPDiagnose` dump 或 trace `id` 可能指向 SAP 系统上的其他 ADT 路径。现在 id 被编码为单一路径段，点号段会被拒绝。 | 升级。 |
| XSUAA OAuth 代理（[#1228](https://github.com/arc-mcp/arc-1/pull/1228)、[#1243](https://github.com/arc-mcp/arc-1/pull/1243)） | 刷新令牌与签发它的客户端绑定；此前签发的令牌会被拒绝。 | 在恢复 OAuth 流量之前升级所有实例。参见[该迁移](updating.md#xsuaa-认证-121-refresh-token-迁移)。 |
| SQL 结果（[#1225](https://github.com/arc-mcp/arc-1/pull/1225)） | 自由 SQL 最多返回 `maxRows` 行。`totalRows` 现在是 `sapReportedTotalRows`，属于诊断值；`rowLimitReached` 表示已达到上限。 | 在使用方中重命名该字段。 |
| 审计日志（[#1246](https://github.com/arc-mcp/arc-1/pull/1246)、[#1280](https://github.com/arc-mcp/arc-1/pull/1280)） | 源码文本及类似的内容参数在每个审计落点中只以长度出现。多目标 HTTP 边界上的拒绝会写入一个 `mcp_route_denied` 事件。 | 调整匹配过参数摘录的日志查询。 |
| AMDP 探测（[#1222](https://github.com/arc-mcp/arc-1/pull/1222)） | `SAPManage` 的特性输出不再包含 `amdp`；AMDP 的读写保持不变。 | 移除 `SAP_FEATURE_AMDP` 和 `--feature-amdp`；它们会被忽略并给出警告。 |

细节见[v1.11.0 升级说明](updating.md#v1110-重命名的结果字段与审计内容)。

### 新增

| 变更 | 影响 | 措施 |
|---|---|---|
| RAP 服务生成器（[#1279](https://github.com/arc-mcp/arc-1/pull/1279)） | `SAPWrite action="generate"` 在表上运行 SAP 自带的生成器，一次调用即创建完整的 UI 或 Web API 服务。在 SAP_BASIS 7.50 上不可用。 | 先以 `dryRun=true` 运行。参见[RAP 服务生成器](tools.md#rap-服务生成器)。 |
| 更多对象类型（[#1131](https://github.com/arc-mcp/arc-1/pull/1131)、[#1130](https://github.com/arc-mcp/arc-1/issues/1130)、[#1128](https://github.com/arc-mcp/arc-1/pull/1128)、[#1127](https://github.com/arc-mcp/arc-1/issues/1127)、[#1154](https://github.com/arc-mcp/arc-1/pull/1154)） | 读写 API 包及其分配（`SOD1`、`SOD2`，本地部署）、SAP 对象类型与节点类型（`RONT`、`NONT`）；写入 `SMBC`。 | 在其根 `NONT` 之前先激活 `RONT`。 |
| 源码编辑（[#1223](https://github.com/arc-mcp/arc-1/pull/1223)、[#1275](https://github.com/arc-mcp/arc-1/pull/1275)） | `SAPWrite action="edit_content"` 替换 `PROG`、`INCL` 或 `TABL` 中一处完全匹配的文本。表和结构支持 `format="editable"` 读取与 `expectedSourceHash`。 | 先以 `format="editable"` 读取并传入其哈希。拒绝 `SAPWrite.update` 并不意味着拒绝 `edit_content`。 |
| 服务绑定（[#1199](https://github.com/arc-mcp/arc-1/pull/1199)、[#1270](https://github.com/arc-mcp/arc-1/pull/1270)） | `SAPRead type="SRVB" include="service_info"` 返回 OData 版本、发布状态、URL 和实体集。其他 `include` 值会被拒绝。 | 无 |
| 传输与日志（[#1268](https://github.com/arc-mcp/arc-1/pull/1268)、[#1047](https://github.com/arc-mcp/arc-1/issues/1047)、[#1250](https://github.com/arc-mcp/arc-1/pull/1250)） | `SAPTransport create` 接受 `requestType="W"` 以创建 Customizing 请求（7.50 上不可用）。`SAPQuery application_log` 可按严重级别过滤。 | 无 |
| 固定的多目标写入（[#1226](https://github.com/arc-mcp/arc-1/pull/1226)、[3fef4d4](https://github.com/arc-mcp/arc-1/commit/3fef4d4ab660daf4c441fba58f4d42ead7880161)） | 固定的主体传播路由通过单目标处理器提供 `SAPWrite` 与激活，不再仅限于类和接口源码。 | 在授予写权限前先查阅[固定写入](multi-target-writes.md)。 |
| 访问控制（[#1244](https://github.com/arc-mcp/arc-1/pull/1244)、[#1283](https://github.com/arc-mcp/arc-1/pull/1283)、[#1234](https://github.com/arc-mcp/arc-1/pull/1234)） | SAP BTP Cloud Foundry 上的可选客户端 IP 白名单。`SAP_DENY_ACTIONS` 可按精确的 `Custom_<name>` 拒绝插件工具。通过本地 SAML bearer issuer 实现不经 BTP 的实验性按用户 SAP 身份。 | 全部默认关闭。参见[白名单限制](security-guide.md#客户端-ip-白名单sap-btp-cloud-foundry需显式启用)、[扩展](extensions.md)和[本地 SSO](local-sso-experimental.md)。 |

### 修复

| 变更 | 影响 | 措施 |
|---|---|---|
| 包白名单（[#1259](https://github.com/arc-mcp/arc-1/pull/1259)、[#1257](https://github.com/arc-mcp/arc-1/issues/1257)） | `ZFOO/**` 之类的子树规则沿对象的超包链生效。在宽松规则下需要一分钟以上的写入，现在不到一秒即可完成。 | 无 |
| 发现（[#1258](https://github.com/arc-mcp/arc-1/pull/1258)、[#1256](https://github.com/arc-mcp/arc-1/issues/1256)、[#1265](https://github.com/arc-mcp/arc-1/pull/1265)、[#1260](https://github.com/arc-mcp/arc-1/issues/1260)、[#1271](https://github.com/arc-mcp/arc-1/pull/1271)） | 当调用方的发现结果与启动用户的不同，或 SAP 省略媒体类型时，服务端驱动的类型和表设置不再被拒绝。通信目标（`COTA`）在 SAP BTP 上可读。 | 无 |
| 消息类（[#1229](https://github.com/arc-mcp/arc-1/pull/1229)、[#1233](https://github.com/arc-mcp/arc-1/pull/1233)、[#1255](https://github.com/arc-mcp/arc-1/pull/1255)、[#1254](https://github.com/arc-mcp/arc-1/issues/1254)、[#1267](https://github.com/arc-mcp/arc-1/pull/1267)、[#1269](https://github.com/arc-mcp/arc-1/pull/1269)） | `batch_create` 会保存所提供的消息，不再在 SAP BTP 上失败。无效的名称和消息号在调用 SAP 之前即被拒绝。`deleteMessages` 在更新时删除单条消息。 | 无 |
| 更清晰的错误（[#1276](https://github.com/arc-mcp/arc-1/pull/1276)、[#1277](https://github.com/arc-mcp/arc-1/pull/1277)、[#1272](https://github.com/arc-mcp/arc-1/issues/1272)、[#1278](https://github.com/arc-mcp/arc-1/pull/1278)、[#1249](https://github.com/arc-mcp/arc-1/pull/1249)、[#1264](https://github.com/arc-mcp/arc-1/pull/1264)、[#1262](https://github.com/arc-mcp/arc-1/issues/1262)、[#1266](https://github.com/arc-mcp/arc-1/pull/1266)、[#1261](https://github.com/arc-mcp/arc-1/issues/1261)） | 表激活失败时会给出字段及其行列位置。SAP 连接失败会显示原因，例如 `ERR_TLS_CERT_ALTNAME_INVALID`。对 7.50 表语法检查和未找到重复项、`FUGR` 按功能模块名读取、不支持的 `batch_create` 类型都给出更清晰的答复。 | 在 7.50 上，重新读取刚创建的对象前请等待 60 秒。 |
| Cookie 提取（[#1284](https://github.com/arc-mcp/arc-1/pull/1284)） | `arc1-cli extract-cookies` 能在 Linux 上找到浏览器，接受位于 Windows 驱动器根目录的 cookie 文件，并删除其临时浏览器配置文件。 | 无 |

**新增配置**

- `ARC1_ALLOWED_CLIENT_IPS` / `--allowed-client-ips` —— 默认为空（关闭）。
- `SAP_PP_SAML_*` —— 实验性的本地 SAML bearer issuer；在配置之前不生效。
- `SAP_DENY_ACTIONS` —— 也接受 `Custom_<name>`；若该插件工具未加载，启动会失败。

**工具面变更**

- `SAPWrite`：新增动作 `generate`（配合 `generator`）和 `edit_content`；类型 `SOD1`、`SOD2`、`SMBC`、`RONT`、`NONT`；`TABL` 支持 `expectedSourceHash`；MSAG 更新支持 `deleteMessages`。
- `SAPRead`：类型 `SOD1`、`SOD2`、`RONT`、`NONT`；`SRVB` 支持 `include="service_info"`；`TABL` 支持 `format="editable"`。
- `SAPActivate`：类型 `RONT`、`NONT`。
- `SAPTransport`：`create` 支持 `requestType`（`K`、`W`）。
- `SAPQuery`：`applicationLog.severities`、`sapReportedTotalRows`、`rowLimitReached`。

## 1.10.1 —— 更可靠的 SAP 读取与编辑（2026-11-07）

不需要新增配置。这个补丁改进了现有的 SAP 读取与编辑。

| 变更 | 影响 | 措施 |
|---|---|---|
| 会话与受限读取（[#1187](https://github.com/arc-mcp/arc-1/pull/1187)、[#1195](https://github.com/arc-mcp/arc-1/pull/1195)） | 在没有实时有状态操作时，轮换过的 cookie 文件会在 CSRF 引导之前被读取。受响应大小限制的读取仍能从 SAP 较旧的发现端点获取令牌。 | 用 `SAP_COOKIE_FILE` 获取刷新的 cookie；内联 cookie 字符串仍需重启。 |
| 类增强（[#1197](https://github.com/arc-mcp/arc-1/pull/1197)、[#1204](https://github.com/arc-mcp/arc-1/pull/1204)） | `SAPRead CLAS` 的扩展摘要获得五秒而非两秒。在 SAP 758 上，`SAPRead CLAS extensions="sources"` 使用当前生效的生成修订版，而不再使用会失败的通用增强序列化器。技术与运行时开关的适用性仍然未知。 | 如果源码报告 `class_source_release_unknown`，请运行 `SAPManage(action="probe")` 后重试，或在单目标部署上设置 `SAP_ABAP_RELEASE`。 |
| 直接读取增强（[#1208](https://github.com/arc-mcp/arc-1/pull/1208)） | `SAPRead ENHO` 避免了在 SAP 758 上可能崩溃的元数据请求，必要时会使用当前生效的生成源码。 | 在 758 上，除读取权限外还需允许仓库搜索权限，BAdI 同样如此。如果 ENHO 读取报告未知的 SAP release，请运行 `SAPManage(action="probe")` 后重试，或在单目标部署上设置 `SAP_ABAP_RELEASE`。 |
| include 搜索（[#1205](https://github.com/arc-mcp/arc-1/pull/1205)） | `INCL` 与 `FUGR/I` 搜索能找到 SAP 类型过滤器漏掉的功能组 include。 | 如果出现 1000 候选警告，请收窄查询；大范围扫描独立 include 请用 `PROG/I`。 |
| ABAP 编辑（[#1203](https://github.com/arc-mcp/arc-1/pull/1203)、[#1201](https://github.com/arc-mcp/arc-1/pull/1201)） | 写入前的 lint 接受有效的 `GET PERMISSIONS`。`add_unit` 现在接受包围单个 FORM/MODULE 块的整行注释包装，并逐字写入。 | 对于 `edit_unit`，请把标记保留在块内。 |
| 旧式删除（[#1192](https://github.com/arc-mcp/arc-1/pull/1192)） | 程序/功能组删除会先验证 SAP 是否暴露文本池支持，再决定走哪条旧式路径。 | 在该 API 不存在的地方，请到 SAP GUI 中检查非活动的文本草稿；ARC-1 无法检查它们。 |

CI 现在把新激活的 where-used 诊断与必需检查分开；这并不能修复
SAP 的索引行为（[#1188](https://github.com/arc-mcp/arc-1/pull/1188)）。

## 1.10.0 —— 安全修复与 SAP 兼容性（2026-11-03）

替换独立可执行文件，查阅 [HTTP 升级指引](updating.md#v1100-http-请求校验)，
并刷新你的 MCP 客户端工具列表。

| 变更 | 影响 | 措施 |
|---|---|---|
| HTTP 校验（[#1184](https://github.com/arc-mcp/arc-1/pull/1184)、[#1185](https://github.com/arc-mcp/arc-1/pull/1185)） | MCP POST 要求请求体为可解析的 JSON。压缩过的 JSON/表单请求返回 415，OAuth 也一样。 | 发送未压缩的请求体；MCP 使用 `Content-Type: application/json`。 |
| 扩展发现（[#1143](https://github.com/arc-mcp/arc-1/pull/1143)、[#1158](https://github.com/arc-mcp/arc-1/pull/1158)、[#1146](https://github.com/arc-mcp/arc-1/pull/1146)、[#1145](https://github.com/arc-mcp/arc-1/pull/1145)） | 源码读取会附加有界的扩展上下文；缺少结果并不能证明不存在。 | 只看源码请用 `extensions="none"`。参见[覆盖范围](tools.md#扩展发现)。 |
| 聚焦读取（[#1144](https://github.com/arc-mcp/arc-1/pull/1144)、[#1124](https://github.com/arc-mcp/arc-1/pull/1124)） | 新的 `methodView="signature"` 从类自身的主源码返回一个声明；增强回退会说明来源与缺口。 | 不要把 `method` 与 `format="structured"` 组合使用；继承来的签名请从其接口/父类读取。 |
| 元数据与上下文（[#1141](https://github.com/arc-mcp/arc-1/pull/1141)、[#1100](https://github.com/arc-mcp/arc-1/pull/1100)、[#1157](https://github.com/arc-mcp/arc-1/pull/1157)、[#1078](https://github.com/arc-mcp/arc-1/pull/1078)） | 本地部署 SHLP 的部分读取、保留的键 include、更少的伪依赖，以及更广的经典文本兼容性。 | SHLP 覆盖仍然不完整。 |
| 数据过滤器（[#1150](https://github.com/arc-mcp/arc-1/pull/1150)） | 读取类型会拒绝它们并不支持的过滤器。 | 使用 TABLE_QUERY 的 `where`/`columns` 做可移植的过滤。 |
| ATC（[#1118](https://github.com/arc-mcp/arc-1/pull/1118)、[#1137](https://github.com/arc-mcp/arc-1/pull/1137)、[#1171](https://github.com/arc-mcp/arc-1/pull/1171)、[#1140](https://github.com/arc-mcp/arc-1/pull/1140)） | 单对象 `atc` 需要类型/名称；`url` 会被拒绝。已知的本地部署目标拒绝 `atc_ci`；未启动的运行返回不完整的证据。 | 在本地部署上把 `atc` 与 DEVC 搭配使用；重试前先检查不完整的运行。 |
| 功能模块（[#1162](https://github.com/arc-mcp/arc-1/pull/1162)、[#1164](https://github.com/arc-mcp/arc-1/pull/1164)、[#1165](https://github.com/arc-mcp/arc-1/pull/1165)、[#1168](https://github.com/arc-mcp/arc-1/pull/1168)） | 保留的参数类型、感知组的语法检查，以及更清晰的部分创建恢复。 | 修复前先读取已有对象；不要重复创建。 |
| include 与锁（[#1166](https://github.com/arc-mcp/arc-1/pull/1166)、[#1151](https://github.com/arc-mcp/arc-1/pull/1151)） | 更清晰的组指引；未经核实的锁持有者仍视为未知。 | 提供 `group`；不确定时检查 CTS。 |
| dump 与变式（[#1103](https://github.com/arc-mcp/arc-1/pull/1103)、[#1120](https://github.com/arc-mcp/arc-1/pull/1120)、[#1172](https://github.com/arc-mcp/arc-1/pull/1172)） | 7.50 的 dump 详情使用 feed 摘要；列表窗口和不可用变式的错误更清晰。 | 旧 dump 或缺失的变量值请用 ST22。 |
| 特性探测（[#1181](https://github.com/arc-mcp/arc-1/pull/1181)、[#1126](https://github.com/arc-mcp/arc-1/pull/1126)） | 网关故障仍视为未知；MIME 协商仍按资源区分。 | 单目标启动中断：`SAPManage(action="probe")` 或重启。重启可刷新已完成的局部探测。 |
| 写入前 lint（[#1119](https://github.com/arc-mcp/arc-1/pull/1119)、[#1169](https://github.com/arc-mcp/arc-1/pull/1169)） | 更好的类型上下文和解析器上限指引。 | 为绕过解析器限制而重写之前，先验证 SAP 接受的代码。 |
| 依赖与可执行文件（[#1102](https://github.com/arc-mcp/arc-1/pull/1102)、[#1129](https://github.com/arc-mcp/arc-1/pull/1129)、[#1155](https://github.com/arc-mcp/arc-1/pull/1155)、[#1114](https://github.com/arc-mcp/arc-1/pull/1114)、[#1183](https://github.com/arc-mcp/arc-1/pull/1183)） | 修补的依赖、退役的 Forge 异常，以及经过验证的内嵌 Node。 | [替换可执行文件](local-development.md#单文件可执行程序无需-nodejs无需-node_modules)；更新宿主机 Node 并不会修补它们。对 npm/CF/Docker/MCPB，请在这些主要版本线上验证 Node **22.23.4+**、**24.22.1+** 或 **26.12.1+**。[重新暂存 CF](btp-administration.md#变更与重启矩阵) 时使用更新的 buildpack，或拉取/重建 Docker。 |

## 1.9.0 —— OAuth 注册策略与更清晰的审批

本次发布要求 `@arc-mcp/xsuaa-auth` 1.2.0 或更高版本。在启用下面的可选策略之前，
请先升级所有实例，然后在每个实例上配置相同的值。

| 变更 | 影响 | 措施 |
|---|---|---|
| DCR 返回地址白名单（[#1091](https://github.com/arc-mcp/arc-1/pull/1091)） | `ARC1_OAUTH_DCR_REDIRECT_URI_PATTERNS` / `--oauth-dcr-redirect-uri-patterns` 限制新注册以及现有 client ID 中的返回地址。不设置时保留默认准入规则；显式设置为空值则拒绝所有 DCR 回调。 | 按照[配置参考](configuration-reference.md#a4-xsuaa-oauthbtp)：允许目标客户端注册的所有回调，使用客户端自有的精确 BAS 回调，并避免部署模板中出现空值。 |
| 更清晰的审批页与指引（[#1091](https://github.com/arc-mcp/arc-1/pull/1091)、[#1092](https://github.com/arc-mcp/arc-1/pull/1092)） | 文案更短，目标详情更易读，支持键盘焦点和响应式样式。每一段新的授权流程仍然需要审批；令牌刷新不会重复审批。不存在同意豁免。 | 阅读[客户端审批](xsuaa-setup.md#客户端批准)。只批准你在可信客户端中发起的连接；应用名称是自行声明的。 |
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
| OAuth 客户端审批（[#1088](https://github.com/arc-mcp/arc-1/pull/1088)） | 每一次新的浏览器授权流程都需要显式的客户端审批，包括已有的 SSO 会话和手动客户端。令牌刷新不会重复审批。已注册的 client ID 仍可使用。 | 阅读[客户端审批](xsuaa-setup.md#客户端批准)，配置规范的公开 HTTPS `ARC1_PUBLIC_URL`（含任何路径前缀），并查看[代理与限流要求](xsuaa-setup.md#无状态-dcr)。 |
| 限定范围的多目标写入（[#1080](https://github.com/arc-mcp/arc-1/pull/1080)） | 固定的 strict-PP 路由支持单独启用的 CLAS/INTF 写入。聚合路由和共享 Basic 路由仍然不可变更。 | 按照[写入配置](multi-target-writes.md)：全局写入开关、destination 限制和精确的写入授权三者缺一不可。 |
| IDE 导航（[#1025](https://github.com/arc-mcp/arc-1/pull/1025)） | 新增 SAP ADT MCP 导航和可选的 Eclipse 链接，不改变源码/JSON 结果。 | 按照[IDE 集成](ide-integration.md)；Eclipse 链接需要显式配置。 |
| 直接包浏览（[#1081](https://github.com/arc-mcp/arc-1/pull/1081)） | 显式的 `packageScope="direct"` 列出有界的直接内容和直接子包，不做递归。完整性仍然未知。 | 在索引化的包搜索不可用时使用[直接模式](tools.md#sapread)；必要时按声明的 `objectType` 收窄。 |
| 表设置与预览（[#1087](https://github.com/arc-mcp/arc-1/pull/1087)、[#1074](https://github.com/arc-mcp/arc-1/pull/1074)） | `TABL/DTT` 可以更新原生的 `loggingEnabled`；即使 SAP 返回了前瞻行，TABLE_CONTENTS 仍会强制执行所请求的行数上限。 | 激活日志变更并检查 SAP 的 `rec/client` 设置；参见[技术设置](tools.md#技术表设置)。 |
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
| 诊断（[#1020](https://github.com/arc-mcp/arc-1/pull/1020)、[#1029](https://github.com/arc-mcp/arc-1/pull/1029)、[#1019](https://github.com/arc-mcp/arc-1/pull/1019)） | 使用声明的条件过滤 dump；最多可对 20 个已存对象做语法检查。缺失的报表仍未检查。 | 检查不完整的结果；参见[语法批处理](tools.md#批量检查多个对象的语法错误)。 |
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
| BAdI 实现（[#939](https://github.com/arc-mcp/arc-1/pull/939)） | 创建、更新和删除 `ENHO/XHB`，包括过滤器。ABAP Cloud 需要已发布的 BAdI。 | 按照[BAdI 写入限制](tools.md#badi-实现写入enho)。 |
| 表类型（[#963](https://github.com/arc-mcp/arc-1/pull/963)、[#966](https://github.com/arc-mcp/arc-1/pull/966)） | 在 ABAP Cloud 上编写表类型并设置内置的行长度/小数位。 | 激活后回读；[键限制](tools.md#表类型更新)依然存在。 |
| 表管理（[#979](https://github.com/arc-mcp/arc-1/pull/979)、[#980](https://github.com/arc-mcp/arc-1/pull/980)） | 更新技术设置，并在 SAP 暴露相应接口时管理经典二级索引。 | 查看[设置](tools.md#技术表设置)和[索引激活限制](tools.md#经典二级索引)。 |
| API 可见性（[#967](https://github.com/arc-mcp/arc-1/pull/967)） | `apiVisibility` 显式选择云开发/关键用户可见性；省略则保留 SAP 的默认值。 | `none` |
| 文本池（[#965](https://github.com/arc-mcp/arc-1/pull/965)、[#976](https://github.com/arc-mcp/arc-1/pull/976)、[#977](https://github.com/arc-mcp/arc-1/pull/977)、[#978](https://github.com/arc-mcp/arc-1/pull/978)） | 类符号在 ABAP Cloud 上可用。写入会报告被移除的文本，避免不安全的重试/空保存草稿，并验证文本池激活。 | 在重试未经验证的保存之前，阅读[文本池恢复指引](tools.md#文本元素)。 |
| 源码与元数据读取（[#585](https://github.com/arc-mcp/arc-1/pull/585)、[#971](https://github.com/arc-mcp/arc-1/pull/971)、[#973](https://github.com/arc-mcp/arc-1/pull/973)、[#994](https://github.com/arc-mcp/arc-1/pull/994)） | 读取包含边界的源码窗口、SMBC 配置和仅 v1 的服务绑定元数据；精确查找能识别带装饰的名称。 | 为一个窗口同时提供 `lineStart` 和 `lineEnd`。 |
| 快速修复（[#995](https://github.com/arc-mcp/arc-1/pull/995)） | 保留建议的 URL/替换空白，并在评估之前拒绝缺失的类/接口。 | [评审并对差异做语法检查](tools.md#quickfix-工作流)；用 `SAPWrite` 保存。 |
| 修订版源码（[#998](https://github.com/arc-mcp/arc-1/pull/998)） | 在较旧的 SAP 系统上，修订版 feed 返回可用的源码 URL。 | `none` |
| 缺失程序的错误（[#1002](https://github.com/arc-mcp/arc-1/pull/1002)） | 在 NetWeaver 7.50 上，缺失程序会保留搜索指引，而不是给出无关的类 include 写入建议。 | `none` |
| 源码搜索能力（[#1006](https://github.com/arc-mcp/arc-1/pull/1006)） | 尽管出现了无关的用户授权失败，仍保留每个目标已确认的支持情况；被禁用的搜索会返回对象搜索指引。 | Basis 启用源码搜索后，重启 ARC-1；单目标实例还可以使用 `SAPManage action="probe"`。 |
| 旧版 ADT 响应（[#1007](https://github.com/arc-mcp/arc-1/pull/1007)） | 拒绝把空 HTML 当作数据/写入成功；在 CSRF 刷新后保留旧版媒体类型回退，并返回经 URI 确认的搜索名称。 | 在重试无效响应之前，回读已尝试的变更。原生 7.40 SP04 的确认仍待完成。 |
| 包列表（[#999](https://github.com/arc-mcp/arc-1/pull/999)） | 拒绝没有声明按包过滤搜索的系统，避免包结果中出现无关对象。 | 在受影响的系统上，使用名称/类型搜索或 SAP 原生的包浏览器。 |
| 查询结果（[#983](https://github.com/arc-mcp/arc-1/pull/983)、[#984](https://github.com/arc-mcp/arc-1/pull/984)） | 数据预览的单元格保留原生空白；SQL 使用 CRLF 分帧。报告者[已在 7.40 SP22 上验证 CRLF 修复](https://github.com/arc-mcp/arc-1/issues/955#issuecomment-6143358475)。 | 如果你的使用方需要去除空白，请显式裁剪单元格。 |
| 本地源码文件（[#981](https://github.com/arc-mcp/arc-1/pull/981)） | Codex 可以通过现有的 ARC-1 连接发送本地源码，无需模型转录。 | 使用[文件工作流](codex-file-source.md)。 |
| 更大的 HTTP 写入（[#972](https://github.com/arc-mcp/arc-1/pull/972)） | `ARC1_MAX_HTTP_REQUEST_BYTES` 允许从 100 KiB 可选地提高到最多 16 MiB。 | 提高之前请先查看[准入与内存限制](configuration-reference.md#http-请求正文)。 |
| 文档与测试（[#997](https://github.com/arc-mcp/arc-1/pull/997)） | 澄清配置与安全指引；强化实时工作流检查与清理。 | `none` |
| 传输归属（[#1003](https://github.com/arc-mcp/arc-1/pull/1003)） | 重新分配会同时向旧版和较新的 CTS 处理器提供归属者，修复了 NetWeaver 7.50 上的空用户错误。 | `none` |
| BTP 测试夹具（[#1001](https://github.com/arc-mcp/arc-1/pull/1001)） | 让父级所属的表索引不进入独立创建夹具；记录 BTP 预览行数上限的注意事项。 | `none` |

已知的依赖风险：SAP SDK 依赖链中仍包含受
[GHSA-86w9-cpqp-85rv](https://github.com/advisories/GHSA-86w9-cpqp-85rv) 影响的 `node-forge`。部署前请重新核查该公告。

## 1.5.2 —— 更安全的文本池与 SAP 兼容性修复（2026-10-10）

修复文本池、源码编辑、导航和系统检测相关问题。没有新的强制设置；
升级后请刷新你的 MCP 客户端工具列表。

| 变更 | 影响 | 措施 |
|---|---|---|
| 文本池删除保护（[#952](https://github.com/arc-mcp/arc-1/pull/952)、[#959](https://github.com/arc-mcp/arc-1/pull/959)、[#969](https://github.com/arc-mcp/arc-1/pull/969)） | 在服务可用的情况下，PROG/FUGR 删除会拒绝非活动的文本池。这取代了删除期间的自动草稿激活。 | 与作者复核并在重试前显式激活；参见[文本池指引](tools.md#文本元素)。 |
| 文本写入与激活（[#946](https://github.com/arc-mcp/arc-1/pull/946)、[#949](https://github.com/arc-mcp/arc-1/pull/949)） | 写入在解锁后请求整个文本池激活，包括对其他文本部分的待处理编辑。`SAPActivate` 接受 `REPT`/`PROG/PX` 并报告 `requested`。 | 新创建的程序需要其所有者首次激活。 |
| 补全与引用（[#929](https://github.com/arc-mcp/arc-1/pull/929)、[#930](https://github.com/arc-mcp/arc-1/pull/930)） | 补全返回 `{proposals: [{text}], complete, hint?}`。带位置的引用会报告 SAP 实际的搜索范围。 | 调整补全的使用方；检查 `complete`、`searchedFor` 和警告。 |
| HANA 检测（[#937](https://github.com/arc-mcp/arc-1/pull/937)、[#964](https://github.com/arc-mcp/arc-1/pull/964)） | 仅有 NHI 发现不再意味着是 HANA；经过验证的 ABAP Environment 组件才意味着是。 | `none` —— 未确认不等于非 HANA。 |
| ADT 发现（[#953](https://github.com/arc-mcp/arc-1/pull/953)） | 没有声明媒体类型的集合仍可被发现。 | `none` |
| 写入前校验（[#945](https://github.com/arc-mcp/arc-1/pull/945)、[#947](https://github.com/arc-mcp/arc-1/pull/947)、[#958](https://github.com/arc-mcp/arc-1/pull/958)） | Lint 拒绝发生在对象创建之前。字面量间距的发现仅为提示；有效的 DDLX 头部/搜索注解可通过预检。 | `none` |
| 域固定值（[#944](https://github.com/arc-mcp/arc-1/pull/944)） | 超长的值会在 SAP 可能截断它们之前被拒绝。 | 将 low/high 限制为 10 个字符，描述限制为 60 个字符。 |
| 方法编辑（[#961](https://github.com/arc-mcp/arc-1/pull/961)） | 方法体编辑保留方法头/注释；删除会连同附带的 ABAP Doc 一起处理并清理边界空白。 | `none` |
| 语法检查（[#951](https://github.com/arc-mcp/arc-1/pull/951)、[#960](https://github.com/arc-mcp/arc-1/pull/960)） | 结构能正确解析；针对不存在对象的建议源码检查会报告 `checked:false`。 | 解读发现之前请先确认对象身份。 |
| API 发布状态（[#931](https://github.com/arc-mcp/arc-1/pull/931)） | 功能模块能解析其父组；带命名空间的对象 URI 会被正确编码。 | `none` |
| 业务配置文档（[#934](https://github.com/arc-mcp/arc-1/pull/934)） | KTD 创建能解析 `SMBC/TYP` 父级。 | 提供非空的 `refObjectDescription`。 |
| 分组 SQL 诊断（[#962](https://github.com/arc-mcp/arc-1/pull/962)） | 解释原生仅 count 的 GROUP BY 生成失败。 | 在 `COUNT(*)` 之外同时提供分组列。 |
| 受保护的表实体读取（[#968](https://github.com/arc-mcp/arc-1/pull/968)） | 活动的 DDLS 证明可放行已识别的表实体血缘；未知形态仍会被拒绝。 | `none` —— 现有的[黑名单限制](authorization.md)依然适用。 |

## 1.5.1 —— 认证保护与 SAP 兼容性（2026-10-04）

更严格的认证和缓存隔离、更安全的部署归档，以及兼容性修复。
没有新的强制设置；如果你使用 XSUAA 或定义导航，请查看下面的措施。

| 变更 | 影响 | 措施 |
|---|---|---|
| 功能模块依赖与组查找（[#911](https://github.com/arc-mcp/arc-1/pull/911)） | `SAPContext(deps)` 从功能体中提取依赖。自动组查找也能在已有调用方中识别 SAP_BASIS 750 带装饰的功能名称，包括 `SAPRead FUNC`、更新/删除、激活以及带类型的 where-used。 | `none` —— 现有的显式组要求和授权检查保持不变。 |
| XSUAA 启动保护（[#916](https://github.com/arc-mcp/arc-1/pull/916)） | 即使配置了其他认证方式，若已配置的 XSUAA 凭据无法加载，HTTP 启动也会失败关闭。 | 在启用 XSUAA 启动之前，确保有有效的 XSUAA 绑定。 |
| 主体传播的缓存隔离（[#917](https://github.com/arc-mcp/arc-1/pull/917)） | 在启用 PP 的部署中，激活会使共享的缓存源码失效，而不是在不同身份之间提升它。后续读取会回到 SAP 重新授权。 | `none` —— 单身份的缓存行为不变。 |
| 部署归档排除项（[#913](https://github.com/arc-mcp/arc-1/pull/913)） | MTAR 打包会排除额外的根级凭据/缓存产物以及 AppRouter 的测试/本地环境文件。 | 重新构建并检查部署归档；参见 [BTP 部署](btp-cloud-foundry-deployment.md)。 |
| 带命名空间的功能组 include（[#905](https://github.com/arc-mcp/arc-1/pull/905)） | include 创建接受命名空间正确的名称，并把小写的父组名称规范化。 | 创建后检查该组主程序的 INCLUDE 语句；插入行为因系统而异。 |
| 旧版 ADT 媒体类型（[#909](https://github.com/arc-mcp/arc-1/pull/909)） | 类元数据读取和类/程序创建会针对精确匹配的旧版 content-handler 错误，用具体的媒体类型重试。 | `none` —— 源码/include 的媒体类型保持不变。 |
| 定义导航（[#910](https://github.com/arc-mcp/arc-1/pull/910)） | 导航会把当前源码和位置发送给 SAP 的定义解析器。 | 提供源码 URI、非空源码、从 1 开始的行号和从 0 开始的列号。 |
| CDS 血缘（[#914](https://github.com/arc-mcp/arc-1/pull/914)） | 被阻止源码的检查会遍历普通视图实体和投影。临时的分析查询仍然失败关闭。 | `none` —— 现有的[血缘策略限制](authorization.md)依然适用。 |

## 1.5.0 —— 受保护的源码编辑与经核验的读取（2026-10-02）

更安全的 SAP 编辑、更多对象类型以及更清晰的失败报告。**没有新的强制设置。**
升级后请刷新你的 MCP 客户端工具列表。

<a id="150-upgrade-checklist"></a>

### 升级前

检查适用于你的那些行。来自 1.4 之前？还要遵循[更早的迁移](updating.md)。

| 你的部署 | 措施 |
|---|---|
| **网关/WAF 的 User-Agent 规则** | 审查规则以适配新的默认值 `arc-1/<version>`。参见[请求标识](configuration-reference.md#sap-连接)。 |
| **stderr 是你唯一的审计落点** | 保持 `ARC1_LOG_LEVEL=info` 或配置其他落点：`warn`/`error` 现在会隐藏 INFO 审计事件。参见[日志记录](log-analysis.md#日志级别)。 |
| **自定义扩展或 XML 文本使用方** | 使用[受支持的扩展 API](extensions.md)；`ctx.client` 只暴露经过评审的读取。查看 [XML 解码迁移](updating.md#v150-xml-文本与缓存摘要)。 |
| **HTTP 上的共享 SAP 身份** | 登录会话现在会被复用。遵循[凭据轮换流程](security-guide.md#共享-sap-登录有效期与凭据轮换)；续期不会撤销会话或票据。 |
| **可选的浏览器 UI/AppRouter** | 重新构建并重新部署 MTAR，以包含其依赖修复。 |
| **自动化的 ENHO 读取** | 省略 `version` 或使用 `auto`；显式请求 active/inactive 现在会被拒绝。参见[增强读取](tools.md#增强读取)。 |

!!! warning "已知的依赖风险"
    `node-forge` 1.4.0 仍受 [GHSA-86w9-cpqp-85rv](https://github.com/advisories/GHSA-86w9-cpqp-85rv) 影响。
    在发布准备时还没有可用的修补版本。部署前请查看该公告；
    保持告警处于开启状态，并在可用时应用计划中的服务器/AppRouter 依赖补丁。

### 面向开发者的要点

- **保护并发编辑：** 可选的[源码前置条件](tools.md#源码前置条件)会在源码自你读取后发生变化时
  拒绝写入。**你必须传入 `expectedSourceHash` 才能获得此保护。**
- **保存前先检查：** [只读语法检查](tools.md#只读语法检查)会校验已有
  对象或建议的源码。请检查 `checked`，而不仅仅是发现列表是否为空。
- **更多仓库对象：** [应用日志和作业定义](tools.md#服务端驱动对象写入)
  （`APLO`、`SAJC`、`SAJT`）和[锁对象](tools.md#锁对象写入enqu)（`ENQU`），在 SAP 支持的情况下。
- **更小的编辑与搜索：** 插入 [FORM/MODULE 单元](tools.md#过程单元手术)、添加
  [继承的接口方法](tools.md#actionadd_method-原子地插入-definition-implementation)，
  以及[搜索功能组 include](tools.md#函数组源码搜索)。检查搜索覆盖范围警告。

### 你应预期的更严格保护

类、元数据和 RAP 编辑更好地保留已有草稿。空源码更新和无效的
方法可见性变更会被拒绝。有些调用即使没有写入结果现在也需要加锁。
参见[编辑行为](tools.md#sapwrite)和[RAP 限制](tools.md#rap-handler-scaffolding)。

- **表类型：** 不要仅为绕过拒绝而提供 `rowType`——那会把定义重置为
  标准表/键。请用 ADT/SE11 保留不受支持的设置。参见 [TTYP 更新](tools.md#表类型更新)。
- **未确认的结果：** 所请求的版本、表子类型和删除都必须得到确认。
  重试之前请检查拒绝原因或不完整的结果。参见[读取版本](tools.md#激活与未激活源码)
  和[服务端驱动的写入](tools.md#服务端驱动对象写入)。
- **扩展 POST 失败：** 重试之前请先确认业务结果；失败并不能证明
  什么都没发生。参见[重试行为](extensions.md#写入非-adtodataicf)。

其他修复改进了 XML/错误处理、被阻止源码的检查、功能组传输、
Windows 路径、依赖和测试工具。[变更日志](https://github.com/arc-mcp/arc-1/blob/main/CHANGELOG.md)
列出每一项变更；[授权](authorization.md#开销以及它不是什么)和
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
| CDS 类型编写（[#832](https://github.com/arc-mcp/arc-1/pull/832)） | 通过现有的服务端驱动引擎新增受发现机制控制的 `DRTY` 读取、创建、源码更新、删除和激活；已在 SAP_BASIS 758 和 816 上验证。 | 使用普通的 `define type` 源码，保存后激活。阅读 [SDO 限制与删除指引](tools.md#服务端驱动对象写入)。 |
| 扩展报表执行（[#829](https://github.com/arc-mcp/arc-1/pull/829)） | 扩展可以调用 `ctx.run.programRun(name)` 运行活动的经典 ABAP 报表并返回其列表输出。不支持选择参数和变式。 | 可选：需要 `SAP_ALLOW_PLUGIN_EXECUTE=true`、`SAP_ALLOW_WRITES=true` 以及一个 `write` scope 的工具；参见[扩展](extensions.md)。 |
| XSUAA 重定向 URI（[#813](https://github.com/arc-mcp/arc-1/pull/813)） | `xs-security.json` 不再列出 XSUAA 现在会在 `cf create-service` 和 `cf update-service` 时拒绝的 `cursor://` 和 `vscode://` 重定向 URI（`Malformed redirect URIs detected`）。ARC-1 中的 IDE 回调校验保持不变。 | MTA：重新构建并重新部署。手动 XSUAA：在创建或更新服务之前从完整的 landscape 描述符中移除这些条目；保留其他设置。 |
| OAuth 回调加固（[#678](https://github.com/arc-mcp/arc-1/pull/678)） | XSUAA 回调被限制到你的部署。使用共享手动 client ID 的客户端不能再重定向到任意的 CF/BAS 租户。 | 在完整部署之前遵循[升级表](xsuaa-setup.md#升级现有部署)：注册自定义的公开回调，保留已有的 UI 路由，并对自定义 CF/BAS 客户端使用 DCR。 |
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
| BTP 审计日志（[#802](https://github.com/arc-mcp/arc-1/pull/802)） | 恢复 mTLS 投递，并在优雅关闭时刷新待处理记录。 | 如果已启用，请验证 [X.509 绑定](btp-cloud-foundry-deployment.md#可选btp-审计日志-sink)和投递。 |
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
| 限制数据预览内存（[#739](https://github.com/arc-mcp/arc-1/pull/739)） | 默认每次工具调用的数据预览响应体上限为 2 MiB，每个进程最多两个并发数据结果；`SAPQuery.maxRows` 上限为 10,000。超限结果返回 `DATA_RESPONSE_TOO_LARGE` 且不返回部分行，CF Node 的 old-space 现在随实例内存伸缩。 | 审查批处理和文件使用方。优先使用更少的行和列。要提高上限，请按 [RAM 容量表](btp-administration.md#数据预览的内存容量规划)同时规划内存和两个数据结果设置；Docker/直接推送部署还必须同步调整其数值型 `NODE_OPTIONS` 限制。 |
| 新增实验性数据源黑名单（[#740](https://github.com/arc-mcp/arc-1/pull/740)） | `SAP_BLOCKED_DATA_SOURCES` 可以拒绝精确的表或 CDS 实体，包括解析出的血缘。它只会收窄现有访问，并在启用时增加元数据请求。格式错误的 `TABLE_QUERY` 标识符现在会被拒绝。 | 默认 `none`。启用之前请阅读[授权与角色](authorization.md#实验性数据源黑名单)，并测试元数据访问和延迟。 |
| 识别直连系统（[#735](https://github.com/arc-mcp/arc-1/pull/735)） | `ARC1_SYSTEM_LABEL` / `--system-label` 为 MCP 指令添加一个单目标系统标签。在多目标模式下会被忽略。 | 可选：当客户端隐藏 `ARC1_SERVER_NAME` 时，设置一个稳定的标签，例如 `ERP production (read-only)`。 |
| 修复本地类的方法读取（[#744](https://github.com/arc-mcp/arc-1/pull/744)） | `SAPRead(type="CLAS", method=...)` 现在会为本地方法选择实现类或测试类 include。显式的 `include` 仍然优先。 | `none` |
| 修补可选的 BTP AppRouter（[#738](https://github.com/arc-mcp/arc-1/pull/738)） | 移除 `arc1-ui-router` 中一条认证前即可触发拒绝服务的路径。AppRouter 现在要求 Node.js 22.12 或更新版本；MCP 服务器未受影响。 | 如果你使用 `mta-ui-approuter.mtaext`，请重新构建并重新部署 MTAR。否则 `none`。 |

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
| 加固 CLI 自动化（[#703](https://github.com/arc-mcp/arc-1/pull/703)） | 新增稳定的 `unittest`、`atc`、`diff` 和离线 `lint` 命令。退出码为 `0` 通过、`1` 评估/工具失败、`2` CLI/配置错误、`3` 证据不完整。不可用或不确定的 Git 操作不再报告成功。 | 在 CI 中固定版本，保留退出码，并把 `3` 视为不完整。移除 `SAPGit.commit` 的调用方。参见[更新 → v1.1.0](updating.md#v110-clici-加固的兼容性变更)。 |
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

完整升级清单：[更新 → v1.0](updating.md#v10-从-09x-升级)。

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

## 0.1 – 0.8 —— 早期历史（2026-03-31 → 2026-05-06）

这些版本奠定了 ARC-1 的 TypeScript 服务器、BTP 连通性、12 工具面、授权模型
和部署支持。保留它们是为了升级历史。

| 版本 | 日期 | 概要 |
|---|---|---|
| 0.8.0 | 2026-05-06 | 破坏性变更：无状态 HMAC 签名的 OAuth DCR 存储；安全响应头、可选 CORS 和 `ARC1_PUBLIC_URL` |
| 0.7.2 | 2026-04-28 | ETag 源码缓存；`SAPRead` 上的 active/inactive `version`；HANA 检测 |
| 0.7.1 | 2026-04-27 | 恢复 `npx arc-1` 执行 |
| 0.7.0 | 2026-04-26 | 破坏性授权重构；RAP 预检与脚手架 |
| 0.6.10 | 2026-04-20 | 新增 `SAPGit`，即第 12 个工具；ADT 类型探测；NW 7.50 覆盖 |
| 0.6.9 | 2026-04-17 | CDS 影响分析、PrettyPrint、修订版/传输历史、AUTH/FTG2/ENHO 读取、PP 修复 |
| 0.6.8 | 2026-04-16 | 对象包移动、SKTD 文档、503 与 CSRF 重试 |
| 0.6.7 | 2026-04-15 | DCLS、MIME 发现、SAP 错误提示、并发限制器 |
| 0.6.6 | 2026-04-14 | 仅 CI：在 MCP Registry 发布前等待 Docker |
| 0.6.5 | 2026-04-14 | ATC 快速修复、类型规范化、CDS lint、CF/BTP 写入修复 |
| 0.6.4 | 2026-04-14 | 仅 CI：MCP Registry OCI 注解 |
| 0.6.3 | 2026-04-14 | 仅 CI：MCP Registry `mcpName` |
| 0.6.2 | 2026-04-14 | BTP CF 部署、安全默认值、更多写入、包/FLP 管理、传输增强 |
| 0.6.1 | 2026-04-10 | API 发布状态、BSP/UI5 类型、类层级、CTS 协商 |
| 0.6.0 | 2026-04-08 | 破坏性变更：包白名单默认设为 `$TMP` 并强制执行；移除 `allowTransportableEdits` |
| 0.5.0 | 2026-04-08 | 破坏性 scope 变更、二维授权、Zod 校验 |
| 0.4.4 | 2026-04-07 | 仅 CI：原生 arm64 runner |
| 0.4.3 | 2026-04-07 | 仅 CI：为 arm64 拆分依赖阶段 |
| 0.4.2 | 2026-04-07 | 仅 CI：避免 QEMU arm64 崩溃 |
| 0.4.1 | 2026-04-07 | 仅 CI：npm 自升级修复 |
| 0.4.0 | 2026-04-07 | DDIC、DDLX/SRVB、源码手术、缓存、诊断、where-used、abaplint 预设 |
| 0.3.0 | 2026-04-01 | 直连 BTP ABAP Environment 的 OAuth 连通性 |
| 0.2.0 | 2026-03-31 | E2E 基础设施、XML 错误清理、CI 加固、工具改进 |
| 0.1.4 | 2026-03-31 | npm 来源元数据 |
| 0.1.3 | 2026-03-31 | 可信发布需要 npm 11.5+ |
| 0.1.2 | 2026-03-31 | npm OIDC 发布和文档导航 |
| 0.1.1 | 2026-03-31 | 首个 11 工具的 TypeScript 版本 |

### 破坏性变更：0.7.0 授权重构

0.7.0 版本用单一的 action-policy 矩阵取代了旧的授权设置。如果已移除的设置仍然存在，
ARC-1 会在启动时停止。

- 移除 `SAP_READ_ONLY`、`SAP_BLOCK_DATA`、`SAP_BLOCK_FREE_SQL`、`SAP_ENABLE_TRANSPORTS`、
  `SAP_ENABLE_GIT`、`SAP_ALLOWED_OPS`、`SAP_DISALLOWED_OPS`、`ARC1_PROFILE` 和 `ARC1_API_KEY`，以及
  与之对应的 CLI 参数。
- 用显式的选择启用项取代它们：`SAP_ALLOW_WRITES`、`SAP_ALLOW_DATA_PREVIEW`、
  `SAP_ALLOW_FREE_SQL`、`SAP_ALLOW_TRANSPORT_WRITES`、`SAP_ALLOW_GIT_WRITES` 和 `SAP_DENY_ACTIONS`。
  前三项的映射与旧布尔含义相反。
- 用 `ARC1_API_KEYS="key:profile"` 取代 `ARC1_API_KEY`。BTP 部署必须更新
  `xs-security.json` 并重新部署 MTA。

完整的迁移和角色集合检查见[更新 → v0.7 授权重构](updating.md#v07-授权重构破坏性变更)。

## 这些说明如何维护

`CHANGELOG.md` 仍是最完整的机器生成清单。本页只记录用户可见的影响
和措施。

在合并发布 PR 之前，按仓库的
[`/release-notes` 指引](https://github.com/arc-mcp/arc-1/blob/main/.claude/commands/release-notes.md)
以最新优先的顺序添加新条目。概要保持一到两句话，把相关的 PR 归为一组，并把
实现细节移到链接的文档中。`tests/unit/server/release-notes.test.ts` 会检查每个
已发布版本都存在；发布工作流会在每个 GitHub Release 中链接本页。
