# 管理 Team API Key

已有 Team API Key 时，可以直接配置它来访问所属团队的实例。要创建、查询、重置或删除 Key，请使用具备相应 RAM 权限的身份。重置后应更新仍在使用原值的应用。[配置 Team API Key](configuration.md#配置-team-api-key)

[初始化客户端](preview-methods.md#如何调用资源方法) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

**查找团队的 Key**　[`list`](#apikeylist)、[`get_info`](#apikeyget_info)

**创建、更新及轮换**　[`create`](#apikeycreate)、[`update`](#apikeyupdate)、[`reset`](#apikeyreset)、[`delete`](#apikeydelete)

## ApiKey

### `ApiKey.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 省略时使用账号默认 Team。填写时，回执须包含匹配的 Team ID。 |
| `name` | `str` | 非必填 | 名称 |
| `expire_time` | `str` | 非必填 | 过期时间，UTC RFC 3339 |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions]` | 非必填 | 与 `ip_blacklist` 最多填写一个非空列表 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions]` | 非必填 | 与 `ip_whitelist` 最多填写一个非空列表 |
| `allowed_vpcs` | `list[str] / None` | 非必填 | 允许使用此 Key 的来源 VPC ID。省略、`None` 或 `[]` 均表示不限来源 VPC |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `ApiKeyIpRuleOptions` | `ip_address: str`、`description: str` |


**出参**　`ApiKeyCreateResult`。

<a id="preview-control-apikey"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 顶层 IP 规则在服务返回时可用 `result.api_metadata.envelope_fields["ipWhitelist"]`、`["ipBlacklist"]` 读取。对应键省略时不会写入映射。内层规则分别读 `result.api_key.ip_whitelist` 和 `result.api_key.ip_blacklist`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 本次签发的完整凭据。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 可缺 | 服务返回的 Key 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `result.api_key.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `result.api_key.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `result.api_key.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.ApiKey.create(team_id=team_id, name=key_name)
key = result.api_key
has_value = isinstance(key.api_key_value, str) and bool(key.api_key_value)
print(result.api_metadata.status_code, result.request_id, key.status, has_value)
```

**实际输出**

```text
200 <请求 ID> active True
```

带 `team_id` 创建 Key 时，服务可能已完成创建，即使 SDK 因回执缺少匹配的 Team ID 而抛出 `CloudResponseContractError`。可凭请求 ID 和此次创建所用的名称核对结果，再决定是否重试。

### `ApiKey.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 省略时查询当前身份有权访问的资源。填写时，本页每条回包记录都须包含匹配的 Team ID。 |
| `name` | `str` | 非必填 | 名称 |
| `status` | `str` | 非必填 | 按 Key 状态筛选，如 `active`、`inactive`。可用值由服务决定 |
| `max_results` | `int` | 非必填 | 请求的每页条数。省略时使用服务默认值，当前为 10 |
| `page_number` | `int` | 非必填 | 页码，从 1 开始。与 `next_token` 选填一项 |
| `next_token` | `str / None` | 非必填 | 续页字符串，如 `"2"`。原样作为 `pageNumber` 发送，由服务判断格式和范围。自动翻页时沿用原筛选条件和每页条数 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `user_id` | `str` | 非必填 | 用户 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[ApiKeyInfo, ApiKeyPage]`，异步返回 `AsyncCloudPaginator[ApiKeyInfo, ApiKeyPage]`。

<a id="preview-control-page-apikey"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `ApiKeyPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `ApiKeyPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[ApiKeyInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.api_keys` | `list[ApiKeyInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 必返 | 服务返回的每页条数。 |
| `page.next_token` | `str` | 可缺 | 有下一页时为下一页的十进制页码，如 `"2"`。末页为 `UNSET` |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `ApiKeyInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.api_key_id` | `str` | 可缺 | Key 资源 ID。 |
| `item.api_key_value` | `str` | 可缺 | 完整凭据。列表通常仅返回掩码。 |
| `item.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `item.name` | `str` | 可缺 | Key 名称。 |
| `item.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `item.user_id` | `str` | 可缺 | 用户 ID。 |
| `item.username` | `str` | 可缺 | 用户名。 |
| `item.created_time` | `str` | 可缺 | 创建时间。 |
| `item.expire_time` | `str` | 可缺 | 到期时间。 |
| `item.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `item.team_id` | `str` | 可缺 | 服务返回的所属 Team ID。 |
| `item.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `item.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `item.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `item.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `item.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `item.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `item.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `item.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `item.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `item.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

**调用**

```python
pages = client.AsyncApiKey.list(team_id=team_id, max_results=10)
items = await pages.next_items()
print([{"name": r.name, "status": r.status} for r in items])
```

**实际输出**

```text
[{'name': 'guide-key', 'status': 'active'}]
```

### `ApiKey.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 非必填 | 指定 Team 时，回包须包含匹配的 Team ID。省略时按 Key ID 查询，返回值可能缺少 Team ID。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`ApiKeyGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 顶层 IP 规则在服务返回时可用 `result.api_metadata.envelope_fields["ipWhitelist"]`、`["ipBlacklist"]` 读取。对应键省略时不会写入映射。内层规则分别读 `result.api_key.ip_whitelist` 和 `result.api_key.ip_blacklist`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 完整凭据，能否读取取决于服务。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 可缺 | 服务返回的 Key 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `result.api_key.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `result.api_key.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `result.api_key.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.ApiKey.get_info(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"name": result.api_key.name, "status": result.api_key.status})
```

**实际输出**

```text
ApiKeyGetResult {'name': 'guide-key', 'status': 'active'}
```

### `ApiKey.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 非必填 | 提供时核对 Team 归属。省略时直接使用 Key ID。 |
| `name` | `str` | 非必填 | 名称 |
| `status` | `str` | 非必填 | `active` 或 `inactive` |
| `expire_time` | `str` | 非必填 | 过期时间，UTC RFC 3339 |
| `ip_whitelist` | `list[ApiKeyIpRuleOptions] / None` | 非必填 | IP 白名单。白名单和黑名单只能有一组非空。传列表时，省略黑名单或传 `None` 会清空黑名单 |
| `ip_blacklist` | `list[ApiKeyIpRuleOptions] / None` | 非必填 | IP 黑名单。传列表时，省略白名单或传 `None` 会清空白名单。两项都未传列表时保留原名单 |
| `allowed_vpcs` | `list[str] / None` | 非必填 | 来源 VPC ID 列表。省略或 `None` 保留原设置，`[]` 移除 VPC 限制 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

省略所有更新字段时不发请求体。要清空全部来源限制，显式传 `ip_whitelist=[]`、`ip_blacklist=[]` 和 `allowed_vpcs=[]`。

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `ApiKeyIpRuleOptions` | `ip_address: str`、`description: str` |

**出参**　`ApiKeyUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 顶层 IP 规则在服务返回时可用 `result.api_metadata.envelope_fields["ipWhitelist"]`、`["ipBlacklist"]` 读取。对应键省略时不会写入映射。内层规则分别读 `result.api_key.ip_whitelist` 和 `result.api_key.ip_blacklist`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 完整凭据，能否读取取决于服务。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 可缺 | 服务返回的 Key 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `result.api_key.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `result.api_key.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `result.api_key.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.ApiKey.update(team_id=team_id, api_key_id=api_key_id, status="inactive")
print(result.api_metadata.status_code, result.request_id, result.api_key.status)
```

**实际输出**

```text
200 <请求 ID> inactive
```

### `ApiKey.reset`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | API Key ID |
| `team_id` | `str` | 非必填 | 提供时核对 Team 归属。省略时直接使用 Key ID。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`ApiKeyResetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key` | `ApiKeyInfo` | 必返 | Team API Key信息。 |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 顶层 IP 规则在服务返回时可用 `result.api_metadata.envelope_fields["ipWhitelist"]`、`["ipBlacklist"]` 读取。对应键省略时不会写入映射。内层规则分别读 `result.api_key.ip_whitelist` 和 `result.api_key.ip_blacklist`。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.api_key.api_key_id` | `str` | 必返 | Key 资源 ID。 |
| `result.api_key.api_key_value` | `str` | 可缺 | 本次签发的完整凭据。 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `result.api_key.name` | `str` | 可缺 | Key 名称。 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 本次服务回包中的最后修改时间。 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID。 |
| `result.api_key.username` | `str` | 可缺 | 用户名。 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间。 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间。 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近使用时间。 |
| `result.api_key.team_id` | `str` | 可缺 | 服务返回的 Key 所属 Team ID。 |
| `result.api_key.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `result.api_key.status` | `str` | 可缺 | `active` 为启用，`inactive` 为停用。 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `result.api_key.source` | `str` | 可缺 | 凭据来源，如 `generated`（生成）或 `custom`（导入）。 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许访问的来源 IP 规则。 |
| `result.api_key.ip_whitelist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_whitelist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止访问的来源 IP 规则。 |
| `result.api_key.ip_blacklist[i].ip_address` | `str` | 可缺 | IPv4 地址或 IPv4 CIDR 网段。 |
| `result.api_key.ip_blacklist[i].description` | `str` | 可缺 | 这条 IP 规则的说明。 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许访问的来源 VPC ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
result = client.ApiKey.reset(team_id=team_id, api_key_id=api_key_id)
key = result.api_key
has_value = isinstance(key.api_key_value, str) and bool(key.api_key_value)
print(result.api_metadata.status_code, result.request_id, key.api_key_id == api_key_id, has_value)
```

**实际输出**

```text
200 <请求 ID> True True
```

### `ApiKey.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `api_key_id` | `str` | 必填 | 待删除的 Key ID，Key 必须已设为 `inactive` |
| `team_id` | `str` | 非必填 | 提供时核对 Team 归属。省略时直接使用 Key ID。 |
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
result = client.ApiKey.delete(team_id=team_id, api_key_id=api_key_id)
print(result.api_metadata.status_code, result.request_id, result.message)
```

**实际输出**

```text
200 <请求 ID> success
```
