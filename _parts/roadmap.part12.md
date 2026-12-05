### FEAT-79 — 感知 DDIC 的依赖上下文

对于 DDIC 查找，abap-adt-api 可以要求精确名称和可用的 ADT URI。这些选项为验证一个裸类型名指的是哪个对象提供了参考。[上游实现](https://github.com/marcellourbani/abap-adt-api/commit/dbcccf2)。

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 代码智能

**尚未解决的缺口。** `SAPContext(deps)` 现在为显式的 OO 和字面量
函数引用预留了有界的查找槽位。在 `maxDeps=5` 时，`SU_USER/BAPI_USER_GET_DETAIL` 在 SAP_BASIS 750 SP02 和 758 SP02 上返回五个类契约。
裸的正文类型仍可能命中类端点，而且
压缩器没有 DDIC 契约。声明在另一个全局类的另一个 include 中的本地类
仍算作显式引用，并导致其查找失败。函数模块签名参数
类型仍在依赖提取之外。[函数体解析器和最初复现用例](https://github.com/arc-mcp/arc-1/pull/911)

**重启方式。** 为有歧义的正文类型验证有界的对象种类解析和有用的 DDIC 契约，
然后在两个版本上为签名类型引用做资格认定。在同一上限下复查所尝试的候选和
契约，包括失败的读取和按用户的源码授权。

<a id="feat-96"></a>
### FEAT-96 — 有界的类概览与大读取策略

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 代码智能

**尚未解决的缺口。** 一个可选的有界类概览和一套可预测的大源码响应策略
或许有助于发现未知成员。在改变既有的全量源码读取之前，先明确完整性、
续接以及可选/默认行为。更广泛的本地/接口/继承签名解析
还需要明确的归属和歧义规则。既有的具名方法、grep、范围和自有 MAIN
签名读取覆盖了聚焦的请求；它们并不能确立一套完整的继承 API。

**证据。** [聚焦读取的实现与实测数据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-29-read-token-quick-wins/README.md)
把返回给模型的上下文与 SAP 传输量区分开来。10 月 31 日的 BTP/HTTP 资格认定和
严格模型轨迹也暴露了在方法正文已足够之后仍会发生的无谓后续读取；
一次仅改措辞的实验并未改善该样本，评审后的五用例运行仍然
未能满足仅实现的调用预算。当成员
已知时，「先取元数据」反而增加一次调用，而单靠缓存并不会缩小返回的源码。

SAP 的 ADT MCP 为单个类或接口 include 提供符号映射。fr0ster 还支持程序事件和例程大纲。以单 include 场景作为对比基线，并同时度量返回文本和后端传输量。[SAP 工具清单](https://community.sap.com/t5/technology-blog-posts-by-sap/abap-development-tools-mcp-server-major-update-available/bc-p/14509150/highlight/true)、[fr0ster 的部分源码读取](https://github.com/fr0ster/mcp-abap-adt/pull/414)。

**重启方式。** 在有代表性的类和
客户端之间比较相同的「已完成未知成员发现」任务，包括重试和发现调用。
在加入默认上限或自动概览之前，先证明有实际价值的改进。保留源码/可编辑哈希、版本以及按用户的缓存
边界和显式的全量读取。

<a id="feat-97"></a>
### FEAT-97 — 完整的 SHLP 定义与生效的追加

- **优先级 / 工作量 / 状态：** P3 / M / 需要调研
- **类别：** 对象覆盖

**尚未解决的缺口。** 原生活动的部分 SHLP 元数据可通过 SAPRead 和 SAPContext 获取。
选择方法/出口表头、集体赋值、参数位置/默认值、非活动内容
以及生效追加的来源仍然不可用。这个有界读取器不需要 SQL 或执行。

**重启方式。** 一个具体的完整定义用例、一个独立的完整定义预言机，
以及覆盖开关/接口语义的正向追加夹具。保留数据/SQL 权限，并
把执行/导出扩展排除在核心之外。BTP 和实测的受限用户/PP 资格认定仍
是各自独立的证据要求。参见[原生证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/abap-types/types/shlp.md) 和
[实现计划](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-10-29-shlp-native-metadata.md)。

## CI 与运维

<a id="feat-42"></a>
### FEAT-42 — 更多的 CI 输出格式

- **优先级 / 工作量 / 状态：** P3 / XS / 触发时再议
- **类别：** CI

**想法。** 为需要该格式的 CI 平台，在 `arc1-cli check` 中增加 JUnit 或 Code Climate 输出。

**为何仍未实现。** 文本、JSON 和 Checkstyle 已经覆盖了当前的工作流。更多序列化器
成本很低，但在没有消费方的情况下会带来维护负担。

**何时重启。** 某个受支持的 CI 集成无法消费现有格式时；只增加它
特定的格式，并配一个黄金文件测试。

<a id="ops-02"></a>
### OPS-02 — 有界的深度健康检查

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 运维

**想法。** 增加一个可选的健康探测，检查已配置的 SAP 目标并报告一个有界的、
不含机密的失败类别。

**为何仍未实现。** `/health` 刻意只证明进程存活。深度检查可能消耗
SAP 容量，在临时维护期间失败，并且需要一套认证策略。

**重启方式。** 定义独立的就绪语义、短超时、速率限制或缓存，
以及绝不暴露 SAP 响应或凭据的输出。

<a id="ops-05"></a>
### OPS-05 — SAP Cloud Logging 与 OpenTelemetry

- **优先级 / 工作量 / 状态：** P2 / L / 触发时再议
- **类别：** 运维

**想法。** 通过兼容 OpenTelemetry 的路径导出结构化日志、追踪和指标，并
记录 SAP Cloud Logging 集成方式。

**为何仍未实现。** ARC-1 有结构化日志和审计接收端，但没有受支持的 OTel 流水线或
Cloud Logging 绑定。运维日志和 BTP Audit Log 接收端用途不同；
加入 Cloud Logging 必须保持审计契约。

**何时重启。** 生产运维人员需要 Cloud Logging，或需要迁移现有的
Application Logging 部署时。在实现之前先明确所需的信号、保留期、服务绑定和
导出器支持。

<a id="ops-06"></a>
### OPS-06 — 单目标 Cloud Connector PP 之外按用户复用 SAP 会话

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 运维

**想法。** 在那些每次工具调用都要重新登录的路由上，跨 MCP HTTP 请求复用按用户的 SAP 会话：多目标 PP 客户端，以及返回
Bearer 令牌（OAuth2UserTokenExchange）、SAMLAssertion 或没有可用 JWT 过期时间的凭据的单目标 PP Destination。

**为何仍未实现。** HTTP 模式为每个请求构建一个 MCP Server。共享的单目标传输层
以及自 [#1085](https://github.com/arc-mcp/arc-1/issues/1085) 起的单目标 Cloud Connector PP
传输层（以精确的按用户凭据和路由为键）会被复用，直到十分钟或 JWT
过期。受影响的部署仍需确认其报告的 400 响应的成因。
多目标客户端和 Bearer/SAMLAssertion PP 路由仍是按请求构建的，
因此每次工具调用都要重新登录并重新获取 CSRF 令牌。在 SAP_BASIS 816 上这类突发流量与
新建的有状态上下文失败相吻合（`400 Session not found`）；参见
[调研](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-09-27-sap-816-session-failures.md)。
SAMLAssertion 请求还会发送 `x-sap-security-session: create`，因此那处的复用需要自己的
证据。

**何时重启。** 多目标或 Bearer/SAMLAssertion PP 部署报告 `400 Session not found`，
或负载下有状态关闭失败，或 SAP 登录量成为运维关注点时。按 SAP 身份和令牌生命周期为
任何缓存设定键，保持用户隔离，保持 ADR-0007 的请求级 Basic
凭据，并保持 ADR-0010 的逐调用漂移检查。复用单目标的边界和吊销
说明，见
[安全模型 R21](https://github.com/arc-mcp/arc-1/blob/main/docs/security-model.md#r21-shared-login-credential-freshness)。

<a id="ops-07"></a>
