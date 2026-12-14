# 查询团队资源用量

指定用量类型、起止时间和统计粒度，查询账号的资源用量。可以用 Team ID 缩小查询范围。返回的每个分组包含相应时段的数据。需要监控采样值时，使用指标查询。[查询云监控指标](metrics.md)

[初始化客户端](preview-methods.md#如何调用资源方法) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

## ResourceUsage

### `ResourceUsage.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 按 Team 查询时填写。省略时查询当前账号。 |
| `template_id` | `str` | 非必填 | 要查询的模板 ID。请同时填写模板所属的 teamID。 |
| `snapshot_id` | `str` | 非必填 | 指定要查询历史用量的快照 ID。 |
| `qos`、`sandbox_plan` | `str` | 非必填 | 两个参数使用同一个服务筛选字段 `sandboxPlan`。同传时须取相同值。 要查询的沙箱版本，可选 eco、std、pro、ent。 |
| `group_by` | `list[str]` | 非必填 | 可按 teamID、templateID、snapshotID、sandboxPlan 的任意组合分组，各键只填一次。不填时按整个查询范围汇总。按 snapshotID 分组时，仅返回关联到快照的用量。 |
| `usage_names` | `list[str]` | 必填 | 每次请求指定 1～8 个不同的用量项名称。可选用量项见资源用量指标目录。 |
| `start_time` | `str` | 必填 | 查询的开始时间，包含此时刻。请填写 UTC 整点，例如 00:00 UTC。 |
| `end_time` | `str` | 必填 | 查询的结束时间，区间不含此时刻。请填写 UTC 整点，最晚可填当前小时的起点。一次可查询最多 7 天，结束时间须晚于开始时间。 |
| `granularity` | `str` | 必填 | 选 All 可查看整个查询区间的累计用量。选 Hour 按小时查看。选 Day 从 startTime 起每 24 小时汇总，最后一段可不足 24 小时。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数。省略时沿用客户端设置。 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次调用要附加的 HTTP 请求头。 |

**出参**　`ResourceUsageGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.request_id` | `str` | 可缺 | 请求 ID |
| `result.code` | `str` | 可缺 | 结果码 |
| `result.message` | `str` | 可缺 | 结果说明 |
| `result.resource_usage` | `RegionalResourceUsageInfo` | 可缺 | 查询区间及各组的用量结果。 |
| `result.resource_usage.start_time` | `str` | 必返 | 请求区间的起点，包含该时刻 |
| `result.resource_usage.end_time` | `str` | 必返 | 请求区间的终点，不包含该时刻 |
| `result.resource_usage.granularity` | `str` | 必返 | 本次查询使用的汇总粒度，取值为 All、Hour 或 Day。 |
| `result.resource_usage.group_by` | `list[str]` | 必返 | 本次查询使用的分组键。不分组时为空数组。 |
| `result.resource_usage.groups` | `list[RegionalResourceUsageInfoGroupsItem]` | 必返 | 各分组的用量。不分组时汇总整个查询范围。没有匹配分组时返回空数组。 |
| `result.resource_usage.groups[].dimensions` | `dict[str, str]` | 必返 | 本组用量对应的 Team、模板、快照或沙箱版本 |
| `result.resource_usage.groups[].items` | `list[RegionalResourceUsageInfoGroupsItemItemsItem]` | 必返 | 每个请求用量项在本组中的查询结果。 |
| `result.resource_usage.groups[].items[].usage_name` | `str` | 必返 | 请求中指定的用量项名称。 |
| `result.resource_usage.groups[].items[].unit` | `str` | 必返 | 用量单位。CPU 为 CoreSecond（核秒），内存和磁盘为 GiBSecond（GiB 秒） |
| `result.resource_usage.groups[].items[].total` | `int` 或 `float` | 可缺 | 整个查询区间的累计用量，可省略。零表示累计用量为零 |
| `result.resource_usage.groups[].items[].buckets` | `list[RegionalResourceUsageInfoGroupsItemItemsItemBucketsItem]` | 可缺 | 按时间顺序返回有用量数据的小时或日分段。无可用分段时返回空数组。granularity 为 All 时省略。 |
| `result.resource_usage.groups[].items[].buckets[].start_time` | `str` | 必返 | 这段用量统计的开始时间，包含此时刻 |
| `result.resource_usage.groups[].items[].buckets[].end_time` | `str` | 必返 | 这段用量统计的结束时间，区间不含此时刻 |
| `result.resource_usage.groups[].items[].buckets[].quantity` | `int` 或 `float` | 必返 | 这段时间内的累计用量，单位见 unit。 |
| `result.success` | `bool` | 可缺 | 服务返回的操作结果。 |
| `result.http_status_code` | `int` | 可缺 | 服务正文记录的 HTTP 状态码。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
from agent_sandbox_sdk import UNSET

result = client.ResourceUsage.get_info(team_id=team_id, usage_names=["activeVCPU"], start_time=start_time, end_time=end_time, granularity="Hour")
if result.resource_usage is not UNSET:
    print(len(result.resource_usage.groups))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。


**实际输出**

在杭州按一个 Team 查询最近两个已结束的 UTC 整点小时，指定 `activeVCPU` 和 `Hour` 时，同步和异步调用均返回 HTTP 200。该时段有 0 个用量分组，请求 ID 有值。
