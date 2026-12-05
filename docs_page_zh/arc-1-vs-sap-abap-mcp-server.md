# ARC-1 与 SAP ABAP MCP Server 对比——决策指南

**更新于 2026 年 10 月 18 日。** 本指南将 ARC-1 与 SAP 官方 ABAP MCP Server 以及围绕它的
ABAP 开发工具（ADT）体验做对比。核心的选择在于：**代理在哪里工作、使用谁的 SAP 身份、
以及由谁掌控它的访问权限**。

**需要与 ADT 集成的开发场景，请选择 SAP 的服务器。需要独立托管、集中治理的 MCP 服务，请选择
ARC-1。两种工作流都需要时就两者并用。** 源码访问、对象搜索、编辑和运行时数据流现在都属于已
文档化的 SAP MCP 能力，它们不再是 ARC-1 可主张的全面差异化优势。

!!! info "版本与证据"
    - **SAP：** 本次更新核查了当前的 SAP Help、官方 Marketplace 列表以及已安装的
      **ADT for VS Code 1.2.0** 包。文档中的目录清单并不等于每个工具都做过成功的实测。
      后端版本、已安装的服务器、配置和授权决定可用性。VS Code 上的结论并不自动适用于 Eclipse。
    - **ARC-1：** 已发布基线为 **[1.6.0](https://github.com/arc-mcp/arc-1/releases/tag/v1.6.0)**，
      发布于 10 月 17 日。后续合并的工作和未决提案在下文单独标明；
      `main` 分支上的 `package.json` 仍写着 1.6.0，并不意味着后续提交已包含在该版本中。
    - 既有的调研、实测记录和 PR 已与当前源码做了核对。本次更新做的是文档/包/源码核查，
      而非新的 SAP 变更测试或对比性能基准测试。[证据记录](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-18-sap-mcp-comparison-refresh.md)
      记录了本次核查的范围和遗留缺口。

## 1. 概览

| 维度 | ARC-1 | SAP ABAP MCP Server / ADT |
|---|---|---|
| 产品 | 独立的 MIT 许可 MCP 服务器 | ADT 随附的 SAP MCP 服务器 |
| 部署 | BTP Cloud Foundry、Docker、npm、本地 stdio 或 HTTP | 由 IDE 管理的本地 HTTP 端点；VS Code 1.2 默认使用端口 **2236** |
| 最适用场景 | 共享服务、远程代理、自动化、受治理的后端工作流 | 使用 ADT 项目、编辑器和 SAP 原生开发工作流的开发者 |
| 身份 | 客户端 OAuth/JWT/API Key；SAP 身份取决于所配置的传播方式或共享身份路径 | 复用开发者的 ADT destination/会话 |
| 访问控制 | 服务端安全天花板、作用域、包写入规则、操作拒绝、可选目标授权 | Destination/项目访问限制以及包创建/修改限制 |
| 源码工作流 | 后端读取与写入，类/方法以及 FORM/MODULE 手术 | 已文档化的 MCP 文件解析/读取/编辑；编辑需显式开启，且会与 IDE 工具交互 |
| SQL | 受控的 SQL 和表预览，通过 MCP 提供 | IDE 中的原生 SQL notebook；在所查阅的 MCP 参考中没有专门的 SQL 工具 |
| 诊断 | 显式的语法、ATC、Unit、dump 和 trace 工作流 | MCP 检查/数据流加上 IDE 原生诊断视图 |
| AI | 使用客户端选定的模型；不捆绑模型服务 | 外部代理加上可选的 SAP Joule 能力 |
| 支持与成本 | 社区维护；基础设施、SAP 访问和模型成本另计 | SAP 产品条款；MCP 支持与 AI 成本另有各自条件（见第 12 节） |

SAP 事实：[MCP 工具](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/mcp-tools)、
[服务器设置](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/enabling-adt-mcp-server)、
[Marketplace](https://marketplace.visualstudio.com/items?itemName=SAPSE.adt-vscode)。
ARC-1：[架构](architecture.md)、[授权](authorization.md)、[工具](tools.md)。

## 2. 决策指南——只用 ARC-1、只用 SAP，还是两者并用？

| 你的需求 | 起点 | 理由 / 限定条件 |
|---|---|---|
| 处理开放对象、未保存的代码和原生编辑器工作流 | **SAP ADT + 其 MCP 服务器** | 与开发者工作区集成最紧密；请确认所连接的服务器实际暴露了哪些文件工具 |
| 第一方生成器、ATC 豁免申请或 Joule 解释 | **SAP** | 已文档化的原生工作流；需满足后端和授权要求 |
| 为多个用户或远程代理提供单一受管端点 | **ARC-1** | 独立的服务器生命周期、认证、集中策略和审计 |
| 没有 IDE 在运行时的后端源码工作 | **ARC-1** | 直接访问 ADT；不需要 ADT 的虚拟文件系统访问权限 |
| 通过 MCP 执行 SQL 查询 | **ARC-1** | 独立的数据/SQL 权限，且结果有界 |
| 在 VS Code 中交互式地执行并保存 SQL 排查 | **SAP SQL notebook** | 原生编辑器、结果和统计；ARC-1 可以协助准备查询 |
| 通过 MCP 执行受治理的 CTS 发布或受支持的 Git 工作流 | **ARC-1** | 显式的操作和管控；Git 方面的限制依然存在 |
| 旧的 ECC/NetWeaver 或经典与现代对象混合的场景 | **在两边都评估具体工作流** | 连通性、编辑器覆盖范围和后端 API 可用性是不同的问题 |
| 先远程调研，再在 ADT 中本地检视/编辑 | **两者并用** | 保持目标/客户端/身份清晰明确；ARC-1 原生编辑器关联集成仍是草案（见第 15 节） |

本地 CLI 或桌面代理在支持该传输层和认证方式的前提下，也可以使用 SAP 的本地 MCP 端点。
「在 Copilot 之外」并不自动意味着「必须用 ARC-1」。
反过来，SAP 文档化了文件工具，也不意味着它那由 IDE 管理的服务器就变成了一个托管的多用户服务。
参见 [SAP 客户端配置](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/configuring-adt-mcp-server-ed94320814734d97801f51a5b6deb802)。

## 3. 各自是什么

**ARC-1** 把基于意图的 MCP 调用转换为已有的 SAP ADT/OData 操作。它的 12 个标准工具使用
`type`、`action` 之类的参数；可选的 hyperfocused 模式只暴露一个分发器。分发形式包括
npm/Docker、桌面套件、agent 插件和技能。它的服务器既可以在本地运行，也可以完全脱离任何 IDE 独立运行。
参见[部署](deployment.md)和 [agent 插件](agent-plugin.md)。

**SAP 的 ABAP MCP Server** 是 SAP ADT 工具链的一部分。在 VS Code 中，扩展与随附的 ABAP
语言服务器提供本地开发环境。MCP 服务器把选定能力开放给代理，而 IDE 另行提供额外的编辑器、视图和命令。
SAP 的 [Marketplace 描述](https://marketplace.visualstudio.com/items?itemName=SAPSE.adt-vscode)
覆盖的是**整个扩展**，而不只是 MCP。

因此，公正的对比必须区分 **MCP 操作**、**IDE 功能**、**客户端包实现**和
**后端执行成功**。扩展清单里的一个命令或公开文档里的一个工具，都不足以证明对你的目标系统调用成功。

## 4. 架构与运行位置

```mermaid
flowchart LR
  subgraph local["Developer machine"]
    Agent["Local AI client"] -->|HTTP + bearer token| SAPMCP["SAP ADT MCP Server"]
    SAPMCP --> ADT["ADT destination / developer session"]
    Editor["SAP ADT editor"] --> ADT
  end
  subgraph service["Managed ARC-1 deployment"]
    Clients["Remote or local AI clients"] -->|HTTPS + OAuth/JWT/API key| ARC["ARC-1 policy + audit"]
    ARC --> Route["Configured SAP connection / BTP destination"]
  end
  ADT --> SAP["SAP backend"]
  Route --> SAP
```

| 关注点 | ARC-1 | SAP ADT MCP |
|---|---|---|
| 进程生命周期 | 受管服务，或由客户端启动的本地进程 | 与本地 ADT 运行时绑定 |
| 多用户 | 集中认证、策略和审计 | 开发者本地会话；此处未确立可比的共享服务模型 |
| 多系统 | 默认单目标；BTP CF 多目标读取，加上可选的受限固定 PP 写入 | 感知 destination 的工具可配合已允许配置的 ADT 连接使用 |
| 可写的多系统访问 | 固定 PP 的对象写入与激活，需精确授权以及包/传输层双重清单；或用独立实例做管理操作/隔离 | 取决于允许的 destination、包、工具和 SAP 授权 |
| 到 SAP 的网络 | HTTP ADT；已配置处使用 BTP destination/Cloud Connector | 本地部署/私有云用 RFC destination；ABAP 环境/公有云用 HTTP destination |
| 运维 | 你自己负责部署、TLS 终止、更新和容量 | 你自己维护 IDE/客户端版本、destination、本地凭据和 SAP 前置条件 |

ARC-1 的[多目标契约](multi-target-setup.md)默认关闭。它要求显式选择目标，
其可选的共享 Basic 模式需单独开启，被标注为共享，并且限定只能有一个 CF 实例。
它绝不是主体传播的降级路径。
[多目标管理](multi-target-administration.md)记录了这些约束。

ADT 1.2 还支持在不依赖 SAP Logon Pad 的情况下录入自定义系统连接。这是一项
连接设置层面的改进，而不是要求 ARC-1 实现 RFC。
[SAP 1.2 发布说明](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/what-s-new)

## 5. 认证与身份

认证分为两跳：**客户端 → MCP 服务器**，然后是 **MCP 服务器 → SAP**。

| 层次 | ARC-1 | SAP ADT MCP |
|---|---|---|
| 客户端认证 | XSUAA OAuth、外部 OIDC JWT 或 API Key；本地 stdio 没有独立的 HTTP 认证层 | 为本地 HTTP 端点生成的 bearer token |
| SAP 认证 | 主体传播、Basic 身份、BTP OAuth 或基于 cookie 的已配置路径，取决于部署方式 | 现有的 ADT 连接和开发者登录 |
| 按用户的 SAP 身份 | 通过正确配置的按用户路径（如主体传播）实现 | 本地 ADT 会话的使用者 |
| 重要限制 | 通过 OAuth 认证的 MCP 请求本身**并不能**证明 SAP 主体传播已生效 | 本地 MCP 客户端**不会**从开发者会话获得独立的 SAP 身份 |

两者都仍受 SAP 授权约束。ARC-1 的作用域只会收窄其服务端天花板，不会授予 SAP 权限。
即使 ARC-1 记录了不同的 MCP 调用者，共享的 SAP 凭据仍然是共享的后端身份。
参见[认证总览](enterprise-auth.md)和[主体传播](principal-propagation-setup.md)。

原页面早期关于 VS Code「SNC/SSO only」的说法已不是当前的兼容性规则。
请针对已安装的 ADT 版本和 destination 类型验证认证方式的选择。
[SAP 连接文档](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/what-s-new)

## 6. 集中配置与治理

**SAP 1.2 提供了明确的 MCP 访问控制。** 其
[设置文档](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/enabling-adt-mcp-server)
与已安装的设置一致：访问限制默认启用；随附的 destination 和包清单为空；原生文件编辑默认关闭。
Destination/项目规则同时限制读取和写入。包规则限制创建/修改，**但不限制包的读取**。

| 控制项 | ARC-1 | SAP ADT for VS Code 1.2 |
|---|---|---|
| 初始访问 | 写操作、数据预览和自由 SQL 需要分别显式开启 | 服务器初始关闭；限制已启用且清单为空；文件编辑工具另行关闭 |
| 包写入规则 | 按真实包强制执行；支持精确名称、前缀和子树 | 可配置的对象创建/修改包匹配模式 |
| 包读取隔离 | 写入白名单不限制源码读取 | 包变更清单不限制已允许 destination 内的读取 |
| 目标访问 | 实验性多目标模式下的可选、由 IAM 分配的 XSUAA 目标授权 | 允许的 destination/项目 |
| 操作限制 | 按操作的拒绝规则和按用户作用域与服务端天花板取交集 | 选定的工具/配置控制；此处未确立等效的集中式按用户作用域模型 |
| 数据控制 | 预览/SQL 管控开关、结果预算和可选的精确来源黑名单 | SAP 授权和适用的工具设置；包写入规则不是数据隔离手段 |
| 集中审计 | 结构化事件写入已配置的 stderr/文件/BTP Audit Log sink | 本地工具记录和 SAP 侧记录；此处未确立等效的集中式 ARC-1 式 sink |
| 容量控制 | SAP 并发上限、数据结果准入限制、OAuth/HTTP 速率控制和可选的按用户限制 | 未验证有可比的集中式服务级容量契约 |
| 配置归属 | 运维方配置；CF 使用 MTA 属性/环境变量，本地使用支持 CLI/环境变量/`.env` | IDE 设置，受组织的终端设备管理约束 |

一个具体的 SAP 示例：

```json
{
  "adt.mcpServer.enabled": true,
  "adt.mcpServer.accessRestrictionsEnabled": true,
  "adt.mcpServer.accessRestrictions": {
    "destinations": "DEV_001",
    "packages-objectChanges": "ZDEMO*"
  },
  "adt.mcpServer.enableEditFileToolForABAPObjects": false
}
```

`DEV_001` 必须是你实际的本地 destination 别名。这样会允许 MCP 访问该 destination，
并把对象变更限制在匹配的包内；它**不会**隐藏其他包中的源码，
关闭文件编辑工具也**不会**关闭所有其他变更类工具。

对 ARC-1 而言，[授权与角色](authorization.md)、
[目标授权](multi-target-authorization.md)和
[配置优先级](configuration-precedence.md)定义了相应的服务端控制项。
两个产品的包写入清单都不是通用的保密边界。

## 7. 能力与工具面

### 7.1 SAP 当前已文档化的目录

当前的 [SAP MCP 参考](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/mcp-tools)
列出了 **33 个工具标识符**，分组如下。这是一个**文档计数**，既不是通用的
`tools/list` 结果，也不是与 ARC-1 那 12 个更宽泛的意图工具的排名对比。

| 家族 | 已文档化的 ID |
|---|---|
| Destinations | `abap_lists_destinations` |
| 创建 | `abap_object_create`、`abap_object_get_creatable_type_detail`、`abap_repository_list_creatable_types`、`abap_object_validate_creation` |
| 激活 / 检查 | `abap_activate_objects`、`abap_object_check` |
| 搜索 | `abap_repository_search_object` |
| 文件 | `abap_resolve_file_uris`、`abap_read_file`、`abap_edit_file` |
| 传输层 | `abap_transport_create_request`、`abap_transport_get_request`、`abap_transport_get_unified_diff` |
| Unit | `abap_run_unit_tests` |
| 生成器 | `abap_objects_generator_list`、`abap_objects_generator_get_schema`、`abap_objects_generator_run` |
| 业务服务 | `abap_business_service_get_info`、`abap_business_service_list` |
| ATC | `abap_run_atc`、`abap_atc_get_result`、`abap_atc_execute_deterministic_quickfixes`、`abap_atc_apply_ai_fix`、`abap_atc_get_ai_fix_result`、`abap_atc_exemption_request`、`abap_atc_exemption_approvers` |
| 数据流 | `abap_feed_query`、`abap_feed_get_schema` |
| Joule 解释 / 文档 | `abap_explain_object`、`abap_docs_dcp` |
| 对象操作 | `abap_object_list_actions`、`abap_object_run_action` |

**名称在不同文档和构建版本中会有差异。** 对 1.2 包的安装检查
（见 [PR #1025 的调研](https://github.com/arc-mcp/arc-1/blob/adfae1e1addbe2b785089458316d0b5dae39e006/docs/research/2026-10-17-adt12-native-ide-links.md)）
发现了包括 `abap_object_get_file_uri`、`abap_object_list_file_uris`、
`abap_object_read_file`、`abap_object_edit_file` 和 `abap_repository_find_references` 在内的名称。
那次早期会话中解析器并不可用；[10 月 19 日的后续核查](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-verification.md)
验证了原生解析和源码打开。配置代理时请以所连接服务器的实际目录和 schema 为准；
不要想当然地替换文章里的 ID。

### 7.2 ARC-1 的 12 个意图工具

| 工具 | 范围 |
|---|---|
| `SAPRead` | 源码/元数据、有界源码窗口与 grep、版本、文本元素、受控的表预览 |
| `SAPSearch` | 对象名搜索、精确 TADIR 查询、受后端管控的源码文本搜索 |
| `SAPWrite` | 创建/更新/删除、类/方法和过程单元手术、文本修改、RAP 脚手架 |
| `SAPActivate` | 单个/批量激活以及服务绑定发布工作流 |
| `SAPNavigate` | 定义、引用、补全、层次结构以及可选的有界实时关系 |
| `SAPQuery` | 受控 SQL；按精确键读取已存储的 SAPscript 文本属于 **1.6.0 之后** 合并的工作 |
| `SAPTransport` | 列出/获取/对比/检查/历史，层/目标以及受控的生命周期操作 |
| `SAPGit` | 依赖后端的 Git 读取和受控的 abapGit 工作流；gCTS 变更处于隔离状态 |
| `SAPContext` | 依赖关系、API 契约和压缩后的源码上下文 |
| `SAPLint` | 离线 abaplint 和 SAP 格式化工作流 |
| `SAPDiagnose` | 语法、ATC、快速修复、Unit、dump、trace 以及其他有明确限定的诊断 |
| `SAPManage` | 包/API 状态/FLP 操作、功能探针和缓存管理 |

[工具参考](tools.md)定义了各工具的参数和限制。功能探针、后端版本、
部署模式和策略都可能收窄对外声明的工具面。Hyperfocused 模式、扩展以及
仅聚合的 `SAPTargets` 目录属于另外的范畴；「12」是标准意图工具的基线。
对于 abapGit 变更，即使请求已被接受，在没有权威后置条件可供核验时仍可能被报告为不完整。
不要把「支持 Git」理解为不受限制且经过验证的变更生命周期。

### 7.3 能力矩阵

**Documented** 意味着 SAP 已发布该能力；**IDE** 表示由周围的编辑器提供。
所查阅目录中缺失的某项操作，并不能证明永远不会有某个后端专属的对象操作来提供它。

| 工作流 | ARC-1 | SAP MCP / ADT |
|---|---|---|
| 对象名搜索 | MCP | 已文档化的 MCP |
| 读取源码 | MCP，基于后端源码状态 | 已文档化的 MCP 文件；虚拟编辑器集成 |
| 编辑源码 | MCP，包括聚焦式手术 | 已文档化的 MCP 文件编辑，需显式开启；IDE 编辑同样可用 |
| 源码文本搜索 / 引用 | MCP，取决于后端 | 源码文本搜索是 IDE 功能；引用工具在已安装包中可见，但未确认在每个会话中都可用 |
| 创建 / 激活 | MCP | 已文档化的 MCP 和 IDE |
| RAP 生成 | 脚手架、实现生成和技能 | 由后端驱动的生成器目录 |
| 语法 / ATC / Unit | 各自独立的显式工作流 | 已文档化的 MCP 检查、ATC 和 Unit |
| ATC 确定性修复 | 支持，带有按操作区分的保存/应用语义 | 已文档化的 MCP |
| Joule 解释 / AI 修复 / 文档检索 | 不内嵌 Joule 服务；请使用客户端模型和文档工具 | 已文档化的需额外付费的能力 |
| ATC 豁免申请 / 审批人查询 | 未确立等效的已发布工作流 | 已文档化的 MCP 和 IDE |
| 短 dump / Gateway 错误 / 系统消息 | 有明确限定的诊断操作 | 已文档化的 MCP 数据流；IDE 的 Feeds 视图同样可用 |
| 通过 MCP 执行 SQL / 访问表数据 | 受控且有界 | 在所查阅的参考中没有专门的 SQL MCP 工具 |
| 保存的 SQL notebook | 提供原生格式编写指引；没有 ARC-1 执行器 | IDE 的 `.abapsql` notebook |
| 传输层获取/创建/对比 | MCP；更强的评审语义在 1.6.0 之后合并 | 已文档化的 MCP |
| 传输层发布 | 受控的 MCP | IDE 的 Transport Organizer；在所查阅的参考中没有专门的发布 MCP ID |
| gCTS / abapGit | 读取；受约束的 abapGit 变更 | 在所查阅的 MCP 参考中没有专门的 Git 家族 |
| 数据字典激活日志查看器 | 当前 main 上没有经过验证的读取器 | IDE 功能 |
| 调试器 / 行内补全 / 专用编辑器 | 没有集成 IDE | ADT 原生功能 |
| 通用对象操作执行 | 没有无限制的核心分发器；有分类的工具/扩展 | 已文档化的操作发现/执行 |
| 集中式多用户服务 | 支持的部署模型 | 未确立可比的托管模型 |
| 速度 / token 节省对比 | 无正面对比基准 | 无正面对比基准 |

来源：[SAP MCP 目录](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/mcp-tools)、
[SAP 版本矩阵](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/what-s-new)、
[ARC-1 工具](tools.md)以及[当前采用情况调研](https://github.com/arc-mcp/arc-1/blob/main/docs/research/adt-vscode-1.2/README.md)。

### 7.4 周围的 IDE 工作流同样重要

即便由 ARC-1 提供代理的后端访问，这些都是值得把 ADT 留在工作流中的理由。
它们不应被算作额外的 MCP 工具。

| ADT 工作流 | 实际价值 | 与 ARC-1 的关系 |
|---|---|---|
| ABAP Timeline | 在编辑器中检视对象修订并比较版本 | 版本/源码读取和传输层对比能提供后端证据；但没有原生的时间线 UI |
| SQL Notebook | 保存 SQL 和 Markdown；检视结果/统计并导出输出 | 通过 MCP 准备原生 notebook 或查询；两条执行路径仍是分开的 |
| Transport Organizer | 浏览请求/任务/对象并执行原生传输层操作 | 为代理工作流提供显式的 MCP 传输层操作；不主张 UI/操作覆盖完全等同 |
| Feeds 与数据字典激活日志 | 在源码旁排查后端诊断 | 已有诊断工具与 feeds 有重叠；通用的数据字典激活日志读取器仍待实现 |
| 服务消费模型 | 基于服务元数据构建集成 | ARC-1 中未确立等效的原生 SRVC 编写工作流 |
| 从服务绑定生成 Swagger | 在 IDE 中检视/测试 OData V2/V4 服务 | 读取绑定或发布绑定不等同于交互式服务测试客户端 |

参见 [SAP 发布说明](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/what-s-new)、
[Timeline](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/abap-timeline-view)、
[Transport Organizer](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/transport-organizer)
以及 [SQL Notebook](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/working-with-sql-console)。

## 8. 系统与对象类型的覆盖范围

请分别检查四件事：**连接支持、编辑器支持、暴露的 MCP 操作，以及
后端/AI 前置条件**。安装更新的客户端并不会升级 SAP 后端。

SAP 的 [1.2 版本矩阵](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/what-s-new)
点名了 ABAP 环境 **2611**、S/4HANA Cloud Public Edition **2702**，以及新功能对应的不同
本地部署/私有云版本。其中一些版本晚于本次对比日期。这些行并不能证明今天每一个已文档化的 MCP 工具
都能在 S/4HANA 2023 上工作，也不足以断言所有更老的系统都不受支持。

| 对象/工作流 | ARC-1 基线 | SAP ADT 1.2 证据 |
|---|---|---|
| 程序、include、类、接口、功能组/模块 | 带类型特定限制的读/写；过程单元和方法手术 | 原生 IDE 覆盖；针对具体的 MCP destination 查询可创建类型 |
| 数据元素、消息类、包 | 读/写/管理工作流 | 明确的当前 IDE 覆盖；它们在某个六月快照中缺席属于过时证据 |
| 域 | 结构化读/写 | 未被所查阅的 VS Code 1.2 覆盖列表确立；请单独验证 |
| BAdI 实现 / 增强 | 1.6.0 中的 ENHO/XHB 编写；更广泛的增强编写仍有限 | BAdI 实现和 spot 已文档化；不要由此推断每种增强子类型都支持 |
| 表类型、技术设置、索引 | 依赖版本的表类型/设置/经典索引支持 | 技术设置和 CDS 实体索引已文档化；经典索引与 CDS 索引是不同的契约 |
| CDS/RAP 和服务器驱动对象 | 特定的已注册家族，由后端发现能力管控 | 当前编辑器/生成器覆盖较广，同样依赖后端 |
| SMBC | 支持读取；不支持源码编写 | 列入 ADT 的对象覆盖范围 |
| 服务消费 / 转换 | 未确立原生的 SRVC/XSLT 编写 | 原生的服务消费和转换工作流已文档化 |
| Launchpad | UIAD 加上单独的传统 FLP 操作；不主张页面/空间模板能力等同 | UIAD/UIPG/UIST 覆盖已文档化 |
| 事务 | 元数据读取；未确立原生的源码/写入端点 | 列出了 IDE 的事务支持 |
| Dynpro / Web Dynpro | ADT 覆盖有限；没有完整的设计器 | 不要因程序支持就推断完整的经典设计器能力等同 |

参见 [ARC-1 的类型特定契约](tools.md)、
[剩余的对象覆盖](roadmap.md)以及
[SAP 支持的对象类型](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/supported-object-types)。
仅看数量会掩盖读取/创建/更新/激活之间的差异以及不受支持的子类型。

## 9. MCP 客户端与 IDE 兼容性

| 客户端场景 | ARC-1 | SAP ADT MCP |
|---|---|---|
| VS Code 中带 SAP ADT 的 Copilot | 本地或远程 MCP；后端工作流 | 原生开发集成 |
| Claude/Codex/Gemini 或其他本地 MCP 客户端 | stdio 或 HTTP，取决于客户端支持情况 | 本地 HTTP + bearer token 可以配置；实际工具和虚拟文件处理方式很关键 |
| 远程代理平台、CI worker 或自动化 | 独立托管的端点 | IDE 本地进程并不是集中托管服务的已文档化替代方案 |
| 浏览器客户端 | 需要兼容的认证/CORS/托管 | 不要为了模仿团队服务而把本地端点暴露到公网 |
| VS Code 分支版本 | ARC-1 与编辑器无关 | SAP 仅支持在官方 Microsoft VS Code 中可复现的问题 |

MCP 兼容性并不能证明每个客户端都支持相同的认证、虚拟文件系统或编辑评审体验。
SAP 的文件工具缩小了原有的文件系统差距，但必须在实际连接中确认它们确实存在。参见
[Marketplace 支持条件说明](https://marketplace.visualstudio.com/items?itemName=SAPSE.adt-vscode)
和 [ARC-1 安装选项](deployment.md)。

## 10. 安全态势（概要）

真正有用的区分是**本地开发信任**与**运营共享服务**。

SAP 把本地端点/令牌、显式的 MCP 限制以及开发者的 SAP 权限组合在一起。
ARC-1 在作为共享服务部署时，会增加一层集中的策略与审计边界。它的价值取决于是否正确配置了
这层边界，包括 SAP 身份路径和数据权限。
无论哪种设置，都不会让任意的代理指令变得可信。

对两者而言，源码、诊断信息和查询到的业务数据都可能到达所选定的模型提供方。
允许变更的包并不限制代理能读取的全部数据。审计记录同样不能证明所请求的变更是正确的，
也不能证明每一项后端影响都经过了独立验证。

ARC-1 运维方应参考[安全指南](security-guide.md)、
[授权契约](authorization.md)和[数据结果规模指引](btp-administration.md#数据预览的内存容量规划)。
SAP 提供自己的
[安全建议](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/security-recommendations-and-considerations)。
本对比不构成对任何一方的安全认证。

## 11. 配置工作量

**SAP 本地工作流：** 安装/更新 ADT，配置并登录 destination，启用 MCP，
设置显式的 destination/包限制，然后用本地 URL 和生成的令牌配置客户端。
只有在确实需要该工作流时才启用原生文件编辑；SAP 警告说它可能与其他编辑工具冲突。
VS Code 的默认值是 `http://localhost:2236/mcp`。
早先在 Eclipse 上的观察值是 2234；那不是 VS Code 的默认值。
[SAP 配置](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/enabling-adt-mcp-server)

**ARC-1 本地工作流：** 遵循[快速上手](quickstart.md)或
[桌面/插件安装](install-in-claude.md)，配置 SAP 连接，并以默认的只读策略启动。
只启用真正需要的操作。

**ARC-1 共享部署：** 从 [BTP 拓扑指南](btp-overview.md)开始，然后是
[Cloud Foundry 操作手册](btp-cloud-foundry-deployment.md)。Destination、角色、传播、
Cloud Connector、内存规划和运维归属会让这是一项更大的配置工作。
这些投入换来的是一个可以脱离开发者笔记本独立运行的服务。

本次未做配置耗时的实测对比。

## 12. 成本与许可

| 问题 | ARC-1 | SAP ADT / MCP |
|---|---|---|
| 软件许可 | MIT；ARC-1 无许可费用 | SAP Developer License Agreement 及适用的 SAP 产品条款 |
| 基础设施 | 你自己的本地主机/容器/BTP 部署 | 本地 ADT 运行时以及所需的任何 SAP 服务 |
| 外部模型 | 你所选提供方的条款和成本 | 你的代理提供方的条款同样适用 |
| 内嵌 AI | 不捆绑模型端点 | 依赖 Joule 的功能可能消耗 token/产生额外费用 |
| 支持 | 社区维护；ARC-1 没有 SAP 支持合同 | SAP 当前的 MCP 参考条件：在有效的 Joule for Developers、ABAP AI capabilities 许可下提供支持 |

当前 SAP 的表格把**对象解释、ABAP 文档检索以及两个 ATC AI 修复
工具**标记为需要消耗 token/产生额外费用。其他条目的费用处理方式不同。
该表格**不是一句笼统的「无需许可」声明**，支持资格也是另一项独立条件。
请向 SAP 确认适用的部署和商业条款。
[SAP MCP 参考](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/mcp-tools)、
[SAP 扩展许可](https://marketplace.visualstudio.com/items?itemName=SAPSE.adt-vscode)

两者都可以配合外部代理使用；自由选择 LLM 并非 ARC-1 独有。
本页不假定某个特定的底层 Joule 模型，也不引用未经核实的价格。

## 13. SAP 的 API 政策与自定义 MCP 路径

核查于 **2026 年 10 月 21 日**：[API Policy](https://help.sap.com/doc/sap-api-policy/latest/en-US/API_Policy_latest.pdf)
为 v.4.2026a，[官方 FAQ](https://www.sap.com/documents/2026/04/e2a0665e-4c7f-0010-bca6-c68f7e60039b.html)
为 v1.3（2026 年 6 月）。Q56 在一定条件下允许自定义 MCP 服务器；Q32 不要求使用 Integration
Suite。对于自定义 MCP，我们推荐以 SAP 的[参考架构 137800](https://architecture.learning.sap.com/docs/ref-arch/137800)
作为主要的设计与控制基线。

Q33 把 ADT API 归类为内部接口，并将开发用途限制在受认可的渠道内。SAP 提供的
开发者工具属于其示例之一；ARC-1 直接使用 TypeScript 的 ADT 客户端并未被特别点名。
SAP 发布自己的 MCP 服务器，并不意味着类比之下就授权第三方使用 ADT。
BTP 托管和「仅用于开发」的定位并不能解决这个渠道相关的问题。
关于推荐路径、剩余控制措施以及需要向 SAP 澄清的具体问题，参见
[SAP API Policy & Architecture Alignment](sap-api-policy-and-architecture.md)。

## 14. 并非二选一——可组合的 MCP 生态

客户端可以组合使用多个服务器和可复用技能。一种有用的搭配是：本地编辑器工作流用 SAP ADT，
受治理的后端访问用 ARC-1，调研则用文档/Notes 工具。

SAP 现在也文档化了自己的 ABAP 文档工具。更广泛的文档或 Notes 连接器仍可补充覆盖范围；
请检查它们的来源、凭据和条款，而不要想当然地认为一个文档工具能覆盖所有 SAP 产品。
ARC-1 的[技能](skills.md)提供的是可复用的工作流，而不是新的后端权限。

[SAP MCP/技能目录](https://github.com/marianfoo/sap-ai-mcp-servers)是一个发现类资源，
不是对其中所列每种组合的背书或兼容性证明。

## 15. 组合使用

### 先调研，再打开原生编辑器

代理可以用 ARC-1 调研后端对象，再用 SAP ADT 在本地检视相应的源码。请明确
**系统、SAP 客户端、destination 别名和源码状态**。
BTP destination 名称或 SAP SID 不一定就是本地 ADT 的 destination 别名。

[PR #1025 草案](https://github.com/arc-mcp/arc-1/pull/1025)专门为 VS Code
导航使用 SAP ADT MCP：ARC-1 调研 → 原生解析器 → SAP ADT 编辑器。每位开发者确认自己面向
同一后端/客户端的本地 destination；不需要 ARC-1 的 destination 映射头。Eclipse
仍保留可选的 SID 关联。[设置说明](ide-integration.md)和
[原生实测验收](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-verification.md)
记录了先做固定/聚合的 BTP 读取，再经 Copilot 解析并打开权威源码的过程。在所测试的
VS Code 1.142 / Copilot 0.70.0 环境中，清除过期校验器并重新加载窗口、保留各自独立且稳定的条目后，
Copilot 聚合重连通过。**A4H/100 仍存在超时场景；第二用户、被拒目标和仅 PP
多实例的验收仍未完成。**
打开链接并不能证明能复用权威的脏缓冲区，也不能证明 Keep/Undo、保存、激活或
传输层选择能力等同。
早先的 [#676 桥接提案](https://github.com/arc-mcp/arc-1/pull/676)已关闭，未合并。

### 先调研数据，再保存 notebook

用 ARC-1 受控的 SQL 工具做代理查询，用 SAP 原生的 `.abapsql` notebook 做带 Markdown、
结果和统计的交互式排查。
[SAP 的 notebook 文档](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/working-with-sql-console)
描述了行数限制和导出方式。ARC-1 的[编写指南](sql-notebook-authoring.md)保留原生格式；
但它不安装 notebook 执行器。在 ADT 中执行单元格使用的是 **ADT 自己的**
destination 和控制项，而不是 ARC-1 的策略。

### 先评审传输层，再执行相应检查

两者都暴露传输层对比。ARC-1 在 1.6.0 之后的[评审改进](review-workflows.md)会区分
已发布历史与当前活动源码，保留缺失/未评审的范围并对工作量设限。
但它们并不提供对文本池、DDIC 元数据、Customizing 或每个
功能组组件的完整历史评审。分页不是不可变快照。对当前对象执行语法、ATC 和 Unit
并不能验证更早的传输层快照。

### 现有对比驱动工作的状态

状态核查于 **2026 年 10 月 18 日**。这些区分用于防止调研计划被写成产品承诺。

| 工作 | 状态 | 本页可以主张的内容 |
|---|---|---|
| 目标授权、BAdI 写入、表/文本编写改进 | **已在 1.6.0 中发布** | 各项限制参见[发布说明](release-notes.md#160-可选的目标访问与更安全的编写2026-10-17) |
| [#1008 传输层评审](https://github.com/arc-mcp/arc-1/pull/1008) | **1.6.0 之后已合并** | 改进后的有界 MCP 源码评审；需要更新的构建版本 |
| [#1012 已存文本](https://github.com/arc-mcp/arc-1/pull/1012) | **1.6.0 之后已合并** | 按精确键读取经典 SAPscript 文本；不是通用的簇解码器 |
| [#1023 notebook 指引](https://github.com/arc-mcp/arc-1/pull/1023) | **已合并**；[#1009](https://github.com/arc-mcp/arc-1/pull/1009) 已关闭未合并 | 原生格式的示例/指引和回归证据；没有执行器/导入器 |
| [#1016 拒绝规则指引](https://github.com/arc-mcp/arc-1/pull/1016)、[#1019 语法结果修复](https://github.com/arc-mcp/arc-1/pull/1019) | **1.6.0 之后已合并** | 小范围修复；没有来自已关闭的 [#1010](https://github.com/arc-mcp/arc-1/pull/1010) 的策略预览功能 |
| [#1020 dump 过滤器](https://github.com/arc-mcp/arc-1/pull/1020) | **开放草案** | 调研/实现证据，不是已发布的能力 |
| [#1024 已保存的应用日志](https://github.com/arc-mcp/arc-1/pull/1024) | **开放草案** | 原生 SLG1 读取器提案；不是数据字典激活日志 |
| [#1025 编辑器关联](https://github.com/arc-mcp/arc-1/pull/1025) | **开放草案** | 本地/BTP 导航和重连证据；仍有 client-100 和部署方面的限定条件 |
| [#1011 更广泛的诊断](https://github.com/arc-mcp/arc-1/pull/1011) | **开放草案** | 独立调研的来源；不是整体交付的等同能力 |

[调研索引](https://github.com/arc-mcp/arc-1/blob/main/docs/research/adt-vscode-1.2/README.md)
记录了推翻最初采用建议的后续决策。

## 16. 各自的最佳适用位置

**SAP ADT 及其 MCP 服务器**在以下情况下契合度最高：开发者的编辑器、既有
会话、原生生成器、对象编辑器和 Joule 工作流是任务核心。1.2 版本的
扩展实质性地缩小了此前代理源码访问和诊断方面的差距。

**ARC-1** 在以下情况下契合度最高：团队需要独立的 MCP 服务、集中管控、
显式的后端工作流和远程代理访问。源码手术、SQL 访问以及它所支持的
传输层/Git 操作仍是有用的具体能力。

ARC-1 的局限依然重要：它由社区维护、由你运营、后端契约各有差异、
多目标写入仅限于固定 PP 的对象写入和激活（不含包/CTS/Git 管理）、gCTS 变更处于隔离状态，
并且它不能替代 IDE。核心的报表/类执行和直接 RFC 是有意排除的；选择性启用的
扩展有自己的管控机制。参见[扩展](extensions.md)和
[ADR-0009](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0009-abap-execution-and-rfc-belong-in-extensions.md)。

工具数量更多或 schema 更小，都不能证明任务完成得更好。请在你实际的后端上
用有代表性的工作流来做选择，然后验证最终得到的源码、数据和身份。

## 参考来源

### 当前主要参考

- [SAP ADT for VS Code — Marketplace](https://marketplace.visualstudio.com/items?itemName=SAPSE.adt-vscode)
- [SAP MCP 工具目录](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/mcp-tools)
- [SAP MCP 启用与限制](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/enabling-adt-mcp-server)
- [SAP MCP 客户端配置](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/configuring-adt-mcp-server-ed94320814734d97801f51a5b6deb802)
- [SAP ADT 版本/后端矩阵](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/what-s-new)
- [SAP SQL notebook](https://help.sap.com/docs/abap-cloud/abap-development-tools-for-visual-studio-code/working-with-sql-console)
- [SAP API Policy PDF](https://help.sap.com/doc/sap-api-policy/latest/en-US/API_Policy_latest.pdf)
- [ARC-1 1.6.0 发布](https://github.com/arc-mcp/arc-1/releases/tag/v1.6.0)、[工具契约](tools.md)、
  [授权](authorization.md)、[安全](security-guide.md)、[路线图](roadmap.md)
- [刷新证据与 PR 核对](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-18-sap-mcp-comparison-refresh.md)

### 历史快照

最初**2026 年 6 月 16 日**的观察基于单个 S/4HANA 2023
后端上 Eclipse 的 `ADT MCP Server` v1.0.0：20 个工具、24 种可创建对象类型、端口 2234，
且 MCP 资源/提示列表无法使用。
这些仅是历史观察。它们不描述 VS Code 1.2，不能确立当前的缺失情况，
也不能取代今天的文档和所连接服务器的实际目录。
