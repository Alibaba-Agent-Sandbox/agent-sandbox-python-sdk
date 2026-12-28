# 查询和管理团队

查询团队可取得 Team ID。创建实例和按团队查询模板时可使用该 ID。管理 API Key 时可用它明确限定所属团队。管理团队需要所选地域的 RAM 权限。[凭据与权限](configuration.md) · [管理 Team API Key](api-key.md)

[初始化客户端](preview-methods.md#如何调用资源方法) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

**查找和管理团队**　[`list`](#teamlist)、[`get_info`](#teamget_info)、[`create`](#teamcreate)、[`update`](#teamupdate)、[`delete`](#teamdelete)

## 查询云资源

查询团队列表需要目标地域的 `sandbox:ListTeams` 权限。SDK 会读取已配置的角色、STS 临时凭据或访问密钥。也可以通过 `credential=` 传入 `alibabacloud_credentials.client.Client`。下面以杭州为例。[阿里云凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", request_timeout=10)
pages = client.Team.list(max_results=10)
while pages.has_next:
    for team in pages.next_items():
        print(team.team_id, team.name)
```

每行输出一个可见 Team 的 ID 和名称。当前页为空时没有记录输出。异步列表也立即返回分页器，在协程里调用 `await client.AsyncTeam.list(max_results=10).next_items()` 可读取第一页。

Team 和 API Key 的分页器根据服务返回的页码、每页条数和总数计算下一页。可查询的页码和页长由服务决定。服务调整页码时，以回包页码为准。到达末页后不再生成续页标记。

## Team

### `Team.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | 名称 |
| `description` | `str` | 非必填 | 说明 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `qos` | `str` | 非必填 | 团队订阅计划，如 `eco`、`std`、`pro`、`ent`。可用值由服务决定。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |


**出参**　`TeamCreateResult`。

<a id="preview-control-team"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team` | `TeamInfo` | 必返 | 团队信息。 |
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
| `result.team.team_id` | `str` | 必返 | 团队 ID。 |
| `result.team.name` | `str` | 可缺 | 团队名称。 |
| `result.team.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.team.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `result.team.description` | `str` | 可缺 | 团队说明。 |
| `result.team.created_time` | `str` | 可缺 | 团队创建时间。 |
| `result.team.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `result.team.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `result.team.qos` | `str` | 可缺 | 团队套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `result.team.read_only` | `bool` | 可缺 | 团队是否只读。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Team.create(name=team_name, description="每日报表")
print({"team_id": result.team.team_id, "name": result.team.name, "status": result.team.status})
```

**实际输出**

```text
{'team_id': '<team-id>', 'name': '<team-name>', 'status': 'active'}
```

### `Team.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | 名称 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `max_results` | `int` | 非必填 | 请求的每页条数。省略时使用服务默认值，当前为 10 |
| `page_number` | `int` | 非必填 | 页码，从 1 开始。与 `next_token` 选填一项 |
| `next_token` | `str / None` | 非必填 | 续页字符串，如 `"2"`。原样作为 `pageNumber` 发送，由服务判断格式和范围。自动翻页时沿用原筛选条件和每页条数 |
| `qos` | `str` | 非必填 | 团队订阅计划，如 `eco`、`std`、`pro`、`ent`。可用值由服务决定。连续翻页沿用相同值。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |


**出参**　同步返回 `CloudPaginator[TeamInfo, TeamPage]`，异步返回 `AsyncCloudPaginator[TeamInfo, TeamPage]`。

<a id="preview-control-page-team"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `TeamPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `TeamPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[TeamInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.teams` | `list[TeamInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 必返 | 服务返回的每页条数。 |
| `page.next_token` | `str` | 可缺 | 有下一页时为下一页的十进制页码，如 `"2"`。末页为 `UNSET` |
| `page.total` | `int` | 必返 | 匹配查询的团队总数。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `TeamInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.team_id` | `str` | 可缺 | 团队 ID。 |
| `item.name` | `str` | 可缺 | 团队名称。 |
| `item.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `item.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `item.description` | `str` | 可缺 | 团队说明。 |
| `item.created_time` | `str` | 可缺 | 团队创建时间。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `item.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `item.qos` | `str` | 可缺 | 团队套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `item.read_only` | `bool` | 可缺 | 团队是否只读。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

**调用**

```python
pages = client.Team.list(name=team_name, max_results=10)
items = pages.next_items()
print([{"name": item.name, "status": item.status} for item in items])
```

**实际输出**

```text
[{'name': '<team-name>', 'status': 'active'}]
```

用已查到的 Team 套餐筛选，下面打印 HTTP 状态码、本页条数、返回的套餐是否匹配、服务是否给出请求 ID。

```python
from agent_sandbox_sdk import UNSET

qos = client.Team.get_info(team_id=team_id).team.qos
if qos is UNSET:
    raise ValueError("Team 未返回套餐")
pages = client.Team.list(qos=qos, max_results=1)
items = pages.next_items()
match = len(items) == 1 and items[0].qos == qos
print(pages.last_metadata.status_code, len(items), match,
      isinstance(pages.last_metadata.request_id, str))
```

```text
200 1 True True
```

### `Team.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`TeamGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team` | `TeamInfo` | 必返 | 团队信息。 |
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
| `result.team.team_id` | `str` | 必返 | 团队 ID。 |
| `result.team.name` | `str` | 可缺 | 团队名称。 |
| `result.team.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.team.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `result.team.description` | `str` | 可缺 | 团队说明。 |
| `result.team.created_time` | `str` | 可缺 | 团队创建时间。 |
| `result.team.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `result.team.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `result.team.qos` | `str` | 可缺 | 团队套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `result.team.read_only` | `bool` | 可缺 | 团队是否只读。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Team.get_info(team_id=team_id)
print({"name": result.team.name, "description": result.team.description})
```

**实际输出**

```text
{'name': '<team-name>', 'description': '每日报表'}
```

### `Team.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `description` | `str` | 非必填 | 说明 |
| `name` | `str` | 非必填 | 新的团队名称，仅允许改名的团队可修改 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `qos` | `str` | 非必填 | 团队订阅计划，如 `eco`、`std`、`pro`、`ent`。可用值由服务决定。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |


**出参**　`TeamUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.team` | `TeamInfo` | 必返 | 团队信息。 |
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
| `result.team.team_id` | `str` | 必返 | 团队 ID。 |
| `result.team.name` | `str` | 可缺 | 团队名称。 |
| `result.team.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.team.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `result.team.description` | `str` | 可缺 | 团队说明。 |
| `result.team.created_time` | `str` | 可缺 | 团队创建时间。 |
| `result.team.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `result.team.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `result.team.qos` | `str` | 可缺 | 团队套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `result.team.read_only` | `bool` | 可缺 | 团队是否只读。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.Team.update(team_id=team_id, description="每周报表")
print({"name": result.team.name, "description": result.team.description})
```

**实际输出**

```text
{'name': '<team-name>', 'description': '每周报表'}
```

### `Team.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 要删除的 Team ID，请先清理 Team 下的资源 |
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
result = client.Team.delete(team_id=team_id)
print(type(result).__name__, {"code": result.code})
```

**实际输出**

```text
OperationSuccessResult {'code': '200'}
```
