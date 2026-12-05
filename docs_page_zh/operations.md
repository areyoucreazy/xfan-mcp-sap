# 运维概览

当 ARC-1 完成首次安全读取后再使用本页。本页把服务负责人引导到正确的
运维操作手册，同时避免把平台部署、目标诊断、性能控制和
事件响应混在一个长页面里。

## 选择运维任务

| 任务 | 从这里开始 |
|------|------------|
| 运维一个 SAP BTP Cloud Foundry 部署 | [BTP 管理](btp-administration.md) |
| 诊断多目标 destination、排除项、身份或路由 | [多目标管理](multi-target-administration.md) |
| 升级、回滚或固定版本 | [更新](updating.md) |
| 排查失败的工具调用或关联请求 ID | [日志分析](log-analysis.md) |
| 防止失控客户端影响 SAP，或规划并发容量 | [限流](rate-limiting.md) |
| 选择或排查基于请求的缓存 | [缓存](caching.md) |
| 验证 API key、OIDC、XSUAA、角色或 Principal Propagation | [认证测试流程](auth-test-process.md) |
| 在对外暴露之前审查生产控制措施 | [生产安全](security-guide.md) |

## 共通运维模型

无论部署在哪个平台：

1. 确定确切的 ARC-1 版本、路由、目标、用户和请求 ID；
2. 在调查 SAP 之前，先确认实例安全上限和调用方的 scope；
3. 区分 ARC-1 认证与 SAP 身份、SAP 授权；
4. 做出最小且可逆的配置变更；
5. 重新测试一次安全读取和预期的否定边界；以及
6. 把应急的运行时变更并入持久化的部署配置。

ARC-1 的健康状态只表示进程正在运行。它并不能证明 Destination Service、
Principal Propagation、SAP 授权、可用的目标注册表、数据/SQL 策略或 MCP 客户端
token 新鲜度均无问题。

## 各平台的责任归属

### SAP BTP Cloud Foundry

使用 [BTP 管理](btp-administration.md)处理配置归属、重启/re-stage/重新部署
决策、XSUAA 角色集合、DCR 签名密钥、扩缩容、升级、回滚和客户
交接。关于初始配置或拓扑选择，请回到
[SAP BTP：从这里开始](btp-overview.md)。

### Docker 或其他共享主机

使用 [Docker 指南](docker.md)了解镜像、卷、网络和容器生命周期细节。
然后应用同样的[更新](updating.md)、[日志](log-analysis.md)、
[限流](rate-limiting.md)、[缓存](caching.md)和
[安全](security-guide.md)控制措施。在把 HTTP 传输暴露到网络之前，确保已提供
TLS 和 Layer A 认证。

### 本地开发

本地 stdio 和测试环境不是生产服务。开发者工作流请使用
[本地开发](local-development.md)，而
[认证测试流程](auth-test-process.md)仅在验证 HTTP 认证
路径时使用。

## 需要保留的事件证据

只收集不含机密的证据：

- ARC-1 版本和配置来源，不含凭据或 token；
- 时间戳、请求/关联 ID、公共目标 ID、操作、状态和耗时；
- 相关的 ARC-1 审计/应用日志记录；
- 适用时的 Cloud Foundry 实例和服务绑定健康状况；
- 由各自管理员负责的 Cloud Connector 和 SAP 错误参考信息；以及
- 最后一次已知正常的版本和回滚流程。

绝不要把未脱敏的 `cf env`、含凭据的 destination 导出、bearer token、
Principal Propagation 断言、cookie 文件或 SAP 密码粘贴到 issue 或支持聊天中。
