## 用户 scope

存在七种 scope：

| Scope | 含义 | 隐含 |
| ----- | ------- | ------- |
| `read` | 读取源码、搜索、导航、lint、诊断 | - |
| `write` | 对象/包/激活/FLP 变更 | `read` |
| `data` | 具名表预览、已保存的 SAPscript 文本和 SLG1 消息 | - |
| `sql` | 自由格式 SQL | `data` |
| `transports` | CTS 传输变更 | - |
| `git` | 受控的 abapGit 变更、SAP 侧 Git 出站，以及当前被隔离的 gCTS 变更所用的预留授权边界 | - |
| `admin` | 所有 ARC-1 scope | 其他所有 scope |

只分配 `transports` 或只分配 `git` 对变更操作没有意义，因为传输/Git 写入还需要 `write`。出厂的 `developer` 配置文件和 BTP `MCPDeveloper` 角色都同时包含 `write`、`transports` 和 `git`。

---

## BTP XSUAA 角色模板

BTP 部署请从这里开始。API key 配置文件适用于 API key 调用方；它们可以与 XSUAA/OIDC 共存于同一个 HTTP 端点上。

BTP 用户通过角色集合获得 scope。出厂的 `xs-security.json` 包含以下角色模板：

| 角色模板 | Scope |
| ------------- | ------ |
| `MCPViewer` | `read` |
| `MCPDataViewer` | `data` |
| `MCPSqlUser` | `data`, `sql` |
| `MCPDeveloper` | `read`, `write`, `transports`, `git` |
| `MCPAdmin` | 全部 7 种 |
| `MCPPackageDeveloper` | `read`、`write`，加上 `arc1_packages` 属性 —— 见[按用户包白名单](#per-user-package-allowlist) |

常用角色集合：

| 角色集合 | 实际生效的 scope |
| --------------- | ---------------- |
| `ARC-1 Viewer` | `read` |
| `ARC-1 Data Viewer` | `read`, `data` |
| `ARC-1 Viewer + SQL` | `read`, `data`, `sql` |
| `ARC-1 Developer` | `read`, `write`, `transports`, `git` |
| `ARC-1 Developer + Data` | `read`, `write`, `data`, `transports`, `git` |
| `ARC-1 Developer + SQL` | `read`, `write`, `data`, `sql`, `transports`, `git` |
| `ARC-1 Admin` | 全部 7 种 |

> 已部署的集合名称带 CF space 后缀 —— 例如 `ARC-1 Developer (dev)` —— 因为 `mta.yaml` 从 `${space}` 占位符派生它们，这样同一个 mtar 就能运行在一个子账号的多个 space 中。请分配与你的 space 相匹配的那个。参见 [XSUAA 设置](xsuaa-setup.md)。

想要一个能写代码但不能做传输或使用 Git 的开发人员？创建一个只含 `read` + `write` 的自定义角色模板，然后更新 XSUAA 服务。或者保持出厂角色不变，在服务器范围内关闭 `SAP_ALLOW_TRANSPORT_WRITES` / `SAP_ALLOW_GIT_WRITES`。

若要给某一位 BTP 用户授予 SQL，请为该用户分配一个包含 `MCPSqlUser` 的角色集合（例如 `ARC-1 Viewer + SQL` 用于只读 SQL，或 `ARC-1 Developer + SQL` 用于完整开发人员访问）。**不要**为某一个用户去改服务器环境变量。ARC-1 实例必须已经设置 `SAP_ALLOW_FREE_SQL=true`；不存在 `SAP_ALLOW_SQL` 这个标志。

BTP Cockpit 中的分配步骤参见 [XSUAA 设置](xsuaa-setup.md)。

### 可选的多目标授权

[受限范围的固定目标 PP 写操作](multi-target-writes.md)还额外需要带精确 `arc1_write_targets` 的 `MCPTargetDeveloper`、原始写 scope 以及 Destination/服务器同意。Admin 不是绕过机制。

**可选的目标授权**只在部署责任方选择 `ARC1_MULTI_TARGET_AUTHORIZATION=xsuaa-attribute` 时
才增加一层独立的目标边界。缺省/`standard` 意味着**标准访问** —— 这是一种受支持的选择，
所有读取者都可以看到/尝试已配置的清单，而 SAP 仍会检查他们的访问权限。过滤是可选的，
对于按团队划分不同成员的大型环境尤其有用。它遵循 IAM 授权，而不是自动
发现存在哪些 SAP 账号。[规范的设置与就绪检查](multi-target-authorization.md)
涵盖可用性、启用和验收；在分配受限用户之前请先查阅。

附加的 `MCPTargetReadAccess` 角色模板提供 `read` 以及所需的 `arc1_targets` 值，
**没有任何默认授权**。一个静态群组可以包含多个精确的公开 ID，例如
`A4H/001` 和 `A4H/100`；无需改动 IAS。单独的 `MCPAllTargetReadAccess` 模板
通过未分配的 `ARC-1 All Targets (<space>)` 集合提供 `read` 和字面量 `*`。
这有意包含未来的目标。现有的功能模板/集合保持不变。

```text
eligible operation = global functional scopes × union of granted targets
                   ∩ instance ceiling ∩ selected destination policy ∩ SAP authorization
```

XSUAA 不会保留每个角色中的能力/目标配对。目标 A 上具有的 SQL 能力，
与另一个授予 B 的角色组合后，会让 SQL 在 A 和 B 上都具备资格（只要下游策略允许）。
data 和 Admin 同理。如果某个用户需要在 A 上用 SQL、但在 B 上只能读源码，
请使用具有不同 XSUAA 身份的独立应用；关闭 B 的 Destination SQL
开关会限制所有人，而不只是该用户。

Admin 授予完整的安全目录诊断权限，**但不授予在未授权目标上的执行权限**。请选择精确的
操作人员授权，或有意添加 All Targets。缺失/格式错误的授权绝不会关闭生效机制；
部分通配符和 XSUAA Unrestricted 都不受支持。只有经过验证的受支持 XSUAA 用户令牌
才能进入受管控的路由；机器令牌、API key 或通用 OIDC 令牌都不是替代方案。
目标授权不会创建 SAP 用户、不能证明 PP 访问权限，也不会启用多目标写操作。

### 按用户包白名单

单目标 BTP 部署可以用 XSUAA 属性 `arc1_packages` 按用户收窄写操作。除非部署设置 `ARC1_USER_PACKAGE_AUTHORIZATION=xsuaa-attribute`，否则它处于关闭状态，而这又要求 `SAP_XSUAA_AUTH=true`，并且与 `ARC1_MULTI_TARGET_ENDPOINTS=true` 同时启用会被拒绝。

每个属性值都是 `SAP_ALLOWED_PACKAGES` 语法中的一条规则：精确匹配（`ZMIG`、`$TMP`、`/NS/PKG`）、前缀（`ZFI*`、`/NS/*`）或子树（`ZMIG/**`）。包名遵循 SAP 的包名语法，包括连字符。值会被转为大写；值内部的逗号不是分隔符，而会使该值格式错误。每次变更操作都会把对象的真实包与**两份**列表核对：服务器 `SAP_ALLOWED_PACKAGES` 上限和用户的规则。服务器的 `ZROOT/**` 加上用户的 `ZFI*`，只允许 `ZROOT` 之下且以 `ZFI` 开头的包。用户列表绝不会放宽服务器列表。

```text
write allowed = server ceiling ∩ union of the user's arc1_packages values ∩ SAP authorization
```

| 情况 | 效果 |
|---|---|
| 值有效 | 只在同时匹配两份列表的包中允许变更 |
| 其他值都有效，但其中含字面量 `*` | 不做按用户收窄；服务器列表仍然生效 |
| 属性缺失、格式错误，或任何值无效（`ZA*,ZB*`、`**`、`Z*X`） | 每次变更操作都带着各自的理由被拒绝；读取仍然可用 |
| `admin` scope | 不是绕过手段。请给管理员一个值为 `*` 的角色 |
| API key | 不变；适用 API key 配置文件 |
| OIDC 令牌、客户端凭据令牌 | 没有属性，因此在开关打开期间没有写操作 |

出厂的 `MCPPackageDeveloper` 角色模板提供 `read` 和 `write`，并引用 `arc1_packages` 但没有默认值。请按用户群组基于它创建带静态值的角色，例如 `ZMIG/**`，并把它放入一个角色集合。传输和 Git 能力仍来自现有角色，因为 XSUAA 会在所有已分配角色之间求 scope 的并集。

- **跨角色求并集。** XSUAA 把用户持有的所有角色的值作为一个列表发送。一个同时拥有 `ZMIG/**` 角色和 `*` 角色的用户是不受限制的。要收窄某个用户，就要移除更宽泛的那个角色。
- **吊销不是立即生效的。** 当前访问令牌在过期前仍然有效（出厂描述符中为 1 小时）。移除角色后的一次刷新，如果被移除的角色只贡献了属性值，仍可能带上旧值；出厂的刷新令牌有效期为 30 天，被收窄的用户可以一直保留旧列表，直到重新登录。如果被移除的角色还贡献了 scope，刷新会失败，用户必须重新登录。
- **不被该列表收窄的：** 传输动作（`SAPTransport`）、FLP 变更和扩展工具没有包检查。在授权有效时它们遵循服务器标志和 scope；授权缺失或格式错误时，它们和其他所有变更一样被拒绝。
- 工具描述中列出的仍是服务器的包列表，而不是用户的。
- 启动行 `effective safety: … userPackages=xsuaa-attribute` 确认了模式；仅凭 `cf env` 只能看到请求了什么。
- 已通过主体传播在 SAP_BASIS 816 上（BTP Cloud Foundry、Cloud Connector）以及在 SAP_BASIS 758 上用基本认证测试过。由身份提供方提供的值未经测试。

---

## API key 配置文件（非 BTP）

对于由 key 认证的 HTTP 调用方，请使用 API key 配置文件。它们可以与 XSUAA/OIDC 共存；显式的严格 PP 会拒绝非 JWT 的工具调用：

```bash
ARC1_API_KEYS="viewer-key:viewer,dev-key:developer,admin-key:admin"
```

每个配置文件授予 scope，对开发人员配置文件还会额外施加一道安全上限。最终结果仍要与服务器上限求交集。

配置文件是内置于 ARC-1 的固定名称。`ARC1_API_KEYS` 只是选择下表中的某一个配置文件；它**不**允许你给某个 key 附加自定义 scope 或自定义包白名单。

| 配置文件 | Scope | 配置文件附加的安全限制 |
| ------- | ------ | -------------------- |
| `viewer` | `read` | 不写操作、不数据预览、不 SQL、不传输、不 Git |
| `viewer-data` | `read`, `data` | 不写操作、不 SQL、不传输、不 Git |
| `viewer-sql` | `read`, `data`, `sql` | 不写操作、不传输、不 Git |
| `developer` | `read`, `write`, `transports`, `git` | 写操作限定在 `$TMP`，不数据预览、不 SQL |
| `developer-data` | `read`, `write`, `data`, `transports`, `git` | 写操作限定在 `$TMP`，不 SQL |
| `developer-sql` | `read`, `write`, `data`, `sql`, `transports`, `git` | 写操作限定在 `$TMP` |
| `admin` | 全部 7 种 scope | 无文件配置包的限制；服务器上限仍然生效 |

关键影响：

- 一个 `developer` key 只能写入 `$TMP`，即使服务器允许 `Z*`。
- 由于 API key 配置文件是固定的，因此不存在 `developer-z` 配置文件，也不存在 `key:developer:Z*` 语法。
- 要给某个 API key 授予可传输包的写权限，请在一台 `SAP_ALLOWED_PACKAGES` 受限的服务器上使用权限范围很窄的 `admin` key，或者改用 OIDC/XSUAA 实现真正的按用户角色。
- 配置文件无法覆盖服务器。如果 `SAP_ALLOW_WRITES=false`，那么每个 API key 实际上都是只读的。

示例：一个共享沙箱，配一个 viewer key 和一个 `$TMP` developer key：

```bash
SAP_TRANSPORT=http-streamable
SAP_ALLOW_WRITES=true
SAP_ALLOW_TRANSPORT_WRITES=true
SAP_ALLOW_GIT_WRITES=false
SAP_ALLOWED_PACKAGES='$TMP,Z*'
ARC1_API_KEYS='viewer-key:viewer,dev-key:developer'
```

在该示例中，`dev-key:developer` 只能写入 `$TMP`。服务器还允许 `Z*`，但配置文件把该 key 收窄到了 `$TMP`。

---

## 高级拒绝动作

`SAP_DENY_ACTIONS` 是细粒度的拒绝列表。它在 scope 和标志检查之后生效，而且始终优先。

用它实现诸如"开发人员可以写，但不能删除"这类规则。

| 形式 | 含义 | 示例 |
| ---- | ------- | ------- |
| `Tool` | 拒绝该工具的每个动作 | `SAPGit` |
| `Tool.action` | 恰好拒绝该动作 | `SAPWrite.delete` |
| `Tool.glob*` | 工具内部的通配 | `SAPManage.flp_*` |
| `Custom_<name>` | 按精确名称拒绝整个插件工具 | `Custom_LaunchReport` |

插件拒绝规则匹配 `^Custom_[A-Za-z0-9_-]+$` 且区分大小写。在配置的
插件加载之后，ARC-1 会检查每个被拒绝的工具名称是否已注册，若工具缺失则拒绝启动。请使用不带
动作后缀或通配符的精确名称。跨工具的通配符（如 `*.delete`）同样会被拒绝。

```bash
# Inline CSV
SAP_DENY_ACTIONS='SAPWrite.delete,SAPManage.flp_*'

# Or a JSON file path
SAP_DENY_ACTIONS='./deny-actions.json'  # ["SAPWrite.delete", "SAPManage.flp_*"]
```

在 Windows 上，带盘符的绝对路径两种分隔符都可以接受（`C:\arc1\deny-actions.json`
或 `C:/arc1/deny-actions.json`）。对于相对路径，请用 `./deny-actions.json`，不要用裸文件名。

如果某个拒绝项引用了未知的工具/动作、语法无效，或指向不可读的文件，ARC-1 会快速失败。
这是有意为之：拼错的安全配置不应悄悄启动。

当某项拒绝必须同时覆盖标准调用和 hyperfocused 调用时，请使用意图层级的拒绝规则
（例如 `SAPRead.INCL`）。像 `SAP.read` 这样的规则只适用于 hyperfocused 包装器；
直接的意图调用会针对该意图工具的规则进行校验。

拒绝 `SAPRead.INCL` 也会拒绝 PROG、INCL 和 FUGR 读取时的 include 展开，包括
FUGR 的 `grep`（它隐含展开）；普通的 FUGR 元数据读取仍然允许。

---
