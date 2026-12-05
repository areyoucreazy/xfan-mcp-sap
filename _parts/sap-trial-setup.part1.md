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

1. [前置条件](#prerequisites)
2. [服务器设置](#server-setup)
3. [SAP ABAP Trial 容器](#sap-abap-trial-container)
   - [拉取镜像](#pulling-the-image)
   - [启动容器](#starting-the-container)
   - [磁盘空间警告](#disk-space-warning)
4. [SAP 系统配置](#sap-system-configuration)
   - [许可证安装](#license-installation)
   - [工作进程调优](#work-process-tuning)
   - [用户访问](#user-access)
   - [解锁 DEVELOPER 用户](#unlocking-the-developer-user)
5. [HTTPS / 反向代理配置](#https-reverse-proxy-setup)
6. [Cloud Connector 配置](#cloud-connector-setup)
   - [启动 Cloud Connector](#starting-cloud-connector)
   - [CC 管理端的 Nginx HTTPS 代理](#nginx-https-proxy-for-cc-admin)
   - [CC 初始配置](#initial-cc-setup)
   - [把 CC 连接到 BTP](#connecting-cc-to-btp)
   - [添加系统映射](#adding-a-system-mapping)
   - [添加资源](#adding-resources)
   - [重置密码](#password-reset)
7. [集成测试](#integration-tests)
   - [本地运行](#running-locally)
   - [测试分类](#test-categories)
   - [被跳过的测试](#skipped-tests)
   - [已知测试失败](#known-test-failures)
   - [运行特定测试](#running-a-specific-test)
8. [GitHub Actions CI](#github-actions-ci)
   - [工作流概览](#workflow-overview)
   - [GitHub Secrets 配置](#github-secrets-setup)
   - [CI 特有的注意事项](#ci-specific-considerations)
9. [故障排查](#troubleshooting)
10. [通过 Cloud Connector 实现主体传播](#principal-propagation-via-cloud-connector)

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

