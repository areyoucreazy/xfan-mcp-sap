# 在编辑器中打开 ARC-1 的结果

## VS Code 配合 SAP ADT

**无需额外的 ARC-1 配置。** 保留你现有的连接，无论 ARC-1 运行在 BTP 上还是通过 `npx` 在本地运行。
Copilot 用 ARC-1 做检索，用 SAP 的 ADT 扩展打开源码。

1. 使用 **SAP ADT 扩展 1.2 或更高版本**。在你的 ABAP 工作区中启用
   [SAP 内置的 MCP 服务器](https://developers.sap.com/tutorials/abap-dev-adt-mcp-server-tools)，
   允许你的 destination 并登录。你的笔记本需要能访问 SAP；导航不需要对象修改权限。
2. 在 Copilot 的 **Configure Tools** 中，选择 ARC-1 和 SAP 的 `abap_object_get_file_uri`
   （include 用 `abap_object_list_file_uris`）。VS Code 会自动发现 SAP 的服务器。
3. 告诉 Copilot 哪个本地 ADT 连接与 ARC-1 相对应，然后要求一个链接：

    > 我的 ADT destination “My-Dev” 连接到与 ARC-1 相同的后端和 SAP 客户端。
    > 通过 ARC-1 读取 CL_ABAP_TYPEDESCR，并给我一个在 VS Code 中打开其源码的链接。

已经在同时使用两个 MCP 服务器？那只剩第 3 步。你可以把连接确认保存在
**个人 Copilot 指令** 中。有多个系统时，把 ARC-1 的连接和目标系统与每个本地 destination 一并说明。
同事可以使用不同的 destination 名称。

该链接会打开 SAP 的 ABAP 编辑器。不需要桥接、destination-map 头，也不需要复制 localhost token。
如果你不知道本地 destination 名称，使用 **ABAP: Open Destination Settings (JSON)**。
检查后端和客户端；仅凭一个共享 SID 可能选错系统。

## Eclipse

打开一个指向相同后端和 SAP 客户端的 ADT 项目。然后**只配置适用的那种情况**：

| ARC-1 运行位置 | 配置 |
|---|---|
| **BTP / HTTP** | 管理员启用 `ARC1_IDE_LINKS=eclipse`。单系统服务器还需设置 `ARC1_IDE_SYSTEM_ID=DEV`；多目标服务器已带有 SID。把下面的头加入你的 Eclipse Copilot MCP 条目。 |
| **本地 `npx`** | 在该 MCP 条目的 `env` 中加入 `"ARC1_IDE_LINKS": "eclipse"` 和 `"ARC1_IDE_SYSTEM_ID": "DEV"`，然后重启。不需要 HTTP 头。 |

对于 BTP / HTTP，把以下内容合并进你**现有的**服务器条目：

```json
{
  "requestInit": {
    "headers": { "Arc1-Ide-Client": "eclipse" }
  }
}
```

把 `DEV` 换成你真实的 SAP SID。让 Copilot 读取一个对象并给出它的 Eclipse 链接。
如果 Eclipse 显示项目选择器，选中对应的后端和客户端。
如果点击没反应，启用下面的 `adt` 链接处理器，或把链接粘贴到 **Open ADT Link** 中。

## 如果链接打不开

| 症状 | 下一步 |
|---|---|
| VS Code 没有解析工具 | 检查 SAP MCP 和工具选择。关闭旧的 ADT 窗口：即使安装了 1.2，它们的服务器仍可能占用 MCP 端口。 |
| VS Code 提示未连接 / 没有项目 / 找不到文件 | 在 ADT 中本地登录，用 **ABAP: Open Object...** 打开一个对象。关闭失败的预览，然后重试同一个链接。BTP 登录是另外一回事。 |
| 更新后 Copilot 仍在使用旧工具 | **MCP: Reset Cached Tools**，然后 **Developer: Reload Window** 并开启新对话。 |
| 浏览器无法交接到 Eclipse | 在 **Preferences → General → Link Handlers** 中启用 `adt`。 |

**预览：** ARC-1 指引和 Eclipse 设置需要包含
[PR #1025](https://github.com/arc-mcp/arc-1/pull/1025) 的构建。
在 macOS 上用 VS Code 1.142 / SAP ADT 1.2 和 Copilot Local / Gemini 3.8 Flash 测试过，
包括 BTP pinned 和 aggregate 打开。Include 打开仍未验证。
Eclipse 原生打开已通过；在 Eclipse Copilot 中直接点击仍未确认。
链接打开的是当前源码；编辑和激活是另外的流程。

[所有配置选项](configuration-reference.md#ide-导航) ·
[Claude/插件偏好设置](agent-plugin.md#可选的编辑器关联) ·
[研究与测试结果](https://github.com/arc-mcp/arc-1/blob/main/docs/research/ide-navigation-verification.md)
