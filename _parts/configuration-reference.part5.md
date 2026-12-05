## 缓存

ARC-1 通常用 ETag 对缓存的源码进行重新验证；一次激活可能会让其已提升的草稿在无需 GET 的情况下短暂可用，但在 `SAP_PP_ENABLED=true` 时绝不会如此（混合 PP/API key 实例同样如此）。参见[缓存安全](caching.md#security)。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--cache` | `ARC1_CACHE` | `auto` | `auto` 表示所有传输方式都使用进程内内存缓存。`memory` = 仅进程内，重启后丢失。`sqlite` = 跨重启持久化，指向同一文件的多个进程共享，并且属于显式选择加入，因为它会静态存储源码正文。`none` = 完全禁用缓存（每次读取都打到 SAP）。 |
| `--cache-file` | `ARC1_CACHE_FILE` | `.arc1-cache.db` | `ARC1_CACHE=sqlite` 时的 SQLite 文件路径。首次使用时创建。 |

!!! warning "`ARC1_CACHE=sqlite` 会以明文静态存储 SAP 源码"
    默认的 `ARC1_CACHE=auto` 模式不会创建 SQLite 缓存文件。如果你显式设置 `ARC1_CACHE=sqlite`，缓存会在 `.arc1-cache.db` 中以未加密的形式保存完整的 ABAP 源码。ARC-1 会创建并修复缓存 DB 与文件审计接收端（`ARC1_LOG_FILE`），并设置仅所有者可读写的文件权限（`0600`），但这并不等于加密。对于涉及知识产权敏感的系统，请保持 `ARC1_CACHE=auto`/`memory` 或 `none`，或者把持久化文件放在加密卷上并限制访问权限。

---

## 日志与可观测性

ARC-1 的所有日志都输出到 **stderr**，以保持 stdout 专供 MCP JSON-RPC 使用。切勿在代码库内部使用 `console.log`。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--log-file` | `ARC1_LOG_FILE` | — | 额外的审计事件文件接收端路径。它接收所有审计级别，与 stderr 的详细程度无关。 |
| `--log-level` | `ARC1_LOG_LEVEL` | `info` | 取值为 `debug` / `info` / `warn` / `error` 之一。过滤 stderr 上的日志输出，包括审计事件。不影响文件接收端、UI 审计缓冲区或 BTP Audit Log 类别。`SAP_VERBOSE=true` / `--verbose` 会强制使用 `debug`。 |
| `--log-format` | `ARC1_LOG_FORMAT` | `text` | `text`（人类可读）或 `json`（每行一个 JSON 对象——便于投送到 ELK / Loki / CF 日志聚合器）。 |
| `--minimal-errors` | `ARC1_MINIMAL_ERRORS` | stdio 为 `false`，HTTP 为 `true` | 为 `true` 时，面向客户端的工具错误会隐藏 SAP 诊断细节，例如锁持有者、传输 ID、T100 变量和授权对象名称。HTTP 部署默认使用最小错误模式，因为它们通常被共享或可远程访问；stdio 则保留详细的本地诊断信息。服务端的审计日志仍保留请求关联信息和状态数据；如需完整诊断，请使用 SAP 原生日志或可信的管理员重试。仅在受信任的调试会话中才设置 `ARC1_MINIMAL_ERRORS=false`。 |
| `--verbose` | `SAP_VERBOSE` | `false` | 即使配置了其他日志级别，也强制输出 debug 级别的 stderr 日志。为 false 时适用 `--log-level` / `ARC1_LOG_LEVEL`（默认 `info`）。不改变文件或 BTP Audit Log 接收端的选择。 |
| — | `ARC1_LOG_HTTP_DEBUG` | `false` | 当值为 `"true"` 时，在 `http_request` 审计事件上捕获 HTTP 请求/响应正文字段和请求头。敏感请求头（`Authorization`、`Cookie`、CSRF token）会立即脱敏；载荷正文长度受限，并在写入接收端前统一脱敏。**不要在生产环境启用**——它仍会增大日志量并记录载荷大小/时序元数据。**布尔解析不一致：** 与其他布尔项不同，此项只接受字面字符串 `"true"`——`"1"` **不**生效。 |

---

## ABAP 功能开关

每个开关控制一项依赖 SAP 的功能。全部默认为 `auto`：单目标部署在启动时探测，而发现式的多目标在 SAP 工具调用期间按需探测。`off` 会跳过该功能的探测并将其禁用；`on` 会跳过探测并假定该功能可用。

依赖功能的处理程序会使用解析后的可用性，但并非每个不可用的 action 都会从工具列表中移除。功能开关不能替代实例的 action 策略或 Cloud Connector 资源映射。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--feature-abapgit` | `SAP_FEATURE_ABAPGIT` | `auto` | abapGit ADT 桥接（`/sap/bc/adt/abapgit/*`）。与 abapGit 通信的 `SAPGit` action 必需。 |
| `--feature-gcts` | `SAP_FEATURE_GCTS` | `auto` | gCTS Git 后端（`/sap/bc/cts_abapvcs/*`）。与 gCTS 通信的 `SAPGit` action 必需。 |
| `--feature-rap` | `SAP_FEATURE_RAP` | `auto` | RAP 行为定义、服务、草稿。对 BDEF/SRVD/SRVB 执行 `SAPWrite` 以及 RAP 专用的代码智能和预检工具所必需。 |
| `--feature-ui5` | `SAP_FEATURE_UI5` | `auto` | UI5 应用开发工具（通用）。 |
| `--feature-ui5repo` | `SAP_FEATURE_UI5REPO` | `auto` | UI5 ABAP Repository OData 服务，供 `SAPRead` 类型 `BSP_DEPLOY` 读取已部署应用的元数据。 |
| `--feature-flp` | `SAP_FEATURE_FLP` | `auto` | FLP `PAGE_BUILDER_CUST` OData 服务，供 `SAPManage` 的 FLP 目录/分组/磁贴读取和变更使用。 |
| `--feature-transport` | `SAP_FEATURE_TRANSPORT` | `auto` | CTS 传输端点。`SAPTransport` 必需（即使是读取）。 |
| `--feature-hana` | `SAP_FEATURE_HANA` | `auto` | 在系统特性中报告 HANA 可用性。 |

旧的 `--feature-amdp` 和 `SAP_FEATURE_AMDP` 仍被接受，但会给出警告并忽略。AMDP 类仍然使用常规的类工具。

`auto` 对每个功能只探测一个端点。HTTP 502/503/504 表示可用性未知；它
不会被缓存为该功能存在的证据。2xx 响应以及旧的未列出错误（包括 400/405/429/500）计为存在；
401/403/404 计为不可用。在单目标 `/mcp` 上，可用
`SAPManage` 配 `action: "features"` 检查缓存结果。发生启动期故障后，使用 `action: "probe"` 或重启
以刷新结果。发现式目标还会应用额外的
[认证控制](multi-target-administration.md#basic-shared-identity-controls)；
`SAPManage` 不属于它们的工具面。

HANA 检测还会检查已安装的 HANA/S/4HANA/BW/4HANA 组件。ADT 发现中的 NHI（Native HANA
Integration）集合**不能**证明存在 HANA：非 HANA 系统同样会
公布它们。当 HANA 探测和组件检查都未能确认时，`hana.available` 为
`false`，且消息显示 "not confirmed"；这并不标识实际的数据库。
对于元数据无法确认的已知 HANA 系统，请显式设置 `SAP_FEATURE_HANA=on`。
在已知的非 HANA 系统上使用 `off` 禁用该报告。此标志不会启用 SQL 或数据访问。

对于限制较严的 BTP Cloud Connector 映射，`gcts`、`flp` 和 `ui5repo` 的探测路径位于
`/sap/bc/adt` 之外。`examples/btp/` 下的三个跟踪配置档将这些功能设为 `off`；在
将它们改为 `auto` 或 `on` 之前，请参见
[Cloud Connector 路径参考](btp-destination-setup.md#cloud-connector-url-path-reference)。

---

## 代码质量关卡

可选的写入前校验层以及工具/Schema 选择。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--lint-before-write` | `SAP_LINT_BEFORE_WRITE` | `true` | 在每次 `SAPWrite` 之前对源码正文运行 `@abaplint/core`。语法错误会阻止写入；警告会追加到响应中（不阻止写入）。为 `false` 时跳过 lint——写入直接进入激活/保存往返流程。某些对象类型（例如带结构化签名的 `FUNC` 源码）无论此标志如何都豁免 lint。 |
| `--abaplint-config` | `SAP_ABAPLINT_CONFIG` | —（使用内置预设） | 自定义 `abaplint.jsonc` 的路径。未设置时，ARC-1 会根据探测到的系统类型构建预设配置（BTP 用 cloud-strict，本地部署用 relaxed）。自定义配置具有完全优先级。 |
| `--check-before-write` | `SAP_CHECK_BEFORE_WRITE` | `false` | 参见[授权与安全](#authorization-and-safety)——在保存前增加一次服务端 ADT 语法检查往返。与 `lint-before-write` 属于不同层（该选项会访问 SAP，lint 在本地运行）。 |
| `--tool-mode` | `ARC1_TOOL_MODE` | `standard` | `standard` 暴露 12 个基于意图的工具（Schema 载荷受 CI 预算约束）。`hyperfocused` 暴露单个通用的 `sap` 工具（约 200 tokens），在内部完成所有分发。对于 token 严重受限的 LLM 客户端（例如 GPT-4o-mini、Copilot Studio），请使用 `hyperfocused`。 |
| `--schema-nullable-optionals` | `ARC1_SCHEMA_NULLABLE_OPTIONALS` | `auto` | 控制可选的 `SAPWrite` JSON Schema 字段是否输出为可空联合类型（`type: ["string","null"]`）。`auto` 目前解析为 `off`，并记录 MCP 客户端信息以供将来加入白名单。`off` 保持拒绝联合类型的客户端所需的便携式普通 Schema（GitHub Copilot IDE、Gemini CLI、Cursor/Foundry 风格的转换器）。`on` 是面向 OpenAI/Azure 严格模式函数 Schema 的显式兼容性逃生舱，这些 Schema 需要可空可选字段以避免编造枚举值（[#360](https://github.com/arc-mcp/arc-1/issues/360)）。仅在确认目标客户端接受可空联合类型后才使用 `on`；它可能导致受 [#520](https://github.com/arc-mcp/arc-1/issues/520) 影响的客户端出问题时。

解析器报错也可能反映 abaplint 语法不受支持。对于已存在的对象，请在改动 SAP 可接受的代码之前，
先用 `SAPRead(type="SYNTAX", objectType, name, source)` 检查完整的
候选源码。若确认是解析器缺陷，标准写入可在单次调用中使用 `lintBeforeWrite=false`；pinned 写入
需要管理员审核 lint 策略。若只想让 `parser_error` 变为提示性级别，管理员可以
在 `SAP_ABAPLINT_CONFIG` 指向的 JSON 文件中加入 `{"rules":{"parser_error":{"severity":"Warning"}}}`。
该文件必须存在于已部署的应用中。这是实例级设置，不会放宽结构性的
解析器错误。`SAP_CHECK_BEFORE_WRITE` 仍是非阻断性的反馈。

---

## IDE 导航

[VS Code 导航](ide-integration.md#vs-code-with-sap-adt) 使用本地 SAP
ADT MCP 解析器，不需要 ARC-1 链接设置或目标映射头。下面的选项
仅用于 Eclipse 展示；它们绝不选择 SAP 连接，也不授予任何权限。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--ide-links` | `ARC1_IDE_LINKS` | `off` | `eclipse` 在单独的文本块中启用最多八个链接。HTTP 模式还要求每个请求带上 `Arc1-Ide-Client: eclipse`。源码/JSON 保持不变；不会产生额外的 SAP 调用。 |
| `--ide-system-id` | `ARC1_IDE_SYSTEM_ID` | — | 真实的三字符 SAP SID（大写、以字母开头），stdio/HTTP 下的单目标 Eclipse 链接必需。多目标使用所选目标的 `sap-sysid`，并拒绝全局值。SID 不保证与本地项目精确匹配。 |

---

## 扩展（FEAT-61）

加载你自己的 `Custom_*` 工具（[扩展框架](extensions.md)）。插件是**受信任的
进程内代码**——启用前请先阅读该页上的安全说明。

| 标志 | 环境变量 | 默认值 | 作用 |
|---|---|---|---|
| `--plugins` | `ARC1_PLUGINS` | —（无） | 扩展插件的 **绝对本地路径**列表（CSV），在启动时加载。每个条目要么是 `.js` 代码插件（指向构建后的模块，例如 `/abs/dist/index.js`），要么是一个裸的 `*.tool.json` 清单。**不是** npm 包名；**不做** `$HOME`/shell 展开（请使用具体的绝对路径）。空条目会被去除并忽略。加载是**快速失败**的——插件格式错误、名称冲突或路径非绝对路径都会拒绝服务器启动；在 POSIX 上，非所有者/全局可写的文件也会被拒绝。Windows 部署依赖 Windows ACL 来保护插件路径。v1 中插件的读取是开放的（GET/HEAD）；非 ADT（OData/ICF）写入和具名类/报表执行是独立的、默认关闭的选择加入项（`SAP_ALLOW_PLUGIN_RAW_WRITES` / `SAP_ALLOW_PLUGIN_EXECUTE`）；ADT 对象写入仍属于 v2。 |
| `--allow-plugin-execute` | `SAP_ALLOW_PLUGIN_EXECUTE` | `false` | 选择加入：允许插件工具**执行 ABAP 类或报表**（`ctx.run.classRun` / `ctx.run.programRun`）。除非此值为 `true` **且** `SAP_ALLOW_WRITES=true` **且** 工具声明了 `write` scope，否则一律拒绝。使用独立开关，这样启用内置写入时绝不会悄悄授予插件代码执行能力。仅 `true`/`1` 会启用；`false`/空保持关闭。 |
| `--allow-plugin-raw-writes` | `SAP_ALLOW_PLUGIN_RAW_WRITES` | `false` | 选择加入：允许插件工具向**非 ADT** 路径（OData `/sap/opu/odata/…`、自定义 ICF `/sap/bc/http/…`）**写入**（`ctx.http.post`/`put`/`delete`）。除非此值为 `true` **且** `SAP_ALLOW_WRITES=true` **且** 工具声明了 `write` scope，否则一律拒绝。对 `/sap/bc/adt/…` 对象端点的写入**始终**被拒绝（原始写入不执行 `SAP_ALLOWED_PACKAGES` 约束——那属于 v2 的 `ctx.write` 词汇表）。`SAP_ALLOWED_PACKAGES` 不约束 OData/ICF 调用。仅 `true`/`1` 会启用。 |

---

