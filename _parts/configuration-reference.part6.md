## v0.7 中已移除（将导致启动失败）

ARC-1 会检测到这些旧标识符，并带着迁移提示退出。升级前请先替换：

| 已移除 | 替代方案 |
|---|---|
| `SAP_READ_ONLY` | `SAP_ALLOW_WRITES`（取值相反——设为 `true` 以启用写入） |
| `SAP_BLOCK_DATA` | `SAP_ALLOW_DATA_PREVIEW`（取值相反） |
| `SAP_BLOCK_FREE_SQL` | `SAP_ALLOW_FREE_SQL`（取值相反） |
| `SAP_ENABLE_TRANSPORTS` | `SAP_ALLOW_TRANSPORT_WRITES` + `SAP_ALLOW_WRITES=true` |
| `SAP_ENABLE_GIT` | `SAP_ALLOW_GIT_WRITES` + `SAP_ALLOW_WRITES=true` |
| `SAP_ALLOWED_OPS` / `SAP_DISALLOWED_OPS` | `SAP_DENY_ACTIONS` |
| `ARC1_PROFILE` | 各个 `SAP_ALLOW_*` 标志（参见[配方](#recipes)） |
| `ARC1_API_KEY`（单个） | `ARC1_API_KEYS="key:profile"` |

完整迁移指南：[updating.md](updating.md#v07-authorization-refactor-breaking-change)。

---

## 另请参见

- [配置优先级](configuration-precedence.md)——CLI 与环境变量与 `.env` 的关系，以及在 npx / 本地 / Docker / BTP 下有哪些差异。
- [授权与角色](authorization.md)——三层模型、scope 语义、能力要求。
- [企业认证](enterprise-auth.md)——第 A 层 / 第 B 层共存矩阵。
- [`.env.example`](https://github.com/arc-mcp/arc-1/blob/main/.env.example)——带行内注释的分组模板。
- 启动时的有效配置：ARC-1 在每次启动时都会记录 `auth: MCP=[…] SAP=[…]` 以及一行安全摘要。如有疑问，请先看这里。
