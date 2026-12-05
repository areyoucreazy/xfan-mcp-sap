# 扩展（自定义工具）

ARC-1 是**可扩展的**：你可以给自己的 ARC-1 实例添加自定义的 `Custom_*` 工具，**无需
fork**——它们复用 ARC-1 已认证的 SAP 客户端、它的安全上限、scope 策略、审计，
以及按用户的主体传播。这就是 FEAT-61 扩展框架。

!!! info "实验性"
    扩展 API（`arc-1/public`）是 **`@experimental`**——它可能在任何版本中发生变化。插件
    声明一个整数的 `apiVersion` 作为兼容性熔断点。目前还没有 semver 保证。

- **可运行的示例：** [`arc-mcp/arc-1-extension-sample`](https://github.com/arc-mcp/arc-1-extension-sample)——ADT + OData 读取、一个 manifest 工具、受控的类/报表执行、一次 OData 写入，以及一个完整的 LISA 自定义 ICF 集成，**全部在 S/4HANA 上实时验证过**。
- **引导式配置：** **`create-arc1-extension`** skill（`.claude/skills/create-arc1-extension/`）会引导你完成各个决策、搭好插件脚手架，并指出针对你的用例的安全影响。
- **设计：** `docs/research/2026-06-17-extension-framework-spec.md`（规格）+ `extension-framework-deep-research.md`（论证）。

---

## 你可以做什么

每一行都指向[示例仓库](https://github.com/arc-mcp/arc-1-extension-sample)中一个可运行、已实时验证的工具：

| 用例 | 做法 | 示例工具 |
|---|---|---|
| **省 token 的读取包装**——把一次 SAP 读取暴露为一个聚焦的工具 | manifest 层（无需代码）或 `ctx.http.get` | `Custom_ReadProgram`（manifest）、`Custom_ProgramLineCount` |
| **自定义诊断**——SM37 作业、SLG1 / 应用日志、网关日志、ST22 dump | 包装相应的 ADT/OData/ICF 读取 | （`Custom_ProgramLineCount` 的模式） |
| **业务数据读/写**——查询或创建 OData 服务中的实体 | `ctx.http.get` / `ctx.http.post` | `Custom_QuerySalesOrders`、`Custom_CreateSalesOrder` |
| **驱动自定义 ABAP HTTP 服务**——例如用 [LISA](https://github.com/ClementRingot/LISA) 做翻译管理 | 受控的 `ctx.http.post` 到 `/sap/bc/http/sap/<service>` | `Custom_ListLanguages` / `GetTranslation` / `SetTranslation` |
| **运行临时 ABAP**——执行一个控制台类或经典报表并返回其输出 | `ctx.run.classRun` / `ctx.run.programRun` | `Custom_RunClass` / `Custom_RunReport` |

写入和执行**默认关闭**，需按部署逐个启用（见[安全与角色](#安全与角色按用例)）；ADT **对象**写入（CLAS/DDLS/…）仍是 v2 的事项。

---

## 扩展还是独立服务器？

这是第一个决定。扩展**在进程内运行**，并通过 **HTTP** 与 ARC-1 所连接的**同一个 SAP 系统**通信。

| 你的工具要对接… | 应当构建… |
|---|---|
| 通过 HTTP 对接**同一个 SAP 系统**——ADT、OData 或自定义 ICF/REST 服务 | **扩展**（本页） |
| **不同的 SAP 产品**（Cloud ALM、BTP 服务、BW、HANA、Datasphere、SuccessFactors） | **独立的 MCP 服务器**（基于 BTP 认证模块） |
| **非 HTTP 协议**（原生 RFC、SAP GUI 脚本） | **独立的 MCP 服务器** |

扩展绝不附带 ABAP——它们调用的任何自定义端点都必须已存在于 SAP 系统上。

---

## 两个层

| 层 | 你要写什么 | 何时使用 |
|---|---|---|
| **代码**（`defineTool`，TypeScript） | 一个处理函数 | 你需要逻辑、响应塑形或多次读取时 |
| **Manifest**（`*.tool.json`，无需代码） | 一个声明 `input → 一次 GET` 的 JSON 文件 | 你只是包装一个**读取**端点时 |

两者都会产生一个 `Custom_*` 工具，门控方式完全相同。

!!! warning "读取是开放的；写入有门控且需显式启用"
    `ctx.http` 始终允许 **`GET`/`HEAD`**。**写入**（`POST`/`PUT`/`DELETE`）**仅允许**到
    **非 ADT 路径**（OData/ICF），且**仅**在默认关闭的显式启用开关 `SAP_ALLOW_PLUGIN_RAW_WRITES`
    之后（见[写入](#写入非-adtodataicf)）。对 **`/sap/bc/adt/…` 对象端点的写入一律
    被拒绝**——它们需要 `SAP_ALLOWED_PACKAGES` 强制执行，而裸路径无法提供这一点；那要等
    v2 中感知包的 `ctx.write` 词汇表。另一个特权面是**执行 ABAP 类或报表**
    （`ctx.run`，见下文）。Manifest 工具仅限 GET。

---

## 快速上手

克隆示例并改造它：

```sh
git clone https://github.com/arc-mcp/arc-1-extension-sample
cd arc-1-extension-sample

# Build against the published ARC-1 peer dependency
npm install
npm run build

# load into an ARC-1 instance…
ARC1_PLUGINS="$PWD/dist/index.js" npx arc-1@latest  # stdio; uses your SAP connection settings
# …or drive one call (args are --json, never positional):
ARC1_PLUGINS="$PWD/dist/index.js" npx --package=arc-1@latest arc1-cli call Custom_ProgramLineCount --json '{"name":"RSPARAM"}'
```

`ARC1_PLUGINS` 是一份**绝对路径**的 CSV 列表。每一项要么是一个 `.js` 代码插件（指向构建后的模块，例如 `dist/index.js`），要么是一个裸的 `*.tool.json` manifest。加载是**快速失败**的——插件格式错误或名称冲突都会导致服务器拒绝启动。

---

## 插件契约

### 代码层

```ts
import { z } from 'zod';
import { defineTool, OperationType } from 'arc-1/public';

export default defineTool({
  name: 'Custom_ProgramLineCount',          // MUST start with Custom_ (reserved namespace)
  description: 'Report the line count of an ABAP program.',
  schema: z.object({ name: z.string().min(1).max(40) }),
  policy: { scope: 'read', opType: OperationType.Read },   // declared capability — see Security below
  async handler(args, ctx) {
    const res = await ctx.http.get(`/sap/bc/adt/programs/programs/${encodeURIComponent((args as { name: string }).name)}/source/main`,
      { Accept: 'text/plain' });
    return { content: [{ type: 'text', text: `${res.body.split('\n').length} lines` }] };
  },
});
```

一个 `Plugin` 默认导出收集工具 + manifest：

```ts
export default { name: 'my-ext', version: '0.1.0', apiVersion: 1, tools: [...], manifests: ['manifests/Custom_X.tool.json'] } satisfies Plugin;
```

### Manifest 层

```json
{
  "name": "Custom_ReadProgram",
  "description": "Read an ABAP program's source.",
  "scope": "read",
  "inputSchema": { "type": "object", "additionalProperties": false,
    "required": ["name"], "properties": { "name": { "type": "string", "pattern": "^[A-Za-z0-9_/]{1,40}$" } } },
  "request": { "method": "GET", "path": "/sap/bc/adt/programs/programs/{name}/source/main",
    "pathParams": { "name": "$.name" }, "accept": "text/plain" },
  "response": { "maxBytes": 50000 }
}
```

v1 manifest 是**只读 GET**：`additionalProperties:false` 是必需的，`path` 是一个**不含主机**的模板，
路径参数会被百分号编码（可防止路径穿越）。

---

## 调用 SAP API

一切都通过 **`ctx.http`**——这是 ARC-1 已认证客户端之上的一个**受控**包装器
（`GET`/`HEAD` 始终允许；`POST`/`PUT`/`DELETE` 仅在裸写显式启用后才允许发往**非 ADT**
路径——见[写入](#写入非-adtodataicf)）。它可以访问所连接系统上的**任意 SAP 路径**，
认证、CSRF、cookie、按用户 PP 和会话都由它为你处理：

| API | 示例 |
|---|---|
| ADT | `ctx.http.get('/sap/bc/adt/programs/programs/ZFOO/source/main')` |
| OData | `ctx.http.get('/sap/opu/odata/sap/ZSVC/EntitySet?$filter=…')`（调用方 `Accept: application/json`） |
| 自定义 ICF/REST | `ctx.http.get('/sap/bc/http/sap/zmyservice')`（端点必须已存在） |

裸客户端**绝不**暴露——`ctx.client` 只提供高层读取方法；它的 `.http`/`.safety`
逃生口在**运行时**被阻断（一次 `(ctx.client as any).http` 转换会得到 `undefined`），而不只是
被类型隐藏。

!!! warning "OData/ICF 的特殊之处"
    即使服务出现在目录中，也**必须在 `/IWFND` 中被激活**（403 *"No service
    found"* 表示它已注册但未激活）。

---

## 写入（非 ADT，OData/ICF）

代码层工具可以用
`ctx.http.post` / `put` / `delete` 向 SAP 的 **OData 服务**或**自定义 ICF 端点**
**写入**——同一个受控客户端，CSRF 会自动获取并附加。
这正是包装自定义写入服务的方式（例如一个向 `/sap/bc/http/sap/your_service` POST 的翻译设置器）：

```ts
export default defineTool({
  name: 'Custom_SetSomething',
  description: 'Write via a custom OData/ICF service.',
  schema: z.object({ id: z.string(), value: z.string() }),
  policy: { scope: 'write', opType: OperationType.Update },   // a write verb needs write scope
  async handler(args, ctx) {
    const a = args as { id: string; value: string };
    const res = await ctx.http.post('/sap/bc/http/sap/your_service', JSON.stringify(a), 'application/json',
      { Accept: 'application/json' });
    return { content: [{ type: 'text', text: `HTTP ${res.statusCode}\n${res.body}` }] };
  },
});
```

除非**全部**满足，否则会以 `AdtSafetyError` 拒绝：

| 门控 | 原因 |
|---|---|
| `SAP_ALLOW_PLUGIN_RAW_WRITES=true` | 专门的显式启用（默认关闭）——裸写不受 `SAP_ALLOWED_PACKAGES` 约束（OData/ICF 路径里没有 ABAP 包），所以要由管理员显式选择加入 |
| `SAP_ALLOW_WRITES=true` | 服务器写入上限（`checkOperation`） |
| 工具声明 `scope: 'write'` | POST→Create / PUT→Update / DELETE→Delete 都需要 `write` |
| 路径**不在** `/sap/bc/adt/` 之下 | ADT 对象写入需要包强制执行 → 一律拒绝；那类请用（v2 的）`ctx.write` 词汇表 |

!!! note "在这里 `SAP_ALLOWED_PACKAGES` 管什么、不管什么"
    包白名单门控的是 **ADT 对象**写入。它**不**适用于 OData/ICF 路径（那里
    没有 ABAP 包）——那些写入由显式启用开关 + `allowWrites` + scope +
    服务自身的 SAP 端授权（+ BTP 上的 Cloud Connector 资源白名单）来门控。
    自定义服务的 ABAP handler 自行负责其加锁/传输。

`ctx.http.post`、`ctx.run.classRun` 和 `ctx.run.programRun` 不会在遇到瞬时的 429/503 或数据库连接错误后
自动重发请求。网络失败或 429/5xx 会让完成状态**未被确认**：重试该工具之前，
请先检查服务的结果或业务状态。认证、任何 **403**（被视为可能的 CSRF 过期）以及内容协商
仍可重发请求；这不是恰好一次的保证。GET、PUT 和 DELETE 保持其现有的
重试行为。如果你的插件捕获了错误，请重新抛出原始错误，以便 ARC-1 渲染这段
指引，或显式处理 `error.pluginPostOutcome === 'unknown'`；只返回 `error.message`
会丢掉完成状态的警告。

### 参数化服务与只读 POST

对于读取，请优先使用受支持的 [OData function](https://docs.oasis-open.org/odata/odata/v4.01/odata-v4.01-part1-protocol.html#sec_Functions)
或经 SAP 所有者评审过的只读 ICF GET 端点。这些今天用 `ctx.http.get` 就能用，
无需启用写入；只通过 POST 暴露的服务则需要改动后端。业务数据
工具应声明 `data` scope；裸 GET 并不强制数据预览/SQL 开关（见
[运行时门控](#安全与角色按用例)）。

没有 `ctx.run.callFunction`，也没有 `ctx.http.postRead`。所有裸 POST 都受上述
写入门控约束，包括专门的只读端点，例如示例中的 LISA 翻译读取。不要
仅仅为了让它们能工作就在只读部署上启用写入。在共享的 SOAP 或 `$batch` 端点上，
URL 例外无法区分读/写正文；一个专门的只读端点在其语义和请求契约验证通过后，
就是 [FEAT-77](roadmap.md#feat-77) 的候选。

对于 SOAP，请使用经 SAP 所有者批准的服务及其配置好的 **binding WSDL**，
在经评审的插件代码中固定操作和端点。不要引入已废弃的通用 SOAP
6.20 dispatcher 作为新的集成。见 [SAP 生命周期指引](https://help.sap.com/docs/SAP_NETWEAVER_740/f1cccec432514a3181f2852f2b91d306/c84cb8db0b3b43908ae4e987f3a3ade5.html)
和 [binding WSDL 指引](https://help.sap.com/docs/SUPPORT_CONTENT/abapconn/3354079866.html)。

ADT **对象**的创建/更新/删除（CLAS、DDLS、…）仍留在路线图上，等待感知包的 v2
`ctx.write` 词汇表——见 `docs/research/2026-06-17-extension-framework-v2-spec.md`。

---

## 执行 ABAP（类和报表）

报表/类执行和直接 RFC 集成属于扩展范畴，正如
[ADR-0009](https://github.com/arc-mcp/arc-1/blob/main/docs/adr/0009-abap-execution-and-rfc-belong-in-extensions.md) 所定义。

`ctx.run` 暴露两个具名的执行操作：

- **`classRun(name)`** 运行一个实现了 `IF_OO_ADT_CLASSRUN` 的类并返回其
  `out->write( … )` 控制台输出。这是现代的、云兼容的选项。
- **`programRun(name)`** 运行一个处于激活状态的经典可执行报表（`PROG`）并返回其列表输出
  作为纯文本。它使用 SAP 原生的 ADT 程序运行端点，因此不需要自定义 ICF 服务。

类示例：

```ts
export default defineTool({
  name: 'Custom_RunClass',
  description: 'Execute an ABAP console class and return its console output.',
  schema: z.object({ className: z.string().min(1).max(40) }),
  policy: { scope: 'write', opType: OperationType.Workflow },   // execute ⇒ write-class op
  async handler(args, ctx) {
    const out = await ctx.run.classRun((args as { className: string }).className);
    return { content: [{ type: 'text', text: out }] };
  },
});
```

经典报表示例（本地部署系统）：

```ts
export default defineTool({
  name: 'Custom_RunReport',
  description: 'Execute an active classic ABAP report and return SAP list or error text.',
  schema: z.object({ reportName: z.string().min(1).max(40) }),
  policy: { scope: 'write', opType: OperationType.Workflow },
  availableOn: 'onprem',
  async handler(args, ctx) {
    const out = await ctx.run.programRun((args as { reportName: string }).reportName);
    return { content: [{ type: 'text', text: out }] };
  },
});
```

`programRun` 有意设计为"给名字、进文本"。SAP 的端点不接受选择屏幕
参数或变式，ARC-1 也不模拟它们。需要运行时输入的报表应当改用一个实现了
`IF_OO_ADT_CLASSRUN` 的小型专用类。与 `classRun` 一样，SAP 也可能
在返回 HTTP 200 的同时在文本中报告诸如对象缺失之类的情况，因此 ARC-1
会原样返回该文本，交由扩展展示。

执行任意 ABAP 可能改动任何东西，因此这是框架中**门控最严格**的能力——
以下**全部**必须成立，否则调用会以 `AdtSafetyError` 被拒绝：

| 门控 | 原因 |
|---|---|
| `SAP_ALLOW_PLUGIN_EXECUTE=true` | 一个**专门的**显式启用（默认关闭）——启用内置写入绝不会悄悄授予插件代码执行权 |
| `SAP_ALLOW_WRITES=true` | 执行是一条变更通道；保持 `allowWrites=false ⇒ 无变更` 的保证 |
| 工具声明 `scope: 'write'` | `read` scope 的工具永远无法执行 |
| 用户拥有 `write` scope + SAP 端执行授权 | 通常的 `scope ∧ SAP-auth` |

`classRun` 和 `programRun` 是**具名**操作（不是裸 POST），所以插件只能**按名字**运行类或
报表（经过校验，无路径注入）——它无法触达任意端点。正因如此
它们拥有自己独立的门控，与裸 `ctx.http` 写入面不同；ADT **对象**
写入仍要等 v2 的 `ctx.write`。两个操作都遵循上面的
[POST 重试策略](#写入非-adtodataicf)：结果不明确的失败需要检查之后才能再次执行。

---

## 安全与角色（按用例）

!!! danger "插件是受信任的代码，不是沙箱"
    代码插件会被 `import()` 进 ARC-1 进程，并以**服务器的全部权限**运行：
    它可以读 `process.env`（SAP 凭据、XSUAA 的 `clientsecret`、DCR 签名
    secret）、读写本地文件系统、发起出站网络连接，以及派生进程。
    受控的 `ctx`（`ctx.http` 上的 GET/HEAD + 显式启用的非 ADT 写入、被阻断的 `ctx.client`、
    具名的 `ctx.run` + 裸写门控）是一个**干净的 API 面**，用于防范*有缺陷或过于积极*的
    插件，并尊重管理员的安全立场
    ——它**不是**针对*恶意*插件的隔离边界（恶意插件不需要 `ctx`；它有 `child_process`）。
    **加载一个插件与给 ARC-1 本身添加一个依赖，是同等重量的信任决定。** 只加载你审查过的插件，并且：

    - **审查供应链。** 代码插件的传递性 `node_modules` 会在进程内运行——一个被攻破的
      依赖就是一次完整的 ARC-1 攻破。请提交 lockfile、保持依赖最小、执行 `npm audit`，
      并且当一次 GET 就够用时优先使用 **manifest 层**（无代码、无依赖）。
    - **固化进不可变产物。** 把插件随服务器其余部分一起放进经过评审的部署镜像 / app bits，
      受同一套变更控制（见[部署](#部署扩展btp-cloud-foundry-docker)）。

扩展工具必须通过**用户的 scope** 检查（他们的 MCP 角色/配置文件）和服务器的
`SAP_DENY_ACTIONS` 检查。通过所提供的 `ctx` API 发起的调用会强制执行适用的服务器
显式启用开关，并使用所选的 SAP 身份，PP 调用则包含按用户身份。包
白名单不覆盖裸的 OData/ICF 写入。SAP 仍会强制执行所选用户的授权。

`ctx.client` 暴露一组明确的纯读取方法。内部会话工厂、
元数据/文本写入器、SQL 方法和客户端内部实现在运行时和公开
类型中都不存在。ARC-1 新增的客户端方法不会自动加入这个面。使用了这些
非预期方法的现有插件必须改用受支持、受门控的操作。

请声明 `policy: { scope, opType }` 以匹配你的工具所执行的操作。用户的 scope 必须
**覆盖**它（`read` 用户永远不会看到 `write` scope 的工具），并且服务器上限必须允许它。

| 用例 | `scope` | `opType` | 管理员必须设置的服务端开关 | 用户需要什么（XSUAA 角色 / OIDC scope / API key 配置文件） |
|---|---|---|---|---|
| 只读诊断（ADT/OData/ICF） | `read` | `R` | — | `read` |
| **写入 OData/ICF 服务**（`ctx.http.post`/`put`/`delete`） | `write` | `C`/`U`/`D` | `SAP_ALLOW_PLUGIN_RAW_WRITES=true` **+** `SAP_ALLOW_WRITES=true` | `write` |
| 运行类/报表（`ctx.run.classRun` / `programRun`） | `write` | `W` | `SAP_ALLOW_PLUGIN_EXECUTE=true` **+** `SAP_ALLOW_WRITES=true` | `write` |
| 创建 / 更新 / 删除 **ADT 对象** *(v2)* | `write` | `C`/`U`/`D` | `SAP_ALLOW_WRITES=true` **+** 目标包在 `SAP_ALLOWED_PACKAGES` 中 | `write` |
| 表内容预览 *(v2)* | `data` | `Q` | `SAP_ALLOW_DATA_PREVIEW=true` | `data` |
| 自由风格 SQL *(v2)* | `sql` | `F` | `SAP_ALLOW_FREE_SQL=true` | `sql` |

今天已可用：读取、受控的 **OData/ICF 写入**以及具名的类/报表执行。*(v2)* 那些行——ADT **对象**
写入、数据预览、SQL——要等感知包的 `ctx.write` 面以及带 scope 的 `ctx.data`/`ctx.sql`。

要点：

- **不支持 `custom` scope。** 请复用 7 个内置 scope——XSUAA scope 是部署时
  静态的（`xs-security.json`），所以复用能干净地映射到现有角色。见
  [授权与角色](authorization.md)。
- **按名字禁用一个插件工具。** 把它的准确名称（例如 `Custom_LaunchReport`）加入
  `SAP_DENY_ACTIONS`，即可把它从工具列表中隐藏并阻止直接调用。请使用完整的、
  区分大小写的名称。在 `Custom_` 之后，拒绝规则接受一个或多个 ASCII 字母、数字、
  下划线或连字符。ARC-1 在加载插件后逐条检查规则，若工具缺失则拒绝启动。
  对于名称中含其他字符的现有工具，请重命名该工具以符合这条规则，或卸载其插件。要卸载插件，
  请从 `ARC1_PLUGINS` 中移除其路径，并在重启前移除针对其工具的拒绝规则。
- **代码执行需显式启用且默认关闭。** `ctx.run.classRun` 和 `ctx.run.programRun` 需要
  `SAP_ALLOW_PLUGIN_EXECUTE=true` **且** `SAP_ALLOW_WRITES=true` **且** 一个 `write` scope 的工具（见
  [执行 ABAP](#执行-abap类和报表)）。
- **系统类型可见性。** 工具可以声明 `availableOn: 'onprem' | 'btp'`（默认 `all`）；当解析出的系统类型已知
  且与之不同时，它会从 `tools/list` 中隐藏。
- **信任模型：** 插件是**受信任的进程内代码**（见上面的 danger 提示），只从管理员
  显式选择加入的本地 `ARC1_PLUGINS` 路径加载——没有 marketplace，没有运行时上传，设计上
  没有沙箱。`ctx` 的门控限制的是有缺陷的插件和服务器立场，而不是恶意插件。
- **`policy.opType` 在注册时检查，而不是每次 HTTP 调用时检查。** 声明的 `scope` 必须覆盖
  `opType` 所要求的 scope（工具不能声称 `read` 却声明写操作，否则会在加载时快速失败）。
  在 v1 中，*运行时*门控是 `ctx.http` 的方法 + 裸写显式启用检查，以及
  `ctx.run` 自己的检查；`opType` 会被复用于 v2 的写入门控。

---

## 交互式能力

当 MCP 客户端支持时，`ctx` 还提供（按能力探测——否则为 `undefined`）：

- `ctx.elicit(message, schema?)`——在工具执行中途向用户索取输入。
- `ctx.notify(level, message)`——发送一行客户端可见的进度信息。
- `ctx.sampling(systemPrompt, userMessage)`——向 LLM 提问一个子问题。

---

## 测试

使用 `arc-1/public/testing` 中的 `createMockToolContext`，在**没有实时 SAP** 的情况下
对处理函数做单元测试——它会记录 `ctx.http`、`ctx.run.classRun` 和
`ctx.run.programRun` 调用，并返回配置好的输出：

```ts
import { createMockToolContext } from 'arc-1/public/testing';
const ctx = createMockToolContext({ responseBody: 'REPORT ZX.\nWRITE 1.' });
const res = await myTool.handler({ name: 'ZX' }, ctx);
expect(ctx.httpCalls[0].path).toContain('/programs/ZX/');
```

报表工具：

```ts
const ctx = createMockToolContext({ programRunOutput: 'Report output' });
const res = await myReportTool.handler({ reportName: 'ZREPORT' }, ctx);
expect(ctx.programRunCalls).toEqual(['ZREPORT']);
```

---

## 部署扩展（BTP Cloud Foundry / Docker）

插件是服务器在启动时从**绝对** `ARC1_PLUGINS` 路径加载的一个**本地文件**
（它是字面的 CSV——**没有** `$HOME`/shell 展开）。在托管部署上，容器
文件系统来自部署产物，所以"把插件放到一个稳定的绝对路径上"就是
全部问题所在。三种做法，各有取舍：

| 策略 | 怎么做 | 优点 | 缺点 |
|---|---|---|---|
| **派生 Docker 镜像** *(推荐)* | `FROM ghcr.io/arc-mcp/arc-1`、`COPY --chown` 插件的 `dist/`、设置 `ENV ARC1_PLUGINS=…` | 自包含且与 ARC-1 一起版本锁定；一个不可变产物走完你的镜像评审/供应链流程；本地 / CF‑Docker / k8s 三处一致 | 改插件要重建 + 重新推送；需要镜像仓库；**必须 `--chown`**（见坑） |
| **Buildpack 协同部署** *(与已提交的 `mta.yaml`、`nodejs_buildpack` 匹配)* | 把插件构建出的 `dist/` 放进推送的 app bits（例如 `plugins/<name>/`），设置 `ARC1_PLUGINS=/home/vcap/app/plugins/<name>/dist/index.js` | 无需构建镜像；直接 `cf push` / `mta build`；bits 归 `vcap` 所有，因此 POSIX 属主检查能通过 | 插件搭 ARC-1 的部署 bits 的车（耦合）；改它要重建 bits |
| **卷服务（NFS）** | 挂载一个 CF 卷，把 `ARC1_PLUGINS` 指向它 | 不重建镜像/bits 也能换插件 | 插件**位于受审产物之外**（信任缺口）；在 POSIX 上，挂载的 uid/权限必须满足加载器的属主 + 不可全局可写的检查；仍需重启 |

### 派生 Docker 镜像 —— 配方

```dockerfile
FROM ghcr.io/arc-mcp/arc-1:latest
# ARC-1 runs as the non-root user `arc1`. A plain COPY lands files as root → the loader rejects them.
COPY --chown=arc1:arc1 dist/      /home/arc1/plugins/myext/dist/
COPY --chown=arc1:arc1 manifests/ /home/arc1/plugins/myext/manifests/
ENV ARC1_PLUGINS=/home/arc1/plugins/myext/dist/index.js
```
然后执行 `cf push my-arc1 --docker-image <registry>/my-arc1:<tag>`（或 k8s / 本地 `docker run`）。

### POSIX 属主 / 权限这个坑（在 Docker 上会咬人）

在 POSIX 上，加载器会**拒绝**那些**不由服务器进程用户拥有**或
**全局可写**的插件文件——这是针对被篡改的投放文件的纵深防御。ARC-1 的镜像以 `arc1` 运行，但
一次普通的 `COPY` 会把文件落成 **root** → `"Plugin … is not owned by the server user — refusing to load"`。
修复：**`COPY --chown=arc1:arc1`**，并且绝不要对插件 `chmod 777`。在 buildpack 上 bits 已经是
`vcap` 所有的，所以那里不成问题。Windows 不向 Node 暴露 POSIX 属主/组/其他语义，
因此 ARC-1 依赖 Windows ACL；只允许服务身份和受信任的管理员修改
插件路径。

### 跨切面事项

- **不支持热重载。** 插件在启动时加载一次；改动意味着重新部署 / `cf restage`。那个
  `apiVersion` 整数就是跨 ARC-1 升级的兼容性熔断点。
- **添加插件不需要改 XSUAA。** 插件工具复用 7 个内置 scope（没有自定义
  scope），所以发布一个新的 `Custom_*` 工具你**不需要**动 `xs-security.json` 或角色集合
  ——这在 BTP 上是一个实打实的运维收益。
- **按用户的主体传播依然适用**——插件的 `ctx` 携带按用户（PP）的 SAP
  客户端，所以它的调用与内置工具一样，以调用方 SAP 用户的身份运行。
- **执行是按部署显式启用的。** `SAP_ALLOW_PLUGIN_EXECUTE` / `SAP_ALLOW_WRITES` 是服务器
  环境变量（`cf set-env` / MTA）——只在你想让插件运行类或报表的地方设置它们。
- **信任 = 供应链。** 插件被固化进部署产物并随之评审；没有运行时上传。请让
  `ARC1_PLUGINS` 与应用其余部分受同一套变更控制。

---

## 路线图（v2）

v1 交付**读取**、受控的**非 ADT（OData/ICF）写入**以及具名的**类/报表执行**。剩下的最大 v2
事项是**感知包的 ADT *对象*写入面**——一套 `ctx.write` 词汇表，它把
CLAS/DDLS/… 的写入路由到与内置 `SAPWrite` 相同的包白名单门控（这样插件依然
不能写到 `SAP_ALLOWED_PACKAGES` 之外）。其他计划中的还有：安全的按用户 `ctx.cache`、目录 +
npm 包加载、`package.json#arc1.requires` 能力求交、按处理函数的超时，以及把 API 从
`@experimental` 升级为 semver 稳定版。完整设计：
`docs/research/2026-06-17-extension-framework-v2-spec.md`。

---

## 参考

- **示例仓库：** <https://github.com/arc-mcp/arc-1-extension-sample>
- **引导式 skill：** `create-arc1-extension`（`.claude/skills/create-arc1-extension/`）
- **规格与研究：** `docs/research/2026-06-17-extension-framework-spec.md`、`extension-framework-deep-research.md`
- **相关：** [授权与角色](authorization.md) · [工具参考](tools.md) · [CLI 指南](cli-guide.md)
