# 变更团队所属的资源组

需要调整团队的资源组时，准备 Team ID、目标资源组 ID 和对应的 RAM 权限。完成迁移后可以查询团队详情核对新的资源组。[查询团队详情](team.md) · [凭据与权限](configuration.md)

[初始化客户端](preview-methods.md#如何调用资源方法) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

## ResourceGroup

### `ResourceGroup.change`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `resource_type` | `str` | 必填 | 迁移 Team 时传 `"Team"` |
| `resource_id` | `str` | 必填 | 要迁移的 Team ID |
| `new_resource_group_id` | `str` | 必填 | 目标资源组 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数。省略时沿用客户端设置。 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次调用要附加的 HTTP 请求头。 |

**出参**　`ResourceGroupChangeResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.request_id` | `str` | 可缺 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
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

**实际输出**

在杭州将独立测试 Team 移入新资源组后，服务返回 HTTP 200，请求 ID 有值。随后通过 `Team.get_info` 查得 Team 的资源组 ID 已更新为请求的目标 ID。
