## 1.5.2 —— 更安全的文本池与 SAP 兼容性修复（2026-10-10）

修复文本池、源码编辑、导航和系统检测相关问题。没有新的强制设置；
升级后请刷新你的 MCP 客户端工具列表。

| 变更 | 影响 | 措施 |
|---|---|---|
| 文本池删除保护（[#952](https://github.com/arc-mcp/arc-1/pull/952)、[#959](https://github.com/arc-mcp/arc-1/pull/959)、[#969](https://github.com/arc-mcp/arc-1/pull/969)） | 在服务可用的情况下，PROG/FUGR 删除会拒绝非活动的文本池。这取代了删除期间的自动草稿激活。 | 与作者复核并在重试前显式激活；参见[文本池指引](tools.md#text-elements)。 |
| 文本写入与激活（[#946](https://github.com/arc-mcp/arc-1/pull/946)、[#949](https://github.com/arc-mcp/arc-1/pull/949)） | 写入在解锁后请求整个文本池激活，包括对其他文本部分的待处理编辑。`SAPActivate` 接受 `REPT`/`PROG/PX` 并报告 `requested`。 | 新创建的程序需要其所有者首次激活。 |
| 补全与引用（[#929](https://github.com/arc-mcp/arc-1/pull/929)、[#930](https://github.com/arc-mcp/arc-1/pull/930)） | 补全返回 `{proposals: [{text}], complete, hint?}`。带位置的引用会报告 SAP 实际的搜索范围。 | 调整补全的使用方；检查 `complete`、`searchedFor` 和警告。 |
| HANA 检测（[#937](https://github.com/arc-mcp/arc-1/pull/937)、[#964](https://github.com/arc-mcp/arc-1/pull/964)） | 仅有 NHI 发现不再意味着是 HANA；经过验证的 ABAP Environment 组件才意味着是。 | `none` —— 未确认不等于非 HANA。 |
| ADT 发现（[#953](https://github.com/arc-mcp/arc-1/pull/953)） | 没有声明媒体类型的集合仍可被发现。 | `none` |
| 写入前校验（[#945](https://github.com/arc-mcp/arc-1/pull/945)、[#947](https://github.com/arc-mcp/arc-1/pull/947)、[#958](https://github.com/arc-mcp/arc-1/pull/958)） | Lint 拒绝发生在对象创建之前。字面量间距的发现仅为提示；有效的 DDLX 头部/搜索注解可通过预检。 | `none` |
| 域固定值（[#944](https://github.com/arc-mcp/arc-1/pull/944)） | 超长的值会在 SAP 可能截断它们之前被拒绝。 | 将 low/high 限制为 10 个字符，描述限制为 60 个字符。 |
| 方法编辑（[#961](https://github.com/arc-mcp/arc-1/pull/961)） | 方法体编辑保留方法头/注释；删除会连同附带的 ABAP Doc 一起处理并清理边界空白。 | `none` |
| 语法检查（[#951](https://github.com/arc-mcp/arc-1/pull/951)、[#960](https://github.com/arc-mcp/arc-1/pull/960)） | 结构能正确解析；针对不存在对象的建议源码检查会报告 `checked:false`。 | 解读发现之前请先确认对象身份。 |
| API 发布状态（[#931](https://github.com/arc-mcp/arc-1/pull/931)） | 功能模块能解析其父组；带命名空间的对象 URI 会被正确编码。 | `none` |
| 业务配置文档（[#934](https://github.com/arc-mcp/arc-1/pull/934)） | KTD 创建能解析 `SMBC/TYP` 父级。 | 提供非空的 `refObjectDescription`。 |
| 分组 SQL 诊断（[#962](https://github.com/arc-mcp/arc-1/pull/962)） | 解释原生仅 count 的 GROUP BY 生成失败。 | 在 `COUNT(*)` 之外同时提供分组列。 |
| 受保护的表实体读取（[#968](https://github.com/arc-mcp/arc-1/pull/968)） | 活动的 DDLS 证明可放行已识别的表实体血缘；未知形态仍会被拒绝。 | `none` —— 现有的[黑名单限制](authorization.md)依然适用。 |

## 1.5.1 —— 认证保护与 SAP 兼容性（2026-10-04）

更严格的认证和缓存隔离、更安全的部署归档，以及兼容性修复。
没有新的强制设置；如果你使用 XSUAA 或定义导航，请查看下面的措施。

| 变更 | 影响 | 措施 |
|---|---|---|
| 功能模块依赖与组查找（[#911](https://github.com/arc-mcp/arc-1/pull/911)） | `SAPContext(deps)` 从功能体中提取依赖。自动组查找也能在已有调用方中识别 SAP_BASIS 750 带装饰的功能名称，包括 `SAPRead FUNC`、更新/删除、激活以及带类型的 where-used。 | `none` —— 现有的显式组要求和授权检查保持不变。 |
| XSUAA 启动保护（[#916](https://github.com/arc-mcp/arc-1/pull/916)） | 即使配置了其他认证方式，若已配置的 XSUAA 凭据无法加载，HTTP 启动也会失败关闭。 | 在启用 XSUAA 启动之前，确保有有效的 XSUAA 绑定。 |
| 主体传播的缓存隔离（[#917](https://github.com/arc-mcp/arc-1/pull/917)） | 在启用 PP 的部署中，激活会使共享的缓存源码失效，而不是在不同身份之间提升它。后续读取会回到 SAP 重新授权。 | `none` —— 单身份的缓存行为不变。 |
| 部署归档排除项（[#913](https://github.com/arc-mcp/arc-1/pull/913)） | MTAR 打包会排除额外的根级凭据/缓存产物以及 AppRouter 的测试/本地环境文件。 | 重新构建并检查部署归档；参见 [BTP 部署](btp-cloud-foundry-deployment.md)。 |
| 带命名空间的功能组 include（[#905](https://github.com/arc-mcp/arc-1/pull/905)） | include 创建接受命名空间正确的名称，并把小写的父组名称规范化。 | 创建后检查该组主程序的 INCLUDE 语句；插入行为因系统而异。 |
| 旧版 ADT 媒体类型（[#909](https://github.com/arc-mcp/arc-1/pull/909)） | 类元数据读取和类/程序创建会针对精确匹配的旧版 content-handler 错误，用具体的媒体类型重试。 | `none` —— 源码/include 的媒体类型保持不变。 |
| 定义导航（[#910](https://github.com/arc-mcp/arc-1/pull/910)） | 导航会把当前源码和位置发送给 SAP 的定义解析器。 | 提供源码 URI、非空源码、从 1 开始的行号和从 0 开始的列号。 |
| CDS 血缘（[#914](https://github.com/arc-mcp/arc-1/pull/914)） | 被阻止源码的检查会遍历普通视图实体和投影。临时的分析查询仍然失败关闭。 | `none` —— 现有的[血缘策略限制](authorization.md)依然适用。 |

## 1.5.0 —— 受保护的源码编辑与经核验的读取（2026-10-02）

更安全的 SAP 编辑、更多对象类型以及更清晰的失败报告。**没有新的强制设置。**
升级后请刷新你的 MCP 客户端工具列表。

<a id="150-upgrade-checklist"></a>

### 升级前

检查适用于你的那些行。来自 1.4 之前？还要遵循[更早的迁移](updating.md)。

| 你的部署 | 措施 |
|---|---|
| **网关/WAF 的 User-Agent 规则** | 审查规则以适配新的默认值 `arc-1/<version>`。参见[请求标识](configuration-reference.md#sap-connection)。 |
| **stderr 是你唯一的审计落点** | 保持 `ARC1_LOG_LEVEL=info` 或配置其他落点：`warn`/`error` 现在会隐藏 INFO 审计事件。参见[日志记录](log-analysis.md#log-levels)。 |
| **自定义扩展或 XML 文本使用方** | 使用[受支持的扩展 API](extensions.md)；`ctx.client` 只暴露经过评审的读取。查看 [XML 解码迁移](updating.md#v150-xml-text-and-cached-summaries)。 |
| **HTTP 上的共享 SAP 身份** | 登录会话现在会被复用。遵循[凭据轮换流程](security-guide.md#shared-sap-login-lifetime-and-credential-rotation)；续期不会撤销会话或票据。 |
| **可选的浏览器 UI/AppRouter** | 重新构建并重新部署 MTAR，以包含其依赖修复。 |
| **自动化的 ENHO 读取** | 省略 `version` 或使用 `auto`；显式请求 active/inactive 现在会被拒绝。参见[增强读取](tools.md#enhancement-reads)。 |

!!! warning "已知的依赖风险"
    `node-forge` 1.4.0 仍受 [GHSA-86w9-cpqp-85rv](https://github.com/advisories/GHSA-86w9-cpqp-85rv) 影响。
    在发布准备时还没有可用的修补版本。部署前请查看该公告；
    保持告警处于开启状态，并在可用时应用计划中的服务器/AppRouter 依赖补丁。

### 面向开发者的要点

- **保护并发编辑：** 可选的[源码前置条件](tools.md#source-preconditions)会在源码自你读取后发生变化时
  拒绝写入。**你必须传入 `expectedSourceHash` 才能获得此保护。**
- **保存前先检查：** [只读语法检查](tools.md#read-only-syntax-checks)会校验已有
  对象或建议的源码。请检查 `checked`，而不仅仅是发现列表是否为空。
- **更多仓库对象：** [应用日志和作业定义](tools.md#server-driven-object-writes)
  （`APLO`、`SAJC`、`SAJT`）和[锁对象](tools.md#lock-object-writes-enqu)（`ENQU`），在 SAP 支持的情况下。
- **更小的编辑与搜索：** 插入 [FORM/MODULE 单元](tools.md#procedural-unit-surgery)、添加
  [继承的接口方法](tools.md#actionadd_method-atomic-definition-implementation-insert)，
  以及[搜索功能组 include](tools.md#function-group-source-search)。检查搜索覆盖范围警告。
