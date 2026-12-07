# 控制方法、参数与返回值

本页介绍面向 2026-12-15 服务的 Python 0.0.1 候选版。杭州地域本次查询返回 `CloudApiError`，错误码为 `InvalidVersion`。请先确认使用的地域支持这一版本。下面给出可调用的 Python 方法和返回值的读取方式，新版服务的成功返回仍待实测。

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
```

示例中的 ID 请替换成自己有权访问的资源。使用模板时，`image` 是可用的镜像地址。创建 OSS 卷时可传 `oss_volume_config={"bucket_name": "你的存储桶名称", "endpoint": "oss-cn-hangzhou.aliyuncs.com"}`，并把 `role_arn` 换为用于挂载的角色 ARN。配额示例的 `cpu_limit` 和 `memory_limit_mb` 分别以 vCPU 和 MB 为单位。

同步调用使用 `client.Team` 等入口，异步调用使用 `await client.AsyncTeam.get_info(...)` 等入口。两种模式的 `list(...)` 都直接返回分页器。用 `pages.next_items()` 或 `await pages.next_items()` 读取一页，用 `pages.has_next` 判断是否继续。

所有方法还接受 `request_timeout`（单次请求超时秒数）和 `api_headers`（附加请求头）。服务拒绝请求时，捕获 `CloudApiError` 并读取 `exc.code`。服务若要求稍后重试，可从 `exc.headers.get("retry-after")` 读取建议等待时间。支持 `client_token` 的创建操作在重试同一次请求时复用原值。写入结果未知时，先查询资源再决定是否重试。

表中的字段使用 Python 名称。嵌套配置用字典传入，`env_vars` 和 `metadata` 中自定义的键保持原样。表中的结构名可以在页末查到。用 Python 整数传递 `max_results` 等整数字段。`UNSET` 表示服务省略了可选值，`None` 表示明确返回了空值。API Key、实例访问令牌和流量令牌请妥善保管。

## Team

### `Team.create`

```python
result = client.Team.create(name="reports", description="Report jobs")
print(result.team.name)
```

**Python 返回**　`TeamCreateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `description` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

创建成功后从 `result.team.team_id` 取得新 Team ID。

### `Team.list`

```python
pages = client.Team.list(max_results=20)
items = pages.next_items()
print([item.name for item in items])
```

**Python 返回**　`CloudPaginator[TeamInfo, TeamPage]`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None`，最少字符 `1` |
| `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

用同一组筛选条件继续下一页。Team 名称是 `items[i].name`，枚举值从 `items[i].qos` 读取。

### `Team.get_info`

```python
result = client.Team.get_info(team_id=team_id)
print(result.team.name)
```

**Python 返回**　`TeamGetResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |

### `Team.update`

```python
result = client.Team.update(team_id=team_id, description="Daily report jobs")
print(result.team.name)
```

**Python 返回**　`TeamUpdateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `description` | `str` | 可省 | — |
| `name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

### `Team.delete`

```python
result = client.Team.delete(team_id=team_id)
print(dict(result))
```

**Python 返回**　`OperationSuccessResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |

## ApiKey

### `ApiKey.create`

```python
result = client.ApiKey.create(team_id=team_id, name="reports-reader")
print(result.api_key.api_key_id)
```

**Python 返回**　`ApiKeyCreateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 可省 | — |
| `expire_time` | `str` | 可省 | — |
| `ip_whitelist` | `list[IPConfig]` | 可省 | — |
| `ip_blacklist` | `list[IPConfig]` | 可省 | — |
| `allowed_vpcs` | `list[str] / None` | 可省 | — |

在指定 Team 中创建长期凭据。`allowed_vpcs` 可省略、传 None 或传空列表，三种情况都表示不限制来源 VPC。需要取新凭据时读 `result.api_key.api_key_value` 并妥善保存。

### `ApiKey.list`

```python
pages = client.ApiKey.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.api_key_id for item in items])
```

**Python 返回**　`CloudPaginator[ApiKeyInfo, ApiKeyPage]`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `resource_group_id` | `str` | 可省 | — |
| `user_id` | `str` | 可省 | — |

### `ApiKey.get_info`

```python
result = client.ApiKey.get_info(team_id=team_id, api_key_id=api_key_id)
print(result.api_key.api_key_id)
```

**Python 返回**　`ApiKeyGetResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |

### `ApiKey.update`

```python
result = client.ApiKey.update(team_id=team_id, api_key_id=api_key_id, status="inactive")
print(result.api_key.api_key_id)
```

**Python 返回**　`ApiKeyUpdateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |
| `name` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `expire_time` | `str` | 可省 | — |
| `ip_whitelist` | `list[IPConfig] / None` | 可省 | — |
| `ip_blacklist` | `list[IPConfig] / None` | 可省 | — |
| `allowed_vpcs` | `list[str] / None` | 可省 | — |
| `empty_body` | `bool` | 可省 | 单独传 True 清空全部 IP 和 VPC 来源限制 |

只想修改某一项时传入该项。单独传 `empty_body=True` 会清空所有 IP 和 VPC 来源限制。两个 IP 名单均省略或传 None 时保留原值。任一侧发送数组时，另一侧省略或传 None 会清空该侧。两份非空名单互斥。`allowed_vpcs=None` 保留 VPC 限制，`[]` 清空。

### `ApiKey.reset`

```python
result = client.ApiKey.reset(team_id=team_id, api_key_id=api_key_id)
print(result.api_key.api_key_id)
```

**Python 返回**　`ApiKeyResetResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |

重置会替换长期凭据，保留同一 Team 下的 Key ID、IP 名单和来源 VPC 集合。响应中的集合从 `result.api_key.allowed_vpcs` 读取。

### `ApiKey.delete`

```python
result = client.ApiKey.delete(team_id=team_id, api_key_id=api_key_id)
print(dict(result))
```

**Python 返回**　`OperationSuccessResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |

## Quota

### `Quota.list`

```python
pages = client.Quota.list(max_results=20)
items = pages.next_items()
print([item.tag_value for item in items])
```

**Python 返回**　`CloudPaginator[QuotaInfo, QuotaPage]`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |

### `Quota.get_info`

```python
result = client.Quota.get_info(team_id=team_id)
print(result.quota.cpu)
```

**Python 返回**　`QuotaGetResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |

从 `result.quota` 读配置、`result.usage` 读已用额度。CPU 单位为 vCPU，内存单位为 MB。

### `Quota.update`

```python
result = client.Quota.update(team_id=team_id, cpu=cpu_limit, memory_size=memory_limit_mb)
print(result.quota.cpu)
```

**Python 返回**　`QuotaUpdateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `cpu` | `int 或 float` | 可省 | ≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int` | 可省 | ≥ `-1`，格式 `int32` |
| `instance_count` | `int` | 可省 | 格式 `int32` |
| `scaling_cpu_per_minute` | `int / None` | 可省 | 格式 `int64` |
| `create_snapshot_concurrency` | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | `int` | 可省 | 格式 `int32` |

至少传一个配额维度。CPU 按整核、内存按 MB 配置，清除两项时同时传 -1。scaling_cpu_per_minute 接受 -1、0、正整数或 None。-1 清除独占速率并恢复共享账号剩余速率，0 禁止新增 CPU 容量，正整数设置每分钟可新增的独占 vCPU 核数，None 或省略保留原值。

### `Quota.delete`

```python
result = client.Quota.delete(team_id=team_id)
print(dict(result))
```

**Python 返回**　`OperationSuccessResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |

## Sandbox

### `Sandbox.create`

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, timeout=300)
print(sb.sandbox_id, sb.result.sandbox.state)
```

**Python 返回**　`Sandbox`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `client_token` | `str` | 可省 | 最少字符 `1` |
| `template_id` | `str` | 可省 | 最少字符 `1` |
| `template_name` | `str` | 可省 | 最少字符 `1` |
| `snapshot_id` | `str` | 可省 | 格式 `uuid` |
| `snapshot_name` | `str` | 可省 | 最少字符 `1` |
| `timeout` | `int` | 可省 | ≥ `0`，≤ `604800`，格式 `int32` |
| `on_timeout` | `LifecycleOnTimeout` | 可省 | 服务默认 `kill` |
| `auto_resume` | `bool` | 可省 | 服务默认 `False` |
| `idle_timeout` | `int` | 可省 | ≥ `1`，格式 `int64` |
| `paused_retention` | `int` | 可省 | 格式 `int64` |
| `metadata` | `dict[str, str]` | 可省 | — |
| `env_vars` | `dict[str, str]` | 可省 | — |
| `resource_tags` | `list[Tag]` | 可省 | — |
| `network` | `CreateNetwork` | 可省 | — |
| `iam` | `CreateIAM` | 可省 | — |
| `ingress_vpc_config` | `VPCConfig` | 可省 | — |
| `egress_vpc_config` | `VPCConfig` | 可省 | — |
| `volume_mounts` | `VolumeMounts` | 可省 | — |
| `sandbox_id` | `str` | 可省 | 最少字符 `1` |
| `layer_template_mounts` | `list[LayerTemplateMount]` | 可省 | — |

从 template_id、template_name、snapshot_id、snapshot_name 中选择一项，snapshot_id 使用 UUID。显式指定正数 timeout 和 idle_timeout 时，idle_timeout 须小于归一化后的 timeout。timeout=0 或省略时由服务确定总时长。metadata 用于用户键。自定义实例 ID 用 sandbox_id，Layer 挂载用 layer_template_mounts。metadata 中的 fc.sandbox.id 和 layerTemplateMounts 会在提交前被拒绝，其他平台保留键由服务检查。命名卷使用本 Team 下的卷名，每个规范化挂载目录只能出现一次。client_token 支持同账号、Team、操作内使用原参数在 24 小时内重试，去重取决于服务部署。使用标准地域地址时，SDK 会尝试连接新实例。连接成功后可以直接用 `sb.commands` 和 `sb.files`。

### `Sandbox.list`

```python
pages = client.Sandbox.list(team_id=team_id, state=["running"], max_results=20)
items = pages.next_items()
print([item.sandbox_id for item in items])
```

**Python 返回**　`CloudPaginator[SandboxInfo, SandboxPage]`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `next_token` | `str / None` | 可省 | 服务默认 `None`，最少字符 `1` |
| `template_id` | `str` | 可省 | 最少字符 `1` |
| `max_results` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100` |
| `state` | `list[SandboxState]` | 可省 | — |
| `resource_tags` | `list[Tag]` | 可省 | — |

可见范围由 RAM 权限、Team 和服务留存确定。可返回仍可见的 terminated 记录。用列表传入所需状态或资源标签，例如 `state=["running", "paused"]`。

### `Sandbox.get_info`

```python
result = client.Sandbox.get_info(team_id=team_id, sandbox_id=sandbox_id)
print(result.sandbox_id, result.state)
```

**Python 返回**　`SandboxInfo`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |

返回 `SandboxInfo`。服务仍保留的终态记录可有 state='terminated'；不可见或已清除的实例可返回 404。

### `Sandbox.update`

```python
result = client.Sandbox.update(team_id=team_id, sandbox_id=sandbox_id, timeout=420)
print(result.sandbox_id, result.state)
```

**Python 返回**　`SandboxInfo`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |
| `timeout` | `int` | 可省 | ≥ `1`，≤ `604740` |
| `idle_timeout` | `int / None` | 可省 | ≥ `1`，格式 `int64` |
| `network` | `UpdateNetworkRequest` | 可省 | — |
| `volume_mounts` | `list[SandboxVolumeMount]` | 可省 | 最少项 `1`，最多项 `50`，元素唯一 |

需要使用新版实例接口创建且正在运行的实例。timeout、idle_timeout、network、volume_mounts 至少传一项。idle_timeout=None 清除空闲时长，同次提交两个数值时，idle_timeout 须小于归一化后的 timeout。只传一个计时器时，由服务结合当前设置校验。network 整组替换。volume_mounts 是完整目标列表，规范化目录不能重复，已有挂载和顺序须保留，只能在末尾追加。

### `Sandbox.pause`

```python
result = client.Sandbox.pause(team_id=team_id, sandbox_id=sandbox_id, memory=True)
print(dict(result))
```

**Python 返回**　`OperationSuccessResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |
| `memory` | `bool` | 可省 | 服务默认 `True` |

也可暂停升级前创建的二代实例。模板支持时，`memory=False` 只保存文件系统。

### `Sandbox.connect`

```python
sb = client.Sandbox.connect(team_id=team_id, sandbox_id=sandbox_id, timeout=300)
print(sb.sandbox_id, sb.result.sandbox.state)
```

**Python 返回**　`Sandbox`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |
| `timeout` | `int` | 可省 | 服务默认 `300`，≥ `1`，≤ `604740` |
| `memory` | `bool` | 可省 | 服务默认 `True` |

也可重连升级前创建的实例。省略 timeout 时默认为 300 秒，续期只会延长剩余时长。用 `memory=False` 从只保存了文件系统的状态冷启动。请使用这次连接返回的实例继续操作。

### `Sandbox.kill`

```python
result = client.Sandbox.kill(team_id=team_id, sandbox_id=sandbox_id)
print(dict(result))
```

**Python 返回**　`OperationSuccessResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |

### `Sandbox.allocate_l4_endpoint`

```python
result = client.Sandbox.allocate_l4_endpoint(team_id=team_id, sandbox_id=sandbox_id, internal_port=8080)
print(result.host, result.port)
```

**Python 返回**　`L4EndpointInfo`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |
| `internal_port` | `int` | 必填 | ≥ `1`，≤ `65535`，格式 `int32` |
| `protocol` | `str` | 可省 | 服务默认 `tcp` |

protocol 只接受 TCP，大小写均可，省略时默认为 tcp。管理端口 49983 禁止映射。实例须运行中且创建时已配置入站端口转发 VPC。返回的 host、port 是直连地址。

## Template

### `Template.create`

```python
result = client.Template.create(team_id=team_id, name="reports", build_config={"image": image})
print(result.template.template_id)
```

**Python 返回**　`TemplateCreateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `client_token` | `str` | 可省 | 最少字符 `1` |
| `name` | `str` | 必填 | 普通模板 最少字符 `1`，Layer 模板 正则 `\S` |
| `runtime_config` | `CreateTemplateRuntimeConfig / None` | 可省 | — |
| `build_config` | `CreateTemplateBuildConfig / CreateLayerTemplateBuildConfig` | 必填 | — |
| `resource_tags` | `list[dict]` | 可省 | — |
| `template_type` | `'default' / 'layer'` | 普通模板可省，Layer 模板必填 | 普通模板 服务默认 `default` |
| `qos` | `None` | 仅适用于 Layer 模板，可省 | — |

创建普通二代或 Layer 模板都要填写 name 和 build_config.image。普通模板的套餐在创建后用 `Template.update(qos=...)` 单独修改。创建 Layer 时传 `template_type="layer"`，构建配置可填 image、vpc_config 和 registry_config，runtime_config 与 qos 留空。普通模板也可传 client.Template().from_image(...) 生成的配方作为 build_config。创建受理后从 result.template.status 读取构建状态。地域支持重复请求去重时，在 24 小时内重试同一次创建可复用 client_token。

### `Template.list`

```python
pages = client.Template.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.template_id for item in items])
```

**Python 返回**　`CloudPaginator[TemplateInfo, TemplatePage]`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `max_results` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `resource_tags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `str` | 可省 | — |

返回授权范围内的二代普通模板及 Layer；单个条目的 status 表示读取该条目时的构建状态。

### `Template.get_info`

```python
result = client.Template.get_info(team_id=team_id, template_id=template_id)
print(result.template.template_id)
```

**Python 返回**　`TemplateGetResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `template_id` | `str` | 必填 | — |

### `Template.update`

```python
result = client.Template.update(team_id=team_id, template_id=template_id, qos="default")
print(result.template.template_id)
```

**Python 返回**　`TemplateUpdateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `template_id` | `str` | 必填 | — |
| `runtime_config` | `PublicUpdateTemplateRuntimeConfig / None` | 可省 | — |
| `build_config` | `PublicUpdateTemplateBuildConfig / None` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance' / None` | 可省 | — |

只可更新二代普通模板。qos 须单独提交。配置对象递归合并，省略保留，允许 None 的字段清除覆盖，数组整体替换。构建受理后查 result.template.status；构建成功后新配置才对新实例生效。

### `Template.delete`

```python
result = client.Template.delete(team_id=team_id, template_id=template_id)
print(dict(result))
```

**Python 返回**　`OperationSuccessResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `template_id` | `str` | 必填 | — |

## Snapshot

### `Snapshot.create`

```python
result = client.Snapshot.create(team_id=team_id, sandbox_id=sandbox_id, name="reports-before-update")
print(result.snapshot.snapshot_id)
```

**Python 返回**　`SnapshotCreateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `client_token` | `str` | 可省 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | — |
| `snapshot_retention` | `int` | 可省 | 格式 `int64` |
| `name` | `str` | 可省 | — |
| `resource_tags` | `list[dict]` | 可省 | — |

为升级前已创建的二代实例新拍快照时，地域服务可能根据实例最初的创建方式拒绝请求。这项限制还没有在新版服务上测实。查询和删除已有快照按快照所属 Team 和权限处理。snapshot_retention 指定本次快照的保留秒数，省略时使用地域默认值。

### `Snapshot.list`

```python
pages = client.Snapshot.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.snapshot_id for item in items])
```

**Python 返回**　`CloudPaginator[SnapshotInfo, SnapshotPage]`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 可省 | — |
| `name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `resource_tags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `str` | 可省 | — |

用相同的 Team 和筛选条件读取下一页，`pages.next_items()` 返回本页快照列表。

### `Snapshot.get_info`

```python
result = client.Snapshot.get_info(team_id=team_id, snapshot_id=snapshot_id)
print(result.snapshot.snapshot_id)
```

**Python 返回**　`SnapshotGetResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `snapshot_id` | `str` | 必填 | — |

### `Snapshot.delete`

```python
result = client.Snapshot.delete(team_id=team_id, snapshot_id=snapshot_id)
print(dict(result))
```

**Python 返回**　`OperationSuccessResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `snapshot_id` | `str` | 必填 | — |

## Volume

### `Volume.create`

```python
result = client.Volume.create(team_id=team_id, name="reports", oss_volume_config=oss_volume_config, role=role_arn)
print(result.volume.volume_id)
```

**Python 返回**　`VolumeCreateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | — |
| `role` | `str` | 可省 | — |
| `vpc_config` | `dict` | 可省 | — |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `dict` | 可省 | — |

需要且仅能选择一种存储配置。role 用于 OSS、Agentic Bucket 或 AgenticFS；vpc_config 用于 AgenticFS 或 JuiceFS。挂载时使用卷名称。

### `Volume.list`

```python
pages = client.Volume.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.volume_id for item in items])
```

**Python 返回**　`CloudPaginator[VolumeInfo, VolumePage]`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 可省 | — |
| `status` | `'CREATING' / 'AVAILABLE' / 'ERROR' / 'DELETING'` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `user_id` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `storage_class` | `'OSS' / 'AGENTIC_BUCKET' / 'AGENTIC_FS' / 'JUICE_FS'` | 可省 | — |

### `Volume.get_info`

```python
result = client.Volume.get_info(team_id=team_id, volume_id=volume_id)
print(result.volume.volume_id)
```

**Python 返回**　`VolumeGetResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `str` | 必填 | — |

### `Volume.update`

```python
result = client.Volume.update(team_id=team_id, volume_id=volume_id, role=role_arn)
print(result.volume.volume_id)
```

**Python 返回**　`VolumeUpdateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `str` | 必填 | — |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | — |
| `role` | `str / None` | 可省 | — |
| `vpc_config` | `dict / None` | 可省 | — |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `dict` | 可省 | — |

仅 AVAILABLE 或 ERROR 状态可更新。role、vpc_config 省略表示保留，显式 None 可清除。提供 VPC 或存储对象会整体替换该对象。

### `Volume.delete`

```python
result = client.Volume.delete(team_id=team_id, volume_id=volume_id)
print(dict(result))
```

**Python 返回**　`OperationSuccessResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `str` | 必填 | — |

## TemplateCache

### `TemplateCache.create`

```python
result = client.TemplateCache.create(team_id=team_id, template_id=template_id)
print(result.template_cache.status)
```

**Python 返回**　`TemplateCacheCreateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

### `TemplateCache.list`

```python
pages = client.TemplateCache.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.status for item in items])
```

**Python 返回**　`CloudPaginator[TemplateCacheInfo, TemplateCachePage]`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |

### `TemplateCache.get_info`

```python
result = client.TemplateCache.get_info(team_id=team_id, template_id=template_id)
print(result.template_cache.status)
```

**Python 返回**　`TemplateCacheGetResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | — |
| `team_id` | `str` | 必填 | — |

### `TemplateCache.delete`

```python
result = client.TemplateCache.delete(team_id=team_id, template_id=template_id)
print(dict(result))
```

**Python 返回**　`OperationSuccessResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | — |
| `team_id` | `str` | 必填 | — |

## WarmPool

### `WarmPool.create`

```python
result = client.WarmPool.create(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 1})
print(result.warm_pool.template_id)
```

**Python 返回**　`WarmPoolCreateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |
| `capacity_policy` | `WarmPoolCapacityPolicyInput` | 必填 | — |

### `WarmPool.list`

```python
pages = client.WarmPool.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.template_id for item in items])
```

**Python 返回**　`CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |

### `WarmPool.get_info`

```python
result = client.WarmPool.get_info(team_id=team_id, template_id=template_id)
print(result.warm_pool.template_id)
```

**Python 返回**　`WarmPoolGetResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

在详情中读取 ready、target_capacity、current_error 等运行数据；列表仅返回配置摘要。

### `WarmPool.update`

```python
result = client.WarmPool.update(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 0})
print(result.warm_pool.template_id)
```

**Python 返回**　`WarmPoolUpdateResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |
| `capacity_policy` | `WarmPoolCapacityPolicyInput` | 必填 | — |

### `WarmPool.delete`

```python
result = client.WarmPool.delete(team_id=team_id, template_id=template_id)
print(dict(result))
```

**Python 返回**　`OperationSuccessResult`。

| Python 参数 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

删除在后台完成。需要等待时，用同一 Team 和模板调用 WarmPool.get_info，直到返回 WarmPoolNotFound。服务给出的建议等待时间可从 result.api_metadata.headers.get("retry-after") 读取。

## 嵌套字段

输入示例中的配置按字典填写，返回对象用属性读取。表中必填表示使用这项配置时需要提供该字段。

### `AgenticBucketVolumeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `agentic_bucket` | `str` | 必填 | — |
| `bucket_name` | `str` | 必填 | — |
| `bucket_path` | `str` | 可省 | — |
| `endpoint` | `str` | 必填 | — |
| `read_only` | `bool` | 可省 | — |

### `AgenticFSVolumeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `server_addr` | `str` | 可省 | — |
| `user_id` | `int` | 可省 | 格式 `int32` |
| `group_id` | `int` | 可省 | 格式 `int32` |
| `agentic_space_id` | `str` | 可省 | — |
| `access_point_id` | `str` | 可省 | — |
| `file_system_id` | `str` | 可省 | — |

### `AllocateL4EndpointRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `internal_port` | `int` | 必填 | ≥ `1`，≤ `65535`，格式 `int32` |
| `protocol` | `str` | 可省 | 服务默认 `tcp` |

### `ApiKey`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 可省 | — |
| `api_key_value` | `str` | 可省 | — |
| `api_key_mask` | `str` | 可省 | — |
| `name` | `str` | 可省 | — |
| `user_id` | `str` | 可省 | — |
| `username` | `str` | 可省 | — |
| `created_time` | `str` | 可省 | — |
| `expire_time` | `str` | 可省 | — |
| `last_used_time` | `str` | 可省 | — |
| `team_id` | `str` | 可省 | — |
| `team_name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `team_qos` | `'economy' / 'default' / 'performance'` | 可省 | — |
| `source` | `str` | 可省 | — |
| `ip_whitelist` | `list[IPConfig]` | 可省 | — |
| `ip_blacklist` | `list[IPConfig]` | 可省 | — |
| `allowed_vpcs` | `list[str]` | 可省 | — |

### `ApiKeyEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | — |
| `api_key` | `ApiKey` | 必填 | — |

### `ConnectSandboxRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `timeout` | `int` | 可省 | 服务默认 `300`，≥ `1`，≤ `604740` |
| `memory` | `bool` | 可省 | 服务默认 `True` |

### `CreateApiKeyInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `expire_time` | `str` | 可省 | — |
| `ip_whitelist` | `list[IPConfig]` | 可省 | — |
| `ip_blacklist` | `list[IPConfig]` | 可省 | — |
| `allowed_vpcs` | `list[str] / None` | 可省 | — |

### `CreateDefaultTemplateInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `client_token` | `str` | 可省 | 最少字符 `1` |
| `name` | `str` | 必填 | 最少字符 `1` |
| `runtime_config` | `CreateTemplateRuntimeConfig` | 可省 | — |
| `build_config` | `CreateTemplateBuildConfig` | 必填 | — |
| `resource_tags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `str` | 可省 | — |
| `template_type` | `'default'` | 可省 | 服务默认 `default` |

### `CreateIAM`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `managed_identity` | `ManagedIdentity` | 可省 | — |

### `CreateLayerTemplateBuildConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `image` | `str` | 必填 | 正则 `\S` |
| `registry_config` | `dict` | 可省 | — |
| `registry_config.auth_config` | `dict` | 可省 | — |
| `registry_config.auth_config.user_name` | `str` | 可省 | — |
| `registry_config.auth_config.password` | `str` | 可省 | — |
| `vpc_config` | `dict` | 可省 | — |
| `vpc_config.vpc_id` | `str` | 必填 | 正则 `\S` |
| `vpc_config.v_switch_id` | `str` | 必填 | 正则 `\S` |
| `vpc_config.security_group_id` | `str` | 必填 | 正则 `\S` |

registry_config.auth_config 可省略或传空字典。提供仓库认证时须同时填写 user_name 和 password。

### `CreateLayerTemplateInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `client_token` | `str` | 可省 | 最少字符 `1` |
| `name` | `str` | 必填 | 正则 `\S` |
| `template_type` | `'layer'` | 必填 | — |
| `build_config` | `CreateLayerTemplateBuildConfig` | 必填 | — |
| `runtime_config` | `None` | 可省 | — |
| `qos` | `None` | 可省 | — |
| `resource_tags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `str` | 可省 | — |

### `CreateNetwork`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `allow_internet_access` | `bool` | 可省 | 服务默认 `True` |
| `allow_public_traffic` | `bool` | 可省 | — |
| `allow_out` | `list[str]` | 可省 | — |
| `deny_out` | `list[str]` | 可省 | — |
| `mask_request_host` | `str` | 可省 | — |
| `rules` | `NetworkRules` | 可省 | — |

### `CreateSandboxRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `client_token` | `str` | 可省 | 最少字符 `1` |
| `template_id` | `str` | 可省 | 最少字符 `1` |
| `template_name` | `str` | 可省 | 最少字符 `1` |
| `snapshot_id` | `str` | 可省 | 格式 `uuid` |
| `snapshot_name` | `str` | 可省 | 最少字符 `1` |
| `timeout` | `int` | 可省 | ≥ `0`，≤ `604800`，格式 `int32` |
| `on_timeout` | `LifecycleOnTimeout` | 可省 | 服务默认 `kill` |
| `auto_resume` | `bool` | 可省 | 服务默认 `False` |
| `idle_timeout` | `int` | 可省 | ≥ `1`，格式 `int64` |
| `paused_retention` | `int` | 可省 | 格式 `int64` |
| `metadata` | `dict[str, str]` | 可省 | — |
| `env_vars` | `dict[str, str]` | 可省，仅输入 | — |
| `resource_tags` | `list[Tag]` | 可省 | — |
| `network` | `CreateNetwork` | 可省 | — |
| `iam` | `CreateIAM` | 可省 | — |
| `ingress_vpc_config` | `VPCConfig` | 可省 | — |
| `egress_vpc_config` | `VPCConfig` | 可省 | — |
| `volume_mounts` | `VolumeMounts` | 可省 | — |
| `sandbox_id` | `str` | 可省 | 最少字符 `1` |
| `layer_template_mounts` | `list[LayerTemplateMount]` | 可省 | — |

### `CreateSnapshotInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `client_token` | `str` | 可省 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | — |
| `snapshot_retention` | `int` | 可省 | 格式 `int64` |
| `name` | `str` | 可省 | — |
| `resource_tags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `str` | 可省 | — |

### `CreateTeamInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `description` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

### `CreateTemplateBuildConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `image` | `str` | 必填 | 最少字符 `1` |
| `vpc_config` | `CreateTemplateBuildNetworkConfig` | 可省 | — |
| `registry_config` | `CreateTemplateRegistryConfig` | 可省 | — |
| `os_type` | `str` | 可省 | — |
| `start_command` | `str` | 可省 | — |
| `ready_command` | `str` | 可省 | — |
| `steps` | `list[TemplateBuildStep]` | 可省 | — |
| `install_storage_clients` | `bool` | 可省 | — |

### `CreateTemplateBuildNetworkConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str` | 可省 | — |
| `v_switch_id` | `str` | 可省 | — |
| `security_group_id` | `str` | 可省 | — |

### `CreateTemplateCacheInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | — |

### `CreateTemplateInput`

`CreateDefaultTemplateInput / CreateLayerTemplateInput`。

### `CreateTemplateLogConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `project` | `str` | 可省 | — |
| `logstore` | `str` | 可省 | — |

### `CreateTemplateRegistryAuthConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `user_name` | `str` | 可省 | — |
| `password` | `str` | 可省 | — |

### `CreateTemplateRegistryCertConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `insecure` | `bool` | 可省 | — |

### `CreateTemplateRegistryConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `auth_config` | `CreateTemplateRegistryAuthConfig` | 可省 | — |
| `cert_config` | `CreateTemplateRegistryCertConfig` | 可省 | — |

### `CreateTemplateRuntimeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `cpu` | `int 或 float` | 可省 | ≥ `1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int` | 可省 | ≥ `1`，格式 `int32` |
| `disk_size` | `int` | 可省 | ≥ `1`，格式 `int32` |
| `allow_internet_access` | `bool` | 可省 | — |
| `egress_vpc_config` | `CreateTemplateVPCConfig` | 可省 | — |
| `allowed_vpcs` | `list[str] / None` | 可省 | — |
| `log_config` | `CreateTemplateLogConfig` | 可省 | — |

### `CreateTemplateVPCConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str` | 可省 | — |
| `security_group_id` | `str` | 可省 | — |
| `v_switch_ids` | `list[str]` | 可省 | — |
| `role` | `str` | 可省 | — |

### `CreateVolumeInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | — |
| `role` | `str` | 可省 | — |
| `vpc_config` | `dict` | 可省 | — |
| `vpc_config.vpc_id` | `str` | 必填 | — |
| `vpc_config.security_group_id` | `str` | 必填 | — |
| `vpc_config.v_switch_ids` | `list[str]` | 必填 | 最少项 `1` |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `dict` | 可省 | — |
| `agentic_fs_volume_config.server_addr` | `str` | 必填 | — |
| `agentic_fs_volume_config.user_id` | `int` | 可省 | 格式 `int32` |
| `agentic_fs_volume_config.group_id` | `int` | 可省 | 格式 `int32` |

### `CreateWarmPoolInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | — |
| `capacity_policy` | `WarmPoolCapacityPolicyInput` | 必填 | — |

### `E2BSnapshot`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | — |
| `name` | `str` | 可省 | — |
| `tag` | `str` | 可省 | — |
| `team_id` | `str` | 可省 | — |
| `team_name` | `str` | 可省 | — |
| `user_id` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `cpu_count` | `int 或 float` | 可省 | 格式 `float` |
| `memory_mb` | `int` | 可省 | 格式 `int32` |
| `source_sandbox_id` | `str` | 可省 | — |
| `created_time` | `str` | 可省 | — |
| `expired_time` | `str` | 可省 | — |
| `resource_tags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `str` | 可省 | — |

### `E2BTeam`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 可省 | — |
| `name` | `str` | 可省 | — |
| `user_id` | `str` | 可省 | — |
| `description` | `str` | 可省 | — |
| `created_time` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `allow_update_team_name` | `bool` | 可省 | — |
| `status` | `str` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |
| `read_only` | `bool` | 可省 | — |

### `E2BVolume`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 可省 | — |
| `name` | `str` | 可省 | — |
| `team_id` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `storage_class` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `status_reason` | `str` | 可省 | — |
| `created_at` | `str` | 可省 | — |
| `updated_at` | `str` | 可省 | — |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `AgenticFSVolumeConfig` | 可省 | — |
| `role` | `str` | 可省 | — |
| `vpc_config` | `dict` | 可省 | — |
| `vpc_config.vpc_id` | `str` | 可省 | — |
| `vpc_config.security_group_id` | `str` | 可省 | — |
| `vpc_config.v_switch_ids` | `list[str]` | 可省 | — |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | — |

### `HTTPHeaderRule`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `transform` | `HTTPHeaderTransform` | 必填 | — |

### `HTTPHeaderTransform`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `tls_skip_verify` | `bool` | 可省 | 服务默认 `False` |
| `headers` | `dict[str, str]` | 可省，仅输入 | 最多字段 `20`，每个字典值最多字符 `2048` |
| `header_value_replacements` | `list[HeaderValueReplacement]` | 可省，仅输入 | 最多项 `16` |

### `HeaderValueReplacement`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `placeholder` | `str` | 必填 | 最少字符 `8`，最多字符 `128` |
| `value` | `str` | 必填，仅输入 | — |

### `IPConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `ip_address` | `str` | 可省 | — |
| `description` | `str` | 可省 | — |

### `JuiceFSVolumeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | — |
| `base_url` | `str` | 必填 | — |
| `remote_dir` | `str` | 可省 | — |
| `token` | `str` | 必填，仅输入 | — |
| `args` | `list[str]` | 可省 | — |

### `L4Endpoint`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `host` | `str` | 必填 | — |
| `port` | `int` | 必填 | 格式 `int32` |
| `internal_port` | `int` | 必填 | 格式 `int32` |
| `protocol` | `str` | 必填 | — |

### `L4EndpointEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | 最少字符 `1` |
| `endpoint` | `L4Endpoint` | 必填 | — |

### `LayerTemplateMount`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `mount_dir` | `str` | 必填 | 正则 `^/` |
| `layer_templates` | `list[LayerTemplateRef]` | 必填 | 最少项 `1`，最多项 `1` |

### `LayerTemplateRef`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `layer_template_id` | `str` | 必填 | 最少字符 `1` |

### `LifecycleOnTimeout`

`'kill' / 'pause' / 'pause_filesystem'`。

### `ManagedIdentity`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最少字符 `1` |
| `session_policy` | `dict` | 可省 | — |
| `role_domains` | `list[str]` | 可省 | — |
| `fail_strategy` | `'block' / 'allow'` | 可省 | — |
| `oauth` | `OAuthConfiguration` | 可省 | — |

### `NetworkRules`

`dict[str, list[HTTPHeaderRule]]`。每个字典值最多项 `1`

### `OAuthConfiguration`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `m2m` | `list[OAuthProvider]` | 可省 | — |
| `user_federation` | `list[OAuthProvider]` | 可省 | — |
| `user_assertion_ref` | `str` | 可省 | 最少字符 `1` |
| `user_id` | `str` | 可省 | 最少字符 `1` |
| `authorization_state` | `str` | 可省 | 最少字符 `1` |
| `callback_url` | `str` | 可省 | 格式 `uri` |

user_assertion_ref 与 user_id 互斥。authorization_state 与 callback_url 成对提供，callback_url 使用 URI。凭据归属及可访问范围由服务校验。

### `OAuthProvider`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `provider` | `str` | 必填 | 最少字符 `1` |
| `scopes` | `list[str]` | 可省 | 每项最少字符 `1` |
| `credential_ref` | `str` | 可省 | 最少字符 `1` |
| `custom_parameters` | `dict` | 可省 | — |

### `OSSVolumeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `bucket_name` | `str` | 必填 | — |
| `bucket_path` | `str` | 可省 | — |
| `endpoint` | `str` | 必填 | — |
| `read_only` | `bool` | 可省 | — |

### `POPSuccess`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | — |

### `PauseSandboxRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `memory` | `bool` | 可省 | 服务默认 `True` |

### `PublicTemplate`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `qos` | `'economy' / 'default' / 'performance'` | 可省，仅读取 | — |
| `template_id` | `str` | 必填 | — |
| `name` | `str` | 必填 | — |
| `team_id` | `str` | 必填 | — |
| `team_name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `runtime_config` | `PublicTemplateRuntimeConfig` | 可省 | — |
| `build_config` | `PublicTemplateBuildConfig` | 可省 | — |
| `created_time` | `str` | 可省 | 格式 `date-time` |
| `status` | `PublicTemplateStatus` | 必填 | — |
| `resource_tags` | `list[dict]` | 必填 | — |
| `resource_tags[].tag_key` | `str` | 必填 | — |
| `resource_tags[].tag_value` | `str` | 必填 | — |
| `template_type` | `'default' / 'layer'` | 可省 | — |

### `PublicTemplateBuildConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `image` | `str` | 可省 | — |
| `network_config` | `PublicTemplateBuildNetworkConfig` | 可省 | — |
| `os_type` | `str` | 可省 | — |
| `start_command` | `str` | 可省 | — |
| `ready_command` | `str` | 可省 | — |
| `steps` | `list[PublicTemplateStep]` | 可省 | — |
| `install_storage_clients` | `bool` | 可省 | — |

### `PublicTemplateBuildNetworkConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str` | 可省 | — |
| `v_switch_id` | `str` | 可省 | — |
| `security_group_id` | `str` | 可省 | — |

### `PublicTemplateCache`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 可省 | — |
| `template_id` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `status_reason` | `str` | 可省 | — |
| `progress` | `int` | 可省 | 格式 `int32` |
| `created_time` | `str` | 可省 | — |
| `image_digest` | `str` | 可省 | — |
| `image_size_mb` | `int` | 可省 | 格式 `int32` |
| `ready_time` | `str` | 可省 | — |

### `PublicTemplateLogConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `project` | `str` | 可省 | — |
| `logstore` | `str` | 可省 | — |

### `PublicTemplateRuntimeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `cpu` | `int 或 float` | 可省 | 格式 `float` |
| `memory_size` | `int` | 可省 | 格式 `int32` |
| `disk_size` | `int` | 可省 | 格式 `int32` |
| `allow_internet_access` | `bool` | 可省 | — |
| `egress_vpc_config` | `PublicTemplateVPCConfig` | 可省 | — |
| `allowed_vpcs` | `list[str]` | 可省 | — |
| `log_config` | `PublicTemplateLogConfig` | 可省 | — |

### `PublicTemplateStatus`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `state` | `'building' / 'ready' / 'updating' / 'updateFailed' / 'error'` | 必填 | — |
| `reason` | `PublicTemplateStatusReason` | 可省 | — |
| `finished_at` | `str` | 可省 | 格式 `date-time` |

### `PublicTemplateStatusReason`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `message` | `str` | 可省 | — |
| `step` | `str` | 可省 | — |

### `PublicTemplateStep`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `type` | `str` | 可省 | — |
| `args` | `list[str]` | 可省 | — |

### `PublicTemplateVPCConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str` | 可省 | — |
| `security_group_id` | `str` | 可省 | — |
| `v_switch_ids` | `list[str]` | 可省 | — |
| `role` | `str` | 可省 | — |

### `PublicUpdateTemplateBuildConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `image` | `str / None` | 可省 | — |
| `network_config` | `PublicUpdateTemplateBuildNetworkConfig / None` | 可省 | — |
| `registry_config` | `PublicUpdateTemplateRegistryConfig / None` | 可省 | — |
| `start_command` | `str / None` | 可省 | — |
| `ready_command` | `str / None` | 可省 | — |
| `steps` | `list[TemplateBuildStep] / None` | 可省 | — |
| `install_storage_clients` | `bool / None` | 可省 | — |

### `PublicUpdateTemplateBuildNetworkConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str / None` | 可省 | — |
| `v_switch_id` | `str / None` | 可省 | — |
| `security_group_id` | `str / None` | 可省 | — |

### `PublicUpdateTemplateInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `runtime_config` | `PublicUpdateTemplateRuntimeConfig / None` | 可省 | — |
| `build_config` | `PublicUpdateTemplateBuildConfig / None` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance' / None` | 可省 | — |

### `PublicUpdateTemplateLogConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `project` | `str / None` | 可省 | — |
| `logstore` | `str / None` | 可省 | — |

### `PublicUpdateTemplateRegistryAuthConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `user_name` | `str / None` | 可省 | — |
| `password` | `str / None` | 可省 | — |

### `PublicUpdateTemplateRegistryCertConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `insecure` | `bool / None` | 可省 | — |

### `PublicUpdateTemplateRegistryConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `auth_config` | `PublicUpdateTemplateRegistryAuthConfig / None` | 可省 | — |
| `cert_config` | `PublicUpdateTemplateRegistryCertConfig / None` | 可省 | — |

### `PublicUpdateTemplateRuntimeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `cpu` | `int 或 float / None` | 可省 | ≥ `1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int / None` | 可省 | ≥ `1`，格式 `int32` |
| `disk_size` | `int / None` | 可省 | ≥ `1`，格式 `int32` |
| `allow_internet_access` | `bool / None` | 可省 | — |
| `egress_vpc_config` | `PublicUpdateTemplateVPCConfig / None` | 可省 | — |
| `allowed_vpcs` | `list[str] / None` | 可省 | — |
| `log_config` | `PublicUpdateTemplateLogConfig / None` | 可省 | — |

### `PublicUpdateTemplateVPCConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str / None` | 可省 | — |
| `security_group_id` | `str / None` | 可省 | — |
| `v_switch_ids` | `list[str] / None` | 可省 | — |
| `role` | `str / None` | 可省 | — |

### `PublicWarmPool`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 可省 | — |
| `template_id` | `str` | 可省 | — |
| `capacity_policy` | `WarmPoolCapacityPolicy` | 可省 | — |
| `deleting` | `bool` | 可省 | — |
| `source_unavailable` | `bool` | 可省 | — |
| `target_capacity` | `int` | 可省 | 格式 `int64` |
| `ready` | `int / None` | 可省 | 格式 `int64` |
| `preparing` | `int / None` | 可省 | 格式 `int64` |
| `releasing` | `int / None` | 可省 | 格式 `int64` |
| `capacity_observed_time` | `str / None` | 可省 | — |
| `current_error` | `str / None` | 可省 | — |

### `PublicWarmPoolConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 可省 | — |
| `template_id` | `str` | 可省 | — |
| `capacity_policy` | `WarmPoolCapacityPolicy` | 可省 | — |
| `deleting` | `bool` | 可省 | — |

### `Quota`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `tag_value` | `str` | 可省 | — |
| `cpu` | `int 或 float` | 可省 | ≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int` | 可省 | ≥ `-1`，格式 `int32` |
| `instance_count` | `int` | 可省 | 格式 `int32` |
| `scaling_cpu_per_minute` | `int` | 可省 | 格式 `int64` |
| `create_snapshot_concurrency` | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | `int` | 可省 | 格式 `int32` |

### `QuotaUsage`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `cpu` | `int 或 float` | 可省 | ≥ `0`，格式 `float` |
| `memory_size` | `int` | 可省 | ≥ `0`，格式 `int32` |
| `instance_count` | `int` | 可省 | 格式 `int64` |
| `scaling_cpu_per_minute` | `int 或 float` | 可省 | 格式 `double` |
| `create_snapshot_concurrency` | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | `int` | 可省 | 格式 `int32` |

### `Sandbox`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `state` | `SandboxState` | 必填 | — |
| `pause_mode` | `'full' / 'filesystem'` | 可省 | — |
| `created_at` | `str` | 可省 | 格式 `date-time` |
| `updated_at` | `str` | 可省 | 格式 `date-time` |
| `started_at` | `str` | 可省 | 格式 `date-time` |
| `metadata` | `dict[str, str]` | 可省 | — |
| `cpu` | `int 或 float` | 可省，仅读取 | — |
| `memory_size` | `int` | 可省，仅读取 | 格式 `int32` |
| `disk_size` | `int` | 可省，仅读取 | 格式 `int32` |
| `network` | `SandboxNetwork` | 可省 | — |
| `resource_tags` | `list[Tag]` | 可省 | — |
| `template_id` | `str` | 可省 | — |
| `template_name` | `str` | 可省 | — |
| `snapshot_id` | `str` | 可省 | — |
| `end_at` | `str` | 可省 | 格式 `date-time` |
| `timeout` | `int` | 可省 | 格式 `int64` |
| `on_timeout` | `LifecycleOnTimeout` | 必填 | — |
| `auto_resume` | `bool` | 必填 | — |
| `idle_timeout` | `int` | 可省 | 格式 `int64` |
| `paused_retention` | `int` | 可省 | 格式 `int64` |

### `SandboxConnection`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `state` | `SandboxState` | 必填 | — |
| `pause_mode` | `'full' / 'filesystem'` | 可省 | — |
| `created_at` | `str` | 可省 | 格式 `date-time` |
| `updated_at` | `str` | 可省 | 格式 `date-time` |
| `started_at` | `str` | 可省 | 格式 `date-time` |
| `metadata` | `dict[str, str]` | 可省 | — |
| `cpu` | `int 或 float` | 可省，仅读取 | — |
| `memory_size` | `int` | 可省，仅读取 | 格式 `int32` |
| `disk_size` | `int` | 可省，仅读取 | 格式 `int32` |
| `network` | `SandboxNetwork` | 可省 | — |
| `resource_tags` | `list[Tag]` | 可省 | — |
| `template_id` | `str` | 可省 | — |
| `template_name` | `str` | 可省 | — |
| `snapshot_id` | `str` | 可省 | — |
| `end_at` | `str` | 可省 | 格式 `date-time` |
| `timeout` | `int` | 可省 | 格式 `int64` |
| `on_timeout` | `LifecycleOnTimeout` | 必填 | — |
| `auto_resume` | `bool` | 必填 | — |
| `idle_timeout` | `int` | 可省 | 格式 `int64` |
| `paused_retention` | `int` | 可省 | 格式 `int64` |
| `domain` | `str` | 必填 | — |
| `access_token` | `str` | 必填 | — |
| `traffic_access_token` | `str` | 可省 | — |

### `SandboxConnectionEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox` | `SandboxConnection` | 必填 | — |

### `SandboxEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox` | `Sandbox` | 必填 | — |

### `SandboxError`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | — |

### `SandboxList`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | 最少字符 `1` |
| `sandboxes` | `list[Sandbox]` | 必填 | — |
| `max_results` | `int` | 必填 | ≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str` | 可省 | 最少字符 `1` |

### `SandboxNetwork`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `allow_public_traffic` | `bool` | 可省 | — |
| `mask_request_host` | `str` | 可省 | — |
| `allow_internet_access` | `bool` | 可省 | — |
| `allow_out` | `list[str]` | 可省 | — |
| `deny_out` | `list[str]` | 可省 | — |

### `SandboxState`

`'running' / 'pausing' / 'paused' / 'resuming' / 'snapshotting' / 'pause_fail' / 'resume_fail' / 'snapshot_failed' / 'terminated'`。

### `SandboxVolumeMount`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最少字符 `1` |
| `path` | `str` | 必填 | 正则 `^/` |

name 是当前 Team 下的卷名。path 使用规范化绝对路径，同一请求可多次绑定同一卷，每个目录只能出现一次。根目录、系统目录和隐藏目录禁止挂载，服务还会校验现有绑定和卷身份配置。

### `SnapshotEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | — |
| `snapshot` | `E2BSnapshot` | 必填 | — |

### `SnapshotListResponse`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `snapshots` | `list[E2BSnapshot]` | 必填 | — |
| `next_token` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 格式 `int32` |

### `Tag`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `tag_key` | `str` | 必填 | 最少字符 `1` |
| `tag_value` | `str` | 必填 | — |

### `TeamEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | — |
| `team` | `E2BTeam` | 必填 | — |

### `TeamQuotaEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `quota` | `Quota` | 必填 | — |
| `usage` | `QuotaUsage` | 必填 | — |
| `request_id` | `str` | 必填 | — |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |

### `TeamQuotaInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `cpu` | `int 或 float` | 可省 | ≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int` | 可省 | ≥ `-1`，格式 `int32` |
| `instance_count` | `int` | 可省 | 格式 `int32` |
| `scaling_cpu_per_minute` | `int / None` | 可省 | 格式 `int64` |
| `create_snapshot_concurrency` | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | `int` | 可省 | 格式 `int32` |

### `TemplateBuildStep`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `type` | `'USER' / 'WORKDIR' / 'ENV' / 'RUN'` | 必填 | — |
| `args` | `list[str]` | 必填 | 每项正则 `^[^\u0000]*$` |

各步骤按数组顺序执行，args 的每一项都是字符串且不含 NUL。非空步骤仅适用于 linux-amd64，服务归一化后的 steps JSON 上限为 16 KiB。

| type | args 的值及顺序 |
| --- | --- |
| `USER` | 用户名或十进制 UID，可附同类型的组，如 `app:app` 或 `1000:1000`。可选第二项是字符串 `"true"` 或 `"false"`，控制免密 sudo。 |
| `WORKDIR` | 一个非空路径。相对路径基于当前工作目录，初始目录为根目录。 |
| `ENV` | 一对或多对键和值，项数为偶数，例如 `["MODE", "test"]`。键符合 `^[A-Za-z_][A-Za-z0-9_]*$`，值允许空字符串，不能含 CR、LF 或 NUL。 |
| `RUN` | 第一项为非空命令，可选第二项为本条命令使用的用户名或十进制 UID。省略或传空字符串沿用当前用户。 |

### `TemplateCacheEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | — |
| `template_cache` | `PublicTemplateCache` | 必填 | — |

### `TemplateEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | — |
| `template` | `PublicTemplate` | 必填 | — |

### `UpdateApiKeyInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `expire_time` | `str` | 可省 | — |
| `ip_whitelist` | `list[IPConfig] / None` | 可省 | — |
| `ip_blacklist` | `list[IPConfig] / None` | 可省 | — |
| `allowed_vpcs` | `list[str] / None` | 可省 | — |

### `UpdateNetworkRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `allow_out` | `list[str]` | 可省 | — |
| `deny_out` | `list[str]` | 可省 | — |
| `allow_internet_access` | `bool` | 可省 | — |
| `rules` | `NetworkRules` | 可省 | — |

### `UpdateSandboxRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `timeout` | `int` | 可省 | ≥ `1`，≤ `604740` |
| `idle_timeout` | `int / None` | 可省 | ≥ `1`，格式 `int64` |
| `network` | `UpdateNetworkRequest` | 可省 | — |
| `volume_mounts` | `list[SandboxVolumeMount]` | 可省 | 最少项 `1`，最多项 `50`，元素唯一 |

### `UpdateTeamInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `description` | `str` | 可省 | — |
| `name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

### `UpdateVolumeInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | — |
| `role` | `str / None` | 可省 | — |
| `vpc_config` | `dict / None` | 可省 | — |
| `vpc_config.vpc_id` | `str` | 必填 | — |
| `vpc_config.security_group_id` | `str` | 必填 | — |
| `vpc_config.v_switch_ids` | `list[str]` | 必填 | 最少项 `1` |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `dict` | 可省 | — |
| `agentic_fs_volume_config.server_addr` | `str` | 必填 | — |
| `agentic_fs_volume_config.user_id` | `int` | 可省 | 格式 `int32` |
| `agentic_fs_volume_config.group_id` | `int` | 可省 | 格式 `int32` |

### `UpdateWarmPoolInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `capacity_policy` | `WarmPoolCapacityPolicyInput` | 必填 | — |

### `VPCConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str` | 可省 | — |
| `security_group_id` | `str` | 可省 | — |
| `v_switch_ids` | `list[str]` | 可省 | — |

### `VolumeEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | — |
| `volume` | `E2BVolume` | 必填 | — |

### `VolumeMounts`

`list[SandboxVolumeMount]`。最多项 `50`，元素唯一

### `WarmPoolCapacityPolicy`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `min_ready_sandboxes` | `int` | 可省 | 格式 `int64` |
| `scheduled_policies` | `list[WarmPoolScheduledPolicy]` | 可省 | — |

### `WarmPoolCapacityPolicyInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `min_ready_sandboxes` | `int` | 必填 | 格式 `int64` |
| `scheduled_policies` | `list[WarmPoolScheduledPolicyInput]` | 可省 | — |

### `WarmPoolEnvelope`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `code` | `str` | 必填 | — |
| `message` | `str` | 必填 | — |
| `request_id` | `str` | 必填 | — |
| `warm_pool` | `PublicWarmPool` | 必填 | — |

### `WarmPoolScheduledPolicy`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `schedule_expression` | `str` | 可省 | — |
| `start_time` | `str` | 可省 | — |
| `end_time` | `str` | 可省 | — |
| `time_zone` | `str` | 可省 | — |
| `target` | `int` | 可省 | 格式 `int64` |

### `WarmPoolScheduledPolicyInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | — |
| `schedule_expression` | `str` | 必填 | — |
| `start_time` | `str` | 可省 | — |
| `end_time` | `str` | 可省 | — |
| `time_zone` | `str` | 可省 | — |
| `target` | `int` | 必填 | 格式 `int64` |
