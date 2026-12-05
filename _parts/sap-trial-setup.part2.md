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

