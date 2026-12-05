# BTP Cloud Foundry 部署

这是把 ARC-1 部署到 SAP BTP Cloud Foundry 的权威管理员操作手册。它使用
仓库中的 SAP 多目标应用（MTA）描述符，因此 XSUAA、Destination、Connectivity、
绑定、角色集合、健康检查和安全默认值会一并部署。

第一个验收目标刻意设为只读。只有在身份、授权、审计和回滚都已被证明之后，
才可放宽单目标实例。多目标的聚合路由和 Basic 路由始终不可变更；
[受限范围的固定目标 PP 写操作](multi-target-writes.md)需要各自完整的设置。

!!! note "multi-target 的两种含义"

    SAP **多目标应用**是由 `mta.yaml` 构建的 `.mtar` 部署格式。
    ARC-1 **多目标**是一种实验性的运行时模式，用于服务多个 SAP 系统/客户端目标。
    单目标和多目标的 ARC-1 部署都使用 MTA 格式。

## 1. 配置任何东西之前先选定拓扑

| 拓扑 | 公开 MCP URL | SAP 身份 | 能力 | 起点 |
|---|---|---|---|---|
| 单个通用 SAP 目标 | `/mcp` | 推荐使用主体传播；也可以用共享 Basic | 完整 ARC-1 功能集，仍受实例标志和角色约束 | 本页 —— [单目标 PP](#单目标只读-pp-配置文件) 或 [单目标 Basic](#单目标只读共享-basic-配置文件) 配置文件 |
| 多个 SAP 系统/客户端 | `/<SYSTEM>/<CLIENT>/mcp` 和 `/multi/mcp` | 推荐 PP；可选的共享 Basic 例外 | 无变更的 v1：read/search/query/navigate/diagnose/context | 本页，然后 [多系统设置](multi-target-setup.md) |
| 多目标路由旁还有一个 `/mcp` | 以上全部 | 独立配置 | `/mcp` 可写；多目标路由永不写 | 请先阅读[并列部署的风险](multi-target-administration.md#可选的单目标-mcp) |
| BTP ABAP 环境 | `/mcp` | `OAuth2UserTokenExchange` | 单目标 | [BTP ABAP 环境](btp-abap-environment.md) |
| S/4HANA Public Cloud | `/mcp` | SAML/OAuth 用户交换 | 单目标 | [S/4HANA Public Cloud](s4hana-public-cloud.md) |

当你需要不同的变更上限、硬性的目标清单隔离、不同的容量限制、可写的多系统访问，
或需要在 Admin 诊断与可写 `/mcp` 之间做区分时，请使用独立的 ARC-1 应用。
对于客户 beta 或切换上线，使用独立的 CF space 比就地替换现有应用更安全：
出厂的 XSUAA 应用名和角色集合名带有 space 限定。

主体传播是常规的客户路径，因为 SAP 收到的是人的身份。
当可复用的技术型 SAP 身份是可接受的取舍时，也支持单目标共享 Basic；
它必须显式禁用基础 MTA 的 PP 设置。单进程/非滚动的
限制仅适用于包含 Basic Destination 的多目标模式。

## 2. 分配责任方

部署横跨多个相互独立的控制平面。请在变更窗口之前确认交接。
[可选的工作表](btp-setup-worksheet.md)可以帮助记录。

| 任务 | 典型责任方 |
|---|---|
| Entitlement 与子账号/space | BTP 子账号管理员 |
| MTA 构建、部署、路由与绑定 | CF Space Developer |
| Destination 字段与凭据 | Destination Administrator |
| XSUAA 角色集合与用户/组 | User and Role Administrator |
| Cloud Connector 映射与资源 | Cloud Connector 管理员 |
| STRUST、CERTRULE、ICM/SICF、SU01、SAP 角色 | SAP Basis/安全 |
| MCP 客户端与安全读取验收 | ARC-1 服务负责人/用户 |

资源位于不同层级：

```text
BTP global account
└── subaccount
    ├── trust and subaccount destinations
    └── Cloud Foundry org
        └── space
            ├── ARC-1 application
            └── XSUAA, Destination, Connectivity service instances
```

多目标发现使用子账号 Destination。同一子账号中不同的 CF space
并不是 Destination 清单的硬边界。如果该清单本身必须隔离，请使用独立的子账号。

## 3. 准备环境

### 前提条件

- 目标 BTP 子账号中已启用 Cloud Foundry。
- 子账号有 XSUAA（`application`）、Destination（`lite`）和 Connectivity（`lite`）的配额。
- 已具备 Node.js 22.19 或更高版本、npm、CF CLI、CF MultiApps 插件和 MBT。
- 操作员已登录，并指向预期的 org 和 space。
- 对于本地部署的 SAP，Cloud Connector 已连接到该子账号。
- 对于 PP，SAP 与 Cloud Connector 管理员能够完成
  [主体传播操作手册](principal-propagation-setup.md)。
- 有 User and Role Administrator 能够检查并分配生成的集合。

当管理员无法在本地工作站上构建时，SAP Business Application Studio
可以提供 CLI 工具链。请使用受控的 Dev Space，克隆经过评审的修订版，
并遵循下面相同的命令。

### 预检查

在操作员 shell 中执行以下只读检查：

```bash
node --version
npm --version
cf version
cf plugins | grep -E 'multiapps|MultiApps'
mbt --version
cf target
cf services
```

如果 `cf target` 显示的 API 端点、org 或 space 不对，请停止操作。把选定的值记录在
部署工单中。请在 BTP Cockpit 中确认 entitlement，而不是在部署进行到一半时才发现配额缺失。

在向已运行 ARC-1 或共享平台服务的 space 部署之前，先阅读 `cf services` 的输出。
`arc1-destination` 和 `arc1-connectivity` 被声明为
`org.cloudfoundry.managed-service`，托管实例以其资源命名 —— 因此实例命名方式不同的
环境会得到额外的实例，而不是复用已有实例。

由于本指南使用子账号级别的 Destination，子账号中的任何 Destination 实例都可以解析它们，
因此重复实例通常只消耗 Destination/Connectivity 的 `lite` 配额和环境清晰度，
而不影响功能。但在配额已满的子账号上，它确实会让部署直接失败；
如果共享实例带有**实例级别**的 Destination，ARC-1 确实会丢失这些目标
（见[Destination 级别与可见性](btp-destination-setup.md#destination-层级与可见性)）。

扩展描述符无法更改资源的 `type` —— `mbt validate` 会拒绝 `mta.ResourceExt` 中的 `type`。
它只能把托管资源重新指向某个特定的实例名：

```yaml
resources:
  - name: arc1-destination
    parameters:
      service-name: my-shared-destination
```

这样会绑定到指定的实例，但资源仍由 MTA 管理：不存在时部署会创建它，
而 `cf undeploy --delete-services` 会删除它。只有当这个 ARC-1 部署
本就打算拥有该实例时才使用。绑定生命周期属于他人的实例需要在 `mta.yaml` 本身中
使用 `org.cloudfoundry.existing-service`，而出厂描述符不提供这个选项 ——
请把这类环境视为需要经过评审的描述符变更，而不是扩展所能解决的。

## 4. 创建环境扩展

`mta.yaml` 拥有版本化的安全默认值和 BTP 资源拓扑。客户自有的扩展拥有
持久化的环境专属设置。Destination 拥有目标本地的连接和身份数据。

```bash
git clone https://github.com/arc-mcp/arc-1.git
cd arc-1
git checkout <reviewed-tag-or-commit>
npm ci
```

从这份检出中**选一个**下方的配置文件。如果 `mta-overrides.mtaext` 已存在，
请比较并改造它，而不是把别的模板覆盖上去。`cp -n` 命令会保留已有文件；
跳过复制并不意味着所选配置文件已生效。

真正的 `mta-overrides.mtaext` 已被 gitignore。请把评审过的副本保存在客户受保护的
配置流程中。绝不向它添加机密，也绝不编辑生成的 `mtad.yaml`。

### 单目标只读共享 Basic 配置文件

当 XSUAA 应当认证 MCP 调用方、但每个 SAP 请求都可能使用一个
已批准的技术用户时，使用此配置文件：

```bash
cp -n examples/btp/single-basic/profile.mtaext mta-overrides.mtaext
```

在被忽略的 `.arc1/btp/` 目录下准备 `examples/btp/single-basic/basic.destination.json` 的私有副本。
替换其中的虚构值，通过 Destination 责任方受保护的流程提供凭据，
并把扩展中的 `SAP_BTP_DESTINATION` 更新为同一名称。该配置文件显式设置了
`SAP_PP_ENABLED=false` 和 `SAP_PP_STRICT=false`，因为基础 MTA 启用了 PP。

这个初始配置文件仅支持 ADT。它禁用了 gCTS、FLP 和 UI5 Repository 功能探测，
这样 Cloud Connector 映射才能只暴露 `/sap/bc/adt` 及其全部子路径。
新增非 ADT 路径并重新启用其功能时，只能作为一次经过评审的能力变更来进行。

### 单目标只读 PP 配置文件

对于本地部署的 `/mcp`，当前运行时使用一个 Basic Destination 解析启动目标，
并为每个基于 JWT 的用户请求使用一个 PP Destination：

```bash
cp -n examples/btp/single-pp/profile.mtaext mta-overrides.mtaext
```

在被忽略的 `.arc1/btp/` 目录下准备 `examples/btp/single-pp/startup.destination.json` 和
`request.destination.json` 的私有副本。替换其中的虚构值，
并同步更新扩展中的两个 Destination 名称。示例 README 解释了
启动/请求的配对方式。它的最小权限启动用户不是 PP 的兜底方案。

### 多目标仅 PP 配置文件

下方的配置文件保持**标准访问**（`standard`）：每位读取者都可以看到/尝试所有目标；
是否授权该调用仍由 SAP 判断。当所有人都可以看到共享清单时，这是一种合理的设置。
若需要按团队划分不同的目标列表，请考虑可选的
[目标过滤](multi-target-authorization.md#何时使用)。它使用 IAM 分配，而不是
自动的 SAP 账号发现。

```bash
cp -n examples/btp/multi-pp/profile.mtaext mta-overrides.mtaext
```

**如果要启用过滤**，请在复制后的扩展中已有的
`arc1-mcp-server` 模块的 `properties:` 下添加这一个属性；保留它的其他设置：

```yaml
ARC1_MULTI_TARGET_AUTHORIZATION: xsuaa-attribute
```

然后继续本页的第 5–9 步。在应用部署完成、Destination 处于活动状态、
生效机制验证通过之前，请让受限用户保持未分配状态。第 9 步会移交给目标角色
流程；不要在本操作手册执行期间并行启动该流程或另一次部署。

请在 `.arc1/btp/` 下准备 `examples/btp/multi-pp/*.destination.json` 两个文件的私有副本。
把虚构的 QAS 目标替换为你自己的系统/客户端值；如需要，每增加一个目标就加一个文件。
这些是子账号级别的 PP Destination；不需要启动 Destination。
请保持 `SAP_BTP_DESTINATION` 和 `SAP_BTP_PP_DESTINATION` 缺省，包括在已有的应用环境中。

### 准备所选配置文件

三个示例都保持变更/数据/SQL 标志关闭、UI/插件关闭且不做缓存。它们还拒绝
ATC/Unit 工作负载，并禁用非 ADT 的 gCTS、FLP 和 UI5 Repository 探测以便初始验收；
单目标部署可以在验收后启用额外能力。多目标 v1
保持其[受限的工具面](multi-target-setup.md#allowed-tools)，无论功能开关如何都
排除 `SAPGit` 和 `SAPManage`。PP 配置文件保持严格 PP 开启，
而单目标 Basic 显式将其关闭。不要组合这些配置文件，也不要添加 UI 覆盖层。

请在你的私有 Destination 文件中替换名称、虚拟 URL、真实的 SID/客户端和描述。
像 `001` 这样的客户端号请保持加引号。只有当 Connector 责任方提供时
才添加 `CloudConnectorLocationId`。这些 JSON 文件展示的是要在 cockpit 中创建的
Destination 字段；它们不配置任何东西，也不保证某种特定的导入格式。请把 SAP 凭据
留在责任方的安全流程中，而不是放进 PR 或 LLM 提示词。

对于单目标 Basic，请向 Connector 责任方索取一个主体类型为 None 的映射、内部 HTTPS
以及仅限已批准资源路径；然后使用
[Destination 参考](btp-destination-setup.md#共享-basic-mcp)创建/评审该 Destination。
对于 PP，请让 Connector/Basis 责任方完成[主体传播设置](principal-propagation-setup.md)，
并使用 [Destination 参考](btp-destination-setup.md)创建/评审这些 Destination。

**两个单目标配置文件都要求在部署前就绪其配置的 Destination 数据。**
单目标 Basic 在启动时解析它的那一个 Destination。单目标 PP 在启动时解析 Basic 启动
Destination，并需要 PP 请求 Destination 来处理用户调用。多目标 PP 可以空着启动，
但添加 Destination 后所有进程都必须重启。然后继续到下面的第 5 步。

### 带共享 Basic 例外的多目标

请使用这份完整的扩展配置文件替代仅 PP 配置文件，并且只在客户
接受共享 SAP 归属、可复用的 Destination 凭据、SAP 账号锁定风险、
部署停机以及不水平扩缩容之后才使用：

```yaml
_schema-version: "3.1"
ID: arc1-mcp-overrides
extends: arc1-mcp

modules:
  - name: arc1-mcp-server
    parameters:
      instances: 1
    properties:
      ARC1_MULTI_TARGET_ENDPOINTS: "true"
      ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH: "true"
      ARC1_CACHE: none
```

它允许 Basic Destination；它绝不把 PP Destination 转换过来，也不提供兜底方案。每一位
被授权调用 Basic 目标的 XSUAA 用户，在 SAP 中都以该 Destination 的同一个技术用户身份行事。
请使用独立的主体类型 None 的 Cloud Connector 映射、内部 HTTPS 和一个专用的、
最小权限的技术型 SAP 用户。参见
[共享 Basic 控制](multi-target-administration.md#basic-共享身份控制)。

### 可选：BTP 审计日志 sink

ARC-1 始终把审计事件写到 stderr。若还要把受支持的安全/数据类别发送到
SAP BTP Audit Log Service，请先分配 `auditlog` **premium** 配额，并指定证书轮换的责任方。
该服务使用 X.509 客户端认证；普通服务实例和绑定会生成一个
审计日志写入 API 无法使用的客户端密钥。

基础 `mta.yaml` 包含完整的服务实例和绑定配置，但保持该
资源处于未激活状态。请把下面内容加入真实的环境扩展中，必要时并入已有的
`resources:` 块：

```yaml
resources:
  - name: arc1-auditlog
    active: true
```

基础描述符随后会提供必需的两部分：

- 带唯一 `xsappname`、X.509 凭据类型和 `client_credentials` 授权的服务实例配置；以及
- 模块 `requires.parameters.config`，其中含 `xsuaa.credential-type: x509` 和一个两个月的
  证书。

对于经过评审的直接 `cf push` 部署，请使用
[Audit Log Write API for Customers](https://help.sap.com/docs/btp/sap-business-technology-platform/audit-log-write-api-for-customers)
中的 SAP 实例与绑定命令，然后重新 stage `arc1-mcp-server`。

部署在尝试更新审计日志服务时可能报告 `Updating service is currently not supported operation`。
这条警告本身并不能确定
现有实例是否缺少 X.509 配置，部署退出码为 0
也不能证明绑定可用。请检查服务操作并查看
`cf logs arc1-mcp-server --recent`：

- `BTP Audit Log sink enabled` 确认必需字段已就位。请验证
  一个已知事件的投递；如果它到达了，就无需更换。
- `BTP Audit Log sink disabled` 且缺少 X.509 字段，意味着绑定
  不完整。请对照上面必需的两部分检查实例和绑定配置。
  如果实例已支持 X.509，请先修正/重建绑定；仅凭 `cf bind-service` 返回 `OK` 是不够的。

只有当某个实例确实需要其 broker 无法更新的 X.509 配置时，
才应由其责任方规划更换。对于**专用且可丢弃的 ARC-1 实例**，
请先清点应用绑定和服务密钥，安排好投递中断窗口，然后
解绑/删除它并重新部署已激活的 MTA 资源。共享实例则需要
其责任方的迁移方案。更换前后请通过读取者验证保留的记录；这不能替代
保留/归档策略。

不要把 `cf env` 或绑定凭据打印到工单中：它们包含私钥。
启动校验既不能证明认证，也不能证明投递。请遵循
[审计日志投递证据](btp-administration.md#审计日志投递证据)
获取一条已知的 `MCP Tool Call` 记录，并考虑异步摄取的影响。

关于到期与重新绑定，见
[审计日志证书轮换](btp-administration.md#审计日志证书轮换)。

## 5. 校验、构建并检查 MTAR

```bash
npm run btp:validate
npx mbt validate -e mta-overrides.mtaext
npm run btp:build
```

`npm run btp:validate` 检查仓库的基础描述符和受版本控制的示例描述符。显式的
`npx mbt validate -e` 命令检查客户实际使用的受保护覆盖文件。预期结果：
两项检查都通过，MBT 生成
`mta_archives/arc1-mcp_<version>.mtar`。

在客户部署之前，请在受保护的工作区中检查归档。这里有三件事会让简单的
列表查看变得毫无意义：

- **MTAR 是一个包装器。** 每个部署的模块都是一个嵌套的 `<module>/data.zip`，
  应用就在其中。列出 MTAR 只能看到 `META-INF/` 和那些嵌套归档，
  看不到它们的内部内容。UI 变体（`npm run btp:build-ui-ext`）包含多个
  载荷，所以请检查每个成员，不要想当然地认为只有一个。
- **`mta_archives/` 会累积你构建过的每一个版本。** 匹配到多个归档的通配符是
  假绿灯：`unzip -l` 会把第二个路径当作第一个路径内部的*过滤器*，
  并报告 **0 个文件**（退出码 11），而 PowerShell 的 `OpenRead` 会直接失败。请解析出唯一的
  一个归档并回显是哪一个。
- **找不到任何内容的检查必须失败，而不是通过。** 没有归档、没有 `data.zip` 成员，
  或载荷不可读，都必须算作错误；否则损坏的工作区会报告一次干净的发布。
- **任何模块都不需要打包 `.npmrc`。** AppRouter 23.3 不再使用本地解码器
  兼容桥接，因此下方的检查在每个载荷中都禁止 npm 配置。

```bash
inspect_mtar() (
  set -o pipefail
  deny='\.env|\.npmrc|service-key|\.(key|pem|p12|pfx|pse|jks|keystore)$'
  mtar=$(ls -t mta_archives/*.mtar 2>/dev/null | head -1)
  [ -n "$mtar" ] || { echo 'FAIL: no archive in mta_archives/'; return 1; }
  echo "$mtar"
  unzip -l "$mtar" || { echo 'FAIL: unreadable archive'; return 1; }
  members=$(unzip -Z1 "$mtar" | grep '/data\.zip$') ||
    { echo 'FAIL: no <module>/data.zip member'; return 1; }
  tmp=$(mktemp -d) || return 1
  trap 'rm -rf "$tmp"' EXIT
  while IFS= read -r member; do
    unzip -p "$mtar" "$member" > "$tmp/payload.zip" || { echo "FAIL: cannot extract $member"; return 1; }
    entries=$(unzip -Z1 "$tmp/payload.zip") || { echo "FAIL: cannot read $member"; return 1; }
    n=$(printf '%s\n' "$entries" | wc -l) || { echo "FAIL: cannot count $member"; return 1; }
    echo "-- $member: $n entries"
    bad=$(printf '%s\n' "$entries" | grep -Ei "$deny" || true)
    [ -z "$bad" ] || { printf '%s\n' "$bad"; echo "FAIL: denied path in $member"; return 1; }
  done <<< "$members"
  echo 'PASS: every payload inspected, no denied paths or unreviewed npm config'
)
inspect_mtar
```

只有在成功检查完每个载荷后它才返回 0，因此可以安全地无人值守运行。
函数体是一个子 shell，所以 `pipefail` 和清理 trap 不会泄漏到你的会话中。

也请通读完整的列表 —— 该模式覆盖的是当前已知的名称，而这项检查的
意义在于捕获黑名单未曾预料到的文件类型。请从上面的包装器列表中获取成员名：

```bash
MTAR="mta_archives/arc1-mcp_$(node -p "require('./package.json').version").mtar"
inspect_dir=$(mktemp -d)
unzip -p "$MTAR" '<module>/data.zip' > "$inspect_dir/payload.zip" &&
  unzip -l "$inspect_dir/payload.zip" | less
rm -rf "$inspect_dir"
```

在 Windows 上，`Expand-Archive` 需要 `.zip` 扩展名，所以请先复制：

```powershell
$ErrorActionPreference = 'Stop'
$deny = '\.env|\.npmrc|service-key|\.(key|pem|p12|pfx|pse|jks|keystore)$'
$mtar = Get-ChildItem mta_archives\*.mtar | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $mtar) { throw 'FAIL: no archive in mta_archives/' }
$mtar.FullName
$tmp = Join-Path $env:TEMP ([guid]::NewGuid())
try {
  Copy-Item $mtar.FullName "$tmp.zip"
  Expand-Archive "$tmp.zip" "$tmp-outer"
  $members = @(Get-ChildItem "$tmp-outer" -Recurse -Filter data.zip -File)
  if ($members.Count -eq 0) { throw "FAIL: no <module>/data.zip member in $($mtar.Name)" }
  $bad = @()
  foreach ($member in $members) {
    $dest = Join-Path "$tmp-payload" $member.Directory.Name
    Expand-Archive $member.FullName $dest
    $files = @(Get-ChildItem $dest -Recurse -File)
    if ($files.Count -eq 0) { throw "FAIL: empty payload $($member.Directory.Name)" }
    "-- $($member.Directory.Name): $($files.Count) files"
    $bad += $files | Where-Object { $_.Name -match $deny }
  }
  if ($bad) { $bad.FullName; throw 'FAIL: denied path in payload' }
  'PASS: every payload inspected, no denied paths or unreviewed npm config'
} finally {
  Remove-Item "$tmp.zip","$tmp-outer","$tmp-payload" -Recurse -Force -ErrorAction SilentlyContinue
}
```

校验和不能替代检查：它只能证明归档未被改动，不能证明没有机密被打包进去。

应用载荷不得包含 `.env*`、服务密钥导出、客户 `.mtaext` 文件、
私钥、证书、本地 MCP 配置、源码测试、操作员产物或任何
`.npmrc`。MTA
构建有明确的黑名单，CI 也覆盖了关键名称；但归档检查仍然是一道
发布关卡，因为未来某种文件类型可能绕过黑名单。

## 6. 部署 MTA

在经过评审的检出中以 CF Space Developer 身份运行：

```bash
npm run btp:deploy-ext
```

或者构建和部署一起执行：

```bash
npm run btp:build-deploy-ext
```

部署会创建/更新：

- `arc1-mcp-server`，默认一个 512 MB 进程；
- 带 ARC-1 scope、模板和八个带 space 限定的角色集合的 XSUAA（七个功能
  集合加上未分配的 `ARC-1 All Targets` 集合），以及精确的
  后端 `/oauth/callback` 和 `/oauth/logged-out` URL；
- Destination 和 Connectivity 服务实例及绑定；
- 仅当 `arc1-auditlog` 被激活时才创建审计日志 premium 实例和 X.509 绑定；以及
- 对 `/health` 的健康检查。

默认的后端路由无需设置回调。若使用自定义公开 URL 或显式的后端
`routes:`，请在部署前遵循[自定义公开 URL](xsuaa-setup.md#自定义公开-url)。
更新已有安装时，请先查看
[回调升级表](xsuaa-setup.md#升级现有部署)，其中包括对已有可选 UI URL 的保留。

未配置的基础应用和多目标模式可以在没有任何 SAP 目标的情况下启动。两个
单目标配置文件不同：其配置的 Destination 数据必须已经存在，
如第 4 步所检查的那样。

验证平台状态：

```bash
cf app arc1-mcp-server
cf services
cf logs arc1-mcp-server --recent
```

预期结果：一个健康进程，已绑定 `arc1-xsuaa`、`arc1-destination` 和
`arc1-connectivity` 服务，且没有启动校验错误。目标数为零的多目标注册表
属于健康但未配置，还不能交付给用户使用。

## 7. 设置稳定的 OAuth DCR 密钥

在受保护的操作员 shell 中做一次：

```bash
cf set-env arc1-mcp-server ARC1_DCR_SIGNING_SECRET "$(openssl rand -base64 48)"
cf restage arc1-mcp-server
```

专用密钥能让无状态的 MCP 客户端注册在后续 MTA 部署中轮换 XSUAA 绑定密钥时
依然有效。绝不提交该值、绝不把它放进扩展/MTAR、绝不把它贴进
支持材料，也绝不暴露未脱敏的 `cf env` 输出。请把它保存在客户批准的
机密流程中。有意轮换它会吊销每一个已缓存的 DCR 注册。

生命周期和限制见 [BTP 管理](btp-administration.md#dcr-签名密钥)。

## 8. 分配用户之前先验证角色集合

以 User and Role Administrator 身份：

1. 打开 **BTP Cockpit → Security → Role Collections**。
2. 找到该 CF space 的七个功能集合，例如从 `ARC-1 Viewer (dev)` 到
   `ARC-1 Admin (dev)`。第八个是 `ARC-1 All Targets (dev)`。
3. 打开每个集合，确认其 **Roles** 标签页包含预期的当前
   `arc1-mcp-<space>!t...` 应用角色。
4. **单目标或标准多目标访问：** 在初始测试用户首次登录之前为其分配 `ARC-1 Viewer (<space>)`。
   **按目标过滤的多目标访问：** 在此让该受限用户保持未分配并继续第 9 步。
   该步骤会在 Destination 就绪后移交角色设置；在分配受限用户的目标角色集合之前
   请先验证生效机制。

除非明确批准，否则请让 `ARC-1 All Targets (<space>)` 保持未分配：它授予 `read` 和
字面量 `*`，包括未来的目标。它不是一个无害的目录查看角色。

不要在看到 **Roles** 下的角色模板后就停下。较旧或重建的 XSUAA 部署可能
存在缺失或孤立的集合。**Roles** 标签页为空的集合不授予任何权限。修复和 IdP 来源
细节见 [XSUAA 角色管理](xsuaa-setup.md#第-3-步分配角色集合)。

## 9. 配置 SAP 连通性与 Destination

如果第 4 步已经准备好 Destination 和 PP 映射，请在此验证这些设置；
不要重新创建。否则现在完成设置（多目标可以空着目录启动）。

部署责任方现在可以移交以下稳定值：

- BTP 子账号和 CF org/space；
- 来自 `cf app arc1-mcp-server` 的 ARC-1 路由；
- 所选拓扑和客户端号；
- Cloud Connector 虚拟主机/端口约定；
- `/mcp` 的 Destination 名称，或多目标的 Destination 标记约定；以及
- 初始角色集合和验收用户。

对于本地部署的 PP，请完成[主体传播设置](principal-propagation-setup.md)。这是
唯一权威的 Cloud Connector/SAP 证书流程。请暴露 `/sap/bc/adt` 及所需的
子路径，而不是 `/`；保留后端 TLS 校验；并在测试 ARC-1 之前于 CERTRULE 中
证明限定颁发者的证书映射。

然后使用 [BTP Destination 参考](btp-destination-setup.md)创建这些 Destination：

- 单目标共享 Basic：扩展中显式命名的那个 Basic Destination；
- 单目标 PP：扩展中显式命名的启动 Destination 和 PP Destination；
- 多目标：每个 SAP 系统/客户端一个子账号 Destination，通常用 PP，
  并带上 `sap-sid`、`sap-client`、`Description` 和 `arc1.enabled=true`。

在添加多目标 Destination 或做非机密变更后重启：

```bash
cf restart arc1-mcp-server
```

仅对已发现的多目标 Basic Destination，`User`/`Password` 轮换是请求时生效的，
无需重启。单目标 `SAP_BTP_DESTINATION` 在启动时解析，因此凭据变更
需要重启每个应用实例。每个非机密的多目标字段都属于不可变的
启动注册表。

**按目标过滤的部署：** 现在完成
[最小静态角色设置](multi-target-authorization.md#最小化的静态角色配置)，然后返回
下面的第 10 步。应用/描述符和 Destination 都已准备好：不要从头重新部署。
该指南会检查它们、创建未分配的群组、验证生效机制和活动目标，
然后才分配试点用户。标准访问的部署直接继续下文。

## 10. 分层验证服务

### 进程与 OAuth 元数据

```bash
ROUTE="https://<route-from-cf-app>"
curl -fsS "$ROUTE/health" | jq .
curl -fsS "$ROUTE/.well-known/oauth-authorization-server" | jq .
```

`/health` 只证明进程健康。它并不能证明某个 Destination 处于活动状态、
用户可以通过 PP 映射，或 SAP 授权了 ADT。

### 登录并执行一次安全读取

请用恰好一个选定的端点配置客户端：

| 模式 | URL |
|---|---|
| 单目标 | `https://<route>/mcp` |
| 固定目标 | `https://<route>/A4H/100/mcp` |
| 聚合多目标 | `https://<route>/multi/mcp` |

使用只读试点身份（标准访问用普通 Viewer；按目标过滤的访问用精确目标的集合）。
完成 OAuth 后：

1. 确认预期的无变更/只读工具目录；
2. 对聚合模式，当该读取者能看到一个以上活动目标时调用 `SAPTargets`；
   启用过滤时这意味着**已授权的活动目标**，而不是整个注册表。只有一个时，
   在其他工具的 schema 中使用该目标；零授权时工具列表为空。Admin
   连接在零、一或多授权的情况下都可以检查 `SAPTargets`；
3. 调用 `SAPRead`，`type: "SYSTEM"`；
4. 调用 `SAPRead`，`type: "COMPONENTS"`；以及
5. 对一个已知对象调用 `SAPSearch`。

这些调用确立的是安全读取访问权，而非后端登录身份：`SYSTEM.user` 可能来自
配置或令牌声明。请跟随[后端身份验证](principal-propagation-setup.md#验证后端身份)
与 Basis 一起核实，并单独记录结果。对于共享 Basic，请在后端证据中
核实预期的技术用户。对于已发现的多目标 Basic Destination，Admin `SAPTargets` 还会
把身份标记为 `shared`；单目标 `/mcp` 没有 `SAPTargets` 工具。

对于仅多目标的示例，请验证 `/mcp` 不可用，且固定目标路由不暴露
`SAPTargets`。聚合目录是配置清单，不是用户 SAP 访问权限的证明。
对每个 PP 目标，请使用责任人批准的负面身份验证映射失败或 SAP
授权失败不会变成共享用户访问。不要为了制造测试而改动正常用户或授予 Admin。
仅凭仓库元数据无法证明客户端隔离；在获得批准之前，请让任何单独的
客户端数据检查保持未验证状态，而不是为冒烟测试启用数据/SQL。

在多目标上以 Admin 身份调用 `SAPTargets`，检查零/一/多行为、注册表修订号、
被隔离/被禁用的条目、重复/遮蔽警告，以及实例策略收窄。没有
公开的或独立的 `/targets` 端点。

### 验收通过后才增加能力

对于单目标实例，请在经过评审的 `.mtaext` 中放宽应用上限，重新部署，
分配最小权限的 XSUAA 集合，并重新测试负面边界。数据、SQL、写操作、
传输、Git 和包范围都是各自独立的决策。

对于多目标 v1，数据预览和 SQL 需要同时具备应用上限和目标本地的
Destination 开关。[已评审的工具/动作面](multi-target-setup.md#allowed-tools)还
包含离线 lint、只读传输检查、ATC 和 ABAP Unit。ATC/Unit 会执行 SAP
工作负载：请不要把它们放进例行的部署冒烟测试，未获批准时拒绝它们的动作。
对于固定目标 PP 目标上的对象写入和激活，请在这轮只读验收之后
完成单独的[固定目标 PP 写操作设置](multi-target-writes.md)。聚合和 Basic
路由始终不可变更。传输/Git 管理、由 SAP 支撑的格式化/设置动作、插件、
UI 和 hyperfocused 模式均不可用。

启用数据预览或 SQL 时，请先保持出厂的 2 MiB 累计响应额度和两个
进程级数据结果槽位。宽行在 10,000 行请求上限之前就可能触及下面的字节上限。
如果已批准的批量/文件消费方需要更多，请在
扩展中同时设置 `ARC1_MAX_DATAPREVIEW_RESPONSE_BYTES` 和 `ARC1_MAX_CONCURRENT_DATA_RESULTS`，
对峰值 RSS 做基准测试，并通常随着字节额度上升而降低并发。两个
值都是正整数；`0` 在启动时会被拒绝。请使用
[BTP 数据预览内存容量规划表](btp-administration.md#数据预览的内存容量规划)，
把这两个限额和模块的 `parameters.memory` 值作为一次经过评审的部署决策一并调整。

基础 MTA 还设置了 `OPTIMIZE_MEMORY=true`；不要在扩展中用固定的
`node --max-old-space-size=...` 命令替换它的 `exec sh ./bin/start-cf.sh` 启动器。
该启动器会校验 buildpack 提供的 `MEMORY_AVAILABLE`，从持久的 CF 分配推导出
老生代空间（512 MiB 时为 384 MiB，1 GiB 时为 768 MiB），并
`exec` Node，使 CF 的 SIGTERM 到达 ARC-1。`sh` 前缀本身也很重要：
一个在 Windows 上构建的 MTAR 尽管 Git 模式正确，报告中仍丢失了脚本的可执行位。
直接启动该脚本（`./bin/start-cf.sh`）会导致 `Permission denied`，
退出码 126；通过 `sh` 调用则不必依赖归档的可执行位。每次变更内存或限额后，
请验证 `Runtime memory envelope` 和 `Data-result safety envelope`
启动日志。

## 11. 交接与持续运维

在客户用户接入之前，请完成
[面向客户的验收清单](btp-administration.md#面向客户的验收)。请记录：

- 评审过的 Git 修订版和 `.mtaext` 期望状态；
- 确切的路由、org/space、服务、模式、实例数量、目标归属和角色分配；
- DCR 密钥的备份/轮换责任方，但不要在工单中记录其值；
- SAP/Cloud Connector 证据和首次成功的安全读取；
- 并发/限流决策和监控责任方；以及
- 之前的 MTAR 和与模式匹配的回滚流程。

变更/重启决策、升级、角色生命周期、扩缩容、日志、事故和回滚请参阅
[BTP 管理](btp-administration.md)。多目标注册表/状态码和 Basic
锁定行为仍见[多目标管理](multi-target-administration.md)。

## 高级部署替代方案

上面的 MTA 路径是受支持的 BTP 管理员旅程，因为它把应用与 BTP
服务拓扑保持在一起。Docker 和直接 buildpack 部署在需要自定义基础
镜像、企业 CA 证书包，或组织有自有 CF 发布流水线时可能有用，但那时那条
流水线要负责服务创建、绑定、路由、角色集合、健康检查、精确版本
锁定、机密排除以及按模式区分的扩缩容。不要在多目标部署中直接复制通用的
`/mcp` manifest 而不复现每一项启动不变式。

对于容器流水线，请从 [Docker 部署](docker.md)开始。锁定确切的 ARC-1 版本，
而不是 `:latest`，并使用专用的客户 manifest，而不是把仓库 MTA 和一个
manifest 当作两个同时存在的期望状态来源。

## 不使用 Docker 部署（Node.js Buildpack）

出厂的 MTA 已经部署了一个 Node.js buildpack 模块；它并不需要 Docker。如果你指的是
不使用 MTA 的手工 `cf push`，请先构建运行时，并在客户自有的 manifest 中
提供同样的服务/属性：

```bash
npm ci
npm run build
cf push -f <reviewed-customer-manifest.yml>
```

这是一种高级替代方案。请对照 `mta.yaml`、`xs-security.json`、所选的
单/多目标启动契约、MTAR 机密排除和验收清单对它进行校验。直接
push buildpack 不会为你创建 MTA 角色集合（七个功能集合加上
未分配的 All Targets 集合）。

## 部署故障排查

| 现象 | 检查项 |
|---|---|
| MTA 生命周期类型无法更改 | 现有应用是通过另一种生命周期部署的；请使用独立的 beta space 或一份已批准的迁移/回滚计划 |
| 应用没有目标但处于健康状态 | 对无目标的基础版本而言属预期；请配置显式的 `/mcp` Destination 或标记的多目标 Destination |
| 多目标启动退出 | 检查 XSUAA、Destination、Connectivity 绑定以及必需的模式不变式（`ARC1_CACHE=none`、标准工具、UI/插件关闭） |
| 多目标就绪但没有活动目标 | 调用 Admin `SAPTargets`；健康不等于 SAP 就绪 |
| 角色集合缺失/为空 | 执行完整的 MTA 部署，检查角色，必要时移除/重建孤立集合，然后重新分配 |
| 部署后 OAuth 报 `invalid_client` | 恢复预期的 DCR 签名密钥或重新注册客户端；不要每次部署都新造一个密钥 |
| 授权后 OAuth 报 `invalid_scope` | 请先查看[scope/分配决策表](xsuaa-setup.md#insufficient-scope-invalid_scope)。如果可用的失败页面提供了 **Role assigned? Refresh access**，请使用它，然后开始一次新的 MCP 登录；仅重连可能会复用陈旧的授权。 |
| 通过 PP 访问 SAP 报 `401` | 检查生成的用户证书、STRUST、可信代理、ICF 登录、CERTRULE 和 SU01；对于 Basic 启动 + PP，检查 Cloud Connector 的系统证书登录设置 |
| 通过 PP 访问 SAP 报 `502` `not mutually authenticated` | 检查实际使用的 HTTPS 端口是否请求客户端证书（`VCLIENT=1`），以及其活动的 SSL Server PSE 是否信任系统证书的直接颁发者；参见[证书信任（STRUST）](principal-propagation-setup.md#证书信任strust) |
| 崩溃循环 `Permission denied`，退出码 126 | 启动器被直接调用脚本所替代；检查归档中的可执行位，并像基础 `exec sh ./bin/start-cf.sh` 那样通过 `sh` 调用脚本 |
| 非交互式 `cf deploy` 什么都不打印且永不结束 | 用 [cf mta-ops](updating.md#btp-cloud-foundry)检查是否有更早的操作在等待决策；只终止已识别出的那个卡住的本地进程，并在重试前检查服务端操作 |
| PP 登录后 SAP 报 `403` | 检查实际被传播用户的 SAP 授权 |
| Destination 变更看似被忽略 | 重启每个 ARC-1 实例；只有已发现的多目标 Basic 用户名/密码字段是热生效的 |
| 启动时出现 `BTP Audit Log sink disabled` | 所选的 premium 绑定不完整；请用第 4 步中的 X.509 实例和绑定参数重新创建/重新绑定 |
| `cf deploy` 期间出现 `Updating service "arc1-auditlog" failed … Updating service is currently not supported operation` | 这条警告本身不足以作为更换的理由。请检查启动时的绑定校验和已知事件的投递；只有在需要修复配置时才执行第 4 步 |
| Sink 已启用，但审计日志查看器中没有 `MCP Tool Call` 记录 | 请考虑异步摄取，然后查询[检索 API](btp-administration.md#审计日志投递证据)；检查绑定为 `x509` 且其证书未过期 |
| 反复出现 `BTP Audit Log delivery failed` 告警 | 检查证书有效性、令牌/API 可达性和服务健康；重试前先轮换绑定 |

## 官方参考

- [SAP: Deploying Applications](https://help.sap.com/docs/btp/btp-admin-guide/deploying-applications)
- [SAP: Defining MTA Extension Descriptors](https://help.sap.com/docs/btp/sap-business-technology-platform/defining-mta-extension-descriptors)
- [SAP: Destination Service](https://help.sap.com/docs/connectivity/sap-btp-connectivity-cf/destination-service)
- [SAP: Working with Role Collections](https://help.sap.com/docs/btp/sap-business-technology-platform/working-with-role-collections)
- [SAP: Audit Log Write API for Customers](https://help.sap.com/docs/btp/sap-business-technology-platform/audit-log-write-api-for-customers)
- [Cloud Foundry: Start, Restart, and Restage](https://docs.cloudfoundry.org/devguide/deploy-apps/start-restart-restage.html)
