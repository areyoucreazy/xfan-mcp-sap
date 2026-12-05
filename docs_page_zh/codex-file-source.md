# 通过 Codex 发送本地源文件

当 Codex 能把某个本地命令的结果直接组装进一个已连接的 ARC-1 工具时，使用本工作流。
它可以避免模型重敲大段 ABAP 源码并意外改动字符。本地或远程的 ARC-1 连接都适用：
文件在 Codex 所在机器上读取，然后作为普通的 `source` 参数发送。
远程服务器不会收到笔记本上的路径，也不需要文件系统访问权限。

按 [CLI 指南](cli-guide.md)所述在本地安装 ARC-1 npm 包。
`arc1-source` 辅助工具不需要 SAP 凭据或配置。它有两个命令：

- `arc1-source read FILE`：输出一个 JSON 信封，包含逐字节精确的 UTF-8 源码、字节数
  和 SHA-256。它接受最大 200,000 字节的常规非空文件，并保留换行符。
  非法的 UTF-8、NUL 字符和开头的 BOM 会在任何 SAP 调用之前被拒绝；
  含 BOM 的文件请另存为不带 BOM 的 UTF-8。
- `arc1-source verify`：从 stdin 读取收到的信封并校验其内容。
  不匹配时以非零状态退出。校验只输出摘要和计数，绝不输出源码。

## Codex 组装配方

让 Codex 在它的 JavaScript 工具组装环境中使用以下序列。
这是针对宿主的配方，不是可以粘贴到终端里运行的 JavaScript。首先选定正确的已连接
`SAPWrite` 工具、操作、对象和已授权的文件。请替换下面的示例路径/名称。
对于未发布的检出版本，请使用 `node /path/to/bin/arc1-source.js`
代替已安装的命令。不具备本地执行能力又无法以编程方式调用
MCP 工具的宿主无法使用本配方。

```javascript
const quote = (value) => "'" + value.replaceAll("'", "'\\''") + "'";
const read = await tools.exec_command({
  cmd: 'arc1-source read ' + quote('/work/zcl_example.clas.abap'),
  max_output_tokens: 100000,
});
if (read.exit_code !== 0 || read.session_id) throw new Error('File read incomplete');
const envelope = JSON.parse(read.output);

// Compact JSON escapes source newlines; a quoted heredoc prevents shell expansion.
const verified = await tools.exec_command({
  cmd: "arc1-source verify <<'ARC1_SOURCE_JSON'\n"
    + JSON.stringify(envelope) + '\nARC1_SOURCE_JSON',
  max_output_tokens: 1000,
});
if (verified.exit_code !== 0 || verified.session_id) throw new Error('Verification failed');
const check = JSON.parse(verified.output);
if (check.verified !== true || check.sourceBytes !== envelope.sourceBytes
    || check.sourceSha256 !== envelope.sourceSha256) throw new Error('Integrity mismatch');

// Use the actual tool name for the selected connection. Do not print/retype source.
text(await tools.mcp__arc_1__SAPWrite({
  action: 'update', type: 'CLAS', name: 'ZCL_EXAMPLE', source: envelope.source,
}));
```

同样的传输方式也适用于 `create` 或外科手术式的操作：提供该操作常规的
参数和文件内容 —— `create`/`update` 需要完整的对象源码，`edit_method` 需要方法体，
`edit_unit` 需要完整的 FORM/MODULE 块。写入前必须校验：
被截断的输出仍可能是合法 JSON。摘要只能检测传输损坏；它并不认可源码内容，
也无法防止另一位开发者修改 SAP。在支持的地方请使用现有的并发检查。

## 限制与 BTP

认证、用户身份、写入/包/权限门禁以及激活行为都仍遵循所选连接的配置。
请使用可写的单目标连接。如果登录已过期，请在宿主中重新连接；
该辅助工具不保存令牌，也不会回退到 Basic。
部署在 BTP 上的 ARC-1 同样使用这个 `source` 参数。
实际部署的 CF/XSUAA/主体传播连续性尚未通过本辅助工具的测试验证。

该辅助工具把编码后的信封上限设为 300,000 字节。Codex 的输出和本地 shell
命令长度限制可能更低；解析/校验必须以失败告终，绝不能带着
不完整的源码继续。Linux 将单个 shell 参数限制在约 128 KiB 左右，
其中包含编码后的 heredoc：在那里请使用更小的方法/单元文件。大文件组装
在 macOS 上验证过。Windows shell 需要等效的字面量 stdin 处理方式，
该测试并未覆盖这一场景。

远程 ARC-1 的默认 HTTP 请求上限是针对**整个 JSON 请求**的 100 KiB，
其中包含转义和其他参数。本辅助工具不会提高该上限。若要写入更大的内容，
管理员必须显式配置 `ARC1_MAX_HTTP_REQUEST_BYTES`（在 CF 上位于 `.mtaext` 属性中），
或者改用更小的方法/单元编辑。参见
[配置参考](configuration-reference.md)。保存之后，按需复核/回读并激活；
响应丢失时需要先排查再重试。
