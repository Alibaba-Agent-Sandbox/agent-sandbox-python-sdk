# ResourceGroup

[控制方法与请求 ID](control.md) · [配置与权限](configuration.md) · [分页](pagination.md)

使用所选地域的 `2026-08-20` 接口。表中业务取值和范围由服务端判定，嵌套字段的必填条件在填写父对象时生效。示例中的 ID 和资源名称请换成自己的值。未附实际输出的示例仅展示调用和取值方式。

## `ResourceGroup.change`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `resource_type` | `str` | 必填 | 资源类型 |
| `resource_id` | `str` | 必填 | 资源 ID |
| `new_resource_group_id` | `str` | 必填 | 新资源组Id |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`ResourceGroupChangeResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.request_id` | `str` | 可缺 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.ResourceGroup.change(resource_type="Team", resource_id=team_id, new_resource_group_id=group_id)
print(result.request_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```
