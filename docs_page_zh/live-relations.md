# 实时关系（实验性）

向 SAP 索取一个小而实时的仓库关系网络，无需收集源码，
也无需运维图数据库。在可用的情况下，ARC-1 会自动提供 `SAPNavigate(action="relations")`；
它不增加任何顶层工具、数据库、采集器或配置开关。

你可以用它来查找使用某个类/接口的对象、探索其依赖关系，或在决定查看哪些代码之前
沿原生关系走几步。若需精确的源码位置，使用 `SAPNavigate(action="references")`；
若需 CDS/RAP 影响评估，使用 `SAPContext(action="impact")`。

## 前置条件

- 一个已经可正常工作的**单目标** ARC-1 部署，且 `ARC1_TOOL_MODE=standard`。
- SAP 必须在 ADT 发现中提供 `/sap/bc/adt/objectrelations/network`，并带上
  `application/vnd.sap.adt.objectrelations.request.v1+xml`。
- 调用方需要 ARC-1 的 `read` scope，以及 SAP 侧对对象元数据和 Relation
  Explorer 的授权。`S_ADT_RES` 允许所需的 URI 前缀；它没有 `ACTVT` 字段。
  单凭 HTTP POST 并不代表具备创建/修改权限。不需要任何新的 ARC-1 角色、SQL
  权限或写权限。见
  [SAP 授权指引](btp-destination-setup.md#启动用户的授权)。
- Cloud Connector 必须允许对所请求类型的发现、objectrelations 和元数据路径。
  `TABL`、`FUNC` 和 VIT 类型还需要只读的
  `/sap/bc/adt/repository/informationsystem/search` 资源，以便精确解析身份。
  使用常规的最小权限资源白名单；不要只为这个功能就放开所有 SAP 路径。

单目标主体传播继续使用调用方选定的 SAP 身份。共享 Basic
认证保持其现有的共享身份。这两种模式在失败时都不会回退到对方。
多目标和 hyperfocused 模式不提供这个实验性动作。

## 本地和 Docker 配置

保留你现有的 SAP 连接和认证配置。使用包含此功能的 ARC-1 构建，升级后刷新 MCP 客户端的工具列表。
不需要再开放一个端口，也不需要再部署一个容器/数据库。常规的 `ARC1_CACHE` 设置
保持独立。若尚未安装 ARC-1，见[部署](deployment.md)。

在能力发现尚未知时该动作依然可见，因此只列出一次工具的客户端也能使用它。已知
不支持的端点/MIME 会将其隐藏。tools/list 从不等待 SAP；调用时总是在访问对象之前检查
确切的能力，并在必要时执行有界的发现。在单目标实例上，`SAPManage(action="probe")`
即使通过按用户的客户端也能刷新安全的能力/发现事实；该用户的授权失败不会共享出去。多目标实例需要重启才能刷新已知能力。
成功的共享客户端回退发现只解析一次，并保存在现有的内存中、按 destination 隔离的能力缓存里。
后续调用复用这些提示，但仍会以调用方身份实时读取根元数据和关系。按用户的回退发现保持请求局部：
它绝不会改变其他用户的能力提示或工具界面。在共享发现仍未知时，
按用户的调用会重复执行有界的发现。失败或不支持的回退发现不会被保留。
该缓存独立于 `ARC1_CACHE`；它既不存储对象结果，也不存储授权授予。

## SAP BTP Cloud Foundry 配置

从 [BTP 任务地图](btp-overview.md)中你那份可正常工作的单目标部署开始。该功能**不需要任何额外的 BTP 服务、HANA/PostgreSQL
实例、服务密钥、AI Core 订阅或独立路由**。

1. 用常规的 [BTP 管理流程](btp-administration.md)升级现有的 ARC-1 应用。保留其 destination 和认证设置。
2. 不需要任何与关系相关的应用属性或服务绑定。
3. 重新连接客户端，并对一个已知对象执行 depth-1 查询。若动作被隐藏或不支持，请先检查
   ADT 发现、Cloud Connector 资源和用户的 SAP 授权，再考虑变更角色。

要禁用该动作，把 `SAPNavigate.relations` 追加到现有的 `SAP_DENY_ACTIONS` 列表中，
然后重新部署/重启。这会隐藏该动作、拒绝调用，并阻止自动扩展发现去调用原生 Relation
Explorer provider。基础的 SAPRead 结果和独立授权的类钩子仍然可用。Hyperfocused 的 `SAP.navigate`
是对应的原生 provider 拒绝方式。保留其他拒绝项。
对于早期预览版本的升级，请移除 `ARC1_LIVE_RELATIONS` / `--live-relations`：该开关已
不再存在。旧环境值 `false` 不构成拒绝；请改用 `SAP_DENY_ACTIONS`。
不要为此功能改变你现有的 XSUAA/PP/共享身份拓扑。

该功能本身不会引入额外的 BTP 服务费用。它仍会消耗现有
应用的内存/CPU 和 SAP 请求；它并不保证某个特定部署是免费的。
请在你当前的试用配额内使用，不要为此预留存储。

## 调用与提示

### 选择你需要的证据

用 `relations` 获取一张有界的依赖关系图或包的邻域，然后阅读
选定源码以解释重要关联。不要默认把每个依赖的契约也一并抓取。
只有下面列出的合格类型会被展开；其他返回的节点保持为边界。

### 合格的对象类型

这些类型既可以作为根，也可以作为更深的节点。全部使用实时活跃元数据加原生 ENV/WUL
关系，而不是源码解析。相关证据采集自 SAP_BASIS 758；它并不承诺在本版本或其他版本上完整。
图支持不会新增对应的 SAPRead 操作，也不会改变它们现有的权限。

| 类型 | 有用的问题 | 重要限制 |
|---|---|---|
| `CLAS`、`INTF` | 依赖关系和相邻的使用方 | 不是方法调用图 |
| `DDLS`、`DCLS` | CDS/访问控制依赖 | 生成的 `STOB` 实体仍是边界；不猜测 DDLS 别名 |
| `TABL` | 表/结构依赖和使用情况 | 精确有界搜索会解析出真实子类型；不读取表数据行 |
| `TTYP`、`DTEL`、`DOMA` | 行类型 → 结构 → 数据元素 → 域 的关联 | 内置类型不是仓库节点 |
| `PROG`、`INCL` | 程序/include 依赖 | 大型程序即使在 depth 1 也可能超出字节上限 |
| `FUNC`、`FUGR` | 函数/功能组依赖和使用方 | FUNC 需要一次有界的父级查询；不执行函数 |
| `VIEW` | 经典 DDIC 视图/表关系 | 精确有界搜索在取 VIT 元数据前先证明身份；CDS 用 `DDLS` |
| `ENHO` | BAdI 实现类/增强点关联 | 只针对实时验证过的 `ENHO/XHB`，而非每种增强子类型 |
| `ENHS` | 增强点接口关联 | 仅 `ENHS/XSB`；冲突的原生分面会失败而不是被合并 |
| `MSAG` | 使用某个消息类的对象 | 不是按消息号的使用情况检索 |
| `BDEF`、`SRVD` | 观察到的传入实现/绑定关联 | 在 758 上出边可能遗漏源码中可见的依赖；RAP 技术栈请用 SAPRead |
| `TRAN`、`SHLP` | 事务/程序和搜索帮助依赖 | 精确检索独立验证 VIT 身份；不执行事务也不访问数据 |
| `ENQU`、`TYPE` | 锁对象表和类型组依赖 | 仅元数据；不获取任何锁 |
| `SKTD` | 从文档对象到被文档化对象的关联 | 不读取文档，也不建立其业务规则 |
| `EVTB`、`DSFD` | 事件绑定和标量函数定义关系 | 不是事件流量或已执行的函数调用；不合格的相关类型仍是边界 |

`DEVC`、`SRVB`、`DDLX`、`AUTH`、`DTDC`、`UIAD` 及其他不合格的根不被接受。请改用包列表、
源码/元数据读取、已有的引用查询或 CDS/RAP 影响工具。仅凭原生 HTTP 200 或空图，
不足以作为宣称支持新类型的证据。

`SOBJ` 同样被排除：ARC-1 现有的 SAPRead 类型指 **BOR 对象**，而 SAP 原生的
`SOBJ/MO` 指 **维护对象**。两种写法都不能作为关系根；原生维护对象可能作为未展开的邻居出现。
不要在工具之间混用该类型。

若只想拿到仅针对类的使用方列表（含极小样本），优先使用
`SAPNavigate(action="references", type="INTF", name="<interface>", objectType="CLAS/OC", maxResults=5)`。
这里 `type` 标识根对象；`objectType` 过滤结果。当所有使用方类型都重要时
（例如排查未使用的代码），请省略 `objectType`。
对于已知的对象对或具体行为，
有针对性的 `SAPRead(grep=...)` 或 `SAPRead(method=...)` 可能一次调用就能回答问题。
Where-used 结果行并不等于唯一使用方或运行时调用次数。无论小样本还是
源码推导出的 `SAPContext` 契约，都不能证明系统的完整覆盖或安全删除。

### 认证与重定向

有界分析刻意拒绝 HTTP 重定向（包括 CSRF 设置），这样重定向就不会
逃逸出尝试预算。它不执行交互式 SAML 浏览器登录。请使用你现有的已认证 SAP 会话、
OAuth/主体传播的 destination，或直连 ADT 端点。
如果你的本地管理员明确允许 Basic 认证，`SAP_DISABLE_SAML=true`
可以对这类请求屏蔽 SAML 重定向。不要在 BTP ABAP/S/4 公有云上设置它，
也不要关闭 TLS 校验，或更换 SAP 身份来绕过失败。通用的 HTTP 重定向跟随
并不能证明 SSO 登录已完成。

### 示例

请把示例对象换成你 SAP 系统上真实存在的对象：

```json
{"action":"relations","type":"CLAS","name":"ZCL_ORDER","direction":"incoming","depth":1,"maxResults":50}
```

```json
{"action":"relations","type":"INTF","name":"ZIF_ORDER","direction":"outgoing","depth":3,"maxResults":50,"expandPackages":["ZORDER"]}
```

实用提示：

- “查找使用 ZCL_ORDER 的对象。把观察到的关系与未知的覆盖范围分开。”
- “探索 ZIF_ORDER 的依赖网络，只展开包 ZORDER。我接下来应该查看哪些对象？”
- “从这个类出发，最多沿原生关系走三步。报告任何截断，然后用源码或 where-used 验证关键关联。”

对于会混淆上下文工具或参数名的客户端，请明确说明：“用
SAPNavigate，action=relations，type=TTYP，name=/BOBF/T_FRW_CHANGE，direction=outgoing，
depth=2，maxResults=20。总结返回的元数据及其限制。”`type` 是根
类型；`objectType` 是 `references` 的过滤条件，不是 relations 的替代参数。
模型给出的答案仍需人工复核：工具的正确性并不保证工具选择、
解释或对“仅限元数据”这一要求的遵守。

输入需要一个合格的 `type` 和 `name`；不接受 `uri`、`source`、非活动版本和任意的端点
路径。`direction` 默认为 `outgoing`；`incoming` 查找根对象的使用方。
`expandPackages` 最多接受八个精确的包名，不支持通配符。它限制的是根对象之外的展开，
**而不是可见性或授权**：相邻包仍会作为边界节点出现。

## 如实解读结果

无论哪个方向，边都指向 **使用方 → 被依赖方**。节点按 URI 标识，因此同名的 CDS
定义和行为定义仍是不同的。未合格的对象类型
可能作为边界证据返回，但绝不会变成任意的 HTTP 目标。
遍历采用广度优先，每次展开时优先处理根对象所在包中的邻居，
然后按 URI 排序。这让小预算的结果既有用又可复现，但并不完整。

- `coverage="unknown"` 始终存在：原生 Relation Explorer 不是完整的调用图。
- `summary` 统计返回的节点/边、已展开/排队的节点以及范围边界，并列出
  实际的资源截断原因。`limits` 中的值是上限，而不是已达标的证据（八次展开不等于八个包，
  20 个节点的结果也不是）。
- `scopeBoundaries` 解释因请求的深度、类型、包或消失而未展开的节点。
- `truncated`/`truncationReasons` 报告资源限制；`pending` 列出保留下来的未展开工作。
  触及大小上限后被丢弃的节点/边无法再枚举，因此这不是可续传的游标。
- `observedAt` 是分析的开始时间，不是事务一致的 SAP 快照。
- `metrics` 报告 SAP HTTP 尝试次数、成功解码的元数据字节数和分析耗时。
- 根对象会针对实时元数据做独立校验。其他节点是观察到的原生
  引用，而不是经过独立验证的存在性/授权断言。

空结果**并不**意味着未被使用、可以安全删除、运行时不可达或没有影响。原生
边是通用的“使用”证据，不是已证实的方法调用、接口实现关联或
直接的源码调用跳转。有些源码构造在 SAP 的原生网络中并不存在。这里
没有隐藏的 where-used、SQL、源码解析器或备用身份回退。

## 固定的资源限制

| 控制项 | 限制 |
|---|---|
| 深度 | 默认 1，最多 3 次原生展开步骤 |
| 节点（`maxResults`） | 默认 50，最多 100，含根节点 |
| 边 / 展开次数 | 100 条边 / 8 次原生展开 |
| SAP HTTP 尝试次数 | 12 次，含发现/根元数据、CSRF 和重试 |
| 分析截止时间 | 15 秒，含分析准入和 SAP HTTP 队列/正文/重试时间 |
| 成功的元数据正文 | 累计解码 1 MiB 字节；错误正文单独设上限 |
| 并发分析 | 每个 ARC-1 进程 2 个；常规的全局 SAP 并发限制同样适用 |
| 最终序列化结果 | 512 KiB 纵深防御上限 |

这些是相互重叠的上限，不是承诺的完成数量。在没有发现/会话状态的情况下，
discovery GET + 根元数据 GET + CSRF HEAD + 八次原生 POST 会用掉 11 次尝试；CSRF GET
回退会用掉第 12 次。`TABL`、`FUNC` 和 VIT 根（`VIEW`、`TRAN`、`SHLP`）需要额外一次身份解析请求，
因此冷会话可能在八次展开之前就停止。重试或大响应可能更早停止。复用常规的
发现/会话状态可以省下准备请求，但绝不省下授权检查或关系结果。

`metrics.successfulMetadataBytes` 包含本次分析中任何发现和根元数据读取，
以及成功的原生响应正文。失败的响应正文另有每响应 1 MiB
上限，并且同样消耗 HTTP 尝试次数/时间；该指标**不是**所有网络流量的累计上限。

CSRF 控制正文在读取头部后即被丢弃。这些不计入
成功元数据字节指标。截止时间从正常的分发/身份准备之后开始；
常规的启动期功能探测和 Destination Service 身份解析属于另外的既有
工作。v1 中这些边界刻意不可配置。它们限制的是保留的数据/工作量，而非精确的 RSS
或总传输字节数。通过 Connectivity 的压缩响应必须遵守 `Accept-Encoding: identity`。
严格的解析器接受常规的 XML 声明，但拒绝注释、CDATA、自定义
处理指令和 DTD/实体。异常的协议变体会报错失败。

授权失败和协议格式错误都是错误，即使在之前已有成功
展开的情况下也是如此。会话/CSRF 重试只有在完成一次完整、有效的原生展开后
才算恢复；仅有成功的控制头（或被拒绝的请求被当作 404 重试）无法消除该失败。
有效结果之后的资源耗尽可能返回明确的部分证据。请收窄
所请求的根对象/深度/包范围；不要反复重试完全相同的宽泛请求。
如果最终响应处理越过截止时间，保留的证据会被标记为 `deadline`
截断而不是被丢弃。调用方显式取消始终仍属错误。
未解析的原生引用（`exists="false"`）仍是协议错误：v1 无法仅凭该标志区分
删除、受限可见性，因此不会把它当作已证实的不存在。

## 验证状态

实验性：协议在 SAP_BASIS 758（S/4HANA 2023 试用版）上被观察过。SAP 记录的是
[Relation Explorer 用户功能](https://help.sap.com/docs/abap-cloud/abap-development-tools-user-guide/relation-explorer)，
而不是稳定的公开 REST 契约。受支持的类型族会随版本演进而变化。精确发现
是前置条件，而不是兼容性或授权的保证。SAP 试用版的直接冒烟测试和本地
Connectivity 协议测试并不能证明实时的 BTP PP 或跨版本兼容性。
