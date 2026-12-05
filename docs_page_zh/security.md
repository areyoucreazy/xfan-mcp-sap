# 安全评审

用本页来判断你的组织能否批准 ARC-1。它回答安全评审人员、SAP 负责人和 BTP 管理员通常会问的问题。
每个答案都以你的团队需要决定的事项收尾，本页最后给出一份你可以复制到工单中的决策记录。

请批准一个具体的配置方案：一个版本或提交、它的配置，以及连接到它的 MCP 客户端和模型
提供方。本站点跟随 `main`，因此请阅读你所部署的标签对应的文档。

## 你的数据流向哪里

```mermaid
flowchart TB
    Model[Model provider] <-->|Prompts and tool results| Client[MCP client]
    Client <-->|MCP over HTTPS| ARC[ARC-1, run by you]
    ARC <-->|SAP API calls| SAP[SAP system]
    ARC --> Logs[Logs and optional cache]
    Identity[Identity provider and BTP services] --> ARC
```

这展示的是共享的 HTTP 部署。本地 stdio 是运行在用户机器上的进程，没有
MCP 认证。

## 问题与解答

### SAP 数据会离开我们的环境吗？

会。ARC-1 把工具结果返回给 MCP 客户端，而客户端可以把这些结果发送给它的模型
提供方。结果可能包含源代码、元数据、错误详情，以及在你启用时的表
数据。把 ARC-1 部署在自己的 BTP 账户上并不会改变这一点，而且 ARC-1 无法控制
客户端接下来做什么。[MCP 规范](https://modelcontextprotocol.io/specification/2025-11-25#security-and-trust-safety)
把用户同意权留给客户端应用。

**决定（AI 或平台团队）：** 你批准哪个客户端和模型提供方，以及它们的
留存、训练和区域条款是否适配这些数据。

### 适用谁的 SAP 权限？

使用[主体传播](principal-propagation-setup.md)时，每位用户在 SAP 中都以自己的
SAP 用户身份操作。仅登录 ARC-1 本身并不会做到这一点。使用共享技术用户时，所有人
都获得该用户的权限，SAP 也只看到这一个用户。

**决定（SAP Basis 与安全团队）：** 如果你需要个人身份，就使用主体传播，
并用两个拥有不同 SAP 角色的用户来测试。

### AI 能读取或更改什么？

写入、表预览、自由 SQL、传输变更和 Git 变更默认全部关闭。每项都需要
管理员单独启用，而且 SAP 授权依然适用。仍有三条限制：

- 包白名单限制的是写入，不是读取。
- 只读访问仍会暴露源代码和元数据，而 ATC create load 之类的检查会消耗 SAP 资源。
- SAP 内容可能包含提示注入。这些限制决定的是「允许什么」，而不是「被允许的请求是否就是用户的本意」。

**决定（SAP 负责人）：** 每个用例需要哪些能力。参见
[授权与角色](authorization.md)和[加固指南](security-guide.md)。

### 什么会被记录或存储？

ARC-1 把审计事件写入 stderr、文件或 BTP Audit Log。脱敏会移除敏感
值，但日志中仍会显示用户、工具和错误。默认缓存保留在内存中。如果你
选择 `ARC1_CACHE=sqlite`，源代码会以未加密形式存储在磁盘上。

**决定（运维和数据负责人）：** 谁能读取日志、保留多久，以及你允许哪种
缓存模式。参见[审计日志](security-guide.md#9-审计日志)和
[缓存安全](caching.md#安全)。

### 依赖是如何检查的？

项目使用 Dependabot、`npm audit`、Dependency Review、CodeQL 和 Trivy。它们会报告问题，
但没有一个是合并所必需的。你能验证什么也因产物而异：例如，
已发布的 npm SBOM 并未描述 BTP 构建或可选的 AppRouter。

**决定（构建或 BTP 负责人）：** 批准一个确切的提交或镜像摘要，保留
[该产物的证据](security-guide.md#13-依赖与供应链安全)，并在出现新公告时重新核查。

### 谁负责修复漏洞，我们该批准哪个版本？

维护者接收[私有报告](https://github.com/arc-mcp/arc-1/security/advisories/new)，并发布
[安全公告](https://github.com/arc-mcp/arc-1/security/advisories)和修复。只有
最新的 1.x 次版本线会获得修复。响应目标是
[尽力而为](https://github.com/arc-mcp/arc-1/blob/main/SECURITY.md)，没有支持合同。

批准版本之前请先查看公告。例如，
[GHSA-6935-r3wv-f646](https://github.com/arc-mcp/arc-1/security/advisories/GHSA-6935-r3wv-f646)
（高危）曾允许客户端在 1.7.0 及更早的 XSUAA 部署中未经用户批准就获得访问权限。它
已在 1.8.0 中修复，建议使用 1.9.0 或更高版本。在 BTP 上升级还需要
[XSUAA 回调更新](xsuaa-setup.md#升级现有部署)，且它不会撤销
已签发的令牌。

**决定（部署负责人）：** 谁负责关注公告、谁负责部署更新、谁负责响应
事件。参见[更新](updating.md)和[BTP 管理](btp-administration.md)。

### 存在哪些独立保证？

没有独立审计、ISO 27001 证书、SOC 2 报告或 SAP 认证。项目
发布了它的[威胁模型](https://github.com/arc-mcp/arc-1/blob/main/docs/security-model.md)和
[安全评审记录](https://github.com/arc-mcp/arc-1/blob/main/docs/security-review-2026-06.md)。
两者都由维护者主导并借助 AI 辅助完成。

**决定（安全团队）：** 这是否满足你的审批要求。

## 推荐的首个部署

1. 从开发用 SAP 系统开始，配以已批准的客户端和模型。
2. 部署一个已批准的提交或镜像摘要，并保留其
   [证据](security-guide.md#13-依赖与供应链安全)。
3. 使用按用户身份和最小权限的 SAP 角色。生产环境的主体传播请显式设置
   `SAP_PP_STRICT=true`。参见 [BTP 部署选项](btp-overview.md)。
4. 在某个用例需要之前，保持写入、表预览、自由 SQL、传输写入和 Git 写入关闭。
   扩展和 Web UI 也同样保持关闭。
5. 测试被拒绝的操作确实被拒绝、审计事件能标识真实用户，并且你能
   完成更新和回滚。

## 记录你的决策

把下面的内容复制到你自己的工单中。只有在核查过你的实际部署之后才勾选某一项，
并在版本、权限、客户端或模型提供方发生变化时重新审视这份记录。

```text
ARC-1 security review

Review date and reviewer:
Approved ARC-1 version and source commit or image digest:
BTP environment and SAP system/client:
Approved MCP client and model provider:
Deployment/update owner:
Incident contact:

[ ] Client, model provider and permitted data approved
[ ] SAP identity and permissions tested
[ ] Enabled and disabled capabilities recorded
[ ] Advisories checked for this version
[ ] Dependency, build and staging evidence reviewed
[ ] Log access, retention and cache settings agreed
[ ] Updates, advisory monitoring and incident response assigned

Decision: approved / approved with conditions / open
Conditions or open questions:
Next review date:
```
