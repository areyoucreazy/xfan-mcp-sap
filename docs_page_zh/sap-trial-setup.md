# SAP ABAP Platform Trial 2023 — 自托管配置指南

本文描述如何在 Linux 服务器（例如 Hetzner Cloud）上运行 SAP ABAP Platform Trial 2023 Docker
容器，为 ADT 访问做好配置，通过 Cloud Connector 把它连接到 SAP BTP，接好集成测试
套件和 GitHub Actions CI，并把它用作主体传播后端。

> **安全提示：** 本指南有意省略服务器 IP/主机名。
> 绝不把连接 URL、凭据或许可证密钥提交到仓库。

---

## 架构

```
Internet
    │
    │  HTTPS :443          HTTPS :8443
    ▼                      ▼
┌─────────────────────────────────────────────────────┐
│  Linux host (Hetzner Cloud)                         │
│                                                     │
│  nginx (reverse proxy + TLS termination)            │
│  ├── :443  → localhost:50000  (ABAP ICM HTTP)       │
│  └── :8443 → 172.17.0.2:8443 (CC admin, SSL pass)  │
│                                                     │
│  Docker container "a4h"  (172.17.0.2)              │
│  ├── SAP ABAP Platform Trial 2023                   │
│  │   └── ICM listening on :50000 (HTTP)             │
│  └── SAP Cloud Connector 2.18                       │
│      └── Tomcat listening on :8443 (HTTPS)          │
│          └── outbound tunnel → BTP Connectivity     │
└─────────────────────────────────────────────────────┘
    │
    │  Outbound HTTPS (tunnel to BTP)
    ▼
┌──────────────────────────────┐
│  SAP BTP (us10)              │
│  ├── Connectivity Service    │
│  ├── Destination Service     │
│  └── Subaccount "dev"        │
└──────────────────────────────┘
```

**流量走向：**

| 用例 | 路径 |
|----------|------|
| ADT / 集成测试 | `https://<host>` → nginx:443 → ABAP:50000 |
| CC 管理面板 | `https://<host>:8443` → nginx:8443 → CC:8443 |
| BTP → 本地部署 ABAP | BTP Connectivity → CC 隧道 → `localhost:50000` |

Cloud Connector 已包含在 `sapse/abap-cloud-developer-trial:2023`
镜像中，并在同一容器内作为独立的 Java 进程运行。

---

## 目录

1. [前置条件](#前置条件)
2. [服务器设置](#服务器设置)
3. [SAP ABAP Trial 容器](#sap-abap-trial-容器)
   - [拉取镜像](#拉取镜像)
   - [启动容器](#启动容器)
   - [磁盘空间警告](#磁盘空间警告)
4. [SAP 系统配置](#sap-系统配置)
   - [许可证安装](#许可证安装)
   - [工作进程调优](#工作进程调优)
   - [用户访问](#用户访问)
   - [解锁 DEVELOPER 用户](#解锁-developer-用户)
5. [HTTPS / 反向代理配置](#https-反向代理配置)
6. [Cloud Connector 配置](#cloud-connector-配置)
   - [启动 Cloud Connector](#启动-cloud-connector)
   - [CC 管理端的 Nginx HTTPS 代理](#cc-管理端的-nginx-https-代理)
   - [CC 初始配置](#cc-初始配置)
   - [把 CC 连接到 BTP](#把-cc-连接到-btp)
   - [添加系统映射](#添加系统映射)
   - [添加资源](#添加资源)
   - [重置密码](#重置密码)
7. [集成测试](#集成测试)
   - [本地运行](#在本地运行)
   - [测试分类](#测试类别)
   - [被跳过的测试](#被跳过的测试)
   - [已知测试失败](#已知的测试失败)
   - [运行特定测试](#运行单个测试)
8. [GitHub Actions CI](#github-actions-ci)
   - [工作流概览](#工作流概览)
   - [GitHub Secrets 配置](#github-secrets-设置)
   - [CI 特有的注意事项](#ci-特有的注意事项)
9. [故障排查](#故障排查)
10. [通过 Cloud Connector 实现主体传播](#通过-cloud-connector-实现主体传播)

---

## 前置条件

- 一台至少 **16 GB 内存**、**4 个 CPU 核**、**150 GB
  磁盘**的 Linux 服务器（SAP 容器镜像压缩后约 80 GB）。
- 已安装 Docker（或 Podman）。
- 服务器上的 root 或 `sudo` 权限。
- 一条把子域名指向服务器 IP 的 DNS A 记录（用于 HTTPS）。
- 一份针对你硬件密钥的 SAP 许可证文件（从 SAP 试用门户获取）。

---

## 服务器设置

### 安装 Docker

```bash
# Debian / Ubuntu
apt-get update
apt-get install -y docker.io
systemctl enable --now docker
```

### 检查磁盘空间

SAP 镜像很大。拉取前先确认空间充足：

```bash
df -h /var/lib/docker
```

---

## SAP ABAP Trial 容器

### 拉取镜像

官方 SAP ABAP Cloud Developer Trial 镜像可从 Docker Hub 的
`sapse` 组织获取：

```bash
docker pull sapse/abap-cloud-developer-trial:2023
```

> **注意：** `podman` 可以作为直接替代品。如果你在 podman 的 `/var/tmp` 覆盖层遇到磁盘
> 已满的错误，请确保底层分区有足够空间，或重新配置 podman 存储驱动。

### 启动容器

```bash
docker run -d \
  --name a4h \
  --hostname vhcala4hci \
  -p 50000:50000 \
  -p 50001:50001 \
  -p 8443:8443 \
  -p 30213:30213 \
  --sysctl net.ipv4.ip_local_port_range="40000 60999" \
  --sysctl kernel.shmmax=21474836480 \
  --sysctl kernel.shmmni=32768 \
  --sysctl kernel.shmall=5242880 \
  -v /data/sap/sysvol:/sysvol \
  sapse/abap-cloud-developer-trial:2023
```

关键参数：

| 参数 | 用途 |
|-----------|---------|
| `--hostname vhcala4hci` | SAP 要求使用特定主机名 |
| `-p 50000:50000` | SAP ICM HTTP 端口（ADT、浏览器访问） |
| `-p 50001:50001` | SAP ICM HTTPS 端口 |
| `-p 8443:8443` | 备用 HTTPS |
| `-p 30213:30213` | HANA SQL 端口（多租户租户数据库） |
| `--sysctl ...` | SAP/HANA 所需的内核参数 |
| `-v /data/sap/sysvol:/sysvol` | SAP 数据的持久化卷 |

### 磁盘空间警告

如果看到：
```
Error: copying file write /var/tmp/podman934593548: no space left on device
```
这意味着托管 `/var/tmp` 或 podman 覆盖层的分区已满。
要么释放空间，要么把 Docker/Podman 存储迁移到更大的分区。

### 验证容器已启动

SAP 系统需要 5-10 分钟才能完全启动。检查就绪状态：

```bash
# Watch SAP startup progress
docker exec a4h /usr/sap/hostctrl/exe/sapcontrol -nr 00 -function GetProcessList

# Quick HTTP ping (expects 403 when SAP is up)
curl -s -o /dev/null -w "%{http_code}" http://localhost:50000/sap/bc/ping
```

当 `sapcontrol GetProcessList` 显示所有进程均为 **Running** 时，SAP 即已就绪。

---

## SAP 系统配置

### 许可证安装

试用镜像出厂时不带永久许可证。请从 SAP 试用门户获取针对你硬件密钥的
永久许可证。

**查找你的硬件密钥：**

```bash
docker exec a4h /usr/sap/A4H/SYS/exe/run/saplikey \
  pf=/usr/sap/A4H/SYS/profile/A4H_D00_vhcala4hci \
  -get
```

记下输出中的 `Hardware Key`，并向 SAP 试用门户申请许可证文件。

**安装许可证：**

```bash
# Copy license file into container
docker cp /path/to/A4H_license.txt a4h:/tmp/A4H_license.txt

# Install all keys from the file
docker exec a4h /usr/sap/A4H/SYS/exe/run/saplikey \
  pf=/usr/sap/A4H/SYS/profile/A4H_D00_vhcala4hci \
  -install /tmp/A4H_license.txt

# Verify installation
docker exec a4h /usr/sap/A4H/SYS/exe/run/saplikey \
  pf=/usr/sap/A4H/SYS/profile/A4H_D00_vhcala4hci \
  -get
```

容器内正确的 profile 路径是：
```
/usr/sap/A4H/SYS/profile/A4H_D00_vhcala4hci
```

> **常见错误：** profile 是 `A4H_D00_vhcala4hci`，不是
> `A4H_DVEBMGS00_vhcala4hci`。执行 `ls /usr/sap/A4H/SYS/profile/` 确认
> 正确的文件名，以防 `saplikey` 报「profile 缺失」错误。

### 工作进程调优

本设置所用的试用 profile 分配了 **7 个对话工作进程**。修改之前请先查看
你自己的 profile 和可用内存。集成套件现在默认顺序处理文件。
如果工作进程监控显示持续耗尽，请先降低并发；下面的**实验室专用示例**把
容量提高到 25 个对话进程，并且需要足够的内存：

**在容器内编辑实例 profile：**

```bash
docker exec -it a4h bash
vi /usr/sap/A4H/SYS/profile/A4H_D00_vhcala4hci
```

原先为：
```
rdisp/wp_no_dia = 7
```
改为：
```
rdisp/wp_no_dia = 25
rdisp/wp_no_btc = 5
rdisp/wp_no_vb  = 1
```

### 会话超时调优

ADT 的加锁/写入操作使用有状态会话。被遗弃的会话可能占用
后端资源，但处于 **PRIV** 模式的工作进程本身并不能证明
存在泄漏。当前 ARC-1 在操作后会关闭有状态会话；在改动 SAP 超时之前，
请先排查持续增长的会话。

以下是历史上试用实验室的调优值，**并不是当前
测试套件的前置条件**。应用之前请与 SAP 管理员一起复核：

```
# Aggressive session cleanup for CI / remote ADT clients
rdisp/plugin_auto_logout = 120
rdisp/max_wprun_time = 300
icm/keep_alive_timeout = 60
http/security_session_timeout = 120
```

| 参数 | 值 | 效果 |
|-----------|-------|--------|
| `rdisp/plugin_auto_logout` | 120 | 2 分钟后自动登出空闲的 HTTP 插件会话 |
| `rdisp/max_wprun_time` | 300 | 单个对话步骤的最长运行时间（5 分钟） |
| `icm/keep_alive_timeout` | 60 | 1 分钟后关闭空闲的 HTTP keep-alive 连接 |
| `http/security_session_timeout` | 120 | HTTP 安全会话超时（2 分钟） |

这些参数控制的是不同的东西：HTTP 连接 keep-alive 和对话
步骤运行时间都不能替代有状态会话的清理。过短的超时可能中断
合法操作。只修改与所观察问题直接相关的设置。

**重启 ABAP 应用服务器（不是整个容器）：**

```bash
# Stop ABAP only
docker exec a4h /usr/sap/hostctrl/exe/sapcontrol -nr 00 -function Stop
# Wait ~60s for full stop
docker exec a4h /usr/sap/hostctrl/exe/sapcontrol -nr 00 -function Start
```

> **注意：** `RestartInstance` 不可靠；请显式地先 `Stop` 再
> `Start`。

### 写入失败并报 423「invalid lock handle」（NW < 7.51）

**症状：** 读取正常，但每次 `SAPWrite` / `edit_method` / 删除 / 编辑后激活
都会失败：

```
status 423 ... Resource ... is not locked (invalid lock handle: ...)
type id="ExceptionResourceInvalidLockHandle"
```

LOCK 看起来是成功的（它返回了一个句柄），但紧接着的 PUT 就被拒绝。
SM12 中看不到锁，因为 PUT 失败的那一刻锁就被释放了。

**根本原因：** ADT 写入需要一个*有状态* HTTP 会话，好让 LOCK 的 ENQUEUE 锁
一直持续到 PUT。ARC-1 正确地发送了 `X-sap-adt-sessiontype: stateful` 头
——但在 **SAP_BASIS < 7.51** 上，ADT REST 处理程序 `CL_REST_HTTP_HANDLER`
会静默忽略它（真正实现该机制的 `CL_ADT_WB_RES_APP` 中的 `CONFIGURE_SESSION_STATE`
只从 7.51 开始存在）。于是会话退回无状态，PUT 时锁句柄无效。Eclipse 不受影响，因为它通过 RFC
通信 ADT，而 RFC 默认是有状态的。S/4HANA（≥ 7.51）原生可用。

> **SAP Note 2727890 不是解决方案。** 它针对的是另一个范围很窄的缺陷（含 `+` 字符的
> 锁句柄）。在 7.40/7.50 上打了该 note 的系统在这里仍会失败。

**修复方案 — 在 SAP 系统上安装 `abapfs_extensions` 增强。** 它把
7.51 的有状态会话处理回移植到 `CL_REST_HTTP_HANDLER`。这是一个单一隐式
增强，无需重启 ICM，且在 ≥ 7.51 上是安全的空操作。

**方案 A — abapGit（首选，如果已安装 abapGit）：**
把 [`marcellourbani/abapfs_extensions`](https://github.com/marcellourbani/abapfs_extensions)
导入开发系统（在线克隆，或通过 `ZABAPGIT_STANDALONE` 离线上传 ZIP），然后
激活导入的对象。

**方案 B — 手工方式（没有 abapGit，例如 NPL 试用），通过 SE24：**
1. `SE24` → 类 `CL_REST_HTTP_HANDLER` → 显示。
2. 双击方法 `IF_HTTP_EXTENSION~HANDLE_REQUEST`。
3. 点击 **Enhance**（扳手图标），然后选择 **Edit → Enhancement Operations → Show Implicit
   Enhancement Options**，让方法开始标记出现。
4. 把光标放在**方法体开头**处的标记上（紧接 `METHOD ...` 之后），然后点击 **Create** 创建一个名为
   `ZABAPFILESYSTEM_SESSION` 的增强实现。
5. 把下面的内容粘贴到 `ENHANCEMENT ... ENDENHANCEMENT` 块中：

   ```abap
   "Stateful mode support (compatible with implementation in 7.51)
   "required for write support over HTTP (ADT clients)
   DATA: __abapfs_stateful TYPE string.
   __abapfs_stateful = server->request->get_header_field( 'X-sap-adt-sessiontype' ).
   IF __abapfs_stateful = 'stateful'.
     gv_stateful = abap_true.
   ELSEIF __abapfs_stateful = 'stateless'.
     gv_stateful = abap_false.
   ENDIF.
   ```
6. 分配到包 `$TMP`（或一个可传输的包），然后**激活**（Ctrl+F3）。

激活之后重试写入——下一个 ADT 请求就会用上增强后的处理程序。

> ARC-1 也会在启动时检测到这一点：当在 < 7.51 的系统上启用写入时，它会记录一条
> 指向本文的警告，并且 `423` 错误提示会直接点名 `abapfs_extensions`。

### 用户访问

试用系统出厂时带有这些预配置用户：

| 用户 | 默认密码 | 角色 |
|------|-----------------|------|
| `DEVELOPER` | `ABAPtr2023#00` | ABAP 开发者（S_DEVELOP 授权） |
| `DDIC` | `ABAPtr2023#00` | 数据字典管理员 |
| `BWDEVELOPER` | `ABAPtr2023#00` | BW 开发者 |

**ADT 和集成测试请使用 `DEVELOPER`。** `DDIC` 没有
通过 ADT 创建/编辑 ABAP 对象所需的 `S_DEVELOP` 授权对象。

### 解锁 DEVELOPER 用户

反复登录失败会锁定 `DEVELOPER`，但单凭一个 HTTP 401 并不能证明
这就是原因。请让管理员在 **001 客户端的 SU01** 中查看该用户并在那里解锁。
如果需要改密码，请在配置 ARC-1 使用新密码之前，先通过
SAP 的交互式登录完成修改。

不要直接在 HANA 中更新 `USR02` 来解锁用户。请使用 SAP 用户管理，
以便客户端选择、锁定状态和口令规则一并得到处理。

---

## HTTPS / 反向代理配置

通过 Nginx 和 Let's Encrypt 把 SAP 系统暴露在 HTTPS 上。

### 安装 Nginx 和 Certbot

```bash
apt-get install -y nginx certbot python3-certbot-nginx
```

### 配置 Nginx 反向代理

创建 `/etc/nginx/sites-available/<your-subdomain>`：

```nginx
server {
    listen 80;
    server_name <your-subdomain>;

    location / {
        proxy_pass         http://localhost:50000;
        proxy_set_header   Host              $host;
        proxy_set_header   X-Real-IP         $remote_addr;
        proxy_set_header   X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header   X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
        client_max_body_size 50m;
    }
}
```

启用该站点：

```bash
ln -s /etc/nginx/sites-available/<your-subdomain> /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx
```

### 获取 Let's Encrypt 证书

```bash
certbot --nginx -d <your-subdomain>
```

Certbot 会自动用 SSL 设置更新 Nginx 配置，并通过 systemd timer
设置自动续期。

> **DNS 传播：** 只在 DNS A 记录传播完成之后再运行 certbot
> （用 `dig <your-subdomain>` 验证）。如果记录尚未传播，Let's Encrypt 会以质询
> 错误失败。

---

## Cloud Connector 配置

SAP Cloud Connector（CC）随 `sapse/abap-cloud-developer-trial:2023`
镜像一起提供。它让 BTP 服务（Connectivity、Destination）能够通过一条出站隧道到达
本地部署的 ABAP 系统——无需任何入站防火墙规则。

### 启动 Cloud Connector

Docker 容器启动时 CC 不会自动启动。容器就绪后启动一次：

```bash
docker exec a4h bash -c "rcscc_daemon start"
```

CC 在容器内把日志写到 `/opt/sap/scc/scc_daemon.log`，并在
`https://vhcala4hci:8443`（容器的主机名）上监听。要验证它已启动：

```bash
docker exec a4h curl -sk https://localhost:8443/index.jsp | grep -i "title"
```

> **注意：** 容器重启时 CC 不会自动重启。
> 请把 `rcscc_daemon start` 调用加入你的容器启动脚本，或
> 在每次容器重启后手动运行。

### CC 管理端的 Nginx HTTPS 代理

CC 管理界面通过 HTTPS 提供服务，使用的是自签名证书。即使点击了「继续」，浏览器也会
拦截对自签名证书发起的 XHR 调用，这会让 CC 管理面板的
JavaScript 完全失效。

修复办法是加一层 nginx 的 HTTPS 到 HTTPS 反向代理：nginx 用受信任的
Let's Encrypt 证书终结 TLS，再以 `proxy_ssl_verify off` 把请求转发到 CC 的自签名
后端。浏览器看到的是受信任的证书；CC 仍在内部处理认证。

把这个 server 块加入你的 nginx 站点配置
（`/etc/nginx/sites-enabled/<your-subdomain>`）：

```nginx
server {
    listen 8443 ssl;
    server_name <your-subdomain>;

    ssl_certificate     /etc/letsencrypt/live/<your-subdomain>/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/<your-subdomain>/privkey.pem;

    location / {
        proxy_pass          https://172.17.0.2:8443;
        proxy_ssl_verify    off;
        proxy_set_header    Host              $http_host;
        proxy_set_header    X-Real-IP         $remote_addr;
        proxy_set_header    X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header    X-Forwarded-Proto https;
        proxy_http_version  1.1;
        proxy_set_header    Upgrade           $http_upgrade;
        proxy_set_header    Connection        "";
        proxy_read_timeout  300s;
        proxy_connect_timeout 75s;
        proxy_buffer_size   128k;
        proxy_buffers       4 256k;
        proxy_busy_buffers_size 256k;
    }
}
```

在防火墙中放行 8443 端口：

```bash
ufw allow 8443/tcp
nginx -t && systemctl reload nginx
```

之后就可以通过 `https://<your-subdomain>:8443` 访问 CC 管理面板。

> **为什么不使用 TCP 流直通？** 纯 TCP 代理（`stream` 模块）
> 会把 CC 的自签名证书直接转发给浏览器。
> 浏览器在手动点击「继续」后能接受首次页面加载，
> 但会拦截所有后续的 XHR/fetch 调用，报 `ERR_CERT_AUTHORITY_INVALID`。
> HTTPS 反向代理彻底解决了这个问题。

### CC 初始配置

首次访问时，CC 会显示 **Initial Setup** 向导。

1. 访问 `https://<your-subdomain>:8443` 并登录：
   - 用户名：`Administrator`
   - 密码：`manage`
2. 系统会提示你修改密码。请设置一个强密码并保存。
3. 在 **Installation Type** 页面，选择 **Master (Primary Installation)**。
4. 完成向导。CC 会在其配置中保存 `<haRole>master</haRole>`。

> **如果向导没有出现**（CC 直接跳到了仪表板），说明
> 初始配置在之前的会话中已经完成过了。

### 把 CC 连接到 BTP

在 CC 管理面板中，进入 **Define Subaccount → On-Premises to Cloud**，然后
点击 **+ Add Subaccount**。

**第 1 步 — HTTPS 代理：** 所有字段留空（不需要代理），点击
**Next**。

**第 2 步 — BTP 子账户详情：**

| 字段 | 值 |
|-------|-------|
| Region | `cf.us10-001.hana.ondemand.com` |
| Subaccount | 你的 BTP 子账户 GUID（在 BTP Cockpit 的 URL 中找到，或用 `btp list accounts/subaccount` 查询） |
| Display Name | 任意标签，例如 `dev` |
| Login | 你的 BTP 用户（例如 S-User 或邮箱） |
| Password | 你的 BTP 口令 |

点击 **Next**，然后点击 **Finish**。CC 会建立到 BTP 的出站隧道。
当隧道处于活动状态时，子账户旁边的小圆点会变成绿色。

> **BTP 前置条件：** BTP 子账户必须已分配 **Connectivity**
> 权益。在建立隧道之前，子账户中必须已存在 `connectivity/lite` 服务实例。
> 请在 BTP Cockpit 中手动创建它（Service Marketplace → Connectivity → Create with plan
> `lite`）。

### 添加系统映射

子账户隧道处于活动状态后，映射本地部署的 ABAP 系统，
这样 BTP 才能把请求路由到它。

在 CC 管理面板中，进入 **Cloud to On-Premises** 并点击 **+ Add**。
按向导逐步操作：

| 步骤 | 字段 | 值 |
|------|-------|-------|
| Protocol | Protocol | `HTTP` |
| Back-end Type | Back-end Type | `ABAP System` |
| Internal Host | Internal Host | `localhost` |
| Internal Host | Internal Port | `50000` |
| Virtual Host | Virtual Host | `a4h-abap` |
| Virtual Host | Virtual Port | `50000` |
| Host Header | Host in Request Header | `Use Internal Host` |

> **Virtual Host** 是 BTP 在
> Destination 中引用该系统时使用的名称。**Internal Host** 是从容器内部的 CC
> 所看到的真实地址。请求头请使用 `Use Internal Host`，这样 ABAP
> 系统在 `Host` 头中看到的是 `localhost:50000`，与它的 ICM
> 配置一致。

点击 **Finish**。

### 添加资源

保存系统映射后，CC 会在列表中显示它，并提示尚无可访问的
资源。点击该系统映射行，然后在 **Resources** 下点击
**+ Add**。

| 字段 | 值 |
|-------|-------|
| URL Path | `/` |
| Access Policy | `Path and all sub-paths` |
| Description | `All ADT/OData paths` |

点击 **Save**。系统映射至此配置完成。

> `/` 通配符已经涵盖了 ARC-1 所使用的 FLP 和 UI5 OData 路由，包括：
> - `/sap/opu/odata/UI2/PAGE_BUILDER_CUST`（FLP launchpad 管理）
> - `/sap/opu/odata/UI5/ABAP_REPOSITORY_SRV`（UI5 ABAP Repository）
>
> 在生产环境中，为获得更严格的管控，建议使用显式的路径白名单而不是 `/`。

### 重置密码

如果 CC 管理密码丢失或账户被锁定，可以直接在容器内的 `users.xml` 中
重置：

```bash
# Stop CC
docker exec a4h bash -c "rcscc_daemon stop"

# Compute SHA-256 of new password (replace "manage" with your desired password)
NEW_PASS=$(echo -n 'manage' | sha256sum | awk '{print $1}' | tr '[:lower:]' '[:upper:]')
echo "Hash: $NEW_PASS"

# Write users.xml with the new password
docker exec a4h bash -c "cat > /opt/sap/scc/config/users.xml << 'EOF'
<?xml version='1.0' encoding='utf-8'?>
<tomcat-users xmlns=\"http://tomcat.apache.org/xml\"
              xmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\"
              xsi:schemaLocation=\"http://tomcat.apache.org/xml tomcat-users.xsd\"
              version=\"1.0\">
  <role rolename=\"admin\"/>
  <group groupname=\"initial\" roles=\"\"/>
  <user username=\"Administrator\" password=\"$NEW_PASS\" groups=\"\" roles=\"admin\"/>
</tomcat-users>
EOF"

# Start CC again
docker exec a4h bash -c "rcscc_daemon start"
```

> **重要：** `<user>` 元素上的 `roles="admin"` 属性是
> 必需的。如果缺失或被设为 `roles=""`，Tomcat 会在每次登录尝试时返回 HTTP 408。
> `groups=""` 属性也必须为空
>（不能是 `groups="initial"`），以避免继承该组的空角色集。

如果 CC 的初始配置也需要重置（不只是密码）：

```bash
docker exec a4h bash -c "rcscc_daemon stop"
docker exec a4h rm -f /opt/sap/scc/scc_config/scc_config.ini \
                       /opt/sap/scc/scc_config/scc_config.stamp
docker exec a4h bash -c "rcscc_daemon start"
```

这会强制下次登录时再次出现 Initial Setup 向导。

---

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
参见[用户访问与 SU01](#解锁-developer-用户)。

### 集成测试中途出现 503 失败

503 可能来自 SAP，也可能来自上游代理。查看失败的响应和服务端日志，然后检查工作进程与会话的使用情况。如果容量已耗尽，
先停止重叠运行的实例并降低并发，再考虑
[工作进程调优](#工作进程调优)。

要定位问题，请查看工作进程表：

```bash
docker exec a4h /usr/sap/hostctrl/exe/sapcontrol -nr 00 -function ABAPGetWPTable
```

如果大多数 DIA 工作进程被占用，请在 SAP 中检查它们的用户、正在运行的任务和会话。仅凭 `PRIV` 不足以说明某个会话已失效。

### `saplikey: profile not found`

列出实际存在的配置文件：

```bash
ls /usr/sap/A4H/SYS/profile/
```

使用 `A4H_D00_vhcala4hci` 文件，而不是 `A4H_DVEBMGS00_vhcala4hci`。

### HANA SYSTEM 密码未知

改用 `a4hadm` 用户存储键。它以 `SAPA4H`（ABAP 架构所有者）身份连接，无需 SYSTEM 密码：

```bash
su - a4hadm
hdbsql -U DEFAULT -d HDB
```

### 构建失败：TypeScript 编译错误

如果在 `npm run build` 期间看到 TypeScript 错误，请确保已用 `npm ci` 安装所有依赖，并使用 Node.js 22.19 或更高版本。

### DDIC 用户在 CRUD 操作时返回 403

```
ExceptionResourceNoAuthorization: DDIC is currently editing ZMCP_XXXXX
```

`DDIC` 用户没有 `S_DEVELOP` 授权对象。所有 ADT 和集成测试操作都请使用 `DEVELOPER` 用户。参见
[用户访问权限](#用户访问)。

### RAP E2E 测试失败并报 "does already exist"

```
Resource Service Binding ZTEST_MCP_SB_FLIGHT does already exist
```

之前的运行可能遗留了该 SRVB。在通过 ADT 或测试清理工具删除之前，先确认它属于这次一次性测试运行。不要想当然地认为当前每个测试套件都会自动接管已存在的对象。

### RAP E2E 测试在发布后 GetSRVB 返回 500

```
status 500 at /sap/bc/adt/businessservices/bindings/ZTEST_MCP_SB_FLIGHT
```

在发布请求之后，SAP 可能返回 HTTP 500，包括后端已经持久化更改之后。重试之前请检查绑定和发布状态。错误响应既不能证明发布成功，也不能证明已回滚；请保留响应内容，并在状态仍不明确时检查后端诊断信息。

### 容器已启动，但 10 分钟后 SAP 仍未就绪

查看容器日志：

```bash
docker logs a4h --tail 100
```

查找 HANA 启动错误。常见原因：
- 共享内存不足（未设置 `kernel.shmmax` sysctl）
- HANA 启动过程中磁盘已满

### 集成测试中出现 HTTPS 证书错误

如果使用自签名证书或针对 HTTP 进行测试，请设置：

```bash
export SAP_INSECURE=true
```

或使用纯 HTTP 地址（`http://server-ip:50000`）。Let's Encrypt 证书不需要 `SAP_INSECURE`。

### 在 RZ10 中保存配置文件后容器无法启动

在 RZ10 中保存会根据数据库中的配置文件副本重新生成 `DEFAULT.PFL`，而该副本仍然写着镜像构建时的主机名。随后 dispatcher 会停止并报错：

```
DpTriggerMsAttach: hostname 'vhcala4hcs' of parameter 'rdisp/mshost' unknown
```

在容器重试启动期间于容器内部修复该文件（如果容器已退出，先执行 `docker start a4h`，然后执行 `docker exec -it a4h bash`）：

```bash
P=/usr/sap/A4H/SYS/profile/DEFAULT.PFL
cp -p $P $P.bak-$(date +%Y%m%d%H%M%S)
sed -i -e 's/vhcala4hcs/vhcala4hci/g' -e 's/^SAPDBHOST = vhcalhdbdb/SAPDBHOST = vhcala4hci/' \
  -e '/^SAPFQDN = dummy.nodomain/d' -e '/^SAPLOCALHOSTFULL = /d' $P
```

然后重启容器（`docker stop -t 7200 a4h && docker start a4h`）。启用主体传播后，之后还需重复执行
[证书安装](#3-https-证书与信任)。

如[工作进程调优](#工作进程调优)所述，通过直接编辑文件来修改配置文件，或者使用 RZ11 设置动态参数（RZ11 的修改会一直保留到下次重启）。

---

<a id="certificate-based-sap-setup-for-cloud-connector-principal-propagation"></a>

## 通过 Cloud Connector 实现主体传播

将该试用系统用作主体传播（PP）后端：每个 MCP 用户通过 BTP 和内置的 Cloud Connector 以自己的 SAP 用户身份访问 SAP。通用的
[主体传播配置](principal-propagation-setup.md)讲解了每一层；本节仅涵盖该容器特有的取值和坑点。它在
[添加系统映射](#添加系统映射)的 HTTP 映射之外再添加一个 HTTPS 映射。

### 1. Cloud Connector

按照[通用指南的第 2 步](principal-propagation-setup.md#第-2-步配置-cloud-connector)操作：
信任子账户身份提供商，创建系统和 CA 证书，并将主体模式设置为 `CN=${email}`。然后在 **Cloud to On-Premises** 下添加映射：

| 字段 | 值 |
|-------|-------|
| 后端类型 / 协议 | `ABAP System` / `HTTPS` |
| 内部主机 / 端口 | `localhost` / `50001`（Cloud Connector 运行在容器内部） |
| 虚拟主机 / 端口 | `a4h-abap` / `50001` |
| 主体类型 | `X.509 Certificate`；**用于登录的系统证书**保持未勾选（Cloud Connector API 中为 `X509_RESTRICTED`） |
| 资源 | `/sap/bc/adt`，**路径及其所有子路径** |

下载系统证书和 CA 证书（**Configuration > On Premises**），用 `openssl x509 -inform der -in scc-ca.der -out scc-ca.pem` 转换 DER 格式的下载文件，
并在主机上合并两者：`cat scc-system.pem scc-ca.pem > trust.pem`。

### 2. 配置文件参数

如[工作进程调优](#工作进程调优)所述，直接编辑配置文件。在此镜像上不要在 RZ10 中保存配置文件：参见
[在 RZ10 中保存配置文件后容器无法启动](#在-rz10-中保存配置文件后容器无法启动)。

```ini
# /usr/sap/A4H/SYS/profile/A4H_D00_vhcala4hci: append VCLIENT=1 to the existing HTTPS entry
icm/server_port_1 = PROT=HTTPS, PORT=50001, ..., VCLIENT=1

# /usr/sap/A4H/SYS/profile/DEFAULT.PFL
login/certificate_mapping_rulebased = 1
icm/trusted_reverse_proxy_0 = SUBJECT="CN=scc-system, OU=IT, O=Example, C=XX", ISSUER="CN=scc-system, OU=IT, O=Example, C=XX"
```

`icm/trusted_reverse_proxy_0` 填写 Cloud Connector **系统**证书的主体和颁发者，采用 SAP 的 DN 形式（参见 [ICM 参数](principal-propagation-setup.md#icm-参数)）。
自签名系统证书的主体和颁发者相同，如上所示。按
[会话超时调优](#会话超时调优)中的方式重启实例。

### 3. HTTPS 证书与信任

镜像的 SSL 服务器 PSE 中存放的是 `*.dummy.nodomain` 的占位证书。Cloud Connector 会校验后端主机名，因此映射到 `localhost` 在 ICM 出示 `localhost` 证书之前会以 HTTP 502
`Invalid server certificate` 失败。在主机上创建一次，并将 `server.crt` 添加到 Cloud Connector 的 **Backend Trust Store**
（**Configuration > On Premises**）：

```bash
openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj "/CN=localhost" \
  -addext "subjectAltName=DNS:localhost" -keyout server.key -out server.crt
openssl pkcs12 -export -inkey server.key -in server.crt -out server.p12 -passout 'pass:<p12-password>'
```

将它连同 Cloud Connector 的证书一起安装到 PSE 中：

```bash
docker cp server.p12 a4h:/tmp/server.p12
docker cp trust.pem a4h:/tmp/trust.pem
docker exec a4h chown a4hadm:sapsys /tmp/server.p12 /tmp/trust.pem

# As a4hadm: build the new PSE, back up the active one, replace it
docker exec -u a4hadm -e USER=a4hadm -e SECUDIR=/usr/sap/A4H/D00/sec a4h bash -c '
  set -e
  G=/usr/sap/A4H/D00/exe/sapgenpse
  rm -f /tmp/SAPSSLS.new.pse
  $G import_p12 -x "<pse-pin>" -z "<p12-password>" -p /tmp/SAPSSLS.new.pse /tmp/server.p12
  $G maintain_pk -m /tmp/trust.pem -y -x "<pse-pin>" -p /tmp/SAPSSLS.new.pse
  cp -p $SECUDIR/SAPSSLS.pse $SECUDIR/SAPSSLS.pse.bak-$(date +%Y%m%d%H%M%S)
  cp /tmp/SAPSSLS.new.pse $SECUDIR/SAPSSLS.pse
  $G seclogin -p $SECUDIR/SAPSSLS.pse -x "<pse-pin>" -O a4hadm'

# Restart only ICM so it loads the new PSE; the dispatcher starts it again within seconds
docker exec a4h bash -c 'kill $(pgrep -f "[i]cman" | head -1)'
```

检查 ICM 提供了什么服务以及 PSE 信任了什么：

```bash
docker exec a4h bash -c 'echo | openssl s_client -connect localhost:50001 -servername localhost 2>/dev/null | openssl x509 -noout -subject -ext subjectAltName'
docker exec -u a4hadm -e USER=a4hadm -e SECUDIR=/usr/sap/A4H/D00/sec a4h \
  /usr/sap/A4H/D00/exe/sapgenpse maintain_pk -l -p /usr/sap/A4H/D00/sec/SAPSSLS.pse
```

预期结果是主体和 DNS SAN 均为 `localhost`，且列表中包含两张 Cloud Connector 证书。

**每次 SAP 或容器重启后都要重复安装。** 容器在重启时会重建 SSL 服务器 PSE，于是 ICM 又回退到占位证书，Cloud Connector 再次失败。
把 `server.p12` 和 `trust.pem` 保留在主机上，待 SAP 启动后只重跑安装部分
（[验证容器是否已启动](#验证容器已启动)），例如从
[启动 Cloud Connector](#启动-cloud-connector)的脚本中执行；当检查结果已显示 `localhost` 时可跳过。不要重新执行 `openssl` 命令：新生成的证书并不在 Backend Trust
Store 中。此后也避免通过 STRUST 维护该 PSE：STRUST 会保留自己的 PSE 数据库副本，并可能把它写回该文件。

### 4. 用户映射

在客户端 `001` 中，按[证书映射](principal-propagation-setup.md#证书映射certrule-或-vusrextid)创建 CERTRULE 规则和 SU01 邮箱地址。
如果 CERTRULE 转储时出现 `STRING_OFFSET_TOO_LARGE`，说明表 `USRCERTRULE` 中存在损坏的规则。在一次性试用环境中，
以 `a4hadm` 身份删除该客户端的规则（`hdbsql -U DEFAULT -d HDB`）：

```sql
DELETE FROM SAPA4H.USRCERTRULE WHERE CLIENT = '001';
```

然后重启容器（`docker stop -t 7200 a4h && docker start a4h`），重复执行
[证书安装](#3-https-证书与信任)，并重新创建该规则。

### 5. Destination 与 ARC-1

按[通用指南的第 1 步](principal-propagation-setup.md#第-1-步创建-btp-destination)创建 Destination，
URL 为 `http://a4h-abap:50001`，代理类型为 `OnPremise`，认证方式为 `PrincipalPropagation`，`sap-client` 为 `001`。对于单目标 `/mcp`，
将最小权限的 Basic 启动 Destination 指向 HTTP 映射 `http://a4h-abap:50000`。然后
[配置 ARC-1](principal-propagation-setup.md#第-4-步配置-arc-1)，并
[测试](principal-propagation-setup.md#第-5-步测试)，一次只验证一个边界。
