# 0.0.1-preview 方法手册与杭州实测结果

本手册适用于 Python 包 `0.0.1rc0`。每项列出参数、用法、结果和已知限制。杭州云测使用 E2B 2.51.0。各方法给出相应模板、调用位置和可复查的业务效果；显式标注早期观测及尚未实测的操作。安装包、同步／异步和各次调用结果可按方法查阅。[本轮逐方法验证记录](../.agents/evidence/verify/2026-12-03-preview-method-retest.md)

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

所选地域的原生 POP 操作使用 RAM 凭据链。preview 的七个 Sandbox 控制方法使用指定 Team 的 API Key，可配置 `api_key` 与 `api_key_team_id`，或通过 RAM 查找该 Team 下唯一可复用的现有 Key。示例中的 `team_id`、`template_id` 等变量取自你有权使用的真实资源，`owned_*` 指允许本次修改或删除的对象。列表方法可以在 `while pages.has_next` 中继续取页，分页器在 `last_result` 中保留最近一次响应。

资源清单示例可列出 Team、Key、卷、快照、模板缓存、预热池和实例，也可查询指定 Team 的配额。结果取决于所选身份的权限。对没有配额配置的 Team，示例把服务返回的 `404 ResourceQuotaNotFound` 显示为“没有配额配置”，其他错误继续抛出。[资源清单示例](../examples/README.md)

各表的“必填”指 Python 签名要求。可用表中的参数名传入全部业务字段，示例另展示可按位置传入的资源标识。可选业务字段默认 `UNSET`，表示省略，只有类型含 `None` 的输入接受显式空值。`ApiKey.update` 的辅助参数 `empty_body` 默认为 `False`。服务可按运行时、Team 和参数组合要求提供更多字段。每个控制方法还接受两个仅限关键字的参数。

| 参数 | 行为 |
| --- | --- |
| `request_timeout: float \| None = None` | 覆盖本次控制请求的 HTTP 超时，单位为秒。`None` 继承客户端配置，`0` 禁用 HTTP 超时。写入超时后请按资源身份核对是否已生效。 |
| `api_headers: dict[str, str] \| None = None` | 为本次控制请求提供额外请求头。`None` 继承客户端配置，传入字典会替换客户端配置的额外请求头。SDK 按所用服务生成鉴权和路由头。 |

“服务输入”标明 HTTP 字段所在位置。SDK 将 Python 参数序列化为相应的 path、query 或 JSON 根字段。原生 POP 列表／字典查询按各接口编码。子对象的 Python 字段见嵌套输入字段表。下文的“用途”描述方法的预期业务语义，“实测”记录实际结果。

## Sandbox

### `Sandbox.create`

```python
sb = client.Sandbox.create(template_id="base", team_id=team_id, timeout=120)
```

在指定 Team 创建实例并返回 Sandbox。通过 sb.sandbox_id 取得实例 ID，sb.result 保存现行连接信息。完成任务后用 sb.kill() 释放。允许传用户 metadata，保留的 fc.sandbox.* 和 layerTemplateMounts 不能用于设置运行配置。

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

**实测**　显式 Team Key 的同步调用和通过 RAM 读取已有 Key 的异步调用均创建了私有 base 实例。独立详情返回 200，响应给出真实 envd 0.5.2。另一次二代 Linux 实例返回 0.6.1。

### `Sandbox.list`

```python
rows = client.Sandbox.list(team_id=team_id, state=["running"], max_results=20).next_items()
```

读取一页 CurrentSandboxInfo。兼容服务用响应头返回下一页游标。终态记录需显式筛选 terminated。查询结果还受状态更新时点影响。

服务调用 `GET /v2/sandboxes`。返回类型为 `CloudPaginator[CurrentSandboxInfo, CurrentSandboxPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |
| `template_id` | `str` | 可省略 | preview 不支持 | 模板 ID |
| `max_results` | `int` | 可省略 | query `limit` | 每页最多返回的记录数 |
| `state` | `list[SandboxStateOptions]` | 可省略 | query `state` | 使用非空 Python 列表。可选 running、paused、snapshotting、snapshot_failed、terminated |
| `resource_tags` | `list[ResourceTagOptions]` | 可省略 | preview 不支持 | 治理标签或用于过滤的标签键值对 |

**实测**　显式筛选 `terminated` 时，同步和异步都读到了带实例 ID 的终态记录。针对本次新建的两个 `base` 实例，运行列表分别在第 2 次和第 1 次分页查询命中；删除后，两个实例的详情均返回 404，在本次终态查询窗口内都没有找到对应 ID。早先同地域也有在首次终态查询即找到的记录。查询具体实例时请考虑列表的可见性延迟。

### `Sandbox.get_info`

```python
info = client.Sandbox.get_info(sandbox_id, team_id=team_id)
```

用 info.state 读实例的生命周期状态。终止后的详情返回 404。检查实例内服务还可用已绑定的 sb.is_running() 检查 envd。

服务调用 `GET /sandboxes/{sandboxID}`。返回类型为 `CurrentSandboxInfo`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |

**实测**　两种调用都返回本次实例的 ID、运行状态和本次设置的元数据。删除后独立详情返回 404。

### `Sandbox.kill`

```python
result = client.Sandbox.kill(sandbox_id, team_id=team_id)
```

删除有权限管理的实例。现行服务成功返回 HTTP 204，result.api_metadata.status_code 保留该状态码。可独立查询详情核实是否已删除。

服务调用 `DELETE /sandboxes/{sandboxID}`。返回类型为 `EmptyOperationResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |

**实测**　两种调用均返回 HTTP 204，随后用独立客户端按相同 ID 取得 404。

### `Sandbox.update`

```python
result = client.Sandbox.update(sandbox_id, team_id=team_id, timeout=180)
```

更新实例寿命，亦可另一次仅更新整个 network。两种更新各对应一次写入。指定多个组或提交 idle_timeout、volume_mounts 会在本地拒绝。网络生效应通过业务流量验证。

服务调用 `POST /sandboxes/{sandboxID}/timeout 或 PUT /sandboxes/{sandboxID}/network`。返回类型为 `EmptyOperationResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `timeout` | `int` | 可省略 | JSON `timeout` | 实例寿命或续期时长，秒 |
| `idle_timeout` | `int \| None` | 可省略 | preview 不支持 | 空闲超时，秒 |
| `network` | `SandboxNetworkUpdateOptions` | 可省略 | 网络更新请求的 JSON 根 | 单独提交整组 allow_internet_access、allow_out、deny_out 或兼容 rules 的期望配置 |
| `volume_mounts` | `SandboxVolumeMountsOptions` | 可省略 | preview 不支持 | 要挂载的卷及实例内路径 |

**实测**　在杭州 `base` 上，同步、异步更新寿命后均从详情读到了新期限。关闭出网前，同一实例请求同一 HTTPS 地址返回 200；关闭期间连续超时，还原后恢复 200。同步调用另验证了允许和拒绝的域名：指定域名受限时，另一个允许的域名仍能访问。为本次测试服务设置 `rules` 后，它在 HTTP 请求中连续三次收到指定的测试头，移除规则后该头消失。同一配置下，HTTPS 客户端校验证书失败；还原后 HTTPS 恢复 200。

### `Sandbox.pause`

```python
result = client.Sandbox.pause(sandbox_id, team_id=team_id)
```

请求完整暂停。memory 可省略或传 True，指定 False 会使本地拒绝。暂停能力取决于模板和运行时。成功时返回空结果对象。

服务调用 `POST /sandboxes/{sandboxID}/pause`。返回类型为 `EmptyOperationResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `memory` | `bool` | 可省略 | JSON `memory` | 省略或 True。preview 拒绝 False |

**实测**　base 的默认暂停在同步和异步均返回 400。在二代 Linux 实例（envd 0.6.1）两种调用都返回 204，详情变为 paused。memory=False 在本地被拒绝。

### `Sandbox.connect`

```python
sb = client.Sandbox.connect(sandbox_id, team_id=team_id, timeout=180)
```

连接并可能恢复或续期实例，返回带真实连接响应的句柄。调用已有句柄的 sb.connect() 后，从该句柄重新取得 commands、files、pty。以前已保存的子对象继续使用原连接。支持 memory 省略或 True。运行中的重连和暂停后恢复是两个独立场景。

服务调用 `POST /sandboxes/{sandboxID}/connect`。返回类型为 `Sandbox / AsyncSandbox`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | path `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | 选择或校验 Team Key | Team ID |
| `timeout` | `int` | 可省略 | JSON `timeout` | 续期秒数，preview 省略时发 300 |
| `memory` | `bool` | 可省略 | JSON `memory` | 省略或 True。preview 拒绝 False |

**实测**　两种调用都成功连接运行中的 base。二代 Linux 实例在暂停后分别经同步和异步 connect 恢复，详情变为 running，envd 健康，暂停前写入的随机文件内容一致。

### `Sandbox.allocate_l4_endpoint`

```python
client.Sandbox.allocate_l4_endpoint(sandbox_id, team_id=team_id, internal_port=8080)
```

preview 在发出请求前抛 PreviewUnsupportedError。目标服务可为实例申请四层端点。

preview 调用结果为 `PreviewUnsupportedError`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 目标合同字段，preview 无请求 | 实例 ID |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |
| `internal_port` | `int` | 必填 | 目标合同字段，preview 无请求 | 实例内监听端口 |
| `protocol` | `str` | 可省略 | 目标合同字段，preview 无请求 | 端口传输协议 |

**实测**　preview 不提供四层端点分配。安装包的同步和异步入口在调用时均抛出 PreviewUnsupportedError，未发送云请求。

## Template

### `Template.create`

```python
client.Template.create("reports", team_id=team_id, build_config={"image": image})
```

preview 在发出请求前抛 PreviewUnsupportedError。本地配方可生成镜像及构建步骤。远端创建需要目标 Template API。

preview 调用结果为 `PreviewUnsupportedError`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `name` | `str` | 必填 | 目标合同字段，preview 无请求 | 资源名称 |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |
| `runtime_config` | `TemplateRuntimeConfig \| LayerTemplateRuntimeConfig` | 可省略 | 目标合同字段，preview 无请求 | 模板的运行配置 |
| `build_config` | `TemplateBuildConfig \| LayerTemplateBuildConfig \| TemplateRecipe \| FinalTemplateRecipe` | 必填 | 目标合同字段，preview 无请求 | 镜像或层模板的构建配置 |
| `resource_tags` | `list[TemplateCreateBodyTagOptions]` | 可省略 | 目标合同字段，preview 无请求 | 治理标签或用于过滤的标签键值对 |
| `template_type` | `Literal['layer']` | 可省略 | 目标合同字段，preview 无请求 | 层模板可指定 layer |

**实测**　preview 不提供创建模板。安装包的同步和异步入口在调用时均抛出 PreviewUnsupportedError，未发送云请求。

### `Template.list`

```python
client.Template.list(team_id=team_id).next_items()
```

preview 先返回分页器，首次取页时抛 PreviewUnsupportedError。目标服务接受 Team 范围的模板列表查询。

preview 调用结果为 `PreviewUnsupportedError`。异常发生在分页器首次取页时。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |
| `max_results` | `int` | 可省略 | 目标合同字段，preview 无请求 | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | 目标合同字段，preview 无请求 | 从上一页取得的游标 |
| `resource_tags` | `list[TemplateListTagOptions]` | 可省略 | 目标合同字段，preview 无请求 | 治理标签或用于过滤的标签键值对 |

**实测**　preview 不提供列出模板。安装包的同步和异步入口在第一次取页时均抛出 PreviewUnsupportedError，未发送云请求。

### `Template.get_info`

```python
client.Template.get_info(template_id, team_id=team_id)
```

preview 在发出请求前抛 PreviewUnsupportedError。目标服务可以返回所选 Team 的模板详情。

preview 调用结果为 `PreviewUnsupportedError`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 目标合同字段，preview 无请求 | 模板 ID |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |

**实测**　preview 不提供查询模板详情。安装包的同步和异步入口在调用时均抛出 PreviewUnsupportedError，未发送云请求。

### `Template.update`

```python
client.Template.update(template_id, team_id=team_id, plan="std")
```

preview 在发出请求前抛 PreviewUnsupportedError。目标服务可更新指定模板的构建配置、运行配置或套餐。

preview 调用结果为 `PreviewUnsupportedError`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 目标合同字段，preview 无请求 | 模板 ID |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |
| `runtime_config` | `TemplateRuntimeUpdateConfig \| None` | 可省略 | 目标合同字段，preview 无请求 | 模板的运行配置 |
| `build_config` | `TemplateBuildUpdateConfig \| None` | 可省略 | 目标合同字段，preview 无请求 | 镜像或层模板的构建配置 |
| `plan` | `Literal['eco', 'std', 'pro', 'ent', None] \| None` | 可省略 | 目标合同字段，preview 无请求 | 套餐 eco、std、pro、ent |

**实测**　preview 不提供更新模板。安装包的同步和异步入口在调用时均抛出 PreviewUnsupportedError，未发送云请求。

### `Template.delete`

```python
client.Template.delete(template_id, team_id=team_id)
```

preview 在发出请求前抛 PreviewUnsupportedError。目标方法删除 Team 下指定模板。

preview 调用结果为 `PreviewUnsupportedError`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | 目标合同字段，preview 无请求 | 模板 ID |
| `team_id` | `str` | 必填 | 目标合同字段，preview 无请求 | Team ID |

**实测**　preview 不提供删除模板。安装包的同步和异步入口在调用时均抛出 PreviewUnsupportedError，未发送云请求。

## Team

### `Team.create`

```python
result = client.Team.create(team_name=new_team_name, description="SDK example")
```

创建 Team，服务返回时从 result.team.team_id 取得 ID。后续查询、更新和删除均使用该 ID。

服务调用 `POST /pop/2026-08-20/teams`。返回类型为 `TeamCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `description` | `str` | 可省略 | JSON `description` | 资源描述 |
| `plan` | `str` | 可省略 | JSON `plan` | 套餐 eco、std、pro、ent |
| `resource_group_id` | `str` | 可省略 | JSON `resourceGroupID` | 阿里云资源组 ID |
| `team_name` | `str` | 可省略 | JSON `teamName` | Team 名称 |

**实测**　同步和异步都创建了唯一命名的临时 Team，响应含 team_id，独立详情确认名称。

### `Team.list`

```python
rows = client.Team.list(page_number=1, page_size=10).next_items()
```

列出可见 Team，每项可读取 team_id、team_name、plan。支持页码分页。

服务调用 `GET /pop/2026-08-20/teams`。返回类型为 `CloudPaginator[TeamInfo, TeamPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_name` | `str` | 可省略 | query `teamName` | Team 名称 |
| `resource_group_id` | `str` | 可省略 | query `resourceGroupID` | 阿里云资源组 ID |
| `page_number` | `int` | 可省略 | query `pageNumber` | 从 1 开始的页码 |
| `page_size` | `int` | 可省略 | query `pageSize` | 每页条数 |
| `plan` | `str` | 可省略 | query `plan` | 套餐 eco、std、pro、ent |

**实测**　两种调用均能读取非空 Team 列表。测试另以唯一名称检查创建前的空页，并用详情核对真实 Team 身份。

### `Team.get_info`

```python
result = client.Team.get_info(team_id)
```

返回 Team 详情。用 result.team.team_name、result.team.status 读取名称与状态。

服务调用 `GET /pop/2026-08-20/teams/{teamID}`。返回类型为 `TeamGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

**实测**　同步、异步均按新建 Team 的 ID 回读正确名称。修改描述后读到新内容。

### `Team.update`

```python
result = client.Team.update(team_id, description="Updated by owner")
```

更新传入的 Team 字段。更名使用 team_name。应尊重该 Team 的 allow_update_team_name。可重新读取详情核实更新。

服务调用 `PUT /pop/2026-08-20/teams/{teamID}`。返回类型为 `TeamUpdateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `description` | `str` | 可省略 | JSON `description` | 资源描述 |
| `plan` | `str` | 可省略 | JSON `plan` | 套餐 eco、std、pro、ent |
| `resource_group_id` | `str` | 可省略 | JSON `resourceGroupID` | 阿里云资源组 ID |
| `team_name` | `str` | 可省略 | JSON `teamName` | Team 名称 |

**实测**　两种调用都更新了本次 Team 的 description。响应和独立详情查询均含新描述与相同 team_id。

### `Team.delete`

```python
result = client.Team.delete(owned_team_id)
```

删除指定 Team。仅操作允许清理的 Team，并处理该 Team 的资源依赖。可再次查询该 ID 核实结果。

服务调用 `DELETE /pop/2026-08-20/teams/{teamID}`。返回类型为 `TeamDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

**实测**　同步及异步均删除自己的临时 Team，轮询详情最终得到 TeamNotFound 404。已受理删除的 Team 在清理期间可能仍显示 deleting。

## ApiKey

### `ApiKey.create`

```python
result = client.ApiKey.create(team_id=team_id, api_key_name="reports-reader")
```

创建新的长期 Team 凭据。妥善保存本次返回的 result.api_key.api_key_value，后续用 result.api_key.api_key_id 管理。到期时间使用 UTC RFC 3339，IP 黑白名单互斥。

服务调用 `POST /pop/2026-08-20/api-keys`。返回类型为 `ApiKeyCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_name` | `str` | 可省略 | JSON `apiKeyName` | Key 的显示名称 |
| `expire_time` | `str` | 可省略 | JSON `expireTime` | 凭据到期的 UTC 时间 |
| `team_id` | `str` | 可省略 | JSON `teamID` | Key 所属 Team，省略时采用账号默认 Team |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions]` | 可省略 | JSON `ipWhitelist` | 允许使用此 Key 的来源地址 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions]` | 可省略 | JSON `ipBlacklist` | 禁止使用此 Key 的来源地址 |
| `vpc_bindings` | `list[str] \| None` | 可省略 | JSON `vpcBindings` | 此 Key 允许的来源 VPC ID |

**实测**　已有凭据的正常用法和无 Key 时的默认行为均已验证。对一个确实没有 Key 的 Team，同步、异步默认调用都抛出 `PreviewTeamKeyError`，前后查询均为空。用户主动设置 `create_api_key_if_missing=True` 的自动创建，以及此处的显式创建，仍缺授权后的真实写入和使用验证。

### `ApiKey.list`

```python
rows = client.ApiKey.list(team_id=team_id, status="active", page_size=20).next_items()
```

查询指定 Team 中可见的 Key 摘要，读取 api_key_id、api_key_name、status。列表可能只返回掩码。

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

**实测**　同步及异步均在指定 Team 的非空页中读到既有 Key 的身份，并以独立详情核对同一条记录。列表中的掩码不能用于连接。

### `ApiKey.get_info`

```python
result = client.ApiKey.get_info(api_key_id)
```

返回指定 Key 的状态、Team、期限和来源限制。部署可能只返回掩码，调用者应使用已保存的明文。

服务调用 `GET /pop/2026-08-20/api-keys/{apiKeyID}`。返回类型为 `ApiKeyGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | path `apiKeyID` | API Key 的资源 ID |

**实测**　两种调用按列表返回的 Key ID 查询，核对了 Key ID 和 Team。对不存在的 ID，两种调用均收到 404 `ApiKeyNotFound`。此杭州账号可从详情取得已有 Key 的明文，SDK 使用它完成了 Sandbox 调用。其他服务部署可能仅返掩码。

### `ApiKey.update`

```python
result = client.ApiKey.update(owned_key_id, api_key_name="reports-reader-v2")
```

更名或变更状态、有效期和来源限制。IP 黑白名单按组更新。提交其中一个非 null 数组（含空数组）时，另一侧缺省或 null 会清空该侧。vpc_bindings 的 None 或缺省保留，空数组清空。empty_body=True 会专门发送空 JSON 对象，按合同清除全部来源限制。permissionPolicy 与 expectedPolicyVersion 仅有服务文字描述，此版本无这两个参数。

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

**实测**　尚缺真实云端更新及回读。已验证的 Key 查询使用既有凭据，未修改其状态、来源限制或有效期。

### `ApiKey.reset`

```python
result = client.ApiKey.reset(owned_key_id)
```

轮换凭据值，保留 Key ID 和来源限制。将返回的新明文交给使用该 Key 的调用方，避免把结果序列化到日志。

服务调用 `PUT /pop/2026-08-20/api-keys/{apiKeyID}/reset`。返回类型为 `ApiKeyResetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | path `apiKeyID` | API Key 的资源 ID |

**实测**　尚缺真实云端轮换，以及轮换后对新、旧凭据的分别验证。

### `ApiKey.delete`

```python
result = client.ApiKey.delete(owned_key_id)
```

删除指定 Key。依赖这把凭据的后续控制请求将失去该凭据提供的授权。

服务调用 `DELETE /pop/2026-08-20/api-keys/{apiKeyID}`。返回类型为 `ApiKeyDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | path `apiKeyID` | API Key 的资源 ID |

**实测**　尚缺真实删除和后续检查，包括按资源 ID 确认 Key 已删除，以及用旧凭据访问时被服务拒绝。

## Quota

### `Quota.get_info`

```python
result = client.Quota.get_info(tag_value=team_id)
```

查询指定 Team，分别通过 result.quota 和 result.usage 读取上限和实际用量。缺省字段以 UNSET 表示，显式 0 保留。

服务调用 `GET /pop/2026-08-20/quotas/tag`。返回类型为 `QuotaGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `tag_value` | `str` | 可省略 | query `tagValue` | 配额所属 Team 的 ID |

**实测**　对新建 Team 设置零配额后，两种调用都按 tag_value 读回该 Team 和 instance_count=0。未配置或已删除的配额返回 404。

### `Quota.list`

```python
rows = client.Quota.list(max_results=20).next_items()
```

按游标读取当前账号可见的配额配置。单项的 tag_value 标识配置所属 Team。

服务调用 `GET /pop/2026-08-20/quotas`。返回类型为 `CloudPaginator[QuotaInfo, QuotaPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |

**实测**　账号空页返回 200。给临时 Team 设置零配额后，同步及异步全页查询都找到了对应 tag_value，CPU、内存、实例数均为 0。

### `Quota.update`

```python
result = client.Quota.update(tag_value=owned_team_id, instance_count=instance_limit)
```

为选定 Team 设置配额并可独立读回。对 scaling_cpu_cores_per_minute 和四个并发配额，省略或 None 保留，正数设置，0 禁止相应新增操作，-1 恢复共享账号剩余额度。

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

**实测**　对本次新建 Team 将 cpu_cores、memory_gb 和 instance_count 设为 0，两个模式均收到 200，详情回读确认目标和实例数。列表补测确认三个值都是 0。

### `Quota.delete`

```python
result = client.Quota.delete(tag_value=owned_team_id)
```

移除该 Team 的专属配额配置。资源标识使用 tag_value，取该 Team 的 ID。

服务调用 `DELETE /pop/2026-08-20/quotas/tag`。返回类型为 `QuotaDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `tag_value` | `str` | 可省略 | query `tagValue` | 配额所属 Team 的 ID |

**实测**　两种调用分别删除临时 Team 的测试配额，响应 200，之后按该 tag_value 查询返回 404 ResourceQuotaNotFound。

## Volume

### `Volume.create`

```python
result = client.Volume.create(volume_name, team_id=team_id, oss_volume_config=oss_config, mount_config=mount_config)
```

用该 Team 内唯一的名称和相应后端配置创建卷。返回时用 result.volume.volume_id 取得 ID、用 status 查看状态。指定的 OSS Bucket、挂载角色及网络应属于允许使用的资源。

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

**实测**　12 月 3 日，在同地域私有 OSS Bucket 上，同步和异步创建都返回 201。卷 ID、Team、名称、存储类型和 OSS 配置均匹配。之前省略 OSS `endpoint` 的杭州用例返回 400，带同地域 `endpoint` 的用例成功。这里验证了卷配置的生命周期。

### `Volume.list`

```python
rows = client.Volume.list(team_id=team_id, volume_name=volume_name, max_results=20).next_items()
```

读取匹配的卷，核对记录的 team_id、volume_id、volume_name 和状态。storage_class 可按 OSS、AGENTIC_BUCKET、AGENTIC_FS 或 JUICE_FS 筛选。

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

**实测**　两种调用都在按 Team 和卷名筛选的非空页找到了同一卷 ID 并验证配置。紧跟创建时曾两次未查到，随后用有界轮询验证可见性。

### `Volume.get_info`

```python
result = client.Volume.get_info(volume_id, team_id=team_id)
```

通过 result.volume 查询卷详情和挂载配置。可确认 AVAILABLE、CREATING、DELETING 或 ERROR 等服务状态。

服务调用 `GET /pop/2026-08-20/volumes/{volumeID}`。返回类型为 `VolumeGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | path `volumeID` | 卷 ID |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |

**实测**　同步、异步都按真实卷 ID 读回名称、Team、OSS Bucket、路径、endpoint 和只读标志。

### `Volume.update`

```python
result = client.Volume.update(volume_id, team_id=team_id, oss_volume_config=oss_config)
```

修改已知卷的后端或挂载配置，按实际后端提供完整所需字段。可重新查询卷详情确认配置。此方法面向存储配置，文件内容通过已挂载实例访问。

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

**实测**　两种调用分别修改了本次 OSS 卷的 bucket_path，从 /input/ 改到 /output/，更新返回和独立详情都保留了正确的卷 ID、Bucket 与只读设置。未在实例中挂载该卷。

### `Volume.delete`

```python
result = client.Volume.delete(owned_volume_id, team_id=team_id)
```

提交删除指定卷的请求，随后按该 ID 核实资源状态。后端存储的生命周期取决于所选存储服务。

服务调用 `DELETE /pop/2026-08-20/volumes/{volumeID}`。返回类型为 `VolumeDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | path `volumeID` | 卷 ID |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |

**实测**　同步及异步删除均返回 200，再按卷 ID 查询得到 404 VolumeNotFound，按本次卷名和 Team 筛选也为空。测试用 Bucket 已独立删除。

## Snapshot

### `Snapshot.create`

```python
result = client.Snapshot.create(sandbox_id, team_id=team_id, name=snapshot_name)
```

请求从支持快照的运行中 micro-sandbox 创建快照。可以省略名称。读取 result.snapshot.snapshot_id，再查询状态确认快照就绪。

服务调用 `POST /pop/2026-08-20/snapshots`。返回类型为 `SnapshotCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | JSON `sandboxID` | 实例 ID |
| `team_id` | `str` | 必填 | JSON `teamID` | Team ID |
| `name` | `str` | 可省略 | JSON `name` | 资源名称 |
| `resource_tags` | `list[SnapshotCreateTagOptions]` | 可省略 | JSON `resourceTags` | 治理标签或用于过滤的标签键值对 |

**实测**　二代实例上同步、异步均返回 HTTP 201，回读核对了快照 ID、Team、源实例和名称。12 月 3 日的同步调用还等到了详情及过滤列表均显示 `Available`，删除后独立详情返回 404。preview 的 `Sandbox.create` 只接受模板 ID 作为创建来源。

### `Snapshot.list`

```python
rows = client.Snapshot.list(team_id=team_id, sandbox_id=sandbox_id, max_results=20).next_items()
```

分页查询该 Team 来自指定实例的快照。name 是查询后过滤，resource_group_id 需同时提供 team_id。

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

**实测**　同步及异步均用 Team、源实例和名称找到本次创建的快照，随后删除并确认列表为空。可用状态另在独立同步用例中确认。

### `Snapshot.get_info`

```python
result = client.Snapshot.get_info(snapshot_id, team_id=team_id)
```

读取 result.snapshot 的 snapshot_id、name、status 等服务实际字段。必须提供快照所属 Team。

服务调用 `GET /pop/2026-08-20/snapshots/{snapshotID}`。返回类型为 `SnapshotGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | path `snapshotID` | 快照 ID |
| `team_id` | `str` | 必填 | query `teamID` | 快照所属 Team，接口要求提供 |

**实测**　两种调用都按快照 ID 读回本次快照并核对源实例。另一次同步查询及列表均确认该快照达到 Available。

### `Snapshot.delete`

```python
result = client.Snapshot.delete(owned_snapshot_id, team_id=team_id)
```

删除指定 Team 的快照。仍有恢复实例占用时服务可返回 409。操作目标是快照。可查询快照详情确认删除。

服务调用 `DELETE /pop/2026-08-20/snapshots/{snapshotID}`。返回类型为 `SnapshotDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | path `snapshotID` | 快照 ID |
| `team_id` | `str` | 必填 | query `teamID` | 快照所属 Team，接口要求提供 |

**实测**　在两种调用中按本次创建的快照 ID 删除后，详情均返回 404，按 Team、源实例和名称查询列表均为空。

## TemplateCache

### `TemplateCache.create`

```python
result = client.TemplateCache.create(team_id=team_id, template_id=template_id)
```

请求为指定 Team 的模板创建缓存。读取 result.template_cache 或轮询详情。缓存准备是异步过程。

服务调用 `POST /pop/2026-08-20/template-caches`。返回类型为 `TemplateCacheCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 可省略 | JSON `teamID` | Team ID |
| `template_id` | `str` | 可省略 | JSON `templateID` | 模板 ID |

**实测**　在专用一代模板上同步、异步均返回 200，缓存从 creating 变为 ready。专用二代模板返回 400 InvalidParameter。

### `TemplateCache.list`

```python
rows = client.TemplateCache.list(team_id=team_id, max_results=20).next_items()
```

读取该 Team 的缓存记录，可按模板或状态筛选。杭州现行接口省略 team_id 会返回 InvalidParameter。

服务调用 `GET /pop/2026-08-20/template-caches`。返回类型为 `CloudPaginator[TemplateCacheInfo, TemplateCachePage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 可省略 | query `teamID` | 杭州现行服务要求提供 |
| `template_id` | `str` | 可省略 | query `templateID` | 模板 ID |
| `status` | `str` | 可省略 | query `status` | 筛选 InProgress、Success、Failed、Deleting、Evicted |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页条数，服务默认 20，最大 100 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |

**实测**　按 Team 获取分页。同步及异步都在一代专用模板上找到同模板和 Team 的缓存。杭州现行服务省略 team_id 可能返回 400。

### `TemplateCache.get_info`

```python
result = client.TemplateCache.get_info(template_id, team_id=team_id)
```

查看 result.template_cache.status、progress 和可用的 status_reason。区分模板不存在与模板存在但无缓存。

服务调用 `GET /pop/2026-08-20/template-caches/{templateID}`。返回类型为 `TemplateCacheGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 可省略 | query `teamID` | 模板所属 Team，按当前地域的要求提供 |

**实测**　在专用一代模板上，同步、异步均核对 Team 和模板 ID，详情轮询达到 `ready`，列表也显示 `ready`。早先还观察到构建期间的 `creating`。

### `TemplateCache.delete`

```python
result = client.TemplateCache.delete(owned_template_id, team_id=team_id)
```

删除该 Team 指定模板的缓存。模板与缓存是分别管理的资源。

服务调用 `DELETE /pop/2026-08-20/template-caches/{templateID}`。返回类型为 `TemplateCacheDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |

**实测**　同步、异步分别删除一代模板已就绪的缓存。详情返回 404，同模板缓存列表为空。

## WarmPool

### `WarmPool.create`

```python
result = client.WarmPool.create(template_id, team_id=team_id, capacity_policy={"min_ready_sandboxes": 0})
```

为该 Team 的模板创建预热池配置。基础目标为 0 时可用作无常驻容量的示例。需要预热实例时配置目标容量并查询实际就绪数。

服务调用 `POST /pop/2026-08-20/teams/{teamID}/warmPools`。返回类型为 `WarmPoolCreateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | JSON `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | JSON `capacityPolicy` | 基础就绪容量及可选定时规则 |

**实测**　杭州专用二代 Linux 模板在同步和异步均返回 HTTP 200，响应中的 Team 与模板匹配。以 `min_ready_sandboxes=0` 创建后，通过详情独立读到初始配置。早期一代模板返回过 400，另一次二代调用返回过 `403 WarmPoolNotEnabled`。

### `WarmPool.list`

```python
rows = client.WarmPool.list(team_id=team_id, max_results=20).next_items()
```

列出该 Team 的预热池配置。每项含服务返回的 template_id、capacity_policy 等字段。

服务调用 `GET /pop/2026-08-20/teams/{teamID}/warmPools`。返回类型为 `CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |

**实测**　同步、异步均从实际分页结果找到刚创建的池，条目的 Team、模板 ID 和初始保底容量 0 一致。池删除后，遍历该 Team 的分页结果均没有对应模板。

### `WarmPool.get_info`

```python
result = client.WarmPool.get_info(template_id, team_id=team_id)
```

通过 result.warm_pool 读取指定模板的预热池、容量配置和服务返回的就绪实例数。

服务调用 `GET /pop/2026-08-20/teams/{teamID}/warmPools/{templateID}`。返回类型为 `WarmPoolGetResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

**实测**　从二代模板的池详情分别读到了创建时的容量 0 和更新后的容量 1。同步和异步均观察到 `target_capacity == 1` 与 `ready == 1`。删除后，同一详情查询为 `404 WarmPoolNotFound`。

### `WarmPool.update`

```python
result = client.WarmPool.update(owned_template_id, team_id=team_id, capacity_policy=capacity_policy)
```

更新目标容量与可选定时规则。查询详情核实策略，实际就绪数量可能稍后变化。

服务调用 `PUT /pop/2026-08-20/teams/{teamID}/warmPools/{templateID}`。返回类型为 `WarmPoolUpdateResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |
| `capacity_policy` | `WarmPoolCapacityPolicyOptions` | 必填 | JSON `capacityPolicy` | 基础就绪容量及可选定时规则 |

**实测**　同步和异步均把专用池的 `min_ready_sandboxes` 从 0 改为 1，更新返回 HTTP 200。轮询详情先核对配置值，再确认目标容量和实际就绪数都为 1。

### `WarmPool.delete`

```python
result = client.WarmPool.delete(owned_template_id, team_id=team_id)
```

服务合同的 HTTP 202 表示已受理异步删除。可用详情或列表确认删除完成。

服务调用 `DELETE /pop/2026-08-20/teams/{teamID}/warmPools/{templateID}`。返回类型为 `WarmPoolDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `template_id` | `str` | 必填 | path `templateID` | 模板 ID |
| `team_id` | `str` | 必填 | path `teamID` | Team ID |

**实测**　同步和异步均收到 HTTP 202。对同一 Team、同一模板轮询后，详情返回 `404 WarmPoolNotFound`，完整分页列表也不再包含这个池。

## Sandbox 数据方法

下表中的 `sb` 是已连接的 `Sandbox` 或 `AsyncSandbox`。异步实例在调用远端方法时使用 `await`。`get_host`、`download_url`、`upload_url` 在两种实例上都直接返回字符串。使用签名 URL 时，请求还需满足目标实例的访问策略。

从开发工作台访问杭州 `base` 模板的 envd 0.5.2 时，前台命令和文件传输均取得了结果，后台进程和 PTY 的流连接曾超时或断开。终端示例在工作台等待首个事件时超时，未取得可继续输入或重连的句柄。同一业务函数从杭州实例通过公网 TLS 访问 envd 时，终端写出了 `order-0042` 并触发目录事件，工作台随后读到了完整文件。下表给出随各自测试条件观察到的效果。同一方法的工作站与杭州同地域调用分别列入逐方法记录。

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

| 方法及参数 | 调用示例 | 返回值与使用条件 |
| --- | --- | --- |
| `sb.is_running`<br>`(request_timeout=None)` | `sb.is_running()` | 访问 envd 的 `/health`。带实例令牌请求健康实例时返回 `True`。控制服务已接受 `connect` 或网络更新后，健康检查仍可能遇到连接错误。 <a id="sb-is_running"></a> |
| `sb.download_url`<br>`(path, user=None, use_signature_expiration=None)` | `sb.download_url(path, use_signature_expiration=60)` | 在本地生成下载 URL。杭州 envd 0.5.2、0.6.1 的受保护实例仅带签名时返回 403，同时提交同一实例的 `X-Access-Token` 后下载返回 200，字节与原件一致。 <a id="sb-download_url"></a> |
| `sb.upload_url`<br>`(path, user=None, use_signature_expiration=None)` | `sb.upload_url(path, use_signature_expiration=60)` | 在本地生成上传 URL。受保护实例对仅带签名的 multipart POST 返回 403，目标文件未创建。同时提交实例的 `X-Access-Token` 后，0.5.2 曾返回 201，0.6.1 返回 200，均可读回原字节。 <a id="sb-upload_url"></a> |
| `sb.get_host`<br>`(port)` | `sb.get_host(49983)` | 返回主机名。以 HTTPS 和实例令牌请求该主机的 envd `/health`，杭州 0.5.2 返回 200，二代 0.6.1 返回 204。两者的 `is_running()` 均能返回 `True`。受保护且已就绪的 8080 测试服务匿名访问返回 403，携带该实例独立的业务流量令牌后返回 200 及预期内容。另一次对临时端口的请求带有效令牌仍返回 502。 <a id="sb-get_host"></a> |
| `sb.commands.list`<br>`(request_timeout=None)` | `sb.commands.list()` | 返回包含所启动进程的 `ProcessInfo` 列表，可从条目取得 PID、命令和参数。 <a id="sb-commands-list"></a> |
| `sb.commands.kill`<br>`(pid, request_timeout=None)` | `sb.commands.kill(pid)` | 终止指定 PID 的进程。终止成功时返回 `True`，之后在进程列表中已查不到该 PID。 <a id="sb-commands-kill"></a> |
| `sb.commands.send_stdin`<br>`(pid, data, request_timeout=None)` | `sb.commands.send_stdin(pid, "method-7\n")` | 向以 `stdin=True` 启动的后台进程写入内容。示例接收进程为输入添加 `pid-` 前缀，输出 `pid-method-7` 并以 0 退出。 <a id="sb-commands-send_stdin"></a> |
| `sb.commands.close_stdin`<br>`(pid, request_timeout=None)` | `sb.commands.close_stdin(pid)` | 关闭指定进程的标准输入。远端 `cat` 收到 EOF 后退出，后续命令输出的 `received-eof` 可从句柄读取。 <a id="sb-commands-close_stdin"></a> |
| `sb.commands.run`<br>`(cmd, background=None, envs=None, user=None, cwd=None, on_stdout=None, on_stderr=None, stdin=None, timeout=60, request_timeout=None)` | `sb.commands.run("printf ready")` | 前台调用返回 `CommandResult`。示例输出 `ready`，退出码为 0。标准输出和错误输出进入各自的回调，非零退出抛出保留输出和退出码的 `CommandExitException`。后台调用返回进程句柄。 <a id="sb-commands-run"></a> |
| `sb.commands.connect`<br>同步 `(pid, timeout=60, request_timeout=None)`<br>异步 `(pid, timeout=60, request_timeout=None, on_stdout=None, on_stderr=None)` | `sb.commands.connect(pid)` | 重新连接还在运行的命令，返回的句柄沿用原 PID。重连后的进程收到输入 `10`，输出 `reattached-10`。 <a id="sb-commands-connect"></a> |
| `sb.pty.kill`<br>`(pid, request_timeout=None)` | `sb.pty.kill(pid)` | 终止指定终端进程。成功时返回 `True`，随后可用 `commands.list()` 确认该 PID 已消失。 <a id="sb-pty-kill"></a> |
| `sb.pty.send_stdin`<br>`(pid, data, request_timeout=None)` | `sb.pty.send_stdin(pid, command_bytes)` | 将命令字节发送给终端。例如发送打印命令后，输出回调收到了 `reply-012`，命令退出码为 0。 <a id="sb-pty-send_stdin"></a> |
| `sb.pty.create`<br>同步 `(size, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)`<br>异步 `(size, on_data, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)` | `sb.pty.create(PtySize(rows=28, cols=82))` | 返回带 PID 的终端句柄。在杭州同地域公网连接上，示例创建的终端执行 `stty size` 输出 `28 82`。从工作台访问时也出现过等待首事件超时。 <a id="sb-pty-create"></a> |
| `sb.pty.connect`<br>同步 `(pid, timeout=60, request_timeout=None)`<br>异步 `(pid, on_data, timeout=60, request_timeout=None)` | `sb.pty.connect(pid)` | 连接运行中的终端，保留原 PID，还可接收后续输出及退出状态。重连后执行的命令曾输出 `connection-014`。异步形式须提供 `on_data`。 <a id="sb-pty-connect"></a> |
| `sb.pty.resize`<br>`(pid, size, request_timeout=None)` | `sb.pty.resize(pid, PtySize(rows=37, cols=97))` | 调整正在运行的终端。示例调用后，终端内 `stty size` 输出 `37 97`。 <a id="sb-pty-resize"></a> |
| `sb.files.read`<br>`(path, format='text', user=None, request_timeout=None, gzip=False, stream_idle_timeout=None)` | `sb.files.read(path, format="bytes")` | 示例返回 `bytearray`，包括原文件中的 NUL 和 `0xff`。envd 0.6.1 接受 `gzip=True`，实际下载响应也可以使用 `identity` 编码并返回原始字节。 <a id="sb-files-read"></a> |
| `sb.files.write`<br>`(path, data, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)` | `sb.files.write(path, payload)` | 返回带文件名和实例内路径的 `WriteInfo`。杭州二代 Linux 的 envd 0.6.1 支持同步和异步的 octet-stream、gzip 上传，另一个客户端能读回相同字节。普通 `str` 会按文本写入，传入的文件对象应保持打开直至调用完成。 <a id="sb-files-write"></a> |
| `sb.files.write_files`<br>`(files, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)` | `sb.files.write_files([{"path": p, "data": b"x"}])` | 返回各文件的 `WriteInfo`。杭州 envd 0.5.2 的 multipart 和 0.6.1 的 octet-stream、gzip 均有批量写入并回读的结果。一个文件收到 500 时，调用会抛出 `SandboxException`，同批已返回 200 的文件仍可读回。 <a id="sb-files-write_files"></a> |
| `sb.files.list`<br>`(path, depth=1, user=None, request_timeout=None)` | `sb.files.list(path, depth=2)` | 返回目录条目。`depth=2` 时，可同时读到子目录及其下文件，条目类型分别为 `DIR` 和 `FILE`。 <a id="sb-files-list"></a> |
| `sb.files.exists`<br>`(path, user=None, request_timeout=None)` | `sb.files.exists(path)` | 返回布尔值。对尚未写入的路径返回 `False`，该文件写入后返回 `True`。 <a id="sb-files-exists"></a> |
| `sb.files.get_info`<br>`(path, user=None, request_timeout=None)` | `sb.files.get_info(path)` | 返回指定路径的 `EntryInfo`，可读其名称、路径、类型和字节数。例如写入 `b"7 bytes"` 后得到 `size=7` 和 `FileType.FILE`。 <a id="sb-files-get_info"></a> |
| `sb.files.remove`<br>`(path, user=None, request_timeout=None)` | `sb.files.remove(path)` | 成功返回 `None`，随后查询原路径会发现文件已消失。 <a id="sb-files-remove"></a> |
| `sb.files.rename`<br>`(old_path, new_path, user=None, request_timeout=None)` | `sb.files.rename(old_path, new_path)` | 返回目的条目。移动后可从新路径读回相同内容，原路径消失。 <a id="sb-files-rename"></a> |
| `sb.files.make_dir`<br>`(path, user=None, request_timeout=None)` | `sb.files.make_dir(path)` | 创建目录并返回布尔值。杭州 envd 0.5.2 首次和重复创建同一目录均返回 `True`。0.6.1 的同步和异步调用首次均返回 `True`、再次均返回 `False`。需要确认目录已存在时可用 `files.get_info(path)` 查看条目类型。 <a id="sb-files-make_dir"></a> |
| `sb.files.watch_dir`<br>同步 `(path, user=None, request_timeout=None, recursive=False, include_entry=False, allow_network_mounts=False)`<br>异步 `(path, on_event, on_exit=None, user=None, request_timeout=None, timeout=60, recursive=False, include_entry=False, allow_network_mounts=False)` | 同步 `sb.files.watch_dir(path)`。异步 `await sb.files.watch_dir(path, on_event=callback)` | 同步通过句柄轮询，异步通过 `on_event` 接收事件。杭州同地域的 0.5.2 和 0.6.1 上，两种模式都收到了这次写入对应文件名的 CREATE 或 WRITE 事件。工作台的异步监听曾超时，同地域也曾在写入后约 7 秒内未收到匹配事件。在同样的等待窗口内，其他首写和覆盖写入都收到事件并读回了对应内容。等待产物超时时，可按目标路径核对文件。 <a id="sb-files-watch_dir"></a> |

`files.read` 的 `format` 可为 `"text"`、`"bytes"`、`"stream"`，分别返回 `str`、`bytearray` 或读取流。`stream_idle_timeout` 只在异步流式读取中生效，同步流使用传输层的空闲超时。envd 0.5.2 的文件上传使用未压缩的 multipart。从 0.5.7 起，上传可选 gzip 或 octet-stream。异步批量 octet-stream 上传并发写入，某一项报错后其余上传可能仍在进行，可按各目标路径核对结果。

文件写入的非空 `metadata` 要求 envd 至少为 0.6.2。在 0.6.1，单文件及批量写入都会在上传前抛出 `TemplateException`。阿里云极速版的兼容说明将文件自定义元数据列为未支持，普通写入可省略它。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

目录监听启用 `recursive` 要求 envd 至少为 0.1.4。`include_entry` 和 `allow_network_mounts` 分别要求至少 0.6.3 和 0.6.4，在 0.6.1 启用其中任一项都会在监听前抛出 `TemplateException`。更高版本的阿里云 envd 是否能返回条目信息或网络挂载事件，仍待确认。

## 数据对象、分页与本地辅助方法

进程、终端、目录监听和下载流的句柄来自相应的实例调用。同步命令在 `handle.wait(...)` 中设置输出回调，异步命令在创建或连接时设置回调，再调用 `await handle.wait()`。PTY 句柄沿用命令句柄类型，直接调用其 `send_stdin()`、`close_stdin()` 会在本地抛出 `SandboxException`。向终端输入字节请使用 `sb.pty.send_stdin(pid, data)`。

模板配方、`FileContent`、`WriteInfo.from_dict` 和 `CurrentSandboxConnection.from_response` 均在本地执行。配方的 `image`、`username`、`password`、`start_cmd` 为字符串。`run_cmd` 的 `command` 接受字符串或字符串列表，`ready_cmd` 接受字符串或 E2B 的 `ReadyCmd`，`workdir` 接受字符串或 `pathlib.Path`。本地文件的 `file_path` 接受字符串或 `Path`，`base64_data` 接受字符串或字节。`encoding` 省略时返回字节，传编码名时返回文本。分页器的 `api_headers` 是可选的字符串键值字典，异步取页用 `await pages.next_items()`。

| 方法及参数 | 调用示例 | 返回值与使用条件 |
| --- | --- | --- |
| `CommandHandle.disconnect`<br>`()` | `handle.disconnect()` | 停止接收当前输出流。断开连接后，运行中的命令仍可在远端进程列表中查到。 <a id="commandhandle-disconnect"></a> |
| `CommandHandle.wait`<br>同步 `(on_pty=None, on_stdout=None, on_stderr=None)`<br>异步 `()` | `handle.wait()` | 等待进程结束并返回 `CommandResult`。后台命令 `printf waiter` 的 `stdout` 和输出回调均收到 `waiter`，`exit_code` 为 0。 <a id="commandhandle-wait"></a> |
| `CommandHandle.kill`<br>`()` | `handle.kill()` | 终止句柄对应的进程。成功时返回 `True`，该 PID 随后从进程列表消失。 <a id="commandhandle-kill"></a> |
| `CommandHandle.send_stdin`<br>`(data, request_timeout=None)` | `handle.send_stdin(b"04\n")` | 向命令句柄发送字节，成功返回 `None`。示例接收进程为输入添加 `handle-` 前缀，输出 `handle-04`。 <a id="commandhandle-send_stdin"></a> |
| `CommandHandle.close_stdin`<br>`(request_timeout=None)` | `handle.close_stdin()` | 向命令进程发送 EOF，成功返回 `None`。当远端程序在 EOF 后打印 `handle-eof`，仍能从 `handle.wait()` 取回这段输出。envd 至少须为 0.5.2。 <a id="commandhandle-close_stdin"></a> |
| `WatchHandle.stop`<br>同步 `(request_timeout=None)`<br>异步 `()` | `watcher.stop()` | 停止目录监听。同步句柄停止后再轮询会抛 `SandboxException`，正常停止异步监听时 `on_exit` 接收 `None`。 <a id="watchhandle-stop"></a> |
| `WatchHandle.get_new_events`<br>`(request_timeout=None)` | `watcher.get_new_events()` | 同步句柄返回监听到的文件系统事件。异步句柄通过创建监听时传入的 `on_event` 回调交付事件。 <a id="watchhandle-get_new_events"></a> |
| `FileStreamReader.close`<br>`()` | `stream.close()` | 关闭同步读取流，释放 HTTP 响应。可重复调用。关闭后无法读取剩余字节。 <a id="filestreamreader-close"></a> |
| `AsyncFileStreamReader.aclose`<br>`()` | `await stream.aclose()` | 异步关闭读取流并释放 HTTP 响应。可重复调用。关闭后无法读取剩余字节。 <a id="asyncfilestreamreader-aclose"></a> |
| `WriteInfo.from_dict`<br>`(payload)` | `WriteInfo.from_dict({"name":"a", "path":"/a", "type":"file"})` | 在本地将字典转换成 `WriteInfo`。示例返回路径 `/a`、名称 `a` 和文件类型，缺少 `path` 时抛 `KeyError`。 <a id="writeinfo-from_dict"></a> |
| `CloudPaginator.next_items`<br>`(*, request_timeout=None, api_headers=None)` | `pages.next_items()` | 向服务请求下一页并返回条目列表。本次按名称查询新建 Team 时，两种模式都从页中取得了相同条件下各自创建的团队；按模板遍历预热池列表也找到了匹配条目。用 `has_next` 判断是否还有下一页，最近一次结果在 `last_result`。 <a id="cloudpaginator-next_items"></a> |
| `Template.from_image`<br>`(image, username=None, password=None)` | `client.Template().from_image("repo/image")` | 本地生成镜像配方。访问私有镜像时 `username` 与 `password` 应成对提供。preview 调用 `Template.create` 提交配方会在发请求前抛 `PreviewUnsupportedError`。 <a id="template-from_image"></a> |
| `TemplateRecipe.run_cmd`<br>`(command, user=None)` | `recipe.run_cmd(["one", "two"], user="worker")` | 按顺序加入 `RUN` 步骤。示例将命令合为 `one && two`，执行用户为 `worker`。 <a id="templaterecipe-run_cmd"></a> |
| `TemplateRecipe.set_user`<br>`(user)` | `recipe.set_user("app")` | 加入 `USER` 步骤，示例将用户设为 `app`。 <a id="templaterecipe-set_user"></a> |
| `TemplateRecipe.set_workdir`<br>`(workdir)` | `recipe.set_workdir("/opt/app")` | 加入 `WORKDIR` 步骤，示例的工作目录为 `/opt/app`。 <a id="templaterecipe-set_workdir"></a> |
| `TemplateRecipe.set_envs`<br>`(envs)` | `recipe.set_envs({"A":"1","B":"2"})` | 加入 `ENV` 步骤，保留输入键值及顺序。空字典不会增加步骤。 <a id="templaterecipe-set_envs"></a> |
| `TemplateRecipe.set_start_cmd`<br>`(start_cmd, ready_cmd)` | `recipe.set_start_cmd("serve", "check")` | 设置启动命令和就绪命令，返回保留当前配方内容的 `FinalTemplateRecipe`。 <a id="templaterecipe-set_start_cmd"></a> |
| `TemplateRecipe.set_ready_cmd`<br>`(ready_cmd)` | `recipe.set_ready_cmd("check")` | 设置就绪命令并返回 `FinalTemplateRecipe`。后续修改原配方时，此前取得的结果仍保留原值。 <a id="templaterecipe-set_ready_cmd"></a> |
| `FileContent.from_path`<br>`(file_path, *, encoding=None)` | `FileContent.from_path(path, encoding="ascii")` | 从本机文件读取 `bytes`。指定 `encoding` 时按该编码返回 `str`，保留原换行。 <a id="filecontent-from_path"></a> |
| `FileContent.from_base64`<br>`(base64_data, *, encoding=None)` | `FileContent.from_base64("QQA=")` | 示例将标准 Base64 解码为 `b"A\x00"`，传 `encoding` 可继续解码成文本。Base64 无效或字节不符合指定编码时，在本地抛出异常。 <a id="filecontent-from_base64"></a> |
| `FileContent.open`<br>`(file_path)` | `with FileContent.open(path) as source: ...` | 在上下文内打开本地二进制文件，可将文件对象直接传给 `files.write`，待上传结束后退出上下文关闭文件。 <a id="filecontent-open"></a> |
| `CurrentSandboxConnection.from_response`<br>`(response)` | `CurrentSandboxConnection.from_response(current_response)` | 从现行创建、连接或包含完整字段的详情响应读取实例 ID、域名、envd 版本及实例令牌，输入可为响应 JSON 或相应的 E2B 响应模型。该转换在本地完成，可用所得对象绑定相应实例。 <a id="currentsandboxconnection-from_response"></a> |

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
