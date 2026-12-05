## 用户访问失败与重试

ARC-1 会报告已证实的失败阶段，而不会暴露原始的 SAP 响应：

| 错误 | 含义与应对 |
|---|---|
| 通用的目标不可用/被拒绝 | 强制模式有意不区分未知 ID 和未授权 ID。请使用受信任的 Admin 会话和请求 ID 来诊断；绝不要通过探测其他 ID 作为变通手段。 |
| `TARGET_GRANT_MISSING` / `TARGET_GRANT_MALFORMED` / `TARGET_GRANT_LIMIT_EXCEEDED` | 安全的 Admin/审计决策：检查正确应用的角色来源/取值、缺失与 Unrestricted 属性的区别、精确的 ID 格式以及 256 个唯一授权的上限。IAM 修复后重新登录；不会回退到标准模式。 |
| `TARGET_NOT_GRANTED` | 仅供运维审计：用户的有效授权集合中不包含所请求的目标。调用方仍会收到通用的不可用/被拒绝响应；该代码并不能证明目标存在。请将这一 ARC-1 决策与下游的 PP/SAP 失败区分开。 |
| `BASIC_CREDENTIALS_MISSING` | 权威的请求时 Find 结果中没有可用的 `User`/`Password`。请修复 Destination 并重试，无需重启。 |
| `BASIC_CREDENTIALS_INVALID` | Basic 用户名中包含 `:` 或前后空白。请更正 Destination 并重试，无需重启。 |
| `DESTINATION_AUTH_SETUP_FAILED` | Destination Find 或 Basic 请求客户端准备在进入 ADT 之前安全地失败了。请检查请求 ID 和 Destination/Connectivity 的健康状态；仅在属于瞬时故障或完成修复后重试。 |
| `PP_SETUP_FAILED` | Destination/Connectivity 查找或令牌交换在 ADT 分发之前失败。请修复 PP/Cloud Connector 并立即重试。 |
| `CLOUD_CONNECTOR_ACCESS_DENIED` | BTP Connectivity 在 SAP 处理 ADT 请求之前返回了明确的暴露拒绝。PP 目标必须匹配经过评审的 HTTPS/X.509 PP 映射。Basic 目标需要一个单独评审的主体类型为 None（`NONE_RESTRICTED`）的 OnPremise 映射，并且不使用 PP 身份证书。请放行所需的 ADT 路径，然后重试。 |
| `SAP_AUTHENTICATION_FAILED` | PP：SAP 返回了登录/401 行为，必须修复映射/登录。Basic：SAP 拒绝了共享凭据的生成值。ARC-1 不会在 15 分钟内重试该生成值，但未更改的错误凭据在超时后或进程重启后可以再尝试一次。请及时更新 Destination 凭据，不要把该阻塞当作永久性的。 |
| `SAP_AUTHORIZATION_DENIED` | SAP 返回了结构化的授权拒绝。PP：请修复所传播用户的角色并重试；如果 SAP 在写操作上以 5xx 形式返回该错误，`retryable` 为 `false`，必须在任何重放之前回读该对象。Basic 金丝雀：请修复技术用户的最小权限 ADT 角色，然后重启、等待 15 分钟解除临时阻塞，或轮换凭据。 |
| `SAP_SERVICE_INACTIVE` | 目标 ICF/ADT 服务处于非活动状态或以该形式不可达，而不仅仅是用户角色问题。 |
| `SAP_REQUEST_FAILED` | 解析之后的网络错误或 SAP 5xx 阻止了请求，但并未证明存在认证失败。请检查 `retryable`：读操作在检查 Cloud Connector/SAP 健康状态后可以重试一次。失败的写操作（任何非 read/data/sql 动作）为 `retryable: false`，因为 ARC-1 无法确认 SAP 是否已应用它：请先回读该对象，包括其非活动版本，再进行任何重试。结构化的 SAP 拒绝（创建时对象已存在、对象被锁定、不支持该操作、类测试 include 未初始化）同样为 `retryable: false`，只给出通用消息，不含 SAP 文本。 |
| `SAP_TARGET_BUSY` | Basic 目标的有界串行队列已满或等待超时。请在活动请求完成后重试；如果持续出现，请拆分/负载隔离该目标。 |
| `SAP_TARGET_TEMPORARILY_UNAVAILABLE` | Basic 金丝雀遇到了网络问题、超时、429、SAP 5xx 或无法识别的非登录 2xx 响应。该凭据生成值并未被污染；请检查 SAP/中间设备的健康状态，然后重试。 |
| `TARGET_POLICY_DENIED` | 数据/SQL 未在每个 ARC-1 策略层上启用。 |
| `TARGET_CONFIG_CHANGED` | 某个非机密的 Destination 字段不再与启动快照匹配。请评审并重启。仅轮换 Basic 的 `User`/`Password` 不会导致该错误。 |

对于读取者工具列表为空的情况，请在 `initialize` 或 `tools/list`（包括 Copilot 别名）期间
检查带有 `tool: "aggregate-mcp"` 的 `target_resolution_failed` 审计事件。
安全的 `errorCode` 可以区分缺失、格式错误和超限授权，而不会记录原始
属性取值。一个命名了非活动/未知目标的相关有效授权并不属于格式错误。
一个无效值会拒绝**整个**授权集合，即使其中同时存在 `*`；末尾的不间断
空格属于无效，不会被静默去除。请在 IAM 中重新输入精确的 ASCII ID，并遵循
[角色变更流程](#role-changes-and-revocation)后再重试。Admin 目录摘要
描述的是调用方 Admin 的授权，而不是其他用户的令牌。

PP 设置成功并不证明 SAP 登录成功。PP/按用户访问失败有意不做
缓存：在 Basis 修复映射或授权之后，用户可以在同一对话中说"现在再试一次"。
Basic 失败的处理有意不同：被拒绝的凭据生成值会保持
阻塞 15 分钟，包括一组数量有限的最近更换过的生成值。已更改的
凭据可以立即继续；进程重启也会清除该阻塞。未更改的错误
凭据在超时后可以再尝试一次，因此 SAP 账户锁定监控仍然是
必要的。更改 XSUAA 角色需要新的 OAuth 令牌/登录。

HTTP 中间件在工具分发之前强制执行 XSUAA。审计事件会区分下游目标
解析、生效的身份模式、适用时的 PP 交换、Basic 凭据生成
状态、Cloud Connector 暴露拒绝、SAP 认证、SAP 授权以及执行。原始的
认证正文和密钥会被抑制。对于 Basic
目标，SAP 只看到技术用户，因此人类归属需要依赖 ARC-1 的请求/审计记录。SAP 本身是否记录每次
登录尝试取决于 SAP 的安全配置。

<a id="9-size-the-shared-instance"></a>

## 共享容量与限流

每个 CF 应用实例上，所有目标以及可选的单目标路由共享同一个 `ARC1_MAX_CONCURRENT` 信号量。
默认值 10 意味着整个进程最多十个并发 SAP 请求 —— 而不是每个目标十个。
仅凭 Destination 数量并不足以证明需要更高的取值；预期活跃用户数和 SAP
对话工作进程容量才是。请注意，繁忙的目标可能临时占用全部槽位。

对于仅支持 PP 的部署，每个额外的 CF 进程都会创建另一个信号量，因此水平
扩缩容会成倍放大某个目标上可能承受的负载。启用了 Basic 的多目标 v1 必须保持在一个
CF 进程上，因为它的凭据生成保护是进程本地的。请按最受约束的 SAP 目标来规划
集群规模，并计入其他部署中所有能访问到它的 ARC-1 进程。如果差异很大的 SAP 容量需要不同的上限，
请把这些目标拆分到独立的 ARC-1 部署中。

权威公式和共享 beta 的限流起点见
[多目标共享 beta（BTP CF）](rate-limiting.md#multi-target-shared-beta-btp-cf)。不要根据
用户数或 Destination 数量推导 `ARC1_MAX_CONCURRENT`。`ARC1_RATE_LIMIT` 默认为关闭；
多目标在它为零时会记录警告，因此请从文档给出的正向按用户限流开始，
并根据审计和延迟证据进行调优。

在多目标模式下，ATC 和 ABAP Unit 对现有的 `read` 角色可用，这是为了与单目标授权保持兼容。
它们在 ARC-1 的仓库边界上不可变更，但会执行
SAP 工作负载（ABAP Unit 目前涵盖所有风险级别以及短、中、长三种时长）。
在向客户发布之前，请与 Basis 一起评审这一点。请使用正向限流和按 SAP 规模设定的并发
上限，或通过
`SAP_DENY_ACTIONS=SAPDiagnose.atc,SAPDiagnose.unittest` 禁用其中之一或两者。在共享的 Basic 目标上，
该工作负载和 SAP 侧的归属属于 Destination 的技术用户，尽管 ARC-1 会审计人类
调用者。

在共享的 Basic 目标上，一个传输差异页面可能会占用串行化的目标通道约
20 秒；多个排队的页面可能超过 30 秒的获取超时。请使用
`ARC1_RATE_LIMIT` 控制频率，或使用 `SAP_DENY_ACTIONS=SAPTransport.diff` 禁用它。

<a id="10-operational-checklist"></a>

## 运维检查清单

- [ ] 该功能已显式启用。Aggregate/Basic 路由保持不可变更；任何固定 PP 写入都满足[写入检查清单](multi-target-writes.md)。
- [ ] XSUAA、Destination 和 Connectivity 绑定均健康。
- [ ] 每个目标都有明确意图的身份：严格的 Principal Propagation，或显式启用且模式之间无回退的 Basic。
- [ ] PP Destination 匹配 HTTPS/`X509_RESTRICTED` 映射和 CERTRULE 设置；Basic Destination 匹配单独的主体类型为 None 的映射，使用内部 HTTPS 和支持 Basic 的 ADT ICF 登录过程。所有所需的 ADT 路径均已放行。
- [ ] Basic 使用最小权限的技术用户（不是 `SAP_ALL`）、经过评审的强凭据、密码过期/账户锁定监控、经审计的 Destination 管理，以及恰好一个非滚动的 CF 实例。
- [ ] 每个目标都有有效的真实 SID、客户端、客观的描述、`arc1.enabled=true`，并且在其 SID/客户端被复用时拥有唯一有效的路由别名。
- [ ] 数据/SQL 仅在实例层和目标层都确有需要的地方获得批准并启用。
- [ ] 没有任何目标包含未知的或与写入相关的 `arc1.*` 键。
- [ ] 每个进程上的生效授权模式都与部署决策一致。强制模式下不存在破坏该边界的独立单目标连接或共享身份应用。
- [ ] 已启用候选者数量（标准访问）或 ARC 相关候选者总数（强制模式）不超过 256；强制模式的完整目录可放入 512 KiB。
- [ ] 如果选择启用，精确/互斥用户、显式全目标、缺失/格式错误授权、无执行权限的 Admin、刷新和客户端目录等检查均已通过；IAM 已评审全局能力 × 目标的并集。
- [ ] Admin 的 `SAPTargets` 中没有重复、遮蔽、隔离或意外的策略收窄。
- [ ] 仅支持 PP 的扩缩容部署在每个实例上报告相同的注册表修订号；启用了 Basic 的部署恰好有一个实例。
- [ ] 已测试查看者、未映射用户、SAP 未授权、PP 故障、Destination 变更，以及（如果启用）Basic 凭据轮换/锁定保护等场景。
- [ ] 日志、审计接收点、工单和截图中不含 Destination 密钥或原始 SAP 正文。
- [ ] 速率和并发上限已与 Basis 评审。
- [ ] 如果无法接受错误目标读取，外观相似的生产/非生产系统已被隔离。
- [ ] Admin 作用域被限制在受信任的运维会话中，尤其是在可写的 `/mcp` 旁边时。

<a id="deferred-features"></a>

## v1 中推迟的功能

- 更广泛的多目标写入动作/类型、传输管理和 Git 变更；
- 完整的单目标写入对等能力；
- 超出受限精确对象写入授权范围的能力配对；
- 持久化的按用户目标可用性；
- 通过 API 密钥或直接 Entra/IAS OIDC 访问多目标路由；
- SaaS 订户/提供商和跨子账号发现；
- S/4HANA Public Cloud/SAML 断言目标；
- 每个目标第二个技术/设计时 Destination；
- 缓存模式、插件、可选 UI 和 hyperfocused 模式；
- 由 SAP 支持的 lint 格式/设置、传输拓扑（`layers`/`targets`）以及所有传输
  变更；
- 浏览器 HTML 目录或 cookie/会话登录；
- 按目标的并发预留；以及
- 不重启即可刷新 Destination。

仓库维护者可以在
`docs/plans/destination-discovered-multi-target-v1.md` 和
`docs/adr/0006-experimental-read-only-multi-target.md` 中找到架构、测试矩阵和灰度发布契约。Basic 共享身份例外由
`docs/adr/0007-shared-basic-identity-for-read-only-multi-target.md` 定义。
