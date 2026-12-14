# Snapshot

[控制方法与请求 ID](control.md) · [配置与权限](configuration.md) · [分页](pagination.md)

使用所选地域的 `2026-12-15` 接口。表中业务取值和范围由服务端判定，嵌套字段的必填条件在填写父对象时生效。示例中的 ID 和资源名称请换成自己的值。未附实际输出的示例仅展示调用和取值方式。

## `Snapshot.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `client_token` | `str` | 非必填 | 同一次创建重试时复用的幂等标识。最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 该团队中创建来源明确为 `pop` 的实例 ID。可见实例若来源为 `e2b`、缺失或未知，服务返回 403 |
| `snapshot_retention` | `int` | 非必填 | 快照保留秒数，省略时使用地域默认值。格式 `int64` |
| `name` | `str` | 非必填 | 名称 |
| `resource_tags` | `list[dict]` | 非必填 | 资源标签 |
| `resource_tags[].tag_key` | `str` | 非必填 | 标签键 |
| `resource_tags[].tag_value` | `str` | 非必填 | 标签值 |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`SnapshotCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `result.snapshot.memory_mb` | `int` | 可缺 | 创建快照时的内存规格 |
| `result.snapshot.source_sandbox_id` | `str` | 可缺 | 源实例 ID |
| `result.snapshot.created_time` | `str` | 可缺 | 创建时间 |
| `result.snapshot.expired_time` | `str` | 可缺 | 到期时间 |
| `result.snapshot.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 资源标签 |
| `result.snapshot.resource_tags[].tag_key` | `str` | 可缺 | 标签键 |
| `result.snapshot.resource_tags[].tag_value` | `str` | 可缺 | 标签值 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Snapshot.create(team_id=team_id, sandbox_id=sandbox_id, name="reports-before-update")
print(result.snapshot.snapshot_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Snapshot.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `sandbox_id` | `str` | 非必填 | 实例 ID |
| `name` | `str` | 非必填 | 名称 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `max_results` | `int` | 非必填 | 每页最多返回的记录数。服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 上一页返回的游标。服务默认 `None` |
| `resource_tags` | `list[dict]` | 非必填 | 资源标签 |
| `resource_tags[].tag_key` | `str` | 非必填 | 标签键 |
| `resource_tags[].tag_value` | `str` | 非必填 | 标签值 |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`CloudPaginator[SnapshotInfo, SnapshotPage]`，异步返回 `AsyncCloudPaginator[SnapshotInfo, SnapshotPage]`。`pages.next_items()` 返回 `list[SnapshotInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `SnapshotPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `pages.query` | `dict` | 必返 | 原始查询的副本，保存 Team、已传的业务筛选、页大小和初始游标。修改副本不会改变下一页查询 |
| `pages.limit` | `int` | 可缺 | 调用时指定的 max_results，省略时为 UNSET |
| `pages.name` | `str` | 可缺 | 调用时指定的快照名称，省略时为 UNSET |
| `pages.sandbox_id` | `str` | 可缺 | 调用时指定的源实例 ID，省略时为 UNSET |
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
| `item.memory_mb` | `int` | 可缺 | 创建快照时的内存规格 |
| `item.source_sandbox_id` | `str` | 可缺 | 源实例 ID |
| `item.created_time` | `str` | 可缺 | 创建时间 |
| `item.expired_time` | `str` | 可缺 | 到期时间 |
| `item.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 资源标签 |
| `item.resource_tags[].tag_key` | `str` | 可缺 | 标签键 |
| `item.resource_tags[].tag_value` | `str` | 可缺 | 标签值 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.total_count` | `int` | 可缺 | 匹配记录总数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.Snapshot.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.snapshot_id for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

## `Snapshot.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `snapshot_id` | `str` | 必填 | 快照 ID |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`SnapshotGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `result.snapshot.memory_mb` | `int` | 可缺 | 创建快照时的内存规格 |
| `result.snapshot.source_sandbox_id` | `str` | 可缺 | 源实例 ID |
| `result.snapshot.created_time` | `str` | 可缺 | 创建时间 |
| `result.snapshot.expired_time` | `str` | 可缺 | 到期时间 |
| `result.snapshot.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 资源标签 |
| `result.snapshot.resource_tags[].tag_key` | `str` | 可缺 | 标签键 |
| `result.snapshot.resource_tags[].tag_value` | `str` | 可缺 | 标签值 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Snapshot.get_info(team_id=team_id, snapshot_id=snapshot_id)
print(result.snapshot.snapshot_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Snapshot.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `snapshot_id` | `str` | 必填 | 快照 ID |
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
result = client.Snapshot.delete(team_id=team_id, snapshot_id=snapshot_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```
