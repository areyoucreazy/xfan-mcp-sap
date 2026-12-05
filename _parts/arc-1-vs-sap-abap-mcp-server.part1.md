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
