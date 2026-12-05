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
| 目标授权、BAdI 写入、表/文本编写改进 | **已在 1.6.0 中发布** | 各项限制参见[发布说明](release-notes.md#160-optional-target-access-and-safer-authoring-2026-10-17) |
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
