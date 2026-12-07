# 0.0.1-preview 方法手册与返回示例

本手册适用于 Python 包 `0.0.1rc0`。方法示例列出调用和所选字段的真实输出。尖括号中的 ID、凭据或内存地址已替换。异步入口以 `Async` 开头，例如 `client.AsyncSandbox`。命令、文件和终端使用 E2B Python 2.51.0。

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

管理模板、团队等资源时配置 RAM 凭据。管理 Sandbox 和分配 TCP 端口时使用所属 Team 的 API Key。可以显式提供 Key，也可以让 SDK 用 RAM 查找该 Team 中唯一有效且能读取明文的 Key。示例中的 `team_id`、`sandbox_id`、`template_id` 填自己有权使用的资源 ID。`marker` 填为此次操作选定的唯一名称。写入、暂停和删除示例会实际改变资源。[配置凭据](configuration.md)

Python 参数和配置字典使用小写加下划线，例如 `template_id`。自己填写的环境变量、请求头和元数据键保留原样。各资源方法还可传 `request_timeout`（请求超时，单位为秒）和 `api_headers`（附加请求头字典）。返回对象的字段值为 `UNSET` 时，表示没有该字段的值。若服务明确返回空值，则字段值为 `None`。

同步和异步的 `list()` 都返回分页器。用 `rows = pages.next_items()` 或 `rows = await pages.next_items()` 读一页，遍历 `rows` 取得各个条目。`pages.last_result` 包含刚读到的整页结果。手动续页时沿用原查询的 Team、资源和筛选条件。

调用失败会抛出异常。服务返回错误时可捕获 `CloudApiError`，preview 不支持的选项可能抛出 `PreviewUnsupportedError`。

## Sandbox

### `Sandbox.create`

选择一种创建方式。按模板 ID 传 `template_id`。按二代普通模板名传 `template_name`，并给 RAM 身份授予该 Team 的 `sandbox:ListTemplates` 权限。按快照名传 `snapshot_name="TeamName/name[:tag]"`。只配置 Team API Key 时也能按真实模板 ID 或快照全名创建。

返回实例 `sb`。用 `sb.sandbox_id` 读取实例 ID，用 `sb.commands.run(...)` 执行命令。后续要管理模板时，请保存传入的模板 ID，`sb.result.sandbox.template_id` 可能是模板别名。

**返回类型**　`Sandbox / AsyncSandbox`。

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

**杭州服务实测输出**

```text
{'response_type': 'SandboxConnectionResult', 'sandbox_type': 'Sandbox', 'template_id': 'python-hello-gen2', 'sandbox_id': '<sandbox-id>'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `client_token` | `str` | 请省略 | — |
| `template_id` | `str` | 按模板 ID 创建时必填 | 填真实模板 ID。preview 不接受 UUID 格式的模板 ID |
| `template_name` | `str` | 可省 | 目标 Team 中唯一匹配的二代普通模板名称。需要 RAM 的 `sandbox:ListTemplates` 权限 |
| `snapshot_id` | `str` | 请省略 | 按快照全名创建时传 `snapshot_name` |
| `snapshot_name` | `str` | 可省 | 使用 `TeamName/name[:tag]`。无法覆盖源实例的环境变量、挂载卷、VPC 或身份配置 |
| `timeout` | `int` | 可省 | 实例运行时限，0 至 604800 秒。传 0 使用服务默认值，1 至 59 秒按 60 秒计算 |
| `on_timeout` | `'kill' / 'pause' / 'pause_filesystem'` | 可省 | `kill` 或 `pause`，完整暂停需模板支持 |
| `auto_resume` | `bool` | 可省 | 传 `True` 时同时设置 `on_timeout="pause"` |
| `idle_timeout` | `int` | 请省略 | — |
| `paused_retention` | `int` | 请省略 | — |
| `metadata` | `dict[str, str]` | 可省 | — |
| `env_vars` | `dict[str, str]` | 可省 | — |
| `resource_tags` | `list[ResourceTagOptions]` | 请省略 | — |
| `network` | `SandboxNetworkCreateConfig` | 可省 | 传 `{"allow_public_traffic": False}` 可禁止匿名访问业务端口 |
| `iam` | `SandboxIdentityConfig` | 可省 | 可设置托管身份的名称、会话策略、角色域名和失败策略。请选择托管身份，省略 OAuth 配置 |
| `ingress_vpc_config` | `VpcConfig` | 可省 | 四层入站端口转发使用的 VPC、交换机与安全组 |
| `egress_vpc_config` | `VpcConfig` | 可省 | 访问 VPC 资源使用的出口网络 |
| `volume_mounts` | `list[SandboxVolumeMountOptions]` | 可省 | 从模板创建时按卷名和绝对路径挂载 |
| `sandbox_id` | `str` | 可省 | 使用获准的自定义实例 ID |
| `layer_template_mounts` | `list[LayerTemplateMountOptions]` | 请省略 | — |

要让实例访问私网资源，在 `egress_vpc_config` 中填写同地域的 VPC、交换机和安全组 ID。

```python
sb = client.Sandbox.create(
    template_id=template_id, team_id=team_id,
    egress_vpc_config={"vpc_id": vpc_id, "v_switch_ids": [v_switch_id],
                       "security_group_id": security_group_id},
    network={"allow_public_traffic": False},
)
try:
    result = sb.commands.run("printf 'SDK-EGRESS-CMD\\n'", timeout=8, request_timeout=5)
    print(result.exit_code, repr(result.stdout))
finally:
    sb.kill()
```

**杭州二代实例实测输出**

```text
0 'SDK-EGRESS-CMD\n'
```

从 VPC 内连接沙箱的 TCP 服务时，另需在创建时指定 `ingress_vpc_config` 并申请端口。

### `Sandbox.list`

可按 `running`、`paused`、`snapshotting`、`snapshot_failed` 或 `terminated` 筛选。省略 `state` 时包含所有可见状态，省略 `max_results` 时每页最多 20 项。`pages.last_result` 返回 `SandboxPage`，每个条目是 `SandboxInfo`。刚删除的实例可能暂时还查不到。preview 不接受 `template_id` 或 `resource_tags` 筛选。

**返回类型**　`CloudPaginator[SandboxInfo, SandboxPage]`。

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

**杭州服务实测输出**

```text
{'page_type': 'SandboxPage', 'entry_type': 'SandboxInfo', 'sandbox_id': '<sandbox-id>', 'state': 'running'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `next_token` | `str / None` | 可省 | 服务默认 `None`，至少 1 个字符 |
| `template_id` | `str` | 请省略 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100` |
| `state` | `list[str]` | 可省 | 可选 `running`、`paused`、`snapshotting`、`snapshot_failed`、`terminated` |
| `resource_tags` | `list[ResourceTagOptions]` | 请省略 | — |

### `Sandbox.get_info`

用 `info.state` 读取实例状态。查询不到已知实例时可能收到 404。停止轮询的写法见[查询示例](sandbox-states.md#停止跟踪一个实例)。

**返回类型**　`SandboxInfo`。

```python
info = sb.get_info()
print({"response_type": type(info).__name__,
       "state": info.state, "cpu": info.cpu, "memory_size": info.memory_size,
       "disk_size": info.disk_size, "team_id": info.team_id})
```

**杭州服务实测输出**

```text
{'response_type': 'SandboxInfo', 'state': 'running', 'cpu': 2, 'memory_size': UNSET, 'disk_size': UNSET, 'team_id': UNSET}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `sandbox_id` | `str` | 必填 | 至少 1 个字符 |

### `Sandbox.update`

每次传 `timeout` 或 `network` 中的一项。更新网络时请传入所有要保留的规则。要读取更新后的设置，请调用 `sb.get_info()`。

**返回类型**　`SandboxInfo`。

```python
result = sb.update(timeout=900)
print({"response_type": type(result).__name__,
       "sandbox_id": result.sandbox_id, "timeout": result.timeout})
```

**杭州服务实测输出**

```text
{'response_type': 'SandboxInfo', 'sandbox_id': UNSET, 'timeout': UNSET}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `sandbox_id` | `str` | 必填 | 至少 1 个字符 |
| `timeout` | `int` | 可省 | 1 至 604740 秒。1 至 59 秒按 60 秒计算 |
| `idle_timeout` | `int / None` | 请省略 | — |
| `network` | `SandboxNetworkUpdateOptions` | 可省 | — |
| `volume_mounts` | `list[SandboxVolumeMountOptions]` | 请省略 | — |

### `Sandbox.pause`

暂停支持完整暂停的二代实例，省略 `memory` 或传 `True`。用 `sb.connect()` 恢复运行并继续使用原来的文件。

**返回类型**　`OperationSuccessResult`，可当作字典使用。

```python
result = sb.pause()
print(result)
```

**杭州服务实测输出**

```text
{}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `sandbox_id` | `str` | 必填 | 至少 1 个字符 |
| `memory` | `bool` | 可省 | preview 仅接受 `True` 或省略 |

### `Sandbox.connect`

传入 `sandbox_id` 连接实例。省略 `timeout` 时为 300 秒，1 至 59 秒按 60 秒计算。重连可能会恢复实例或延长运行时间。再次调用 `sb.connect()` 后，请从 `sb` 重新取得 `commands`、`files` 或 `pty`。

**返回类型**　`Sandbox / AsyncSandbox`。

```python
connected = await client.AsyncSandbox.connect(
    sandbox_id=sandbox_id, team_id=team_id, timeout=900,
)
result = connected.result
print({"response_type": type(result).__name__,
       "same_instance": result.sandbox.sandbox_id == sandbox_id})
```

**杭州服务实测输出**

```text
{'response_type': 'SandboxConnectionResult', 'same_instance': True}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `sandbox_id` | `str` | 必填 | 至少 1 个字符 |
| `timeout` | `int` | 可省 | 服务默认 `300`，1 至 604740 秒。1 至 59 秒按 60 秒计算 |
| `memory` | `bool` | 可省 | preview 仅接受 `True` 或省略 |

### `Sandbox.kill`

释放实例。服务未返回其他字段时，`print(result)` 输出 `{}`。

**返回类型**　`OperationSuccessResult`，可当作字典使用。

```python
result = sb.kill()
print(result)
```

**杭州服务实测输出**

```text
{}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `sandbox_id` | `str` | 必填 | 至少 1 个字符 |

### `Sandbox.allocate_l4_endpoint`

为运行中的实例分配私网 TCP 地址。账号须开通入站 VPC，创建实例时须传 `ingress_vpc_config`。Team Key 需要配置入站 VPC 和分配端点的权限。实例中的服务应监听 `0.0.0.0` 和指定的 `internal_port`。从该 VPC 或与它连通的网络访问返回的地址。[四层直连使用条件](https://help.aliyun.com/zh/agent-sandbox/access-a-sandbox-tcp-port)

**返回类型**　`L4EndpointInfo`。同一实例再次为同一端口申请地址时，可复用已有端点。

```python
endpoint = client.Sandbox.allocate_l4_endpoint(sandbox_id, team_id=team_id, internal_port=8080)
print(endpoint.host, endpoint.port, endpoint.internal_port, endpoint.protocol)
```

未开通入站 VPC 时，创建实例可能报 `ingress vpc is not enabled for this account`。下面是在杭州对一个没有入站 VPC 的实例调用此方法时得到的错误。

```python
try:
    client.Sandbox.allocate_l4_endpoint(sandbox_id, team_id=team_id, internal_port=8080)
except CloudApiError as error:
    print(type(error).__name__, error.status_code, error.code)
```

```text
CloudApiError 503 503
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 实例所属 Team |
| `sandbox_id` | `str` | 必填 | 运行中实例的真实 ID |
| `internal_port` | `int` | 必填 | 1 到 65535，49983 为系统保留端口 |
| `protocol` | `str` | 可省 | TCP，默认 `tcp` |

## Template

以下示例使用 RAM 凭据操作同一个二代普通模板，先创建，最后删除。创建 Layer 需要额外权限，权限不足时会收到 `AccessDenied`。

### `Template.create`

必填 `team_id`、`name` 和 `build_config`。`name` 在 Team 内唯一，`build_config.image` 填该地域能拉取的镜像地址。返回的 `result.template` 只有 `template_id`。

**返回类型**　`TemplateCreateResult`。

```python
result = client.Template.create(
    name=marker, team_id=team_id,
    build_config={"image": image, "os_type": "linux-amd64"},
    runtime_config={"cpu": 2, "memory_size": 2048},
)
template_id = result.template.template_id
print(type(result).__name__, {"template_id": template_id})
```

**杭州服务实测输出**

```text
TemplateCreateResult {'template_id': '<template-id>'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `client_token` | `str` | 请省略 | — |
| `name` | `str` | 必填 | — |
| `runtime_config` | `TemplateRuntimeConfig / None` | 可省 | — |
| `build_config` | `TemplateBuildConfig / LayerTemplateBuildConfig / FinalTemplateRecipe` | 必填 | — |
| `resource_tags` | `list[CreateTemplateResourceTagsItem]` | 可省 | — |
| `template_type` | `'default' / 'layer'` | 普通模板可省，Layer 模板必填 | — |
| `qos` | `None` | 仅适用于 Layer 模板，可省 | — |

### `Template.list`

分页列出指定 Team 的二代普通模板和 Layer。按名称前缀查找时，在每一页用 `isinstance(item.name, str) and item.name.startswith(prefix)` 筛选。下面按模板 ID 查找。

**返回类型**　`CloudPaginator[TemplateInfo, TemplatePage]`，异步为 `AsyncCloudPaginator`。

```python
pages = client.Template.list(team_id=team_id, max_results=3)
while pages.has_next:
    rows = pages.next_items()
    match = next((t for t in rows if t.template_id == template_id), None)
    if match:
        print([{"template_id": match.template_id, "name": match.name, "template_type": match.template_type}])
        break
```

**杭州服务实测输出**

```text
[{'template_id': '<template-id>', 'name': '<template-name>', 'template_type': 'default'}]
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `max_results` | `int` | 可省 | — |
| `next_token` | `str / None` | 可省 | — |
| `resource_tags` | `list[ListTemplatesResourceTagsItem]` | 可省 | — |
| `resource_tags[].tag_key` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `str` | 可省 | — |

### `Template.get_info`

传入 `template_id` 和 `team_id`。从 `result.template.status.state` 读取构建状态，`"ready"` 表示模板可用。

**返回类型**　`TemplateGetResult`。

```python
result = client.Template.get_info(template_id, team_id=team_id)
item = result.template
print(type(result).__name__, {"template_id": item.template_id, "state": item.status.state,
                              "memory_size": item.runtime_config.memory_size})
```

**杭州服务实测输出**

```text
TemplateGetResult {'template_id': '<template-id>', 'state': 'ready', 'memory_size': 2048}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

### `Template.update`

传入 `template_id`、`team_id` 和要修改的配置。只支持二代普通模板，需要查询和更新权限。返回的 `result.template` 只有 `template_id`。

**返回类型**　`TemplateUpdateResult`。

```python
result = client.Template.update(
    template_id, team_id=team_id, runtime_config={"memory_size": 3072},
)
item = client.Template.get_info(template_id, team_id=team_id).template
print(type(result).__name__, {"template_id": result.template.template_id,
                              "memory_size_after_update": item.runtime_config.memory_size})
```

**杭州服务实测输出**

```text
TemplateUpdateResult {'template_id': '<template-id>', 'memory_size_after_update': 3072}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |
| `runtime_config` | `TemplateRuntimeUpdateConfig / None` | 可省 | 只传要修改的字段。清空入站 VPC 列表用 `{"allowed_vpcs": []}`。preview 不接受 `None` |
| `build_config` | `TemplateBuildUpdateConfig / None` | 可省 | 只传要修改的字段。preview 不接受 `None` |
| `qos` | `'economy' / 'default' / 'performance' / None` | 请省略 | — |

### `Template.delete`

传入 `template_id` 和 `team_id`，需要查询和删除权限。Layer 仍被其他资源引用时，删除可能失败。

**返回类型**　`OperationSuccessResult`。

```python
result = client.Template.delete(template_id, team_id=team_id)
print(type(result).__name__, {"code": result["code"], "message": result["message"]})
```

**杭州服务实测输出**

```text
OperationSuccessResult {'code': '200', 'message': 'success'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

## Team

### `Team.create`

用 `name` 创建团队，从 `result.team.team_id` 读取 ID。preview 使用默认套餐，请省略 `qos`。

**返回类型**　`TeamCreateResult`。

```python
result = client.Team.create(name='sdk-shape-dd95e641a25f', description='Explicit SDK input and output')
print(type(result).__name__, {"name": result.team.name, "description": result.team.description, "status": result.team.status, "qos": result.team.qos})
```

**杭州服务实测输出**

```text
TeamCreateResult {'name': 'sdk-shape-dd95e641a25f', 'description': 'Explicit SDK input and output', 'status': 'active', 'qos': UNSET}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `description` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 请省略 | — |

### `Team.list`

用 `name` 或 `resource_group_id` 筛选。每页可取 1 至 100 个团队。`pages.next_items()` 返回当前页的团队列表。

**返回类型**　`CloudPaginator[TeamInfo, TeamPage]`。

```python
pages = client.AsyncTeam.list(name='sdk-shape-760e63e0d932', max_results=10)
items = [row for row in await pages.next_items() if row.team_id == team_id]
print([{"name": r.name, "status": r.status, "qos": r.qos} for r in items])
```

**杭州服务实测输出**

```text
[{'name': 'sdk-shape-760e63e0d932', 'status': 'active', 'qos': UNSET}]
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 1 至 100，默认 20 |
| `next_token` | `str / None` | 可省 | 服务默认 `None`，至少 1 个字符 |
| `qos` | `'economy' / 'default' / 'performance'` | 请省略 | — |

### `Team.get_info`

从 `result.team.name` 和 `result.team.team_id` 读取团队名称和 ID。如果没有可识别的套餐值，`result.team.qos` 为 `UNSET`。

**返回类型**　`TeamGetResult`。

```python
result = client.Team.get_info(team_id=team_id)
print(type(result).__name__, {"name": result.team.name, "description": result.team.description, "status": result.team.status, "qos": result.team.qos})
```

**杭州服务实测输出**

```text
TeamGetResult {'name': 'sdk-shape-dd95e641a25f', 'description': 'Explicit SDK input and output', 'status': 'active', 'qos': UNSET}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |

### `Team.update`

用 `name` 修改团队名称。preview 不支持修改套餐，请省略 `qos`。

**返回类型**　`TeamUpdateResult`。

```python
result = client.Team.update(team_id=team_id, description='Explicit SDK input and output updated')
print(type(result).__name__, {"name": result.team.name, "description": result.team.description, "status": result.team.status, "qos": result.team.qos})
```

**杭州服务实测输出**

```text
TeamUpdateResult {'name': 'sdk-shape-dd95e641a25f', 'description': 'Explicit SDK input and output updated', 'status': 'active', 'qos': UNSET}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `description` | `str` | 可省 | — |
| `name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 请省略 | — |

### `Team.delete`

删除 Team 前，先清理该 Team 下面的资源。

**返回类型**　`OperationSuccessResult`。

```python
result = client.Team.delete(team_id=team_id)
print(type(result).__name__, {"code": result.code})
```

**杭州服务实测输出**

```text
OperationSuccessResult {'code': '200'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |

## ApiKey

### `ApiKey.create`

为指定 Team 创建长期 Key。用 `result.api_key.api_key_id` 管理它，保存 `result.api_key.api_key_value` 供调用方使用。

**返回类型**　`ApiKeyCreateResult`。

```python
result = client.ApiKey.create(team_id=team_id, name="guide-key")
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**杭州服务实测输出**

```text
ApiKeyCreateResult {'name': 'guide-key', 'status': 'active'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `name` | `str` | 可省 | — |
| `expire_time` | `str` | 可省 | — |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions]` | 可省 | — |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions]` | 可省 | — |
| `allowed_vpcs` | `list[str] / None` | 可省 | — |

### `ApiKey.list`

限定为指定 Team。列表可能只返回 `api_key_mask`，掩码不能作为明文使用。`max_results` 支持 1 到 100，使用 `pages.last_result.api_keys` 读取当前页。

**返回类型**　`CloudPaginator[ApiKeyInfo, ApiKeyPage]`。

```python
pages = client.AsyncApiKey.list(team_id=team_id, max_results=10)
items = await pages.next_items()
print([{"name": r.name, "status": r.status} for r in items])
```

**杭州服务实测输出**

```text
[{'name': 'guide-key', 'status': 'active'}]
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `name` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `resource_group_id` | `str` | 可省 | — |
| `user_id` | `str` | 可省 | — |

### `ApiKey.get_info`

传入 `team_id` 和 `api_key_id`，从 `result.api_key` 读取名称、状态等字段。请勿打印完整 Key。

**返回类型**　`ApiKeyGetResult`。

```python
result = client.ApiKey.get_info(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**杭州服务实测输出**

```text
ApiKeyGetResult {'name': 'guide-key', 'status': 'active'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `api_key_id` | `str` | 必填 | — |

### `ApiKey.update`

需要查询和更新 Key 的权限。修改名称或状态时，省略 IP 和 VPC 字段可保留原限制。

**返回类型**　`ApiKeyUpdateResult`。

```python
result = client.ApiKey.update(team_id=team_id, api_key_id=api_key_id, name="guide-rotated")
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**杭州服务实测输出**

```text
ApiKeyUpdateResult {'name': 'guide-rotated', 'status': 'active'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `api_key_id` | `str` | 必填 | — |
| `name` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `expire_time` | `str` | 可省 | — |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions] / None` | 可省 | IP 白名单。白名单和黑名单只能有一组非空。传列表时，省略黑名单或传 `None` 会清空黑名单 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions] / None` | 可省 | IP 黑名单。传列表时，省略白名单或传 `None` 会清空白名单。两项都未传列表时保留原名单 |
| `allowed_vpcs` | `list[str] / None` | 可省 | 来源 VPC ID 列表。省略或 `None` 保留原设置，`[]` 移除 VPC 限制 |
| `empty_body` | `bool` | 可省 | 只传 `True` 会同时清空 IP 和 VPC 限制 |

### `ApiKey.reset`

传入 `team_id` 和 `api_key_id` 重置 Key，需要查询和重置权限。新值在 `result.api_key.api_key_value`，请替换调用方保存的旧值。

**返回类型**　`ApiKeyResetResult`。

```python
result = client.ApiKey.reset(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**杭州服务实测输出**

```text
ApiKeyResetResult {'name': 'guide-rotated', 'status': 'active'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `api_key_id` | `str` | 必填 | — |

### `ApiKey.delete`

先将 Key 的 `status` 改为 `"inactive"`，再按 `team_id` 和 `api_key_id` 删除。需要查询和删除权限。

**返回类型**　`OperationSuccessResult`。

```python
result = client.ApiKey.delete(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"code": result.code})
```

**杭州服务实测输出**

```text
OperationSuccessResult {'code': '200'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `api_key_id` | `str` | 必填 | — |

## Quota

### `Quota.list`

`item.tag_value` 是配额记录对应的 Team ID。按 Team 查询单条配额时，调用 `Quota.get_info(team_id=...)`。服务报告的容量从 `cpu`、`memory_size` 和 `instance_count` 读取。

**返回类型**　`CloudPaginator[QuotaInfo, QuotaPage]`。

```python
pages = client.AsyncQuota.list(max_results=100)
items = []
while pages.has_next and not items:
    items = [row for row in await pages.next_items() if row.tag_value == team_id]
print([{"cpu": r.cpu, "memory_size": r.memory_size, "instance_count": r.instance_count} for r in items])
```

**杭州服务实测输出**

```text
[{'cpu': 0, 'memory_size': 0, 'instance_count': 0}]
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |

### `Quota.get_info`

`result.quota` 是配额配置，`result.usage` 是用量。CPU 以核计，内存以 MB 计。Team 尚未配置配额时，可能收到 `ResourceQuotaNotFound`。

**返回类型**　`QuotaGetResult`。

```python
result = client.Quota.get_info(team_id=team_id)
print(type(result).__name__, {"cpu": result.quota.cpu, "memory_size": result.quota.memory_size, "instance_count": result.quota.instance_count, "usage_present": result.usage is not UNSET})
```

**杭州服务实测输出**

```text
QuotaGetResult {'cpu': 0, 'memory_size': 0, 'instance_count': 0, 'usage_present': True}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |

### `Quota.update`

`memory_size` 以 MB 计，正数须为 1024 的整数倍。传 `cpu=-1, memory_size=-1` 可同时清除这两项限制。`scaling_cpu_per_minute` 以核／分钟计，`create_sandbox_concurrency` 限制从快照创建实例的并发数。返回结果中 `usage` 为 `UNSET` 时，用 `Quota.get_info` 查询用量。

**返回类型**　`QuotaUpdateResult`。

```python
result = client.Quota.update(team_id=team_id, cpu=0, memory_size=0, instance_count=0)
print(type(result).__name__, {"cpu": result.quota.cpu, "memory_size": result.quota.memory_size, "instance_count": result.quota.instance_count, "usage_present": result.usage is not UNSET})
```

**杭州服务实测输出**

```text
QuotaUpdateResult {'cpu': 0, 'memory_size': 0, 'instance_count': 0, 'usage_present': False}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `cpu` | `float` | 可省 | ≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int` | 可省 | ≥ `-1`，格式 `int32` |
| `instance_count` | `int` | 可省 | 格式 `int32` |
| `scaling_cpu_per_minute` | `int / None` | 可省 | 格式 `int64` |
| `create_snapshot_concurrency` | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | `int` | 可省 | 格式 `int32` |

### `Quota.delete`

按 `team_id` 删除该 Team 的配额配置。成功后，可通过 `Quota.get_info(team_id=...)` 确认。

**返回类型**　`OperationSuccessResult`。

```python
result = client.Quota.delete(team_id=team_id)
print(type(result).__name__, {"code": result.code})
```

**杭州服务实测输出**

```text
OperationSuccessResult {'code': '200'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |

## Volume

### `Volume.create`

用 `name` 为卷命名，并指定一种存储配置，例如 `oss_volume_config`。需要配置角色或网络时，传 `role` 和 `vpc_config`。创建后从 `result.volume.volume_id` 取卷 ID。

**返回类型**　`VolumeCreateResult`。

```python
oss_config = {"bucket_name": bucket_name, "bucket_path": "/input/",
              "read_only": True, "endpoint": "oss-cn-hangzhou.aliyuncs.com"}
result = await client.AsyncVolume.create(name=volume_name, team_id=team_id, oss_volume_config=oss_config)
print({'type': type(result).__name__,
       'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

**杭州服务实测输出**

```text
{'type': 'VolumeCreateResult', 'bucket_path': '/input/', 'read_only': True}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | — |
| `role` | `str` | 可省 | — |
| `vpc_config` | `CreateVolumeVpcConfig` | 可省 | — |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `CreateVolumeAgenticFsVolumeConfig` | 可省 | — |

### `Volume.list`

按 `team_id` 列出卷，可用 `name`、`status` 或 `storage_class` 等字段筛选。每项通过 `item.name` 读取卷名。

**返回类型**　`CloudPaginator[VolumeInfo, VolumePage]`。

```python
pages = client.AsyncVolume.list(team_id=team_id, name=volume_name, max_results=20)
items = await pages.next_items()
result = pages.last_result
print({'type': type(result).__name__, 'count': len(result.volumes)})
```

**杭州服务实测输出**

```text
{'type': 'VolumePage', 'count': 1}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `name` | `str` | 可省 | — |
| `status` | `'CREATING' / 'AVAILABLE' / 'ERROR' / 'DELETING'` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `user_id` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 1 至 100，默认 20 |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `storage_class` | `'OSS' / 'AGENTIC_BUCKET' / 'AGENTIC_FS' / 'JUICE_FS'` | 可省 | — |

### `Volume.get_info`

从 `result.volume` 读取卷的名称 `name`、存储类型 `storage_class` 和对应的存储配置。`bucket_path` 是存储中的路径。

**返回类型**　`VolumeGetResult`。

```python
result = await client.AsyncVolume.get_info(team_id=team_id, volume_id=volume_id)
print({'type': type(result).__name__,
       'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

**杭州服务实测输出**

```text
{'type': 'VolumeGetResult', 'bucket_path': '/input/', 'read_only': True}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `volume_id` | `str` | 必填 | — |

### `Volume.update`

传入 `volume_id`、`team_id` 和要更新的存储配置。如果要改挂载角色或网络，请同时填写 `role` 和 `vpc_config`。

**返回类型**　`VolumeUpdateResult`。

```python
oss_config = {"bucket_name": bucket_name, "bucket_path": "/output/",
              "read_only": True, "endpoint": "oss-cn-hangzhou.aliyuncs.com"}
result = await client.AsyncVolume.update(team_id=team_id, volume_id=volume_id, oss_volume_config=oss_config)
print({'type': type(result).__name__,
       'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

**杭州服务实测输出**

```text
{'type': 'VolumeUpdateResult', 'bucket_path': '/output/', 'read_only': True}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `volume_id` | `str` | 必填 | — |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | — |
| `role` | `str / None` | 可省 | — |
| `vpc_config` | `UpdateVolumeVpcConfig / None` | 可省 | — |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `UpdateVolumeAgenticFsVolumeConfig` | 可省 | — |

### `Volume.delete`

传入 `volume_id` 和 `team_id` 删除卷配置。

**返回类型**　`OperationSuccessResult`。

```python
result = await client.AsyncVolume.delete(team_id=team_id, volume_id=volume_id)
```

卷删除完成后，可查询同一 ID 确认结果。

```python
try:
    await client.AsyncVolume.get_info(volume_id, team_id=team_id)
except CloudApiError as error:
    if error.status_code != 404 or error.code != "VolumeNotFound":
        raise
    print(type(result).__name__, error.code)
```

**杭州服务实测输出**

```text
OperationSuccessResult VolumeNotFound
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `volume_id` | `str` | 必填 | — |

## Snapshot

### `Snapshot.create`

传入运行中的二代实例 ID 和 Team ID，从 `result.snapshot` 读取 `snapshot_id` 和 `status`。

**返回类型**　`SnapshotCreateResult`。

```python
result = client.Snapshot.create(
    team_id=team_id, sandbox_id=sandbox_id, name=marker, request_timeout=90,
)
snapshot_id = result.snapshot.snapshot_id
print({"response_type": type(result).__name__,
       "same_source": result.snapshot.source_sandbox_id == sandbox_id,
       "snapshot_id": result.snapshot.snapshot_id, "status": result.snapshot.status})
```

**杭州服务实测输出**

```text
{'response_type': 'SnapshotCreateResult', 'same_source': True, 'snapshot_id': '<snapshot-id>', 'status': 'Available'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `client_token` | `str` | 请省略 | — |
| `sandbox_id` | `str` | 必填 | — |
| `snapshot_retention` | `int` | 请省略 | — |
| `name` | `str` | 可省 | — |
| `resource_tags` | `list[CreateSnapshotResourceTagsItem]` | 可省 | — |

### `Snapshot.list`

可按 `sandbox_id`、`name`、`resource_group_id` 或 `resource_tags` 筛选。`pages.next_items()` 返回一页快照。新快照可能暂时不在列表中，已知快照 ID 时可直接查详情。

**返回类型**　`CloudPaginator[SnapshotInfo, SnapshotPage]`。

```python
pages = client.Snapshot.list(team_id=team_id, sandbox_id=sandbox_id, max_results=50)
items = pages.next_items()
for item in items:
    if item.snapshot_id == snapshot_id:
        print({"type": type(item).__name__, "status": item.status,
               "same_source": item.source_sandbox_id == sandbox_id, "same_name": item.name == marker})
```

**杭州服务实测输出**

```text
{'type': 'SnapshotInfo', 'status': 'Available', 'same_source': True, 'same_name': True}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `sandbox_id` | `str` | 可省 | — |
| `name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `resource_tags` | `list[ListSnapshotsResourceTagsItem]` | 可省 | JSON 结构 |
| `resource_tags[].tag_key` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `str` | 可省 | — |

### `Snapshot.get_info`

传入 `snapshot_id` 和 `team_id`，从 `result.snapshot` 读取 `status` 和源实例的 `source_sandbox_id`。

**返回类型**　`SnapshotGetResult`。

```python
result = await client.AsyncSnapshot.get_info(snapshot_id, team_id=team_id)
print({"response_type": type(result).__name__,
       "snapshot_id": result.snapshot.snapshot_id, "status": result.snapshot.status})
```

**杭州服务实测输出**

```text
{'response_type': 'SnapshotGetResult', 'snapshot_id': '<snapshot-id>', 'status': 'Available'}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `snapshot_id` | `str` | 必填 | — |

### `Snapshot.delete`

用 `snapshot_id` 和 `team_id` 删除指定快照。

**返回类型**　`OperationSuccessResult`。

```python
result = await client.AsyncSnapshot.delete(snapshot_id, team_id=team_id)
after_delete = None
try:
    client.Snapshot.get_info(snapshot_id, team_id=team_id)
except CloudApiError as error:
    if error.status_code != 404 or error.code != "SnapshotNotFound":
        raise
    after_delete = error.status_code
print({"response_type": type(result).__name__,
       "get_after_delete": after_delete})
```

**杭州服务实测输出**

```text
{'response_type': 'OperationSuccessResult', 'get_after_delete': 404}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 至少 1 个字符 |
| `snapshot_id` | `str` | 必填 | — |

### 从快照恢复文件

在自己的临时实例 `sb` 上独立运行此例。`marker` 填一个新的快照名称，`team_name` 填该实例所属 Team 的名称。先写入文件，再创建快照。

```python
sb.files.write("/tmp/sdk-gen2-roundtrip", b"hello from the snapshot\n")
result = client.Snapshot.create(
    team_id=team_id, sandbox_id=sb.sandbox_id, name=marker, request_timeout=90,
)
snapshot_id = result.snapshot.snapshot_id
```

`client.Snapshot.get_info(snapshot_id, team_id=team_id).snapshot.status` 为 `"Available"` 后，可以按快照全名创建另一个实例。

```python
copy = client.Sandbox.create(team_id=team_id, snapshot_name=f"{team_name}/{marker}", timeout=480)
try:
    print(copy.sandbox_id != sb.sandbox_id)
    print(bytes(copy.files.read("/tmp/sdk-gen2-roundtrip", format="bytes")))
finally:
    copy.kill()
```

**杭州二代实例实测输出**

```text
True
b'hello from the snapshot\n'
```

释放源实例请调用 `sb.kill()`。快照可单独保留，需要删除时调用 `client.Snapshot.delete(snapshot_id, team_id=team_id)`。

## TemplateCache

### `TemplateCache.create`

本节示例使用一代模板启用缓存。要预热二代模板，请使用 [WarmPool](#warmpool)。`result.template_cache.status` 是当前状态，请等待该缓存就绪后使用。

**返回类型**　`TemplateCacheCreateResult`。

```python
result = client.TemplateCache.create(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__,
       'status': result.template_cache.status, 'progress': result.template_cache.progress})
```

**杭州服务实测输出**

```text
{'type': 'TemplateCacheCreateResult', 'status': 'creating', 'progress': 0}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

### `TemplateCache.list`

在指定 Team 查询缓存。可按 `template_id` 和 `status` 筛选。

**返回类型**　`CloudPaginator[TemplateCacheInfo, TemplateCachePage]`。

```python
pages = client.TemplateCache.list(team_id=team_id, template_id=template_id, status="ready")
rows = []
while pages.has_next:
    rows.extend(pages.next_items())
print({'type': type(rows).__name__,
       'items': [{'type': type(item).__name__, 'status': item.status, 'progress': item.progress} for item in rows]})
```

**杭州服务实测输出**

```text
{'type': 'list', 'items': [{'type': 'TemplateCacheInfo', 'status': 'ready', 'progress': 100}]}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |

### `TemplateCache.get_info`

核对 `result.template_cache.team_id`、`template_id` 和 `status`。

**返回类型**　`TemplateCacheGetResult`。

```python
result = client.TemplateCache.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__,
       'status': result.template_cache.status, 'progress': result.template_cache.progress})
```

**杭州服务实测输出**

```text
{'type': 'TemplateCacheGetResult', 'status': 'creating', 'progress': 0}
```

缓存就绪后，再次执行同一个查询，实际输出为

```text
{'type': 'TemplateCacheGetResult', 'status': 'ready', 'progress': 100}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | — |
| `team_id` | `str` | 必填 | — |

### `TemplateCache.delete`

用 `template_id` 和 `team_id` 删除缓存。

**返回类型**　`OperationSuccessResult`。

```python
result = client.TemplateCache.delete(team_id=team_id, template_id=template_id)
```

缓存删除完成后，可查询同一 ID 确认结果。

```python
try:
    client.TemplateCache.get_info(template_id, team_id=team_id)
except CloudApiError as error:
    if error.status_code != 404 or error.code != "TemplateCacheNotFound":
        raise
    print(type(result).__name__, error.code)
```

**杭州服务实测输出**

```text
OperationSuccessResult TemplateCacheNotFound
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | — |
| `team_id` | `str` | 必填 | — |

## WarmPool

### `WarmPool.create`

要求该 Team 和模板已开通预热池。通过 `capacity_policy.min_ready_sandboxes` 提交所需容量。

**返回类型**　`WarmPoolCreateResult`。

```python
result = await client.AsyncWarmPool.create(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 0})
print({'type': type(result).__name__,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

**杭州服务实测输出**

```text
{'type': 'WarmPoolCreateResult', 'min_ready_sandboxes': 0, 'ready': UNSET}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | — |

### `WarmPool.list`

列表返回配置摘要 `WarmPoolConfigInfo`。实际就绪容量从单项详情中读取。

**返回类型**　同步为 `CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`，异步为 `AsyncCloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`。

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

**杭州服务实测输出**

```text
AsyncCloudPaginator WarmPoolPage [{'type': 'WarmPoolConfigInfo', 'min_ready_sandboxes': 0, 'deleting': False}]
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |

### `WarmPool.get_info`

`result.warm_pool.target_capacity` 是目标数量，`ready` 是当前就绪数量。区分 `0`（数量为零）、`None`（暂无数值）和 `UNSET`（没有返回该字段）。`preparing`、`releasing`、`capacity_observed_time` 也可能为空。`current_error` 为 `None` 表示服务未报告错误。

**返回类型**　`WarmPoolGetResult`。

```python
result = await client.AsyncWarmPool.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

**杭州服务实测输出**

```text
{'type': 'WarmPoolGetResult', 'min_ready_sandboxes': 1, 'ready': 1}
```

下面的同步调用查询一个最低就绪数设为零的新预热池。

```python
result = client.WarmPool.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes,
       'ready': result.warm_pool.ready})
```

**杭州服务实测输出**

```text
{'type': 'WarmPoolGetResult', 'min_ready_sandboxes': 0, 'ready': 0}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

### `WarmPool.update`

用 `capacity_policy={"min_ready_sandboxes": N}` 设置该模板的预热目标。可再次查询详情确认实际就绪数量。

**返回类型**　`WarmPoolUpdateResult`。

```python
result = await client.AsyncWarmPool.update(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 1})
print({'type': type(result).__name__,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

**杭州服务实测输出**

```text
{'type': 'WarmPoolUpdateResult', 'min_ready_sandboxes': 1, 'ready': UNSET}
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | — |

### `WarmPool.delete`

用 `template_id` 和 `team_id` 删除预热池。释放在后台进行。

**返回类型**　`OperationSuccessResult`。

```python
result = await client.AsyncWarmPool.delete(team_id=team_id, template_id=template_id)
```

预热池删除完成后，可查询同一 ID 确认结果。

```python
try:
    await client.AsyncWarmPool.get_info(template_id, team_id=team_id)
except CloudApiError as error:
    if error.status_code != 404 or error.code != "WarmPoolNotFound":
        raise
    print(type(result).__name__, error.code)
```

**杭州服务实测输出**

```text
OperationSuccessResult WarmPoolNotFound
```

| Python 参数 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

## Sandbox 数据方法

下列示例中的 `sb` 由 `client.Sandbox.create()` 或 `connect()` 返回。异步实例使用 `client.AsyncSandbox`。异步实例在调用远端方法时使用 `await`。`get_host`、`download_url`、`upload_url` 在两种实例上都直接返回字符串。使用签名 URL 时，请求还需满足目标实例的访问策略。

下列输出来自杭州的二代 Linux 实例（envd 0.6.1）。使用标准地域地址时无需填写 envd 版本。PID、时间及文件事件顺序可能不同。实例 ID、签名和临时目录名中的随机部分（`<run>`）已隐去。

需要文件或终端的示例先在自己当前连接的临时实例上运行下面的准备代码。每次重跑请生成新的目录名。异步示例中的 `async_sb` 指向同一个实例。使用完毕后，可以释放自己为示例创建的临时实例。

```python
import secrets
from e2b import PtySize

root = "/tmp/sdk-acceptance-" + secrets.token_hex(8)
sb.files.make_dir(root)
```

### 参数和返回对象

| 参数 | Python 类型与约定 |
| --- | --- |
| `path`、`old_path`、`new_path`、`cwd`、`cmd`、`user` | 路径、命令及用户名为字符串。文件方法的路径属于实例。未指定 `user` 时按当前 envd 的用户规则执行。 |
| `pid`、`port`、`depth`、`size` | PID 和端口为整数。目录深度为整数，默认 1。终端尺寸用 `PtySize(rows=int, cols=int)`。 |
| `request_timeout`、`timeout`、`stream_idle_timeout`、`use_signature_expiration` | 前三者接受浮点秒数或 `None`。同步命令和 PTY 的流式调用保留 `request_timeout`，流的期限由 `timeout` 控制。异步调用还用 `request_timeout` 限制等待首个事件的时间。URL 签名有效期接受整数秒数或 `None`。 |
| `envs`、`metadata` | 字符串键值字典。命令的 `envs` 传给进程。写文件的 `metadata` 是自定义文件属性，在极速版写入时请省略。 |
| `background`、`stdin` | 命令的可选布尔参数，默认均为 `None`。前台返回 `CommandResult`，后台返回同步或异步进程句柄。需要向进程写入时以 `stdin=True` 启动。关闭标准输入要求 envd 至少 0.5.2。 |
| `on_stdout`、`on_stderr`、`on_pty`、`on_data` | 标准输出和错误回调接收 `str`，PTY 回调接收 `bytes`。同步后台命令在 `handle.wait` 传回调。异步命令在 `run` 或 `connect` 传回调，异步 PTY 创建或重连都必传 `on_data`。异步接口接受返回 `None` 的回调，也接受异步回调。 |
| `data`、`files` | 命令标准输入接收 `str` 或 `bytes`，PTY 输入接收 `bytes`。文件写入接收 `str`、`bytes` 或打开的 IO。批量写入接收列表，每项含远端 `path: str` 和上述类型的 `data`，结果为按调用返回的 `list[WriteInfo]`。 |
| `format`、`gzip`、`use_octet_stream` | 文件读取格式为三个字面值之一。压缩开关为布尔值。写入传输选择允许布尔值或 None，版本门槛见下文。 |
| `recursive`、`include_entry`、`allow_network_mounts`、`on_event`、`on_exit` | 三个监听开关为布尔值。异步必传的 `on_event` 接收 `FilesystemEvent`。可选 `on_exit` 接收异常或 None。同步在 `get_new_events()` 取事件。 |

<a id="sb-is_running"></a>

### `sb.is_running`

参数 `(request_timeout=None)`。返回 `bool`。

**输入**

```python
print(repr(sb.is_running(request_timeout=7)))
```

**杭州二代实例运行输出**

```text
True
```

检查实例内的命令和文件服务。

<a id="sb-download_url"></a>

### `sb.download_url`

参数 `(path, user=None, use_signature_expiration=None)`。返回 `str`。

**输入**

```python
from urllib.parse import parse_qs, urlsplit
path = root + "/for-download"
sb.files.write(path, b"download\x00sdk", request_timeout=7)
url = sb.download_url(path, use_signature_expiration=60)
print(repr(sorted(parse_qs(urlsplit(url).query))))
```

**杭州二代实例运行输出**

```text
['path', 'signature', 'signature_expiration']
```

返回值是带签名的 URL 字符串。这里仅打印查询参数名。受保护的实例还要求下载方在 `X-Access-Token` 请求头中传入该实例的 envd 令牌。

<a id="sb-upload_url"></a>

### `sb.upload_url`

参数 `(path, user=None, use_signature_expiration=None)`。返回 `str`。

**输入**

```python
from urllib.parse import parse_qs, urlsplit
path = root + "/for-upload"
url = sb.upload_url(path, use_signature_expiration=60)
print(repr(sorted(parse_qs(urlsplit(url).query))))
```

**杭州二代实例运行输出**

```text
['path', 'signature', 'signature_expiration']
```

返回值是上传 URL 字符串。这里仅打印查询参数名。外部程序通过 multipart POST 上传。受保护的实例需要同一实例的 envd 令牌。

<a id="sb-get_host"></a>

### `sb.get_host`

参数 `(port)`。返回 `str`。

**输入**

```python
host = sb.get_host(49983)
print(repr(host.replace(sb.sandbox_id, "<sandbox-id>")))
```

**杭州二代实例运行输出**

```text
'49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com'
```

返回值是主机名。本例替换了真实实例 ID。访问业务服务时请传该服务监听的端口。

<a id="sb-commands-list"></a>

### `sb.commands.list`

参数 `(request_timeout=None)`。返回 `list[ProcessInfo]`。

**输入**

```python
h = sb.commands.run("exec sleep 23", background=True, timeout=18, request_timeout=7)
try:
    rows = sb.commands.list(request_timeout=7)
    print(repr([(p.pid, p.cmd, p.args) for p in rows if p.pid == h.pid]))
finally:
    h.kill()
```

**杭州二代实例运行输出**

```text
[(612, '/bin/bash', ['-l', '-c', 'exec sleep 23'])]
```

返回列表中的每一项都是 `ProcessInfo`。这里选取刚启动的进程，打印它的 PID、命令和参数。

<a id="sb-commands-kill"></a>

### `sb.commands.kill`

参数 `(pid, request_timeout=None)`。返回 `bool`。

**输入**

```python
h = sb.commands.run("exec sleep 25", background=True, timeout=18, request_timeout=7)
print(repr(sb.commands.kill(h.pid, request_timeout=7)))
```

**杭州二代实例运行输出**

```text
True
```

传入实例内进程的 PID。返回 `True` 表示该进程已收到终止请求。

<a id="sb-commands-send_stdin"></a>

### `sb.commands.send_stdin`

参数 `(pid, data, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('read -r value; printf "pid-%s" "$value"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(sb.commands.send_stdin(h.pid, "method-7\n", request_timeout=7)))
h.wait()
```

**杭州二代实例运行输出**

```text
None
```

向启用了标准输入的后台进程发送一行文本。该方法成功时返回 `None`，命令输出可以从 `h.wait()` 的结果中读取。

<a id="sb-commands-close_stdin"></a>

### `sb.commands.close_stdin`

参数 `(pid, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('cat; printf "received-eof"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(sb.commands.close_stdin(h.pid, request_timeout=7)))
h.wait()
```

**杭州二代实例运行输出**

```text
None
```

关闭标准输入后，`cat` 收到 EOF，进程继续执行下一条指令。

<a id="sb-commands-run"></a>

### `sb.commands.run`

参数 `(cmd, background=None, envs=None, user=None, cwd=None, on_stdout=None, on_stderr=None, stdin=None, timeout=60, request_timeout=None)`。前台返回 `CommandResult`。传 `background=True` 时，同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

**输入**

```python
result = sb.commands.run("printf worked", timeout=18, request_timeout=7)
print(repr(result))
```

**杭州二代实例运行输出**

```text
CommandResult(stderr='', stdout='worked', exit_code=0, error=None)
```

前台调用的结果可读取 `stdout`、`stderr` 和 `exit_code`。要获得可连接的进程句柄，请传 `background=True`。

<a id="sb-commands-connect"></a>

### `sb.commands.connect`

同步参数 `(pid, timeout=60, request_timeout=None)`

异步参数 `(pid, timeout=60, request_timeout=None, on_stdout=None, on_stderr=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

**输入**

```python
h = sb.commands.run('read -r value; printf "reattached-%s" "$value"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
h.disconnect()
resumed = sb.commands.connect(h.pid, timeout=18, request_timeout=7)
print(repr(resumed.pid))
sb.commands.send_stdin(resumed.pid, b"10\n")
resumed.wait()
```

**杭州二代实例运行输出**

```text
642
```

连接到已经启动的进程后返回 `CommandHandle`。这里打印重连得到的 PID。

<a id="sb-pty-kill"></a>

### `sb.pty.kill`

参数 `(pid, request_timeout=None)`。返回 `bool`。

**输入**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(sb.pty.kill(h.pid, request_timeout=7)))
```

**杭州二代实例运行输出**

```text
True
```

<a id="sb-pty-send_stdin"></a>

### `sb.pty.send_stdin`

参数 `(pid, data, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(sb.pty.send_stdin(h.pid, b"printf 'reply-%03d\\n' 12; exit\n", request_timeout=7)))
h.wait(on_pty=lambda chunk: None)
```

**杭州二代实例运行输出**

```text
None
```

输入为字节。要接收终端输出，同步代码将回调传给 `wait(on_pty=...)`。

<a id="sb-pty-create"></a>

### `sb.pty.create`

同步参数 `(size, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)`

异步参数 `(size, on_data, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

**输入**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(h.pid))
sb.pty.send_stdin(h.pid, b"stty size; exit\n")
h.wait(on_pty=lambda chunk: None)
```

**杭州二代实例运行输出**

```text
744
```

返回 `CommandHandle`。异步创建需传 `on_data` 回调，返回 `AsyncCommandHandle`。

<a id="sb-pty-connect"></a>

### `sb.pty.connect`

同步参数 `(pid, timeout=60, request_timeout=None)`

异步参数 `(pid, on_data, timeout=60, request_timeout=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

**输入**

```python
old = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
old.disconnect()
h = sb.pty.connect(old.pid, timeout=20, request_timeout=7)
print(repr(h.pid))
sb.pty.send_stdin(h.pid, b"printf 'connection-%03d\\n' 14; exit\n")
h.wait(on_pty=lambda chunk: None)
```

**杭州二代实例运行输出**

```text
784
```

PID 标识已有终端。输出可从连接后设置的终端回调读取。

<a id="sb-pty-resize"></a>

### `sb.pty.resize`

参数 `(pid, size, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(sb.pty.resize(h.pid, PtySize(rows=37, cols=97), request_timeout=7)))
sb.pty.send_stdin(h.pid, b"stty size; exit\n")
h.wait(on_pty=lambda chunk: None)
```

**杭州二代实例运行输出**

```text
None
```

终端尺寸按行数和列数指定。

<a id="sb-files-read"></a>

### `sb.files.read`

参数 `(path, format='text', user=None, request_timeout=None, gzip=False, stream_idle_timeout=None)`。返回 `str`、`bytearray`、`FileStreamReader`、`AsyncFileStreamReader`。

**输入**

```python
path = root + "/read"
sb.commands.run("printf 'data\\000\\377' > " + path, timeout=18, request_timeout=7)
print(repr(sb.files.read(path, format="bytes", request_timeout=7)))
```

**杭州二代实例运行输出**

```text
bytearray(b'data\x00\xff')
```

`format="bytes"` 返回 `bytearray`，也可用 `bytes(...)` 取不可变字节串。

<a id="sb-files-write"></a>

### `sb.files.write`

参数 `(path, data, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。返回 `WriteInfo`。

**输入**

```python
result = sb.files.write(root + "/written", b"file\x00\xff", request_timeout=7)
print(repr(result))
```

**杭州二代实例运行输出**

```text
WriteInfo(name='written', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/written', metadata=None)
```

返回 `WriteInfo`，从 `result.path` 读取写入路径。请省略自定义文件 `metadata`。

<a id="sb-files-write_files"></a>

### `sb.files.write_files`

参数 `(files, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。返回 `list[WriteInfo]`。

**输入**

```python
files = [{"path": root + "/batch1", "data": b"one"},
         {"path": root + "/batch2", "data": b"two\x00\xff"}]
print(repr(sb.files.write_files(files, request_timeout=7)))
```

**杭州二代实例运行输出**

```text
[WriteInfo(name='batch1', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/batch1', metadata=None), WriteInfo(name='batch2', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/batch2', metadata=None)]
```

可从每个 `WriteInfo` 读出路径。批次中有一项失败时，其他文件可能已经写入，请分别核对。

<a id="sb-files-list"></a>

### `sb.files.list`

参数 `(path, depth=1, user=None, request_timeout=None)`。返回 `list[EntryInfo]`。

**输入**

```python
path = root + "/listed"
sb.commands.run("mkdir -p " + path + "/child; touch " + path + "/child/file",
                timeout=18, request_timeout=7)
entries = sb.files.list(path, depth=2, request_timeout=7)
print(repr([(entry.name, entry.type.value) for entry in entries]))
```

**杭州二代实例运行输出**

```text
[('child', 'dir'), ('file', 'file')]
```

返回 `EntryInfo` 列表。示例打印名称和类型，`depth=2` 包含第二层条目 `file`。

<a id="sb-files-exists"></a>

### `sb.files.exists`

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。

**输入**

```python
path = root + "/exists"
print(repr(sb.files.exists(path, request_timeout=7)))
sb.files.write(path, b"x", request_timeout=7)
print(repr(sb.files.exists(path, request_timeout=7)))
```

**杭州二代实例运行输出**

```text
False
True
```

两行分别是写入前和写入后的结果。

<a id="sb-files-get_info"></a>

### `sb.files.get_info`

参数 `(path, user=None, request_timeout=None)`。返回 `EntryInfo`。

**输入**

```python
path = root + "/info"
sb.files.write(path, b"7 bytes", request_timeout=7)
result = sb.files.get_info(path, request_timeout=7)
print(repr((result.name, result.size, result.type.value)))
```

**杭州二代实例运行输出**

```text
('info', 7, 'file')
```

返回 `EntryInfo`。这里取出文件名、字节数和条目类型。

<a id="sb-files-remove"></a>

### `sb.files.remove`

参数 `(path, user=None, request_timeout=None)`。返回 `None`。

**输入**

```python
path = root + "/removed"
sb.files.write(path, b"before", request_timeout=7)
print(repr(sb.files.remove(path, request_timeout=7)))
```

**杭州二代实例运行输出**

```text
None
```

<a id="sb-files-rename"></a>

### `sb.files.rename`

参数 `(old_path, new_path, user=None, request_timeout=None)`。返回 `EntryInfo`。

**输入**

```python
old_path, new_path = root + "/before", root + "/after"
sb.files.write(old_path, "preserved", request_timeout=7)
print(repr(sb.files.rename(old_path, new_path, request_timeout=7)))
```

**杭州二代实例运行输出**

```text
EntryInfo(name='after', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/after', metadata=None, size=9, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 7, 7, 33, 36, 557031, tzinfo=datetime.timezone.utc), symlink_target=None)
```

返回 `EntryInfo`，`name` 和 `path` 指向移动后的文件，`modified_time` 是带时区的时间。

<a id="sb-files-make_dir"></a>

### `sb.files.make_dir`

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。

**输入**

```python
path = root + "/parent/child"
print(repr(sb.files.make_dir(path, request_timeout=7)))
print(repr(sb.files.make_dir(path, request_timeout=7)))
```

**杭州二代实例运行输出**

```text
True
False
```

两行分别是首次创建和再次创建这个目录的返回值。旧版 envd 0.5.2 可两次都返回 `True`。检查目录是否存在时可以使用 `sb.files.exists(path)`。

<a id="sb-files-watch_dir"></a>

### `sb.files.watch_dir`

同步参数 `(path, user=None, request_timeout=None, recursive=False, include_entry=False, allow_network_mounts=False)`

异步参数 `(path, on_event, on_exit=None, user=None, request_timeout=None, timeout=60, recursive=False, include_entry=False, allow_network_mounts=False)`。返回 `WatchHandle`、`AsyncWatchHandle`。

**输入**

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

**杭州二代实例运行输出**

```text
'WatchHandle'
```

同步返回 `WatchHandle`，用 `get_new_events()` 收取事件。异步需传 `on_event` 回调，返回 `AsyncWatchHandle`。

监听子目录（`recursive=True`）要求 envd 至少为 0.1.4。要在事件中包含条目信息（`include_entry=True`）或监听网络挂载点（`allow_network_mounts=True`），分别要求至少 0.6.3 和 0.6.4。在二代 envd 0.6.1 上，启用后两项会抛出 `TemplateException`。[数据连接与版本要求](data.md) · [阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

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

参数 `()`。返回 `None`。

**输入**

```python
h = sb.commands.run("exec sleep 25", background=True, timeout=18, request_timeout=7)
try:
    print(repr(h.disconnect()))
finally:
    sb.commands.kill(h.pid)
```

**杭州二代实例运行输出**

```text
None
```

断开输出流后进程可以继续运行，需要结束时请按 PID 处理。

<a id="commandhandle-wait"></a>

### `CommandHandle.wait`

同步参数 `(on_pty=None, on_stdout=None, on_stderr=None)`。在 `wait` 时传入输出回调

异步参数 `()`。异步回调在启动或连接进程时设置。`wait` 返回 `CommandResult`。

**输入**

```python
out = []
h = sb.commands.run("printf waiter", background=True, timeout=18, request_timeout=7)
print(repr(h.wait(on_stdout=out.append)))
```

**杭州二代实例运行输出**

```text
CommandResult(stderr='', stdout='waiter', exit_code=0, error=None)
```

从 `CommandResult` 的 `stdout`、`stderr` 和 `exit_code` 读取结果。

<a id="commandhandle-kill"></a>

### `CommandHandle.kill`

参数 `()`。返回 `bool`。

**输入**

```python
h = sb.commands.run("exec sleep 26", background=True, timeout=18, request_timeout=7)
print(repr(h.kill()))
```

**杭州二代实例运行输出**

```text
True
```

<a id="commandhandle-send_stdin"></a>

### `CommandHandle.send_stdin`

参数 `(data, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('read -r value; printf "handle-%s" "$value"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(h.send_stdin(b"04\n", request_timeout=7)))
h.wait()
```

**杭州二代实例运行输出**

```text
None
```

<a id="commandhandle-close_stdin"></a>

### `CommandHandle.close_stdin`

参数 `(request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('cat; printf "handle-eof"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(h.close_stdin(request_timeout=7)))
h.wait()
```

**杭州二代实例运行输出**

```text
None
```

<a id="watchhandle-stop"></a>

### `WatchHandle.stop`

同步参数 `(request_timeout=None)`

异步参数 `()`。返回 `None`。

**输入**

```python
path = root + "/watch-stop"
sb.files.make_dir(path)
watcher = sb.files.watch_dir(path, request_timeout=7)
print(repr(watcher.stop()))
```

**杭州二代实例运行输出**

```text
None
```

停止后继续取事件会抛出 `SandboxException`。异步调用为 `await watcher.stop()`。

<a id="watchhandle-get_new_events"></a>

### `WatchHandle.get_new_events`

参数 `(request_timeout=None)`。返回 `list[FilesystemEvent]`。

**输入**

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

**杭州二代实例运行输出**

```text
[('event.txt', 'create'), ('event.txt', 'chmod'), ('event.txt', 'write')]
```

每个列表元素都是 `FilesystemEvent`。这里打印文件名和事件类型，事件到达顺序可能变化。

<a id="filestreamreader-close"></a>

### `FileStreamReader.close`

参数 `()`。返回 `None`。

**输入**

```python
path = root + "/stream-close"
sb.files.write(path, b"stream", request_timeout=7)
stream = sb.files.read(path, format="stream", request_timeout=7)
print(repr(stream.close()))
```

**杭州二代实例运行输出**

```text
None
```

<a id="asyncfilestreamreader-aclose"></a>

### `AsyncFileStreamReader.aclose`

参数 `()`。返回 `None`。

**输入**

```python
path = root + "/stream-aclose"
await async_sb.files.write(path, b"stream", request_timeout=7)
stream = await async_sb.files.read(path, format="stream", request_timeout=7)
print(repr(await stream.aclose()))
```

**杭州二代实例运行输出**

```text
None
```

请在异步函数或支持顶层 `await` 的 Python 会话中执行。

<a id="writeinfo-from_dict"></a>

### `WriteInfo.from_dict`

参数 `(payload)`。返回 `WriteInfo`。

**输入**

```python
info = WriteInfo.from_dict({"name": "payload", "path": "/work/payload", "type": "file"})
print(repr(info))
```

**本地运行输出**

```text
WriteInfo(name='payload', type=<FileType.FILE: 'file'>, path='/work/payload', metadata=None)
```

该方法在本地把字典转换成 `WriteInfo`。

<a id="cloudpaginator-next_items"></a>

### `CloudPaginator.next_items`

参数 `(*, request_timeout=None, api_headers=None)`。`api_headers` 为字符串键值字典。异步取页用 `await pages.next_items()`。本例返回 `list[TeamInfo]`。

```python
pages = client.Team.list(max_results=1)
items = pages.next_items()
print(type(pages.last_result).__name__, pages.last_result.max_results, pages.has_next)
```

**杭州服务实测输出**

```text
TeamPage 1 True
```

<a id="template-from_image"></a>

### `Template.from_image`

参数 `(image, username=None, password=None)` 均为字符串。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
print(type(recipe).__name__)
```

**运行输出**

```text
TemplateRecipe
```

返回的配方可继续调用 `set_workdir` 或 `run_cmd`。要随模板带上本地文件，先用 Dockerfile 的 `COPY` 把文件加入镜像，再将镜像传给 `from_image`。

<a id="templaterecipe-run_cmd"></a>

### `TemplateRecipe.run_cmd`

参数 `(command, user=None)`。`command` 接受一条命令字符串或命令列表。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.run_cmd(["python -V", "pwd"], user="app")
print(type(result).__name__)
print(result is recipe)
```

**运行输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_user"></a>

### `TemplateRecipe.set_user`

参数 `(user)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_user("app")
print(type(result).__name__)
print(result is recipe)
```

**运行输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_workdir"></a>

### `TemplateRecipe.set_workdir`

参数 `(workdir)` 接受字符串或 `pathlib.Path`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_workdir(Path("/opt/app"))
print(type(result).__name__)
print(result is recipe)
```

**运行输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_envs"></a>

### `TemplateRecipe.set_envs`

参数 `(envs)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_envs({"LANG": "C", "MODE": "test"})
print(type(result).__name__)
print(result is recipe)
```

**运行输出**

```text
TemplateRecipe
True
```

<a id="templaterecipe-set_start_cmd"></a>

### `TemplateRecipe.set_start_cmd`

参数 `(start_cmd, ready_cmd)`。`start_cmd` 是启动命令字符串，`ready_cmd` 接受字符串或 `e2b.ReadyCmd`。返回 `FinalTemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_start_cmd("python -m http.server 8000", "curl -fsS http://localhost:8000/")
print(type(result).__name__)
print(result is recipe)
```

**运行输出**

```text
FinalTemplateRecipe
False
```

<a id="templaterecipe-set_ready_cmd"></a>

### `TemplateRecipe.set_ready_cmd`

参数 `(ready_cmd)` 接受字符串或 `e2b.ReadyCmd`。返回 `FinalTemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_ready_cmd("test -s /tmp/ready")
print(type(result).__name__)
print(result is recipe)
```

**运行输出**

```text
FinalTemplateRecipe
False
```

<a id="filecontent-from_path"></a>

### `FileContent.from_path`

参数 `(file_path, *, encoding=None)`。`file_path` 接受字符串或 `Path`。默认返回 `bytes`，指定编码后返回 `str`。

**输入**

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

**运行输出**

```text
b'A\r\n'
'A\r\n'
```

<a id="filecontent-from_base64"></a>

### `FileContent.from_base64`

参数 `(base64_data, *, encoding=None)`。`base64_data` 接受字符串或字节。默认返回解码后的 `bytes`，指定编码后返回 `str`。

**输入**

```python
raw = FileContent.from_base64("QQA=")
text = FileContent.from_base64(b"SGk=", encoding="ascii")
print(repr(raw))
print(repr(text))
```

**运行输出**

```text
b'A\x00'
'Hi'
```

<a id="filecontent-open"></a>

### `FileContent.open`

参数 `(file_path)` 接受字符串或 `Path`。返回可用于 `with` 的二进制文件上下文管理器 `ContextManager[BinaryIO]`。

**输入**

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

**运行输出**

```text
BufferedReader b'A\x00' False
True
```

`with` 块内的 `stream` 是以二进制模式打开的文件。退出时文件自动关闭。

要把本地文件写入已有实例，将打开的流传给 `sb.files.write`。异步调用也要在 `with` 内等待写入完成。下面读取同一个远端文件，最后释放本例创建的文件。

```python
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory

remote = "/tmp/preview-sdk-file-" + token_hex(5)
with TemporaryDirectory() as directory:
    path = Path(directory) / "payload.bin"
    path.write_bytes(b"A\x00\xff\r\npreview\n")
    try:
        with FileContent.open(path) as contents:
            sb.files.write(remote, contents, request_timeout=7)
        print(repr(sb.files.read(remote, format="bytes", request_timeout=7)))
    finally:
        if sb.files.exists(remote, request_timeout=7):
            sb.files.remove(remote, request_timeout=7)
```

**杭州服务实测输出**

```text
bytearray(b'A\x00\xff\r\npreview\n')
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
