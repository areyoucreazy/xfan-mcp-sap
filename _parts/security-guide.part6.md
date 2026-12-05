### Cloud Connector PP 信任链被攻破

这是本地部署 PP 最严重的事件场景 —— 被攻破的 Cloud Connector 主体传播信任链可以假冒任意 SAP 用户。

1. **立即撤销 CA**：从 SAP STRUST 中移除该 CA 证书。
2. **生成新的 CA**：创建新的密钥对，并把新证书导入 STRUST。
3. **更新 Cloud Connector**：轮换 Cloud Connector 的 PP 证书并验证主体模式规则。
4. **审计所有 SAP 活动**：审查入侵窗口期内所有用户的 SM20 记录。

---

## 13. 依赖与供应链安全

你能验证什么取决于你部署的具体产物，所以请使用对应产物的证据。扫描结果干净
意味着扫描器在当时没有发现它所认识的问题。它并不能证明不存在漏洞或恶意包。

### 各产物附带什么

| 产物 | 你可以检查什么 | 它不覆盖什么 |
|---|---|---|
| 从源码构建的 BTP | 你的提交和 lockfile，配合[下方命令](#btp-builds-from-source) | 运行中的应用：Cloud Foundry 在暂存阶段会再次安装依赖 |
| npm 包 | [npm provenance](https://docs.npmjs.com/generating-provenance-statements) 以及 GitHub Release 上的 `arc-1-<version>-sbom.cdx.json`（尽力而为） | 你的安装：该包没有 lockfile，因此 `npm install arc-1@<version>` 可能解析出与 SBOM 所列不同的其他传递依赖版本 |
| Docker 镜像 | 镜像摘要，你可以自行扫描 | 签名的 provenance：BuildKit 的 attestation 未签名，`gh attestation verify` 查不到任何东西。没有镜像 SBOM |
| 单文件可执行程序 | GitHub Release 上的 `SHA256SUMS.txt` | 发布者身份：二进制文件没有代码签名，也没有 SBOM |
| MCPB 包 | 发布产物，构建时做过冒烟测试 | 没有签名，也没有包级 SBOM。构建移除了 `better-sqlite3`，因此 npm SBOM 与它并不完全一致 |
| 扩展 | 你自己的代码和依赖 | 它们运行在 ARC-1 进程内部，不在任何 ARC-1 清单中。参见[扩展](extensions.md) |

要实现可重复的安装，请保留你自己的 lockfile 并使用 `npm ci`，或按摘要固定 Docker 镜像。

### 从源码构建 BTP

`mta.yaml` 会执行 `npm ci` 和 `npm run build`，但不会把 `node_modules` 放进 MTAR。Node.js
buildpack 随后会在暂存阶段再次安装依赖。因此有两个阶段需要记录：
你的构建，以及暂存。

请在你所批准提交的一份干净检出上运行这些命令。它们只读取 lockfile，不安装任何东西。
`npm audit` 会把包名和版本发送到你配置的 npm 注册表。在出现 `high` 或 `critical` 级别
发现时，或审计本身失败时，它会以非零码退出。

```bash
git status --short   # must print nothing
git rev-parse HEAD
npm sbom --package-lock-only --omit=dev --sbom-format=cyclonedx --sbom-type=application > arc-1.cdx.json
npm audit --package-lock-only --audit-level=high

# Only if you deploy the optional AppRouter, which has its own lockfile:
npm sbom --package-lock-only --omit=dev --sbom-format=cyclonedx --sbom-type=application --prefix btp/approuter > approuter.cdx.json
npm audit --package-lock-only --audit-level=high --prefix btp/approuter
```

请将这些与你的构建记录一并保存：

- 提交以及任何本地补丁
- SBOM 和审计结果
- 构建所用的 Node、npm 和 MBT 版本
- MTAR 校验和（`sha256sum mta_archives/*.mtar`）
- 暂存日志中的 Stack、buildpack、Node 和 npm 版本

如果你还希望构建工具出现在 SBOM 中，请去掉 `--omit=dev`。这些命令描述的是 lockfile，
不是暂存后的应用：如果你需要已安装的依赖树或操作系统包，请用你所在平台的工具收集。
不要把 `cf env` 输出、服务密钥或其他
凭据放进记录里。

### CI 中运行的内容

| 控制项 | 位置 | 作用 |
|---|---|---|
| Dependabot —— 根 npm + BTP AppRouter npm + GitHub Actions + Docker | `.github/dependabot.yml` | 每周版本更新；安全更新在有公告发布时单独开 PR，不保证响应时限 |
| 通过 `audit-ci` 执行的 `npm audit` 检查 | `.github/workflows/test.yml`（根 + `btp/approuter`） | 在出现 `high` / `critical` 时让作业失败 |
| 禁用 npm install 钩子 | `.github/workflows/test.yml` + `release.yml`（`NPM_CONFIG_IGNORE_SCRIPTS`） | 依赖的生命周期脚本在 PR CI 和发布运行器上从不执行；显式的构建/测试命令仍然执行 |
| GitHub Dependency Review（PR 差异） | `.github/workflows/dependency-review.yml` | `Dependency security` 在任何依赖范围内新引入 `high` / `critical` 公告时失败；`Dependency licenses` 在被禁许可证时失败 |
| CodeQL SAST（JavaScript/TypeScript、Actions、Python） | GitHub 默认设置 | 发现结果出现在 Security 标签页和 PR 中 |
| Trivy 容器扫描 —— 开发推送 | `.github/workflows/docker.yml` | 不阻断；SARIF 上传到 Security 标签页 |
| Trivy 容器扫描 —— 定时任务 | `.github/workflows/security-scan.yml` | 在 amd64 + arm64 上出现 `HIGH` / `CRITICAL` 时定时任务失败；SARIF 会上传。它会重新构建镜像，因此对你已部署的镜像说明不了任何问题 |
| Trivy 容器扫描 —— 发布 | `.github/workflows/release.yml` | 扫描和 SARIF 上传不阻断；两者都不会拖住 Docker 产物 |
| 显式的 `GITHUB_TOKEN` 权限 | 所有工作流，按工作流或按作业 | 仅在作业需要发布或上传时才有写权限 |
| 第三方 action 的 SHA 固定 | `googleapis/release-please-action`、`docker/*`、`aquasecurity/trivy-action` | 缓解 `tj-actions/changed-files` 2025 供应链攻破类问题；大多数 GitHub 官方 action 仍使用版本标签 |
| npm provenance | `.github/workflows/release.yml`（`npm publish --provenance`） | 每个发布 tarball 都有 Sigstore 证明 |
| npm 生产 SBOM | `.github/workflows/release.yml`（`npm sbom --package-lock-only --omit=dev`） | 尽力而为、不阻断的 CycloneDX JSON 发布产物 |
| `SECURITY.md` 策略 | 仓库根目录 | 私有漏洞报告 + 尽力而为的响应目标 |

!!! warning "这些检查只报告问题，并不能阻止合并。"

    `main` 规则集要求有拉取请求，并阻止强制推送和删除分支，但它
    不要求任何状态检查或代码扫描结果（核查于 2026-11-01）。失败的检查在 PR 上
    是可见的，GitHub 仍然允许合并。可用
    `gh api repos/arc-mcp/arc-1/rules/branches/main` 复核。参见 [SEC-20](roadmap.md#sec-20)。

Docker BuildKit 在 Alpine 软件包仓库变化时不会自动使缓存的 `RUN apk upgrade` 失效。
因此 ARC-1 把 Dockerfile 的最后一个阶段命名为 `runtime`，每次 CI 镜像构建都使用
`no-cache-filters: runtime` 加上 `pull: true`。相对昂贵的原生模块构建阶段保持缓存，
而运行时的软件包升级会重新执行，可以获取新发布的操作系统安全修复。
这并不能修复你已部署的镜像：请迁移到新的摘要。

### 依赖审计策略

lockfile 现在把 `node-forge` 解析为 **1.4.3**，其中包含
[上游的 RSA 验证和 PEM Buffer 修复](https://github.com/digitalbazaar/forge/blob/v1.4.3/CHANGELOG.md)。
临时的 `GHSA-86w9-cpqp-85rv` 风险豁免已从 `audit-ci.json` 中移除。
高危/严重公告（包括该公告被重新引入）以及审计失败都会让 CI 作业失败。

临时的 `picomatch` 豁免也已移除：
[`GHSA-fc5q-39xc-vjpf`](https://github.com/advisories/GHSA-fc5q-39xc-vjpf) 已于
2026 年 11 月 18 日撤回，因为它并非安全问题。`audit-ci.json` 中没有任何公告豁免；
高危/严重发现和审计失败仍然是阻断性的。

运行 `npm run audit:ci` 和 `npm run audit:ci -- --directory btp/approuter` 可复现 PR
检查。两者都在保留现有的可选依赖省略的前提下审计生产依赖和开发依赖。
Dependency Review 中单独、按版本限定的 BSD 许可证选择并不属于漏洞豁免。
Dependabot、GitHub Dependency Review 和容器扫描仍保持启用。

### GitHub 原生安全功能（已验证启用）

这些开关位于仓库的 Settings → Code security 页面。通过 REST 暴露的扫描/更新设置已于 **2026-11-01** 复核；下面仅在 UI 中可见的分组更新和恶意软件告警设置仍保留 **2026-05-08** 的观察结果，需要管理员重新确认。

| 功能 | API 验证 | 状态 |
|---|---|---|
| Dependabot 告警 | `gh api repos/arc-mcp/arc-1/vulnerability-alerts -i \| head -1` → `HTTP/2.0 204` | ✅ 已启用 |
| Dependabot 安全更新 | `gh api repos/arc-mcp/arc-1 --jq '.security_and_analysis.dependabot_security_updates.status'` → `"enabled"` | ✅ 已启用 |
| Dependabot 版本更新 | 读取 `.github/dependabot.yml`（在仓库根目录）—— 与安全更新同时开启；在 [Insights → Dependency graph → Dependabot](https://github.com/arc-mcp/arc-1/network/updates) 中验证活动 | ✅ 已启用 |
| Dependabot 分组安全更新 | 在 Settings → Code security 中开启；没有公开的 REST 字段 —— 通过查看任何自动打开的安全 PR 来验证（按生态把多条公告合并为一个 PR） | ✅ 已启用 |
| Dependabot 恶意软件告警 | 在 Settings → Code security 中开启；没有公开的 REST 字段 —— 只能通过告警触发时的 Security 标签页验证 | ✅ 已启用 |
| 密钥扫描 | `gh api repos/arc-mcp/arc-1 --jq '.security_and_analysis.secret_scanning.status'` → `"enabled"` | ✅ 已启用 |
| 推送保护 | `gh api repos/arc-mcp/arc-1 --jq '.security_and_analysis.secret_scanning_push_protection.status'` → `"enabled"` | ✅ 已启用 |
| 私有漏洞报告 | `gh api repos/arc-mcp/arc-1/private-vulnerability-reporting --jq .enabled` → `true` | ✅ 已启用 |

未启用的可选开关（有意为之 —— 列在这里是为了让缺失有据可查，而非悄无声息）：

- `secret_scanning_non_provider_patterns` —— 自定义正则模式。默认关闭；只有在需要扫描项目特定的密钥格式时才值得开启（我们不需要）。
- `secret_scanning_validity_checks` —— 询问上游提供商泄露的令牌是否仍然有效。关闭是因为对这种规模的项目而言，噪音/价值权衡不值得；如果有效性 API 稳定下来且客户提出要求，可以重新评估。

用户账户层面的建议（无法通过仓库设置强制执行）：项目维护者还应在[用户级别](https://github.com/settings/security_analysis)开启推送保护，
它能捕获推送到维护者提交代码的*任何*仓库（包括 `arc-1` 的私有分叉）中的密钥。

### 作为运维人员验证整条链路

```bash
# Run these in a new, empty directory, on a machine without SAP credentials.

# 1. npm package — verify registry signatures and provenance of the installed tree.
# --ignore-scripts skips the native better-sqlite3 build: this is for inspection, not for running.
npm init -y
npm install --ignore-scripts --save-exact arc-1@<version>
npm audit signatures
# Expected: every package has a verified registry signature; some also have verified attestations.

# 2. npm package — download and inspect the production dependency SBOM
VERSION=<version>
gh release download "v${VERSION}" \
  --repo arc-mcp/arc-1 \
  --pattern "arc-1-${VERSION}-sbom.cdx.json"
jq -e --arg version "$VERSION" '
  .bomFormat == "CycloneDX" and
  .metadata.component.name == "arc-1" and
  .metadata.component.version == $version and
  .metadata.component.type == "application"
' "arc-1-${VERSION}-sbom.cdx.json"
# Expected: true

# 3. Installed npm dependency graph — review current advisories
npm audit --audit-level=high
# Nonzero exit means advisories at or above the threshold need review.

# 4. Docker image — scan the digest you deploy with the same scanner CI uses
trivy image ghcr.io/arc-mcp/arc-1@sha256:<digest> \
  --platform linux/amd64 \
  --severity HIGH,CRITICAL \
  --exit-code 1
# Nonzero exit means HIGH/CRITICAL findings need review.

# 5. View the full advisory history for the project
open https://github.com/arc-mcp/arc-1/security/advisories
```

发布 SBOM 只涵盖来自根 `package-lock.json` 的生产 npm 依赖图。它的
发布被有意设为**不阻断**。生成、校验或 GitHub 上传出错
仍然会在 `publish-npm-sbom` 作业中可见，但 `continue-on-error: true` 会阻止它让
npm、Docker、MCPB 或 MCP Registry 发布失败或被阻塞。维护者可以事后重新生成并补上
缺失的产物。
