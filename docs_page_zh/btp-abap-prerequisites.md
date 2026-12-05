# BTP ABAP 环境：SAP 侧的前提条件

在配置 ARC-1 之前，**在 SAP 和 BTP 中必须成立的条件**。这些都不是 ARC-1 特有的要求 —— 它们是 Eclipse ADT 所需的准备，相关流程归 SAP 所有，因此本页是一份检查清单加上容易踩的坑，而不是 SAP 文档的副本。如果 ADT 已经可以登录并创建对象，直接跳到 [BTP ABAP 环境设置](btp-abap-environment.md)。

## 检查清单

| # | 条件 | 责任方 | ARC-1 为什么需要它 |
|---|---|---|---|
| 1 | 一个 ABAP Environment 服务实例 | BTP 子账号管理员 | ARC-1 调用的 ADT 端点 |
| 2 | 与 SAP Cloud Identity Services（booster）的信任关系 | BTP 子账号管理员 | 没有它就没有 SSO 登录，只有一个失效的经典登录表单 |
| 3 | 为每位用户分配 `SAP_BR_DEVELOPER` 业务角色 | ABAP 环境管理员 | 没有该角色就拒绝 ADT 访问 —— ADT 和 ARC-1 皆然 |
| 4 | 该实例的一个服务密钥 | BTP 子账号管理员 | 本地 OAuth 登录，或按用户 Destination 的 OAuth 客户端 |
| 5 | 一个开发包（不能是 `ZLOCAL`，也不能是 `$TMP`） | ABAP 开发人员 | 仅写操作需要 —— 见[在 BTP 上写入对象](btp-abap-environment.md#在-btp-上写入对象) |

## 1. 配置实例

[Getting Started with a Customer Account in the ABAP Environment](https://help.sap.com/docs/btp/sap-business-technology-platform/getting-started-with-customer-account-in-abap-environment) 给出了操作流程；[Get an Account on SAP BTP to Try Out Free Tier Service Plans](https://developers.sap.com/tutorials/btp-free-tier-account..html) 介绍账号本身。对 ARC-1 而言有两点很重要：创建实例时要带 `"is_development_allowed": true`（否则 ADT 进而 ARC-1 都会被拒绝），并预期配置过程需要 30–60 分钟。

没有客户账号时，SAP 的试用路径最终也走到同样的地方：
[SAP BTP ABAP Environment: Create a Trial User](https://developers.sap.com/mission.abap-env-trial-user.html)。

!!! note "免费套餐"
    `free` 套餐需要基于消耗的商业模式（PAYG 或 BTPEA），限制为**一个系统**和 **90 天**（自 2024 年 4 月 3 日起），且不提供 SLA；在这 90 天内你可以无损切换到标准套餐。免费套餐的系统**每晚都会停止**，必须手动从 **Landscape Portal** 重启 —— 对 ARC-1 而言，系统已停止看起来就像连接失败（`ECONNREFUSED` / 超时），而不是认证问题。当前的限制：
    [Service Plans and Metering](https://help.sap.com/docs/sap-btp-abap-environment/abap-environment/commercial-information)。

## 2. 运行 booster

新配置的实例**不支持基于密码的登录** —— 经典的 *Benutzer/Kennwort* 表单会出现，但没有可用凭据。booster **Prepare an Account for ABAP Development**（BTP Cockpit → Global Account → **Boosters**）会建立到 SAP Cloud Identity Services 的信任关系，使登录重定向到 IAS，并把你设为初始管理员：
[Use a Booster for creating a Subaccount with an ABAP Environment](https://developers.sap.com/tutorials/btp-ea-onboard-05-abapb..html)。

如果之后缺少 **Web Access for ABAP** 订阅，请从子账号的 Service Marketplace 添加 —— 第 3 步中的管理应用在那里运行。

## 3. 分配开发人员角色

booster 只分配**管理员**角色。每个使用 ARC-1（或 ADT）的人还需要 **`SAP_BR_DEVELOPER`** 业务角色，在实例的管理启动台中分配（**View Dashboard** → **Maintain Business Users**）：
[Assigning the ABAP Developer User to the ABAP Developer Role](https://help.sap.com/docs/btp/sap-business-technology-platform/assigning-abap-developer-user-to-abap-developer-role)
· [Required Business Roles](https://help.sap.com/docs/sap-btp-abap-environment/abap-environment/required-business-roles)。
开发人员超过少数几位时，改由身份提供方开通：
[Provision Users into your SAP BTP ABAP Environment](https://developers.sap.com/tutorials/abap-environment-ips..html)。

没有该角色时，ADT 和 ARC-1 都会报错：*"You have not been successfully logged on. Make sure the developer role is assigned to the user."*

## 4. 创建服务密钥

在 cockpit 中于 ABAP 实例上创建并下载 JSON。ARC-1 只读取四个字段 —— `url`（ABAP 系统）、`uaa.url`、`uaa.clientid`、`uaa.clientsecret` —— 并将其用于[本地浏览器登录](btp-abap-environment.md#本地开发服务密钥-浏览器登录)，或作为[按用户 Destination](btp-abap-environment.md#推荐带按用户-destination-的-btp-部署)的 OAuth 客户端。

!!! danger "保护服务密钥"
    该密钥包含一个 OAuth 客户端密钥。ARC-1 的 ADT 流程还需要交互式的用户认证以及该用户的 SAP 授权；仅凭密钥并不等于不受限制的 ABAP 访问权限。请把它放在仓库之外（例如 `~/.config/arc-1/`），绝不提交。ARC-1 的 `.gitignore` /
    `.dockerignore` / `.cfignore` 匹配 `*service-key*.json` 只是兜底措施。

!!! warning "使用 `.abap.` 主机，不要用 `.abap-web.`"
    服务密钥中的 `url` 是 **API 主机**（`https://<guid>.abap.<region>.hana.ondemand.com`）——
    这才是 ADT 和 ARC-1 调用的地址。`.abap-web.` 主机是 Fiori 启动台，会返回登录 HTML 而不是 ADT 响应（[#301](https://github.com/arc-mcp/arc-1/issues/301)）。

## 5. 用 Eclipse ADT 验证

在动手碰 ARC-1 之前，先连接 ADT 并打开一个对象：走的是同一套登录和授权路径，因此能把“SAP 未就绪”和“ARC-1 配置错误”区分开。
[Install the ADT plugin](https://developers.sap.com/tutorials/abap-install-adt..html) →
[Create an ABAP Cloud Project](https://developers.sap.com/tutorials/abap-environment-create-abap-cloud-project..html)
（浏览器登录，或用第 4 步的密钥选择 **Use a Service Key** —— 与 ARC-1 使用的同一个密钥）。

## 6. 开发包（仅写操作）

这里不存在 `$TMP`；软件组件 **`ZLOCAL`** 扮演这个角色，而它的 `ZLOCAL`
*结构* 包无法承载开发对象，因此要在其下创建一个开发子包 ——
[教程步骤](https://developers.sap.com/tutorials/abap-environment-console-application..html)
（“Create ABAP package”），或者让 ARC-1 用 `SAPManage(action="create_package")` 来完成
（[在 BTP 上写入对象](btp-abap-environment.md#在-btp-上写入对象)）。若要使用可传输的代码而非本地 `ZLOCAL`，请创建自己的
[软件组件](https://help.sap.com/docs/sap-btp-abap-environment/abap-environment/software-components)。

## 故障排查（SAP 侧）

| 现象 | 原因 / 修复 |
|---|---|
| 出现经典 *Benutzer/Kennwort* 表单而不是 SSO 重定向 | 没有运行 booster —— 没有 IAS 信任关系（第 2 步）。 |
| "You have not been successfully logged on…" | 缺少 `SAP_BR_DEVELOPER`（第 3 步）。业务角色与 BTP 角色集合是两回事。 |
| 分配角色时提示 "Entity is currently being edited by another user" | 某个 booster 或浏览器会话仍占用该用户记录。关闭启动台标签页，等待 1–2 分钟后重试。 |
| Broker 报错 `/admin_email must NOT have fewer than 6 characters…` | 实例参数中缺少或无效的邮箱（第 1 步）。 |
| 配置失败 | 缺少 `abap` entitlement、该区域/商业模式下的套餐不可用、已存在免费实例，或子账号中未启用 Cloud Foundry。 |
| 部分 ADT 端点返回 403，尽管登录正常 | 业务角色缺少该授权；跨系统 ATC 场景还需要通信排列（`SAP_COM_0763` 配置、`SAP_COM_0901` 测试集成）。 |

然后继续阅读 [BTP ABAP 环境设置](btp-abap-environment.md)。
