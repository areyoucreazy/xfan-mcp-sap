## SAPGit

基于 Git 的 ABAP 仓库工作流，后端自动选择：**gCTS** 可用时优先使用，否则 ARC-1 使用 **abapGit ADT 桥**。gCTS 在 ARC-1 中目前是只读的；它的变更类操作在任何修改性的 HTTP 请求发出之前就按 fail-closed 方式失败。

**参数：**

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `action` | string | 是 | `list_repos`、`whoami`、`config`、`branches`、`external_info`、`history`、`objects`、`check`、`stage`、`clone`、`pull`、`push`、`switch_branch`、`create_branch`、`unlink` |
| `backend` | string | 否 | 可选的后端覆盖：`gcts` 或 `abapgit` |
| `repoId` | string | 否 | 仓库 ID/键（大多数仓库范围的操作都需要） |
| `url` | string | 否 | 远程 Git URL（`clone` 需要，abapGit 的 `external_info` 也需要） |
| `branch` | string | 否 | 分支名称（用于切换/创建分支） |
| `package` | string | 否 | ABAP 包（在按包绑定的后端上，clone/create 需要） |
| `transport` | string | 否 | 传输请求（取决于后端） |
| `commit` | string | 否 | 提交 SHA（gCTS 按 commit 执行 `pull`） |
| `message` | string | `push` 时必填 | abapGit `push` 的提交信息 |
| `objects` | array | 否 | 用于 abapGit `push`，要提交的变更对象（`[{type,name}]`）；省略则推送全部本地变更 |
| `user` | string | 否 | 远程 Git 用户名 |
| `password` | string | 否 | 远程 Git 密码 |
| `token` | string | 否 | abapGit 远程令牌；未同时给出 `user` 时，以 `x-access-token` 为用户名通过 basic auth 发送（GitHub 惯例）。gCTS 的变更操作，包括携带凭据的仓库创建，都处于隔离状态。 |
| `limit` | number | 否 | 历史查询的数量上限（gCTS） |

**后端支持矩阵：**

- **两个后端均支持：** `list_repos`
- **gCTS 只读：** `whoami`、`config`、`branches`、`history`、`objects`
- **仅 abapGit：** `external_info`、`check`、`stage`、`clone`、`pull`、`push`、`switch_branch`、`create_branch`、`unlink`
- **当前处于隔离状态的 gCTS 变更操作名：** `clone`、`pull`、`switch_branch`、`create_branch`、`unlink`

**安全与范围规则：**

- 仓库/配置读取需要 `read` 作用域（HTTP 认证模式）。
- abapGit 变更操作（`clone`、`pull`、`push`、`stage`、`switch_branch`、`create_branch`、`unlink`）需要 `git` 作用域、`SAP_ALLOW_WRITES=true` 和 `SAP_ALLOW_GIT_WRITES=true`。
- `external_info` 同样需要上述变更开关。虽然它只返回元数据，SAP 仍会向调用方选定的远程 URL 发起出站网络访问。所有远程 URL 必须是不含 userinfo 的绝对 HTTPS 地址；`external_info` 还会拒绝 localhost 以及字面量形式的私有/链路本地地址。基于 DNS 的解析和主机名白名单仍属后续工作。
- 按包绑定的 clone 以及导入、导出、切换分支或解绑类的仓库操作，都会针对服务端真实的包强制执行配置的白名单。调用方传入的包无法扩大这个边界。白名单必须包含精确的仓库子树模式（`<ROOT>/**`）或 `*`；精确的根条目，或 `Z*` 这类宽泛前缀，对这些覆盖整棵子树的操作来说并不够用。
- 每一项 gCTS 变更操作同样处于隔离状态，即使写开关已启用，也会在 HTTP 变更之前返回错误。在 ARC-1 能够不依赖导入完成 stage、盘点受影响对象、预检授权、显式部署、确认终态并支持回滚之前，安全的变更支持仍然推后。

**abapGit 私有仓库：** 传入 `user` + `password`，或者只传 `token`。ARC-1 会在每一次触及远程的调用——`external_info`、`clone`、`pull`、`check`、`stage`、`push`、`switch_branch`、`create_branch`——上，把它们作为 abapGit ADT 后端所读取的 `Username` / base64 编码的 `Password` 头转发给桥接。ARC-1 在 debug 日志中会对 `Password` 头做脱敏。它还会检查错误、仓库检查结果以及 clone/pull 的对象消息，看其中是否出现当前请求所发送的凭据值，并可能省略与之匹配的诊断文本。当桥接没有报告任何拒绝时，clone 或 pull 的对象消息共享 64 KiB 的检查预算。较短的凭据值单独出现时，可能与普通词语撞车。被省略的详情请到 SAP 中查看。在 CLI 自动化中，请从受保护的 JSON 输入或由密钥支撑的流程加载凭据。

**变更证据与重试契约：**

- abapGit 的 `clone`/`pull` 响应报告的是桥接对象行和仓库回读，而不是完整的导入/激活对账结果。非空的对象行会带 `verified:false` 返回；空的包装表示不完整/错误结果，绝不能证明导入成功。
- 未选中任何本地变更时的 `push` 是已验证的空操作。选定的 push 被接受后，ARC-1 会返回 error/incomplete（`accepted:true`、`verified:false`），因为桥接没有暴露权威的远程提交后置条件。
- `switch_branch` 和 `create_branch` 同样在被接受之后返回 error/incomplete：仓库回读不能证明对象已导入或已激活。
- `unlink` 只有在回读确认仓库已不存在之后才算成功。回读失败或仓库仍然存在，都属于 error/incomplete。

对于上述这些不完整结果，变更操作可能已经发生。**不要盲目重试**；先检查远程/仓库的状态。最新一轮后置条件加固经过对抗性单元测试，但最终的 A4H 环节没有发送任何 Git 变更，因此不作为最终的线上验证。

**abapGit push** 先执行 stage，然后提交你选中的对象：ARC-1 调用 stage 端点，保留与 `objects` 匹配的对象（及其文件列表），再连同你的 `message` 一起发回。作者和提交者取自 abapGit 为该仓库保存的 git 用户，因此不需要身份参数。没有匹配本地变更的 push 会报告为空操作，而不是产生一次空提交；选定的 push 适用上面「已接受但不完整」的契约。

**示例：**
```
SAPGit(action="list_repos")
SAPGit(action="whoami", backend="gcts")
SAPGit(action="config", backend="gcts")
SAPGit(action="history", backend="gcts", repoId="ZARC1", limit=20)
SAPGit(action="external_info", backend="abapgit", url="https://github.com/abapGit-tests/CLAS.git")
SAPGit(action="switch_branch", repoId="000000000006", branch="main", backend="abapgit")
SAPGit(action="clone", backend="abapgit", package="$TMP", url="https://github.com/org/repo.git")
SAPGit(action="clone", backend="abapgit", package="$TMP", url="https://github.com/org/private.git", token="ghp_…")
SAPGit(action="stage", backend="abapgit", repoId="000000000001")
SAPGit(action="push", backend="abapgit", repoId="000000000001", message="Add order validation")
```

---

## SAPContext

在本地系统检索场景下，`SAPContext(type="SHLP", name="SCUSTOM")`（或 `action="deps"`）返回与 `SAPRead` 相同的活动部分接口元数据。它不做 KTD 查询、源码压缩或依赖遍历。其他 action 以及传入的源码都不支持。响应会声明缺失的定义字段，并让生效的翻译语言保持未知。要同时禁用这两个入口，就同时拒绝 `SAPRead.SHLP` 和 `SAPContext.SHLP`。

获取依赖 API 契约、CDS 影响、DDIC 结构或实时的 where-used 证据。

`action="deps"` 在对象存在知识转移文档（`SKTD`/`KTD`）时会先返回该文档，然后返回压缩过的、源自源码的依赖契约。涉及业务目的、评审或测试设计时，从这里入手，再用 `SAPRead` 验证实现。规格测试的预期应基于需求：边界测试在出现不符时应当失败，而不是把 bug 固化成预期行为。需求也可能来自用户或其他文档；没有需求，意图就无法核实。若只需要精确行为或已知参考，单独使用有针对性的 `SAPRead` 可能就够用；契约不等于实现。

SAPContext 有四种模式，由 `action` 参数控制：

**快速判断规则：**

- *「我改动 `<CDS view>` 会破坏什么？」* / *「谁在消费 `I_*`？」* / *「`<DDLS>` 的影响范围」* → **`action="impact"`**
- *「这次改动需要哪些依赖 API？」* → **`action="deps"`**（默认）
- *「谁在调用 `<object>`？」* → **`action="usages"`**（实时 SAP where-used）
- *「哪些 include/append 扩展了这张表？」* → **`action="structure"`**

> **不要**通过 `SAPQuery` 查询 `DDDDLSRC`、`ACMDCLSRC`、`DDLXSRC_SRC` 或 `SRVDSRC_SRC` 来自行拼装 CDS 影响分析。这类文本扫描会产生子串匹配噪音和包组节点。`action="impact"` 使用 SAP 的 where-used 索引，返回去重并按 RAP 分类的结果。
