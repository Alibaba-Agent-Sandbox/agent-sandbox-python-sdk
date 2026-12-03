# 0.0.1-preview 方法手册与杭州实测结果

本手册适用于 Python 包 `0.0.1rc0`。每项列出参数、用法、结果和已知限制。云端观察来自 2026 年 12 月 2 日和 3 日的杭州极速版，数据客户端为 E2B 2.51.0。具体输入、模板、身份和访问位置见各方法。部分操作仅取得错误响应或尚缺正向用例。

| 找到需要的方法 | 适用范围 |
| --- | --- |
| [Sandbox](#sandbox)、[Template](#template) | 实例生命周期、模板控制入口及 preview 限制 |
| [Team](#team)、[ApiKey](#apikey)、[Quota](#quota)、[CustomDomain](#customdomain) | 组织、凭据、配额、自定义域名和证书 |
| [Volume](#volume)、[Snapshot](#snapshot)、[TemplateCache](#templatecache)、[WarmPool](#warmpool) | 存储卷、快照、模板缓存、预热池 |
| [Metrics](#metrics)、[ResourceUsage](#resourceusage) | 指标及按时间窗口查询用量 |
| [Sandbox 数据方法](#sandbox-数据方法)、[数据对象与本地辅助方法](#数据对象分页与本地辅助方法) | 命令、文件、PTY、返回的原生句柄及本地转换 |
| [嵌套输入字段](#嵌套输入字段) | 配置字典、枚举和业务字段的类型 |

## 控制调用约定

本页按资源列出同步方法。异步使用 `client.AsyncTeam`、`client.AsyncSandbox` 等入口，业务字段与同步方法同名。以团队为例，同步详情用 `client.Team.get_info(team_id)`，异步详情用 `await client.AsyncTeam.get_info(team_id)`。云资源的 `list()` 在两种模式下都立即返回分页器，读取一页分别用 `pages.next_items()`、`await pages.next_items()`。实例内的 `files.list()` 和 `commands.list()` 直接返回列表，异步调用时使用 `await`。

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
```

所选地域的原生 POP 操作使用 RAM 凭据链。preview 的七个 Sandbox 控制方法使用指定 Team 的 API Key，可配置 `api_key` 与 `api_key_team_id`，或通过 RAM 查找该 Team 下唯一可复用的现有 Key。示例中的 `team_id`、`template_id` 等变量取自你有权使用的真实资源，`owned_*` 指允许本次修改或删除的对象。列表方法可以在 `while pages.has_next` 中继续取页，分页器在 `last_result` 中保留最近一次响应。

12 月 3 日在杭州运行了资源清单示例的全部查询，包括 Team、Key、域名、配额、卷、快照、模板缓存、预热池、指标、用量和实例。结果反映所选身份可见的资源。对没有配额配置的 Team，示例把服务返回的 `404 ResourceQuotaNotFound` 显示为“没有配额配置”，其他错误继续抛出。[资源清单示例](../examples/README.md)

各表的“必填”指 Python 签名要求。可用表中的参数名传入全部业务字段，示例另展示可按位置传入的资源标识。可选业务字段默认 `UNSET`，表示省略，只有类型含 `None` 的输入接受显式空值。`ApiKey.update` 的辅助参数 `empty_body` 默认为 `False`。服务可按运行时、Team 和参数组合要求提供更多字段。每个控制方法还接受两个仅限关键字的参数。

| 参数 | 行为 |
| --- | --- |
| `request_timeout: float \| None = None` | 覆盖本次控制请求的 HTTP 超时，单位为秒。`None` 继承客户端配置，`0` 禁用 HTTP 超时。写入超时后请按资源身份核对是否已生效。 |
| `api_headers: dict[str, str] \| None = None` | 为本次控制请求提供额外请求头。`None` 继承客户端配置，传入字典会替换客户端配置的额外请求头。SDK 按所用服务生成鉴权和路由头。 |

“服务输入”标明 HTTP 字段所在位置。SDK 将 Python 参数序列化为相应的 path、query 或 JSON 根字段。原生 POP 列表／字典查询按各接口编码。子对象的 Python 字段见嵌套输入字段表。下文的“用途”描述方法的预期业务语义，“实测”记录实际结果。

证书输入可按下例构造。已有标准 Base64 编码的 PEM 时用 `FileContent.from_base64(encoded, encoding="ascii")`。普通字符串传给证书字段时保留其文本内容。

```python
from agent_sandbox_sdk import FileContent

pem = {
    "cert_name": cert_name,
    "certificate": FileContent.from_path(chain_path, encoding="ascii"),
    "private_key": FileContent.from_path(key_path, encoding="ascii"),
}
```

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

**实测**　同步、异步都在 `running` 筛选页找到了新实例。12 月 3 日删除各自的 `base` 实例后，两种调用都在首次分页查询 `state=["terminated"]` 时找到了对应记录，独立详情查询均为 404。此前一次同步列表在查询窗口内未见该记录。列表可见时间与详情不同。`template_id` 筛选在 preview 本地拒绝。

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

**实测**　同步、异步单独修改 `timeout` 后均返回 204，详情回读确认新期限。12 月 3 日在杭州 `base` 实例内访问同一 HTTPS 地址，同步和异步两组都观察到开启出网时返回 200，关闭 `allow_internet_access` 后连续两次请求超时，还原后再次返回 200。该结果覆盖此模板访问该地址时的出网总开关。域名列表和 HTTP 变换规则仍需用相应业务请求验证。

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

**实测**　杭州验证使用了既有 Team Key。创建新 Key、回读其 Team 归属并用新凭据发起 Sandbox 调用的流程尚缺真实云验收。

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

**实测**　两种调用按列表返回的 Key ID 查询，核对了 Key ID 和 Team。此杭州账号可从详情取得已有 Key 的明文，SDK 使用它完成了 Sandbox 调用。其他服务部署可能仅返掩码。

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

## CustomDomain

### `CustomDomain.create`

```python
info = client.CustomDomain.create(domain_name=domain_name, cert_config=pem)
```

为可管理的域名配置 HTTPS，info.domain_name 标识域名。`pem` 包含证书名称、完整 PEM 证书链及匹配的 PEM 私钥。可另传 TLS 配置。业务访问还需要匹配的证书与 DNS。

服务调用 `POST /pop/2026-08-20/custom-domains`。返回类型为 `CustomDomainInfo`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `domain_name` | `str` | 可省略 | JSON `domainName` | 拥有或获授权的自定义域名 |
| `description` | `str` | 可省略 | JSON `description` | 资源描述 |
| `cert_config` | `CustomDomainCertConfig` | 可省略 | JSON `certConfig` | 域名证书与私钥的 PEM 配置 |
| `tls_config` | `CustomDomainTlsConfig` | 可省略 | JSON `tlsConfig` | 访问自定义域名的 TLS 配置 |

**实测**　未执行正向云写入。新建绑定并通过该域名实际访问需要获准绑定的测试域名、DNS 和匹配证书。本地 PEM 和 Base64 转换另见文件辅助方法。

### `CustomDomain.get_info`

```python
info = client.CustomDomain.get_info(domain_name)
```

返回该域名的配置，可读取 description、cert_config、tls_config 中实际提供的字段。

服务调用 `GET /pop/2026-08-20/custom-domains/{domainName}`。返回类型为 `CustomDomainInfo`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | path `domainName` | 拥有或获授权的自定义域名 |

**实测**　查询不存在的域名，同步和异步都收到云端 404。现有测试账号未提供可核对的域名正向对象。

### `CustomDomain.list`

```python
rows = client.CustomDomain.list(max_results=20).next_items()
```

读取当前账号的自定义域名列表，每项是 CustomDomainInfo。不要记录包含凭据的证书配置。

服务调用 `GET /pop/2026-08-20/custom-domains`。返回类型为 `CloudPaginator[CustomDomainInfo, CustomDomainPage]`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `max_results` | `int` | 可省略 | query `maxResults` | 每页最多返回的记录数 |
| `next_token` | `str` | 可省略 | query `nextToken` | 从上一页取得的游标 |

**实测**　同步及异步都取得 200 的空页。未验证非空页中证书、域名和 TLS 配置的投影。

### `CustomDomain.update`

```python
info = client.CustomDomain.update(domain_name, cert_config=pem)
```

替换该域名的证书配置。传入要生效的证书名称、完整证书链和私钥。`description` 可单独更新，`tls_config` 提交时也会整体替换。更新注册信息与真实 TLS 访问应分别检查。

服务调用 `PUT /pop/2026-08-20/custom-domains/{domainName}`。返回类型为 `CustomDomainInfo`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | path `domainName` | 拥有或获授权的自定义域名 |
| `description` | `str` | 可省略 | JSON `description` | 资源描述 |
| `cert_config` | `CustomDomainCertConfig` | 可省略 | JSON `certConfig` | 域名证书与私钥的 PEM 配置 |
| `tls_config` | `CustomDomainTlsConfig` | 可省略 | JSON `tlsConfig` | 访问自定义域名的 TLS 配置 |

**实测**　未执行正向云写入。更新证书或 TLS 配置并核对服务响应需要获准绑定的测试域名、DNS 和匹配证书。本地 PEM 和 Base64 转换另见文件辅助方法。

### `CustomDomain.delete`

```python
result = client.CustomDomain.delete(owned_domain)
```

删除 SDK 服务中的域名绑定。外部 DNS 记录按实际归属另行管理。

服务调用 `DELETE /pop/2026-08-20/custom-domains/{domainName}`。返回类型为 `CustomDomainDeleteResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | path `domainName` | 拥有或获授权的自定义域名 |

**实测**　未执行正向云写入。解绑并独立确认移除需要获准绑定的测试域名、DNS 和匹配证书。本地 PEM 和 Base64 转换另见文件辅助方法。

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

**实测**　在一代专用模板上两种调用均按 Team 和模板 ID 读到本次缓存，初次查询显示 creating，后续轮询显示 ready。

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

**实测**　一代专用模板返回 400 InvalidParameter。二代专用模板容量设为 0 时，同步和异步均返回 403 WarmPoolNotEnabled。此账号未能创建实际池。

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

**实测**　两种调用都读到 HTTP 200 空页。账号未开通预热池，仍缺含真实池条目和容量的列表。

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

**实测**　在没有本次池的模板上两种调用均收到 404 WarmPoolNotFound。仍缺一个已开通账号中真实存在的池来核对容量及状态。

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

**实测**　对本轮已确认不存在池的测试模板，同步和异步更新均收到 404 WarmPoolNotFound。需要开通预热池并创建专用池后才能验证容量调整的实际效果。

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

**实测**　对本轮已确认不存在池的测试模板，同步和异步删除均收到 404 WarmPoolNotFound。可用池的删除及其异步收敛尚待开通账号验证。

## Metrics

### `Metrics.get_info`

```python
result = client.Metrics.get_info(team_id=team_id, metric_names=["sandboxCount"], period=60)
```

读 result.metric_data.results 中的序列、时间戳和值。period 以秒计，可选 60、300、900、1800、3600、86400。未给时间查当前时点。区间需同时传入 UTC 的 start_time、end_time，最多 7 天。

服务调用 `GET /pop/2026-08-20/metrics`。返回类型为 `MetricDataQueryResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |
| `template_id` | `str` | 可省略 | query `templateID` | 模板 ID |
| `sandbox_plan` | `str` | 可省略 | query `sandboxPlan` | 按实例套餐筛选 |
| `group_by` | `list[str]` | 可省略 | query `groupBy` | 统计分组字段，使用服务定义的维度名称 |
| `metric_names` | `list[str]` | 必填 | query `metricNames` | 指标列表，1 至 16 个不同名称 |
| `sandbox_id` | `str` | 可省略 | query `sandboxID` | 查询单实例指标时同时传 team_id 和 template_id |
| `period` | `int` | 必填 | query `period` | 指标采样间隔，秒 |
| `time` | `str` | 可省略 | query `time` | 单一查询时刻，使用 UTC |
| `start_time` | `str` | 可省略 | query `startTime` | 查询窗口开始时间，含此时刻 |
| `end_time` | `str` | 可省略 | query `endTime` | 查询窗口结束时间，不含此时刻 |

**实测**　12 月 3 日在杭州查询指定 Team 最近 7 天的 `sandboxCount`，以 `group_by=["teamID"]` 分组，`period=60` 秒。同步、异步均读到与该 Team 匹配的时间序列，单位为 `Count`，包含非零采样值。返回的时间戳按序排列，位于请求的 UTC 时间窗内且对齐到分钟。可从 `result.metric_data.results` 遍历每个指标的 `series`，再读取 `points` 中的 `timestamp` 和 `value`。

## ResourceUsage

### `ResourceUsage.get_info`

```python
result = client.ResourceUsage.get_info(team_id=team_id, usage_names=["activeVCPU"], start_time=start_utc, end_time=end_utc, granularity="Hour")
```

返回 result.resource_usage.groups 等用量数据。开始与结束用 UTC 整点字符串，起点含、终点不含，最长 7 天。granularity 可为 All、Hour 或 Day。

服务调用 `GET /pop/2026-08-20/resource-usage`。返回类型为 `ResourceUsageQueryResult`。

| Python 参数 | 输入类型 | 传参 | 服务输入 | 用途 |
| --- | --- | --- | --- | --- |
| `team_id` | `str` | 可省略 | query `teamID` | Team ID |
| `template_id` | `str` | 可省略 | query `templateID` | 模板 ID |
| `snapshot_id` | `str` | 可省略 | query `snapshotID` | 快照 ID |
| `sandbox_plan` | `str` | 可省略 | query `sandboxPlan` | 按实例套餐筛选 |
| `group_by` | `list[str]` | 可省略 | query `groupBy` | 统计分组字段，使用服务定义的维度名称 |
| `usage_names` | `list[str]` | 必填 | query `usageNames` | 要查询的用量项，1 至 8 个不同名称 |
| `start_time` | `str` | 必填 | query `startTime` | UTC 整点，例如 2026-12-01T00:00:00Z，含起点 |
| `end_time` | `str` | 必填 | query `endTime` | UTC 整点字符串，终点不含，不晚于当前整点 |
| `granularity` | `str` | 必填 | query `granularity` | 用量汇总粒度 All、Hour、Day |

**实测**　12 月 3 日按 `Hour` 粒度查询连续 7 天的 `activeVCPU`，同步和异步各读到 7 个用量非零的时间分桶。遍历 `result.resource_usage.groups` 和每组的 `items` 可取到 `item.unit`。各时段的用量在 `item.buckets` 中，可读取 `start_time`、`end_time` 和 `quantity`。资源清单示例只查询最近一个完整小时，该时段可能没有用量。

## Sandbox 数据方法

例中的 `sb` 表示已连接的实例。异步实例调用数据方法时使用 `await`。其中 `get_host`、`upload_url`、`download_url` 在本地计算，在两类实例上都直接返回字符串。

表中最后两列记录杭州 `base` 模板 envd 0.5.2 的结果，分别从开发工作台和杭州实例经公网 TLS 访问。另在二代 Linux 模板上观察到的 envd 0.6.1 文件行为，在对应方法中标出。依赖后台进程、PTY 或监听的场景若标明“前置步骤失败”，该访问路径没有取得下游方法的结果。

12 月 3 日，开发工作台完成了单文件上传校验和异步批量文件示例。工作台直接运行终端示例时，`pty.create()` 在返回句柄前超时。将同一 `write_order(sb)` 业务函数放到实例内执行，经公网 TLS 调用 envd，终端写出了 `order-0042`，目录监听收到了对应事件。工作台独立读回文件及末尾换行，释放实例后详情返回 404。

路径均为实例内路径。pid 是已启动的进程 ID。PtySize 由 e2b 导出，on_data 接收终端字节，on_stdout 和 on_stderr 接收文本。request_timeout、timeout 及 URL 的 use_signature_expiration 以秒为单位。同步命令和 PTY 的流式调用保留 request_timeout 形参，流期限由 timeout 控制。异步还用 request_timeout 限制等待首个事件。

### 参数和返回对象

| 参数 | Python 类型与约定 |
| --- | --- |
| `path`、`old_path`、`new_path`、`cwd`、`cmd`、`user` | 路径、命令及用户名为字符串。文件方法的路径属于实例。未指定 `user` 时按当前 envd 的用户规则执行。 |
| `pid`、`port`、`depth`、`size` | PID 和端口为整数。目录深度为整数，默认 1。终端尺寸用 `PtySize(rows=int, cols=int)`。 |
| `request_timeout`、`timeout`、`stream_idle_timeout`、`use_signature_expiration` | 前三者接受浮点秒数或 None，以各方法的签名为准。URL 的签名有效期接受整数秒数或 None。 |
| `envs`、`metadata` | 字符串键值字典。命令的 `envs` 传给进程。写文件的 `metadata` 描述文件自定义属性，一次批量调用共用一组值。 |
| `background`、`stdin` | 命令的可选布尔参数，默认均为 `None`。前台返回 `CommandResult`，后台返回同步或异步进程句柄。需要向进程写入时以 `stdin=True` 启动。关闭标准输入要求 envd 至少 0.5.2。 |
| `on_stdout`、`on_stderr`、`on_pty`、`on_data` | 标准输出和错误回调接收 `str`，PTY 回调接收 `bytes`。同步后台命令在 `handle.wait` 传回调。异步命令在 `run` 或 `connect` 传回调，异步 PTY 创建或重连都必传 `on_data`。异步接口接受返回 `None` 的回调，也接受异步回调。 |
| `data`、`files` | 命令标准输入接收 `str` 或 `bytes`，PTY 输入接收 `bytes`。文件写入接收 `str`、`bytes` 或打开的 IO。批量写入接收列表，每项含远端 `path: str` 和上述类型的 `data`，结果为按调用返回的 `list[WriteInfo]`。 |
| `format`、`gzip`、`use_octet_stream` | 文件读取格式为三个字面值之一。压缩开关为布尔值。写入传输选择允许布尔值或 None，版本门槛见下文。 |
| `recursive`、`include_entry`、`allow_network_mounts`、`on_event`、`on_exit` | 三个监听开关为布尔值。异步必传的 `on_event` 接收 `FilesystemEvent`。可选 `on_exit` 接收异常或 None。同步在 `get_new_events()` 取事件。 |

文件读写主要查看 `WriteInfo.path/name/type` 或 `EntryInfo.size/type/path`。命令前台或 `handle.wait()` 返回的 `CommandResult` 提供 `stdout`、`stderr`、`exit_code`。命令列表返回 `list[ProcessInfo]`，可取进程的 `pid`、`cmd`、`args`。创建和连接终端返回进程句柄，终端产生的字节从对应回调取得。

配方的 `image`、`username`、`password`、`start_cmd` 为字符串。`run_cmd` 的 `command` 接受字符串或字符串列表，`ready_cmd` 接受字符串或 E2B 的 `ReadyCmd`，`workdir` 接受字符串或 `pathlib.Path`。本地文件的 `file_path` 接受字符串或 `Path`，`base64_data` 接受字符串或字节。`encoding` 省略时返回字节，传编码名时返回文本。证书的 `certificate`、`private_key` 接受 PEM 文本，读取相应本地文件或 Base64 时可显式传 `encoding="ascii"`。分页器的 `api_headers` 是可选的字符串键值字典，异步取页用 `await pages.next_items()`。

| 方法及参数 | 调用示例 | 已观察的行为 | 开发工作台访问杭州 | 杭州同地域公网访问 |
| --- | --- | --- | --- | --- |
| `sb.is_running`<br>`(request_timeout=None)` | `sb.is_running()` | 返回 True，带实例令牌的 /health 成功。另一个网络更新和恢复样本在 connect 后健康检查失败。 | 通过 | 通过 |
| `sb.download_url`<br>`(path, user=None, use_signature_expiration=None)` | `sb.download_url(path, use_signature_expiration=60)` | 受保护实例的签名 URL 单独 GET 返回 403，补同实例 X-Access-Token 返回 200，内容逐字节相等。 | 裸 URL 403。加实例头 200，字节一致 | 裸 URL 403。加实例头 200，字节一致 |
| `sb.upload_url`<br>`(path, user=None, use_signature_expiration=None)` | `sb.upload_url(path, use_signature_expiration=60)` | 裸 URL 的 multipart POST 返回 403，且远端文件不存在。补实例令牌后返回 201，回读字节相等。 | 裸 URL 403。加实例头 201，回读一致 | 裸 URL 403。加实例头 201，回读一致 |
| `sb.get_host`<br>`(port)` | `sb.get_host(49983)` | 返回主机名，补 https:// 和实例令牌访问 /health 返回 200。另一业务端口无 traffic token 返回 403，有效 token 返回 200 且内容一致。 | 49983 /health 返回 200 | 49983 /health 返回 200 |
| `sb.commands.list`<br>`(request_timeout=None)` | `sb.commands.list()` | 结果中存在刚启动的 PID，进程命令和参数非空。 | 同步前置步骤失败（TimeoutException）。异步前置步骤失败（ConnectError INTERNAL） | 通过 |
| `sb.commands.kill`<br>`(pid, request_timeout=None)` | `sb.commands.kill(pid)` | 返回 True，随后轮询列表确认该 PID 消失。 | 同步前置步骤失败（TimeoutException）。异步前置步骤失败（ConnectError INTERNAL） | 通过 |
| `sb.commands.send_stdin`<br>`(pid, data, request_timeout=None)` | `sb.commands.send_stdin(pid, "method-7\n")` | 开启标准输入的后台进程回显 pid-method-7，退出码为 0。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `sb.commands.close_stdin`<br>`(pid, request_timeout=None)` | `sb.commands.close_stdin(pid)` | 关闭标准输入使 cat 收到 EOF，进程输出 received-eof。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `sb.commands.run`<br>`(cmd, background=None, envs=None, user=None, cwd=None, on_stdout=None, on_stderr=None, stdin=None, timeout=60, request_timeout=None)` | `sb.commands.run("printf ready")` | 前台样本得到预期 stdout、退出码 0。另一用例验证 stdout/stderr 回调分别捕获内容，退出 9 抛 CommandExitException 并保留输出。后台命令及长流另有访问路径超时记录。 | 通过 | 通过 |
| `sb.commands.connect`<br>同步 `(pid, timeout=60, request_timeout=None)`<br>异步 `(pid, timeout=60, request_timeout=None, on_stdout=None, on_stderr=None)` | `sb.commands.connect(pid)` | 断开输出连接再连接，返回相同 PID，输入后收到 reattached-10。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `sb.pty.kill`<br>`(pid, request_timeout=None)` | `sb.pty.kill(pid)` | 终止自己创建的终端返回 True，进程列表随后不含其 PID。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `sb.pty.send_stdin`<br>`(pid, data, request_timeout=None)` | `sb.pty.send_stdin(pid, command_bytes)` | 发送字节后收到 reply-012，终端退出码为 0。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `sb.pty.create`<br>同步 `(size, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)`<br>异步 `(size, on_data, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)` | `sb.pty.create(PtySize(rows=28, cols=82))` | 同地域实例取得正 PID，终端 stty size 输出 28 82。另一个访问路径的异步示例在首事件超时。 | 场景失败（ConnectError INTERNAL） | 通过 |
| `sb.pty.connect`<br>同步 `(pid, timeout=60, request_timeout=None)`<br>异步 `(pid, on_data, timeout=60, request_timeout=None)` | `sb.pty.connect(pid)` | 重连原 PID，终端输出包含 connection-014，退出码为 0。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `sb.pty.resize`<br>`(pid, size, request_timeout=None)` | `sb.pty.resize(pid, PtySize(rows=37, cols=97))` | 调整后从终端执行 stty size 得到 37 97。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `sb.files.read`<br>`(path, format='text', user=None, request_timeout=None, gzip=False, stream_idle_timeout=None)` | `sb.files.read(path, format="bytes")` | 返回 `bytearray`，含 NUL 和 0xff 的内容与独立写入的原文件相同。在 0.6.1 传 `gzip=True` 时，请求声明接受 gzip，该次响应使用 identity，读回字节正确。 | 通过 | 通过 |
| `sb.files.write`<br>`(path, data, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)` | `sb.files.write(path, payload)` | 返回 `WriteInfo`，名称和路径匹配。在 0.6.1 上，分别显式选择 octet-stream 或 gzip 上传，同步、异步均收到 HTTP 200，另一客户端逐字节读回相同内容。普通 `str` 是待写文本，文件对象应保持打开直至调用完成。 | 通过 | 通过 |
| `sb.files.write_files`<br>`(files, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)` | `sb.files.write_files([{"path": p, "data": b"x"}])` | 0.5.2 的 multipart 返回两个正确路径，逐个回读内容。0.6.1 的同步、异步都完成了显式 octet-stream 和 gzip 批量上传。另一次两项批量写入分别收到 200、500，调用抛出 `SandboxException`，其中成功的文件仍可完整读回。 | 通过 | 通过 |
| `sb.files.list`<br>`(path, depth=1, user=None, request_timeout=None)` | `sb.files.list(path, depth=2)` | 预置嵌套目录和文件，深度 2 返回二者及对应的 DIR、FILE 类型。 | 通过 | 通过 |
| `sb.files.exists`<br>`(path, user=None, request_timeout=None)` | `sb.files.exists(path)` | 写前 False，写后 True。 | 通过 | 通过 |
| `sb.files.get_info`<br>`(path, user=None, request_timeout=None)` | `sb.files.get_info(path)` | 返回 EntryInfo，其名称、路径、7 字节长度、文件类型与输入一致。 | 通过 | 通过 |
| `sb.files.remove`<br>`(path, user=None, request_timeout=None)` | `sb.files.remove(path)` | 返回 None，独立命令确认原路径消失。 | 通过 | 通过 |
| `sb.files.rename`<br>`(old_path, new_path, user=None, request_timeout=None)` | `sb.files.rename(old_path, new_path)` | 返回目的路径及名称，目标内容保持，原路径不存在。 | 通过 | 通过 |
| `sb.files.make_dir`<br>`(path, user=None, request_timeout=None)` | `sb.files.make_dir(path)` | 首次返回 True，独立命令确认目录存在。对同一目录再次调用也返回 True。服务两次均返回 200/entry，未达到依赖 False 区分重复创建的要求。 | 重复创建返回 True | 重复创建返回 True |
| `sb.files.watch_dir`<br>同步 `(path, user=None, request_timeout=None, recursive=False, include_entry=False, allow_network_mounts=False)`<br>异步 `(path, on_event, on_exit=None, user=None, request_timeout=None, timeout=60, recursive=False, include_entry=False, allow_network_mounts=False)` | 同步 `sb.files.watch_dir(path)`。异步 `await sb.files.watch_dir(path, on_event=callback)` | 在普通目录用默认开关监听目标文件。同步在句柄中轮询，异步通过回调接收事件。等待期内没有匹配事件时，可直接读取目标文件核对结果。 | 同步收到事件。异步用例曾遇到 `ReadTimeout`。 | 12 月 2 日两种模式都收到目标事件。12 月 3 日同步收到事件。异步直接写入有一次在约 7 秒内未观察到匹配事件。随后在新的私有实例中，首写和覆盖写入均在相同窗口内观察到匹配事件，两次文件内容均回读一致。异步 PTY 写文件的示例也收到了事件。 |

`files.read` 的 `format` 可为 `"text"`、`"bytes"`、`"stream"`，分别返回 `str`、`bytearray` 或读取流。`stream_idle_timeout` 只在异步流式读取中生效，同步流使用传输层的空闲超时。0.5.2 的文件上传走未压缩 multipart。从 envd 0.5.7 起，上传可选 gzip 或 octet-stream。异步批量 octet-stream 上传会并发写入，某一项报错后，其余写入可能仍在进行，需按目标路径核对结果。

给 envd 0.6.1 传非空文件 `metadata` 时，同步和异步的单文件及批量写入都在上传前抛出 `TemplateException`，目标文件未创建。E2B 对该参数要求 envd 至少 0.6.2，阿里云极速版的兼容说明将文件自定义元数据列为未支持，普通写入可省略它。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

目录监听的 `recursive` 要求 envd 至少为 0.1.4。打开 `include_entry` 和 `allow_network_mounts` 分别要求至少 0.6.3 和 0.6.4。在 0.6.1 分别打开这两项时，同步、异步都按版本抛出 `TemplateException`。较新服务上返回条目信息或网络挂载事件的正向场景尚待验证。

## 数据对象、分页与本地辅助方法

同步进程句柄在 `handle.wait(...)` 上传入输出回调。异步句柄在创建或连接时传入回调，再调用 `await handle.wait()`。PTY 句柄的 `send_stdin()`、`close_stdin()` 会在本地抛出 `SandboxException`。终端输入请使用 `sb.pty.send_stdin(pid, data)`。以下配方、`FileContent` 和 `WriteInfo.from_dict` 的结果来自本地转换。

| 方法及参数 | 调用示例 | 已观察的行为 | 开发工作台访问杭州 | 杭州同地域公网访问 |
| --- | --- | --- | --- | --- |
| `CommandHandle.disconnect`<br>`()` | `handle.disconnect()` | 断开后，真实远端进程仍出现在列表。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `CommandHandle.wait`<br>同步 `(on_pty=None, on_stdout=None, on_stderr=None)`<br>异步 `()` | `handle.wait()` | 得到 waiter、退出码 0。输出回调收到相同内容。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `CommandHandle.kill`<br>`()` | `handle.kill()` | 返回 True，随后实例进程列表中 PID 消失。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `CommandHandle.send_stdin`<br>`(data, request_timeout=None)` | `handle.send_stdin(b"04\n")` | 命令来源的句柄输入后输出 handle-04。PTY 输入调用 sb.pty.send_stdin(pid, data)。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `CommandHandle.close_stdin`<br>`(request_timeout=None)` | `handle.close_stdin()` | 命令来源的句柄关闭输入，进程遇到 EOF 后输出 handle-eof。PTY 句柄缺少相应的命令输入回调。 | 前置步骤失败（ConnectError INTERNAL） | 通过 |
| `WatchHandle.stop`<br>同步 `(request_timeout=None)`<br>异步 `()` | `watcher.stop()` | 真实监听停止。同步后续轮询抛 SandboxException，异步 on_exit 收到一次 None。 | 同步通过。异步前置步骤失败（ConnectError UNAVAILABLE） | 通过 |
| `WatchHandle.get_new_events`<br>`(request_timeout=None)` | `watcher.get_new_events()` | 同步取得写入文件的事件。异步句柄采用 on_event 回调。 | 同步通过。异步不适用 | 同步通过。异步不适用 |
| `FileStreamReader.close`<br>`()` | `stream.close()` | 同步关闭来自真实 HTTP 响应的读取流，再次关闭安全，关闭后无法读取剩余字节。 | 同步通过。异步不适用 | 同步通过。异步不适用 |
| `AsyncFileStreamReader.aclose`<br>`()` | `await stream.aclose()` | 异步关闭来自真实 HTTP 响应的读取流，再次关闭安全，关闭后无法读取剩余字节。 | 同步不适用。异步通过 | 同步不适用。异步通过 |
| `WriteInfo.from_dict`<br>`(payload)` | `WriteInfo.from_dict({"name":"a", "path":"/a", "type":"file"})` | 纯本地结果对象的 name、path、type 匹配。缺少 path 抛 KeyError。 | 本地通过 | 本地通过 |
| `CloudPaginator.next_items`<br>`(*, request_timeout=None, api_headers=None)` | `pages.next_items()` | 列表的 next_items() 才向服务取页。历史云测有实际 Team 条目，游标重试与末页耗尽另有本地协议检查。 | 同步查询 Team 与 ApiKey 并取得可核对的匹配记录。异步自动取 Key 后成功连接。 | 不适用 |
| `Template.from_image`<br>`(image, username=None, password=None)` | `client.Template().from_image("repo/image")` | 本地生成镜像配方，username、password 需成对。preview 提交此配方创建模板会被拒绝。 | 本地调用通过 | 不适用 |
| `TemplateRecipe.run_cmd`<br>`(command, user=None)` | `recipe.run_cmd(["one", "two"], user="worker")` | 本地产生有序 RUN 步骤，命令串为 one && two，保留执行用户。 | 本地调用通过 | 不适用 |
| `TemplateRecipe.set_user`<br>`(user)` | `recipe.set_user("app")` | 本地增加 USER 步骤，保留 app。 | 本地调用通过 | 不适用 |
| `TemplateRecipe.set_workdir`<br>`(workdir)` | `recipe.set_workdir("/opt/app")` | 本地增加 WORKDIR 步骤，保留路径。 | 本地调用通过 | 不适用 |
| `TemplateRecipe.set_envs`<br>`(envs)` | `recipe.set_envs({"A":"1","B":"2"})` | 本地 ENV 步骤保留键值和次序，空映射不增加步骤。 | 本地调用通过 | 不适用 |
| `TemplateRecipe.set_start_cmd`<br>`(start_cmd, ready_cmd)` | `recipe.set_start_cmd("serve", "check")` | 本地冻结配方及启动、就绪命令并返回 FinalTemplateRecipe。 | 本地调用通过 | 不适用 |
| `TemplateRecipe.set_ready_cmd`<br>`(ready_cmd)` | `recipe.set_ready_cmd("check")` | 本地冻结就绪命令。后续改原配方不会改变已取得的结果。 | 本地调用通过 | 不适用 |
| `FileContent.from_path`<br>`(file_path, *, encoding=None)` | `FileContent.from_path(path, encoding="ascii")` | 本地文件默认读为 bytes。显式编码返回 str，保留 PEM 原始换行。云端证书修改需单独核对。 | 本地调用通过 | 不适用 |
| `FileContent.from_base64`<br>`(base64_data, *, encoding=None)` | `FileContent.from_base64("QQA=")` | 本地解码为原始字节。encoding 可再解码成文本。非法输入由 Base64 或编码转换报告。 | 本地调用通过 | 不适用 |
| `FileContent.open`<br>`(file_path)` | `with FileContent.open(path) as source: ...` | 进入上下文取得二进制文件对象，退出时关闭。另有真实文件上传后字节回读。 | 本地调用通过 | 不适用 |
| `CurrentSandboxConnection.from_response`<br>`(response)` | `CurrentSandboxConnection.from_response(current_response)` | 只读现行成功 JSON 或官方响应模型，取实例 ID、域名、真实 envd 版本、令牌。历史云测实际响应绑定后调用了数据接口。 | SDK 真实 create 和 connect 返回现行连接对象。 | 不适用 |

## 嵌套输入字段

下列对象以 Python 字典传入。字段后标 `*` 表示 TypedDict 声明必填。服务的文字约束仍适用，例如预热策略须包含 `min_ready_sandboxes`。映射如 `env_vars` 和 `metadata` 的用户自定义键按原样发送。被 preview 限制的控制方法仍在签名中保留目标字段结构。

| 输入类型 | Python 字段与类型 |
| --- | --- |
| `AgenticBucketVolumeConfig` | `agentic_bucket: str`，`bucket_name: str`，`bucket_path: str`，`endpoint: str`，`read_only: bool` |
| `ApiKeyIpRuleOptions` | `ip_address: str`，`description: str` |
| `CustomDomainCertConfig` | `cert_name: str`，`certificate: str`，`private_key: str` |
| `CustomDomainTlsConfig` | `max_version: str`，`min_version: str`，`cipher_suites: list[str]` |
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
| `SandboxStateOptions` | `Literal['running', 'pausing', 'paused', 'resuming', 'snapshotting', 'pause_fail', 'resume_fail', 'snapshot_failed', 'terminated']` |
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
