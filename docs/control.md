# 控制方法、参数与返回值

这些方法适用于 Python SDK 0.0.1 候选版。请使用已开放 `2026-12-15` API 的地域。若遇到 `InvalidVersion`，可先用团队列表检查地域支持情况。[检查地域](README.md#判断地域是否提供此版本)

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
```

把示例中的资源 ID 和镜像地址 `image` 换成自己的值。创建 OSS 卷时，`oss_volume_config={"bucket_name": "你的存储桶名称", "endpoint": "oss-cn-hangzhou.aliyuncs.com"}`，`role_arn` 是用于挂载的角色 ARN。设置配额时，`cpu_limit` 以 vCPU 为单位，`memory_limit_mb` 以 MB 为单位。

异步查询用 `await client.AsyncTeam.get_info(...)`。同步和异步的 `list(...)` 都直接返回分页器 `pages`。用 `pages.has_next` 判断是否还有下一页。

| 分页方法 | 入参 | 出参 |
| --- | --- | --- |
| `pages.next_items()`，异步为 `await pages.next_items()` | `request_timeout`、`api_headers`（均可省略） | 本页记录列表。例如 `Team.list` 对应 `list[TeamInfo]`。 |

各方法还可传 `request_timeout`（请求超时秒数）和 `api_headers`（请求头字典）。支持 `client_token` 的地域允许在 24 小时内对同一次创建使用相同值和参数重试。

嵌套配置用字典填写，字段见页末。`env_vars` 和 `metadata` 中自定义的键保持原样。返回值为 `UNSET` 表示该字段缺省，`None` 表示该字段为空。

## Team

### `Team.create`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `description` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

**出参**　`TeamCreateResult`。可读取 `result.team.team_id`、`result.team.name`。

```python
result = client.Team.create(name="reports", description="Report jobs")
print(result.team.team_id, result.team.name)
```

### `Team.list`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None`，最少字符 `1` |
| `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

**出参**　`CloudPaginator[TeamInfo, TeamPage]`。`pages.next_items()` 返回本页列表，每项可读取 `item.name`。

```python
pages = client.Team.list(max_results=20)
items = pages.next_items()
print([item.name for item in items])
```

### `Team.get_info`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |

**出参**　`TeamGetResult`。可读取 `result.team.team_id`、`result.team.name`。

```python
result = client.Team.get_info(team_id=team_id)
print(result.team.team_id, result.team.name)
```

### `Team.update`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `description` | `str` | 可省 | — |
| `name` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

**出参**　`TeamUpdateResult`。可读取 `result.team.team_id`、`result.team.name`。

```python
result = client.Team.update(team_id=team_id, description="Daily report jobs")
print(result.team.team_id, result.team.name)
```

### `Team.delete`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`、`result.request_id`。

```python
result = client.Team.delete(team_id=team_id)
print(dict(result))
```

## ApiKey

### `ApiKey.create`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 可省 | — |
| `expire_time` | `str` | 可省 | — |
| `ip_whitelist` | `list[IPConfig]` | 可省 | — |
| `ip_blacklist` | `list[IPConfig]` | 可省 | — |
| `allowed_vpcs` | `list[str] / None` | 可省 | 省略、传 None 或 [] 均允许从任意 VPC 使用 |

**出参**　`ApiKeyCreateResult`。可读取 `result.api_key.api_key_id`、`result.api_key.api_key_value`。

```python
result = client.ApiKey.create(team_id=team_id, name="reports-reader")
print(result.api_key.api_key_id)
```

### `ApiKey.list`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `resource_group_id` | `str` | 可省 | — |
| `user_id` | `str` | 可省 | — |

**出参**　`CloudPaginator[ApiKeyInfo, ApiKeyPage]`。`pages.next_items()` 返回本页列表，每项可读取 `item.api_key_id`。

```python
pages = client.ApiKey.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.api_key_id for item in items])
```

### `ApiKey.get_info`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |

**出参**　`ApiKeyGetResult`。可读取 `result.api_key.api_key_id`。

```python
result = client.ApiKey.get_info(team_id=team_id, api_key_id=api_key_id)
print(result.api_key.api_key_id)
```

### `ApiKey.update`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |
| `name` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `expire_time` | `str` | 可省 | — |
| `ip_whitelist` | `list[IPConfig] / None` | 可省 | 与黑名单不能同时非空。传列表时，未填或为 None 的黑名单会清空 |
| `ip_blacklist` | `list[IPConfig] / None` | 可省 | 传列表时，未填或为 None 的白名单会清空。两份名单都未传列表时保留原值 |
| `allowed_vpcs` | `list[str] / None` | 可省 | 省略或传 None 保留，[] 清空 |
| `empty_body` | `bool` | 可省 | 单独传 True 清空全部 IP 和 VPC 来源限制 |

**出参**　`ApiKeyUpdateResult`。可读取 `result.api_key.api_key_id`。

```python
result = client.ApiKey.update(team_id=team_id, api_key_id=api_key_id, status="inactive")
print(result.api_key.api_key_id)
```

### `ApiKey.reset`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |

**出参**　`ApiKeyResetResult`。可读取 `result.api_key.api_key_id`、`result.api_key.api_key_value`。

```python
result = client.ApiKey.reset(team_id=team_id, api_key_id=api_key_id)
print(result.api_key.api_key_id)
```

### `ApiKey.delete`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`、`result.request_id`。

```python
result = client.ApiKey.delete(team_id=team_id, api_key_id=api_key_id)
print(dict(result))
```

## Quota

### `Quota.list`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |

**出参**　`CloudPaginator[QuotaInfo, QuotaPage]`。`pages.next_items()` 返回本页列表，每项可读取 `item.tag_value`。

```python
pages = client.Quota.list(max_results=20)
items = pages.next_items()
print([item.tag_value for item in items])
```

### `Quota.get_info`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |

**出参**　`QuotaGetResult`。可读取 `result.quota.cpu`、`result.usage.cpu`。

```python
result = client.Quota.get_info(team_id=team_id)
print(result.quota.cpu)
```

### `Quota.update`

**入参**　至少传一项配额。

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `cpu` | `int 或 float` | 可省 | 单位 vCPU。与 memory_size 同时传 -1 可清除两项配额。≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int` | 可省 | 单位 MB。≥ `-1`，格式 `int32` |
| `instance_count` | `int` | 可省 | 格式 `int32` |
| `scaling_cpu_per_minute` | `int / None` | 可省 | 每分钟可新增的 vCPU 核数。0 禁止增加，-1 使用账号共享额度，省略或传 None 保留。格式 `int64` |
| `create_snapshot_concurrency` | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | `int` | 可省 | 格式 `int32` |

**出参**　`QuotaUpdateResult`。可读取 `result.quota.cpu`、`result.usage.cpu`。

```python
result = client.Quota.update(team_id=team_id, cpu=cpu_limit, memory_size=memory_limit_mb)
print(result.quota.cpu)
```

### `Quota.delete`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`、`result.request_id`。

```python
result = client.Quota.delete(team_id=team_id)
print(dict(result))
```

## Sandbox

### `Sandbox.create`

**入参**　从 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 中选择一项。

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `client_token` | `str` | 可省 | 最少字符 `1` |
| `template_id` | `str` | 可省 | 最少字符 `1` |
| `template_name` | `str` | 可省 | 最少字符 `1` |
| `snapshot_id` | `str` | 可省 | 格式 `uuid` |
| `snapshot_name` | `str` | 可省 | 格式 `TeamName/name[:tag]`。最少字符 `1` |
| `timeout` | `int` | 可省 | 总时长（秒）。省略或传 0 时使用地域默认值，1 至 59 按 60 秒计算。≥ `0`，≤ `604800`，格式 `int32` |
| `on_timeout` | `LifecycleOnTimeout` | 可省 | 服务默认 `kill` |
| `auto_resume` | `bool` | 可省 | 服务默认 `False` |
| `idle_timeout` | `int` | 可省 | 空闲时长（秒），须小于实际总时长。≥ `1`，格式 `int64` |
| `paused_retention` | `int` | 可省 | 暂停后的保留秒数。格式 `int64` |
| `metadata` | `dict[str, str]` | 可省 | 自定义键值，不能使用平台保留键 |
| `env_vars` | `dict[str, str]` | 可省 | — |
| `resource_tags` | `list[Tag]` | 可省 | — |
| `network` | `CreateNetwork` | 可省 | — |
| `iam` | `CreateIAM` | 可省 | — |
| `ingress_vpc_config` | `VPCConfig` | 可省 | — |
| `egress_vpc_config` | `VPCConfig` | 可省 | — |
| `volume_mounts` | `VolumeMounts` | 可省 | — |
| `sandbox_id` | `str` | 可省 | 自定义实例 ID。最少字符 `1` |
| `layer_template_mounts` | `list[LayerTemplateMount]` | 可省 | — |

**出参**　`Sandbox`。可读取 `sb.sandbox_id`、`sb.result.sandbox.state`。

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, timeout=300)
print(sb.sandbox_id, sb.result.sandbox.state)
```

### `Sandbox.list`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `next_token` | `str / None` | 可省 | 服务默认 `None`，最少字符 `1` |
| `template_id` | `str` | 可省 | 最少字符 `1` |
| `max_results` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100` |
| `state` | `list[SandboxState]` | 可省 | 按状态筛选，例如 `["terminated"]` |
| `resource_tags` | `list[Tag]` | 可省 | — |

**出参**　`CloudPaginator[SandboxInfo, SandboxPage]`。`pages.next_items()` 返回本页列表，每项可读取 `item.sandbox_id`。

```python
pages = client.Sandbox.list(team_id=team_id, state=["running"], max_results=20)
items = pages.next_items()
print([item.sandbox_id for item in items])
```

### `Sandbox.get_info`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |

**出参**　`SandboxInfo`。可读取 `result.sandbox_id`、`result.state`。

```python
result = client.Sandbox.get_info(team_id=team_id, sandbox_id=sandbox_id)
print(result.sandbox_id, result.state)
```

### `Sandbox.update`

**入参**　`timeout`、`idle_timeout`、`network`、`volume_mounts` 至少传一项。

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 该团队使用本版接口创建且正在运行的实例 ID。最少字符 `1` |
| `timeout` | `int` | 可省 | 总时长（秒）。1 至 59 按 60 秒计算。≥ `1`，≤ `604740` |
| `idle_timeout` | `int / None` | 可省 | 空闲时长（秒），须小于实际总时长。None 取消空闲超时。≥ `1`，格式 `int64` |
| `network` | `UpdateNetworkRequest` | 可省 | 完整的新网络规则 |
| `volume_mounts` | `list[SandboxVolumeMount]` | 可省 | 完整挂载列表，原有项顺序不变，新卷加在末尾。最少项 `1`，最多项 `50`，元素唯一 |

**出参**　`SandboxInfo`。可读取 `result.sandbox_id`、`result.state`。

```python
result = client.Sandbox.update(team_id=team_id, sandbox_id=sandbox_id, timeout=420)
print(result.sandbox_id, result.state)
```

### `Sandbox.pause`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |
| `memory` | `bool` | 可省 | 支持的模板可传 False，仅保存文件系统。服务默认 `True` |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`、`result.request_id`。

```python
result = client.Sandbox.pause(team_id=team_id, sandbox_id=sandbox_id, memory=True)
print(dict(result))
```

### `Sandbox.connect`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |
| `timeout` | `int` | 可省 | 运行秒数，仅延长剩余运行时间。服务默认 `300`，≥ `1`，≤ `604740` |
| `memory` | `bool` | 可省 | 从仅保留文件系统的暂停状态恢复时传 False。服务默认 `True` |

**出参**　`Sandbox`。可读取 `sb.sandbox_id`、`sb.result.sandbox.state`。

```python
sb = client.Sandbox.connect(team_id=team_id, sandbox_id=sandbox_id, timeout=300)
print(sb.sandbox_id, sb.result.sandbox.state)
```

### `Sandbox.kill`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`、`result.request_id`。

```python
result = client.Sandbox.kill(team_id=team_id, sandbox_id=sandbox_id)
print(dict(result))
```

### `Sandbox.allocate_l4_endpoint`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 创建时已设置 ingress_vpc_config 的运行中实例 ID。最少字符 `1` |
| `internal_port` | `int` | 必填 | 不能映射管理端口 49983。≥ `1`，≤ `65535`，格式 `int32` |
| `protocol` | `str` | 可省 | 仅支持 TCP，大小写均可。服务默认 `tcp` |

**出参**　`L4EndpointInfo`。可读取 `result.host`、`result.port`。

```python
result = client.Sandbox.allocate_l4_endpoint(team_id=team_id, sandbox_id=sandbox_id, internal_port=8080)
print(result.host, result.port)
```

## Template

### `Template.create`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `client_token` | `str` | 可省 | 最少字符 `1` |
| `name` | `str` | 必填 | 团队内唯一的模板名称。普通模板 最少字符 `1`，Layer 模板 正则 `\S` |
| `runtime_config` | `CreateTemplateRuntimeConfig / None` | 可省 | Layer 模板只可省略或传 None |
| `build_config` | `CreateTemplateBuildConfig / CreateLayerTemplateBuildConfig / FinalTemplateRecipe` | 必填 | image 必填。普通模板也可传 `client.Template().from_image(image)` 返回的配方 |
| `resource_tags` | `list[dict]` | 可省 | — |
| `template_type` | `'default' / 'layer'` | 普通模板可省，Layer 模板必填 | Layer 的 build_config 仅接受 image、vpc_config、registry_config。普通模板 服务默认 `default` |
| `qos` | `None` | 仅适用于 Layer 模板，可省 | — |

**出参**　`TemplateCreateResult`。可读取 `result.template.template_id`、`result.template.status.state`。

```python
result = client.Template.create(team_id=team_id, name="reports", build_config={"image": image})
print(result.template.template_id, result.template.status.state)
```

### `Template.list`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `max_results` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `resource_tags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `str` | 可省 | — |

**出参**　`CloudPaginator[TemplateInfo, TemplatePage]`。`pages.next_items()` 返回本页列表，每项可读取 `item.template_id`、`item.status.state`。

```python
pages = client.Template.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.template_id for item in items])
```

### `Template.get_info`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `template_id` | `str` | 必填 | — |

**出参**　`TemplateGetResult`。可读取 `result.template.template_id`、`result.template.status.state`。

```python
result = client.Template.get_info(team_id=team_id, template_id=template_id)
print(result.template.template_id, result.template.status.state)
```

### `Template.update`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `template_id` | `str` | 必填 | 二代普通模板 ID |
| `runtime_config` | `PublicUpdateTemplateRuntimeConfig / None` | 可省 | 省略的字段保留原值。允许为空的字段传 None 恢复默认值，列表须完整填写 |
| `build_config` | `PublicUpdateTemplateBuildConfig / None` | 可省 | 省略的字段保留原值。允许为空的字段传 None 恢复默认值，列表须完整填写 |
| `qos` | `'economy' / 'default' / 'performance' / None` | 可省 | 普通模板套餐。单独传入，None 恢复默认值 |

**出参**　`TemplateUpdateResult`。可读取 `result.template.template_id`、`result.template.status.state`。

```python
result = client.Template.update(team_id=team_id, template_id=template_id, qos="default")
print(result.template.template_id, result.template.status.state)
```

### `Template.delete`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `template_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`、`result.request_id`。

```python
result = client.Template.delete(team_id=team_id, template_id=template_id)
print(dict(result))
```

## Snapshot

### `Snapshot.create`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `client_token` | `str` | 可省 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 该团队使用本版接口创建的实例 ID |
| `snapshot_retention` | `int` | 可省 | 快照保留秒数，省略时使用地域默认值。格式 `int64` |
| `name` | `str` | 可省 | — |
| `resource_tags` | `list[dict]` | 可省 | — |

**出参**　`SnapshotCreateResult`。可读取 `result.snapshot.snapshot_id`。

```python
result = client.Snapshot.create(team_id=team_id, sandbox_id=sandbox_id, name="reports-before-update")
print(result.snapshot.snapshot_id)
```

### `Snapshot.list`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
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

**出参**　`CloudPaginator[SnapshotInfo, SnapshotPage]`。`pages.next_items()` 返回本页列表，每项可读取 `item.snapshot_id`。

```python
pages = client.Snapshot.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.snapshot_id for item in items])
```

### `Snapshot.get_info`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `snapshot_id` | `str` | 必填 | — |

**出参**　`SnapshotGetResult`。可读取 `result.snapshot.snapshot_id`。

```python
result = client.Snapshot.get_info(team_id=team_id, snapshot_id=snapshot_id)
print(result.snapshot.snapshot_id)
```

### `Snapshot.delete`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `snapshot_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`、`result.request_id`。

```python
result = client.Snapshot.delete(team_id=team_id, snapshot_id=snapshot_id)
print(dict(result))
```

## Volume

### `Volume.create`

**入参**　四种存储配置任选一项。

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | — |
| `role` | `str` | 可省 | OSS、Agentic Bucket 或 AgenticFS 使用的角色 ARN |
| `vpc_config` | `dict` | 可省 | AgenticFS 或 JuiceFS 使用的 VPC 配置 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `dict` | 可省 | — |

**出参**　`VolumeCreateResult`。可读取 `result.volume.volume_id`。

```python
result = client.Volume.create(team_id=team_id, name="reports", oss_volume_config=oss_volume_config, role=role_arn)
print(result.volume.volume_id)
```

### `Volume.list`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 可省 | — |
| `status` | `'CREATING' / 'AVAILABLE' / 'ERROR' / 'DELETING'` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `user_id` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |
| `storage_class` | `'OSS' / 'AGENTIC_BUCKET' / 'AGENTIC_FS' / 'JUICE_FS'` | 可省 | — |

**出参**　`CloudPaginator[VolumeInfo, VolumePage]`。`pages.next_items()` 返回本页列表，每项可读取 `item.volume_id`。

```python
pages = client.Volume.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.volume_id for item in items])
```

### `Volume.get_info`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `str` | 必填 | — |

**出参**　`VolumeGetResult`。可读取 `result.volume.volume_id`。

```python
result = client.Volume.get_info(team_id=team_id, volume_id=volume_id)
print(result.volume.volume_id)
```

### `Volume.update`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `str` | 必填 | 状态为 AVAILABLE 或 ERROR 的卷 ID |
| `oss_volume_config` | `OSSVolumeConfig` | 可省 | — |
| `role` | `str / None` | 可省 | 省略保留，None 清除 |
| `vpc_config` | `dict / None` | 可省 | 省略保留，None 清除。传字典时填写完整配置 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `dict` | 可省 | — |

**出参**　`VolumeUpdateResult`。可读取 `result.volume.volume_id`。

```python
result = client.Volume.update(team_id=team_id, volume_id=volume_id, role=role_arn)
print(result.volume.volume_id)
```

### `Volume.delete`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`、`result.request_id`。

```python
result = client.Volume.delete(team_id=team_id, volume_id=volume_id)
print(dict(result))
```

## TemplateCache

### `TemplateCache.create`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

**出参**　`TemplateCacheCreateResult`。可读取 `result.template_cache.status`。

```python
result = client.TemplateCache.create(team_id=team_id, template_id=template_id)
print(result.template_cache.status)
```

### `TemplateCache.list`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 可省 | — |
| `status` | `str` | 可省 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |

**出参**　`CloudPaginator[TemplateCacheInfo, TemplateCachePage]`。`pages.next_items()` 返回本页列表，每项可读取 `item.status`。

```python
pages = client.TemplateCache.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.status for item in items])
```

### `TemplateCache.get_info`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | — |
| `team_id` | `str` | 必填 | — |

**出参**　`TemplateCacheGetResult`。可读取 `result.template_cache.status`。

```python
result = client.TemplateCache.get_info(team_id=team_id, template_id=template_id)
print(result.template_cache.status)
```

### `TemplateCache.delete`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `template_id` | `str` | 必填 | — |
| `team_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`、`result.request_id`。

```python
result = client.TemplateCache.delete(team_id=team_id, template_id=template_id)
print(dict(result))
```

## WarmPool

### `WarmPool.create`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |
| `capacity_policy` | `WarmPoolCapacityPolicyInput` | 必填 | — |

**出参**　`WarmPoolCreateResult`。可读取 `result.warm_pool.template_id`。

```python
result = client.WarmPool.create(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 1})
print(result.warm_pool.template_id)
```

### `WarmPool.list`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `max_results` | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 可省 | 服务默认 `None` |

**出参**　`CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`。`pages.next_items()` 返回本页列表，每项可读取 `item.template_id`。

```python
pages = client.WarmPool.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.template_id for item in items])
```

### `WarmPool.get_info`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

**出参**　`WarmPoolGetResult`。可读取 `result.warm_pool.template_id`、`result.warm_pool.ready`、`result.warm_pool.target_capacity`、`result.warm_pool.current_error`。

```python
result = client.WarmPool.get_info(team_id=team_id, template_id=template_id)
print(result.warm_pool.template_id)
```

### `WarmPool.update`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |
| `capacity_policy` | `WarmPoolCapacityPolicyInput` | 必填 | — |

**出参**　`WarmPoolUpdateResult`。可读取 `result.warm_pool.template_id`。

```python
result = client.WarmPool.update(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 0})
print(result.warm_pool.template_id)
```

### `WarmPool.delete`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `template_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可读取 `result.code`、`result.message`、`result.request_id`、`result.api_metadata.headers.get("retry-after")`。

```python
result = client.WarmPool.delete(team_id=team_id, template_id=template_id)
print(dict(result))
```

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

镜像仓库需要认证时，在 `registry_config["auth_config"]` 中同时填写 `user_name` 和 `password`。其他情况下可省略或传空字典。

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

`user_assertion_ref` 和 `user_id` 最多填一项。`authorization_state` 和 `callback_url` 需同时填写，后者使用 URI。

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

`name` 填当前 Team 的卷名，`path` 填实例内的绝对路径。同一卷可以挂到不同目录，每个目录只可使用一次。根目录、系统目录和隐藏目录不能挂载。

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

按列表顺序执行。每个 `args` 都是字符串列表，字符串不能含空字符。自定义步骤只支持 `linux-amd64`，整份步骤按服务的 JSON 格式计算最多 16 KiB。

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
