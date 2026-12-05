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

