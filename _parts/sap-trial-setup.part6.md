### 4. 用户映射

在客户端 `001` 中，按[证书映射](principal-propagation-setup.md#certificate-mapping-certrule-or-vusrextid)创建 CERTRULE 规则和 SU01 邮箱地址。
如果 CERTRULE 转储时出现 `STRING_OFFSET_TOO_LARGE`，说明表 `USRCERTRULE` 中存在损坏的规则。在一次性试用环境中，
以 `a4hadm` 身份删除该客户端的规则（`hdbsql -U DEFAULT -d HDB`）：

```sql
DELETE FROM SAPA4H.USRCERTRULE WHERE CLIENT = '001';
```

然后重启容器（`docker stop -t 7200 a4h && docker start a4h`），重复执行
[证书安装](#3-https-certificate-and-trust)，并重新创建该规则。

### 5. Destination 与 ARC-1

按[通用指南的第 1 步](principal-propagation-setup.md#step-1-create-the-btp-destination)创建 Destination，
URL 为 `http://a4h-abap:50001`，代理类型为 `OnPremise`，认证方式为 `PrincipalPropagation`，`sap-client` 为 `001`。对于单目标 `/mcp`，
将最小权限的 Basic 启动 Destination 指向 HTTP 映射 `http://a4h-abap:50000`。然后
[配置 ARC-1](principal-propagation-setup.md#step-4-configure-arc-1)，并
[测试](principal-propagation-setup.md#step-5-test)，一次只验证一个边界。
