# SAP BTP：从这里开始

在创建服务、destination 或角色集合之前，用本页来选择正确的 ARC-1 拓扑和文档路径。
这是一张地图，不是第二份部署操作手册。权威的
命令仍在 [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)中。

**文档版本：** 网站和仓库的 `main` 可能比你手上的部署更新。
对于已有安装，请使用构建其构件时所用的源码版本的指南和示例；
如果不知道该版本，请询问部署负责人。`docs/plans/` 或 `docs/research/` 中
提出的设置不是部署要求。

!!! tip "推荐的起步路径"

    对于大多数要把 ARC-1 接入一个或多个本地部署 SAP 系统的团队，请从
    **使用 XSUAA 和主体传播（Principal Propagation）的只读 BTP Cloud Foundry 部署**开始：

    按照 [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)执行。第 4 步会从同一个
    检出版本中选择单 PP 或多 PP 的示例；请一直按该操作手册执行到验收环节。

    **可选，不是前置条件：** 如果团队需要不同的目标清单，在较大的
    landscape 中尤其如此，请使用[目标过滤](multi-target-authorization.md#何时使用)。它遵循 IAM
    的分配，而不是自动发现 SAP 账户。仅多 PP 配置本身仍保持标准
    访问：每个读取者都可以看到/尝试所有目标，且 SAP 仍会检查用户的访问权。
    在分配受限用户之前请选择过滤路径；起步阶段不需要改动 IAS。

    如果某个目标可以接受共享的 SAP 身份，请在同一份操作手册中使用
    [单 Basic 配置](btp-cloud-foundry-deployment.md#单目标只读共享-basic-配置文件)。
    XSUAA 仍然负责认证 MCP 用户。

    只有当上述建议不适合你的 landscape 时，才从下面的拓扑表开始。

对于自定义 MCP，SAP 的参考架构是主要的设计与管控基线。
[API 策略评估](sap-api-policy-and-architecture.md)解释了条件化路径、剩余的
管控措施，以及 ARC-1 所需的 ADT 专项澄清。仅做技术部署并不能
确立策略权限。

## 选择拓扑

| 你的 SAP landscape | ARC-1 形态 | SAP 身份 | 后续文档 |
|--------------------|-------------|--------------|---------------|
| 一个本地部署的 SAP 系统/client | 一个 `/mcp` 端点 | 推荐主体传播；也支持共享 Basic | Cloud Foundry 部署 — [单 PP](btp-cloud-foundry-deployment.md#单目标只读-pp-配置文件) 或 [单 Basic](btp-cloud-foundry-deployment.md#单目标只读共享-basic-配置文件) |
| 多个本地系统或 client，需要读取访问和可选的作用域化 PP 写入 | 固定的 `/<SYSTEM>/<CLIENT>/mcp` 路由加上 `/multi/mcp` | 推荐主体传播；共享 Basic 是明确的例外 | [Cloud Foundry 部署](btp-cloud-foundry-deployment.md) — 多 PP 配置 |
| 一个通用 `/mcp` 端点，旁边还有无变更能力的多目标路由 | 仅标准访问（`standard`）；选择启用目标强制执行会拒绝该拓扑 | 各路径分别配置 | 部署前先阅读[并排对比风险](multi-target-administration.md#可选的单目标-mcp) |
| BTP ABAP Environment | 一个 `/mcp` 端点 | `OAuth2UserTokenExchange` | [BTP ABAP Environment](btp-abap-environment.md) |
| S/4HANA Public Cloud 开发者扩展 | 一个 `/mcp` 端点 | 按用户的 SAML/OAuth 交换 | [S/4HANA Public Cloud](s4hana-public-cloud.md) |
| 需要对多个 SAP 系统写入，且要求更强的隔离 | 每个目标一个 ARC-1 实例和 MCP 连接 | 每个实例独立的身份与安全策略 | [独立实例](multi-target-administration.md#何时使用独立实例更安全) |

!!! note "写入需要单独固定的 PP 连接"

    聚合路由和 Basic 路由保持无变更能力。[固定写入指南](multi-target-writes.md)
    通过目标过滤的 PP 路由添加 `SAPWrite` 和 `SAPActivate`（激活），
    并附带服务器、destination 和精确的用户授权。CTS/Git 管理和插件仍不可用。
    独立的单目标 `/mcp` 只有在标准读取的多目标模式下才能共存。

## 按此顺序完成部署

<a id="1-deploy-the-btp-application-boundary"></a>
<a id="2-configure-who-may-call-arc-1"></a>
<a id="3-configure-how-each-call-reaches-sap"></a>
<a id="4-add-multi-system-routing-only-when-required"></a>
<a id="5-hand-over-operations"></a>

按照[部署操作手册](btp-cloud-foundry-deployment.md)从前置条件一直执行到
验收。它会在需要时引入 Destination、Connector、Basis 和 IAM 的负责人；
所选的单目标 destination 或 destination 对必须在配置好的应用
启动之前就存在。不要把这些专项页面当成之后还要额外执行的部署。

对于已有部署，请使用[下面的任务地图](#快速找到正确的页面)来添加目标、
更改访问、诊断故障或规划升级。Destination 变更和角色变更有
不同的生效规则；相关细节由链接的管理指南负责。

## 让每个值只存在于一处

| 控制面 | 存放位置 | 不要存放的位置 |
|---------------|------------|-------------------|
| 仓库 `mta.yaml` | 产品默认值、服务拓扑、绑定、角色模板和角色集合 | 客户的 destination 或机密 |
| 客户 `.mtaext` | 持久路由、实例数量、所选拓扑、目标授权模式，以及应用安全上限 | Destination 凭据或按用户的目标分配 |
| BTP 子账号 destination | SAP URL/client、认证模式、Cloud Connector location，以及支持的目标本地多目标策略 | 全局 ARC-1 授权或写入策略 |
| XSUAA 角色和角色集合 | 人的 ARC-1 权限范围；启用可选强制执行时，角色还携带 `arc1_targets` 授权 | SAP 用户名/密码；目标属性不限制标准（`standard`）访问 |
| Cloud Connector 和 SAP | 网络资源、信任、证书映射、SAP 角色 | MCP OAuth 角色 |
| MCP 客户端 | ARC-1 端点 URL 和 OAuth 注册状态 | Destination 或 SAP 凭据 |

BTP Destination 管理员和 XSUAA 角色管理员控制的是不同的边界。请
保持这种区分：destination 说明 ARC-1 如何到达某个 SAP 目标；角色集合说明
已认证的人可以要求 ARC-1 做什么。

## 客户最低验收标准

把端点交给用户之前：

- [ ] 已部署版本和客户的 `.mtaext` 已记录且可复现。
- [ ] 每个预期的 XSUAA 角色集合都存在，包含来自当前 XSUAA 实例的角色，
      并已在新的应用登录后测试过，包括预期的拒绝。
- [ ] 一个只读试点用户可以完成一次安全读取，且不能调用 data、SQL 或变更类操作：
      标准访问用普通 Viewer；过滤访问用精确目标的角色集合。
- [ ] 主体传播能识别真实的 SAP 用户；共享 Basic 只标识已批准的
      技术用户，并保持为明确接受的例外。
- [ ] 多目标 Admin 诊断能解释每一个被接受和被排除的 destination，且不
      暴露凭据或内部 URL。
- [ ] 如果启用目标授权，其[就绪与验收检查](multi-target-authorization.md)
      全部通过，包括允许/拒绝的目标以及不带执行授权的 Admin 诊断。
- [ ] 限流、SAP 并发、实例数量、审计访问、升级和回滚归属都有
      文档记录。
- [ ] 不支持的能力已对用户和 MCP 客户端负责人明确说明。

完整的命令和证据清单，请继续阅读
[服务验证](btp-cloud-foundry-deployment.md#10-分层验证服务)和
[交接](btp-cloud-foundry-deployment.md#11-交接与持续运维)。

## 快速找到正确的页面

对于面向客户的共享交接，[可选工作表](btp-setup-worksheet.md)记录输入项和
结果。它不增加部署步骤。

| 问题 | 页面 |
|----------|------|
| 如何构建和部署 MTAR？ | [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md) |
| 哪些 destination 字段和认证模式是有效的？ | [BTP Destination 参考](btp-destination-setup.md) |
| 如何配置 Cloud Connector 和 SAP 证书映射？ | [主体传播](principal-propagation-setup.md) |
| 角色、权限范围和实例上限如何相互作用？ | [授权与角色](authorization.md) |
| 为什么 XSUAA 登录、DCR 或角色分配失败？ | [XSUAA](xsuaa-setup.md) |
| 如何添加多个系统/client 目标？ | [多目标部署](multi-target-setup.md) |
| 如何把每个用户限制到选定的系统和 client？ | [目标访问设置与示例](multi-target-authorization.md) |
| 为什么某个 destination 被排除或被隔离？ | [多目标管理](multi-target-administration.md) |
| 这项变更需要重启、重新暂存还是重新部署？ | [BTP 管理](btp-administration.md#变更与重启矩阵) |
| 如何更新或回滚 ARC-1？ | [更新](updating.md)和 [BTP 管理](btp-administration.md) |
| 如何升级 OAuth 回调并保留现有 URL？ | [XSUAA 升级表](xsuaa-setup.md#升级现有部署) |
| 日志中我该看什么？ | [日志分析](log-analysis.md) |
