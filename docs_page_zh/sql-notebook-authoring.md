# 为 SAP 的 VS Code 扩展创建 notebook

让你的 agent 保存一个原生的 `.abapsql` 文件，然后用 **ABAP Development
Tools for VS Code** 打开它。SAP 的扩展负责编辑、语法检查和执行。
ARC-1 可以通过 `SAPQuery` 帮助发现表字段并尝试单条查询。

## 从示例开始

把[航班示例](https://github.com/arc-mcp/arc-1/blob/main/examples/notebooks/flight.abapsql)
复制到你的工作区。它使用 SAP 的 `/DMO` 演示表；如果这些表不存在，请相应调整。

1. 在 VS Code 中打开该 `.abapsql` 文件。如果它以纯文本方式打开，请使用 **Reopen Editor
   With… → ABAP SQL Notebook**。要新建空白的，请运行 **ABAP: SQL Notebook**。
2. 选中每个 SQL 单元格并运行 **ABAP: Set Cell System**。该示例有意不绑定系统。
   选择你已有的目标；不要凭空编造一个。
3. 评审 SQL，然后使用 **ABAP: Set Cell Max. Rows** 和 **ABAP: Check Cell Syntax**。
   行数上限限制的是返回的行数，不一定限制数据库侧的工作量。
4. 显式运行要执行的单元格并保存文件。仅仅打开文件不会执行 SQL。

执行使用扩展自身的目标（destination）和 SAP 身份。SAP 授权依然适用；
ARC-1 的 SQL/数据关卡、黑名单、拒绝规则、Scope 和审计则不适用。
只有当查询通过 ARC-1 发送时，ARC-1 的管控才起作用。

## 让 agent 创建一个

> Create a native SAP `.abapsql` notebook for [question]. Verify table and field
> names with the available ARC-1 tools. Put the purpose and result interpretation
> in Markdown cells, followed by focused ABAP SQL cells with `rowNumber: 20`.
> Omit `destination` so I can select the system in VS Code. Save the file without
> executing it. Use a separate aggregate query when the question needs a count
> over all matching records; do not infer that count from a capped detail result.

该文件是普通的 UTF-8 JSON。这是在 SAP 扩展 **1.2.0** 中观察到的格式：

```json
{
  "cells": [
    { "kind": "markdown", "value": "# Flight count\nCount the matching flights." },
    { "kind": "sql", "value": "SELECT COUNT( * ) AS N FROM /DMO/FLIGHT", "rowNumber": 20 }
  ]
}
```

| 字段 | 含义 |
|---|---|
| `cells` | 有序的 Markdown 和 SQL 单元格 |
| `kind` | `markdown` 或 `sql` |
| `value` | Markdown 或 ABAP SQL 文本 |
| `destination` | 可选的精确扩展目标名称；通过编辑器设置 |
| `rowNumber` | 可选的整数行数上限；扩展默认 100，编辑器取值范围 1–100,000 |

扩展保存的就是这些字段，而不是任意自定义元数据、断言或
结果行。请把长期有效的说明放在 Markdown 单元格中。这个观察到的序列化格式
并不是有版本管理的 SAP 交换规范；扩展更新后请重新核查。
不需要任何 ARC-1 专用的 `schemaVersion`、单元格 ID、目标映射或导入步骤。
打开前请校验 JSON：格式错误的 JSON 在 1.2.0 中会打开为一个空白的 SQL 单元格，
而保存该状态会覆盖原始内容。随附的示例
已经与序列化器的格式一致。ARC-1 单独提供的 `maxRows` 上限是 10,000。

## 解读查询结果

使用 ABAP SQL（`alias~field`、`DESCENDING`），并使用行数上限而不是 SQL 的 `LIMIT`。
参见 [SAPQuery 语法与后端限制](tools.md#自由式-sql-行为)。

对于 ARC-1 的查询响应，`rowsReturned` 统计的是输出行数。`rowLimitReached=true`
表示达到了返回行数上限，可能还存在更多行。`sapReportedTotalRows`
是不可靠的 SAP 诊断计数，不是结果集大小。
关于 COUNT/HAVING 的怪癖，参见 [SQL 后端限制](tools.md#自由式-sql-行为)。
所有值仍是字符串，包括填充位、前导零和小数精度。
各单元格分别执行并不构成原子性快照。

[SAP 扩展](https://marketplace.visualstudio.com/items?itemName=SAPSE.adt-vscode)
· [提取决策与校验](https://github.com/arc-mcp/arc-1/blob/main/docs/research/2026-10-17-notebook-extraction.md)
