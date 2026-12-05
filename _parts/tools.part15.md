### 批量检查多个对象的语法错误

用显式的存储对象列表调用 `SAPDiagnose`：

```json
{
  "action": "syntax",
  "objects": [
    { "type": "CLAS", "name": "ZCL_ORDER" },
    { "type": "DDLS", "name": "ZI_ORDER" }
  ],
  "version": "active"
}
```

- 最多 20 个不同的类、接口、程序或 CDS 定义。程序仅限本地部署。
- `active` 是默认值；`inactive` 请求检查草稿。对于未保存的文本或其他对象类型，
  请使用现有的单对象 `SAPRead(type="SYNTAX", objectType, name, source?)`。
- 每个对象为 `passed`、`failed` 或 `not-checked`。当报告缺失、含糊或无归属时，
  整体结果为 `incomplete`；请检查逐对象的检查结果，包括已知失败。
- 一次原生检查请求（`inactive` 时每个程序额外一次元数据读取），共享 30 秒
  截止时间；检查和元数据读取各有 512 KiB 的响应正文上限。不做自动的
  单对象重试。批量检查时省略顶层 `name`、`type`、`url` 和 `source`。
- 这检查的是执行时刻存储的源码。它不能证明历史传输快照、
  激活成功或源码哈希。即使语法通过，SAP 也可能报告警告。

类/接口/程序/CDS 批量在 A4H/001 上以只读方式测试过（此前记录的 758 SP02），
其中包括一个已存在的非活动错误和一个不存在的程序。线上 BTP/PP 和其他 release 尚未
限定。[计划与证据](https://github.com/arc-mcp/arc-1/blob/main/docs/plans/2026-10-19-bounded-syntax-checks.md)。

### 定位某个运行时错误

已知过滤条件时直接调用列表接口：

```json
{
  "action": "dumps",
  "from": "2026-10-17",
  "to": "2026-10-17T23:59:59Z",
  "maxResults": 20,
  "filters": [{ "attribute": "runtimeError", "operator": "equals", "values": ["MESSAGE_TYPE_X"] }]
}
```

如果 SAP 未公开某个属性/操作符，该调用会返回错误，而不会列出未过滤的
转储。`SAPDiagnose({"action":"feed_schema"})` 有助于挑选受支持的过滤条件；
没有强制的发现步骤。每次带过滤条件的调用都会针对所选目标进行校验。

| 契约 | 行为 |
|---|---|
| 组合 | 扁平 AND，最多八个条件，包含非空的 legacy `user`；不支持 OR 或嵌套表达式 |
| 取值 | 按公开说明为一个或两个值。字符串：1–128 个 ASCII 字母/数字或 `_ / $ . -`（不含空格）。拒绝通配符、空白和查询分隔符。日期时间：有效的 UTC `YYYYMMDDHHMMSS`。 |
| 分页 | 沿用现有的包含式 `from`/`to`、去重和 500 行上限；每一页都保留过滤条件。同一秒内重复翻页仍会报错。 |
| 预算 | 带过滤的列表：30 秒，schema/page 正文累计 2 MiB。独立 schema：15 秒 / 256 KiB。无共享 schema 缓存。 |
| 兼容性 | 常规的列表/详情调用保持其请求行为。`filters: []` 按省略处理。`user` 与过滤条件组合时必须满足更严格的字符串规则。 |
| 策略 | 两个动作都要求 read scope。禁用 `SAPDiagnose.feed_schema` 会隐藏显式发现；允许的 `dumps` 仍会在内部校验自己的过滤条件。 |

该提取在 A4H/001 上经过了线上限定（最后记录的 SAP_BASIS 758 SP02）。其他目标、
属性和操作符需要各自限定；仅有公开的元数据并不能证明语义匹配。[验证与遗留差距](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-17-dump-filter-extraction.md)。

