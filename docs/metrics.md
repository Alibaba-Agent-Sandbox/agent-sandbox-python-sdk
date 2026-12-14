# 查询云监控指标

指定查询范围、指标名和时间段，读取服务返回的时间序列、采样值及单位。需要查看某一台实例的 CPU、内存等历史采样时，使用实例指标方法。[实例指标](sandbox.md#实例指标与-mcp-网关) · [查询资源用量](resource-usage.md)

[初始化客户端](preview-methods.md#如何调用资源方法) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

## Metrics

### `Metrics.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 按 Team 查询时填写。省略时查询当前账号。账号配额和 Team 配额须分别查询。 |
| `template_id` | `str` | 非必填 | 要查询的模板 ID。请同时填写模板所属的 teamID。 |
| `qos`、`sandbox_plan` | `str` | 非必填 | 两个参数使用同一个服务筛选字段 `sandboxPlan`。同传时须取相同值。 按沙箱版本查询沙箱数量。仅适用于 sandboxCount，可选 eco、std、pro、ent。 |
| `group_by` | `list[str]` | 非必填 | 例如，按 teamID 分组可分别查看各 Team 的指标。可组合最多 4 个不同的分组键，可用键因指标而异。不填时返回查询范围的整体结果。 |
| `metric_names` | `list[str]` | 必填 | 每次请求指定 1～16 个不同的指标名称。可选指标及适用范围见监控指标目录。 |
| `sandbox_id` | `str` | 非必填 | 要查询的沙箱 ID。请同时填写所属的 teamID 和 templateID，并选择支持按沙箱查询的指标。 |
| `period` | `int` | 必填 | 单点和时序查询均须填写。时序查询中表示相邻数据点的间隔，单位为秒。可选值为 60、300、900、1800、3600、86400。 |
| `time` | `str` | 非必填 | 单点查询的时刻，填写当前或过去的 UTC 时间，精确到秒。省略 time、startTime 和 endTime 时，查询当前时刻。 |
| `start_time` | `str` | 非必填 | 时序查询的开始时间，包含此时刻。请按示例填写 UTC 时间，精确到秒，并同时填写 endTime。 |
| `end_time` | `str` | 非必填 | 时序查询的结束时间，区间不含此时刻。使用 UTC 整秒时间，须晚于 startTime。一次最多查询 7 天。区间须包含至少一个按 period 对齐的时间点，且这些时间点不能晚于当前时间。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数。省略时沿用客户端设置。 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次调用要附加的 HTTP 请求头。 |

**出参**　`MetricsGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.request_id` | `str` | 可缺 | 请求 ID |
| `result.code` | `str` | 可缺 | 结果码 |
| `result.message` | `str` | 可缺 | 结果说明 |
| `result.metric_data` | `RegionalMetricDataInfo` | 可缺 | 各指标的查询结果。以 QuotaRatio 结尾的指标返回 0～100 的百分数（Percent），例如 25 表示 25%。 |
| `result.metric_data.period` | `int` | 必返 | 本次查询使用的数据点间隔，单位为秒。 |
| `result.metric_data.time` | `str` | 可缺 | 查询的时刻。仅单点查询返回。 |
| `result.metric_data.start_time` | `str` | 可缺 | 时序查询的开始时间，包含此时刻 |
| `result.metric_data.end_time` | `str` | 可缺 | 时序查询的结束时间，区间不含此时刻 |
| `result.metric_data.group_by` | `list[str]` | 必返 | 本次查询使用的分组键。不分组时为空数组。 |
| `result.metric_data.results` | `list[RegionalMetricDataInfoResultsItem]` | 必返 | 每个请求指标对应一条结果。 |
| `result.metric_data.results[].metric_name` | `str` | 必返 | 对应请求中的指标名称。 |
| `result.metric_data.results[].unit` | `str` | 必返 | 指标值的单位，例如 Core 表示 CPU 核。 |
| `result.metric_data.results[].series` | `list[RegionalMetricDataInfoResultsItemSeriesItem]` | 必返 | 该指标的各条时间序列。没有数据点时返回空数组。 |
| `result.metric_data.results[].series[].dimensions` | `dict[str, str]` | 必返 | 这条序列对应的 Team、模板或其他分组值。 |
| `result.metric_data.results[].series[].points` | `list[RegionalMetricDataInfoResultsItemSeriesItemPointsItem]` | 必返 | 按时间先后排列的数据点，只列出有指标值的时刻。 |
| `result.metric_data.results[].series[].points[].timestamp` | `str` | 必返 | 指标值对应的时间，使用 UTC 整秒时间。 |
| `result.metric_data.results[].series[].points[].value` | `int` 或 `float` | 必返 | 该时刻的指标值，单位见 unit。 |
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

result = client.Metrics.get_info(team_id=team_id, metric_names=["cpuUsedCores"], period=60)
if result.metric_data is not UNSET:
    print(len(result.metric_data.results))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。


**实际输出**

在杭州按一个 Team 查询 `cpuUsedCores`、设置 60 秒周期时，同步和异步调用均返回 HTTP 200，包含 1 个指标结果，请求 ID 有值。
