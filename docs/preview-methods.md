# 0.0.1-preview 方法手册与返回示例

本手册适用于 Python 包 `0.0.1rc0`。标为「实际输出」的代码块来自对应的运行记录。尖括号替代了资源名称、ID、凭据或内存地址。命令、文件和终端使用 E2B Python 2.51.0。

## 按任务查找方法

### 管理云资源

| 任务 | 入口 | 方法 |
| --- | --- | --- |
| 创建、连接和释放实例 | `client.Sandbox` | [create](#sandboxcreate)、[connect](#sandboxconnect)、[pause](#sandboxpause)、[update](#sandboxupdate)、[kill](#sandboxkill) |
| 查询实例状态、列举实例 | `client.Sandbox` | [get_info](#sandboxget_info)、[list](#sandboxlist) |
| 管理团队 | `client.Team` | [create](#teamcreate)、[list](#teamlist)、[get_info](#teamget_info)、[update](#teamupdate)、[delete](#teamdelete) |
| 管理和轮换 Team API Key | `client.ApiKey` | [create](#apikeycreate)、[list](#apikeylist)、[get_info](#apikeyget_info)、[update](#apikeyupdate)、[reset](#apikeyreset)、[delete](#apikeydelete) |
| 查询、调整和删除团队配额 | `client.Quota` | [get_info](#quotaget_info)、[list](#quotalist)、[update](#quotaupdate)、[delete](#quotadelete) |
| 管理存储卷 | `client.Volume` | [create](#volumecreate)、[list](#volumelist)、[get_info](#volumeget_info)、[update](#volumeupdate)、[delete](#volumedelete) |
| 保存和查询实例快照 | `client.Snapshot` | [create](#snapshotcreate)、[list](#snapshotlist)、[get_info](#snapshotget_info)、[delete](#snapshotdelete) |
| 管理模板缓存（一代模板示例） | `client.TemplateCache` | [create](#templatecachecreate)、[list](#templatecachelist)、[get_info](#templatecacheget_info)、[delete](#templatecachedelete) |
| 预热模板、调整预热数量 | `client.WarmPool` | [create](#warmpoolcreate)、[list](#warmpoollist)、[get_info](#warmpoolget_info)、[update](#warmpoolupdate)、[delete](#warmpooldelete) |
| 创建、查询、更新和删除模板 | `client.Template` | [create](#templatecreate)、[list](#templatelist)、[get_info](#templateget_info)、[update](#templateupdate)、[delete](#templatedelete) |
| 获取指定规格的真实模板 ID | `client.Template` | [resolve_id](#templateresolve_id) |
| 管理已显式配置 `template_profile_store` 的旧模板操作 | `client.Template` | [get_operation](#templateget_operation)、[resume / cancel](#继续或取消模板操作) |
| 从 VPC 访问沙箱内的 TCP 服务 | `client.Sandbox` | [allocate_l4_endpoint](#sandboxallocate_l4_endpoint) |

### 在实例中执行任务

| 任务 | 入口 | 方法 |
| --- | --- | --- |
| 检查 envd 是否运行 | `sb` | [is_running](#sb-is_running) |
| 获取业务端口主机名、文件传输 URL | `sb` | [get_host](#sb-get_host)、[upload_url](#sb-upload_url)、[download_url](#sb-download_url) |
| 启动、连接、查看和结束进程 | `sb.commands` | [run](#sb-commands-run)、[connect](#sb-commands-connect)、[list](#sb-commands-list)、[kill](#sb-commands-kill) |
| 向命令写入或关闭标准输入 | `sb.commands` | [send_stdin](#sb-commands-send_stdin)、[close_stdin](#sb-commands-close_stdin) |
| 创建和操作交互终端 | `sb.pty` | [create](#sb-pty-create)、[connect](#sb-pty-connect)、[send_stdin](#sb-pty-send_stdin)、[resize](#sb-pty-resize)、[kill](#sb-pty-kill) |
| 读写文件、批量写入 | `sb.files` | [read](#sb-files-read)、[write](#sb-files-write)、[write_files](#sb-files-write_files) |
| 查询路径和目录内容 | `sb.files` | [exists](#sb-files-exists)、[get_info](#sb-files-get_info)、[list](#sb-files-list) |
| 创建目录、重命名、删除和监听 | `sb.files` | [make_dir](#sb-files-make_dir)、[rename](#sb-files-rename)、[remove](#sb-files-remove)、[watch_dir](#sb-files-watch_dir) |

### 处理返回对象和本地输入

| 任务 | 入口或返回对象 | 方法 |
| --- | --- | --- |
| 等待或结束进程、断开输出连接 | 命令或 PTY 返回的进程句柄 | [wait](#commandhandle-wait)、[kill](#commandhandle-kill)、[disconnect](#commandhandle-disconnect) |
| 给命令句柄写入或关闭标准输入 | 命令句柄 | [send_stdin](#commandhandle-send_stdin)、[close_stdin](#commandhandle-close_stdin) |
| 读取目录事件、停止监听 | `sb.files.watch_dir(...)` 返回的句柄 | [get_new_events](#watchhandle-get_new_events)（同步轮询）、[stop](#watchhandle-stop)。异步监听通过 `on_event` 接收事件。 |
| 释放文件读取流 | 同步 / 异步文件流 | [close](#filestreamreader-close)（同步）、[aclose](#asyncfilestreamreader-aclose)（异步） |
| 读取下一页云资源 | 资源 `list()` 返回的分页器 `pages` | [next_items](#cloudpaginator-next_items)。同步用 `pages.next_items()`，异步用 `await pages.next_items()`。 |
| 从镜像开始编写本地模板配方 | `client.Template()` | [from_image](#template-from_image) |
| 设置配方的构建步骤和启动命令 | 上一步返回的 `recipe` | [run_cmd](#templaterecipe-run_cmd)、[set_user](#templaterecipe-set_user)、[set_workdir](#templaterecipe-set_workdir)、[set_envs](#templaterecipe-set_envs)、[set_start_cmd](#templaterecipe-set_start_cmd)、[set_ready_cmd](#templaterecipe-set_ready_cmd) |
| 读取本地文件或解码 Base64 | `FileContent` | [from_path](#filecontent-from_path)、[open](#filecontent-open)、[from_base64](#filecontent-from_base64) |
| 将文件写入响应转成结果对象 | `WriteInfo` | [from_dict](#writeinfo-from_dict) |

[嵌套输入字段](#嵌套输入字段)列出配置字典的键、类型和取值。

## 如何调用资源方法

```python
from agent_sandbox_sdk import AgentSandbox, CloudApiError, PreviewUnsupportedError, UNSET

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
```

管理模板、团队等资源需要有相应权限的 RAM 身份。管理 Sandbox 使用所属 Team 的 API Key。可以显式提供 Key，也可以用 RAM 凭据查找该 Team 中唯一有效且能读取完整值的 Key。[配置凭据](configuration.md)

将 `team_id`、`sandbox_id`、`template_id` 换成自己的资源 ID。`team_name`、`template_name`、`snapshot_name` 分别填写团队、模板和快照的名称。`image` 填写该地域能拉取的镜像地址。写操作请使用自己的测试资源。

出参表中的“可缺”表示缺少该字段时读到 `UNSET`。可读取 `None` 的字段会在表中标明。结果或整页对象上列出的 `code`、`message`、`request_id` 缺失时直接读到 `None`。嵌套字段的返回情况以父对象有值为前提，`[i]` 表示列表中的一项。

实例方法 `sb.get_info()`、`sb.update(...)`、`sb.pause()`、`sb.connect()` 和 `sb.kill()` 会使用该实例的 ID 和 Team ID。

列表方法返回分页器。`pages.next_items()` 读取一页，`pages.last_result` 保存这页的完整结果，`pages.has_next` 表示还能继续读取。若手动传 `next_token`，请沿用上次查询的条件和每页条数。

服务返回错误时可捕获 `CloudApiError`。传入本版不支持的选项时可能收到 `PreviewUnsupportedError`。

使用 `client.AsyncTeam` 等异步入口时，用 `await pages.next_items()` 读取列表，其他云资源方法在调用时加 `await`。下面的团队查询可以保存为 `.py` 文件直接运行，需要 `sandbox:ListTeams` 权限。

```python
import asyncio
from agent_sandbox_sdk import AgentSandbox

async def main():
    client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
    pages = client.AsyncTeam.list(max_results=10)
    for item in await pages.next_items():
        print(item.name)

asyncio.run(main())
```

下文含 `await` 的片段可以放进这样的 `async def` 函数，也可以在 `python -m asyncio` 交互环境中运行。

## Sandbox

### `Sandbox.create`

**入参**

`template_id`、`template_name`、`snapshot_name` 必须三选一。按模板启动时，直接填写或按名称查到的模板 ID 如果是 UUID，SDK 会抛出 `PreviewUnsupportedError`。

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 非必填 | 已就绪模板的 ID。有模板读取权限时，多规格模板可填任一仍可见的档位 ID。只有 Team Key 且省略规格时，按填写的物理 ID 启动。固定模板也可填当前 Team 可用的别名，如 `"base"` |
| `team_id` | `str` | 必填 | Team ID |
| `template_name` | `str` | 非必填 | 当前 Team 内唯一的普通模板名。多规格模板填写创建时的公开名称。按多规格模板名启动需要 `sandbox:ListTemplates` 和 `sandbox:GetTemplate` 权限 |
| `snapshot_name` | `str` | 非必填 | 使用 `TeamName/name[:tag]`。无法覆盖源实例的环境变量、挂载卷、VPC 或身份配置 |
| `cpu` | `int` 或 `float` | 非必填 | 本次实例的 vCPU 核数，正整数或表示整核的浮点数。传一项时须唯一匹配一档 |
| `memory_size` | `int` | 非必填 | 本次实例的内存（MB），1 至 2,147,483,647。同时填 CPU、内存时须匹配同一档。两项都省略时使用模板默认规格。按快照创建不能指定规格 |
| `timeout` | `int` | 非必填 | 实例运行时限，0 至 604800 秒。传 0 使用服务默认值，1 至 59 秒按 60 秒计算 |
| `on_timeout` | `str` | 非必填 | 到期动作。默认 `"kill"`，终止实例。`"pause"` 保存内存和文件系统，要求模板支持完整暂停 |
| `auto_resume` | `bool` | 非必填 | 默认 `False`。传 `True` 时须同时传 `on_timeout="pause"`，访问已完整暂停的实例可触发恢复。已终止的实例无法恢复 |
| `metadata` | `dict[str, str]` | 非必填 | 自定义键值对。键不能以 `fc.sandbox.` 开头，也不能使用 `layerTemplateMounts`。多规格模板另保留 `abx:profile-default`、`abx:profile-physical`、`abx:profile-name` |
| `env_vars` | `dict[str, str]` | 非必填 | 实例环境变量 |
| `network` | `SandboxNetworkCreateConfig` | 非必填 | 传 `{"allow_public_traffic": False}` 可禁止匿名访问业务端口 |
| `iam` | `SandboxIdentityConfig` | 非必填 | 托管身份。可设置名称、会话策略、角色域名和失败策略 |
| `ingress_vpc_config` | `VpcConfig` | 非必填 | 入站 VPC、交换机和安全组，须先开通入站 VPC |
| `egress_vpc_config` | `VpcConfig` | 非必填 | 同地域的出口 VPC、交换机和安全组 |
| `volume_mounts` | `list[SandboxVolumeMountOptions]` | 非必填 | 从模板创建时按卷名和绝对路径挂载 |
| `sandbox_id` | `str` | 非必填 | 使用获准的自定义实例 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `Sandbox`，异步返回 `AsyncSandbox`。

<a id="控制返回对象"></a>
<a id="preview-control-metadata"></a>
<a id="preview-control-sandbox-network"></a>
<a id="preview-control-sandbox-connection"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `sb.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `sb.team_id` | `str` | 必返 | 本次创建或连接指定的 Team ID。 |
| `sb.sandbox_domain` | `str` | 必返 | 实例流量入口使用的基础域名。 |
| `sb.traffic_access_token` | `str` 或 `None` | 必返 | 访问受保护业务端口的令牌。未提供时为 `None`。 |
| `sb.envd_api_url` | `str` | 有实例服务地址时可读 | 命令、文件和终端服务地址。 |
| `sb.envd_direct_url` | `str` | 有直连地址时可读 | 供外部客户端使用文件 URL 的实例专属地址。 |
| `sb.commands` | `Commands` 或 `AsyncCommands` | 数据连接可用时可读 | 命令操作。 |
| `sb.files` | `Filesystem` 或 `AsyncFilesystem` | 数据连接可用时可读 | 文件操作。 |
| `sb.pty` | `Pty` 或 `AsyncPty` | 数据连接可用时可读 | 交互式终端操作。 |
| `sb.result` | `SandboxConnectionResult` | 必返 | 本次创建或连接的结果。 |
| `sb.result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `sb.result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `sb.result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `sb.result.sandbox` | `SandboxConnectionInfo` | 必返 | 实例及其连接信息。 |
| `sb.result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `sb.result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `sb.result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `sb.result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `sb.result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `sb.result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`s = sb.result.sandbox`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `s.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `s.state` | `str` | 可缺 | 实例状态。 |
| `s.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `s.template_id` | `str` | 可缺 | 从多规格模板直接启动且来源已确认时返回默认档 ID。其他实例沿用服务返回的标识，可能是 `base` 等别名。 |
| `s.template_name` | `str` | 多规格来源已确认时返回 | 创建模板时填写的公开名称。 |
| `s.snapshot_id` | `str` | 始终为 `UNSET` | 创建实例所用的源快照 ID。 |
| `s.started_at` | `str` | 可缺 | 启动时间。 |
| `s.end_at` | `str` | 可缺 | 预计到期时间。 |
| `s.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `s.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `s.cpu` | `int`（类型注解为 `float`） | 可缺 | 分配的 vCPU 核数。 |
| `s.memory_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 内存容量，单位 MB。 |
| `s.disk_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 磁盘容量，单位 MB。 |
| `s.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `s.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `s.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `s.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `s.network.allow_internet_access` | `bool` | 可缺 | 默认是否允许实例访问互联网。 |
| `s.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `s.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `s.resource_tags` | `list[ResourceTagInfo]` | 始终为 `UNSET` | 云资源标签。 |
| `s.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `s.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `s.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `s.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `s.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `s.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `s.domain` | `str` | 必返 | 实例流量入口的基础域名。 |
| `s.access_token` | `str` | 必返 | 用于命令、文件与终端服务的实例令牌。 |
| `s.traffic_access_token` | `str` | 可缺 | 用于受保护业务端口的流量令牌。 |
| `s.extra_fields` | `dict[str, Any]` | 必返 | 含本实例的服务版本 `envdVersion`，也可含 `clientID`、`alias`、`memoryMB`、`diskSizeMB`。后两项保留原始 MiB 值。 |

实例及嵌套的网络对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, timeout=120)
print({"sandbox_id": sb.sandbox_id, "template_id": sb.result.sandbox.template_id})
```

**实际输出**

```text
{'sandbox_id': '<sandbox-id>', 'template_id': '<template-reference>'}
```

**使用多规格模板的实际输出**（杭州，显式配置了 `template_profile_store`）。传入 4 核档的 ID，省略规格时使用该模板的默认档。

```python
sb = client.Sandbox.create(team_id=team_id, template_id=id_4c)
try:
    print(sb.result.sandbox.template_id)
    result = sb.commands.run("printf python-profile-ready")
    print(result.stdout, result.exit_code)
finally:
    sb.kill()
```

```text
<default-id>
python-profile-ready 0
```

### `Sandbox.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `template_id` | `str` | 非必填 | 多规格模板任一档的 ID，只返回该模板直接启动的可见实例。每次只读取一页服务结果，本页为空时仍可有下一页。单规格模板不支持此筛选。遇到来源不能确认的候选实例，取页会抛出 `PreviewUnsupportedError` |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `max_results` | `int` | 非必填 | 服务默认 `20`，范围 1 至 100 |
| `state` | `list[str]` | 非必填 | 省略时返回可见状态。可选 `running`、`paused`、`snapshotting`、`snapshot_failed`、`terminated` |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[SandboxInfo, SandboxPage]`，异步返回 `AsyncCloudPaginator[SandboxInfo, SandboxPage]`。

<a id="preview-control-pages"></a>
<a id="return-paginator"></a>
<a id="preview-control-page-sandbox"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `SandboxPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `SandboxPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[SandboxInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.code` | `str` 或 `None` | 值为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 值为 `None` | 业务结果说明。 |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.sandboxes` | `list[SandboxInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 按多规格模板 ID 筛选时返回 | 请求的每页条数。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `SandboxInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `item.state` | `str` | 必返 | 实例状态。可返回 `running`、`paused`、`snapshotting`、`snapshot_failed`。显式筛选终态时还可返回 `terminated`。 |
| `item.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `item.template_id` | `str` | 可缺 | 从多规格模板直接启动且来源已确认时返回默认档 ID。其他实例沿用服务返回的标识，可能是 `base` 等别名。 |
| `item.template_name` | `str` | 多规格来源已确认时返回 | 创建模板时填写的公开名称。 |
| `item.snapshot_id` | `str` | 始终为 `UNSET` | 创建实例所用的源快照 ID。 |
| `item.started_at` | `str` | 可缺 | 启动时间。 |
| `item.end_at` | `str` | 可缺 | 预计到期时间。 |
| `item.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `item.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `item.cpu` | `int`（类型注解为 `float`） | 可缺 | 分配的 vCPU 核数。 |
| `item.memory_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 内存容量，单位 MB。 |
| `item.disk_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 磁盘容量，单位 MB。 |
| `item.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `item.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `item.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `item.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `item.network.allow_internet_access` | `bool` | 可缺 | 默认是否允许实例访问互联网。 |
| `item.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `item.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `item.resource_tags` | `list[ResourceTagInfo]` | 始终为 `UNSET` | 云资源标签。 |
| `item.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `item.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `item.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `item.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `item.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `item.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 可含 `clientID`、`alias`、`envdVersion`、`memoryMB`、`diskSizeMB`。后两项保留原始 MiB 值。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
items = client.Sandbox.list(team_id=team_id, max_results=2).next_items()
print([{"sandbox_id": s.sandbox_id, "state": s.state} for s in items])
```

**实际输出**

```text
[{'sandbox_id': '<sandbox-id-1>', 'state': 'running'}, {'sandbox_id': '<sandbox-id-2>', 'state': 'terminated'}]
```

### `Sandbox.get_info`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`SandboxInfo`。

<a id="sandbox-详情与分页结果"></a>
<a id="preview-control-sandbox-info"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `info.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `info.state` | `str` | 必返 | 实例状态。可返回 `running`、`paused`、`snapshotting`、`snapshot_failed`。终止实例的详情查询返回 404。 |
| `info.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `info.template_id` | `str` | 可缺 | 从多规格模板直接启动且来源已确认时返回默认档 ID。其他实例沿用服务返回的标识，可能是 `base` 等别名。 |
| `info.template_name` | `str` | 多规格来源已确认时返回 | 创建模板时填写的公开名称。 |
| `info.snapshot_id` | `str` | 始终为 `UNSET` | 创建实例所用的源快照 ID。 |
| `info.started_at` | `str` | 可缺 | 启动时间。 |
| `info.end_at` | `str` | 可缺 | 预计到期时间。 |
| `info.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `info.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `info.cpu` | `int`（类型注解为 `float`） | 可缺 | 分配的 vCPU 核数。 |
| `info.memory_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 内存容量，单位 MB。 |
| `info.disk_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 磁盘容量，单位 MB。 |
| `info.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `info.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `info.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `info.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `info.network.allow_internet_access` | `bool` | 可缺 | 默认是否允许实例访问互联网。 |
| `info.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `info.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `info.resource_tags` | `list[ResourceTagInfo]` | 始终为 `UNSET` | 云资源标签。 |
| `info.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `info.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `info.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `info.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `info.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `info.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `info.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `info.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `info.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `info.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `info.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `info.extra_fields` | `dict[str, Any]` | 必返 | 可含 `clientID`、`alias`、`envdVersion`、`memoryMB`、`diskSizeMB`。后两项保留原始 MiB 值。 |

**按实例 ID 查询**

```python
info = client.Sandbox.get_info(sandbox_id, team_id=team_id)
print(type(info).__name__, {
    "state": info.state,
    "cpu": info.cpu,
    "memory_size": info.memory_size,
    "disk_size": info.disk_size,
    "same_id": info.sandbox_id == sandbox_id,
})
```

**实际输出**

```text
SandboxInfo {'state': 'running', 'cpu': 2, 'memory_size': UNSET, 'disk_size': UNSET, 'same_id': True}
```

**在已连接的实例上查询**

```python
info = sb.get_info()
print({"response_type": type(info).__name__,
       "state": info.state, "cpu": info.cpu, "memory_size": info.memory_size,
       "disk_size": info.disk_size, "team_id": info.team_id})
```

**实际输出**

```text
{'response_type': 'SandboxInfo', 'state': 'running', 'cpu': 2, 'memory_size': UNSET, 'disk_size': UNSET, 'team_id': UNSET}
```

### `Sandbox.update`

**入参**

`timeout` 和 `network` 必须二选一。

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `timeout` | `int` | 非必填 | 实例运行时限，1 至 604740 秒。1 至 59 秒按 60 秒计算 |
| `network` | `SandboxNetworkUpdateOptions` | 非必填 | 完整的网络策略，包含本次要保留的所有规则 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`SandboxInfo`。更新成功时，以下实例属性均为 `UNSET`。

<a id="preview-control-sandbox-update"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `info.sandbox_id` | `str` | 始终为 `UNSET` | 实例 ID。 |
| `info.state` | `str` | 始终为 `UNSET` | 实例状态。 |
| `info.team_id` | `str` | 始终为 `UNSET` | 实例所属的 Team ID。 |
| `info.template_id` | `str` | 始终为 `UNSET` | 创建实例的模板标识，可能是模板别名，如 `base`。 |
| `info.template_name` | `str` | 始终为 `UNSET` | 模板名称。 |
| `info.snapshot_id` | `str` | 始终为 `UNSET` | 创建实例所用的源快照 ID。 |
| `info.started_at` | `str` | 始终为 `UNSET` | 启动时间。 |
| `info.end_at` | `str` | 始终为 `UNSET` | 预计到期时间。 |
| `info.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `info.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `info.cpu` | `int`（类型注解为 `float`） | 始终为 `UNSET` | 分配的 vCPU 核数。 |
| `info.memory_size` | `int` | 始终为 `UNSET` | 内存容量，单位 MB。 |
| `info.disk_size` | `int` | 始终为 `UNSET` | 磁盘容量，单位 MB。 |
| `info.metadata` | `dict[str, str]` | 始终为 `UNSET` | 自定义元数据，键和值均为字符串。 |
| `info.network` | `SandboxNetworkInfo` | 始终为 `UNSET` | 实例网络设置。 |
| `info.resource_tags` | `list[ResourceTagInfo]` | 始终为 `UNSET` | 云资源标签。 |
| `info.on_timeout` | `str` | 始终为 `UNSET` | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `info.auto_resume` | `bool` | 始终为 `UNSET` | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `info.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `info.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `info.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `info.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `info.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `info.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `info.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `info.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `info.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `info.extra_fields` | `dict[str, Any]` | 必返 | 空字典。 |

**调用**

```python
result = sb.update(timeout=900)
print({"response_type": type(result).__name__,
       "sandbox_id": result.sandbox_id, "timeout": result.timeout})
```

**实际输出**

```text
{'response_type': 'SandboxInfo', 'sandbox_id': UNSET, 'timeout': UNSET}
```

### `Sandbox.pause`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 支持完整暂停的实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `memory` | `bool` | 非必填 | 省略或传 `True` 时，手动暂停并保存内存和文件系统。preview 不支持 `False` |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

<a id="preview-control-ack"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = sb.pause()
print(result)
```

**实际输出**

```text
{}
```

### `Sandbox.connect`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID。连接已暂停的实例会恢复运行 |
| `team_id` | `str` | 必填 | Team ID |
| `timeout` | `int` | 非必填 | 服务默认 `300`，1 至 604740 秒。1 至 59 秒按 60 秒计算 |
| `memory` | `bool` | 非必填 | 省略或传 `True` 时，连接已完整暂停的实例会恢复其内存和文件系统，无需开启 `auto_resume`。preview 不支持 `False` |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `Sandbox`，异步返回 `AsyncSandbox`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `sb.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `sb.team_id` | `str` | 必返 | 本次创建或连接指定的 Team ID。 |
| `sb.sandbox_domain` | `str` | 必返 | 实例流量入口使用的基础域名。 |
| `sb.traffic_access_token` | `str` 或 `None` | 必返 | 访问受保护业务端口的令牌。未提供时为 `None`。 |
| `sb.envd_api_url` | `str` | 有实例服务地址时可读 | 命令、文件和终端服务地址。 |
| `sb.envd_direct_url` | `str` | 有直连地址时可读 | 供外部客户端使用文件 URL 的实例专属地址。 |
| `sb.commands` | `Commands` 或 `AsyncCommands` | 数据连接可用时可读 | 命令操作。 |
| `sb.files` | `Filesystem` 或 `AsyncFilesystem` | 数据连接可用时可读 | 文件操作。 |
| `sb.pty` | `Pty` 或 `AsyncPty` | 数据连接可用时可读 | 交互式终端操作。 |
| `sb.result` | `SandboxConnectionResult` | 必返 | 本次创建或连接的结果。 |
| `sb.result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `sb.result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `sb.result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `sb.result.sandbox` | `SandboxConnectionInfo` | 必返 | 实例及其连接信息。 |
| `sb.result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `sb.result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `sb.result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `sb.result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `sb.result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `sb.result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`s = sb.result.sandbox`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `s.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `s.state` | `str` | 可缺 | 实例状态。 |
| `s.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `s.template_id` | `str` | 可缺 | 从多规格模板直接启动且来源已确认时返回默认档 ID。其他实例沿用服务返回的标识，可能是 `base` 等别名。 |
| `s.template_name` | `str` | 多规格来源已确认时返回 | 创建模板时填写的公开名称。 |
| `s.snapshot_id` | `str` | 始终为 `UNSET` | 创建实例所用的源快照 ID。 |
| `s.started_at` | `str` | 可缺 | 启动时间。 |
| `s.end_at` | `str` | 可缺 | 预计到期时间。 |
| `s.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `s.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `s.cpu` | `int`（类型注解为 `float`） | 可缺 | 分配的 vCPU 核数。 |
| `s.memory_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 内存容量，单位 MB。 |
| `s.disk_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 磁盘容量，单位 MB。 |
| `s.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `s.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `s.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `s.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `s.network.allow_internet_access` | `bool` | 可缺 | 默认是否允许实例访问互联网。 |
| `s.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `s.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `s.resource_tags` | `list[ResourceTagInfo]` | 始终为 `UNSET` | 云资源标签。 |
| `s.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `s.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `s.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `s.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `s.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `s.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `s.domain` | `str` | 必返 | 实例流量入口的基础域名。 |
| `s.access_token` | `str` | 必返 | 用于命令、文件与终端服务的实例令牌。 |
| `s.traffic_access_token` | `str` | 可缺 | 用于受保护业务端口的流量令牌。 |
| `s.extra_fields` | `dict[str, Any]` | 必返 | 含本实例的服务版本 `envdVersion`，也可含 `clientID`、`alias`、`memoryMB`、`diskSizeMB`。后两项保留原始 MiB 值。 |

实例及嵌套的网络对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
connected = await client.AsyncSandbox.connect(
    sandbox_id=sandbox_id, team_id=team_id, timeout=900,
)
result = connected.result
print({"response_type": type(result).__name__,
       "same_instance": result.sandbox.sandbox_id == sandbox_id})
```

**实际输出**

```text
{'response_type': 'SandboxConnectionResult', 'same_instance': True}
```

### `Sandbox.kill`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = sb.kill()
print(result)
```

**实际输出**

```text
{}
```

**按实例 ID 删除**

```python
result = client.Sandbox.kill(sandbox_id, team_id=team_id)
print(dict(result))
print((result.code, result.message, bool(result.request_id)))
```

**实际输出**

```text
{}
(None, None, True)
```

### `Sandbox.allocate_l4_endpoint`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 已配置入站 VPC 的运行中实例 ID |
| `team_id` | `str` | 必填 | 实例所属 Team |
| `internal_port` | `int` | 必填 | 实例在 `0.0.0.0` 监听的 TCP 端口，范围 1 至 65535，49983 为保留端口 |
| `protocol` | `str` | 非必填 | TCP，默认 `tcp` |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`L4EndpointInfo`。

<a id="preview-control-l4"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.host` | `str` | 必返 | 用于访问私网端口的主机地址。 |
| `result.port` | `int` | 必返 | 对外分配的端口（1–65535）。 |
| `result.internal_port` | `int` | 必返 | 实例内的目标端口。 |
| `result.protocol` | `str` | 必返 | 传输协议，值为 `tcp`。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
try:
    client.Sandbox.allocate_l4_endpoint(sandbox_id, team_id=team_id, internal_port=8080)
except CloudApiError as error:
    print(type(error).__name__, error.status_code, error.code)
```

**实际错误（实例未配置入站 VPC）**

```text
CloudApiError 503 503
```

## Template

### `Template.create`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | Team 内唯一的模板名。多规格模板的名称以字母或数字开头，可含字母、数字、连字符和下划线。拼入规格后的云模板名最长 36 字符 |
| `team_id` | `str` | 必填 | 创建模板的 Team ID。需要 `sandbox:CreateTemplate` 权限，多规格模板还需 `sandbox:ListTemplates` |
| `runtime_config` | `TemplateRuntimeConfig / None` | 非必填 | 普通模板同时传 CPU 和内存会创建多规格模板，填写的规格作为默认档。省略或只传其中一项创建单规格模板。Layer 只接受省略或 `None` |
| `runtime_config["cpu"]` | `int` 或 `float` | 非必填 | 模板默认 vCPU 核数，至少 1 核，支持 `4` 或 `4.0` 等整核值 |
| `runtime_config["memory_size"]` | `int` | 非必填 | 内存容量（MB），例如 `8192`。SDK 接受 1 至 2,147,483,647，实际可用规格取决于地域和模板 |
| `client_token` | `str` | 非必填 | 仅曾显式配置 `template_profile_store` 的客户端支持。默认配置传此参数会抛出 `PreviewUnsupportedError` |
| `build_config` | `TemplateBuildConfig / LayerTemplateBuildConfig / FinalTemplateRecipe` | 必填 | 填写含 `image` 的字典，镜像需本地域可拉取。普通模板也接受本地配方 |
| `resource_tags` | `list[CreateTemplateResourceTagsItem]` | 非必填 | 多规格模板最多 18 个自定义标签，`abx-profile-set`、`abx-profile-sizes` 为保留键 |
| `template_type` | `'default' / 'layer'` | 非必填 | 默认 `"default"`，创建普通模板。传 `"layer"` 创建 Layer 模板，账号未开通 Layer 时返回 403 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TemplateCreateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template` | `TemplateInfo` | 必返 | 模板信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。 |
| `result.template.name` | `str` | 多规格模板返回 | 创建时填写的公开名称。 |
| `result.template.team_id` | `str` | 始终为 `UNSET` | 模板所属的 Team ID。 |
| `result.template.team_name` | `str` | 始终为 `UNSET` | 模板所属的 Team 名称。 |
| `result.template.resource_group_id` | `str` | 始终为 `UNSET` | 资源组 ID。 |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 始终为 `UNSET` | 资源标签。 |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 始终为 `UNSET` | 模板的资源与网络配置。 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 始终为 `UNSET` | 镜像及构建配置。 |
| `result.template.created_time` | `str` | 始终为 `UNSET` | 创建时间。 |
| `result.template.status` | `PublicTemplateStatusInfo` | 始终为 `UNSET` | 构建状态和失败原因。 |
| `result.template.template_type` | `str` | 始终为 `UNSET` | 模板类型。 |
| `result.template.qos` | `str` | 始终为 `UNSET` | 模板的套餐。 |
| `result.template.profiles` | `list[TemplateProfileInfo]` | 为 `UNSET` | 各档的 ID 和状态可用 `Template.get_info` 读取。 |
| `result.template.management` | `TemplateManagementInfo` | 为 `UNSET` | 可用 `Template.get_info` 查询当前可见的各档。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**单规格模板调用**

```python
result = client.Template.create(
    name=template_name, team_id=team_id,
    build_config={"image": image, "os_type": "linux-amd64"},
    runtime_config={"memory_size": 2048},
)
print(type(result).__name__, {"template_id": result.template.template_id})
```

**返回格式示例**

```text
TemplateCreateResult {'template_id': '<template-id>'}
```

**创建带标签的模板**

```python
from secrets import token_hex

tag_value = token_hex(8)
result = client.Template.create(
    name=f"sdk-receipt-{tag_value}",
    team_id=team_id,
    build_config={"image": image, "os_type": "linux-amd64"},
    runtime_config={"memory_size": 2048},
    resource_tags=[{"tag_key": "sdk-receipt-check", "tag_value": tag_value}],
)
print((result.code, result.message, bool(result.request_id)))
```

**返回格式示例**

```text
('200', 'success', True)
```

**多规格调用**

```python
result = client.Template.create(
    name=template_name, team_id=team_id,
    runtime_config={"cpu": 1, "memory_size": 2048},
    build_config={"image": image},
)
template_id = result.template.template_id
```

**使用旧配置的调用与实际返回**（杭州，显式配置了 `template_profile_store`）

```python
result = client.Template.create(
    name=template_name, team_id=team_id, client_token=token,
    runtime_config={"cpu": 1, "memory_size": 2048},
    resource_tags=[{"tag_key": "sdk-multisize-test", "tag_value": marker}],
    build_config={"image": image, "os_type": "linux-amd64"},
)
```

**实际返回字段**（杭州，名称和 ID 已替换）

```text
TemplateCreateResult
result.template.template_id = '<default-id>'
result.template.name = '<template-name>'
result.code = '200'
result.message = 'success'
```

### `Template.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 要查询普通模板和 Layer 的 Team ID。需要 `sandbox:ListTemplates` 权限 |
| `max_results` | `int` | 非必填 | 每页 1 至 100 个模板，默认 20。多规格模板按可见的默认档占一项，显示创建时的名称 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记 |
| `resource_tags` | `list[ListTemplatesResourceTagsItem]` | 非必填 | 标签筛选，例如 `[{"tag_key": "stage", "tag_value": "dev"}]`。多规格模板须各档均可见且都匹配。每项的 `tag_key`、`tag_value` 均非必填 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[TemplateInfo, TemplatePage]`，异步返回 `AsyncCloudPaginator[TemplateInfo, TemplatePage]`。

<a id="preview-control-page-template"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `TemplatePage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `TemplatePage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[TemplateInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.templates` | `list[TemplateInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.max_results` | `int` | 必返 | 本次请求的每页条数。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `TemplateInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。 |
| `item.name` | `str` | 可缺 | 模板名称。 |
| `item.team_id` | `str` | 必返 | 模板所属的 Team ID。 |
| `item.team_name` | `str` | 可缺 | 模板所属的 Team 名称。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 可缺 | 资源标签。 |
| `item.resource_tags[i].tag_key` | `str` | 必返 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 必返 | 标签值。 |
| `item.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 普通模板可返回，Layer 始终为 `UNSET` | 模板的资源与网络配置。 |
| `item.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 镜像及构建配置。 |
| `item.created_time` | `str` | 可缺 | 创建时间。 |
| `item.status` | `PublicTemplateStatusInfo` | 可缺 | 构建状态和失败原因。 |
| `item.template_type` | `str` | 必返 | 模板类型，`default` 表示普通模板，`layer` 表示 Layer。 |
| `item.qos` | `str` | 始终为 `UNSET` | 模板的套餐。 |
| `item.management` | `TemplateManagementInfo` | 默认列表为 `UNSET` | 用 `Template.get_info` 查看各档是否齐全。 |
| `item.management.state` | `str` | 仅旧配置可返回 | 创建中 `creating`、可用 `active`、更新中 `updating`、删除中 `deleting` 或取消中 `cancelling`。 |
| `item.management.operation_id` | `str` | 仅旧配置可返回 | 显式配置 `template_profile_store` 后可用于查询原操作。 |
| `item.profiles` | `list[TemplateProfileInfo]` | 为 `UNSET` | 用 `Template.get_info` 查询所有规格。 |
| `item.runtime_config.cpu` | `int` 或 `float` | 可缺 | 模板配置的 vCPU 核数。 |
| `item.runtime_config.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `item.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `item.runtime_config.allow_internet_access` | `bool` | 可缺 | 默认是否允许实例访问互联网。 |
| `item.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 实例的出站 VPC 配置。 |
| `item.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许的入站来源 VPC ID。 |
| `item.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志投递位置。 |
| `item.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | 出站 VPC ID。 |
| `item.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |
| `item.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 用于配置出站网络的 RAM 角色。 |
| `item.runtime_config.log_config.project` | `str` | 可缺 | 日志服务 Project 名称。 |
| `item.runtime_config.log_config.logstore` | `str` | 可缺 | 日志服务 Logstore 名称。 |
| `item.build_config.image` | `str` | 可缺 | 源镜像地址。 |
| `item.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建时使用的网络。 |
| `item.build_config.os_type` | `str` | 可缺 | 操作系统和架构。 |
| `item.build_config.start_command` | `str` | 可缺 | 启动命令。 |
| `item.build_config.ready_command` | `str` | 可缺 | 就绪检查命令。 |
| `item.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按执行顺序排列的构建步骤。 |
| `item.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端。 |
| `item.build_config.network_config.vpc_id` | `str` | 可缺 | 构建网络的 VPC ID。 |
| `item.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID。 |
| `item.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.build_config.steps[i].type` | `str` | 可缺 | 构建指令类型，如 `RUN`、`ENV`、`USER`、`WORKDIR`。 |
| `item.build_config.steps[i].args` | `list[str]` | 可缺 | 按原顺序排列的指令参数。 |
| `item.status.state` | `str` | 必返 | `building` 构建中，`ready` 已就绪，`updating` 更新中，`updateFailed` 更新失败，`error` 构建失败。 |
| `item.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 失败原因。 |
| `item.status.finished_at` | `str` | 可缺 | 构建或更新的完成时间。 |
| `item.status.reason.message` | `str` | 可缺 | 错误说明。 |
| `item.status.reason.step` | `str` | 可缺 | 出错的步骤。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
items = client.Template.list(team_id=team_id, max_results=2).next_items()
print([{"template_id": t.template_id, "name": t.name, "template_type": t.template_type} for t in items])
```

**实际输出**

```text
[{'template_id': '<template-id-1>', 'name': '<template-name-1>', 'template_type': 'default'}, {'template_id': '<template-id-2>', 'name': '<template-name-2>', 'template_type': 'default'}]
```

### `Template.get_info`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 普通模板或 Layer 模板的 ID。多规格模板可用任一仍可见的原始成员 ID 查询各档，需要 `sandbox:GetTemplate` 和 `sandbox:ListTemplates` 权限。已删除 ID 返回 404 |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TemplateGetResult`。

<a id="preview-control-template"></a>
<a id="preview-control-template-config"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template` | `TemplateInfo` | 必返 | 模板信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。 |
| `result.template.name` | `str` | 可缺 | 模板名称。 |
| `result.template.team_id` | `str` | 必返 | 模板所属的 Team ID。 |
| `result.template.team_name` | `str` | 可缺 | 模板所属的 Team 名称。 |
| `result.template.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 可缺 | 资源标签。 |
| `result.template.resource_tags[i].tag_key` | `str` | 必返 | 标签键。 |
| `result.template.resource_tags[i].tag_value` | `str` | 必返 | 标签值。 |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 普通模板可返回，Layer 始终为 `UNSET` | 模板的资源与网络配置。 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 镜像及构建配置。 |
| `result.template.created_time` | `str` | 可缺 | 创建时间。 |
| `result.template.status` | `PublicTemplateStatusInfo` | 可缺 | 构建状态和失败原因。 |
| `result.template.template_type` | `str` | 必返 | 模板类型，`default` 表示普通模板，`layer` 表示 Layer。 |
| `result.template.qos` | `str` | 始终为 `UNSET` | 模板的套餐。 |
| `result.template.management` | `TemplateManagementInfo` | 多规格模板返回 | 当前各档是否齐全。 |
| `result.template.management.state` | `str` | 有 management 时必返 | `active` 表示各档齐全，`incomplete` 表示有档缺失。每档是否构建完成见 `profiles[i].status.state`。旧配置另可返回 `creating`、`updating`、`deleting` 或 `cancelling`。 |
| `result.template.management.operation_id` | `str` | 仅旧配置可返回 | 显式配置 `template_profile_store` 后可用于查询原操作。 |
| `result.template.profiles` | `list[TemplateProfileInfo]` | 多规格模板返回 | 第一项为创建时的默认档。 |
| `result.template.profiles[i].cpu` | `int` | 必返 | vCPU 核数。 |
| `result.template.profiles[i].memory_size` | `int` | 必返 | 内存容量，单位 MB。 |
| `result.template.profiles[i].template_id` | `str` | 可缺 | 该档的真实模板 ID。尚未取得 ID 时为 `UNSET`。 |
| `result.template.profiles[i].status` | `PublicTemplateStatusInfo` | 可缺 | 这一档的构建状态。未建、已删、详情不可见或服务未给状态时为 `UNSET`。 |
| `result.template.profiles[i].status.state` | `str` | 有 status 时必返 | `building`、`ready`、`error`、`updating` 或 `updateFailed`。 |
| `result.template.profiles[i].status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 构建出错的步骤和说明。 |
| `result.template.profiles[i].status.reason.step` | `str` | 可缺 | 步骤。 |
| `result.template.profiles[i].status.reason.message` | `str` | 可缺 | 原因。 |
| `result.template.profiles[i].status.finished_at` | `str` | 可缺 | 构建结束时间。 |
| `result.template.profiles[i].operation_state` | `str` | 必返 | 当前详情返回 `done`（已找到该档）或 `missing`（当前不可见）。旧配置另可返回 `pending`、`in_flight`、`failed`、`unknown`。 |
| `result.template.profiles[i].error` | `TemplateProfileErrorInfo` | 可缺 | 该档写入失败时可读到的错误。 |
| `result.template.profiles[i].error.code` | `str` | 可缺 | 服务错误码。 |
| `result.template.profiles[i].error.request_id` | `str` | 可缺 | 发生错误的请求 ID。 |
| `result.template.runtime_config.cpu` | `int` 或 `float` | 可缺 | 模板配置的 vCPU 核数。 |
| `result.template.runtime_config.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `result.template.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `result.template.runtime_config.allow_internet_access` | `bool` | 可缺 | 默认是否允许实例访问互联网。 |
| `result.template.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 实例的出站 VPC 配置。 |
| `result.template.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许的入站来源 VPC ID。 |
| `result.template.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志投递位置。 |
| `result.template.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | 出站 VPC ID。 |
| `result.template.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.template.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |
| `result.template.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 用于配置出站网络的 RAM 角色。 |
| `result.template.runtime_config.log_config.project` | `str` | 可缺 | 日志服务 Project 名称。 |
| `result.template.runtime_config.log_config.logstore` | `str` | 可缺 | 日志服务 Logstore 名称。 |
| `result.template.build_config.image` | `str` | 可缺 | 源镜像地址。 |
| `result.template.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建时使用的网络。 |
| `result.template.build_config.os_type` | `str` | 可缺 | 操作系统和架构。 |
| `result.template.build_config.start_command` | `str` | 可缺 | 启动命令。 |
| `result.template.build_config.ready_command` | `str` | 可缺 | 就绪检查命令。 |
| `result.template.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按执行顺序排列的构建步骤。 |
| `result.template.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端。 |
| `result.template.build_config.network_config.vpc_id` | `str` | 可缺 | 构建网络的 VPC ID。 |
| `result.template.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID。 |
| `result.template.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.template.build_config.steps[i].type` | `str` | 可缺 | 构建指令类型，如 `RUN`、`ENV`、`USER`、`WORKDIR`。 |
| `result.template.build_config.steps[i].args` | `list[str]` | 可缺 | 按原顺序排列的指令参数。 |
| `result.template.status.state` | `str` | 必返 | `building` 构建中，`ready` 已就绪，`updating` 更新中，`updateFailed` 更新失败，`error` 构建失败。 |
| `result.template.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 失败原因。 |
| `result.template.status.finished_at` | `str` | 可缺 | 构建或更新的完成时间。 |
| `result.template.status.reason.message` | `str` | 可缺 | 错误说明。 |
| `result.template.status.reason.step` | `str` | 可缺 | 出错的步骤。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Template.get_info(template_id, team_id=team_id)
item = result.template
print(type(result).__name__, {"template_id": item.template_id, "state": item.status.state,
                              "memory_size": item.runtime_config.memory_size})
```

**实际输出**

```text
TemplateGetResult {'template_id': '<template-id>', 'state': 'ready', 'memory_size': 2048}
```

**查询多规格模板的实际输出**（杭州，显式配置了 `template_profile_store`，ID 和名称已替换）。这里传入 4 核档的 ID。

```python
t = client.Template.get_info(id_4c, team_id=team_id).template
print(t.template_id, t.name, t.management.state)
print([(p.cpu, p.memory_size, p.template_id, p.status.state, p.operation_state) for p in t.profiles])
```

```text
<default-id> <template-name> active
[(2, 4096, '<default-id>', 'ready', 'done'), (4, 8192, '<id-4c>', 'ready', 'done'), (8, 16384, '<id-8c>', 'ready', 'done')]
```

### `Template.update`

**入参**

`runtime_config` 和 `build_config` 至少填一项。

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 普通模板 ID。多规格模板可用任一仍可见的成员 ID 更新所有档。需要 `sandbox:GetTemplate`、`sandbox:ListTemplates`、`sandbox:UpdateTemplate` 权限 |
| `team_id` | `str` | 必填 | Team ID |
| `runtime_config` | `TemplateRuntimeUpdateConfig` | 非必填 | 只传要修改的字段，其余保留原值。配置和内部字段均不接受 `None`。传 `{"allowed_vpcs": []}` 可清空入站 VPC 列表 |
| `runtime_config["cpu"]` | `int` 或 `float` | 非必填 | 仅单规格模板可修改。新的 vCPU 核数，至少 1 核，只支持整核，例如 `4` 或 `4.0` |
| `runtime_config["memory_size"]` | `int` | 非必填 | 仅单规格模板可修改。新的内存容量（MB），例如 `8192`。SDK 接受 1 至 2,147,483,647，实际可用规格取决于地域和模板 |
| `build_config` | `TemplateBuildUpdateConfig` | 非必填 | 只传要修改的字段，整项和内部字段都不能传 `None` |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TemplateUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template` | `TemplateInfo` | 必返 | 模板信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。 |
| `result.template.name` | `str` | 多规格模板返回 | 创建时填写的公开名称。 |
| `result.template.team_id` | `str` | 始终为 `UNSET` | 模板所属的 Team ID。 |
| `result.template.team_name` | `str` | 始终为 `UNSET` | 模板所属的 Team 名称。 |
| `result.template.resource_group_id` | `str` | 始终为 `UNSET` | 资源组 ID。 |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 始终为 `UNSET` | 资源标签。 |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 始终为 `UNSET` | 模板的资源与网络配置。 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 始终为 `UNSET` | 镜像及构建配置。 |
| `result.template.created_time` | `str` | 始终为 `UNSET` | 创建时间。 |
| `result.template.status` | `PublicTemplateStatusInfo` | 始终为 `UNSET` | 构建状态和失败原因。 |
| `result.template.template_type` | `str` | 始终为 `UNSET` | 模板类型。 |
| `result.template.qos` | `str` | 始终为 `UNSET` | 模板的套餐。 |
| `result.template.profiles` | `list[TemplateProfileInfo]` | 为 `UNSET` | 各档的 ID 和状态可用 `Template.get_info` 读取。 |
| `result.template.management` | `TemplateManagementInfo` | 为 `UNSET` | 可用 `Template.get_info` 查询当前可见的各档。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Template.update(
    template_id, team_id=team_id, runtime_config={"memory_size": 3072},
)
print(type(result).__name__, {"template_id": result.template.template_id})
```

**实际输出**

```text
TemplateUpdateResult {'template_id': '<template-id>'}
```

### `Template.delete`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 要删除的模板 ID。多规格模板可用任一仍可见的成员 ID。删除当前可核实的各档，默认档最后删除。部分失败抛出 `TemplateOperationIncomplete`，逐档结果见 `exc.members`。需要 `sandbox:GetTemplate`、`sandbox:ListTemplates` 和 `sandbox:DeleteTemplate` 权限。仍被引用的 Layer 可能无法删除 |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`。服务返回空的 JSON 对象时，`dict(result)` 为 `{}`。仅在响应头中返回的请求 ID 可用 `result.request_id` 读取。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = client.Template.delete(template_id, team_id=team_id)
print(type(result).__name__, {"code": result.code, "message": result.message})
```

**实际输出**

```text
OperationSuccessResult {'code': '200', 'message': 'success'}
```

### `Template.resolve_id`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID，多规格模板可传任一成员的 ID |
| `team_id` | `str` | 必填 | 模板所属 Team |
| `cpu` | `int` 或 `float` | 非必填 | 正整数或表示整核的浮点数 |
| `memory_size` | `int` | 非必填 | 内存 MB，1 至 2,147,483,647。传一项须唯一匹配，传两项须匹配同一档 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`str`，所选规格的真实模板 ID。省略两项时返回默认档 ID。可将所选 ID 传给 `WarmPool.get_info`。

```python
physical_id = client.Template.resolve_id(template_id, team_id=team_id, cpu=4, memory_size=8192)
```

**异步调用和实际返回**（杭州，显式配置了 `template_profile_store`，ID 已替换）

```python
default_id = await client.AsyncTemplate.resolve_id(id_4c, team_id=team_id)
physical_id = await client.AsyncTemplate.resolve_id(default_id, team_id=team_id, cpu=4, memory_size=8192)
```

```text
default_id  = '<default-id>'
physical_id = '<id-4c>'
```

### `Template.get_operation`

此方法只适用于显式配置过 `template_profile_store` 的模板操作。默认创建的模板没有操作 ID，可用 `Template.get_info` 查看仍可见的各档。

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `operation_id` | `str` | 非必填 | 模板操作 ID。与 `client_token` 二选一 |
| `team_id` | `str` | 必填 | 模板所属 Team |
| `client_token` | `str` | 非必填 | 原多规格创建的 token |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `TemplateOperation`，异步返回 `AsyncTemplateOperation`。

| 字段 | Python 类型 | 含义 |
| --- | --- | --- |
| `op.operation_id` | `str` | 本次操作 ID |
| `op.client_token` | `str` | 原创建 token |
| `op.state` | `str` | 创建中 `creating`、可用 `active`、更新中 `updating`、删除中 `deleting`、已删 `deleted`、取消中 `cancelling` 或已取消 `cancelled` |
| `op.members` | `tuple[TemplateProfileInfo, ...]` | 各档的 CPU、内存、原始 ID、操作状态和服务错误。构建状态从 `Template.get_info` 读取 |

```python
op = client.Template.get_operation(team_id=team_id, client_token=token)
print([(m.cpu, m.memory_size, m.template_id, m.operation_state) for m in op.members])
```

**实际返回字段**（杭州，ID 和 token 已替换）

```text
op.state = 'active'
op.client_token = '<token>'
[(1, 2048, '<default-id>', 'done'),
 (2, 4096, '<id-2c>', 'done'),
 (4, 8192, '<id-4c>', 'done'),
 (8, 16384, '<id-8c>', 'done')]
```

### 继续或取消模板操作

以下方法仅适用于以原 `template_profile_store` 取得的操作对象。

| 方法 | 入参 | 出参 |
| --- | --- | --- |
| `op.resume()` | 无 | 继续原操作，只补尚未提交或明确被拒的项。返回 `TemplateCreateResult`、`TemplateUpdateResult` 或 `OperationSuccessResult`。没有实际删除项的取消操作返回 `None` |
| `op.cancel()` | 无 | 取消尚未建齐的创建。删除已确认创建的模板后返回 `OperationSuccessResult`。没有实际创建任何档时返回 `None` |

异步操作用 `await op.resume()` 和 `await op.cancel()`。有写入结果尚未确定时，继续或取消会报错。[多规格模板与故障处理](template-profiles.md)

**实际返回字段**（杭州）。删除四档的操作曾在一档已删、三档未删时中断，完成后通过原操作读取到以下回执。另一项在建立一档后中断的创建，取消后也返回删除回执。

```python
resumed = delete_op.resume()
cancelled = create_op.cancel()
for result in (resumed, cancelled):
    print(type(result).__name__, {"code": result.code, "message": result.message})
```

```text
OperationSuccessResult {'code': '200', 'message': 'success'}
OperationSuccessResult {'code': '200', 'message': 'success'}
```

## Team

### `Team.create`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | 名称 |
| `description` | `str` | 非必填 | 说明 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TeamCreateResult`。

<a id="preview-control-team"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team` | `TeamInfo` | 必返 | 团队信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team.team_id` | `str` | 必返 | 团队 ID。 |
| `result.team.name` | `str` | 可缺 | 团队名称。 |
| `result.team.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `result.team.description` | `str` | 可缺 | 团队说明。 |
| `result.team.created_time` | `str` | 可缺 | 团队创建时间。 |
| `result.team.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `result.team.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `result.team.qos` | `str` | 可缺 | 团队套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `result.team.read_only` | `bool` | 可缺 | 团队是否只读。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Team.create(name=team_name, description="每日报表")
print({"team_id": result.team.team_id, "name": result.team.name, "status": result.team.status})
```

**实际输出**

```text
{'team_id': '<team-id>', 'name': '<team-name>', 'status': 'active'}
```

### `Team.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | 名称 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `max_results` | `int` | 非必填 | 1 至 100，默认 20 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[TeamInfo, TeamPage]`，异步返回 `AsyncCloudPaginator[TeamInfo, TeamPage]`。

<a id="preview-control-page-team"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `TeamPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `TeamPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[TeamInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.teams` | `list[TeamInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 必返 | 本次请求的每页条数。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.total` | `int` | 必返 | 匹配查询的团队总数。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `TeamInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.team_id` | `str` | 可缺 | 团队 ID。 |
| `item.name` | `str` | 可缺 | 团队名称。 |
| `item.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `item.description` | `str` | 可缺 | 团队说明。 |
| `item.created_time` | `str` | 可缺 | 团队创建时间。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `item.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `item.qos` | `str` | 可缺 | 团队套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `item.read_only` | `bool` | 可缺 | 团队是否只读。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
pages = client.Team.list(name=team_name, max_results=10)
items = pages.next_items()
print([{"name": item.name, "status": item.status} for item in items])
```

**实际输出**

```text
[{'name': '<team-name>', 'status': 'active'}]
```

### `Team.get_info`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TeamGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team` | `TeamInfo` | 必返 | 团队信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team.team_id` | `str` | 必返 | 团队 ID。 |
| `result.team.name` | `str` | 可缺 | 团队名称。 |
| `result.team.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `result.team.description` | `str` | 可缺 | 团队说明。 |
| `result.team.created_time` | `str` | 可缺 | 团队创建时间。 |
| `result.team.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `result.team.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `result.team.qos` | `str` | 可缺 | 团队套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `result.team.read_only` | `bool` | 可缺 | 团队是否只读。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Team.get_info(team_id=team_id)
print({"name": result.team.name, "description": result.team.description})
```

**实际输出**

```text
{'name': '<team-name>', 'description': '每日报表'}
```

### `Team.update`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `description` | `str` | 非必填 | 说明 |
| `name` | `str` | 非必填 | 新的团队名称，仅允许改名的团队可修改 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TeamUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team` | `TeamInfo` | 必返 | 团队信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team.team_id` | `str` | 必返 | 团队 ID。 |
| `result.team.name` | `str` | 可缺 | 团队名称。 |
| `result.team.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `result.team.description` | `str` | 可缺 | 团队说明。 |
| `result.team.created_time` | `str` | 可缺 | 团队创建时间。 |
| `result.team.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `result.team.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `result.team.qos` | `str` | 可缺 | 团队套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `result.team.read_only` | `bool` | 可缺 | 团队是否只读。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Team.update(team_id=team_id, description="每周报表")
print({"name": result.team.name, "description": result.team.description})
```

**实际输出**

```text
{'name': '<team-name>', 'description': '每周报表'}
```

### `Team.delete`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 要删除的 Team ID，请先清理 Team 下的资源 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = client.Team.delete(team_id=team_id)
print(type(result).__name__, {"code": result.code})
```

**实际输出**

```text
OperationSuccessResult {'code': '200'}
```

## ApiKey

### `ApiKey.create`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `name` | `str` | 非必填 | 名称 |
| `expire_time` | `str` | 非必填 | 过期时间，UTC RFC 3339 |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions]` | 非必填 | 与 `ip_blacklist` 最多填写一个非空列表 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions]` | 非必填 | 与 `ip_whitelist` 最多填写一个非空列表 |
| `allowed_vpcs` | `list[str] / None` | 非必填 | 允许使用此 Key 的来源 VPC ID。省略、`None` 或 `[]` 均表示不限来源 VPC |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`ApiKeyCreateResult`。

<a id="preview-control-apikey"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 本次签发的完整凭据。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 必返 | 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `result.api_key.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `result.api_key.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `result.api_key.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.ApiKey.create(team_id=team_id, name="guide-key")
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**实际输出**

```text
ApiKeyCreateResult {'name': 'guide-key', 'status': 'active'}
```

### `ApiKey.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `name` | `str` | 非必填 | 名称 |
| `status` | `str` | 非必填 | 状态 |
| `max_results` | `int` | 非必填 | 每页 1 至 100 个 Key，默认 20 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `user_id` | `str` | 非必填 | 用户 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[ApiKeyInfo, ApiKeyPage]`，异步返回 `AsyncCloudPaginator[ApiKeyInfo, ApiKeyPage]`。

<a id="preview-control-page-apikey"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `ApiKeyPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `ApiKeyPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[ApiKeyInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.api_keys` | `list[ApiKeyInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 必返 | 本次请求的每页条数。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `ApiKeyInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.api_key_id` | `str` | 可缺 | Key 资源 ID。 |
| `item.api_key_value` | `str` | 可缺 | 完整凭据。列表通常仅返回掩码。 |
| `item.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `item.name` | `str` | 可缺 | Key 名称。 |
| `item.user_id` | `str` | 可缺 | 用户 ID。 |
| `item.username` | `str` | 可缺 | 用户名。 |
| `item.created_time` | `str` | 可缺 | 创建时间。 |
| `item.expire_time` | `str` | 可缺 | 到期时间。 |
| `item.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `item.team_id` | `str` | 必返 | 所属 Team ID。 |
| `item.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `item.team_qos` | `str` | 可缺 | 所属团队的套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `item.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `item.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `item.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `item.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `item.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `item.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `item.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `item.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
pages = client.AsyncApiKey.list(team_id=team_id, max_results=10)
items = await pages.next_items()
print([{"name": r.name, "status": r.status} for r in items])
```

**实际输出**

```text
[{'name': 'guide-key', 'status': 'active'}]
```

### `ApiKey.get_info`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`ApiKeyGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 完整凭据，能否读取取决于服务。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 必返 | 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `result.api_key.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `result.api_key.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `result.api_key.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.ApiKey.get_info(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**实际输出**

```text
ApiKeyGetResult {'name': 'guide-key', 'status': 'active'}
```

### `ApiKey.update`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 必填 | Team ID |
| `name` | `str` | 非必填 | 名称 |
| `status` | `str` | 非必填 | `active` 或 `inactive` |
| `expire_time` | `str` | 非必填 | 过期时间，UTC RFC 3339 |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions] / None` | 非必填 | IP 白名单。白名单和黑名单只能有一组非空。传列表时，省略黑名单或传 `None` 会清空黑名单 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions] / None` | 非必填 | IP 黑名单。传列表时，省略白名单或传 `None` 会清空白名单。两项都未传列表时保留原名单 |
| `allowed_vpcs` | `list[str] / None` | 非必填 | 来源 VPC ID 列表。省略或 `None` 保留原设置，`[]` 移除 VPC 限制 |
| `empty_body` | `bool` | 非必填 | 只传 `True` 会同时清空 IP 和 VPC 限制 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`ApiKeyUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 完整凭据，能否读取取决于服务。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 必返 | 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `result.api_key.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `result.api_key.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `result.api_key.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.ApiKey.update(team_id=team_id, api_key_id=api_key_id, name="guide-rotated")
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**实际输出**

```text
ApiKeyUpdateResult {'name': 'guide-rotated', 'status': 'active'}
```

### `ApiKey.reset`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`ApiKeyResetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 本次签发的完整凭据。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 必返 | 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `result.api_key.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `result.api_key.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `result.api_key.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.ApiKey.reset(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**实际输出**

```text
ApiKeyResetResult {'name': 'guide-rotated', 'status': 'active'}
```

### `ApiKey.delete`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | 待删除的 Key ID，Key 必须已设为 `inactive` |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = client.ApiKey.delete(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"code": result.code})
```

**实际输出**

```text
OperationSuccessResult {'code': '200'}
```

## Quota

### `Quota.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `max_results` | `int` | 非必填 | 每页条数，默认 20 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[QuotaInfo, QuotaPage]`，异步返回 `AsyncCloudPaginator[QuotaInfo, QuotaPage]`。

<a id="preview-control-page-quota"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `QuotaPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `QuotaPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[QuotaInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.quotas` | `list[QuotaInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.max_results` | `int` | 可缺 | 每页条数。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `QuotaInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.tag_value` | `str` | 可缺 | 计量该配额的 Team ID。 |
| `item.cpu` | `float` | 可缺 | vCPU 配额，单位核。 |
| `item.memory_size` | `int` | 可缺 | 内存配额，单位 MB。 |
| `item.instance_count` | `int` | 可缺 | 实例数配额。 |
| `item.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟可分配的 vCPU 核数。 |
| `item.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数上限。 |
| `item.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数上限。 |
| `item.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数上限。 |
| `item.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数上限。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
pages = client.AsyncQuota.list(max_results=100)
items = []
while pages.has_next and not items:
    items = [row for row in await pages.next_items() if row.tag_value == team_id]
print([{"cpu": r.cpu, "memory_size": r.memory_size, "instance_count": r.instance_count} for r in items])
```

**实际输出**

```text
[{'cpu': 0, 'memory_size': 0, 'instance_count': 0}]
```

### `Quota.get_info`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`QuotaGetResult`。

<a id="preview-control-quota"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota` | `QuotaInfo` | 必返 | 团队配额信息。 |
| `result.usage` | `QuotaUsageInfo` | 必返 | 当前已占用的额度。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota.tag_value` | `str` | 可缺 | 计量该配额的 Team ID。 |
| `result.quota.cpu` | `float` | 可缺 | vCPU 配额，单位核。 |
| `result.quota.memory_size` | `int` | 可缺 | 内存配额，单位 MB。 |
| `result.quota.instance_count` | `int` | 可缺 | 实例数配额。 |
| `result.quota.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟可分配的 vCPU 核数。 |
| `result.quota.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数上限。 |
| `result.quota.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数上限。 |
| `result.quota.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数上限。 |
| `result.quota.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数上限。 |
| `result.usage.cpu` | `float` | 可缺 | 当前占用的 vCPU 核数，可有小数。 |
| `result.usage.memory_size` | `int` | 可缺 | 当前占用的内存，单位 MB。 |
| `result.usage.instance_count` | `int` | 可缺 | 已占用的实例名额数。 |
| `result.usage.scaling_cpu_per_minute` | `float` | 可缺 | 创建实例已消耗、尚未补回的 vCPU 核数，可有小数。 |
| `result.usage.create_snapshot_concurrency` | `int` | 可缺 | 已占用的创建快照并发数。 |
| `result.usage.pause_concurrency` | `int` | 可缺 | 已占用的暂停并发数。 |
| `result.usage.resume_concurrency` | `int` | 可缺 | 已占用的恢复并发数。 |
| `result.usage.create_sandbox_concurrency` | `int` | 可缺 | 已占用的从快照创建实例并发数。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Quota.get_info(team_id=team_id)
print(type(result).__name__, {"cpu": result.quota.cpu, "memory_size": result.quota.memory_size, "instance_count": result.quota.instance_count, "usage_present": result.usage is not UNSET})
```

**实际输出**

```text
QuotaGetResult {'cpu': 0, 'memory_size': 0, 'instance_count': 0, 'usage_present': True}
```

### `Quota.update`

**入参**

至少填写一项配额。

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `cpu` | `float` | 非必填 | vCPU 核数，整数。取消限额时与 `memory_size` 一起传 `-1` |
| `memory_size` | `int` | 非必填 | MB，正数必须为 1024 的整数倍。取消限额时与 `cpu` 一起传 `-1` |
| `instance_count` | `int` | 非必填 | 实例数量配额，取值须在 32 位整数范围内 |
| `scaling_cpu_per_minute` | `int / None` | 非必填 | 每分钟允许扩充的 vCPU 核数，最小值为 `-1` |
| `create_snapshot_concurrency` | `int` | 非必填 | 创建快照并发数 |
| `pause_concurrency` | `int` | 非必填 | 暂停并发数 |
| `resume_concurrency` | `int` | 非必填 | 恢复并发数 |
| `create_sandbox_concurrency` | `int` | 非必填 | 从快照创建实例的并发数 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`QuotaUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota` | `QuotaInfo` | 必返 | 团队配额信息。 |
| `result.usage` | `QuotaUsageInfo` | 可缺 | 当前已占用的额度。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota.tag_value` | `str` | 可缺 | 计量该配额的 Team ID。 |
| `result.quota.cpu` | `float` | 可缺 | vCPU 配额，单位核。 |
| `result.quota.memory_size` | `int` | 可缺 | 内存配额，单位 MB。 |
| `result.quota.instance_count` | `int` | 可缺 | 实例数配额。 |
| `result.quota.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟可分配的 vCPU 核数。 |
| `result.quota.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数上限。 |
| `result.quota.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数上限。 |
| `result.quota.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数上限。 |
| `result.quota.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数上限。 |
| `result.usage.cpu` | `float` | 可缺 | 当前占用的 vCPU 核数，可有小数。 |
| `result.usage.memory_size` | `int` | 可缺 | 当前占用的内存，单位 MB。 |
| `result.usage.instance_count` | `int` | 可缺 | 已占用的实例名额数。 |
| `result.usage.scaling_cpu_per_minute` | `float` | 可缺 | 创建实例已消耗、尚未补回的 vCPU 核数，可有小数。 |
| `result.usage.create_snapshot_concurrency` | `int` | 可缺 | 已占用的创建快照并发数。 |
| `result.usage.pause_concurrency` | `int` | 可缺 | 已占用的暂停并发数。 |
| `result.usage.resume_concurrency` | `int` | 可缺 | 已占用的恢复并发数。 |
| `result.usage.create_sandbox_concurrency` | `int` | 可缺 | 已占用的从快照创建实例并发数。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
# test_team_id 填专用测试团队的 ID。本例会将三项配额都设为 0。
result = client.Quota.update(team_id=test_team_id, cpu=0, memory_size=0, instance_count=0)
print(type(result).__name__, {"cpu": result.quota.cpu, "memory_size": result.quota.memory_size, "instance_count": result.quota.instance_count, "usage_present": result.usage is not UNSET})
```

**实际输出**

```text
QuotaUpdateResult {'cpu': 0, 'memory_size': 0, 'instance_count': 0, 'usage_present': False}
```

### `Quota.delete`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = client.Quota.delete(team_id=team_id)
print(type(result).__name__, {"code": result.code})
```

**实际输出**

```text
OperationSuccessResult {'code': '200'}
```

## Volume

下面的 OSS 卷示例中，`bucket_name` 是杭州已有的 OSS Bucket 名称，`volume_name` 是卷名。

### `Volume.create`

**入参**

四种存储配置必须选一项，分别为 `oss_volume_config`、`agentic_bucket_volume_config`、`juice_fs_volume_config`、`agentic_fs_volume_config`。

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `team_id` | `str` | 必填 | Team ID |
| `oss_volume_config` | `OSSVolumeConfig` | 非必填 | OSS 卷配置。各存储类型只选一种 |
| `role` | `str` | 非必填 | 挂载卷使用的角色 |
| `vpc_config` | `CreateVolumeVpcConfig` | 非必填 | 挂载卷使用的网络 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 非必填 | Agentic Bucket 卷配置 |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 非必填 | JuiceFS 卷配置 |
| `agentic_fs_volume_config` | `CreateVolumeAgenticFsVolumeConfig` | 非必填 | Agentic FS 卷配置 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`VolumeCreateResult`。

<a id="preview-control-volume"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID。 |
| `result.volume.name` | `str` | 可缺 | 卷名称。 |
| `result.volume.team_id` | `str` | 可缺 | 卷所属的 Team ID。 |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型。 |
| `result.volume.status` | `str` | 可缺 | 卷状态。 |
| `result.volume.status_reason` | `str` | 可缺 | 卷处于当前状态的原因。 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间。 |
| `result.volume.updated_at` | `str` | 可缺 | 最近一次更新时间。 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 存储配置。 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 文件系统配置。 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 配置。 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 存储配置。 |
| `result.volume.role` | `str` | 可缺 | 挂载使用的 RAM 角色 ARN。 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | 挂载卷时连接存储服务的 VPC 配置。 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.oss_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件系统挂载地址。 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 文件访问使用的 POSIX 用户 ID。 |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 文件访问使用的 POSIX 组 ID。 |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 关联的 Agentic Space ID。 |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID。 |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID。 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 可缺 | 关联的 Agentic Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.juice_fs_volume_config.name` | `str` | 可缺 | JuiceFS 中的卷名。 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 可缺 | JuiceFS 服务地址。 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 卷对应的远端目录。 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | JuiceFS 挂载程序的附加参数。 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID。 |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
oss_config = {"bucket_name": bucket_name, "bucket_path": "/input/",
              "read_only": True, "endpoint": "oss-cn-hangzhou.aliyuncs.com"}
result = await client.AsyncVolume.create(name=volume_name, team_id=team_id, oss_volume_config=oss_config)
print({'type': type(result).__name__,
       'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

**实际输出**

```text
{'type': 'VolumeCreateResult', 'bucket_path': '/input/', 'read_only': True}
```

### `Volume.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `name` | `str` | 非必填 | 名称 |
| `status` | `'CREATING' / 'AVAILABLE' / 'ERROR' / 'DELETING'` | 非必填 | 状态 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `user_id` | `str` | 非必填 | 用户 ID |
| `max_results` | `int` | 非必填 | 1 至 100，默认 20 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `storage_class` | `'OSS' / 'AGENTIC_BUCKET' / 'AGENTIC_FS' / 'JUICE_FS'` | 非必填 | 存储类型 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[VolumeInfo, VolumePage]`，异步返回 `AsyncCloudPaginator[VolumeInfo, VolumePage]`。

<a id="preview-control-page-volume"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `VolumePage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `VolumePage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[VolumeInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.volumes` | `list[VolumeInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 可缺 | 每页条数。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `VolumeInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.volume_id` | `str` | 可缺 | 存储卷 ID。 |
| `item.name` | `str` | 可缺 | 卷名称。 |
| `item.team_id` | `str` | 必返 | 卷所属的 Team ID。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.storage_class` | `str` | 可缺 | 存储类型。 |
| `item.status` | `str` | 可缺 | 卷状态。 |
| `item.status_reason` | `str` | 可缺 | 卷处于当前状态的原因。 |
| `item.created_at` | `str` | 可缺 | 创建时间。 |
| `item.updated_at` | `str` | 可缺 | 最近一次更新时间。 |
| `item.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 存储配置。 |
| `item.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 文件系统配置。 |
| `item.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 配置。 |
| `item.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 存储配置。 |
| `item.role` | `str` | 可缺 | 挂载使用的 RAM 角色 ARN。 |
| `item.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | 挂载卷时连接存储服务的 VPC 配置。 |
| `item.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称。 |
| `item.oss_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `item.oss_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `item.oss_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `item.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件系统挂载地址。 |
| `item.agentic_fs_volume_config.user_id` | `int` | 可缺 | 文件访问使用的 POSIX 用户 ID。 |
| `item.agentic_fs_volume_config.group_id` | `int` | 可缺 | 文件访问使用的 POSIX 组 ID。 |
| `item.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 关联的 Agentic Space ID。 |
| `item.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID。 |
| `item.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID。 |
| `item.agentic_bucket_volume_config.agentic_bucket` | `str` | 可缺 | 关联的 Agentic Bucket 名称。 |
| `item.agentic_bucket_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `item.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `item.agentic_bucket_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `item.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `item.juice_fs_volume_config.name` | `str` | 可缺 | JuiceFS 中的卷名。 |
| `item.juice_fs_volume_config.base_url` | `str` | 可缺 | JuiceFS 服务地址。 |
| `item.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 卷对应的远端目录。 |
| `item.juice_fs_volume_config.args` | `list[str]` | 可缺 | JuiceFS 挂载程序的附加参数。 |
| `item.vpc_config.vpc_id` | `str` | 可缺 | VPC ID。 |
| `item.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
items = client.Volume.list(team_id=team_id, name=volume_name, max_results=10).next_items()
print([{"name": item.name, "storage_class": item.storage_class} for item in items])
```

**实际输出**

```text
[{'name': '<volume-name>', 'storage_class': 'OSS'}]
```

### `Volume.get_info`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`VolumeGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID。 |
| `result.volume.name` | `str` | 可缺 | 卷名称。 |
| `result.volume.team_id` | `str` | 可缺 | 卷所属的 Team ID。 |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型。 |
| `result.volume.status` | `str` | 可缺 | 卷状态。 |
| `result.volume.status_reason` | `str` | 可缺 | 卷处于当前状态的原因。 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间。 |
| `result.volume.updated_at` | `str` | 可缺 | 最近一次更新时间。 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 存储配置。 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 文件系统配置。 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 配置。 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 存储配置。 |
| `result.volume.role` | `str` | 可缺 | 挂载使用的 RAM 角色 ARN。 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | 挂载卷时连接存储服务的 VPC 配置。 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.oss_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件系统挂载地址。 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 文件访问使用的 POSIX 用户 ID。 |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 文件访问使用的 POSIX 组 ID。 |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 关联的 Agentic Space ID。 |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID。 |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID。 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 可缺 | 关联的 Agentic Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.juice_fs_volume_config.name` | `str` | 可缺 | JuiceFS 中的卷名。 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 可缺 | JuiceFS 服务地址。 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 卷对应的远端目录。 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | JuiceFS 挂载程序的附加参数。 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID。 |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = await client.AsyncVolume.get_info(team_id=team_id, volume_id=volume_id)
print({'type': type(result).__name__,
       'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

**实际输出**

```text
{'type': 'VolumeGetResult', 'bucket_path': '/input/', 'read_only': True}
```

### `Volume.update`

**入参**

至少填写一项修改。四种存储配置最多选一项。修改挂载设置时，`role` 和 `vpc_config` 必须同时提供。

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | Team ID |
| `oss_volume_config` | `OSSVolumeConfig` | 非必填 | OSS 卷配置 |
| `role` | `str` | 非必填 | 挂载卷使用的角色 |
| `vpc_config` | `UpdateVolumeVpcConfig` | 非必填 | 挂载卷使用的网络 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 非必填 | Agentic Bucket 卷配置 |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 非必填 | JuiceFS 卷配置 |
| `agentic_fs_volume_config` | `UpdateVolumeAgenticFsVolumeConfig` | 非必填 | Agentic FS 卷配置 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`VolumeUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID。 |
| `result.volume.name` | `str` | 可缺 | 卷名称。 |
| `result.volume.team_id` | `str` | 可缺 | 卷所属的 Team ID。 |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型。 |
| `result.volume.status` | `str` | 可缺 | 卷状态。 |
| `result.volume.status_reason` | `str` | 可缺 | 卷处于当前状态的原因。 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间。 |
| `result.volume.updated_at` | `str` | 可缺 | 最近一次更新时间。 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 存储配置。 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 文件系统配置。 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 配置。 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 存储配置。 |
| `result.volume.role` | `str` | 可缺 | 挂载使用的 RAM 角色 ARN。 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | 挂载卷时连接存储服务的 VPC 配置。 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.oss_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件系统挂载地址。 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 文件访问使用的 POSIX 用户 ID。 |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 文件访问使用的 POSIX 组 ID。 |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 关联的 Agentic Space ID。 |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID。 |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID。 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 可缺 | 关联的 Agentic Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.juice_fs_volume_config.name` | `str` | 可缺 | JuiceFS 中的卷名。 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 可缺 | JuiceFS 服务地址。 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 卷对应的远端目录。 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | JuiceFS 挂载程序的附加参数。 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID。 |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
oss_config = {"bucket_name": bucket_name, "bucket_path": "/output/",
              "read_only": True, "endpoint": "oss-cn-hangzhou.aliyuncs.com"}
result = await client.AsyncVolume.update(team_id=team_id, volume_id=volume_id, oss_volume_config=oss_config)
print({'type': type(result).__name__,
       'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

**实际输出**

```text
{'type': 'VolumeUpdateResult', 'bucket_path': '/output/', 'read_only': True}
```

### `Volume.delete`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = client.Volume.delete(volume_id, team_id=team_id)
print({"code": result.code, "message": result.message})
```

**实际输出**

```text
{'code': '200', 'message': 'success'}
```

## Snapshot

### `Snapshot.create`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 支持快照的 MicroSandbox 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `name` | `str` | 非必填 | 名称 |
| `resource_tags` | `list[CreateSnapshotResourceTagsItem]` | 非必填 | 资源标签 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`SnapshotCreateResult`。

<a id="preview-control-snapshot"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot` | `SnapshotInfo` | 必返 | 快照信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `result.snapshot.name` | `str` | 可缺 | 快照名称。 |
| `result.snapshot.tag` | `str` | 可缺 | 快照的版本标签。 |
| `result.snapshot.team_id` | `str` | 可缺 | 所属 Team ID。 |
| `result.snapshot.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.snapshot.user_id` | `str` | 可缺 | 快照所属用户 ID。 |
| `result.snapshot.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.snapshot.status` | `str` | 可缺 | 快照状态，例如 `Available`。 |
| `result.snapshot.cpu_count` | `float` | 可缺 | 创建快照时的 vCPU 核数。 |
| `result.snapshot.memory_mb` | `int` | 可缺 | 创建快照时的内存规格，单位 MB。 |
| `result.snapshot.source_sandbox_id` | `str` | 可缺 | 源实例 ID。 |
| `result.snapshot.created_time` | `str` | 可缺 | 快照创建时间。 |
| `result.snapshot.expired_time` | `str` | 可缺 | 快照到期时间。 |
| `result.snapshot.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 云资源标签，与快照版本标签 `tag` 分开。 |
| `result.snapshot.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `result.snapshot.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Snapshot.create(
    team_id=team_id, sandbox_id=sandbox_id, name=snapshot_name, request_timeout=90,
)
print(type(result).__name__, {"snapshot_id": result.snapshot.snapshot_id, "status": result.snapshot.status})
```

**实际输出**

```text
SnapshotCreateResult {'snapshot_id': '<snapshot-id>', 'status': 'Available'}
```

### `Snapshot.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `sandbox_id` | `str` | 非必填 | 实例 ID |
| `name` | `str` | 非必填 | 名称 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `max_results` | `int` | 非必填 | 每页条数，默认 20，最多 100 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `resource_tags` | `list[ListSnapshotsResourceTagsItem]` | 非必填 | 标签筛选，例如 `[{"tag_key": "stage", "tag_value": "dev"}]`。每项的 `tag_key`、`tag_value` 均非必填 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[SnapshotInfo, SnapshotPage]`，异步返回 `AsyncCloudPaginator[SnapshotInfo, SnapshotPage]`。

<a id="preview-control-page-snapshot"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `SnapshotPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `SnapshotPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[SnapshotInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.snapshots` | `list[SnapshotInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.max_results` | `int` | 可缺 | 每页条数。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `SnapshotInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `item.name` | `str` | 可缺 | 快照名称。 |
| `item.tag` | `str` | 可缺 | 快照的版本标签。 |
| `item.team_id` | `str` | 必返 | 所属 Team ID。 |
| `item.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `item.user_id` | `str` | 可缺 | 快照所属用户 ID。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.status` | `str` | 可缺 | 快照状态，例如 `Available`。 |
| `item.cpu_count` | `float` | 可缺 | 创建快照时的 vCPU 核数。 |
| `item.memory_mb` | `int` | 可缺 | 创建快照时的内存规格，单位 MB。 |
| `item.source_sandbox_id` | `str` | 可缺 | 源实例 ID。 |
| `item.created_time` | `str` | 可缺 | 快照创建时间。 |
| `item.expired_time` | `str` | 可缺 | 快照到期时间。 |
| `item.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 云资源标签，与快照版本标签 `tag` 分开。 |
| `item.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
pages = client.Snapshot.list(team_id=team_id, sandbox_id=sandbox_id, max_results=50)
items = pages.next_items()
for item in items:
    if item.snapshot_id == snapshot_id:
        print({"type": type(item).__name__, "status": item.status,
               "same_source": item.source_sandbox_id == sandbox_id, "same_name": item.name == snapshot_name})
```

**实际输出**

```text
{'type': 'SnapshotInfo', 'status': 'Available', 'same_source': True, 'same_name': True}
```

### `Snapshot.get_info`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | 快照 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`SnapshotGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot` | `SnapshotInfo` | 必返 | 快照信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `result.snapshot.name` | `str` | 可缺 | 快照名称。 |
| `result.snapshot.tag` | `str` | 可缺 | 快照的版本标签。 |
| `result.snapshot.team_id` | `str` | 可缺 | 所属 Team ID。 |
| `result.snapshot.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.snapshot.user_id` | `str` | 可缺 | 快照所属用户 ID。 |
| `result.snapshot.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.snapshot.status` | `str` | 可缺 | 快照状态，例如 `Available`。 |
| `result.snapshot.cpu_count` | `float` | 可缺 | 创建快照时的 vCPU 核数。 |
| `result.snapshot.memory_mb` | `int` | 可缺 | 创建快照时的内存规格，单位 MB。 |
| `result.snapshot.source_sandbox_id` | `str` | 可缺 | 源实例 ID。 |
| `result.snapshot.created_time` | `str` | 可缺 | 快照创建时间。 |
| `result.snapshot.expired_time` | `str` | 可缺 | 快照到期时间。 |
| `result.snapshot.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 云资源标签，与快照版本标签 `tag` 分开。 |
| `result.snapshot.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `result.snapshot.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = await client.AsyncSnapshot.get_info(snapshot_id, team_id=team_id)
print({"response_type": type(result).__name__,
       "snapshot_id": result.snapshot.snapshot_id, "status": result.snapshot.status})
```

**实际输出**

```text
{'response_type': 'SnapshotGetResult', 'snapshot_id': '<snapshot-id>', 'status': 'Available'}
```

### `Snapshot.delete`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | 快照 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = await client.AsyncSnapshot.delete(snapshot_id=snapshot_id, team_id=team_id)
print(type(result).__name__, {"code": result.code})
```

**实际输出**

```text
OperationSuccessResult {'code': '200'}
```

## TemplateCache

缓存按真实模板 ID 区分规格。先用 `Template.resolve_id` 取指定档的 ID，再查询或修改其资源。

### `TemplateCache.create`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `template_id` | `str` | 必填 | 支持模板缓存的模板 ID，本例使用一代模板 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TemplateCacheCreateResult`。

<a id="preview-control-templatecache"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template_cache` | `TemplateCacheInfo` | 必返 | 模板缓存信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template_cache.team_id` | `str` | 必返 | 所属 Team ID。 |
| `result.template_cache.template_id` | `str` | 必返 | 关联的模板 ID。 |
| `result.template_cache.status` | `str` | 可缺 | 缓存状态。 |
| `result.template_cache.status_reason` | `str` | 可缺 | 当前状态的原因。 |
| `result.template_cache.progress` | `int` | 可缺 | 预热进度，以百分比表示。 |
| `result.template_cache.created_time` | `str` | 可缺 | 缓存创建时间。 |
| `result.template_cache.image_digest` | `str` | 可缺 | 缓存所用镜像的摘要。 |
| `result.template_cache.image_size_mb` | `int` | 可缺 | 缓存的镜像大小，单位 MB。 |
| `result.template_cache.ready_time` | `str` | 可缺 | 缓存就绪时间。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.TemplateCache.create(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__,
       'status': result.template_cache.status, 'progress': result.template_cache.progress})
```

**实际输出**

```text
{'type': 'TemplateCacheCreateResult', 'status': 'creating', 'progress': 0}
```

### `TemplateCache.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `template_id` | `str` | 非必填 | 模板 ID |
| `status` | `str` | 非必填 | 状态 |
| `max_results` | `int` | 非必填 | 每页条数，默认 20，最多 100 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[TemplateCacheInfo, TemplateCachePage]`，异步返回 `AsyncCloudPaginator[TemplateCacheInfo, TemplateCachePage]`。

<a id="preview-control-page-templatecache"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `TemplateCachePage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `TemplateCachePage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[TemplateCacheInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.template_caches` | `list[TemplateCacheInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.max_results` | `int` | 可缺 | 每页条数。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `TemplateCacheInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.team_id` | `str` | 必返 | 所属 Team ID。 |
| `item.template_id` | `str` | 可缺 | 关联的模板 ID。 |
| `item.status` | `str` | 可缺 | 缓存状态。 |
| `item.status_reason` | `str` | 可缺 | 当前状态的原因。 |
| `item.progress` | `int` | 可缺 | 预热进度，以百分比表示。 |
| `item.created_time` | `str` | 可缺 | 缓存创建时间。 |
| `item.image_digest` | `str` | 可缺 | 缓存所用镜像的摘要。 |
| `item.image_size_mb` | `int` | 可缺 | 缓存的镜像大小，单位 MB。 |
| `item.ready_time` | `str` | 可缺 | 缓存就绪时间。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
pages = client.TemplateCache.list(team_id=team_id, template_id=template_id, status="ready")
rows = []
while pages.has_next:
    rows.extend(pages.next_items())
print({'type': type(rows).__name__,
       'items': [{'type': type(item).__name__, 'status': item.status, 'progress': item.progress} for item in rows]})
```

**实际输出**

```text
{'type': 'list', 'items': [{'type': 'TemplateCacheInfo', 'status': 'ready', 'progress': 100}]}
```

### `TemplateCache.get_info`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TemplateCacheGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template_cache` | `TemplateCacheInfo` | 必返 | 模板缓存信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template_cache.team_id` | `str` | 必返 | 所属 Team ID。 |
| `result.template_cache.template_id` | `str` | 必返 | 关联的模板 ID。 |
| `result.template_cache.status` | `str` | 可缺 | 缓存状态。 |
| `result.template_cache.status_reason` | `str` | 可缺 | 当前状态的原因。 |
| `result.template_cache.progress` | `int` | 可缺 | 预热进度，以百分比表示。 |
| `result.template_cache.created_time` | `str` | 可缺 | 缓存创建时间。 |
| `result.template_cache.image_digest` | `str` | 可缺 | 缓存所用镜像的摘要。 |
| `result.template_cache.image_size_mb` | `int` | 可缺 | 缓存的镜像大小，单位 MB。 |
| `result.template_cache.ready_time` | `str` | 可缺 | 缓存就绪时间。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.TemplateCache.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__,
       'status': result.template_cache.status, 'progress': result.template_cache.progress})
```

**实际输出**

```text
{'type': 'TemplateCacheGetResult', 'status': 'creating', 'progress': 0}
```

**同一缓存就绪后的实际输出**

```text
{'type': 'TemplateCacheGetResult', 'status': 'ready', 'progress': 100}
```

### `TemplateCache.delete`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = client.TemplateCache.delete(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

**实际输出**

```text
{'type': 'OperationSuccessResult', 'http': 200}
```

## WarmPool

预热池按真实模板 ID 区分规格。先用 `Template.resolve_id` 取指定档的 ID，再查询或修改其资源。

### `WarmPool.create`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 已开通预热池的模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | `min_ready_sandboxes` 指定要预热的实例数 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`WarmPoolCreateResult`。

<a id="preview-control-warmpool"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.warm_pool` | `WarmPoolInfo` | 必返 | 预热池信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.warm_pool.team_id` | `str` | 必返 | 所属 Team ID。 |
| `result.warm_pool.template_id` | `str` | 必返 | 关联的模板 ID。 |
| `result.warm_pool.capacity_policy` | `WarmPoolCapacityPolicyInfo` | 可缺 | 预热池的容量策略。 |
| `result.warm_pool.deleting` | `bool` | 可缺 | 是否正在删除预热池。 |
| `result.warm_pool.source_unavailable` | `bool` | 可缺 | 关联模板的来源是否不可用。 |
| `result.warm_pool.target_capacity` | `int` | 可缺 | 当前目标容量，单位为实例数。 |
| `result.warm_pool.ready` | `int` 或 `None` | 可缺 | 已就绪的实例数。 |
| `result.warm_pool.preparing` | `int` 或 `None` | 可缺 | 正在准备的实例数。 |
| `result.warm_pool.releasing` | `int` 或 `None` | 可缺 | 正在释放的实例数。 |
| `result.warm_pool.capacity_observed_time` | `str` 或 `None` | 可缺 | 最近一次获取上述容量数据的时间。 |
| `result.warm_pool.current_error` | `str` 或 `None` | 可缺 | 最近的后台错误说明。没有记录到错误时可为 `None`。 |
| `result.warm_pool.capacity_policy.min_ready_sandboxes` | `int` | 可缺 | 要求保留的最少就绪实例数。 |
| `result.warm_pool.capacity_policy.scheduled_policies` | `list[WarmPoolScheduledPolicyInfo]` | 可缺 | 定时调整目标容量的规则列表。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].name` | `str` | 可缺 | 规则名称。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].schedule_expression` | `str` | 可缺 | 生效时间的 Cron 表达式。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].start_time` | `str` | 可缺 | 规则开始时间。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].end_time` | `str` | 可缺 | 规则结束时间。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].time_zone` | `str` | 可缺 | 规则执行时使用的时区。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].target` | `int` | 可缺 | 触发后所需的就绪实例数。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = await client.AsyncWarmPool.create(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 0})
print({'type': type(result).__name__,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

**实际输出**

```text
{'type': 'WarmPoolCreateResult', 'min_ready_sandboxes': 0, 'ready': UNSET}
```

**同步创建预热池**

```python
result = client.WarmPool.create(
    team_id=team_id, template_id=template_id,
    capacity_policy={"min_ready_sandboxes": 0},
)
print((result.code, result.message, bool(result.request_id)))
```

**实际输出**

```text
('200', 'success', True)
```

### `WarmPool.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `max_results` | `int` | 非必填 | 每页条数，默认 20 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`，异步返回 `AsyncCloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`。

<a id="preview-control-page-warmpool"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `WarmPoolPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `WarmPoolPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[WarmPoolConfigInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.warm_pools` | `list[WarmPoolConfigInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 可缺 | 每页条数。 |
| `page.next_token` | `str` 或 `None` | 可缺 | 下一页的游标。最后一页可为 `None` 或 `UNSET`。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `WarmPoolConfigInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.team_id` | `str` | 必返 | 所属 Team ID。 |
| `item.template_id` | `str` | 可缺 | 关联的模板 ID。 |
| `item.capacity_policy` | `WarmPoolCapacityPolicyInfo` | 可缺 | 本池的容量策略。 |
| `item.deleting` | `bool` | 可缺 | 是否正在删除预热池。 |
| `item.capacity_policy.min_ready_sandboxes` | `int` | 可缺 | 要求保留的最少就绪实例数。 |
| `item.capacity_policy.scheduled_policies` | `list[WarmPoolScheduledPolicyInfo]` | 可缺 | 定时调整目标容量的规则列表。 |
| `item.capacity_policy.scheduled_policies[i].name` | `str` | 可缺 | 规则名称。 |
| `item.capacity_policy.scheduled_policies[i].schedule_expression` | `str` | 可缺 | 生效时间的 Cron 表达式。 |
| `item.capacity_policy.scheduled_policies[i].start_time` | `str` | 可缺 | 规则开始时间。 |
| `item.capacity_policy.scheduled_policies[i].end_time` | `str` | 可缺 | 规则结束时间。 |
| `item.capacity_policy.scheduled_policies[i].time_zone` | `str` | 可缺 | 规则执行时使用的时区。 |
| `item.capacity_policy.scheduled_policies[i].target` | `int` | 可缺 | 触发后所需的就绪实例数。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

**调用**

```python
pages = client.AsyncWarmPool.list(team_id=team_id)
items = []
while pages.has_next and not items:
    items.extend(row for row in await pages.next_items()
                 if row.team_id == team_id and row.template_id == template_id)
print(type(pages).__name__, type(pages.last_result).__name__,
      [{'type': type(row).__name__, 'min_ready_sandboxes': row.capacity_policy.min_ready_sandboxes,
        'deleting': row.deleting} for row in items])
```

**实际输出**

```text
AsyncCloudPaginator WarmPoolPage [{'type': 'WarmPoolConfigInfo', 'min_ready_sandboxes': 0, 'deleting': False}]
```

**读取整页的请求结果**

```python
pages = client.WarmPool.list(team_id=team_id, max_results=1)
items = pages.next_items()
page = pages.last_result
print((page.code, page.message, bool(page.request_id)))
```

**实际输出**

```text
('200', 'success', True)
```

### `WarmPool.get_info`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`WarmPoolGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.warm_pool` | `WarmPoolInfo` | 必返 | 预热池信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.warm_pool.team_id` | `str` | 必返 | 所属 Team ID。 |
| `result.warm_pool.template_id` | `str` | 必返 | 关联的模板 ID。 |
| `result.warm_pool.capacity_policy` | `WarmPoolCapacityPolicyInfo` | 可缺 | 预热池的容量策略。 |
| `result.warm_pool.deleting` | `bool` | 可缺 | 是否正在删除预热池。 |
| `result.warm_pool.source_unavailable` | `bool` | 可缺 | 关联模板的来源是否不可用。 |
| `result.warm_pool.target_capacity` | `int` | 可缺 | 当前目标容量，单位为实例数。 |
| `result.warm_pool.ready` | `int` 或 `None` | 可缺 | 已就绪的实例数。 |
| `result.warm_pool.preparing` | `int` 或 `None` | 可缺 | 正在准备的实例数。 |
| `result.warm_pool.releasing` | `int` 或 `None` | 可缺 | 正在释放的实例数。 |
| `result.warm_pool.capacity_observed_time` | `str` 或 `None` | 可缺 | 最近一次获取上述容量数据的时间。 |
| `result.warm_pool.current_error` | `str` 或 `None` | 可缺 | 最近的后台错误说明。没有记录到错误时可为 `None`。 |
| `result.warm_pool.capacity_policy.min_ready_sandboxes` | `int` | 可缺 | 要求保留的最少就绪实例数。 |
| `result.warm_pool.capacity_policy.scheduled_policies` | `list[WarmPoolScheduledPolicyInfo]` | 可缺 | 定时调整目标容量的规则列表。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].name` | `str` | 可缺 | 规则名称。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].schedule_expression` | `str` | 可缺 | 生效时间的 Cron 表达式。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].start_time` | `str` | 可缺 | 规则开始时间。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].end_time` | `str` | 可缺 | 规则结束时间。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].time_zone` | `str` | 可缺 | 规则执行时使用的时区。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].target` | `int` | 可缺 | 触发后所需的就绪实例数。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = await client.AsyncWarmPool.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

**实际输出**

```text
{'type': 'WarmPoolGetResult', 'min_ready_sandboxes': 1, 'ready': 1}
```

**调用**

```python
result = client.WarmPool.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes,
       'ready': result.warm_pool.ready})
```

**实际输出**

```text
{'type': 'WarmPoolGetResult', 'min_ready_sandboxes': 0, 'ready': 0}
```

**读取同一个预热池的请求结果**

```python
result = client.WarmPool.get_info(team_id=team_id, template_id=template_id)
print((result.code, result.message, bool(result.request_id)))
result = await client.AsyncWarmPool.get_info(team_id=team_id, template_id=template_id)
print((result.code, result.message, bool(result.request_id)))
```

**实际输出**

```text
('200', 'success', True)
('200', 'success', True)
```

### `WarmPool.update`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | `min_ready_sandboxes` 指定要预热的实例数 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`WarmPoolUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.warm_pool` | `WarmPoolInfo` | 必返 | 预热池信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.warm_pool.team_id` | `str` | 必返 | 所属 Team ID。 |
| `result.warm_pool.template_id` | `str` | 必返 | 关联的模板 ID。 |
| `result.warm_pool.capacity_policy` | `WarmPoolCapacityPolicyInfo` | 可缺 | 预热池的容量策略。 |
| `result.warm_pool.deleting` | `bool` | 可缺 | 是否正在删除预热池。 |
| `result.warm_pool.source_unavailable` | `bool` | 可缺 | 关联模板的来源是否不可用。 |
| `result.warm_pool.target_capacity` | `int` | 可缺 | 当前目标容量，单位为实例数。 |
| `result.warm_pool.ready` | `int` 或 `None` | 可缺 | 已就绪的实例数。 |
| `result.warm_pool.preparing` | `int` 或 `None` | 可缺 | 正在准备的实例数。 |
| `result.warm_pool.releasing` | `int` 或 `None` | 可缺 | 正在释放的实例数。 |
| `result.warm_pool.capacity_observed_time` | `str` 或 `None` | 可缺 | 最近一次获取上述容量数据的时间。 |
| `result.warm_pool.current_error` | `str` 或 `None` | 可缺 | 最近的后台错误说明。没有记录到错误时可为 `None`。 |
| `result.warm_pool.capacity_policy.min_ready_sandboxes` | `int` | 可缺 | 要求保留的最少就绪实例数。 |
| `result.warm_pool.capacity_policy.scheduled_policies` | `list[WarmPoolScheduledPolicyInfo]` | 可缺 | 定时调整目标容量的规则列表。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].name` | `str` | 可缺 | 规则名称。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].schedule_expression` | `str` | 可缺 | 生效时间的 Cron 表达式。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].start_time` | `str` | 可缺 | 规则开始时间。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].end_time` | `str` | 可缺 | 规则结束时间。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].time_zone` | `str` | 可缺 | 规则执行时使用的时区。 |
| `result.warm_pool.capacity_policy.scheduled_policies[i].target` | `int` | 可缺 | 触发后所需的就绪实例数。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = await client.AsyncWarmPool.update(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 1})
print({'type': type(result).__name__,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

**实际输出**

```text
{'type': 'WarmPoolUpdateResult', 'min_ready_sandboxes': 1, 'ready': UNSET}
```

### `WarmPool.delete`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = await client.AsyncWarmPool.delete(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

**实际输出**

```text
{'type': 'OperationSuccessResult', 'http': 202}
```

## Sandbox 数据方法

下列示例中的 `sb` 由 `client.Sandbox.create()` 或 `connect()` 返回。异步实例使用 `client.AsyncSandbox`。命令、文件和终端操作使用 `await`。`get_host`、`download_url`、`upload_url` 在两种实例上都直接返回字符串。

实例操作的输出来自杭州的 Linux 实例（envd 0.6.1）。使用标准地域地址时无需填写 envd 版本。PID、时间及文件事件顺序可能不同。实例 ID、签名和临时目录名中的随机部分（`<run>`）已隐去。

需要文件或终端的示例先在自己当前连接的临时实例上运行下面的准备代码。每次重跑请生成新的目录名。异步示例中的 `async_sb` 指向同一个实例。使用完毕后，可以释放自己为示例创建的临时实例。

```python
import secrets
from e2b import PtySize

root = "/tmp/sdk-acceptance-" + secrets.token_hex(8)
sb.files.make_dir(root)
```

<a id="sb-is_running"></a>

### `sb.is_running`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`bool`。实例内的 envd 健康检查成功时为 `True`，网关返回 502 时为 `False`。请求超时会抛出异常。

**调用**

```python
print(repr(sb.is_running(request_timeout=7)))
```

**实际输出**

```text
True
```

<a id="sb-download_url"></a>

### `sb.download_url`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `use_signature_expiration` | `int / None` | 非必填 | 签名有效时间，单位为秒。默认 `None` |

**出参**　`str`，指定文件的下载 URL。外部程序下载受保护实例中的文件时，请求头 `X-Access-Token` 需要传入该实例的 `sb.result.sandbox.access_token`。

**调用**

```python
from urllib.parse import parse_qs, urlsplit
path = root + "/for-download"
sb.files.write(path, b"download\x00sdk", request_timeout=7)
url = sb.download_url(path, use_signature_expiration=60)
print(repr(sorted(parse_qs(urlsplit(url).query))))
```

**实际输出**

```text
['path', 'signature', 'signature_expiration']
```

<a id="sb-upload_url"></a>

### `sb.upload_url`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `use_signature_expiration` | `int / None` | 非必填 | 签名有效时间，单位为秒。默认 `None` |

**出参**　`str`，向指定路径上传文件的 URL。外部程序向受保护的实例上传时，请求头 `X-Access-Token` 需要传入该实例的 `sb.result.sandbox.access_token`。

**调用**

```python
from urllib.parse import parse_qs, urlsplit
path = root + "/for-upload"
url = sb.upload_url(path, use_signature_expiration=60)
print(repr(sorted(parse_qs(urlsplit(url).query))))
```

**实际输出**

```text
['path', 'signature', 'signature_expiration']
```

<a id="sb-get_host"></a>

### `sb.get_host`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `port` | `int` | 必填 | 实例中服务监听的端口 |

**出参**　`str`，指定业务端口的主机名。

**调用**

```python
host = sb.get_host(8080)
print(repr(host.replace(sb.sandbox_id, "<sandbox-id>")))
```

**实际输出**

```text
'8080-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com'
```

<a id="sb-commands-list"></a>

### `sb.commands.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`list[ProcessInfo]`。`item` 为列表中的一个进程。

<a id="进程文件和分页的返回值"></a>
<a id="return-process-info"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.pid` | `int` | 必返 | 实例内的进程 ID。 |
| `item.cmd` | `str` | 必返 | 启动进程的命令。 |
| `item.args` | `list[str]` | 必返，可为空 | 命令参数，按传入顺序排列。 |
| `item.envs` | `dict[str, str]` | 必返，可为空 | 进程启动配置中的环境变量。 |
| `item.cwd` | `str` 或 `None` | 可为 `None` | 进程启动时指定的工作目录。 |
| `item.tag` | `str` 或 `None` | 可为 `None` | 进程标签。 |

**调用**

```python
h = sb.commands.run("exec sleep 23", background=True, timeout=18, request_timeout=7)
try:
    rows = sb.commands.list(request_timeout=7)
    print(repr([(p.pid, p.cmd, p.args) for p in rows if p.pid == h.pid]))
finally:
    h.kill()
```

**实际输出**

```text
[(612, '/bin/bash', ['-l', '-c', 'exec sleep 23'])]
```

<a id="sb-commands-kill"></a>

### `sb.commands.kill`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`bool`。发出终止信号时为 `True`，未找到进程时为 `False`。

**调用**

```python
h = sb.commands.run("exec sleep 25", background=True, timeout=18, request_timeout=7)
print(repr(sb.commands.kill(h.pid, request_timeout=7)))
```

**实际输出**

```text
True
```

<a id="sb-commands-send_stdin"></a>

### `sb.commands.send_stdin`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 以 `stdin=True` 启动的命令 PID |
| `data` | `str / bytes` | 必填 | 写入命令标准输入的文本或字节 |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.commands.run('read -r value; printf "pid-%s" "$value"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(sb.commands.send_stdin(h.pid, "method-7\n", request_timeout=7)))
h.wait()
```

**实际输出**

```text
None
```

<a id="sb-commands-close_stdin"></a>

### `sb.commands.close_stdin`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 以 `stdin=True` 启动的命令 PID，需要 envd 0.5.2 或更高 |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.commands.run('cat; printf "received-eof"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(sb.commands.close_stdin(h.pid, request_timeout=7)))
h.wait()
```

**实际输出**

```text
None
```

<a id="sb-commands-run"></a>

### `sb.commands.run`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `cmd` | `str` | 必填 | 要执行的命令 |
| `background` | `bool / None` | 非必填 | `True` 表示后台运行。默认 `None` |
| `envs` | `dict[str, str] / None` | 非必填 | 环境变量名与值。默认 `None` |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `cwd` | `str / None` | 非必填 | 进程在实例中的工作目录。默认 `None` |
| `on_stdout` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 每次收到标准输出文本时调用。异步调用还接受返回 `Awaitable[None]` 的回调。默认 `None` |
| `on_stderr` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 每次收到标准错误文本时调用。异步调用还接受返回 `Awaitable[None]` 的回调。默认 `None` |
| `stdin` | `bool / None` | 非必填 | 以 `True` 启用标准输入。默认 `None` |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |

**出参**　前台运行返回 `CommandResult`。传 `background=True` 时，同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

<a id="return-command-result"></a>
<a id="return-command-handle"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.stdout` | `str` | 必返，可为空字符串 | 标准输出。 |
| `result.stderr` | `str` | 必返，可为空字符串 | 标准错误输出。 |
| `result.exit_code` | `int` | 必返 | 进程退出码。正常返回时为 `0`。 |
| `result.error` | `str` 或 `None` | 可为 `None` | 服务随进程退出报告的错误信息。 |

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `handle.pid` | `int` | 同步、异步都有 | 实例内的进程 ID。 |
| `handle.stdout` | `str` | 仅异步，可为空字符串 | 已收到的标准输出。 |
| `handle.stderr` | `str` | 仅异步，可为空字符串 | 已收到的标准错误输出。 |
| `handle.exit_code` | `int` 或 `None` | 仅异步 | 进程退出码，收到退出结果前为 `None`。 |
| `handle.error` | `str` 或 `None` | 仅异步 | 服务报告的错误信息，收到退出结果前或无错误信息时为 `None`。 |

**调用**

```python
result = sb.commands.run("printf worked", timeout=18, request_timeout=7)
print(repr(result))
```

**实际输出**

```text
CommandResult(stderr='', stdout='worked', exit_code=0, error=None)
```

<a id="sb-commands-connect"></a>

### `sb.commands.connect`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |
| `on_stdout` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 仅异步调用。收到标准输出时调用，支持同步或异步回调。默认 `None` |
| `on_stderr` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 仅异步调用。收到标准错误时调用，支持同步或异步回调。默认 `None` |

**出参**　同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `handle.pid` | `int` | 同步、异步都有 | 实例内的进程 ID。 |
| `handle.stdout` | `str` | 仅异步，可为空字符串 | 已收到的标准输出。 |
| `handle.stderr` | `str` | 仅异步，可为空字符串 | 已收到的标准错误输出。 |
| `handle.exit_code` | `int` 或 `None` | 仅异步 | 进程退出码，收到退出结果前为 `None`。 |
| `handle.error` | `str` 或 `None` | 仅异步 | 服务报告的错误信息，收到退出结果前或无错误信息时为 `None`。 |

**调用**

```python
h = sb.commands.run('read -r value; printf "reattached-%s" "$value"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
h.disconnect()
resumed = sb.commands.connect(h.pid, timeout=18, request_timeout=7)
print(repr(resumed.pid))
sb.commands.send_stdin(resumed.pid, b"10\n")
resumed.wait()
```

**实际输出**

```text
642
```

<a id="sb-pty-kill"></a>

### `sb.pty.kill`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`bool`。发出终止信号时为 `True`，未找到终端进程时为 `False`。

**调用**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(sb.pty.kill(h.pid, request_timeout=7)))
```

**实际输出**

```text
True
```

<a id="sb-pty-send_stdin"></a>

### `sb.pty.send_stdin`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `data` | `bytes` | 必填 | 终端输入字节 |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(sb.pty.send_stdin(h.pid, b"printf 'reply-%03d\\n' 12; exit\n", request_timeout=7)))
h.wait(on_pty=lambda chunk: None)
```

**实际输出**

```text
None
```

<a id="sb-pty-create"></a>

### `sb.pty.create`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `size` | `PtySize` | 必填 | 终端尺寸，`PtySize(rows=行数, cols=列数)` |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `cwd` | `str / None` | 非必填 | 进程在实例中的工作目录。默认 `None` |
| `envs` | `dict[str, str] / None` | 非必填 | 环境变量名与值。默认 `None` |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |
| `on_data` | `Callable[[bytes], None / Awaitable[None]]` | 必填 | 仅异步调用，第 2 个参数。接收终端输出字节，支持同步或异步回调 |

**出参**　同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `handle.pid` | `int` | 同步、异步都有 | 实例内的进程 ID。 |
| `handle.stdout` | `str` | 仅异步，可为空字符串 | 已收到的标准输出。 |
| `handle.stderr` | `str` | 仅异步，可为空字符串 | 已收到的标准错误输出。 |
| `handle.exit_code` | `int` 或 `None` | 仅异步 | 进程退出码，收到退出结果前为 `None`。 |
| `handle.error` | `str` 或 `None` | 仅异步 | 服务报告的错误信息，收到退出结果前或无错误信息时为 `None`。 |

终端输出为 `bytes`。同步用 `handle.wait(on_pty=...)` 接收，异步通过 `on_data` 接收。

**调用**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(h.pid))
sb.pty.send_stdin(h.pid, b"stty size; exit\n")
h.wait(on_pty=lambda chunk: None)
```

**实际输出**

```text
744
```

<a id="sb-pty-connect"></a>

### `sb.pty.connect`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |
| `on_data` | `Callable[[bytes], None / Awaitable[None]]` | 必填 | 仅异步调用，第 2 个参数。接收终端输出字节，支持同步或异步回调 |

**出参**　同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `handle.pid` | `int` | 同步、异步都有 | 实例内的进程 ID。 |
| `handle.stdout` | `str` | 仅异步，可为空字符串 | 已收到的标准输出。 |
| `handle.stderr` | `str` | 仅异步，可为空字符串 | 已收到的标准错误输出。 |
| `handle.exit_code` | `int` 或 `None` | 仅异步 | 进程退出码，收到退出结果前为 `None`。 |
| `handle.error` | `str` 或 `None` | 仅异步 | 服务报告的错误信息，收到退出结果前或无错误信息时为 `None`。 |

终端输出为 `bytes`。同步用 `handle.wait(on_pty=...)` 接收，异步通过 `on_data` 接收。

**调用**

```python
old = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
old.disconnect()
h = sb.pty.connect(old.pid, timeout=20, request_timeout=7)
print(repr(h.pid))
sb.pty.send_stdin(h.pid, b"printf 'connection-%03d\\n' 14; exit\n")
h.wait(on_pty=lambda chunk: None)
```

**实际输出**

```text
784
```

<a id="sb-pty-resize"></a>

### `sb.pty.resize`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `size` | `PtySize` | 必填 | 终端尺寸，`PtySize(rows=行数, cols=列数)` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(sb.pty.resize(h.pid, PtySize(rows=37, cols=97), request_timeout=7)))
sb.pty.send_stdin(h.pid, b"stty size; exit\n")
h.wait(on_pty=lambda chunk: None)
```

**实际输出**

```text
None
```

<a id="sb-files-read"></a>

### `sb.files.read`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `format` | `'text' / 'bytes' / 'stream'` | 非必填 | `text`、`bytes` 或 `stream`。默认 `'text'` |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |
| `gzip` | `bool` | 非必填 | 是否接受 gzip 压缩，服务可返回未压缩内容。默认 `False` |
| `stream_idle_timeout` | `float / None` | 非必填 | 异步流等待响应头或下一块的秒数。传 `0` 关闭，同步调用忽略此值。默认 `None` |

**出参**　返回类型由 `format` 决定。

<a id="return-file-stream"></a>

| `files.read` 的 `format` | 同步返回类型 | 异步调用 `await` 后的类型 | 内容 |
| --- | --- | --- | --- |
| `"text"`（默认） | `str` | `str` | 文件文本。 |
| `"bytes"` | `bytearray` | `bytearray` | 文件的全部字节。 |
| `"stream"` | `FileStreamReader` | `AsyncFileStreamReader` | 每次迭代得到一个 `bytes` 块。同步使用 `with` 和 `for`，异步使用 `async with` 和 `async for`。提前结束读取时也可用 `close()` 或 `await aclose()` 关闭流。 |

**调用**

```python
path = root + "/read"
sb.commands.run("printf 'data\\000\\377' > " + path, timeout=18, request_timeout=7)
print(repr(sb.files.read(path, format="bytes", request_timeout=7)))
```

**实际输出**

```text
bytearray(b'data\x00\xff')
```

<a id="sb-files-write"></a>

### `sb.files.write`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `data` | `str / bytes / IO` | 必填 | 写入文件的内容。字符串按文本写入，已打开的文件按内容上传 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 缓冲上传的请求超时秒数。流式上传文件时此值不生效。默认 `None` |
| `gzip` | `bool` | 非必填 | 使用 gzip 上传需 envd 0.5.7 或更高。默认 `False` |
| `use_octet_stream` | `bool / None` | 非必填 | envd 0.5.7 起，文件对象默认使用 octet-stream。也可传 `True` 或 `gzip=True` 启用。较早版本使用 multipart。默认 `None` |

**出参**　`WriteInfo`。

<a id="return-file-info"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `result.path` | `str` | 必返 | 实例中的路径。 |
| `result.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`。类型缺失或无法识别时为 `None`。 |
| `result.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |

**调用**

```python
result = sb.files.write(root + "/written", b"file\x00\xff", request_timeout=7)
print(repr(result))
```

**实际输出**

```text
WriteInfo(name='written', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/written', metadata=None)
```

<a id="sb-files-write_files"></a>

### `sb.files.write_files`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `files` | `list[WriteEntry]` | 必填 | 每项含实例中的 `path` 和待写入的 `data`（文本、字节或已打开的文件） |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 缓冲上传的请求超时秒数。流式上传文件时此值不生效。默认 `None` |
| `gzip` | `bool` | 非必填 | 使用 gzip 上传需 envd 0.5.7 或更高。默认 `False` |
| `use_octet_stream` | `bool / None` | 非必填 | envd 0.5.7 起，文件对象默认使用 octet-stream。也可传 `True` 或 `gzip=True` 启用。较早版本使用 multipart。默认 `None` |

**出参**　`list[WriteInfo]`。`item` 为列表中的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `item.path` | `str` | 必返 | 实例中的路径。 |
| `item.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`。类型缺失或无法识别时为 `None`。 |
| `item.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |

**调用**

```python
files = [{"path": root + "/batch1", "data": b"one"},
         {"path": root + "/batch2", "data": b"two\x00\xff"}]
print(repr(sb.files.write_files(files, request_timeout=7)))
```

**实际输出**

```text
[WriteInfo(name='batch1', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/batch1', metadata=None), WriteInfo(name='batch2', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/batch2', metadata=None)]
```

<a id="sb-files-list"></a>

### `sb.files.list`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `depth` | `int / None` | 非必填 | 列举的目录层数。默认 `1` |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`list[EntryInfo]`。`item` 为列表中的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `item.path` | `str` | 必返 | 实例中的路径。 |
| `item.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`、`"symlink"`。类型缺失或无法识别时为 `None`。 |
| `item.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |
| `item.size` | `int` | 必返 | 大小，单位字节。 |
| `item.mode` | `int` | 必返 | 数字形式的文件模式及权限位。 |
| `item.permissions` | `str` | 必返 | 文字形式的权限，例如 `-rw-r--r--`。 |
| `item.owner` | `str` | 必返 | 所有者用户名。 |
| `item.group` | `str` | 必返 | 所属用户组。 |
| `item.modified_time` | `datetime` | 必返 | 最后修改时间。 |
| `item.symlink_target` | `str` 或 `None` | 可为 `None` | 符号链接的目标路径。普通文件和目录为 `None`。 |

**调用**

```python
path = root + "/listed"
sb.commands.run("mkdir -p " + path + "/child; touch " + path + "/child/file",
                timeout=18, request_timeout=7)
entries = sb.files.list(path, depth=2, request_timeout=7)
print(repr([(entry.name, entry.type.value) for entry in entries]))
```

**实际输出**

```text
[('child', 'dir'), ('file', 'file')]
```

<a id="sb-files-exists"></a>

### `sb.files.exists`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`bool`。路径存在时为 `True`，不存在时为 `False`。

**调用**

```python
path = root + "/exists"
print(repr(sb.files.exists(path, request_timeout=7)))
sb.files.write(path, b"x", request_timeout=7)
print(repr(sb.files.exists(path, request_timeout=7)))
```

**实际输出**

```text
False
True
```

<a id="sb-files-get_info"></a>

### `sb.files.get_info`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`EntryInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `result.path` | `str` | 必返 | 实例中的路径。 |
| `result.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`、`"symlink"`。类型缺失或无法识别时为 `None`。 |
| `result.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |
| `result.size` | `int` | 必返 | 大小，单位字节。 |
| `result.mode` | `int` | 必返 | 数字形式的文件模式及权限位。 |
| `result.permissions` | `str` | 必返 | 文字形式的权限，例如 `-rw-r--r--`。 |
| `result.owner` | `str` | 必返 | 所有者用户名。 |
| `result.group` | `str` | 必返 | 所属用户组。 |
| `result.modified_time` | `datetime` | 必返 | 最后修改时间。 |
| `result.symlink_target` | `str` 或 `None` | 可为 `None` | 符号链接的目标路径。普通文件和目录为 `None`。 |

**调用**

```python
path = root + "/info"
sb.files.write(path, b"7 bytes", request_timeout=7)
result = sb.files.get_info(path, request_timeout=7)
print(repr((result.name, result.size, result.type.value)))
```

**实际输出**

```text
('info', 7, 'file')
```

<a id="sb-files-remove"></a>

### `sb.files.remove`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
path = root + "/removed"
sb.files.write(path, b"before", request_timeout=7)
print(repr(sb.files.remove(path, request_timeout=7)))
```

**实际输出**

```text
None
```

<a id="sb-files-rename"></a>

### `sb.files.rename`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `old_path` | `str` | 必填 | 实例中的原路径 |
| `new_path` | `str` | 必填 | 实例中的目标路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`EntryInfo`。名称和路径为移动后的值。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `result.path` | `str` | 必返 | 实例中的路径。 |
| `result.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`、`"symlink"`。类型缺失或无法识别时为 `None`。 |
| `result.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |
| `result.size` | `int` | 必返 | 大小，单位字节。 |
| `result.mode` | `int` | 必返 | 数字形式的文件模式及权限位。 |
| `result.permissions` | `str` | 必返 | 文字形式的权限，例如 `-rw-r--r--`。 |
| `result.owner` | `str` | 必返 | 所有者用户名。 |
| `result.group` | `str` | 必返 | 所属用户组。 |
| `result.modified_time` | `datetime` | 必返 | 最后修改时间。 |
| `result.symlink_target` | `str` 或 `None` | 可为 `None` | 符号链接的目标路径。普通文件和目录为 `None`。 |

**调用**

```python
old_path, new_path = root + "/before", root + "/after"
sb.files.write(old_path, "preserved", request_timeout=7)
print(repr(sb.files.rename(old_path, new_path, request_timeout=7)))
```

**实际输出**

```text
EntryInfo(name='after', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/after', metadata=None, size=9, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 7, 7, 33, 36, 557031, tzinfo=datetime.timezone.utc), symlink_target=None)
```

<a id="sb-files-make_dir"></a>

### `sb.files.make_dir`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`bool`。envd 0.6.1 上新建目录返回 `True`，目录已存在时返回 `False`。

**调用**

```python
path = root + "/parent/child"
print(repr(sb.files.make_dir(path, request_timeout=7)))
print(repr(sb.files.make_dir(path, request_timeout=7)))
```

**实际输出**

```text
True
False
```

<a id="sb-files-watch_dir"></a>

### `sb.files.watch_dir`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |
| `recursive` | `bool` | 非必填 | `True` 包含子目录，需要 envd 0.1.4 或更高。默认 `False` |
| `include_entry` | `bool` | 非必填 | `True` 在事件中返回条目信息，需要 envd 0.6.3 或更高。默认 `False` |
| `allow_network_mounts` | `bool` | 非必填 | `True` 监听网络挂载点，需要 envd 0.6.4 或更高。默认 `False` |
| `on_event` | `Callable[[FilesystemEvent], None / Awaitable[None]]` | 必填 | 仅异步调用，第 2 个参数。每次收到目录事件时调用，可传异步回调 |
| `on_exit` | `Callable[[Exception / None], None / Awaitable[None]] / None` | 非必填 | 仅异步调用。监听结束时传入异常或 `None`，支持同步或异步回调。默认 `None` |
| `timeout` | `float / None` | 非必填 | 仅异步调用。监听超时秒数，默认 `60` |

**出参**　同步返回 `WatchHandle`，调用 `get_new_events()` 读取新事件。异步返回 `AsyncWatchHandle`，每个事件传给 `on_event(event)`。两者均可调用 `stop()` 停止监听，异步需加 `await`。

<a id="return-filesystem-event"></a>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `event.name` | `str` | 必返 | 相对于被监听目录的路径。 |
| `event.type` | `FilesystemEventType` | 必返 | `event.type.value` 可为 `create`、`write`、`chmod`、`rename` 或 `remove`。 |
| `event.entry` | `EntryInfo` 或 `None` | 可为 `None` | 设置 `include_entry=True` 且 envd 至少为 0.6.3 时可返回条目详情。条目已删除或已移走时可为 `None`。 |
| `event.entry.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `event.entry.path` | `str` | 必返 | 实例中的路径。 |
| `event.entry.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`、`"symlink"`。类型缺失或无法识别时为 `None`。 |
| `event.entry.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |
| `event.entry.size` | `int` | 必返 | 大小，单位字节。 |
| `event.entry.mode` | `int` | 必返 | 数字形式的文件模式及权限位。 |
| `event.entry.permissions` | `str` | 必返 | 文字形式的权限，例如 `-rw-r--r--`。 |
| `event.entry.owner` | `str` | 必返 | 所有者用户名。 |
| `event.entry.group` | `str` | 必返 | 所属用户组。 |
| `event.entry.modified_time` | `datetime` | 必返 | 最后修改时间。 |
| `event.entry.symlink_target` | `str` 或 `None` | 可为 `None` | 符号链接的目标路径。普通文件和目录为 `None`。 |

**调用**

```python
path = root + "/watch-main"
sb.files.make_dir(path)
watcher = sb.files.watch_dir(path, request_timeout=7)
try:
    print(repr(type(watcher).__name__))
    sb.files.write(path + "/event.txt", "watch me", request_timeout=7)
finally:
    watcher.stop()
```

**实际输出**

```text
'WatchHandle'
```

## 数据对象、分页与本地辅助方法

本节涉及的本地类型可按下列方式导入。

```python
from pathlib import Path

from agent_sandbox_sdk import FileContent
from e2b import WriteInfo
```

进程、终端、目录监听和下载流的对象，由相应的方法返回。模板配方和 `FileContent` 在本机运行。

<a id="commandhandle-disconnect"></a>

### `CommandHandle.disconnect`

**入参**　无。

**出参**　`None`。

**调用**

```python
h = sb.commands.run("exec sleep 25", background=True, timeout=18, request_timeout=7)
try:
    print(repr(h.disconnect()))
finally:
    sb.commands.kill(h.pid)
```

**实际输出**

```text
None
```

<a id="commandhandle-wait"></a>

### `CommandHandle.wait`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `on_pty` | `Callable[[bytes], None] / None` | 非必填 | 仅同步调用。每次收到终端的输出字节时调用。默认 `None` |
| `on_stdout` | `Callable[[str], None] / None` | 非必填 | 仅同步调用。每次收到标准输出文本时调用。默认 `None` |
| `on_stderr` | `Callable[[str], None] / None` | 非必填 | 仅同步调用。每次收到标准错误文本时调用。默认 `None` |

**出参**　成功返回 `CommandResult`。进程以非零状态退出时抛出 `CommandExitException`，可从异常读取相同的四个字段。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.stdout` | `str` | 必返，可为空字符串 | 标准输出。 |
| `result.stderr` | `str` | 必返，可为空字符串 | 标准错误输出。 |
| `result.exit_code` | `int` | 必返 | 进程退出码。正常返回时为 `0`。 |
| `result.error` | `str` 或 `None` | 可为 `None` | 服务随进程退出报告的错误信息。 |

**调用**

```python
out = []
h = sb.commands.run("printf waiter", background=True, timeout=18, request_timeout=7)
print(repr(h.wait(on_stdout=out.append)))
```

**实际输出**

```text
CommandResult(stderr='', stdout='waiter', exit_code=0, error=None)
```

<a id="commandhandle-kill"></a>

### `CommandHandle.kill`

**入参**　无。

**出参**　`bool`。发出终止信号时为 `True`，未找到该进程时为 `False`。

**调用**

```python
h = sb.commands.run("exec sleep 26", background=True, timeout=18, request_timeout=7)
print(repr(h.kill()))
```

**实际输出**

```text
True
```

<a id="commandhandle-send_stdin"></a>

### `CommandHandle.send_stdin`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `data` | `str / bytes` | 必填 | 写入命令标准输入的文本或字节。限启用了标准输入的命令句柄 |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.commands.run('read -r value; printf "handle-%s" "$value"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(h.send_stdin(b"04\n", request_timeout=7)))
h.wait()
```

**实际输出**

```text
None
```

<a id="commandhandle-close_stdin"></a>

### `CommandHandle.close_stdin`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。限命令句柄，关闭标准输入需要 envd 0.5.2 或更高。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.commands.run('cat; printf "handle-eof"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(h.close_stdin(request_timeout=7)))
h.wait()
```

**实际输出**

```text
None
```

<a id="watchhandle-stop"></a>

### `WatchHandle.stop`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 仅同步调用。请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
path = root + "/watch-stop"
sb.files.make_dir(path)
watcher = sb.files.watch_dir(path, request_timeout=7)
print(repr(watcher.stop()))
```

**实际输出**

```text
None
```

<a id="watchhandle-get_new_events"></a>

### `WatchHandle.get_new_events`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　同步返回 `list[FilesystemEvent]`，自上次读取以来无新事件时为 `[]`。`event` 为其中一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `event.name` | `str` | 必返 | 相对于被监听目录的路径。 |
| `event.type` | `FilesystemEventType` | 必返 | `event.type.value` 可为 `create`、`write`、`chmod`、`rename` 或 `remove`。 |
| `event.entry` | `EntryInfo` 或 `None` | 可为 `None` | 设置 `include_entry=True` 且 envd 至少为 0.6.3 时可返回条目详情。条目已删除或已移走时可为 `None`。 |
| `event.entry.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `event.entry.path` | `str` | 必返 | 实例中的路径。 |
| `event.entry.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`、`"symlink"`。类型缺失或无法识别时为 `None`。 |
| `event.entry.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |
| `event.entry.size` | `int` | 必返 | 大小，单位字节。 |
| `event.entry.mode` | `int` | 必返 | 数字形式的文件模式及权限位。 |
| `event.entry.permissions` | `str` | 必返 | 文字形式的权限，例如 `-rw-r--r--`。 |
| `event.entry.owner` | `str` | 必返 | 所有者用户名。 |
| `event.entry.group` | `str` | 必返 | 所属用户组。 |
| `event.entry.modified_time` | `datetime` | 必返 | 最后修改时间。 |
| `event.entry.symlink_target` | `str` 或 `None` | 可为 `None` | 符号链接的目标路径。普通文件和目录为 `None`。 |

**调用**

```python
import time

path = root + "/watch-poll"
sb.files.make_dir(path)
watcher = sb.files.watch_dir(path, request_timeout=7)
try:
    sb.files.write(path + "/event.txt", "watch me", request_timeout=7)
    for _ in range(45):
        events = watcher.get_new_events(request_timeout=7)
        matching = [(e.name, e.type.value) for e in events if e.name == "event.txt"]
        if matching:
            print(repr(matching))
            break
        time.sleep(0.15)
finally:
    watcher.stop()
```

**实际输出**

```text
[('event.txt', 'create'), ('event.txt', 'chmod'), ('event.txt', 'write')]
```

<a id="filestreamreader-close"></a>

### `FileStreamReader.close`

**入参**　无。

**出参**　`None`。

**调用**

```python
path = root + "/stream-close"
sb.files.write(path, b"stream", request_timeout=7)
stream = sb.files.read(path, format="stream", request_timeout=7)
print(repr(stream.close()))
```

**实际输出**

```text
None
```

<a id="asyncfilestreamreader-aclose"></a>

### `AsyncFileStreamReader.aclose`

**入参**　无。

**出参**　`None`。

**调用**

```python
path = root + "/stream-aclose"
await async_sb.files.write(path, b"stream", request_timeout=7)
stream = await async_sb.files.read(path, format="stream", request_timeout=7)
print(repr(await stream.aclose()))
```

**实际输出**

```text
None
```

<a id="writeinfo-from_dict"></a>

### `WriteInfo.from_dict`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `payload` | `dict` | 必填 | 必填键为 `name`、`path`，可选键为 `type`、`metadata` |

**出参**　`WriteInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `result.path` | `str` | 必返 | 实例中的路径。 |
| `result.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`。类型缺失或无法识别时为 `None`。 |
| `result.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |

**调用**

```python
info = WriteInfo.from_dict({"name": "payload", "path": "/work/payload", "type": "file"})
print(repr(info))
```

**实际输出**

```text
WriteInfo(name='payload', type=<FileType.FILE: 'file'>, path='/work/payload', metadata=None)
```

<a id="cloudpaginator-next_items"></a>

### `CloudPaginator.next_items`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 用关键字传入。请求超时，单位为秒。默认 `None` |
| `api_headers` | `dict[str, str] / None` | 非必填 | 用关键字传入。附加请求头。默认 `None` |

**出参**　当前页的列表，没有匹配项时返回 `[]`。异步用 `await pages.next_items()`。

| 分页器来源 | 返回类型 |
| --- | --- |
| `Sandbox.list()` | `list[SandboxInfo]` |
| `Template.list()` | `list[TemplateInfo]` |
| `Team.list()` | `list[TeamInfo]` |
| `ApiKey.list()` | `list[ApiKeyInfo]` |
| `Quota.list()` | `list[QuotaInfo]` |
| `Volume.list()` | `list[VolumeInfo]` |
| `Snapshot.list()` | `list[SnapshotInfo]` |
| `TemplateCache.list()` | `list[TemplateCacheInfo]` |
| `WarmPool.list()` | `list[WarmPoolConfigInfo]` |

<details><summary>SandboxInfo · 实例</summary>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `item.state` | `str` | 必返 | 实例状态。可返回 `running`、`paused`、`snapshotting`、`snapshot_failed`。显式筛选终态时还可返回 `terminated`。 |
| `item.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `item.template_id` | `str` | 可缺 | 创建实例的模板标识，可能是模板别名，如 `base`。 |
| `item.template_name` | `str` | 始终为 `UNSET` | 模板名称。 |
| `item.snapshot_id` | `str` | 始终为 `UNSET` | 创建实例所用的源快照 ID。 |
| `item.started_at` | `str` | 可缺 | 启动时间。 |
| `item.end_at` | `str` | 可缺 | 预计到期时间。 |
| `item.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `item.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `item.cpu` | `int`（类型注解为 `float`） | 可缺 | 分配的 vCPU 核数。 |
| `item.memory_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 内存容量，单位 MB。 |
| `item.disk_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 磁盘容量，单位 MB。 |
| `item.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `item.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `item.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `item.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `item.network.allow_internet_access` | `bool` | 可缺 | 默认是否允许实例访问互联网。 |
| `item.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `item.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `item.resource_tags` | `list[ResourceTagInfo]` | 始终为 `UNSET` | 云资源标签。 |
| `item.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `item.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `item.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `item.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `item.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `item.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 可含 `clientID`、`alias`、`envdVersion`、`memoryMB`、`diskSizeMB`。后两项保留原始 MiB 值。 |

</details>

<details><summary>TemplateInfo · 模板</summary>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.template_id` | `str` | 必返 | 模板 ID。 |
| `item.name` | `str` | 可缺 | 模板名称。 |
| `item.team_id` | `str` | 必返 | 模板所属的 Team ID。 |
| `item.team_name` | `str` | 可缺 | 模板所属的 Team 名称。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 可缺 | 资源标签。 |
| `item.resource_tags[i].tag_key` | `str` | 必返 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 必返 | 标签值。 |
| `item.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 普通模板可返回，Layer 始终为 `UNSET` | 模板的资源与网络配置。 |
| `item.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 镜像及构建配置。 |
| `item.created_time` | `str` | 可缺 | 创建时间。 |
| `item.status` | `PublicTemplateStatusInfo` | 可缺 | 构建状态和失败原因。 |
| `item.template_type` | `str` | 必返 | 模板类型，`default` 表示普通模板，`layer` 表示 Layer。 |
| `item.profiles` | `list[TemplateProfileInfo]` | 列表为 `UNSET` | 各档 ID、规格和构建状态从 `Template.get_info` 读取。 |
| `item.management` | `TemplateManagementInfo` | 默认列表为 `UNSET` | 用 `Template.get_info` 查询各档。 |
| `item.qos` | `str` | 始终为 `UNSET` | 模板的套餐。 |
| `item.runtime_config.cpu` | `int` 或 `float` | 可缺 | 模板配置的 vCPU 核数。 |
| `item.runtime_config.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `item.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `item.runtime_config.allow_internet_access` | `bool` | 可缺 | 默认是否允许实例访问互联网。 |
| `item.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 实例的出站 VPC 配置。 |
| `item.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许的入站来源 VPC ID。 |
| `item.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志投递位置。 |
| `item.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | 出站 VPC ID。 |
| `item.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |
| `item.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 用于配置出站网络的 RAM 角色。 |
| `item.runtime_config.log_config.project` | `str` | 可缺 | 日志服务 Project 名称。 |
| `item.runtime_config.log_config.logstore` | `str` | 可缺 | 日志服务 Logstore 名称。 |
| `item.build_config.image` | `str` | 可缺 | 源镜像地址。 |
| `item.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建时使用的网络。 |
| `item.build_config.os_type` | `str` | 可缺 | 操作系统和架构。 |
| `item.build_config.start_command` | `str` | 可缺 | 启动命令。 |
| `item.build_config.ready_command` | `str` | 可缺 | 就绪检查命令。 |
| `item.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按执行顺序排列的构建步骤。 |
| `item.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端。 |
| `item.build_config.network_config.vpc_id` | `str` | 可缺 | 构建网络的 VPC ID。 |
| `item.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID。 |
| `item.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.build_config.steps[i].type` | `str` | 可缺 | 构建指令类型，如 `RUN`、`ENV`、`USER`、`WORKDIR`。 |
| `item.build_config.steps[i].args` | `list[str]` | 可缺 | 按原顺序排列的指令参数。 |
| `item.status.state` | `str` | 必返 | `building` 构建中，`ready` 已就绪，`updating` 更新中，`updateFailed` 更新失败，`error` 构建失败。 |
| `item.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 失败原因。 |
| `item.status.finished_at` | `str` | 可缺 | 构建或更新的完成时间。 |
| `item.status.reason.message` | `str` | 可缺 | 错误说明。 |
| `item.status.reason.step` | `str` | 可缺 | 出错的步骤。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>TeamInfo · 团队</summary>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.team_id` | `str` | 可缺 | 团队 ID。 |
| `item.name` | `str` | 可缺 | 团队名称。 |
| `item.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `item.description` | `str` | 可缺 | 团队说明。 |
| `item.created_time` | `str` | 可缺 | 团队创建时间。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `item.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `item.qos` | `str` | 可缺 | 团队套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `item.read_only` | `bool` | 可缺 | 团队是否只读。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>ApiKeyInfo · Team API Key</summary>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.api_key_id` | `str` | 可缺 | Key 资源 ID。 |
| `item.api_key_value` | `str` | 可缺 | 完整凭据。列表通常仅返回掩码。 |
| `item.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `item.name` | `str` | 可缺 | Key 名称。 |
| `item.user_id` | `str` | 可缺 | 用户 ID。 |
| `item.username` | `str` | 可缺 | 用户名。 |
| `item.created_time` | `str` | 可缺 | 创建时间。 |
| `item.expire_time` | `str` | 可缺 | 到期时间。 |
| `item.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `item.team_id` | `str` | 必返 | 所属 Team ID。 |
| `item.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `item.team_qos` | `str` | 可缺 | 所属团队的套餐。可识别的值为 `economy`、`default`、`performance`。 |
| `item.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `item.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `item.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `item.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `item.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `item.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `item.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `item.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>QuotaInfo · 团队配额</summary>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.tag_value` | `str` | 可缺 | 计量该配额的 Team ID。 |
| `item.cpu` | `float` | 可缺 | vCPU 配额，单位核。 |
| `item.memory_size` | `int` | 可缺 | 内存配额，单位 MB。 |
| `item.instance_count` | `int` | 可缺 | 实例数配额。 |
| `item.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟可分配的 vCPU 核数。 |
| `item.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数上限。 |
| `item.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数上限。 |
| `item.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数上限。 |
| `item.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数上限。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>VolumeInfo · 存储卷</summary>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.volume_id` | `str` | 可缺 | 存储卷 ID。 |
| `item.name` | `str` | 可缺 | 卷名称。 |
| `item.team_id` | `str` | 必返 | 卷所属的 Team ID。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.storage_class` | `str` | 可缺 | 存储类型。 |
| `item.status` | `str` | 可缺 | 卷状态。 |
| `item.status_reason` | `str` | 可缺 | 卷处于当前状态的原因。 |
| `item.created_at` | `str` | 可缺 | 创建时间。 |
| `item.updated_at` | `str` | 可缺 | 最近一次更新时间。 |
| `item.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 存储配置。 |
| `item.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 文件系统配置。 |
| `item.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 配置。 |
| `item.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 存储配置。 |
| `item.role` | `str` | 可缺 | 挂载使用的 RAM 角色 ARN。 |
| `item.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | 挂载卷时连接存储服务的 VPC 配置。 |
| `item.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称。 |
| `item.oss_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `item.oss_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `item.oss_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `item.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件系统挂载地址。 |
| `item.agentic_fs_volume_config.user_id` | `int` | 可缺 | 文件访问使用的 POSIX 用户 ID。 |
| `item.agentic_fs_volume_config.group_id` | `int` | 可缺 | 文件访问使用的 POSIX 组 ID。 |
| `item.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 关联的 Agentic Space ID。 |
| `item.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID。 |
| `item.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID。 |
| `item.agentic_bucket_volume_config.agentic_bucket` | `str` | 可缺 | 关联的 Agentic Bucket 名称。 |
| `item.agentic_bucket_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `item.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `item.agentic_bucket_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `item.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `item.juice_fs_volume_config.name` | `str` | 可缺 | JuiceFS 中的卷名。 |
| `item.juice_fs_volume_config.base_url` | `str` | 可缺 | JuiceFS 服务地址。 |
| `item.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 卷对应的远端目录。 |
| `item.juice_fs_volume_config.args` | `list[str]` | 可缺 | JuiceFS 挂载程序的附加参数。 |
| `item.vpc_config.vpc_id` | `str` | 可缺 | VPC ID。 |
| `item.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>SnapshotInfo · 快照</summary>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `item.name` | `str` | 可缺 | 快照名称。 |
| `item.tag` | `str` | 可缺 | 快照的版本标签。 |
| `item.team_id` | `str` | 必返 | 所属 Team ID。 |
| `item.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `item.user_id` | `str` | 可缺 | 快照所属用户 ID。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.status` | `str` | 可缺 | 快照状态，例如 `Available`。 |
| `item.cpu_count` | `float` | 可缺 | 创建快照时的 vCPU 核数。 |
| `item.memory_mb` | `int` | 可缺 | 创建快照时的内存规格，单位 MB。 |
| `item.source_sandbox_id` | `str` | 可缺 | 源实例 ID。 |
| `item.created_time` | `str` | 可缺 | 快照创建时间。 |
| `item.expired_time` | `str` | 可缺 | 快照到期时间。 |
| `item.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 云资源标签，与快照版本标签 `tag` 分开。 |
| `item.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>TemplateCacheInfo · 模板缓存</summary>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.team_id` | `str` | 必返 | 所属 Team ID。 |
| `item.template_id` | `str` | 可缺 | 关联的模板 ID。 |
| `item.status` | `str` | 可缺 | 缓存状态。 |
| `item.status_reason` | `str` | 可缺 | 当前状态的原因。 |
| `item.progress` | `int` | 可缺 | 预热进度，以百分比表示。 |
| `item.created_time` | `str` | 可缺 | 缓存创建时间。 |
| `item.image_digest` | `str` | 可缺 | 缓存所用镜像的摘要。 |
| `item.image_size_mb` | `int` | 可缺 | 缓存的镜像大小，单位 MB。 |
| `item.ready_time` | `str` | 可缺 | 缓存就绪时间。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>WarmPoolConfigInfo · 预热池</summary>

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.team_id` | `str` | 必返 | 所属 Team ID。 |
| `item.template_id` | `str` | 可缺 | 关联的模板 ID。 |
| `item.capacity_policy` | `WarmPoolCapacityPolicyInfo` | 可缺 | 本池的容量策略。 |
| `item.deleting` | `bool` | 可缺 | 是否正在删除预热池。 |
| `item.capacity_policy.min_ready_sandboxes` | `int` | 可缺 | 要求保留的最少就绪实例数。 |
| `item.capacity_policy.scheduled_policies` | `list[WarmPoolScheduledPolicyInfo]` | 可缺 | 定时调整目标容量的规则列表。 |
| `item.capacity_policy.scheduled_policies[i].name` | `str` | 可缺 | 规则名称。 |
| `item.capacity_policy.scheduled_policies[i].schedule_expression` | `str` | 可缺 | 生效时间的 Cron 表达式。 |
| `item.capacity_policy.scheduled_policies[i].start_time` | `str` | 可缺 | 规则开始时间。 |
| `item.capacity_policy.scheduled_policies[i].end_time` | `str` | 可缺 | 规则结束时间。 |
| `item.capacity_policy.scheduled_policies[i].time_zone` | `str` | 可缺 | 规则执行时使用的时区。 |
| `item.capacity_policy.scheduled_policies[i].target` | `int` | 可缺 | 触发后所需的就绪实例数。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

**调用**

```python
pages = client.Team.list(max_results=1)
items = pages.next_items(request_timeout=12)
print([(type(t).__name__, bool(t.team_id), bool(t.name)) for t in items])
```

**实际输出**

```text
[('TeamInfo', True, True)]
```

<a id="template-from_image"></a>

### `Template.from_image`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `image` | `str` | 必填 | 镜像地址 |
| `username` | `str / None` | 非必填 | 私有仓库用户名，与 `password` 一起填写。默认 `None` |
| `password` | `str / None` | 非必填 | 镜像仓库密码。默认 `None` |

**出参**　`TemplateRecipe`。可继续添加步骤，也可作为 `build_config` 传给 `Template.create` 创建普通模板。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
print(type(recipe).__name__)
```

**实际输出**

```text
TemplateRecipe
```

<a id="templaterecipe-run_cmd"></a>

### `TemplateRecipe.run_cmd`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `command` | `str / list[str]` | 必填 | 一条命令或按顺序执行的命令列表 |
| `user` | `str / None` | 非必填 | 执行命令的用户名。默认 `None` |

**出参**　当前 `TemplateRecipe` 对象，可继续添加步骤。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.run_cmd(["python -V", "pwd"], user="app")
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_user"></a>

### `TemplateRecipe.set_user`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `user` | `str` | 必填 | 实例中的用户名 |

**出参**　当前 `TemplateRecipe` 对象，可继续添加步骤。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_user("app")
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_workdir"></a>

### `TemplateRecipe.set_workdir`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `workdir` | `str / Path` | 必填 | 模板中的工作目录 |

**出参**　当前 `TemplateRecipe` 对象，可继续添加步骤。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_workdir(Path("/opt/app"))
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_envs"></a>

### `TemplateRecipe.set_envs`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `envs` | `dict[str, str]` | 必填 | 环境变量名与值 |

**出参**　当前 `TemplateRecipe` 对象，可继续添加步骤。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_envs({"LANG": "C", "MODE": "test"})
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_start_cmd"></a>

### `TemplateRecipe.set_start_cmd`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `start_cmd` | `str` | 必填 | 实例启动命令 |
| `ready_cmd` | `str / ReadyCmd` | 必填 | 就绪检查命令 |

**出参**　`FinalTemplateRecipe`，包含给定的启动命令和就绪检查命令。创建普通模板时使用 `client.Template.create(..., build_config=result)`。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_start_cmd("python -m http.server 8000", "curl -fsS http://localhost:8000/")
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
FinalTemplateRecipe
False
```

<a id="templaterecipe-set_ready_cmd"></a>

### `TemplateRecipe.set_ready_cmd`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `ready_cmd` | `str / ReadyCmd` | 必填 | 就绪检查命令 |

**出参**　`FinalTemplateRecipe`，包含给定的就绪检查命令。创建普通模板时使用 `client.Template.create(..., build_config=result)`。

**调用**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_ready_cmd("test -s /tmp/ready")
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
FinalTemplateRecipe
False
```

<a id="filecontent-from_path"></a>

### `FileContent.from_path`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `file_path` | `str / Path` | 必填 | 本地文件路径 |
| `encoding` | `str / None` | 非必填 | 用关键字传入。用于解码文本的字符编码，例如 `utf-8`。默认 `None` |

**出参**　省略 `encoding` 或传 `None` 返回文件的全部字节（`bytes`）。指定编码时按该编码解码，返回 `str`。

**调用**

```python
from tempfile import TemporaryDirectory
with TemporaryDirectory() as directory:
    path = Path(directory) / "note.txt"
    path.write_bytes(b"A\r\n")
    raw = FileContent.from_path(path)
    text = FileContent.from_path(path, encoding="ascii")
print(repr(raw))
print(repr(text))
```

**实际输出**

```text
b'A\r\n'
'A\r\n'
```

<a id="filecontent-from_base64"></a>

### `FileContent.from_base64`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `base64_data` | `str / bytes` | 必填 | Base64 编码的内容 |
| `encoding` | `str / None` | 非必填 | 用关键字传入。用于解码文本的字符编码，例如 `utf-8`。默认 `None` |

**出参**　省略 `encoding` 或传 `None` 返回 Base64 解码后的 `bytes`。指定编码时再解码为 `str`。

**调用**

```python
raw = FileContent.from_base64("QQA=")
text = FileContent.from_base64(b"SGk=", encoding="ascii")
print(repr(raw))
print(repr(text))
```

**实际输出**

```text
b'A\x00'
'Hi'
```

<a id="filecontent-open"></a>

### `FileContent.open`

**入参**

| 参数 | 类型 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `file_path` | `str / Path` | 必填 | 本地文件路径 |

**出参**　`ContextManager[BinaryIO]`。在 `with` 中取得二进制文件流，退出时自动关闭。

**调用**

```python
from tempfile import TemporaryDirectory
with TemporaryDirectory() as directory:
    path = Path(directory) / "blob.bin"
    path.write_bytes(b"A\x00")
    with FileContent.open(path) as stream:
        data = stream.read()
        print(type(stream).__name__, repr(data), stream.closed)
print(stream.closed)
```

**实际输出**

```text
BufferedReader b'A\x00' False
True
```

<a id="currentsandboxconnection-from_response"></a>

## 嵌套输入字段

将配置作为 Python 字典传入。带 `*` 的字段必填，其余字段非必填。

| 输入类型 | 字段与类型 |
| --- | --- |
| `AgenticBucketVolumeConfig` | `agentic_bucket*: str`、`bucket_name*: str`、`bucket_path: str`、`endpoint*: str`、`read_only: bool` |
| `ApiKeyIpRuleOptions` | `ip_address: str`、`description: str` |
| `CreateSnapshotResourceTagsItem` | `tag_key: str`、`tag_value: str` |
| `CreateTemplateBuildNetworkConfigOptions` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |
| `CreateTemplateLogConfigOptions` | `project: str`、`logstore: str` |
| `CreateTemplateRegistryAuthConfigOptions` | `user_name: str`、`password: str` |
| `CreateTemplateRegistryCertConfigOptions` | `insecure: bool` |
| `CreateTemplateRegistryConfigOptions` | `auth_config: CreateTemplateRegistryAuthConfigOptions`、`cert_config: CreateTemplateRegistryCertConfigOptions` |
| `CreateTemplateResourceTagsItem` | `tag_key: str`、`tag_value: str` |
| `CreateTemplateVPCConfigOptions` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]`、`role: str` |
| `CreateVolumeAgenticFsVolumeConfig` | `server_addr*: str`、`user_id: int`、`group_id: int` |
| `CreateVolumeVpcConfig` | `vpc_id*: str`、`security_group_id*: str`、`v_switch_ids*: list[str]` |
| `HeaderValueReplacementOptions` | `placeholder*: str`、`value*: str` |
| `HttpHeaderRuleOptions` | `transform*: HttpHeaderTransformConfig` |
| `HttpHeaderTransformConfig` | `tls_skip_verify: bool`、`headers: dict[str, str]`、`header_value_replacements: list[HeaderValueReplacementOptions]` |
| `JuiceFSVolumeConfig` | `name*: str`、`base_url*: str`、`remote_dir: str`、`token*: str`、`args: list[str]` |
| `LayerTemplateBuildConfig` | `image*: str`、`registry_config: LayerTemplateBuildConfigRegistryConfig`、`vpc_config: LayerTemplateBuildConfigVpcConfig` |
| `LayerTemplateBuildConfigRegistryConfig` | `auth_config: LayerTemplateBuildConfigRegistryConfigAuthConfig` |
| `LayerTemplateBuildConfigRegistryConfigAuthConfig` | `user_name: str`、`password: str` |
| `LayerTemplateBuildConfigVpcConfig` | `vpc_id*: str`、`v_switch_id*: str`、`security_group_id*: str` |
| `ListSnapshotsResourceTagsItem` | `tag_key: str`、`tag_value: str` |
| `ListTemplatesResourceTagsItem` | `tag_key: str`、`tag_value: str` |
| `ManagedIdentityConfig` | `name*: str`、`session_policy: dict[str, Any]`、`role_domains: list[str]`、`fail_strategy: 'block' / 'allow'` |
| `OSSVolumeConfig` | `bucket_name*: str`、`bucket_path: str`、`endpoint*: str`、`read_only: bool` |
| `PublicUpdateTemplateBuildNetworkConfigOptions` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |
| `PublicUpdateTemplateLogConfigOptions` | `project: str`、`logstore: str` |
| `PublicUpdateTemplateRegistryAuthConfigOptions` | `user_name: str`、`password: str` |
| `PublicUpdateTemplateRegistryCertConfigOptions` | `insecure: bool` |
| `PublicUpdateTemplateRegistryConfigOptions` | `auth_config: PublicUpdateTemplateRegistryAuthConfigOptions`、`cert_config: PublicUpdateTemplateRegistryCertConfigOptions` |
| `PublicUpdateTemplateVPCConfigOptions` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]`、`role: str` |
| `SandboxIdentityConfig` | `managed_identity: ManagedIdentityConfig` |
| `SandboxNetworkCreateConfig` | `allow_internet_access: bool`、`allow_public_traffic: bool`、`allow_out: list[str]`、`deny_out: list[str]`、`mask_request_host: str`、`rules: dict[str, list[HttpHeaderRuleOptions]]` |
| `SandboxNetworkUpdateOptions` | `allow_out: list[str]`、`deny_out: list[str]`、`allow_internet_access: bool`、`rules: dict[str, list[HttpHeaderRuleOptions]]` |
| `SandboxVolumeMountOptions` | `name*: str`、`path*: str` |
| `TemplateBuildConfig` | `image*: str`、`vpc_config: CreateTemplateBuildNetworkConfigOptions`、`registry_config: CreateTemplateRegistryConfigOptions`、`os_type: str`、`start_command: str`、`ready_command: str`、`steps: list[TemplateBuildStepOptions]`、`install_storage_clients: bool` |
| `TemplateBuildStepOptions` | `type*: 'USER' / 'WORKDIR' / 'ENV' / 'RUN'`、`args*: list[str]` |
| `TemplateBuildUpdateConfig` | `image: str`、`network_config: PublicUpdateTemplateBuildNetworkConfigOptions`、`registry_config: PublicUpdateTemplateRegistryConfigOptions`、`start_command: str`、`ready_command: str`、`steps: list[TemplateBuildStepOptions]`、`install_storage_clients: bool` |
| `TemplateRuntimeConfig` | `cpu: int / float`（至少 1 核，只支持整核）、`memory_size: int`（MB）、`disk_size: int`、`allow_internet_access: bool`、`egress_vpc_config: CreateTemplateVPCConfigOptions`、`allowed_vpcs: list[str] / None`、`log_config: CreateTemplateLogConfigOptions` |
| `TemplateRuntimeUpdateConfig` | `cpu: int / float`（至少 1 核，只支持整核）、`memory_size: int`（MB）、`disk_size: int`、`allow_internet_access: bool`、`egress_vpc_config: PublicUpdateTemplateVPCConfigOptions`、`allowed_vpcs: list[str]`、`log_config: PublicUpdateTemplateLogConfigOptions` |
| `UpdateVolumeAgenticFsVolumeConfig` | `server_addr*: str`、`user_id: int`、`group_id: int` |
| `UpdateVolumeVpcConfig` | `vpc_id*: str`、`security_group_id*: str`、`v_switch_ids*: list[str]` |
| `VpcConfig` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]` |
| `WarmPoolCapacityPolicyOptions` | `min_ready_sandboxes*: int`、`scheduled_policies: list[WarmPoolScheduledPolicyOptions]` |
| `WarmPoolScheduledPolicyOptions` | `name*: str`、`schedule_expression*: str`、`start_time: str`、`end_time: str`、`time_zone: str`、`target*: int` |
