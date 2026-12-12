# 保存快照和恢复实例

在支持快照的沙箱上保存当前状态。快照就绪后，可以用其 ID 或名称创建新实例。快照有单独的生命周期，用完后可按快照 ID 删除。[创建沙箱](sandbox.md) · [查询沙箱状态](sandbox.md#sandbox-状态)

[初始化客户端](preview-methods.md#如何调用资源方法) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

**保存、查询和清理**　[`create`](#snapshotcreate)、[`list`](#snapshotlist)、[`get_info`](#snapshotget_info)、[`delete`](#snapshotdelete)

## 从快照恢复文件

此例使用支持快照的二代 MicroSandbox。先创建或连接一个实例，取得句柄 `sb`，在释放源实例之前创建快照。[创建与连接沙箱](sandbox.md)`marker` 填新的快照名，`team_name` 填实例所属团队的名称。本例随后读取快照详情，使用具备 `sandbox:CreateSnapshot` 和 `sandbox:GetSnapshot` 权限的 RAM 身份。仅使用 Team Key 时也可以创建快照、在清单中查找并按 ID 恢复。

```python
sb.files.write("/tmp/sdk-gen2-roundtrip", b"hello from the snapshot\n")
result = client.Snapshot.create(
    team_id=team_id, sandbox_id=sb.sandbox_id, name=marker, request_timeout=90,
)
snapshot_id = result.snapshot.snapshot_id
```

用快照 ID 查询当前状态。

```python
info = client.Snapshot.get_info(snapshot_id, team_id=team_id)
print(info.snapshot.status)
```

状态为 `Available` 后，可以分别按快照 ID 或名称恢复。按 ID 时传 `snapshot_id=snapshot_id`，按名称时传 `snapshot_name=f"{team_name}/{marker}"`。创建时只传其中一项。下例使用名称。

```python
copy = client.Sandbox.create(team_id=team_id, snapshot_name=f"{team_name}/{marker}", timeout=480)
try:
    print(copy.sandbox_id != sb.sandbox_id)
    print(bytes(copy.files.read("/tmp/sdk-gen2-roundtrip", format="bytes")))
finally:
    copy.kill()
```

**杭州实例实测输出**

```text
True
b'hello from the snapshot\n'
```

释放源实例请调用 `sb.kill()`。快照可单独保留，需要删除时调用 `client.Snapshot.delete(snapshot_id, team_id=team_id)`。

## Snapshot

### `Snapshot.create`

使用已有 Team API Key 时，填写 `sandbox_id`、`team_id`，可附 `name`。从 `result.snapshot.snapshot_id` 和 `result.snapshot.names` 读取网关回执。要在创建时加资源标签，请用 RAM 身份。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 支持快照的 MicroSandbox 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `name` | `str` | 非必填 | 名称 |
| `resource_tags` | `list[CreateSnapshotResourceTagsItem]` | 非必填 | 资源标签 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `CreateSnapshotResourceTagsItem` | `tag_key: str`、`tag_value: str` |

本版在提交请求前拒绝 `client_token`、`snapshot_retention`。

**出参**　`SnapshotCreateResult`。

<a id="preview-control-snapshot"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot` | `SnapshotInfo` | 必返 | 快照信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 服务返回时包含 `success`（布尔值）和 `httpStatusCode`（整数）。实际 HTTP 状态读取 `result.api_metadata.status_code`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `result.snapshot.name` | `str` | 可缺 | 快照名称。 |
| `result.snapshot.names` | `list[str] / None` | 可缺 | 服务返回的完整快照名数组，空数组和显式 null 均保留。 |
| `result.snapshot.tag` | `str` | 可缺 | 快照的版本标签。 |
| `result.snapshot.team_id` | `str` | 可缺 | 所属 Team ID。 |
| `result.snapshot.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.snapshot.user_id` | `str` | 可缺 | 快照所属用户 ID。 |
| `result.snapshot.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.snapshot.status` | `str` | 可缺 | 快照状态，例如 `Available`。 |
| `result.snapshot.cpu_count` | `float` | 可缺 | 创建快照时的 vCPU 核数。 |
| `result.snapshot.memory_mb` | `int` | 可缺 | 创建快照时的内存规格，单位 MB。 |
| `result.snapshot.source_sandbox_id` | `str` | 可缺 | 源实例 ID。 |
| `result.snapshot.created_time` | `str` | 可缺 | 快照创建时间。 |
| `result.snapshot.expired_time` | `str` | 可缺 | 快照到期时间。 |
| `result.snapshot.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 云资源标签，与快照版本标签 `tag` 分开。 |
| `result.snapshot.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `result.snapshot.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Snapshot.create(
    team_id=team_id, sandbox_id=sandbox_id, name=snapshot_name, request_timeout=90,
)
print(type(result).__name__, {"snapshot_id": result.snapshot.snapshot_id, "status": result.snapshot.status})
```

**实际输出**

```text
SnapshotCreateResult {'snapshot_id': '<snapshot-id>', 'status': 'Available'}
```

### `Snapshot.list`

使用已有 Team API Key 时，可传 `sandbox_id`、`name`、`max_results`、`next_token`。Team 默认为该 Key 绑定的 Team。返回每项的 `snapshot_id` 和 `names`。资源组或标签筛选需要 RAM 身份。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 省略时查询当前身份有权访问的资源。 按资源组筛选时须提供 Team。 |
| `sandbox_id` | `str` | 非必填 | 实例 ID |
| `name` | `str` | 非必填 | 名称 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `max_results` | `int` | 非必填 | 每页条数，省略时使用服务默认页长，最多 100 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `resource_tags` | `list[ListSnapshotsResourceTagsItem]` | 非必填 | 标签筛选，例如 `[{"tag_key": "stage", "tag_value": "dev"}]`。每项的 `tag_key`、`tag_value` 均非必填 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `ListSnapshotsResourceTagsItem` | `tag_key: str`、`tag_value: str` |

**出参**　同步返回 `CloudPaginator[SnapshotInfo, SnapshotPage]`，异步返回 `AsyncCloudPaginator[SnapshotInfo, SnapshotPage]`。

<a id="preview-control-page-snapshot"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.query` | `dict` | 必返 | 原始查询的副本，保存 Team、已传的业务筛选、页大小和初始游标。修改副本不会改变下一页查询。 |
| `pages.limit` | `int` | 可缺 | 调用时指定的 max_results，省略时为 UNSET。 |
| `pages.name` | `str` | 可缺 | 调用时指定的快照名称，省略时为 UNSET。 |
| `pages.sandbox_id` | `str` | 可缺 | 调用时指定的源实例 ID，省略时为 UNSET。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `SnapshotPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `SnapshotPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[SnapshotInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.snapshots` | `list[SnapshotInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.max_results` | `int` | 可缺 | 每页条数。 |
| `page.total_count` | `int` | 可缺 | 服务返回的总数。缺省为 `UNSET`，返回 0 时保留 0。 |
| `page.code` | `str / None` | 可缺 | 本页响应正文中的业务码。服务省略时为 `None`。 |
| `page.message` | `str / None` | 可缺 | 本页响应正文中的说明。服务省略时为 `None`。 |
| `page.request_id` | `str` 或 `None` | 可缺 | 本页请求 ID，正文省略时取响应头。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `SnapshotInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `item.name` | `str` | 可缺 | 快照名称。 |
| `item.names` | `list[str] / None` | 可缺 | 服务返回的完整快照名数组，空数组和显式 null 均保留。 |
| `item.tag` | `str` | 可缺 | 快照的版本标签。 |
| `item.team_id` | `str` | 可缺 | 服务返回的所属 Team ID。 |
| `item.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `item.user_id` | `str` | 可缺 | 快照所属用户 ID。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.status` | `str` | 可缺 | 快照状态，例如 `Available`。 |
| `item.cpu_count` | `float` | 可缺 | 创建快照时的 vCPU 核数。 |
| `item.memory_mb` | `int` | 可缺 | 创建快照时的内存规格，单位 MB。 |
| `item.source_sandbox_id` | `str` | 可缺 | 源实例 ID。 |
| `item.created_time` | `str` | 可缺 | 快照创建时间。 |
| `item.expired_time` | `str` | 可缺 | 快照到期时间。 |
| `item.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 云资源标签，与快照版本标签 `tag` 分开。 |
| `item.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

**调用**

```python
pages = client.Snapshot.list(team_id=team_id, sandbox_id=sandbox_id, max_results=50)
items = pages.next_items()
for item in items:
    if item.snapshot_id == snapshot_id:
        print({"type": type(item).__name__, "status": item.status,
               "same_source": item.source_sandbox_id == sandbox_id, "same_name": item.name == snapshot_name})
```

**实际输出**

```text
{'type': 'SnapshotInfo', 'status': 'Available', 'same_source': True, 'same_name': True}
```

**读取这次列表响应的计数和请求 ID**

```python
from agent_sandbox_sdk import UNSET

pages = client.Snapshot.list(team_id=team_id, max_results=1, request_timeout=10)
items = pages.next_items()
page = pages.last_result
print(pages.last_metadata.status_code, len(items),
      page.total_count is not UNSET, bool(page.request_id))
```

**实际输出**

```text
200 0 True True
```

### `Snapshot.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | 快照 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`SnapshotGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot` | `SnapshotInfo` | 必返 | 快照信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 服务返回时包含 `success`（布尔值）和 `httpStatusCode`（整数）。实际 HTTP 状态读取 `result.api_metadata.status_code`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.snapshot.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `result.snapshot.name` | `str` | 可缺 | 快照名称。 |
| `result.snapshot.names` | `list[str] / None` | 可缺 | 服务返回的完整快照名数组，空数组和显式 null 均保留。 |
| `result.snapshot.tag` | `str` | 可缺 | 快照的版本标签。 |
| `result.snapshot.team_id` | `str` | 可缺 | 所属 Team ID。 |
| `result.snapshot.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.snapshot.user_id` | `str` | 可缺 | 快照所属用户 ID。 |
| `result.snapshot.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.snapshot.status` | `str` | 可缺 | 快照状态，例如 `Available`。 |
| `result.snapshot.cpu_count` | `float` | 可缺 | 创建快照时的 vCPU 核数。 |
| `result.snapshot.memory_mb` | `int` | 可缺 | 创建快照时的内存规格，单位 MB。 |
| `result.snapshot.source_sandbox_id` | `str` | 可缺 | 源实例 ID。 |
| `result.snapshot.created_time` | `str` | 可缺 | 快照创建时间。 |
| `result.snapshot.expired_time` | `str` | 可缺 | 快照到期时间。 |
| `result.snapshot.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 云资源标签，与快照版本标签 `tag` 分开。 |
| `result.snapshot.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `result.snapshot.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = await client.AsyncSnapshot.get_info(snapshot_id, team_id=team_id)
print({"response_type": type(result).__name__,
       "snapshot_id": result.snapshot.snapshot_id, "status": result.snapshot.status})
```

**实际输出**

```text
{'response_type': 'SnapshotGetResult', 'snapshot_id': '<snapshot-id>', 'status': 'Available'}
```

### `Snapshot.delete`

使用已有 Team API Key 时，请传创建或列表返回的快照 ID。SDK 将这个 ID 直接提交给网关。该地址也能删除普通模板，传入普通模板 ID 会删除对应模板。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `snapshot_id` | `str` | 必填 | 快照 ID |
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
result = await client.AsyncSnapshot.delete(snapshot_id=snapshot_id, team_id=team_id)
print(type(result).__name__, {"code": result.code})
```

**实际输出**

```text
OperationSuccessResult {'code': '200'}
```
