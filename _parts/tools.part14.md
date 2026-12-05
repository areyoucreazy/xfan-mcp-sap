### action="usages" —— 反向依赖查找

查询 SAP 实时 where-used 索引，找出依赖目标的对象（即「谁调用/使用了它？」）。该查找使用当前调用者的 SAP 身份，可在内存、SQLite 或无缓存模式下工作。`SAPNavigate(action="references")` 使用同样的实时查找，但直接返回面向导航的结果。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `"usages"` |
| `name` | string | 是 | 要查找的对象名称（例如 `ZCL_ORDER`、`ZIF_ORDER`） |
| `type` | string | 否 | 对象类型。已知时建议填写；否则 ARC-1 执行精确名称解析，仅在只有一个无歧义匹配时才继续。 |

**示例：**
```
SAPContext(action="usages", type="INTF", name="ZIF_ORDER")
```

**输出：**
```json
{
  "name": "ZIF_ORDER",
  "resolvedObject": {
    "type": "INTF",
    "name": "ZIF_ORDER",
    "uri": "/sap/bc/adt/oo/interfaces/zif_order"
  },
  "usageCount": 2,
  "countMeaning": "Reference entries, not distinct objects or runtime calls; not a complete inventory.",
  "shown": 2,
  "truncated": false,
  "usages": [
    { "name": "ZCL_ORDER", "type": "CLAS/OC", "uri": "/sap/bc/adt/oo/classes/zcl_order" },
    { "name": "ZCL_ORDER_EXTENDED", "type": "CLAS/OC", "uri": "/sap/bc/adt/oo/classes/zcl_order_extended" }
  ],
  "source": "live",
  "fallbackUsed": false
}
```

`usages` 是分页的（`maxResults`，默认 100，最大 1000），因为对常见对象执行 where-used
查找没有上限 —— `CL_ABAP_TYPEDESCR` 会返回 6,644 条引用。**`usageCount` 统计的是分页前的引用
条目数，而不是不同对象数或运行时调用数**（`shown` 是当前页长度）。
`countMeaning` 解释该计数的含义；可选的 `warning` 会报告接口实现者信息补全失败，
但不会丢弃原生结果。没有警告并不能证明覆盖完整。
对于仅有类的结果，使用 `SAPNavigate(action="references", objectType="CLAS/OC", type=..., name=...)`；
`SAPContext.usages` 没有结果类型过滤器。`usages` 和 `impact` 都会在提供时保留 SAP 的搜索
说明，保留在 `searchedFor` 中，包括不受支持位置的说明。导航使用的是 `total` 和 `references`，而不是
`usageCount` 和 `usages`。`SAPContext(action="impact")` 会限制每个下游分类的条目数，而 `summary`
保留未切分的分类计数，这并不保证覆盖了全部系统依赖。

如果精确名称解析找到多种对象类型，ARC-1 会返回一份有界的候选列表并要求提供 `type`，而不是猜测。

---

## SAPLint

对 ABAP 源码运行本地 abaplint 规则。系统感知：根据检测到的系统类型自动选择云端或本地部署规则。SAP 语法检查请用 `SAPRead(type="SYNTAX")`；ATC 或单元测试请用 SAPDiagnose。

在 multi-target v1 中，只列出并接受离线的 `lint`、`lint_and_fix` 和 `list_rules` 动作。
`format` 以及格式化程序设置类动作会访问或修改 SAP，因此仍不可用。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `lint`、`lint_and_fix`、`list_rules`、`format`、`get_formatter_settings` 或 `set_formatter_settings` |
| `source` | string | 否 | ABAP 源码（用于 `lint`、`lint_and_fix` 和 `format`） |
| `name` | string | 否 | 对象名称（用于文件名检测） |
| `indentation` | boolean | 否 | PrettyPrinter 缩进开关（用于 `set_formatter_settings`） |
| `style` | string | 否 | PrettyPrinter 关键字风格：`keywordUpper`、`keywordLower`、`keywordAuto` 或 `none`（用于 `set_formatter_settings`） |
| `rules` | object | 否 | 规则覆盖：`{ "rule_name": false }` 禁用规则，`{ "rule_name": { "severity": "Warning" } }` 配置规则 |

**动作：**

- **`lint`** —— 检查 ABAP 源码中的问题。返回错误和警告及其行/列位置。
- **`lint_and_fix`** —— 检查并自动修复所有可修复的问题（关键字大小写、过时语句等）。返回修复后的源码以及剩余无法修复的问题。
- **`list_rules`** —— 列出所有可用规则及其当前配置（预设、启用/禁用状态、严重性）。无需源码。
- **`format`** —— 通过 SAP ADT PrettyPrinter，使用 SAP 系统的全局格式化程序设置对 ABAP 源码进行美化输出。返回格式化后的源码文本。
- **`get_formatter_settings`** —— 读取 SAP 全局 PrettyPrinter 设置（缩进 + 关键字风格）。
- **`set_formatter_settings`** —— 更新 SAP 全局 PrettyPrinter 设置。至少提供 `indentation` 或 `style` 之一。需要 `write` scope 且 `SAP_ALLOW_WRITES=true`。

**系统感知预设：**

lint 规则会根据检测到的 SAP 系统自动配置：
- **BTP/云端**：`cloud_types`（Error）、`strict_sql`（Error）、`obsolete_statement`（Error）—— 强制执行 ABAP Cloud 约束
- **本地部署**：`cloud_types`（禁用）、`obsolete_statement`（Warning）—— 更宽松，允许经典 ABAP

使用 `SAPLint(action="list_rules")` 查看生效配置：

- `presetSource`：`probe`、`config` 或 `default`（假定为本地部署）。
- `abapVersion`：SAP release，或 `unknown`；`abapVersionSource` 为 `probe`、`config` 或 `unknown`。
- `syntaxVersion`：自定义配置之后的实际解析器设置，例如 `v758` 或
  `{ "release": "Newest", "language": "Cloud" }`。它与 SAP release 不同。
- `warnings`：使用该生效语法解释未知 release 的检查结果。没有检测到或
  配置 release 时，独立的本地部署 lint 默认为 v702；Cloud 和自定义语法设置可能不同。

缓存的探测结果优先于 lint 的配置回退。探测本身遵循显式的
`SAP_SYSTEM_TYPE` 覆盖，并保留其 `config` 来源。自定义的
`SAP_ABAPLINT_CONFIG` 可以覆盖 lint 语法，而不会改变所报告的 SAP release。

**写入前校验：**

启用 `--lint-before-write` 时（默认：true），SAPWrite 会在写入 SAP 前自动运行 lint 规则的严格子集。解析器错误和云端约束违规会阻止写入。风格问题（关键字大小写、缩进）绝不阻止写入。写入被阻止的错误会包含该次检查实际使用的 `abaplint syntax`，包括自定义语法覆盖。

`edit_unit` 和 `add_unit` 会对结果中的完整源码进行校验，包括未改动的 FORM。当探测和配置都未提供 release 时，这两个动作用于单元查找和写入前校验的语法上限为本地部署解析器上限（当前为 v758）。
这是一种按操作生效的语法回退，而不是检测到的 SAP release；此时独立的 `SAPLint list_rules` 仍会报告它自己的 v702 回退。
已知的探测/配置 release 以及自定义 lint 语法覆盖仍具有优先权。当检测不可用时，请将 `SAP_ABAPLINT_CONFIG` 对应的 `SAP_ABAP_RELEASE` 配置为已验证的目标 release。若 SAP 接受了本地 lint 拒绝的语句，请在改动有效源码之前先核对这些设置；格式错误的替换仍会被阻止，并且在排查不一致期间应保持 lint 启用。

**执行模式说明：**

`lint`、`lint_and_fix` 和 `list_rules` 在 ARC-1 本地运行。`format` 和 `*_formatter_settings` 动作会调用 SAP 系统（ADT PrettyPrinter 端点）。

**自定义配置：**

使用 `--abaplint-config /path/to/abaplint.jsonc` 加载自定义规则。该文件使用 [abaplint 配置格式](https://abaplint.org)：

```jsonc
{
  // Override specific rules
  "rules": {
    "line_length": { "severity": "Error", "length": 80 },
    "abapdoc": true,           // re-enable a disabled rule
    "obsolete_statement": false // disable a rule
  },
  // Optional: override syntax version
  "syntax": { "version": "v757" }
}
```

配置文件中的规则会合并到自动检测到的预设（云端/本地部署）之上。通过 `rules` 参数进行的单次调用覆盖优先于配置文件。

**响应结构：**

- **`lint`** 返回：`[{ rule, message, line, column, endLine, endColumn, severity }]`
- **`lint_and_fix`** 返回：`{ fixedSource, appliedFixes, fixedRules, remainingIssues }` —— 请使用 `fixedSource` 作为修正后的代码
- **`list_rules`** 返回：`{ preset, presetSource, abapVersion, abapVersionSource, syntaxVersion, enabledRules, disabledRules, rules, disabledRuleNames, warnings }` —— 如上所述的生效配置与来源
- **`format`** 返回：纯文本（格式化后的 ABAP 源码）
- **`get_formatter_settings`** 返回：`{ indentation, style }`
- **`set_formatter_settings`** 返回：`{ indentation, style }`（合并后的生效设置）

**示例：**
```
SAPLint(action="lint", source="DATA lv_test TYPE string.\nlv_test = 'hello'.")
SAPLint(action="lint_and_fix", source="data lv_x type i.\nadd 1 to lv_x.", name="ZCL_TEST")
SAPLint(action="list_rules")
SAPLint(action="format", source="report ztest. data lv type string.")
SAPLint(action="get_formatter_settings")
SAPLint(action="set_formatter_settings", style="keywordLower")
SAPLint(action="lint", source="...", rules={"line_length": {"severity": "Error", "length": 80}})
```

---

## SAPDiagnose

服务端代码分析与运行时诊断：语法检查、ABAP 单元测试、ATC 检查、CDS
测试用例脚手架、活动/非活动对象状态、短转储（ST22）、ABAP profiler trace
布防/列表/分析、SM02 消息、Gateway 错误、本地部署的 STUSERTRACE 授权跟踪、
OData 性能探针（`sap-statistics`）、CDS Show-SQL，以及 ST05 trace 控制。

multi-target v1 在现有的 `read` scope 下包含 `atc` 和 `unittest`。它们不会修改
仓库对象，但会执行 SAP 工作负载，并可能创建临时工作列表/结果；
管理员可以用 `SAP_DENY_ACTIONS` 禁用它们。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `syntax`、`unittest`、`unittest_ci`、`atc`、`atc_ci`、`atc_variants`、`atc_exemption_proposal`、`cds_testcases`、`dumps`、`feed_schema`、`traces`、`trace_start`、`trace_requests`、`trace_cancel`、`system_messages`、`gateway_errors`、`object_state`、`quickfix`、`apply_quickfix`、`odata_perf`、`cds_sql`、`sql_trace_state`、`set_sql_trace_state`、`sql_trace_directory` 或 `authorization_trace` |
| `name` | string | 否 | 对象或包名称（unittest/object_state/quickfix/apply_quickfix 必填，以及不带对象的 syntax/atc；`cds_testcases` 和 `cds_sql` 则为 CDS 实体 / DDLS 源名称） |
| `objects` | array | 否 | ATC 或 syntax：1–20 个 `{type,name}` 条目，替代顶层的 `name`、`type` 或 `url`。Syntax 仅支持 `CLAS`、`INTF`、`PROG`、`DDLS`。ATC 支持 `CLAS`、`INTF`、`PROG`、`FUGR`、`DDLS`、`DCLS`、`BDEF`、`DDLX`、`SRVD`、`SRVB`、`TABL`、`DTEL`、`DOMA`。`TABL` 涵盖表和结构（`TABL/DT` 与 `TABL/DS` 别名）。名称和类型别名会被规范化。ATC 重复项只执行一次；syntax 重复项会被拒绝。不做包展开，也不做逐项的系统选择。`PROG` 仅限本地部署。 |
| `url` | string | 否 | 用于 `odata_perf`：要探测的相对主机的 OData 路径（取自 Fiori 应用的 Network 标签页），例如 `/sap/opu/odata4/sap/.../Entity?$filter=...`。必须是 ARC-1 所连接 SAP 系统上的路径 —— 绝对 URL 会被拒绝。 |
| `type` | string | 否 | 对象类型。`unittest` 支持 `CLAS`、`PROG`、`FUGR` 和 `DEVC`（包）；其他动作接受各自文档中说明的 ADT 类型。 |
| `sourceUri` | string | 否 | quickfix/apply_quickfix 使用的精确 ADT 源码 URI；默认为 type/name 对应的主源码。类内 include 请使用该参数。 |
| `version` | string | 否 | 用于 syntax：`active`（默认）或 `inactive`。 |
| `coverage` | boolean | 否 | 用于 `unittest`：在同一次额外往返中，还返回该对象的语句/分支/过程覆盖率，以及 `methodsBelowFull`（语句覆盖率低于 100% 的方法，最差的排在前面）。默认 false。 |
| `includeSubpackages` | boolean | 否 | 用于 `type="DEVC"` 的 `unittest`：`true` 包含包的整个子树；省略或 `false` 则仅选择实际所属包为 `name` 的对象。其他类型/动作接受省略或 `false`（包括客户端传入的 `"false"`），但拒绝 `true`。 |
| `resultFormat` | string | 否 | 用于 `unittest`：`legacy`（默认）、`structured` 或 `junit`；JUnit 在可用时使用 SAP 的公共异步 AUnit 端点，否则从 legacy 结果生成 JUnit。用于 `atc`：`legacy` 或 `structured`；`junit` 会被拒绝，因为 ATC 的 JUnit 输出尚未实现。其他动作拒绝该参数。专用 CLI 检查会自动选择其所需格式。 |
| `timeoutSeconds` | number | 否 | 用于 `unittest` 或 `atc`：执行与校验的时间预算；默认 `300`，范围 `1..3600`。超时属于证据不完整，绝不等于通过。用于 `atc_ci` / `unittest_ci`：总时间预算，默认 `600`，范围 `1..3600`。 |
| `source` | string | 否 | 当前源码（`quickfix` 和 `apply_quickfix` 必填） |
| `line` | number | 否 | 源码行号（`quickfix` 和 `apply_quickfix` 必填） |
| `column` | number | 否 | 源码列号（`quickfix` 和 `apply_quickfix` 可选，默认 `0`） |
| `proposalUri` | string | 否 | 来自 `quickfix` 响应的 quickfix 提案 URI（`apply_quickfix` 必填） |
| `proposalUserContent` | string | 否 | 来自 `quickfix` 响应的不透明提案状态（`apply_quickfix` 必填） |
| `proposalAffectedObjects` | array | 否 | quickfix 返回的可选受影响对象行。应用多对象提案时请保留每个 URI 并包含当前内容。 |
| `id` | string | 否 | 要取消的转储 ID、profiler trace ID 或已布防的 trace 请求 ID。列表类动作请省略。 |
| `detailUrl` | string | 否 | 用于 Gateway 错误详情：规范化的相对主机路径 `/sap/bc/adt/gw/errorlog/...`。绝对 URL、路径穿越、编码分隔符和非规范化编码都会被拒绝。 |
| `errorType` | string | 否 | 通过 `id` 而非 `detailUrl` 请求详情时所需的 Gateway 错误类型，例如 `Frontend Error`。 |
| `user` | string | 否 | 转储、运行时信息源或 `authorization_trace` 的 SAP 用户过滤条件 |
| `filters` | array | 否 | 仅用于转储列表：目标公开的 `{attribute, operator, values}` 条件，以 AND 组合；最多八个条件，包含 `user` |
| `authObject` | string | 否 | 用于 `authorization_trace`：过滤到单个授权对象，例如 `S_TCODE` |
| `from` | string | 否 | `dumps`/`system_messages`/`gateway_errors` 的时间下界。 |
| `to` | string | 否 | `dumps`/`system_messages`/`gateway_errors` 的时间上界。 |
| `onlyFailures` | boolean | 否 | 用于 `authorization_trace`：只返回被拒绝的检查（`RC <> 0`） |
| `maxResults` | number | 否 | 最大结果数（转储/信息源默认 50，`authorization_trace` 和 `traces` 命中列表默认 100；有安全上限） |
| `sections` | array | 否 | 详情模式下的转储章节 ID，例如 `["kap0","kap3","kap8"]`；省略则使用聚焦的默认值。 |
| `includeFullText` | boolean | 否 | 仅用于转储详情：包含完整的格式化文本块。默认 false 以限制 token 消耗。 |
| `worklistId` | string | 否 | 现有的结构化 ATC 工作列表 ID，`atc_exemption_proposal` 必填 |
| `markerId` | string | 否 | 所选检查结果的精确 `quickfixInfo`，`atc_exemption_proposal` 必填 |
| `variant` | string | 否 | ATC 检查变体名称（`atc` / `atc_ci`；`atc_variants` 的名称过滤条件） |
| `packages` | array | 否 | `atc_ci` / `unittest_ci` 的对象集合：显式的包名称（1..40 个字符）。两个列表合计最多 50 个条目。 |
| `packageTrees` | array | 否 | `atc_ci` / `unittest_ci` 的对象集合：包及其子包。 |
| `configuration` | string | 否 | `atc_ci`：可选的 ATC 配置名称。 |
| `includeReportXml` | boolean | 否 | CI 类动作：包含 XML 报告，总量上限 256 KiB（默认 false）。 |
| `failOnSeverity` | string | 否 | `atc_ci`：`error`（默认）、`warning` 或 `info` |
| `sqlOn` | boolean | 否 | 用于 `set_sql_trace_state`：`true` 布防 ST05 SQL trace，`false` 解除布防（可与 `user` 组合，过滤到单个 SAP 用户） |
| `analysis` | string | 否 | 用于 trace 详情：`hitlist`、`statements` 或 `dbAccesses` |
| `traceUser` | string | 否 | 用于 `trace_start`/`trace_requests`：被跟踪/列举其匹配执行的 SAP 用户；默认为连接用户。 |
| `processType` | string | 否 | 用于 `trace_start`：`any`、`http`（默认）、`dialog`、`batch` 或 `rfc`。 |
| `objectType` | string | 否 | 用于 `trace_start`：`any`、`url`、`transaction`、`report` 或 `functionModule`；省略时从 `processType` 推断。 |
| `maxExecutions` | number | 否 | 用于 `trace_start`：要捕获的匹配执行次数（默认 1）。 |
| `expiresHours` | number | 否 | 用于 `trace_start`：已布防请求到期前的小时数（默认 24）。 |
| `sqlTrace` | boolean | 否 | 用于 `trace_start`：捕获 SQL/数据库访问（默认 true；`dbAccesses` 分析需要它）。 |
| `aggregate` | boolean | 否 | 用于 `trace_start`：聚合捕获的 trace（默认 true）。 |
| `description` | string | 否 | 已布防 trace 请求的可选标签。 |

**动作：**

- **`syntax`** —— 在一次检查请求中检查显式的 `objects` 列表（非活动版本会为每个程序额外增加一次元数据读取；参见[批量语法检查](#check-several-objects-for-syntax-errors)）。对于单个对象，请优先使用 [SAPRead 语法检查](#read-only-syntax-checks)。`version` 默认为 active；inactive 检查的是已保存的草稿。对单个对象而言，可选的 `source` 会检查未保存的文本而不写入。返回带行号、列号和消息的错误/警告；`checked:false` 表示未执行校验。
- **`unittest`** —— 为单个 `CLAS`、`PROG` 或 `FUGR`，或为整个 `DEVC` 包运行 ABAP 单元测试，最大风险等级固定为 **harmless**（`dangerous=false`、`critical=false`），并启用全部三种时长类别。包范围默认精确匹配；`includeSubpackages=true` 明确包含子树。原生 JUnit 使用 SAP 的包对象集合；legacy、覆盖率和佐证运行则使用解析出的可执行根。ARC-1 会在运行前后读取包成员和活动源码。成员/源码发生变化、源码不可读、对象 URI 无效以及 1,000 行的包搜索上限都属于证据不完整，绝不等于通过。返回按测试类/方法划分的结果，含状态、警告消息和执行时间。风险等级被拒绝属于跳过/证据不完整，而不是测试通过。传入 `coverage=true` 还会通过第二次到覆盖度测量端点的 ADT 往返返回 **语句 / 分支 / 过程** 覆盖率（各自为 `{executed, total, percent}`）以及 **`methodsBelowFull`** —— 语句覆盖率低于 100% 的方法，最差的排在前面 —— 输出变为 `{tests, coverage}`。这是尽力而为的结果 —— 如果覆盖度端点不可用，测试仍会返回并附带 `coverageNote`。使用 `resultFormat="structured"` 可获得明确的结果/完整性证据，使用 `resultFormat="junit"` 可获得原生/生成的 JUnit；后者仍会将公共端点结果与一次 harmless 的 legacy 运行做对账，以免缺失的风险警告把结果染成绿色。
- **`unittest_ci`** —— 面向显式包/包树的单目标 CI 适配器。在一个截止时间内，对每个包运行现有的仅 harmless 的原生 AUnit API，并加上 legacy 与活动源码对账。空结果集、全跳过、缺失测试或其他不完整的证据都会设置 `fail:true` 和 `status:"incomplete"`；失败也会设置 `fail:true`。返回总数和逐包结果。没有危险测试或失败绕过开关。需要 API 可用性和常规的 ADT 源码访问权限。使用已配置的 SAP 身份；BTP API 授权可能需要 `SAP_COM_0735`。
- **`atc`** —— 运行 ATC（ABAP Test Cockpit）检查。返回检查结果，含优先级、检查标题、消息、URI、行号，以及 quickfix 元数据（`quickfixInfo`、`hasQuickfix`）。可选的 `variant` 参数用于自定义检查变体。**请省略它 —— ARC-1 会绑定系统配置的检查变体**（来自 ATC customizing 的 `systemCheckVariant`）—— SAP 本身会把空的 `checkVariant` 映射到字面名为 `DEFAULT` 的 Code Inspector 变体，这通常不是系统实际配置的变体。未知的 `variant` 名称会被**拒绝**，而不是被静默替换（否则 SAP 会运行 `DEFAULT` 且仍返回 HTTP 200）。`resultFormat="structured"` 会报告实际绑定的变体以及 `variantSource`（`requested` \| `systemDefault` \| `sapFallback`，最后者表示 `/atc/customizing` 不可用）。在提供异步 ATC 运行的系统上，ARC-1 会沿 SAP 的运行状态资源等待到 `Completed` 再取回工作列表；无法识别的非失败状态会继续轮询，而不会被误判为终态失败。较旧的同步系统会退回到在完整工作列表响应上静默十秒的间隔，并排除 SAP 易变的根时间戳，因此同步回退的正常收敛大约多花十秒。不安全或缺失的异步状态位置绝不会被跟随；ARC-1 会改为保留任何已收敛的工作列表检查结果，但仍标记结果为不完整。失败和超时路径出于同样原因会做最后一次尽力而为的工作列表读取。结构化结果会把成功的生命周期证据标识为 `completionEvidence`（`asyncRunCompleted` \| `legacyWorklistSettled`），并暴露 `runStatus`。同步的 `<worklistRun>` 正文可以提供具名的信息性 `findingStatistics`（`errors`、`warnings`、`infos`、`total`）以及 `runInfos`；现代的异步 HTTP 201 响应正文为空，因此这些字段为 `null` 和 `[]`。已废弃的 `expectedFindingCount` 字段仍作为 `findingStatistics.total` 的别名保留以兼容响应，但它不驱动 `truncated` 或 `complete`。`truncated` 为兼容性而保留，在 SAP 暴露独立可靠的截断信号之前始终为 `false`。`variantSource` 也可能是 `"requestedUnverified"`，表示你指定了某个变体但变体列表不可达，ARC-1 因而无法确认 SAP 是否遵守了该变体。默认（非 `structured`）载荷包含 `findings`、`variant` 和 `variantSource`；不完整的默认结果是以错误形式返回的，其 JSON 正文仍包含任何已找回的检查结果。当自动化必须区分完整运行与缺失/错误的对象集合完整性标记、零对象结果、格式错误的对象/检查结果证据、被取消/超时的运行，或尚未收敛的 legacy 工作列表时，请使用 `resultFormat="structured"`。
- **`atc_ci`** —— 单目标 ATC CI API（`/sap/bc/adt/api/atc/runs`）。在启动前会探测可用性，并校验每个选定的包以及非空的选择。默认变体为 `ABAP_CLOUD_DEVELOPMENT_DEFAULT`；请设置目标上可用的变体。按 `failOnSeverity`（默认 error）评估所有 Checkstyle 检查结果，最多返回 200 条并附带 `truncated`。只有在校验选择之后，空但有效的 Checkstyle 才算通过。本地超时返回不完整证据，并附带运行路径和最后的状态/进度；重试前请先查看已有的运行。API 可达并不能证明后台作业能启动。BTP 授权可能需要 `SAP_COM_0901`。ARC-1 在 BTP ABAP Environment 上支持该 CI 服务；已知的本地部署目标会在发出任何 SAP 请求之前被拒绝。测试过的 816 部署从未调度其请求的运行；758 在一次短暂检查中也一直处于 `Not Yet Started`。请在该系统上用 `atc`、`type="DEVC"` 检查包，它包含子包。如果系统类型未知且运行在 60 秒内始终处于 `Not Yet Started`，ARC-1 会返回 `incomplete` 并给出该提示。已知的 BTP 目标以及已有进展的运行会保留完整超时。请先查看保留的运行再启动另一个；ARC-1 不会取消它。当检测不可用时，`SAP_SYSTEM_TYPE=btp` 可显式选择 BTP 行为。

两个 CI 动作都不包含在 multi-target 模式中。软件组件的选择要推迟到其范围和完整性可被验证之后。`includeReportXml=true` 只在 256 KiB 总上限内包含 XML（默认 false）：`atc_ci.reportXml` 或 `unittest_ci.results[].reportXml`；更大的报告会明确省略，但保留结果路径。这些动作使用常规的 ARC-1 认证/发现/CSRF，不提供通信用户绕过。本实现尚未验证 BTP 通信安排（communication arrangement）的完成情况。

- **ATC 对象批量** —— `objects` 对所选对象使用一个原生工作列表。如果已完成的运行遗漏了某些对象，ARC-1 会尝试再发一个只包含这些对象的批次，使用相同的已确认变体、SAP 身份和原始超时。在 legacy 系统上，如果剩余时间不足以覆盖最短的十秒收敛窗口，则跳过校验。失败、格式错误、超时或变体未确认的运行不会触发该校验。首次运行的检查结果在校验失败时依然保留。不会进行逐对象重试，也不会自动分块。20 条的上限在去重之前适用；更大的选择必须显式拆分。DDIC 的 `TABL`、`DTEL` 和 `DOMA` 使用 ATC 的 R3TR 对象引用，因此表和结构的选择不需要编辑器/子类型查找，也不依赖 `/ddic/tables` 的可用性。SAP 在某个检查变体下仍可能遗漏活动的 DDIC 对象；这些仍属未知/不完整。`FUNC` 和 `INCL` 不在批量契约范围内；`DEVC` 仍可通过现有的单对象/包调用使用。

  批量响应始终包含 `complete`、有序的 `coverage`、扁平的 `findings` 和独立的 `runs` 元数据。每个 coverage 条目包含规范的 `type`、`name`、输入 `uri`、`status`（`reported` 或 `notReported`）、可为空的 `findingCount` 以及 `worklistId`。缺失的记录意味着**未知**，而不是干净，也不是该对象不存在的证据。只有在完整运行中来自唯一对象记录的零值才会被报告。检查结果携带其所属的 `object`（`type` 和 `name`）和 `worklistId`，包括定位在类 include 中的检查结果。检查结果的 `uri` 仍是其实际源码位置；请求的对象根 URI 可在 coverage 中获取。属于其他受支持根标识的检查结果（包括首次运行中重复的对象）不计入该运行的批量贡献。落在受支持根类型之外的记录（例如函数模块和 include）可能属于被请求的容器：ARC-1 会保留它们的检查结果并把该运行标记为不完整、覆盖计数未知，而不是猜测归属或报告该容器干净。每次运行的总数描述整个返回的工作列表，`excludedFindingCount` 只记录实际被排除的检查结果。未分配、无归属或自相矛盾的证据仍属不完整。`requestedObjectCount` 包含重复项；`uniqueObjectCount` 和 `reportedObjectCount` 不包含。`verificationAttempted` 记录是否尝试了第二次运行。两次运行观测到的是不同的执行时刻，因此检查期间请保持源码稳定；这不是原子快照。默认/legacy 的不完整批量会返回工具错误；结构化调用方必须先检查 `complete === true`，再评估检查结果优先级。现有的单对象输出保持不变。通用 CLI 通过 `arc1-cli call SAPDiagnose --json batch.json` 接受同样的 JSON。

- **`atc_exemption_proposal`** —— 基于 SAP_BASIS 758 或 816 上一次已完成的单对象本地 ATC 运行，准备一份豁免提案。请通过同一个 ARC-1 进程用 `resultFormat="structured"` 运行 `atc`。使用其现有的 `worklistId` 和所选检查结果的 `quickfixInfo` 作为 `markerId`。ARC-1 最多保留 256 条近期已完成运行的关联，不持久化检查结果或标记。重启之后、被路由到不同副本之后，或关联被逐出之后，请重复执行结构化 ATC。HTTP 调用需要认证。OIDC 调用方可以用同一签发方和同一主体刷新令牌。其他 HTTP 调用方使用同一个已验证的凭据。SAP 自身的授权规则仍然适用。结果报告 `available`、`sapStatus`、受影响对象，以及 SAP 提供提案时的包和限制选项。豁免申请、审批和已存储对象的访问是彼此独立的 SAP 操作。集中/委管模式、BTP 和 multi-target 不在此动作覆盖范围内。
- **`atc_variants`** —— 列出本系统提供的 ATC 检查变体，以及系统默认变体（即未传 `variant` 时 `atc` 绑定的那个）。只读。`variant` 参数同时充当可选的名称过滤条件（`*` = 全部；例如 `variant="ABAP_CLOUD*"`）。返回 `{ systemDefault, filter, count, variants: [{ name, description }] }`。用它来发现传给 `action="atc"` 的确切 `variant` 字符串。
- **`cds_testcases`** —— 获取 SAP 为某个 CDS 实体推荐的 ABAP Unit 测试用例（CDS Test Double Framework）。需要 `name`（CDS 实体 / DDLS 源名称；不需要 `type`）。每个可测试语义返回一条建议 —— 整个视图（`semanticType: "NONE"`）、每个计算字段（`"CALCULATION"` + `calculatedField`），以及 `"CAST"`/`"JOIN"`/`"CASE"` 表达式 —— 每条都带建议的 `testMethod` 名称和 `description`，外加用于搭建 `cl_cds_test_environment` 测试类的 `hint`。**只读。** 仅在 **SAP_BASIS 8.16+（ABAP Platform 2025 / S/4HANA 2025）** 上可用 —— 受发现机制控制，因此较旧的 release 会返回明确的「需要 8.16+」提示。AI 驱动的测试数据/测试方法*生成*（Joule for Developers）有意**不**暴露。

- **服务端驱动类型：** 语法/ATC 以及传输检查/历史使用已注册的 URL；ATC 可能仍不完整。ABAP Unit 和 ATC 批量会拒绝这些类型。`object_state` 在能够验证版本标识之前拒绝这些类型。

- **`object_state`** —— 比较单个对象的活动与非活动源码版本。对于 `CLAS`，ARC-1 会检查主源码、定义、实现、宏和 testclasses include（每个类最多 10 个并行读取；大量扫描类时改为顺序调用）。返回 ETag、字节长度、SHA-256 哈希和差异标记，而不返回完整源码。适用于诊断活动类与非活动类 include 不一致导致的激活失败。服务端驱动类型会被拒绝，因为 SAP 可能用一个版本替换另一个；仅凭哈希相同无法证明版本标识。对这些类型请使用带显式 `version` 的 `SAPRead`。
- **`quickfix`** —— 为特定源码位置获取 SAP quickfix 提案（`name`、`type`、`source`、`line`、可选的 `column`）。类/接口必须已存在于 SAP；不要求激活，也不要求保存所提供的编辑。返回包含 `uri`、`type`、`name`、`description`、`userContent` 的提案条目。
- **`apply_quickfix`** —— 应用一个提案（`proposalUri` + `proposalUserContent`）并返回文本增量（范围 + 替换内容）。该类/接口必须仍然存在。请保留返回的空白字符，审查受影响对象，并对编辑后的缓冲区做语法检查：SAP 可能建议不完整的类型。这不会写入源码；请用 `SAPWrite` 持久化。
- **`dumps`** —— 列出短转储（ST22），最新优先，支持 `user`、`from`、`to`、`maxResults` 和可选的类型化 `filters`。带 `id` 时：读取完整详情，包括错误类型、异常、程序、调用栈和格式化输出；详情模式下拒绝使用 filters。SAP_BASIS 7.50 没有 ADT 转储详情资源：在该版本上，详情就是来自 SAP 转储信息源的摘要（头部、发生了什么、错误分析、终止点、源码摘录、活动调用），标记为 `origin: "feed-summary"`，默认整体返回。该信息源在 7.50 上只覆盖最近 24 小时；变量值和更早的转储仍留在 ST22 中。低于 7.53 的版本可能适用该限制（其时间窗已在 7.50 上验证）。超出该范围的请求会在未变的 JSON 数组之后附带第二个文本块，给出按 SAP 时钟推算的有效起始时间。在那里空列表也可能意味着缺少 ST22 授权。
- **`feed_schema`** —— 可选地发现支持的转储属性/操作符；仅接受 `action`。已知过滤条件可以直接调用。
- **`traces`** —— 列出 ABAP profiler trace。不带 `id`：返回 trace 列表，含状态、运行时长（µs）和 `isAggregated`。带 `id` + `analysis`：`hitlist` = 带命中次数和毛/净时间（µs）的热点，按 SAP 的净时间排序取前 100 条（`maxResults` 最大 5000 可返回更多）；`statements` = 调用序列，仅适用于非聚合的 trace（在 7.50–8.16 上观察到：SAP 会略去耗时 0 µs 的调用，且这些行不带 `hitCount`，因此请从 `hitlist` 获取调用次数）；`dbAccesses` = 带访问次数、缓冲命中次数、访问时间（µs）和调用程序的表。
  每次 `statements` 读取的解码响应字节预算为 4 MiB，包含所有尝试和重试。若读取超出预算，请改用 `hitlist` 查找热点，或在 SAP ADT 中打开调用序列。
- **`trace_start`** —— 为下一次匹配执行布防一个 ABAP profiler 请求。默认为连接用户发起的下一个 HTTP 请求，并开启 SQL 捕获。这会改变 SAP 的 trace 请求状态，需要 `write` scope 且 `SAP_ALLOW_WRITES=true`；复现负载后，通过 `traces` 读取结果。
  捕获上限在 `aggregate=false` 时为 256 KB，使用默认聚合时为 100 KB。
- **`trace_requests`** —— 列出已布防的 profiler 请求，可选按 `traceUser` 过滤。只读。
- **`trace_cancel`** —— 按 `id` 取消一个已布防的 profiler 请求。会修改数据；需要 `write` scope 且 `SAP_ALLOW_WRITES=true`。
- **`system_messages`** —— 列出 SM02 系统消息，可选使用 `from`/`to`、`user` 和 `maxResults` 信息源过滤条件。只读。
- **`gateway_errors`** —— 列出本地部署的 `/IWFND/ERROR_LOG` 条目；使用返回的规范化 `detailUrl` 请求详情，或使用 `id` 加 `errorType`。只读。
- **`odata_perf`** —— 诊断 Fiori/OData 请求*为何*缓慢。传入 `url`（应用中 Network 标签页里相对主机的 OData 路径）；ARC-1 会带上 `?sap-statistics=true` 对其执行 GET 请求并用挂钟计时器计量，然后返回服务端的时间分解（`gwtotal`、`gwapp`、`gwappdb` = 数据库时间、`gwfw`/`gwhub` = 框架、`icfauth` = 认证），以及一个 `verdict`，把你引导到占主导的成本项（`db` → 检查 CDS 查询 / `cds_sql` / ST05；`app` → ABAP profiler `traces`；`framework` → 元数据/首次调用；`auth` → ICF/DCL）。只读 GET；像数据预览一样受开关控制（`SAP_ALLOW_DATA_PREVIEW`）。该 OData 服务必须位于 ARC-1 所连接的同一 SAP 主机上。较旧的 release（例如 NW 7.50）可能只报告一个 `gwhub` 总数而没有逐组件分解 → verdict 会如实说明，而不是猜测。
- **`authorization_trace`** —— 从 `SUAUTHVALTRC` 读取长期的本地部署 **STUSERTRACE** 跟踪，通过 `TOBJ` 解码位置字段的值，并返回用户、应用程序、授权对象、结果码、被检查的值、ABAP 代码位置和首次出现的时间戳。可选的 `user`、`authObject`、`onlyFailures` 和 `maxResults` 可缩小读取范围；在有上限的结果集内，条目按最新优先排序。需要 `data` scope、`SAP_ALLOW_DATA_PREVIEW=true`，以及对 `SUAUTHVALTRC` 和 `TOBJ` 的 SAP 表读取授权；绝不需要自由 SQL。这不是 SU53 的实时最近失败缓冲区：它只包含启用 `auth/auth_user_trace` 期间记录的检查，ARC-1 也无法切换该 profile 参数。因此每次响应都报告 `traceState.status="unknown"`，并警告已持久化的行并不能证明跟踪当前处于活动状态；空响应还会附带 RZ11/profile 激活指引。请在 RZ11 中确认当前值：`N` 表示未激活，`F` 表示只记录 STUSERTRACE 中维护的过滤条件（推荐；至少需要一个过滤条件），`Y` 表示记录所有用户/应用程序类型。RZ11 的动态修改在重启前一直有效；当所有应用服务器实例都必须参与时，请选择 **Change on All Servers**，并通过已批准的 Basis profile 工作流维护 `DEFAULT.PFL` 以获得持久设置。ABAP Cloud 用户应使用 *Display Authorization Trace* Fiori 应用。
- **`cds_sql`** —— 显示 CDS 视图编译出的原生 SQL（ADT 的 "Show SQL Create Statement"）。传入 `name`（CDS DDL 源 / DDLS，例如 `I_CURRENCY`）。返回 `CREATE VIEW` 语句 —— 即慢速实体背后的联接/扫描。只读。已在 NW 7.50、S/4HANA 2023（758）和 ABAP Platform 2025（816）上验证；在 7.50 上该语句是经典的 DB `VIEW`。
- **`sql_trace_state`** —— 读取当前的 ST05 trace 状态（按应用服务器分别列出 SQL/缓冲区/入队/RFC/HTTP/APC/AMC/认证的开或关，以及当前过滤条件）。只读。
- **`set_sql_trace_state`** —— 布防或解除布防 ST05 SQL trace。需要 `sqlOn`（`true` = 布防，`false` = 解除布防）；可选的 `user` 把 trace 过滤到单个 SAP 用户。会修改服务器 trace 状态 → 需要 `SAP_ALLOW_WRITES`。工作流：布防 → 复现慢请求 → 用 `sql_trace_directory` 获取记录查看器链接。
- **`sql_trace_directory`** —— 返回在哪里读取记录下来的 SQL。ADT 没有 SQL 记录端点；SAP 通过 `/st05/trace/directory` 返回 **Technical Monitoring Cockpit 的 "SQL Trace Analysis" 深层链接** —— ARC-1 返回该 URL（在浏览器中打开；需要 `/sap/bc/stmc` SICF 服务处于活动状态）。只读。*（更丰富的 ADT 原生记录读取器是 ABAP Cross Trace API —— 计划中的后续工作。）*

**示例：**
```
SAPDiagnose(action="syntax", type="CLAS", name="ZCL_ORDER")
SAPDiagnose(action="unittest", type="CLAS", name="ZCL_ORDER")
SAPDiagnose(action="unittest", type="CLAS", name="ZCL_ORDER", coverage=true, resultFormat="structured")
SAPDiagnose(action="unittest", type="DEVC", name="ZORDER", resultFormat="structured")
SAPDiagnose(action="unittest", type="DEVC", name="ZORDER", includeSubpackages=true, resultFormat="junit")
SAPDiagnose(action="unittest_ci", packages=["ZFOO"], includeReportXml=true)
SAPDiagnose(action="atc", type="PROG", name="ZTEST_REPORT", variant="DEFAULT", resultFormat="structured")
SAPDiagnose(action="atc", objects=[{type:"CLAS",name:"ZCL_ORDER"},{type:"INTF",name:"ZIF_ORDER"}])
// DDIC selection example: choose an applicable variant and inspect complete/coverage; omitted objects stay unknown.
SAPDiagnose(action="atc", objects=[{type:"TABL",name:"ZORDER"},{type:"DTEL",name:"ZORDER_ID"},{type:"DOMA",name:"ZORDER_ID"}], resultFormat="structured")
SAPDiagnose(action="atc_exemption_proposal", worklistId="<worklist-id>", markerId="<finding-quickfixInfo>")
SAPDiagnose(action="atc_ci", packages=["ZFOO"], failOnSeverity="error", timeoutSeconds=600)
SAPDiagnose(action="cds_testcases", name="I_CURRENCY")              — SAP-suggested unit-test cases for a CDS view (8.16+)
SAPDiagnose(action="object_state", type="CLAS", name="ZBP_DM_PROJECT")
SAPDiagnose(action="quickfix", type="CLAS", name="ZCL_ORDER", source="<current_source>", line=42, column=1)
SAPDiagnose(action="apply_quickfix", type="CLAS", name="ZCL_ORDER", source="<current_source>", line=42, column=1, proposalUri="/sap/bc/adt/quickfixes/...", proposalUserContent="<opaque_state>")
SAPDiagnose(action="dumps")
SAPDiagnose(action="dumps", user="DEVELOPER", maxResults=10)
SAPDiagnose(action="dumps", from="2026-09-15", to="2026-09-20T23:59:59Z")
SAPDiagnose(action="dumps", maxResults=500)  # SAP serves 100 per request; ARC-1 pages the rest
SAPDiagnose(action="dumps", id="20260409_123456_DUMP_ID")
SAPDiagnose(action="traces")
SAPDiagnose(action="traces", id="TRACE123", analysis="hitlist")
SAPDiagnose(action="traces", id="TRACE123", analysis="dbAccesses")
SAPDiagnose(action="trace_start", processType="http", objectType="url", maxExecutions=1, description="Reproduce slow OData")
SAPDiagnose(action="trace_requests", traceUser="DEVELOPER")
SAPDiagnose(action="trace_cancel", id="REQUEST123")
SAPDiagnose(action="system_messages", maxResults=20)
SAPDiagnose(action="gateway_errors", maxResults=20)
SAPDiagnose(action="odata_perf", url="/sap/opu/odata4/sap/zui_mup/.../SerialNumbers?$filter=...")  — where did the time go (DB vs ABAP vs framework)
SAPDiagnose(action="authorization_trace", user="AUTH_TEST", onlyFailures=true, maxResults=20) — denied STUSERTRACE checks (on-prem; data-preview gated)
SAPDiagnose(action="cds_sql", name="I_CURRENCY")                    — the native SQL CREATE VIEW behind a CDS entity
SAPDiagnose(action="sql_trace_state")                               — is the ST05 SQL trace on? for whom?
SAPDiagnose(action="set_sql_trace_state", sqlOn=true, user="DEVELOPER") — arm the SQL trace for one user (needs SAP_ALLOW_WRITES)
SAPDiagnose(action="sql_trace_directory")                           — get SAP's SQL Trace Analysis deep-link to read the records
```

