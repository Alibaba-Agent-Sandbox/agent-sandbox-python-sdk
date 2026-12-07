# 0.0.1-preview 方法手册与返回示例

本页适用于阿里云 Agent Sandbox 极速版，Python 包版本为 `0.0.1rc0`。示例包括同步与异步调用。异步入口为 `client.AsyncTeam`、`client.AsyncSandbox` 等。实例内的文件、命令、终端使用 E2B Python 2.51.0。运行输出是对同次调用所选 Python 字段的打印，尖括号表示已替换的标识、凭据或进程内存地址。

## 按任务查找方法

把表中的入口和方法连起来即可调用。例如，创建实例用 `client.Sandbox.create(...)`，在返回的实例 `sb` 中执行命令用 `sb.commands.run(...)`。点击方法名可查看参数、示例代码和运行输出。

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
| 管理模板缓存 | `client.TemplateCache` | [create](#templatecachecreate)、[list](#templatecachelist)、[get_info](#templatecacheget_info)、[delete](#templatecachedelete) |
| 管理模板预热池及容量 | `client.WarmPool` | [create](#warmpoolcreate)、[list](#warmpoollist)、[get_info](#warmpoolget_info)、[update](#warmpoolupdate)、[delete](#warmpooldelete) |
| 管理二代模板和 Layer | `client.Template` | [create](#templatecreate)、[list](#templatelist)、[get_info](#templateget_info)、[update](#templateupdate)、[delete](#templatedelete) |
| 访问 VPC 内的 TCP 服务 | `client.Sandbox` | [allocate_l4_endpoint](#sandboxallocate_l4_endpoint) |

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

## 控制调用约定

```python
from agent_sandbox_sdk import AgentSandbox, CloudApiError, PreviewUnsupportedError, UNSET

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
```

POP 管理资源使用 RAM。Sandbox 的实例管理和四层端口分配使用所属 Team 的 API Key；可在客户端指定 Key 和 Team ID，或用 RAM 查找该 Team 唯一有效且可读取明文的 Key。示例中的 `team_id`、`sandbox_id`、`template_id` 等为调用者有权使用的真实 ID，`marker` 为此次操作自定的唯一名称。涉及写操作时，请使用专门为该操作准备的资源。[配置凭据](configuration.md)

Python 业务参数沿用公开 API 的名字，只转换为蛇形拼写。参数表中标明的是公开 API 的参数位置。SDK 负责转换为现行服务接收的查询、路径和请求体。自由键值字典（环境变量、请求头、用户元数据）保留原键。所有控制方法接受两个客户端选项，`request_timeout` 为 HTTP 超时秒数，`api_headers` 为附加请求头字典。对于能直接表达的返回值，区分未提供和显式空值时，分别检查 `value is UNSET` 和 `value is None`。

同步和异步的资源 `list()` 都立即返回分页器。通过 `pages.next_items()` 或 `await pages.next_items()` 取一页，随后从 `pages.last_result` 读取整页模型，从 `pages.last_metadata.status_code` 读取 HTTP 状态。直接遍历列表项与读整页有不同的类型。手动续页时使用同一资源、Team、筛选条件和页大小。

结果保留服务返回的 HTTP 状态。暂停和删除实例返回字典，响应体为空时直接得到 `{}`。其中的 HTTP 状态码和请求 ID 可以从 `result.api_metadata` 读取。HTTP 401、403 或 5xx 由 `CloudApiError` 报告。现行服务无法执行的字段或组合会在提交写操作前抛出 `PreviewUnsupportedError`。

## Sandbox

### `Sandbox.create`

在目标 Team 里可以从就绪的模板或具名快照创建实例。模板可使用真实 `template_id`。传 `template_name` 时还需用 RAM 凭据列出该 Team 的模板，SDK 按二代普通模板的名称精确匹配。只配置 Team API Key 时请使用真实 ID。快照使用 `snapshot_name="TeamName/short[:tag]"`。一次只选一个来源。从快照启动会还原其中保存的文件。创建时 `timeout=0` 使用服务默认值，1 至 59 秒按 60 秒发送。需要关闭业务端口匿名访问时，传 `network={"allow_public_traffic": False}`。通过 `sb.result.sandbox.sandbox_id`、`sb.result.sandbox.template_id`、`sb.result.sandbox.domain` 读取服务回执，通过 `sb.sandbox_id` 使用实例句柄。模板字段可能是服务回显的别名，不能据此推断目录中的物理 ID。

**返回类型**　`Sandbox / AsyncSandbox`。

```python
sb = client.Sandbox.create(
    team_id=team_id, template_id=template_id, timeout=900,
    network={"allow_public_traffic": False},
    metadata={"canonical-sdk-probe": marker},
)
result = sb.result
print({"response_type": type(result).__name__, "status_code": result.api_metadata.status_code,
       "sandbox_type": type(sb).__name__, "template_id": result.sandbox.template_id,
       "sandbox_id": result.sandbox.sandbox_id})
```

**杭州服务实测输出**

```text
{'response_type': 'SandboxConnectionResult', 'status_code': 201, 'sandbox_type': 'Sandbox', 'template_id': 'python-hello-gen2', 'sandbox_id': '<sandbox-id>'}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `client_token` | JSON `clientToken` | `str` | 可省 | 现行服务不支持 |
| `template_id` | JSON `templateId` | `str` | 按模板 ID 创建时必填 | 模板的物理 ID。UUID 形式在现行服务会优先解析成快照，SDK 在提交前拒绝 |
| `template_name` | JSON `templateName` | `str` | 可省 | 目标 Team 中唯一匹配的二代普通模板名称。需要 RAM 的 `sandbox:ListTemplates` 权限 |
| `snapshot_id` | JSON `snapshotId` | `str` | 可省 | 裸 UUID 存在回退到同名模板的可能；请使用 `snapshot_name` |
| `snapshot_name` | JSON `snapshotName` | `str` | 可省 | 使用 `TeamName/name[:tag]`。无法覆盖源实例的环境变量、挂载卷、VPC 或身份配置 |
| `timeout` | JSON `timeout` | `int` | 可省 | ≥ `0`，≤ `604800`，格式 `int32` |
| `on_timeout` | JSON `onTimeout` | `'kill' / 'pause' / 'pause_filesystem'` | 可省 | `kill` 或 `pause`，完整暂停需模板支持 |
| `auto_resume` | JSON `autoResume` | `bool` | 可省 | 传 `True` 时同时设置 `on_timeout="pause"` |
| `idle_timeout` | JSON `idleTimeout` | `int` | 可省 | 现行服务不支持 |
| `paused_retention` | JSON `pausedRetention` | `int` | 可省 | 现行服务不支持 |
| `metadata` | JSON `metadata` | `dict[str, str]` | 可省 | — |
| `env_vars` | JSON `envVars` | `dict[str, str]` | 可省 | — |
| `resource_tags` | JSON `resourceTags` | `list[ResourceTagOptions]` | 可省 | 现行服务不支持 |
| `network` | JSON `network` | `SandboxNetworkCreateConfig` | 可省 | — |
| `iam` | JSON `iam` | `SandboxIdentityConfig` | 可省 | 支持托管身份的名称、会话策略、角色域名和失败策略；OAuth 配置不在本次适配内 |
| `ingress_vpc_config` | JSON `ingressVpcConfig` | `VpcConfig` | 可省 | 四层入站端口转发使用的 VPC、交换机与安全组 |
| `egress_vpc_config` | JSON `egressVpcConfig` | `VpcConfig` | 可省 | 访问 VPC 资源使用的出口网络 |
| `volume_mounts` | JSON `volumeMounts` | `list[SandboxVolumeMountOptions]` | 可省 | 从模板创建时按卷名和绝对路径挂载 |
| `sandbox_id` | JSON `sandboxId` | `str` | 可省 | 使用获准的自定义实例 ID |
| `layer_template_mounts` | JSON `layerTemplateMounts` | `list[LayerTemplateMountOptions]` | 可省 | 现行服务不支持 |

配置实例主动访问私网资源时，使用 `egress_vpc_config`。三个 ID 取自同地域的 VPC、交换机和安全组。下面在成功创建的二代实例中运行命令。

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

按五个可查询状态取页，默认也请求仍可见的终态。省略 `max_results` 时每页最多 20 项。服务未回显每页条数时 `pages.last_result.max_results` 为 `UNSET`。支持状态值 `running`、`paused`、`snapshotting`、`snapshot_failed`、`terminated`；`template_id` 和 `resource_tags` 筛选会在请求前拒绝。整页为 `SandboxPage`，条目为 `SandboxInfo`。删除后的终态记录可能延迟可见。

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `next_token` | query `nextToken` | `str / None` | 可省 | 服务默认 `None`，最少字符 `1` |
| `template_id` | query `templateId` | `str` | 可省 | 现行服务不支持 |
| `max_results` | query `maxResults` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100` |
| `state` | query `state` | `list['running' / 'pausing' / 'paused' / 'resuming' / 'snapshotting' / 'pause_fail' / 'resume_fail' / 'snapshot_failed' / 'terminated']` | 可省 | 列表 |
| `resource_tags` | query `resourceTags` | `list[ResourceTagOptions]` | 可省 | 现行服务不支持 |

### `Sandbox.get_info`

从 `info.state`、`info.template_id`、`info.started_at` 等属性读取详情。生命周期终止后详情返回 404。`sb.is_running()` 查询实例 envd 健康，业务服务是否就绪需访问对应端口。

**返回类型**　`SandboxInfo`。

```python
info = sb.get_info()
print({"response_type": type(info).__name__, "status_code": info.api_metadata.status_code,
       "state": info.state, "cpu": info.cpu, "memory_size": info.memory_size,
       "disk_size": info.disk_size, "team_id": info.team_id})
```

**杭州服务实测输出**

```text
{'response_type': 'SandboxInfo', 'status_code': 200, 'state': 'running', 'cpu': 2, 'memory_size': UNSET, 'disk_size': UNSET, 'team_id': UNSET}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | path `sandboxId` | `str` | 必填 | 最少字符 `1` |

### `Sandbox.update`

单次仅支持更新 `timeout` 或 `network` 其中一项。网络更新替换整组规则。请一次传入需要保留的出网配置和规则。更新的正数时长小于 60 秒时按 60 秒发送。HTTP 204 时得到 `SandboxInfo`，服务未回显的业务字段为 `UNSET`。要读更新后的实例状态，另行调用 `sb.get_info()`。

**返回类型**　`SandboxInfo`。

```python
result = sb.update(timeout=900)
print({"response_type": type(result).__name__, "status_code": result.api_metadata.status_code,
       "sandbox_id": result.sandbox_id, "timeout": result.timeout})
```

**杭州服务实测输出**

```text
{'response_type': 'SandboxInfo', 'status_code': 204, 'sandbox_id': UNSET, 'timeout': UNSET}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | path `sandboxId` | `str` | 必填 | 最少字符 `1` |
| `timeout` | JSON `timeout` | `int` | 可省 | ≥ `1`，≤ `604740` |
| `idle_timeout` | JSON `idleTimeout` | `int / None` | 可省 | 现行服务不支持 |
| `network` | JSON `network` | `SandboxNetworkUpdateOptions` | 可省 | — |
| `volume_mounts` | JSON `volumeMounts` | `list[SandboxVolumeMountOptions]` | 可省 | 现行服务不支持 |

### `Sandbox.pause`

二代实例可省略 `memory` 或传 `True`。调用成功后，可用 `sb.get_info().state` 查看暂停状态，再用 `sb.connect()` 恢复并使用原来的文件。

**返回类型**　`OperationSuccessResult`，可当作字典使用。

```python
result = sb.pause()
print(result)
print(result.api_metadata.status_code)
```

**杭州服务实测输出**

```text
{}
204
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | path `sandboxId` | `str` | 必填 | 最少字符 `1` |
| `memory` | JSON `memory` | `bool` | 可省 | 服务默认 `True` |

### `Sandbox.connect`

省略 `timeout` 时使用 300 秒，1 至 59 秒按 60 秒发送。支持省略 `memory` 或传 `True`。连接可能恢复实例或延长运行。对已有句柄执行 `sb.connect()` 后，从该句柄重新获取文件、进程和终端对象。

**返回类型**　`Sandbox / AsyncSandbox`。

```python
connected = await client.AsyncSandbox.connect(
    sandbox_id=sandbox_id, team_id=team_id, timeout=900,
)
result = connected.result
print({"response_type": type(result).__name__, "status_code": result.api_metadata.status_code,
       "same_instance": result.sandbox.sandbox_id == sandbox_id})
```

**杭州服务实测输出**

```text
{'response_type': 'SandboxConnectionResult', 'status_code': 200, 'same_instance': True}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | path `sandboxId` | `str` | 必填 | 最少字符 `1` |
| `timeout` | JSON `timeout` | `int` | 可省 | 服务默认 `300`，≥ `1`，≤ `604740` |
| `memory` | JSON `memory` | `bool` | 可省 | 服务默认 `True` |

### `Sandbox.kill`

释放指定实例。可以从 `result.api_metadata` 读取 HTTP 信息。

**返回类型**　`OperationSuccessResult`，可当作字典使用。

```python
result = sb.kill()
print(result)
print(result.api_metadata.status_code)
```

**杭州服务实测输出**

```text
{}
204
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | path `sandboxId` | `str` | 必填 | 最少字符 `1` |

### `Sandbox.allocate_l4_endpoint`

为运行中的沙箱申请私网 TCP 端点。创建实例时传入 `ingress_vpc_config`，填写同地域 VPC、安全组和交换机。地域和账号须已开通四层直连，Team Key 须有配置入口 VPC 和分配端点的权限。业务服务监听 `0.0.0.0` 的指定内部端口，客户端从入口 VPC 或与其连通的网络访问返回地址。[四层直连使用条件](https://help.aliyun.com/zh/agent-sandbox/access-a-sandbox-tcp-port)

**返回类型**　`L4EndpointInfo`。同一实例重复申请同一内部端口会复用已有映射。

```python
endpoint = client.Sandbox.allocate_l4_endpoint(sandbox_id, team_id=team_id, internal_port=8080)
print(endpoint.host, endpoint.port, endpoint.internal_port, endpoint.protocol)
```

创建时需确认账号已开通 Sandbox 的入站 VPC 功能。杭州账号使用已就绪的 VPC、交换机和安全组创建实例时，服务返回 HTTP 400，并提示 `ingress vpc is not enabled for this account`。普通实例未配置入口 VPC 时，分配端点会报错。下面是杭州服务对该实例的实际返回。

```python
try:
    client.Sandbox.allocate_l4_endpoint(sandbox_id, team_id=team_id, internal_port=8080)
except CloudApiError as error:
    print(type(error).__name__, error.status_code, error.code)
```

```text
CloudApiError 503 503
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 实例所属 Team |
| `sandbox_id` | path `sandboxId` | `str` | 必填 | 运行中实例的真实 ID |
| `internal_port` | JSON `internalPort` | `int` | 必填 | 1 到 65535，49983 为系统保留端口 |
| `protocol` | JSON `protocol` | `str` | 可省 | TCP，默认 `tcp` |

## Template

以下方法使用阿里云 RAM 凭据管理云模板。要从模板创建实例，将就绪模板的 ID 传给 `client.Sandbox.create` 的 `template_id` 参数。下面的输出来自二代普通模板。Layer 需要相应的服务权限，本次账号创建 Layer 时收到 HTTP 403 `AccessDenied`。

### `Template.create`

使用 RAM 凭据在目标 Team 创建二代模板。`image` 填本地域可拉取的镜像地址，`name` 在 Team 内唯一。创建受理后从 `result.template.template_id` 取 ID，再用详情查询构建进度。以下五个例子共用这一模板，删除放在最后。输出展示代码实际读取的业务字段，`<template-id>` 和 `<template-name>` 代替本次创建的模板标识。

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `client_token` | JSON `clientToken` | `str` | 可省 | 请省略，服务没有模板创建去重合同 |
| `name` | JSON `name` | `str` | 必填 | — |
| `runtime_config` | JSON `runtimeConfig` | `TemplateRuntimeConfig / None` | 可省 | — |
| `build_config` | JSON `buildConfig` | `TemplateBuildConfig / LayerTemplateBuildConfig / FinalTemplateRecipe` | 必填 | — |
| `resource_tags` | JSON `resourceTags` | `list[CreateTemplateResourceTagsItem]` | 可省 | — |
| `template_type` | JSON `templateType` | `'default' / 'layer'` | 普通模板可省，Layer 模板必填 | — |
| `qos` | JSON `qos` | `None` | 仅适用于 Layer 模板，可省 | — |

### `Template.list`

分页列出当前 Team 中可见的二代普通模板和 Layer。同步用 `pages.next_items()`，异步用 `await pages.next_items()`。下面找到刚创建的模板时打印其类型和类别。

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `max_results` | query `maxResults` | `int` | 可省 | — |
| `next_token` | query `nextToken` | `str / None` | 可省 | — |
| `resource_tags` | query `resourceTags` | `list[ListTemplatesResourceTagsItem]` | 可省 | — |
| `resource_tags[].tag_key` | query JSON 数组项 `tagKey` | `str` | 可省 | — |
| `resource_tags[].tag_value` | query JSON 数组项 `tagValue` | `str` | 可省 | — |

### `Template.get_info`

用真实模板 ID 读取详情，`result.template.status.state` 是当前构建状态。以下为样例模板就绪后的输出。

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `template_id` | path `templateId` | `str` | 必填 | — |

### `Template.update`

更新当前 Team 中的二代普通模板。调用者还需要读取模板详情的权限。省略的配置保留原值。写入结果带有模板 ID，使用详情读取实际配置。Layer 创建后不可更新。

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `template_id` | path `templateId` | `str` | 必填 | — |
| `runtime_config` | JSON `runtimeConfig` | `TemplateRuntimeUpdateConfig / None` | 可省 | 仅提交需要修改的字段，不支持传 `None` 重置覆盖值 |
| `build_config` | JSON `buildConfig` | `TemplateBuildUpdateConfig / None` | 可省 | 仅提交需要修改的字段，不支持传 `None` 清空 |
| `qos` | JSON `qos` | `'economy' / 'default' / 'performance' / None` | 可省 | 现行服务不能设置或清除该覆盖值 |

### `Template.delete`

删除指定的二代普通模板或 Layer。调用者需要读取详情和删除的权限。服务端决定仍被引用的 Layer 能否删除。

**返回类型**　`OperationSuccessResult`。

```python
result = client.Template.delete(template_id, team_id=team_id)
print(type(result).__name__, {"code": result["code"], "message": result["message"]})
```

**杭州服务实测输出**

```text
OperationSuccessResult {'code': '200', 'message': 'success'}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `template_id` | path `templateId` | `str` | 必填 | — |

## Team

### `Team.create`

创建成功后，从 `result.team.team_id` 取 ID，用于查询、更新和删除。省略 `qos` 使用服务默认套餐。现行套餐与公开 `qos` 缺少完整映射，显式指定套餐会在本地报错，返回的 `qos` 可能为 `UNSET`。

**返回类型**　`TeamCreateResult`。

```python
result = client.Team.create(name='sdk-shape-dd95e641a25f', description='Explicit SDK input and output')
print(type(result).__name__, {"name": result.team.name, "description": result.team.description, "status": result.team.status, "qos": result.team.qos})
```

**杭州服务实测输出**

```text
TeamCreateResult {'name': 'sdk-shape-dd95e641a25f', 'description': 'Explicit SDK input and output', 'status': 'active', 'qos': UNSET}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | JSON `name` | `str` | 可省 | — |
| `description` | JSON `description` | `str` | 可省 | — |
| `resource_group_id` | JSON `resourceGroupId` | `str` | 可省 | — |
| `qos` | JSON `qos` | `'economy' / 'default' / 'performance'` | 可省 | 现行服务不支持 |

### `Team.list`

按 `name` 或资源组筛选；显式 `qos` 筛选无法在现行服务执行。取页后，团队数组位于 `pages.last_result.teams`。`max_results` 支持 1 到 100。继续同一查询时可复用 SDK 返回的 `next_token`。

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | query `name` | `str` | 可省 | — |
| `resource_group_id` | query `resourceGroupId` | `str` | 可省 | — |
| `max_results` | query `maxResults` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | query `nextToken` | `str / None` | 可省 | 服务默认 `None`，最少字符 `1` |
| `qos` | query `qos` | `'economy' / 'default' / 'performance'` | 可省 | 现行服务不支持 |

### `Team.get_info`

从 `result.team.name` 和 `result.team.team_id` 读取团队名称与 ID。服务未提供可映射的套餐时，`result.team.qos` 为 `UNSET`。

**返回类型**　`TeamGetResult`。

```python
result = client.Team.get_info(team_id=team_id)
print(type(result).__name__, {"name": result.team.name, "description": result.team.description, "status": result.team.status, "qos": result.team.qos})
```

**杭州服务实测输出**

```text
TeamGetResult {'name': 'sdk-shape-dd95e641a25f', 'description': 'Explicit SDK input and output', 'status': 'active', 'qos': UNSET}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |

### `Team.update`

使用 `name` 更新团队名称；权限和是否允许改名由服务决定。显式 `qos` 无可验证的套餐映射。

**返回类型**　`TeamUpdateResult`。

```python
result = client.Team.update(team_id=team_id, description='Explicit SDK input and output updated')
print(type(result).__name__, {"name": result.team.name, "description": result.team.description, "status": result.team.status, "qos": result.team.qos})
```

**杭州服务实测输出**

```text
TeamUpdateResult {'name': 'sdk-shape-dd95e641a25f', 'description': 'Explicit SDK input and output updated', 'status': 'active', 'qos': UNSET}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `description` | JSON `description` | `str` | 可省 | — |
| `name` | JSON `name` | `str` | 可省 | — |
| `resource_group_id` | JSON `resourceGroupId` | `str` | 可省 | — |
| `qos` | JSON `qos` | `'economy' / 'default' / 'performance'` | 可省 | 现行服务不支持 |

### `Team.delete`

删除前移除该 Team 下依赖它的资源。成功响应后可再次查询确认资源已经消失。

**返回类型**　`OperationSuccessResult`。

```python
result = client.Team.delete(team_id=team_id)
print(type(result).__name__, {"http": result.api_metadata.status_code, "code": result.code})
```

**杭州服务实测输出**

```text
OperationSuccessResult {'http': 200, 'code': '200'}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |

## ApiKey

### `ApiKey.create`

在指定 Team 创建长期凭据。用 `result.api_key.api_key_id` 管理它，创建时保存 `result.api_key.api_key_value`。IP 名单项使用 `ip_address`、`description`；VPC 列表使用 `allowed_vpcs`。

**返回类型**　`ApiKeyCreateResult`。

```python
result = client.ApiKey.create(team_id=team_id, name="guide-key")
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**杭州服务实测输出**

```text
ApiKeyCreateResult {'name': 'guide-key', 'status': 'active'}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `name` | JSON `name` | `str` | 可省 | — |
| `expire_time` | JSON `expireTime` | `str` | 可省 | — |
| `ip_whitelist` | JSON `ipWhitelist` | `list[ApiKeyIpRuleOptions]` | 可省 | — |
| `ip_blacklist` | JSON `ipBlacklist` | `list[ApiKeyIpRuleOptions]` | 可省 | — |
| `allowed_vpcs` | JSON `allowedVpcs` | `list[str] / None` | 可省 | — |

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `name` | query `name` | `str` | 可省 | — |
| `status` | query `status` | `str` | 可省 | — |
| `max_results` | query `maxResults` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | query `nextToken` | `str / None` | 可省 | 服务默认 `None` |
| `resource_group_id` | query `resourceGroupId` | `str` | 可省 | — |
| `user_id` | query `userId` | `str` | 可省 | — |

### `ApiKey.get_info`

需要同时提供 Team ID 和 Key ID。只有详情中的两个标识均与请求匹配时才返回。业务代码应按需使用明文，避免输出完整 Key。

**返回类型**　`ApiKeyGetResult`。

```python
result = client.ApiKey.get_info(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**杭州服务实测输出**

```text
ApiKeyGetResult {'name': 'guide-key', 'status': 'active'}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | path `apiKeyId` | `str` | 必填 | — |

### `ApiKey.update`

更新前需具备读取 Key 归属的权限。IP 白、黑名单不能同时非空。`ip_whitelist`、`ip_blacklist`、`allowed_vpcs` 可按需要传列表，显式 `None` 与空列表会分别编码。`empty_body=True` 显式提交空对象；省略所有字段时没有 HTTP 请求体。对来源限制的变更请读取详情核对后再使用凭据。

**返回类型**　`ApiKeyUpdateResult`。

```python
result = client.ApiKey.update(team_id=team_id, api_key_id=api_key_id, name="guide-rotated")
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**杭州服务实测输出**

```text
ApiKeyUpdateResult {'name': 'guide-rotated', 'status': 'active'}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | path `apiKeyId` | `str` | 必填 | — |
| `name` | JSON `name` | `str` | 可省 | — |
| `status` | JSON `status` | `str` | 可省 | — |
| `expire_time` | JSON `expireTime` | `str` | 可省 | — |
| `ip_whitelist` | JSON `ipWhitelist` | `list[ApiKeyIpRuleOptions] / None` | 可省 | — |
| `ip_blacklist` | JSON `ipBlacklist` | `list[ApiKeyIpRuleOptions] / None` | 可省 | — |
| `allowed_vpcs` | JSON `allowedVpcs` | `list[str] / None` | 可省 | — |
| `empty_body` | SDK 选项 | `bool` | 可省 | 单独传 True 提交空对象 |

### `ApiKey.reset`

轮换新值前核对 Team 和 Key ID。返回后请更新调用者保存的凭据，轮换后的旧值将失效。

**返回类型**　`ApiKeyResetResult`。

```python
result = client.ApiKey.reset(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**杭州服务实测输出**

```text
ApiKeyResetResult {'name': 'guide-rotated', 'status': 'active'}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | path `apiKeyId` | `str` | 必填 | — |

### `ApiKey.delete`

当前服务先要求将活动 Key 更新为 `inactive`。删除请求会核对所属 Team。

**返回类型**　`OperationSuccessResult`。

```python
result = client.ApiKey.delete(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"http": result.api_metadata.status_code, "code": result.code})
```

**杭州服务实测输出**

```text
OperationSuccessResult {'http': 200, 'code': '200'}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | path `apiKeyId` | `str` | 必填 | — |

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `max_results` | query `maxResults` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | query `nextToken` | `str / None` | 可省 | 服务默认 `None` |

### `Quota.get_info`

从 `result.quota` 读取配置，`result.usage` 读取已使用的份额。`usage` 只会显示同次响应提供的用量。两组模型的 `cpu` 单位为核，`memory_size` 单位为 MB。未配置的 Team 可能收到 404 `ResourceQuotaNotFound`。

**返回类型**　`QuotaGetResult`。

```python
result = client.Quota.get_info(team_id=team_id)
print(type(result).__name__, {"cpu": result.quota.cpu, "memory_size": result.quota.memory_size, "instance_count": result.quota.instance_count, "usage_present": result.usage is not UNSET})
```

**杭州服务实测输出**

```text
QuotaGetResult {'cpu': 0, 'memory_size': 0, 'instance_count': 0, 'usage_present': True}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |

### `Quota.update`

`memory_size` 用 MB 表达，现行写入支持 1,024 MB 的整数倍。用 `cpu=-1, memory_size=-1` 同时清除这两项限制。`scaling_cpu_per_minute` 的单位是核／分钟。`create_sandbox_concurrency` 约束基于快照创建实例的并发数。只读取本次返回中的值，缺少 `usage` 时另行查询配额。

**返回类型**　`QuotaUpdateResult`。

```python
result = client.Quota.update(team_id=team_id, cpu=0, memory_size=0, instance_count=0)
print(type(result).__name__, {"cpu": result.quota.cpu, "memory_size": result.quota.memory_size, "instance_count": result.quota.instance_count, "usage_present": result.usage is not UNSET})
```

**杭州服务实测输出**

```text
QuotaUpdateResult {'cpu': 0, 'memory_size': 0, 'instance_count': 0, 'usage_present': False}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `cpu` | JSON `cpu` | `float` | 可省 | ≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | JSON `memorySize` | `int` | 可省 | ≥ `-1`，格式 `int32` |
| `instance_count` | JSON `instanceCount` | `int` | 可省 | 格式 `int32` |
| `scaling_cpu_per_minute` | JSON `scalingCpuPerMinute` | `int / None` | 可省 | 格式 `int64` |
| `create_snapshot_concurrency` | JSON `createSnapshotConcurrency` | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | JSON `pauseConcurrency` | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | JSON `resumeConcurrency` | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | JSON `createSandboxConcurrency` | `int` | 可省 | 格式 `int32` |

### `Quota.delete`

按 `team_id` 删除该 Team 的配额配置。成功后，可通过 `Quota.get_info(team_id=...)` 确认。

**返回类型**　`OperationSuccessResult`。

```python
result = client.Quota.delete(team_id=team_id)
print(type(result).__name__, {"http": result.api_metadata.status_code, "code": result.code})
```

**杭州服务实测输出**

```text
OperationSuccessResult {'http': 200, 'code': '200'}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |

## Volume

### `Volume.create`

名称使用 `name`，须提供一种存储配置，如 `oss_volume_config`。角色和 VPC 是顶层字段 `role` 和 `vpc_config`。返回 `result.volume.volume_id`；服务可返回 HTTP 201。

**返回类型**　`VolumeCreateResult`。

```python
oss_config = {"bucket_name": bucket_name, "bucket_path": "/input/",
              "read_only": True, "endpoint": "oss-cn-hangzhou.aliyuncs.com"}
result = await client.AsyncVolume.create(name=volume_name, team_id=team_id, oss_volume_config=oss_config)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code,
       'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

**杭州服务实测输出**

```text
{'type': 'VolumeCreateResult', 'http': 201, 'bucket_path': '/input/', 'read_only': True}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `name` | JSON `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `oss_volume_config` | JSON `ossVolumeConfig` | `OSSVolumeConfig` | 可省 | — |
| `role` | JSON `role` | `str` | 可省 | — |
| `vpc_config` | JSON `vpcConfig` | `CreateVolumeVpcConfig` | 可省 | — |
| `agentic_bucket_volume_config` | JSON `agenticBucketVolumeConfig` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | JSON `juiceFsVolumeConfig` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | JSON `agenticFsVolumeConfig` | `CreateVolumeAgenticFsVolumeConfig` | 可省 | — |

### `Volume.list`

按 `team_id` 列出卷，可用 `name`、`status` 或 `storage_class` 等字段筛选。每项通过 `item.name` 读取卷名。

**返回类型**　`CloudPaginator[VolumeInfo, VolumePage]`。

```python
pages = client.AsyncVolume.list(team_id=team_id, name=volume_name, max_results=20)
items = await pages.next_items()
result = pages.last_result
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'count': len(result.volumes)})
```

**杭州服务实测输出**

```text
{'type': 'VolumePage', 'http': 200, 'count': 1}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `name` | query `name` | `str` | 可省 | — |
| `status` | query `status` | `'CREATING' / 'AVAILABLE' / 'ERROR' / 'DELETING'` | 可省 | — |
| `resource_group_id` | query `resourceGroupId` | `str` | 可省 | — |
| `user_id` | query `userId` | `str` | 可省 | — |
| `max_results` | query `maxResults` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | query `nextToken` | `str / None` | 可省 | 服务默认 `None` |
| `storage_class` | query `storageClass` | `'OSS' / 'AGENTIC_BUCKET' / 'AGENTIC_FS' / 'JUICE_FS'` | 可省 | — |

### `Volume.get_info`

用 `result.volume.name`、`storage_class` 和相应存储配置查看详情；`bucket_path` 是存储位置。

**返回类型**　`VolumeGetResult`。

```python
result = await client.AsyncVolume.get_info(team_id=team_id, volume_id=volume_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code,
       'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

**杭州服务实测输出**

```text
{'type': 'VolumeGetResult', 'http': 200, 'bucket_path': '/input/', 'read_only': True}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | path `volumeId` | `str` | 必填 | — |

### `Volume.update`

按服务约束更新卷的存储配置。仅更改 `role` 或 `vpc_config` 可能覆盖现有挂载配置的其余部分，因此这类不能精确表达的补丁会在写入前拒绝。

**返回类型**　`VolumeUpdateResult`。

```python
oss_config = {"bucket_name": bucket_name, "bucket_path": "/output/",
              "read_only": True, "endpoint": "oss-cn-hangzhou.aliyuncs.com"}
result = await client.AsyncVolume.update(team_id=team_id, volume_id=volume_id, oss_volume_config=oss_config)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code,
       'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

**杭州服务实测输出**

```text
{'type': 'VolumeUpdateResult', 'http': 200, 'bucket_path': '/output/', 'read_only': True}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | path `volumeId` | `str` | 必填 | — |
| `oss_volume_config` | JSON `ossVolumeConfig` | `OSSVolumeConfig` | 可省 | — |
| `role` | JSON `role` | `str / None` | 可省 | — |
| `vpc_config` | JSON `vpcConfig` | `UpdateVolumeVpcConfig / None` | 可省 | — |
| `agentic_bucket_volume_config` | JSON `agenticBucketVolumeConfig` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | JSON `juiceFsVolumeConfig` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | JSON `agenticFsVolumeConfig` | `UpdateVolumeAgenticFsVolumeConfig` | 可省 | — |

### `Volume.delete`

删除卷配置后，可按 ID 查询详情并按名称查列表确认。

**返回类型**　`OperationSuccessResult`。

```python
result = await client.AsyncVolume.delete(team_id=team_id, volume_id=volume_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

**杭州服务实测输出**

```text
{'type': 'OperationSuccessResult', 'http': 200}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | path `volumeId` | `str` | 必填 | — |

## Snapshot

### `Snapshot.create`

由指定 Team 的现有 Sandbox 创建快照，实例类型和状态须满足现行服务条件。标签项使用 `tag_key`、`tag_value`。`client_token` 和 `snapshot_retention` 在提交前拒绝。HTTP 201 表示创建已受理，快照 ID 取自 `result.snapshot.snapshot_id`，可再次查询确认 `status`。

**返回类型**　`SnapshotCreateResult`。

```python
result = client.Snapshot.create(
    team_id=team_id, sandbox_id=sandbox_id, name=marker, request_timeout=90,
)
print({"response_type": type(result).__name__, "status_code": result.api_metadata.status_code,
       "same_source": result.snapshot.source_sandbox_id == sandbox_id,
       "snapshot_id": result.snapshot.snapshot_id, "status": result.snapshot.status})
```

**杭州服务实测输出**

```text
{'response_type': 'SnapshotCreateResult', 'status_code': 201, 'same_source': True, 'snapshot_id': '<snapshot-id>', 'status': 'Available'}
```

要确认恢复的是这次快照中的文件，在拍快照前先在源实例写入内容。

```python
sb.files.write("/tmp/sdk-gen2-roundtrip", b"hello from the snapshot\n")
```

待该快照的 `status` 为 `Available` 后，用 Team 名称和快照名称启动另一个实例。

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


| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `client_token` | JSON `clientToken` | `str` | 可省 | 现行服务不支持 |
| `sandbox_id` | JSON `sandboxId` | `str` | 必填 | — |
| `snapshot_retention` | JSON `snapshotRetention` | `int` | 可省 | 现行服务不支持 |
| `name` | JSON `name` | `str` | 可省 | — |
| `resource_tags` | JSON `resourceTags` | `list[CreateSnapshotResourceTagsItem]` | 可省 | — |

### `Snapshot.list`

支持按来源实例、名称、资源组及资源标签筛选。通过 `pages.last_result.snapshots` 读取该页。杭州实测，详情显示 `Available` 后，按 `sandbox_id` 筛选的第一页曾先返回空列表，随后同一查询读到下例的记录。`SnapshotInfo.memory_mb` 是快照 API 自身的字段名。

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | query `sandboxId` | `str` | 可省 | — |
| `name` | query `name` | `str` | 可省 | — |
| `resource_group_id` | query `resourceGroupId` | `str` | 可省 | — |
| `max_results` | query `maxResults` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | query `nextToken` | `str / None` | 可省 | 服务默认 `None` |
| `resource_tags` | query `resourceTags` | `list[ListSnapshotsResourceTagsItem]` | 可省 | JSON 结构 |
| `resource_tags[].tag_key` | query JSON 数组项 `tagKey` | `str` | 可省 | — |
| `resource_tags[].tag_value` | query JSON 数组项 `tagValue` | `str` | 可省 | — |

### `Snapshot.get_info`

在指定 Team 查单个快照。用 `result.snapshot.status` 查看状态，从 `source_sandbox_id` 核对来源实例。

**返回类型**　`SnapshotGetResult`。

```python
result = await client.AsyncSnapshot.get_info(snapshot_id, team_id=team_id)
print({"response_type": type(result).__name__, "status_code": result.api_metadata.status_code,
       "snapshot_id": result.snapshot.snapshot_id, "status": result.snapshot.status})
```

**杭州服务实测输出**

```text
{'response_type': 'SnapshotGetResult', 'status_code': 200, 'snapshot_id': '<snapshot-id>', 'status': 'Available'}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `snapshot_id` | path `snapshotId` | `str` | 必填 | — |

### `Snapshot.delete`

仅删除目标 Team 和快照 ID 指定的资源。删除后查询详情可确认是否仍可见。

**返回类型**　`OperationSuccessResult`。

```python
result = await client.AsyncSnapshot.delete(snapshot_id, team_id=team_id)
after_delete = None
try:
    client.Snapshot.get_info(snapshot_id, team_id=team_id)
except CloudApiError as error:
    after_delete = error.status_code
print({"response_type": type(result).__name__, "status_code": result.api_metadata.status_code,
       "get_after_delete": after_delete})
```

**杭州服务实测输出**

```text
{'response_type': 'OperationSuccessResult', 'status_code': 200, 'get_after_delete': 404}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | 最少字符 `1` |
| `snapshot_id` | path `snapshotId` | `str` | 必填 | — |

## TemplateCache

### `TemplateCache.create`

在指定 Team 和模板下启用缓存。`result.template_cache.status` 是当前状态，请等待该缓存就绪后使用。

**返回类型**　`TemplateCacheCreateResult`。

```python
result = client.TemplateCache.create(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code,
       'status': result.template_cache.status, 'progress': result.template_cache.progress})
```

**杭州服务实测输出**

```text
{'type': 'TemplateCacheCreateResult', 'http': 200, 'status': 'creating', 'progress': 0}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `template_id` | JSON `templateId` | `str` | 必填 | — |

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `template_id` | query `templateId` | `str` | 可省 | — |
| `status` | query `status` | `str` | 可省 | — |
| `max_results` | query `maxResults` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | query `nextToken` | `str / None` | 可省 | 服务默认 `None` |

### `TemplateCache.get_info`

核对 `result.template_cache.team_id`、`template_id` 和 `status`。

**返回类型**　`TemplateCacheGetResult`。

```python
result = client.TemplateCache.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code,
       'status': result.template_cache.status, 'progress': result.template_cache.progress})
```

**杭州服务实测输出**

```text
{'type': 'TemplateCacheGetResult', 'http': 200, 'status': 'creating', 'progress': 0}
```

缓存就绪后，再次执行同一个查询，实际输出为

```text
{'type': 'TemplateCacheGetResult', 'http': 200, 'status': 'ready', 'progress': 100}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `template_id` | path `templateId` | `str` | 必填 | — |
| `team_id` | path `teamId` | `str` | 必填 | — |

### `TemplateCache.delete`

按模板 ID 删除指定 Team 的缓存。可重新查询核对结果。

**返回类型**　`OperationSuccessResult`。

```python
result = client.TemplateCache.delete(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

**杭州服务实测输出**

```text
{'type': 'OperationSuccessResult', 'http': 200}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `template_id` | path `templateId` | `str` | 必填 | — |
| `team_id` | path `teamId` | `str` | 必填 | — |

## WarmPool

### `WarmPool.create`

要求该 Team 和模板已开通预热池。通过 `capacity_policy.min_ready_sandboxes` 提交所需容量。

**返回类型**　`WarmPoolCreateResult`。

```python
result = await client.AsyncWarmPool.create(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 0})
print({'type': type(result).__name__, 'http': result.api_metadata.status_code,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

**杭州服务实测输出**

```text
{'type': 'WarmPoolCreateResult', 'http': 200, 'min_ready_sandboxes': 0, 'ready': UNSET}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `template_id` | JSON `templateId` | `str` | 必填 | — |
| `capacity_policy` | JSON `capacityPolicy` | `WarmPoolCapacityPolicyOptions` | 必填 | — |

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

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `max_results` | query `maxResults` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | query `nextToken` | `str / None` | 可省 | 服务默认 `None` |

### `WarmPool.get_info`

通过 `result.warm_pool.target_capacity` 读取当前目标容量，通过 `ready` 读取实际就绪数。计数 `0` 表示观察到的数量为零。`ready`、`preparing`、`releasing` 和 `capacity_observed_time` 的值为 `None` 时，服务显式返回了空值。可用 `value is UNSET` 判断服务是否省略了字段。`current_error` 为 `None` 表示服务未报告后台错误。

**返回类型**　`WarmPoolGetResult`。

```python
result = await client.AsyncWarmPool.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

**杭州服务实测输出**

```text
{'type': 'WarmPoolGetResult', 'http': 200, 'min_ready_sandboxes': 1, 'ready': 1}
```

下面的同步调用查询一个最低就绪数设为零的新预热池。

```python
result = client.WarmPool.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes,
       'ready': result.warm_pool.ready})
```

**杭州服务实测输出**

```text
{'type': 'WarmPoolGetResult', 'http': 200, 'min_ready_sandboxes': 0, 'ready': 0}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `template_id` | path `templateId` | `str` | 必填 | — |

### `WarmPool.update`

用 `capacity_policy={"min_ready_sandboxes": N}` 设置该模板的预热目标。可再次查询详情确认实际就绪数量。

**返回类型**　`WarmPoolUpdateResult`。

```python
result = await client.AsyncWarmPool.update(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 1})
print({'type': type(result).__name__, 'http': result.api_metadata.status_code,
       'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

**杭州服务实测输出**

```text
{'type': 'WarmPoolUpdateResult', 'http': 200, 'min_ready_sandboxes': 1, 'ready': UNSET}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `template_id` | path `templateId` | `str` | 必填 | — |
| `capacity_policy` | JSON `capacityPolicy` | `WarmPoolCapacityPolicyOptions` | 必填 | — |

### `WarmPool.delete`

服务可返回 HTTP 202 表示已受理。稍后按同一 Team 和模板 ID 查询，404 `WarmPoolNotFound` 表示资源已释放。

**返回类型**　`OperationSuccessResult`。

```python
result = await client.AsyncWarmPool.delete(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

**杭州服务实测输出**

```text
{'type': 'OperationSuccessResult', 'http': 202}
```

| Python 参数 | API 字段和位置 | 类型或结构 | 传参 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | path `teamId` | `str` | 必填 | — |
| `template_id` | path `templateId` | `str` | 必填 | — |

## Sandbox 数据方法

下列示例中的 `sb` 是已连接的 `Sandbox` 或 `AsyncSandbox`。异步实例在调用远端方法时使用 `await`。`get_host`、`download_url`、`upload_url` 在两种实例上都直接返回字符串。使用签名 URL 时，请求还需满足目标实例的访问策略。

`files.make_dir` 的两组输出取自 2026-12-05 的一代和二代实例。其余数据方法及下文原生句柄的示例取自 2026-12-04，当时杭州同地域客户端使用 E2B 2.51.0，经公网连接私有 `base` 实例的 envd 0.5.2。从工作站访问时，列进程和建立 PTY 均出现过超时。文件示例共用实例内目录 `/tmp/preview-sdk-docs`。先执行 `sb.files.make_dir("/tmp/preview-sdk-docs")` 创建该目录，用 `files.write` 写入 `doc.bin`，用 `files.write_files` 写入 `first.txt` 和 `second.txt`，即可运行后续查询、重命名、删除和读取流的示例。监听示例展示了首次写入 `event.txt` 时的同一组事件，单独复现可以使用空目录。终端使用 `from e2b import PtySize`。异步读取流示例中的 `async_sb` 是连接同一实例的 `AsyncSandbox`。

### 参数和返回对象

| 参数 | Python 类型与约定 |
| --- | --- |
| `path`、`old_path`、`new_path`、`cwd`、`cmd`、`user` | 路径、命令及用户名为字符串。文件方法的路径属于实例。未指定 `user` 时按当前 envd 的用户规则执行。 |
| `pid`、`port`、`depth`、`size` | PID 和端口为整数。目录深度为整数，默认 1。终端尺寸用 `PtySize(rows=int, cols=int)`。 |
| `request_timeout`、`timeout`、`stream_idle_timeout`、`use_signature_expiration` | 前三者接受浮点秒数或 `None`。同步命令和 PTY 的流式调用保留 `request_timeout`，流的期限由 `timeout` 控制。异步调用还用 `request_timeout` 限制等待首个事件的时间。URL 签名有效期接受整数秒数或 `None`。 |
| `envs`、`metadata` | 字符串键值字典。命令的 `envs` 传给进程。写文件的 `metadata` 描述文件自定义属性，一次批量调用共用一组值。 |
| `background`、`stdin` | 命令的可选布尔参数，默认均为 `None`。前台返回 `CommandResult`，后台返回同步或异步进程句柄。需要向进程写入时以 `stdin=True` 启动。关闭标准输入要求 envd 至少 0.5.2。 |
| `on_stdout`、`on_stderr`、`on_pty`、`on_data` | 标准输出和错误回调接收 `str`，PTY 回调接收 `bytes`。同步后台命令在 `handle.wait` 传回调。异步命令在 `run` 或 `connect` 传回调，异步 PTY 创建或重连都必传 `on_data`。异步接口接受返回 `None` 的回调，也接受异步回调。 |
| `data`、`files` | 命令标准输入接收 `str` 或 `bytes`，PTY 输入接收 `bytes`。文件写入接收 `str`、`bytes` 或打开的 IO。批量写入接收列表，每项含远端 `path: str` 和上述类型的 `data`，结果为按调用返回的 `list[WriteInfo]`。 |
| `format`、`gzip`、`use_octet_stream` | 文件读取格式为三个字面值之一。压缩开关为布尔值。写入传输选择允许布尔值或 None，版本门槛见下文。 |
| `recursive`、`include_entry`、`allow_network_mounts`、`on_event`、`on_exit` | 三个监听开关为布尔值。异步必传的 `on_event` 接收 `FilesystemEvent`。可选 `on_exit` 接收异常或 None。同步在 `get_new_events()` 取事件。 |

文件读写主要查看 `WriteInfo.path/name/type` 或 `EntryInfo.size/type/path`。命令前台或 `handle.wait()` 返回的 `CommandResult` 提供 `stdout`、`stderr`、`exit_code`。命令列表返回 `list[ProcessInfo]`，可取进程的 `pid`、`cmd`、`args`。创建和连接终端返回进程句柄，终端产生的字节从对应回调取得。

<a id="sb-is_running"></a>

### `sb.is_running`

参数 `(request_timeout=None)`。返回 `bool`。

**输入**

```python
print(repr(sb.is_running(request_timeout=7)))
```

**运行输出**

```text
True
```

该值来自实例的 envd 健康检查。

<a id="sb-download_url"></a>

### `sb.download_url`

参数 `(path, user=None, use_signature_expiration=None)`。返回 `str`。

**输入**

```python
print(repr(sb.download_url("/tmp/preview-sdk-docs/doc.bin", use_signature_expiration=60)))
```

**运行输出**

```text
'https://49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com/files?path=%2Ftmp%2Fpreview-sdk-docs%2Fdoc.bin&signature=<signature>&signature_expiration=1796357310'
```

返回值是包含签名的 URL 字符串。示例隐藏了实例 ID 和签名。受保护实例上，单独用签名 URL 执行 GET 曾返回 403；加上同一实例的 `X-Access-Token` 后，下载返回 200。

<a id="sb-upload_url"></a>

### `sb.upload_url`

参数 `(path, user=None, use_signature_expiration=None)`。返回 `str`。

**输入**

```python
print(repr(sb.upload_url("/tmp/preview-sdk-docs/doc.bin", use_signature_expiration=60)))
```

**运行输出**

```text
'https://49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com/files?path=%2Ftmp%2Fpreview-sdk-docs%2Fdoc.bin&signature=<signature>&signature_expiration=1796357310'
```

返回值是包含签名的 URL 字符串。示例隐藏了实例 ID 和签名。上传使用 multipart POST。在受保护实例上，单用签名 URL 曾返回 403。加上同一实例的 `X-Access-Token` 后，0.5.2 返回 201，0.6.1 返回 200，两次均已读回上传的字节。

<a id="sb-get_host"></a>

### `sb.get_host`

参数 `(port)`。返回 `str`。

**输入**

```python
print(repr(sb.get_host(49983)))
```

**运行输出**

```text
'49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com'
```

可以把返回的主机名与 `https://` 拼接以访问该端口。这里传入的是 envd 端口；业务端口遵循自己的访问策略。

<a id="sb-commands-list"></a>

### `sb.commands.list`

参数 `(request_timeout=None)`。返回 `list[ProcessInfo]`。

**输入**

```python
h = sb.commands.run("exec sleep 30", background=True, timeout=28, request_timeout=7)
rows = sb.commands.list(request_timeout=7)
print(repr([{"pid": p.pid, "cmd": p.cmd, "args": p.args} for p in rows if p.pid == h.pid]))
```

**运行输出**

```text
[{'pid': 3, 'cmd': '/bin/bash', 'args': ['-l', '-c', 'exec sleep 30']}]
```

`rows` 是 `list[ProcessInfo]`。示例只打印本次启动的进程，并选取其 PID、命令和参数。Python 属性可通过 `p.pid`、`p.cmd`、`p.args` 读取。

<a id="sb-commands-kill"></a>

### `sb.commands.kill`

参数 `(pid, request_timeout=None)`。返回 `bool`。

**输入**

```python
h = sb.commands.run("exec sleep 30", background=True, timeout=28, request_timeout=7)
print(repr(sb.commands.kill(h.pid, request_timeout=7)))
```

**运行输出**

```text
True
```

输入为进程的 PID。返回 `True` 表示已向该进程执行终止操作。

<a id="sb-commands-send_stdin"></a>

### `sb.commands.send_stdin`

参数 `(pid, data, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(sb.commands.send_stdin(h.pid, "café\n", request_timeout=7)))
print(repr(h.wait()))
```

**运行输出**

```text
None
CommandResult(stderr='', stdout='received:café', exit_code=0, error=None)
```

第一行是写入标准输入的返回值，第二行是进程结束后的 `CommandResult`。

<a id="sb-commands-close_stdin"></a>

### `sb.commands.close_stdin`

参数 `(pid, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('cat; printf "done"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(sb.commands.close_stdin(h.pid, request_timeout=7)))
print(repr(h.wait()))
```

**运行输出**

```text
None
CommandResult(stderr='', stdout='done', exit_code=0, error=None)
```

关闭后，`cat` 读到 EOF 并退出。下一条 shell 指令输出了 `done`。

<a id="sb-commands-run"></a>

### `sb.commands.run`

参数 `(cmd, background=None, envs=None, user=None, cwd=None, on_stdout=None, on_stderr=None, stdin=None, timeout=60, request_timeout=None)`。前台返回 `CommandResult`。传 `background=True` 时，同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

**输入**

```python
print(repr(sb.commands.run("printf ready", timeout=7, request_timeout=6)))
```

**运行输出**

```text
CommandResult(stderr='', stdout='ready', exit_code=0, error=None)
```

前台调用可通过 `result.stdout`、`result.stderr` 和 `result.exit_code` 处理结果。用 `background=True` 启动时，调用返回进程句柄。

<a id="sb-commands-connect"></a>

### `sb.commands.connect`

同步参数 `(pid, timeout=60, request_timeout=None)`

异步参数 `(pid, timeout=60, request_timeout=None, on_stdout=None, on_stderr=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

**输入**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
_ = h.disconnect()
resumed = sb.commands.connect(h.pid, timeout=18, request_timeout=7)
print(repr({"type": type(resumed).__name__, "pid": resumed.pid}))
_ = sb.commands.send_stdin(resumed.pid, "reconnected\n", request_timeout=7)
print(repr(resumed.wait()))
```

**运行输出**

```text
{'type': 'CommandHandle', 'pid': 10}
CommandResult(stderr='', stdout='received:reconnected', exit_code=0, error=None)
```

`connect` 返回 `CommandHandle`。示例打印重连句柄的类名和 PID，再给同一进程传入一行文本并等待结果。异步重连取得 `AsyncCommandHandle`。

<a id="sb-pty-kill"></a>

### `sb.pty.kill`

参数 `(pid, request_timeout=None)`。返回 `bool`。

**输入**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr(sb.pty.kill(term.pid, request_timeout=7)))
```

**运行输出**

```text
True
```

示例先创建一个终端，然后用该终端的 PID 终止它。

<a id="sb-pty-send_stdin"></a>

### `sb.pty.send_stdin`

参数 `(pid, data, request_timeout=None)`。返回 `None`。

**输入**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr(sb.pty.send_stdin(term.pid, b"printf 'reply=%03d\\n' 12; exit\n", request_timeout=7)))
chunks = []
_ = term.wait(on_pty=chunks.append)
print(repr([line for line in b"".join(chunks).splitlines() if line == b"reply=012"]))
```

**运行输出**

```text
None
[b'reply=012']
```

第一行是发送字节后的返回值。第二行从终端回调中选取了命令输出的 `reply=012`。

<a id="sb-pty-create"></a>

### `sb.pty.create`

同步参数 `(size, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)`

异步参数 `(size, on_data, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

**输入**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr({"type": type(term).__name__, "pid": term.pid}))
```

**运行输出**

```text
{'type': 'CommandHandle', 'pid': 11}
```

同步接口返回 `CommandHandle`，示例打印类型和 PID。异步接口在创建时传 `on_data`，返回 `AsyncCommandHandle`。

<a id="sb-pty-connect"></a>

### `sb.pty.connect`

同步参数 `(pid, timeout=60, request_timeout=None)`

异步参数 `(pid, on_data, timeout=60, request_timeout=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

**输入**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
_ = term.disconnect()
t = sb.pty.connect(term.pid, timeout=18, request_timeout=7)
print(repr({"type": type(t).__name__, "pid": t.pid}))
_ = sb.pty.send_stdin(t.pid, b"exit\n", request_timeout=7)
print(repr(t.wait().exit_code))
```

**运行输出**

```text
{'type': 'CommandHandle', 'pid': 13}
0
```

示例打印重连句柄的类型和 PID。向这个终端发送 `exit` 后可从 `wait()` 结果取得退出码。

<a id="sb-pty-resize"></a>

### `sb.pty.resize`

参数 `(pid, size, request_timeout=None)`。返回 `None`。

**输入**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr(sb.pty.resize(term.pid, PtySize(rows=37, cols=97), request_timeout=7)))
_ = sb.pty.send_stdin(term.pid, b"stty size; exit\n")
chunks = []
_ = term.wait(on_pty=chunks.append)
print(repr([line for line in b"".join(chunks).splitlines() if line == b"37 97"]))
```

**运行输出**

```text
None
[b'37 97']
```

尺寸以行和列表示。第二行选取终端里运行 `stty size` 实际输出的行。

<a id="sb-files-read"></a>

### `sb.files.read`

参数 `(path, format='text', user=None, request_timeout=None, gzip=False, stream_idle_timeout=None)`。返回 `str`、`bytearray`、`FileStreamReader`、`AsyncFileStreamReader`。

**输入**

```python
print(repr(sb.files.read("/tmp/preview-sdk-docs/doc.bin", format="bytes", request_timeout=8)))
```

**运行输出**

```text
bytearray(b'A\x00\xff\n')
```

`format="bytes"` 返回 `bytearray`。可用 `bytes(data)` 取得不可变字节串。文本和流的格式见本节末尾。

<a id="sb-files-write"></a>

### `sb.files.write`

参数 `(path, data, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。返回 `WriteInfo`。

**输入**

```python
print(repr(sb.files.write("/tmp/preview-sdk-docs/doc.bin", b"A\x00\xff\n", request_timeout=8)))
```

**运行输出**

```text
WriteInfo(name='doc.bin', type=None, path='/tmp/preview-sdk-docs/doc.bin', metadata=None)
```

返回 `WriteInfo`。本次写响应的 `type` 和 `metadata` 均为 `None`。可用 `result.path` 取实例内路径。

<a id="sb-files-write_files"></a>

### `sb.files.write_files`

参数 `(files, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。返回 `list[WriteInfo]`。

**输入**

```python
print(repr(sb.files.write_files([{"path": "/tmp/preview-sdk-docs/first.txt", "data": "first"}, {"path": "/tmp/preview-sdk-docs/second.txt", "data": "second"}], request_timeout=8)))
```

**运行输出**

```text
[WriteInfo(name='first.txt', type=None, path='/tmp/preview-sdk-docs/first.txt', metadata=None), WriteInfo(name='second.txt', type=None, path='/tmp/preview-sdk-docs/second.txt', metadata=None)]
```

返回 `list[WriteInfo]`。例如用 `rows[0].path` 取得一个目标路径。批次单项失败时，其他项可能已经写入，可按各路径回读。

<a id="sb-files-list"></a>

### `sb.files.list`

参数 `(path, depth=1, user=None, request_timeout=None)`。返回 `list[EntryInfo]`。

**输入**

```python
print(repr(sb.files.list("/tmp/preview-sdk-docs", request_timeout=8)))
```

**运行输出**

```text
[EntryInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/preview-sdk-docs/doc.bin', metadata=None, size=4, mode=420, permissions='-rw-r--r--', owner='1000', group='1000', modified_time=datetime.datetime(2026, 12, 4, 4, 7, 30, tzinfo=datetime.timezone.utc), symlink_target=None), EntryInfo(name='first.txt', type=<FileType.FILE: 'file'>, path='/tmp/preview-sdk-docs/first.txt', metadata=None, size=5, mode=420, permissions='-rw-r--r--', owner='1000', group='1000', modified_time=datetime.datetime(2026, 12, 4, 4, 7, 31, tzinfo=datetime.timezone.utc), symlink_target=None), EntryInfo(name='second.txt', type=<FileType.FILE: 'file'>, path='/tmp/preview-sdk-docs/second.txt', metadata=None, size=6, mode=420, permissions='-rw-r--r--', owner='1000', group='1000', modified_time=datetime.datetime(2026, 12, 4, 4, 7, 31, tzinfo=datetime.timezone.utc), symlink_target=None)]
```

返回 `list[EntryInfo]`。例如用 `row.path`、`row.size` 和 `row.type.value` 读取路径、字节数和文件类型。

<a id="sb-files-exists"></a>

### `sb.files.exists`

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。

**输入**

```python
print(repr(sb.files.exists("/tmp/preview-sdk-docs/doc.bin", request_timeout=8)))
```

**运行输出**

```text
True
```

这里查询的是前面写入的二进制文件。

<a id="sb-files-get_info"></a>

### `sb.files.get_info`

参数 `(path, user=None, request_timeout=None)`。返回 `EntryInfo`。

**输入**

```python
print(repr(sb.files.get_info("/tmp/preview-sdk-docs/doc.bin", request_timeout=8)))
```

**运行输出**

```text
EntryInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/preview-sdk-docs/doc.bin', metadata=None, size=4, mode=420, permissions='-rw-r--r--', owner='1000', group='1000', modified_time=datetime.datetime(2026, 12, 4, 4, 7, 30, tzinfo=datetime.timezone.utc), symlink_target=None)
```

文件详情是 `EntryInfo`。`size` 的单位是字节，`modified_time` 是带时区的 `datetime`。

<a id="sb-files-remove"></a>

### `sb.files.remove`

参数 `(path, user=None, request_timeout=None)`。返回 `None`。

**输入**

```python
print(repr(sb.files.remove("/tmp/preview-sdk-docs/renamed.txt", request_timeout=8)))
print(repr(sb.files.exists("/tmp/preview-sdk-docs/renamed.txt", request_timeout=8)))
```

**运行输出**

```text
None
False
```

第一行是删除调用的返回值，第二行是检查同一路径是否存在的结果。

<a id="sb-files-rename"></a>

### `sb.files.rename`

参数 `(old_path, new_path, user=None, request_timeout=None)`。返回 `EntryInfo`。

**输入**

```python
print(repr(sb.files.rename("/tmp/preview-sdk-docs/first.txt", "/tmp/preview-sdk-docs/renamed.txt", request_timeout=8)))
```

**运行输出**

```text
EntryInfo(name='renamed.txt', type=<FileType.FILE: 'file'>, path='/tmp/preview-sdk-docs/renamed.txt', metadata=None, size=5, mode=420, permissions='-rw-r--r--', owner='1000', group='1000', modified_time=datetime.datetime(2026, 12, 4, 4, 7, 31, tzinfo=datetime.timezone.utc), symlink_target=None)
```

返回 `EntryInfo`，其中 `name`、`path` 指向目标文件。

<a id="sb-files-make_dir"></a>

### `sb.files.make_dir`

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。下面的示例为本次调用生成新的目录名，然后在同一个实例内连续创建同一路径。

```python
from secrets import token_hex

root = "/tmp/sdk-acceptance-" + token_hex(8)
sb.commands.run("mkdir -m 700 " + root, timeout=18, request_timeout=7)
path = root + "/parent/child"
print(repr(sb.files.make_dir(path, request_timeout=7)))
print(repr(sb.files.make_dir(path, request_timeout=7)))
```

**杭州 base 模板（envd 0.5.2）的运行输出**

```text
True
True
```

**杭州二代 Linux 模板（envd 0.6.1）的运行输出**

```text
True
False
```

可用 `sb.files.exists(path)` 确认目录是否存在。

<a id="sb-files-watch_dir"></a>

### `sb.files.watch_dir`

同步参数 `(path, user=None, request_timeout=None, recursive=False, include_entry=False, allow_network_mounts=False)`

异步参数 `(path, on_event, on_exit=None, user=None, request_timeout=None, timeout=60, recursive=False, include_entry=False, allow_network_mounts=False)`。返回 `WatchHandle`、`AsyncWatchHandle`。

**输入**

```python
watch = sb.files.watch_dir("/tmp/preview-sdk-docs", request_timeout=6)
print(repr(type(watch).__name__))
import time
_ = sb.files.write("/tmp/preview-sdk-docs/event.txt", "watch me", request_timeout=8)
events = []
for _ in range(12):
    events.extend(watch.get_new_events(request_timeout=6))
    if any(e.name == "event.txt" for e in events):
        break
    time.sleep(0.2)
print(repr([e for e in events if e.name == "event.txt"]))
```

**运行输出**

```text
'WatchHandle'
[FilesystemEvent(name='event.txt', type=<FilesystemEventType.CREATE: 'create'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.WRITE: 'write'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.CHMOD: 'chmod'>, entry=None)]
```

同步调用返回 `WatchHandle`，事件需单独从句柄取出。签名中的高级选项有版本条件。异步调用需传 `on_event`，每次回调收到一个 `FilesystemEvent`。

`files.read` 的 `format` 可为 `"text"`、`"bytes"`、`"stream"`，分别返回 `str`、`bytearray` 或读取流。`stream_idle_timeout` 只在异步流式读取中生效，同步流使用传输层的空闲超时。envd 0.5.2 的文件上传使用未压缩的 multipart。从 0.5.7 起，上传可选 gzip 或 octet-stream。异步批量 octet-stream 上传并发写入，某一项报错后其余上传可能仍在进行，可按各目标路径核对结果。

文件写入的非空 `metadata` 要求 envd 至少为 0.6.2。在 0.6.1，单文件及批量写入都会在上传前抛出 `TemplateException`。阿里云极速版的兼容说明将文件自定义元数据列为未支持，普通写入可省略它。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

目录监听启用 `recursive` 要求 envd 至少为 0.1.4。`include_entry` 和 `allow_network_mounts` 分别要求至少 0.6.3 和 0.6.4，在 0.6.1 启用其中任一项都会在监听前抛出 `TemplateException`。更高版本的阿里云 envd 是否能返回条目信息或网络挂载事件，仍待确认。

## 数据对象、分页与本地辅助方法

本节涉及的本地类型可按下列方式导入。

```python
from pathlib import Path

from agent_sandbox_sdk import FileContent
from e2b import WriteInfo
```

进程、终端、目录监听和下载流的句柄来自相应的实例调用。同步命令在 `handle.wait(...)` 中设置输出回调，异步命令在创建或连接时设置回调，再调用 `await handle.wait()`。PTY 句柄沿用命令句柄类型，直接调用其 `send_stdin()`、`close_stdin()` 会在本地抛出 `SandboxException`。向终端输入字节请使用 `sb.pty.send_stdin(pid, data)`。

模板配方、`FileContent` 和 `WriteInfo.from_dict` 均在本地执行。配方方法返回可供下一步使用的 Python 对象。涉及本地文件的示例使用临时目录。配方的 `image`、`username`、`password`、`start_cmd` 为字符串。`run_cmd` 的 `command` 接受字符串或字符串列表，`ready_cmd` 接受字符串或 E2B 的 `ReadyCmd`，`workdir` 接受字符串或 `pathlib.Path`。本地文件的 `file_path` 接受字符串或 `Path`，`base64_data` 接受字符串或字节。`encoding` 省略时返回字节，传编码名时返回文本。分页器的 `api_headers` 是可选的字符串键值字典，异步取页用 `await pages.next_items()`。

<a id="commandhandle-disconnect"></a>

### `CommandHandle.disconnect`

参数 `()`。返回 `None`。

**输入**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(h.disconnect()))
```

**运行输出**

```text
None
```

`disconnect()` 关闭输出连接，原进程可以按 PID 重连。

<a id="commandhandle-wait"></a>

### `CommandHandle.wait`

同步参数 `(on_pty=None, on_stdout=None, on_stderr=None)`

异步参数 `()`。返回 `CommandResult`。

**输入**

```python
h = sb.commands.run("printf waiter", background=True, timeout=7, request_timeout=6)
print(repr(h.wait()))
```

**运行输出**

```text
CommandResult(stderr='', stdout='waiter', exit_code=0, error=None)
```

通过 `result.stdout`、`result.stderr`、`result.exit_code` 读取命令结果。异步使用 `await handle.wait()`。

<a id="commandhandle-kill"></a>

### `CommandHandle.kill`

参数 `()`。返回 `bool`。

**输入**

```python
h = sb.commands.run("exec sleep 30", background=True, timeout=28, request_timeout=7)
print(repr(h.kill()))
```

**运行输出**

```text
True
```

该方法终止与句柄关联的进程，异步使用 `await handle.kill()`。

<a id="commandhandle-send_stdin"></a>

### `CommandHandle.send_stdin`

参数 `(data, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(h.send_stdin(b"hello\n", request_timeout=7)))
print(repr(h.wait()))
```

**运行输出**

```text
None
CommandResult(stderr='', stdout='received:hello', exit_code=0, error=None)
```

示例向句柄关联的进程发送一行字节，再读取进程打印的内容。

<a id="commandhandle-close_stdin"></a>

### `CommandHandle.close_stdin`

参数 `(request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('cat; printf "done"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(h.close_stdin(request_timeout=7)))
print(repr(h.wait()))
```

**运行输出**

```text
None
CommandResult(stderr='', stdout='done', exit_code=0, error=None)
```

示例关闭标准输入，命令读到 EOF 后打印 `done`。

<a id="watchhandle-stop"></a>

### `WatchHandle.stop`

同步参数 `(request_timeout=None)`

异步参数 `()`。返回 `None`。

**输入**

```python
watch = sb.files.watch_dir("/tmp/preview-sdk-docs", request_timeout=6)
print(repr(watch.stop(request_timeout=6)))
```

**运行输出**

```text
None
```

停止后，该句柄的后续同步事件轮询会抛出 `SandboxException`。异步使用 `await watcher.stop()`。

<a id="watchhandle-get_new_events"></a>

### `WatchHandle.get_new_events`

参数 `(request_timeout=None)`。返回 `list[FilesystemEvent]`。

**输入**

```python
import time
watch = sb.files.watch_dir("/tmp/preview-sdk-docs", request_timeout=6)
_ = sb.files.write("/tmp/preview-sdk-docs/event.txt", "watch me", request_timeout=8)
events = []
for _ in range(12):
    events.extend(watch.get_new_events(request_timeout=6))
    if any(e.name == "event.txt" for e in events):
        break
    time.sleep(0.2)
print(repr([e for e in events if e.name == "event.txt"]))
```

**运行输出**

```text
[FilesystemEvent(name='event.txt', type=<FilesystemEventType.CREATE: 'create'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.WRITE: 'write'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.CHMOD: 'chmod'>, entry=None)]
```

列表的元素是 `FilesystemEvent`；可用 `event.name`、`event.type.value` 处理。一次轮询也可能返回空列表，本例在自己的等待期限内轮询。

<a id="filestreamreader-close"></a>

### `FileStreamReader.close`

参数 `()`。返回 `None`。

**输入**

```python
stream = sb.files.read("/tmp/preview-sdk-docs/doc.bin", format="stream", request_timeout=8)
print(repr(type(stream).__name__))
print(repr(stream.close()))
```

**运行输出**

```text
'FileStreamReader'
None
```

同步读取器的 `close()` 释放本地流连接并返回 `None`。

<a id="asyncfilestreamreader-aclose"></a>

### `AsyncFileStreamReader.aclose`

参数 `()`。返回 `None`。

**输入**

```python
stream = await async_sb.files.read("/tmp/preview-sdk-docs/doc.bin", format="stream", request_timeout=8)
print(repr(type(stream).__name__))
print(repr(await stream.aclose()))
```

**运行输出**

```text
'AsyncFileStreamReader'
None
```

请在异步函数或支持顶层 `await` 的 Python 会话中执行。

<a id="writeinfo-from_dict"></a>

### `WriteInfo.from_dict`

参数 `(payload)`。返回 `WriteInfo`。

**输入**

```python
result = WriteInfo.from_dict({"name": "plan.txt", "path": "/work/plan.txt", "type": "file"})
print(result)
```

**运行输出**

```text
WriteInfo(name='plan.txt', type=<FileType.FILE: 'file'>, path='/work/plan.txt', metadata=None)
```

<a id="cloudpaginator-next_items"></a>

### `CloudPaginator.next_items`

参数 `(*, request_timeout=None, api_headers=None)`。本例返回 `list[TeamInfo]`。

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

参数 `(image, username=None, password=None)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
print(recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
```

把返回的配方交给后续的 `set_workdir` 或 `run_cmd` 继续设置。

<a id="templaterecipe-run_cmd"></a>

### `TemplateRecipe.run_cmd`

参数 `(command, user=None)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.run_cmd(["python -V", "pwd"], user="app")
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_user"></a>

### `TemplateRecipe.set_user`

参数 `(user)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_user("app")
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_workdir"></a>

### `TemplateRecipe.set_workdir`

参数 `(workdir)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_workdir(Path("/opt/app"))
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_envs"></a>

### `TemplateRecipe.set_envs`

参数 `(envs)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_envs({"LANG": "C", "MODE": "test"})
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_start_cmd"></a>

### `TemplateRecipe.set_start_cmd`

参数 `(start_cmd, ready_cmd)`。返回 `FinalTemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_start_cmd("python -m http.server 8000", "curl -fsS http://localhost:8000/")
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.FinalTemplateRecipe object at <memory-address>>
False
```

<a id="templaterecipe-set_ready_cmd"></a>

### `TemplateRecipe.set_ready_cmd`

参数 `(ready_cmd)`。返回 `FinalTemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_ready_cmd("test -s /tmp/ready")
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.FinalTemplateRecipe object at <memory-address>>
False
```

<a id="filecontent-from_path"></a>

### `FileContent.from_path`

参数 `(file_path, *, encoding=None)`。返回 `bytes` 或 `str`。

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

参数 `(base64_data, *, encoding=None)`。返回 `bytes` 或 `str`。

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

参数 `(file_path)`。返回 二进制文件上下文管理器 `ContextManager[BinaryIO]`。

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

with 绑定的是二进制文件对象。最后一行在离开上下文后执行。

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
| `Sandbox.create`、`connect` | 返回 `Sandbox` 或 `AsyncSandbox` 实例。`sb.result` 是 `SandboxConnectionResult`，其 `sandbox` 是 `SandboxConnectionInfo`。从 `sb.result.sandbox.template_id` 和 `sb.result.sandbox.sandbox_id` 读取服务回显。 |
| `Sandbox.get_info`、`list` 的单一条目 | `SandboxInfo`。通过 `template_id`、`state`、`started_at`、`end_at`、`cpu` 等属性取值。`memory_size`、`disk_size` 的单位是 MB。服务仅提供 MiB 值且换算无法得到精确整数 MB 时，这两个属性为 `UNSET`。 |
| `Sandbox.list` 的整页 | 读取一页后，`pages.last_result` 是 `SandboxPage`，`sandboxes` 是 `list[SandboxInfo]`，`next_token` 保存服务给出的续页信息。 |
| `Sandbox.update` | `SandboxInfo`。收到 HTTP 204 空响应时，其中的实例业务字段为 `UNSET`。 |
| `Sandbox.pause`、`kill` | `OperationSuccessResult` 字典。空响应得到 `{}`。可从 `result.api_metadata.status_code` 读取当前调用的状态码。 |

用已有 `sb.result` 和该实例的真实 envd 版本、地址可在本地绑定数据接口。[绑定已有连接](data.md#绑定已有连接)

## 嵌套输入字段

在控制方法中将配置对象作为 Python 字典传入。下表中的 `*` 表示传入该对象时子字段必填。业务输入是否能由现行服务执行，以对应方法的说明为准。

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

以下是可直接读取的 Python 属性。每个对象还有 `api_metadata` 和 `extra_fields`。回执字典只包含服务返回的业务字段。其他模型中，缺失或无法按该字段语义换算的数据为 `UNSET`。服务显式返回且该字段允许的 JSON 空值为 `None`。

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
