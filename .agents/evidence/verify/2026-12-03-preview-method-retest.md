# 0.0.1-preview 逐方法验收 · 杭州 · 2026-12-03

本轮从仓库外安装 `0.0.1rc0`，使用固定 `e2b==2.51.0`。wheel 的 SHA-256 为 `17710c2ee086680861d2ec40fefa52990441870dcb78f1e229e41f78b2d606ce`。调用真实杭州 Express 的 POP、兼容管理网关及实例 envd。每个方法名直接链接到参数、调用示例和返回行为。逐次观察保留状态码、错误类型、运行位置及断言结果。[逐次脱敏结果](2026-12-03-preview-method-retest.json)

| 范围 | 本轮结果 |
| --- | --- |
| 46 个控制方法 | 40 个可请求云端。36 个分别在同步和异步获得业务正向结果。4 个长期 Key 写方法暂缺真实写入授权。另有 6 个入口执行了预期的本地拒绝。 |
| 25 个数据方法 | 同地域 HTTPS 访问，envd 0.6.1 同步和异步各 25/25；0.5.2 各 24/25，差异是已有目录的返回值。工作站同一套场景单独列出。 |
| 22 个辅助方法 | 9 个原生句柄/流方法按适用模式使用真实实例；1 个分页方法取得真实页；其余 12 个按本地职责检查输入、输出及异常。连接对象另用实际响应验证。 |

## 46 个控制方法

“云端已验”表示两种模式各自走过指定用例。Sandbox 的兼容管理操作使用 Team API Key，其他已开放的原生资源控制使用 POP RAM 凭据。显式 Key 与 RAM 查找既有 Key 分别在同步和异步创建链路验证。在真实空 Key 的 Team 上，两种模式的默认调用均抛出 `PreviewTeamKeyError`，前后 Key 列表都为空。显式开启 `create_api_key_if_missing=True` 的首次创建仍待真实验收。

| 方法与参数 | 同步 / 异步 | 操作及独立检查 |
| --- | --- | --- |
| [Sandbox.create](../../../docs/preview-methods.md#sandboxcreate) | 云端已验 / 云端已验 | 显式 Team Key 同步创建、RAM 读取既有 Key 异步创建，实例 ID、metadata、运行状态经独立详情核对，返回句柄可访问 envd。 |
| [Sandbox.list](../../../docs/preview-methods.md#sandboxlist) | 云端已验 / 云端已验 | running 分页查到自建实例，同步第 2 次、异步第 1 次。显式 terminated 非空列表中各项均为终态；另两次在有界轮询中未找到刚删除的指定实例。 |
| [Sandbox.get_info](../../../docs/preview-methods.md#sandboxget_info) | 云端已验 / 云端已验 | 独立详情 HTTP 200，实例 ID、metadata、running 匹配。二代同时读到 envd 0.6.1。删除后详情 404。 |
| [Sandbox.kill](../../../docs/preview-methods.md#sandboxkill) | 云端已验 / 云端已验 | 删除返回 204。分别按同一实例 ID 重新请求，均得到 404。 |
| [Sandbox.update](../../../docs/preview-methods.md#sandboxupdate) | 云端已验 / 云端已验 | 延长 timeout 后独立读回到期时间；关闭出网后 HTTPS 请求超时，恢复后再次 200。域名规则和请求头的定向样例见后文。 |
| [Sandbox.pause](../../../docs/preview-methods.md#sandboxpause) | 云端已验 / 云端已验 | 二代暂停 204，轮询详情读到同一实例 paused。base 的暂停请求两种模式均被云端以 400 拒绝。 |
| [Sandbox.connect](../../../docs/preview-methods.md#sandboxconnect) | 云端已验 / 云端已验 | 二代暂停后重连至 running，envd 健康，分别完整读回暂停前的 47 字节。base 另验证运行中重连。 |
| [Sandbox.allocate_l4_endpoint](../../../docs/preview-methods.md#sandboxallocate_l4_endpoint) | 本地拒绝 / 本地拒绝 | 调用抛出 PreviewUnsupportedError，两个 Python 版本均未观察到 DNS 或 socket 事件。 |
| [Template.create](../../../docs/preview-methods.md#templatecreate) | 本地拒绝 / 本地拒绝 | 调用抛出 PreviewUnsupportedError，两个 Python 版本均未观察到 DNS 或 socket 事件。 |
| [Template.list](../../../docs/preview-methods.md#templatelist) | 本地拒绝 / 本地拒绝 | 首次 next_items 取页抛出 PreviewUnsupportedError，两个 Python 版本均未观察到 DNS 或 socket 事件。 |
| [Template.get_info](../../../docs/preview-methods.md#templateget_info) | 本地拒绝 / 本地拒绝 | 调用抛出 PreviewUnsupportedError，两个 Python 版本均未观察到 DNS 或 socket 事件。 |
| [Template.update](../../../docs/preview-methods.md#templateupdate) | 本地拒绝 / 本地拒绝 | 调用抛出 PreviewUnsupportedError，两个 Python 版本均未观察到 DNS 或 socket 事件。 |
| [Template.delete](../../../docs/preview-methods.md#templatedelete) | 本地拒绝 / 本地拒绝 | 调用抛出 PreviewUnsupportedError，两个 Python 版本均未观察到 DNS 或 socket 事件。 |
| [Team.create](../../../docs/preview-methods.md#teamcreate) | 云端已验 / 云端已验 | 返回 200，按新 ID 独立查询，名称和说明匹配。 |
| [Team.list](../../../docs/preview-methods.md#teamlist) | 云端已验 / 云端已验 | 名称筛选的分页包含本次新建 Team 的 ID。 |
| [Team.get_info](../../../docs/preview-methods.md#teamget_info) | 云端已验 / 云端已验 | 按 ID 读回新建时的名称和说明。 |
| [Team.update](../../../docs/preview-methods.md#teamupdate) | 云端已验 / 云端已验 | 修改说明返回 200，在同一 Team 的独立详情读回新值。 |
| [Team.delete](../../../docs/preview-methods.md#teamdelete) | 云端已验 / 云端已验 | 删除后按原 ID 轮询至 404 TeamNotFound。 |
| [ApiKey.create](../../../docs/preview-methods.md#apikeycreate) | 未运行 / 未运行 | 待测场景：创建独立长期 Key，并用返回凭据查询 Team 的实例。 长期凭据写操作待单独授权。 |
| [ApiKey.list](../../../docs/preview-methods.md#apikeylist) | 云端已验 / 云端已验 | 所选 Team 的列表包含既有有效 Key 的 ID，列表可能只返回掩码。 |
| [ApiKey.get_info](../../../docs/preview-methods.md#apikeyget_info) | 云端已验 / 云端已验 | 已有凭据所属 Team 与 ID 一致，在内存中与已知有效值比对成功。另查询随机未分配 ID，均返回 404 ApiKeyNotFound。 |
| [ApiKey.update](../../../docs/preview-methods.md#apikeyupdate) | 未运行 / 未运行 | 待测场景：修改本次专用 Key 的属性并独立回读。 长期凭据写操作待单独授权。 |
| [ApiKey.reset](../../../docs/preview-methods.md#apikeyreset) | 未运行 / 未运行 | 待测场景：轮换专用 Key，分别检查新旧值的实际鉴权。 长期凭据写操作待单独授权。 |
| [ApiKey.delete](../../../docs/preview-methods.md#apikeydelete) | 未运行 / 未运行 | 待测场景：删除专用 Key，独立查询详情并检查旧凭据被拒。 长期凭据写操作待单独授权。 |
| [Quota.get_info](../../../docs/preview-methods.md#quotaget_info) | 云端已验 / 云端已验 | 读回同一 Team 的 tag_value 及三个为零的 CPU、内存、实例限制。 |
| [Quota.list](../../../docs/preview-methods.md#quotalist) | 云端已验 / 云端已验 | 分页中恰有一个匹配本次 Team 的配置，限额值匹配。 |
| [Quota.update](../../../docs/preview-methods.md#quotaupdate) | 云端已验 / 云端已验 | 写入三个零值，独立详情按原值读回。 |
| [Quota.delete](../../../docs/preview-methods.md#quotadelete) | 云端已验 / 云端已验 | 删除 200，独立详情 404 ResourceQuotaNotFound。 |
| [Volume.create](../../../docs/preview-methods.md#volumecreate) | 云端已验 / 云端已验 | 私有 OSS 桶上创建只读卷，201 返回 ID，独立详情核实 Team、存储端点、路径和只读配置。 |
| [Volume.list](../../../docs/preview-methods.md#volumelist) | 云端已验 / 云端已验 | 名称筛选的分页包含指定 ID 和原挂载配置。 |
| [Volume.get_info](../../../docs/preview-methods.md#volumeget_info) | 云端已验 / 云端已验 | 核对 ID、Team、桶、端点、路径与只读标记。 |
| [Volume.update](../../../docs/preview-methods.md#volumeupdate) | 云端已验 / 云端已验 | 修改 OSS 的 bucket_path 后独立详情返回新路径，原卷 ID 与只读配置匹配。 |
| [Volume.delete](../../../docs/preview-methods.md#volumedelete) | 云端已验 / 云端已验 | 删除 200，详情 404 VolumeNotFound，按名称查询列表为空。 |
| [Snapshot.create](../../../docs/preview-methods.md#snapshotcreate) | 云端已验 / 云端已验 | 同一二代 Linux 实例分别创建快照，201 返回各自 ID。详情及列表均到达 Available。 |
| [Snapshot.list](../../../docs/preview-methods.md#snapshotlist) | 云端已验 / 云端已验 | 按来源、名称与 Team 过滤，列表包含本次快照 ID，状态 Available。 |
| [Snapshot.get_info](../../../docs/preview-methods.md#snapshotget_info) | 云端已验 / 云端已验 | 按 ID 轮询，同一来源及名称的快照到达 Available。 |
| [Snapshot.delete](../../../docs/preview-methods.md#snapshotdelete) | 云端已验 / 云端已验 | 删除 200，详情 404 SnapshotNotFound，同样条件查询为空。 |
| [TemplateCache.create](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ee219a9f056c89a78e2a14a46faad8770ce66c00/docs/preview-methods.md#templatecachecreate) | 云端已验 / 云端已验 | 一代专用模板上创建 200。Team 与模板匹配，随后独立查询到 ready。 |
| [TemplateCache.list](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ee219a9f056c89a78e2a14a46faad8770ce66c00/docs/preview-methods.md#templatecachelist) | 云端已验 / 云端已验 | 按 Team 与模板筛选，唯一匹配项为 ready。 |
| [TemplateCache.get_info](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ee219a9f056c89a78e2a14a46faad8770ce66c00/docs/preview-methods.md#templatecacheget_info) | 云端已验 / 云端已验 | 按专用模板详情轮询，读到 ready。 |
| [TemplateCache.delete](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ee219a9f056c89a78e2a14a46faad8770ce66c00/docs/preview-methods.md#templatecachedelete) | 云端已验 / 云端已验 | 删除 200，独立详情 404、筛选列表不再含该缓存。 |
| [WarmPool.create](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ee219a9f056c89a78e2a14a46faad8770ce66c00/docs/preview-methods.md#warmpoolcreate) | 云端已验 / 云端已验 | 二代专用 Linux 模板以最小预热数 0 创建 200，独立详情确认原始策略。 |
| [WarmPool.list](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ee219a9f056c89a78e2a14a46faad8770ce66c00/docs/preview-methods.md#warmpoollist) | 云端已验 / 云端已验 | 请求按 team_id 取页，在返回的各页按 template_id 匹配，唯一匹配项的最小预热数为 0。 |
| [WarmPool.get_info](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ee219a9f056c89a78e2a14a46faad8770ce66c00/docs/preview-methods.md#warmpoolget_info) | 云端已验 / 云端已验 | 最小预热数从 0 变为 1，详情最终同时读到 target_capacity=1 和 ready=1。 |
| [WarmPool.update](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ee219a9f056c89a78e2a14a46faad8770ce66c00/docs/preview-methods.md#warmpoolupdate) | 云端已验 / 云端已验 | 更新最小预热数为 1 返回 200；独立确认目标容量 1 且已有 1 个就绪实例。 |
| [WarmPool.delete](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ee219a9f056c89a78e2a14a46faad8770ce66c00/docs/preview-methods.md#warmpooldelete) | 云端已验 / 云端已验 | 删除 202，轮询独立详情至 404，筛选列表无匹配项。 |

缓存、预热池的前置模板由固定官方 POP SDK 创建，随后用当前 preview wheel 调用上表的公开方法。两个模式都轮询到预热池实际就绪数为 1。此前某次启用预热池返回 `WarmPoolNotEnabled`，可用性取决于 Team 与模板。两组专用二代模板均出现过清理请求传输异常；随后按本轮模板身份独立核对再清理，详情 404、筛选列表为空。卷使用的临时私有 OSS 桶亦已释放。

`Sandbox.update` 另做了真实出网对照。在一台 base 实例上，分别应用允许、拒绝目标域名的规则并探测两个目标，恢复配置后两者都返回 200。另在自有 HTTP 服务上核对请求头注入，三次收到预期标志，恢复后标志消失。同一规则下 HTTPS 三次遇到证书校验错误（curl 60），恢复后 HTTPS 返回 200。保留了最初一次内容不匹配的基线和复测记录。仅验证了上述目标、规则和协议组合。

## 25 个实例数据方法

每格依次为同步 / 异步。两种客户端位置都经地域公网 HTTPS 路由访问实例。同地域客户端在杭州实例中离线安装同一 wheel，访问真实数据接口；工作站从当前开发环境发起。每项包含准备、调用及结果检查。“未达”表示该项完整业务断言未完成，部分场景在准备后台进程或建立长流时已经失败。工作站原始整组结果为 0.5.2 同步 4/25、异步 5/25，0.6.1 同步 3/25、异步 4/25。定向复测单列。

| 方法与参数 | 同地域 0.5.2 | 同地域 0.6.1 | 工作站 0.5.2 | 工作站 0.6.1 | 检查效果 |
| --- | --- | --- | --- | --- | --- |
| [sb.is_running](../../../docs/preview-methods.md#sb-is_running) | 通过 / 通过 | 通过 / 通过 | 通过 / 通过 | 通过 / 通过 | 持实例令牌访问健康接口，is_running() 返回 True。 |
| [sb.download_url](../../../docs/preview-methods.md#sb-download_url) | 通过 / 通过 | 通过 / 通过 | 通过 / 通过 | 通过 / 通过 | 受保护实例仅带签名返回 403，加同一实例令牌返回 200，逐字节核对下载。 |
| [sb.upload_url](../../../docs/preview-methods.md#sb-upload_url) | 通过 / 通过 | 通过 / 通过 | 通过 / 通过 | 通过 / 通过 | 仅带签名返回 403 且文件未创建；加实例令牌后 0.5.2 返回 201、0.6.1 返回 200，读回原字节。 |
| [sb.get_host](../../../docs/preview-methods.md#sb-get_host) | 通过 / 通过 | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 核对 49983 主机、HTTPS 与凭据；健康响应分别为 200 和 204。另测业务端口见下文。 |
| [sb.commands.list](../../../docs/preview-methods.md#sb-commands-list) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 真实后台进程的 PID、命令和参数出现在列表。 |
| [sb.commands.kill](../../../docs/preview-methods.md#sb-commands-kill) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 终止指定 PID，独立确认进程已停止。 |
| [sb.commands.send_stdin](../../../docs/preview-methods.md#sb-commands-send_stdin) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 按 PID 写 stdin，断言退出码 0 和预期标准输出。 |
| [sb.commands.close_stdin](../../../docs/preview-methods.md#sb-commands-close_stdin) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 按 PID 关闭 stdin，命令实际收到 EOF 并输出标记。 |
| [sb.commands.run](../../../docs/preview-methods.md#sb-commands-run) | 通过 / 通过 | 通过 / 通过 | 未达 / 通过 | 未达 / 通过 | 执行非零退出命令，核对退出码 9、stdout、stderr 及两个回调。 |
| [sb.commands.connect](../../../docs/preview-methods.md#sb-commands-connect) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 断开后按原 PID 重连、再次写入，读回相符标准输出。 |
| [sb.pty.kill](../../../docs/preview-methods.md#sb-pty-kill) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 终止 PTY 并独立确认原 PID 已停止。 |
| [sb.pty.send_stdin](../../../docs/preview-methods.md#sb-pty-send_stdin) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 向 PTY 写入 bytes，收到预期回复、退出码 0。 |
| [sb.pty.create](../../../docs/preview-methods.md#sb-pty-create) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 建立终端，stty size 读回初始 28 行 82 列。 |
| [sb.pty.connect](../../../docs/preview-methods.md#sb-pty-connect) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 重连断开的原终端，在同一 PID 收到输入后的目标字节。 |
| [sb.pty.resize](../../../docs/preview-methods.md#sb-pty-resize) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 改变 PTY 大小，终端内 stty size 读回 37 行 97 列。 |
| [sb.files.read](../../../docs/preview-methods.md#sb-files-read) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 另用命令生成含 NUL、0xff 的文件，SDK 原样读回 bytearray。 |
| [sb.files.write](../../../docs/preview-methods.md#sb-files-write) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 写入二进制并校验返回路径、名称，另用 od 核对实际字节。 |
| [sb.files.write_files](../../../docs/preview-methods.md#sb-files-write_files) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 一次写入两个不同文件，逐项核对返回路径与独立读回内容。 |
| [sb.files.list](../../../docs/preview-methods.md#sb-files-list) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 递归列出二层目录，路径集合与文件/目录类型一致。 |
| [sb.files.exists](../../../docs/preview-methods.md#sb-files-exists) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 创建前 False，写入后 True。 |
| [sb.files.get_info](../../../docs/preview-methods.md#sb-files-get_info) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 核实文件名、路径、7 字节长度及文件类型。 |
| [sb.files.remove](../../../docs/preview-methods.md#sb-files-remove) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 删除返回 None，另用 commands.run 执行 test ! -e 确认文件已消失。 |
| [sb.files.rename](../../../docs/preview-methods.md#sb-files-rename) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 新路径的字节保留，旧路径消失。 |
| [sb.files.make_dir](../../../docs/preview-methods.md#sb-files-make_dir) | 未达 / 未达 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 同地域两代、两种模式首次均创建成功；重复调用时 0.5.2 仍返回 True，0.6.1 返回 False。 |
| [sb.files.watch_dir](../../../docs/preview-methods.md#sb-files-watch_dir) | 通过 / 通过 | 通过 / 通过 | 未达 / 未达 | 未达 / 未达 | 写入 event.txt，在指定窗口收到匹配名称的 CREATE 或 WRITE。 |

工作站原探针对 `get_host(49983)` 的健康响应只接受 HTTP 200，误判了二代返回的 204。修正后在二代工作站同步、异步分别定向复验，同一实例主机、有效实例令牌、204 均匹配。同地域的完整复验使用修正后的断言。实际业务端口另测了两次。临时端口带有效业务流量令牌仍返回 502，原因未确认。使用已在实例内检查就绪的 8080 服务时，匿名返回 403，有效流量令牌返回 200 且内容匹配。

二代 envd 0.6.1 另测了单个与批量 octet-stream、gzip 上传。另一客户端逐字节回读，混合批次的一项报错时另一项已落盘。本次带 gzip=True 的读取返回原字节，未采集响应的 Content-Encoding。非空文件 metadata（最低 0.6.2）、监听 include_entry（最低 0.6.3）及 allow_network_mounts（最低 0.6.4）只验证了已有真实版本的客户端拒绝。首次监听门槛脚本错误地要求异常文本包含数字版本，修正后按固定上游的异常类型、文本与版本常量重新核查。更高版本的成功使用仍缺真实环境。工作站长流问题的根因仍未确定。

## 22 个辅助方法

前九项随真实实例数据用例执行，两代同地域观察相同。同步独有 get_new_events 与 close，异步独有 aclose。第十项 WriteInfo 即使在云测进程调用也执行本地解析。分页器查询了真实资源。其余本地方法在 Python 3.10.20 和 3.12.15 均从已安装 wheel 执行，文件样例使用真实临时文件。

| 方法与参数 | 适用模式与结果 | 检查效果 |
| --- | --- | --- |
| [CommandHandle.disconnect](../../../docs/preview-methods.md#commandhandle-disconnect) | 通过 / 通过 | 断开流后同一进程仍在远端列表中。 |
| [CommandHandle.wait](../../../docs/preview-methods.md#commandhandle-wait) | 通过 / 通过 | 核对返回 stdout、退出码与输出回调。 |
| [CommandHandle.kill](../../../docs/preview-methods.md#commandhandle-kill) | 通过 / 通过 | 终止原 PID，独立检查进程停止。 |
| [CommandHandle.send_stdin](../../../docs/preview-methods.md#commandhandle-send_stdin) | 通过 / 通过 | 用命令句柄写入 bytes，从命令输出读回内容。 |
| [CommandHandle.close_stdin](../../../docs/preview-methods.md#commandhandle-close_stdin) | 通过 / 通过 | 关闭句柄 stdin 后，程序返回 EOF 标记。 |
| [WatchHandle.stop](../../../docs/preview-methods.md#watchhandle-stop) | 通过 / 通过 | 停止后同步再轮询抛错，异步退出回调收到 None。 |
| [WatchHandle.get_new_events](../../../docs/preview-methods.md#watchhandle-get_new_events) | 通过 / 无此入口 | 同步轮询收到了匹配文件名的创建或写入事件。 |
| [FileStreamReader.close](../../../docs/preview-methods.md#filestreamreader-close) | 通过 / 无此入口 | 同步文件流两次关闭，后续迭代未产生字节。 |
| [AsyncFileStreamReader.aclose](../../../docs/preview-methods.md#asyncfilestreamreader-aclose) | 无此入口 / 通过 | 异步文件流两次 aclose，后续迭代未产生字节。 |
| [WriteInfo.from_dict](../../../docs/preview-methods.md#writeinfo-from_dict) | 本地已验 | 字典生成预期名称、路径与类型；缺少路径抛出 KeyError。 |
| [CloudPaginator.next_items](../../../docs/preview-methods.md#cloudpaginator-next_items) | 云端已验 / 云端已验 | 真实云端取页。以普通资源和空页、非空筛选页运行，校验同一 Team、卷、快照或预热池的匹配项。 |
| [Template.from_image](../../../docs/preview-methods.md#template-from_image) | 本地已验 | 从同步和异步资源入口构建本地镜像配方；只提供用户名会抛 InvalidArgumentException。 |
| [TemplateRecipe.run_cmd](../../../docs/preview-methods.md#templaterecipe-run_cmd) | 本地已验 | 输入两个命令和运行用户，结果包含有序 RUN 步骤及用户。 |
| [TemplateRecipe.set_user](../../../docs/preview-methods.md#templaterecipe-set_user) | 本地已验 | 生成的 USER 步骤保留指定用户。 |
| [TemplateRecipe.set_workdir](../../../docs/preview-methods.md#templaterecipe-set_workdir) | 本地已验 | 本地 pathlib.Path 转成所给 WORKDIR 路径。 |
| [TemplateRecipe.set_envs](../../../docs/preview-methods.md#templaterecipe-set_envs) | 本地已验 | ENV 保留键名大小写、顺序和空值。空字典未新增步骤。 |
| [TemplateRecipe.set_start_cmd](../../../docs/preview-methods.md#templaterecipe-set_start_cmd) | 本地已验 | 生成带启动和就绪命令的独立结果；继续修改原配方后结果保留原值。 |
| [TemplateRecipe.set_ready_cmd](../../../docs/preview-methods.md#templaterecipe-set_ready_cmd) | 本地已验 | 生成就绪命令；后续修改源配方未影响已有结果。 |
| [FileContent.from_path](../../../docs/preview-methods.md#filecontent-from_path) | 本地已验 | 实际读取 260 字节文件，文本保留 CRLF，目录输入抛 IsADirectoryError。 |
| [FileContent.from_base64](../../../docs/preview-methods.md#filecontent-from_base64) | 本地已验 | 编码文本、bytes 还原原始内容。无效 Base64 和不匹配的文本编码均抛错。 |
| [FileContent.open](../../../docs/preview-methods.md#filecontent-open) | 本地已验 | 真实二进制文件读回一致，with 代码块发生异常后文件关闭。 |
| [CurrentSandboxConnection.from_response](../../../docs/preview-methods.md#currentsandboxconnection-from_response) | 本地已验 | 缺少版本或令牌时本地拒绝。另用同一实例真实响应中的四项连接字段绑定 envd，数据方法有独立业务结果。 |

## 可运行示例与核查边界

| 示例 | 本轮实际执行与效果 |
| --- | --- |
| sandbox_files.py | 工作站执行原示例退出 0，5,137 字节真实输入经上传、下载后一致。独立查询实例 404。 |
| sandbox_batch.py | 工作站执行原示例退出 0，批量任务的输出匹配预期，独立查询实例 404。 |
| sandbox_terminal.py | 工作站执行原示例退出 1，未观测到预期结果。两代同地域运行该示例的 write_order 函数均成功，工作站独立读回对应的订单字节。 |

首次工作站示例启动器把 POP 地址填入现行 Sandbox 管理端点，三项均在得到实例身份前报错。上表记录了改正配置后通过正常入口重新运行的结果。数据面直接传输测试依赖的尝试也曾中断。随后通过两份临时私有对象传输公开依赖及测试程序，校验归档与 wheel 哈希后离线安装；已独立确认两个对象及桶均已清除。三台数据测试实例分别删除 204 并独立查得详情 404。凭据和签名 URL 均未写入记录。

三个独立审查角度为控制操作及资源归属、原生 E2B 数据断言、手册与安装制品。首轮按公开方法和实际响应定位缺项。第二轮交叉核对 36 项正向控制、6 项本地拒绝、4 项未运行、8 套完整数据与句柄结果以及 93 个方法的参数入口。手册 46 个控制方法的 184 处参数声明（含 empty_body）与同步、异步调用绑定已核查，25 个数据与 22 个辅助方法共核查 91 个适用声明。检查参数名和样例调用未穷举所有值、地域和服务状态。

`uv build --wheel` 重建的制品与上列 SHA-256 一致。锁定依赖的仓库外 Python 3.10.20 与 3.12.15 分别运行 `python -I -m pytest -p no:cacheprovider -q <checkout>/tests`，各有 273 项本地回归通过。独立方法检查校验了全部 93 个文档入口，逐格比对了数据面 200 个结果。独立仓库的 `python scripts/check_docs.py` 检查本仓文档与链接，原始设计工作区另运行了该脚本的八项生成器检查。二代数据探针新增了可选 `--template-id`；默认和显式值均经本地请求构造检查，本轮二代实测直接以真实实例响应交给同一 `envd_methods.py`。

长期凭据的专用探针覆盖新建空 Team、显式 Key、轮换后新旧值鉴权、撤销和选择自动签发。当前仅实跑了帮助、未授权退出和无效地域等本地路径。两个 Python 版本均观察到未选择凭据变更时退出 2、零出站连接，也未写入报告。

维护者可使用仓库的 [真服探针说明](../../../tests/README.md) 复现选定方法。测试代理仅在其启动位置发起请求，复查工作站和杭州同地域表现时应分别运行。长期 Key 写操作和首次自动建 Key 的成功路径、高版本 envd 的三个正向条件、工作站长流以及 HTTPS 注入的证书条件仍待完成或解释。[持续跟踪事项](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)
