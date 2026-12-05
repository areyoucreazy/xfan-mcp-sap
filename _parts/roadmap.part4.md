### COMPAT-19 —— 其余 BTP IDE 导航的资质认定

- **优先级 / 工作量 / 状态：** P1 / S / Needs environment
- **分类：** Compatibility

**剩余缺口。** A4H/100 有成功的发现/源码样本，但反复出现 120 秒的源码
读取超时，在原来的 0.9.27 上也能复现。第二用户的 SAP 身份、一个已知但未授权的
实况 `xsuaa-attribute` 目标，以及仅 PP 的多实例路由仍未做资质认定。

**已验证。** 公共路由 OAuth、固定/聚合 PP 和共享 Basic 读取、请求内
Eclipse 首选项、重启/令牌刷新，以及实际的 Copilot → SAP ADT MCP → VS Code 打开。
[证据与超时追踪锚点](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-verification.md#historical-btp-matrix)。

**如何恢复。** 追踪 client-100 的 SAP/Connectivity 源码路径，获得第二个已授权身份
和一个被拒绝目标的账户，然后测试一个隔离的仅 PP 多实例部署。保持现有的
共享 Basic 测试应用只在一个实例上运行。保留必需的聚合 `target`；过期的 Copilot 校验器
恢复方式为重新加载窗口并使用稳定、独立的条目。

<a id="compat-20"></a>
### COMPAT-20 —— AI 编辑的规范 ADT 编辑器身份

- **优先级 / 工作量 / 状态：** P2 / M / Needs research
- **分类：** Compatibility

**剩余缺口。** 规范打开并不能确立脏缓冲区复用、Keep/Undo、保存、
校验、传输或激活与 [ABAP Bridge](https://github.com/arc-mcp/arc1-abap-bridge) 的对等性。
本地 ADT 会话恢复、同名/同类型冲突、include 和其他客户端也都需要资质认定。

**已验证。** 简化运行时 `7b00407a` 通过了固定/聚合 BTP 读取、SAP 名称/类型
解析、精确 URI 编码、点击接口/CDS 打开以及一个显式的缺失对象停止案例。
早期的原生错误重试失败；指令无法强制跨服务器行为。
[当前验收](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-verification.md#final-simplified-runtime-acceptance)。

**如何恢复。** 诊断本地会话登出；在一次性对象上测试脏缓冲区和每种编辑/保存操作。
一个本地选择器可以保存每位开发者已确认的连接/目标映射；
SAP 的首个匹配 SID 回退无法核实后端/client。ARC-1 中不再保留 VS Code 映射设置。
[决策与最初需求](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-decisions.md)。

<a id="compat-21"></a>
### COMPAT-21 —— Eclipse Copilot 链接与精确的项目选择

- **优先级 / 工作量 / 状态：** P2 / M / Needs research
- **分类：** Compatibility

**剩余缺口。** 直接点击 Eclipse Copilot 以及精确的项目/后端匹配。用户截图
显示选择器和源码，但无法确定是直接链接还是相邻的 HTTP 交接链接发起的。
相同的 SID/client 可能描述不同的后端；ARC-1 无法强制选择器行为。

**已验证。** 本地 `npx`、HTTP/BTP 固定/聚合读取、首选项转发、渲染、
重启恢复以及 CLAS/INTF/PROG/DDLS 的原生对话框打开。隔离的 Claude 插件首选项
替换通过；已安装的 ARC-1 UI 和 Desktop 打开仍未做资质认定。
带命名空间的 Eclipse 打开未经验证。实况 HTTP 证据使用了已退役的合并 `on` 模式；
当前的 `eclipse`-only 模式已有自动化覆盖，仍待一次新鲜的实况 Eclipse 运行。

**如何恢复。** 启用 `adt` 处理器，并手动点击一个只含直接
链接的新答案。在更丰富的链接或配套方案之前，先对项目名称权威来源、冲突、
缺失/云项目和其他操作系统做资质认定。保持按客户端选择启用；
在制定最低客户端策略之前，插件下拉菜单暂缓。
[选项与证据限制](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-decisions.md#eclipse-contract-and-unresolved-selection)。

<a id="sec-14"></a>
### SEC-14 —— DNS 重绑定与 Host 头加固

- **优先级 / 工作量 / 状态：** P3 / M / Revisit on trigger
- **分类：** Security

**想法。** 为那些 ARC-1 在没有可信反向代理的情况下即可被访问的自托管 HTTP 部署，
增加显式的主机名/来源强制校验。

**为何仍在保留。** 之前在
[PR #500](https://github.com/arc-mcp/arc-1/pull/500) 中的实现被推迟。强制认证和
推荐的反向代理部署降低了当前的紧迫性，但它们并没有让这一类
加固普遍失去意义。

**何时恢复。** ARC-1 支持或记录了一种暴露的自托管拓扑，且该拓扑无法依赖
可信代理。把此前的工作 rebase 过来，并重新评估转发头部的信任，而不是假定
旧补丁仍然正确。

<a id="sec-17"></a>
### SEC-17 —— 认定更多 abapGit 凭据回显格式

- **优先级 / 工作量 / 状态：** P3 / M / Revisit on trigger
- **分类：** Security

**已验证。** [#894](https://github.com/arc-mcp/arc-1/pull/894) 覆盖了可识别的凭据
标签、敏感 URL 和未解析的编码。合成调度器测试现在覆盖了错误中的请求内
值匹配、仓库检查以及 HTTP 200 的 clone/pull 对象诊断。

**剩余缺口。** 真实的 SAP 回显未经验证。嵌在单词中的短值以及任意
变换都超出了匹配规则的范围。匹配到一个常见单词可能遗漏普通细节。

**何时恢复。** 某份私下报告的、已脱敏的 SAP 诊断指出了当前覆盖之外的
回显格式，或某种遗漏干扰了正常使用。用惰性
夹具建模该形态，并验证它对普通诊断的影响。

<a id="sec-18"></a>
### SEC-18 —— SQL 和 CDS 函数的隐式数据读取

- **优先级 / 工作量 / 状态：** P2 / M / Needs research
- **分类：** Security

**剩余缺口。** SQL 依赖图遗漏了货币/单位换算
函数所读取的 Customizing 表；在 750、758 和 816 上都能复现。直接的 SQL 时区函数同样可能
暴露被封锁的 `TTZCU` 值。当前的黑名单检查会拒绝活动 CDS 源码中已知的隐式依赖和
未经评审的函数调用，并在直接 SQL 中只允许经过评审的、与表无关的标量
函数。后端隐式读取的完整集合尚未得到证明。参见此前的
[CDS 元数据证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-04-issue-912-cds-lineage.md#separately-tracked-limitations)。

**如何恢复。** 研究权威的函数依赖元数据，或在有代表性的 release 上确定一份经过正面审计的
函数子集。对新的或未证明的隐式读取函数保持
失败关闭；不要从当前图或猜测的表列表推断出完整的血缘。

<a id="sec-29"></a>
### SEC-29 —— 对 SAP 响应解析器做模糊测试

- **优先级 / 工作量 / 状态：** P3 / S / Needs research
- **分类：** Security

**想法。** 为读取 SAP 响应的解析器做基于属性或模糊测试：`src/adt/xml-parser.ts`、
feed/dump 解析器、错误文本提取以及有界响应处理。vibing-steampunk 的模糊测试
在其解码器中发现了三处无界分配（v2.59.0）。

**为何仍在保留。** ARC-1 测试的是来自实况的夹具以及有针对性的格式错误、超大和
对抗性输入。CI 测试套件缺少有界的模糊测试或基于属性的解析器作业。
[错误与文本解析器测试](https://github.com/arc-mcp/arc-1/blob/main/tests/unit/adt/errors.test.ts)、
[响应预算测试](https://github.com/arc-mcp/arc-1/blob/main/tests/unit/adt/http.test.ts)、
[vibing-steampunk v2.59.0](https://github.com/oisee/vibing-steampunk/releases/tag/v2.59.0)。

**如何恢复。** 挑选一个小型、维护良好的库（例如 fast-check），为每次运行设定边界，使 CI
耗时保持平稳，从 XML 错误和 feed 解析器开始，并把每一个发现都变成固定的
回归夹具。

<a id="sec-20"></a>
### SEC-20 —— 在 `main` 上要求依赖和 CodeQL 安全检查

- **优先级 / 工作量 / 状态：** P1 / XS / Ready
- **分类：** Security

**剩余缺口。** 安全检查会在 PR 上报告，但没有规则集要求它们执行。一个报红的
`Dependency security` 检查或一个高危的 CodeQL 发现都不会阻止合并。`main` 规则集只有
删除、非快进和 PR 规则（核查于 2026-11-01）。

**如何恢复。** 为默认分支添加一个包含两条规则的规则集：

- 来自 GitHub Actions 的必需状态检查 `Dependency security`（集成 ID `15368`）。不要开启
  「require branches to be up to date」：那会在每个开放的 PR 上强制重新合并并跑完整 CI。
- 一条针对 CodeQL 的 `code_scanning` 规则，安全告警级别为 `high_or_higher`，一般告警级别为
  `none`。不要改为要求 `CodeQL` 状态检查。

启用之前，在普通 PR、发布 PR 和 Dependabot PR 上观察合并面板：

- 发布 PR 只有在维护者批准后才会运行其工作流：
  [#1093](https://github.com/arc-mcp/arc-1/pull/1093) 从未运行 Dependency Review，
  [#1079](https://github.com/arc-mcp/arc-1/pull/1079) 运行了。必需检查会一直等到那时。
- 尽管每次分析都通过了，`CodeQL` 在 #1079 上仍为 `neutral`。请确认这不会阻塞合并。
- [GitHub 豁免 Dependabot PR](https://docs.github.com/en/code-security/concepts/code-scanning/merge-protection#exceptions-and-limitations)
  —— 由默认设置分析的 PR 不受代码扫描规则约束，因此那里只有 `Dependency security` 适用。

之后，验证一个无害的失败检查会被拒绝，并更新
[第 13 节](security-guide.md#13-dependency-supply-chain-security)中的警告。

<a id="sec-21"></a>
