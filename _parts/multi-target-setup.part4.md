## VS Code 和 GitHub Copilot 配置

两种端点风格在 `.vscode/mcp.json` 中都使用常规的 XSUAA OAuth/DCR 流程。

单系统对话请使用固定端点：

```json
{
  "servers": {
    "arc-1-a4h-100": {
      "type": "http",
      "url": "https://<arc1-route>/A4H/100/mcp"
    }
  }
}
```

大型环境或需要对比多个系统的对话请使用聚合端点：

```json
{
  "servers": {
    "arc-1-multi": {
      "type": "http",
      "url": "https://<arc1-route>/multi/mcp"
    }
  }
}
```

当某次对话绝不应切换目标时，优先使用固定端点。当配置大量固定连接会导致客户端/OAuth 注册过多时，优先使用
聚合端点。聚合选择会带来选错目标的保密风险：如果每一层策略都允许，已授权的模型可能会在错误的目标上读取数据或执行
SQL。请使用清晰的 description，除非确有必要否则关闭数据/SQL，并在该风险不可接受时把外形相似的生产/非生产系统分开。

## 快速排障

| 症状 | 检查项 |
|---|---|
| 应用无法保持启动状态 | 检查 `cf logs arc1-mcp-server --recent`。缺少必需的服务绑定或实例配置无效会导致启动失败；仅仅是没有发现任何目标并不会导致失败。 |
| 健康检查报告 `error` | 以管理员身份通过 `/multi/mcp` 调用 `SAPTargets`；检查服务绑定以及[按模式区分的目录上限](multi-target-administration.md#discovery-conflicts-and-the-256-target-ceiling)。 |
| 目标缺失 | 确认子账号 scope、精确的 `arc1.enabled=true`、真实的 SID/client 以及可选别名的格式、冲突情况，然后重启。 |
| `SAPTargets` 缺失 | 它仅在聚合模式下存在。Reader 需要在标准访问（`standard`）下有多个激活目标，或在过滤模式下有多个已授权的激活目标。Admin 在授予零个/一个/多个授权时都能看到它。检查是否刚完成登录，以及 `SAP_DENY_ACTIONS` 是否拒绝了 `SAPTargets`。 |
| Viewer 看不到任何 SAP 工具 | 在没有激活目标时，或在强制模式下没有已授权的激活目标时，这是预期行为。Admin 可用 `SAPTargets` 做诊断；更改授权前请遵循[目标授权生命周期](multi-target-administration.md#target-authorization-lifecycle)。 |
| `BASIC_AUTH_DISABLED` | 该 destination 是 Basic，但部署时未显式设置 `ARC1_MULTI_TARGET_ALLOW_BASIC_AUTH=true`。仅在接受共享身份模型后再启用，重新部署，并保持单实例。 |
| `BASIC_PREEMPTIVE_DISABLED` | 移除 `Preemptive=false` 或将其设为 `true`，然后重启。 |
| `BASIC_CREDENTIALS_MISSING` | 为 Basic destination 添加非空的 `User` 和 `Password` 后重试；无需重启。 |
| `BASIC_CREDENTIALS_INVALID` | 移除 Basic 用户名中的 `:` 或其周围的空白字符，检查凭据，无需重启即可重试。 |
| `DESTINATION_AUTH_SETUP_FAILED` | 请求时的 destination 查找或认证设置失败。检查 Destination/Connectivity 服务以及请求 ID；仅在瞬时故障或配置修复后重试。 |
| `PP_SETUP_FAILED` | 检查该用户的 PP 映射、destination 和 Cloud Connector；修复后无需重启即可重试。 |
| `CLOUD_CONNECTOR_ACCESS_DENIED` | Connectivity 代理无法暴露或放行该目标。PP：匹配已审查的 HTTPS/X.509 PP 映射。Basic：匹配已审查的 Basic OnPremise 映射；它不需要 PP 身份证书。两种情况都要放行所需的 ADT 路径，然后无需重启即可重试。 |
| `SAP_AUTHENTICATION_FAILED` | PP：修复映射/登录后重试。Basic：ARC-1 会屏蔽该凭据 generation 以避免账户锁定；请轮换 destination 的 `User`/`Password`，然后无需重启即可重试。 |
| `SAP_AUTHORIZATION_DENIED` | PP：修正被传播用户的 SAP 角色后重试。Basic 金丝雀：修正技术用户的最小权限 ADT 角色，然后重启 ARC-1 以清除被屏蔽的 generation，或轮换为已审查的凭据并热重试。 |
| `SAP_TARGET_BUSY` | Basic 目标的有界请求闸门正忙；请在当前调用完成后重试。持续出现说明共享 Basic 目标不适合当前负载。 |
| `SAP_TARGET_TEMPORARILY_UNAVAILABLE` | Basic 金丝雀遇到了瞬时的网络、超时、限流、SAP 5xx 或无法识别的非登录 2xx 响应。检查 SAP/中间件的健康状况后重试；该凭据 generation 未被屏蔽。 |
| `TARGET_CONFIG_CHANGED` | 审查该 destination 变更并重启 ARC-1。 |
| Copilot 用 `must NOT have additional properties` 拒绝有效的聚合输入 | 更改连接或工具表面后，执行 **Developer: Reload Window** 并开启新的对话。Copilot 0.70.0 会按工具名缓存校验器；重置 MCP 工具或重启服务器都无法清除该缓存。请让固定/聚合条目彼此分开，并保留必需的 `target`。参见[客户端恢复](ide-integration.md#if-a-link-does-not-open)和 [VS Code #321662](https://github.com/microsoft/vscode/issues/321662)。 |
| 数据/SQL 操作缺失或被拒绝 | 检查实例上限、目标属性、XSUAA 角色和 SAP 授权。 |

<a id="not-in-v1"></a>

关于所有诊断代码、运维容量规划、完整的延迟功能清单以及
生产检查清单，请继续阅读
[多目标管理](multi-target-administration.md)。
