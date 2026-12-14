# Quota

[控制方法与请求 ID](control.md) · [配置与权限](configuration.md) · [分页](pagination.md)

使用所选地域的 `2026-12-15` 接口。表中业务取值和范围由服务端判定，嵌套字段的必填条件在填写父对象时生效。示例中的 ID 和资源名称请换成自己的值。未附实际输出的示例仅展示调用和取值方式。

## `Quota.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `max_results` | `int` | 非必填 | 每页最多返回的记录数。服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 上一页返回的游标。服务默认 `None` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`CloudPaginator[QuotaInfo, QuotaPage]`，异步返回 `AsyncCloudPaginator[QuotaInfo, QuotaPage]`。`pages.next_items()` 返回 `list[QuotaInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `page.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.Quota.list(max_results=20)
items = pages.next_items()
print([item.tag_value for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

## `Quota.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`QuotaGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Quota.get_info(team_id=team_id)
print(result.quota.cpu)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Quota.update`

**入参**　至少传一项配额。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `cpu` | `int 或 float` | 非必填 | 单位 vCPU。与 memory_size 同时传 -1 可清除两项配额。≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int` | 非必填 | 单位 MB。≥ `-1`，格式 `int32` |
| `instance_count` | `int` | 非必填 | 实例数。格式 `int32` |
| `scaling_cpu_per_minute` | `int / None` | 非必填 | 每分钟可新增的 vCPU 核数。0 禁止增加，-1 使用账号共享额度，省略或传 None 保留。格式 `int64` |
| `create_snapshot_concurrency` | `int` | 非必填 | 创建快照的并发数。格式 `int32` |
| `pause_concurrency` | `int` | 非必填 | 暂停实例的并发数。格式 `int32` |
| `resume_concurrency` | `int` | 非必填 | 恢复实例的并发数。格式 `int32` |
| `create_sandbox_concurrency` | `int` | 非必填 | 从快照创建实例的并发数。格式 `int32` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`QuotaUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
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
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Quota.update(team_id=team_id, cpu=cpu_limit, memory_size=memory_limit_mb)
print(result.quota.cpu)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Quota.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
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
result = client.Quota.delete(team_id=team_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```
