### RAP 服务生成器

`SAPWrite(action="generate")` 在一张数据库表上运行 SAP 自带的 RAP 服务生成器（ADT 的「生成 ABAP 存储库
对象」），一次调用即可创建整套对象栈。`ui-service` 会创建 CDS 视图
实体、行为定义、行为池、草稿表、元数据扩展、服务定义和
绑定（在 SAP_BASIS 7.58 上是 9 个对象；在 8.16 和 BTP 上是 14 个，额外包含访问控制、投影行为
类以及一个 SAP 对象类型和一个节点类型）。`webapi-service` 创建同样的内容，但不含草稿表和
元数据扩展（7.58 上 7 个，8.16 上 12 个）。

```text
SAPWrite(action="generate", generator="ui-service", type="TABL", name="ZTRAVEL", package="$TMP", dryRun=true)
# Rename: keys as in the dry run's "input" (7.58 shown; 8.16/BTP use serviceBindingName)
SAPWrite(action="generate", generator="ui-service", type="TABL", name="ZTRAVEL", package="$TMP",
  source='{"businessService":{"serviceBinding":{"name":"ZUI_TRAVEL_BOOKING"}}}')
```

- **先做干跑。** `dryRun=true` 会执行每一项检查并返回 SAP 计划创建的对象和
  生效的输入；不会创建任何东西。正式运行会把每个计划对象回读，并报告为
  `found`、`missing`、`wrong_package`、`wrong_transport` 或 `unknown`。ARC-1 从不删除任何东西。
- **重命名**写在 `source` 里：一个 JSON，只包含你想改动的干跑 `input` 中的键。
  SAP 未提议的键、`metadata`、表名以及 SAP 自己的簿记字段（`sessionId`、`…Orgn`）
  一律拒绝。
- **安全性。** 必须启用写入，且包必须包含在 `SAP_ALLOWED_PACKAGES` 中；这两项
  都在任何 SAP 请求之前检查，干跑也不例外。本地包（`$TMP`、`$` 开头的包、BTP 的 `ZLOCAL`
  子包）不需要传输请求；会记录变更的包需要一个已存在、可修改
  且通过 `SAP_ALLOWED_TRANSPORTS` 的传输请求（不是任务）。表必须已存在并已
  激活，SAP 的校验必须回答 `OK`，SAP 必须把每个对象都规划为创建，且每个
  计划对象都必须是新的。该运行只发送一次，绝不重放或重定向；任何非
  2xx 的应答都会连同回读结果一起报告为失败。可用
  `SAP_DENY_ACTIONS=SAPWrite.generate` 单独屏蔽该动作。
- **版本。** 已在 SAP_BASIS 7.58 和 8.16 以及 BTP ABAP Environment 上验证；7.50 没有
  生成器，会得到明确的拒绝。在 8.16 上，当默认名称已被占用时 SAP 会提议带后缀的名称，
  因此第二次运行会创建第二套对象栈；在 7.58 上 SAP 的校验会拒绝它。
- **运行之后，**用 `SAPActivate(action="publish_srvb")` 发布绑定，并用
  `SAPRead(type="SRVB", include="service_info")` 检查它。SAP 还会记录一个 `G4BA` 和一个 `SUSH` 对象，
  预览中并不会列出；在可传输包中它们会随请求一起传输。

### 源码前置条件

在编辑已有的文本源码之前，先读 `SAPRead(type=..., name=..., format="editable")`。
它从一个全新、未缓存的开发者视图读取中返回 JSON `{source, sourceHash}`：存在非激活草稿时返回该草稿，
否则返回活动源码。省略 `version`、`method`、`grep` 和
`action`；此模式对完整源码计算哈希，而不是格式化或抽取后的结果。

`edit_content` 要求提供该哈希。其他动作中，省略、null 或空白的哈希会关闭这层保护。写入时把返回的哈希原样作为 `expectedSourceHash` 传入。ARC-1 会获取 SAP 锁，
在不使用缓存的情况下重新读取可编辑源码，
并在写入前比较其 SHA-256。不匹配会拒绝写入并释放锁。请重新读取并核对已变更的源码后再重试；
不要只是拿到一个新哈希就重发过期的替换内容。

```text
SAPRead(type="PROG", name="ZREPORT", format="editable")
// Review source; save the returned sourceHash as H.
SAPWrite(action="edit_unit", type="PROG", name="ZREPORT", unit="process_data",
         source="FORM process_data. ... ENDFORM.", expectedSourceHash=H)
```

支持的类型：`PROG`、`INCL`、`CLAS`、`INTF`、`FUNC`、`DDLS`、`DCLS`、`BDEF`、`SRVD`、`DDLX`、`TABL`。
支持的 action：`update`、`edit_unit`、`add_unit`、`edit_content`，以及 CLAS 的手术类动作。
`TABL` 覆盖数据库表和结构（`TABL/DT`、`TABL/DS`）：可编辑读取对 DDL
源码计算哈希所用的资源，与 `SAPWrite` 为更新解析到的资源完全相同，
因此在写入本应被拒绝的地方（没有 `/sap/bc/adt/ddic/tables/` 的系统上的透明表、
NW 7.50/7.51），读取也会被拒绝。对于类局部方法，
请读取正确的 `include=implementations|testclasses|definitions|macros`，并在写入时使用同一个 include
（或匹配的方法前缀）。哈希覆盖整个该 include。对于功能组
include，请传入相同的 `group`；FUNC 可以自行解析其功能组，也接受显式传入。不受支持的
元数据、服务器驱动、创建/删除以及脚手架操作都会拒绝 `expectedSourceHash`。

**限制：** 除了 `edit_content`，出于兼容性考虑哈希是可选的。不带哈希的写入仍可能覆盖
自更早一次工具调用以来所做的更改；仅靠自动加锁并不能阻止这一点。受保护的单元编辑
还会拒绝其所在源码中其他位置的更改。哈希比较的是精确的 UTF-8 内容，
包括空白和行尾字符；它不记录编辑历史。读取不会持有锁，
也不会预留版本，之后恢复的相同源码具有相同的哈希。缺失的 include
无法通过受保护的写入初始化；必须先让其读取/前置条件成功。

### 预览源码变更

在文本源码的 `update` 或类/过程式编辑中加上 `dryRun=true`，可在写入之前
查看变更。ARC-1 会基于与 `SAPRead(format="editable")` 相同的未缓存可编辑读取，
把动作执行到最终源码这一步（包括在没有 `group` 时对 `L*` include 的功能组解析），
应用相同的拼接与拒绝规则，并运行相同的写入前检查（预检、
lint，以及按需进行的语法检查）。
它不加锁、不写入任何内容、也不激活任何东西。与 `SAPRead` 一样，预览不受
包白名单限制，而写入仍然受限；如果服务器的 `SAP_DENY_ACTIONS` 禁止该类型的 `SAPRead`，
也会在解析对象之前拒绝预览。ARC-1 会在运行语法检查之前校验任何提供的
源码哈希。

响应以 `Dry run for <TYPE> <NAME> — nothing was written.` 开头，随后是
`{"changed", "linesAdded", "linesRemoved", "sourceHash", "resultHash"}`、各项检查输出，以及
统一 diff。行尾会被归一化，末尾的行换行（SAP 保存时丢弃它）也会被
处理，因此单独任何一项都不算变更；两个哈希仍然覆盖确切的字节。拒绝或
无操作的应答（例如某个可见性已经就位）会与写入时的返回
完全一致。

要原样写入预览的变更，请去掉 `dryRun` 重复同一次调用，
并带上 `expectedSourceHash=sourceHash` 和 `expectedResultHash=resultHash`。在 SAP 锁下，写入
会重新读取源码、重建变更，并在源码已变更时
（参见[源码前置条件](#source-preconditions)）或重建出的字节与预览不同时（例如类结构或功能组的原始语言发生了变化）
拒绝写入，不发出 PUT。带不匹配的 `expectedSourceHash` 或 `expectedResultHash` 的
`dryRun` 同样会被拒绝。

```text
SAPWrite(action="edit_method", type="CLAS", name="ZCL_ORDER", method="validate",
  source="METHOD validate. ... ENDMETHOD.", dryRun=true)
// Show the diff for approval; keep sourceHash as S and resultHash as R.
SAPWrite(action="edit_method", type="CLAS", name="ZCL_ORDER", method="validate",
  source="METHOD validate. ... ENDMETHOD.", expectedSourceHash=S, expectedResultHash=R)
```

**限制：** 预览无法批准创建缺失的类 include（写入会在没有前置条件的情况下
创建它），因此会被拒绝。源码预览最多接受 1 MiB 的编辑输入、1 MiB 的建议源码，
以及每个源码、类结构或语法检查响应 1 MiB。diff 有工作量预算和 1,000 行的上限。
完整响应（包括检查结果）必须能放进 64 KiB。如果超出任一上限，ARC-1 会
拒绝这份不完整的预览，且不给出审批哈希。响应不包含结果源码；diff
和可编辑读取共同决定它，而 `resultHash` 锁定 ARC-1 实际发出的字节。保存时 SAP
会把行尾转换为 CRLF、去掉尾部空白并丢弃末尾的行换行，因此在整篇源码的 `update` 之后，
下一次可编辑读取的 `sourceHash` 可能与 `resultHash` 不同；不要用比较
两者来验证写入。

