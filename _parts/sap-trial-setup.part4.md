这会强制下次登录时再次出现 Initial Setup 向导。

---

## 集成测试

### 在本地运行

TypeScript/Vitest 集成测试套件需要一个已授权、可丢弃的测试系统。
它会执行写操作并创建测试对象；不要把它指向生产系统。
设置 `tests/integration/helpers.ts` 读取的凭据：

```bash
npm ci
export TEST_SAP_URL=https://your-sap-host
export TEST_SAP_USER=DEVELOPER
export TEST_SAP_PASSWORD='YOUR_CURRENT_PASSWORD'
export TEST_SAP_CLIENT=001

npm run test:integration
```

这些测试会创建临时对象、调用受支持的 ADT 操作，并在测试钩子中尝试
清理。运行中断后，要检查清理失败的情况和残留的对象。
部分测试套件还需要额外的 fixture 或显式开启。

### 测试类别

| 类别 | 来源 / 命令 | 覆盖范围 |
|----------|------------------|----------|
| 读操作与诊断 | `tests/integration/adt.integration.test.ts` | 发现、源代码、元数据、搜索、诊断及后端能力检查 |
| CRUD 生命周期 | `npm run test:integration:crud` | 对受支持对象类型的创建、读取、更新、激活和删除 |
| 上下文与缓存 | `tests/integration/context.integration.test.ts`、`cache.integration.test.ts` | 依赖上下文与源新鲜度 |
| MCP 端到端 | `npm run test:e2e` | 通过运行中的 ARC-1 服务器发起工具调用；配置见[本地开发](local-development.md) |
| 慢速操作 | `npm run test:integration:slow` | 显式的慢速配置，与默认的集成测试运行分开 |

### 被跳过的测试

是否跳过取决于目标系统的版本、fixture、授权和主动开启的设置。
每一条原因都要读；被跳过的测试不能证明某个操作是可用的。缺少必需的
SAP 凭据会导致主测试套件的准备阶段失败。

参见 [skip taxonomy](https://github.com/arc-mcp/arc-1/blob/main/docs/integration-test-skips.md)，
并运行 `npm run test:integration:skip-summary` 获取分组报告。

### 已知的测试失败

要结合当前源码和 SAP 响应来排查失败。试用系统缺少某项特性可以作为
分类跳过的理由；但意外的 401、403、5xx 或清理失败仍然需要诊断。
增加工作进程并不会让所有测试在每个 SAP 版本上都有效。

### 运行单个测试

使用 Vitest 的 `-t` 选项并指定当前的测试名称：

```bash
npm run test:integration -- tests/integration/adt.integration.test.ts -t 'gets installed components'
```

### 运行默认测试配置

```bash
npm run test:integration
```

默认配置会排除 `*.slow.integration.test.ts`。除非用 `TEST_FILE_PARALLELISM=true`
开启受限的并行运行，否则文件按顺序执行。

---

## GitHub Actions CI

### 工作流概览

工作流定义在 `.github/workflows/test.yml`：

```
pull_request / workflow_dispatch
      │
      ├── mta-validate (Node 22)
      │     └── npm run btp:validate
      │
      ├── test (Node 22 + 24)
      │     ├── npm run lint
      │     ├── npm run typecheck
      │     ├── npm test
      │     └── npm run test:coverage            ← informational
      │
      ├── integration (Node 22, internal PR/manual dispatch)
      │     ├── authenticated ADT preflight using TEST_SAP_* secrets
      │     └── npm run test:integration
      │
      ├── e2e (Node 22, after integration)
      │     ├── authenticated ADT preflight using TEST_SAP_* secrets
      │     └── npm run test:e2e through a local ARC-1 server
      │
      └── reliability-summary
            └── npm run test:assert-execution
```

只有满足以下条件时，连接真实 SAP 的作业才会运行：
- 内部 pull request 被创建或更新，且 PR 标题未被 `docs:` 或 `chore:` 规则拦截
- 工作流被手动触发

外部 fork 的 PR 会跳过连接真实 SAP 的作业，因为 GitHub 不会把仓库机密传递给它们。

### GitHub Secrets 设置

集成测试和 E2E 测试从名为 `TEST_SAP_*` 的仓库机密中读取凭据。

**设置所需的机密：**

```bash
gh secret set TEST_SAP_URL      --repo <owner>/<repo> --body "https://<your-sap-host>"
gh secret set TEST_SAP_USER     --repo <owner>/<repo> --body "<sap-user>"
gh secret set TEST_SAP_PASSWORD --repo <owner>/<repo> --body "<sap-password>"
gh secret set TEST_SAP_CLIENT   --repo <owner>/<repo> --body "001"
```

只有当试用系统使用自签名证书时，才把 `TEST_SAP_INSECURE=true` 设为仓库机密。

**验证：**

```bash
gh secret list --repo <owner>/<repo>
```

**触发一次手动运行：**

```bash
gh workflow run test.yml --repo <owner>/<repo>
```

### CI 特有的注意事项

**运行时与依赖缓存：** 这是一个 Node.js/TypeScript 项目。该工作流
使用 `actions/setup-node` 和 `npm ci`；没有 Go 工具链，也没有 Go module 缓存。

**测试超时：** 默认的集成配置允许每个测试 30 秒、每个钩子 60 秒。
单个测试套件可以覆盖这些值。慢速测试有单独的配置和手动触发的
`sap-slow-tests.yml` 工作流。

**SAP 容量：** 连接真实 SAP 的 CI 作业需要协调对共享目标系统的访问。本地运行
同样会争抢 SAP 资源，因此在小型的试用系统上不要让它们与 CI 重叠执行。
在增加容量或缩短超时之前，先排查会话增长和 503 响应。

---

## 故障排查

### SAP 在 ADT 上返回 401，但在 `/sap/bc/ping` 上返回 403

检查密码、client、用户锁定状态和 ADT 授权。这两个
HTTP 状态码都不能证明密码正确或用户已被锁定。
参见[用户访问与 SU01](#unlocking-the-developer-user)。
