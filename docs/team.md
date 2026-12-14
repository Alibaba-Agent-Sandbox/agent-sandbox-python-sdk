# Team

[控制方法与请求 ID](control.md) · [配置与权限](configuration.md) · [分页](pagination.md)

使用所选地域的 `2026-12-15` 接口。表中业务取值和范围由服务端判定，嵌套字段的必填条件在填写父对象时生效。示例中的 ID 和资源名称请换成自己的值。未附实际输出的示例仅展示调用和取值方式。

## `Team.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | 名称 |
| `description` | `str` | 非必填 | 资源描述 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `qos` | `str` | 非必填 | 套餐。服务列出的值 `economy`、`default`、`performance` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`TeamCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `result.team.plan` | `str` | 可缺 | 套餐 |
| `result.team.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Team.create(name="reports", description="Report jobs")
print(result.team.team_id, result.team.name)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Team.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | 名称 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `max_results` | `int` | 非必填 | 每页最多返回的记录数。服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 上一页返回的游标。服务默认 `None`，最少字符 `1` |
| `qos` | `str` | 非必填 | 套餐。服务列出的值 `economy`、`default`、`performance` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`CloudPaginator[TeamInfo, TeamPage]`，异步返回 `AsyncCloudPaginator[TeamInfo, TeamPage]`。`pages.next_items()` 返回 `list[TeamInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `item.plan` | `str` | 可缺 | 套餐 |
| `item.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.total` | `int` | 可缺 | 记录总数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.Team.list(max_results=20)
items = pages.next_items()
print([item.name for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

## `Team.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`TeamGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `result.team.plan` | `str` | 可缺 | 套餐 |
| `result.team.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Team.get_info(team_id=team_id)
print(result.team.team_id, result.team.name)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Team.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID |
| `description` | `str` | 非必填 | 资源描述 |
| `name` | `str` | 非必填 | 名称 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `qos` | `str` | 非必填 | 套餐。服务列出的值 `economy`、`default`、`performance` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`TeamUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `result.team.plan` | `str` | 可缺 | 套餐 |
| `result.team.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Team.update(team_id=team_id, description="Daily report jobs")
print(result.team.team_id, result.team.name)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Team.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Team.delete(team_id=team_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```
