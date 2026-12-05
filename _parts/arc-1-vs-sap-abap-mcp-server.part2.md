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
