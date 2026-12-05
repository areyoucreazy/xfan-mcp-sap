### 5. 重启以发现 Destination

```bash
cf restart <arc1-app-name>
```

非机密的 Destination 变更需要重启，而不是另一次 MTAR 构建或部署。Basic 的
`User`/`Password` 轮换会在下一次请求时加载，详见
[重启与验证行为](#restart-and-verification-behavior)。

### 6. 分配角色并连接

对于**标准访问**（`standard`），请把 `ARC-1 Viewer (<space>)` 分配给一个测试用户。对于选择加入的强制模式，
请改用[目标角色分配顺序](multi-target-authorization.md#minimal-static-role-setup)。
对于下一步中的完整配置检查，
请把 `ARC-1 Admin (<space>)` 分配给一位单独的可信运维人员，并使用独立的 MCP 连接；不要
把 Admin 加到 Viewer 测试用户上，因为 XSUAA 会合并该用户的作用域。把 Viewer
连接到固定 URL 或 `/multi/mcp` 均可。如需快速建立 aggregate 连接，请在工作区中创建
`.vscode/mcp.json`：

```json
{
  "servers": {
    "arc-1-multi": {
      "type": "http",
      "url": "https://<arc1-route>/multi/mcp"
    }
  }
}
```

Admin 角色仅用于可信的配置诊断。固定路由和 aggregate 的示例，以及
如何在两者之间选择的指导，见
[VS Code 和 GitHub Copilot 配置](#vs-code-and-github-copilot-configuration)。

### 7. 验证一次安全读取

1. 确认 `/health` 中包含 `components.multiTarget.status: "ready"`。
2. 在通往 `/multi/mcp` 的独立可信 Admin 连接中，调用 `SAPTargets` 并确认该目标
   处于活动状态，且没有重复或隔离诊断。对于仅支持 PP 的验收，如果没有可用的 Admin 测试身份，
   可以跳过这项运维检查；下面的 Viewer 读取仍是必需的。
   共享 Basic 的验收即使只有一个目标活动也必须做 Admin 检查。
3. 在固定连接上以 `type: "SYSTEM"` 调用 `SAPRead`，或在 aggregate 连接上同时使用
   `type: "SYSTEM"` 和 `target: "A4H/100"`。
4. 对于 PP，请测试一个未映射或未授权的用户，并确认 ARC-1 返回安全的 PP/认证错误，
   而不是另一个用户的 SAP 会话。对于 Basic，请使用 Admin 连接确认
   `SAPTargets` 将该目标标记为 `identity: "shared"`。对于两种模式，都请通过
   [后端身份证据](principal-propagation-setup.md#verify-the-backend-identity)验证预期的 SAP
   用户；`SYSTEM.user` 是根据配置/令牌推导的，不是独立的 SAP 登录证据。当只有一个
   目标处于活动状态时，Viewer 不会收到 `SAPTargets`。

当健康状态就绪、预期目标处于活动状态、读取者看到了预期的
只读工具，且带所选身份的 `SAPRead` 调用成功时，你就完成了。

### 回滚或禁用共享 Basic 目标

如需在不移除 PP 目标的情况下紧急禁用，请覆盖正在运行的 CF 应用并
重启它：

```bash
cf set-env arc1-mcp-server ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH false
cf restart arc1-mcp-server
```

随后 Basic Destination 会被以 `BASIC_AUTH_DISABLED` 隔离；PP Destination 继续工作。
请用 Admin 的 `SAPTargets` 确认结果。这个 CF 覆盖属于临时性的配置漂移：
之后的 MTA 部署可以从部署描述文件恢复该值。

如需持久禁用，请在客户受保护的
`mta-overrides.mtaext` 中设置 `ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH: "false"`，用
`npx mbt validate -e mta-overrides.mtaext` 校验该实际文件，然后按已批准的
[非滚动流程](btp-administration.md#non-rolling-update-for-shared-basic)构建并部署。如需回滚代码，
请先完成禁用和验证，再以同样的非滚动停止/启动策略部署上一个修订版。

<a id="exact-v1-tool-surface"></a>
<a id="v1-safety-boundary"></a>
<a id="aggregate-tool-behavior"></a>
<a id="allowed-tools"></a>

## 多目标 v1 暴露了什么

固定路由和 aggregate 路由都取自同一组最多八个允许与 SAP 通信的
工具。在模式允许的情况下，工具列表会按配置的实例/目标策略和 XSUAA 作用域
进行收窄：

<!-- multi-target-action-contract:start — checked against the runtime schema -->
| 工具 | 允许的动作 / 用途 |
|---|---|
| `SAPRead` | 源码/元数据读取；数据操作需要额外的闸门 |
| `SAPSearch` | 仓库搜索；基于数据库的变体需要 SQL 闸门 |
| `SAPQuery` | `long_text`、`sql`，受所选目标的数据预览/SQL 闸门和调用方作用域约束 |
| `SAPNavigate` | 代码导航 |
| `SAPLint` | `lint`、`lint_and_fix`、`list_rules`（在 ARC-1 中离线执行；不会把修复保存到 SAP） |
| `SAPDiagnose` | `syntax`、`unittest`、`atc`、`atc_variants`、`cds_testcases`、`dumps`、`feed_schema`、`traces`、`trace_requests`、`system_messages`、`gateway_errors`、`object_state`、`quickfix`、`odata_perf`、`cds_sql`、`sql_trace_state`、`sql_trace_directory`、`authorization_trace` |
| `SAPContext` | 依赖上下文 |
| `SAPTransport` | `list`、`get`、`diff`、`check`、`history` |
<!-- multi-target-action-contract:end -->

这是经过评审的最大动作集合，并不等于访问承诺。诊断类数据动作仍
需要数据策略/作用域；SAP 版本支持、授权和 deny-actions 都可能进一步收窄。

在 aggregate 路由上，`SAPTransport.target` 是必需的 SAP 系统/客户端选择器。同名的
单目标传输创建字段被省略，因为 `create` 不属于
多目标能力面。

aggregate 路由为每次与 SAP 通信的调用添加一个必需的顶层 `target`。它绝不保存
默认目标或当前目标。最多 16 个活动目标会以精确的模式枚举出现；从 17 到
256，模式使用目标 ID 的正则形式，模型可以调用 `SAPTargets` 获取有效 ID 和
描述。在强制模式下，这些阈值和能力并集只使用调用方
已授权的活动目标；零授权不会暴露任何与 SAP 通信的工具，而且即使只有一个目标，它仍是一个
显式选择器。

aggregate 模式合并的是已配置的数据/SQL 策略，而不是 SAP 的实时功能可用性。
所选目标的策略会在每次调用时重新检查；不受支持的后端功能或 SAP
授权会在该直接操作上失败。基于枚举的操作在可能的情况下会被裁剪，而
`SAPSearch(source="db"|"both")` 这类选项仍然可见，并在未启用 SQL
策略时于运行时被拒绝。

Viewer 的访问范围比源码文件更广。取决于后端支持，`SAPDiagnose` 可能暴露
语法/对象状态结果、CDS 测试用例或 SQL 元数据、快速修复建议、ST22 转储、
分析器跟踪结果/请求、系统消息、网关错误，以及 SQL 跟踪状态/目录。
这些操作不会变更 SAP，但可能泄露运维或用户信息。当 Viewer 受众不应收到它们时，
请用 `SAP_DENY_ACTIONS` 和 SAP 授权来收窄。

`SAPTargets` 是一个需要认证的、仅 aggregate 可用的 MCP 工具 —— 而非 HTTP 端点：

- 标准访问的读取者只有在活动目标超过一个时才能看到它，并会收到 ID、描述和
  `identity`（`per-user` 或 `shared`）；
- 管理员在零个、一个或多个目标以及注册表失效期间都能看到它，并有额外的
  经过密钥投影的诊断；以及
- 固定路由永远不会暴露它。

[选择加入的目标授权](#optional-target-authorization)只为拥有超过一个已授权活动目标的读取者列出 aggregate `SAPTargets`。
在零授权时，读取者会收到 `tools: []`；在一个时，SAP
工具会明确指出该目标，但没有 `SAPTargets`。管理员在
零/一/多个授权下都保留 `SAPTargets`，除非 deny-actions 移除了它。完整的不分页目录见
[管理](multi-target-administration.md#enforced-catalog-differences)。

不存在公共的 `/targets` 路由。裸 `/mcp` 永远不会被分配给第一个或唯一发现的
Destination；它只在显式配置了单个目标时才存在。

`SAPDiagnose.atc` 和 `SAPDiagnose.unittest` 在现有的 `read` 作用域下可用，但它们
会在 SAP 中执行代码分析/测试工作负载，可能产生临时工作列表/结果。SAP
授权、进程级并发上限和按用户限流仍然适用。若要把它们
排除在客户部署之外，请设置
`SAP_DENY_ACTIONS=SAPDiagnose.atc,SAPDiagnose.unittest`。

ATC 还接受在一个所选目标上最多 20 个条目的 `objects` 批量请求，遵循该次
调用的 SAP 身份和截止时间。最多会有一个额外的工作列表用于核实被省略的对象。
同样的规则也适用于共享 Basic 目标；单个条目不能选择其他目标。

以下功能在多目标路由上在结构上仍然不可用，即使管理员令牌或
并置的单目标 `/mcp` 可以写入：`SAPWrite`、`SAPActivate`、`SAPGit`、`SAPManage`、所有
会变更数据的 `SAPTransport` 动作，以及由 SAP 支持的 `SAPLint` 格式化/设置动作。对
未列出的动作的直接调用同样会被拒绝，而不只是从工具模式中省略。

<a id="target-discovery"></a>

## Destination 配置

### 必需字段与校验

| 属性 | 要求 |
|---|---|
| `Name` | BTP 内部标识符；1–200 个字母、数字、`_`、`.` 或 `-`。它不决定 MCP 路由。 |
| `Type` | 必须为 `HTTP`。 |
| `URL` | Cloud Connector 虚拟 URL。对于 PP，匹配的内部连接必须使用 HTTPS/`X509_RESTRICTED`；Basic 仍需要有效的 OnPremise 映射和已放行的 ADT 路径。该 URL 绝不返回给读取者或模型。 |
| `ProxyType` | 必须为 `OnPremise`。 |
| `Authentication` | `PrincipalPropagation`（推荐，`identity: "per-user"`），或仅在实例选择加入时使用 `BasicAuthentication`（`identity: "shared"`）。 |
| `User` / `Password` | 仅 Basic 必需。Destination 密钥在请求时加载，ARC-1 绝不返回。 |
| `Preemptive` | 仅 Basic；可选。如果出现，必须为 `true`。 |
| `sap-sysid` | 三个大写字母或数字，以字母开头；例如 `A4H`。 |
| `sap-client` | 恰好三位数字；ARC-1 绝不假定客户端为 `100`。 |
| `Description` | 强烈推荐，且规范化后最多 160 个字符。ARC-1 会把控制字符和换行替换为空格，并合并连续的空白。缺失、规范化后为空或过长的取值会发出警告，并回退到目标 ID。 |
| `arc1.enabled` | 必须为 `true`，ARC-1 才会接受该 Destination。 |
| `arc1.target_alias` | 可选的公共系统段，用于不同系统复用同一真实 SID/客户端的架构环境。它必须以大写字母开头，使用 3–32 个大写字母/数字并可含内部 `-`；例如 `A4H-2025`。不要包含 `/001`。 |

没有别名时，公共目标 ID 为 `<sap-sysid>/<sap-client>`，例如 `A4H/100`。
使用 `arc1.target_alias=A4H-2025` 时，则为 `A4H-2025/<sap-client>`。别名只改变
模型可见的目标 ID 和固定 URL：所选的认证和 ADT 仍使用真实的
`sap-sysid`、`sap-client`、URL 和 Destination 名称。一个 Destination 恰好只有一个公共目标 ID；
ARC-1 不会为带别名的 Destination 保留第二条规范路由。

`sap-language` 和 `CloudConnectorLocationId` 是可选的标准属性。
当 `sap-language` 被省略或为空时，会继承实例的 `SAP_LANGUAGE`；一个有效的
两字母取值会覆盖它，而非空的无效取值会使该 Destination 被隔离。

描述是对模型可见的、不可信的标签。请保持客观且简短。不要在其中放入
指令、凭据、密钥、携带令牌的链接或敏感的运维备注。

属性名区分大小写。受支持的布尔值可以包含前后空白且不区分大小写，
但推荐使用小写的 `true`/`false`。目标别名区分大小写
且必须精确匹配；ARC-1 不会裁剪或改写 Destination 的别名取值。
