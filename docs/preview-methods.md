# 0.0.1-preview 方法手册与返回示例

以下示例使用 `agent-sandbox-python-sdk==0.0.1rc0` 和 `e2b==2.51.0`。每段“输入”都给出具体调用。“运行输出”是代码打印的 Python 值。实例、分页器和句柄会保留各自的类型；示例通过公开属性取值，打印出的字典或列表展示所选字段。杭州极速版的输出中，`<sandbox-id-1>` 等尖括号标记替代了资源标识或其他敏感值。对象表示中的 `<memory-address>` 替换了 Python 进程内的地址。本地文件和模板配方示例直接在 Python 中运行。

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

**Preview 受限入口**

| 任务 | 入口 | 方法及限制 |
| --- | --- | --- |
| 管理云端模板 | `client.Template` | [create](#templatecreate)、[get_info](#templateget_info)、[update](#templateupdate)、[delete](#templatedelete) 调用时抛出 `PreviewUnsupportedError`。[list](#templatelist) 在首次取页时抛出同一异常。 |
| 分配四层网络端点 | `client.Sandbox` | [allocate_l4_endpoint](#sandboxallocate_l4_endpoint) 在发送请求前抛出 `PreviewUnsupportedError`。 |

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
| 从现行控制 API 的响应中读取连接信息 | `CurrentSandboxConnection` | [from_response](#currentsandboxconnection-from_response) |

配置字典的键、类型和枚举见[嵌套输入字段](#嵌套输入字段)。实例详情、列表项与整页响应的属性见[Sandbox 详情与分页结果](#sandbox-详情与分页结果)。

## 控制调用约定

本页按资源列出同步方法。异步使用 `client.AsyncTeam`、`client.AsyncSandbox` 等入口，业务字段与同步方法同名。以团队为例，同步详情用 `client.Team.get_info(team_id)`，异步详情用 `await client.AsyncTeam.get_info(team_id)`。云资源的 `list()` 在两种模式下都立即返回分页器，读取一页分别用 `pages.next_items()`、`await pages.next_items()`。实例内的 `files.list()` 和 `commands.list()` 直接返回列表，异步调用时使用 `await`。

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
```

所选地域的原生 POP 操作使用 RAM 凭据链。preview 的七个 Sandbox 控制方法使用指定 Team 的 API Key，可配置 `api_key` 与 `api_key_team_id`，或通过 RAM 查找该 Team 下唯一可复用的现有 Key。示例中的 `team_id`、`template_id` 等变量取自你有权使用的真实资源，`owned_*` 指允许本次修改或删除的对象。列表方法可以在 `while pages.has_next` 中继续取页，分页器在 `last_result` 中保留最近一次响应。下面按 ID 取字段的示例都找到了记录；实际使用时若遍历完仍无匹配项，应先处理空结果。

资源清单示例可列出 Team、Key、卷、快照、模板缓存、预热池和实例，也可查询指定 Team 的配额。结果取决于所选身份的权限。对没有配额配置的 Team，示例把服务返回的 `404 ResourceQuotaNotFound` 显示为“没有配额配置”，其他错误继续抛出。[资源清单示例](../examples/README.md)

各表的“必填”指 Python 签名要求。可用表中的参数名传入全部业务字段，示例另展示可按位置传入的资源标识。可选业务字段默认 `UNSET`，表示省略，只有类型含 `None` 的输入接受显式空值。`ApiKey.update` 的辅助参数 `empty_body` 默认为 `False`。服务可按运行时、Team 和参数组合要求提供更多字段。每个控制方法还接受两个仅限关键字的参数。

| 参数 | 行为 |
| --- | --- |
| `request_timeout: float \| None = None` | 覆盖本次控制请求的 HTTP 超时，单位为秒。`None` 继承客户端配置，`0` 禁用 HTTP 超时。写入超时后请按资源身份核对是否已生效。 |
| `api_headers: dict[str, str] \| None = None` | 为本次控制请求提供额外请求头。`None` 继承客户端配置，传入字典会替换客户端配置的额外请求头。SDK 按所用服务生成鉴权和路由头。 |

“服务输入”标明 HTTP 字段所在位置。SDK 将 Python 参数序列化为相应的 path、query 或 JSON 根字段。原生 POP 列表／字典查询按各接口编码。原生 POP 结果的 `api_metadata.status_code` 是 HTTP 状态码。业务响应可另含 `request_id`、`code`、`message`。例如本次 Team 删除返回 HTTP 整数 `200` 和业务字符串 `'200'`。子对象的 Python 字段见嵌套输入字段表。服务省略字段时，模型保留 `UNSET`。显式空值为 `None`。

## Sandbox

### `Sandbox.create`

在指定 Team 创建实例并返回 Sandbox。通过 `sb.sandbox_id` 取得实例 ID，`sb.result` 保存连接信息。完成任务后用 `sb.kill()` 释放。可以用 `metadata` 保存自定义信息。服务保留 `fc.sandbox.*` 和 `layerTemplateMounts`。

**输入**

```python
from secrets import token_hex

run_marker = token_hex(8)
sb = client.Sandbox.create(
    template_id="python-hello-gen2", team_id=team_id, timeout=720,
    metadata={"example": "preview-method-io", "io_run": run_marker},
    network={"allow_public_traffic": False},
)
print({"sandbox_id": sb.sandbox_id, "domain": sb.result.domain, "envd_version": sb.result.envd_version})
```

**运行输出**

```text
{'sandbox_id': '<sandbox-id>', 'domain': 'cn-hangzhou.e2b.fc.aliyuncs.com', 'envd_version': '0.6.1'}
```

示例使用测试 Team 可访问、支持暂停的二代模板 `python-hello-gen2`。请将 `template_id` 换成你的 Team 可用的模板标识。通过 `sb.result.template_id` 可以读取创建响应中的 `templateID`。服务可能在这个字段返回 `base` 等模板标识。返回的实例可直接用 `sb.files` 读写文件。异步创建返回 `AsyncSandbox`。

服务调用 `POST /sandboxes`。返回类型为 `Sandbox / AsyncSandbox`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | preview 必填 | JSON `templateID` | preview 只接受模板 ID 作为创建来源，调用时须指定 |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `template_name` | `str` | 可省略 | preview 不支持 | 创建来源的模板名称 |
| `snapshot_id` | `str` | 可省略 | preview 不支持 | 快照 ID |
| `snapshot_name` | `str` | 可省略 | preview 不支持 | 创建来源的快照名称 |
| `timeout` | `int` | 可省略 | JSON `timeout` | 实例寿命或续期时长，秒 |
| `on_timeout` | `Literal['kill', 'pause', 'pause_filesystem']` | 可省略 | preview 不支持 | 实例超时后的处理方式 |
| `auto_resume` | `bool` | 可省略 | preview 不支持 | 流量自动恢复完整暂停实例 |
| `idle_timeout` | `int` | 可省略 | preview 不支持 | 空闲超时，秒 |
| `paused_retention` | `int` | 可省略 | preview 不支持 | 暂停态保留时长，秒 |
| `metadata` | `dict[str, str]` | 可省略 | JSON `metadata` | 用户元数据，保留键由服务维护 |
| `env_vars` | `dict[str, str]` | 可省略 | JSON `envVars` | 大小写原样保留的实例环境变量 |
| `resource_tags` | `list[ResourceTagOptions]` | 可省略 | preview 不支持 | 治理标签或用于过滤的标签键值对 |
| `network` | `SandboxNetworkCreateConfig` | 可省略 | JSON `network`。出网总开关写入根字段 `allow_internet_access` | 创建支持 allow_public_traffic、allow_internet_access、mask_request_host、allow_out、deny_out 以及指定目标的 rules[].transform.headers |
| `iam` | `SandboxIdentityConfig` | 可省略 | preview 不支持 | 实例身份与权限配置 |
| `ingress_vpc_config` | `SandboxIngressVpcConfig` | 可省略 | preview 不支持 | 入站 VPC 及端口转发配置 |
| `egress_vpc_config` | `SandboxEgressVpcConfig` | 可省略 | preview 不支持 | 实例出站 VPC 配置 |
| `volume_mounts` | `SandboxVolumeMountsOptions` | 可省略 | preview 不支持 | 要挂载的卷及实例内路径 |
| `sandbox_id` | `str` | 可省略 | preview 不支持 | 自定义实例 ID |
| `layer_template_mounts` | `list[LayerTemplateMountOptions]` | 可省略 | preview 不支持 | 额外挂载的层模板 |

### `Sandbox.list`

逐页读取 `CurrentSandboxInfo`。兼容服务用响应头返回下一页游标。读取终态记录需显式筛选 `terminated`。刚删除的实例在列表中可能暂时查不到，对该 ID 查询详情时服务返回 404。

**输入**

```python
from pprint import pprint

pages = client.Sandbox.list(team_id=team_id, state=["terminated"], max_results=2)
rows = pages.next_items()
pprint([{
    "sandbox_id": row.sandbox_id,
    "state": row.state,
    "template_id": row.template_id,
    "envd_version": row.envd_version,
    "started_at": row.started_at,
} for row in rows], sort_dicts=False)
```

**运行输出**

```text
[{'sandbox_id': '<sandbox-id-1>',
  'state': 'terminated',
  'template_id': 'base',
  'envd_version': '0.5.2',
  'started_at': '2026-12-04T04:07:12.271708Z'},
 {'sandbox_id': '<sandbox-id-2>',
  'state': 'terminated',
  'template_id': 'python-hello-gen2',
  'envd_version': '0.6.1',
  'started_at': '2026-12-04T03:53:55.076613Z'}]
```

`list()` 立即返回 `CloudPaginator`，调用 `next_items()` 才取到 `list[CurrentSandboxInfo]`。本次打印了这页两条记录的五个字段。整页在 `pages.last_result`（`CurrentSandboxPage`），继续翻页前检查 `pages.has_next`。

服务调用 `GET /v2/sandboxes`。返回类型为 `CloudPaginator[CurrentSandboxInfo, CurrentSandboxPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |
| `template_id` | `str` | 可省略 | preview 不支持 | 模板 ID |
| `max_results` | `int` | 可省略 | query `limit` | 每页最多返回的记录数 |
| `state` | `list[SandboxStateOptions]` | 可省略 | query `state` | 使用非空 Python 列表。可选 running、paused、snapshotting、snapshot_failed、terminated |
| `resource_tags` | `list[ResourceTagOptions]` | 可省略 | preview 不支持 | 治理标签或用于过滤的标签键值对 |

### `Sandbox.get_info`

用 info.state 读实例的生命周期状态。终止后的详情返回 404。检查实例内服务还可用已绑定的 sb.is_running() 检查 envd。

**输入**

```python
info = client.Sandbox.get_info(sandbox_id, team_id=team_id)
print({"sandbox_id": info.sandbox_id, "template_id": info.template_id, "state": info.state,
       "envd_version": info.envd_version, "started_at": info.started_at, "end_at": info.end_at,
       "metadata": {"example": info.metadata["example"]}})
```

**运行输出**

```text
{'sandbox_id': '<sandbox-id>', 'template_id': 'python-hello-gen2', 'state': 'running', 'envd_version': '0.6.1', 'started_at': '2026-12-04T03:53:55.076613Z', 'end_at': '2026-12-04T04:05:55.076588Z', 'metadata': {'example': 'preview-method-io'}}
```

`info` 是 `CurrentSandboxInfo`。示例从实例的 `metadata` 读取创建时写入的 `example`。

服务调用 `GET /sandboxes/{sandboxID}`。返回类型为 `CurrentSandboxInfo`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |

### `Sandbox.kill`

删除有权限管理的实例。现行服务成功返回 HTTP 204，result.api_metadata.status_code 保留该状态码。可独立查询详情核实是否已删除。

**输入**

```python
result = client.Sandbox.kill(sandbox_id, team_id=team_id)
print({"status_code": result.api_metadata.status_code, "extra_fields": result.extra_fields})
```

**运行输出**

```text
{'status_code': 204, 'extra_fields': {}}
```

返回 `EmptyOperationResult`。示例输出读取该对象的两个字段。随后对同一 ID 调用 `get_info()` 得到 HTTP 404。

服务调用 `DELETE /sandboxes/{sandboxID}`。返回类型为 `EmptyOperationResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |

### `Sandbox.update`

更新实例寿命，亦可另一次仅更新整个 network。两种更新各对应一次写入。指定多个组或提交 idle_timeout、volume_mounts 会在本地拒绝。网络生效应通过业务流量验证。

**输入**

```python
result = sb.update(timeout=600)
print({"status_code": result.api_metadata.status_code, "extra_fields": result.extra_fields})
```

**运行输出**

```text
{'status_code': 204, 'extra_fields': {}}
```

这次更新寿命返回 `EmptyOperationResult`，HTTP 204 的响应体为空。单独更新出网规则时，关闭后真实 HTTPS 请求超时，恢复后又返回 200。HTTP 请求头注入有成功样例，HTTPS 另有证书校验失败记录。

服务调用 `POST /sandboxes/{sandboxID}/timeout 或 PUT /sandboxes/{sandboxID}/network`。返回类型为 `EmptyOperationResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `timeout` | `int` | 可省略 | JSON `timeout` | 实例寿命或续期时长，秒 |
| `idle_timeout` | `int \| None` | 可省略 | preview 不支持 | 空闲超时，秒 |
| `network` | `SandboxNetworkUpdateOptions` | 可省略 | 网络更新请求的 JSON 根 | 单独提交整组 allow_internet_access、allow_out、deny_out 或兼容 rules 的期望配置 |
| `volume_mounts` | `SandboxVolumeMountsOptions` | 可省略 | preview 不支持 | 要挂载的卷及实例内路径 |

### `Sandbox.pause`

请求完整暂停。memory 可省略或传 True，指定 False 会使本地拒绝。暂停能力取决于模板和运行时。成功时返回空结果对象。

**输入**

```python
result = sb.pause()
print({"status_code": result.api_metadata.status_code, "extra_fields": result.extra_fields})
```

**运行输出**

```text
{'status_code': 204, 'extra_fields': {}}
```

该二代实例的详情随后返回 `paused`。`base` 模板的默认暂停请求在杭州返回过 HTTP 400。

服务调用 `POST /sandboxes/{sandboxID}/pause`。返回类型为 `EmptyOperationResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `memory` | `bool` | 可省略 | JSON `memory` | 省略或 True。preview 拒绝 False |

### `Sandbox.connect`

连接并可能恢复或续期实例，返回带真实连接响应的句柄。调用已有句柄的 sb.connect() 后，从该句柄重新取得 commands、files、pty。以前已保存的子对象继续使用原连接。支持 memory 省略或 True。运行中的重连和暂停后恢复是两个独立场景。按 ID 连接可使用 `sb = client.Sandbox.connect(sandbox_id, team_id=team_id, timeout=180)`。

**输入**

```python
connected = sb.connect(timeout=600)
print({"sandbox_id": connected.sandbox_id, "envd_version": connected.result.envd_version,
       "same_object": connected is sb})
```

**运行输出**

```text
{'sandbox_id': '<sandbox-id>', 'envd_version': '0.6.1', 'same_object': True}
```

同一实例恢复后，`get_info().state` 为 `running`，并读回了暂停前写入的文件内容 `preview-data`。按 ID 重连时也可从 `connected.result.template_id` 读取本次连接响应的模板标识。

服务调用 `POST /sandboxes/{sandboxID}/connect`。返回类型为 `Sandbox / AsyncSandbox`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `timeout` | `int` | 可省略 | JSON `timeout` | 续期秒数，preview 省略时发 300 |
| `memory` | `bool` | 可省略 | JSON `memory` | 省略或 True。preview 拒绝 False |

### `Sandbox.allocate_l4_endpoint`

preview 不支持分配四层端点。调用时在本地抛出 `PreviewUnsupportedError`。

**输入**

```python
client.Sandbox.allocate_l4_endpoint(sandbox_id, team_id=team_id, internal_port=8080)
```

**运行异常**

```text
PreviewUnsupportedError: allocateSandboxL4Endpoint is unavailable in preview: the current public contract has no equivalent POP L4 allocation operation.
```

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 不发送请求 | 实例 ID |
| `team_id` | `str` | 必填 | 不发送请求 | Team ID |
| `internal_port` | `int` | 必填 | 不发送请求 | 实例内监听端口 |
| `protocol` | `str` | 可省略 | 不发送请求 | 端口传输协议 |

## Template

### `Template.create`

preview 不支持通过此方法创建云模板。调用时在本地抛出 `PreviewUnsupportedError`。可用 `client.Template().from_image("python:3.12-slim")` 在本地编写模板配方。

**输入**

```python
client.Template.create("reports", team_id=team_id, build_config={"image": "python:3.12-slim"})
```

**运行异常**

```text
PreviewUnsupportedError: createTemplateV2 is unavailable in preview: the current create API cannot return the required complete template and plan.
```

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `name` | `str` | 必填 | 不发送请求 | 资源名称 |
| `team_id` | `str` | 必填 | 不发送请求 | Team ID |
| `runtime_config` | `TemplateRuntimeConfig \| LayerTemplateRuntimeConfig` | 可省略 | 不发送请求 | 模板的运行配置 |
| `build_config` | `TemplateBuildConfig \| LayerTemplateBuildConfig \| TemplateRecipe \| FinalTemplateRecipe` | 必填 | 不发送请求 | 镜像或层模板的构建配置 |
| `resource_tags` | `list[TemplateCreateBodyTagOptions]` | 可省略 | 不发送请求 | 治理标签或用于过滤的标签键值对 |
| `template_type` | `Literal['layer']` | 可省略 | 不发送请求 | 层模板可指定 layer |

### `Template.list`

`list()` 返回分页器。preview 在首次调用 `next_items()` 时抛出 `PreviewUnsupportedError`，没有向服务发送请求。

**输入**

```python
pages = client.Template.list(team_id=team_id)
pages.next_items()
```

**运行异常**

```text
PreviewUnsupportedError: listTemplatesV2 is unavailable in preview: the SDK cannot list templates and their plans with resource-level RAM authorization.
```

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 不发送请求 | Team ID |
| `max_results` | `int` | 可省略 | 不发送请求 | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | 不发送请求 | 从上一页取得的游标 |
| `resource_tags` | `list[TemplateListTagOptions]` | 可省略 | 不发送请求 | 治理标签或用于过滤的标签键值对 |

### `Template.get_info`

preview 不支持通过此方法读取云模板详情。调用时在本地抛出 `PreviewUnsupportedError`。

**输入**

```python
client.Template.get_info(template_id, team_id=team_id)
```

**运行异常**

```text
PreviewUnsupportedError: getTemplateV2 is unavailable in preview: the SDK cannot read a template and its plan with resource-level RAM authorization.
```

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 不发送请求 | 模板 ID |
| `team_id` | `str` | 必填 | 不发送请求 | Team ID |

### `Template.update`

preview 不支持通过此方法更新云模板。调用时在本地抛出 `PreviewUnsupportedError`。

**输入**

```python
client.Template.update(template_id, team_id=team_id, plan="std")
```

**运行异常**

```text
PreviewUnsupportedError: updateTemplateV2 is unavailable in preview: this method rejects template updates locally before sending a request.
```

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 不发送请求 | 模板 ID |
| `team_id` | `str` | 必填 | 不发送请求 | Team ID |
| `runtime_config` | `TemplateRuntimeUpdateConfig \| None` | 可省略 | 不发送请求 | 模板的运行配置 |
| `build_config` | `TemplateBuildUpdateConfig \| None` | 可省略 | 不发送请求 | 镜像或层模板的构建配置 |
| `plan` | `Literal['eco', 'std', 'pro', 'ent', None] \| None` | 可省略 | 不发送请求 | 套餐 eco、std、pro、ent |

### `Template.delete`

preview 不支持通过此方法删除云模板。调用时在本地抛出 `PreviewUnsupportedError`。

**输入**

```python
client.Template.delete(template_id, team_id=team_id)
```

**运行异常**

```text
PreviewUnsupportedError: deleteTemplateV2 is unavailable in preview: the current delete contract does not establish the required scoped RAM and reference checks.
```

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 不发送请求 | 模板 ID |
| `team_id` | `str` | 必填 | 不发送请求 | Team ID |

## Team

### `Team.create`

创建 Team，服务返回时从 result.team.team_id 取得 ID。后续查询、更新和删除均使用该 ID。`new_team_name` 是本次使用的唯一团队名称。

**输入**

```python
from pprint import pprint

new_team_name = "sdk-io-cbc4c4b525ce"
result = client.Team.create(team_name=new_team_name, description="SDK return example")
t = result.team
pprint(
    {
        "code": result.code,
        "message": result.message,
        "team": {
            "team_id": t.team_id,
            "team_name": t.team_name,
            "description": t.description,
            "status": t.status,
            "plan": t.plan,
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'team': {'team_id': '<team-id>',
          'team_name': 'sdk-io-cbc4c4b525ce',
          'description': 'SDK return example',
          'status': 'active',
          'plan': 'pro'}}
```

请为新建 Team 选择一个未使用的名称。后续调用的 `team_id` 可用 `result.team.team_id` 取得。

服务调用 `POST /pop/2026-08-20/teams`。返回类型为 `TeamCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `description` | `str` | 可省略 | JSON `description` | 资源描述 |
| `plan` | `str` | 可省略 | JSON `plan` | 套餐 eco、std、pro、ent |
| `resource_group_id` | `str` | 可省略 | JSON `resourceGroupID` | 阿里云资源组 ID |
| `team_name` | `str` | 可省略 | JSON `teamName` | Team 名称 |

### `Team.list`

列出可见 Team，每项可读取 team_id、team_name、plan。支持页码分页。

**输入**

```python
from pprint import pprint

pages = client.Team.list(team_name=new_team_name, page_size=10)
rows = pages.next_items()
pprint(
    [
        {
            "team_id": t.team_id,
            "team_name": t.team_name,
            "description": t.description,
            "status": t.status,
            "plan": t.plan,
        }
        for t in rows
    ],
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
[{'team_id': '<team-id>',
  'team_name': 'sdk-io-cbc4c4b525ce',
  'description': 'SDK return example',
  'status': 'active',
  'plan': 'pro'}]
```

`new_team_name` 是 Team.create 中的名称。列表里的每个元素是 `TeamInfo`。

分页器类型为 `CloudPaginator`。取页后，`pages.last_result` 的类型为 `TeamPage`。

服务调用 `GET /pop/2026-08-20/teams`。返回类型为 `CloudPaginator[TeamInfo, TeamPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_name` | `str` | 可省略 | query `teamName` | Team 名称 |
| `resource_group_id` | `str` | 可省略 | query `resourceGroupID` | 阿里云资源组 ID |
| `page_number` | `int` | 可省略 | query `pageNumber` | 从 1 开始的页码 |
| `page_size` | `int` | 可省略 | query `pageSize` | 每页条数 |
| `plan` | `str` | 可省略 | query `plan` | 套餐 eco、std、pro、ent |

### `Team.get_info`

返回 Team 详情。用 result.team.team_name、result.team.status 读取名称与状态。

**输入**

```python
from pprint import pprint

result = client.Team.get_info(team_id)
t = result.team
pprint(
    {
        "code": result.code,
        "message": result.message,
        "team": {
            "team_id": t.team_id,
            "team_name": t.team_name,
            "description": t.description,
            "status": t.status,
            "plan": t.plan,
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'team': {'team_id': '<team-id>',
          'team_name': 'sdk-io-cbc4c4b525ce',
          'description': 'SDK return example',
          'status': 'active',
          'plan': 'pro'}}
```

服务调用 `GET /pop/2026-08-20/teams/{teamID}`。返回类型为 `TeamGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

### `Team.update`

更新传入的 Team 字段。更名使用 team_name。应尊重该 Team 的 allow_update_team_name。可重新读取详情核实更新。

**输入**

```python
from pprint import pprint

result = client.Team.update(team_id, description="Updated SDK return example")
t = result.team
pprint(
    {
        "code": result.code,
        "message": result.message,
        "team": {
            "team_id": t.team_id,
            "team_name": t.team_name,
            "description": t.description,
            "status": t.status,
            "plan": t.plan,
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'team': {'team_id': '<team-id>',
          'team_name': 'sdk-io-cbc4c4b525ce',
          'description': 'Updated SDK return example',
          'status': 'active',
          'plan': 'pro'}}
```

服务调用 `PUT /pop/2026-08-20/teams/{teamID}`。返回类型为 `TeamUpdateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `description` | `str` | 可省略 | JSON `description` | 资源描述 |
| `plan` | `str` | 可省略 | JSON `plan` | 套餐 eco、std、pro、ent |
| `resource_group_id` | `str` | 可省略 | JSON `resourceGroupID` | 阿里云资源组 ID |
| `team_name` | `str` | 可省略 | JSON `teamName` | Team 名称 |

### `Team.delete`

删除指定 Team。仍有模板时，杭州现行服务会返回 HTTP 409 `Conflict.TeamHasTemplates`。例如，新 Team 首次使用 `base` 创建实例后，删除实例仍可能保留该 Team 自己的 `base` 模板。清理临时 Team 时，可用原生 POP `ListTemplates`、`GetTemplate` 确认所属 Team 和真实模板 ID，再删除允许清理的模板。Team 删除完成后，可按 ID 再次查询。

**输入**

```python
from pprint import pprint

result = client.Team.delete(team_id)
pprint(
    {"code": result.code, "message": result.message, "request_id": result.request_id},
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200', 'message': 'success', 'request_id': '<request-id>'}
```

服务调用 `DELETE /pop/2026-08-20/teams/{teamID}`。返回类型为 `TeamDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

## ApiKey

以下四个写操作可依次用于同一把新建的测试 Key。使用获准管理凭据的 Team，将 `team_id` 设为其真实 ID。`owned_key_id` 取自创建响应。下方保留了实跑的 Key 名称，复跑时请选一个未使用的名称。示例打印 SDK 返回类型和选定字段，凭据明文只在内存中用于鉴权。[可运行的完整示例](../examples/team_key_lifecycle.py)

### `ApiKey.create`

在指定 Team 创建长期凭据。可选的 `expire_time` 使用 UTC RFC 3339 时间，IP 白名单和黑名单互斥。

**输入**

```python
key_name = "sdk-key-729ee0eca33444-key"
result = client.ApiKey.create(team_id=team_id, api_key_name=key_name)
key = result.api_key
owned_key_id = key.api_key_id
first_value = key.api_key_value
print(type(result).__name__, {
    "http": result.api_metadata.status_code, "api_key_name": key.api_key_name,
    "status": key.status,
    "has_value": isinstance(first_value, str) and bool(first_value) and "*" not in first_value,
})
```

**运行输出**

```text
ApiKeyCreateResult {'http': 200, 'api_key_name': 'sdk-key-729ee0eca33444-key', 'status': 'active', 'has_value': True}
```

`result.api_key` 是 `ApiKeyInfo`。本例的明文可以用于同一 Team 的 `Sandbox.list`。要让其他进程使用这把 Key，请将明文保存到你的凭据存储。

服务调用 `POST /pop/2026-08-20/api-keys`。返回类型为 `ApiKeyCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_name` | `str` | 可省略 | JSON `apiKeyName` | Key 的显示名称 |
| `expire_time` | `str` | 可省略 | JSON `expireTime` | 凭据到期的 UTC 时间 |
| `team_id` | `str` | 可省略 | JSON `teamID` | Key 所属 Team，省略时采用账号默认 Team |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions]` | 可省略 | JSON `ipWhitelist` | 允许使用此 Key 的来源地址 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions]` | 可省略 | JSON `ipBlacklist` | 禁止使用此 Key 的来源地址 |
| `vpc_bindings` | `list[str] \| None` | 可省略 | JSON `vpcBindings` | 此 Key 允许的来源 VPC ID |

### `ApiKey.list`

查询可见的 Key 摘要，可用 `team_id` 筛选归属。本例读取状态为 `active` 的 Key。

**输入**

```python
pages = client.ApiKey.list(team_id=team_id, status="active", page_size=1)
keys = pages.next_items()
print([{"api_key_id": k.api_key_id, "team_id": k.team_id, "status": k.status,
        "created_time": k.created_time, "expire_time": k.expire_time} for k in keys])
```

**运行输出**

```text
[{'api_key_id': '<key-id>', 'team_id': '<team-id>', 'status': 'active', 'created_time': '2026-09-03T02:42:44Z', 'expire_time': UNSET}]
```

`keys` 是 `list[ApiKeyInfo]`。上例抓取一页，打印其中一条记录的五个字段，这次响应省略了 `expire_time`，因此模型给出 `UNSET`。

服务调用 `GET /pop/2026-08-20/api-keys`。返回类型为 `CloudPaginator[ApiKeyInfo, ApiKeyPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_name` | `str` | 可省略 | query `apiKeyName` | Key 的显示名称 |
| `status` | `str` | 可省略 | query `status` | active 或 inactive |
| `page_number` | `int` | 可省略 | query `pageNumber` | 页码 1–10000，服务默认 1 |
| `page_size` | `int` | 可省略 | query `pageSize` | 分页大小 1–100，服务默认 10 |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |
| `resource_group_id` | `str` | 可省略 | query `resourceGroupID` | 阿里云资源组 ID |
| `user_id` | `str` | 可省略 | query `userID` | 创建者用户 ID |

### `ApiKey.get_info`

返回指定 Key 的状态、Team、期限和来源限制。

**输入**

```python
result = client.ApiKey.get_info(api_key_id)
k = result.api_key
print({"code": result.code, "api_key": {"api_key_id": k.api_key_id, "team_id": k.team_id,
       "status": k.status, "created_time": k.created_time, "expire_time": k.expire_time}})
```

**运行输出**

```text
{'code': '200', 'api_key': {'api_key_id': '<key-id>', 'team_id': '<team-id>', 'status': 'active', 'created_time': '2026-09-03T02:42:44Z', 'expire_time': UNSET}}
```

返回 `ApiKeyGetResult`，其 `api_key` 是 `ApiKeyInfo`。本例只打印标识、状态和时间字段。

服务调用 `GET /pop/2026-08-20/api-keys/{apiKeyID}`。返回类型为 `ApiKeyGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | path `apiKeyID` | API Key 的资源 ID |

### `ApiKey.update`

可更新名称、状态、有效期和来源限制。IP 黑白名单按组更新。提交其中一个非 null 数组（含空数组）时，另一侧缺省或 null 会清空该侧。两个数组都省略或为 null 时保留。

`vpc_bindings` 的 `None` 或缺省保留现状，空数组清空。`empty_body=True` 发送空 JSON 对象，按合同清除全部来源限制。服务描述中的 `permissionPolicy` 和 `expectedPolicyVersion` 尚无对应的 preview 参数。

**输入**

```python
result = client.ApiKey.update(owned_key_id, api_key_name=key_name + "-updated")
print(type(result).__name__, {
    "http": result.api_metadata.status_code, "code": result.code, "message": result.message,
})
```

**运行输出**

```text
ApiKeyUpdateResult {'http': 200, 'code': '200', 'message': 'success'}
```

本次响应还返回 `result.api_key`（`ApiKeyInfo`）。用 `client.ApiKey.get_info(owned_key_id).api_key.api_key_name` 独立回读，也得到了更新后的名称 `sdk-key-729ee0eca33444-key-updated`。

服务调用 `PUT /pop/2026-08-20/api-keys/{apiKeyID}`。返回类型为 `ApiKeyUpdateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | path `apiKeyID` | API Key 的资源 ID |
| `api_key_name` | `str` | 可省略 | JSON `apiKeyName` | Key 的显示名称 |
| `status` | `str` | 可省略 | JSON `status` | active 启用，inactive 停用 |
| `expire_time` | `str` | 可省略 | JSON `expireTime` | 凭据到期的 UTC 时间 |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions] \| None` | 可省略 | JSON `ipWhitelist` | 允许使用此 Key 的来源地址 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions] \| None` | 可省略 | JSON `ipBlacklist` | 禁止使用此 Key 的来源地址 |
| `vpc_bindings` | `list[str] \| None` | 可省略 | JSON `vpcBindings` | 此 Key 允许的来源 VPC ID |
| `empty_body` | `bool` | `False` | 仅客户端（不作为 wire 字段） | 显式发送 {}，不能与任何请求体业务字段同传 |

### `ApiKey.reset`

轮换这把 Key 的明文。调用方可从响应中的 `api_key` 取得新值，资源 ID 和来源限制沿用原 Key。

**输入**

```python
result = client.ApiKey.reset(owned_key_id)
rotated = result.api_key.api_key_value
print(type(result).__name__, {
    "http": result.api_metadata.status_code,
    "same_key_id": result.api_key.api_key_id == owned_key_id,
    "has_value": isinstance(rotated, str) and bool(rotated) and "*" not in rotated,
})
```

**运行输出**

```text
ApiKeyResetResult {'http': 200, 'same_key_id': True, 'has_value': True}
```

本次新旧明文不同。用新值访问同一 Team 的 `Sandbox.list` 返回 HTTP 200，旧值返回 HTTP 401。轮换后请更新调用方使用的凭据。

服务调用 `PUT /pop/2026-08-20/api-keys/{apiKeyID}/reset`。返回类型为 `ApiKeyResetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | path `apiKeyID` | API Key 的资源 ID |

### `ApiKey.delete`

杭州现行服务只允许删除 `inactive` 的 Key。在 `active` 状态调用会得到 `CloudApiError`，HTTP 400，错误码 `InvalidApiKeyStatus`。先停用并等详情回读为 `inactive`。本例中，同一把 Key 在停用后、删除前调用 `Sandbox.list` 已返回 HTTP 401。

**输入**

```python
import time

client.ApiKey.update(owned_key_id, status="inactive")
deadline = time.monotonic() + 30
while client.ApiKey.get_info(owned_key_id).api_key.status != "inactive":
    if time.monotonic() >= deadline:
        raise TimeoutError("Key has not reached inactive")
    time.sleep(1)

result = client.ApiKey.delete(owned_key_id)
print(type(result).__name__, {
    "http": result.api_metadata.status_code, "code": result.code, "message": result.message,
})
```

**运行输出**

```text
ApiKeyDeleteResult {'http': 200, 'code': '200', 'message': 'success'}
```

删除后，`client.ApiKey.get_info(owned_key_id)` 返回 HTTP 404，错误码 `ApiKeyNotFound`。在该 Team 中重新分页查询也找不到这把 Key。

服务调用 `DELETE /pop/2026-08-20/api-keys/{apiKeyID}`。返回类型为 `ApiKeyDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | path `apiKeyID` | API Key 的资源 ID |

## Quota

### `Quota.get_info`

查询指定 Team，分别通过 result.quota 和 result.usage 读取上限和实际用量。缺省字段以 UNSET 表示，显式 0 保留。

**输入**

```python
from pprint import pprint

result = client.Quota.get_info(tag_value=team_id)
q, u = result.quota, result.usage
pprint(
    {
        "code": result.code,
        "message": result.message,
        "quota": {
            "tag_value": q.tag_value,
            "cpu_cores": q.cpu_cores,
            "memory_gb": q.memory_gb,
            "instance_count": q.instance_count,
        },
        "usage": {
            "cpu_cores": u.cpu_cores,
            "memory_gb": u.memory_gb,
            "instance_count": u.instance_count,
            "create_snapshot_concurrency": u.create_snapshot_concurrency,
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'quota': {'tag_value': '<team-id>',
           'cpu_cores': 0,
           'memory_gb': 0,
           'instance_count': 0},
 'usage': {'cpu_cores': 0,
           'memory_gb': 0,
           'instance_count': 0,
           'create_snapshot_concurrency': 0}}
```

`quota` 是配置，`usage` 是使用量。各字段可单独读取；服务省略的字段在 Python 对象中保留为 `UNSET`。

服务调用 `GET /pop/2026-08-20/quotas/tag`。返回类型为 `QuotaGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `tag_value` | `str` | 可省略 | query `tagValue` | 配额所属 Team 的 ID |

### `Quota.list`

按游标读取当前账号可见的配额配置。单项的 tag_value 标识配置所属 Team。

**输入**

```python
from pprint import pprint

pages = client.Quota.list(max_results=100)
rows = []
while pages.has_next:
    rows.extend(q for q in pages.next_items() if q.tag_value == team_id)
pprint(
    [
        {
            "tag_value": q.tag_value,
            "cpu_cores": q.cpu_cores,
            "memory_gb": q.memory_gb,
            "instance_count": q.instance_count,
        }
        for q in rows
    ],
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
[{'tag_value': '<team-id>',
  'cpu_cores': 0,
  'memory_gb': 0,
  'instance_count': 0}]
```

列表包含账号内的配额。示例遍历各页，只打印 `tag_value` 等于指定 Team ID 的记录。

分页器类型为 `CloudPaginator`。取页后，`pages.last_result` 的类型为 `QuotaPage`。

服务调用 `GET /pop/2026-08-20/quotas`。返回类型为 `CloudPaginator[QuotaInfo, QuotaPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |

### `Quota.update`

为选定 Team 设置配额并可独立读回。对 scaling_cpu_cores_per_minute 和四个并发配额，省略或 None 保留，正数设置，0 禁止相应新增操作，-1 恢复共享账号剩余额度。

**输入**

```python
from pprint import pprint

result = client.Quota.update(tag_value=team_id, cpu_cores=0, memory_gb=0, instance_count=0)
q = result.quota
pprint(
    {
        "code": result.code,
        "message": result.message,
        "quota": {
            "tag_value": q.tag_value,
            "cpu_cores": q.cpu_cores,
            "memory_gb": q.memory_gb,
            "instance_count": q.instance_count,
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'quota': {'tag_value': '<team-id>',
           'cpu_cores': 0,
           'memory_gb': 0,
           'instance_count': 0}}
```

`team_id` 指本次创建的空测试 Team。这里把它的三项配额设为 0。

服务调用 `PUT /pop/2026-08-20/quotas/tag`。返回类型为 `QuotaUpdateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `tag_value` | `str` | 可省略 | JSON `tagValue` | 配额所属 Team 的 ID |
| `cpu_cores` | `int` | 可省略 | JSON `cpuCores` | vCPU 上限，单位为核 |
| `memory_gb` | `int` | 可省略 | JSON `memoryGB` | 内存上限，GB |
| `instance_count` | `int` | 可省略 | JSON `instanceCount` | 可存活的实例数量上限 |
| `scaling_cpu_cores_per_minute` | `int \| None` | 可省略 | JSON `scalingCpuCoresPerMinute` | 每分钟可新增的 vCPU 核数 |
| `create_snapshot_concurrency` | `int \| None` | 可省略 | JSON `createSnapshotConcurrency` | 创建快照的并发配额 |
| `pause_concurrency` | `int \| None` | 可省略 | JSON `pauseConcurrency` | 暂停实例的并发配额 |
| `create_sandbox_with_snapshot_concurrency` | `int \| None` | 可省略 | JSON `createSandboxWithSnapshotConcurrency` | 基于快照创建实例的并发配额 |
| `resume_concurrency` | `int \| None` | 可省略 | JSON `resumeConcurrency` | 恢复实例的并发配额 |

### `Quota.delete`

移除该 Team 的专属配额配置。资源标识使用 tag_value，取该 Team 的 ID。

**输入**

```python
from pprint import pprint

result = client.Quota.delete(tag_value=team_id)
pprint(
    {"code": result.code, "message": result.message, "request_id": result.request_id},
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200', 'message': 'success', 'request_id': '<request-id>'}
```

该调用删除指定 Team 的配额配置。

服务调用 `DELETE /pop/2026-08-20/quotas/tag`。返回类型为 `QuotaDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `tag_value` | `str` | 可省略 | query `tagValue` | 配额所属 Team 的 ID |

## Volume

### `Volume.create`

用该 Team 内唯一的名称和相应后端配置创建卷。返回时用 result.volume.volume_id 取得 ID、用 status 查看状态。指定的 OSS Bucket、挂载角色及网络应属于允许使用的资源。

**输入**

```python
from pprint import pprint

volume_name = "sdk-io-8fdeadb728bf"
oss_config = {
    "bucket_name": bucket_name,
    "endpoint": "oss-cn-hangzhou.aliyuncs.com",
    "bucket_path": "/input/",
    "read_only": True,
}
result = client.Volume.create(volume_name, team_id=team_id, oss_volume_config=oss_config)
v = result.volume
pprint(
    {
        "code": result.code,
        "message": result.message,
        "volume": {
            "volume_id": v.volume_id,
            "volume_name": v.volume_name,
            "storage_class": v.storage_class,
            "status": v.status,
            "oss_volume_config": {
                "bucket_name": v.oss_volume_config.bucket_name,
                "bucket_path": v.oss_volume_config.bucket_path,
                "read_only": v.oss_volume_config.read_only,
            },
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'volume': {'volume_id': '<volume-id>',
            'volume_name': 'sdk-io-8fdeadb728bf',
            'storage_class': 'OSS',
            'status': 'AVAILABLE',
            'oss_volume_config': {'bucket_name': '<bucket-name>',
                                  'bucket_path': '/input/',
                                  'read_only': True}}}
```

将 `bucket_name` 设为本账号已存在、允许使用的杭州 OSS Bucket。示例创建只读卷，`volume_id = result.volume.volume_id` 可用于后续调用。

杭州 OSS 后端要求传入同地域的 `endpoint`，省略时曾返回 HTTP 400。

服务调用 `POST /pop/2026-08-20/volumes`。返回类型为 `VolumeCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `volume_name` | `str` | 可省略 | JSON `volumeName` | Team 内的卷名称 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省略 | JSON `agenticBucketVolumeConfig` | Agentic Bucket 后端配置 |
| `agentic_fs_volume_config` | `VolumeCreateAgenticFSConfig` | 可省略 | JSON `agenticFSVolumeConfig` | AgenticFS 文件系统设置 |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省略 | JSON `juiceFSVolumeConfig` | JuiceFS 后端配置 |
| `mount_config` | `VolumeCreateMountConfig` | 可省略 | JSON `mountConfig` | 挂载使用的角色及 VPC 配置 |
| `oss_volume_config` | `OSSVolumeConfig` | 可省略 | JSON `ossVolumeConfig` | OSS 桶、路径和读写配置 |
| `team_id` | `str` | 可省略 | JSON `teamID` | 创建卷的 Team |

### `Volume.list`

读取匹配的卷，核对记录的 team_id、volume_id、volume_name 和状态。storage_class 可按 OSS、AGENTIC_BUCKET、AGENTIC_FS 或 JUICE_FS 筛选。

**输入**

```python
from pprint import pprint

pages = client.Volume.list(team_id=team_id, volume_name=volume_name, max_results=20)
rows = pages.next_items()
pprint(
    [
        {
            "volume_id": v.volume_id,
            "volume_name": v.volume_name,
            "storage_class": v.storage_class,
            "status": v.status,
            "oss_volume_config": {
                "bucket_name": v.oss_volume_config.bucket_name,
                "bucket_path": v.oss_volume_config.bucket_path,
                "read_only": v.oss_volume_config.read_only,
            },
        }
        for v in rows
    ],
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
[{'volume_id': '<volume-id>',
  'volume_name': 'sdk-io-8fdeadb728bf',
  'storage_class': 'OSS',
  'status': 'AVAILABLE',
  'oss_volume_config': {'bucket_name': '<bucket-name>',
                        'bucket_path': '/input/',
                        'read_only': True}}]
```

该页按创建时的 Team 和卷名称筛选。`next_items()` 返回 `list[VolumeInfo]`。

分页器类型为 `CloudPaginator`。取页后，`pages.last_result` 的类型为 `VolumePage`。

刚创建的卷可能需要稍后再查才能出现在列表中。

服务调用 `GET /pop/2026-08-20/volumes`。返回类型为 `CloudPaginator[VolumeInfo, VolumePage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `volume_name` | `str` | 可省略 | query `volumeName` | Team 内的卷名称 |
| `status` | `str` | 可省略 | query `status` | CREATING、AVAILABLE、ERROR、DELETING |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |
| `resource_group_id` | `str` | 可省略 | query `resourceGroupID` | 阿里云资源组 ID |
| `user_id` | `str` | 可省略 | query `userID` | 创建者用户 ID |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |
| `storage_class` | `str` | 可省略 | query `storageClass` | 按卷的后端存储类型筛选 |

### `Volume.get_info`

通过 result.volume 查询卷详情和挂载配置。可确认 AVAILABLE、CREATING、DELETING 或 ERROR 等服务状态。

**输入**

```python
from pprint import pprint

result = client.Volume.get_info(volume_id, team_id=team_id)
v = result.volume
pprint(
    {
        "code": result.code,
        "message": result.message,
        "volume": {
            "volume_id": v.volume_id,
            "volume_name": v.volume_name,
            "storage_class": v.storage_class,
            "status": v.status,
            "oss_volume_config": {
                "bucket_name": v.oss_volume_config.bucket_name,
                "bucket_path": v.oss_volume_config.bucket_path,
                "read_only": v.oss_volume_config.read_only,
            },
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'volume': {'volume_id': '<volume-id>',
            'volume_name': 'sdk-io-8fdeadb728bf',
            'storage_class': 'OSS',
            'status': 'AVAILABLE',
            'oss_volume_config': {'bucket_name': '<bucket-name>',
                                  'bucket_path': '/input/',
                                  'read_only': True}}}
```

服务调用 `GET /pop/2026-08-20/volumes/{volumeID}`。返回类型为 `VolumeGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | path `volumeID` | 卷 ID |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |

### `Volume.update`

修改已知卷的后端或挂载配置，按实际后端提供完整所需字段。可重新查询卷详情确认配置。此方法面向存储配置，文件内容通过已挂载实例访问。`oss_config` 是该卷原有的 OSS 配置。

**输入**

```python
from pprint import pprint

updated_oss = dict(oss_config, bucket_path="/output/")
result = client.Volume.update(volume_id, team_id=team_id, oss_volume_config=updated_oss)
v = result.volume
pprint(
    {
        "code": result.code,
        "message": result.message,
        "volume": {
            "volume_id": v.volume_id,
            "volume_name": v.volume_name,
            "storage_class": v.storage_class,
            "status": v.status,
            "oss_volume_config": {
                "bucket_name": v.oss_volume_config.bucket_name,
                "bucket_path": v.oss_volume_config.bucket_path,
                "read_only": v.oss_volume_config.read_only,
            },
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'volume': {'volume_id': '<volume-id>',
            'volume_name': 'sdk-io-8fdeadb728bf',
            'storage_class': 'OSS',
            'status': 'AVAILABLE',
            'oss_volume_config': {'bucket_name': '<bucket-name>',
                                  'bucket_path': '/output/',
                                  'read_only': True}}}
```

`oss_config` 使用创建卷时的 Bucket、endpoint 和只读配置。

服务调用 `PUT /pop/2026-08-20/volumes/{volumeID}`。返回类型为 `VolumeUpdateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | path `volumeID` | 卷 ID |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省略 | JSON `agenticBucketVolumeConfig` | Agentic Bucket 后端配置 |
| `agentic_fs_volume_config` | `VolumeUpdateAgenticFSConfig` | 可省略 | JSON `agenticFSVolumeConfig` | AgenticFS 文件系统设置 |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省略 | JSON `juiceFSVolumeConfig` | JuiceFS 后端配置 |
| `mount_config` | `VolumeUpdateMountConfig` | 可省略 | JSON `mountConfig` | 挂载使用的角色及 VPC 配置 |
| `oss_volume_config` | `OSSVolumeConfig` | 可省略 | JSON `ossVolumeConfig` | OSS 桶、路径和读写配置 |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |

### `Volume.delete`

提交删除指定卷的请求，随后按该 ID 核实资源状态。后端存储的生命周期取决于所选存储服务。

**输入**

```python
from pprint import pprint

result = client.Volume.delete(volume_id, team_id=team_id)
pprint(
    {"code": result.code, "message": result.message, "request_id": result.request_id},
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200', 'message': 'success', 'request_id': '<request-id>'}
```

服务调用 `DELETE /pop/2026-08-20/volumes/{volumeID}`。返回类型为 `VolumeDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | path `volumeID` | 卷 ID |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |

## Snapshot

### `Snapshot.create`

请求从支持快照的运行中 micro-sandbox 创建快照。可以省略名称。读取 result.snapshot.snapshot_id，再查询状态确认快照就绪。

**输入**

```python
from pprint import pprint

snapshot_name = "sdk-io-f530d727bda1"
result = client.Snapshot.create(sandbox_id, team_id=team_id, name=snapshot_name, request_timeout=120)
s = result.snapshot
pprint(
    {
        "code": result.code,
        "message": result.message,
        "snapshot": {
            "snapshot_id": s.snapshot_id,
            "source_sandbox_id": s.source_sandbox_id,
            "team_id": s.team_id,
            "name": s.name,
            "status": s.status,
            "cpu_count": s.cpu_count,
            "memory_mb": s.memory_mb,
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'snapshot': {'snapshot_id': '<snapshot-id>',
              'source_sandbox_id': '<sandbox-id>',
              'team_id': '<team-id>',
              'name': 'sdk-io-f530d727bda1',
              'status': 'Available',
              'cpu_count': 2,
              'memory_mb': 2048}}
```

本例使用支持快照的二代 Linux 实例。创建后可用 `snapshot_id = result.snapshot.snapshot_id` 查询状态。

服务调用 `POST /pop/2026-08-20/snapshots`。返回类型为 `SnapshotCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | JSON `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | JSON `teamID` | Team ID |
| `name` | `str` | 可省略 | JSON `name` | 资源名称 |
| `resource_tags` | `list[SnapshotCreateTagOptions]` | 可省略 | JSON `resourceTags` | 治理标签或用于过滤的标签键值对 |

### `Snapshot.list`

分页查询该 Team 来自指定实例的快照。name 是查询后过滤，resource_group_id 需同时提供 team_id。

**输入**

```python
from pprint import pprint

pages = client.Snapshot.list(team_id=team_id, sandbox_id=sandbox_id, name=snapshot_name)
rows = pages.next_items()
pprint(
    [
        {
            "snapshot_id": s.snapshot_id,
            "source_sandbox_id": s.source_sandbox_id,
            "team_id": s.team_id,
            "name": s.name,
            "status": s.status,
            "cpu_count": s.cpu_count,
            "memory_mb": s.memory_mb,
        }
        for s in rows
    ],
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
[{'snapshot_id': '<snapshot-id>',
  'source_sandbox_id': '<sandbox-id>',
  'team_id': '<team-id>',
  'name': 'sdk-io-f530d727bda1',
  'status': 'Available',
  'cpu_count': 2,
  'memory_mb': 2048}]
```

本例同时传入创建快照时的 Team、源实例及名称。`next_items()` 返回 `list[SnapshotInfo]`。

分页器类型为 `CloudPaginator`。取页后，`pages.last_result` 的类型为 `SnapshotPage`。

服务调用 `GET /pop/2026-08-20/snapshots`。返回类型为 `CloudPaginator[SnapshotInfo, SnapshotPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |
| `sandbox_id` | `str` | 可省略 | query `sandboxID` | 实例 ID |
| `name` | `str` | 可省略 | query `name` | 资源名称 |
| `resource_group_id` | `str` | 可省略 | query `resourceGroupID` | 阿里云资源组 ID |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页条数，服务默认 20，最大 100 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |
| `resource_tags` | `list[SnapshotListTagOptions]` | 可省略 | query `resourceTags` | 治理标签或用于过滤的标签键值对 |

### `Snapshot.get_info`

读取 result.snapshot 的 snapshot_id、name、status 等服务实际字段。必须提供快照所属 Team。

**输入**

```python
from pprint import pprint

result = client.Snapshot.get_info(snapshot_id, team_id=team_id)
s = result.snapshot
pprint(
    {
        "code": result.code,
        "message": result.message,
        "snapshot": {
            "snapshot_id": s.snapshot_id,
            "source_sandbox_id": s.source_sandbox_id,
            "team_id": s.team_id,
            "name": s.name,
            "status": s.status,
            "cpu_count": s.cpu_count,
            "memory_mb": s.memory_mb,
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'snapshot': {'snapshot_id': '<snapshot-id>',
              'source_sandbox_id': '<sandbox-id>',
              'team_id': '<team-id>',
              'name': 'sdk-io-f530d727bda1',
              'status': 'Available',
              'cpu_count': 2,
              'memory_mb': 2048}}
```

服务调用 `GET /pop/2026-08-20/snapshots/{snapshotID}`。返回类型为 `SnapshotGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | path `snapshotID` | 快照 ID |
| `team_id` | `str` | 必填 | query `teamID` | 快照所属 Team，接口要求提供 |

### `Snapshot.delete`

删除指定 Team 的快照。仍有恢复实例占用时服务可返回 409。操作目标是快照。可查询快照详情确认删除。

**输入**

```python
from pprint import pprint

result = client.Snapshot.delete(snapshot_id, team_id=team_id)
pprint(
    {"code": result.code, "message": result.message, "request_id": result.request_id},
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200', 'message': 'success', 'request_id': '<request-id>'}
```

服务调用 `DELETE /pop/2026-08-20/snapshots/{snapshotID}`。返回类型为 `SnapshotDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | path `snapshotID` | 快照 ID |
| `team_id` | `str` | 必填 | query `teamID` | 快照所属 Team，接口要求提供 |

## TemplateCache

### `TemplateCache.create`

请求为指定 Team 的模板创建缓存。读取 result.template_cache 或轮询详情。缓存准备是异步过程。

**输入**

```python
from pprint import pprint

result = client.TemplateCache.create(team_id=team_id, template_id=template_id)
t = result.template_cache
pprint(
    {
        "code": result.code,
        "message": result.message,
        "template_cache": {
            "template_id": t.template_id,
            "team_id": t.team_id,
            "status": t.status,
            "progress": t.progress,
            "ready_time": t.ready_time,
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'template_cache': {'template_id': '<template-id>',
                    'team_id': '<team-id>',
                    'status': 'creating',
                    'progress': 0,
                    'ready_time': ''}}
```

示例使用允许创建缓存的一代模板。缓存准备进度可从详情读取。

杭州的一代模板实测可用。二代模板曾返回 `400 InvalidParameter`。

服务调用 `POST /pop/2026-08-20/template-caches`。返回类型为 `TemplateCacheCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 可省略 | JSON `teamID` | Team ID |
| `template_id` | `str` | 可省略 | JSON `templateID` | 模板 ID |

### `TemplateCache.list`

读取该 Team 的缓存记录，可按模板或状态筛选。杭州现行接口省略 team_id 会返回 InvalidParameter。

**输入**

```python
from pprint import pprint

pages = client.TemplateCache.list(team_id=team_id, template_id=template_id)
rows = []
while pages.has_next:
    rows.extend(
        item
        for item in pages.next_items()
        if item.team_id == team_id and item.template_id == template_id
    )
pprint(
    [
        {
            "template_id": t.template_id,
            "team_id": t.team_id,
            "status": t.status,
            "progress": t.progress,
            "ready_time": t.ready_time,
        }
        for t in rows
    ],
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
[{'template_id': '<template-id>',
  'team_id': '<team-id>',
  'status': 'ready',
  'progress': 100,
  'ready_time': '2026-12-04T03:55:23.883308Z'}]
```

示例按 Team 和模板取页，保留与两者均匹配的 `TemplateCacheInfo`。

分页器类型为 `CloudPaginator`。取页后，`pages.last_result` 的类型为 `TemplateCachePage`。

服务调用 `GET /pop/2026-08-20/template-caches`。返回类型为 `CloudPaginator[TemplateCacheInfo, TemplateCachePage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 可省略 | query `teamID` | 杭州现行服务要求提供 |
| `template_id` | `str` | 可省略 | query `templateID` | 模板 ID |
| `status` | `str` | 可省略 | query `status` | 筛选 InProgress、Success、Failed、Deleting、Evicted |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页条数，服务默认 20，最大 100 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |

### `TemplateCache.get_info`

查看 result.template_cache.status、progress 和可用的 status_reason。区分模板不存在与模板存在但无缓存。

**输入**

```python
from pprint import pprint

result = client.TemplateCache.get_info(template_id, team_id=team_id)
t = result.template_cache
pprint(
    {
        "code": result.code,
        "message": result.message,
        "template_cache": {
            "template_id": t.template_id,
            "team_id": t.team_id,
            "status": t.status,
            "progress": t.progress,
            "ready_time": t.ready_time,
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'template_cache': {'template_id': '<template-id>',
                    'team_id': '<team-id>',
                    'status': 'ready',
                    'progress': 100,
                    'ready_time': '2026-12-04T03:55:23.883308Z'}}
```

服务调用 `GET /pop/2026-08-20/template-caches/{templateID}`。返回类型为 `TemplateCacheGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 可省略 | query `teamID` | 模板所属 Team，按当前地域的要求提供 |

### `TemplateCache.delete`

删除该 Team 指定模板的缓存。模板与缓存是分别管理的资源。

**输入**

```python
from pprint import pprint

result = client.TemplateCache.delete(template_id, team_id=team_id)
pprint(
    {"code": result.code, "message": result.message, "request_id": result.request_id},
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200', 'message': 'success', 'request_id': '<request-id>'}
```

服务调用 `DELETE /pop/2026-08-20/template-caches/{templateID}`。返回类型为 `TemplateCacheDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |

## WarmPool

### `WarmPool.create`

为该 Team 的模板创建预热池配置。基础目标为 0 时可用作无常驻容量的示例。需要预热实例时配置目标容量并查询实际就绪数。

**输入**

```python
from pprint import pprint

result = client.WarmPool.create(
    template_id, team_id=team_id, capacity_policy={"min_ready_sandboxes": 0}
)
p = result.warm_pool
pprint(
    {
        "code": result.code,
        "message": result.message,
        "warm_pool": {
            "team_id": p.team_id,
            "template_id": p.template_id,
            "deleting": p.deleting,
            "capacity_policy": {"min_ready_sandboxes": p.capacity_policy.min_ready_sandboxes},
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'warm_pool': {'team_id': '<team-id>',
               'template_id': '<template-id>',
               'deleting': False,
               'capacity_policy': {'min_ready_sandboxes': 0}}}
```

示例使用已开通预热池的 Team 和二代模板。初始最小就绪数为 0。

需要 Team 和模板已开通预热池。未开通的配置曾返回 `403 WarmPoolNotEnabled`。

服务调用 `POST /pop/2026-08-20/teams/{teamID}/warmPools`。返回类型为 `WarmPoolCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | JSON `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | JSON `capacityPolicy` | 基础就绪容量及可选定时规则 |

### `WarmPool.list`

列出该 Team 的预热池配置。每项含服务返回的 template_id、capacity_policy 等字段。

**输入**

```python
from pprint import pprint

pages = client.WarmPool.list(team_id=team_id)
rows = []
while pages.has_next:
    rows.extend(
        item
        for item in pages.next_items()
        if item.team_id == team_id and item.template_id == template_id
    )
pprint(
    [
        {
            "team_id": p.team_id,
            "template_id": p.template_id,
            "deleting": p.deleting,
            "capacity_policy": {"min_ready_sandboxes": p.capacity_policy.min_ready_sandboxes},
        }
        for p in rows
    ],
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
[{'team_id': '<team-id>',
  'template_id': '<template-id>',
  'deleting': False,
  'capacity_policy': {'min_ready_sandboxes': 0}}]
```

该方法接受 Team 过滤。示例逐页读取，再按模板 ID 选出本例的 `WarmPoolConfigInfo`。

分页器类型为 `CloudPaginator`。取页后，`pages.last_result` 的类型为 `WarmPoolPage`。

服务调用 `GET /pop/2026-08-20/teams/{teamID}/warmPools`。返回类型为 `CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |

### `WarmPool.get_info`

通过 result.warm_pool 读取指定模板的预热池、容量配置和服务返回的就绪实例数。

**输入**

```python
from pprint import pprint

result = client.WarmPool.get_info(template_id, team_id=team_id)
p = result.warm_pool
pprint(
    {
        "code": result.code,
        "message": result.message,
        "warm_pool": {
            "team_id": p.team_id,
            "template_id": p.template_id,
            "deleting": p.deleting,
            "capacity_policy": {"min_ready_sandboxes": p.capacity_policy.min_ready_sandboxes},
            "target_capacity": p.target_capacity,
            "ready": p.ready,
        },
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'warm_pool': {'team_id': '<team-id>',
               'template_id': '<template-id>',
               'deleting': False,
               'capacity_policy': {'min_ready_sandboxes': 1},
               'target_capacity': 1,
               'ready': 1}}
```

本例在容量策略更新为 1、实例已就绪时读取详情。

服务调用 `GET /pop/2026-08-20/teams/{teamID}/warmPools/{templateID}`。返回类型为 `WarmPoolGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

### `WarmPool.update`

更新目标容量与可选定时规则。查询详情核实策略，实际就绪数量可能稍后变化。

**输入**

```python
from pprint import pprint
from agent_sandbox_sdk import UNSET

result = client.WarmPool.update(
    template_id, team_id=team_id, capacity_policy={"min_ready_sandboxes": 1}
)
p = result.warm_pool
pprint(
    {
        "code": result.code,
        "message": result.message,
        "warm_pool": (
            UNSET
            if p is UNSET
            else {
                "team_id": p.team_id,
                "template_id": p.template_id,
                "deleting": p.deleting,
                "capacity_policy": {"min_ready_sandboxes": p.capacity_policy.min_ready_sandboxes},
            }
        ),
    },
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200',
 'message': 'success',
 'warm_pool': {'team_id': '<team-id>',
               'template_id': '<template-id>',
               'deleting': False,
               'capacity_policy': {'min_ready_sandboxes': 1}}}
```

本次 `WarmPoolUpdateResult.warm_pool` 是 `WarmPoolConfigInfo`。随后可用 `get_info()` 查询实际就绪数。

服务调用 `PUT /pop/2026-08-20/teams/{teamID}/warmPools/{templateID}`。返回类型为 `WarmPoolUpdateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | JSON `capacityPolicy` | 基础就绪容量及可选定时规则 |

### `WarmPool.delete`

服务合同的 HTTP 202 表示已受理异步删除。可用详情或列表确认删除完成。

**输入**

```python
from pprint import pprint

result = client.WarmPool.delete(template_id, team_id=team_id)
pprint(
    {"code": result.code, "message": result.message, "request_id": result.request_id},
    sort_dicts=False,
    width=80,
)
```

**运行输出**

```text
{'code': '200', 'message': 'success', 'request_id': '<request-id>'}
```

本次删除的 HTTP 状态为 202，响应体业务码为字符串 `'200'`。详情返回 404、列表中不再出现该模板时，可以确认预热池已删除。

服务调用 `DELETE /pop/2026-08-20/teams/{teamID}/warmPools/{templateID}`。返回类型为 `WarmPoolDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

## Sandbox 数据方法

下列示例中的 `sb` 是已连接的 `Sandbox` 或 `AsyncSandbox`。异步实例在调用远端方法时使用 `await`。`get_host`、`download_url`、`upload_url` 在两种实例上都直接返回字符串。使用签名 URL 时，请求还需满足目标实例的访问策略。

本节示例由杭州同地域客户端访问私有 `base` 实例的公网 envd `0.5.2`。从工作站访问时，列进程和建立 PTY 均出现过超时。文件示例共用实例内目录 `/tmp/preview-sdk-docs`。用 `files.make_dir` 创建该目录，用 `files.write` 写入 `doc.bin`，用 `files.write_files` 写入 `first.txt` 和 `second.txt`，即可运行后续查询、重命名、删除和读取流的示例。监听示例展示了首次写入 `event.txt` 时的同一组事件，单独复现可以使用空目录。终端使用 `from e2b import PtySize`。异步读取流示例中的 `async_sb` 是连接同一实例的 `AsyncSandbox`。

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

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。

**输入**

```python
print(repr(sb.files.make_dir("/tmp/preview-sdk-docs", request_timeout=8)))
print(repr(sb.files.make_dir("/tmp/preview-sdk-docs", request_timeout=8)))
```

**运行输出**

```text
True
True
```

首次创建与再次创建在这个 envd 0.5.2 上都返回 `True`。已有 envd 0.6.1 实例上，第二次调用返回 `False`。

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

from agent_sandbox_sdk import CurrentSandboxConnection, FileContent
from e2b import WriteInfo
```

进程、终端、目录监听和下载流的句柄来自相应的实例调用。同步命令在 `handle.wait(...)` 中设置输出回调，异步命令在创建或连接时设置回调，再调用 `await handle.wait()`。PTY 句柄沿用命令句柄类型，直接调用其 `send_stdin()`、`close_stdin()` 会在本地抛出 `SandboxException`。向终端输入字节请使用 `sb.pty.send_stdin(pid, data)`。

模板配方、`FileContent`、`WriteInfo.from_dict` 和 `CurrentSandboxConnection.from_response` 均在本地执行。配方方法返回可供下一步使用的 Python 对象。涉及本地文件的示例使用临时目录。配方的 `image`、`username`、`password`、`start_cmd` 为字符串。`run_cmd` 的 `command` 接受字符串或字符串列表，`ready_cmd` 接受字符串或 E2B 的 `ReadyCmd`，`workdir` 接受字符串或 `pathlib.Path`。本地文件的 `file_path` 接受字符串或 `Path`，`base64_data` 接受字符串或字节。`encoding` 省略时返回字节，传编码名时返回文本。分页器的 `api_headers` 是可选的字符串键值字典，异步取页用 `await pages.next_items()`。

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

参数 `(*, request_timeout=None, api_headers=None)`。返回 `list[TeamInfo]`（本例）。

**输入**

```python
pages = client.Team.list(page_size=1)
items = pages.next_items()
print([{"plan": t.plan, "status": t.status, "read_only": t.read_only} for t in items])
print({"page": pages.last_result.page_number, "has_next": pages.has_next})
```

**运行输出**

```text
[{'plan': 'pro', 'status': 'active', 'read_only': False}]
{'page': 1, 'has_next': True}
```

本例从杭州读取 Team 第一页，对该页的 TeamInfo 条目取三个公开字段。异步可用 `await pages.next_items()` 读取该页。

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

<a id="currentsandboxconnection-from_response"></a>

### `CurrentSandboxConnection.from_response`

参数 `(response)`。返回 `CurrentSandboxConnection`。

**输入**

```python
from agent_sandbox_sdk import CurrentSandboxConnection

# response 是现行控制 API 返回的 HTTP 响应
response_json = response.json()
connection = CurrentSandboxConnection.from_response(response_json)
print({"sandbox_id": connection.sandbox_id, "domain": connection.domain,
       "envd_version": connection.envd_version})
```

**运行输出**

```text
{'sandbox_id': '<sandbox-id>', 'domain': 'cn-hangzhou.e2b.fc.aliyuncs.com', 'envd_version': '0.6.1'}
```

`response_json` 是现行服务返回的同一实例的创建、详情或连接响应，需要包含 `sandboxID`、`domain`、`envdVersion` 和 `envdAccessToken`。用 `connection.template_id`、`connection.client_id` 和 `connection.alias` 可读取同一响应中的 `templateID`、`clientID` 和 `alias`。这三项缺失时为 `UNSET`，显式 JSON 空值为 `None`。

## 嵌套输入字段

对象使用 Python 字典传入，字段后的 `*` 表示必填。列表和字符串枚举按表中类型传入。服务的文字约束仍适用，例如预热策略须包含 `min_ready_sandboxes`。映射如 `env_vars` 和 `metadata` 的用户自定义键按原样发送。各方法的参数表列出可用字段。例如 `Sandbox.create` 和 `Sandbox.update` 都会在发送请求前拒绝 `volume_mounts`。

| 输入类型 | Python 字段与类型 |
| --- | --- |
| `AgenticBucketVolumeConfig` | `agentic_bucket: str`，`bucket_name: str`，`bucket_path: str`，`endpoint: str`，`read_only: bool` |
| `ApiKeyIpRuleOptions` | `ip_address: str`，`description: str` |
| `HeaderValueReplacementOptions` | `placeholder*: str`，`value*: str` |
| `HttpHeaderRuleOptions` | `transform*: HttpHeaderTransformConfig` |
| `HttpHeaderTransformConfig` | `headers: dict[str, str]`。创建和更新实例时，传入 `tls_skip_verify: bool` 或 `header_value_replacements: list[HeaderValueReplacementOptions]` 会在发送请求前被拒绝。 |
| `JuiceFSVolumeConfig` | `args: list[str]`，`base_url: str`，`remote_dir: str`，`token: str`，`volume_name: str` |
| `LayerTemplateBuildConfig` | `image*: str`，`acr_instance_id: str`，`registry_config: LayerTemplateRegistryConfig` |
| `LayerTemplateMountOptions` | `mount_dir*: str`，`layer_templates*: list[LayerTemplateRefOptions]` |
| `LayerTemplateRefOptions` | `layer_template_id*: str` |
| `LayerTemplateRegistryAuthConfig` | `user_name: str`，`password: str` |
| `LayerTemplateRegistryConfig` | `auth_config: LayerTemplateRegistryAuthConfig`，`network_config: LayerTemplateRegistryNetworkConfig` |
| `LayerTemplateRegistryNetworkConfig` | `vpc_id*: str`，`v_switch_id*: str`，`security_group_id*: str` |
| `LayerTemplateRuntimeConfig` | `ingress_vpc_bindings: list[str] \| None` |
| `ManagedIdentityConfig` | `name*: str`，`session_policy: dict[str, Any]`，`role_domains: list[str]`，`fail_strategy: Literal['block', 'allow']`，`oauth: OAuthConfig` |
| `NetworkRulesOptions` | `dict[str, list[HttpHeaderRuleOptions]]` |
| `OAuthConfig` | `m2m: list[OAuthProviderOptions]`，`user_federation: list[OAuthProviderOptions]`，`user_assertion_ref: str`，`user_id: str`，`authorization_state: str`，`callback_url: str` |
| `OAuthProviderOptions` | `provider*: str`，`scopes: list[str]`，`credential_ref: str`，`custom_parameters: dict[str, Any]` |
| `OSSVolumeConfig` | `bucket_name: str`，`bucket_path: str`，`endpoint: str`，`read_only: bool` |
| `ResourceTagOptions` | `key*: str`，`value*: str` |
| `SandboxEgressVpcConfig` | `vpc_id: str`，`security_group_id: str`，`v_switch_ids: list[str]` |
| `SandboxIdentityConfig` | `managed_identity: ManagedIdentityConfig` |
| `SandboxIngressVpcConfig` | `vpc_id: str`，`security_group_id: str`，`v_switch_ids: list[str]` |
| `SandboxNetworkCreateConfig` | `allow_internet_access: bool`，`allow_public_traffic: bool`，`allow_out: list[str]`，`deny_out: list[str]`，`mask_request_host: str`，`rules: NetworkRulesOptions` |
| `SandboxNetworkUpdateOptions` | `allow_out: list[str]`，`deny_out: list[str]`，`allow_internet_access: bool`，`rules: NetworkRulesOptions` |
| `SandboxStateOptions` | `Sandbox.list` 接受的字符串值为 `running`、`paused`、`snapshotting`、`snapshot_failed`、`terminated`。 |
| `SandboxVolumeMountOptions` | `name*: str` 为当前 Team 下的卷名，`path*: str` 为实例内的绝对挂载目录。 |
| `SandboxVolumeMountsOptions` | `list[SandboxVolumeMountOptions]`。 |
| `SnapshotCreateTagOptions` | `key: str`，`value: str` |
| `SnapshotListTagOptions` | `key: str`，`value: str` |
| `TemplateBuildConfig` | `image*: str`，`acr_instance_id: str`，`registry_config: TemplateRegistryConfig`，`os_type: str`，`start_command: str`，`ready_command: str`，`steps: list[TemplateBuildStepOptions]`，`install_storage_clients: bool` |
| `TemplateBuildStepOptions` | `type*: Literal['USER', 'WORKDIR', 'ENV', 'RUN']`，`args*: list[str]`，`force: bool` |
| `TemplateBuildUpdateConfig` | `image: str \| None`，`acr_instance_id: str \| None`，`registry_config: TemplateRegistryUpdateConfig \| None`，`os_type: str \| None`，`start_command: str \| None`，`ready_command: str \| None`，`steps: list[TemplateBuildStepOptions] \| None`，`install_storage_clients: bool \| None` |
| `TemplateCreateBodyTagOptions` | `key: str`，`value: str` |
| `TemplateListTagOptions` | `key: str`，`value: str` |
| `TemplateLogConfig` | `project: str`，`logstore: str` |
| `TemplateLogUpdateConfig` | `project: str \| None`，`logstore: str \| None` |
| `TemplateRegistryAuthConfig` | `user_name: str`，`password: str` |
| `TemplateRegistryAuthUpdateConfig` | `user_name: str \| None`，`password: str \| None` |
| `TemplateRegistryCertConfig` | `insecure: bool` |
| `TemplateRegistryCertUpdateConfig` | `insecure: bool \| None` |
| `TemplateRegistryConfig` | `auth_config: TemplateRegistryAuthConfig`，`network_config: TemplateRegistryNetworkConfig`，`cert_config: TemplateRegistryCertConfig` |
| `TemplateRegistryNetworkConfig` | `vpc_id: str`，`v_switch_id: str`，`security_group_id: str` |
| `TemplateRegistryNetworkUpdateConfig` | `vpc_id: str \| None`，`v_switch_id: str \| None`，`security_group_id: str \| None` |
| `TemplateRegistryUpdateConfig` | `auth_config: TemplateRegistryAuthUpdateConfig \| None`，`network_config: TemplateRegistryNetworkUpdateConfig \| None`，`cert_config: TemplateRegistryCertUpdateConfig \| None` |
| `TemplateRuntimeConfig` | `cpu: float`，`memory_size: int`，`disk_size: int`，`allow_internet_access: bool`，`egress_vpc_config: TemplateRuntimeEgressVpcConfig`，`ingress_vpc_bindings: list[str] \| None`，`log_config: TemplateLogConfig` |
| `TemplateRuntimeEgressVpcConfig` | `vpc_id: str`，`security_group_id: str`，`v_switch_ids: list[str]`，`role: str` |
| `TemplateRuntimeEgressVpcUpdateConfig` | `vpc_id: str \| None`，`security_group_id: str \| None`，`v_switch_ids: list[str] \| None`，`role: str \| None` |
| `TemplateRuntimeUpdateConfig` | `cpu: float \| None`，`memory_size: int \| None`，`disk_size: int \| None`，`allow_internet_access: bool \| None`，`egress_vpc_config: TemplateRuntimeEgressVpcUpdateConfig \| None`，`ingress_vpc_bindings: list[str] \| None`，`log_config: TemplateLogUpdateConfig \| None` |
| `VolumeCreateAgenticFSConfig` | `group_id: int`，`server_addr: str`，`user_id: int` |
| `VolumeCreateMountConfig` | `role: str`，`vpc_config: VolumeCreateMountVpcConfig` |
| `VolumeCreateMountVpcConfig` | `security_group_id: str`，`v_switch_ids: list[str]`，`vpc_id: str` |
| `VolumeUpdateAgenticFSConfig` | `group_id: int`，`server_addr: str`，`user_id: int` |
| `VolumeUpdateMountConfig` | `role: str`，`vpc_config: VolumeUpdateMountVpcConfig` |
| `VolumeUpdateMountVpcConfig` | `security_group_id: str`，`v_switch_ids: list[str]`，`vpc_id: str` |
| `WarmPoolCapacityPolicyOptions` | `min_ready_sandboxes*: int`，`scheduled_policies: list[WarmPoolScheduledPolicyOptions]` |
| `WarmPoolScheduledPolicyOptions` | `name*: str`，`schedule_expression*: str`，`start_time: str`，`end_time: str`，`time_zone: str`，`target*: int` |

## Sandbox 详情与分页结果

`CurrentSandboxInfo` 和 `CurrentSandboxPage` 可从 `agent_sandbox_sdk` 导入，适用于 preview 的同步和异步查询。

| 类型 | 读取方式与字段 |
| --- | --- |
| `CurrentSandboxInfo` | `client.Sandbox.get_info(sandbox_id, team_id=team_id)` 返回一条详情，`pages.next_items()` 返回这类条目的列表。`sandbox_id`、`state` 均为 `str`。可按服务返回的内容读取 `template_id`、`client_id`、`alias`、`started_at`、`end_at`、`envd_version`、`metadata`，以及整数 `cpu_count`、`memory_mb`、`disk_size_mb`。若有挂载，`volume_mounts` 的每项可读 `name` 和 `path`。 |
| 详情中的连接和策略字段 | 按服务实际返回读取 `domain`、`envd_access_token`、`allow_internet_access`、`network` 和 `lifecycle`。例如 `info.network.allow_public_traffic`、`info.lifecycle.on_timeout`。可选字段缺失时为 `UNSET`。网络规则的域名和 HTTP Header 保留原始拼写。 |
| `CurrentSandboxPage` | 取页后用 `pages.last_result` 读取整页。`sandboxes` 为 `list[CurrentSandboxInfo]`。`next_token` 保存服务响应头 `x-next-token` 的字符串值，缺少该头时为 `UNSET`。后续取页由分页器处理。 |

E2B 2.51.0 将 `memoryMB` 和 `diskSizeMB` 的单位定义为 MiB。SDK 原样返回这两个整数。两个结果类型均提供 `api_metadata`，可读取 HTTP `status_code`、`headers` 和可选的 `request_id`。服务扩展字段及以前通过 `extra_fields` 读取的值继续使用原始拼写，例如 `info.extra_fields["cpuCount"]`。

在杭州使用 `template_id="base"` 创建实例后，读取创建回执和同一实例的详情。

```python
print(sb.result.template_id)
info = client.Sandbox.get_info(sandbox_id=sb.sandbox_id, team_id=team_id)
print({"template_id": info.template_id, "cpu_count": info.cpu_count,
       "memory_mb": info.memory_mb, "disk_size_mb": info.disk_size_mb})
```

本次运行输出

```text
base
{'template_id': 'base', 'cpu_count': 2, 'memory_mb': 2048, 'disk_size_mb': 10240}
```
