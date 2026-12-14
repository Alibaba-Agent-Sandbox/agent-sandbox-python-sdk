# 创建和管理存储卷

先在所属团队创建卷配置，再将卷名和实例内目录交给实例。读取卷内文件时，在已挂载的沙箱中按实际路径读写。[创建或追加挂载](sandbox.md) · [读写文件](files.md)

挂载 OSS 卷时，使用与存储桶地域匹配的完整 endpoint，例如杭州的 `https://oss-cn-hangzhou.aliyuncs.com`。卷配置创建成功后，还需确认模板已安装存储客户端，实例执行角色有权读取目标对象。

[初始化客户端](preview-methods.md#如何调用资源方法) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

**管理团队的卷配置**　[`list`](#volumelist)、[`get_info`](#volumeget_info)、[`create`](#volumecreate)、[`update`](#volumeupdate)、[`delete`](#volumedelete)

**用 Team Key 查看清单**　[`list_available`](#volumelist_available)

## Volume

在杭州按真实卷 ID 查询，Team 网关返回卷名和 ID，没有返回 E2B 独立文件服务所需的卷令牌。需要读写卷内文件时，可把命名卷挂到实例，再通过实例的文件方法访问挂载目录。

### `Volume.list_available`

读取当前 Team 在该地域的卷清单。卷类型、挂载配置和资源标签可用 RAM 卷列表查询。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 当前 Key 绑定的 Team ID。使用 RAM 查找已有 Key 时用于限定 Team |
| `request_timeout` | `float / None` | 非必填 | 本次请求超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加业务请求头 |

**出参**　`AvailableResourcePage`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.items` | `list[dict[str, Any]]` | 必返 | 可为空列表。每项都包含非空的 `volumeID` 字符串，其他字段按服务返回读取 |
| `page.next_token` | `str / None` | 可缺 | 取自响应头 `X-Next-Token`。缺省为 `None`。此方法没有续页入参 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次 HTTP 状态和公共响应头。服务提供请求 ID 时可从这里读取 |

从 `page.api_metadata.request_id` 取得本次请求 ID。卷名称 `name` 可能缺省。

**调用及输出**

```python
page = client.Volume.list_available(team_id=team_id)
print(len(page.items), page.api_metadata.status_code)
```

在杭州运行该示例得到以下输出。

```text
0 200
```

下面的 OSS 卷示例中，`bucket_name` 是杭州已有的 OSS Bucket 名称，`volume_name` 是卷名。

### `Volume.create`

**入参**

创建卷时按所需存储类型填写后端配置。可选字段为 `oss_volume_config`、`agentic_bucket_volume_config`、`juice_fs_volume_config`、`agentic_fs_volume_config`。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `team_id` | `str` | 必填 | Team ID |
| `oss_volume_config` | `OSSVolumeConfig` | 非必填 | OSS 卷配置。网关检查存储配置 |
| `role` | `str` | 非必填 | 挂载卷使用的角色 |
| `vpc_config` | `CreateVolumeVpcConfig` | 非必填 | 挂载卷使用的网络 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 非必填 | Agentic Bucket 卷配置 |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 非必填 | JuiceFS 卷配置。可以只填本次要提交的字段；服务按配置决定能否建立挂载。 |
| `agentic_fs_volume_config` | `CreateVolumeAgenticFsVolumeConfig` | 非必填 | Agentic FS 卷配置 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `OSSVolumeConfig` | `bucket_name: str`、`bucket_path: str`、`endpoint: str`、`read_only: bool` |
| `CreateVolumeVpcConfig` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]` |
| `AgenticBucketVolumeConfig` | `agentic_bucket: str`、`bucket_name: str`、`bucket_path: str`、`endpoint: str`、`read_only: bool` |
| `JuiceFSVolumeConfig` | `name: str`、`base_url: str`、`remote_dir: str`、`token: str`、`args: list[str]` |
| `CreateVolumeAgenticFsVolumeConfig` | `server_addr: str`、`user_id: int`、`group_id: int` |

**出参**　`VolumeCreateResult`。

<a id="preview-control-volume"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷信息。 |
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
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID。 |
| `result.volume.user_id` | `str` | 可缺 | 卷所属用户的 ID。 |
| `result.volume.name` | `str` | 可缺 | 卷名称。 |
| `result.volume.token` | `str / None` | 可缺 | 本次卷回包的顶层内容服务令牌。 |
| `result.volume.domain` | `str / None` | 可缺 | 本次卷回包的内容服务域名。 |
| `result.volume.team_id` | `str` | 可缺 | 卷所属的 Team ID。 |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型。 |
| `result.volume.status` | `str` | 可缺 | 卷状态。 |
| `result.volume.status_reason` | `str` | 可缺 | 卷处于当前状态的原因。 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间。 |
| `result.volume.updated_at` | `str` | 可缺 | 最近一次更新时间。 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 存储配置。 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 文件系统配置。 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 配置。 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 存储配置。 |
| `result.volume.role` | `str` | 可缺 | 挂载使用的 RAM 角色 ARN。 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | 挂载卷时连接存储服务的 VPC 配置。 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.oss_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件系统挂载地址。 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 文件访问使用的 POSIX 用户 ID。 |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 文件访问使用的 POSIX 组 ID。 |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 关联的 Agentic Space ID。 |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID。 |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID。 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 可缺 | 关联的 Agentic Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.juice_fs_volume_config.name` | `str` | 可缺 | JuiceFS 中的卷名。 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 可缺 | JuiceFS 服务地址。 |
| `result.volume.juice_fs_volume_config.token` | `str` | 可缺 | 仅在服务回包提供时可读。 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 卷对应的远端目录。 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | JuiceFS 挂载程序的附加参数。 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID。 |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
from agent_sandbox_sdk import UNSET

oss_config = {"bucket_name": bucket_name, "bucket_path": "/input/",
              "read_only": True, "endpoint": "oss-cn-hangzhou.aliyuncs.com"}
result = await client.AsyncVolume.create(name=volume_name, team_id=team_id, oss_volume_config=oss_config)
oss = result.volume.oss_volume_config
if oss is not UNSET:
    print({'type': type(result).__name__, 'bucket_path': oss.bucket_path, 'read_only': oss.read_only})
```

**实际输出**

```text
{'type': 'VolumeCreateResult', 'bucket_path': '/input/', 'read_only': True}
```

### `Volume.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 省略时查询当前身份有权访问的资源。 |
| `name` | `str` | 非必填 | 名称 |
| `status` | `str` | 非必填 | 按卷状态筛选，如 `CREATING`、`AVAILABLE`、`ERROR`、`DELETING`。可用值由服务决定 |
| `resource_group_id` | `str` | 非必填 | 资源组 ID |
| `user_id` | `str` | 非必填 | 用户 ID |
| `max_results` | `int` | 非必填 | 请求的每页条数，省略时使用服务默认页长 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记，查第一页时省略 |
| `storage_class` | `str` | 非必填 | 按存储类型筛选，如 `OSS`、`AGENTIC_BUCKET`、`AGENTIC_FS`、`JUICE_FS`。可用值由服务决定 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　同步返回 `CloudPaginator[VolumeInfo, VolumePage]`，异步返回 `AsyncCloudPaginator[VolumeInfo, VolumePage]`。

<a id="preview-control-page-volume"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `VolumePage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `VolumePage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[VolumeInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `page.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `page.volumes` | `list[VolumeInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 可缺 | 每页条数。 |
| `page.next_token` | `str` | 可缺 | 下一页的游标。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `VolumeInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.volume_id` | `str` | 可缺 | 存储卷 ID。 |
| `item.user_id` | `str` | 可缺 | 卷所属用户的 ID。 |
| `item.name` | `str` | 可缺 | 卷名称。 |
| `item.token` | `str / None` | 可缺 | 本次卷回包的顶层内容服务令牌。 |
| `item.domain` | `str / None` | 可缺 | 本次卷回包的内容服务域名。 |
| `item.team_id` | `str` | 可缺 | 服务返回的卷所属 Team ID。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.storage_class` | `str` | 可缺 | 存储类型。 |
| `item.status` | `str` | 可缺 | 卷状态。 |
| `item.status_reason` | `str` | 可缺 | 卷处于当前状态的原因。 |
| `item.created_at` | `str` | 可缺 | 创建时间。 |
| `item.updated_at` | `str` | 可缺 | 最近一次更新时间。 |
| `item.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 存储配置。 |
| `item.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 文件系统配置。 |
| `item.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 配置。 |
| `item.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 存储配置。 |
| `item.role` | `str` | 可缺 | 挂载使用的 RAM 角色 ARN。 |
| `item.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | 挂载卷时连接存储服务的 VPC 配置。 |
| `item.oss_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `item.oss_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `item.oss_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `item.oss_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `item.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件系统挂载地址。 |
| `item.agentic_fs_volume_config.user_id` | `int` | 可缺 | 文件访问使用的 POSIX 用户 ID。 |
| `item.agentic_fs_volume_config.group_id` | `int` | 可缺 | 文件访问使用的 POSIX 组 ID。 |
| `item.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 关联的 Agentic Space ID。 |
| `item.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID。 |
| `item.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID。 |
| `item.agentic_bucket_volume_config.agentic_bucket` | `str` | 可缺 | 关联的 Agentic Bucket 名称。 |
| `item.agentic_bucket_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `item.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `item.agentic_bucket_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `item.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `item.juice_fs_volume_config.name` | `str` | 可缺 | JuiceFS 中的卷名。 |
| `item.juice_fs_volume_config.base_url` | `str` | 可缺 | JuiceFS 服务地址。 |
| `item.juice_fs_volume_config.token` | `str` | 可缺 | 仅在服务回包提供时可读。 |
| `item.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 卷对应的远端目录。 |
| `item.juice_fs_volume_config.args` | `list[str]` | 可缺 | JuiceFS 挂载程序的附加参数。 |
| `item.vpc_config.vpc_id` | `str` | 可缺 | VPC ID。 |
| `item.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

**调用**

```python
items = client.Volume.list(team_id=team_id, name=volume_name, max_results=10).next_items()
print([{"name": item.name, "storage_class": item.storage_class} for item in items])
```

**实际输出**

```text
[{'name': '<volume-name>', 'storage_class': 'OSS'}]
```

### `Volume.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`VolumeGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷信息。 |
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
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID。 |
| `result.volume.user_id` | `str` | 可缺 | 卷所属用户的 ID。 |
| `result.volume.name` | `str` | 可缺 | 卷名称。 |
| `result.volume.token` | `str / None` | 可缺 | 本次卷回包的顶层内容服务令牌。 |
| `result.volume.domain` | `str / None` | 可缺 | 本次卷回包的内容服务域名。 |
| `result.volume.team_id` | `str` | 可缺 | 卷所属的 Team ID。 |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型。 |
| `result.volume.status` | `str` | 可缺 | 卷状态。 |
| `result.volume.status_reason` | `str` | 可缺 | 卷处于当前状态的原因。 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间。 |
| `result.volume.updated_at` | `str` | 可缺 | 最近一次更新时间。 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 存储配置。 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 文件系统配置。 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 配置。 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 存储配置。 |
| `result.volume.role` | `str` | 可缺 | 挂载使用的 RAM 角色 ARN。 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | 挂载卷时连接存储服务的 VPC 配置。 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.oss_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件系统挂载地址。 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 文件访问使用的 POSIX 用户 ID。 |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 文件访问使用的 POSIX 组 ID。 |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 关联的 Agentic Space ID。 |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID。 |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID。 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 可缺 | 关联的 Agentic Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.juice_fs_volume_config.name` | `str` | 可缺 | JuiceFS 中的卷名。 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 可缺 | JuiceFS 服务地址。 |
| `result.volume.juice_fs_volume_config.token` | `str` | 可缺 | 仅在服务回包提供时可读。 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 卷对应的远端目录。 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | JuiceFS 挂载程序的附加参数。 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID。 |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
from agent_sandbox_sdk import UNSET

result = await client.AsyncVolume.get_info(team_id=team_id, volume_id=volume_id)
oss = result.volume.oss_volume_config
if oss is not UNSET:
    print({'type': type(result).__name__, 'bucket_path': oss.bucket_path, 'read_only': oss.read_only})
```

**实际输出**

```text
{'type': 'VolumeGetResult', 'bucket_path': '/input/', 'read_only': True}
```

### `Volume.update`

**入参**

按需提交要修改的字段。挂载配置中的 `role` 和 `vpc_config` 可以分别传入。省略 `role` 时请求不带该字段，传 `role=""` 会发送空字符串，传 `role=None` 会发送 JSON `null`。云服务决定是否接受以及如何处理这些值。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
| `team_id` | `str` | 必填 | Team ID |
| `oss_volume_config` | `OSSVolumeConfig` | 非必填 | OSS 卷配置 |
| `role` | `str / None` | 非必填 | 挂载卷使用的角色 |
| `vpc_config` | `UpdateVolumeVpcConfig` | 非必填 | 挂载卷使用的网络 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 非必填 | Agentic Bucket 卷配置 |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 非必填 | JuiceFS 卷配置。可以只填本次要提交的字段；服务按配置决定能否建立挂载。 |
| `agentic_fs_volume_config` | `UpdateVolumeAgenticFsVolumeConfig` | 非必填 | Agentic FS 卷配置 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `OSSVolumeConfig` | `bucket_name: str`、`bucket_path: str`、`endpoint: str`、`read_only: bool` |
| `UpdateVolumeVpcConfig` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]` |
| `AgenticBucketVolumeConfig` | `agentic_bucket: str`、`bucket_name: str`、`bucket_path: str`、`endpoint: str`、`read_only: bool` |
| `JuiceFSVolumeConfig` | `name: str`、`base_url: str`、`remote_dir: str`、`token: str`、`args: list[str]` |
| `UpdateVolumeAgenticFsVolumeConfig` | `server_addr: str`、`user_id: int`、`group_id: int` |

**出参**　`VolumeUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.volume` | `VolumeInfo` | 必返 | 存储卷信息。 |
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
| `result.volume.volume_id` | `str` | 必返 | 存储卷 ID。 |
| `result.volume.user_id` | `str` | 可缺 | 卷所属用户的 ID。 |
| `result.volume.name` | `str` | 可缺 | 卷名称。 |
| `result.volume.token` | `str / None` | 可缺 | 本次卷回包的顶层内容服务令牌。 |
| `result.volume.domain` | `str / None` | 可缺 | 本次卷回包的内容服务域名。 |
| `result.volume.team_id` | `str` | 可缺 | 卷所属的 Team ID。 |
| `result.volume.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `result.volume.storage_class` | `str` | 可缺 | 存储类型。 |
| `result.volume.status` | `str` | 可缺 | 卷状态。 |
| `result.volume.status_reason` | `str` | 可缺 | 卷处于当前状态的原因。 |
| `result.volume.created_at` | `str` | 可缺 | 创建时间。 |
| `result.volume.updated_at` | `str` | 可缺 | 最近一次更新时间。 |
| `result.volume.oss_volume_config` | `OSSVolumeConfigInfo` | 可缺 | OSS 存储配置。 |
| `result.volume.agentic_fs_volume_config` | `AgenticFSVolumeConfigInfo` | 可缺 | AgenticFS 文件系统配置。 |
| `result.volume.agentic_bucket_volume_config` | `AgenticBucketVolumeConfigInfo` | 可缺 | Agentic Bucket 配置。 |
| `result.volume.juice_fs_volume_config` | `JuiceFSVolumeConfigInfo` | 可缺 | JuiceFS 存储配置。 |
| `result.volume.role` | `str` | 可缺 | 挂载使用的 RAM 角色 ARN。 |
| `result.volume.vpc_config` | `VolumeInfoVpcConfig` | 可缺 | 挂载卷时连接存储服务的 VPC 配置。 |
| `result.volume.oss_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.oss_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.oss_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.oss_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.agentic_fs_volume_config.server_addr` | `str` | 可缺 | 文件系统挂载地址。 |
| `result.volume.agentic_fs_volume_config.user_id` | `int` | 可缺 | 文件访问使用的 POSIX 用户 ID。 |
| `result.volume.agentic_fs_volume_config.group_id` | `int` | 可缺 | 文件访问使用的 POSIX 组 ID。 |
| `result.volume.agentic_fs_volume_config.agentic_space_id` | `str` | 可缺 | 关联的 Agentic Space ID。 |
| `result.volume.agentic_fs_volume_config.access_point_id` | `str` | 可缺 | 接入点 ID。 |
| `result.volume.agentic_fs_volume_config.file_system_id` | `str` | 可缺 | 文件系统 ID。 |
| `result.volume.agentic_bucket_volume_config.agentic_bucket` | `str` | 可缺 | 关联的 Agentic Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_name` | `str` | 可缺 | 存放数据的 OSS Bucket 名称。 |
| `result.volume.agentic_bucket_volume_config.bucket_path` | `str` | 可缺 | 卷对应的 Bucket 内路径。 |
| `result.volume.agentic_bucket_volume_config.endpoint` | `str` | 可缺 | Bucket 的访问地址。 |
| `result.volume.agentic_bucket_volume_config.read_only` | `bool` | 可缺 | 是否以只读方式挂载。 |
| `result.volume.juice_fs_volume_config.name` | `str` | 可缺 | JuiceFS 中的卷名。 |
| `result.volume.juice_fs_volume_config.base_url` | `str` | 可缺 | JuiceFS 服务地址。 |
| `result.volume.juice_fs_volume_config.token` | `str` | 可缺 | 仅在服务回包提供时可读。 |
| `result.volume.juice_fs_volume_config.remote_dir` | `str` | 可缺 | 卷对应的远端目录。 |
| `result.volume.juice_fs_volume_config.args` | `list[str]` | 可缺 | JuiceFS 挂载程序的附加参数。 |
| `result.volume.vpc_config.vpc_id` | `str` | 可缺 | VPC ID。 |
| `result.volume.vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `result.volume.vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |

上述资源对象及其嵌套对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
from agent_sandbox_sdk import UNSET

oss_config = {"bucket_name": bucket_name, "bucket_path": "/output/",
              "read_only": True, "endpoint": "oss-cn-hangzhou.aliyuncs.com"}
result = await client.AsyncVolume.update(team_id=team_id, volume_id=volume_id, oss_volume_config=oss_config)
oss = result.volume.oss_volume_config
if oss is not UNSET:
    print({'type': type(result).__name__, 'bucket_path': oss.bucket_path, 'read_only': oss.read_only})
```

**实际输出**

```text
{'type': 'VolumeUpdateResult', 'bucket_path': '/output/', 'read_only': True}
```

### `Volume.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `volume_id` | `str` | 必填 | 卷 ID |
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
result = client.Volume.delete(volume_id, team_id=team_id)
print({"code": result.code, "message": result.message})
```

**实际输出**

```text
{'code': '200', 'message': 'success'}
```
