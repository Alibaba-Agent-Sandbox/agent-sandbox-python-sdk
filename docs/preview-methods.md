# 0.0.1-preview 方法手册与返回示例

本手册适用于 Python 包 `0.0.1rc0`。方法示例列出调用和所选字段的真实输出。尖括号中的 ID、凭据或内存地址已替换。云资源方法有同步、异步两种，如 `client.Sandbox` 和 `client.AsyncSandbox`。实例方法 `sb.get_info()`、`sb.update(...)`、`sb.pause()`、`sb.connect()`、`sb.kill()` 自动使用该实例的 `sandbox_id` 和 `team_id`。命令、文件和终端使用 E2B Python 2.51.0。

## 按任务查找方法

按任务选择方法。例如，先用 `client.Sandbox.create(...)` 创建实例 `sb`，再用 `sb.commands.run(...)` 执行命令。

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
| 预热二代模板、调整预热数量 | `client.WarmPool` | [create](#warmpoolcreate)、[list](#warmpoollist)、[get_info](#warmpoolget_info)、[update](#warmpoolupdate)、[delete](#warmpooldelete) |
| 创建、查询、更新和删除二代模板 | `client.Template` | [create](#templatecreate)、[list](#templatelist)、[get_info](#templateget_info)、[update](#templateupdate)、[delete](#templatedelete) |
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

配置字典的键、类型和枚举见[嵌套输入字段](#嵌套输入字段)。实例详情、列表项与整页响应的属性见[Sandbox 详情与分页结果](#sandbox-详情与分页结果)。

## 如何调用资源方法

```python
from agent_sandbox_sdk import AgentSandbox, CloudApiError, PreviewUnsupportedError, UNSET

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
```

管理模板、团队等资源时配置 RAM 凭据。管理 Sandbox 和分配 TCP 端口时使用所属 Team 的 API Key。可以显式提供 Key，也可以让 SDK 用 RAM 查找该 Team 中唯一有效且能读取明文的 Key。示例中的 `team_id`、`sandbox_id`、`template_id` 填自己有权使用的资源 ID。`marker` 是本次使用的唯一名称，`image` 是本地域可拉取的镜像地址。写入、暂停和删除示例会实际改变资源。[配置凭据](configuration.md)

Python 参数和配置字典使用小写加下划线，例如 `template_id`。环境变量、请求头和元数据中的自定义键保留原样。返回对象的字段值为 `UNSET` 时，表示没有该字段的值。若服务明确返回空值，则字段值为 `None`。

同步和异步的 `list()` 都返回分页器。用 `rows = pages.next_items()` 或 `rows = await pages.next_items()` 读一页，遍历 `rows` 取得各个条目。`pages.last_result` 包含刚读到的整页结果。手动续页时沿用原查询的 Team、资源和筛选条件。

调用失败会抛出异常。服务返回错误时可捕获 `CloudApiError`，preview 不支持的选项可能抛出 `PreviewUnsupportedError`。

## Sandbox

### `Sandbox.create`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 按模板 ID 创建时必填 | 与 `template_name`、`snapshot_name` 只填一个。请填模板的实际 ID，preview 不接受 UUID 格式的模板 ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `client_token` | `str` | 请省略 | — |
| `template_name` | `str` | 可省 | 目标 Team 中唯一匹配的二代普通模板名称。需要 RAM 的 `sandbox:ListTemplates` 权限 |
| `snapshot_id` | `str` | 请省略 | 按快照全名创建时传 `snapshot_name` |
| `snapshot_name` | `str` | 可省 | 使用 `TeamName/name[:tag]`。无法覆盖源实例的环境变量、挂载卷、VPC 或身份配置 |
| `timeout` | `int` | 可省 | 实例运行时限，0 至 604800 秒。传 0 使用服务默认值，1 至 59 秒按 60 秒计算 |
| `on_timeout` | `'kill' / 'pause' / 'pause_filesystem'` | 可省 | 仅接受 `kill` 或 `pause`。完整暂停要求模板支持 |
| `auto_resume` | `bool` | 可省 | 传 `True` 时同时设置 `on_timeout="pause"` |
| `idle_timeout` | `int` | 请省略 | — |
| `paused_retention` | `int` | 请省略 | — |
| `metadata` | `dict[str, str]` | 可省 | 实例元数据 |
| `env_vars` | `dict[str, str]` | 可省 | 实例环境变量 |
| `resource_tags` | `list[ResourceTagOptions]` | 请省略 | — |
| `network` | `SandboxNetworkCreateConfig` | 可省 | 传 `{"allow_public_traffic": False}` 可禁止匿名访问业务端口 |
| `iam` | `SandboxIdentityConfig` | 可省 | 可设置托管身份的名称、会话策略、角色域名和失败策略。请选择托管身份，省略 OAuth 配置 |
| `ingress_vpc_config` | `VpcConfig` | 可省 | 入站 VPC、交换机和安全组，须先开通入站 VPC |
| `egress_vpc_config` | `VpcConfig` | 可省 | 同地域的出口 VPC、交换机和安全组 |
| `volume_mounts` | `list[SandboxVolumeMountOptions]` | 可省 | 从模板创建时按卷名和绝对路径挂载 |
| `sandbox_id` | `str` | 可省 | 使用获准的自定义实例 ID |
| `layer_template_mounts` | `list[LayerTemplateMountOptions]` | 请省略 | — |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `Sandbox`，异步 `AsyncSandbox`。`sb.sandbox_id` 是实例 ID，`sb.result.sandbox.template_id` 可能是模板别名。

**调用**

```python
sb = client.Sandbox.create(
    team_id=team_id, template_id=template_id, timeout=900,
    network={"allow_public_traffic": False},
    metadata={"canonical-sdk-probe": marker},
)
result = sb.result
print({"response_type": type(result).__name__,
       "sandbox_type": type(sb).__name__, "template_id": result.sandbox.template_id,
       "sandbox_id": result.sandbox.sandbox_id})
```

**实际输出**

```text
{'response_type': 'SandboxConnectionResult', 'sandbox_type': 'Sandbox', 'template_id': 'python-hello-gen2', 'sandbox_id': '<sandbox-id>'}
```

### `Sandbox.list`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `next_token` | `str / None` | 可省 | 服务默认 `None`，非空值至少 1 个字符 |
| `template_id` | `str` | 请省略 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，范围 1 至 100 |
| `state` | `list[str]` | 可省 | 省略时返回可见状态。可选 `running`、`paused`、`snapshotting`、`snapshot_failed`、`terminated` |
| `resource_tags` | `list[ResourceTagOptions]` | 请省略 | — |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `CloudPaginator[SandboxInfo, SandboxPage]`，异步 `AsyncCloudPaginator[SandboxInfo, SandboxPage]`。`next_items()` 返回 `list[SandboxInfo]`。每项可读 `item.sandbox_id`、`item.state`、`item.template_id`。

**调用**

```python
pages = client.Sandbox.list(team_id=team_id, state=["running"], max_results=100)
item = None
while pages.has_next:
    items = pages.next_items()
    item = next((row for row in items if row.sandbox_id == sandbox_id), None)
    if item is not None:
        break
if item is not None:
    print({"page_type": type(pages.last_result).__name__, "entry_type": type(item).__name__,
           "sandbox_id": item.sandbox_id, "state": item.state})
```

**实际输出**

```text
{'page_type': 'SandboxPage', 'entry_type': 'SandboxInfo', 'sandbox_id': '<sandbox-id>', 'state': 'running'}
```

### `Sandbox.get_info`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 至少 1 个字符 |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`SandboxInfo`。`info.sandbox_id`、`info.state`、`info.cpu`、`info.started_at`。

**调用**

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 至少 1 个字符 |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `timeout` | `int` | 可省 | 与 `network` 只填一个。1 至 604740 秒，1 至 59 秒按 60 秒计算 |
| `idle_timeout` | `int / None` | 请省略 | — |
| `network` | `SandboxNetworkUpdateOptions` | 可省 | 与 `timeout` 只填一个，请包含所有要保留的网络规则 |
| `volume_mounts` | `list[SandboxVolumeMountOptions]` | 请省略 | — |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`SandboxInfo`。`result.sandbox_id`、`result.timeout` 等字段在响应为空时为 `UNSET`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 支持完整暂停的二代实例 ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `memory` | `bool` | 可省 | preview 仅接受 `True` 或省略 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`OperationSuccessResult`。没有业务字段时返回 `{}`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID。连接已暂停的实例会恢复运行 |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `timeout` | `int` | 可省 | 服务默认 `300`，1 至 604740 秒。1 至 59 秒按 60 秒计算 |
| `memory` | `bool` | 可省 | preview 仅接受 `True` 或省略 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `Sandbox`，异步 `AsyncSandbox`。`sb.sandbox_id` 是已连接的实例 ID。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 至少 1 个字符 |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`OperationSuccessResult`。没有业务字段时返回 `{}`。

**调用**

```python
result = sb.kill()
print(result)
```

**实际输出**

```text
{}
```

### `Sandbox.allocate_l4_endpoint`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 已配置入站 VPC 的运行中实例 ID |
| `team_id` | `str` | 必填 | 实例所属 Team |
| `internal_port` | `int` | 必填 | 实例在 `0.0.0.0` 监听的 TCP 端口，范围 1 至 65535，49983 为保留端口 |
| `protocol` | `str` | 可省 | TCP，默认 `tcp` |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　成功时为 `L4EndpointInfo`，字段为 `host`、`port`、`internal_port`、`protocol`。本版尚无成功返回示例。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | Team 内唯一的模板名 |
| `team_id` | `str` | 必填 | Team ID |
| `client_token` | `str` | 请省略 | — |
| `runtime_config` | `TemplateRuntimeConfig / None` | 可省 | 普通模板可设置 CPU、内存等。Layer 模板请省略或传 `None` |
| `build_config` | `TemplateBuildConfig / LayerTemplateBuildConfig / FinalTemplateRecipe` | 必填 | 填写含 `image` 的字典，镜像需本地域可拉取。普通模板也接受本地配方 |
| `resource_tags` | `list[CreateTemplateResourceTagsItem]` | 可省 | 资源标签 |
| `template_type` | `'default' / 'layer'` | 普通模板可省，Layer 模板必填 | 普通模板为 `default`。创建 `layer` 需要 Layer 权限 |
| `qos` | `None` | 仅适用于 Layer 模板，可省 | Layer 模板可传 `None`，普通模板请省略 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`TemplateCreateResult`。模板 ID 为 `result.template.template_id`。

**调用**

```python
result = client.Template.create(
    name=marker, team_id=team_id,
    build_config={"image": image, "os_type": "linux-amd64"},
    runtime_config={"cpu": 2, "memory_size": 2048},
)
print(type(result).__name__, {"template_id": result.template.template_id})
```

**实际输出**

```text
TemplateCreateResult {'template_id': '<template-id>'}
```

### `Template.list`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 要查询二代普通模板和 Layer 的 Team ID |
| `max_results` | `int` | 可省 | 每页 1 至 100 个模板，默认 20 |
| `next_token` | `str / None` | 可省 | 上一页的续页标记 |
| `resource_tags` | `list[ListTemplatesResourceTagsItem]` | 可省 | 资源标签 |
| `resource_tags[].tag_key` | `str` | 可省 | 标签名 |
| `resource_tags[].tag_value` | `str` | 可省 | 标签值 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `CloudPaginator[TemplateInfo, TemplatePage]`，异步 `AsyncCloudPaginator[TemplateInfo, TemplatePage]`。`next_items()` 返回 `list[TemplateInfo]`。每项可读 `item.template_id`、`item.name`、`item.template_type`。

**调用**

```python
pages = client.Template.list(team_id=team_id, max_results=3)
while pages.has_next:
    rows = pages.next_items()
    match = next((t for t in rows if t.template_id == template_id), None)
    if match:
        print([{"template_id": match.template_id, "name": match.name, "template_type": match.template_type}])
        break
```

**实际输出**

```text
[{'template_id': '<template-id>', 'name': '<template-name>', 'template_type': 'default'}]
```

### `Template.get_info`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`TemplateGetResult`。`result.template.template_id`、`result.template.status.state`、`result.template.runtime_config`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 二代普通模板 ID。需要该模板的查询和更新权限 |
| `team_id` | `str` | 必填 | Team ID |
| `runtime_config` | `TemplateRuntimeUpdateConfig / None` | 可省 | 只传要修改的字段。清空入站 VPC 列表用 `{"allowed_vpcs": []}`。preview 不接受 `None` |
| `build_config` | `TemplateBuildUpdateConfig / None` | 可省 | 只传要修改的字段。preview 不接受 `None` |
| `qos` | `'economy' / 'default' / 'performance' / None` | 请省略 | — |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`TemplateUpdateResult`。模板 ID 为 `result.template.template_id`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 需有查询和删除权限的模板 ID。Layer 仍被引用时可能无法删除 |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`，缺少对应字段时为 `None`。

**调用**

```python
result = client.Template.delete(template_id, team_id=team_id)
print(type(result).__name__, {"code": result["code"], "message": result["message"]})
```

**实际输出**

```text
OperationSuccessResult {'code': '200', 'message': 'success'}
```

## Team

### `Team.create`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | 名称 |
| `description` | `str` | 可省 | 说明 |
| `resource_group_id` | `str` | 可省 | 资源组 ID |
| `qos` | `'economy' / 'default' / 'performance'` | 请省略 | — |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`TeamCreateResult`。`result.team.team_id`、`result.team.name`、`result.team.status`、`result.team.qos`。

**调用**

```python
result = client.Team.create(name='sdk-shape-dd95e641a25f', description='Explicit SDK input and output')
print(type(result).__name__, {"name": result.team.name, "description": result.team.description, "status": result.team.status, "qos": result.team.qos})
```

**实际输出**

```text
TeamCreateResult {'name': 'sdk-shape-dd95e641a25f', 'description': 'Explicit SDK input and output', 'status': 'active', 'qos': UNSET}
```

### `Team.list`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | 名称 |
| `resource_group_id` | `str` | 可省 | 资源组 ID |
| `max_results` | `int` | 可省 | 1 至 100，默认 20 |
| `next_token` | `str / None` | 可省 | 服务默认 `None`，非空值至少 1 个字符 |
| `qos` | `'economy' / 'default' / 'performance'` | 请省略 | — |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `CloudPaginator[TeamInfo, TeamPage]`，异步 `AsyncCloudPaginator[TeamInfo, TeamPage]`。`next_items()` 返回 `list[TeamInfo]`。每项可读 `item.team_id`、`item.name`、`item.status`。

**调用**

```python
pages = client.AsyncTeam.list(name='sdk-shape-760e63e0d932', max_results=10)
items = [row for row in await pages.next_items() if row.team_id == team_id]
print([{"name": r.name, "status": r.status, "qos": r.qos} for r in items])
```

**实际输出**

```text
[{'name': 'sdk-shape-760e63e0d932', 'status': 'active', 'qos': UNSET}]
```

### `Team.get_info`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`TeamGetResult`。`result.team.team_id`、`result.team.name`、`result.team.status`、`result.team.qos`。

**调用**

```python
result = client.Team.get_info(team_id=team_id)
print(type(result).__name__, {"name": result.team.name, "description": result.team.description, "status": result.team.status, "qos": result.team.qos})
```

**实际输出**

```text
TeamGetResult {'name': 'sdk-shape-dd95e641a25f', 'description': 'Explicit SDK input and output', 'status': 'active', 'qos': UNSET}
```

### `Team.update`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `description` | `str` | 可省 | 说明 |
| `name` | `str` | 可省 | 名称 |
| `resource_group_id` | `str` | 可省 | 资源组 ID |
| `qos` | `'economy' / 'default' / 'performance'` | 请省略 | — |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`TeamUpdateResult`。`result.team.team_id`、`result.team.name`、`result.team.status`、`result.team.qos`。

**调用**

```python
result = client.Team.update(team_id=team_id, description='Explicit SDK input and output updated')
print(type(result).__name__, {"name": result.team.name, "description": result.team.description, "status": result.team.status, "qos": result.team.qos})
```

**实际输出**

```text
TeamUpdateResult {'name': 'sdk-shape-dd95e641a25f', 'description': 'Explicit SDK input and output updated', 'status': 'active', 'qos': UNSET}
```

### `Team.delete`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 要删除的 Team ID，请先清理 Team 下的资源 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`，缺少对应字段时为 `None`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `name` | `str` | 可省 | 名称 |
| `expire_time` | `str` | 可省 | 过期时间，UTC RFC 3339 |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions]` | 可省 | 与 `ip_blacklist` 最多填写一个非空列表 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions]` | 可省 | 与 `ip_whitelist` 最多填写一个非空列表 |
| `allowed_vpcs` | `list[str] / None` | 可省 | 允许的 VPC ID 列表 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`ApiKeyCreateResult`。`result.api_key.api_key_id`、`result.api_key.api_key_value`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `name` | `str` | 可省 | 名称 |
| `status` | `str` | 可省 | 状态 |
| `max_results` | `int` | 可省 | 每页 1 至 100 个 Key，默认 20 |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `resource_group_id` | `str` | 可省 | 资源组 ID |
| `user_id` | `str` | 可省 | 用户 ID |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `CloudPaginator[ApiKeyInfo, ApiKeyPage]`，异步 `AsyncCloudPaginator[ApiKeyInfo, ApiKeyPage]`。`next_items()` 返回 `list[ApiKeyInfo]`。每项可读 `item.api_key_id`、`item.name`、`item.status`、`item.api_key_mask`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`ApiKeyGetResult`。`result.api_key.api_key_id`、`result.api_key.name`、`result.api_key.status`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `name` | `str` | 可省 | 名称 |
| `status` | `str` | 可省 | `active` 或 `inactive` |
| `expire_time` | `str` | 可省 | 过期时间，UTC RFC 3339 |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions] / None` | 可省 | IP 白名单。白名单和黑名单只能有一组非空。传列表时，省略黑名单或传 `None` 会清空黑名单 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions] / None` | 可省 | IP 黑名单。传列表时，省略白名单或传 `None` 会清空白名单。两项都未传列表时保留原名单 |
| `allowed_vpcs` | `list[str] / None` | 可省 | 来源 VPC ID 列表。省略或 `None` 保留原设置，`[]` 移除 VPC 限制 |
| `empty_body` | `bool` | 可省 | 只传 `True` 会同时清空 IP 和 VPC 限制 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`ApiKeyUpdateResult`。`result.api_key.api_key_id`、`result.api_key.name`、`result.api_key.status`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`ApiKeyResetResult`。`result.api_key.api_key_id`、`result.api_key.api_key_value`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | 待删除的 Key ID，Key 必须已设为 `inactive` |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`，缺少对应字段时为 `None`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `CloudPaginator[QuotaInfo, QuotaPage]`，异步 `AsyncCloudPaginator[QuotaInfo, QuotaPage]`。`next_items()` 返回 `list[QuotaInfo]`。每项可读 `item.tag_value`、`item.cpu`、`item.memory_size`、`item.instance_count`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`QuotaGetResult`。`result.quota.cpu`、`result.quota.memory_size`、`result.quota.instance_count`、`result.usage`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `cpu` | `float` | 可省 | vCPU 核数，整数。取消限额时与 `memory_size` 一起传 `-1` |
| `memory_size` | `int` | 可省 | MB，正数必须为 1024 的整数倍。取消限额时与 `cpu` 一起传 `-1` |
| `instance_count` | `int` | 可省 | 格式 `int32` |
| `scaling_cpu_per_minute` | `int / None` | 可省 | 每分钟允许扩充的 vCPU 核数，最小值为 `-1` |
| `create_snapshot_concurrency` | `int` | 可省 | 创建快照并发数 |
| `pause_concurrency` | `int` | 可省 | 暂停并发数 |
| `resume_concurrency` | `int` | 可省 | 恢复并发数 |
| `create_sandbox_concurrency` | `int` | 可省 | 从快照创建实例的并发数 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`QuotaUpdateResult`。`result.quota.cpu`、`result.quota.memory_size`、`result.quota.instance_count`、`result.usage`。

**调用**

```python
result = client.Quota.update(team_id=team_id, cpu=0, memory_size=0, instance_count=0)
print(type(result).__name__, {"cpu": result.quota.cpu, "memory_size": result.quota.memory_size, "instance_count": result.quota.instance_count, "usage_present": result.usage is not UNSET})
```

**实际输出**

```text
QuotaUpdateResult {'cpu': 0, 'memory_size': 0, 'instance_count': 0, 'usage_present': False}
```

### `Quota.delete`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`，缺少对应字段时为 `None`。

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

### `Volume.create`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | OSS 卷配置。各存储类型只选一种 |
| `role` | `str` | 可省 | 挂载卷使用的角色 |
| `vpc_config` | `CreateVolumeVpcConfig` | 可省 | 挂载卷使用的网络 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | Agentic Bucket 卷配置 |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | JuiceFS 卷配置 |
| `agentic_fs_volume_config` | `CreateVolumeAgenticFsVolumeConfig` | 可省 | Agentic FS 卷配置 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`VolumeCreateResult`。`result.volume.volume_id`、`result.volume.name`、`result.volume.storage_class`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `name` | `str` | 可省 | 名称 |
| `status` | `'CREATING' / 'AVAILABLE' / 'ERROR' / 'DELETING'` | 可省 | 状态 |
| `resource_group_id` | `str` | 可省 | 资源组 ID |
| `user_id` | `str` | 可省 | 用户 ID |
| `max_results` | `int` | 可省 | 1 至 100，默认 20 |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `storage_class` | `'OSS' / 'AGENTIC_BUCKET' / 'AGENTIC_FS' / 'JUICE_FS'` | 可省 | 存储类型 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `CloudPaginator[VolumeInfo, VolumePage]`，异步 `AsyncCloudPaginator[VolumeInfo, VolumePage]`。`next_items()` 返回 `list[VolumeInfo]`。每项可读 `item.volume_id`、`item.name`、`item.storage_class`。

**调用**

```python
pages = client.Volume.list(team_id=team_id, name=name, max_results=20)
items = []
while pages.has_next and not items:
    items.extend(row for row in pages.next_items() if row.team_id == team_id and row.name == name)
print(type(pages).__name__, type(pages.last_result).__name__, [{'type': type(row).__name__, 'bucket_path': row.oss_volume_config.bucket_path, 'read_only': row.oss_volume_config.read_only} for row in items])
```

**实际输出**

```text
CloudPaginator VolumePage [{'type': 'VolumeInfo', 'bucket_path': '/input/', 'read_only': True}]
```

### `Volume.get_info`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`VolumeGetResult`。`result.volume.volume_id`、`result.volume.name`、`result.volume.storage_class`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | OSS 卷配置 |
| `role` | `str / None` | 可省 | 修改挂载角色时须同时传 `vpc_config` |
| `vpc_config` | `UpdateVolumeVpcConfig / None` | 可省 | 修改挂载网络时须同时传 `role` |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | Agentic Bucket 卷配置 |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | JuiceFS 卷配置 |
| `agentic_fs_volume_config` | `UpdateVolumeAgenticFsVolumeConfig` | 可省 | Agentic FS 卷配置 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`VolumeUpdateResult`。`result.volume.volume_id`、`result.volume.name`、`result.volume.storage_class`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`，缺少对应字段时为 `None`。

**调用**

```python
result = await client.AsyncVolume.delete(volume_id, team_id=team_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

**实际输出**

```text
{'type': 'OperationSuccessResult', 'http': 200}
```

## Snapshot

### `Snapshot.create`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 正在运行的二代实例 ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `client_token` | `str` | 请省略 | — |
| `snapshot_retention` | `int` | 请省略 | — |
| `name` | `str` | 可省 | 名称 |
| `resource_tags` | `list[CreateSnapshotResourceTagsItem]` | 可省 | 资源标签 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`SnapshotCreateResult`。`result.snapshot.snapshot_id` 是快照 ID，`result.snapshot.status` 是快照状态。

**调用**

```python
result = client.Snapshot.create(
    team_id=team_id, sandbox_id=sandbox_id, name=marker, request_timeout=90,
)
print(type(result).__name__, {"snapshot_id": result.snapshot.snapshot_id, "status": result.snapshot.status})
```

**实际输出**

```text
SnapshotCreateResult {'snapshot_id': '<snapshot-id>', 'status': 'Available'}
```

### `Snapshot.list`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `sandbox_id` | `str` | 可省 | 实例 ID |
| `name` | `str` | 可省 | 名称 |
| `resource_group_id` | `str` | 可省 | 资源组 ID |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `resource_tags` | `list[ListSnapshotsResourceTagsItem]` | 可省 | 资源标签 |
| `resource_tags[].tag_key` | `str` | 可省 | 标签名 |
| `resource_tags[].tag_value` | `str` | 可省 | 标签值 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `CloudPaginator[SnapshotInfo, SnapshotPage]`，异步 `AsyncCloudPaginator[SnapshotInfo, SnapshotPage]`。`next_items()` 返回 `list[SnapshotInfo]`。每项可读 `item.snapshot_id`、`item.name`、`item.status`、`item.source_sandbox_id`。

**调用**

```python
pages = client.Snapshot.list(team_id=team_id, sandbox_id=sandbox_id, max_results=50)
items = pages.next_items()
for item in items:
    if item.snapshot_id == snapshot_id:
        print({"type": type(item).__name__, "status": item.status,
               "same_source": item.source_sandbox_id == sandbox_id, "same_name": item.name == marker})
```

**实际输出**

```text
{'type': 'SnapshotInfo', 'status': 'Available', 'same_source': True, 'same_name': True}
```

### `Snapshot.get_info`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | 快照 ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`SnapshotGetResult`。`result.snapshot.snapshot_id`、`result.snapshot.status`、`result.snapshot.source_sandbox_id`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | 快照 ID |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`，缺少对应字段时为 `None`。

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

### `TemplateCache.create`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `template_id` | `str` | 必填 | 支持模板缓存的模板 ID，本例使用一代模板 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`TemplateCacheCreateResult`。`result.template_cache.template_id`、`result.template_cache.status`、`result.template_cache.progress`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `template_id` | `str` | 可省 | 模板 ID |
| `status` | `str` | 可省 | 状态 |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `CloudPaginator[TemplateCacheInfo, TemplateCachePage]`，异步 `AsyncCloudPaginator[TemplateCacheInfo, TemplateCachePage]`。`next_items()` 返回 `list[TemplateCacheInfo]`。每项可读 `item.template_id`、`item.status`、`item.progress`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`TemplateCacheGetResult`。`result.template_cache.template_id`、`result.template_cache.status`、`result.template_cache.progress`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`，缺少对应字段时为 `None`。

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

### `WarmPool.create`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 已开通预热池的二代模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | `min_ready_sandboxes` 指定要预热的实例数 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`WarmPoolCreateResult`。`result.warm_pool.template_id`、`result.warm_pool.capacity_policy.min_ready_sandboxes`。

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

### `WarmPool.list`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　同步 `CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`，异步 `AsyncCloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`。`next_items()` 返回 `list[WarmPoolConfigInfo]`。每项可读 `item.template_id`、`item.capacity_policy.min_ready_sandboxes`、`item.deleting`。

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

### `WarmPool.get_info`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`WarmPoolGetResult`。`result.warm_pool.template_id`、`result.warm_pool.capacity_policy.min_ready_sandboxes`、`result.warm_pool.ready`。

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

### `WarmPool.update`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | `min_ready_sandboxes` 指定要预热的实例数 |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`WarmPoolUpdateResult`。`result.warm_pool.template_id`、`result.warm_pool.capacity_policy.min_ready_sandboxes`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 模板 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 可省 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 可省 | 附加请求头 |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`，缺少对应字段时为 `None`。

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

下列示例中的 `sb` 由 `client.Sandbox.create()` 或 `connect()` 返回。异步实例使用 `client.AsyncSandbox`。异步实例在调用远端方法时使用 `await`。`get_host`、`download_url`、`upload_url` 在两种实例上都直接返回字符串。使用签名 URL 时，请求还需满足目标实例的访问策略。

实例操作的输出来自杭州的二代 Linux 实例（envd 0.6.1）。使用标准地域地址时无需填写 envd 版本。PID、时间及文件事件顺序可能不同。实例 ID、签名和临时目录名中的随机部分（`<run>`）已隐去。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

**出参**　`bool`。实例内的命令和文件服务可用时为 `True`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `use_signature_expiration` | `int / None` | 默认 `None` | 签名有效时间，单位为秒 |

**出参**　`str`，指定实例文件的下载 URL。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `use_signature_expiration` | `int / None` | 默认 `None` | 签名有效时间，单位为秒 |

**出参**　`str`，上传到指定实例路径的 URL。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `port` | `int` | 必填 | 实例中服务监听的端口 |

**出参**　`str`，指定业务端口的主机名。

**调用**

```python
host = sb.get_host(49983)
print(repr(host.replace(sb.sandbox_id, "<sandbox-id>")))
```

**实际输出**

```text
'49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com'
```

<a id="sb-commands-list"></a>

### `sb.commands.list`

**入参**

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

**出参**　`list[ProcessInfo]`。每项可读 `pid`、`cmd`、`args`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 以 `stdin=True` 启动的命令 PID |
| `data` | `str / bytes` | 必填 | 写入命令标准输入的文本或字节 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 以 `stdin=True` 启动的命令 PID，需要 envd 0.5.2 或更高 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `cmd` | `str` | 必填 | 要执行的命令 |
| `background` | `bool / None` | 默认 `None` | `True` 表示后台运行 |
| `envs` | `dict[str, str] / None` | 默认 `None` | 环境变量名与值 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `cwd` | `str / None` | 默认 `None` | 进程在实例中的工作目录 |
| `on_stdout` | `Callable[[str], None] / None` | 默认 `None` | 每次收到标准输出文本时调用。异步接口也接受异步回调 |
| `on_stderr` | `Callable[[str], None] / None` | 默认 `None` | 每次收到标准错误文本时调用。异步接口也接受异步回调 |
| `stdin` | `bool / None` | 默认 `None` | 以 `True` 启用标准输入 |
| `timeout` | `float / None` | 默认 `60` | 最长运行时间，单位为秒 |
| `request_timeout` | `float / None` | 默认 `None` | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout` |

**出参**　前台为 `CommandResult`，字段有 `stdout`、`stderr`、`exit_code`。后台为 `CommandHandle` 或 `AsyncCommandHandle`，可读 `pid`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `timeout` | `float / None` | 默认 `60` | 最长运行时间，单位为秒 |
| `request_timeout` | `float / None` | 默认 `None` | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout` |
| `on_stdout` | `Callable[[str], None] / None` | 仅异步，默认 `None` | 每次收到标准输出文本时调用。异步接口也接受异步回调 |
| `on_stderr` | `Callable[[str], None] / None` | 仅异步，默认 `None` | 每次收到标准错误文本时调用。异步接口也接受异步回调 |

**出参**　同步 `CommandHandle`，异步 `AsyncCommandHandle`。可读 `pid`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

**出参**　`bool`。发出终止信号时为 `True`，未找到终端时为 `False`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `data` | `bytes` | 必填 | 终端输入字节 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `size` | `PtySize` | 必填 | 终端尺寸，`PtySize(rows=行数, cols=列数)` |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `cwd` | `str / None` | 默认 `None` | 进程在实例中的工作目录 |
| `envs` | `dict[str, str] / None` | 默认 `None` | 环境变量名与值 |
| `timeout` | `float / None` | 默认 `60` | 最长运行时间，单位为秒 |
| `request_timeout` | `float / None` | 默认 `None` | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout` |
| `on_data` | `Callable[[bytes], None]` | 仅异步，必填，第 2 个参数 | 每次收到终端的输出字节时调用。异步接口也接受异步回调 |

**出参**　同步 `CommandHandle`，异步 `AsyncCommandHandle`。可读 `pid`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `timeout` | `float / None` | 默认 `60` | 最长运行时间，单位为秒 |
| `request_timeout` | `float / None` | 默认 `None` | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout` |
| `on_data` | `Callable[[bytes], None]` | 仅异步，必填，第 2 个参数 | 每次收到终端的输出字节时调用。异步接口也接受异步回调 |

**出参**　同步 `CommandHandle`，异步 `AsyncCommandHandle`。可读 `pid`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `size` | `PtySize` | 必填 | 终端尺寸，`PtySize(rows=行数, cols=列数)` |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `format` | `'text' / 'bytes' / 'stream'` | 默认 `'text'` | `text`、`bytes` 或 `stream` |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |
| `gzip` | `bool` | 默认 `False` | 是否接受 gzip 压缩，服务可返回未压缩内容 |
| `stream_idle_timeout` | `float / None` | 默认 `None` | 异步流等待响应头或下一块的秒数。传 `0` 关闭，同步调用忽略此值 |

**出参**　`format="text"` 返回 `str`，`"bytes"` 返回 `bytearray`，`"stream"` 返回 `FileStreamReader` 或 `AsyncFileStreamReader`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `data` | `str / bytes / IO` | 必填 | 写入文件的内容。字符串按文本写入，已打开的文件按内容上传 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |
| `gzip` | `bool` | 默认 `False` | 使用 gzip 上传需 envd 0.5.7 或更高 |
| `use_octet_stream` | `bool / None` | 默认 `None` | `True` 使用 octet-stream，`False` 使用 multipart。octet-stream 需要 envd 0.5.7 或更高 |
| `metadata` | `dict[str, str] / None` | 请省略 | 极速版写文件时请省略 |

**出参**　`WriteInfo`。可读 `path`、`name`、`type`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `files` | `list[WriteEntry]` | 必填 | 每项含实例中的 `path` 和待写入的 `data`（文本、字节或已打开的文件） |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |
| `gzip` | `bool` | 默认 `False` | 使用 gzip 上传需 envd 0.5.7 或更高 |
| `use_octet_stream` | `bool / None` | 默认 `None` | `True` 使用 octet-stream，`False` 使用 multipart。octet-stream 需要 envd 0.5.7 或更高 |
| `metadata` | `dict[str, str] / None` | 请省略 | 极速版写文件时请省略 |

**出参**　`list[WriteInfo]`。每项可读 `path`、`name`、`type`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `depth` | `int / None` | 默认 `1` | 列举的目录层数 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

**出参**　`list[EntryInfo]`。每项可读 `path`、`name`、`type`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

**出参**　`bool`。路径存在时为 `True`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

**出参**　`EntryInfo`。可读 `path`、`name`、`type`、`size`、`modified_time`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `old_path` | `str` | 必填 | 实例中的原路径 |
| `new_path` | `str` | 必填 | 实例中的目标路径 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

**出参**　`EntryInfo`。`name` 和 `path` 对应移动后的条目。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

**出参**　`bool`。二代 envd 0.6.1 新建目录返回 `True`，目录已存在时返回 `False`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 默认 `None` | 实例中的用户名 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |
| `recursive` | `bool` | 默认 `False` | `True` 包含子目录，需要 envd 0.1.4 或更高 |
| `include_entry` | `bool` | 默认 `False` | `True` 在事件中返回条目信息，需要 envd 0.6.3 或更高 |
| `allow_network_mounts` | `bool` | 默认 `False` | `True` 监听网络挂载点，需要 envd 0.6.4 或更高 |
| `on_event` | `Callable[[FilesystemEvent], None]` | 仅异步，必填，第 2 个参数 | 每次收到目录事件时调用，可传异步回调 |
| `on_exit` | `Callable[[Exception / None], None] / None` | 仅异步，默认 `None` | 监听结束时调用，参数为异常或 `None`。异步接口也接受异步回调 |
| `timeout` | `float / None` | 仅异步，默认 `60` | 异步监听的超时秒数 |

**出参**　同步 `WatchHandle`，异步 `AsyncWatchHandle`。同步调用 `get_new_events()` 取事件，异步由 `on_event` 接收。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `on_pty` | `Callable[[bytes], None] / None` | 仅同步，默认 `None` | 每次收到终端的输出字节时调用 |
| `on_stdout` | `Callable[[str], None] / None` | 仅同步，默认 `None` | 每次收到标准输出文本时调用 |
| `on_stderr` | `Callable[[str], None] / None` | 仅同步，默认 `None` | 每次收到标准错误文本时调用 |

**出参**　`CommandResult`。可读 `stdout`、`stderr`、`exit_code`。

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

**出参**　`bool`。发出终止信号时为 `True`，进程已退出时可返回 `False`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `data` | `str / bytes` | 必填 | 写入命令标准输入的文本或字节。限启用了标准输入的命令句柄 |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒。限命令句柄，关闭标准输入需要 envd 0.5.2 或更高 |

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 仅同步，默认 `None` | 请求超时，单位为秒 |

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 默认 `None` | 请求超时，单位为秒 |

**出参**　`list[FilesystemEvent]`。每项可读 `name`、`type`。仅同步句柄提供此方法。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `payload` | `dict` | 必填 | 含 `name`、`path`、`type` 的字典，可含 `metadata` |

**出参**　`WriteInfo`。可读 `name`、`path`、`type`、`metadata`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 默认 `None`，关键字 | 请求超时，单位为秒 |
| `api_headers` | `dict[str, str] / None` | 默认 `None`，关键字 | 附加请求头 |

**出参**　当前页的条目列表，例如 `list[TeamInfo]`。异步分页器使用 `await pages.next_items()`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `image` | `str` | 必填 | 镜像地址 |
| `username` | `str / None` | 默认 `None` | 私有仓库用户名，与 `password` 一起填写 |
| `password` | `str / None` | 默认 `None` | 镜像仓库密码 |

**出参**　`TemplateRecipe`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `command` | `str / list[str]` | 必填 | 一条命令或按顺序执行的命令列表 |
| `user` | `str / None` | 默认 `None` | 执行命令的用户名 |

**出参**　当前 `TemplateRecipe` 对象。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `user` | `str` | 必填 | 实例中的用户名 |

**出参**　当前 `TemplateRecipe` 对象。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `workdir` | `str / Path` | 必填 | 模板中的工作目录 |

**出参**　当前 `TemplateRecipe` 对象。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `envs` | `dict[str, str]` | 必填 | 环境变量名与值 |

**出参**　当前 `TemplateRecipe` 对象。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `start_cmd` | `str` | 必填 | 实例启动命令 |
| `ready_cmd` | `str / ReadyCmd` | 必填 | 就绪检查命令 |

**出参**　`FinalTemplateRecipe`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `ready_cmd` | `str / ReadyCmd` | 必填 | 就绪检查命令 |

**出参**　`FinalTemplateRecipe`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `file_path` | `str / Path` | 必填 | 本地文件路径 |
| `encoding` | `str / None` | 默认 `None`，关键字 | 用于解码文本的字符编码，例如 `utf-8` |

**出参**　省略 `encoding` 返回 `bytes`，指定编码返回 `str`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `base64_data` | `str / bytes` | 必填 | Base64 编码的内容 |
| `encoding` | `str / None` | 默认 `None`，关键字 | 用于解码文本的字符编码，例如 `utf-8` |

**出参**　省略 `encoding` 返回 `bytes`，指定编码返回 `str`。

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

| 参数 | 类型 | 传参 | 说明 |
| --- | --- | --- | --- |
| `file_path` | `str / Path` | 必填 | 本地文件路径 |

**出参**　`ContextManager[BinaryIO]`。`with` 中取得二进制文件流，退出时自动关闭。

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

## Sandbox 详情与分页结果

| 调用 | 返回类型与字段 |
| --- | --- |
| `Sandbox.create`、`connect` | 返回 `Sandbox` 或 `AsyncSandbox` 实例。`sb.result` 是 `SandboxConnectionResult`，其 `sandbox` 是 `SandboxConnectionInfo`。`sb.sandbox_id` 是实例 ID。`sb.result.sandbox.template_id` 有时是模板别名。 |
| `Sandbox.get_info`、`list` 的单一条目 | `SandboxInfo`。通过 `template_id`、`state`、`started_at`、`end_at`、`cpu` 等属性取值。`memory_size`、`disk_size` 的单位是 MB。服务仅提供 MiB 值且换算无法得到精确整数 MB 时，这两个属性为 `UNSET`。 |
| `Sandbox.list` 的整页 | 读取一页后，`pages.last_result` 是 `SandboxPage`，`sandboxes` 是 `list[SandboxInfo]`，`next_token` 保存服务给出的续页信息。 |
| `Sandbox.update` | `SandboxInfo`。未返回的字段为 `UNSET`。 |
| `Sandbox.pause`、`kill` | `OperationSuccessResult` 字典。没有业务字段时得到 `{}`。 |

常规创建或重连后可以直接操作 `sb.commands`、`sb.files`、`sb.pty`。使用自定义网关的配置见[手动指定实例地址](data.md#手动指定实例地址)。

## 嵌套输入字段

将配置作为 Python 字典传入。`*` 表示该字典中的必填项。各方法支持的参数见对应方法的参数表。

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
| `LayerTemplateMountOptions` | `mount_dir*: str`、`layer_templates*: list[LayerTemplateRefOptions]` |
| `LayerTemplateRefOptions` | `layer_template_id*: str` |
| `ListSnapshotsResourceTagsItem` | `tag_key: str`、`tag_value: str` |
| `ListTemplatesResourceTagsItem` | `tag_key: str`、`tag_value: str` |
| `ManagedIdentityConfig` | `name*: str`、`session_policy: dict[str, Any]`、`role_domains: list[str]`、`fail_strategy: 'block' / 'allow'`、`oauth: OAuthConfig` |
| `OAuthConfig` | `m2m: list[OAuthProviderOptions]`、`user_federation: list[OAuthProviderOptions]`、`user_assertion_ref: str`、`user_id: str`、`authorization_state: str`、`callback_url: str` |
| `OAuthProviderOptions` | `provider*: str`、`scopes: list[str]`、`credential_ref: str`、`custom_parameters: dict[str, Any]` |
| `OSSVolumeConfig` | `bucket_name*: str`、`bucket_path: str`、`endpoint*: str`、`read_only: bool` |
| `PublicUpdateTemplateBuildNetworkConfigOptions` | `vpc_id: str / None`、`v_switch_id: str / None`、`security_group_id: str / None` |
| `PublicUpdateTemplateLogConfigOptions` | `project: str / None`、`logstore: str / None` |
| `PublicUpdateTemplateRegistryAuthConfigOptions` | `user_name: str / None`、`password: str / None` |
| `PublicUpdateTemplateRegistryCertConfigOptions` | `insecure: bool / None` |
| `PublicUpdateTemplateRegistryConfigOptions` | `auth_config: PublicUpdateTemplateRegistryAuthConfigOptions / None`、`cert_config: PublicUpdateTemplateRegistryCertConfigOptions / None` |
| `PublicUpdateTemplateVPCConfigOptions` | `vpc_id: str / None`、`security_group_id: str / None`、`v_switch_ids: list[str] / None`、`role: str / None` |
| `ResourceTagOptions` | `tag_key*: str`、`tag_value*: str` |
| `SandboxIdentityConfig` | `managed_identity: ManagedIdentityConfig` |
| `SandboxNetworkCreateConfig` | `allow_internet_access: bool`、`allow_public_traffic: bool`、`allow_out: list[str]`、`deny_out: list[str]`、`mask_request_host: str`、`rules: dict[str, list[HttpHeaderRuleOptions]]` |
| `SandboxNetworkUpdateOptions` | `allow_out: list[str]`、`deny_out: list[str]`、`allow_internet_access: bool`、`rules: dict[str, list[HttpHeaderRuleOptions]]` |
| `SandboxVolumeMountOptions` | `name*: str`、`path*: str` |
| `TemplateBuildConfig` | `image*: str`、`vpc_config: CreateTemplateBuildNetworkConfigOptions`、`registry_config: CreateTemplateRegistryConfigOptions`、`os_type: str`、`start_command: str`、`ready_command: str`、`steps: list[TemplateBuildStepOptions]`、`install_storage_clients: bool` |
| `TemplateBuildStepOptions` | `type*: 'USER' / 'WORKDIR' / 'ENV' / 'RUN'`、`args*: list[str]` |
| `TemplateBuildUpdateConfig` | `image: str / None`、`network_config: PublicUpdateTemplateBuildNetworkConfigOptions / None`、`registry_config: PublicUpdateTemplateRegistryConfigOptions / None`、`start_command: str / None`、`ready_command: str / None`、`steps: list[TemplateBuildStepOptions] / None`、`install_storage_clients: bool / None` |
| `TemplateRuntimeConfig` | `cpu: float`、`memory_size: int`、`disk_size: int`、`allow_internet_access: bool`、`egress_vpc_config: CreateTemplateVPCConfigOptions`、`allowed_vpcs: list[str] / None`、`log_config: CreateTemplateLogConfigOptions` |
| `TemplateRuntimeUpdateConfig` | `cpu: float / None`、`memory_size: int / None`、`disk_size: int / None`、`allow_internet_access: bool / None`、`egress_vpc_config: PublicUpdateTemplateVPCConfigOptions / None`、`allowed_vpcs: list[str] / None`、`log_config: PublicUpdateTemplateLogConfigOptions / None` |
| `UpdateVolumeAgenticFsVolumeConfig` | `server_addr*: str`、`user_id: int`、`group_id: int` |
| `UpdateVolumeVpcConfig` | `vpc_id*: str`、`security_group_id*: str`、`v_switch_ids*: list[str]` |
| `VpcConfig` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]` |
| `WarmPoolCapacityPolicyOptions` | `min_ready_sandboxes*: int`、`scheduled_policies: list[WarmPoolScheduledPolicyOptions]` |
| `WarmPoolScheduledPolicyOptions` | `name*: str`、`schedule_expression*: str`、`start_time: str`、`end_time: str`、`time_zone: str`、`target*: int` |

## 控制返回对象

通过下表的属性读取结果。`UNSET` 表示没有可用值，`None` 表示返回了空值。返回对象还提供 `api_metadata` 和 `extra_fields`。

| 返回类型 | 属性 |
| --- | --- |
| `AgenticBucketVolumeConfigInfo` | `agentic_bucket: str`、`bucket_name: str`、`bucket_path: str`、`endpoint: str`、`read_only: bool` |
| `AgenticFSVolumeConfigInfo` | `server_addr: str`、`user_id: int`、`group_id: int`、`agentic_space_id: str`、`access_point_id: str`、`file_system_id: str` |
| `ApiKeyCreateResult` | `code: str`、`message: str`、`request_id: str`、`api_key: ApiKeyInfo` |
| `ApiKeyGetResult` | `code: str`、`message: str`、`request_id: str`、`api_key: ApiKeyInfo` |
| `ApiKeyInfo` | `api_key_id: str`、`api_key_value: str`、`api_key_mask: str`、`name: str`、`user_id: str`、`username: str`、`created_time: str`、`expire_time: str`、`last_used_time: str`、`team_id: str`、`team_name: str`、`resource_group_id: str`、`status: str`、`team_qos: 'economy' / 'default' / 'performance'`、`source: str`、`ip_whitelist: list[IPConfigInfo]`、`ip_blacklist: list[IPConfigInfo]`、`allowed_vpcs: list[str]` |
| `ApiKeyPage` | `request_id: str`、`code: str`、`message: str`、`api_keys: list[ApiKeyInfo]`、`max_results: int`、`next_token: str` |
| `ApiKeyResetResult` | `code: str`、`message: str`、`request_id: str`、`api_key: ApiKeyInfo` |
| `ApiKeyUpdateResult` | `code: str`、`message: str`、`request_id: str`、`api_key: ApiKeyInfo` |
| `IPConfigInfo` | `ip_address: str`、`description: str` |
| `JuiceFSVolumeConfigInfo` | `name: str`、`base_url: str`、`remote_dir: str`、`args: list[str]` |
| `L4EndpointAllocateResult` | `code: str`、`message: str`、`request_id: str`、`endpoint: L4EndpointInfo` |
| `L4EndpointInfo` | `host: str`、`port: int`、`internal_port: int`、`protocol: str` |
| `OSSVolumeConfigInfo` | `bucket_name: str`、`bucket_path: str`、`endpoint: str`、`read_only: bool` |
| `OperationSuccessResult` | 可选字典键 `code`、`message`、`request_id`，值为 `str`。没有业务字段时为 `{}`。HTTP 跟踪信息在 `api_metadata` 上。 |
| `PublicTemplateBuildConfigInfo` | `image: str`、`network_config: PublicTemplateBuildNetworkConfigInfo`、`os_type: str`、`start_command: str`、`ready_command: str`、`steps: list[PublicTemplateStepInfo]`、`install_storage_clients: bool` |
| `PublicTemplateBuildNetworkConfigInfo` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |
| `PublicTemplateLogConfigInfo` | `project: str`、`logstore: str` |
| `PublicTemplateRuntimeConfigInfo` | `cpu: float`、`memory_size: int`、`disk_size: int`、`allow_internet_access: bool`、`egress_vpc_config: PublicTemplateVPCConfigInfo`、`allowed_vpcs: list[str]`、`log_config: PublicTemplateLogConfigInfo` |
| `PublicTemplateStatusInfo` | `state: 'building' / 'ready' / 'updating' / 'updateFailed' / 'error'`、`reason: PublicTemplateStatusReasonInfo`、`finished_at: str` |
| `PublicTemplateStatusReasonInfo` | `message: str`、`step: str` |
| `PublicTemplateStepInfo` | `type: str`、`args: list[str]` |
| `PublicTemplateVPCConfigInfo` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]`、`role: str` |
| `QuotaGetResult` | `quota: QuotaInfo`、`usage: QuotaUsageInfo`、`request_id: str`、`code: str`、`message: str` |
| `QuotaInfo` | `tag_value: str`、`cpu: float`、`memory_size: int`、`instance_count: int`、`scaling_cpu_per_minute: int`、`create_snapshot_concurrency: int`、`pause_concurrency: int`、`resume_concurrency: int`、`create_sandbox_concurrency: int` |
| `QuotaPage` | `quotas: list[QuotaInfo]`、`next_token: str`、`request_id: str`、`code: str`、`message: str`、`max_results: int` |
| `QuotaUpdateResult` | `quota: QuotaInfo`、`usage: QuotaUsageInfo`、`request_id: str`、`code: str`、`message: str` |
| `QuotaUsageInfo` | `cpu: float`、`memory_size: int`、`instance_count: int`、`scaling_cpu_per_minute: float`、`create_snapshot_concurrency: int`、`pause_concurrency: int`、`resume_concurrency: int`、`create_sandbox_concurrency: int` |
| `ResourceTagInfo` | `tag_key: str`、`tag_value: str` |
| `SandboxConnectionInfo` | `sandbox_id: str`、`team_id: str`、`state: str`、`pause_mode: 'full' / 'filesystem'`、`created_at: str`、`updated_at: str`、`started_at: str`、`metadata: dict[str, str]`、`cpu: float`、`memory_size: int`、`disk_size: int`、`network: SandboxNetworkInfo`、`resource_tags: list[ResourceTagInfo]`、`template_id: str`、`template_name: str`、`snapshot_id: str`、`end_at: str`、`timeout: int`、`on_timeout: 'kill' / 'pause' / 'pause_filesystem'`、`auto_resume: bool`、`idle_timeout: int`、`paused_retention: int`、`domain: str`、`access_token: str`、`traffic_access_token: str` |
| `SandboxConnectionResult` | `code: str`、`message: str`、`request_id: str`、`sandbox: SandboxConnectionInfo` |
| `SandboxInfo` | `sandbox_id: str`、`team_id: str`、`state: str`、`pause_mode: 'full' / 'filesystem'`、`created_at: str`、`updated_at: str`、`started_at: str`、`metadata: dict[str, str]`、`cpu: float`、`memory_size: int`、`disk_size: int`、`network: SandboxNetworkInfo`、`resource_tags: list[ResourceTagInfo]`、`template_id: str`、`template_name: str`、`snapshot_id: str`、`end_at: str`、`timeout: int`、`on_timeout: 'kill' / 'pause' / 'pause_filesystem'`、`auto_resume: bool`、`idle_timeout: int`、`paused_retention: int` |
| `SandboxNetworkInfo` | `allow_public_traffic: bool`、`mask_request_host: str`、`allow_internet_access: bool`、`allow_out: list[str]`、`deny_out: list[str]` |
| `SandboxPage` | `code: str`、`message: str`、`request_id: str`、`sandboxes: list[SandboxInfo]`、`max_results: int`、`next_token: str` |
| `SandboxResult` | `code: str`、`message: str`、`request_id: str`、`sandbox: SandboxInfo` |
| `SnapshotCreateResult` | `code: str`、`message: str`、`request_id: str`、`snapshot: SnapshotInfo` |
| `SnapshotGetResult` | `code: str`、`message: str`、`request_id: str`、`snapshot: SnapshotInfo` |
| `SnapshotInfo` | `snapshot_id: str`、`name: str`、`tag: str`、`team_id: str`、`team_name: str`、`user_id: str`、`resource_group_id: str`、`status: str`、`cpu_count: float`、`memory_mb: int`、`source_sandbox_id: str`、`created_time: str`、`expired_time: str`、`resource_tags: list[SnapshotInfoResourceTagsItem]` |
| `SnapshotInfoResourceTagsItem` | `tag_key: str`、`tag_value: str` |
| `SnapshotPage` | `snapshots: list[SnapshotInfo]`、`next_token: str`、`max_results: int` |
| `TeamCreateResult` | `code: str`、`message: str`、`request_id: str`、`team: TeamInfo` |
| `TeamGetResult` | `code: str`、`message: str`、`request_id: str`、`team: TeamInfo` |
| `TeamInfo` | `team_id: str`、`name: str`、`user_id: str`、`description: str`、`created_time: str`、`resource_group_id: str`、`allow_update_team_name: bool`、`status: str`、`qos: 'economy' / 'default' / 'performance'`、`read_only: bool` |
| `TeamPage` | `request_id: str`、`code: str`、`message: str`、`teams: list[TeamInfo]`、`max_results: int`、`next_token: str`、`total: int` |
| `TeamUpdateResult` | `code: str`、`message: str`、`request_id: str`、`team: TeamInfo` |
| `TemplateCacheCreateResult` | `code: str`、`message: str`、`request_id: str`、`template_cache: TemplateCacheInfo` |
| `TemplateCacheGetResult` | `code: str`、`message: str`、`request_id: str`、`template_cache: TemplateCacheInfo` |
| `TemplateCacheInfo` | `team_id: str`、`template_id: str`、`status: str`、`status_reason: str`、`progress: int`、`created_time: str`、`image_digest: str`、`image_size_mb: int`、`ready_time: str` |
| `TemplateCachePage` | `request_id: str`、`code: str`、`message: str`、`template_caches: list[TemplateCacheInfo]`、`next_token: str`、`max_results: int` |
| `TemplateCreateResult` | `code: str`、`message: str`、`request_id: str`、`template: TemplateInfo` |
| `TemplateGetResult` | `code: str`、`message: str`、`request_id: str`、`template: TemplateInfo` |
| `TemplateInfo` | `qos: 'economy' / 'default' / 'performance'`、`template_id: str`、`name: str`、`team_id: str`、`team_name: str`、`resource_group_id: str`、`runtime_config: PublicTemplateRuntimeConfigInfo`、`build_config: PublicTemplateBuildConfigInfo`、`created_time: str`、`status: PublicTemplateStatusInfo`、`resource_tags: list[TemplateInfoResourceTagsItem]`、`template_type: 'default' / 'layer'` |
| `TemplateInfoResourceTagsItem` | `tag_key: str`、`tag_value: str` |
| `TemplatePage` | `request_id: str`、`code: str`、`message: str`、`templates: list[TemplateInfo]`、`next_token: str`、`max_results: int` |
| `TemplateUpdateResult` | `code: str`、`message: str`、`request_id: str`、`template: TemplateInfo` |
| `VolumeCreateResult` | `code: str`、`message: str`、`request_id: str`、`volume: VolumeInfo` |
| `VolumeGetResult` | `code: str`、`message: str`、`request_id: str`、`volume: VolumeInfo` |
| `VolumeInfo` | `volume_id: str`、`name: str`、`team_id: str`、`resource_group_id: str`、`storage_class: str`、`status: str`、`status_reason: str`、`created_at: str`、`updated_at: str`、`oss_volume_config: OSSVolumeConfigInfo`、`agentic_fs_volume_config: AgenticFSVolumeConfigInfo`、`role: str`、`vpc_config: VolumeInfoVpcConfig`、`agentic_bucket_volume_config: AgenticBucketVolumeConfigInfo`、`juice_fs_volume_config: JuiceFSVolumeConfigInfo` |
| `VolumeInfoVpcConfig` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]` |
| `VolumePage` | `request_id: str`、`code: str`、`message: str`、`volumes: list[VolumeInfo]`、`max_results: int`、`next_token: str` |
| `VolumeUpdateResult` | `code: str`、`message: str`、`request_id: str`、`volume: VolumeInfo` |
| `WarmPoolCapacityPolicyInfo` | `min_ready_sandboxes: int`、`scheduled_policies: list[WarmPoolScheduledPolicyInfo]` |
| `WarmPoolConfigInfo` | `team_id: str`、`template_id: str`、`capacity_policy: WarmPoolCapacityPolicyInfo`、`deleting: bool` |
| `WarmPoolCreateResult` | `code: str`、`message: str`、`request_id: str`、`warm_pool: WarmPoolInfo` |
| `WarmPoolGetResult` | `code: str`、`message: str`、`request_id: str`、`warm_pool: WarmPoolInfo` |
| `WarmPoolInfo` | `team_id: str`、`template_id: str`、`capacity_policy: WarmPoolCapacityPolicyInfo`、`deleting: bool`、`source_unavailable: bool`、`target_capacity: int`、`ready: int / None`、`preparing: int / None`、`releasing: int / None`、`capacity_observed_time: str / None`、`current_error: str / None` |
| `WarmPoolPage` | `request_id: str`、`code: str`、`message: str`、`warm_pools: list[WarmPoolConfigInfo]`、`max_results: int`、`next_token: str / None` |
| `WarmPoolScheduledPolicyInfo` | `name: str`、`schedule_expression: str`、`start_time: str`、`end_time: str`、`time_zone: str`、`target: int` |
| `WarmPoolUpdateResult` | `code: str`、`message: str`、`request_id: str`、`warm_pool: WarmPoolInfo` |
