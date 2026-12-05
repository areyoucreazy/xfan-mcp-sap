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
| XSUAA OAuth 代理（[#1228](https://github.com/arc-mcp/arc-1/pull/1228)、[#1243](https://github.com/arc-mcp/arc-1/pull/1243)） | 刷新令牌与签发它的客户端绑定；此前签发的令牌会被拒绝。 | 在恢复 OAuth 流量之前升级所有实例。参见[该迁移](updating.md#xsuaa-auth-121-refresh-token-migration)。 |
| SQL 结果（[#1225](https://github.com/arc-mcp/arc-1/pull/1225)） | 自由 SQL 最多返回 `maxRows` 行。`totalRows` 现在是 `sapReportedTotalRows`，属于诊断值；`rowLimitReached` 表示已达到上限。 | 在使用方中重命名该字段。 |
| 审计日志（[#1246](https://github.com/arc-mcp/arc-1/pull/1246)、[#1280](https://github.com/arc-mcp/arc-1/pull/1280)） | 源码文本及类似的内容参数在每个审计落点中只以长度出现。多目标 HTTP 边界上的拒绝会写入一个 `mcp_route_denied` 事件。 | 调整匹配过参数摘录的日志查询。 |
| AMDP 探测（[#1222](https://github.com/arc-mcp/arc-1/pull/1222)） | `SAPManage` 的特性输出不再包含 `amdp`；AMDP 的读写保持不变。 | 移除 `SAP_FEATURE_AMDP` 和 `--feature-amdp`；它们会被忽略并给出警告。 |

细节见[v1.11.0 升级说明](updating.md#v1110-renamed-result-field-and-audit-content)。

### 新增

| 变更 | 影响 | 措施 |
|---|---|---|
| RAP 服务生成器（[#1279](https://github.com/arc-mcp/arc-1/pull/1279)） | `SAPWrite action="generate"` 在表上运行 SAP 自带的生成器，一次调用即创建完整的 UI 或 Web API 服务。在 SAP_BASIS 7.50 上不可用。 | 先以 `dryRun=true` 运行。参见[RAP 服务生成器](tools.md#rap-service-generator)。 |
| 更多对象类型（[#1131](https://github.com/arc-mcp/arc-1/pull/1131)、[#1130](https://github.com/arc-mcp/arc-1/issues/1130)、[#1128](https://github.com/arc-mcp/arc-1/pull/1128)、[#1127](https://github.com/arc-mcp/arc-1/issues/1127)、[#1154](https://github.com/arc-mcp/arc-1/pull/1154)） | 读写 API 包及其分配（`SOD1`、`SOD2`，本地部署）、SAP 对象类型与节点类型（`RONT`、`NONT`）；写入 `SMBC`。 | 在其根 `NONT` 之前先激活 `RONT`。 |
| 源码编辑（[#1223](https://github.com/arc-mcp/arc-1/pull/1223)、[#1275](https://github.com/arc-mcp/arc-1/pull/1275)） | `SAPWrite action="edit_content"` 替换 `PROG`、`INCL` 或 `TABL` 中一处完全匹配的文本。表和结构支持 `format="editable"` 读取与 `expectedSourceHash`。 | 先以 `format="editable"` 读取并传入其哈希。拒绝 `SAPWrite.update` 并不意味着拒绝 `edit_content`。 |
| 服务绑定（[#1199](https://github.com/arc-mcp/arc-1/pull/1199)、[#1270](https://github.com/arc-mcp/arc-1/pull/1270)） | `SAPRead type="SRVB" include="service_info"` 返回 OData 版本、发布状态、URL 和实体集。其他 `include` 值会被拒绝。 | 无 |
| 传输与日志（[#1268](https://github.com/arc-mcp/arc-1/pull/1268)、[#1047](https://github.com/arc-mcp/arc-1/issues/1047)、[#1250](https://github.com/arc-mcp/arc-1/pull/1250)） | `SAPTransport create` 接受 `requestType="W"` 以创建 Customizing 请求（7.50 上不可用）。`SAPQuery application_log` 可按严重级别过滤。 | 无 |
| 固定的多目标写入（[#1226](https://github.com/arc-mcp/arc-1/pull/1226)、[3fef4d4](https://github.com/arc-mcp/arc-1/commit/3fef4d4ab660daf4c441fba58f4d42ead7880161)） | 固定的主体传播路由通过单目标处理器提供 `SAPWrite` 与激活，不再仅限于类和接口源码。 | 在授予写权限前先查阅[固定写入](multi-target-writes.md)。 |
| 访问控制（[#1244](https://github.com/arc-mcp/arc-1/pull/1244)、[#1283](https://github.com/arc-mcp/arc-1/pull/1283)、[#1234](https://github.com/arc-mcp/arc-1/pull/1234)） | SAP BTP Cloud Foundry 上的可选客户端 IP 白名单。`SAP_DENY_ACTIONS` 可按精确的 `Custom_<name>` 拒绝插件工具。通过本地 SAML bearer issuer 实现不经 BTP 的实验性按用户 SAP 身份。 | 全部默认关闭。参见[白名单限制](security-guide.md#client-ip-allowlist-sap-btp-cloud-foundry-opt-in)、[扩展](extensions.md)和[本地 SSO](local-sso-experimental.md)。 |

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

替换独立可执行文件，查阅 [HTTP 升级指引](updating.md#v1100-http-request-validation)，
并刷新你的 MCP 客户端工具列表。

| 变更 | 影响 | 措施 |
|---|---|---|
| HTTP 校验（[#1184](https://github.com/arc-mcp/arc-1/pull/1184)、[#1185](https://github.com/arc-mcp/arc-1/pull/1185)） | MCP POST 要求请求体为可解析的 JSON。压缩过的 JSON/表单请求返回 415，OAuth 也一样。 | 发送未压缩的请求体；MCP 使用 `Content-Type: application/json`。 |
| 扩展发现（[#1143](https://github.com/arc-mcp/arc-1/pull/1143)、[#1158](https://github.com/arc-mcp/arc-1/pull/1158)、[#1146](https://github.com/arc-mcp/arc-1/pull/1146)、[#1145](https://github.com/arc-mcp/arc-1/pull/1145)） | 源码读取会附加有界的扩展上下文；缺少结果并不能证明不存在。 | 只看源码请用 `extensions="none"`。参见[覆盖范围](tools.md#extension-discovery)。 |
| 聚焦读取（[#1144](https://github.com/arc-mcp/arc-1/pull/1144)、[#1124](https://github.com/arc-mcp/arc-1/pull/1124)） | 新的 `methodView="signature"` 从类自身的主源码返回一个声明；增强回退会说明来源与缺口。 | 不要把 `method` 与 `format="structured"` 组合使用；继承来的签名请从其接口/父类读取。 |
| 元数据与上下文（[#1141](https://github.com/arc-mcp/arc-1/pull/1141)、[#1100](https://github.com/arc-mcp/arc-1/pull/1100)、[#1157](https://github.com/arc-mcp/arc-1/pull/1157)、[#1078](https://github.com/arc-mcp/arc-1/pull/1078)） | 本地部署 SHLP 的部分读取、保留的键 include、更少的伪依赖，以及更广的经典文本兼容性。 | SHLP 覆盖仍然不完整。 |
| 数据过滤器（[#1150](https://github.com/arc-mcp/arc-1/pull/1150)） | 读取类型会拒绝它们并不支持的过滤器。 | 使用 TABLE_QUERY 的 `where`/`columns` 做可移植的过滤。 |
| ATC（[#1118](https://github.com/arc-mcp/arc-1/pull/1118)、[#1137](https://github.com/arc-mcp/arc-1/pull/1137)、[#1171](https://github.com/arc-mcp/arc-1/pull/1171)、[#1140](https://github.com/arc-mcp/arc-1/pull/1140)） | 单对象 `atc` 需要类型/名称；`url` 会被拒绝。已知的本地部署目标拒绝 `atc_ci`；未启动的运行返回不完整的证据。 | 在本地部署上把 `atc` 与 DEVC 搭配使用；重试前先检查不完整的运行。 |
| 功能模块（[#1162](https://github.com/arc-mcp/arc-1/pull/1162)、[#1164](https://github.com/arc-mcp/arc-1/pull/1164)、[#1165](https://github.com/arc-mcp/arc-1/pull/1165)、[#1168](https://github.com/arc-mcp/arc-1/pull/1168)） | 保留的参数类型、感知组的语法检查，以及更清晰的部分创建恢复。 | 修复前先读取已有对象；不要重复创建。 |
| include 与锁（[#1166](https://github.com/arc-mcp/arc-1/pull/1166)、[#1151](https://github.com/arc-mcp/arc-1/pull/1151)） | 更清晰的组指引；未经核实的锁持有者仍视为未知。 | 提供 `group`；不确定时检查 CTS。 |
| dump 与变式（[#1103](https://github.com/arc-mcp/arc-1/pull/1103)、[#1120](https://github.com/arc-mcp/arc-1/pull/1120)、[#1172](https://github.com/arc-mcp/arc-1/pull/1172)） | 7.50 的 dump 详情使用 feed 摘要；列表窗口和不可用变式的错误更清晰。 | 旧 dump 或缺失的变量值请用 ST22。 |
| 特性探测（[#1181](https://github.com/arc-mcp/arc-1/pull/1181)、[#1126](https://github.com/arc-mcp/arc-1/pull/1126)） | 网关故障仍视为未知；MIME 协商仍按资源区分。 | 单目标启动中断：`SAPManage(action="probe")` 或重启。重启可刷新已完成的局部探测。 |
| 写入前 lint（[#1119](https://github.com/arc-mcp/arc-1/pull/1119)、[#1169](https://github.com/arc-mcp/arc-1/pull/1169)） | 更好的类型上下文和解析器上限指引。 | 为绕过解析器限制而重写之前，先验证 SAP 接受的代码。 |
| 依赖与可执行文件（[#1102](https://github.com/arc-mcp/arc-1/pull/1102)、[#1129](https://github.com/arc-mcp/arc-1/pull/1129)、[#1155](https://github.com/arc-mcp/arc-1/pull/1155)、[#1114](https://github.com/arc-mcp/arc-1/pull/1114)、[#1183](https://github.com/arc-mcp/arc-1/pull/1183)） | 修补的依赖、退役的 Forge 异常，以及经过验证的内嵌 Node。 | [替换可执行文件](local-development.md#single-file-executable-no-nodejs-no-node_modules)；更新宿主机 Node 并不会修补它们。对 npm/CF/Docker/MCPB，请在这些主要版本线上验证 Node **22.23.4+**、**24.22.1+** 或 **26.12.1+**。[重新暂存 CF](btp-administration.md#change-and-restart-matrix) 时使用更新的 buildpack，或拉取/重建 Docker。 |
