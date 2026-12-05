# BTP 管理

在首次成功读取之后运维 ARC-1 在 SAP BTP Cloud Foundry 上的部署。本页
覆盖单目标与多目标部署共有的控制项。初始安装请从
[BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)开始。关于注册表原因代码
和共享 Basic 例外，请参阅[多目标管理](multi-target-administration.md)。

## 了解你运维的边界

```text
BTP global account
└── subaccount
    ├── trust and subaccount destinations
    └── Cloud Foundry org
        └── space
            ├── ARC-1 application and route
            └── XSUAA, Destination, and Connectivity service instances
```

ARC-1 多目标 v1 读取的是**子账号 Destination**。CF space 并不是目标清单的硬边界。
同一子账号中另一个拥有适当 Destination Service 访问权限的应用，可能解析到相同的子账号 Destination。
当目标清单本身需要强隔离时，请使用专用子账号。

SAP 多目标应用（MTA）打包与 ARC-1 多目标路由互不相关：

- SAP **MTA** 是由 `mta.yaml` 描述的 `.mtar` 部署格式；
- ARC-1 **多目标**是暴露多个 SAP 系统/客户端的可选运行时模式。

## 职责划分

在小规模环境中一个人可以承担多个角色，但每次交接都应保持明确。

| 工作 | 典型责任方 |
|---|---|
| Entitlement 与子账号隔离 | BTP 子账号管理员 |
| MTA 部署、路由、应用环境与绑定 | CF Space Developer |
| Destination 字段与 Basic 凭据 | Destination Administrator |
| XSUAA 角色集合与分配 | User and Role Administrator |
| Cloud Connector 映射、信任与资源白名单 | Cloud Connector 管理员 |
| STRUST、CERTRULE、ICM/SICF、SU01 与 SAP 角色 | SAP Basis/安全 |
| MCP 客户端验收与服务归属 | ARC-1 服务负责人 |

不要通过给所有责任方授予宽泛的 BTP 或 SAP 管理权限来解决缺失的权限问题。
尤其是，任何能够读取或修改 Basic Destination 的人，都是其共享 SAP 用户的凭据管理员。

## 配置归属

对于 OAuth 回调策略升级，请遵循
[XSUAA 升级指引](xsuaa-setup.md#升级现有部署)。它需要完整的 MTA
部署；仅重启应用不会更新 XSUAA 服务策略。

每类值都应只有一个事实来源：

| 位置 | 放在这里 | 不要放在这里 |
|---|---|---|
| `mta.yaml` | 版本化的安全产品默认值、资源、绑定、角色集合 | 客户 Destination 与机密 |
| 客户 `mta-overrides.mtaext` | 持久化的路由、实例数量、命名单目标，以及应用安全上限 | Destination 凭据 |
| BTP 子账号 Destination | URL、SAP 客户端、身份模式、Cloud Connector 路由，以及目标本地多目标数据/SQL 策略 | 全局写入或授权策略 |
| `cf set-env` | 稳定的 `ARC1_DCR_SIGNING_SECRET`；受控的紧急覆盖 | 常规非机密值的首选期望状态 |
| `VCAP_SERVICES` | 平台生成的绑定凭据 | 手工编辑，或复制进支持工单 |
| Cloud Connector 与 SAP | 网络暴露、证书信任/映射、SAP 授权 | ARC-1 OAuth 角色 |

请把客户的 `.mtaext` 放在有访问控制的配置仓库中。ARC-1
仓库默认会忽略它。绝不编辑生成的 `mtad.yaml`；请从经过评审的源描述符和扩展重新生成。

MTA 扩展可以新增或覆盖值，但不能删除基础属性。禁用从 `mta.yaml` 继承的
某项设置时，请使用明确的关闭值，例如 `"false"`。直接用 `cf set-env`
修改适合处理事故，但下一次 MTA 部署会重新应用描述符中声明的所有属性。
事故处理后请对期望状态文件进行校准。

## 变更与重启矩阵

采用能让变更生效且保留期望状态的最小动作。

| 变更 | ARC-1 动作 | 备注 |
|---|---|---|
| 新增/移除多目标 Destination | `cf restart arc1-mcp-server` | 注册表发现是启动时的快照；无需重建 MTAR |
| 变更 Destination URL、客户端、别名、描述、身份模式、`arc1.*` 或位置 ID | 重启每个应用实例 | 在检测到漂移时调用会 fail-closed，直到重启为止 |
| 仅变更已发现的多目标 Basic Destination 的 `User`/`Password` | 无 | 在下一次受保护请求时解析；验证一次安全读取 |
| 变更单目标 `SAP_BTP_DESTINATION` 凭据 | 重启每个应用实例 | 单目标 Destination 在启动时解析；请及时重启，以免重试过期的密码 |
| 变更 SU01 邮箱、CERTRULE/VUSREXTID 或 SAP 角色 | 无 | 用同一个 MCP 会话重试；PP 失败不会被负缓存 |
| 变更 Cloud Connector 映射/资源/信任 | 通常无需 | 保存后重试；只有目标配置同时变更时才重启 ARC-1 |
| 变更 STRUST 或 ICM/profile 设置 | 按需执行 SAP/ICM 动作 | 遵循 SAP Basis 变更流程 |
| 变更角色分配 | 新的 OAuth 登录/令牌 | 重启缓存了工具目录的客户端 |
| 变更 `.mtaext`、服务资源、绑定、应用内存或实例数量 | 构建并部署 MTA | 这是持久化的期望状态变更 |
| 用 `cf set-env` 变更运行时环境变量 | 通常用 `cf restart`；需要重新 staging 时用 `cf restage` | 把非机密值校准回 `.mtaext` |
| 变更代码、Node 依赖或 buildpack 输入 | 重新构建并部署 | 验证实际部署的版本 |
| 轮换 `ARC1_DCR_SIGNING_SECRET` | 重启/restage 并让每个客户端重新认证 | 这是有意为之的全局 DCR 吊销 |

`cf restart` 会复用已 staged 的 droplet。`cf restage` 会 stage 新的 droplet，适用于
buildpack 或 staging 输入发生变化的情况。Destination 的重启行为是 ARC-1 注册表的属性，
而非 Destination Service 的通用限制。

## 角色与用户管理

请把以下 XSUAA 概念区分清楚：

| 概念 | 含义 |
|---|---|
| Scope | 由 ARC-1 校验的能力，例如 `read`、`data` 或 `sql` |
| Role template | 对 scope 进行分组的应用声明 |
| Role | 基于模板创建的 XSUAA 实例专属角色 |
| Role collection | 由管理员分配的子账号集合 |
| Assignment | 授予用户/组、在新令牌中产生 scope 的授权 |

MTA 会创建**八个角色集合**，名称带 CF space 后缀：七个功能集合
（例如 `ARC-1 Viewer (dev)`），加上 `ARC-1 All Targets (dev)`。除非明确批准，请让 All Targets 保持未分配状态；
启用过滤时，它会授予当前和未来的所有目标。每次新建或升级 XSUAA 部署后：

1. 打开 **BTP Cockpit → Security → Role Collections**。
2. 确认所有预期的 `ARC-1 … (<space>)` 集合都存在。
3. 打开每个集合，确认其 **Roles** 标签页中包含当前
   `arc1-mcp-<space>!t...` 应用标识符的角色。
4. 对于单目标或标准多目标访问，请在用户首次 MCP 登录之前分配最小权限集合。对于按目标过滤的访问，请遵循
   [目标角色设置顺序](multi-target-authorization.md#最小化的静态角色配置)：先验证
   生效情况和活动 Destination，再分配受限用户。
5. 让用户重新登录，并在工具目录被缓存时重启/重连 MCP 客户端。

较旧或重建的 XSUAA 实例可能留下同名但角色为空/孤立的集合。
先[与集合的责任方一起检查并校准](xsuaa-setup.md#与所有者一起修复缺失或过期的集合角色)；
仅仅角色为空并不构成删除的理由。只有当责任方确认某个孤立集合
需要替换时，才在删除前记录其角色、用户/组分配和 IdP 映射。
然后执行经过评审的 MTA 部署，检查重建后的角色，恢复已批准的
分配/映射，并验证一次新的用户授权。这不是通用的登录修复手段，也
不需要删除 XSUAA。

修改预定义集合中包含的角色时，优先使用新命名/带版本的
集合：部署它、检查它、分配用户/组、重新认证并测试，然后再移除旧
分配。重命名集合不会把用户分配一并带过去。

完整的 scope 矩阵、OAuth 流程、IdP 来源处理和
客户端配置参见 [XSUAA 设置](xsuaa-setup.md)。

## DCR 签名密钥

ARC-1 的动态客户端注册是无状态的。只要每个进程使用同一签名密钥，
普通的 `cf restart`、`cf push`、`cf restage` 或
水平扩缩容都不会丢失注册信息。

一次性设置专用密钥，这样 XSUAA 绑定密钥轮换就不会让已缓存的 MCP
`client_id` 失效：

```bash
# Run in a protected operator shell. Do not paste the value into tickets or chat.
cf set-env arc1-mcp-server ARC1_DCR_SIGNING_SECRET "$(openssl rand -base64 48)"
cf restage arc1-mcp-server
```

请把它当作部署机密：

- 绝不提交它、绝不把它加进 `.mtaext`、绝不打包进 MTAR；
- 限制能够查看应用环境的 CF 角色；
- 绝不把未脱敏的 `cf env` 输出贴进 issue；
- 在客户批准的机密管理流程中保存一份可恢复的副本；以及
- 只在安全事件中轮换它，因为轮换会让每个无状态 DCR 客户端失效。

有了专用密钥，重新绑定 XSUAA 本身不再吊销 DCR 注册。只有在
意图进行全局 DCR 吊销时才轮换 `ARC1_DCR_SIGNING_SECRET`。ARC-1 目前把它作为
环境变量消费；因此权限足够高的 CF 操作员可以读到它。绑定式/文件式
机密是未来的加固事项，不是文档今天就能提供的属性。

## 审计日志投递证据

端到端验证一个已知事件；启动消息只能确认绑定字段。

1. 准备一个已获批准的 Audit Log Viewer 或 `auditlog-management` 读取者（套餐
   `default`），用于子账号范围的 API 检索。遵循 SAP 的
   [检索设置](https://help.sap.com/docs/btp/sap-business-technology-platform/audit-log-retrieval-api-usage-for-subaccounts-in-cloud-foundry-environment)。
   优先使用 X.509/mTLS 凭据，密钥不要放进工单或源码库，
   并至少每 90 天重建一次读取者绑定/密钥，或在到期前提前重建。
   在凭据策略允许的情况下，客户端密钥密钥是另一种选择。
2. 通过预期的
   ARC-1 端点发起一次成功的 `SAPRead` 调用，`type="SYSTEM"`。记录 UTC 时间、已认证调用方和 CF space GUID
   （`cf space <space-name> --guid`）。执行
   `cf logs arc1-mcp-server --recent` 并记录匹配的工具事件的请求
   ID。`REQ-n` 是进程内的，重启/多实例时会重复；它不是
   全局唯一的查找键。
3. 在 Viewer 中，或使用检索 API 搭配有效的 OAuth 令牌，搜索该次调用前后一个较窄的
   UTC 时间窗口。`SAPRead` 使用 `audit.data-access`，与此
   示例一致（其他工具可能使用不同分类）：

   ```text
   GET <url>/auditlog/v2/auditlogrecords?time_from=2026-09-17T07:00:00&time_to=2026-09-17T07:05:00&category=audit.data-access
   Authorization: Bearer <token>
   ```

   `<url>` 来自读取者凭据。UTC 时间使用 `YYYY-MM-DDTHH:MM:SS` 格式；
   不带时间过滤器时，API 会检索前 30 天。每页最多包含
   500 条记录：把 `Paging: handle=…` 进行 URL 编码后作为下一次请求的 `handle`
   参数。HTTP 204 表示结果为空。遇到 429 时退避重试。如果在你的环境中分类
   过滤返回 501，请去掉它并在本地过滤。当前的限制参见
   SAP 链接的 API 契约。
4. 将 `object.type = "MCP Tool Call"`、工具、用户、`space_id`、请求 ID 和
   UTC 时间窗口一并匹配。存在 `target` 时也一并使用；一个 space 可能服务多个 SAP
   系统。调用记录包含脱敏后的 `args`（500 字符后截断并
   追加 `...`）；完成记录带有结果。请私下保留匹配到的证据。
   如果这些字段无法区分并发请求，
   请在安静的时间窗口用一次新的已知调用重复验证。

投递是异步的：有一次 eu10 检查耗时 11 分钟，这只是一次观测，
不是投递保证。在诊断丢失之前，请重新检查同一个已知事件。
请监控已知流量和证书到期；服务器安静本身并不能作为
故障证据。ARC-1 会发出限流后的 `BTP Audit Log delivery failed` 告警，但不会
为你配置外部告警。读取者不提供写入能力：
ARC-1 的 sink 需要单独的 `auditlog` **premium** 绑定。

## 审计日志证书轮换

可选的 Audit Log 绑定证书不会在运行中的进程内续期。在其
配置的有效期结束之前，请在维护窗口内把 `arc1-auditlog` 与 `arc1-mcp-server` 解绑。
对于 MTA 部署，请用相同的扩展重新部署经过评审的 MTAR 以重建绑定；
对于直接 `cf push`，请重复 SAP 的
[X.509 绑定流程](https://help.sap.com/docs/btp/sap-business-technology-platform/audit-log-write-api-for-customers)
并重新 stage。之后检查启动日志和已知审计事件的投递情况（见
[审计日志投递证据](#审计日志投递证据)）。轮换只重建绑定；
实例保留其 X.509 配置。请在监控或
日历中跟踪到期时间，并在轮换后验证一次已投递的事件。不要在本次操作中轮换
ARC-1 的 XSUAA 绑定或 DCR 签名密钥。

收到 SIGTERM/SIGINT 时，ARC-1 最多允许五秒时间来排空请求并刷新审计 sink，然后
退出。超时会被记录并以状态码 1 退出；SIGKILL 无法刷新待写入的记录。

## 按身份模式划分的部署与扩缩容

| 模式 | 实例数 | 升级策略 |
|---|---:|---|
| 单目标 | 在测试有状态操作和负载之后可为一个或多个 | 发布说明允许时可以使用滚动方式 |
| 多目标，仅 PP | 在负载测试之后可为一个或多个 | 新旧版本兼容时可以使用滚动方式 |
| 多目标且包含任何 Basic Destination | **恰好一个** | **非滚动式停止/部署/启动，期间停机** |
| 多目标 PP + Basic 混合 | **恰好一个** | Basic 限制约束整个进程 |

对于仅 PP 的扩缩容，每个进程都有自己的不可变 Destination 快照、按用户/IP 的限流
桶以及 SAP 信号量。目标变更后请重启并验证每个进程。对 SAP 的最大压力约为：

```text
number of ARC-1 processes × ARC1_MAX_CONCURRENT
```

在对照 Basis 对话工作进程评估容量时，请把访问同一 SAP 系统的其他 ARC-1 部署也
计算在内。会话粘性并不能把进程本地状态变成共享协调。

### 数据预览的内存容量规划

数据预览的内存准入同样是进程本地的。每个进程最多准入
`ARC1_MAX_CONCURRENT_DATA_RESULTS` 次数据结果调用，并为每次完整工具调用赋予累计
`ARC1_MAX_DATAPREVIEW_RESPONSE_BYTES` 的成功响应体额度。按如下公式计算原始准入
包络 `E`（单位 MiB）：

```text
E = (ARC1_MAX_DATAPREVIEW_RESPONSE_BYTES / 1,048,576)
    × ARC1_MAX_CONCURRENT_DATA_RESULTS
```

在默认值下，`E = 2 MiB × 2 = 4 MiB`，每个进程如此。部署 `N` 个实例时，整个集群可准入
`N × E`，但每个实例仍需为自己的 `E` 留出足够内存；水平扩缩容无法
保护单个实例免受超大结果的影响。这个数值不是堆上限。Issue #737 的
[完整解析/结果测试工具](https://github.com/arc-mcp/arc-1/blob/main/docs/research/issues/737-datapreview-response-memory-budget.md#arc-1-memory-amplification)
在修复前测得增量峰值 RSS 约为合并后原始 XML 字节数的 19 倍，而 XML
结构、字符串宽度、传输方式和分配器行为都可能改变这一比值。

对于尚未做过基准测试的新限额组合，请使用以下保守的容量规划
估算：

```text
planning RSS (MiB) = 256 + (32 × E)
```

然后选择**高于**该估算值的下一个可用 CF 内存档位。`32×` 乘数向上取整后
明显高于实测的 `~19×` 放大倍数；256 MiB 预留覆盖服务器基线、
原生/HTTP 缓冲区、缓存、非数据请求、GC 内存移动以及平台波动。这只是一个
初始分配量，不是保证。在没有通过已部署的直连或 BTP/Cloud Connector 路径
进行有代表性的并发峰值 RSS 测试之前，不要用它来论证缩小实例是合理的。

| 每次工具调用的响应额度 | 并发数据结果数 | 原始包络 `E` | 规划估算 | 推荐的起始 CF 内存 |
|---:|---:|---:|---:|---:|
| 2 MiB (`2097152`) | 2 | 4 MiB | 384 MiB | **512M**（出厂默认） |
| 4 MiB (`4194304`) | 1 | 4 MiB | 384 MiB | **512M** |
| 2 MiB | 4 | 8 MiB | 512 MiB | **1G** |
| 4 MiB | 2 | 8 MiB | 512 MiB | **1G** |
| 8 MiB (`8388608`) | 1 | 8 MiB | 512 MiB | **1G** |
| 4 MiB | 4 | 16 MiB | 768 MiB | **1G** |
| 8 MiB | 2 | 16 MiB | 768 MiB | **1G** |
| 16 MiB (`16777216`) | 1 | 16 MiB | 768 MiB | **1G** |
| 8 MiB | 4 | 32 MiB | 1,280 MiB | **2G** |
| 16 MiB | 2 | 32 MiB | 1,280 MiB | **2G** |
| 16 MiB | 4 | 64 MiB | 2,304 MiB | **4G** |

请根据工作负载选择组合，而不是自动同时抬高两者：

- 对于需要更大单次结果的批量/文件消费方，请调高
  `ARC1_MAX_DATAPREVIEW_RESPONSE_BYTES`，并通常先把并发降到 `1`。
- 对于结果较小的更多交互式用户，请保留 2 MiB 额度并调高
  `ARC1_MAX_CONCURRENT_DATA_RESULTS`；`4` 应当是第一个做负载测试的档位。
- 如果结果大小和吞吐量都必须增长，请先按上表调高 CF 内存，部署，然后
  并发运行最大尺寸的请求。请在 CF 上限之下至少保留 20% 的实测 RSS 余量；
  如果测试越过 80%，请再上一个档位。
- `ARC1_MAX_CONCURRENT` 是独立的 SAP HTTP 请求上限。调高它可能带来这张表
  未建模的其他在途响应和请求内存；不要用它替代数据结果
  上限，并且仍应对照 SAP 对话工作进程来评估其取值。

出厂的 MTA 设置了 `OPTIMIZE_MEMORY=true`，并通过一个小型 fail-closed 启动器启动。
启动器校验 buildpack 提供的 `MEMORY_AVAILABLE`，把老生代空间设为它的 75%，然后
`exec` Node，使 CF 的终止信号能直接到达 ARC-1：出厂 512 MiB 分配下为 384 MiB，
1 GiB 下为 768 MiB，2 GiB 下为 1,536 MiB，4 GiB 下为 3,072 MiB。参见官方
[Node buildpack 指引](https://docs.cloudfoundry.org/buildpacks/node/node-tips.html#low-memory) 和
[`bin/release` 策略](https://github.com/cloudfoundry/nodejs-buildpack/blob/master/bin/release)。
因此内存覆盖值会自动保持同步。`Runtime memory envelope` 日志报告的是
V8 堆上限，它包含的不仅是老生代空间；例如，384 MiB 的老生代空间
设置在已验证运行时上表现为约 432 MiB 的 V8 总堆。

请把内存与限额的变更一并写入持久化的客户 `.mtaext`：

```yaml
modules:
  - name: arc1-mcp-server
    parameters:
      memory: 1G
    properties:
      ARC1_MAX_DATAPREVIEW_RESPONSE_BYTES: "4194304"
      ARC1_MAX_CONCURRENT_DATA_RESULTS: "2"
```

请构建并部署 MTA，而不是依赖临时的 `cf scale`；Cloud Foundry 的
[`cf scale -m`](https://docs.cloudfoundry.org/devguide/deploy-apps/cf-scale.html#vertical) 会改变
运行时的每实例内存上限，但下一次 MTA 部署会重新应用描述符。部署后，请确认
`Runtime memory envelope` 启动日志显示了预期的 CF 内存和 V8
堆上限，且 `Data-result safety envelope` 日志显示了预期的原始包络。请按完整配置的数据并发
运行最宽的已批准行形态，检查 `cf app`/平台内存，
并在有持续证据支持之前保持更大档位。

### 大的 MCP 请求体

对于大体积的源码写入，请在 `.mtaext` 的 `properties:` 中设置 `ARC1_MAX_HTTP_REQUEST_BYTES`
（默认 100 KiB，最大 16 MiB），并同步调整代理限制。请遵循
[请求准入规则](configuration-reference.md#http-请求正文)，包括
代理请求体/读取超时。在小型 CF 应用中调高该上限之前，请用并发的大体积写入测量峰值
RSS；准入不是实时的内存上限。
数据预览的响应准入是另一回事。

### 共享 Basic 的非滚动式更新

请使用维护窗口。不要指定滚动策略，也不要使用蓝绿部署：

```bash
# CF Space Developer, from the reviewed source checkout
cf stop arc1-mcp-server
npm run btp:build
npm run btp:deploy-ext
cf scale arc1-mcp-server -i 1
cf start arc1-mcp-server
cf app arc1-mcp-server
```

常规的 MTA 部署可能已经启动了应用；显式的 start 无害。最终的
`cf app` 输出必须显示恰好一个期望/运行中的实例，然后用户才能重新连接。回滚方式是
停止应用，用相同的 `.mtaext` 和 DCR 密钥部署上一个经过评审的 MTAR，并
再次验证恰好只有一个进程。

`mta.yaml` 中的 `enable-parallel-deployments: true` 允许 MTA 部署器调度相互独立的 MTA
操作。它并不授权同时运行两个 ARC-1 应用进程，也不会让 Basic 的滚动
部署变得安全。

## 监控与事故证据

请使用请求 ID 来关联 MCP 响应、ARC-1 审计事件、Connectivity/Cloud Connector 日志
和 SAP 日志。请限制日志访问权限：即使有集中脱敏，日志仍包含身份、
目标 ID、路径、状态、时序和拓扑证据。

有用的只读检查：

```bash
cf app arc1-mcp-server
cf services
cf env arc1-mcp-server        # sensitive: inspect locally, never paste unredacted
cf logs arc1-mcp-server --recent
curl -fsS "https://<route>/health" | jq .
```

`/health` 只确认进程存活。在多目标模式下，HTTP 200 可能与零个
活动目标或被隔离的配置并存。它并不能证明 Destination Service、PP、SAP 登录、
SAP 授权、数据/SQL 策略或工具目录可用。

对于多目标验收，请以 Admin 身份调用 `SAPTargets`，检查排除项和注册表修订号，
然后用只读试点用户通过每种端点风格执行同样的安全读取：标准访问用普通 Viewer，
过滤访问用精确目标的集合。普通 Viewer 在过滤模式下没有任何执行授权；
请单独测试这种拒绝行为。仅凭 `SAPRead SYSTEM` 无法证明请求由哪个 SAP 用户处理。请遵循
[验证后端身份](principal-propagation-setup.md#验证后端身份)：PP 场景期望看到
人类 SAP 用户，共享 Basic 场景期望看到已批准的技术用户，并把实时
请求与 SAP 侧证据关联起来。ARC-1 的审计记录必须标识出人类的 XSUAA 调用方。

## 面向客户的验收

请记录证据，而不只是检查配置界面。

- [ ] 部署模式和 SAP 身份模型已记录在案。
- [ ] 经过评审的 `.mtaext`、已部署的 ARC-1 版本、路由、CF org/space 和回滚 MTAR 均已记录。
- [ ] 构建出的 MTAR 已检查，不含 `.env`、服务密钥、私钥、证书或本地操作员文件。
- [ ] XSUAA、Destination 和 Connectivity 绑定指向预期的子账号和 space。
- [ ] 全部八个 space 专属角色集合都存在且包含当前角色；All Targets 保持
      未分配状态，除非已获批准。
- [ ] Viewer、Data Viewer、Viewer + SQL、Admin 以及无角色行为均与预期的工具面一致。
      在过滤模式下，请将能力测试与明确的目标授权配对，并单独测试
      无授权读取者、被拒绝的目标以及没有执行授权的 Admin。
- [ ] 角色变更后，新的应用登录和目录重载显示预期的访问权限；
      单纯刷新不被视为吊销。请遵循
      [角色变更流程](multi-target-administration.md#角色变更与撤销)。
- [ ] PP 在每个目标中都映射到预期的人类 SAP 用户；错误/未映射的用户以及在 SAP 侧无权限的用户都明确失败，且修复后可以重试。
- [ ] Cloud Connector 只暴露必需的路径，并使用经过验证的后端 HTTPS。
- [ ] 多目标 Admin `SAPTargets` 未显示异常的隔离、重复、遮蔽或策略收窄。
- [ ] 固定目标、聚合目标、未知目标、小写路由、裸 `/mcp` 以及缺失 `/targets` 的行为均与所选拓扑一致。
- [ ] 具名数据预览和 SQL 仅在实例和 Destination 都允许时才可用。
- [ ] 聚合/Basic 路由不暴露写操作；固定目标的 PP 写操作满足[写操作指引](multi-target-writes.md)。传输/Git 管理、由 SAP 支撑的格式化/设置动作、插件、UI 和 hyperfocused 模式均不可用。允许的 lint/传输读取与[已评审的动作面](multi-target-setup.md#allowed-tools)一致。
- [ ] ATC 和 ABAP Unit 工作负载访问是有意保留还是有意拒绝，两者都不作为例行部署冒烟测试运行。
- [ ] 共享 Basic（若启用）使用最小权限的非 `SAP_ALL` 用户，监控锁定/到期，只有一个 CF 进程，并演练过非滚动式更新。
- [ ] 仅 PP 的扩缩容测试包含总进程并发数和一致的注册表修订号。
- [ ] VS Code/GitHub Copilot、Cursor 以及客户要求的任何 MCP 客户端都完成了 OAuth、重连、目录刷新和一次安全调用。
- [ ] 日志/审计、备份、事故、机密轮换、Destination 变更和回滚的责任方已接受交接。

## 故障排查顺序

从外向内逐层排查：

1. **进程与路由：** `cf app`、`/health`、路由、TLS、安全响应头。
2. **MCP OAuth：** 受保护资源元数据、XSUAA 令牌、角色集合、重新登录。
3. **注册表：** Admin `SAPTargets`、Destination 标记/字段、重复、遮蔽、修订号。
4. **Destination/Connectivity：** 绑定、查找、Cloud Connector 位置和资源暴露。
5. **SAP 认证：** 证书已生成、STRUST、可信代理、CERTRULE/SU01 或 Basic 凭据。
6. **SAP 授权：** 被传播用户/技术用户仅拥有必需的 ADT 权限（关于
   启动用户授权，见[启动用户授权](btp-destination-setup.md#启动用户的授权)）。
7. **ARC-1 策略：** 实例上限、Destination 数据/SQL 收窄、用户 scope、拒绝动作。

不要通过放宽上游边界来“修复”下游故障。例如，PP 登录成功后的 SAP `403`
是 SAP 角色问题，而不是在 Cloud Connector 中暴露 `/` 或授予
ARC-1 Admin 的理由。

## 更多参考

- [BTP Cloud Foundry 部署](btp-cloud-foundry-deployment.md)
- [多系统设置](multi-target-setup.md)
- [多目标管理](multi-target-administration.md)
- [主体传播设置](principal-propagation-setup.md)
- [XSUAA 设置](xsuaa-setup.md)
- [BTP Destination 参考](btp-destination-setup.md)
- [授权](authorization.md)
- [速率限制](rate-limiting.md)
- [配置参考](configuration-reference.md)
- [更新 ARC-1](updating.md)
