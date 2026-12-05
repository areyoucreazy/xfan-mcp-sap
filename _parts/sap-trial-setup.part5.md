### 集成测试中途出现 503 失败

503 可能来自 SAP，也可能来自上游代理。查看失败的响应和服务端日志，然后检查工作进程与会话的使用情况。如果容量已耗尽，
先停止重叠运行的实例并降低并发，再考虑
[工作进程调优](#work-process-tuning)。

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
[用户访问权限](#user-access)。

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
[证书安装](#3-https-certificate-and-trust)。

如[工作进程调优](#work-process-tuning)所述，通过直接编辑文件来修改配置文件，或者使用 RZ11 设置动态参数（RZ11 的修改会一直保留到下次重启）。

---

<a id="certificate-based-sap-setup-for-cloud-connector-principal-propagation"></a>

## 通过 Cloud Connector 实现主体传播

将该试用系统用作主体传播（PP）后端：每个 MCP 用户通过 BTP 和内置的 Cloud Connector 以自己的 SAP 用户身份访问 SAP。通用的
[主体传播配置](principal-propagation-setup.md)讲解了每一层；本节仅涵盖该容器特有的取值和坑点。它在
[添加系统映射](#adding-a-system-mapping)的 HTTP 映射之外再添加一个 HTTPS 映射。

### 1. Cloud Connector

按照[通用指南的第 2 步](principal-propagation-setup.md#step-2-configure-cloud-connector)操作：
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

如[工作进程调优](#work-process-tuning)所述，直接编辑配置文件。在此镜像上不要在 RZ10 中保存配置文件：参见
[在 RZ10 中保存配置文件后容器无法启动](#container-fails-to-start-after-saving-a-profile-in-rz10)。

```ini
# /usr/sap/A4H/SYS/profile/A4H_D00_vhcala4hci: append VCLIENT=1 to the existing HTTPS entry
icm/server_port_1 = PROT=HTTPS, PORT=50001, ..., VCLIENT=1

# /usr/sap/A4H/SYS/profile/DEFAULT.PFL
login/certificate_mapping_rulebased = 1
icm/trusted_reverse_proxy_0 = SUBJECT="CN=scc-system, OU=IT, O=Example, C=XX", ISSUER="CN=scc-system, OU=IT, O=Example, C=XX"
```

`icm/trusted_reverse_proxy_0` 填写 Cloud Connector **系统**证书的主体和颁发者，采用 SAP 的 DN 形式（参见 [ICM 参数](principal-propagation-setup.md#icm-parameters)）。
自签名系统证书的主体和颁发者相同，如上所示。按
[会话超时调优](#session-timeout-tuning)中的方式重启实例。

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
（[验证容器是否已启动](#verifying-the-container-is-up)），例如从
[启动 Cloud Connector](#starting-cloud-connector)的脚本中执行；当检查结果已显示 `localhost` 时可跳过。不要重新执行 `openssl` 命令：新生成的证书并不在 Backend Trust
Store 中。此后也避免通过 STRUST 维护该 PSE：STRUST 会保留自己的 PSE 数据库副本，并可能把它写回该文件。
