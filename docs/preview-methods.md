# 0.0.1-preview 方法手册与返回示例

本页适用于 `agent-sandbox-python-sdk==0.0.1rc0` 和 `e2b==2.51.0`。示例按 Python 交互环境展示调用、返回对象和读取字段后的值。字段值来自实际调用或既有云测中逐字段核对过的返回值。云端示例取自杭州极速版。本地转换示例使用实际文件、配方或响应对象。输出中的 `<sandbox-id>` 等尖括号内容是脱敏值，列表推导式和字典推导式只展示代码选出的字段。

| 找到需要的方法 | 适用范围 |
| --- | --- |
| [Sandbox](#sandbox)、[Template](#template) | 实例生命周期、模板控制入口及 preview 限制 |
| [Team](#team)、[ApiKey](#apikey)、[Quota](#quota) | 组织、凭据和配额 |
| [Volume](#volume)、[Snapshot](#snapshot)、[TemplateCache](#templatecache)、[WarmPool](#warmpool) | 存储卷、快照、模板缓存、预热池 |
| [Sandbox 数据方法](#sandbox-数据方法)、[数据对象与本地辅助方法](#数据对象分页与本地辅助方法) | 命令、文件、PTY、返回的原生句柄及本地转换 |
| [嵌套输入字段](#嵌套输入字段) | 配置字典、枚举和业务字段的类型 |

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

在指定 Team 创建实例并返回 Sandbox。通过 `sb.sandbox_id` 取得实例 ID，`sb.result` 保存连接信息。完成任务后用 `sb.kill()` 释放。可以用 `metadata` 保存自定义信息。服务保留 `fc.sandbox.*` 和 `layerTemplateMounts`。`test_marker` 是本例自定义的标记。

**实际返回示例**

```pycon
>>> from secrets import token_hex
>>> test_marker = 'return-values-' + token_hex(9)
>>> sb = client.Sandbox.create(
...     template_id="base", team_id=team_id, timeout=180,
...     metadata={"example": "return-values", "sdkAcceptance": test_marker},
...     network={"allow_public_traffic": False},
... )
>>> type(sb).__name__, type(sb.result).__name__
('Sandbox', 'CurrentSandboxConnection')
>>> sb.sandbox_id, sb.result.envd_version
('<sandbox-id>', '0.5.2')
```

这是从 `base` 创建的同步实例。异步创建得到 `AsyncSandbox`，同样从 `sb.result.envd_version` 读取实例版本。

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
| `sandbox_id` | `str` | 可省略 | preview 不支持 | 目标合同可指定自定义实例 ID |
| `layer_template_mounts` | `list[LayerTemplateMountOptions]` | 可省略 | preview 不支持 | 额外挂载的层模板 |

### `Sandbox.list`

逐页读取 `CurrentSandboxInfo`。兼容服务用响应头返回下一页游标。读取终态记录需显式筛选 `terminated`。刚删除的实例在列表中可能暂时查不到，对该 ID 查询详情时服务返回 404。

**实际返回示例**

在杭州显式查询终态，取一页，最多一条。下例读取同一次响应。

```pycon
>>> pages = client.Sandbox.list(team_id=team_id, state=['terminated'], max_results=1)
>>> rows = pages.next_items()
>>> type(pages).__name__, type(rows).__name__, len(rows), type(rows[0]).__name__
('CloudPaginator', 'list', 1, 'CurrentSandboxInfo')
>>> type(pages.last_result).__name__, pages.last_result.sandboxes is rows
('CurrentSandboxPage', True)
>>> pages.last_metadata.status_code, pages.has_next, pages.next_token
(200, True, '<next-token>')
>>> item = rows[0]
>>> [{'sandbox_id': s.sandbox_id, 'state': s.state,
...   'template_id': s.template_id, 'envd_version': s.envd_version} for s in rows]
[{'sandbox_id': '<sandbox-id>', 'state': 'terminated', 'template_id': 'base', 'envd_version': '0.5.2'}]
>>> item.started_at, item.end_at
('2026-12-03T10:46:10.013576Z', '2026-12-03T10:49:10.013555Z')
>>> type(item.metadata).__name__, len(item.metadata)
('dict', 5)
>>> {k: item.extra_fields[k] for k in ('cpuCount', 'memoryMB', 'diskSizeMB')}
{'cpuCount': 2, 'memoryMB': 2048, 'diskSizeMB': 10240}
```

这页有后续游标，可以再次调用 `pages.next_items()`。异步入口返回 `AsyncCloudPaginator`，用 `await pages.next_items()` 取得同类型的列表与元素。实例元数据可能含用户自定义内容，这里只展示类型和条目数。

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

**实际返回示例**

```pycon
>>> info = client.Sandbox.get_info(sandbox_id, team_id=team_id)
>>> type(info).__name__, info.api_metadata.status_code
('CurrentSandboxInfo', 200)
>>> info.sandbox_id, info.state, info.template_id, info.envd_version
('<sandbox-id>', 'running', 'base', '0.5.2')
>>> info.started_at, info.end_at
('2026-12-03T16:28:21.031805Z', '2026-12-03T16:30:24Z')
>>> {k: info.metadata[k] for k in ('example', 'sdkAcceptance')}
{'example': 'return-values', 'sdkAcceptance': '<test-marker>'}
```

这里选取了测试创建实例时写入的两个元数据键。

服务调用 `GET /sandboxes/{sandboxID}`。返回类型为 `CurrentSandboxInfo`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |

### `Sandbox.kill`

删除有权限管理的实例。现行服务成功返回 HTTP 204，result.api_metadata.status_code 保留该状态码。可独立查询详情核实是否已删除。

**实际返回示例**

```pycon
>>> result = client.Sandbox.kill(sandbox_id, team_id=team_id)
>>> type(result).__name__, result.api_metadata.status_code
('EmptyOperationResult', 204)
```

该次删除的 HTTP 响应体为空。随后按相同 ID 查询详情，捕获到的 `CloudApiError.status_code` 为 `404`。

服务调用 `DELETE /sandboxes/{sandboxID}`。返回类型为 `EmptyOperationResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |

### `Sandbox.update`

更新实例寿命，亦可另一次仅更新整个 network。两种更新各对应一次写入。指定多个组或提交 idle_timeout、volume_mounts 会在本地拒绝。网络生效应通过业务流量验证。

**实际返回示例**

```pycon
>>> result = client.Sandbox.update(sandbox_id, team_id=team_id, timeout=120)
>>> type(result).__name__, result.api_metadata.status_code
('EmptyOperationResult', 204)
```

单独更新寿命和单独替换网络配置，两次调用都返回这种空结果对象。

在杭州的独立网络用例中，关闭出网前 HTTPS 返回 200，关闭期间超时，恢复出网后重新返回 200。按规则注入请求头时 HTTP 服务收到了预期值，HTTPS 用例出现证书校验失败。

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

**实际返回示例**

二代 Linux 实例的成功调用返回以下对象。

```pycon
>>> result = client.Sandbox.pause(sandbox_id, team_id=team_id)
>>> type(result).__name__, result.api_metadata.status_code
('EmptyOperationResult', 204)
```

随后同一实例的详情 `state` 为 `'paused'`。在 `base` 的失败案例中，捕获到 `CloudApiError`，`exc.status_code` 为 `400`。

服务调用 `POST /sandboxes/{sandboxID}/pause`。返回类型为 `EmptyOperationResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `memory` | `bool` | 可省略 | JSON `memory` | 省略或 True。preview 拒绝 False |

### `Sandbox.connect`

连接并可能恢复或续期实例，返回带真实连接响应的句柄。调用已有句柄的 sb.connect() 后，从该句柄重新取得 commands、files、pty。以前已保存的子对象继续使用原连接。支持 memory 省略或 True。运行中的重连和暂停后恢复是两个独立场景。按 ID 连接可使用 `sb = client.Sandbox.connect(sandbox_id, team_id=team_id, timeout=180)`。

**实际返回示例**

通过已绑定的 `base` 实例调用时，SDK 更新原有句柄。

```pycon
>>> connected = sb.connect(timeout=180)
>>> type(connected).__name__, connected is sb, connected.sandbox_id, connected.team_id
('Sandbox', True, '<sandbox-id>', '<team-id>')
```

另一次二代实例恢复后，详情的 `state` 为 `'running'`，先前写入的 47 字节可完整读回。

服务调用 `POST /sandboxes/{sandboxID}/connect`。返回类型为 `Sandbox / AsyncSandbox`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `timeout` | `int` | 可省略 | JSON `timeout` | 续期秒数，preview 省略时发 300 |
| `memory` | `bool` | 可省略 | JSON `memory` | 省略或 True。preview 拒绝 False |

### `Sandbox.allocate_l4_endpoint`

preview 在发出请求前抛出 `PreviewUnsupportedError`。目标服务可为实例申请四层端点。

```python
client.Sandbox.allocate_l4_endpoint(sandbox_id, team_id=team_id, internal_port=8080)
```

**实际异常**

```text
PreviewUnsupportedError: allocateSandboxL4Endpoint is unavailable in preview: the current public contract has no equivalent POP L4 allocation operation.
```

异常对象的 `operation_id` 为 `'allocateSandboxL4Endpoint'`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 目标合同字段，preview 无请求 | 实例 ID |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |
| `internal_port` | `int` | 必填 | 目标合同字段，preview 无请求 | 实例内监听端口 |
| `protocol` | `str` | 可省略 | 目标合同字段，preview 无请求 | 端口传输协议 |

## Template

### `Template.create`

preview 在发出请求前抛出 `PreviewUnsupportedError`。本地配方可生成镜像及构建步骤。远端创建需要目标 Template API。

```python
client.Template.create("reports", team_id=team_id, build_config={"image": image})
```

**实际异常**

```text
PreviewUnsupportedError: createTemplateV2 is unavailable in preview: the current create API cannot return the required complete template and plan.
```

异常对象的 `operation_id` 为 `'createTemplateV2'`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `name` | `str` | 必填 | 目标合同字段，preview 无请求 | 资源名称 |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |
| `runtime_config` | `TemplateRuntimeConfig \| LayerTemplateRuntimeConfig` | 可省略 | 目标合同字段，preview 无请求 | 模板的运行配置 |
| `build_config` | `TemplateBuildConfig \| LayerTemplateBuildConfig \| TemplateRecipe \| FinalTemplateRecipe` | 必填 | 目标合同字段，preview 无请求 | 镜像或层模板的构建配置 |
| `resource_tags` | `list[TemplateCreateBodyTagOptions]` | 可省略 | 目标合同字段，preview 无请求 | 治理标签或用于过滤的标签键值对 |
| `template_type` | `Literal['layer']` | 可省略 | 目标合同字段，preview 无请求 | 层模板可指定 layer |

### `Template.list`

preview 先返回分页器，首次取页时抛 PreviewUnsupportedError。目标服务接受 Team 范围的模板列表查询。

```python
pages = client.Template.list(team_id=team_id)
pages.next_items()
```

**实际异常**

第一次调用分页器的 `next_items()` 时触发此异常。

```text
PreviewUnsupportedError: listTemplatesV2 is unavailable in preview: the current list API lacks the target resource-level RAM scope and plan projection.
```

异常对象的 `operation_id` 为 `'listTemplatesV2'`。

preview 调用结果为 `PreviewUnsupportedError`。异常发生在分页器首次取页时。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |
| `max_results` | `int` | 可省略 | 目标合同字段，preview 无请求 | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | 目标合同字段，preview 无请求 | 从上一页取得的游标 |
| `resource_tags` | `list[TemplateListTagOptions]` | 可省略 | 目标合同字段，preview 无请求 | 治理标签或用于过滤的标签键值对 |

### `Template.get_info`

preview 在发出请求前抛出 `PreviewUnsupportedError`。目标服务可以返回所选 Team 的模板详情。

```python
client.Template.get_info(template_id, team_id=team_id)
```

**实际异常**

```text
PreviewUnsupportedError: getTemplateV2 is unavailable in preview: the current get API lacks the target resource-level RAM scope and required plan.
```

异常对象的 `operation_id` 为 `'getTemplateV2'`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 目标合同字段，preview 无请求 | 模板 ID |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |

### `Template.update`

preview 在发出请求前抛出 `PreviewUnsupportedError`。目标服务可更新指定模板的构建配置、运行配置或套餐。

```python
client.Template.update(template_id, team_id=team_id, plan="std")
```

**实际异常**

```text
PreviewUnsupportedError: updateTemplateV2 is unavailable in preview: the current PUT cannot reproduce the scoped PATCH, null clearing and changed-field response.
```

异常对象的 `operation_id` 为 `'updateTemplateV2'`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 目标合同字段，preview 无请求 | 模板 ID |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |
| `runtime_config` | `TemplateRuntimeUpdateConfig \| None` | 可省略 | 目标合同字段，preview 无请求 | 模板的运行配置 |
| `build_config` | `TemplateBuildUpdateConfig \| None` | 可省略 | 目标合同字段，preview 无请求 | 镜像或层模板的构建配置 |
| `plan` | `Literal['eco', 'std', 'pro', 'ent', None] \| None` | 可省略 | 目标合同字段，preview 无请求 | 套餐 eco、std、pro、ent |

### `Template.delete`

preview 在发出请求前抛出 `PreviewUnsupportedError`。目标方法删除 Team 下指定模板。

```python
client.Template.delete(template_id, team_id=team_id)
```

**实际异常**

```text
PreviewUnsupportedError: deleteTemplateV2 is unavailable in preview: the current delete contract does not establish the required scoped RAM and reference checks.
```

异常对象的 `operation_id` 为 `'deleteTemplateV2'`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 目标合同字段，preview 无请求 | 模板 ID |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |

## Team

### `Team.create`

创建 Team，服务返回时从 result.team.team_id 取得 ID。后续查询、更新和删除均使用该 ID。`new_team_name` 是本次使用的唯一团队名称。

**实际返回示例**

```pycon
>>> result = client.Team.create(team_name=new_team_name, description="SDK return example")
>>> type(result).__name__, result.api_metadata.status_code, result.code, result.message
('TeamCreateResult', 200, '200', 'success')
>>> t = result.team
>>> type(t).__name__, t.team_id, t.team_name, t.description
('TeamInfo', '<team-id>', '<generated-team-name>', 'SDK return example')
>>> t.plan, t.status, t.read_only
('pro', 'active', False)
```

服务调用 `POST /pop/2026-08-20/teams`。返回类型为 `TeamCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `description` | `str` | 可省略 | JSON `description` | 资源描述 |
| `plan` | `str` | 可省略 | JSON `plan` | 套餐 eco、std、pro、ent |
| `resource_group_id` | `str` | 可省略 | JSON `resourceGroupID` | 阿里云资源组 ID |
| `team_name` | `str` | 可省略 | JSON `teamName` | Team 名称 |

### `Team.list`

列出可见 Team，每项可读取 team_id、team_name、plan。支持页码分页。

**实际返回示例**

```pycon
>>> pages = client.Team.list(team_name=new_team_name, page_size=10)
>>> rows = pages.next_items()
>>> item = next(t for t in rows if t.team_id == team_id)
>>> type(pages).__name__, type(rows).__name__, type(item).__name__
('CloudPaginator', 'list', 'TeamInfo')
>>> item.team_id, item.team_name, item.description
('<team-id>', '<generated-team-name>', 'SDK return example')
>>> type(pages.last_result).__name__, pages.last_result.page_number, pages.last_result.page_size, pages.has_next
('TeamPage', 1, 10, False)
```

按本次新建的 Team 名称筛选后，读取与创建结果 ID 相同的记录。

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

**实际返回示例**

```pycon
>>> result = client.Team.get_info(team_id)
>>> type(result).__name__, result.api_metadata.status_code, result.code, result.message
('TeamGetResult', 200, '200', 'success')
>>> t = result.team
>>> type(t).__name__, t.team_name, t.description, t.created_time
('TeamInfo', '<generated-team-name>', 'SDK return example', '2026-12-03T16:34:11Z')
>>> t.status, t.read_only, t.allow_update_team_name
('active', False, True)
```

服务调用 `GET /pop/2026-08-20/teams/{teamID}`。返回类型为 `TeamGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

### `Team.update`

更新传入的 Team 字段。更名使用 team_name。应尊重该 Team 的 allow_update_team_name。可重新读取详情核实更新。

**实际返回示例**

```pycon
>>> result = client.Team.update(team_id, description="Updated SDK return example")
>>> type(result).__name__, result.api_metadata.status_code, result.code, result.message
('TeamUpdateResult', 200, '200', 'success')
>>> type(result.team).__name__, result.team.team_id, result.team.description
('TeamInfo', '<team-id>', 'Updated SDK return example')
```

独立调用 `Team.get_info` 也读回了更新后的说明。

服务调用 `PUT /pop/2026-08-20/teams/{teamID}`。返回类型为 `TeamUpdateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `description` | `str` | 可省略 | JSON `description` | 资源描述 |
| `plan` | `str` | 可省略 | JSON `plan` | 套餐 eco、std、pro、ent |
| `resource_group_id` | `str` | 可省略 | JSON `resourceGroupID` | 阿里云资源组 ID |
| `team_name` | `str` | 可省略 | JSON `teamName` | Team 名称 |

### `Team.delete`

删除指定 Team。仅操作允许清理的 Team，并处理该 Team 的资源依赖。可再次查询该 ID 核实结果。

**实际返回示例**

```pycon
>>> result = client.Team.delete(owned_team_id)
>>> type(result).__name__, result.api_metadata.status_code, result.code, result.message
('TeamDeleteResult', 200, '200', 'success')
>>> result.request_id
'<request-id>'
```

随后按同一 Team 查询，最终捕获到 `CloudApiError`，其 `(exc.status_code, exc.code)` 为 `(404, 'TeamNotFound')`。

服务调用 `DELETE /pop/2026-08-20/teams/{teamID}`。返回类型为 `TeamDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

## ApiKey

### `ApiKey.create`

创建新的长期 Team 凭据。妥善保存本次返回的 result.api_key.api_key_value，后续用 result.api_key.api_key_id 管理。到期时间使用 UTC RFC 3339，IP 黑白名单互斥。

```python
result = client.ApiKey.create(team_id=team_id, api_key_name="reports-reader")
```

**尚无云端成功返回样本**

签名声明返回 `ApiKeyCreateResult`。`result.api_key` 在服务返回凭据时是 `ApiKeyInfo`，可读取 `api_key_id` 和敏感的 `api_key_value`。这项长期 Key 写操作还没有经过获授权的真实调用。

当 Team 没有可用 Key 且未开启自动创建时，使用该 Team 的 Sandbox 控制方法会抛出 `PreviewTeamKeyError`。主动开启自动建 Key 的首次签发同样缺少云端成功样本。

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

**实际返回示例**

```pycon
>>> pages = client.ApiKey.list(status="active", page_size=100)
>>> rows = pages.next_items()
>>> type(rows).__name__, type(rows[0]).__name__
('list', 'ApiKeyInfo')
>>> rows[0].api_key_id, rows[0].team_id, rows[0].status
('<key-id>', '<team-id>', 'active')
```

列表中的掩码不能作为 Sandbox API Key 使用。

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

**实际返回示例**

```pycon
>>> result = client.ApiKey.get_info(api_key_id)
>>> type(result).__name__, type(result.api_key).__name__
('ApiKeyGetResult', 'ApiKeyInfo')
>>> result.api_key.api_key_id, result.api_key.team_id, result.api_key.status
('<key-id>', '<team-id>', 'active')
```

该 Team 的详情响应提供了可用于鉴权的值。部分部署可能只返回掩码。对不存在的 ID，杭州服务返回 `404 ApiKeyNotFound`。

服务调用 `GET /pop/2026-08-20/api-keys/{apiKeyID}`。返回类型为 `ApiKeyGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | path `apiKeyID` | API Key 的资源 ID |

### `ApiKey.update`

更名或变更状态、有效期和来源限制。IP 黑白名单按组更新。提交其中一个非 null 数组（含空数组）时，另一侧缺省或 null 会清空该侧。vpc_bindings 的 None 或缺省保留，空数组清空。empty_body=True 会专门发送空 JSON 对象，按合同清除全部来源限制。permissionPolicy 与 expectedPolicyVersion 仅有服务文字描述，此版本无这两个参数。

```python
result = client.ApiKey.update(owned_key_id, api_key_name="reports-reader-v2")
```

**尚无云端成功返回样本**

签名声明返回 `ApiKeyUpdateResult`。`result.api_key` 在服务返回该字段时是 `ApiKeyInfo`，可读取 `api_key_id`、`api_key_name` 和 `status`。这项长期 Key 写操作还没有经过获授权的真实调用。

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

轮换凭据值，保留 Key ID 和来源限制。将返回的新明文交给使用该 Key 的调用方，避免把结果序列化到日志。

```python
result = client.ApiKey.reset(owned_key_id)
```

**尚无云端成功返回样本**

签名声明返回 `ApiKeyResetResult`。`result.api_key` 在服务返回该字段时是 `ApiKeyInfo`，其中的 `api_key_value` 是敏感字段。这项长期 Key 写操作还没有经过获授权的真实调用。

服务调用 `PUT /pop/2026-08-20/api-keys/{apiKeyID}/reset`。返回类型为 `ApiKeyResetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | path `apiKeyID` | API Key 的资源 ID |

### `ApiKey.delete`

删除指定 Key。依赖这把凭据的后续控制请求将失去该凭据提供的授权。

```python
result = client.ApiKey.delete(owned_key_id)
```

**尚无云端成功返回样本**

签名声明返回 `ApiKeyDeleteResult`。可读取 `result.api_metadata.status_code`。`request_id`、`code`、`message` 按服务响应提供。这项长期 Key 写操作还没有经过获授权的真实调用。

服务调用 `DELETE /pop/2026-08-20/api-keys/{apiKeyID}`。返回类型为 `ApiKeyDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | path `apiKeyID` | API Key 的资源 ID |

## Quota

### `Quota.get_info`

查询指定 Team，分别通过 result.quota 和 result.usage 读取上限和实际用量。缺省字段以 UNSET 表示，显式 0 保留。

**实际返回示例**

```pycon
>>> result = client.Quota.get_info(tag_value=team_id)
>>> type(result).__name__, result.api_metadata.status_code, result.code, result.message
('QuotaGetResult', 200, '200', 'success')
>>> q, u = result.quota, result.usage
>>> type(q).__name__, type(u).__name__
('QuotaInfo', 'QuotaUsageInfo')
>>> q.tag_value, q.cpu_cores, q.memory_gb, q.instance_count
('<team-id>', 0, 0, 0)
>>> u.cpu_cores, u.memory_gb, u.instance_count
(0, 0, 0)
>>> from agent_sandbox_sdk import UNSET
>>> q.create_snapshot_concurrency is UNSET, u.create_snapshot_concurrency
(True, 0)
```

该 Team 设置了三个零配额。相同响应里，快照并发配额字段被省略，实际快照并发用量返回了数值 `0`。

服务调用 `GET /pop/2026-08-20/quotas/tag`。返回类型为 `QuotaGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `tag_value` | `str` | 可省略 | query `tagValue` | 配额所属 Team 的 ID |

### `Quota.list`

按游标读取当前账号可见的配额配置。单项的 tag_value 标识配置所属 Team。

**实际返回示例**

```pycon
>>> pages = client.Quota.list(max_results=100)
>>> while pages.has_next:
...     rows = pages.next_items()
...     q = next((item for item in rows if item.tag_value == team_id), None)
...     if q is not None:
...         break
...
>>> type(pages).__name__, type(pages.last_result).__name__, type(rows).__name__, type(q).__name__
('CloudPaginator', 'QuotaPage', 'list', 'QuotaInfo')
>>> q.tag_value, q.cpu_cores, q.memory_gb, q.instance_count
('<team-id>', 0, 0, 0)
```

这次从包含新建 Team 配额的那一页读取 `q`。

服务调用 `GET /pop/2026-08-20/quotas`。返回类型为 `CloudPaginator[QuotaInfo, QuotaPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |

### `Quota.update`

为选定 Team 设置配额并可独立读回。对 scaling_cpu_cores_per_minute 和四个并发配额，省略或 None 保留，正数设置，0 禁止相应新增操作，-1 恢复共享账号剩余额度。

**实际返回示例**

```pycon
>>> result = client.Quota.update(tag_value=owned_team_id, cpu_cores=0, memory_gb=0, instance_count=0)
>>> type(result).__name__, result.api_metadata.status_code, result.code, result.message
('QuotaUpdateResult', 200, '200', 'success')
>>> q = result.quota
>>> type(q).__name__, q.tag_value, q.cpu_cores, q.memory_gb, q.instance_count
('QuotaInfo', '<team-id>', 0, 0, 0)
```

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

**实际返回示例**

```pycon
>>> result = client.Quota.delete(tag_value=owned_team_id)
>>> type(result).__name__, result.api_metadata.status_code, result.code, result.message
('QuotaDeleteResult', 200, '200', 'success')
>>> result.request_id
'<request-id>'
```

随后按同一 Team 查询，最终捕获到 `CloudApiError`，其 `(exc.status_code, exc.code)` 为 `(404, 'ResourceQuotaNotFound')`。

服务调用 `DELETE /pop/2026-08-20/quotas/tag`。返回类型为 `QuotaDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `tag_value` | `str` | 可省略 | query `tagValue` | 配额所属 Team 的 ID |

## Volume

### `Volume.create`

用该 Team 内唯一的名称和相应后端配置创建卷。返回时用 result.volume.volume_id 取得 ID、用 status 查看状态。指定的 OSS Bucket、挂载角色及网络应属于允许使用的资源。示例中的 `bucket_name` 和 `oss_endpoint` 来自同地域的现有 OSS Bucket。

**实际返回示例**

```pycon
>>> oss_config = {"bucket_name": bucket_name, "endpoint": oss_endpoint,
...               "bucket_path": "/input/", "read_only": True}
>>> result = client.Volume.create(volume_name, team_id=team_id, oss_volume_config=oss_config)
>>> type(result).__name__, type(result.volume).__name__, result.api_metadata.status_code
('VolumeCreateResult', 'VolumeInfo', 201)
>>> v = result.volume
>>> v.volume_id, v.storage_class, type(v.oss_volume_config).__name__
('<volume-id>', 'OSS', 'OSSVolumeConfigInfo')
>>> v.oss_volume_config.bucket_path, v.oss_volume_config.read_only
('/input/', True)
```

本次 OSS 配置包含同地域的 `endpoint`。在该地域省略此字段的请求返回 400。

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

**实际返回示例**

```pycon
>>> pages = client.Volume.list(team_id=team_id, volume_name=volume_name, max_results=20)
>>> while pages.has_next:
...     rows = pages.next_items()
...     v = next((item for item in rows if item.volume_id == volume_id), None)
...     if v is not None:
...         break
...
>>> type(rows).__name__, type(v).__name__, v.storage_class, v.oss_volume_config.bucket_path, v.oss_volume_config.read_only
('list', 'VolumeInfo', 'OSS', '/input/', True)
```

新建的卷可能稍后才出现在筛选结果里。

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

**实际返回示例**

```pycon
>>> result = client.Volume.get_info(volume_id, team_id=team_id)
>>> type(result).__name__, type(result.volume).__name__, result.api_metadata.status_code
('VolumeGetResult', 'VolumeInfo', 200)
>>> v = result.volume
>>> v.volume_id, v.storage_class, type(v.oss_volume_config).__name__
('<volume-id>', 'OSS', 'OSSVolumeConfigInfo')
>>> v.oss_volume_config.bucket_path, v.oss_volume_config.read_only
('/input/', True)
```

服务调用 `GET /pop/2026-08-20/volumes/{volumeID}`。返回类型为 `VolumeGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | path `volumeID` | 卷 ID |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |

### `Volume.update`

修改已知卷的后端或挂载配置，按实际后端提供完整所需字段。可重新查询卷详情确认配置。此方法面向存储配置，文件内容通过已挂载实例访问。`oss_config` 是该卷原有的 OSS 配置。

**实际返回示例**

```pycon
>>> updated_oss = dict(oss_config, bucket_path="/output/")
>>> result = client.Volume.update(volume_id, team_id=team_id, oss_volume_config=updated_oss)
>>> type(result).__name__, type(result.volume).__name__, result.api_metadata.status_code
('VolumeUpdateResult', 'VolumeInfo', 200)
>>> v = result.volume
>>> v.volume_id, v.storage_class, type(v.oss_volume_config).__name__
('<volume-id>', 'OSS', 'OSSVolumeConfigInfo')
>>> v.oss_volume_config.bucket_path, v.oss_volume_config.read_only
('/output/', True)
```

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

**实际返回示例**

```pycon
>>> result = client.Volume.delete(owned_volume_id, team_id=team_id)
>>> type(result).__name__, result.api_metadata.status_code
('VolumeDeleteResult', 200)
```

随后查同一资源的详情，得到 `CloudApiError`，其字段为 `status_code=404`、`code='VolumeNotFound'`。

服务调用 `DELETE /pop/2026-08-20/volumes/{volumeID}`。返回类型为 `VolumeDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | path `volumeID` | 卷 ID |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |

## Snapshot

### `Snapshot.create`

请求从支持快照的运行中 micro-sandbox 创建快照。可以省略名称。读取 result.snapshot.snapshot_id，再查询状态确认快照就绪。

**实际返回示例**

```pycon
>>> result = client.Snapshot.create(sandbox_id, team_id=team_id, name=snapshot_name)
>>> type(result).__name__, type(result.snapshot).__name__, result.api_metadata.status_code
('SnapshotCreateResult', 'SnapshotInfo', 201)
>>> s = result.snapshot
>>> s.snapshot_id, s.source_sandbox_id, s.team_id, s.name == snapshot_name
('<snapshot-id>', '<sandbox-id>', '<team-id>', True)
```

这次创建完成后继续轮询，后续详情中的 `status` 达到 `'Available'`。

服务调用 `POST /pop/2026-08-20/snapshots`。返回类型为 `SnapshotCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | JSON `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | JSON `teamID` | Team ID |
| `name` | `str` | 可省略 | JSON `name` | 资源名称 |
| `resource_tags` | `list[SnapshotCreateTagOptions]` | 可省略 | JSON `resourceTags` | 治理标签或用于过滤的标签键值对 |

### `Snapshot.list`

分页查询该 Team 来自指定实例的快照。name 是查询后过滤，resource_group_id 需同时提供 team_id。

**实际返回示例**

```pycon
>>> pages = client.Snapshot.list(team_id=team_id, sandbox_id=sandbox_id, name=snapshot_name)
>>> while pages.has_next:
...     rows = pages.next_items()
...     s = next((item for item in rows if item.snapshot_id == snapshot_id), None)
...     if s is not None:
...         break
...
>>> type(rows).__name__, type(s).__name__, s.source_sandbox_id, s.status
('list', 'SnapshotInfo', '<sandbox-id>', 'Available')
```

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

**实际返回示例**

```pycon
>>> result = client.Snapshot.get_info(snapshot_id, team_id=team_id)
>>> type(result).__name__, type(result.snapshot).__name__, result.api_metadata.status_code
('SnapshotGetResult', 'SnapshotInfo', 200)
>>> s = result.snapshot
>>> s.snapshot_id, s.source_sandbox_id, s.status
('<snapshot-id>', '<sandbox-id>', 'Available')
```

服务调用 `GET /pop/2026-08-20/snapshots/{snapshotID}`。返回类型为 `SnapshotGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | path `snapshotID` | 快照 ID |
| `team_id` | `str` | 必填 | query `teamID` | 快照所属 Team，接口要求提供 |

### `Snapshot.delete`

删除指定 Team 的快照。仍有恢复实例占用时服务可返回 409。操作目标是快照。可查询快照详情确认删除。

**实际返回示例**

```pycon
>>> result = client.Snapshot.delete(owned_snapshot_id, team_id=team_id)
>>> type(result).__name__, result.api_metadata.status_code
('SnapshotDeleteResult', 200)
```

随后查同一资源的详情，得到 `CloudApiError`，其字段为 `status_code=404`、`code='SnapshotNotFound'`。

服务调用 `DELETE /pop/2026-08-20/snapshots/{snapshotID}`。返回类型为 `SnapshotDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | path `snapshotID` | 快照 ID |
| `team_id` | `str` | 必填 | query `teamID` | 快照所属 Team，接口要求提供 |

## TemplateCache

### `TemplateCache.create`

请求为指定 Team 的模板创建缓存。读取 result.template_cache 或轮询详情。缓存准备是异步过程。

**实际返回示例**

```pycon
>>> result = client.TemplateCache.create(team_id=team_id, template_id=template_id)
>>> type(result).__name__, type(result.template_cache).__name__, result.api_metadata.status_code
('TemplateCacheCreateResult', 'TemplateCacheInfo', 200)
>>> result.template_cache.team_id, result.template_cache.template_id
('<team-id>', '<template-id>')
```

在随后独立查询到的缓存详情中，`status` 达到 `'ready'`。

杭州一代模板的缓存可进入 `ready`，本次二代模板创建缓存时收到 `400 InvalidParameter`。

服务调用 `POST /pop/2026-08-20/template-caches`。返回类型为 `TemplateCacheCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 可省略 | JSON `teamID` | Team ID |
| `template_id` | `str` | 可省略 | JSON `templateID` | 模板 ID |

### `TemplateCache.list`

读取该 Team 的缓存记录，可按模板或状态筛选。杭州现行接口省略 team_id 会返回 InvalidParameter。

**实际返回示例**

```pycon
>>> pages = client.TemplateCache.list(team_id=team_id, template_id=template_id)
>>> while pages.has_next:
...     rows = pages.next_items()
...     item = next((item for item in rows if item.team_id == team_id and item.template_id == template_id), None)
...     if item is not None:
...         break
...
>>> type(rows).__name__, type(item).__name__, item.team_id, item.status
('list', 'TemplateCacheInfo', '<team-id>', 'ready')
```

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

**实际返回示例**

```pycon
>>> result = client.TemplateCache.get_info(template_id, team_id=team_id)
>>> type(result).__name__, type(result.template_cache).__name__, result.api_metadata.status_code
('TemplateCacheGetResult', 'TemplateCacheInfo', 200)
>>> result.template_cache.template_id, result.template_cache.status
('<template-id>', 'ready')
```

服务调用 `GET /pop/2026-08-20/template-caches/{templateID}`。返回类型为 `TemplateCacheGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 可省略 | query `teamID` | 模板所属 Team，按当前地域的要求提供 |

### `TemplateCache.delete`

删除该 Team 指定模板的缓存。模板与缓存是分别管理的资源。

**实际返回示例**

```pycon
>>> result = client.TemplateCache.delete(owned_template_id, team_id=team_id)
>>> type(result).__name__, result.api_metadata.status_code
('TemplateCacheDeleteResult', 200)
```

随后查同一资源的详情，得到 `CloudApiError`，其字段为 `status_code=404`、`code='TemplateCacheNotFound'`。

服务调用 `DELETE /pop/2026-08-20/template-caches/{templateID}`。返回类型为 `TemplateCacheDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |

## WarmPool

### `WarmPool.create`

为该 Team 的模板创建预热池配置。基础目标为 0 时可用作无常驻容量的示例。需要预热实例时配置目标容量并查询实际就绪数。

**实际返回示例**

```pycon
>>> result = client.WarmPool.create(template_id, team_id=team_id, capacity_policy={"min_ready_sandboxes": 0})
>>> type(result).__name__, type(result.warm_pool).__name__, result.api_metadata.status_code
('WarmPoolCreateResult', 'WarmPoolConfigInfo', 200)
>>> result.warm_pool.team_id, result.warm_pool.template_id
('<team-id>', '<template-id>')
```

随后读取同一池的详情，`warm_pool.capacity_policy.min_ready_sandboxes` 为 `0`。

预热池取决于 Team 和模板。杭州曾对未开通的配置返回 `403 WarmPoolNotEnabled`。

服务调用 `POST /pop/2026-08-20/teams/{teamID}/warmPools`。返回类型为 `WarmPoolCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | JSON `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | JSON `capacityPolicy` | 基础就绪容量及可选定时规则 |

### `WarmPool.list`

列出该 Team 的预热池配置。每项含服务返回的 template_id、capacity_policy 等字段。

**实际返回示例**

```pycon
>>> pages = client.WarmPool.list(team_id=team_id)
>>> while pages.has_next:
...     rows = pages.next_items()
...     item = next((item for item in rows if item.team_id == team_id and item.template_id == template_id), None)
...     if item is not None:
...         break
...
>>> type(rows).__name__, type(item).__name__, item.template_id, item.capacity_policy.min_ready_sandboxes
('list', 'WarmPoolConfigInfo', '<template-id>', 0)
```

服务调用 `GET /pop/2026-08-20/teams/{teamID}/warmPools`。返回类型为 `CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |

### `WarmPool.get_info`

通过 result.warm_pool 读取指定模板的预热池、容量配置和服务返回的就绪实例数。

**实际返回示例**

下例来自把最小预热数调为 1、等到实例就绪之后的一次详情查询。

```pycon
>>> result = client.WarmPool.get_info(template_id, team_id=team_id)
>>> type(result).__name__, type(result.warm_pool).__name__, result.api_metadata.status_code
('WarmPoolGetResult', 'WarmPoolInfo', 200)
>>> pool = result.warm_pool
>>> pool.capacity_policy.min_ready_sandboxes, pool.target_capacity, pool.ready
(1, 1, 1)
```

服务调用 `GET /pop/2026-08-20/teams/{teamID}/warmPools/{templateID}`。返回类型为 `WarmPoolGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

### `WarmPool.update`

更新目标容量与可选定时规则。查询详情核实策略，实际就绪数量可能稍后变化。

**实际返回示例**

```pycon
>>> result = client.WarmPool.update(
...     owned_template_id, team_id=team_id, capacity_policy={"min_ready_sandboxes": 1},
... )
>>> type(result).__name__, result.api_metadata.status_code
('WarmPoolUpdateResult', 200)
```

更新响应模型的 `warm_pool` 字段可为 `WarmPoolConfigInfo` 或 `UNSET`。这次记录保留了更新响应的 HTTP 状态。容量生效后，从独立的详情响应中读取，`(info.warm_pool.capacity_policy.min_ready_sandboxes, info.warm_pool.target_capacity, info.warm_pool.ready)` 为 `(1, 1, 1)`。

服务调用 `PUT /pop/2026-08-20/teams/{teamID}/warmPools/{templateID}`。返回类型为 `WarmPoolUpdateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | JSON `capacityPolicy` | 基础就绪容量及可选定时规则 |

### `WarmPool.delete`

服务合同的 HTTP 202 表示已受理异步删除。可用详情或列表确认删除完成。

**实际返回示例**

```pycon
>>> result = client.WarmPool.delete(owned_template_id, team_id=team_id)
>>> type(result).__name__, result.api_metadata.status_code
('WarmPoolDeleteResult', 202)
```

随后查同一资源的详情，得到 `CloudApiError`，其字段为 `status_code=404`、`code='WarmPoolNotFound'`。

服务调用 `DELETE /pop/2026-08-20/teams/{teamID}/warmPools/{templateID}`。返回类型为 `WarmPoolDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

## Sandbox 数据方法

下列示例中的 `sb` 是已连接的 `Sandbox` 或 `AsyncSandbox`。异步实例在调用远端方法时使用 `await`。`get_host`、`download_url`、`upload_url` 在两种实例上都直接返回字符串。使用签名 URL 时，请求还需满足目标实例的访问策略。

命令和 PTY 的长连接受访问路径影响。下列后台命令与终端成功样本取自杭州同地域的客户端。从工作站访问时曾在首次取流或列进程时超时。文件示例先写入 `/tmp/preview-result.bin`，读取内容和详情后再重命名、删除。目录监听示例先创建目录、开始监听，再写入 `event.txt`。`root` 表示实例内已有的测试临时目录。终端示例使用 `from e2b import PtySize`。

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

```pycon
>>> sb.is_running(request_timeout=6)
True
```

对已连接的实例执行 envd 健康检查。

<a id="sb-download_url"></a>

### `sb.download_url`

参数 `(path, user=None, use_signature_expiration=None)`。返回 `str`。

```pycon
>>> from urllib.parse import parse_qs, urlsplit
>>> url = sb.download_url("/tmp/preview-renamed.bin", use_signature_expiration=60)
>>> parts = urlsplit(url)
>>> q = parse_qs(parts.query)
>>> type(url).__name__, parts.scheme, parts.path, q["path"], sorted(q)
('str', 'https', '/files', ['/tmp/preview-renamed.bin'], ['path', 'signature', 'signature_expiration'])
```

输出选择了 URL 中可公开的字段。另一次向受保护实例下载，单独 GET 签名 URL 得到 403，带同一实例的 `X-Access-Token` 得到 200 及 `b"download\x00sdk"`。

<a id="sb-upload_url"></a>

### `sb.upload_url`

参数 `(path, user=None, use_signature_expiration=None)`。返回 `str`。

```pycon
>>> from urllib.parse import parse_qs, urlsplit
>>> url = sb.upload_url("/tmp/preview-renamed.bin", use_signature_expiration=60)
>>> parts = urlsplit(url)
>>> q = parse_qs(parts.query)
>>> type(url).__name__, parts.scheme, parts.path, q["path"], sorted(q)
('str', 'https', '/files', ['/tmp/preview-renamed.bin'], ['path', 'signature', 'signature_expiration'])
```

上传至此类 URL 使用 multipart POST。另一次上传 `b"upload\x00sdk"` 时，单用签名 URL 得到 403。带实例令牌在 0.5.2 得到 201，在 0.6.1 得到 200，两次都读回原字节。

<a id="sb-get_host"></a>

### `sb.get_host`

参数 `(port)`。返回 `str`。

```pycon
>>> sb.get_host(49983)
'49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com'
```

实例 ID 已脱敏。用这个主机名构造 HTTPS 地址即可请求对应端口，envd 的 49983 端口与业务端口各有自己的鉴权。

<a id="sb-commands-list"></a>

### `sb.commands.list`

参数 `(request_timeout=None)`。返回 `list[ProcessInfo]`。

```pycon
>>> handle = sb.commands.run("exec sleep 23", background=True, timeout=18, request_timeout=7)
>>> rows = sb.commands.list(request_timeout=7)
>>> p = next(p for p in rows if p.pid == handle.pid)
>>> type(rows).__name__, type(p).__name__, p.pid == handle.pid, bool(p.cmd), bool(p.args)
('list', 'ProcessInfo', True, True, True)
```

该次记录核对了进程 PID，以及非空的 `cmd: str`、`args: list[str]`。进程号和具体字段内容没有保存在这次记录里。

<a id="sb-commands-kill"></a>

### `sb.commands.kill`

参数 `(pid, request_timeout=None)`。返回 `bool`。

```pycon
>>> h = sb.commands.run("exec sleep 25", background=True, timeout=18, request_timeout=7)
>>> sb.commands.kill(h.pid, request_timeout=7)
True
```

终止成功后，进程列表中按 `h.pid` 查到的条目为 `[]`。

<a id="sb-commands-send_stdin"></a>

### `sb.commands.send_stdin`

参数 `(pid, data, request_timeout=None)`。返回 `None`。

```pycon
>>> h = sb.commands.run('read -r value; printf "pid-%s" "$value"', stdin=True, background=True, timeout=18, request_timeout=7)
>>> print(sb.commands.send_stdin(h.pid, "method-7\n", request_timeout=7))
None
>>> r = h.wait()
>>> r.stdout, r.exit_code
('pid-method-7', 0)
```

标准输入方法完成一次写入。命令的输出和退出码从句柄读取。

<a id="sb-commands-close_stdin"></a>

### `sb.commands.close_stdin`

参数 `(pid, request_timeout=None)`。返回 `None`。

```pycon
>>> h = sb.commands.run('cat; printf "received-eof"', stdin=True, background=True, timeout=18, request_timeout=7)
>>> print(sb.commands.close_stdin(h.pid, request_timeout=7))
None
>>> h.wait().stdout
'received-eof'
```

进程在读取到 EOF 后输出了最后一段文本。

<a id="sb-commands-run"></a>

### `sb.commands.run`

参数 `(cmd, background=None, envs=None, user=None, cwd=None, on_stdout=None, on_stderr=None, stdin=None, timeout=60, request_timeout=None)`。前台返回 `CommandResult`。传 `background=True` 时，同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

```pycon
>>> r = sb.commands.run("printf ready", timeout=8, request_timeout=6)
>>> type(r).__name__, r.stdout, r.stderr, r.exit_code
('CommandResult', 'ready', '', 0)
```

前台命令成功时返回上述对象。杭州测试中的另一条命令以 9 退出并抛出 `CommandExitException`，读取 `(exc.stdout, exc.stderr, exc.exit_code)` 得到 `("stdout", "stderr", 9)`。`background=True` 返回进程句柄。

<a id="sb-commands-connect"></a>

### `sb.commands.connect`

同步参数 `(pid, timeout=60, request_timeout=None)`

异步参数 `(pid, timeout=60, request_timeout=None, on_stdout=None, on_stderr=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

```pycon
>>> original = sb.commands.run('read -r value; printf "reattached-%s" "$value"', stdin=True, background=True, timeout=18, request_timeout=7)
>>> original.disconnect()
>>> h = sb.commands.connect(original.pid, timeout=18, request_timeout=7)
>>> type(h).__name__, h.pid == original.pid
('CommandHandle', True)
>>> sb.commands.send_stdin(h.pid, b"10\n")
>>> h.wait().stdout
'reattached-10'
```

异步重连返回 `AsyncCommandHandle`。

<a id="sb-pty-kill"></a>

### `sb.pty.kill`

参数 `(pid, request_timeout=None)`。返回 `bool`。

```pycon
>>> terminal = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
>>> sb.pty.kill(terminal.pid, request_timeout=7)
True
```

终止后通过 `commands.list()` 按原终端 PID 查到的条目为 `[]`。

<a id="sb-pty-send_stdin"></a>

### `sb.pty.send_stdin`

参数 `(pid, data, request_timeout=None)`。返回 `None`。

```pycon
>>> chunks = []
>>> terminal = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
>>> print(sb.pty.send_stdin(terminal.pid, b"printf 'reply-%03d\\n' 12; exit\n", request_timeout=7))
None
>>> result = terminal.wait(on_pty=chunks.append)
>>> result.exit_code, b"reply-012" in b"".join(chunks)
(0, True)
```

终端把输出字节交给回调。

<a id="sb-pty-create"></a>

### `sb.pty.create`

同步参数 `(size, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)`

异步参数 `(size, on_data, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

```pycon
>>> chunks = []
>>> h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
>>> type(h).__name__, h.pid > 0
('CommandHandle', True)
>>> sb.pty.send_stdin(h.pid, b"stty size; exit\n")
>>> r = h.wait(on_pty=chunks.append)
>>> r.exit_code, b"28 82" in b"".join(chunks)
(0, True)
```

异步创建需传 `on_data`，结果类型为 `AsyncCommandHandle`。此样例在同地域运行。

<a id="sb-pty-connect"></a>

### `sb.pty.connect`

同步参数 `(pid, timeout=60, request_timeout=None)`

异步参数 `(pid, on_data, timeout=60, request_timeout=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

```pycon
>>> original = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
>>> original.disconnect()
>>> h = sb.pty.connect(original.pid, timeout=20, request_timeout=7)
>>> type(h).__name__, h.pid == original.pid
('CommandHandle', True)
>>> sb.pty.send_stdin(h.pid, b"printf 'connection-%03d\\n' 14; exit\n")
>>> chunks = []
>>> r = h.wait(on_pty=chunks.append)
>>> r.exit_code, b"connection-014" in b"".join(chunks)
(0, True)
```

异步重连需提供 `on_data` 回调，返回 `AsyncCommandHandle`。

<a id="sb-pty-resize"></a>

### `sb.pty.resize`

参数 `(pid, size, request_timeout=None)`。返回 `None`。

```pycon
>>> terminal = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
>>> print(sb.pty.resize(terminal.pid, PtySize(rows=37, cols=97), request_timeout=7))
None
>>> sb.pty.send_stdin(terminal.pid, b"stty size; exit\n")
>>> chunks = []
>>> r = terminal.wait(on_pty=chunks.append)
>>> r.exit_code, b"37 97" in b"".join(chunks)
(0, True)
```

终端内的 `stty size` 读到了调整后的行数与列数。

<a id="sb-files-read"></a>

### `sb.files.read`

参数 `(path, format='text', user=None, request_timeout=None, gzip=False, stream_idle_timeout=None)`。返回 `str`、`bytearray`、`FileStreamReader`、`AsyncFileStreamReader`。

```pycon
>>> sb.files.read("/tmp/preview-result.bin", format="bytes", request_timeout=8)
bytearray(b'A\x00\xff\n')
```

默认文本模式返回 `str`。另一次终端样例读取文本文件得到 `"order-0042\n"`。流模式返回同步或异步的读取器，迭代得到字节块。

<a id="sb-files-write"></a>

### `sb.files.write`

参数 `(path, data, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。返回 `WriteInfo`。

```pycon
>>> info = sb.files.write("/tmp/preview-result.bin", b"A\x00\xff\n", request_timeout=8)
>>> type(info).__name__, info.name, info.path, info.type
('WriteInfo', 'preview-result.bin', '/tmp/preview-result.bin', None)
```

本次上传响应中的 `type` 为 `None`。随后查询同一路径时，详情返回了 `FileType.FILE`。

<a id="sb-files-write_files"></a>

### `sb.files.write_files`

参数 `(files, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。返回 `list[WriteInfo]`。

```pycon
>>> p1, p2 = root + "/batch1", root + "/batch2"
>>> rows = sb.files.write_files([{"path": p1, "data": b"one"}, {"path": p2, "data": b"two\x00\xff"}], request_timeout=7)
>>> sorted((type(r).__name__, r.path.removeprefix(root)) for r in rows)
[('WriteInfo', '/batch1'), ('WriteInfo', '/batch2')]
>>> [sb.files.read(p, format="bytes", request_timeout=7) for p in (p1, p2)]
[bytearray(b'one'), bytearray(b'two\x00\xff')]
```

`root` 表示本次实例内的临时目录。调用返回 `list[WriteInfo]`。另一轮在 0.6.1 上混合写入时抛出 `SandboxException`，同批成功项仍可读回。早期制品的 HTTP 记录中，一项为 200，另一项为 500。

<a id="sb-files-list"></a>

### `sb.files.list`

参数 `(path, depth=1, user=None, request_timeout=None)`。返回 `list[EntryInfo]`。

```pycon
>>> rows = sb.files.list("/tmp/preview-return-watch", request_timeout=6)
>>> [(type(e).__name__, e.name, e.type.value, e.size) for e in rows if e.name == "event.txt"]
[('EntryInfo', 'event.txt', 'file', 8)]
```

每个元素都是 `EntryInfo`。`size` 为字节数。

<a id="sb-files-exists"></a>

### `sb.files.exists`

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。

```pycon
>>> sb.files.exists("/tmp/preview-renamed.bin", request_timeout=6)
True
```

这是重命名后的目标文件。另一次查询尚未创建的文件，返回 `False`。

<a id="sb-files-get_info"></a>

### `sb.files.get_info`

参数 `(path, user=None, request_timeout=None)`。返回 `EntryInfo`。

```pycon
>>> info = sb.files.get_info("/tmp/preview-result.bin", request_timeout=6)
>>> type(info).__name__, info.name, info.path, info.type.value, info.size, oct(info.mode)
('EntryInfo', 'preview-result.bin', '/tmp/preview-result.bin', 'file', 4, '0o644')
```

`info.type` 是枚举 `FileType.FILE`。`size` 是字节数，`mode` 是整数权限位。

<a id="sb-files-remove"></a>

### `sb.files.remove`

参数 `(path, user=None, request_timeout=None)`。返回 `None`。

```pycon
>>> print(sb.files.remove("/tmp/preview-renamed.bin", request_timeout=6))
None
```

成功删除返回 `None`。在另一次实测中，删除后由实例内 `test ! -e` 检查原路径，退出码为 `0`。

<a id="sb-files-rename"></a>

### `sb.files.rename`

参数 `(old_path, new_path, user=None, request_timeout=None)`。返回 `EntryInfo`。

```pycon
>>> info = sb.files.rename("/tmp/preview-result.bin", "/tmp/preview-renamed.bin", request_timeout=6)
>>> type(info).__name__, info.name, info.path, info.type.value, info.size
('EntryInfo', 'preview-renamed.bin', '/tmp/preview-renamed.bin', 'file', 4)
```

返回对象描述目标文件。

<a id="sb-files-make_dir"></a>

### `sb.files.make_dir`

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。

```pycon
>>> directory = "/tmp/preview-return-watch"
>>> sb.files.make_dir(directory, request_timeout=6)
True
>>> sb.files.make_dir(directory, request_timeout=6)
True
```

上述两次调用来自 envd 0.5.2。相同条件在 0.6.1 上同步和异步调用时，两次的结果均依次为 `True`、`False`。

<a id="sb-files-watch_dir"></a>

### `sb.files.watch_dir`

同步参数 `(path, user=None, request_timeout=None, recursive=False, include_entry=False, allow_network_mounts=False)`

异步参数 `(path, on_event, on_exit=None, user=None, request_timeout=None, timeout=60, recursive=False, include_entry=False, allow_network_mounts=False)`。返回 `WatchHandle`、`AsyncWatchHandle`。

```pycon
>>> directory = "/tmp/preview-return-watch"
>>> h = sb.files.watch_dir(directory, request_timeout=5)
>>> type(h).__name__
'WatchHandle'
>>> _ = sb.files.write(directory + "/event.txt", "watch me", request_timeout=6)
>>> # 在包含此次文件事件的一次轮询中
>>> events = h.get_new_events(request_timeout=5)
>>> [(e.name, e.type.value, e.entry) for e in events if e.name == "event.txt"]
[('event.txt', 'create', None), ('event.txt', 'write', None), ('event.txt', 'chmod', None)]
>>> h.stop()
```

同步的 `watch_dir` 返回监听句柄，`get_new_events()` 返回 `list[FilesystemEvent]`。一次轮询可能返回空列表，需要在应用的等待期限内继续取事件。异步传 `on_event`，从返回的 `AsyncWatchHandle` 停止监听，事件由回调逐个接收。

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

模板配方、`FileContent`、`WriteInfo.from_dict` 和 `CurrentSandboxConnection.from_response` 均在本地执行。配方示例各自以 `recipe = client.Template().from_image("repo/image")` 开始，涉及相对文件名时使用临时目录。配方的 `image`、`username`、`password`、`start_cmd` 为字符串。`run_cmd` 的 `command` 接受字符串或字符串列表，`ready_cmd` 接受字符串或 E2B 的 `ReadyCmd`，`workdir` 接受字符串或 `pathlib.Path`。本地文件的 `file_path` 接受字符串或 `Path`，`base64_data` 接受字符串或字节。`encoding` 省略时返回字节，传编码名时返回文本。分页器的 `api_headers` 是可选的字符串键值字典，异步取页用 `await pages.next_items()`。

<a id="commandhandle-disconnect"></a>

### `CommandHandle.disconnect`

参数 `()`。返回 `None`。

```pycon
>>> print(handle.disconnect())
None
>>> any(p.pid == handle.pid for p in sb.commands.list())
True
```

对后台的 `exec sleep 25` 断开输出后，可以用同一 PID 在远端查到该进程。异步用 `await handle.disconnect()`。

<a id="commandhandle-wait"></a>

### `CommandHandle.wait`

同步参数 `(on_pty=None, on_stdout=None, on_stderr=None)`

异步参数 `()`。返回 `CommandResult`。

```pycon
>>> handle = sb.commands.run('printf waiter', background=True)
>>> chunks = []
>>> result = handle.wait(on_stdout=chunks.append)
>>> type(result).__name__, result.stdout, result.exit_code, ''.join(chunks)
('CommandResult', 'waiter', 0, 'waiter')
```

同步和异步都能从结果对象读取输出和退出码。`on_stdout` 回调收集到的文本拼接后也是 `"waiter"`。

<a id="commandhandle-kill"></a>

### `CommandHandle.kill`

参数 `()`。返回 `bool`。

```pycon
>>> handle.kill()
True
```

被终止的是 `exec sleep 26` 的后台进程。随后按相同 PID 查询，进程已退出。异步用 `await handle.kill()`。

<a id="commandhandle-send_stdin"></a>

### `CommandHandle.send_stdin`

参数 `(data, request_timeout=None)`。返回 `None`。

```pycon
>>> handle = sb.commands.run('read -r value; printf "handle-%s" "$value"', stdin=True, background=True)
>>> print(handle.send_stdin(b"04\n", request_timeout=7))
None
>>> handle.wait().stdout
'handle-04'
```

接收命令从标准输入读一行并在内容前加上 `handle-`。后续 `wait()` 取得的是命令输出。

<a id="commandhandle-close_stdin"></a>

### `CommandHandle.close_stdin`

参数 `(request_timeout=None)`。返回 `None`。

```pycon
>>> handle = sb.commands.run('cat; printf "handle-eof"', stdin=True, background=True)
>>> print(handle.close_stdin(request_timeout=7))
None
>>> handle.wait().stdout
'handle-eof'
```

接收命令为 `cat; printf "handle-eof"`。关闭标准输入后，`cat` 读到 EOF，随后执行 `printf`。

<a id="watchhandle-stop"></a>

### `WatchHandle.stop`

同步参数 `(request_timeout=None)`

异步参数 `()`。返回 `None`。

```pycon
>>> print(watcher.stop())
None
```

在杭州 envd 0.5.2 上，新建的同步监听停止后返回 `None`。停止后再次读取事件抛出 `SandboxException`，异步执行 `await watcher.stop()` 返回 `None`，`on_exit` 回调收到 `None`。

<a id="watchhandle-get_new_events"></a>

### `WatchHandle.get_new_events`

参数 `(request_timeout=None)`。返回 `list[FilesystemEvent]`。

```pycon
>>> events = watcher.get_new_events()
>>> [(e.name, e.type.value, e.entry) for e in events if e.name == "event.txt"]
[('event.txt', 'create', None), ('event.txt', 'write', None), ('event.txt', 'chmod', None)]
```

杭州 envd 0.5.2 的同步监听中，写入 `event.txt` 后，上述结果取自收到匹配事件的一次轮询。每个条目都是 `FilesystemEvent`，`type` 为 `FilesystemEventType` 枚举。本次三条事件的顺序只描述这次写入。

<a id="filestreamreader-close"></a>

### `FileStreamReader.close`

参数 `()`。返回 `None`。

```pycon
>>> print(stream.close(), stream.close())
None None
```

同步读取流连续关闭两次均成功，之后迭代没有产生新字节。

<a id="asyncfilestreamreader-aclose"></a>

### `AsyncFileStreamReader.aclose`

参数 `()`。返回 `None`。

```pycon
>>> print(await stream.aclose(), await stream.aclose())
None None
```

异步读取流连续关闭两次均成功，之后异步迭代没有产生新字节。

<a id="writeinfo-from_dict"></a>

### `WriteInfo.from_dict`

参数 `(payload)`。返回 `WriteInfo`。

```pycon
>>> WriteInfo.from_dict({"name": "payload", "path": "/work/payload", "type": "file"})
WriteInfo(name='payload', type=<FileType.FILE: 'file'>, path='/work/payload', metadata=None)
```

对象包含文件名、类型枚举、路径和可选元数据。

<a id="cloudpaginator-next_items"></a>

### `CloudPaginator.next_items`

参数 `(*, request_timeout=None, api_headers=None)`。返回 `list[TeamInfo]`（本例）。

```pycon
>>> pages = client.Team.list(page_size=1)
>>> items = pages.next_items()
>>> type(items).__name__, len(items), type(items[0]).__name__
('list', 1, 'TeamInfo')
>>> type(pages.last_result).__name__, pages.last_result.page_number, pages.has_next
('TeamPage', 1, True)
```

杭州 Team 列表按每页 1 条取回了第一页。异步使用 `await pages.next_items()`，同样取到一条 `TeamInfo`。其他资源的分页器返回该资源的条目类型。

<a id="template-from_image"></a>

### `Template.from_image`

参数 `(image, username=None, password=None)`。返回 `TemplateRecipe`。

```pycon
>>> recipe = client.Template().from_image("repo/image")
>>> type(recipe).__name__
'TemplateRecipe'
```

本地得到可继续调用的配方对象，镜像为 `repo/image`。

<a id="templaterecipe-run_cmd"></a>

### `TemplateRecipe.run_cmd`

参数 `(command, user=None)`。返回 `TemplateRecipe`。

```pycon
>>> updated = recipe.run_cmd(["one", "two"], user="worker")
>>> type(updated).__name__, updated is recipe
('TemplateRecipe', True)
```

加入一个 `RUN` 步骤，命令为 `one && two`，执行用户为 `worker`。

<a id="templaterecipe-set_user"></a>

### `TemplateRecipe.set_user`

参数 `(user)`。返回 `TemplateRecipe`。

```pycon
>>> updated = recipe.set_user("app")
>>> type(updated).__name__, updated is recipe
('TemplateRecipe', True)
```

加入 `USER` 步骤，用户为 `app`。

<a id="templaterecipe-set_workdir"></a>

### `TemplateRecipe.set_workdir`

参数 `(workdir)`。返回 `TemplateRecipe`。

```pycon
>>> updated = recipe.set_workdir(Path("/opt/app"))
>>> type(updated).__name__, updated is recipe
('TemplateRecipe', True)
```

加入 `WORKDIR` 步骤，工作目录为 `/opt/app`。

<a id="templaterecipe-set_envs"></a>

### `TemplateRecipe.set_envs`

参数 `(envs)`。返回 `TemplateRecipe`。

```pycon
>>> updated = recipe.set_envs({"A": "1", "B": "2"})
>>> type(updated).__name__, updated is recipe
('TemplateRecipe', True)
```

加入一个 `ENV` 步骤，按顺序保存 `A=1`、`B=2`。

<a id="templaterecipe-set_start_cmd"></a>

### `TemplateRecipe.set_start_cmd`

参数 `(start_cmd, ready_cmd)`。返回 `FinalTemplateRecipe`。

```pycon
>>> updated = recipe.set_start_cmd("serve", "check")
>>> type(updated).__name__, updated is recipe
('FinalTemplateRecipe', False)
```

生成独立的配方对象，启动命令为 `serve`，就绪命令为 `check`。

<a id="templaterecipe-set_ready_cmd"></a>

### `TemplateRecipe.set_ready_cmd`

参数 `(ready_cmd)`。返回 `FinalTemplateRecipe`。

```pycon
>>> updated = recipe.set_ready_cmd("check")
>>> type(updated).__name__, updated is recipe
('FinalTemplateRecipe', False)
```

生成独立的配方对象，就绪命令为 `check`。

<a id="filecontent-from_path"></a>

### `FileContent.from_path`

参数 `(file_path, *, encoding=None)`。返回 `bytes` 或 `str`。

```pycon
>>> path.write_bytes(b"A\r\n")
3
>>> FileContent.from_path(path), FileContent.from_path(path, encoding="ascii")
(b'A\r\n', 'A\r\n')
```

同一个本地文件，省略编码得到字节，指定 ASCII 后得到保留 CRLF 的文本。`path` 是临时目录中新建的测试文件路径。

<a id="filecontent-from_base64"></a>

### `FileContent.from_base64`

参数 `(base64_data, *, encoding=None)`。返回 `bytes` 或 `str`。

```pycon
>>> FileContent.from_base64("QQA="), FileContent.from_base64(b"SGk=", encoding="ascii")
(b'A\x00', 'Hi')
```

第一个输入解码后含零字节，第二个输入解码为 ASCII 文本。

<a id="filecontent-open"></a>

### `FileContent.open`

参数 `(file_path)`。返回 二进制文件上下文管理器 `ContextManager[BinaryIO]`。

```pycon
>>> with FileContent.open(path) as source:  # path 的内容为 b"A\r\n"
...     print(type(source).__name__, source.read(), source.closed)
BufferedReader b'A\r\n' False
>>> source.closed
True
```

在 CPython 3.12 中进入上下文得到二进制 `BufferedReader`，离开后同一文件对象已关闭。

<a id="currentsandboxconnection-from_response"></a>

### `CurrentSandboxConnection.from_response`

参数 `(response)`。返回 `CurrentSandboxConnection`。

```pycon
>>> c = CurrentSandboxConnection.from_response(current_response)
>>> type(c).__name__, c.sandbox_id == current_response["sandboxID"], c.envd_version, bool(c.envd_access_token)
('CurrentSandboxConnection', True, '0.6.1', True)
```

杭州二代实例的响应 JSON 提供了 `sandboxID`、`domain`、`envdVersion` 和 `envdAccessToken`，转换在本地完成。对象另有可选的 `traffic_access_token`。示例只检查实例令牌存在。

## 嵌套输入字段

对象使用 Python 字典传入，字段后的 `*` 表示必填。列表和字符串枚举按表中类型传入。服务的文字约束仍适用，例如预热策略须包含 `min_ready_sandboxes`。映射如 `env_vars` 和 `metadata` 的用户自定义键按原样发送。签名中保留了部分目标合同字段。例如 `volume_mounts` 的结构列在下表，preview 的 `Sandbox.create` 和 `Sandbox.update` 均会在发送前拒绝该参数。

| 输入类型 | Python 字段与类型 |
| --- | --- |
| `AgenticBucketVolumeConfig` | `agentic_bucket: str`，`bucket_name: str`，`bucket_path: str`，`endpoint: str`，`read_only: bool` |
| `ApiKeyIpRuleOptions` | `ip_address: str`，`description: str` |
| `HeaderValueReplacementOptions` | `placeholder*: str`，`value*: str` |
| `HttpHeaderRuleOptions` | `transform*: HttpHeaderTransformConfig` |
| `HttpHeaderTransformConfig` | `tls_skip_verify: bool`，`headers: dict[str, str]`，`header_value_replacements: list[HeaderValueReplacementOptions]` |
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
| `SandboxStateOptions` | `Literal['running', 'pausing', 'paused', 'resuming', 'snapshotting', 'pause_fail', 'resume_fail', 'snapshot_failed', 'terminated']`。preview 的 `Sandbox.list` 允许 `running`、`paused`、`snapshotting`、`snapshot_failed`、`terminated`。 |
| `SandboxVolumeMountOptions` | `name*: str` 为当前 Team 下的卷名，`path*: str` 为实例内的绝对挂载目录。 |
| `SandboxVolumeMountsOptions` | `list[SandboxVolumeMountOptions]`，目标合同每次最多接受 50 条挂载声明。 |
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
| `CurrentSandboxInfo` | `client.Sandbox.get_info(sandbox_id, team_id=team_id)` 返回一条详情，`pages.next_items()` 返回这类条目的列表。`sandbox_id`、`state` 均为 `str`。`template_id`、`started_at`、`end_at`、`envd_version` 在服务返回时为 `str`。`metadata` 可以是 `dict[str, str]` 或显式 `None`。这些可选字段缺失时为 `UNSET`。 |
| `CurrentSandboxPage` | 取页后用 `pages.last_result` 读取整页。`sandboxes` 为 `list[CurrentSandboxInfo]`。`next_token` 保存服务响应头 `x-next-token` 的字符串值，缺少该头时为 `UNSET`。后续取页由分页器处理。 |

两个结果类型均提供 `api_metadata`，可读取 HTTP `status_code`、`headers` 和可选的 `request_id`。条目中超出上述字段的服务属性保存在 `extra_fields`，键保留服务原始拼写。

杭州实测所用的制品、各方法的结果来源和脱敏范围可查阅[返回样例记录](../.agents/evidence/verify/2026-12-03-preview-return-examples.md)。
