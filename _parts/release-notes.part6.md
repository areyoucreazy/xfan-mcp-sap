## 0.1 – 0.8 —— 早期历史（2026-03-31 → 2026-05-06）

这些版本奠定了 ARC-1 的 TypeScript 服务器、BTP 连通性、12 工具面、授权模型
和部署支持。保留它们是为了升级历史。

| 版本 | 日期 | 概要 |
|---|---|---|
| 0.8.0 | 2026-05-06 | 破坏性变更：无状态 HMAC 签名的 OAuth DCR 存储；安全响应头、可选 CORS 和 `ARC1_PUBLIC_URL` |
| 0.7.2 | 2026-04-28 | ETag 源码缓存；`SAPRead` 上的 active/inactive `version`；HANA 检测 |
| 0.7.1 | 2026-04-27 | 恢复 `npx arc-1` 执行 |
| 0.7.0 | 2026-04-26 | 破坏性授权重构；RAP 预检与脚手架 |
| 0.6.10 | 2026-04-20 | 新增 `SAPGit`，即第 12 个工具；ADT 类型探测；NW 7.50 覆盖 |
| 0.6.9 | 2026-04-17 | CDS 影响分析、PrettyPrint、修订版/传输历史、AUTH/FTG2/ENHO 读取、PP 修复 |
| 0.6.8 | 2026-04-16 | 对象包移动、SKTD 文档、503 与 CSRF 重试 |
| 0.6.7 | 2026-04-15 | DCLS、MIME 发现、SAP 错误提示、并发限制器 |
| 0.6.6 | 2026-04-14 | 仅 CI：在 MCP Registry 发布前等待 Docker |
| 0.6.5 | 2026-04-14 | ATC 快速修复、类型规范化、CDS lint、CF/BTP 写入修复 |
| 0.6.4 | 2026-04-14 | 仅 CI：MCP Registry OCI 注解 |
| 0.6.3 | 2026-04-14 | 仅 CI：MCP Registry `mcpName` |
| 0.6.2 | 2026-04-14 | BTP CF 部署、安全默认值、更多写入、包/FLP 管理、传输增强 |
| 0.6.1 | 2026-04-10 | API 发布状态、BSP/UI5 类型、类层级、CTS 协商 |
| 0.6.0 | 2026-04-08 | 破坏性变更：包白名单默认设为 `$TMP` 并强制执行；移除 `allowTransportableEdits` |
| 0.5.0 | 2026-04-08 | 破坏性 scope 变更、二维授权、Zod 校验 |
| 0.4.4 | 2026-04-07 | 仅 CI：原生 arm64 runner |
| 0.4.3 | 2026-04-07 | 仅 CI：为 arm64 拆分依赖阶段 |
| 0.4.2 | 2026-04-07 | 仅 CI：避免 QEMU arm64 崩溃 |
| 0.4.1 | 2026-04-07 | 仅 CI：npm 自升级修复 |
| 0.4.0 | 2026-04-07 | DDIC、DDLX/SRVB、源码手术、缓存、诊断、where-used、abaplint 预设 |
| 0.3.0 | 2026-04-01 | 直连 BTP ABAP Environment 的 OAuth 连通性 |
| 0.2.0 | 2026-03-31 | E2E 基础设施、XML 错误清理、CI 加固、工具改进 |
| 0.1.4 | 2026-03-31 | npm 来源元数据 |
| 0.1.3 | 2026-03-31 | 可信发布需要 npm 11.5+ |
| 0.1.2 | 2026-03-31 | npm OIDC 发布和文档导航 |
| 0.1.1 | 2026-03-31 | 首个 11 工具的 TypeScript 版本 |

### 破坏性变更：0.7.0 授权重构

0.7.0 版本用单一的 action-policy 矩阵取代了旧的授权设置。如果已移除的设置仍然存在，
ARC-1 会在启动时停止。

- 移除 `SAP_READ_ONLY`、`SAP_BLOCK_DATA`、`SAP_BLOCK_FREE_SQL`、`SAP_ENABLE_TRANSPORTS`、
  `SAP_ENABLE_GIT`、`SAP_ALLOWED_OPS`、`SAP_DISALLOWED_OPS`、`ARC1_PROFILE` 和 `ARC1_API_KEY`，以及
  与之对应的 CLI 参数。
- 用显式的选择启用项取代它们：`SAP_ALLOW_WRITES`、`SAP_ALLOW_DATA_PREVIEW`、
  `SAP_ALLOW_FREE_SQL`、`SAP_ALLOW_TRANSPORT_WRITES`、`SAP_ALLOW_GIT_WRITES` 和 `SAP_DENY_ACTIONS`。
  前三项的映射与旧布尔含义相反。
- 用 `ARC1_API_KEYS="key:profile"` 取代 `ARC1_API_KEY`。BTP 部署必须更新
  `xs-security.json` 并重新部署 MTA。

完整的迁移和角色集合检查见[更新 → v0.7 授权重构](updating.md#v07-authorization-refactor-breaking-change)。

## 这些说明如何维护

`CHANGELOG.md` 仍是最完整的机器生成清单。本页只记录用户可见的影响
和措施。

在合并发布 PR 之前，按仓库的
[`/release-notes` 指引](https://github.com/arc-mcp/arc-1/blob/main/.claude/commands/release-notes.md)
以最新优先的顺序添加新条目。概要保持一到两句话，把相关的 PR 归为一组，并把
实现细节移到链接的文档中。`tests/unit/server/release-notes.test.ts` 会检查每个
已发布版本都存在；发布工作流会在每个 GitHub Release 中链接本页。
