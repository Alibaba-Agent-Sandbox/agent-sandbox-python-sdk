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

嵌套输入用字典填写，字段见页末。`env_vars` 和 `metadata` 中自定义的键保持原样。

出参表使用 Python 属性名。`可缺` 表示缺少该字段时读取为 `UNSET`，标明“缺值时为 None”的字段直接返回 `None`。嵌套字段的返回情况以父对象有值为前提，`[]` 表示列表中的一项。资源和列表项也可通过 `api_metadata`、`extra_fields` 读取响应信息和其他字段。

## Team

### `Team.create`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `name` | `str` | 可省 | — |
| `description` | `str` | 可省 | — |
| `resource_group_id` | `str` | 可省 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

**出参**　`TeamCreateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.team` | `TeamInfo` | 必返 | 团队信息 |
| `result.team.team_id` | `str` | 必返 | 团队 ID |
| `result.team.name` | `str` | 可缺 | 名称 |
| `result.team.user_id` | `str` | 可缺 | 用户 ID |
| `result.team.description` | `str` | 可缺 | 描述 |
| `result.team.created_time` | `str` | 可缺 | 创建时间 |
| `result.team.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称 |
| `result.team.status` | `str` | 可缺 | 当前状态 |
| `result.team.qos` | `str` | 可缺 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.team.read_only` | `bool` | 可缺 | 是否只读 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`CloudPaginator[TeamInfo, TeamPage]`，异步返回 `AsyncCloudPaginator[TeamInfo, TeamPage]`。`pages.next_items()` 返回 `list[TeamInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `TeamPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.teams` | `list[TeamInfo]` | 成功读页时必返 | 本页团队 |
| `item.team_id` | `str` | 可缺 | 团队 ID |
| `item.name` | `str` | 可缺 | 名称 |
| `item.user_id` | `str` | 可缺 | 用户 ID |
| `item.description` | `str` | 可缺 | 描述 |
| `item.created_time` | `str` | 可缺 | 创建时间 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `item.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称 |
| `item.status` | `str` | 可缺 | 当前状态 |
| `item.qos` | `str` | 可缺 | 套餐。取值为 `economy`、`default`、`performance` |
| `item.read_only` | `bool` | 可缺 | 是否只读 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.total` | `int` | 可缺 | 记录总数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`TeamGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.team` | `TeamInfo` | 必返 | 团队信息 |
| `result.team.team_id` | `str` | 必返 | 团队 ID |
| `result.team.name` | `str` | 可缺 | 名称 |
| `result.team.user_id` | `str` | 可缺 | 用户 ID |
| `result.team.description` | `str` | 可缺 | 描述 |
| `result.team.created_time` | `str` | 可缺 | 创建时间 |
| `result.team.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称 |
| `result.team.status` | `str` | 可缺 | 当前状态 |
| `result.team.qos` | `str` | 可缺 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.team.read_only` | `bool` | 可缺 | 是否只读 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`TeamUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.team` | `TeamInfo` | 必返 | 团队信息 |
| `result.team.team_id` | `str` | 必返 | 团队 ID |
| `result.team.name` | `str` | 可缺 | 名称 |
| `result.team.user_id` | `str` | 可缺 | 用户 ID |
| `result.team.description` | `str` | 可缺 | 描述 |
| `result.team.created_time` | `str` | 可缺 | 创建时间 |
| `result.team.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称 |
| `result.team.status` | `str` | 可缺 | 当前状态 |
| `result.team.qos` | `str` | 可缺 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.team.read_only` | `bool` | 可缺 | 是否只读 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

```python
result = client.Team.update(team_id=team_id, description="Daily report jobs")
print(result.team.team_id, result.team.name)
```

### `Team.delete`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`ApiKeyCreateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_key` | `ApiKeyInfo` | 必返 | API Key 信息 |
| `result.api_key.api_key_id` | `str` | 必返 | API Key ID |
| `result.api_key.api_key_value` | `str` | 可缺 | 密钥明文 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 脱敏密钥 |
| `result.api_key.name` | `str` | 可缺 | 名称 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_key.username` | `str` | 可缺 | 用户名 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近一次使用时间 |
| `result.api_key.team_id` | `str` | 可缺 | 团队 ID |
| `result.api_key.team_name` | `str` | 可缺 | 团队名称 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.api_key.status` | `str` | 可缺 | 当前状态 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。取值为 `economy`、`default`、`performance` |
| `result.api_key.source` | `str` | 可缺 | 来源 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许使用此密钥的来源 IP 列表 |
| `result.api_key.ip_whitelist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_whitelist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止使用此密钥的来源 IP 列表 |
| `result.api_key.ip_blacklist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_blacklist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许的来源 VPC ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`CloudPaginator[ApiKeyInfo, ApiKeyPage]`，异步返回 `AsyncCloudPaginator[ApiKeyInfo, ApiKeyPage]`。`pages.next_items()` 返回 `list[ApiKeyInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `ApiKeyPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.api_keys` | `list[ApiKeyInfo]` | 成功读页时必返 | 本页 API Key |
| `item.api_key_id` | `str` | 可缺 | API Key ID |
| `item.api_key_value` | `str` | 可缺 | 密钥明文 |
| `item.api_key_mask` | `str` | 可缺 | 脱敏密钥 |
| `item.name` | `str` | 可缺 | 名称 |
| `item.user_id` | `str` | 可缺 | 用户 ID |
| `item.username` | `str` | 可缺 | 用户名 |
| `item.created_time` | `str` | 可缺 | 创建时间 |
| `item.expire_time` | `str` | 可缺 | 到期时间 |
| `item.last_used_time` | `str` | 可缺 | 最近一次使用时间 |
| `item.team_id` | `str` | 可缺 | 团队 ID |
| `item.team_name` | `str` | 可缺 | 团队名称 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `item.status` | `str` | 可缺 | 当前状态 |
| `item.team_qos` | `str` | 可缺 | 所属团队的套餐。取值为 `economy`、`default`、`performance` |
| `item.source` | `str` | 可缺 | 来源 |
| `item.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许使用此密钥的来源 IP 列表 |
| `item.ip_whitelist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `item.ip_whitelist[].description` | `str` | 可缺 | 描述 |
| `item.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止使用此密钥的来源 IP 列表 |
| `item.ip_blacklist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `item.ip_blacklist[].description` | `str` | 可缺 | 描述 |
| `item.allowed_vpcs` | `list[str]` | 可缺 | 允许的来源 VPC ID |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`ApiKeyGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_key` | `ApiKeyInfo` | 必返 | API Key 信息 |
| `result.api_key.api_key_id` | `str` | 必返 | API Key ID |
| `result.api_key.api_key_value` | `str` | 可缺 | 密钥明文 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 脱敏密钥 |
| `result.api_key.name` | `str` | 可缺 | 名称 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_key.username` | `str` | 可缺 | 用户名 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近一次使用时间 |
| `result.api_key.team_id` | `str` | 可缺 | 团队 ID |
| `result.api_key.team_name` | `str` | 可缺 | 团队名称 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.api_key.status` | `str` | 可缺 | 当前状态 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。取值为 `economy`、`default`、`performance` |
| `result.api_key.source` | `str` | 可缺 | 来源 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许使用此密钥的来源 IP 列表 |
| `result.api_key.ip_whitelist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_whitelist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止使用此密钥的来源 IP 列表 |
| `result.api_key.ip_blacklist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_blacklist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许的来源 VPC ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`ApiKeyUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_key` | `ApiKeyInfo` | 必返 | API Key 信息 |
| `result.api_key.api_key_id` | `str` | 必返 | API Key ID |
| `result.api_key.api_key_value` | `str` | 可缺 | 密钥明文 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 脱敏密钥 |
| `result.api_key.name` | `str` | 可缺 | 名称 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_key.username` | `str` | 可缺 | 用户名 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近一次使用时间 |
| `result.api_key.team_id` | `str` | 可缺 | 团队 ID |
| `result.api_key.team_name` | `str` | 可缺 | 团队名称 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.api_key.status` | `str` | 可缺 | 当前状态 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。取值为 `economy`、`default`、`performance` |
| `result.api_key.source` | `str` | 可缺 | 来源 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许使用此密钥的来源 IP 列表 |
| `result.api_key.ip_whitelist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_whitelist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止使用此密钥的来源 IP 列表 |
| `result.api_key.ip_blacklist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_blacklist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许的来源 VPC ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`ApiKeyResetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_key` | `ApiKeyInfo` | 必返 | API Key 信息 |
| `result.api_key.api_key_id` | `str` | 必返 | API Key ID |
| `result.api_key.api_key_value` | `str` | 可缺 | 密钥明文 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 脱敏密钥 |
| `result.api_key.name` | `str` | 可缺 | 名称 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_key.username` | `str` | 可缺 | 用户名 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近一次使用时间 |
| `result.api_key.team_id` | `str` | 可缺 | 团队 ID |
| `result.api_key.team_name` | `str` | 可缺 | 团队名称 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.api_key.status` | `str` | 可缺 | 当前状态 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。取值为 `economy`、`default`、`performance` |
| `result.api_key.source` | `str` | 可缺 | 来源 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许使用此密钥的来源 IP 列表 |
| `result.api_key.ip_whitelist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_whitelist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止使用此密钥的来源 IP 列表 |
| `result.api_key.ip_blacklist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_blacklist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许的来源 VPC ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`CloudPaginator[QuotaInfo, QuotaPage]`，异步返回 `AsyncCloudPaginator[QuotaInfo, QuotaPage]`。`pages.next_items()` 返回 `list[QuotaInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `QuotaPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.quotas` | `list[QuotaInfo]` | 成功读页时必返 | 本页配额 |
| `item.tag_value` | `str` | 可缺 | 标签值 |
| `item.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `item.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `item.instance_count` | `int` | 可缺 | 实例数 |
| `item.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟扩容的 vCPU 配额 |
| `item.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数 |
| `item.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数 |
| `item.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数 |
| `item.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`QuotaGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota` | `QuotaInfo` | 必返 | 配置的配额 |
| `result.quota.tag_value` | `str` | 可缺 | 标签值 |
| `result.quota.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.quota.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.quota.instance_count` | `int` | 可缺 | 实例数 |
| `result.quota.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟扩容的 vCPU 配额 |
| `result.quota.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数 |
| `result.quota.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数 |
| `result.quota.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数 |
| `result.quota.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数 |
| `result.usage` | `QuotaUsageInfo` | 必返 | 当前已使用的配额 |
| `result.usage.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.usage.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.usage.instance_count` | `int` | 可缺 | 实例数 |
| `result.usage.scaling_cpu_per_minute` | `int` 或 `float` | 可缺 | 团队独占 CPU 创建额度中已消耗、尚未回补的核数 |
| `result.usage.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数 |
| `result.usage.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数 |
| `result.usage.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数 |
| `result.usage.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`QuotaUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota` | `QuotaInfo` | 必返 | 配置的配额 |
| `result.quota.tag_value` | `str` | 可缺 | 标签值 |
| `result.quota.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.quota.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.quota.instance_count` | `int` | 可缺 | 实例数 |
| `result.quota.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟扩容的 vCPU 配额 |
| `result.quota.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数 |
| `result.quota.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数 |
| `result.quota.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数 |
| `result.quota.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数 |
| `result.usage` | `QuotaUsageInfo` | 必返 | 当前已使用的配额 |
| `result.usage.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.usage.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.usage.instance_count` | `int` | 可缺 | 实例数 |
| `result.usage.scaling_cpu_per_minute` | `int` 或 `float` | 可缺 | 团队独占 CPU 创建额度中已消耗、尚未回补的核数 |
| `result.usage.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数 |
| `result.usage.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数 |
| `result.usage.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数 |
| `result.usage.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

```python
result = client.Quota.update(team_id=team_id, cpu=cpu_limit, memory_size=memory_limit_mb)
print(result.quota.cpu)
```

### `Quota.delete`

**入参**

| Python 参数 | 类型或子结构 | 填写条件 | 含义与限制 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`Sandbox`，异步返回 `AsyncSandbox`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `sb.sandbox_id` | `str` | 必返 | 实例 ID |
| `sb.team_id` | `str` | 必返 | 团队 ID |
| `sb.sandbox_domain` | `str` | 必返 | 实例流量入口的基础域名 |
| `sb.traffic_access_token` | `str` 或 `None` | 必返 | 受保护业务端口的访问令牌 |
| `sb.envd_api_url` | `str` | 有数据接口地址时可读 | 命令、文件和终端的数据接口地址 |
| `sb.envd_direct_url` | `str` | 有直连地址时可读 | 签名文件 URL 使用的地址 |
| `sb.commands` | `Commands` / `AsyncCommands` | 已连接数据接口时可用 | 执行或连接命令 |
| `sb.files` | `Filesystem` / `AsyncFilesystem` | 已连接数据接口时可用 | 读写文件和目录 |
| `sb.pty` | `Pty` / `AsyncPty` | 已连接数据接口时可用 | 操作伪终端 |
| `sb.result` | `SandboxConnectionResult` | 必返 | 创建或连接实例的结果 |
| `sb.result.code` | `str` | 必返 | 结果码 |
| `sb.result.message` | `str` | 必返 | 结果说明 |
| `sb.result.request_id` | `str` | 必返 | 请求 ID |
| `sb.result.sandbox` | `SandboxConnectionInfo` | 必返 | 实例连接信息 |
| `sb.result.sandbox.sandbox_id` | `str` | 必返 | 实例 ID |
| `sb.result.sandbox.team_id` | `str` | 必返 | 团队 ID |
| `sb.result.sandbox.state` | `str` | 必返 | 状态。已知状态包括 `running`、`pausing`、`paused`、`resuming`、`snapshotting`、`pause_fail`、`resume_fail`、`snapshot_failed`、`terminated`，也可返回其他状态 |
| `sb.result.sandbox.pause_mode` | `str` | 可缺 | 暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统。取值为 `full`、`filesystem` |
| `sb.result.sandbox.created_at` | `str` | 可缺 | 创建时间（RFC 3339） |
| `sb.result.sandbox.updated_at` | `str` | 可缺 | 更新时间（RFC 3339） |
| `sb.result.sandbox.started_at` | `str` | 可缺 | 启动时间（RFC 3339） |
| `sb.result.sandbox.metadata` | `dict[str, str]` | 可缺 | 自定义元数据 |
| `sb.result.sandbox.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `sb.result.sandbox.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `sb.result.sandbox.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `sb.result.sandbox.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置 |
| `sb.result.sandbox.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问公网业务端口 |
| `sb.result.sandbox.network.mask_request_host` | `str` | 可缺 | 转发请求使用的 Host 模板 |
| `sb.result.sandbox.network.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `sb.result.sandbox.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标 |
| `sb.result.sandbox.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标 |
| `sb.result.sandbox.resource_tags` | `list[ResourceTagInfo]` | 可缺 | 资源标签 |
| `sb.result.sandbox.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `sb.result.sandbox.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `sb.result.sandbox.template_id` | `str` | 可缺 | 模板 ID |
| `sb.result.sandbox.template_name` | `str` | 可缺 | 模板名称 |
| `sb.result.sandbox.snapshot_id` | `str` | 可缺 | 快照 ID |
| `sb.result.sandbox.end_at` | `str` | 可缺 | 预计到期时间（RFC 3339） |
| `sb.result.sandbox.timeout` | `int` | 可缺 | 总时长（秒） |
| `sb.result.sandbox.on_timeout` | `str` | 必返 | 到期时执行的操作。取值为 `kill`、`pause`、`pause_filesystem` |
| `sb.result.sandbox.auto_resume` | `bool` | 必返 | 流量能否自动恢复完整暂停的实例 |
| `sb.result.sandbox.idle_timeout` | `int` | 可缺 | 显式设置的空闲超时（秒） |
| `sb.result.sandbox.paused_retention` | `int` | 可缺 | 暂停后的保留时长（秒） |
| `sb.result.sandbox.domain` | `str` | 必返 | 实例流量入口的基础域名 |
| `sb.result.sandbox.access_token` | `str` | 必返 | 实例内命令、文件和终端的访问令牌 |
| `sb.result.sandbox.traffic_access_token` | `str` | 可缺 | 受保护业务端口的访问令牌 |
| `sb.result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `sb.result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `sb.result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `sb.result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `sb.result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `sb.result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`CloudPaginator[SandboxInfo, SandboxPage]`，异步返回 `AsyncCloudPaginator[SandboxInfo, SandboxPage]`。`pages.next_items()` 返回 `list[SandboxInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `SandboxPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.code` | `str` | 必返 | 结果码 |
| `page.message` | `str` | 必返 | 结果说明 |
| `page.request_id` | `str` | 必返 | 请求 ID |
| `page.sandboxes` | `list[SandboxInfo]` | 成功读页时必返 | 本页实例 |
| `item.sandbox_id` | `str` | 必返 | 实例 ID |
| `item.team_id` | `str` | 必返 | 团队 ID |
| `item.state` | `str` | 必返 | 状态。已知状态包括 `running`、`pausing`、`paused`、`resuming`、`snapshotting`、`pause_fail`、`resume_fail`、`snapshot_failed`、`terminated`，也可返回其他状态 |
| `item.pause_mode` | `str` | 可缺 | 暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统。取值为 `full`、`filesystem` |
| `item.created_at` | `str` | 可缺 | 创建时间（RFC 3339） |
| `item.updated_at` | `str` | 可缺 | 更新时间（RFC 3339） |
| `item.started_at` | `str` | 可缺 | 启动时间（RFC 3339） |
| `item.metadata` | `dict[str, str]` | 可缺 | 自定义元数据 |
| `item.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `item.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `item.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `item.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置 |
| `item.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问公网业务端口 |
| `item.network.mask_request_host` | `str` | 可缺 | 转发请求使用的 Host 模板 |
| `item.network.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `item.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标 |
| `item.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标 |
| `item.resource_tags` | `list[ResourceTagInfo]` | 可缺 | 资源标签 |
| `item.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `item.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `item.template_id` | `str` | 可缺 | 模板 ID |
| `item.template_name` | `str` | 可缺 | 模板名称 |
| `item.snapshot_id` | `str` | 可缺 | 快照 ID |
| `item.end_at` | `str` | 可缺 | 预计到期时间（RFC 3339） |
| `item.timeout` | `int` | 可缺 | 总时长（秒） |
| `item.on_timeout` | `str` | 必返 | 到期时执行的操作。取值为 `kill`、`pause`、`pause_filesystem` |
| `item.auto_resume` | `bool` | 必返 | 流量能否自动恢复完整暂停的实例 |
| `item.idle_timeout` | `int` | 可缺 | 显式设置的空闲超时（秒） |
| `item.paused_retention` | `int` | 可缺 | 暂停后的保留时长（秒） |
| `page.max_results` | `int` | 必返 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`SandboxInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.sandbox_id` | `str` | 必返 | 实例 ID |
| `result.team_id` | `str` | 必返 | 团队 ID |
| `result.state` | `str` | 必返 | 状态。已知状态包括 `running`、`pausing`、`paused`、`resuming`、`snapshotting`、`pause_fail`、`resume_fail`、`snapshot_failed`、`terminated`，也可返回其他状态 |
| `result.pause_mode` | `str` | 可缺 | 暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统。取值为 `full`、`filesystem` |
| `result.created_at` | `str` | 可缺 | 创建时间（RFC 3339） |
| `result.updated_at` | `str` | 可缺 | 更新时间（RFC 3339） |
| `result.started_at` | `str` | 可缺 | 启动时间（RFC 3339） |
| `result.metadata` | `dict[str, str]` | 可缺 | 自定义元数据 |
| `result.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `result.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置 |
| `result.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问公网业务端口 |
| `result.network.mask_request_host` | `str` | 可缺 | 转发请求使用的 Host 模板 |
| `result.network.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `result.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标 |
| `result.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标 |
| `result.resource_tags` | `list[ResourceTagInfo]` | 可缺 | 资源标签 |
| `result.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `result.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `result.template_id` | `str` | 可缺 | 模板 ID |
| `result.template_name` | `str` | 可缺 | 模板名称 |
| `result.snapshot_id` | `str` | 可缺 | 快照 ID |
| `result.end_at` | `str` | 可缺 | 预计到期时间（RFC 3339） |
| `result.timeout` | `int` | 可缺 | 总时长（秒） |
| `result.on_timeout` | `str` | 必返 | 到期时执行的操作。取值为 `kill`、`pause`、`pause_filesystem` |
| `result.auto_resume` | `bool` | 必返 | 流量能否自动恢复完整暂停的实例 |
| `result.idle_timeout` | `int` | 可缺 | 显式设置的空闲超时（秒） |
| `result.paused_retention` | `int` | 可缺 | 暂停后的保留时长（秒） |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 资源之外的响应字段 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |
| `result.api_metadata.envelope_fields["code"]` | `str` | 必返 | 结果码 |
| `result.api_metadata.envelope_fields["message"]` | `str` | 必返 | 结果说明 |
| `result.api_metadata.envelope_fields["requestId"]` | `str` | 必返 | 请求 ID |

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

**出参**　`SandboxInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.sandbox_id` | `str` | 必返 | 实例 ID |
| `result.team_id` | `str` | 必返 | 团队 ID |
| `result.state` | `str` | 必返 | 状态。已知状态包括 `running`、`pausing`、`paused`、`resuming`、`snapshotting`、`pause_fail`、`resume_fail`、`snapshot_failed`、`terminated`，也可返回其他状态 |
| `result.pause_mode` | `str` | 可缺 | 暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统。取值为 `full`、`filesystem` |
| `result.created_at` | `str` | 可缺 | 创建时间（RFC 3339） |
| `result.updated_at` | `str` | 可缺 | 更新时间（RFC 3339） |
| `result.started_at` | `str` | 可缺 | 启动时间（RFC 3339） |
| `result.metadata` | `dict[str, str]` | 可缺 | 自定义元数据 |
| `result.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `result.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置 |
| `result.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问公网业务端口 |
| `result.network.mask_request_host` | `str` | 可缺 | 转发请求使用的 Host 模板 |
| `result.network.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `result.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标 |
| `result.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标 |
| `result.resource_tags` | `list[ResourceTagInfo]` | 可缺 | 资源标签 |
| `result.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `result.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `result.template_id` | `str` | 可缺 | 模板 ID |
| `result.template_name` | `str` | 可缺 | 模板名称 |
| `result.snapshot_id` | `str` | 可缺 | 快照 ID |
| `result.end_at` | `str` | 可缺 | 预计到期时间（RFC 3339） |
| `result.timeout` | `int` | 可缺 | 总时长（秒） |
| `result.on_timeout` | `str` | 必返 | 到期时执行的操作。取值为 `kill`、`pause`、`pause_filesystem` |
| `result.auto_resume` | `bool` | 必返 | 流量能否自动恢复完整暂停的实例 |
| `result.idle_timeout` | `int` | 可缺 | 显式设置的空闲超时（秒） |
| `result.paused_retention` | `int` | 可缺 | 暂停后的保留时长（秒） |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 资源之外的响应字段 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |
| `result.api_metadata.envelope_fields["code"]` | `str` | 必返 | 结果码 |
| `result.api_metadata.envelope_fields["message"]` | `str` | 必返 | 结果说明 |
| `result.api_metadata.envelope_fields["requestId"]` | `str` | 必返 | 请求 ID |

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

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`Sandbox`，异步返回 `AsyncSandbox`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `sb.sandbox_id` | `str` | 必返 | 实例 ID |
| `sb.team_id` | `str` | 必返 | 团队 ID |
| `sb.sandbox_domain` | `str` | 必返 | 实例流量入口的基础域名 |
| `sb.traffic_access_token` | `str` 或 `None` | 必返 | 受保护业务端口的访问令牌 |
| `sb.envd_api_url` | `str` | 有数据接口地址时可读 | 命令、文件和终端的数据接口地址 |
| `sb.envd_direct_url` | `str` | 有直连地址时可读 | 签名文件 URL 使用的地址 |
| `sb.commands` | `Commands` / `AsyncCommands` | 已连接数据接口时可用 | 执行或连接命令 |
| `sb.files` | `Filesystem` / `AsyncFilesystem` | 已连接数据接口时可用 | 读写文件和目录 |
| `sb.pty` | `Pty` / `AsyncPty` | 已连接数据接口时可用 | 操作伪终端 |
| `sb.result` | `SandboxConnectionResult` | 必返 | 创建或连接实例的结果 |
| `sb.result.code` | `str` | 必返 | 结果码 |
| `sb.result.message` | `str` | 必返 | 结果说明 |
| `sb.result.request_id` | `str` | 必返 | 请求 ID |
| `sb.result.sandbox` | `SandboxConnectionInfo` | 必返 | 实例连接信息 |
| `sb.result.sandbox.sandbox_id` | `str` | 必返 | 实例 ID |
| `sb.result.sandbox.team_id` | `str` | 必返 | 团队 ID |
| `sb.result.sandbox.state` | `str` | 必返 | 状态。已知状态包括 `running`、`pausing`、`paused`、`resuming`、`snapshotting`、`pause_fail`、`resume_fail`、`snapshot_failed`、`terminated`，也可返回其他状态 |
| `sb.result.sandbox.pause_mode` | `str` | 可缺 | 暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统。取值为 `full`、`filesystem` |
| `sb.result.sandbox.created_at` | `str` | 可缺 | 创建时间（RFC 3339） |
| `sb.result.sandbox.updated_at` | `str` | 可缺 | 更新时间（RFC 3339） |
| `sb.result.sandbox.started_at` | `str` | 可缺 | 启动时间（RFC 3339） |
| `sb.result.sandbox.metadata` | `dict[str, str]` | 可缺 | 自定义元数据 |
| `sb.result.sandbox.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `sb.result.sandbox.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `sb.result.sandbox.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `sb.result.sandbox.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置 |
| `sb.result.sandbox.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问公网业务端口 |
| `sb.result.sandbox.network.mask_request_host` | `str` | 可缺 | 转发请求使用的 Host 模板 |
| `sb.result.sandbox.network.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `sb.result.sandbox.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标 |
| `sb.result.sandbox.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标 |
| `sb.result.sandbox.resource_tags` | `list[ResourceTagInfo]` | 可缺 | 资源标签 |
| `sb.result.sandbox.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `sb.result.sandbox.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `sb.result.sandbox.template_id` | `str` | 可缺 | 模板 ID |
| `sb.result.sandbox.template_name` | `str` | 可缺 | 模板名称 |
| `sb.result.sandbox.snapshot_id` | `str` | 可缺 | 快照 ID |
| `sb.result.sandbox.end_at` | `str` | 可缺 | 预计到期时间（RFC 3339） |
| `sb.result.sandbox.timeout` | `int` | 可缺 | 总时长（秒） |
| `sb.result.sandbox.on_timeout` | `str` | 必返 | 到期时执行的操作。取值为 `kill`、`pause`、`pause_filesystem` |
| `sb.result.sandbox.auto_resume` | `bool` | 必返 | 流量能否自动恢复完整暂停的实例 |
| `sb.result.sandbox.idle_timeout` | `int` | 可缺 | 显式设置的空闲超时（秒） |
| `sb.result.sandbox.paused_retention` | `int` | 可缺 | 暂停后的保留时长（秒） |
| `sb.result.sandbox.domain` | `str` | 必返 | 实例流量入口的基础域名 |
| `sb.result.sandbox.access_token` | `str` | 必返 | 实例内命令、文件和终端的访问令牌 |
| `sb.result.sandbox.traffic_access_token` | `str` | 可缺 | 受保护业务端口的访问令牌 |
| `sb.result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `sb.result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `sb.result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `sb.result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `sb.result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `sb.result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`L4EndpointInfo`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.host` | `str` | 必返 | 端点主机名 |
| `result.port` | `int` | 必返 | 访问端口 |
| `result.internal_port` | `int` | 必返 | 实例内端口 |
| `result.protocol` | `str` | 必返 | 连接协议 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 资源之外的响应字段 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |
| `result.api_metadata.envelope_fields["code"]` | `str` | 必返 | 结果码 |
| `result.api_metadata.envelope_fields["message"]` | `str` | 必返 | 结果说明 |
| `result.api_metadata.envelope_fields["requestId"]` | `str` | 必返 | 请求 ID |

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

**出参**　`TemplateCreateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.template` | `TemplateInfo` | 必返 | 模板信息 |
| `result.template.qos` | `str` | 普通模板必返，Layer 模板省略 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.template.template_id` | `str` | 必返 | 模板 ID |
| `result.template.name` | `str` | 必返 | 名称 |
| `result.template.team_id` | `str` | 必返 | 团队 ID |
| `result.template.team_name` | `str` | 可缺 | 团队名称 |
| `result.template.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 可缺 | 运行配置 |
| `result.template.runtime_config.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.template.runtime_config.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.template.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `result.template.runtime_config.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `result.template.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 出站 VPC 配置 |
| `result.template.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.template.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 访问角色 |
| `result.template.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许入站访问模板所建实例的来源 VPC ID |
| `result.template.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志配置 |
| `result.template.runtime_config.log_config.project` | `str` | 可缺 | 日志项目名 |
| `result.template.runtime_config.log_config.logstore` | `str` | 可缺 | 日志库名 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 构建配置 |
| `result.template.build_config.image` | `str` | 可缺 | 镜像地址 |
| `result.template.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建网络配置 |
| `result.template.build_config.network_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID |
| `result.template.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.build_config.os_type` | `str` | 可缺 | 操作系统类型 |
| `result.template.build_config.start_command` | `str` | 可缺 | 启动命令 |
| `result.template.build_config.ready_command` | `str` | 可缺 | 就绪检查命令 |
| `result.template.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按顺序执行的构建步骤 |
| `result.template.build_config.steps[].type` | `str` | 可缺 | 步骤类型 |
| `result.template.build_config.steps[].args` | `list[str]` | 可缺 | 步骤参数 |
| `result.template.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端 |
| `result.template.created_time` | `str` | 可缺 | 创建时间（RFC 3339） |
| `result.template.status` | `PublicTemplateStatusInfo` | 必返 | 当前状态 |
| `result.template.status.state` | `str` | 必返 | 状态。取值为 `building`、`ready`、`updating`、`updateFailed`、`error` |
| `result.template.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 状态原因 |
| `result.template.status.reason.message` | `str` | 可缺 | 结果说明 |
| `result.template.status.reason.step` | `str` | 可缺 | 对应步骤 |
| `result.template.status.finished_at` | `str` | 可缺 | 构建完成时间（UTC）。只在就绪、更新失败或首次构建失败且已记录时间时返回（RFC 3339） |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 必返 | 资源标签 |
| `result.template.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `result.template.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `result.template.template_type` | `str` | Layer 模板必返，普通模板可缺 | 模板类型。取值为 `default`、`layer` |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`CloudPaginator[TemplateInfo, TemplatePage]`，异步返回 `AsyncCloudPaginator[TemplateInfo, TemplatePage]`。`pages.next_items()` 返回 `list[TemplateInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `TemplatePage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.templates` | `list[TemplateInfo]` | 成功读页时必返 | 本页模板 |
| `item.qos` | `str` | 普通模板必返，Layer 模板省略 | 套餐。取值为 `economy`、`default`、`performance` |
| `item.template_id` | `str` | 必返 | 模板 ID |
| `item.name` | `str` | 必返 | 名称 |
| `item.team_id` | `str` | 必返 | 团队 ID |
| `item.team_name` | `str` | 可缺 | 团队名称 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `item.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 可缺 | 运行配置 |
| `item.runtime_config.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `item.runtime_config.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `item.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `item.runtime_config.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `item.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 出站 VPC 配置 |
| `item.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `item.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `item.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `item.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 访问角色 |
| `item.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许入站访问模板所建实例的来源 VPC ID |
| `item.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志配置 |
| `item.runtime_config.log_config.project` | `str` | 可缺 | 日志项目名 |
| `item.runtime_config.log_config.logstore` | `str` | 可缺 | 日志库名 |
| `item.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 构建配置 |
| `item.build_config.image` | `str` | 可缺 | 镜像地址 |
| `item.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建网络配置 |
| `item.build_config.network_config.vpc_id` | `str` | 可缺 | VPC ID |
| `item.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID |
| `item.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `item.build_config.os_type` | `str` | 可缺 | 操作系统类型 |
| `item.build_config.start_command` | `str` | 可缺 | 启动命令 |
| `item.build_config.ready_command` | `str` | 可缺 | 就绪检查命令 |
| `item.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按顺序执行的构建步骤 |
| `item.build_config.steps[].type` | `str` | 可缺 | 步骤类型 |
| `item.build_config.steps[].args` | `list[str]` | 可缺 | 步骤参数 |
| `item.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端 |
| `item.created_time` | `str` | 可缺 | 创建时间（RFC 3339） |
| `item.status` | `PublicTemplateStatusInfo` | 必返 | 当前状态 |
| `item.status.state` | `str` | 必返 | 状态。取值为 `building`、`ready`、`updating`、`updateFailed`、`error` |
| `item.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 状态原因 |
| `item.status.reason.message` | `str` | 可缺 | 结果说明 |
| `item.status.reason.step` | `str` | 可缺 | 对应步骤 |
| `item.status.finished_at` | `str` | 可缺 | 构建完成时间（UTC）。只在就绪、更新失败或首次构建失败且已记录时间时返回（RFC 3339） |
| `item.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 必返 | 资源标签 |
| `item.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `item.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `item.template_type` | `str` | Layer 模板必返，普通模板可缺 | 模板类型。取值为 `default`、`layer` |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`TemplateGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.template` | `TemplateInfo` | 必返 | 模板信息 |
| `result.template.qos` | `str` | 普通模板必返，Layer 模板省略 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.template.template_id` | `str` | 必返 | 模板 ID |
| `result.template.name` | `str` | 必返 | 名称 |
| `result.template.team_id` | `str` | 必返 | 团队 ID |
| `result.template.team_name` | `str` | 可缺 | 团队名称 |
| `result.template.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 可缺 | 运行配置 |
| `result.template.runtime_config.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.template.runtime_config.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.template.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `result.template.runtime_config.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `result.template.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 出站 VPC 配置 |
| `result.template.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.template.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 访问角色 |
| `result.template.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许入站访问模板所建实例的来源 VPC ID |
| `result.template.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志配置 |
| `result.template.runtime_config.log_config.project` | `str` | 可缺 | 日志项目名 |
| `result.template.runtime_config.log_config.logstore` | `str` | 可缺 | 日志库名 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 构建配置 |
| `result.template.build_config.image` | `str` | 可缺 | 镜像地址 |
| `result.template.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建网络配置 |
| `result.template.build_config.network_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID |
| `result.template.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.build_config.os_type` | `str` | 可缺 | 操作系统类型 |
| `result.template.build_config.start_command` | `str` | 可缺 | 启动命令 |
| `result.template.build_config.ready_command` | `str` | 可缺 | 就绪检查命令 |
| `result.template.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按顺序执行的构建步骤 |
| `result.template.build_config.steps[].type` | `str` | 可缺 | 步骤类型 |
| `result.template.build_config.steps[].args` | `list[str]` | 可缺 | 步骤参数 |
| `result.template.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端 |
| `result.template.created_time` | `str` | 可缺 | 创建时间（RFC 3339） |
| `result.template.status` | `PublicTemplateStatusInfo` | 必返 | 当前状态 |
| `result.template.status.state` | `str` | 必返 | 状态。取值为 `building`、`ready`、`updating`、`updateFailed`、`error` |
| `result.template.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 状态原因 |
| `result.template.status.reason.message` | `str` | 可缺 | 结果说明 |
| `result.template.status.reason.step` | `str` | 可缺 | 对应步骤 |
| `result.template.status.finished_at` | `str` | 可缺 | 构建完成时间（UTC）。只在就绪、更新失败或首次构建失败且已记录时间时返回（RFC 3339） |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 必返 | 资源标签 |
| `result.template.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `result.template.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `result.template.template_type` | `str` | Layer 模板必返，普通模板可缺 | 模板类型。取值为 `default`、`layer` |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`TemplateUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.template` | `TemplateInfo` | 必返 | 模板信息 |
| `result.template.qos` | `str` | 普通模板必返，Layer 模板省略 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.template.template_id` | `str` | 必返 | 模板 ID |
| `result.template.name` | `str` | 必返 | 名称 |
| `result.template.team_id` | `str` | 必返 | 团队 ID |
| `result.template.team_name` | `str` | 可缺 | 团队名称 |
| `result.template.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 可缺 | 运行配置 |
| `result.template.runtime_config.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.template.runtime_config.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.template.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `result.template.runtime_config.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `result.template.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 出站 VPC 配置 |
| `result.template.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.template.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 访问角色 |
| `result.template.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许入站访问模板所建实例的来源 VPC ID |
| `result.template.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志配置 |
| `result.template.runtime_config.log_config.project` | `str` | 可缺 | 日志项目名 |
| `result.template.runtime_config.log_config.logstore` | `str` | 可缺 | 日志库名 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 构建配置 |
| `result.template.build_config.image` | `str` | 可缺 | 镜像地址 |
| `result.template.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建网络配置 |
| `result.template.build_config.network_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID |
| `result.template.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.build_config.os_type` | `str` | 可缺 | 操作系统类型 |
| `result.template.build_config.start_command` | `str` | 可缺 | 启动命令 |
| `result.template.build_config.ready_command` | `str` | 可缺 | 就绪检查命令 |
| `result.template.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按顺序执行的构建步骤 |
| `result.template.build_config.steps[].type` | `str` | 可缺 | 步骤类型 |
| `result.template.build_config.steps[].args` | `list[str]` | 可缺 | 步骤参数 |
| `result.template.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端 |
| `result.template.created_time` | `str` | 可缺 | 创建时间（RFC 3339） |
| `result.template.status` | `PublicTemplateStatusInfo` | 必返 | 当前状态 |
| `result.template.status.state` | `str` | 必返 | 状态。取值为 `building`、`ready`、`updating`、`updateFailed`、`error` |
| `result.template.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 状态原因 |
| `result.template.status.reason.message` | `str` | 可缺 | 结果说明 |
| `result.template.status.reason.step` | `str` | 可缺 | 对应步骤 |
| `result.template.status.finished_at` | `str` | 可缺 | 构建完成时间（UTC）。只在就绪、更新失败或首次构建失败且已记录时间时返回（RFC 3339） |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 必返 | 资源标签 |
| `result.template.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `result.template.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `result.template.template_type` | `str` | Layer 模板必返，普通模板可缺 | 模板类型。取值为 `default`、`layer` |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`SnapshotCreateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.snapshot` | `SnapshotInfo` | 必返 | 快照信息 |
| `result.snapshot.snapshot_id` | `str` | 必返 | 快照 ID |
| `result.snapshot.name` | `str` | 可缺 | 名称 |
| `result.snapshot.tag` | `str` | 可缺 | 快照标签 |
| `result.snapshot.team_id` | `str` | 可缺 | 团队 ID |
| `result.snapshot.team_name` | `str` | 可缺 | 团队名称 |
| `result.snapshot.user_id` | `str` | 可缺 | 用户 ID |
| `result.snapshot.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.snapshot.status` | `str` | 可缺 | 当前状态 |
| `result.snapshot.cpu_count` | `int` 或 `float` | 可缺 | 快照的 CPU 核数 |
| `result.snapshot.memory_mb` | `int` | 可缺 | 快照的内存容量 |
| `result.snapshot.source_sandbox_id` | `str` | 可缺 | 源实例 ID |
| `result.snapshot.created_time` | `str` | 可缺 | 创建时间 |
| `result.snapshot.expired_time` | `str` | 可缺 | 到期时间 |
| `result.snapshot.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 资源标签 |
| `result.snapshot.resource_tags[].tag_key` | `str` | 可缺 | 标签键 |
| `result.snapshot.resource_tags[].tag_value` | `str` | 可缺 | 标签值 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`CloudPaginator[SnapshotInfo, SnapshotPage]`，异步返回 `AsyncCloudPaginator[SnapshotInfo, SnapshotPage]`。`pages.next_items()` 返回 `list[SnapshotInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `SnapshotPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.snapshots` | `list[SnapshotInfo]` | 成功读页时必返 | 本页快照 |
| `item.snapshot_id` | `str` | 必返 | 快照 ID |
| `item.name` | `str` | 可缺 | 名称 |
| `item.tag` | `str` | 可缺 | 快照标签 |
| `item.team_id` | `str` | 可缺 | 团队 ID |
| `item.team_name` | `str` | 可缺 | 团队名称 |
| `item.user_id` | `str` | 可缺 | 用户 ID |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `item.status` | `str` | 可缺 | 当前状态 |
| `item.cpu_count` | `int` 或 `float` | 可缺 | 快照的 CPU 核数 |
| `item.memory_mb` | `int` | 可缺 | 快照的内存容量 |
| `item.source_sandbox_id` | `str` | 可缺 | 源实例 ID |
| `item.created_time` | `str` | 可缺 | 创建时间 |
| `item.expired_time` | `str` | 可缺 | 到期时间 |
| `item.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 资源标签 |
| `item.resource_tags[].tag_key` | `str` | 可缺 | 标签键 |
| `item.resource_tags[].tag_value` | `str` | 可缺 | 标签值 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`SnapshotGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.snapshot` | `SnapshotInfo` | 必返 | 快照信息 |
| `result.snapshot.snapshot_id` | `str` | 必返 | 快照 ID |
| `result.snapshot.name` | `str` | 可缺 | 名称 |
| `result.snapshot.tag` | `str` | 可缺 | 快照标签 |
| `result.snapshot.team_id` | `str` | 可缺 | 团队 ID |
| `result.snapshot.team_name` | `str` | 可缺 | 团队名称 |
| `result.snapshot.user_id` | `str` | 可缺 | 用户 ID |
| `result.snapshot.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.snapshot.status` | `str` | 可缺 | 当前状态 |
| `result.snapshot.cpu_count` | `int` 或 `float` | 可缺 | 快照的 CPU 核数 |
| `result.snapshot.memory_mb` | `int` | 可缺 | 快照的内存容量 |
| `result.snapshot.source_sandbox_id` | `str` | 可缺 | 源实例 ID |
| `result.snapshot.created_time` | `str` | 可缺 | 创建时间 |
| `result.snapshot.expired_time` | `str` | 可缺 | 到期时间 |
| `result.snapshot.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 资源标签 |
| `result.snapshot.resource_tags[].tag_key` | `str` | 可缺 | 标签键 |
| `result.snapshot.resource_tags[].tag_value` | `str` | 可缺 | 标签值 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`VolumeCreateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷 |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID |
| `result.volume.name` | `str` | 可缺 | 名称 |
| `result.volume.team_id` | `str` | 可缺 | 团队 ID |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型 |
| `result.volume.status` | `str` | 可缺 | 当前状态 |
| `result.volume.status_reason` | `str` | 可缺 | 状态原因 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间 |
| `result.volume.updated_at` | `str` | 可缺 | 更新时间 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 卷配置 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.oss_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 卷配置 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件服务地址 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 用户 ID |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 用户组 ID |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 存储空间 ID |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID |
| `result.volume.role` | `str` | 可缺 | 访问角色 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | VPC 网络配置 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 卷配置 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 必返 | Agentic Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 卷配置 |
| `result.volume.juice_fs_volume_config.name` | `str` | 必返 | 名称 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 必返 | 服务基础地址 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 远端目录 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | 步骤参数 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`CloudPaginator[VolumeInfo, VolumePage]`，异步返回 `AsyncCloudPaginator[VolumeInfo, VolumePage]`。`pages.next_items()` 返回 `list[VolumeInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `VolumePage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.volumes` | `list[VolumeInfo]` | 成功读页时必返 | 本页存储卷 |
| `item.volume_id` | `str` | 可缺 | 存储卷 ID |
| `item.name` | `str` | 可缺 | 名称 |
| `item.team_id` | `str` | 可缺 | 团队 ID |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `item.storage_class` | `str` | 可缺 | 存储类型 |
| `item.status` | `str` | 可缺 | 当前状态 |
| `item.status_reason` | `str` | 可缺 | 状态原因 |
| `item.created_at` | `str` | 可缺 | 创建时间 |
| `item.updated_at` | `str` | 可缺 | 更新时间 |
| `item.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 卷配置 |
| `item.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `item.oss_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `item.oss_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `item.oss_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `item.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 卷配置 |
| `item.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件服务地址 |
| `item.agentic_fs_volume_config.user_id` | `int` | 可缺 | 用户 ID |
| `item.agentic_fs_volume_config.group_id` | `int` | 可缺 | 用户组 ID |
| `item.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 存储空间 ID |
| `item.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID |
| `item.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID |
| `item.role` | `str` | 可缺 | 访问角色 |
| `item.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | VPC 网络配置 |
| `item.vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `item.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `item.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `item.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 卷配置 |
| `item.agentic_bucket_volume_config.agentic_bucket` | `str` | 必返 | Agentic Bucket 名称 |
| `item.agentic_bucket_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `item.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `item.agentic_bucket_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `item.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `item.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 卷配置 |
| `item.juice_fs_volume_config.name` | `str` | 必返 | 名称 |
| `item.juice_fs_volume_config.base_url` | `str` | 必返 | 服务基础地址 |
| `item.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 远端目录 |
| `item.juice_fs_volume_config.args` | `list[str]` | 可缺 | 步骤参数 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`VolumeGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷 |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID |
| `result.volume.name` | `str` | 可缺 | 名称 |
| `result.volume.team_id` | `str` | 可缺 | 团队 ID |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型 |
| `result.volume.status` | `str` | 可缺 | 当前状态 |
| `result.volume.status_reason` | `str` | 可缺 | 状态原因 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间 |
| `result.volume.updated_at` | `str` | 可缺 | 更新时间 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 卷配置 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.oss_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 卷配置 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件服务地址 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 用户 ID |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 用户组 ID |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 存储空间 ID |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID |
| `result.volume.role` | `str` | 可缺 | 访问角色 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | VPC 网络配置 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 卷配置 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 必返 | Agentic Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 卷配置 |
| `result.volume.juice_fs_volume_config.name` | `str` | 必返 | 名称 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 必返 | 服务基础地址 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 远端目录 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | 步骤参数 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`VolumeUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷 |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID |
| `result.volume.name` | `str` | 可缺 | 名称 |
| `result.volume.team_id` | `str` | 可缺 | 团队 ID |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型 |
| `result.volume.status` | `str` | 可缺 | 当前状态 |
| `result.volume.status_reason` | `str` | 可缺 | 状态原因 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间 |
| `result.volume.updated_at` | `str` | 可缺 | 更新时间 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 卷配置 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.oss_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 卷配置 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件服务地址 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 用户 ID |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 用户组 ID |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 存储空间 ID |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID |
| `result.volume.role` | `str` | 可缺 | 访问角色 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | VPC 网络配置 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 卷配置 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 必返 | Agentic Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 卷配置 |
| `result.volume.juice_fs_volume_config.name` | `str` | 必返 | 名称 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 必返 | 服务基础地址 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 远端目录 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | 步骤参数 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`TemplateCacheCreateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.template_cache` | `TemplateCacheInfo` | 必返 | 模板缓存 |
| `result.template_cache.team_id` | `str` | 必返 | 团队 ID |
| `result.template_cache.template_id` | `str` | 必返 | 模板 ID |
| `result.template_cache.status` | `str` | 可缺 | 当前状态 |
| `result.template_cache.status_reason` | `str` | 可缺 | 状态原因 |
| `result.template_cache.progress` | `int` | 可缺 | 缓存进度 |
| `result.template_cache.created_time` | `str` | 可缺 | 创建时间 |
| `result.template_cache.image_digest` | `str` | 可缺 | 镜像摘要 |
| `result.template_cache.image_size_mb` | `int` | 可缺 | 镜像大小（MB） |
| `result.template_cache.ready_time` | `str` | 可缺 | 就绪时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`CloudPaginator[TemplateCacheInfo, TemplateCachePage]`，异步返回 `AsyncCloudPaginator[TemplateCacheInfo, TemplateCachePage]`。`pages.next_items()` 返回 `list[TemplateCacheInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `TemplateCachePage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.template_caches` | `list[TemplateCacheInfo]` | 成功读页时必返 | 本页模板缓存 |
| `item.team_id` | `str` | 可缺 | 团队 ID |
| `item.template_id` | `str` | 可缺 | 模板 ID |
| `item.status` | `str` | 可缺 | 当前状态 |
| `item.status_reason` | `str` | 可缺 | 状态原因 |
| `item.progress` | `int` | 可缺 | 缓存进度 |
| `item.created_time` | `str` | 可缺 | 创建时间 |
| `item.image_digest` | `str` | 可缺 | 镜像摘要 |
| `item.image_size_mb` | `int` | 可缺 | 镜像大小（MB） |
| `item.ready_time` | `str` | 可缺 | 就绪时间 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`TemplateCacheGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.template_cache` | `TemplateCacheInfo` | 必返 | 模板缓存 |
| `result.template_cache.team_id` | `str` | 必返 | 团队 ID |
| `result.template_cache.template_id` | `str` | 必返 | 模板 ID |
| `result.template_cache.status` | `str` | 可缺 | 当前状态 |
| `result.template_cache.status_reason` | `str` | 可缺 | 状态原因 |
| `result.template_cache.progress` | `int` | 可缺 | 缓存进度 |
| `result.template_cache.created_time` | `str` | 可缺 | 创建时间 |
| `result.template_cache.image_digest` | `str` | 可缺 | 镜像摘要 |
| `result.template_cache.image_size_mb` | `int` | 可缺 | 镜像大小（MB） |
| `result.template_cache.ready_time` | `str` | 可缺 | 就绪时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`WarmPoolCreateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.warm_pool` | `WarmPoolInfo` | 必返 | 预热池 |
| `result.warm_pool.team_id` | `str` | 必返 | 团队 ID |
| `result.warm_pool.template_id` | `str` | 必返 | 模板 ID |
| `result.warm_pool.capacity_policy` | `WarmPoolCapacityPolicyInfo` | 可缺 | 容量策略 |
| `result.warm_pool.capacity_policy.min_ready_sandboxes` | `int` | 可缺 | 至少保留的就绪实例数 |
| `result.warm_pool.capacity_policy.scheduled_policies` | `list[WarmPoolScheduledPolicyInfo]` | 可缺 | 定时容量策略 |
| `result.warm_pool.capacity_policy.scheduled_policies[].name` | `str` | 可缺 | 名称 |
| `result.warm_pool.capacity_policy.scheduled_policies[].schedule_expression` | `str` | 可缺 | 调度表达式 |
| `result.warm_pool.capacity_policy.scheduled_policies[].start_time` | `str` | 可缺 | 开始时间 |
| `result.warm_pool.capacity_policy.scheduled_policies[].end_time` | `str` | 可缺 | 结束时间 |
| `result.warm_pool.capacity_policy.scheduled_policies[].time_zone` | `str` | 可缺 | 时区 |
| `result.warm_pool.capacity_policy.scheduled_policies[].target` | `int` | 可缺 | 定时策略的目标容量 |
| `result.warm_pool.deleting` | `bool` | 可缺 | 是否正在删除 |
| `result.warm_pool.source_unavailable` | `bool` | 可缺 | 模板来源是否不可用 |
| `result.warm_pool.target_capacity` | `int` | 可缺 | 目标预热实例数 |
| `result.warm_pool.ready` | `int` 或 `None` | 可缺 | 已就绪的实例数 |
| `result.warm_pool.preparing` | `int` 或 `None` | 可缺 | 准备中的实例数 |
| `result.warm_pool.releasing` | `int` 或 `None` | 可缺 | 释放中的实例数 |
| `result.warm_pool.capacity_observed_time` | `str` 或 `None` | 可缺 | 最近一次统计容量的时间 |
| `result.warm_pool.current_error` | `str` 或 `None` | 可缺 | 当前错误信息 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`，异步返回 `AsyncCloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`。`pages.next_items()` 返回 `list[WarmPoolConfigInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `WarmPoolPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.warm_pools` | `list[WarmPoolConfigInfo]` | 成功读页时必返 | 本页预热池 |
| `item.team_id` | `str` | 可缺 | 团队 ID |
| `item.template_id` | `str` | 可缺 | 模板 ID |
| `item.capacity_policy` | `WarmPoolCapacityPolicyInfo` | 可缺 | 容量策略 |
| `item.capacity_policy.min_ready_sandboxes` | `int` | 可缺 | 至少保留的就绪实例数 |
| `item.capacity_policy.scheduled_policies` | `list[WarmPoolScheduledPolicyInfo]` | 可缺 | 定时容量策略 |
| `item.capacity_policy.scheduled_policies[].name` | `str` | 可缺 | 名称 |
| `item.capacity_policy.scheduled_policies[].schedule_expression` | `str` | 可缺 | 调度表达式 |
| `item.capacity_policy.scheduled_policies[].start_time` | `str` | 可缺 | 开始时间 |
| `item.capacity_policy.scheduled_policies[].end_time` | `str` | 可缺 | 结束时间 |
| `item.capacity_policy.scheduled_policies[].time_zone` | `str` | 可缺 | 时区 |
| `item.capacity_policy.scheduled_policies[].target` | `int` | 可缺 | 定时策略的目标容量 |
| `item.deleting` | `bool` | 可缺 | 是否正在删除 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.next_token` | `str` 或 `None` | 必返 | 下一页游标 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`WarmPoolGetResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.warm_pool` | `WarmPoolInfo` | 必返 | 预热池 |
| `result.warm_pool.team_id` | `str` | 必返 | 团队 ID |
| `result.warm_pool.template_id` | `str` | 必返 | 模板 ID |
| `result.warm_pool.capacity_policy` | `WarmPoolCapacityPolicyInfo` | 可缺 | 容量策略 |
| `result.warm_pool.capacity_policy.min_ready_sandboxes` | `int` | 可缺 | 至少保留的就绪实例数 |
| `result.warm_pool.capacity_policy.scheduled_policies` | `list[WarmPoolScheduledPolicyInfo]` | 可缺 | 定时容量策略 |
| `result.warm_pool.capacity_policy.scheduled_policies[].name` | `str` | 可缺 | 名称 |
| `result.warm_pool.capacity_policy.scheduled_policies[].schedule_expression` | `str` | 可缺 | 调度表达式 |
| `result.warm_pool.capacity_policy.scheduled_policies[].start_time` | `str` | 可缺 | 开始时间 |
| `result.warm_pool.capacity_policy.scheduled_policies[].end_time` | `str` | 可缺 | 结束时间 |
| `result.warm_pool.capacity_policy.scheduled_policies[].time_zone` | `str` | 可缺 | 时区 |
| `result.warm_pool.capacity_policy.scheduled_policies[].target` | `int` | 可缺 | 定时策略的目标容量 |
| `result.warm_pool.deleting` | `bool` | 可缺 | 是否正在删除 |
| `result.warm_pool.source_unavailable` | `bool` | 可缺 | 模板来源是否不可用 |
| `result.warm_pool.target_capacity` | `int` | 可缺 | 目标预热实例数 |
| `result.warm_pool.ready` | `int` 或 `None` | 可缺 | 已就绪的实例数 |
| `result.warm_pool.preparing` | `int` 或 `None` | 可缺 | 准备中的实例数 |
| `result.warm_pool.releasing` | `int` 或 `None` | 可缺 | 释放中的实例数 |
| `result.warm_pool.capacity_observed_time` | `str` 或 `None` | 可缺 | 最近一次统计容量的时间 |
| `result.warm_pool.current_error` | `str` 或 `None` | 可缺 | 当前错误信息 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`WarmPoolUpdateResult`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.warm_pool` | `WarmPoolInfo` | 必返 | 预热池 |
| `result.warm_pool.team_id` | `str` | 必返 | 团队 ID |
| `result.warm_pool.template_id` | `str` | 必返 | 模板 ID |
| `result.warm_pool.capacity_policy` | `WarmPoolCapacityPolicyInfo` | 可缺 | 容量策略 |
| `result.warm_pool.capacity_policy.min_ready_sandboxes` | `int` | 可缺 | 至少保留的就绪实例数 |
| `result.warm_pool.capacity_policy.scheduled_policies` | `list[WarmPoolScheduledPolicyInfo]` | 可缺 | 定时容量策略 |
| `result.warm_pool.capacity_policy.scheduled_policies[].name` | `str` | 可缺 | 名称 |
| `result.warm_pool.capacity_policy.scheduled_policies[].schedule_expression` | `str` | 可缺 | 调度表达式 |
| `result.warm_pool.capacity_policy.scheduled_policies[].start_time` | `str` | 可缺 | 开始时间 |
| `result.warm_pool.capacity_policy.scheduled_policies[].end_time` | `str` | 可缺 | 结束时间 |
| `result.warm_pool.capacity_policy.scheduled_policies[].time_zone` | `str` | 可缺 | 时区 |
| `result.warm_pool.capacity_policy.scheduled_policies[].target` | `int` | 可缺 | 定时策略的目标容量 |
| `result.warm_pool.deleting` | `bool` | 可缺 | 是否正在删除 |
| `result.warm_pool.source_unavailable` | `bool` | 可缺 | 模板来源是否不可用 |
| `result.warm_pool.target_capacity` | `int` | 可缺 | 目标预热实例数 |
| `result.warm_pool.ready` | `int` 或 `None` | 可缺 | 已就绪的实例数 |
| `result.warm_pool.preparing` | `int` 或 `None` | 可缺 | 准备中的实例数 |
| `result.warm_pool.releasing` | `int` 或 `None` | 可缺 | 释放中的实例数 |
| `result.warm_pool.capacity_observed_time` | `str` 或 `None` | 可缺 | 最近一次统计容量的时间 |
| `result.warm_pool.current_error` | `str` 或 `None` | 可缺 | 当前错误信息 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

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

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |
| `result.api_metadata.headers.get("retry-after")` | `str` 或 `None` | 响应头可缺 | 建议再次查询前等待的秒数 |
| `result.api_metadata.headers.get("location")` | `str` 或 `None` | 响应头可缺 | 查询删除进度的预热池地址 |

```python
result = client.WarmPool.delete(team_id=team_id, template_id=template_id)
print(dict(result))
```

## 嵌套输入字段

表中“必填”表示使用这项配置时需要提供该字段。

### `AgenticBucketVolumeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `agentic_bucket` | `str` | 必填 | — |
| `bucket_name` | `str` | 必填 | — |
| `bucket_path` | `str` | 可省 | — |
| `endpoint` | `str` | 必填 | — |
| `read_only` | `bool` | 可省 | — |

### `AllocateL4EndpointRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `internal_port` | `int` | 必填 | ≥ `1`，≤ `65535`，格式 `int32` |
| `protocol` | `str` | 可省 | 服务默认 `tcp` |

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

### `PauseSandboxRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `memory` | `bool` | 可省 | 服务默认 `True` |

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

### `SandboxState`

`'running' / 'pausing' / 'paused' / 'resuming' / 'snapshotting' / 'pause_fail' / 'resume_fail' / 'snapshot_failed' / 'terminated'`。

### `SandboxVolumeMount`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最少字符 `1` |
| `path` | `str` | 必填 | 正则 `^/` |

`name` 填当前 Team 的卷名，`path` 填实例内的绝对路径。同一卷可以挂到不同目录，每个目录只可使用一次。根目录、系统目录和隐藏目录不能挂载。

### `Tag`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `tag_key` | `str` | 必填 | 最少字符 `1` |
| `tag_value` | `str` | 必填 | — |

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

### `VolumeMounts`

`list[SandboxVolumeMount]`。最多项 `50`，元素唯一

### `WarmPoolCapacityPolicyInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `min_ready_sandboxes` | `int` | 必填 | 格式 `int64` |
| `scheduled_policies` | `list[WarmPoolScheduledPolicyInput]` | 可省 | — |

### `WarmPoolScheduledPolicyInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | — |
| `schedule_expression` | `str` | 必填 | — |
| `start_time` | `str` | 可省 | — |
| `end_time` | `str` | 可省 | — |
| `time_zone` | `str` | 可省 | — |
| `target` | `int` | 必填 | 格式 `int64` |
