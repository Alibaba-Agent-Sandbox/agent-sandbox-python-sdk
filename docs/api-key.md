# ApiKey

[控制方法与请求 ID](control.md) · [配置与权限](configuration.md) · [分页](pagination.md)

使用所选地域的 `2026-12-15` 接口。表中业务取值和范围由服务端判定，嵌套字段的必填条件在填写父对象时生效。示例中的 ID 和资源名称请换成自己的值。未附实际输出的示例仅展示调用和取值方式。

## `ApiKey.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `name` | `str` | 非必填 | 名称 |
| `expire_time` | `str` | 非必填 | 到期时间 |
| `ip_whitelist` | `list[dict]` | 非必填 | 允许访问的 IP 范围 |
| `ip_whitelist[].ip_address` | `str` | 非必填 | IP 地址或网段 |
| `ip_whitelist[].description` | `str` | 非必填 | 资源描述 |
| `ip_blacklist` | `list[dict]` | 非必填 | 拒绝访问的 IP 范围 |
| `ip_blacklist[].ip_address` | `str` | 非必填 | IP 地址或网段 |
| `ip_blacklist[].description` | `str` | 非必填 | 资源描述 |
| `allowed_vpcs` | `list[str] / None` | 非必填 | 省略、传 None 或 [] 均允许从任意 VPC 使用 |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`ApiKeyCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_key` | `ApiKeyInfo` | 必返 | API Key 信息 |
| `result.api_key.api_key_id` | `str` | 必返 | API Key ID |
| `result.api_key.api_key_value` | `str` | 可缺 | 密钥明文 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 脱敏密钥 |
| `result.api_key.name` | `str` | 可缺 | 名称 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_key.username` | `str` | 可缺 | 用户名 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近一次使用时间 |
| `result.api_key.team_id` | `str` | 可缺 | 团队 ID |
| `result.api_key.team_name` | `str` | 可缺 | 团队名称 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.api_key.status` | `str` | 可缺 | 当前状态 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。取值为 `economy`、`default`、`performance` |
| `result.api_key.source` | `str` | 可缺 | 来源 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许使用此密钥的来源 IP 列表 |
| `result.api_key.ip_whitelist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_whitelist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止使用此密钥的来源 IP 列表 |
| `result.api_key.ip_blacklist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_blacklist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许的来源 VPC ID |
| `result.api_key.team_plan` | `str` | 可缺 | 所属 Team 的套餐 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.ApiKey.create(team_id=team_id, name="reports-reader")
print(result.api_key.api_key_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `ApiKey.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `name` | `str` | 非必填 | 名称 |
| `status` | `str` | 非必填 | 当前状态 |
| `max_results` | `int` | 非必填 | 每页最多返回的记录数。服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 上一页返回的游标。服务默认 `None` |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `user_id` | `str` | 非必填 | 用户 ID |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`CloudPaginator[ApiKeyInfo, ApiKeyPage]`，异步返回 `AsyncCloudPaginator[ApiKeyInfo, ApiKeyPage]`。`pages.next_items()` 返回 `list[ApiKeyInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `ApiKeyPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.api_keys` | `list[ApiKeyInfo]` | 成功读页时必返 | 本页 API Key |
| `item.api_key_id` | `str` | 可缺 | API Key ID |
| `item.api_key_value` | `str` | 可缺 | 密钥明文 |
| `item.api_key_mask` | `str` | 可缺 | 脱敏密钥 |
| `item.name` | `str` | 可缺 | 名称 |
| `item.user_id` | `str` | 可缺 | 用户 ID |
| `item.username` | `str` | 可缺 | 用户名 |
| `item.created_time` | `str` | 可缺 | 创建时间 |
| `item.expire_time` | `str` | 可缺 | 到期时间 |
| `item.last_used_time` | `str` | 可缺 | 最近一次使用时间 |
| `item.team_id` | `str` | 可缺 | 团队 ID |
| `item.team_name` | `str` | 可缺 | 团队名称 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `item.status` | `str` | 可缺 | 当前状态 |
| `item.team_qos` | `str` | 可缺 | 所属团队的套餐。取值为 `economy`、`default`、`performance` |
| `item.source` | `str` | 可缺 | 来源 |
| `item.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许使用此密钥的来源 IP 列表 |
| `item.ip_whitelist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `item.ip_whitelist[].description` | `str` | 可缺 | 描述 |
| `item.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止使用此密钥的来源 IP 列表 |
| `item.ip_blacklist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `item.ip_blacklist[].description` | `str` | 可缺 | 描述 |
| `item.allowed_vpcs` | `list[str]` | 可缺 | 允许的来源 VPC ID |
| `item.team_plan` | `str` | 可缺 | 所属 Team 的套餐 |
| `item.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.ApiKey.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.api_key_id for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

## `ApiKey.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `api_key_id` | `str` | 必填 | API Key ID |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`ApiKeyGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_key` | `ApiKeyInfo` | 必返 | API Key 信息 |
| `result.api_key.api_key_id` | `str` | 必返 | API Key ID |
| `result.api_key.api_key_value` | `str` | 可缺 | 密钥明文 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 脱敏密钥 |
| `result.api_key.name` | `str` | 可缺 | 名称 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_key.username` | `str` | 可缺 | 用户名 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近一次使用时间 |
| `result.api_key.team_id` | `str` | 可缺 | 团队 ID |
| `result.api_key.team_name` | `str` | 可缺 | 团队名称 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.api_key.status` | `str` | 可缺 | 当前状态 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。取值为 `economy`、`default`、`performance` |
| `result.api_key.source` | `str` | 可缺 | 来源 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许使用此密钥的来源 IP 列表 |
| `result.api_key.ip_whitelist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_whitelist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止使用此密钥的来源 IP 列表 |
| `result.api_key.ip_blacklist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_blacklist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许的来源 VPC ID |
| `result.api_key.team_plan` | `str` | 可缺 | 所属 Team 的套餐 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.ApiKey.get_info(team_id=team_id, api_key_id=api_key_id)
print(result.api_key.api_key_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `ApiKey.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `api_key_id` | `str` | 必填 | API Key ID |
| `name` | `str` | 非必填 | 名称 |
| `status` | `str` | 非必填 | 当前状态 |
| `expire_time` | `str` | 非必填 | 到期时间 |
| `ip_whitelist` | `list[dict] / None` | 非必填 | 与黑名单不能同时非空。传列表时，未填或为 None 的黑名单会清空 |
| `ip_whitelist[].ip_address` | `str` | 非必填 | IP 地址或网段 |
| `ip_whitelist[].description` | `str` | 非必填 | 资源描述 |
| `ip_blacklist` | `list[dict] / None` | 非必填 | 传列表时，未填或为 None 的白名单会清空。两份名单都未传列表时保留原值 |
| `ip_blacklist[].ip_address` | `str` | 非必填 | IP 地址或网段 |
| `ip_blacklist[].description` | `str` | 非必填 | 资源描述 |
| `allowed_vpcs` | `list[str] / None` | 非必填 | 省略或传 None 保留，[] 清空 |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

省略所有更新字段时不发请求体。要清空全部来源限制，显式传 `ip_whitelist=[]`、`ip_blacklist=[]` 和 `allowed_vpcs=[]`。

**出参**　`ApiKeyUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_key` | `ApiKeyInfo` | 必返 | API Key 信息 |
| `result.api_key.api_key_id` | `str` | 必返 | API Key ID |
| `result.api_key.api_key_value` | `str` | 可缺 | 密钥明文 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 脱敏密钥 |
| `result.api_key.name` | `str` | 可缺 | 名称 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_key.username` | `str` | 可缺 | 用户名 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近一次使用时间 |
| `result.api_key.team_id` | `str` | 可缺 | 团队 ID |
| `result.api_key.team_name` | `str` | 可缺 | 团队名称 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.api_key.status` | `str` | 可缺 | 当前状态 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。取值为 `economy`、`default`、`performance` |
| `result.api_key.source` | `str` | 可缺 | 来源 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许使用此密钥的来源 IP 列表 |
| `result.api_key.ip_whitelist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_whitelist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止使用此密钥的来源 IP 列表 |
| `result.api_key.ip_blacklist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_blacklist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许的来源 VPC ID |
| `result.api_key.team_plan` | `str` | 可缺 | 所属 Team 的套餐 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.ApiKey.update(team_id=team_id, api_key_id=api_key_id, status="inactive")
print(result.api_key.api_key_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `ApiKey.reset`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `api_key_id` | `str` | 必填 | API Key ID |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`ApiKeyResetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_key` | `ApiKeyInfo` | 必返 | API Key 信息 |
| `result.api_key.api_key_id` | `str` | 必返 | API Key ID |
| `result.api_key.api_key_value` | `str` | 可缺 | 密钥明文 |
| `result.api_key.api_key_mask` | `str` | 可缺 | 脱敏密钥 |
| `result.api_key.name` | `str` | 可缺 | 名称 |
| `result.api_key.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_key.username` | `str` | 可缺 | 用户名 |
| `result.api_key.created_time` | `str` | 可缺 | 创建时间 |
| `result.api_key.expire_time` | `str` | 可缺 | 到期时间 |
| `result.api_key.last_used_time` | `str` | 可缺 | 最近一次使用时间 |
| `result.api_key.team_id` | `str` | 可缺 | 团队 ID |
| `result.api_key.team_name` | `str` | 可缺 | 团队名称 |
| `result.api_key.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.api_key.status` | `str` | 可缺 | 当前状态 |
| `result.api_key.team_qos` | `str` | 可缺 | 所属团队的套餐。取值为 `economy`、`default`、`performance` |
| `result.api_key.source` | `str` | 可缺 | 来源 |
| `result.api_key.ip_whitelist` | `list[IPConfigInfo]` | 可缺 | 允许使用此密钥的来源 IP 列表 |
| `result.api_key.ip_whitelist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_whitelist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.ip_blacklist` | `list[IPConfigInfo]` | 可缺 | 禁止使用此密钥的来源 IP 列表 |
| `result.api_key.ip_blacklist[].ip_address` | `str` | 可缺 | IP 地址或 CIDR 网段 |
| `result.api_key.ip_blacklist[].description` | `str` | 可缺 | 描述 |
| `result.api_key.allowed_vpcs` | `list[str]` | 可缺 | 允许的来源 VPC ID |
| `result.api_key.team_plan` | `str` | 可缺 | 所属 Team 的套餐 |
| `result.api_key.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.ApiKey.reset(team_id=team_id, api_key_id=api_key_id)
print(result.api_key.api_key_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `ApiKey.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `api_key_id` | `str` | 必填 | API Key ID |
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
result = client.ApiKey.delete(team_id=team_id, api_key_id=api_key_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```
