# 查看和调整团队配额

按 Team ID 查询配额，可查看该团队允许使用的资源量。调整前先查当前配额和用量，提交更新后可按同一 Team ID 再查一次。[查找 Team ID](team.md) · [查询历史用量](resource-usage.md)

[初始化客户端](preview-methods.md#如何调用资源方法) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

**读取与修改**　[`list`](#quotalist)、[`get_info`](#quotaget_info)、[`update`](#quotaupdate)、[`delete`](#quotadelete)

## Quota

### `Quota.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `max_results` | `int` | 非必填 | 每页条数，省略时使用服务默认页长 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[QuotaInfo, QuotaPage]`，异步返回 `AsyncCloudPaginator[QuotaInfo, QuotaPage]`。

<a id="preview-control-page-quota"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `QuotaPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `QuotaPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[QuotaInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.quotas` | `list[QuotaInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.max_results` | `int` | 可缺 | 每页条数。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `QuotaInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.tag_value` | `str` | 可缺 | 计量该配额的 Team ID。 |
| `item.cpu` | `int` | 可缺 | vCPU 配额，单位核。 |
| `item.memory_size` | `int` | 可缺 | 内存配额，单位 MB。 |
| `item.instance_count` | `int` | 可缺 | 实例数配额。 |
| `item.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟可分配的 vCPU 核数。 |
| `item.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数上限。 |
| `item.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数上限。 |
| `item.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数上限。 |
| `item.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数上限。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

**调用**

```python
pages = client.AsyncQuota.list(max_results=100)
items = []
while pages.has_next and not items:
    items = [row for row in await pages.next_items() if row.tag_value == team_id]
print([{"cpu": r.cpu, "memory_size": r.memory_size, "instance_count": r.instance_count} for r in items])
```

**实际输出**

```text
[{'cpu': 0, 'memory_size': 0, 'instance_count': 0}]
```

### `Quota.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`QuotaGetResult`。

<a id="preview-control-quota"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota` | `QuotaInfo` | 必返 | 团队配额信息。 |
| `result.usage` | `QuotaUsageInfo` | 必返 | 当前已占用的额度。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota.tag_value` | `str` | 可缺 | 计量该配额的 Team ID。 |
| `result.quota.cpu` | `int` | 可缺 | vCPU 配额，单位核。 |
| `result.quota.memory_size` | `int` | 可缺 | 内存配额，单位 MB。 |
| `result.quota.instance_count` | `int` | 可缺 | 实例数配额。 |
| `result.quota.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟可分配的 vCPU 核数。 |
| `result.quota.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数上限。 |
| `result.quota.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数上限。 |
| `result.quota.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数上限。 |
| `result.quota.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数上限。 |
| `result.usage.cpu` | `float` | 可缺 | 当前占用的 vCPU 核数，可有小数。 |
| `result.usage.memory_size` | `float` | 可缺 | 当前占用的内存，单位 MB。 |
| `result.usage.instance_count` | `int` | 可缺 | 已占用的实例名额数。 |
| `result.usage.scaling_cpu_per_minute` | `float` | 可缺 | 创建实例已消耗、尚未补回的 vCPU 核数，可有小数。 |
| `result.usage.create_snapshot_concurrency` | `int` | 可缺 | 已占用的创建快照并发数。 |
| `result.usage.pause_concurrency` | `int` | 可缺 | 已占用的暂停并发数。 |
| `result.usage.resume_concurrency` | `int` | 可缺 | 已占用的恢复并发数。 |
| `result.usage.create_sandbox_concurrency` | `int` | 可缺 | 已占用的从快照创建实例并发数。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Quota.get_info(team_id=team_id)
print(type(result).__name__, {"cpu": result.quota.cpu, "memory_size": result.quota.memory_size, "instance_count": result.quota.instance_count, "usage_present": result.usage is not UNSET})
```

**实际输出**

```text
QuotaGetResult {'cpu': 0, 'memory_size': 0, 'instance_count': 0, 'usage_present': True}
```

### `Quota.update`

**入参**

至少填写一项配额。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `cpu` | `int` | 非必填 | vCPU 核数，整数。取消限额时与 `memory_size` 一起传 `-1` |
| `memory_size` | `int` | 非必填 | MB，按 1024 MB 换算为整数 GB。不能传 `-1024`，换算后会误取消限额。取消限额时与 `cpu` 一起传 `-1` |
| `instance_count` | `int` | 非必填 | 实例数量配额，取值须在 32 位整数范围内 |
| `scaling_cpu_per_minute` | `int / None` | 非必填 | 每分钟允许扩充的 vCPU 核数，最小值为 `-1` |
| `create_snapshot_concurrency` | `int / None` | 非必填 | 创建快照并发数 |
| `pause_concurrency` | `int / None` | 非必填 | 暂停并发数 |
| `resume_concurrency` | `int / None` | 非必填 | 恢复并发数 |
| `create_sandbox_concurrency` | `int / None` | 非必填 | 从快照创建实例的并发数 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`QuotaUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota` | `QuotaInfo` | 必返 | 团队配额信息。 |
| `result.usage` | `QuotaUsageInfo` | 可缺 | 当前已占用的额度。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota.tag_value` | `str` | 可缺 | 计量该配额的 Team ID。 |
| `result.quota.cpu` | `int` | 可缺 | vCPU 配额，单位核。 |
| `result.quota.memory_size` | `int` | 可缺 | 内存配额，单位 MB。 |
| `result.quota.instance_count` | `int` | 可缺 | 实例数配额。 |
| `result.quota.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟可分配的 vCPU 核数。 |
| `result.quota.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数上限。 |
| `result.quota.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数上限。 |
| `result.quota.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数上限。 |
| `result.quota.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数上限。 |
| `result.usage.cpu` | `float` | 可缺 | 当前占用的 vCPU 核数，可有小数。 |
| `result.usage.memory_size` | `float` | 可缺 | 当前占用的内存，单位 MB。 |
| `result.usage.instance_count` | `int` | 可缺 | 已占用的实例名额数。 |
| `result.usage.scaling_cpu_per_minute` | `float` | 可缺 | 创建实例已消耗、尚未补回的 vCPU 核数，可有小数。 |
| `result.usage.create_snapshot_concurrency` | `int` | 可缺 | 已占用的创建快照并发数。 |
| `result.usage.pause_concurrency` | `int` | 可缺 | 已占用的暂停并发数。 |
| `result.usage.resume_concurrency` | `int` | 可缺 | 已占用的恢复并发数。 |
| `result.usage.create_sandbox_concurrency` | `int` | 可缺 | 已占用的从快照创建实例并发数。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
# test_team_id 填专用测试团队的 ID。本例会将三项配额都设为 0。
result = client.Quota.update(team_id=test_team_id, cpu=0, memory_size=0, instance_count=0)
print(type(result).__name__, {"cpu": result.quota.cpu, "memory_size": result.quota.memory_size, "instance_count": result.quota.instance_count, "usage_present": result.usage is not UNSET})
```

**实际输出**

```text
QuotaUpdateResult {'cpu': 0, 'memory_size': 0, 'instance_count': 0, 'usage_present': False}
```

### `Quota.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = client.Quota.delete(team_id=team_id)
print(type(result).__name__, {"code": result.code})
```

**实际输出**

```text
OperationSuccessResult {'code': '200'}
```
