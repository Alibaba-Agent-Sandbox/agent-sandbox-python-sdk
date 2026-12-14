# Volume

[控制方法与请求 ID](control.md) · [配置与权限](configuration.md) · [分页](pagination.md)

使用所选地域的 `2026-12-15` 接口。表中业务取值和范围由服务端判定，嵌套字段的必填条件在填写父对象时生效。示例中的 ID 和资源名称请换成自己的值。未附实际输出的示例仅展示调用和取值方式。

## `Volume.create`

**入参**　四种存储配置任选一项。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `name` | `str` | 必填 | 名称。最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `oss_volume_config` | `dict` | 非必填 | OSS 卷配置 |
| `oss_volume_config.bucket_name` | `str` | 必填 | 存放数据的 OSS Bucket 名称 |
| `oss_volume_config.bucket_path` | `str` | 非必填 | Bucket 内路径 |
| `oss_volume_config.endpoint` | `str` | 必填 | Bucket 访问端点 |
| `oss_volume_config.read_only` | `bool` | 非必填 | 是否只读 |
| `role` | `str` | 非必填 | OSS、Agentic Bucket 或 AgenticFS 使用的角色 ARN |
| `vpc_config` | `dict` | 非必填 | AgenticFS 或 JuiceFS 使用的 VPC 配置 |
| `vpc_config.vpc_id` | `str` | 必填 | VPC ID |
| `vpc_config.security_group_id` | `str` | 必填 | 安全组 ID |
| `vpc_config.v_switch_ids` | `list[str]` | 必填 | 交换机 ID 列表。最少项 `1` |
| `agentic_bucket_volume_config` | `dict` | 非必填 | Agentic Bucket 卷配置 |
| `agentic_bucket_volume_config.agentic_bucket` | `str` | 必填 | Agentic Bucket 名称 |
| `agentic_bucket_volume_config.bucket_name` | `str` | 必填 | 存放数据的 OSS Bucket 名称 |
| `agentic_bucket_volume_config.bucket_path` | `str` | 非必填 | Bucket 内路径 |
| `agentic_bucket_volume_config.endpoint` | `str` | 必填 | Bucket 访问端点 |
| `agentic_bucket_volume_config.read_only` | `bool` | 非必填 | 是否只读 |
| `juice_fs_volume_config` | `dict` | 非必填 | JuiceFS 卷配置 |
| `juice_fs_volume_config.name` | `str` | 必填 | 名称 |
| `juice_fs_volume_config.base_url` | `str` | 必填 | 挂载服务地址 |
| `juice_fs_volume_config.remote_dir` | `str` | 非必填 | 远端目录 |
| `juice_fs_volume_config.token` | `str` | 必填 | 访问 JuiceFS 卷的令牌 |
| `juice_fs_volume_config.args` | `list[str]` | 非必填 | 参数列表 |
| `agentic_fs_volume_config` | `dict` | 非必填 | AgenticFS 卷配置 |
| `agentic_fs_volume_config.server_addr` | `str` | 必填 | 文件服务地址 |
| `agentic_fs_volume_config.user_id` | `int` | 非必填 | 用户 ID。格式 `int32` |
| `agentic_fs_volume_config.group_id` | `int` | 非必填 | 用户组 ID。格式 `int32` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`VolumeCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷 |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID |
| `result.volume.name` | `str` | 可缺 | 名称 |
| `result.volume.team_id` | `str` | 可缺 | 团队 ID |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型 |
| `result.volume.status` | `str` | 可缺 | 当前状态 |
| `result.volume.status_reason` | `str` | 可缺 | 状态原因 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间 |
| `result.volume.updated_at` | `str` | 可缺 | 更新时间 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 卷配置 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.oss_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 卷配置 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件服务地址 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 用户 ID |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 用户组 ID |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 存储空间 ID |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID |
| `result.volume.role` | `str` | 可缺 | 访问角色 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | VPC 网络配置 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 卷配置 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 必返 | Agentic Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 卷配置 |
| `result.volume.juice_fs_volume_config.name` | `str` | 必返 | 名称 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 必返 | 服务基础地址 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 远端目录 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | 步骤参数 |
| `result.volume.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Volume.create(team_id=team_id, name="reports", oss_volume_config=oss_volume_config, role=role_arn)
print(result.volume.volume_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Volume.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `name` | `str` | 非必填 | 名称 |
| `status` | `str` | 非必填 | 当前状态。服务列出的值 `CREATING`、`AVAILABLE`、`ERROR`、`DELETING` |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `user_id` | `str` | 非必填 | 用户 ID |
| `max_results` | `int` | 非必填 | 每页最多返回的记录数。服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 上一页返回的游标。服务默认 `None` |
| `storage_class` | `str` | 非必填 | 存储类型。服务列出的值 `OSS`、`AGENTIC_BUCKET`、`AGENTIC_FS`、`JUICE_FS` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`CloudPaginator[VolumeInfo, VolumePage]`，异步返回 `AsyncCloudPaginator[VolumeInfo, VolumePage]`。`pages.next_items()` 返回 `list[VolumeInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `VolumePage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.volumes` | `list[VolumeInfo]` | 成功读页时必返 | 本页存储卷 |
| `item.volume_id` | `str` | 可缺 | 存储卷 ID |
| `item.name` | `str` | 可缺 | 名称 |
| `item.team_id` | `str` | 可缺 | 团队 ID |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `item.storage_class` | `str` | 可缺 | 存储类型 |
| `item.status` | `str` | 可缺 | 当前状态 |
| `item.status_reason` | `str` | 可缺 | 状态原因 |
| `item.created_at` | `str` | 可缺 | 创建时间 |
| `item.updated_at` | `str` | 可缺 | 更新时间 |
| `item.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 卷配置 |
| `item.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `item.oss_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `item.oss_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `item.oss_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `item.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 卷配置 |
| `item.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件服务地址 |
| `item.agentic_fs_volume_config.user_id` | `int` | 可缺 | 用户 ID |
| `item.agentic_fs_volume_config.group_id` | `int` | 可缺 | 用户组 ID |
| `item.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 存储空间 ID |
| `item.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID |
| `item.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID |
| `item.role` | `str` | 可缺 | 访问角色 |
| `item.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | VPC 网络配置 |
| `item.vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `item.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `item.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `item.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 卷配置 |
| `item.agentic_bucket_volume_config.agentic_bucket` | `str` | 必返 | Agentic Bucket 名称 |
| `item.agentic_bucket_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `item.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `item.agentic_bucket_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `item.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `item.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 卷配置 |
| `item.juice_fs_volume_config.name` | `str` | 必返 | 名称 |
| `item.juice_fs_volume_config.base_url` | `str` | 必返 | 服务基础地址 |
| `item.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 远端目录 |
| `item.juice_fs_volume_config.args` | `list[str]` | 可缺 | 步骤参数 |
| `item.user_id` | `str` | 可缺 | 用户 ID |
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
pages = client.Volume.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.volume_id for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

## `Volume.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `volume_id` | `str` | 必填 | 卷 ID |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`VolumeGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷 |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID |
| `result.volume.name` | `str` | 可缺 | 名称 |
| `result.volume.team_id` | `str` | 可缺 | 团队 ID |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型 |
| `result.volume.status` | `str` | 可缺 | 当前状态 |
| `result.volume.status_reason` | `str` | 可缺 | 状态原因 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间 |
| `result.volume.updated_at` | `str` | 可缺 | 更新时间 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 卷配置 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.oss_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 卷配置 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件服务地址 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 用户 ID |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 用户组 ID |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 存储空间 ID |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID |
| `result.volume.role` | `str` | 可缺 | 访问角色 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | VPC 网络配置 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 卷配置 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 必返 | Agentic Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 卷配置 |
| `result.volume.juice_fs_volume_config.name` | `str` | 必返 | 名称 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 必返 | 服务基础地址 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 远端目录 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | 步骤参数 |
| `result.volume.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Volume.get_info(team_id=team_id, volume_id=volume_id)
print(result.volume.volume_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Volume.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `volume_id` | `str` | 必填 | 状态为 AVAILABLE 或 ERROR 的卷 ID |
| `oss_volume_config` | `dict` | 非必填 | OSS 卷配置 |
| `oss_volume_config.bucket_name` | `str` | 必填 | 存放数据的 OSS Bucket 名称 |
| `oss_volume_config.bucket_path` | `str` | 非必填 | Bucket 内路径 |
| `oss_volume_config.endpoint` | `str` | 必填 | Bucket 访问端点 |
| `oss_volume_config.read_only` | `bool` | 非必填 | 是否只读 |
| `role` | `str / None` | 非必填 | 省略保留，None 清除 |
| `vpc_config` | `dict / None` | 非必填 | 省略保留，None 清除。传字典时填写完整配置 |
| `vpc_config.vpc_id` | `str` | 必填 | VPC ID |
| `vpc_config.security_group_id` | `str` | 必填 | 安全组 ID |
| `vpc_config.v_switch_ids` | `list[str]` | 必填 | 交换机 ID 列表。最少项 `1` |
| `agentic_bucket_volume_config` | `dict` | 非必填 | Agentic Bucket 卷配置 |
| `agentic_bucket_volume_config.agentic_bucket` | `str` | 必填 | Agentic Bucket 名称 |
| `agentic_bucket_volume_config.bucket_name` | `str` | 必填 | 存放数据的 OSS Bucket 名称 |
| `agentic_bucket_volume_config.bucket_path` | `str` | 非必填 | Bucket 内路径 |
| `agentic_bucket_volume_config.endpoint` | `str` | 必填 | Bucket 访问端点 |
| `agentic_bucket_volume_config.read_only` | `bool` | 非必填 | 是否只读 |
| `juice_fs_volume_config` | `dict` | 非必填 | JuiceFS 卷配置 |
| `juice_fs_volume_config.name` | `str` | 必填 | 名称 |
| `juice_fs_volume_config.base_url` | `str` | 必填 | 挂载服务地址 |
| `juice_fs_volume_config.remote_dir` | `str` | 非必填 | 远端目录 |
| `juice_fs_volume_config.token` | `str` | 必填 | 访问 JuiceFS 卷的令牌 |
| `juice_fs_volume_config.args` | `list[str]` | 非必填 | 参数列表 |
| `agentic_fs_volume_config` | `dict` | 非必填 | AgenticFS 卷配置 |
| `agentic_fs_volume_config.server_addr` | `str` | 必填 | 文件服务地址 |
| `agentic_fs_volume_config.user_id` | `int` | 非必填 | 用户 ID。格式 `int32` |
| `agentic_fs_volume_config.group_id` | `int` | 非必填 | 用户组 ID。格式 `int32` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`VolumeUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷 |
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID |
| `result.volume.name` | `str` | 可缺 | 名称 |
| `result.volume.team_id` | `str` | 可缺 | 团队 ID |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型 |
| `result.volume.status` | `str` | 可缺 | 当前状态 |
| `result.volume.status_reason` | `str` | 可缺 | 状态原因 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间 |
| `result.volume.updated_at` | `str` | 可缺 | 更新时间 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 卷配置 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.oss_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 卷配置 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件服务地址 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 用户 ID |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 用户组 ID |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 存储空间 ID |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID |
| `result.volume.role` | `str` | 可缺 | 访问角色 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | VPC 网络配置 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 卷配置 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 必返 | Agentic Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 必返 | 存放数据的 OSS Bucket 名称 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | Bucket 内路径 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 必返 | Bucket 访问端点 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否只读 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 卷配置 |
| `result.volume.juice_fs_volume_config.name` | `str` | 必返 | 名称 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 必返 | 服务基础地址 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 远端目录 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | 步骤参数 |
| `result.volume.user_id` | `str` | 可缺 | 用户 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Volume.update(team_id=team_id, volume_id=volume_id, role=role_arn)
print(result.volume.volume_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Volume.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `volume_id` | `str` | 必填 | 卷 ID |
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
result = client.Volume.delete(team_id=team_id, volume_id=volume_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```
