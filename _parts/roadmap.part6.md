### SEC-25 — OIDC 身份的按用户包列表

- **优先级 / 工作量 / 状态：** P3 / M / 触发时再议
- **类别：** 认证 / 安全

**想法。** 除了从 XSUAA 属性 `arc1_packages` 读取，也从一个经过验证的 OIDC 声明（例如 Entra ID 组或应用角色映射）读取按用户的包列表。

**为何仍未实现。** 第一个版本（[#1307](https://github.com/arc-mcp/arc-1/issues/1307)）仅支持 XSUAA。使用 `ARC1_USER_PACKAGE_AUTHORIZATION=xsuaa-attribute` 时，OIDC 用户不带任何属性，因而无法写入。声明来源需要自己的契约，涵盖声明名称、跨组的并集、大小限制和吊销，并且需要至少来自一个身份提供方的实测证据。

**何时重启。** 通过 OIDC 认证的部署需要按用户收窄包范围时。

<a id="sec-26"></a>
### SEC-26 — 来自 XSUAA 属性的按用户操作限制

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 认证 / 安全

**想法。** 从一个经过验证的 XSUAA 属性按用户收窄 `SAP_DENY_ACTIONS`，这样共享实例上的一个组比另一个组获得更少的工具操作（例如不允许删除或不允许传输操作），而无需第二个实例。

**为何仍未实现。** 从[#1307](https://github.com/arc-mcp/arc-1/issues/1307) 延后，该议题只覆盖包。作用域对此来说太粗，而 XSUAA 会跨角色并集属性值，因此来自一个角色的黑名单会被没有该属性的角色抵消。设计必须决定在这种并集语义下采用允许还是拒绝语义，以及工具列表如何反映结果。

**何时重启。** 某个部署需要在一个实例上按用户组区分操作集合，并且一种白名单设计能在并集语义下成立时。

<a id="sec-27"></a>
### SEC-27 — 在工具描述中显示调用者的包列表

- **优先级 / 工作量 / 状态：** P3 / S / 触发时再议
- **类别：** 认证 / 安全

**想法。** 在按用户包列表生效后，在 `SAPWrite` 描述中显示调用者的有效包而不是服务器列表，这样模型就不会提出被用户授权拒绝的包。

**为何仍未实现。** 从[#1307](https://github.com/arc-mcp/arc-1/issues/1307) 延后。工具描述由服务器配置构建，并被工具定义快照冻结；按用户的描述还会为每个会话消耗 schema 预算。

**何时重启。** 授权被收窄的用户反馈反复出现因描述导致的写入被拒时。

<a id="compat-22"></a>
### COMPAT-22 — Integration Suite 远程 MCP 发现与跨用户验证

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 兼容性

**想法。** 在只读网关路由上完成原生工具发现、双用户授权和目标 VS Code 助手的资格认定。参见[免费试点与可重复测试](https://github.com/arc-mcp/arc-1/blob/main/docs/research/sap-mcp-gateway-retest.md)。

**为何仍未实现。** v0.9.27 的免费试点从一份独立的 schema 目录导入了一个工具。
v1.10.1 的复测从版本特定的快照发布了全部十二个标准工具。VS Code
以同一开发者的读作用域调用了全部十二个。九个成功，其中 Git 是在特性探测之后成功的，ARC-1 因作用域不足拒绝了三个。A4H 工作负载统计确认了类读取上该开发者映射到的 ABAP 用户。两次运行在目录发现时使用 Basic 认证，在运行时使用 JWT bearer 交换。原生受保护发现、同步以及第二个用户的 ABAP 授权判定仍需要实测证据。
参见[来源与验证边界](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-21-sap-api-policy-custom-mcp.md#remote-mcp-gateway-validation-boundary)。

**重启方式。** 在免费试点可用期间，由一名运维人员完成助手、刷新、工具过滤、错误和配额的资格认定。使用一名 SAP 权限不同的开发者做跨用户身份与拒绝验证。当 SAP 记录了受支持的凭据或租户的选择器发生变化时，重复原生发现与同步。测试新功能前对照操作手册核查路线图交付状态和免费版可用性。不要用共享凭据悄悄替换 PP，也不要把传输成功当作 ADT 权限。该网关对自定义 MCP 是可选的。
注册的 Agent 身份仍见 [SEC-19](#sec-19)。

<a id="compat-24"></a>
### COMPAT-24 — 读取已删除对象时统一返回「未找到」

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 兼容性

**想法。** 对每一种 `SAPRead` 类型，都以相同方式报告已删除或缺失的对象，使调用方仅凭读取即可验证一次删除。

**为何仍未实现。** [首次固定写入资格认定](https://github.com/arc-mcp/arc-1/pull/1226)
在 758 上发现删除后的结果各不相同。只读控制在 758/816 上验证了 FUNC 源码和
元数据响应。在 750 上，FUNC 元数据缺少结构化的 FL/110 键。750 的 FUGR
回退已经报告未找到。在 758/816 上，FUGR 结构 422 表示生成的主程序
缺失，而该函数组在 Function Builder 目录中可以有独立条目。
省略函数组的 FUNC 读取和 758 上的 ENHO 依赖仓库搜索，搜索无命中时无法确认存在性。
DDLX/SKTD 区分了观察到的 750 ADT 路由失败与 758/816 上确认的不存在。
其他 404 会报告存在性无法确认。
[原生观察](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-function-builder-read-absence.md)。

**重启方式。** 为 758/816 的 FUGR 422 验证一个独立的同组存在性结果。
为尚未解决的 FUNC 和 ENHO 子类型读取，找到与语言无关的 750 FUNC 缺失信号和授权的原生查找途径。
对 DDLX/SKTD，覆盖更多版本、受限的 SAP 角色以及保留修订历史的对象被删除后的版本化结果。固定写入检查清单
仍然要求用 `SAPSearch` 精确佐证。

## 开发者工作流

<a id="feat-03"></a>
### FEAT-03 — 超出 BAdI 实现的增强编写

- **优先级 / 工作量 / 状态：** P2 / L / 需要调研
- **类别：** ABAP 编写

**想法。** 把受保护的增强编写扩展到 BAdI 实现之外：源代码插件
（`ENHO/XHH`）、增强点以及 BAdI 定义。

**为何仍未实现。** `SAPWrite type="ENHO"` 在本地部署和 BTP 上创建、更新和删除 BAdI 实现
（`ENHO/XHB`），包括带 `useInSAPCloudPlatform` 的已发布 BAdI，以及过滤
值。`SAPRead type="ENHS"` 读取活动的增强点及其定义。钩子、类和增强点的编写尚无经过验证的创建/更新契约。

**证据。** SAP 为 ENHO v2 源代码插件发布了 AFF 表示形式。它提供了
源码和元数据的文件格式。原生 ADT 的创建和更新契约仍需
资格认定。[SAP AFF 变更](https://github.com/SAP/abap-file-formats/commit/4ad378d8)。

**重启方式。** 对钩子：为一个源代码插件抓取真实 ADT 流量，然后遵循 XHB
模式（发现门禁、包门禁、回读；证据：
`docs/research/2026-10-07-enho-xhb-write-contract.md`）。

<a id="feat-85"></a>
### FEAT-85 — 设置包和对象的 ABAP 语言版本

- **优先级 / 工作量 / 状态：** P1 / M / 需要调研
- **类别：** ABAP 编写

**想法。** 让 `SAPManage` 创建/修改带有 ABAP 语言版本的包，并让 `SAPWrite` 在本地部署上设置或
修改对象的版本：在传统包中任何对象都可以切换为 ABAP for Cloud
Development；在 ABAP Cloud 包中每个对象都必须是 ABAP Cloud。

**为何仍未实现。** ARC-1 在本地部署上从不发送语言版本：`buildPackageXml` 省略了
`pak:languageVersion`（ADT 报告它可编辑；"ABAP for Cloud Development" 是 `5`），而对象创建
会继承包的默认值。更新会保留已存储的版本（ENHO 会重新发送它，见
[PR #939](https://github.com/arc-mcp/arc-1/pull/939)）。ENHO 复测时必须在
Eclipse 中切换其云包（`docs/research/2026-10-07-enho-xhb-write-contract.md`）。

**重启方式。** 抓取 Eclipse 在版本变更时保存包和对象属性的过程，确认哪些
对象类型把 `adtcore:abapLanguageVersion` 暴露为可写，并在任何写入之前拒绝在 ABAP
Cloud 包中使用传统版本。

<a id="feat-108"></a>
