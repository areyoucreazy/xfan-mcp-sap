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
[授权契约](authorization.md)和[数据结果规模指引](btp-administration.md#data-preview-ram-sizing)。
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
