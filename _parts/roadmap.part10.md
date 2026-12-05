## 诊断、数据与代码智能

<a id="feat-09"></a>
### FEAT-09 — Cross Trace 结果读取器

- **优先级 / 工作量 / 状态：** P2 / M / 需要调研
- **类别：** 诊断

**想法。** 通过 ADT 读取并总结已完成的 Cross Trace 记录。

**为何仍未实现。** 一次 758 上的临时追踪确认单个原生头信息即可提供记录计数
和时间戳。录制仍在进行时也可能出现追踪头信息，而 SAP 的显示
权限可能包含其他用户拥有的追踪。即使内容被禁用，记录元数据也可能携带消息、属性
和调用栈。

**重启方式。** 在目标 ARC-1 路由上验证当前的 ABAP 会话身份、本地录制来源以及完成
契约。先从对一个追踪 ID 的字节受限、白名单化的摘要开始。
[实测资格认定](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-12-01-cross-trace-result-qualification.md)。

<a id="feat-74"></a>
### FEAT-74 — Dump 过滤匹配资格认定

- **优先级 / 工作量 / 状态：** P2 / S / 需要调研
- **类别：** 诊断

**尚未解决的缺口。** 为 dump
列表实现了有界的类型化过滤和可选的 schema 发现，并在 A4H/001 上验证了运行时的正/负匹配以及合成的跨天/分页对照。
其他版本/认证路由以及声明的属性/运算符尚未做资格认定。通配符和
空白字符串值仍被拒绝。模型成功率仍不稳定；早期的失败会被保留。

**重启方式。** 一个具体的目标或过滤任务。在扩大取值范围或宣称支持之前，
先在该目标上验证一次正匹配和一次负匹配，包括日期边界和调用者身份。
保持 schema 发现为可选，并保持常规的列表/详情行为不变。
[提取与证据](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-17-dump-filter-extraction.md)。

<a id="feat-69"></a>
### FEAT-69 — 更广泛的语法批量检查资格认定

- **优先级 / 工作量 / 状态：** P3 / S / 需要调研
- **类别：** 诊断

**尚未解决的缺口。** 通过 `SAPDiagnose syntax` 实现了显式的 CLAS/INTF/PROG/DDLS 列表，
带有有界的请求和逐对象证据。A4H/001 确立了原生批量契约；
其他版本、实测的 BTP/PP 以及更多类型族尚未做资格认定。

**重启方式。** 一个具体的目标/类型需求，并与它原生的单对象检查做对比。
传输集成还需要策略、失败隔离和源码对账：
当前源码的检查永远不能证明历史传输快照。也不做自动收集器或
隐藏的原始 HTTP 调度。[计划](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-10-19-bounded-syntax-checks.md)。

<a id="feat-105"></a>
### FEAT-105 — 为 include 语法检查指定主程序

- **优先级 / 工作量 / 状态：** P3 / S / 触发时再议
- **类别：** 诊断

**想法。** 为 `SAPRead type="SYNTAX"` / `SAPDiagnose action="syntax"` 增加一个可选参数，指定
检查 `INCL` 时所使用的主程序，以 `?context=` 发送，正如
[#1305](https://github.com/arc-mcp/arc-1/issues/1305) 中所提议的。

**为何仍未实现。** 当 SAP 只列出一个主程序时，ARC-1 使用 include 元数据所指定的主程序，
否则返回 `checked:false` 以及最多五个候选。由调用方指定主程序只在
多程序的情况下才有帮助：SAP 会用自己的主程序列表校验 `?context=`，并拒绝任何
其他程序（「主程序 X 对 include Y 无效」），即使该程序包含 `INCLUDE` 但从未被
生成过（8.16，`SAPMS38M`）。已存储代码和草稿代码可以通过主程序本身来检查。
`SAPActivate` 存在同样的缺口：有多个主程序的 include 会被拒绝，而来自 SAP 列表的显式
`?context=` 在 7.58 和 8.16 上可以激活它。
`SAPRead` 和 `SAPDiagnose` 的 schema 已经处于
`scripts/ci/check-tool-schema-budget.ts` 的描述数量预算上限，因此新增参数还需要提高预算并更新快照。

**何时重启。** 用户需要检查一个有多个主程序的 include 的未保存文本时。只接受
SAP 列表中的程序，并复用 `src/handlers/syntax.ts` 中的元数据路径。

<a id="feat-71"></a>
### FEAT-71 — 字典激活日志

- **优先级 / 工作量 / 状态：** P3 / M / 需要调研
- **类别：** 诊断

**尚未解决的缺口。** [#1011](https://github.com/arc-mcp/arc-1/pull/1011) 验证了在 758 上可读的、已声明的
DOMA 日志。已保存的日志没有经过验证的「最近一次尝试」关联。两次模型评估
尽管有明确说明仍误读了历史证据；其他类型/版本尚未做资格认定。
`TABL` 激活失败现在会追加 SAP 对非活动草稿的检查结果（字段、行、列；在 7.54 上已验证），
而 `TTYP`/`DTEL` 激活本身已经指明了原因，因此这些场景不需要日志。

**重启方式。** 一个保留不确定性的具体历史日志工作流，或独立的
原生关联证据。保持该实验为延后状态，绝不要把已保存的消息标为
最近一次激活的证明。[失败对照](https://github.com/arc-mcp/arc-1/blob/5725fab6515f7a410e3e488003ae1a7aa3d8c249/docs/research/2026-10-17-diagnostic-main-decision.md)。

<a id="feat-91"></a>
### FEAT-91 — 校验旧的 dump 用户过滤器

- **优先级 / 工作量 / 状态：** P2 / S / 需要调研
- **类别：** 诊断

**尚未解决的缺口。** 旧的仅用户路径仍会把它裁剪后的值插入查询语法。
类型化过滤调用会校验该值，但常规调用保持既有行为。该提取
新增的是兼容性测试，而不是在没有证据的情况下改变 SAP 用户名或通配符语义。

**重启方式。** 验证受支持的用户名字符和匹配语义，然后在旧路径上添加一个狭窄的
校验器，且不做 schema 发现。保留「先失败后解析」的语法测试和一次实测的
正匹配。[最初发现](https://github.com/arc-mcp/arc-1/blob/5725fab6515f7a410e3e488003ae1a7aa3d8c249/docs/research/adt-vscode-1.2/evidence/diagnostics-review/claude-review-1.md)。

<a id="feat-94"></a>
### FEAT-94 — 在更多版本上验证 dump 馈送窗口

- **优先级 / 工作量 / 状态：** P3 / S / 需要环境
- **类别：** 诊断

**尚未解决的缺口。** 来自低于 7.53 的 SAP_BASIS 版本的 dump 列表带有一条说明，提示旧的馈送
处理程序可能已把它们截断到 24 小时。各版本对应的类来自 SAP Note 的更正
说明；窗口本身只在 7.50（24 小时）和 7.58（2000 天）上读过。7.31、7.40、
7.51 和 7.52 运行同一个旧类，7.53–7.57 和 8.16 运行较新的那个，均未验证。一个
既不向探测也不向调用者自己的读取报告其版本、且没有
`SAP_ABAP_RELEASE` 的目标，不会得到这条说明。

**重启方式。** 在上述某个版本上的目标：读出其
dump 馈送处理程序中的 `compute_timestamp_from` 调用，或者列出早于一天的 dump 并与 ST22 对比。只在该证据基础上
调整版本阈值。[机制与版本表](https://github.com/arc-mcp/arc-1/blob/main/docs/dev-guide.md#dump-detail-on-sap_basis-750)。

<a id="feat-50"></a>
### FEAT-50 — ADT 类型探测夹具覆盖

- **优先级 / 工作量 / 状态：** P3 / 每个夹具 XS / 贡献者驱动
- **类别：** 诊断

**想法。** 增加录制的 ADT 类型可用性探测夹具集，来自回放测试中
未覆盖的 SAP 产品线和授权配置。

**为何仍未实现。** 探测分类器需要来自更多
环境（含云和受限授权配置）的真实发现和端点响应。现有合成夹具用于测试
分支，但无法替代版本特定的证据。

**重启方式。** 按照
[夹具贡献指南](https://github.com/arc-mcp/arc-1/blob/main/docs/probe-adt-types.md)，
对比现有夹具集，并贡献脱敏抓取和针对所观察结论的回放断言。既往背景：
[issue #162](https://github.com/arc-mcp/arc-1/issues/162)、
[PR #163](https://github.com/arc-mcp/arc-1/pull/163) 和
[PR #170](https://github.com/arc-mcp/arc-1/pull/170)。

<a id="feat-32"></a>
