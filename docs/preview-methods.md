# 0.0.1-preview 方法手册与返回示例

本手册适用于 Python 包 `0.0.1rc0`。每个示例展示调用和应用可读取的结果。尖括号隐去了资源名称、ID、凭据或内存地址。命令、文件和终端使用 E2B Python 2.51.0。

## 按任务查找方法

### 管理云资源

| 任务 | 入口 | 方法 |
| --- | --- | --- |
| 创建、连接和释放实例 | `client.Sandbox` | [create](#sandboxcreate)、[connect](#sandboxconnect)、[pause](#sandboxpause)、[update](#sandboxupdate)、[append_mounts](#sandboxappend_mounts)、[kill](#sandboxkill) |
| 查询实例状态、列举实例 | `client.Sandbox` | [get_info](#sandboxget_info)、[list](#sandboxlist) |
| 管理团队 | `client.Team` | [create](#teamcreate)、[list](#teamlist)、[get_info](#teamget_info)、[update](#teamupdate)、[delete](#teamdelete) |
| 管理和轮换 Team API Key | `client.ApiKey` | [create](#apikeycreate)、[list](#apikeylist)、[get_info](#apikeyget_info)、[update](#apikeyupdate)、[reset](#apikeyreset)、[delete](#apikeydelete) |
| 查询、调整和删除团队配额 | `client.Quota` | [get_info](#quotaget_info)、[list](#quotalist)、[update](#quotaupdate)、[delete](#quotadelete) |
| 管理存储卷 | `client.Volume` | [create](#volumecreate)、[list](#volumelist)、[get_info](#volumeget_info)、[update](#volumeupdate)、[delete](#volumedelete) |
| 保存和查询实例快照 | `client.Snapshot` | [create](#snapshotcreate)、[list](#snapshotlist)、[get_info](#snapshotget_info)、[delete](#snapshotdelete) |
| 创建、查询、更新和删除模板 | `client.Template` | [create](#templatecreate)、[list](#templatelist)、[get_info](#templateget_info)、[update](#templateupdate)、[delete](#templatedelete) |
| 查看物理模板、别名与构建状态 | `client.Template` | [list_available](#templatelist_available)、[exists](#templateexists)、[alias_exists](#templatealias_exists)、[get_build_status](#templateget_build_status) |
| 提交镜像配方、等待或后台跟踪构建 | `client.Template` | [build](#templatebuild)、[build_in_background](#templatebuild_in_background) |
| 查询、添加和移除构建标签 | `client.Template` | [get_tags](#templateget_tags)、[assign_tags](#templateassign_tags)、[remove_tags](#templateremove_tags) |
| 用 Team Key 查看卷清单 | `client.Volume` | [Volume.list_available](#volumelist_available) |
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

每个控制方法的入参表列出可填写的参数和配置字典。[按配置查找方法](#嵌套输入字段)

## 如何调用资源方法

同一方法可在 `client` 或 `client.with_options(...)` 上调用。例如 `client.with_options(request_timeout=5, retries=0).Template.list(team_id=team_id)` 返回沿用这些设置的分页器。已连接实例也支持 `sb.with_options(...)`。[设置客户端默认值和单次覆盖](client-options.md#设置客户端默认值和单次覆盖)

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

### 读取请求 ID 和公共响应信息

多值响应头可用 `result.api_metadata.header_values.get("x-trace", [])` 逐条读取。服务异常同样提供 `error.header_values`。

每次成功的云控制调用都能从结果的 `api_metadata` 读取 HTTP 状态码、服务提供的请求 ID 和经过筛选的响应头。同步与异步调用使用相同的字段。

| 调用 | 业务结果 | 请求 ID |
| --- | --- | --- |
| `result = client.Team.get_info(team_id=team_id)` | `result.team.name`、`result.team.status` | `result.request_id` 或 `result.api_metadata.request_id` |
| `sb = client.Sandbox.create(...)` 或 `connect(...)` | `sb.sandbox_id`，后续可调用 `sb.commands`、`sb.files`、`sb.pty` | `sb.result.api_metadata.request_id` |
| `info = sb.get_info()`，或 `result = sb.kill()` | 分别取得实例详情或操作回执 | `info.api_metadata.request_id` 或 `result.api_metadata.request_id` |
| `items = pages.next_items()` | 本页的条目，整页对象为 `pages.last_result` | `pages.last_metadata.request_id`，每次成功取页后更新 |
| 抛出 `CloudApiError` | `exc.code`、`exc.message`、`exc.status_code` | `exc.request_id` |

API 提供 `requestId` 或 `RequestId` 时，SDK 读取正文中的值；正文省略时使用 `x-acs-request-id` 或 `x-request-id` 响应头。服务未提供请求 ID 时，`api_metadata.request_id` 为 `UNSET`，声明了 `request_id` 的回执上该属性为 `None`。分页器在首次取页前的 `last_metadata` 为 `UNSET`。HTTP 204 的空回执也保留这一次请求的元数据。

```python
result = client.Team.get_info(team_id=team_id)
print(result.team.status, result.code, result.message)
print(result.api_metadata.status_code, result.request_id)
```

```text
active 200 success
200 <request-id>
```

查询不存在的 Team 时，可以把服务端请求 ID 提供给支持人员。

```python
try:
    client.Team.get_info(team_id=missing_team_id)
except CloudApiError as exc:
    print(exc.status_code, exc.code, exc.request_id)
```

```text
404 TeamNotFound <request-id>
```

从本次结果的 `api_metadata.envelope_fields` 读取服务实际返回的 `success`、`httpStatusCode`，以及 API Key 回包顶层的 `ipWhitelist` 和 `ipBlacklist`。实际 HTTP 状态在 `api_metadata.status_code`。

### 读取多页结果

在 `list(..., api_headers=headers)` 设置的请求头适用于每一页。用 `pages.next_items(api_headers=overrides)` 覆盖本页的同名请求头，其他请求头继续发送。下一页沿用列表的设置。

`list(...)` 返回分页器。每次 `next_items()` 读取一页后，使用 `pages.last_metadata.request_id` 取得这页的请求 ID。遇到空页时继续检查 `pages.has_next`，异步代码使用 `await pages.next_items()`。[模板列表示例](#templatelist)

### 错误类型

服务错误的 `exc.code` 保留响应正文中的业务码类型。数字按数值读取，字符串按字符串读取，省略时为 `UNSET`。HTTP 状态码单独从 `exc.status_code` 读取。用 `exc.request_id` 读取本次失败请求的 ID。响应缺少必须字段时，可从 `CloudResponseContractError.field_path` 获取字段位置。请求发送前发生的参数错误没有服务请求 ID。[读取公共响应信息](#读取请求-id-和公共响应信息)

## Sandbox

### `Sandbox.create`

**入参**

分别用 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 选择启动来源，每次填写其中一项。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 非必填 | 已就绪模板的 ID。按 ID 选规格需 `sandbox:GetTemplate`。用默认档 ID 启动默认档只查该 ID。需要查其他档时还需 `sandbox:ListTemplates`。省略规格时直接按填写的 ID 启动 |
| `team_id` | `str` | 必填 | Team ID |
| `template_name` | `str` | 非必填 | 普通模板名称或 `名称:构建标签`。按受管多规格模板的公开名称选档需要模板列表权限。按名指定规格且列表缺少 CPU 或内存时还需读取详情 |
| `snapshot_id` | `str` | 非必填 | 快照 UUID，由当前 Team 的实例服务解析 |
| `snapshot_name` | `str` | 非必填 | 使用 `TeamName/name[:tag]` 选择快照 |
| `cpu` | `int` 或 `float` | 非必填 | 本次实例的 vCPU 核数，正整数或表示整核的浮点数。与 `memory_size` 同时填写或同时省略，只填一项会抛出 `ValueError` |
| `memory_size` | `int` | 非必填 | 本次实例的内存（MB），1 至 2,147,483,647。与 `cpu` 同时填写时须匹配模板的同一档。按快照创建时两项都应省略 |
| `timeout` | `int` | 非必填 | 实例运行时限，0 至 604800 秒。显式的 0 和小于 60 的秒数均按原值提交 |
| `on_timeout` | `'kill' / 'pause' / 'pause_filesystem'` | 非必填 | 到期动作。`"kill"` 终止实例，`"pause"` 请求完整暂停，`"pause_filesystem"` 请求只保存文件系统。实际暂停和恢复方式取决于服务和模板。 |
| `auto_pause_memory` | `bool` | 非必填 | 显式指定到期暂停时是否保存内存。传 `on_timeout="pause"` 并省略此项时使用服务默认行为。`on_timeout="pause_filesystem"` 会请求 `False`，与显式的 `True` 冲突。 |
| `auto_resume` | `bool` | 非必填 | 省略时不发送此项。设为 `True` 允许访问已暂停的实例时自动恢复。杭州服务在单独传 `True` 或同时传 `on_timeout="kill"` 时返回 HTTP 400，异常中可读请求 ID。使用自动恢复时请配置暂停类到期动作。 |
| `metadata` | `dict[str, str]` | 非必填 | 字符串键值对。可传现网的 `fc.sandbox.storage.*` 挂载配置、`fc.sandbox.auth.role`、`layerTemplateMounts` 及调用方的 `abx:profile-*` 值 |
| `mcp` | `dict[str, Any]` | 非必填 | 传入 MCP 服务配置的 JSON 对象，保留键名、嵌套值和显式空对象。MCP 网关进程与访问令牌由所选模板或应用准备。 |
| `secure` | `bool` | 非必填 | 是否要求 envd 实例令牌，默认 `True`。业务端口访问由网络策略控制 |
| `layer_template_mounts` | `list[LayerTemplateMountOptions]` | 非必填 | 每项填写实例内的 `mount_dir` 和 `layer_templates=[{"layer_template_id": layer_id}]` |
| `env_vars` | `dict[str, str]` | 非必填 | 实例环境变量 |
| `network` | `SandboxNetworkCreateConfig` | 非必填 | `allow_public_traffic=False` 可禁止匿名访问业务端口。杭州实测，只传 `https_ports` 时创建返回 400，同时明确填写 `allow_internet_access` 和 `allow_public_traffic` 后创建返回 201。SDK 按原值提交，实际转发协议取决于部署 |
| `iam` | `SandboxIdentityConfig` | 非必填 | 工作负载身份。可提交具名 `tokens`，也可通过 `managed_identity` 配置托管身份 |
| `ingress_vpc_config` | `VpcConfig` | 非必填 | 入站 VPC、交换机和安全组，须先开通入站 VPC |
| `egress_vpc_config` | `VpcConfig` | 非必填 | 同地域的出口 VPC、交换机和安全组 |
| `volume_mounts` | `list[SandboxVolumeMountOptions]` | 非必填 | 从模板创建时按卷名和实例内的绝对路径挂载。规范化后各挂载位置必须不同，不能取 `/`、`/bin`、`/opt`、`/var`、`/dev`，也不能含以点开头的目录名 |
| `sandbox_id` | `str` | 非必填 | 使用获准的自定义实例 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |
| `envd_url` | `str` | 非必填 | 该实例用于健康检查、文件 HTTP 和 RPC 的 envd 地址 |
| `envd_direct_url` | `str` | 非必填 | 生成上传和下载链接所用的外部实例地址 |
| `envd_version` | `str` | 非必填 | 该实例运行的 envd 版本 |
| `proxy` | `str` | 非必填 | 用于本次控制请求及新实例句柄的 HTTP 或 SOCKS5 代理 URL |
| `logger` | `logging.Logger` | 非必填 | 接收控制和实例请求的日志 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `SandboxNetworkCreateConfig` | `https_ports: list[int]`、`allow_internet_access: bool`、`allow_public_traffic: bool`、`allow_out: list[str]`、`deny_out: list[str]`、`mask_request_host: str`、`rules: dict[str, list[HttpHeaderRuleOptions]]`、`egress_proxy: SandboxEgressProxyOptions / None` |
| `SandboxEgressProxyOptions` | `address: str`、`username: str`、`password: str`。发给实例网关的 SOCKS5 代理配置。杭州拒绝非空配置，返回 HTTP 400。 |
| `HttpHeaderRuleOptions` | `transform: HttpHeaderTransformConfig`（非必填）。可省略 transform，也可传入空规则 `{}` 或空转换 `{"transform": {}}`。同一主机的多条规则按输入顺序发送，服务决定是否接受。 |
| `HttpHeaderTransformConfig` | `tls_skip_verify: bool`、`headers: dict[str, str]`、`header_value_replacements: list[HeaderValueReplacementOptions]`（均非必填），可以传入空对象。 |
| `HeaderValueReplacementOptions` | `placeholder*: str`、`value*: str` |
| `SandboxIdentityConfig` | `managed_identity: ManagedIdentityConfig`、`tokens: dict[str, SandboxIamTokenOptions]` |
| `SandboxIamTokenOptions` | `audience*: str`、`token_type*: str`。按所需令牌名称填写，例如 `{"work": {"audience": "service.example", "token_type": "JWT-SVID"}}`。 |
| `ManagedIdentityConfig` | `name*: str`、`session_policy: dict[str, Any]`、`role_domains: list[str]`、`fail_strategy: 'block' / 'allow'`、`oauth: OAuthConfig` |
| `OAuthConfig` | `m2m: list[OAuthProviderOptions]`、`user_federation: list[OAuthProviderOptions]`、`jwt: str`、`user_id: str`、`authorization_state: str`、`callback_url: str` |
| `OAuthProviderOptions` | `provider*: str`。仅 `m2m` 可另外填写 `scopes: list[str]`、`custom_parameters: dict[str, Any]`。在 `user_federation` 中只填 `provider`。 |
| `VpcConfig` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]` |
| `SandboxVolumeMountOptions` | `name*: str`、`path*: str` |


应用 OAuth 的 `m2m` 按提供商配置，可传 `scopes` 和 `custom_parameters`。用户委托的 `user_federation` 按提供商名称引用，在访问目标的 `network.rules` 请求头里填写 `${fc.sandbox.identity.oauth.userFederation:提供商名}`。按用户标识配置时在 `user_id` 和 `jwt` 中选一项。授权回调同时提供 `authorization_state` 和 `callback_url`。

可在 `network["rules"]` 提交服务身份规则 `@fc.sandbox.identity`，并保留规则里的原始请求头名称。指定 `tls_skip_verify` 时，主机键须带端口，如 `example.com:443`。

**出参**　同步返回 `Sandbox`，异步返回 `AsyncSandbox`。

<a id="控制返回对象"></a>
<a id="preview-control-metadata"></a>
<a id="preview-control-sandbox-network"></a>
<a id="preview-control-sandbox-connection"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `s.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `s.state` | `str` | 可缺 | 实例状态。 |
| `s.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `s.template_id` | `str` | 可缺 | 从多规格模板直接启动且来源已确认时返回默认档 ID。其他实例沿用服务返回的标识，可能是 `base` 等别名。 |
| `s.template_name` | `str` | 多规格来源已确认时返回 | 创建模板时填写的公开名称。 |
| `s.snapshot_id` | `str` | 可缺 | 服务返回的源快照 ID。 |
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
| `s.network.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
| `s.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `s.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `s.network.rules` | `dict[str, list[dict[str, Any]]] / None` | 可缺 | 服务返回的目标主机及相应请求头规则。省略为 `UNSET`，显式空值为 `None`。 |
| `s.network.https_ports` | `list[int] / None` | 可缺 | 回包中的 HTTPS 端口列表。 |
| `s.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 可缺 | 回包中的出站代理信息。 |
| `s.network.egress_proxy.address` | `str / None` | 可缺 | 回包中的代理地址。 |
| `s.network.egress_proxy.username` | `str / None` | 可缺 | 回包中的代理用户名。 |
| `s.resource_tags` | `list[ResourceTagInfo]` | 始终为 `UNSET` | 云资源标签。 |
| `s.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `s.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `s.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `s.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `s.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `s.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `s.domain` | `str` | 必返 | 实例流量入口的基础域名。 |
| `s.access_token` | `str` | 启用 envd 认证时必返 | 用于命令、文件与终端服务的实例令牌。 |
| `s.traffic_access_token` | `str` | 可缺 | 用于受保护业务端口的流量令牌。 |
| `s.extra_fields` | `dict[str, Any]` | 必返 | 含服务版本 `envdVersion`，也可含 `accountID`、`userID`、`secure`、`clientID`、`alias`、`memoryMB`、`diskSizeMB`。容量原值单位为 MiB。 |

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

### `Sandbox.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `template_id` | `str` | 非必填 | 固定规格模板 ID 或多规格模板任一档 ID，返回从该模板直接启动的可见实例。本页为空时仍可有下一页。多规格模板缺少成员 ID 时，取页抛出 `TemplateOperationError`。无法确认某台候选实例的来源时，取页抛出 `PreviewUnsupportedError` |
| `template_name` | `str` | 非必填 | 精确模板名，区分大小写。与 `template_id` 只选一项。普通云模板名通过 RAM 查询实例记录，模板已删除时仍可能查到历史实例。受管多规格模板也支持公开名。 |
| `resource_tags` | `list[ResourceTagOptions]` | 非必填 | 按云资源标签筛选。每项传 `tag_key` 和 `tag_value`（均为字符串）。可与状态、模板名或模板 ID 同传。本版无法同时按实例元数据和资源标签筛选。 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `max_results` | `int` | 非必填 | 服务默认 `20`，范围 1 至 100 |
| `metadata` | `dict[str, str]` | 非必填 | 按实例元数据键值筛选。续页沿用相同条件 |
| `state` | `list[str]` | 非必填 | 实例网关使用服务缺省范围。按云模板名或资源标签查询时默认选择 running、paused。查历史终态请显式传 ["terminated"] |
| `order` | `'asc' / 'desc'` | 非必填 | 请求的排序方向。杭州服务接受这个字段，实测没有改变结果顺序。 |
| `started_after` | `datetime / str` | 非必填 | 起始时间。可传带时区的时间或 ISO 8601 字符串。未带时区的 `datetime` 按本机时区解释。杭州服务接受这个字段，实测仍返回指定时间以前的记录。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |


按普通云模板名或资源标签查询使用 RAM 签名的区域 POP。云端精确名称优先。如果历史物理模板名与后来受管模板的公开名重名，命中的物理模板页只包含该云名称的实例。首个 POP 页为空且可读取模板时，SDK 会查找同名的受管多规格模板，按已确认的物理 ID 汇总成员。若同时指定非空的实例元数据，SDK 会先用 RAM 确认当前 Team 的唯一模板 ID，再用 Team Key 分页。找不到或重名会报错。游标用于同一组筛选条件。

按 `template_id` 查询已删除模板的历史实例时，填写原物理 ID 和 `state=["terminated"]`。模板详情返回 `TemplateNotFound` 且未设置非空 `metadata` 时，SDK 用 RAM 签名按该 ID 查询实例。可用 `pages.last_metadata.request_id` 读取实例列表的请求 ID。仍可读取的多规格模板继续按已确认的成员匹配。

**出参**　同步返回 `CloudPaginator[SandboxInfo, SandboxPage]`，异步返回 `AsyncCloudPaginator[SandboxInfo, SandboxPage]`。

<a id="preview-control-pages"></a>
<a id="return-paginator"></a>
<a id="preview-control-page-sandbox"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.query` | `dict` | 必返 | 原始查询的副本，保存 Team、已传的业务筛选、页大小和初始游标。修改副本不会改变下一页查询。 |
| `pages.limit` | `int` | 可缺 | 调用时指定的 max_results，省略时为 UNSET。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `SandboxPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `SandboxPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[SandboxInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.code` | `str` 或 `None` | POP 可返回 | 原生 POP 的业务结果码。实例网关页为 `None`。 |
| `page.message` | `str` 或 `None` | POP 可返回 | 原生 POP 的业务结果说明。实例网关页为 `None`。 |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.sandboxes` | `list[SandboxInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 按模板 ID 或使用 POP 查询时可返回 | 本页大小。初始传参可读 `pages.limit`。 |
| `page.next_token` | `str / None` | 可缺 | 非空游标可用于续页。空字符串、null 和省略都表示本次查询结束。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次实例列表请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 原生 POP 返回时可含 success、httpStatusCode 等响应信封字段。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `SandboxInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `item.state` | `str` | 可缺 | 实例网关返回实例状态。原生 POP 省略该字段时为 `UNSET`。显式查询终态时可返回 `terminated`。 |
| `item.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `item.template_id` | `str` | 可缺 | 实例服务返回的模板标识。普通 POP 查询返回物理模板 ID，实例网关有时只返回模板名称。指定模板 ID 筛选并确认匹配后，返回所查模板的 ID（多规格时为默认档 ID）。 |
| `item.template_name` | `str` | 可缺 | 模板名称。 |
| `item.snapshot_id` | `str` | 可缺 | 服务返回的源快照 ID。 |
| `item.sandbox_domain` | `str / None` | 可缺 | 服务在该次实例回包中提供的域名。 |
| `item.started_at` | `str` | 可缺 | 启动时间。 |
| `item.end_at` | `str` | 可缺 | 预计到期时间。 |
| `item.created_at` | `str` | POP 返回时可读 | 创建时间。 |
| `item.updated_at` | `str` | POP 返回时可读 | 最后更新时间。 |
| `item.cpu` | `int`（类型注解为 `float`） | 可缺 | 分配的 vCPU 核数。 |
| `item.memory_size` | `int` | 可缺 | POP 的内存容量以 MB 为单位。实例网关的 MiB 值可精确换算为 32 位整数 MB 时才返回。 |
| `item.disk_size` | `int` | 可缺 | POP 的磁盘容量以 MB 为单位。实例网关的 MiB 值可精确换算为 32 位整数 MB 时才返回。 |
| `item.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `item.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 实例当前挂载的卷。服务省略时为 `UNSET`，返回空数组时为 `[]`。 |
| `item.volume_mounts[i].name` | `str` | 每项必返 | 卷名称。 |
| `item.volume_mounts[i].path` | `str` | 每项必返 | 实例内的挂载目录。 |
| `item.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `item.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `item.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `item.network.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
| `item.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `item.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `item.network.rules` | `dict[str, list[dict[str, Any]]] / None` | 可缺 | 服务返回的目标主机及相应请求头规则。省略为 `UNSET`，显式空值为 `None`。 |
| `item.network.https_ports` | `list[int] / None` | 可缺 | 回包中的 HTTPS 端口列表。 |
| `item.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 可缺 | 回包中的出站代理信息。 |
| `item.network.egress_proxy.address` | `str / None` | 可缺 | 回包中的代理地址。 |
| `item.network.egress_proxy.username` | `str / None` | 可缺 | 回包中的代理用户名。 |
| `item.resource_tags` | `list[ResourceTagInfo]` | POP 返回时可读 | 实例的云资源标签。 |
| `item.resource_tags[i].tag_key` | `str` | 含条目时必返 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 含条目时必返 | 标签值。 |
| `item.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `item.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `item.pause_mode` | `str` | POP 返回时可读 | 最近一次暂停保存的内容。 |
| `item.timeout` | `int` | POP 返回时可读 | 实例总超时时长，单位秒。 |
| `item.idle_timeout` | `int` | POP 返回时可读 | 空闲超时，单位秒。 |
| `item.paused_retention` | `int` | POP 返回时可读 | 暂停后的保留时长，单位秒。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 按服务回包保留 `accountID`、`userID`、`sandboxIdleTimeoutInSeconds`、`secure`、`clientID`、`alias`、`envdVersion`、`memoryMB`、`diskSizeMB`。实例网关的容量原值单位为 MiB。POP 还可能返回 `teamName`、`resourceGroupID` 和 `autoPause`。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`SandboxInfo`。

<a id="sandbox-详情与分页结果"></a>
<a id="preview-control-sandbox-info"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `info.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `info.state` | `str` | 必返 | 实例状态。可返回 `running`、`paused`、`snapshotting`、`snapshot_failed`。终止实例的详情查询返回 404。 |
| `info.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `info.template_id` | `str` | 可缺 | 实例服务返回的模板标识，可能是模板名称。 |
| `info.template_name` | `str` | 可缺 | 模板名称。 |
| `info.snapshot_id` | `str` | 可缺 | 服务返回的源快照 ID。 |
| `info.sandbox_domain` | `str / None` | 可缺 | 服务在该次实例回包中提供的域名。 |
| `info.started_at` | `str` | 可缺 | 启动时间。 |
| `info.end_at` | `str` | 可缺 | 预计到期时间。 |
| `info.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `info.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `info.cpu` | `int`（类型注解为 `float`） | 可缺 | 分配的 vCPU 核数。 |
| `info.memory_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 内存容量，单位 MB。 |
| `info.disk_size` | `int` | 原值可精确换算为 32 位整数 MB 时返回 | 磁盘容量，单位 MB。 |
| `info.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `info.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 实例当前挂载的卷。服务省略时为 `UNSET`，返回空数组时为 `[]`。 |
| `info.volume_mounts[i].name` | `str` | 每项必返 | 卷名称。 |
| `info.volume_mounts[i].path` | `str` | 每项必返 | 实例内的挂载目录。 |
| `info.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `info.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `info.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `info.network.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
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
| `info.network.rules` | `dict` 或 `None` | 可缺 | 返回的目标主机、请求头转换和规则内容 |
| `info.network.https_ports` | `list[int] / None` | 可缺 | 回包中的 HTTPS 端口列表。 |
| `info.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 可缺 | 回包中的出站代理信息。 |
| `info.network.egress_proxy.address` | `str / None` | 可缺 | 回包中的代理地址。 |
| `info.network.egress_proxy.username` | `str / None` | 可缺 | 回包中的代理用户名。 |
| `info.extra_fields["envdAccessToken"]` | `str` | 可缺 | 服务实际返回的该实例 envd 令牌 |
| `info.extra_fields` | `dict[str, Any]` | 必返 | 按服务回包保留 `accountID`、`userID`、`sandboxIdleTimeoutInSeconds`、`secure`、`clientID`、`alias`、`envdVersion`、`memoryMB`、`diskSizeMB`。容量原值单位为 MiB。 |

**按实例 ID 查询**

本次 HTTP 状态码和请求 ID 分别读取 `info.api_metadata.status_code`、`info.api_metadata.request_id`。

**调用**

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

每次调用可修改 `timeout` 或 `network` 中的一项。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `timeout` | `int` | 非必填 | 实例运行时限，1 至 604740 秒，按原值提交 |
| `network` | `SandboxNetworkUpdateOptions` | 非必填 | 完整的网络策略，包含本次要保留的所有规则。可通过 `{"https_ports": [32131]}` 提交端口列表，杭州的运行中实例更新返回 204 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `SandboxNetworkUpdateOptions` | `https_ports: list[int]`、`allow_out: list[str]`、`deny_out: list[str]`、`allow_internet_access: bool`、`rules: dict[str, list[HttpHeaderRuleOptions]]`、`egress_proxy: SandboxEgressProxyOptions / None` |
| `SandboxEgressProxyOptions` | `address: str`、`username: str`、`password: str`。发给实例网关的 SOCKS5 代理配置。杭州拒绝非空配置，返回 HTTP 400。 |
| `HttpHeaderRuleOptions` | `transform: HttpHeaderTransformConfig`（非必填）。可省略 transform，也可传入空规则 `{}` 或空转换 `{"transform": {}}`。同一主机的多条规则按输入顺序发送，服务决定是否接受。 |
| `HttpHeaderTransformConfig` | `tls_skip_verify: bool`、`headers: dict[str, str]`、`header_value_replacements: list[HeaderValueReplacementOptions]`（均非必填），可以传入空对象。 |
| `HeaderValueReplacementOptions` | `placeholder*: str`、`value*: str` |


传 `network={"rules": None}` 可请求服务清除规则。给运行中的实例追加挂载请调用 `sb.append_mounts(...)`。

可在 `network["rules"]` 提交服务身份规则 `@fc.sandbox.identity`，并保留规则里的原始请求头名称。指定 `tls_skip_verify` 时，主机键须带端口，如 `example.com:443`。

**出参**　`SandboxInfo`。更新成功时，以下实例属性均为 `UNSET`。

<a id="preview-control-sandbox-update"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `info.sandbox_id` | `str` | 始终为 `UNSET` | 实例 ID。 |
| `info.state` | `str` | 始终为 `UNSET` | 实例状态。 |
| `info.team_id` | `str` | 始终为 `UNSET` | 实例所属的 Team ID。 |
| `info.template_id` | `str` | 始终为 `UNSET` | 创建实例的模板标识，可能是模板别名，如 `base`。 |
| `info.template_name` | `str` | 始终为 `UNSET` | 模板名称。 |
| `info.snapshot_id` | `str` | 始终为 `UNSET` | 创建实例所用的源快照 ID。 |
| `info.sandbox_domain` | `str / None` | HTTP 204 时为 `UNSET` | 服务在该次实例回包中提供的域名。 |
| `info.started_at` | `str` | 始终为 `UNSET` | 启动时间。 |
| `info.end_at` | `str` | 始终为 `UNSET` | 预计到期时间。 |
| `info.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `info.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `info.cpu` | `int`（类型注解为 `float`） | 始终为 `UNSET` | 分配的 vCPU 核数。 |
| `info.memory_size` | `int` | 始终为 `UNSET` | 内存容量，单位 MB。 |
| `info.disk_size` | `int` | 始终为 `UNSET` | 磁盘容量，单位 MB。 |
| `info.metadata` | `dict[str, str]` | 始终为 `UNSET` | 自定义元数据，键和值均为字符串。 |
| `info.network` | `SandboxNetworkInfo` | 始终为 `UNSET` | 实例网络设置。 |
| `info.network.https_ports` | `list[int] / None` | HTTP 204 时为 `UNSET` | 此响应未提供网络设置。 |
| `info.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | HTTP 204 时为 `UNSET` | 此响应未提供网络设置。 |
| `info.network.egress_proxy.address` | `str / None` | HTTP 204 时为 `UNSET` | 此响应未提供网络设置。 |
| `info.network.egress_proxy.username` | `str / None` | HTTP 204 时为 `UNSET` | 此响应未提供网络设置。 |
| `info.volume_mounts` | `list[SandboxVolumeMountInfo]` | HTTP 204 时为 `UNSET` | 实例挂载的卷与目录。此响应没有卷条目，需查询 `Sandbox.get_info` 读取卷名和实例内的路径。 |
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

本次 HTTP 状态码和请求 ID 分别读取 `result.api_metadata.status_code`、`result.api_metadata.request_id`。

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

### `Sandbox.append_mounts`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 运行中的实例 ID。用已绑定的实例调用时自动提供 |
| `team_id` | `str` | 必填 | 实例所属的 Team。用已绑定的实例调用时自动提供 |
| `named_volume_mounts` | `list[SandboxVolumeMountOptions]` | 非必填 | 新增的已注册卷，每项填写卷名 `name` 与实例内目录 `path` |
| `inline_volume_mounts` | `InlineVolumeMountsOptions` | 非必填 | 新增的内联挂载。按类型传 `oss`、`agentic_fs`、`agentic_bucket`、`juice_fs` |
| `request_timeout` | `float / None` | 非必填 | 此次追加请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 此次追加的控制请求头 |

创建模板时用 `build_config={"install_storage_clients": True}` 安装存储客户端。给实例配置可访问目标 Bucket 的执行角色，启动实例后即可追加已注册的 OSS 卷。

用 `sb.append_mounts(...)` 时省略实例和 Team ID，两者均由该句柄提供。每次只传本次新增的挂载。重复提交同一处挂载时可收到服务错误。OSS 的 `mount_points` 项含 `bucket_name`、`bucket_path`、`endpoint`、`mount_dir`、`read_only`。AgenticFS 可含 `user_id`、`group_id`，挂载点含 `server_addr`、`mount_dir`。AgenticBucket 的挂载点除桶和目录字段外还可填 `agentic_bucket`。JuiceFS 的 `envs` 保留 `BASE_URL` 等环境变量的原始拼写，挂载点包括 `volume_name`、`mount_dir`、`remote_dir`、`token`、`args`。字段是否适用取决于所选后端和实例权限。[阿里云追加挂载说明](https://help.aliyun.com/zh/agent-sandbox/append-mount-volume)

**出参**　`OperationSuccessResult`。成功的空正文响应可用 `dict(result)` 读取。用 `result.api_metadata.status_code`、`result.request_id` 读取本次追加的 HTTP 状态和请求 ID。服务错误使用 `exc.request_id`、`exc.details`。


| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str / None` | 可缺 | 正文提供的业务结果码 |
| `result.message` | `str / None` | 可缺 | 正文提供的结果说明 |
| `result.request_id` | `str / None` | 可缺 | 本次服务请求 ID，可来自正文或响应头 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次响应的状态码、请求 ID 和响应头 |
| `result.extra_fields` | `dict[str, Any]` | 可为空 | 正文中的额外服务字段 |

**调用**

```python
try:
    result = sb.append_mounts(named_volume_mounts=[{"name": volume_name, "path": mount_path}])
except CloudApiError as exc:
    print(exc.status_code, exc.code, bool(exc.request_id))
else:
    print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
204 <请求 ID>
```

挂载成功后，可用实例的文件接口读取挂载目录中的对象。缺少 OSS 执行角色时，服务曾返回 HTTP 409。模板缺少存储客户端时，服务曾返回 HTTP 400。

实例暂停并重连后，即使详情已显示 `running` 且 envd 健康，追加挂载仍可能返回 HTTP 409 `sandbox must be running`。捕获异常后，从 `exc.request_id` 读取这次挂载请求的 ID。

### `Sandbox.pause`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 支持完整暂停的实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `memory` | `bool` | 非必填 | 省略时使用服务默认行为。显式布尔值按原值提交，存盘方式及支持范围由服务决定 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

<a id="preview-control-ack"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID。连接已暂停的实例会恢复运行 |
| `team_id` | `str` | 必填 | Team ID |
| `timeout` | `int` | 非必填 | 重新连接后的时限，1 至 604740 秒。省略时由网关决定默认值 |
| `memory` | `bool` | 非必填 | 省略时使用服务默认行为。显式布尔值按原值提交，可从服务错误读取请求 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |
| `envd_url` | `str` | 非必填 | 该实例用于健康检查、文件 HTTP 和 RPC 的 envd 地址 |
| `envd_direct_url` | `str` | 非必填 | 生成上传和下载链接所用的外部实例地址 |
| `envd_version` | `str` | 非必填 | 该实例运行的 envd 版本 |
| `proxy` | `str` | 非必填 | 用于本次控制请求及新实例句柄的 HTTP 或 SOCKS5 代理 URL |
| `logger` | `logging.Logger` | 非必填 | 接收控制和实例请求的日志 |
| `retries` | `int` | 非必填 | 同一实例连接收到 HTTP 429 时允许的重试次数。服务须提供有效的 Retry-After 秒数且等待不超出期限。默认 0 |

**出参**　同步返回 `Sandbox`，异步返回 `AsyncSandbox`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `s.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `s.state` | `str` | 可缺 | 实例状态。 |
| `s.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `s.template_id` | `str` | 可缺 | 实例服务返回的模板标识，可能是模板名称。 |
| `s.template_name` | `str` | 可缺 | 模板名称。 |
| `s.snapshot_id` | `str` | 可缺 | 服务返回的源快照 ID。 |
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
| `s.network.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
| `s.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `s.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `s.network.rules` | `dict[str, list[dict[str, Any]]] / None` | 可缺 | 服务返回的目标主机及相应请求头规则。省略为 `UNSET`，显式空值为 `None`。 |
| `s.network.https_ports` | `list[int] / None` | 可缺 | 回包中的 HTTPS 端口列表。 |
| `s.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 可缺 | 回包中的出站代理信息。 |
| `s.network.egress_proxy.address` | `str / None` | 可缺 | 回包中的代理地址。 |
| `s.network.egress_proxy.username` | `str / None` | 可缺 | 回包中的代理用户名。 |
| `s.resource_tags` | `list[ResourceTagInfo]` | 始终为 `UNSET` | 云资源标签。 |
| `s.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `s.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `s.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `s.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `s.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `s.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `s.domain` | `str` | 必返 | 实例流量入口的基础域名。 |
| `s.access_token` | `str` | 启用 envd 认证时必返 | 用于命令、文件与终端服务的实例令牌。 |
| `s.traffic_access_token` | `str` | 可缺 | 用于受保护业务端口的流量令牌。 |
| `s.extra_fields` | `dict[str, Any]` | 必返 | 含服务版本 `envdVersion`，也可含 `accountID`、`userID`、`secure`、`clientID`、`alias`、`memoryMB`、`diskSizeMB`。容量原值单位为 MiB。 |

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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

团队需已开通入站 VPC，并在创建实例时配置入站网络。尚未开通的团队创建这类实例时，服务可返回 HTTP 400。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 已配置入站 VPC 的运行中实例 ID |
| `team_id` | `str` | 必填 | 实例所属 Team |
| `internal_port` | `int` | 必填 | 实例在 `0.0.0.0` 监听的 TCP 端口，范围 1 至 65535，49983 为保留端口 |
| `protocol` | `str` | 非必填 | TCP，默认 `tcp` |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`L4EndpointInfo`。

<a id="preview-control-l4"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
    endpoint = client.Sandbox.allocate_l4_endpoint(sandbox_id, team_id=team_id, internal_port=8080)
except CloudApiError as error:
    print(type(error).__name__, error.status_code, error.code, bool(error.request_id))
else:
    print(endpoint.host, endpoint.port, endpoint.api_metadata.request_id)
```

**实际错误（实例未配置入站 VPC）**

```text
CloudApiError 503 503 True
```

## Template

### `Template.list_available`

按页读取当前 Team 在该地域可见的物理模板。使用 RAM 模板列表可按公开名称前缀和资源标签筛选，或查看多规格模板。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 当前 Key 绑定的 Team ID。使用 RAM 查找已有 Key 时用于限定 Team |
| `limit` | `int / None` | 非必填 | 省略时由服务决定。传入整数时按原值发送，包括 0 和负数 |
| `next_token` | `str / None` | 非必填 | 使用上一页返回的游标 |
| `request_timeout` | `float / None` | 非必填 | 本次请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加业务请求头 |

**出参**　`AvailableResourcePage`。

| 出参字段 | 类型 | 含义 |
| --- | --- | --- |
| `page.items` | `list[dict[str, Any]]` | 网关返回的每条记录，保留原字段名及值 |
| `page.next_token` | `str / None` | 响应中的续页游标。缺省或空串表示已结束 |
| `page.api_metadata` | `ApiMetadata` | 本次 HTTP 状态、请求 ID 和公共响应头 |

从 `page.api_metadata.request_id` 取得本次请求 ID。每项的 `templateID` 可用于启动实例。杭州回包还提供了 `aliases`、`names`、`public`、`cpuCount`、`memoryMB`、`diskSizeMB`、`buildID`、`buildStatus`、`buildCount`、`spawnCount`、`envdVersion`、`createdAt`、`updatedAt`、`lastSpawnedAt`、`createdBy`、`accountID`、`userID`。请按字段是否存在读取。

**调用及输出**

```python
page = client.Template.list_available(team_id=team_id, limit=1)
print(len(page.items), bool(page.next_token), page.api_metadata.status_code)
```

在杭州运行该示例得到以下输出。

```text
1 True 200
```

创建多档后，可从同一次返回取出每档的真实 ID。创建时可用 `AGENT_SANDBOX_TEMPLATE_PROFILES` 替换内置三档，`runtime_config` 中填写的默认档始终保留。[自定义规格](template-profiles.md#自定义规格) · [调用和实际返回](template-profiles.md#调用和实际返回)

### `Template.exists`

按模板名称查看别名是否存在。模板别名和构建标签由地域 Team Key 网关管理。可在 `AgentSandbox` 上指定该 Team 的 Key，或用具有读取权限的 RAM 凭据查找已有 Key。用 `client.with_options(...)` 设置该次调用的网关、身份、代理、超时、日志等选项。异步调用例如 `await client.AsyncTemplate.exists(name, team_id=team_id)`。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 模板在地域目录中的别名，可以包含命名空间 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`bool`。已存在返回 `True`，别名查询返回 404 时为 `False`。仅别名查询本身返回 403 时按 E2B 规则为 `True`。读取凭据失败会抛异常。布尔值不携带成功请求 ID，有服务错误时可从 `CloudApiError.request_id` 读取。


**调用及输出**

```python
print(client.Template.exists(alias, team_id=team_id))
```

杭州已有别名的查询输出如下。

```text
True
```

### `Template.alias_exists`

按别名执行与 `Template.exists` 相同的查询。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `alias` | `str` | 必填 | 模板在地域目录中的别名，可以包含命名空间 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`bool`。已存在返回 `True`，别名查询返回 404 时为 `False`。仅别名查询本身返回 403 时按 E2B 规则为 `True`。读取凭据失败会抛异常。布尔值不携带成功请求 ID，有服务错误时可从 `CloudApiError.request_id` 读取。


**调用及输出**

```python
print(client.Template.alias_exists(alias, team_id=team_id))
```

杭州已有别名的查询输出如下。

```text
True
```

### `Template.get_tags`

取得模板的构建标签。用 `list_available` 可找到实际的模板 ID 或名称。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID 或地域目录支持的名称 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`TemplateTagsResult`。每项保留服务返回的字典，额外键也可读取。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.items` | `list[dict[str, Any]]` | 必返 | 该模板的构建标签列表，可为空 |
| `result.items[i]["tag"]` | `str` | 必返 | 构建标签名 |
| `result.items[i]["buildID"]` | `str` | 必返 | 对应的构建 ID |
| `result.items[i]["createdAt"]` | `str` | 必返 | 服务返回的创建时间字符串 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次 HTTP 请求的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 本次 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由没有外层信封字段，映射为空 |

**调用及输出**

```python
result = client.Template.get_tags(template_id, team_id=team_id)
print(len(result.items), result.api_metadata.status_code, bool(result.api_metadata.request_id))
```

杭州测试模板的同次调用输出如下。

```text
1 200 True
```

### `Template.get_build_status`

用模板与构建的两个 ID 读取对应构建。两个值可以从 `Template.list_available(...).items` 的 `templateID`、`buildID` 取得。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID 或地域目录支持的名称 |
| `build_id` | `str` | 必填 | 该模板的构建 ID |
| `logs_offset` | `int / None` | 非必填 | 构建日志偏移。省略沿用服务默认值，0 发给服务 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`TemplateBuildStatusResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template_id` | `str` | 必返 | 服务返回的模板 ID |
| `result.build_id` | `str` | 必返 | 本次查询的构建 ID |
| `result.status` | `str` | 必返 | 构建状态 |
| `result.logs` | `list[str]` | 必返 | 服务返回的文本日志列表 |
| `result.log_entries` | `list[dict[str, Any]]` | 必返 | 结构化日志条目，保留原字段 |
| `result.reason` | `dict[str, Any] / None` | 可缺 | 构建状态原因。省略时为 UNSET |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 其他返回字段 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次 HTTP 请求的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 本次 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由没有外层信封字段，映射为空 |

**调用及输出**

```python
result = client.Template.get_build_status(template_id, build_id, team_id=team_id, logs_offset=0)
print(result.status, len(result.log_entries), result.api_metadata.status_code, bool(result.api_metadata.request_id))
```

杭州一次已就绪构建的查询输出如下。

```text
ready 3 200 True
```

### `Template.assign_tags`

给已有构建指定一个或多个标签。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `target_name` | `str` | 必填 | 指向已有构建的模板名，例如 name:tag |
| `tags` | `str / list[str]` | 必填 | 本次要添加的标签，列表保持原顺序 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`AssignedTemplateTags`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.build_id` | `str` | 必返 | 服务为该次变更返回的构建 ID |
| `result.tags` | `list[str]` | 必返 | 服务返回的标签 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 其他返回字段 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次 HTTP 请求的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 本次 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由没有外层信封字段，映射为空 |

**调用及输出**

```python
result = client.Template.assign_tags(target_name, "review", team_id=team_id)
print(result.api_metadata.status_code, bool(result.api_metadata.request_id))
```

杭州的同步和异步调用均得到下列回执。返回标签含传入值，构建 ID 与目标构建相同。该次随后最多三次查询尚未列出新增标签。

```text
201 True
```

### `Template.remove_tags`

移除调用方指定的构建标签。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 地域目录中的模板名 |
| `tags` | `str / list[str]` | 必填 | 要移除的一个或多个标签 |
| `team_id` | `str` | 必填 | 执行本次操作的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次 HTTP 请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次请求的附加业务头 |

**出参**　`OperationSuccessResult`。成功响应无业务字段。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str / None` | 可缺 | 空响应为 None |
| `result.message` | `str / None` | 可缺 | 空响应为 None |
| `result.request_id` | `str / None` | 可缺 | 服务返回的请求 ID |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 空响应为空映射 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次 HTTP 请求的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 本次 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由没有外层信封字段，映射为空 |

**调用及输出**

```python
result = client.Template.remove_tags(name, ["review"], team_id=team_id)
print(result.api_metadata.status_code, bool(result.api_metadata.request_id))
```

杭州的同步和异步调用均得到下列回执，随后读取的标签清单中没有被移除的标签。

```text
204 True
```

### `Template.build`

提交配方并等待构建。服务返回 ready 且日志已读取完时返回结果。回调接收提交阶段的消息和服务的结构化日志。若服务报告 error，异常保留原因及该次状态查询的请求 ID。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template` | `FinalTemplateRecipe / e2b 模板配方` | 必填 | 用 `client.Template()` 构造配方，也可传入固定版 E2B 配方。提交配方中的镜像、步骤、启动命令和就绪命令 |
| `name` | `str / None` | 非必填 | 模板名称，支持 name:tag。与 alias 至少填写一项 |
| `alias` | `str / None` | 非必填 | 旧名称参数。两项都有值时使用 name |
| `tags` | `list[str] / None` | 非必填 | 要指定的构建标签。空列表按原值提交 |
| `cpu_count` | `int / None` | 非必填 | 构建模板的 CPU 核数 |
| `memory_mb` | `int / None` | 非必填 | 内存大小，单位 MiB |
| `min_free_disk_mb` | `int / None` | 非必填 | 构建后请求的最小可用磁盘空间，单位 MiB。传 0 时向服务发送 0 |
| `skip_cache` | `bool` | 非必填 | 跳过构建缓存，默认 False |
| `on_build_logs` | `Callable[[LogEntry], None] / None` | 非必填 | 每次回调可读 timestamp、level、message |
| `team_id` | `str` | 必填 | 执行构建的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 每笔 HTTP 请求的超时秒数。文件上传单独缺省为 1 小时 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 发往地域控制网关的附加 HTTP 请求头 |

**出参**　`TemplateBuildResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template_id` | `str` | 必返 | 申请构建时返回的模板 ID |
| `result.build_id` | `str` | 必返 | 申请构建时返回的构建 ID |
| `result.name` | `str` | 必返 | 本次提交的模板名称 |
| `result.alias` | `str` | 必返 | 本次提交的名称，与 name 相同 |
| `result.tags` | `list[str]` | 必返 | 网关回复的构建标签 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 申请构建回包的其他字段，包括服务实际返回的 names、aliases 和 public |
| `result.request_metadata` | `ApiMetadata` | 必返 | 第一次 POST 申请构建的响应信息。通过 request_id、status_code、headers 读取 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 第二次 POST 启动构建的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 启动请求的 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 启动请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由无外层信封时为空 |

**调用及输出**

```python
recipe = client.Template().from_image(image)
result = client.Template.build(recipe, name, team_id=team_id)
print(result.request_metadata.status_code, result.api_metadata.status_code,
      bool(result.template_id), bool(result.build_id), bool(result.api_metadata.request_id))
```

杭州的一次普通镜像配方构建输出如下。同步和异步调用均在 4.5 秒后返回，之后按两个 ID 查询得到 ready 和 6 条结构化日志。

```text
202 202 True True True
```

带文件的配方会向地域服务查询文件缓存。需要上传时，SDK 仅向指定地址递交文件归档和服务签发的上传请求头。启动请求或状态查询失败后，可从 `CloudApiError.template_id`、`build_id` 取得已分配的 ID，并用 `request_id` 查询失败的请求。在杭州，带 COPY 步骤的配方曾命中缓存，随后启动返回 400 和服务消息 “steps are not supported without steps-to-start-command”。

### `Template.build_in_background`

依次申请构建并提交配方。服务接受启动请求后立即返回两个 ID。需要后续状态时调用 get_build_status。后台模式的日志回调接收提交阶段的消息。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template` | `FinalTemplateRecipe / e2b 模板配方` | 必填 | 用 `client.Template()` 构造配方，也可传入固定版 E2B 配方。提交配方中的镜像、步骤、启动命令和就绪命令 |
| `name` | `str / None` | 非必填 | 模板名称，支持 name:tag。与 alias 至少填写一项 |
| `alias` | `str / None` | 非必填 | 旧名称参数。两项都有值时使用 name |
| `tags` | `list[str] / None` | 非必填 | 要指定的构建标签。空列表按原值提交 |
| `cpu_count` | `int / None` | 非必填 | 构建模板的 CPU 核数 |
| `memory_mb` | `int / None` | 非必填 | 内存大小，单位 MiB |
| `min_free_disk_mb` | `int / None` | 非必填 | 构建后请求的最小可用磁盘空间，单位 MiB。传 0 时向服务发送 0 |
| `skip_cache` | `bool` | 非必填 | 跳过构建缓存，默认 False |
| `on_build_logs` | `Callable[[LogEntry], None] / None` | 非必填 | 每次回调可读 timestamp、level、message |
| `team_id` | `str` | 必填 | 执行构建的 Team ID |
| `request_timeout` | `float / None` | 非必填 | 每笔 HTTP 请求的超时秒数。文件上传单独缺省为 1 小时 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 发往地域控制网关的附加 HTTP 请求头 |

**出参**　`TemplateBuildResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template_id` | `str` | 必返 | 申请构建时返回的模板 ID |
| `result.build_id` | `str` | 必返 | 申请构建时返回的构建 ID |
| `result.name` | `str` | 必返 | 本次提交的模板名称 |
| `result.alias` | `str` | 必返 | 本次提交的名称，与 name 相同 |
| `result.tags` | `list[str]` | 必返 | 网关回复的构建标签 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 申请构建回包的其他字段，包括服务实际返回的 names、aliases 和 public |
| `result.request_metadata` | `ApiMetadata` | 必返 | 第一次 POST 申请构建的响应信息。通过 request_id、status_code、headers 读取 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 第二次 POST 启动构建的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | 启动请求的 HTTP 状态码 |
| `result.api_metadata.request_id` | `str` | 可缺 | 启动请求 ID |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 可公开的响应头 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 该路由无外层信封时为空 |

**调用及输出**

```python
recipe = client.Template().from_image(image)
result = client.Template.build_in_background(recipe, name, team_id=team_id)
print(result.request_metadata.status_code, result.api_metadata.status_code,
      bool(result.template_id), bool(result.build_id), bool(result.api_metadata.request_id))
```

杭州的一次普通镜像配方提交输出如下。同步和异步调用均在 0.6 秒后返回，随后按两个 ID 查询得到 building 和 2 条结构化日志。

```text
202 202 True True True
```

带文件的配方会向地域服务查询文件缓存。需要上传时，SDK 仅向指定地址递交文件归档和服务签发的上传请求头。启动请求或状态查询失败后，可从 `CloudApiError.template_id`、`build_id` 取得已分配的 ID，并用 `request_id` 查询失败的请求。在杭州，带 COPY 步骤的配方曾命中缓存，随后启动返回 400 和服务消息 “steps are not supported without steps-to-start-command”。

### `Template.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | Team 内唯一的模板名。多规格模板的名称以字母或数字开头，可含字母、数字、连字符和下划线。拼入规格后的云模板名最长 36 字符 |
| `team_id` | `str` | 非必填 | 单次创建普通模板或 Layer 时可省略，由服务选择账号的默认 Team。创建多规格模板需指定 Team。创建需要 `sandbox:CreateTemplate`，多规格还需 `sandbox:ListTemplates`，清理已建档需 `sandbox:DeleteTemplate` |
| `runtime_config` | `TemplateRuntimeConfig / None` | 非必填 | 普通模板同时传 CPU 和内存时，该规格为默认档。两项都省略或只填一项时，SDK 只提交一次创建请求，只发送已填的规格字段。Layer 可省略运行配置，也可显式提交代际、VPC 绑定等已填的字段 |
| `runtime_config["cpu"]` | `int` 或 `float` | 非必填 | vCPU 核数。单次创建可指定 `0.1` 或 `2.5` 等数值，由服务决定可用规格。创建普通多规格模板时须填写正整核 |
| `runtime_config["memory_size"]` | `int` | 非必填 | 内存容量（MB），例如 `8192`。单次创建按 32 位整数提交，多规格模板的内存须为正整数 |
| `runtime_config["sandbox_config"]["generation"]` | `int` | 非必填 | 实例代际，1 表示一代，2 表示二代。普通模板省略时 SDK 使用第二代。Layer 省略时不发送代际。 |
| `build_config` | `TemplateBuildConfig / LayerTemplateBuildConfig / FinalTemplateRecipe` | 非必填 | 普通模板与 Layer 均可提交构建字典。可单独传源镜像设置、构建动作，或显式传空字典。普通模板也接受本地配方。 |
| `build_config["registry_type"]` | `str` | 非必填 | 源镜像仓库类型，可取 `oci`、`acr`、`acree`。 |
| `build_config["acr_instance_id"]` | `str` | 非必填 | 源 ACR 企业版实例 ID。创建时源类型为 `acree` 必填。SDK 原样提交显式传入的字符串，由服务校验实例 ID。 |
| `build_config["copy"]` | `TemplateImageCopyConfig` | 非必填 | 镜像复制目标。目标镜像、仓库凭据、TLS 和网络均独立于源仓库。 |
| `build_config["envd_inject"]["enabled"]` | `bool` | 必填 | 仅在填写 `envd_inject` 时必填。是否请求注入 envd，可显式传 `False` |
| `resource_tags` | `list[CreateTemplateResourceTagsItem]` | 非必填 | 多规格模板最多 18 个自定义标签，`abx-profile-set`、`abx-profile-sizes` 为保留键 |
| `template_type` | `'default' / 'layer'` | 非必填 | 默认 `"default"`，创建普通模板。传 `"layer"` 创建 Layer 模板，账号未开通 Layer 时返回 403 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `TemplateRuntimeConfig` | `cpu: int / float`、`memory_size: int`（MB）、`disk_size: int`（MB，32 位整数）、`allow_internet_access: bool`、`egress_vpc_config: CreateTemplateVPCConfigOptions`、`allowed_vpcs: list[str] / None`、`sandbox_config: TemplateGenerationConfigOptions`、`log_config: CreateTemplateLogConfigOptions` |
| `TemplateGenerationConfigOptions` | `generation: int` |
| `TemplateEnvdInjectCreateConfigOptions` | `enabled*: bool` |
| `CreateTemplateVPCConfigOptions` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]`、`role: str` |
| `CreateTemplateLogConfigOptions` | `project: str`、`logstore: str` |
| `TemplateBuildConfig` | `image: str`、`vpc_config: CreateTemplateBuildNetworkConfigOptions`、`registry_config: CreateTemplateRegistryConfigOptions`、`os_type: str`、`start_command: str`、`ready_command: str`、`steps: list[TemplateBuildStepOptions]`、`install_storage_clients: bool`、`registry_type: str`、`acr_instance_id: str`、`envd_inject: TemplateEnvdInjectCreateConfigOptions`、`copy: TemplateImageCopyConfig` |
| `CreateTemplateBuildNetworkConfigOptions` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |
| `CreateTemplateRegistryConfigOptions` | `auth_config: CreateTemplateRegistryAuthConfigOptions`、`cert_config: CreateTemplateRegistryCertConfigOptions` |
| `CreateTemplateRegistryAuthConfigOptions` | `user_name: str`、`password: str` |
| `CreateTemplateRegistryCertConfigOptions` | `insecure: bool` |
| `TemplateBuildStepOptions` | `type: 'USER' / 'WORKDIR' / 'ENV' / 'RUN'`、`args: list[str]` |
| `TemplateImageCopyConfig` | `enabled*: bool`（关闭复制传 `False`）、`image: str`（目标地址，省略时由服务派生标签）、`registry_type: str`（`oci`、`acr`、`acree`）、`acr_instance_id: str`（目标 ACR 企业版实例 ID）、`registry_config: TemplateCopyRegistryConfig` |
| `TemplateCopyRegistryConfig` | `auth_config: CreateTemplateRegistryAuthConfigOptions`（目标仓库用户名和密码）、`cert_config: CreateTemplateRegistryCertConfigOptions`（TLS）、`network_config: CreateTemplateBuildNetworkConfigOptions`（目标 VPC、交换机和安全组） |
| `LayerTemplateBuildConfig` | `image: str`、`vpc_config: LayerTemplateBuildConfigVpcConfig`、`registry_config: LayerTemplateBuildConfigRegistryConfig`、`os_type: str`、`start_command: str`、`ready_command: str`、`steps: list[TemplateBuildStepOptions]`、`install_storage_clients: bool`、`registry_type: str`、`acr_instance_id: str`、`envd_inject: TemplateEnvdInjectCreateConfigOptions`、`copy: TemplateImageCopyConfig` |
| `LayerTemplateBuildConfigRegistryConfig` | `auth_config: LayerTemplateBuildConfigRegistryConfigAuthConfig`、`cert_config: CreateTemplateRegistryCertConfigOptions` |
| `LayerTemplateBuildConfigRegistryConfigAuthConfig` | `user_name: str`、`password: str` |
| `LayerTemplateBuildConfigVpcConfig` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |
| `CreateTemplateResourceTagsItem` | `tag_key: str`、`tag_value: str` |


省略构建配置或仅提供源镜像时，服务根据源镜像决定构建流程。传入 `build_config={}` 会向服务提交一个空的构建动作对象。`copy`、`envd_inject` 和 `install_storage_clients` 可单独或一起提交，显式的 `False` 会保留。步骤会按原顺序发送；SDK 保留省略的字段和空参数数组。架构、运行时代际、镜像、命令及步骤是否能成功构建由服务判定。提交后可用 `Template.get_info` 查构建状态和错误原因。

本版在提交请求前拒绝 `client_token`。

**出参**　`TemplateCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template` | `TemplateInfo` | 必返 | 模板信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.template_writes` | `tuple[TemplateWriteReceipt, ...]` | 多规格写入有回执时 | 每条包含 `action`、已取得的 `template_id`、服务返回的 `request_id` 和 `status_code`。部分失败从 `TemplateOperationError.template_writes` 读取 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。默认档是创建时填写的 CPU 和内存对应的那一档，不是最小规格。 |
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
| `result.template.profiles` | `list[TemplateProfileInfo]` | 多规格模板返回 | 本次成功创建的各档，默认档排第一。 |
| `result.template.profiles[i].cpu` | `int` | 必返 | CPU 核数。 |
| `result.template.profiles[i].memory_size` | `int` | 必返 | 内存 MB。 |
| `result.template.profiles[i].cloud_name` | `str` | 必返 | 该档的云模板名。 |
| `result.template.profiles[i].template_id` | `str` | 必返 | 本次创建该档返回的真实 ID。 |
| `result.template.profiles[i].status` | `PublicTemplateStatusInfo` | 为 `UNSET` | 构建状态由 `Template.get_info` 返回。 |

去重后共 10 档时，默认档取得 ID 后提交其余 9 档。创建成功后可读取各档 ID，构建状态用 `Template.get_info` 查询。任一档创建失败，整次调用失败。服务明确拒绝默认档时，SDK 抛出原错误。默认档创建结果无法确认或其他档创建失败时，SDK 抛出 `TemplateOperationError`。如果取得了默认档的 ID，可读 `exc.template_id`。 需要核对资源时，`exc.remaining_template_ids` 是可能仍在的 ID，`exc.failed_template_id`、`exc.missing_sizes`、`exc.creation_marker` 分别是已知失败目标、未查到的规格和本次创建标记。`exc.causes` 和 `exc.request_ids` 保留底层错误和已有请求 ID。

模板对象 `result.template` 可读取 `api_metadata`（响应信息）和 `extra_fields`（附加字段）。

**创建使用 OCI 源镜像的普通模板**

用本地域可拉取的镜像地址替换 `image`。本次创建关闭了镜像复制。示例读取响应状态、模板 ID 和请求 ID。

**调用**

```python
from uuid import uuid4

name = "sdkrev" + uuid4().hex[:12]
result = client.Template.create(
    team_id=team_id,
    name=name,
    build_config={
        "image": image, "registry_type": "oci", "os_type": "linux-amd64",
        "copy": {"enabled": False},
    },
    resource_tags=[{"tag_key": "sdk-review", "tag_value": name}],
    request_timeout=18,
)
print(result.api_metadata.status_code, isinstance(result.template.template_id, str),
      isinstance(result.api_metadata.request_id, str))
```

**实际输出**

```text
200 True True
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

### `Template.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 要查询普通模板和 Layer 的 Team ID。需要 `sandbox:ListTemplates` 权限 |
| `prefix` | `str` | 非必填 | 按创建模板时填写的名称前缀筛选，区分大小写。省略或传 `""` 时保留符合其他条件的全部模板。手动翻页时沿用相同的前缀、标签和每页条数 |
| `max_results` | `int` | 非必填 | 服务本页返回的物理模板数，1 至 100，省略时采用服务默认值。多规格模板按可见的默认档占一项，显示创建时的名称；合并后本页条数可能少于 `max_results`，也可能为空 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记 |
| `resource_tags` | `list[ListTemplatesResourceTagsItem]` | 非必填 | 标签筛选，例如 `[{"tag_key": "stage", "tag_value": "dev"}]`。多规格模板须各档均可见且都匹配。每项的 `tag_key`、`tag_value` 均非必填 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

例如 `max_results=10`，合并后连续三页可能分别有 10、5、8 个模板。当前页也可能为空。继续读取，直到 `pages.has_next` 为 `False`。

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `ListTemplatesResourceTagsItem` | `tag_key: str`、`tag_value: str` |

**出参**　同步返回 `CloudPaginator[TemplateInfo, TemplatePage]`，异步返回 `AsyncCloudPaginator[TemplateInfo, TemplatePage]`。

<a id="preview-control-page-template"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `TemplatePage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `TemplatePage` | 发生分页错误时 | 发生错误的那一页。 |
| `pages.pagination_error.request_id` | `str` | 可缺 | 发生分页错误的那一页的请求 ID |

调用 `pages.next_items()`（异步加 `await`）返回 `list[TemplateInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。每次取页只读取一页服务结果，不为凑满 `max_results` 额外补页。按前缀查询时，分页器先查普通模板，再查匹配公开名称的多规格模板。只要 `pages.has_next` 为 `True` 就继续读取，包括当前页为空的情况。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.templates` | `list[TemplateInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.max_results` | `int` | 可缺 | 服务返回的物理模板页上限，服务省略时为 `UNSET`。合并后的实际条数用 `len(page.templates)` 读取。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `TemplateInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。默认档是创建时填写的规格，不是最小规格。 |
| `item.name` | `str` | 可缺 | 模板名称。 |
| `item.team_id` | `str` | 必返 | 模板所属的 Team ID。 |
| `item.team_name` | `str` | 可缺 | 模板所属的 Team 名称。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 可缺 | 资源标签。 |
| `item.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |
| `item.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 普通模板可返回，Layer 始终为 `UNSET` | 模板的资源与网络配置。 |
| `item.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 镜像及构建配置。 |
| `item.created_time` | `str` | 可缺 | 创建时间。 |
| `item.status` | `PublicTemplateStatusInfo` | 可缺 | 构建状态和失败原因。 |
| `item.template_type` | `str` | 可缺 | 模板类型，`default` 表示普通模板，`layer` 表示 Layer。 |
| `item.profiles` | `list[TemplateProfileInfo]` | 为 `UNSET` | 用 `Template.get_info` 查询所有规格。 |
| `item.runtime_config.cpu` | `int` 或 `float` | 可缺 | 模板配置的 vCPU 核数。 |
| `item.runtime_config.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `item.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `item.runtime_config.sandbox_config.generation` | `int` | 可缺 | 服务返回的实例代际 |
| `item.runtime_config.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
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
| `item.build_config.acr_instance_id` | `str` | 可缺 | 服务返回的源 ACR 企业版实例 ID。 |
| `item.build_config.envd_inject` | `TemplateEnvdInjectConfigInfo` | 可缺 | 读取此模板的 envd 注入配置。 |
| `item.build_config.envd_inject.enabled` | `bool` | 可缺 | 是否启用 envd 注入 |
| `item.build_config.copy` | `TemplateImageCopyStatusInfo` | 可缺 | 读取镜像复制配置与目标镜像信息。 |
| `item.build_config.copy.enabled` | `bool` | 可缺 | 是否启用镜像复制 |
| `item.build_config.copy.image` | `str` | 可缺 | 目标镜像地址 |
| `item.build_config.copy.registry_type` | `str` | 可缺 | 目标仓库类型 |
| `item.build_config.copy.acr_instance_id` | `str` | 可缺 | 目标 ACR 企业版实例 ID |
| `item.build_config.start_command` | `str` | 可缺 | 启动命令。 |
| `item.build_config.ready_command` | `str` | 可缺 | 就绪检查命令。 |
| `item.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按执行顺序排列的构建步骤。 |
| `item.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端。 |
| `item.build_config.network_config.vpc_id` | `str` | 可缺 | 构建网络的 VPC ID。 |
| `item.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID。 |
| `item.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.build_config.steps[i].type` | `str` | 可缺 | 构建指令类型，如 `RUN`、`ENV`、`USER`、`WORKDIR`。 |
| `item.build_config.steps[i].args` | `list[str]` | 可缺 | 按原顺序排列的指令参数。 |
| `item.status.state` | `str` | 可缺 | `building` 构建中，`ready` 已就绪，`updating` 更新中，`updateFailed` 更新失败，`error` 构建失败。 |
| `item.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 失败原因。 |
| `item.status.finished_at` | `str` | 可缺 | 构建或更新的完成时间。 |
| `item.status.reason.message` | `str` | 可缺 | 错误说明。 |
| `item.status.reason.step` | `str` | 可缺 | 出错的步骤。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

**调用**

```python
items = client.Template.list(team_id=team_id, max_results=2).next_items()
print([{"template_id": t.template_id, "name": t.name} for t in items])
```

**实际输出**

```text
[{'template_id': '<template-id-1>', 'name': '<template-name-1>'}, {'template_id': '<template-id-2>', 'name': '<template-name-2>'}]
```

要查看以 `e2` 开头的模板及其构建状态，可遍历分页器。下例中的模板名已脱敏。

```python
pages = client.Template.list(team_id=team_id, prefix="e2", max_results=1)
while pages.has_next:
    for template in pages.next_items():
        print(template.name, template.status.state, pages.last_metadata.status_code)
```

```text
<template-name> ready 200
```

### `Template.get_info`

`result.template.template_id` 是创建时指定的默认规格的真实 ID。`result.template.profiles[i].template_id` 和 `.status` 属于第 i 档。各档都为 `ready` 才表示全部构建就绪。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 普通模板或 Layer 模板的 ID。查询需要 `sandbox:GetTemplate`。两档及以上可传其中任一档的 ID，还需 `sandbox:ListTemplates`。已删除的 ID 返回 404 |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TemplateGetResult`。

<a id="preview-control-template"></a>
<a id="preview-control-template-config"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template.template_id` | `str` | 必返 | 单规格模板的 ID，或多规格模板默认档的 ID。默认档是创建时填写的 CPU 和内存对应的那一档，不是最小规格。 |
| `result.template.name` | `str` | 可缺 | 模板名称。 |
| `result.template.team_id` | `str` | 必返 | 模板所属的 Team ID。 |
| `result.template.team_name` | `str` | 可缺 | 模板所属的 Team 名称。 |
| `result.template.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 可缺 | 资源标签。 |
| `result.template.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `result.template.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 普通模板可返回，Layer 始终为 `UNSET` | 模板的资源与网络配置。 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 镜像及构建配置。 |
| `result.template.created_time` | `str` | 可缺 | 创建时间。 |
| `result.template.status` | `PublicTemplateStatusInfo` | 可缺 | 构建状态和失败原因。 |
| `result.template.template_type` | `str` | 可缺 | 模板类型，`default` 表示普通模板，`layer` 表示 Layer。 |
| `result.template.profiles` | `list[TemplateProfileInfo]` | 多规格模板返回 | 第一项为创建时的默认档。创建时声明的某一档当前查不到时，本次查询抛出 `TemplateOperationError`，不返回不完整详情。 |
| `result.template.profiles[i].cloud_name` | `str` | 必返 | 这一档在控制台显示的名称。 |
| `result.template.profiles[i].cpu` | `int` | 必返 | vCPU 核数。 |
| `result.template.profiles[i].memory_size` | `int` | 必返 | 内存容量，单位 MB。 |
| `result.template.profiles[i].template_id` | `str` | 必返 | 该档自己的真实模板 ID。 |
| `result.template.profiles[i].status` | `PublicTemplateStatusInfo` | 可缺 | 这一档的构建状态。服务未返回状态时为 `UNSET`。构建状态为 `error` 时，查询仍成功返回该状态。 |
| `result.template.profiles[i].status.state` | `str` | 可缺 | `building`、`ready`、`error`、`updating` 或 `updateFailed`。 |
| `result.template.profiles[i].status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 构建出错的步骤和说明。 |
| `result.template.profiles[i].status.reason.step` | `str` | 可缺 | 步骤。 |
| `result.template.profiles[i].status.reason.message` | `str` | 可缺 | 原因。 |
| `result.template.profiles[i].status.finished_at` | `str` | 可缺 | 构建结束时间。 |
| `result.template.runtime_config.cpu` | `int` 或 `float` | 可缺 | 模板配置的 vCPU 核数。 |
| `result.template.runtime_config.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `result.template.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `result.template.runtime_config.sandbox_config.generation` | `int` | 可缺 | 服务返回的实例代际 |
| `result.template.runtime_config.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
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
| `result.template.build_config.acr_instance_id` | `str` | 可缺 | 服务返回的源 ACR 企业版实例 ID。 |
| `result.template.build_config.envd_inject` | `TemplateEnvdInjectConfigInfo` | 可缺 | 读取此模板的 envd 注入配置。 |
| `result.template.build_config.envd_inject.enabled` | `bool` | 可缺 | 是否启用 envd 注入 |
| `result.template.build_config.copy` | `TemplateImageCopyStatusInfo` | 可缺 | 读取镜像复制配置与目标镜像信息。 |
| `result.template.build_config.copy.enabled` | `bool` | 可缺 | 是否启用镜像复制 |
| `result.template.build_config.copy.image` | `str` | 可缺 | 目标镜像地址 |
| `result.template.build_config.copy.registry_type` | `str` | 可缺 | 目标仓库类型 |
| `result.template.build_config.copy.acr_instance_id` | `str` | 可缺 | 目标 ACR 企业版实例 ID |
| `result.template.build_config.start_command` | `str` | 可缺 | 启动命令。 |
| `result.template.build_config.ready_command` | `str` | 可缺 | 就绪检查命令。 |
| `result.template.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按执行顺序排列的构建步骤。 |
| `result.template.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端。 |
| `result.template.build_config.network_config.vpc_id` | `str` | 可缺 | 构建网络的 VPC ID。 |
| `result.template.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID。 |
| `result.template.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.template.build_config.steps[i].type` | `str` | 可缺 | 构建指令类型，如 `RUN`、`ENV`、`USER`、`WORKDIR`。 |
| `result.template.build_config.steps[i].args` | `list[str]` | 可缺 | 按原顺序排列的指令参数。 |
| `result.template.status.state` | `str` | 可缺 | `building` 构建中，`ready` 已就绪，`updating` 更新中，`updateFailed` 更新失败，`error` 构建失败。 |
| `result.template.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 失败原因。 |
| `result.template.status.finished_at` | `str` | 可缺 | 构建或更新的完成时间。 |
| `result.template.status.reason.message` | `str` | 可缺 | 错误说明。 |
| `result.template.status.reason.step` | `str` | 可缺 | 出错的步骤。 |

模板对象 `result.template` 可读取 `api_metadata`（响应信息）和 `extra_fields`（附加字段）。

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

### `Template.update`

**入参**

运行配置、构建配置和 `qos` 可以单独提交，也可合并更新。对 Layer 调用更新时，服务返回本次写入结果或错误。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 普通模板 ID。多规格可传其中任一档的 ID 更新所有档。固定规格需要 `sandbox:GetTemplate`、`sandbox:UpdateTemplate`，两档及以上还需 `sandbox:ListTemplates` |
| `team_id` | `str` | 必填 | Team ID |
| `physical_only` | `bool` | 非必填 | 默认 `False`，按多规格模板处理。传 `True` 直接对指定云模板 ID 执行一次 `sandbox:UpdateTemplate`，只需该写权限 |
| `runtime_config` | `TemplateRuntimeUpdateConfig` | 非必填 | 只传要修改的字段，其余保留原值。`allowed_vpcs=None` 或省略时保留原有绑定，空列表清除绑定，也可传 VPC ID 列表 |
| `runtime_config["cpu"]` | `int` 或 `float` | 非必填 | 新的 vCPU 核数。对未使用规格清单创建的模板，`0.1` 或 `2.5` 等数值按原值提交，由服务决定可用规格 |
| `runtime_config["memory_size"]` | `int` | 非必填 | 新的内存容量（MB），例如 `8192`。对未使用规格清单创建的模板，按 32 位整数提交 |
| `runtime_config["sandbox_config"]["generation"]` | `int` | 非必填 | 普通模板的实例代际，1 表示一代，2 表示二代。省略时保持原有代际。 |
| `build_config` | `TemplateBuildUpdateConfig` | 非必填 | 可单独或组合提交源镜像设置和各构建动作。显式 `{}`、`copy={}`、`envd_inject={}` 和布尔 `False` 均按原值提交。整项和内部字段均不接受 `None` |
| `build_config["registry_type"]` | `str` | 非必填 | 源镜像仓库类型，可取 `oci`、`acr`、`acree`。 |
| `build_config["acr_instance_id"]` | `str` | 非必填 | 要更新的源 ACR 企业版实例 ID。可以单独更新仓库类型或实例 ID。 |
| `build_config["os_type"]` | `str` | 非必填 | 要更新的操作系统类型，例如 `linux-amd64`。 |
| `build_config["copy"]` | `TemplateImageCopyUpdateConfig` | 非必填 | 镜像复制目标。目标镜像、仓库凭据、TLS 和网络均独立于源仓库。 |
| `build_config["envd_inject"]["enabled"]` | `bool` | 非必填 | 是否请求注入 envd，可显式传 `False` |
| `qos` | `str` | 非必填 | 模板订阅计划，可填 `eco`、`std`、`pro`。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `TemplateRuntimeUpdateConfig` | `cpu: int / float`、`memory_size: int`（MB）、`disk_size: int`（MB，32 位整数）、`allow_internet_access: bool`、`egress_vpc_config: PublicUpdateTemplateVPCConfigOptions`、`allowed_vpcs: list[str] / None`、`sandbox_config: TemplateGenerationConfigOptions`、`log_config: PublicUpdateTemplateLogConfigOptions` |
| `TemplateGenerationConfigOptions` | `generation: int` |
| `TemplateEnvdInjectConfigOptions` | `enabled: bool` |
| `PublicUpdateTemplateVPCConfigOptions` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]`、`role: str` |
| `PublicUpdateTemplateLogConfigOptions` | `project: str`、`logstore: str` |
| `TemplateBuildUpdateConfig` | `image: str`、`network_config: PublicUpdateTemplateBuildNetworkConfigOptions`、`registry_config: PublicUpdateTemplateRegistryConfigOptions`、`start_command: str`、`ready_command: str`、`steps: list[TemplateBuildStepOptions]`、`install_storage_clients: bool`、`registry_type: str`、`acr_instance_id: str`、`os_type: str`、`envd_inject: TemplateEnvdInjectConfigOptions`、`copy: TemplateImageCopyUpdateConfig` |
| `PublicUpdateTemplateBuildNetworkConfigOptions` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |
| `PublicUpdateTemplateRegistryConfigOptions` | `auth_config: PublicUpdateTemplateRegistryAuthConfigOptions`、`cert_config: PublicUpdateTemplateRegistryCertConfigOptions` |
| `PublicUpdateTemplateRegistryAuthConfigOptions` | `user_name: str`、`password: str` |
| `PublicUpdateTemplateRegistryCertConfigOptions` | `insecure: bool` |
| `TemplateBuildStepOptions` | `type: 'USER' / 'WORKDIR' / 'ENV' / 'RUN'`、`args: list[str]` |
| `TemplateImageCopyUpdateConfig` | `enabled: bool`（关闭复制传 `False`）、`image: str`（要更新的目标地址）、`registry_type: str`（`oci`、`acr`、`acree`）、`acr_instance_id: str`（目标 ACR 企业版实例 ID）、`registry_config: TemplateCopyRegistryConfig` |
| `TemplateCopyRegistryConfig` | `auth_config: CreateTemplateRegistryAuthConfigOptions`（目标仓库用户名和密码）、`cert_config: CreateTemplateRegistryCertConfigOptions`（TLS）、`network_config: CreateTemplateBuildNetworkConfigOptions`（目标 VPC、交换机和安全组） |
| `CreateTemplateRegistryAuthConfigOptions` | `user_name: str`、`password: str` |
| `CreateTemplateRegistryCertConfigOptions` | `insecure: bool` |
| `CreateTemplateBuildNetworkConfigOptions` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |


**出参**　`TemplateUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.template` | `TemplateInfo` | 必返 | 模板信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.template_writes` | `tuple[TemplateWriteReceipt, ...]` | 多规格写入有回执时 | 每条包含 `action`、已取得的 `template_id`、服务返回的 `request_id` 和 `status_code`。部分失败从 `TemplateOperationError.template_writes` 读取 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `result.template.profiles` | `list[TemplateProfileInfo]` | 为 `UNSET` | 各档的 ID 和状态可用 `Template.get_info` 读取。 |

模板对象 `result.template` 可读取 `api_metadata`（响应信息）和 `extra_fields`（附加字段）。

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

**修改普通模板的镜像设置**

以下调用使用创建该模板时的源镜像地址，明确源仓库类型、系统类型和复制设置。

```python
updated = client.Template.update(
    template_id, team_id=team_id,
    build_config={
        "image": image, "registry_type": "oci", "os_type": "linux-amd64",
        "copy": {"enabled": False},
    },
    request_timeout=16,
)
print(updated.api_metadata.status_code, bool(updated.request_id))
```

**实际输出**

```text
200 True
```

同一模板只更新 `os_type="linux-amd64"` 时也返回了 HTTP 200。单独提交 `copy={"enabled": False}` 时，杭州服务返回 HTTP 400、业务码 `InvalidParameter`；可从 `CloudApiError.request_id` 取得该请求的 ID。

只操作已知的单个云模板 ID 时可用 `client.Template.update(template_id, team_id=team_id, physical_only=True, qos="std")`。

### `Template.delete`

单规格只删除传入的 ID。多规格可传其中任一档的 ID，SDK 删除同一次创建的各档，默认档最后删。默认模式在读取 ID 失败时抛出查询错误。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 要删除的模板 ID。需要 `sandbox:GetTemplate`、`sandbox:DeleteTemplate`，两档及以上还需 `sandbox:ListTemplates`。仍被引用的 Layer 可能无法删除 |
| `team_id` | `str` | 必填 | Team ID |
| `physical_only` | `bool` | 非必填 | 默认 `False`，按多规格模板处理。传 `True` 直接对指定云模板 ID 执行一次 `sandbox:DeleteTemplate`，只需该写权限 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`。单规格删除可返回空字典 `{}`。多规格删除成功时返回默认档的删除结果。只要有一档缺少删除确认，整次删除抛出 `TemplateOperationError`；已知默认档 ID 在 `exc.template_id`，原始错误在 `exc.__cause__`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.template_writes` | `tuple[TemplateWriteReceipt, ...]` | 多规格写入有回执时 | 每条包含 `action`、已取得的 `template_id`、服务返回的 `request_id` 和 `status_code`。部分失败从 `TemplateOperationError.template_writes` 读取 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务若返回正文中的 `success`、`httpStatusCode`，用 `result.extra_fields["success"]`、`result.extra_fields["httpStatusCode"]` 读取。 |

**调用**

```python
result = client.Template.delete(template_id, team_id=team_id)
print(type(result).__name__, {"code": result.code, "message": result.message})
```

**实际输出**

```text
OperationSuccessResult {'code': '200', 'message': 'success'}
```

只操作已知的单个云模板 ID 时可用 `client.Template.delete(template_id, team_id=team_id, physical_only=True)`。

## Team

### `Team.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | 名称 |
| `description` | `str` | 非必填 | 说明 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `qos` | `str` | 非必填 | 团队订阅计划，可填 `eco`、`std`、`pro`、`ent`。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |


**出参**　`TeamCreateResult`。

<a id="preview-control-team"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team.team_id` | `str` | 必返 | 团队 ID。 |
| `result.team.name` | `str` | 可缺 | 团队名称。 |
| `result.team.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.team.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `result.team.description` | `str` | 可缺 | 团队说明。 |
| `result.team.created_time` | `str` | 可缺 | 团队创建时间。 |
| `result.team.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `result.team.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `result.team.qos` | `str` | 可缺 | 团队套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | 名称 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `max_results` | `int` | 非必填 | 1 至 100，缺省由服务决定，当前为 10 |
| `page_number` | `int` | 非必填 | 服务页码，1 至 10000。和 `next_token` 选填一项。 |
| `next_token` | `str / None` | 非必填 | 下一页的页号字符串，如 `"2"`。也可直接指定 `"1"` 至 `"10000"`。分页器自动沿用本次筛选和每页条数。 |
| `qos` | `str` | 非必填 | 团队订阅计划，可填 `eco`、`std`、`pro`、`ent`。 连续翻页沿用相同值。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |


**出参**　同步返回 `CloudPaginator[TeamInfo, TeamPage]`，异步返回 `AsyncCloudPaginator[TeamInfo, TeamPage]`。

<a id="preview-control-page-team"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.teams` | `list[TeamInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 必返 | 服务返回的每页条数。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.total` | `int` | 必返 | 匹配查询的团队总数。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `TeamInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.team_id` | `str` | 可缺 | 团队 ID。 |
| `item.name` | `str` | 可缺 | 团队名称。 |
| `item.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `item.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `item.description` | `str` | 可缺 | 团队说明。 |
| `item.created_time` | `str` | 可缺 | 团队创建时间。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `item.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `item.qos` | `str` | 可缺 | 团队套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `item.read_only` | `bool` | 可缺 | 团队是否只读。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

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

用已查到的 Team 套餐筛选，下面打印 HTTP 状态码、本页条数、返回的套餐是否匹配、服务是否给出请求 ID。

```python
qos = client.Team.get_info(team_id=team_id).team.qos
pages = client.Team.list(qos=qos, max_results=1)
items = pages.next_items()
print(pages.last_metadata.status_code, len(items), items[0].qos == qos,
      isinstance(pages.last_metadata.request_id, str))
```

```text
200 1 True True
```

### `Team.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TeamGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team.team_id` | `str` | 必返 | 团队 ID。 |
| `result.team.name` | `str` | 可缺 | 团队名称。 |
| `result.team.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.team.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `result.team.description` | `str` | 可缺 | 团队说明。 |
| `result.team.created_time` | `str` | 可缺 | 团队创建时间。 |
| `result.team.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `result.team.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `result.team.qos` | `str` | 可缺 | 团队套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `description` | `str` | 非必填 | 说明 |
| `name` | `str` | 非必填 | 新的团队名称，仅允许改名的团队可修改 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `qos` | `str` | 非必填 | 团队订阅计划，可填 `eco`、`std`、`pro`、`ent`。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |


**出参**　`TeamUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team.team_id` | `str` | 必返 | 团队 ID。 |
| `result.team.name` | `str` | 可缺 | 团队名称。 |
| `result.team.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.team.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `result.team.description` | `str` | 可缺 | 团队说明。 |
| `result.team.created_time` | `str` | 可缺 | 团队创建时间。 |
| `result.team.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `result.team.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `result.team.qos` | `str` | 可缺 | 团队套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 要删除的 Team ID，请先清理 Team 下的资源 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 省略时使用账号默认 Team。 |
| `name` | `str` | 非必填 | 名称 |
| `expire_time` | `str` | 非必填 | 过期时间，UTC RFC 3339 |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions]` | 非必填 | 与 `ip_blacklist` 最多填写一个非空列表 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions]` | 非必填 | 与 `ip_whitelist` 最多填写一个非空列表 |
| `allowed_vpcs` | `list[str] / None` | 非必填 | 允许使用此 Key 的来源 VPC ID。省略、`None` 或 `[]` 均表示不限来源 VPC |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `ApiKeyIpRuleOptions` | `ip_address: str`、`description: str` |


**出参**　`ApiKeyCreateResult`。

<a id="preview-control-apikey"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 顶层 IP 规则在服务返回时可用 `result.api_metadata.envelope_fields["ipWhitelist"]`、`["ipBlacklist"]` 读取。对应键省略时不会写入映射。内层规则分别读 `result.api_key.ip_whitelist` 和 `result.api_key.ip_blacklist`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 本次签发的完整凭据。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 可缺 | 服务返回的 Key 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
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
result = client.ApiKey.create(team_id=team_id, name=key_name)
key = result.api_key
has_value = isinstance(key.api_key_value, str) and bool(key.api_key_value)
print(result.api_metadata.status_code, result.request_id, key.status, has_value)
```

**实际输出**

```text
200 <请求 ID> active True
```

### `ApiKey.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 省略时查询当前身份有权访问的资源。 |
| `name` | `str` | 非必填 | 名称 |
| `status` | `str` | 非必填 | 状态 |
| `max_results` | `int` | 非必填 | 每页 1 至 100 个 Key，缺省由服务决定，当前为 10 |
| `page_number` | `int` | 非必填 | 服务页码，1 至 10000。和 `next_token` 选填一项。 |
| `next_token` | `str / None` | 非必填 | 下一页的页号字符串，如 `"2"`。也可直接指定 `"1"` 至 `"10000"`。分页器自动沿用本次筛选和每页条数。 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `user_id` | `str` | 非必填 | 用户 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[ApiKeyInfo, ApiKeyPage]`，异步返回 `AsyncCloudPaginator[ApiKeyInfo, ApiKeyPage]`。

<a id="preview-control-page-apikey"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.api_keys` | `list[ApiKeyInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 必返 | 服务返回的每页条数。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `ApiKeyInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.api_key_id` | `str` | 可缺 | Key 资源 ID。 |
| `item.api_key_value` | `str` | 可缺 | 完整凭据。列表通常仅返回掩码。 |
| `item.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `item.name` | `str` | 可缺 | Key 名称。 |
| `item.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `item.user_id` | `str` | 可缺 | 用户 ID。 |
| `item.username` | `str` | 可缺 | 用户名。 |
| `item.created_time` | `str` | 可缺 | 创建时间。 |
| `item.expire_time` | `str` | 可缺 | 到期时间。 |
| `item.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `item.team_id` | `str` | 可缺 | 服务返回的所属 Team ID。 |
| `item.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `item.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `item.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `item.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `item.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `item.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `item.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `item.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `item.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `item.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 非必填 | 提供时核对 Team 归属。省略时直接使用 Key ID。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`ApiKeyGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 顶层 IP 规则在服务返回时可用 `result.api_metadata.envelope_fields["ipWhitelist"]`、`["ipBlacklist"]` 读取。对应键省略时不会写入映射。内层规则分别读 `result.api_key.ip_whitelist` 和 `result.api_key.ip_blacklist`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 完整凭据，能否读取取决于服务。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 可缺 | 服务返回的 Key 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 非必填 | 提供时核对 Team 归属。省略时直接使用 Key ID。 |
| `name` | `str` | 非必填 | 名称 |
| `status` | `str` | 非必填 | `active` 或 `inactive` |
| `expire_time` | `str` | 非必填 | 过期时间，UTC RFC 3339 |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions] / None` | 非必填 | IP 白名单。白名单和黑名单只能有一组非空。传列表时，省略黑名单或传 `None` 会清空黑名单 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions] / None` | 非必填 | IP 黑名单。传列表时，省略白名单或传 `None` 会清空白名单。两项都未传列表时保留原名单 |
| `allowed_vpcs` | `list[str] / None` | 非必填 | 来源 VPC ID 列表。省略或 `None` 保留原设置，`[]` 移除 VPC 限制 |
| `empty_body` | `bool` | 非必填 | 只传 `True` 会同时清空 IP 和 VPC 限制 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `ApiKeyIpRuleOptions` | `ip_address: str`、`description: str` |

**出参**　`ApiKeyUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 顶层 IP 规则在服务返回时可用 `result.api_metadata.envelope_fields["ipWhitelist"]`、`["ipBlacklist"]` 读取。对应键省略时不会写入映射。内层规则分别读 `result.api_key.ip_whitelist` 和 `result.api_key.ip_blacklist`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 完整凭据，能否读取取决于服务。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 可缺 | 服务返回的 Key 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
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
result = client.ApiKey.update(team_id=team_id, api_key_id=api_key_id, status="inactive")
print(result.api_metadata.status_code, result.request_id, result.api_key.status)
```

**实际输出**

```text
200 <请求 ID> inactive
```

### `ApiKey.reset`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 非必填 | 提供时核对 Team 归属。省略时直接使用 Key ID。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`ApiKeyResetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 顶层 IP 规则在服务返回时可用 `result.api_metadata.envelope_fields["ipWhitelist"]`、`["ipBlacklist"]` 读取。对应键省略时不会写入映射。内层规则分别读 `result.api_key.ip_whitelist` 和 `result.api_key.ip_blacklist`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 本次签发的完整凭据。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 可缺 | 服务返回的 Key 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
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
key = result.api_key
has_value = isinstance(key.api_key_value, str) and bool(key.api_key_value)
print(result.api_metadata.status_code, result.request_id, key.api_key_id == api_key_id, has_value)
```

**实际输出**

```text
200 <请求 ID> True True
```

### `ApiKey.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | 待删除的 Key ID，Key 必须已设为 `inactive` |
| `team_id` | `str` | 非必填 | 提供时核对 Team 归属。省略时直接使用 Key ID。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
print(result.api_metadata.status_code, result.request_id, result.message)
```

**实际输出**

```text
200 <请求 ID> success
```

## Quota

### `Quota.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `max_results` | `int` | 非必填 | 每页条数，省略时使用服务默认页长 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[QuotaInfo, QuotaPage]`，异步返回 `AsyncCloudPaginator[QuotaInfo, QuotaPage]`。

<a id="preview-control-page-quota"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`QuotaGetResult`。

<a id="preview-control-quota"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota.tag_value` | `str` | 可缺 | 计量该配额的 Team ID。 |
| `result.quota.cpu` | `int` | 可缺 | vCPU 配额，单位核。 |
| `result.quota.memory_size` | `int` | 可缺 | 内存配额，单位 MB。 |
| `result.quota.instance_count` | `int` | 可缺 | 实例数配额。 |
| `result.quota.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟可分配的 vCPU 核数。 |
| `result.quota.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数上限。 |
| `result.quota.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数上限。 |
| `result.quota.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数上限。 |
| `result.quota.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数上限。 |
| `result.usage.cpu` | `float` | 可缺 | 当前占用的 vCPU 核数，可有小数。 |
| `result.usage.memory_size` | `float` | 可缺 | 当前占用的内存，单位 MB。 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `cpu` | `int` | 非必填 | vCPU 核数，整数。取消限额时与 `memory_size` 一起传 `-1` |
| `memory_size` | `int` | 非必填 | MB，正数必须为 1024 的整数倍。取消限额时与 `cpu` 一起传 `-1` |
| `instance_count` | `int` | 非必填 | 实例数量配额，取值须在 32 位整数范围内 |
| `scaling_cpu_per_minute` | `int / None` | 非必填 | 每分钟允许扩充的 vCPU 核数，最小值为 `-1` |
| `create_snapshot_concurrency` | `int / None` | 非必填 | 创建快照并发数 |
| `pause_concurrency` | `int / None` | 非必填 | 暂停并发数 |
| `resume_concurrency` | `int / None` | 非必填 | 恢复并发数 |
| `create_sandbox_concurrency` | `int / None` | 非必填 | 从快照创建实例的并发数 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`QuotaUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota.tag_value` | `str` | 可缺 | 计量该配额的 Team ID。 |
| `result.quota.cpu` | `int` | 可缺 | vCPU 配额，单位核。 |
| `result.quota.memory_size` | `int` | 可缺 | 内存配额，单位 MB。 |
| `result.quota.instance_count` | `int` | 可缺 | 实例数配额。 |
| `result.quota.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟可分配的 vCPU 核数。 |
| `result.quota.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数上限。 |
| `result.quota.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数上限。 |
| `result.quota.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数上限。 |
| `result.quota.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数上限。 |
| `result.usage.cpu` | `float` | 可缺 | 当前占用的 vCPU 核数，可有小数。 |
| `result.usage.memory_size` | `float` | 可缺 | 当前占用的内存，单位 MB。 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

在杭州按真实卷 ID 查询，Team 网关返回卷名和 ID，没有返回 E2B 独立文件服务所需的卷令牌。需要读写卷内文件时，可把命名卷挂到实例，再通过实例的文件方法访问挂载目录。

### `Volume.list_available`

读取当前 Team 在该地域的卷清单。卷类型、挂载配置和资源标签可用 RAM 卷列表查询。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 当前 Key 绑定的 Team ID。使用 RAM 查找已有 Key 时用于限定 Team |
| `request_timeout` | `float / None` | 非必填 | 本次请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加业务请求头 |

**出参**　`AvailableResourcePage`。

| 出参字段 | 类型 | 含义 |
| --- | --- | --- |
| `page.items` | `list[dict[str, Any]]` | 网关返回的每条记录，保留原字段名及值 |
| `page.next_token` | `str / None` | 响应中的续页游标。缺省或空串表示已结束 |
| `page.api_metadata` | `ApiMetadata` | 本次 HTTP 状态、请求 ID 和公共响应头 |

从 `page.api_metadata.request_id` 取得本次请求 ID。卷条目包含 `volumeID`、`name`。空的 `items` 表示这次查询没有返回卷。

**调用及输出**

```python
page = client.Volume.list_available(team_id=team_id)
print(len(page.items), page.api_metadata.status_code)
```

在杭州运行该示例得到以下输出。

```text
0 200
```

下面的 OSS 卷示例中，`bucket_name` 是杭州已有的 OSS Bucket 名称，`volume_name` 是卷名。

### `Volume.create`

**入参**

创建卷时按所需存储类型填写后端配置。可选字段为 `oss_volume_config`、`agentic_bucket_volume_config`、`juice_fs_volume_config`、`agentic_fs_volume_config`。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `team_id` | `str` | 必填 | Team ID |
| `oss_volume_config` | `OSSVolumeConfig` | 非必填 | OSS 卷配置。网关检查存储配置 |
| `role` | `str` | 非必填 | 挂载卷使用的角色 |
| `vpc_config` | `CreateVolumeVpcConfig` | 非必填 | 挂载卷使用的网络 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 非必填 | Agentic Bucket 卷配置 |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 非必填 | JuiceFS 卷配置。可以只填本次要提交的字段；服务按配置决定能否建立挂载。 |
| `agentic_fs_volume_config` | `CreateVolumeAgenticFsVolumeConfig` | 非必填 | Agentic FS 卷配置 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `OSSVolumeConfig` | `bucket_name: str`、`bucket_path: str`、`endpoint: str`、`read_only: bool` |
| `CreateVolumeVpcConfig` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]` |
| `AgenticBucketVolumeConfig` | `agentic_bucket: str`、`bucket_name: str`、`bucket_path: str`、`endpoint: str`、`read_only: bool` |
| `JuiceFSVolumeConfig` | `name: str`、`base_url: str`、`remote_dir: str`、`token: str`、`args: list[str]` |
| `CreateVolumeAgenticFsVolumeConfig` | `server_addr: str`、`user_id: int`、`group_id: int` |

**出参**　`VolumeCreateResult`。

<a id="preview-control-volume"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID。 |
| `result.volume.user_id` | `str` | 可缺 | 卷所属用户的 ID。 |
| `result.volume.name` | `str` | 可缺 | 卷名称。 |
| `result.volume.token` | `str / None` | 可缺 | 本次卷回包的顶层内容服务令牌。 |
| `result.volume.domain` | `str / None` | 可缺 | 本次卷回包的内容服务域名。 |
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
| `result.volume.oss_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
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
| `result.volume.juice_fs_volume_config.token` | `str` | 可缺 | 仅在服务回包提供时可读。 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 省略时查询当前身份有权访问的资源。 |
| `name` | `str` | 非必填 | 名称 |
| `status` | `'CREATING' / 'AVAILABLE' / 'ERROR' / 'DELETING'` | 非必填 | 状态 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `user_id` | `str` | 非必填 | 用户 ID |
| `max_results` | `int` | 非必填 | 1 至 100，省略时使用服务默认页长 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `storage_class` | `'OSS' / 'AGENTIC_BUCKET' / 'AGENTIC_FS' / 'JUICE_FS'` | 非必填 | 存储类型 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[VolumeInfo, VolumePage]`，异步返回 `AsyncCloudPaginator[VolumeInfo, VolumePage]`。

<a id="preview-control-page-volume"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.volume_id` | `str` | 可缺 | 存储卷 ID。 |
| `item.user_id` | `str` | 可缺 | 卷所属用户的 ID。 |
| `item.name` | `str` | 可缺 | 卷名称。 |
| `item.token` | `str / None` | 可缺 | 本次卷回包的顶层内容服务令牌。 |
| `item.domain` | `str / None` | 可缺 | 本次卷回包的内容服务域名。 |
| `item.team_id` | `str` | 可缺 | 服务返回的卷所属 Team ID。 |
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
| `item.oss_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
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
| `item.juice_fs_volume_config.token` | `str` | 可缺 | 仅在服务回包提供时可读。 |
| `item.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 卷对应的远端目录。 |
| `item.juice_fs_volume_config.args` | `list[str]` | 可缺 | JuiceFS 挂载程序的附加参数。 |
| `item.vpc_config.vpc_id` | `str` | 可缺 | VPC ID。 |
| `item.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`VolumeGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID。 |
| `result.volume.user_id` | `str` | 可缺 | 卷所属用户的 ID。 |
| `result.volume.name` | `str` | 可缺 | 卷名称。 |
| `result.volume.token` | `str / None` | 可缺 | 本次卷回包的顶层内容服务令牌。 |
| `result.volume.domain` | `str / None` | 可缺 | 本次卷回包的内容服务域名。 |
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
| `result.volume.oss_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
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
| `result.volume.juice_fs_volume_config.token` | `str` | 可缺 | 仅在服务回包提供时可读。 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | Team ID |
| `oss_volume_config` | `OSSVolumeConfig` | 非必填 | OSS 卷配置 |
| `role` | `str` | 非必填 | 挂载卷使用的角色 |
| `vpc_config` | `UpdateVolumeVpcConfig` | 非必填 | 挂载卷使用的网络 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 非必填 | Agentic Bucket 卷配置 |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 非必填 | JuiceFS 卷配置。可以只填本次要提交的字段；服务按配置决定能否建立挂载。 |
| `agentic_fs_volume_config` | `UpdateVolumeAgenticFsVolumeConfig` | 非必填 | Agentic FS 卷配置 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `OSSVolumeConfig` | `bucket_name: str`、`bucket_path: str`、`endpoint: str`、`read_only: bool` |
| `UpdateVolumeVpcConfig` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]` |
| `AgenticBucketVolumeConfig` | `agentic_bucket: str`、`bucket_name: str`、`bucket_path: str`、`endpoint: str`、`read_only: bool` |
| `JuiceFSVolumeConfig` | `name: str`、`base_url: str`、`remote_dir: str`、`token: str`、`args: list[str]` |
| `UpdateVolumeAgenticFsVolumeConfig` | `server_addr: str`、`user_id: int`、`group_id: int` |

**出参**　`VolumeUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID。 |
| `result.volume.user_id` | `str` | 可缺 | 卷所属用户的 ID。 |
| `result.volume.name` | `str` | 可缺 | 卷名称。 |
| `result.volume.token` | `str / None` | 可缺 | 本次卷回包的顶层内容服务令牌。 |
| `result.volume.domain` | `str / None` | 可缺 | 本次卷回包的内容服务域名。 |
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
| `result.volume.oss_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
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
| `result.volume.juice_fs_volume_config.token` | `str` | 可缺 | 仅在服务回包提供时可读。 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

使用已有 Team API Key 时，填写 `sandbox_id`、`team_id`，可附 `name`。从 `result.snapshot.snapshot_id` 和 `result.snapshot.names` 读取网关回执。要在创建时加资源标签，请用 RAM 身份。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 支持快照的 MicroSandbox 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `name` | `str` | 非必填 | 名称 |
| `resource_tags` | `list[CreateSnapshotResourceTagsItem]` | 非必填 | 资源标签 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `CreateSnapshotResourceTagsItem` | `tag_key: str`、`tag_value: str` |

本版在提交请求前拒绝 `client_token`、`snapshot_retention`。

**出参**　`SnapshotCreateResult`。

<a id="preview-control-snapshot"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot` | `SnapshotInfo` | 必返 | 快照信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 服务返回时包含 `success`（布尔值）和 `httpStatusCode`（整数）。实际 HTTP 状态读取 `result.api_metadata.status_code`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `result.snapshot.name` | `str` | 可缺 | 快照名称。 |
| `result.snapshot.names` | `list[str] / None` | 可缺 | 服务返回的完整快照名数组，空数组和显式 null 均保留。 |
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

使用已有 Team API Key 时，可传 `sandbox_id`、`name`、`max_results`、`next_token`。Team 默认为该 Key 绑定的 Team。返回每项的 `snapshot_id` 和 `names`。资源组或标签筛选需要 RAM 身份。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 省略时查询当前身份有权访问的资源。 按资源组筛选时须提供 Team。 |
| `sandbox_id` | `str` | 非必填 | 实例 ID |
| `name` | `str` | 非必填 | 名称 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `max_results` | `int` | 非必填 | 每页条数，省略时使用服务默认页长，最多 100 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `resource_tags` | `list[ListSnapshotsResourceTagsItem]` | 非必填 | 标签筛选，例如 `[{"tag_key": "stage", "tag_value": "dev"}]`。每项的 `tag_key`、`tag_value` 均非必填 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `ListSnapshotsResourceTagsItem` | `tag_key: str`、`tag_value: str` |

**出参**　同步返回 `CloudPaginator[SnapshotInfo, SnapshotPage]`，异步返回 `AsyncCloudPaginator[SnapshotInfo, SnapshotPage]`。

<a id="preview-control-page-snapshot"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.query` | `dict` | 必返 | 原始查询的副本，保存 Team、已传的业务筛选、页大小和初始游标。修改副本不会改变下一页查询。 |
| `pages.limit` | `int` | 可缺 | 调用时指定的 max_results，省略时为 UNSET。 |
| `pages.name` | `str` | 可缺 | 调用时指定的快照名称，省略时为 UNSET。 |
| `pages.sandbox_id` | `str` | 可缺 | 调用时指定的源实例 ID，省略时为 UNSET。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `SnapshotPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `SnapshotPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[SnapshotInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.snapshots` | `list[SnapshotInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.max_results` | `int` | 可缺 | 每页条数。 |
| `page.total_count` | `int` | 可缺 | 服务返回的总数。缺省为 `UNSET`，返回 0 时保留 0。 |
| `page.code` | `str / None` | 可缺 | 本页响应正文中的业务码。服务省略时为 `None`。 |
| `page.message` | `str / None` | 可缺 | 本页响应正文中的说明。服务省略时为 `None`。 |
| `page.request_id` | `str` 或 `None` | 可缺 | 本页请求 ID，正文省略时取响应头。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `SnapshotInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `item.name` | `str` | 可缺 | 快照名称。 |
| `item.names` | `list[str] / None` | 可缺 | 服务返回的完整快照名数组，空数组和显式 null 均保留。 |
| `item.tag` | `str` | 可缺 | 快照的版本标签。 |
| `item.team_id` | `str` | 可缺 | 服务返回的所属 Team ID。 |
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

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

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

**读取这次列表响应的计数和请求 ID**

```python
from agent_sandbox_sdk import UNSET

pages = client.Snapshot.list(team_id=team_id, max_results=1, request_timeout=10)
items = pages.next_items()
page = pages.last_result
print(pages.last_metadata.status_code, len(items),
      page.total_count is not UNSET, bool(page.request_id))
```

**实际输出**

```text
200 0 True True
```

### `Snapshot.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | 快照 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`SnapshotGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot` | `SnapshotInfo` | 必返 | 快照信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 服务返回时包含 `success`（布尔值）和 `httpStatusCode`（整数）。实际 HTTP 状态读取 `result.api_metadata.status_code`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `result.snapshot.name` | `str` | 可缺 | 快照名称。 |
| `result.snapshot.names` | `list[str] / None` | 可缺 | 服务返回的完整快照名数组，空数组和显式 null 均保留。 |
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

使用已有 Team API Key 时，请传创建或列表返回的快照 ID。SDK 将这个 ID 直接提交给网关。该地址也能删除普通模板，传入普通模板 ID 会删除对应模板。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | 快照 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

## CustomDomain

这五个方法通过所选地域的 Sandbox/2026-08-20 接口管理域名，使用客户端配置的 RAM 身份。以下 Python 示例使用新加坡（`ap-southeast-1`），域名、描述、证书名称和请求 ID 均已脱敏。异步调用使用 `client.AsyncCustomDomain` 并等待各方法的结果。异步列表先调用 `list()` 取得分页器，再用 `await pages.next_items()` 取页。

### `CustomDomain.create`

**入参**　在 DNS 服务中为控制域名（如 `api.sandbox.example.com`）和通配域名（如 `*.sandbox.example.com`）分别设置平台为本账号和地域提供的 CNAME。证书须覆盖通配域名。创建时传入通配域名、非空证书名称、PEM 完整证书链，以及匹配的未加密 RSA 私钥。省略 `tls_config` 可使用平台的 TLS 设置。[自定义域名配置](https://help.aliyun.com/zh/agent-sandbox/custom-domain-name)

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 非必填 | 自定义域名。 |
| `description` | `str` | 非必填 | 自定义域名的描述信息。 |
| `cert_config` | `RegionalCertConfigOptions` | 非必填 | 域名使用的 HTTPS 证书配置。 |
| `tls_config` | `RegionalTLSConfigOptions` | 非必填 | 域名使用的 TLS 协议配置。 |

**出参**　`CustomDomainCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.domain_name` | `str` | 可缺 | 自定义域名。 |
| `result.description` | `str` | 可缺 | 自定义域名的描述 |
| `result.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `result.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `result.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `result.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `result.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `result.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `result.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `result.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
from pathlib import Path

domain_name = "*.sandbox.example.com"
description = "sandbox-entry"
result = client.CustomDomain.create(
    domain_name=domain_name,
    description=description,
    cert_config={
        "cert_name": description,
        "certificate": Path("fullchain.pem").read_text(encoding="ascii"),
        "private_key": Path("private-key.pem").read_text(encoding="ascii"),
    },
)
print(result.domain_name, result.description)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
api.sandbox.example.com sandbox-entry
200 <请求 ID>
```

创建回执中的域名是控制域名。在新加坡，省略证书名称的一次创建请求返回了 HTTP 400。自定义 TLS 时，已验证可用的一组配置为 `{"min_version": "TLSv1.2", "max_version": "TLSv1.2", "cipher_suites": ["TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256"]}`。另一次只设置 TLS 1.2 下限和 TLS 1.3 上限时，服务返回 HTTP 400，提示需要受支持的加密套件。

### `CustomDomain.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `max_results` | `int` | 非必填 | 每页最多返回的记录数。。格式 `int32` |
| `next_token` | `str` | 非必填 | 下一页分页标记，供后续查询使用。 |
| `page_number` | `int` | 非必填 | 数字分页的页号，从 1 开始。 |
| `page_size` | `int` | 非必填 | 数字分页的每页条数。 |

**出参**　`CloudPaginator[RegionalCustomDomainRespInfo, CustomDomainPage]`，异步返回 `AsyncCloudPaginator[RegionalCustomDomainRespInfo, CustomDomainPage]`。`pages.next_items()` 返回 `list[RegionalCustomDomainRespInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `CustomDomainPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.custom_domains` | `list[RegionalCustomDomainRespInfo]` | 成功读页时必返 | 自定义域名。 |
| `item.domain_name` | `str` | 可缺 | 自定义域名。 |
| `item.description` | `str` | 可缺 | 自定义域名的描述 |
| `item.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `item.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `item.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `item.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `item.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `item.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `item.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `item.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `item.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `item.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `page.total` | `int` | 可缺 | 匹配查询的域名总数 |
| `page.has_more` | `bool` | 可缺 | 是否有下一页 |
| `page.next_offset` | `int` | 可缺 | 下一页偏移量 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.page_number` | `int` | 可缺 | 本次返回的数字页号。 |
| `page.page_size` | `int` | 可缺 | 本次返回的数字页长。 |
| `page.success` | `bool` | 可缺 | 服务返回的操作结果。 |
| `page.http_status_code` | `int` | 可缺 | 服务正文记录的 HTTP 状态码。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.CustomDomain.list(page_number=1, page_size=20)
items = pages.next_items()
print([item.domain_name for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。

**实际输出**

```text
['api.sandbox.example.com']
200 <请求 ID>
```

在杭州读取空列表时，同步和异步调用的第一页均返回 HTTP 200、0 个域名和非空请求 ID。

### `CustomDomain.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | 自定义域名 |

**出参**　`CustomDomainGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.domain_name` | `str` | 可缺 | 自定义域名。 |
| `result.description` | `str` | 可缺 | 自定义域名的描述 |
| `result.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `result.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `result.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `result.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `result.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `result.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `result.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `result.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.CustomDomain.get_info(domain_name=domain_name)
print(result.domain_name, result.description)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
api.sandbox.example.com sandbox-entry
200 <请求 ID>
```

新加坡可用 `*.sandbox.example.com` 或创建回执中的 `api.sandbox.example.com` 查询同一条绑定。对裸域名 `sandbox.example.com` 的查询返回 HTTP 404（`NotFound`）。在杭州查询未注册的域名，同步和异步调用也都收到 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。

### `CustomDomain.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | 域名。 |
| `description` | `str` | 非必填 | 自定义域名的新描述信息。 |
| `cert_config` | `RegionalCertConfigOptions` | 非必填 | 域名使用的新 HTTPS 证书配置。传入后整体覆盖原有配置。 |
| `tls_config` | `RegionalTLSConfigOptions` | 非必填 | 域名使用的新 TLS 协议配置。传入后整体覆盖原有配置。 |

**出参**　`CustomDomainUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.domain_name` | `str` | 可缺 | 自定义域名。 |
| `result.description` | `str` | 可缺 | 自定义域名的描述 |
| `result.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `result.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `result.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `result.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `result.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `result.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `result.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `result.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.CustomDomain.update(
    domain_name=domain_name,
    description="sandbox-entry-updated",
)
print(result.domain_name, result.description)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
api.sandbox.example.com sandbox-entry-updated
200 <请求 ID>
```

再次调用 `get_info` 可读到新描述。在杭州对一次已查询为 404 的通配符域名更新描述，服务返回 HTTP 404，错误码为 `NotFound`，请求 ID 有值。随后再次查询该域名仍为 404。

### `CustomDomain.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | 要删除的域名。 |

**出参**　`CustomDomainDeleteResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.message` | `str` | 可缺 | 结果说明 |
| `result.code` | `str` | 可缺 | 结果码 |
| `result.request_id` | `str` | 可缺 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.CustomDomain.delete(domain_name=domain_name)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。

**实际输出**

```text
200 <请求 ID>
```

删除后再次调用 `get_info` 返回 HTTP 404（`NotFound`），列表中也查不到原绑定。杭州对已查询为 404 的域名执行删除也返回了 HTTP 200。

## ResourceGroup

### `ResourceGroup.change`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `resource_type` | `str` | 必填 | 资源类型 |
| `resource_id` | `str` | 必填 | 资源 ID |
| `new_resource_group_id` | `str` | 必填 | 新资源组Id |

**出参**　`ResourceGroupChangeResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.request_id` | `str` | 可缺 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.ResourceGroup.change(resource_type="Team", resource_id=team_id, new_resource_group_id=group_id)
print(result.request_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

在杭州将独立测试 Team 移入新资源组后，服务返回 HTTP 200，请求 ID 有值。随后通过 `Team.get_info` 查得 Team 的资源组 ID 已更新为请求的目标 ID。

## Metrics

### `Metrics.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 按 Team 查询时填写。省略时查询当前账号。账号配额和 Team 配额须分别查询。 |
| `template_id` | `str` | 非必填 | 要查询的模板 ID。请同时填写模板所属的 teamID。 |
| `qos`、`sandbox_plan` | `str` | 非必填 | 两个参数使用同一个服务筛选字段 `sandboxPlan`。同传时须取相同值。 按沙箱版本查询沙箱数量。仅适用于 sandboxCount，可选 eco、std、pro、ent。 |
| `group_by` | `list[str]` | 非必填 | 例如，按 teamID 分组可分别查看各 Team 的指标。可组合最多 4 个不同的分组键，可用键因指标而异。不填时返回查询范围的整体结果。 |
| `metric_names` | `list[str]` | 必填 | 每次请求指定 1～16 个不同的指标名称。可选指标及适用范围见监控指标目录。 |
| `sandbox_id` | `str` | 非必填 | 要查询的沙箱 ID。请同时填写所属的 teamID 和 templateID，并选择支持按沙箱查询的指标。 |
| `period` | `int` | 必填 | 单点和时序查询均须填写。时序查询中表示相邻数据点的间隔，单位为秒。可选值为 60、300、900、1800、3600、86400。。格式 `int32` |
| `time` | `str` | 非必填 | 单点查询的时刻，填写当前或过去的 UTC 时间，精确到秒。省略 time、startTime 和 endTime 时，查询当前时刻。 |
| `start_time` | `str` | 非必填 | 时序查询的开始时间，包含此时刻。请按示例填写 UTC 时间，精确到秒，并同时填写 endTime。 |
| `end_time` | `str` | 非必填 | 时序查询的结束时间，区间不含此时刻。使用 UTC 整秒时间，须晚于 startTime。一次最多查询 7 天。区间须包含至少一个按 period 对齐的时间点，且这些时间点不能晚于当前时间。 |

**出参**　`MetricsGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.request_id` | `str` | 可缺 | 请求 ID |
| `result.code` | `str` | 可缺 | 结果码 |
| `result.message` | `str` | 可缺 | 结果说明 |
| `result.metric_data` | `RegionalMetricDataInfo` | 可缺 | 各指标的查询结果。以 QuotaRatio 结尾的指标返回 0～100 的百分数（Percent），例如 25 表示 25%。 |
| `result.metric_data.period` | `int` | 必返 | 本次查询使用的数据点间隔，单位为秒。 |
| `result.metric_data.time` | `str` | 可缺 | 查询的时刻。仅单点查询返回。 |
| `result.metric_data.start_time` | `str` | 可缺 | 时序查询的开始时间，包含此时刻 |
| `result.metric_data.end_time` | `str` | 可缺 | 时序查询的结束时间，区间不含此时刻 |
| `result.metric_data.group_by` | `list[str]` | 必返 | 本次查询使用的分组键。不分组时为空数组。 |
| `result.metric_data.results` | `list[RegionalMetricDataInfoResultsItem]` | 必返 | 每个请求指标对应一条结果。 |
| `result.metric_data.results[].metric_name` | `str` | 必返 | 对应请求中的指标名称。 |
| `result.metric_data.results[].unit` | `str` | 必返 | 指标值的单位，例如 Core 表示 CPU 核。 |
| `result.metric_data.results[].series` | `list[RegionalMetricDataInfoResultsItemSeriesItem]` | 必返 | 该指标的各条时间序列。没有数据点时返回空数组。 |
| `result.metric_data.results[].series[].dimensions` | `dict[str, str]` | 必返 | 这条序列对应的 Team、模板或其他分组值。 |
| `result.metric_data.results[].series[].points` | `list[RegionalMetricDataInfoResultsItemSeriesItemPointsItem]` | 必返 | 按时间先后排列的数据点，只列出有指标值的时刻。 |
| `result.metric_data.results[].series[].points[].timestamp` | `str` | 必返 | 指标值对应的时间，使用 UTC 整秒时间。 |
| `result.metric_data.results[].series[].points[].value` | `int` 或 `float` | 必返 | 该时刻的指标值，单位见 unit。 |
| `result.success` | `bool` | 可缺 | 服务返回的操作结果。 |
| `result.http_status_code` | `int` | 可缺 | 服务正文记录的 HTTP 状态码。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Metrics.get_info(team_id=team_id, metric_names=["cpuUsedCores"], period=60)
print(len(result.metric_data.results))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。


**实际输出**

在杭州按一个 Team 查询 `cpuUsedCores`、设置 60 秒周期时，同步和异步调用均返回 HTTP 200，包含 1 个指标结果，请求 ID 有值。

## ResourceUsage

### `ResourceUsage.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 按 Team 查询时填写。省略时查询当前账号。 |
| `template_id` | `str` | 非必填 | 要查询的模板 ID。请同时填写模板所属的 teamID。 |
| `snapshot_id` | `str` | 非必填 | 指定要查询历史用量的快照 ID。 |
| `qos`、`sandbox_plan` | `str` | 非必填 | 两个参数使用同一个服务筛选字段 `sandboxPlan`。同传时须取相同值。 要查询的沙箱版本，可选 eco、std、pro、ent。 |
| `group_by` | `list[str]` | 非必填 | 可按 teamID、templateID、snapshotID、sandboxPlan 的任意组合分组，各键只填一次。不填时按整个查询范围汇总。按 snapshotID 分组时，仅返回关联到快照的用量。 |
| `usage_names` | `list[str]` | 必填 | 每次请求指定 1～8 个不同的用量项名称。可选用量项见资源用量指标目录。 |
| `start_time` | `str` | 必填 | 查询的开始时间，包含此时刻。请填写 UTC 整点，例如 00:00 UTC。 |
| `end_time` | `str` | 必填 | 查询的结束时间，区间不含此时刻。请填写 UTC 整点，最晚可填当前小时的起点。一次可查询最多 7 天，结束时间须晚于开始时间。 |
| `granularity` | `str` | 必填 | 选 All 可查看整个查询区间的累计用量。选 Hour 按小时查看。选 Day 从 startTime 起每 24 小时汇总，最后一段可不足 24 小时。 |

**出参**　`ResourceUsageGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.request_id` | `str` | 可缺 | 请求 ID |
| `result.code` | `str` | 可缺 | 结果码 |
| `result.message` | `str` | 可缺 | 结果说明 |
| `result.resource_usage` | `RegionalResourceUsageInfo` | 可缺 | 查询区间及各组的用量结果。 |
| `result.resource_usage.start_time` | `str` | 必返 | 请求区间的起点，包含该时刻 |
| `result.resource_usage.end_time` | `str` | 必返 | 请求区间的终点，不包含该时刻 |
| `result.resource_usage.granularity` | `str` | 必返 | 本次查询使用的汇总粒度，取值为 All、Hour 或 Day。 |
| `result.resource_usage.group_by` | `list[str]` | 必返 | 本次查询使用的分组键。不分组时为空数组。 |
| `result.resource_usage.groups` | `list[RegionalResourceUsageInfoGroupsItem]` | 必返 | 各分组的用量。不分组时汇总整个查询范围。没有匹配分组时返回空数组。 |
| `result.resource_usage.groups[].dimensions` | `dict[str, str]` | 必返 | 本组用量对应的 Team、模板、快照或沙箱版本 |
| `result.resource_usage.groups[].items` | `list[RegionalResourceUsageInfoGroupsItemItemsItem]` | 必返 | 每个请求用量项在本组中的查询结果。 |
| `result.resource_usage.groups[].items[].usage_name` | `str` | 必返 | 请求中指定的用量项名称。 |
| `result.resource_usage.groups[].items[].unit` | `str` | 必返 | 用量单位。CPU 为 CoreSecond（核秒），内存和磁盘为 GiBSecond（GiB 秒） |
| `result.resource_usage.groups[].items[].total` | `int` 或 `float` | 可缺 | 整个查询区间的累计用量，可省略。零表示累计用量为零 |
| `result.resource_usage.groups[].items[].buckets` | `list[RegionalResourceUsageInfoGroupsItemItemsItemBucketsItem]` | 可缺 | 按时间顺序返回有用量数据的小时或日分段。无可用分段时返回空数组。granularity 为 All 时省略。 |
| `result.resource_usage.groups[].items[].buckets[].start_time` | `str` | 必返 | 这段用量统计的开始时间，包含此时刻 |
| `result.resource_usage.groups[].items[].buckets[].end_time` | `str` | 必返 | 这段用量统计的结束时间，区间不含此时刻 |
| `result.resource_usage.groups[].items[].buckets[].quantity` | `int` 或 `float` | 必返 | 这段时间内的累计用量，单位见 unit。 |
| `result.success` | `bool` | 可缺 | 服务返回的操作结果。 |
| `result.http_status_code` | `int` | 可缺 | 服务正文记录的 HTTP 状态码。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.ResourceUsage.get_info(team_id=team_id, usage_names=["activeVCPU"], start_time=start_time, end_time=end_time, granularity="Hour")
print(len(result.resource_usage.groups))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。


**实际输出**

在杭州按一个 Team 查询最近两个已结束的 UTC 整点小时，指定 `activeVCPU` 和 `Hour` 时，同步和异步调用均返回 HTTP 200。该时段有 0 个用量分组，请求 ID 有值。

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

### 参数和返回对象

需要指定实例内用户时传 `user="guest"`。在 envd 0.4.0 之前，省略用户时客户端使用默认用户名，显式传 `user=""` 会省略用户名。从 0.4.0 起，未指定用户由实例决定。

命令返回 `CommandResult` 或后台句柄。读文件可选择文本、字节或需要关闭的流，单项写入取得 `WriteInfo`。目录列表和单个文件详情使用 `EntryInfo`。各方法的表格列出可传参数、对应类型和返回字段。

<a id="sb-is_running"></a>

### `sb.is_running`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`list[ProcessInfo]`。`item` 为列表中的一个进程。

<a id="进程文件和分页的返回值"></a>
<a id="return-process-info"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `cmd` | `str` | 必填 | 要执行的命令 |
| `background` | `bool / None` | 非必填 | `True` 表示后台运行。默认 `None` |
| `envs` | `dict[str, str] / None` | 非必填 | 环境变量名与值。默认 `None` |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `cwd` | `str / None` | 非必填 | 实例内的工作目录。传 `None` 或省略时不发送，`""` 按空字符串发送，`"/tmp"` 指定目录 |
| `on_stdout` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 每次收到标准输出文本时调用。异步调用还接受返回 `Awaitable[None]` 的回调。默认 `None` |
| `on_stderr` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 每次收到标准错误文本时调用。异步调用还接受返回 `Awaitable[None]` 的回调。默认 `None` |
| `stdin` | `bool / None` | 非必填 | 以 `True` 启用标准输入。默认 `None` |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |

**出参**　前台运行返回 `CommandResult`。传 `background=True` 时，同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

<a id="return-command-result"></a>
<a id="return-command-handle"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.stdout` | `str` | 必返，可为空字符串 | 标准输出。 |
| `result.stderr` | `str` | 必返，可为空字符串 | 标准错误输出。 |
| `result.exit_code` | `int` | 必返 | 进程退出码。正常返回时为 `0`。 |
| `result.error` | `str` 或 `None` | 可为 `None` | 服务随进程退出报告的错误信息。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |
| `on_stdout` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 仅异步调用。收到标准输出时调用，支持同步或异步回调。默认 `None` |
| `on_stderr` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 仅异步调用。收到标准错误时调用，支持同步或异步回调。默认 `None` |

**出参**　同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `size` | `PtySize` | 必填 | 终端尺寸，`PtySize(rows=行数, cols=列数)` |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `cwd` | `str / None` | 非必填 | 实例内的工作目录。传 `None` 或省略时不发送，`""` 按空字符串发送，`"/tmp"` 指定目录 |
| `envs` | `dict[str, str] / None` | 非必填 | 环境变量名与值。默认 `None` |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |
| `on_data` | `Callable[[bytes], None / Awaitable[None]]` | 必填 | 仅异步调用，第 2 个参数。接收终端输出字节，支持同步或异步回调 |

**出参**　同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |
| `on_data` | `Callable[[bytes], None / Awaitable[None]]` | 必填 | 仅异步调用，第 2 个参数。接收终端输出字节，支持同步或异步回调 |

**出参**　同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `data` | `str / bytes / IO` | 必填 | 写入文件的内容。字符串按文本写入，已打开的文件按内容上传 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 缓冲上传的请求超时秒数。流式上传文件时此值不生效。默认 `None` |
| `gzip` | `bool` | 非必填 | 使用 gzip 上传需 envd 0.5.7 或更高。默认 `False` |
| `use_octet_stream` | `bool / None` | 非必填 | envd 0.5.7 起，文件对象默认使用 octet-stream。也可传 `True` 或 `gzip=True` 启用。较早版本使用 multipart。默认 `None` |

**出参**　`WriteInfo`。

<a id="return-file-info"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `files` | `list[WriteEntry]` | 必填 | 每项含实例中的 `path` 和待写入的 `data`（文本、字节或已打开的文件） |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 缓冲上传的请求超时秒数。流式上传文件时此值不生效。默认 `None` |
| `gzip` | `bool` | 非必填 | 使用 gzip 上传需 envd 0.5.7 或更高。默认 `False` |
| `use_octet_stream` | `bool / None` | 非必填 | envd 0.5.7 起，文件对象默认使用 octet-stream。也可传 `True` 或 `gzip=True` 启用。较早版本使用 multipart。默认 `None` |

**出参**　`list[WriteInfo]`。`item` 为列表中的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `depth` | `int / None` | 非必填 | 列举的目录层数。默认 `1` |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`list[EntryInfo]`。`item` 为列表中的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`EntryInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `old_path` | `str` | 必填 | 实例中的原路径 |
| `new_path` | `str` | 必填 | 实例中的目标路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`EntryInfo`。名称和路径为移动后的值。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

### 已有实例的连接信息

在标准地域使用创建或连接返回的实例。已有实例回执和自定义网关时，可用 `client.Sandbox(connection=sb.result, envd_version=version, envd_url=url)` 或异步的 `client.AsyncSandbox(...)` 绑定本机句柄。[设置实例地址](data.md#手动指定实例地址)

### 命令句柄

<a id="commandhandle-disconnect"></a>

#### `CommandHandle.disconnect`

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

#### `CommandHandle.wait`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `on_pty` | `Callable[[bytes], None] / None` | 非必填 | 仅同步调用。每次收到终端的输出字节时调用。默认 `None` |
| `on_stdout` | `Callable[[str], None] / None` | 非必填 | 仅同步调用。每次收到标准输出文本时调用。默认 `None` |
| `on_stderr` | `Callable[[str], None] / None` | 非必填 | 仅同步调用。每次收到标准错误文本时调用。默认 `None` |

**出参**　成功返回 `CommandResult`。进程以非零状态退出时抛出 `CommandExitException`，可从异常读取相同的四个字段。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

#### `CommandHandle.kill`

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

#### `CommandHandle.send_stdin`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

#### `CommandHandle.close_stdin`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

### 目录监听句柄

<a id="watchhandle-stop"></a>

#### `WatchHandle.stop`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

#### `WatchHandle.get_new_events`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　同步返回 `list[FilesystemEvent]`，自上次读取以来无新事件时为 `[]`。`event` 为其中一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

### 文件读取流

<a id="filestreamreader-close"></a>

#### `FileStreamReader.close`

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

#### `AsyncFileStreamReader.aclose`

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

### 上传回执

<a id="writeinfo-from_dict"></a>

#### `WriteInfo.from_dict`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `payload` | `dict` | 必填 | 必填键为 `name`、`path`，可选键为 `type`、`metadata` |

**出参**　`WriteInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

### 分页续读

<a id="cloudpaginator-next_items"></a>

#### `CloudPaginator.next_items`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

<details><summary>SandboxInfo · 实例</summary>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `item.state` | `str` | 可缺 | 实例网关返回实例状态。原生 POP 省略该字段时为 `UNSET`。显式查询终态时可返回 `terminated`。 |
| `item.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `item.template_id` | `str` | 可缺 | 实例服务返回的模板标识。普通 POP 查询返回物理模板 ID，实例网关有时只返回模板名称。指定模板 ID 筛选并确认匹配后，返回所查模板的 ID（多规格时为默认档 ID）。 |
| `item.template_name` | `str` | 可缺 | 模板名称。 |
| `item.snapshot_id` | `str` | 可缺 | 服务返回的源快照 ID。 |
| `item.sandbox_domain` | `str / None` | 可缺 | 服务在该次实例回包中提供的域名。 |
| `item.started_at` | `str` | 可缺 | 启动时间。 |
| `item.end_at` | `str` | 可缺 | 预计到期时间。 |
| `item.created_at` | `str` | POP 返回时可读 | 创建时间。 |
| `item.updated_at` | `str` | POP 返回时可读 | 最后更新时间。 |
| `item.cpu` | `int`（类型注解为 `float`） | 可缺 | 分配的 vCPU 核数。 |
| `item.memory_size` | `int` | 可缺 | POP 的内存容量以 MB 为单位。实例网关的 MiB 值可精确换算为 32 位整数 MB 时才返回。 |
| `item.disk_size` | `int` | 可缺 | POP 的磁盘容量以 MB 为单位。实例网关的 MiB 值可精确换算为 32 位整数 MB 时才返回。 |
| `item.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `item.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 实例当前挂载的卷。服务省略时为 `UNSET`，返回空数组时为 `[]`。 |
| `item.volume_mounts[i].name` | `str` | 每项必返 | 卷名称。 |
| `item.volume_mounts[i].path` | `str` | 每项必返 | 实例内的挂载目录。 |
| `item.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `item.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `item.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `item.network.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
| `item.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `item.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `item.network.rules` | `dict[str, list[dict[str, Any]]] / None` | 可缺 | 服务返回的目标主机及相应请求头规则。省略为 `UNSET`，显式空值为 `None`。 |
| `item.network.https_ports` | `list[int] / None` | 可缺 | 回包中的 HTTPS 端口列表。 |
| `item.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 可缺 | 回包中的出站代理信息。 |
| `item.network.egress_proxy.address` | `str / None` | 可缺 | 回包中的代理地址。 |
| `item.network.egress_proxy.username` | `str / None` | 可缺 | 回包中的代理用户名。 |
| `item.resource_tags` | `list[ResourceTagInfo]` | POP 返回时可读 | 实例的云资源标签。 |
| `item.resource_tags[i].tag_key` | `str` | 含条目时必返 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 含条目时必返 | 标签值。 |
| `item.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `item.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `item.pause_mode` | `str` | POP 返回时可读 | 最近一次暂停保存的内容。 |
| `item.timeout` | `int` | POP 返回时可读 | 实例总超时时长，单位秒。 |
| `item.idle_timeout` | `int` | POP 返回时可读 | 空闲超时，单位秒。 |
| `item.paused_retention` | `int` | POP 返回时可读 | 暂停后的保留时长，单位秒。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 按服务回包保留 `accountID`、`userID`、`sandboxIdleTimeoutInSeconds`、`secure`、`clientID`、`alias`、`envdVersion`、`memoryMB`、`diskSizeMB`。实例网关的容量原值单位为 MiB。POP 还可能返回 `teamName`、`resourceGroupID` 和 `autoPause`。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |

</details>

<details><summary>TemplateInfo · 模板</summary>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `item.runtime_config.cpu` | `int` 或 `float` | 可缺 | 模板配置的 vCPU 核数。 |
| `item.runtime_config.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `item.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `item.runtime_config.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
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
| `item.build_config.acr_instance_id` | `str` | 可缺 | 服务返回的源 ACR 企业版实例 ID。 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.team_id` | `str` | 可缺 | 团队 ID。 |
| `item.name` | `str` | 可缺 | 团队名称。 |
| `item.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `item.description` | `str` | 可缺 | 团队说明。 |
| `item.created_time` | `str` | 可缺 | 团队创建时间。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `item.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `item.qos` | `str` | 可缺 | 团队套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `item.read_only` | `bool` | 可缺 | 团队是否只读。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>ApiKeyInfo · Team API Key</summary>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `item.team_id` | `str` | 可缺 | 服务返回的所属 Team ID。 |
| `item.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `item.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.volume_id` | `str` | 可缺 | 存储卷 ID。 |
| `item.user_id` | `str` | 可缺 | 卷所属用户的 ID。 |
| `item.name` | `str` | 可缺 | 卷名称。 |
| `item.token` | `str / None` | 可缺 | 本次卷回包的顶层内容服务令牌。 |
| `item.domain` | `str / None` | 可缺 | 本次卷回包的内容服务域名。 |
| `item.team_id` | `str` | 可缺 | 服务返回的卷所属 Team ID。 |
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
| `item.oss_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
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
| `item.juice_fs_volume_config.token` | `str` | 可缺 | 仅在服务回包提供时可读。 |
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

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `item.name` | `str` | 可缺 | 快照名称。 |
| `item.names` | `list[str] / None` | 可缺 | 服务返回的完整快照名数组，空数组和显式 null 均保留。 |
| `item.tag` | `str` | 可缺 | 快照的版本标签。 |
| `item.team_id` | `str` | 可缺 | 服务返回的所属 Team ID。 |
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

### 模板构建配方

就绪检查在模板的实例中运行。可以把下面任意一个 `ReadyCmd` 直接传给 `recipe.set_ready_cmd(...)` 或 `recipe.set_start_cmd(start, ...)`。从 `agent_sandbox_sdk` 导入所需函数。

| 就绪条件 | 调用 |
| --- | --- |
| 文件存在 | `wait_for_file("/srv/ready")` |
| 监听指定端口 | `wait_for_port(8080)` |
| 进程匹配名称 | `wait_for_process("worker")` |
| 等待一段时间 | `wait_for_timeout(2500)`，毫秒向下取整到秒，最短一秒 |
| URL 返回指定 HTTP 状态 | `wait_for_url("http://localhost:8080/health", status_code=204)`，省略状态码时为 200 |

可用 `cmd.get_cmd()` 查看命令。端口、进程、URL 检查分别需要镜像中提供 `ss`、`pgrep`、`curl` 和 `grep`。

#### 镜像、构建步骤与配方导出

地域构建通过 `client.Template.build` 或 `build_in_background` 接收配方。需要准备本机文件时，先用 `builder = client.Template(file_context_path=".", file_ignore_patterns=["**/*.tmp"])` 指定上下文。异步入口接受相同参数。省略路径时使用调用者的代码目录，省略忽略规则时仍会读取上下文的 `.dockerignore`。

| 地域构建配方方法 | 输入与作用 |
| --- | --- |
| `builder.from_template(template)` | 从已有模板 ID 或别名开始构建。生成的 JSON 保留 `fromTemplate`，该来源无法导出为 Dockerfile。 |
| `builder.from_dockerfile(dockerfile_content_or_path)` | 读取本机 Dockerfile 路径或解析直接传入的文本，支持单一构建阶段。 |
| `builder.from_aws_registry(image, access_key_id, secret_access_key, region)` | 使用指定镜像与 AWS ECR 的区域和身份。 |
| `builder.from_gcp_registry(image, service_account_json)` | 服务账号可传字典，字符串按本机 JSON 文件路径读取。镜像仓库凭据会出现在导出 JSON 中。 |
| `builder.skip_cache()`、`recipe.skip_cache()` | 在选择来源前调用会同时跳过基础层缓存。在步骤之间调用只影响其后的步骤。 |
| `recipe.copy(src, dest, force_upload=None, user=None, mode=None, resolve_symlinks=None, gzip=None)` | `src` 接受上下文中的相对路径、通配符或路径列表，`dest` 是模板内路径。可强制上传、指定属主和八进制权限，缺省保留符号链接并压缩上传。 |
| `recipe.copy_items(items)` | 按顺序追加复制。每项含 `src`、`dest`，可含 `forceUpload`、`user`、`mode`、`resolveSymlinks`、`gzip`。 |
| `recipe.add_mcp_server(servers)` | 在 `from_template("mcp-gateway")` 的配方中添加一个或多个服务器名。 |
| `recipe.beta_dev_container_prebuild(devcontainer_directory)`、`recipe.beta_set_dev_container_start(devcontainer_directory)` | 在 `from_template("devcontainer")` 的配方中预构建目录，或设置启动和就绪命令。 |

复制符号链接时，`resolve_symlinks=True` 会读取目标内容，包括当前用户有权限读取的上下文外文件。省略或传 `False` 会保留链接本身。选中指向目录的链接时，两种设置都会将目录子项加入归档。悬空链接可保留，要求读取其目标时会在准备上传归档时报文件不存在。

`to_json` 会为 COPY 读取本机文件并计算哈希。提交构建时 SDK 查询缓存，需要上传时使用地域服务提供的目标地址。杭州一次 COPY 查询返回缓存已存在，随后服务拒绝了构建步骤并返回 400。已启用的构建步骤和可用基础模板由地域服务决定。

用 `builder = client.Template()` 或 `builder = client.AsyncTemplate()` 开始。下表中每个镜像方法都返回可继续添加步骤的 `TemplateRecipe`。这些方法在本地执行。

| 方法 | 入参 | 默认结果 |
| --- | --- | --- |
| `builder.from_debian_image(variant="stable")` | 可选字符串标签 | `debian:stable` |
| `builder.from_ubuntu_image(variant="latest")` | 可选字符串标签 | `ubuntu:latest` |
| `builder.from_fedora_image(variant="44")` | 可选字符串标签 | `fedora:44` |
| `builder.from_alpine_image(variant="3.24")` | 可选字符串标签 | `alpine:3.24` |
| `builder.from_arch_image(variant="latest")` | 可选字符串标签 | `archlinux:latest` |
| `builder.from_python_image(version="3")` | 可选字符串版本标签 | `python:3` |
| `builder.from_node_image(variant="lts")` | 可选字符串标签 | `node:lts` |
| `builder.from_bun_image(variant="latest")` | 可选字符串标签 | `oven/bun:latest` |
| `builder.from_base_image()` | 无 | `e2bdev/base` 容器镜像 |

以下方法按调用顺序在配方中追加 `RUN` 步骤，均返回当前配方。`path`、`src` 和 `dest` 接受容器内路径的字符串或 `pathlib.Path`。`packages` 接受单个字符串或字符串列表。`user` 是可选的构建用户。镜像应提供对应命令及访问软件源或仓库所需的网络。

| 方法 | 入参与默认值 | 构建时执行的操作 |
| --- | --- | --- |
| `recipe.remove` | 必填 `path`，可传路径列表。可选 `force=False`、`recursive=False`、`user=None` | `rm`，分别可启用强制和递归删除。 |
| `recipe.rename` | 必填 `src`、`dest`。可选 `force=False`、`user=None` | `mv`，可覆盖目标。 |
| `recipe.make_dir` | 必填 `path`，可传路径列表。可选整数 `mode=None`、`user=None` | `mkdir -p`，例如 `mode=0o750`。 |
| `recipe.make_symlink` | 必填 `src`、`dest`。可选 `user=None`、`force=False` | `ln -s`，可替换原链接。 |
| `recipe.pip_install` | 可选 `packages=None`、`g=True` | `pip install`。省略包时安装当前目录，`g=False` 使用 `--user`。 |
| `recipe.npm_install` | 可选 `packages=None`、`g=False`、`dev=False` | `npm install`，可启用 `-g` 和 `--save-dev`。 |
| `recipe.bun_install` | 可选 `packages=None`、`g=False`、`dev=False` | `bun install`，可启用 `-g` 和 `--dev`。 |
| `recipe.apt_install` | 必填 `packages`。可选 `no_install_recommends=False`、`fix_missing=False` | 以 root 更新 apt 索引并安装所列软件包。 |
| `recipe.git_clone` | 必填字符串 `url`。可选 `path=None`、`branch=None`、整数 `depth=None`、`user=None` | `git clone`，可指定目录、分支、深度和用户。 |

可在构建前用 `json.loads(client.Template.to_json(recipe))["steps"][-1]["args"]` 检查最后一个步骤。下表是分别从新配方执行左列调用时取得的结果。数组的第二项若存在，表示该构建步骤的执行用户。

| Python 调用 | 生成的 `RUN.args` |
| --- | --- |
| `recipe.remove("/tmp/old", force=True)` | `["rm -f /tmp/old"]` |
| `recipe.rename("/old dir", "/app")` | `["mv '/old dir' /app"]` |
| `recipe.make_dir("/app", mode=0o750)` | `["mkdir -p -m 0750 /app"]` |
| `recipe.make_symlink("/opt/bin", "/app/bin")` | `["ln -s /opt/bin /app/bin"]` |
| `recipe.pip_install("click")` | `["pip install click", "root"]` |
| `recipe.npm_install("eslint", dev=True)` | `["npm install --save-dev eslint"]` |
| `recipe.bun_install("typescript", g=True)` | `["bun install -g typescript", "root"]` |
| `recipe.apt_install("git", no_install_recommends=True)` | `["apt-get update && DEBIAN_FRONTEND=noninteractive DEBCONF_NOWARNINGS=yes apt-get install -y --no-install-recommends git", "root"]` |
| `recipe.git_clone("https://example.org/project", depth=1)` | `["git clone https://example.org/project --depth 1"]` |

`client.Template.to_json(template)` 和 `client.Template.to_dockerfile(template)` 分别将本 SDK 的镜像配方或最终配方导出为 E2B 配方 JSON 字符串和 Dockerfile 字符串。JSON 包含配置过的镜像仓库用户名与密码，只在可信位置保存。Dockerfile 包含镜像、普通构建指令和启动命令。就绪检查、私有仓库认证以及单条 RUN 的执行用户在 JSON 中可见。使用 POP 创建模板时，可以将只含适用镜像和步骤的配方交给 `build_config`。指定模板来源、云仓库身份、跳过缓存或本地文件复制时，使用地域 `Template.build` 或 `build_in_background`。

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
recipe = client.Template().from_python_image("3.12-slim").make_dir("/app").set_workdir("/app")
import json

print(json.loads(client.Template.to_json(recipe))["fromImage"])
print(client.Template.to_dockerfile(recipe), end="")
# 提交模板时使用 client.Template.create("py-service", team_id=team_id, build_config=recipe)
```

运行这段本地示例输出

```text
python:3.12-slim
FROM python:3.12-slim
RUN mkdir -p /app
WORKDIR /app
```

<a id="template-from_image"></a>

#### `Template.from_image`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `image` | `str` | 必填 | 镜像地址 |
| `username` | `str / None` | 非必填 | 私有仓库用户名，与 `password` 一起填写。两项均须为非空字符串。默认 `None` |
| `password` | `str / None` | 非必填 | 镜像仓库密码，保留原文中的空格。默认 `None` |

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

#### `TemplateRecipe.run_cmd`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

#### `TemplateRecipe.set_user`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

#### `TemplateRecipe.set_workdir`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

#### `TemplateRecipe.set_envs`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

#### `TemplateRecipe.set_start_cmd`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

#### `TemplateRecipe.set_ready_cmd`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

### 从本地路径或 Base64 取得内容

<a id="filecontent-from_path"></a>

#### `FileContent.from_path`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `file_path` | `str / Path` | 必填 | 本地文件路径 |
| `encoding` | `str / None` | 非必填 | 用关键字传入文本编码。UTF-8 可用 `"utf-8"` 或 `"cp65001"`。默认 `None` |

**出参**　省略 `encoding` 或传 `None` 返回文件的全部字节（`bytes`）。指定编码时按该编码解码，返回 `str`。

**调用**

```python
from tempfile import TemporaryDirectory

with TemporaryDirectory() as directory:
    path = Path(directory) / "note.txt"
    path.write_bytes("你好".encode("utf-8"))
    raw = FileContent.from_path(path)
    text = FileContent.from_path(path, encoding="cp65001")
print(raw.hex(" "))
print(text)
```

**实际输出**

```text
e4 bd a0 e5 a5 bd
你好
```

<a id="filecontent-from_base64"></a>

#### `FileContent.from_base64`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `base64_data` | `str / bytes` | 必填 | Base64 编码的内容 |
| `encoding` | `str / None` | 非必填 | 用关键字传入 Base64 解码后使用的文本编码。UTF-8 可用 `"utf-8"` 或 `"cp65001"`。默认 `None` |

**出参**　省略 `encoding` 或传 `None` 返回 Base64 解码后的 `bytes`。指定编码时再解码为 `str`。

**调用**

```python
raw = FileContent.from_base64("5L2g5aW9")
text = FileContent.from_base64(b"5L2g5aW9", encoding="cp65001")
print(raw.hex(" "))
print(text)
```

**实际输出**

```text
e4 bd a0 e5 a5 bd
你好
```

<a id="filecontent-open"></a>

#### `FileContent.open`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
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

域名方法的 `cert_config` 有 `cert_name`、`certificate`、`private_key` 三个可选字符串字段。域名的 `tls_config` 有可选字符串 `min_version`、`max_version` 以及可选字符串列表 `cipher_suites`。更新域名时，只有实际传入的配置会被替换。

配置字典的字段与取值列在对应方法的入参表。

| 配置 | 方法 |
| --- | --- |
| 实例网络、卷挂载、身份和 VPC | [创建实例](#sandboxcreate)、[更新实例](#sandboxupdate) |
| 模板运行规格、源仓库、复制目标和构建步骤 | [创建模板](#templatecreate)、[更新模板](#templateupdate) |
| API Key 的地址规则和授权策略 | [创建 API Key](#apikeycreate)、[更新 API Key](#apikeyupdate) |
| 卷的存储和挂载配置 | [创建卷](#volumecreate)、[更新卷](#volumeupdate) |
| 快照资源标签 | [创建快照](#snapshotcreate) |

## MCP 网关、实例指标和本地辅助方法

### `sb.get_mcp_url`

**入参**

从已连接的实例直接调用，无需参数。

**出参**　返回字符串，包含实例的 HTTPS 业务域名、50005 端口路由和 `/mcp`。模板须在该端口运行兼容网关。受保护的业务端口还需实例的流量凭据。

```python
url = sb.get_mcp_url()
print(url == f"https://{sb.get_host(50005)}/mcp")
```

实际输出为 `True`。异步实例也可直接读取 URL。

### `sb.get_mcp_token`

**入参**

从已连接的实例直接调用，无需参数。异步调用使用 `await sb.get_mcp_token()`。

**出参**　通过 envd 以 root 读取网关的 `/etc/mcp-gateway/.token`，保留文件内容。实例会缓存非空值。缺少该文件时会抛出 `FileNotFoundException`。模型凭据和 Team API Key 各有自己的认证用途。

```python
token = sb.get_mcp_token()
print(bool(token))
```

在带令牌文件的实例上，实际输出为 `True`。杭州受保护实例上的测试网关使用此令牌完成了初始化、列出工具和调用工具。网关拒绝错误的 Bearer 令牌时返回 401，平台拒绝缺少流量令牌的请求时返回 403。

### `sb.get_metrics`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 按 ID 调用时填写。 `client.Sandbox.get_metrics(sandbox_id, ...)` 指定目标。实例方法使用已连接实例的 ID。 |
| `start`、`end` | `datetime` | 非必填 | 查询起止时间，发送 Unix 整秒。可以只指定一个时间。 |
| `api_key`、`domain`、`api_url` | `str` | 非必填 | Team API Key、地域域名、指标 API 地址。显式 URL 优先，更换地址需使用该端点的凭据。 |
| `headers`、`api_headers` | `dict[str, str]` | 非必填 | 额外请求头，同名时 `api_headers` 优先。 |
| `request_timeout`、`retries` | `float`、`int` | 非必填 | 请求时限以秒计，0 取消该时限。限流响应有有效 Retry-After 时按重试上限等待，传 0 禁用重试。 |
| `debug`、`validate_api_key` | `bool` | 非必填 | debug 模式返回空列表。上游已停用 API Key 格式校验，保留该选项。 |
| `proxy`、`sandbox_url` | HTTPX 代理配置、`str` | 非必填 | 代理用于指标请求，`sandbox_url` 是实例数据地址选项。指标由 Team 服务返回。 |

**出参**　返回 `list[SandboxMetrics]`。每项含 `timestamp`、`cpu_count`、`cpu_used_pct`、`mem_used`、`mem_total`、`mem_cache`、`disk_used`、`disk_total`。内存和磁盘数值以字节计。服务可能返回空列表，分钟采样的磁盘和页缓存字段以地域服务提供的值为准。

```python
from datetime import datetime, timedelta, timezone
now = datetime.now(timezone.utc)
samples = sb.get_metrics(start=now - timedelta(minutes=20), end=now)
print(any(point.cpu_count > 0 and point.mem_total > 0 for point in samples))
```

杭州已有采样的实例实际输出为 `True`。查询已终止实例可用 `client.Sandbox.get_metrics(sandbox_id, start=..., end=...)`，异步入口为 `client.AsyncSandbox.get_metrics`。此操作使用实例所在地域的 Team API Key。可以显式传 `api_key` 或为该地域设置 `E2B_API_KEY`。已有实例句柄可用经确认的 Team ID，通过 RAM 查询唯一可读取的已有 Key，需 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey`。单凭实例 ID 查询时需已有 Key。实例入口要求已确认 envd 0.1.5 或更高版本。

指标请求失败时，可以继续捕获 E2B 的 `SandboxException`，404 对应 `SandboxNotFoundException`。从异常的 `status_code`、`request_id`、`message` 和 `headers` 可读取 HTTP 状态、这次请求的 ID、服务消息和公开响应头。按 `header_values["响应头小写名"]` 可读取同名响应头的所有原始值。`code` 是业务码的文本，`raw_code` 保留服务返回的原类型，`details` 和 `access_denied_detail` 保留服务提供的错误详情。未提供的业务码和详情为 `UNSET`。

### 文件详情与就绪命令

`EntryInfo.from_dict(payload)` 从已有文件详情创建类型化对象。字典包括 `name`、`path`、`type`、`size`、`mode`、`permissions`、`owner`、`group`、`modified_time` 和可选的 `metadata`、`symlink_target`。时间可用带时区的 datetime 或 RFC 3339 字符串，JSON 也可使用 `modifiedTime`、`symlinkTarget`。上传回执用 `WriteInfo.from_dict`。传入字符串构造 `ReadyCmd`，用 `get_cmd()` 取得模板就绪命令。

```python
from agent_sandbox_sdk import EntryInfo, ReadyCmd
entry = EntryInfo.from_dict(dict(name="a", path="/a", type="file", size=3, mode=420,
    permissions="rw-r--r--", owner="user", group="user", modified_time="2026-12-11T12:00:00Z"))
print(entry.size, ReadyCmd("test -f /a").get_cmd())
```

输出为 `3 test -f /a`。

#### Secret.fill / Secret.iam_token

```python
from agent_sandbox_sdk import Secret

token = Secret.iam_token(audience="app/a", token_type="JWT-SVID")
iam = {"tokens": {"database": token}}
placeholder = Secret.fill("development.reader")
```

将示例的 `iam` 交给 Sandbox 创建请求，即可递交受众和令牌类型。实例网关决定是否签发令牌。

示例里的 `placeholder` 为 `${e2b.secrets.development.reader}`。仅在应用运行时能够解析 E2B Secret 占位符时使用。本方法只生成字符串，极速版尚无原生 Secret 管理和运行时替换的验证。名称须非空，并且不能包含花括号或控制字符。
