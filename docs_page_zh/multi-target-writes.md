# 写入固定 SAP 目标

多目标写入使用现有的固定 URL 和现有的 `SAP_ALLOW_WRITES` 开关。
它们要求 Principal Propagation（PP）、按目标过滤的授权、destination 开启，
以及一份单独的精确写入授权。仅开启全局开关不会授予任何多目标写入权限。

| 连接 | 读取 | 受限对象写入 |
|---|---|---|
| 固定 PP `/<SYSTEM-OR-ALIAS>/<CLIENT>/mcp` | 受访问授权和 SAP 授权约束 | 仅当下面每一道写入闸门都通过时才允许 |
| 聚合 `/multi/mcp` | 每次调用都要显式指定目标 | 从不 |
| Copilot `/authorize` 兼容连接 | 聚合读取 | 从不；写入请另注册一个固定连接 |
| 固定 BasicAuthentication | 共享技术身份 | 从不 |
| 独立的单目标 `/mcp` | 现有单目标规则 | 现有单目标规则；本指南不改变它们 |

请先阅读 [CF 部署操作手册](btp-cloud-foundry-deployment.md)、
[多目标 destination 配置](multi-target-setup.md)和
[目标授权指南](multi-target-authorization.md)。按目标过滤的模式不能与同一应用中的独立单目标 destination 共存。
下面的示例是在已配置好目标过滤的 PP 部署上增加写入；它不是第二份部署配方。

## 配置一个可写目标和一个只读目标

经过验证的[写入叠加配置与 destination 示例](https://github.com/arc-mcp/arc-1/tree/main/examples/btp/multi-pp)
用虚构目标提供了这一配置。在应用的 MTA 扩展 `properties:` 中（或等价地使用 `cf set-env`），设置：

```yaml
SAP_ALLOW_WRITES: "true"
SAP_ALLOWED_PACKAGES: "$TMP,ZTEAM/**"
SAP_ALLOWED_TRANSPORTS: "DEVK9*"
ARC1_MULTI_TARGET_ENDPOINTS: "true"
ARC1_MULTI_TARGET_AUTHORIZATION: "xsuaa-attribute"
ARC1_CACHE: "none"
ARC1_TOOL_MODE: "standard"
ARC1_UI: "off"
```

保留现有的 XSUAA/Destination/Connectivity 绑定和 PP 配置。不要添加
第二个启用写入的参数。插件和共享 cookie 在多目标模式下仍然不可用。
`SAP_ALLOW_TRANSPORT_WRITES` 和 `SAP_ALLOW_GIT_WRITES` 无需启用：transport/Git
**管理**不在本写入面之内。

在开发目标 `DEV/001` 的已启用 **PP destination** 上，添加：

```properties
arc1.allow_writes=true
arc1.allowed_packages=$TMP,ZTEAM_COMPONENT/**
arc1.allowed_transports=DEVK900123
```

保留该 destination 现有的真实 `sap-sysid`、`sap-client`、URL、Cloud Connector 位置和可选的
`arc1.target_alias`。在只读目标 `QAS/001` 上，省略全部三个写入
属性。固定 URL 使用公共目标 ID，包括配置了别名时的别名。

### 包规则

一个包必须**同时**匹配全局列表和 destination 列表。

- `ZTEAM_OTHER` 在本示例中匹配全局子树，但不匹配 destination 列表，因此
  不可写。
- destination 不能允许被全局列表排除的包。
- 对已存在的对象，ARC-1 检查的是真实的 SAP 包，而不是调用方提供的包。
- 如果包子树查找失败，写入将被拒绝。

### 传输请求规则

ARC-1 发往 SAP 的每个 CTS 请求都必须同时位于**两张**传输列表上。在本示例中只有
`DEVK900123` 被允许。

- 这既适用于调用方提供的请求，也适用于 SAP 从对象锁中返回的请求。
- ARC-1 在请求离开之前会在网络层再次检查。只要不在两张列表上的请求都会在 SAP 看到之前
  被拒绝，已取得的锁也会被释放。
- 如果没有 destination 传输列表，每个请求都会被拒绝。只有完全不带请求的
  保存操作仍然可能。
- 不带请求的保存由 SAP 决定，SAP 会拒绝没有请求的可传输对象。
  ARC-1 不会证明某个对象是本地的（例如位于 `$TMP`）。
- 列表中列出并传递的是父请求，而不是任务。ARC-1 不会把任务映射到其父请求：除非任务本身同时在两张列表上，
  否则任务 ID 会被拒绝。在 SAP_BASIS 758 上，带任务 ID 的保存
  会失败并留下一个空对象桩。
- 请在 ADT、SAP GUI 或单独授权的单目标连接中管理请求。

### 列表语法

| Destination 属性 | 可接受的条目 |
|---|---|
| `arc1.allowed_packages` | 精确名称、前缀模式（`ZTEAM*`）、DEVCLASS 子树（`ZTEAM/**`）、显式 `*` |
| `arc1.allowed_transports` | 精确的请求 ID、前缀、显式 `*` |

- 限制：128 个条目，每个条目 128 字符，总计 8192 字符。
- 使用 ASCII、逗号和可选的首尾空格。
- 空条目和格式错误的值会隔离该 destination。
- 只要 destination 请求写入，就必须提供包列表，即使全局
  开关处于关闭状态。

## 分配精确的写入授权

把更新后的 `xs-security.json` 部署到应用的 XSUAA 服务。它增加了
`MCPTargetDeveloper` 模板；它不会自动为用户授予访问权限。在 BTP Cockpit 中，
基于该模板创建一个具体角色，包含：

| 属性 | 示例值 | 含义 |
|---|---|---|
| `arc1_targets` | `DEV/001`、`QAS/001` | 该用户可访问的目标 |
| `arc1_write_targets` | `DEV/001` | 该用户可通过固定 PP 连接写入的精确目标 |

首先在应用上启用并验证 `ARC1_MULTI_TARGET_AUTHORIZATION=xsuaa-attribute`。
`MCPTargetDeveloper` 带有应用级的读/写 scopes；它的属性只在那种强制多目标模式下限制访问。
不要把它分配给期望获得目标隔离的标准或单目标应用，也不要在未逐一检查每个应用的情况下
跨应用复用同一个 XSUAA 服务/角色集合。

把该具体角色加入一个集合，并将该集合分配给目标用户或身份
组。模板提供 `read` 和 `write` scopes。读取 `*` 受现有读取
约定支持；写入 `*`、通配符以及属性值内部的逗号分隔值都会被拒绝。
Admin 不能绕过精确写入授权。含有写入目标属性但只有
读 scope 的 token 同样无法写入。

等价的 BTP CLI 角色创建方式已在资格验证期间确认。先
指向目标子账号，从 `btp list security/app` 获取实际的应用 ID，然后保存：

```json title="target-developer-attributes.json"
[
  { "attributeName": "arc1_targets", "attributeValueOrigin": "static", "attributeValues": ["DEV/001", "QAS/001"] },
  { "attributeName": "arc1_write_targets", "attributeValueOrigin": "static", "attributeValues": ["DEV/001"] }
]
```

```sh
btp create security/role "Develop DEV, read QAS" --of-app "<application-id>" \
  --of-role-template MCPTargetDeveloper --attributes target-developer-attributes.json
btp create security/role-collection "ARC1 DEV developers"
btp add security/role "Develop DEV, read QAS" --to-role-collection "ARC1 DEV developers" \
  --of-app "<application-id>" --of-role-template MCPTargetDeveloper
btp assign security/role-collection "ARC1 DEV developers" --to-user "<user>" \
  --of-idp "<configured-identity-provider-origin>" --create-user-if-missing false
```

请使用来自你子账号的实际信任来源，而不是猜测的邮箱到 SAP 的映射。SAP PP 会把
登录身份映射到 SAP 用户；ARC-1 不会把 JWT 邮箱用作对象的 responsible user。

更改 destination 或服务器策略后，重启每个 ARC-1 应用实例。然后把
`https://<arc1-route>/DEV/001/mcp` 注册为独立的 MCP 连接，请求读/写 scope，重新
登录并刷新工具目录。保留 `/multi/mcp` 用于跨目标读取。只暴露聚合兼容连接的客户端
无法通过该连接写入。

## 写入方能做什么

`SAPWrite`（除 `edit_content` 之外的所有操作）和 `SAPActivate action="activate"`（单个和批量）的行为与
单目标连接上相同：类型、字段和结果文本一致。固定连接只额外增加以下
控制项，每个 handler 都会强制执行一次：

| 控制项 | 效果 |
|---|---|
| 谁可以写入 | 固定 PP 路由、严格 PP、原始写 scope、精确的读取和写入授权、destination 开启 |
| 准入 | SOD1/SOD2 删除需要单目标连接，因为 CTS 请求随删除操作的 XML 请求体一起传输。显式的 `Tool.action` 列表。超出单目标 schema 的字段和 `preaudit=false` 会被拒绝。`edit_content` 以及 `publish_srvb`/`unpublish_srvb` 不予准入 |
| 包上限 | 全局**和** destination 包列表，对照真实的 SAP 包 |
| 请求上限 | 全局**和** destination 传输列表，适用于调用方的请求、发往 SAP 的每个请求以及对象被锁定时的请求 |
| 不做瞬时重试 | POST/PUT/DELETE 在 503、429 或数据库连接丢失后不会被重发；错误会被报告。确定性的拒绝（会话过期、带 SAP CSRF 质询的 403、内容类型）会重试一次；普通的授权 403 不会重发 |
| 激活范围 | 如果 SAP 还会激活你未列出的对象（你列出的某个对象的子资源除外），则什么都不会被激活；把它列进 `objects[]` 即可包含它。`edit_text_symbols` 在保存后只激活它自己的文本池 |

### 与早期 CLAS/INTF 约定的差异

CLAS 和 INTF 遵循与其他所有类型相同的规则；早期的仅限 CLAS/INTF 约定
（ADR-0010）已被取代。相比之下，你不再获得：

- 保存后的回读比对；
- 锁内的重新校验；
- 任务到父请求的解析；
- 激活执行成功的正面证据（SAP 明确给出的「未执行」答复会作为
  警告上报）；
- JSON 形式的 `state`/`phase` 结果；
- 强制的源哈希。`expectedSourceHash` 是可选的，与单目标一致，并且推荐在
  更新时使用。

### 需要了解的行为

- 保存后对象仍处于未激活状态，直至被激活。
- 整体对象激活可能包含同一**对象**中其他用户的未激活部分，与
  单目标一致。其他对象绝不会被拉进来。
- 按调用的 `lintBeforeWrite=false` 与单目标一致地被接受；lint 不是访问控制手段。
- 一次写入在确定性拒绝（401、CSRF 质询、406/415）之后可能被发送多次，
  但在 503、429 或数据库连接丢失之后绝不会重发。
- 哈希用于确立源的新鲜度，而不是目标身份。编辑前请
  核实固定连接。
- SAP 仓库对象通常是跨 client 的：同一物理系统的两个 client 并不是
  相互独立的开发沙箱。

### 不可用的能力

包和 CTS 管理、服务绑定发布、Git 以及插件工具仍然不可用，
即使客户端直接发送该调用也一样。

- ABAP Unit 可以在 SAP 用户下执行新编写的代码；除非确实需要该执行，
  否则请拒绝 `SAPDiagnose.unittest`。
- 使用 `SAP_DENY_ACTIONS` 可以进一步收窄（例如 `SAPWrite.delete`）。
- 除了 ARC-1 策略之外，SAP 授权始终是必需的。

### 资格验证

| 范围 | 状态 |
|---|---|
| SAP_BASIS 758，本地部署，Cloud Connector PP | 已通过实机验证 |
| 服务器列表与 destination 列表不同时的包拒绝 | 已在实机确认 |
| 其他版本、BTP ABAP | 未通过实机验证 |
| SAP 在激活时追加对象 | 从未在实机复现；ARC-1 会拒绝它（仅有单元测试） |

## 诊断、禁用与恢复

`SAPTargets` 对可见的已授权目标多于一个的 reader 以及 admin 开放；
只有一个目标时请使用其固定连接和工具目录。

- 在聚合连接上，它会针对调用方可见的已配置写入目标报告一个受限的 `pinnedWrite` 状态。
- 管理员诊断还会显示已配置/生效的标志、规则数量和策略摘要。
- 不会暴露原始的限制列表或 destination 凭据。

| 症状 | 检查项 |
|---|---|
| 固定 PP 连接上没有写入工具 | 全局开关、destination 开启、按目标过滤的模式、新 token 的原始写 scope、访问授权和精确写入授权 |
| Destination 被隔离 | 严格的属性语法；写入开启要求 PP；标准模式拒绝写入属性；不支持 transport/Git 的启用属性 |
| 包被拒绝 | 两张独立的允许列表以及真实的 SAP 所属包；子树元数据访问 |
| CTS 被拒绝 | 该请求（或任务）本身必须同时在 destination 列表和全局列表上；这包括 SAP 从对象锁返回的请求 |
| 源已变更 | 你传入了 `expectedSourceHash`：请重新读取可编辑的源、审查变更，并使用它的新哈希 |
| 激活被拒绝：SAP 还会激活 … | 还有另一个未激活对象待处理。请审查它，然后把它列进 `objects[]` 或单独激活它 |
| 文本元素已保存但激活未确认 | 程序池：`SAPActivate type="REPT"`；如果 SAP 也提议激活该程序，请把两者都列进 `objects[]`。未激活的程序池会阻止删除其程序 |
| 激活未执行（警告） | SAP 接受了请求但未激活。请用 `SAPRead version="inactive"` 检查该对象 |
| `TARGET_CONFIG_CHANGED` | 审查已变更的 destination 后重启所有实例；绝不要悄悄把旧 ID 重新映射到另一个后端 |
| 部分/未知写入结果 | 检查对象、未激活的源、CTS 记录和锁。不要自动重放；创建操作可能留下了桩，保存也可能已经完成 |

### 禁用写入

设置 `SAP_ALLOW_WRITES: "false"` 并重启所有实例，或关闭该 destination 的写入
开启项。

- destination 指纹变更后，后续查找会立即被拒绝；请重启每个实例
  以采纳新的快照。已获准的工作可能会完成。
- 移除角色并不是立即撤销：旧 token 和 refresh 会话可能仍保留授权。
  在 IAM 变更后要求重新授权，并核实新的生效权限。
- 不要通过删除 MTA 属性来关闭它；请显式设置其 false 值。

### 回滚或升级

- 保留之前的应用构件和配置以备回滚，并在回滚时恢复
  对应的 destination 配置。
- 旧二进制会隔离包含新属性的 destination。
- 升级后，此前被隔离的 destination 可能变为可读（只有当
  所有新闸门都通过时才可写）；升级前请审查它们。

### 审计

审计投递保留现有的异步 BTP Audit Log 约定；请监控投递失败，而不是
假设写入会等待持久化的审计确认。
