# 控制方法、参数与返回值

本版的域名、资源组变更、指标和资源用量使用所在地域的 Sandbox/2026-08-20 接口。其他控制方法请使用已开放 `2026-12-15` API 的地域。若遇到 `InvalidVersion`，可先用团队列表检查地域支持情况。[检查地域](README.md#判断地域是否提供此版本)

## 按任务查找方法

| 任务 | 方法入口 |
| --- | --- |
| 创建、连接、查询、暂停或释放实例 | [Sandbox](#sandbox) |
| 创建、查询、更新或删除模板 | [Template](#template) |
| 管理团队和团队凭据 | [Team](#team) · [ApiKey](#apikey) |
| 查询或调整团队配额 | [Quota](#quota) |
| 管理卷和实例快照 | [Volume](#volume) · [Snapshot](#snapshot) |
| 管理自定义域名、移动团队资源组、查询指标和用量 | [CustomDomain](#customdomain) · [ResourceGroup](#resourcegroup) · [Metrics](#metrics) · [ResourceUsage](#resourceusage) |
| 执行命令、操作文件和终端 | [实例方法](data-examples.md) |

## 如何调用资源方法

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
```

把示例中的资源 ID 和镜像地址 `image` 换成自己的值。创建 OSS 卷时，`oss_volume_config={"bucket_name": "你的存储桶名称", "endpoint": "oss-cn-hangzhou.aliyuncs.com"}`，`role_arn` 是用于挂载的角色 ARN。设置配额时，`cpu_limit` 以 vCPU 为单位，`memory_limit_mb` 以 MB 为单位。

异步查询用 `await client.AsyncTeam.get_info(...)`。同步和异步的 `list(...)` 都直接返回分页器 `pages`。用 `pages.has_next` 判断是否还有下一页。

| 分页方法 | 入参 | 出参 |
| --- | --- | --- |
| `pages.next_items()`，异步为 `await pages.next_items()` | `request_timeout`、`api_headers`（均可省略） | 本页记录列表。例如 `Team.list` 对应 `list[TeamInfo]`。 |

在 `list(..., api_headers=headers)` 设置的请求头适用于每一页。用 `pages.next_items(api_headers=overrides)` 覆盖本页的同名请求头，其他请求头继续发送。下一页沿用列表的设置。

各方法还可传 `request_timeout`（请求超时秒数）和 `api_headers`（请求头字典）。支持 `client_token` 的地域允许在 24 小时内对同一次创建使用相同值和参数重试。

嵌套输入用字典填写，字段见页末。`env_vars` 和 `metadata` 中自定义的键保持原样。

Team、ApiKey、Template、Sandbox、Volume 和 Snapshot 列表都可以用 `max_results` 指定每页条数，用 `next_token` 续读。手动续读时保留原来的地域、Team、筛选条件和每页条数，原样传回上一页的非空游标。不要解析游标或在不同接口之间复用。CustomDomain 另支持按页码和每页条数查询。

### 读取请求 ID 和公共响应信息

创建或连接实例后读 `sb.result.api_metadata`。其他成功响应读 `result.api_metadata`，读取一页后用 `pages.last_metadata` 取得该页的信息。每次响应均可读取 `status_code` 和 `request_id`。

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Team.list(max_results=1).next_items()
except CloudApiError as error:
    print(error.status_code, error.code, error.request_id)
```

服务错误的 `error.code` 保留响应正文中的业务码类型。数字按数值读取，字符串按字符串读取，省略时为 `UNSET`。HTTP 状态码单独从 `error.status_code` 读取。

参数绑定时产生的本地异常没有云端请求 ID。服务已响应但必需字段缺失时，可从 `CloudResponseContractError` 读取 `field_path` 和当次请求 ID。实例内命令、文件和终端的错误使用相应的数据接口。[实例方法](data-examples.md)

出参表使用 Python 属性名。`可缺` 表示缺少该字段时读取为 `UNSET`，标明“缺值时为 None”的字段直接返回 `None`。嵌套字段的返回情况以父对象有值为前提，`[]` 表示列表中的一项。资源和列表项也可通过 `api_metadata`、`extra_fields` 读取响应信息和其他字段。

## Sandbox

### `Sandbox.create`

**入参**　从 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 中选择一项。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `client_token` | `str` | 非必填 | 最少字符 `1` |
| `template_id` | `str` | 非必填 | 最少字符 `1` |
| `template_name` | `str` | 非必填 | 最少字符 `1` |
| `snapshot_id` | `str` | 非必填 | 格式 `uuid` |
| `snapshot_name` | `str` | 非必填 | 格式 `TeamName/name[:tag]`。最少字符 `1` |
| `timeout` | `int` | 非必填 | 总时长（秒）。省略或传 0 时使用地域默认值，1 至 59 按 60 秒计算。≥ `0`，≤ `604800`，格式 `int32` |
| `on_timeout` | `LifecycleOnTimeout` | 非必填 | 服务默认 `kill` |
| `auto_resume` | `bool` | 非必填 | 服务默认 `False` |
| `idle_timeout` | `int` | 非必填 | 空闲时长（秒），须小于实际总时长。≥ `1`，格式 `int64` |
| `paused_retention` | `int` | 非必填 | 暂停后的保留秒数。格式 `int64` |
| `metadata` | `dict[str, str]` | 非必填 | 自定义键值，不能使用平台保留键 |
| `env_vars` | `dict[str, str]` | 非必填 | — |
| `resource_tags` | `list[Tag]` | 非必填 | — |
| `network` | `CreateNetwork` | 非必填 | — |
| `iam` | `CreateIAM` | 非必填 | — |
| `ingress_vpc_config` | `VPCConfig` | 非必填 | — |
| `egress_vpc_config` | `VPCConfig` | 非必填 | — |
| `volume_mounts` | `VolumeMounts` | 非必填 | — |
| `sandbox_id` | `str` | 非必填 | 自定义实例 ID。最少字符 `1` |
| `layer_template_mounts` | `list[LayerTemplateMount]` | 非必填 | — |
| `envd_url` | `str` | 非必填 | 该实例用于健康检查、文件 HTTP 和 RPC 的 envd 地址 |
| `envd_direct_url` | `str` | 非必填 | 生成上传和下载链接所用的外部实例地址 |
| `envd_version` | `str` | 非必填 | 该实例运行的 envd 版本 |
| `proxy` | `str` | 非必填 | 用于本次控制请求及新实例句柄的 HTTP 或 SOCKS5 代理 URL |
| `logger` | `logging.Logger` | 非必填 | 接收控制和实例请求的日志 |

**出参**　`Sandbox`，异步返回 `AsyncSandbox`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `sb.sandbox_id` | `str` | 必返 | 实例 ID |
| `sb.team_id` | `str` | 必返 | 团队 ID |
| `sb.sandbox_domain` | `str` | 必返 | 实例流量入口的基础域名 |
| `sb.traffic_access_token` | `str` 或 `None` | 必返 | 受保护业务端口的访问令牌 |
| `sb.envd_api_url` | `str` | 有数据接口地址时可读 | 命令、文件和终端的数据接口地址 |
| `sb.envd_direct_url` | `str` | 有直连地址时可读 | 签名文件 URL 使用的地址 |
| `sb.commands` | `Commands` / `AsyncCommands` | 已连接数据接口时可用 | 执行或连接命令 |
| `sb.files` | `Filesystem` / `AsyncFilesystem` | 已连接数据接口时可用 | 读写文件和目录 |
| `sb.pty` | `Pty` / `AsyncPty` | 已连接数据接口时可用 | 操作伪终端 |
| `sb.result` | `SandboxConnectionResult` | 必返 | 创建或连接实例的结果 |
| `sb.result.code` | `str` | 必返 | 结果码 |
| `sb.result.message` | `str` | 必返 | 结果说明 |
| `sb.result.request_id` | `str` | 必返 | 请求 ID |
| `sb.result.sandbox` | `SandboxConnectionInfo` | 必返 | 实例连接信息 |
| `sb.result.sandbox.sandbox_id` | `str` | 必返 | 实例 ID |
| `sb.result.sandbox.team_id` | `str` | 必返 | 团队 ID |
| `sb.result.sandbox.state` | `str` | 必返 | 状态。已知状态包括 `running`、`pausing`、`paused`、`resuming`、`snapshotting`、`pause_fail`、`resume_fail`、`snapshot_failed`、`terminated`，也可返回其他状态 |
| `sb.result.sandbox.pause_mode` | `str` | 可缺 | 暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统。取值为 `full`、`filesystem` |
| `sb.result.sandbox.created_at` | `str` | 可缺 | 创建时间（RFC 3339） |
| `sb.result.sandbox.updated_at` | `str` | 可缺 | 更新时间（RFC 3339） |
| `sb.result.sandbox.started_at` | `str` | 可缺 | 启动时间（RFC 3339） |
| `sb.result.sandbox.metadata` | `dict[str, str]` | 可缺 | 自定义元数据 |
| `sb.result.sandbox.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `sb.result.sandbox.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `sb.result.sandbox.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `sb.result.sandbox.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置 |
| `sb.result.sandbox.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问公网业务端口 |
| `sb.result.sandbox.network.mask_request_host` | `str` | 可缺 | 转发请求使用的 Host 模板 |
| `sb.result.sandbox.network.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `sb.result.sandbox.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标 |
| `sb.result.sandbox.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标 |
| `sb.result.sandbox.network.rules` | `dict[str, list[dict[str, Any]]]` 或 `None` | 可缺 | 按目标分组的网络规则 |
| `sb.result.sandbox.resource_tags` | `list[ResourceTagInfo]` | 可缺 | 资源标签 |
| `sb.result.sandbox.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `sb.result.sandbox.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `sb.result.sandbox.template_id` | `str` | 可缺 | 模板 ID |
| `sb.result.sandbox.template_name` | `str` | 可缺 | 模板名称 |
| `sb.result.sandbox.snapshot_id` | `str` | 可缺 | 快照 ID |
| `sb.result.sandbox.end_at` | `str` | 可缺 | 预计到期时间（RFC 3339） |
| `sb.result.sandbox.timeout` | `int` | 可缺 | 总时长（秒） |
| `sb.result.sandbox.on_timeout` | `str` | 必返 | 到期时执行的操作。取值为 `kill`、`pause`、`pause_filesystem` |
| `sb.result.sandbox.auto_resume` | `bool` | 必返 | 流量能否自动恢复完整暂停的实例 |
| `sb.result.sandbox.idle_timeout` | `int` | 可缺 | 显式设置的空闲超时（秒） |
| `sb.result.sandbox.paused_retention` | `int` | 可缺 | 暂停后的保留时长（秒） |
| `sb.result.sandbox.domain` | `str` | 必返 | 实例流量入口的基础域名 |
| `sb.result.sandbox.access_token` | `str` | 必返 | 实例内命令、文件和终端的访问令牌 |
| `sb.result.sandbox.traffic_access_token` | `str` | 可缺 | 受保护业务端口的访问令牌 |
| `sb.result.sandbox.alias` | `str` 或 `None` | 可缺 | 模板别名 |
| `sb.result.sandbox.client_id` | `str` 或 `None` | 可缺 | 客户端 ID |
| `sb.result.sandbox.envd_version` | `str` 或 `None` | 可缺 | 实例服务的 envd 版本 |
| `sb.result.sandbox.account_id` | `str` 或 `None` | 可缺 | 云账号 ID |
| `sb.result.sandbox.user_id` | `str` 或 `None` | 可缺 | 用户 ID |
| `sb.result.sandbox.memory_mb` | `int` 或 `None` | 可缺 | 实例网关的原始 `memoryMB` 值。分配的规格请读 `memory_size` |
| `sb.result.sandbox.disk_size_mb` | `int` 或 `None` | 可缺 | 实例网关的原始 `diskSizeMB` 值。分配的规格请读 `disk_size` |
| `sb.result.sandbox.sandbox_idle_timeout_in_seconds` | `int` 或 `None` | 可缺 | 实例空闲超时（秒） |
| `sb.result.sandbox.secure` | `bool` 或 `None` | 可缺 | 实例是否启用安全模式 |
| `sb.result.sandbox.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 服务返回的卷挂载列表 |
| `sb.result.sandbox.volume_mounts[].name` | `str` | 必返 | 名称 |
| `sb.result.sandbox.volume_mounts[].path` | `str` | 必返 | 挂载在实例内的目录 |
| `sb.result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `sb.result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `sb.result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `sb.result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `sb.result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `sb.result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, timeout=300)
print(sb.sandbox_id, sb.result.sandbox.state)
print(sb.result.api_metadata.status_code, sb.result.api_metadata.request_id)
```

### `Sandbox.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `next_token` | `str / None` | 非必填 | 服务默认 `None`，最少字符 `1` |
| `template_id` | `str` | 非必填 | 最少字符 `1` |
| `max_results` | `int` | 非必填 | 服务默认 `20`，≥ `1`，≤ `100` |
| `state` | `list[SandboxState]` | 非必填 | 按状态筛选。省略时包括仍可见的 `terminated` 记录 |
| `resource_tags` | `list[Tag]` | 非必填 | — |
| `template_name` | `str` | 非必填 | 按当前 Team 中可见的普通模板公开名精确筛选，区分大小写。和 `template_id` 只选一项。首次取页需读取模板列表；找不到或有多个不同 ID 时分别报错，匹配后续页使用同一模板 ID |

**出参**　`CloudPaginator[SandboxInfo, SandboxPage]`，异步返回 `AsyncCloudPaginator[SandboxInfo, SandboxPage]`。`pages.next_items()` 返回 `list[SandboxInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `SandboxPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `pages.query` | `dict` | 必返 | 原始查询的副本，保存 Team、已传的业务筛选、页大小和初始游标。修改副本不会改变下一页查询 |
| `pages.limit` | `int` | 可缺 | 调用时指定的 max_results，省略时为 UNSET |
| `page.code` | `str` | 必返 | 结果码 |
| `page.message` | `str` | 必返 | 结果说明 |
| `page.request_id` | `str` | 必返 | 请求 ID |
| `page.sandboxes` | `list[SandboxInfo]` | 成功读页时必返 | 本页实例 |
| `item.sandbox_id` | `str` | 必返 | 实例 ID |
| `item.team_id` | `str` | 必返 | 团队 ID |
| `item.state` | `str` | 必返 | 状态。已知状态包括 `running`、`pausing`、`paused`、`resuming`、`snapshotting`、`pause_fail`、`resume_fail`、`snapshot_failed`、`terminated`，也可返回其他状态 |
| `item.pause_mode` | `str` | 可缺 | 暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统。取值为 `full`、`filesystem` |
| `item.created_at` | `str` | 可缺 | 创建时间（RFC 3339） |
| `item.updated_at` | `str` | 可缺 | 更新时间（RFC 3339） |
| `item.started_at` | `str` | 可缺 | 启动时间（RFC 3339） |
| `item.metadata` | `dict[str, str]` | 可缺 | 自定义元数据 |
| `item.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `item.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `item.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `item.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置 |
| `item.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问公网业务端口 |
| `item.network.mask_request_host` | `str` | 可缺 | 转发请求使用的 Host 模板 |
| `item.network.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `item.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标 |
| `item.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标 |
| `item.network.rules` | `dict[str, list[dict[str, Any]]]` 或 `None` | 可缺 | 按目标分组的网络规则 |
| `item.resource_tags` | `list[ResourceTagInfo]` | 可缺 | 资源标签 |
| `item.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `item.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `item.template_id` | `str` | 可缺 | 模板 ID |
| `item.template_name` | `str` | 可缺 | 模板名称 |
| `item.snapshot_id` | `str` | 可缺 | 快照 ID |
| `item.end_at` | `str` | 可缺 | 预计到期时间（RFC 3339） |
| `item.timeout` | `int` | 可缺 | 总时长（秒） |
| `item.on_timeout` | `str` | 必返 | 到期时执行的操作。取值为 `kill`、`pause`、`pause_filesystem` |
| `item.auto_resume` | `bool` | 必返 | 流量能否自动恢复完整暂停的实例 |
| `item.idle_timeout` | `int` | 可缺 | 显式设置的空闲超时（秒） |
| `item.paused_retention` | `int` | 可缺 | 暂停后的保留时长（秒） |
| `item.alias` | `str` 或 `None` | 可缺 | 模板别名 |
| `item.client_id` | `str` 或 `None` | 可缺 | 客户端 ID |
| `item.envd_version` | `str` 或 `None` | 可缺 | 实例服务的 envd 版本 |
| `item.account_id` | `str` 或 `None` | 可缺 | 云账号 ID |
| `item.user_id` | `str` 或 `None` | 可缺 | 用户 ID |
| `item.memory_mb` | `int` 或 `None` | 可缺 | 实例网关的原始 `memoryMB` 值。分配的规格请读 `memory_size` |
| `item.disk_size_mb` | `int` 或 `None` | 可缺 | 实例网关的原始 `diskSizeMB` 值。分配的规格请读 `disk_size` |
| `item.sandbox_idle_timeout_in_seconds` | `int` 或 `None` | 可缺 | 实例空闲超时（秒） |
| `item.secure` | `bool` 或 `None` | 可缺 | 实例是否启用安全模式 |
| `item.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 服务返回的卷挂载列表 |
| `item.volume_mounts[].name` | `str` | 必返 | 名称 |
| `item.volume_mounts[].path` | `str` | 必返 | 挂载在实例内的目录 |
| `item.envd_access_token` | `str` 或 `None` | 可缺 | 访问实例 envd 的令牌 |
| `page.max_results` | `int` | 必返 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.Sandbox.list(team_id=team_id, state=["running"], max_results=20)
items = pages.next_items()
print([item.sandbox_id for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

### `Sandbox.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |

**出参**　`SandboxInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.sandbox_id` | `str` | 必返 | 实例 ID |
| `result.team_id` | `str` | 必返 | 团队 ID |
| `result.state` | `str` | 必返 | 状态。已知状态包括 `running`、`pausing`、`paused`、`resuming`、`snapshotting`、`pause_fail`、`resume_fail`、`snapshot_failed`、`terminated`，也可返回其他状态 |
| `result.pause_mode` | `str` | 可缺 | 暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统。取值为 `full`、`filesystem` |
| `result.created_at` | `str` | 可缺 | 创建时间（RFC 3339） |
| `result.updated_at` | `str` | 可缺 | 更新时间（RFC 3339） |
| `result.started_at` | `str` | 可缺 | 启动时间（RFC 3339） |
| `result.metadata` | `dict[str, str]` | 可缺 | 自定义元数据 |
| `result.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `result.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置 |
| `result.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问公网业务端口 |
| `result.network.mask_request_host` | `str` | 可缺 | 转发请求使用的 Host 模板 |
| `result.network.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `result.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标 |
| `result.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标 |
| `result.network.rules` | `dict[str, list[dict[str, Any]]]` 或 `None` | 可缺 | 按目标分组的网络规则 |
| `result.resource_tags` | `list[ResourceTagInfo]` | 可缺 | 资源标签 |
| `result.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `result.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `result.template_id` | `str` | 可缺 | 模板 ID |
| `result.template_name` | `str` | 可缺 | 模板名称 |
| `result.snapshot_id` | `str` | 可缺 | 快照 ID |
| `result.end_at` | `str` | 可缺 | 预计到期时间（RFC 3339） |
| `result.timeout` | `int` | 可缺 | 总时长（秒） |
| `result.on_timeout` | `str` | 必返 | 到期时执行的操作。取值为 `kill`、`pause`、`pause_filesystem` |
| `result.auto_resume` | `bool` | 必返 | 流量能否自动恢复完整暂停的实例 |
| `result.idle_timeout` | `int` | 可缺 | 显式设置的空闲超时（秒） |
| `result.paused_retention` | `int` | 可缺 | 暂停后的保留时长（秒） |
| `result.alias` | `str` 或 `None` | 可缺 | 模板别名 |
| `result.client_id` | `str` 或 `None` | 可缺 | 客户端 ID |
| `result.envd_version` | `str` 或 `None` | 可缺 | 实例服务的 envd 版本 |
| `result.account_id` | `str` 或 `None` | 可缺 | 云账号 ID |
| `result.user_id` | `str` 或 `None` | 可缺 | 用户 ID |
| `result.memory_mb` | `int` 或 `None` | 可缺 | 实例网关的原始 `memoryMB` 值。分配的规格请读 `memory_size` |
| `result.disk_size_mb` | `int` 或 `None` | 可缺 | 实例网关的原始 `diskSizeMB` 值。分配的规格请读 `disk_size` |
| `result.sandbox_idle_timeout_in_seconds` | `int` 或 `None` | 可缺 | 实例空闲超时（秒） |
| `result.secure` | `bool` 或 `None` | 可缺 | 实例是否启用安全模式 |
| `result.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 服务返回的卷挂载列表 |
| `result.volume_mounts[].name` | `str` | 必返 | 名称 |
| `result.volume_mounts[].path` | `str` | 必返 | 挂载在实例内的目录 |
| `result.envd_access_token` | `str` 或 `None` | 可缺 | 访问实例 envd 的令牌 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 资源之外的响应字段 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |
| `result.api_metadata.envelope_fields["code"]` | `str` | 必返 | 结果码 |
| `result.api_metadata.envelope_fields["message"]` | `str` | 必返 | 结果说明 |
| `result.api_metadata.envelope_fields["requestId"]` | `str` | 必返 | 请求 ID |

**调用**

```python
result = client.Sandbox.get_info(team_id=team_id, sandbox_id=sandbox_id)
print(result.sandbox_id, result.state)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Sandbox.update`

**入参**　`timeout`、`idle_timeout`、`network`、`volume_mounts` 至少传一项。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 该团队中正在运行、创建来源明确为 `pop` 的实例 ID。可见且非终态的实例若来源为 `e2b`、缺失或未知，服务返回 403。实例代际和 SDK 版本都不能确定创建来源。最少字符 `1` |
| `timeout` | `int` | 非必填 | 总时长（秒）。1 至 59 按 60 秒计算。≥ `1`，≤ `604740` |
| `idle_timeout` | `int / None` | 非必填 | 空闲时长（秒），须小于实际总时长。None 取消空闲超时。≥ `1`，格式 `int64` |
| `network` | `UpdateNetworkRequest` | 非必填 | 完整的新网络规则 |
| `volume_mounts` | `list[SandboxVolumeMount]` | 非必填 | 完整挂载列表，原有项顺序不变，新卷加在末尾。最少项 `1`，最多项 `50`，元素唯一 |

**出参**　`SandboxInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.sandbox_id` | `str` | 必返 | 实例 ID |
| `result.team_id` | `str` | 必返 | 团队 ID |
| `result.state` | `str` | 必返 | 状态。已知状态包括 `running`、`pausing`、`paused`、`resuming`、`snapshotting`、`pause_fail`、`resume_fail`、`snapshot_failed`、`terminated`，也可返回其他状态 |
| `result.pause_mode` | `str` | 可缺 | 暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统。取值为 `full`、`filesystem` |
| `result.created_at` | `str` | 可缺 | 创建时间（RFC 3339） |
| `result.updated_at` | `str` | 可缺 | 更新时间（RFC 3339） |
| `result.started_at` | `str` | 可缺 | 启动时间（RFC 3339） |
| `result.metadata` | `dict[str, str]` | 可缺 | 自定义元数据 |
| `result.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `result.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置 |
| `result.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问公网业务端口 |
| `result.network.mask_request_host` | `str` | 可缺 | 转发请求使用的 Host 模板 |
| `result.network.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `result.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标 |
| `result.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标 |
| `result.network.rules` | `dict[str, list[dict[str, Any]]]` 或 `None` | 可缺 | 按目标分组的网络规则 |
| `result.resource_tags` | `list[ResourceTagInfo]` | 可缺 | 资源标签 |
| `result.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `result.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `result.template_id` | `str` | 可缺 | 模板 ID |
| `result.template_name` | `str` | 可缺 | 模板名称 |
| `result.snapshot_id` | `str` | 可缺 | 快照 ID |
| `result.end_at` | `str` | 可缺 | 预计到期时间（RFC 3339） |
| `result.timeout` | `int` | 可缺 | 总时长（秒） |
| `result.on_timeout` | `str` | 必返 | 到期时执行的操作。取值为 `kill`、`pause`、`pause_filesystem` |
| `result.auto_resume` | `bool` | 必返 | 流量能否自动恢复完整暂停的实例 |
| `result.idle_timeout` | `int` | 可缺 | 显式设置的空闲超时（秒） |
| `result.paused_retention` | `int` | 可缺 | 暂停后的保留时长（秒） |
| `result.alias` | `str` 或 `None` | 可缺 | 模板别名 |
| `result.client_id` | `str` 或 `None` | 可缺 | 客户端 ID |
| `result.envd_version` | `str` 或 `None` | 可缺 | 实例服务的 envd 版本 |
| `result.account_id` | `str` 或 `None` | 可缺 | 云账号 ID |
| `result.user_id` | `str` 或 `None` | 可缺 | 用户 ID |
| `result.memory_mb` | `int` 或 `None` | 可缺 | 实例网关的原始 `memoryMB` 值。分配的规格请读 `memory_size` |
| `result.disk_size_mb` | `int` 或 `None` | 可缺 | 实例网关的原始 `diskSizeMB` 值。分配的规格请读 `disk_size` |
| `result.sandbox_idle_timeout_in_seconds` | `int` 或 `None` | 可缺 | 实例空闲超时（秒） |
| `result.secure` | `bool` 或 `None` | 可缺 | 实例是否启用安全模式 |
| `result.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 服务返回的卷挂载列表 |
| `result.volume_mounts[].name` | `str` | 必返 | 名称 |
| `result.volume_mounts[].path` | `str` | 必返 | 挂载在实例内的目录 |
| `result.envd_access_token` | `str` 或 `None` | 可缺 | 访问实例 envd 的令牌 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 资源之外的响应字段 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |
| `result.api_metadata.envelope_fields["code"]` | `str` | 必返 | 结果码 |
| `result.api_metadata.envelope_fields["message"]` | `str` | 必返 | 结果说明 |
| `result.api_metadata.envelope_fields["requestId"]` | `str` | 必返 | 请求 ID |

**调用**

```python
result = client.Sandbox.update(team_id=team_id, sandbox_id=sandbox_id, timeout=420)
print(result.sandbox_id, result.state)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Sandbox.pause`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |
| `memory` | `bool` | 非必填 | 支持的模板可传 False，仅保存文件系统。服务默认 `True` |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Sandbox.pause(team_id=team_id, sandbox_id=sandbox_id, memory=True)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Sandbox.connect`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |
| `timeout` | `int` | 非必填 | 运行秒数，仅延长剩余运行时间。服务默认 `300`，≥ `1`，≤ `604740` |
| `memory` | `bool` | 非必填 | 从仅保留文件系统的暂停状态恢复时传 False。服务默认 `True` |
| `envd_url` | `str` | 非必填 | 该实例用于健康检查、文件 HTTP 和 RPC 的 envd 地址 |
| `envd_direct_url` | `str` | 非必填 | 生成上传和下载链接所用的外部实例地址 |
| `envd_version` | `str` | 非必填 | 该实例运行的 envd 版本 |
| `proxy` | `str` | 非必填 | 用于本次控制请求及新实例句柄的 HTTP 或 SOCKS5 代理 URL |
| `logger` | `logging.Logger` | 非必填 | 接收控制和实例请求的日志 |
| `retries` | `int` | 非必填 | 同一实例连接收到 HTTP 429 时允许的重试次数。服务须提供有效的 Retry-After 秒数且等待不超出期限。默认 0 |

**出参**　`Sandbox`，异步返回 `AsyncSandbox`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `sb.sandbox_id` | `str` | 必返 | 实例 ID |
| `sb.team_id` | `str` | 必返 | 团队 ID |
| `sb.sandbox_domain` | `str` | 必返 | 实例流量入口的基础域名 |
| `sb.traffic_access_token` | `str` 或 `None` | 必返 | 受保护业务端口的访问令牌 |
| `sb.envd_api_url` | `str` | 有数据接口地址时可读 | 命令、文件和终端的数据接口地址 |
| `sb.envd_direct_url` | `str` | 有直连地址时可读 | 签名文件 URL 使用的地址 |
| `sb.commands` | `Commands` / `AsyncCommands` | 已连接数据接口时可用 | 执行或连接命令 |
| `sb.files` | `Filesystem` / `AsyncFilesystem` | 已连接数据接口时可用 | 读写文件和目录 |
| `sb.pty` | `Pty` / `AsyncPty` | 已连接数据接口时可用 | 操作伪终端 |
| `sb.result` | `SandboxConnectionResult` | 必返 | 创建或连接实例的结果 |
| `sb.result.code` | `str` | 必返 | 结果码 |
| `sb.result.message` | `str` | 必返 | 结果说明 |
| `sb.result.request_id` | `str` | 必返 | 请求 ID |
| `sb.result.sandbox` | `SandboxConnectionInfo` | 必返 | 实例连接信息 |
| `sb.result.sandbox.sandbox_id` | `str` | 必返 | 实例 ID |
| `sb.result.sandbox.team_id` | `str` | 必返 | 团队 ID |
| `sb.result.sandbox.state` | `str` | 必返 | 状态。已知状态包括 `running`、`pausing`、`paused`、`resuming`、`snapshotting`、`pause_fail`、`resume_fail`、`snapshot_failed`、`terminated`，也可返回其他状态 |
| `sb.result.sandbox.pause_mode` | `str` | 可缺 | 暂停完成后保存的内容。full 包括内存和文件系统，filesystem 仅包括文件系统。取值为 `full`、`filesystem` |
| `sb.result.sandbox.created_at` | `str` | 可缺 | 创建时间（RFC 3339） |
| `sb.result.sandbox.updated_at` | `str` | 可缺 | 更新时间（RFC 3339） |
| `sb.result.sandbox.started_at` | `str` | 可缺 | 启动时间（RFC 3339） |
| `sb.result.sandbox.metadata` | `dict[str, str]` | 可缺 | 自定义元数据 |
| `sb.result.sandbox.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `sb.result.sandbox.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `sb.result.sandbox.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `sb.result.sandbox.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置 |
| `sb.result.sandbox.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问公网业务端口 |
| `sb.result.sandbox.network.mask_request_host` | `str` | 可缺 | 转发请求使用的 Host 模板 |
| `sb.result.sandbox.network.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `sb.result.sandbox.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标 |
| `sb.result.sandbox.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标 |
| `sb.result.sandbox.network.rules` | `dict[str, list[dict[str, Any]]]` 或 `None` | 可缺 | 按目标分组的网络规则 |
| `sb.result.sandbox.resource_tags` | `list[ResourceTagInfo]` | 可缺 | 资源标签 |
| `sb.result.sandbox.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `sb.result.sandbox.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `sb.result.sandbox.template_id` | `str` | 可缺 | 模板 ID |
| `sb.result.sandbox.template_name` | `str` | 可缺 | 模板名称 |
| `sb.result.sandbox.snapshot_id` | `str` | 可缺 | 快照 ID |
| `sb.result.sandbox.end_at` | `str` | 可缺 | 预计到期时间（RFC 3339） |
| `sb.result.sandbox.timeout` | `int` | 可缺 | 总时长（秒） |
| `sb.result.sandbox.on_timeout` | `str` | 必返 | 到期时执行的操作。取值为 `kill`、`pause`、`pause_filesystem` |
| `sb.result.sandbox.auto_resume` | `bool` | 必返 | 流量能否自动恢复完整暂停的实例 |
| `sb.result.sandbox.idle_timeout` | `int` | 可缺 | 显式设置的空闲超时（秒） |
| `sb.result.sandbox.paused_retention` | `int` | 可缺 | 暂停后的保留时长（秒） |
| `sb.result.sandbox.domain` | `str` | 必返 | 实例流量入口的基础域名 |
| `sb.result.sandbox.access_token` | `str` | 必返 | 实例内命令、文件和终端的访问令牌 |
| `sb.result.sandbox.traffic_access_token` | `str` | 可缺 | 受保护业务端口的访问令牌 |
| `sb.result.sandbox.alias` | `str` 或 `None` | 可缺 | 模板别名 |
| `sb.result.sandbox.client_id` | `str` 或 `None` | 可缺 | 客户端 ID |
| `sb.result.sandbox.envd_version` | `str` 或 `None` | 可缺 | 实例服务的 envd 版本 |
| `sb.result.sandbox.account_id` | `str` 或 `None` | 可缺 | 云账号 ID |
| `sb.result.sandbox.user_id` | `str` 或 `None` | 可缺 | 用户 ID |
| `sb.result.sandbox.memory_mb` | `int` 或 `None` | 可缺 | 实例网关的原始 `memoryMB` 值。分配的规格请读 `memory_size` |
| `sb.result.sandbox.disk_size_mb` | `int` 或 `None` | 可缺 | 实例网关的原始 `diskSizeMB` 值。分配的规格请读 `disk_size` |
| `sb.result.sandbox.sandbox_idle_timeout_in_seconds` | `int` 或 `None` | 可缺 | 实例空闲超时（秒） |
| `sb.result.sandbox.secure` | `bool` 或 `None` | 可缺 | 实例是否启用安全模式 |
| `sb.result.sandbox.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 服务返回的卷挂载列表 |
| `sb.result.sandbox.volume_mounts[].name` | `str` | 必返 | 名称 |
| `sb.result.sandbox.volume_mounts[].path` | `str` | 必返 | 挂载在实例内的目录 |
| `sb.result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `sb.result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `sb.result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `sb.result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `sb.result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `sb.result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
sb = client.Sandbox.connect(team_id=team_id, sandbox_id=sandbox_id, timeout=300)
print(sb.sandbox_id, sb.result.sandbox.state)
print(sb.result.api_metadata.status_code, sb.result.api_metadata.request_id)
```

### `Sandbox.kill`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 最少字符 `1` |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Sandbox.kill(team_id=team_id, sandbox_id=sandbox_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Sandbox.allocate_l4_endpoint`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 创建时已设置 ingress_vpc_config 的运行中实例 ID。最少字符 `1` |
| `internal_port` | `int` | 必填 | 不能映射管理端口 49983。≥ `1`，≤ `65535`，格式 `int32` |
| `protocol` | `str` | 非必填 | 仅支持 TCP，大小写均可。服务默认 `tcp` |

**出参**　`L4EndpointInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.host` | `str` | 必返 | 端点主机名 |
| `result.port` | `int` | 必返 | 访问端口 |
| `result.internal_port` | `int` | 必返 | 实例内端口 |
| `result.protocol` | `str` | 必返 | 连接协议 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 资源之外的响应字段 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |
| `result.api_metadata.envelope_fields["code"]` | `str` | 必返 | 结果码 |
| `result.api_metadata.envelope_fields["message"]` | `str` | 必返 | 结果说明 |
| `result.api_metadata.envelope_fields["requestId"]` | `str` | 必返 | 请求 ID |

**调用**

```python
result = client.Sandbox.allocate_l4_endpoint(team_id=team_id, sandbox_id=sandbox_id, internal_port=8080)
print(result.host, result.port)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## Template

### `Template.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `client_token` | `str` | 非必填 | 最少字符 `1` |
| `name` | `str` | 必填 | 团队内唯一的模板名称。普通模板 最少字符 `1`，Layer 模板 正则 `\S` |
| `runtime_config` | `CreateTemplateRuntimeConfig / None` | 非必填 | Layer 模板只可省略或传 None |
| `build_config` | `CreateTemplateBuildConfig / CreateLayerTemplateBuildConfig / FinalTemplateRecipe` | 必填 | image 必填。普通模板也可传 `client.Template().from_image(image)` 返回的配方 |
| `resource_tags` | `list[dict]` | 非必填 | — |
| `template_type` | `'default' / 'layer'` | 普通模板非必填，Layer 模板必填 | Layer 的 build_config 仅接受 image、vpc_config、registry_config。普通模板 服务默认 `default` |
| `qos` | `None` | 仅适用于 Layer 模板，非必填 | — |

**出参**　`TemplateCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.template` | `TemplateInfo` | 必返 | 模板信息 |
| `result.template.qos` | `str` | 普通模板必返，Layer 模板省略 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.template.template_id` | `str` | 必返 | 模板 ID |
| `result.template.name` | `str` | 必返 | 名称 |
| `result.template.team_id` | `str` | 必返 | 团队 ID |
| `result.template.team_name` | `str` | 可缺 | 团队名称 |
| `result.template.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 可缺 | 运行配置 |
| `result.template.runtime_config.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.template.runtime_config.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.template.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `result.template.runtime_config.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `result.template.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 出站 VPC 配置 |
| `result.template.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.template.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 访问角色 |
| `result.template.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许入站访问模板所建实例的来源 VPC ID |
| `result.template.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志配置 |
| `result.template.runtime_config.log_config.project` | `str` | 可缺 | 日志项目名 |
| `result.template.runtime_config.log_config.logstore` | `str` | 可缺 | 日志库名 |
| `result.template.runtime_config.sandbox_config` | `PublicTemplateRuntimeConfigInfoSandboxConfig` | 可缺 | 实例配置 |
| `result.template.runtime_config.sandbox_config.generation` | `int` | 可缺 | 实例代际 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 构建配置 |
| `result.template.build_config.image` | `str` | 可缺 | 镜像地址 |
| `result.template.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建网络配置 |
| `result.template.build_config.network_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID |
| `result.template.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.build_config.os_type` | `str` | 可缺 | 操作系统类型 |
| `result.template.build_config.start_command` | `str` | 可缺 | 启动命令 |
| `result.template.build_config.ready_command` | `str` | 可缺 | 就绪检查命令 |
| `result.template.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按顺序执行的构建步骤 |
| `result.template.build_config.steps[].type` | `str` | 可缺 | 步骤类型 |
| `result.template.build_config.steps[].args` | `list[str]` | 可缺 | 步骤参数 |
| `result.template.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端 |
| `result.template.build_config.acr_instance_id` | `str` | 可缺 | ACR 企业版实例 ID |
| `result.template.build_config.copy` | `PublicTemplateBuildConfigInfoCopy` | 可缺 | 镜像复制目标 |
| `result.template.build_config.copy.enabled` | `bool` | 可缺 | 是否启用 |
| `result.template.build_config.copy.image` | `str` | 可缺 | 镜像地址 |
| `result.template.build_config.copy.registry_type` | `str` | 可缺 | 镜像仓库类型 |
| `result.template.build_config.copy.acr_instance_id` | `str` | 可缺 | ACR 企业版实例 ID |
| `result.template.build_config.envd_inject` | `PublicTemplateBuildConfigInfoEnvdInject` | 可缺 | envd 注入设置 |
| `result.template.build_config.envd_inject.enabled` | `bool` | 可缺 | 是否启用 |
| `result.template.created_time` | `str` | 可缺 | 创建时间（RFC 3339） |
| `result.template.status` | `PublicTemplateStatusInfo` | 必返 | 当前状态 |
| `result.template.status.state` | `str` | 必返 | 状态。取值为 `building`、`ready`、`updating`、`updateFailed`、`error` |
| `result.template.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 状态原因 |
| `result.template.status.reason.message` | `str` | 可缺 | 结果说明 |
| `result.template.status.reason.step` | `str` | 可缺 | 对应步骤 |
| `result.template.status.finished_at` | `str` | 可缺 | 构建完成时间（UTC）。只在就绪、更新失败或首次构建失败且已记录时间时返回（RFC 3339） |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 必返 | 资源标签 |
| `result.template.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `result.template.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `result.template.template_type` | `str` | 必返 | 模板类型，服务省略时按 `default` 读取。取值为 `default`、`layer` |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Template.create(team_id=team_id, name="reports", build_config={"image": image})
print(result.template.template_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Template.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 仅列出该 Team 中可见的二代普通模板和 Layer。最少字符 `1` |
| `max_results` | `int` | 非必填 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 服务默认 `None` |
| `resource_tags` | `list[dict]` | 非必填 | — |
| `resource_tags[].tag_key` | `str` | 非必填 | — |
| `resource_tags[].tag_value` | `str` | 非必填 | — |
| `prefix` | `str` | 非必填 | 按服务返回的模板名区分大小写筛选。省略或空字符串保留全部匹配项，空页仍可有下一页 |

**出参**　`CloudPaginator[TemplateInfo, TemplatePage]`，异步返回 `AsyncCloudPaginator[TemplateInfo, TemplatePage]`。`pages.next_items()` 返回 `list[TemplateInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `TemplatePage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.templates` | `list[TemplateInfo]` | 成功读页时必返 | 本页模板 |
| `item.qos` | `str` | 普通模板必返，Layer 模板省略 | 套餐。取值为 `economy`、`default`、`performance` |
| `item.template_id` | `str` | 必返 | 模板 ID |
| `item.name` | `str` | 必返 | 名称 |
| `item.team_id` | `str` | 必返 | 团队 ID |
| `item.team_name` | `str` | 可缺 | 团队名称 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `item.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 可缺 | 运行配置 |
| `item.runtime_config.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `item.runtime_config.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `item.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `item.runtime_config.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `item.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 出站 VPC 配置 |
| `item.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `item.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `item.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `item.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 访问角色 |
| `item.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许入站访问模板所建实例的来源 VPC ID |
| `item.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志配置 |
| `item.runtime_config.log_config.project` | `str` | 可缺 | 日志项目名 |
| `item.runtime_config.log_config.logstore` | `str` | 可缺 | 日志库名 |
| `item.runtime_config.sandbox_config` | `PublicTemplateRuntimeConfigInfoSandboxConfig` | 可缺 | 实例配置 |
| `item.runtime_config.sandbox_config.generation` | `int` | 可缺 | 实例代际 |
| `item.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 构建配置 |
| `item.build_config.image` | `str` | 可缺 | 镜像地址 |
| `item.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建网络配置 |
| `item.build_config.network_config.vpc_id` | `str` | 可缺 | VPC ID |
| `item.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID |
| `item.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `item.build_config.os_type` | `str` | 可缺 | 操作系统类型 |
| `item.build_config.start_command` | `str` | 可缺 | 启动命令 |
| `item.build_config.ready_command` | `str` | 可缺 | 就绪检查命令 |
| `item.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按顺序执行的构建步骤 |
| `item.build_config.steps[].type` | `str` | 可缺 | 步骤类型 |
| `item.build_config.steps[].args` | `list[str]` | 可缺 | 步骤参数 |
| `item.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端 |
| `item.build_config.acr_instance_id` | `str` | 可缺 | ACR 企业版实例 ID |
| `item.build_config.copy` | `PublicTemplateBuildConfigInfoCopy` | 可缺 | 镜像复制目标 |
| `item.build_config.copy.enabled` | `bool` | 可缺 | 是否启用 |
| `item.build_config.copy.image` | `str` | 可缺 | 镜像地址 |
| `item.build_config.copy.registry_type` | `str` | 可缺 | 镜像仓库类型 |
| `item.build_config.copy.acr_instance_id` | `str` | 可缺 | ACR 企业版实例 ID |
| `item.build_config.envd_inject` | `PublicTemplateBuildConfigInfoEnvdInject` | 可缺 | envd 注入设置 |
| `item.build_config.envd_inject.enabled` | `bool` | 可缺 | 是否启用 |
| `item.created_time` | `str` | 可缺 | 创建时间（RFC 3339） |
| `item.status` | `PublicTemplateStatusInfo` | 必返 | 当前状态 |
| `item.status.state` | `str` | 必返 | 状态。取值为 `building`、`ready`、`updating`、`updateFailed`、`error` |
| `item.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 状态原因 |
| `item.status.reason.message` | `str` | 可缺 | 结果说明 |
| `item.status.reason.step` | `str` | 可缺 | 对应步骤 |
| `item.status.finished_at` | `str` | 可缺 | 构建完成时间（UTC）。只在就绪、更新失败或首次构建失败且已记录时间时返回（RFC 3339） |
| `item.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 必返 | 资源标签 |
| `item.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `item.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `item.template_type` | `str` | 必返 | 模板类型，服务省略时按 `default` 读取。取值为 `default`、`layer` |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.Template.list(team_id=team_id, prefix="rep", max_results=20)
items = pages.next_items()
print([item.template_id for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

### `Template.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `template_id` | `str` | 必填 | 二代普通模板或 Layer 的 ID。一代或代际不明的普通模板返回 404 |

**出参**　`TemplateGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.template` | `TemplateInfo` | 必返 | 模板信息 |
| `result.template.qos` | `str` | 普通模板必返，Layer 模板省略 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.template.template_id` | `str` | 必返 | 模板 ID |
| `result.template.name` | `str` | 必返 | 名称 |
| `result.template.team_id` | `str` | 必返 | 团队 ID |
| `result.template.team_name` | `str` | 可缺 | 团队名称 |
| `result.template.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 可缺 | 运行配置 |
| `result.template.runtime_config.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.template.runtime_config.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.template.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `result.template.runtime_config.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `result.template.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 出站 VPC 配置 |
| `result.template.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.template.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 访问角色 |
| `result.template.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许入站访问模板所建实例的来源 VPC ID |
| `result.template.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志配置 |
| `result.template.runtime_config.log_config.project` | `str` | 可缺 | 日志项目名 |
| `result.template.runtime_config.log_config.logstore` | `str` | 可缺 | 日志库名 |
| `result.template.runtime_config.sandbox_config` | `PublicTemplateRuntimeConfigInfoSandboxConfig` | 可缺 | 实例配置 |
| `result.template.runtime_config.sandbox_config.generation` | `int` | 可缺 | 实例代际 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 构建配置 |
| `result.template.build_config.image` | `str` | 可缺 | 镜像地址 |
| `result.template.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建网络配置 |
| `result.template.build_config.network_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID |
| `result.template.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.build_config.os_type` | `str` | 可缺 | 操作系统类型 |
| `result.template.build_config.start_command` | `str` | 可缺 | 启动命令 |
| `result.template.build_config.ready_command` | `str` | 可缺 | 就绪检查命令 |
| `result.template.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按顺序执行的构建步骤 |
| `result.template.build_config.steps[].type` | `str` | 可缺 | 步骤类型 |
| `result.template.build_config.steps[].args` | `list[str]` | 可缺 | 步骤参数 |
| `result.template.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端 |
| `result.template.build_config.acr_instance_id` | `str` | 可缺 | ACR 企业版实例 ID |
| `result.template.build_config.copy` | `PublicTemplateBuildConfigInfoCopy` | 可缺 | 镜像复制目标 |
| `result.template.build_config.copy.enabled` | `bool` | 可缺 | 是否启用 |
| `result.template.build_config.copy.image` | `str` | 可缺 | 镜像地址 |
| `result.template.build_config.copy.registry_type` | `str` | 可缺 | 镜像仓库类型 |
| `result.template.build_config.copy.acr_instance_id` | `str` | 可缺 | ACR 企业版实例 ID |
| `result.template.build_config.envd_inject` | `PublicTemplateBuildConfigInfoEnvdInject` | 可缺 | envd 注入设置 |
| `result.template.build_config.envd_inject.enabled` | `bool` | 可缺 | 是否启用 |
| `result.template.created_time` | `str` | 可缺 | 创建时间（RFC 3339） |
| `result.template.status` | `PublicTemplateStatusInfo` | 必返 | 当前状态 |
| `result.template.status.state` | `str` | 必返 | 状态。取值为 `building`、`ready`、`updating`、`updateFailed`、`error` |
| `result.template.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 状态原因 |
| `result.template.status.reason.message` | `str` | 可缺 | 结果说明 |
| `result.template.status.reason.step` | `str` | 可缺 | 对应步骤 |
| `result.template.status.finished_at` | `str` | 可缺 | 构建完成时间（UTC）。只在就绪、更新失败或首次构建失败且已记录时间时返回（RFC 3339） |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 必返 | 资源标签 |
| `result.template.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `result.template.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `result.template.template_type` | `str` | 必返 | 模板类型，服务省略时按 `default` 读取。取值为 `default`、`layer` |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Template.get_info(team_id=team_id, template_id=template_id)
print(result.template.template_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Template.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `template_id` | `str` | 必填 | 支持更新的二代普通模板 ID。一代、代际不明的普通模板和 Layer 返回 400，仅修改套餐也受此限制 |
| `runtime_config` | `PublicUpdateTemplateRuntimeConfig / None` | 非必填 | 省略的字段保留原值。允许为空的字段传 None 恢复默认值，列表须完整填写 |
| `build_config` | `PublicUpdateTemplateBuildConfig / None` | 非必填 | 省略的字段保留原值。允许为空的字段传 None 恢复默认值，列表须完整填写 |
| `qos` | `'economy' / 'default' / 'performance' / None` | 非必填 | 普通模板套餐。单独传入，None 恢复默认值 |

**出参**　`TemplateUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.template` | `TemplateInfo` | 必返 | 模板信息 |
| `result.template.qos` | `str` | 普通模板必返，Layer 模板省略 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.template.template_id` | `str` | 必返 | 模板 ID |
| `result.template.name` | `str` | 必返 | 名称 |
| `result.template.team_id` | `str` | 必返 | 团队 ID |
| `result.template.team_name` | `str` | 可缺 | 团队名称 |
| `result.template.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.template.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 可缺 | 运行配置 |
| `result.template.runtime_config.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.template.runtime_config.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.template.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量（MB） |
| `result.template.runtime_config.allow_internet_access` | `bool` | 可缺 | 是否允许访问公网 |
| `result.template.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 出站 VPC 配置 |
| `result.template.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表 |
| `result.template.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 访问角色 |
| `result.template.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许入站访问模板所建实例的来源 VPC ID |
| `result.template.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志配置 |
| `result.template.runtime_config.log_config.project` | `str` | 可缺 | 日志项目名 |
| `result.template.runtime_config.log_config.logstore` | `str` | 可缺 | 日志库名 |
| `result.template.runtime_config.sandbox_config` | `PublicTemplateRuntimeConfigInfoSandboxConfig` | 可缺 | 实例配置 |
| `result.template.runtime_config.sandbox_config.generation` | `int` | 可缺 | 实例代际 |
| `result.template.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 构建配置 |
| `result.template.build_config.image` | `str` | 可缺 | 镜像地址 |
| `result.template.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建网络配置 |
| `result.template.build_config.network_config.vpc_id` | `str` | 可缺 | VPC ID |
| `result.template.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID |
| `result.template.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID |
| `result.template.build_config.os_type` | `str` | 可缺 | 操作系统类型 |
| `result.template.build_config.start_command` | `str` | 可缺 | 启动命令 |
| `result.template.build_config.ready_command` | `str` | 可缺 | 就绪检查命令 |
| `result.template.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按顺序执行的构建步骤 |
| `result.template.build_config.steps[].type` | `str` | 可缺 | 步骤类型 |
| `result.template.build_config.steps[].args` | `list[str]` | 可缺 | 步骤参数 |
| `result.template.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端 |
| `result.template.build_config.acr_instance_id` | `str` | 可缺 | ACR 企业版实例 ID |
| `result.template.build_config.copy` | `PublicTemplateBuildConfigInfoCopy` | 可缺 | 镜像复制目标 |
| `result.template.build_config.copy.enabled` | `bool` | 可缺 | 是否启用 |
| `result.template.build_config.copy.image` | `str` | 可缺 | 镜像地址 |
| `result.template.build_config.copy.registry_type` | `str` | 可缺 | 镜像仓库类型 |
| `result.template.build_config.copy.acr_instance_id` | `str` | 可缺 | ACR 企业版实例 ID |
| `result.template.build_config.envd_inject` | `PublicTemplateBuildConfigInfoEnvdInject` | 可缺 | envd 注入设置 |
| `result.template.build_config.envd_inject.enabled` | `bool` | 可缺 | 是否启用 |
| `result.template.created_time` | `str` | 可缺 | 创建时间（RFC 3339） |
| `result.template.status` | `PublicTemplateStatusInfo` | 必返 | 当前状态 |
| `result.template.status.state` | `str` | 必返 | 状态。取值为 `building`、`ready`、`updating`、`updateFailed`、`error` |
| `result.template.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 状态原因 |
| `result.template.status.reason.message` | `str` | 可缺 | 结果说明 |
| `result.template.status.reason.step` | `str` | 可缺 | 对应步骤 |
| `result.template.status.finished_at` | `str` | 可缺 | 构建完成时间（UTC）。只在就绪、更新失败或首次构建失败且已记录时间时返回（RFC 3339） |
| `result.template.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 必返 | 资源标签 |
| `result.template.resource_tags[].tag_key` | `str` | 必返 | 标签键 |
| `result.template.resource_tags[].tag_value` | `str` | 必返 | 标签值 |
| `result.template.template_type` | `str` | 必返 | 模板类型，服务省略时按 `default` 读取。取值为 `default`、`layer` |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Template.update(team_id=team_id, template_id=template_id, qos="default")
print(result.template.template_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Template.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `template_id` | `str` | 必填 | 二代普通模板或 Layer 的 ID。一代或代际不明的普通模板返回 404 |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Template.delete(team_id=team_id, template_id=template_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## Team

### `Team.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | — |
| `description` | `str` | 非必填 | — |
| `resource_group_id` | `str` | 非必填 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 非必填 | — |

**出参**　`TeamCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.team` | `TeamInfo` | 必返 | 团队信息 |
| `result.team.team_id` | `str` | 必返 | 团队 ID |
| `result.team.name` | `str` | 可缺 | 名称 |
| `result.team.user_id` | `str` | 可缺 | 用户 ID |
| `result.team.description` | `str` | 可缺 | 描述 |
| `result.team.created_time` | `str` | 可缺 | 创建时间 |
| `result.team.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称 |
| `result.team.status` | `str` | 可缺 | 当前状态 |
| `result.team.qos` | `str` | 可缺 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.team.read_only` | `bool` | 可缺 | 是否只读 |
| `result.team.plan` | `str` | 可缺 | 套餐 |
| `result.team.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Team.create(name="reports", description="Report jobs")
print(result.team.team_id, result.team.name)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Team.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | — |
| `resource_group_id` | `str` | 非必填 | — |
| `max_results` | `int` | 非必填 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 服务默认 `None`，最少字符 `1` |
| `qos` | `'economy' / 'default' / 'performance'` | 非必填 | — |

**出参**　`CloudPaginator[TeamInfo, TeamPage]`，异步返回 `AsyncCloudPaginator[TeamInfo, TeamPage]`。`pages.next_items()` 返回 `list[TeamInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `TeamPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.teams` | `list[TeamInfo]` | 成功读页时必返 | 本页团队 |
| `item.team_id` | `str` | 可缺 | 团队 ID |
| `item.name` | `str` | 可缺 | 名称 |
| `item.user_id` | `str` | 可缺 | 用户 ID |
| `item.description` | `str` | 可缺 | 描述 |
| `item.created_time` | `str` | 可缺 | 创建时间 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `item.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称 |
| `item.status` | `str` | 可缺 | 当前状态 |
| `item.qos` | `str` | 可缺 | 套餐。取值为 `economy`、`default`、`performance` |
| `item.read_only` | `bool` | 可缺 | 是否只读 |
| `item.plan` | `str` | 可缺 | 套餐 |
| `item.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.total` | `int` | 可缺 | 记录总数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.Team.list(max_results=20)
items = pages.next_items()
print([item.name for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

### `Team.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |

**出参**　`TeamGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.team` | `TeamInfo` | 必返 | 团队信息 |
| `result.team.team_id` | `str` | 必返 | 团队 ID |
| `result.team.name` | `str` | 可缺 | 名称 |
| `result.team.user_id` | `str` | 可缺 | 用户 ID |
| `result.team.description` | `str` | 可缺 | 描述 |
| `result.team.created_time` | `str` | 可缺 | 创建时间 |
| `result.team.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称 |
| `result.team.status` | `str` | 可缺 | 当前状态 |
| `result.team.qos` | `str` | 可缺 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.team.read_only` | `bool` | 可缺 | 是否只读 |
| `result.team.plan` | `str` | 可缺 | 套餐 |
| `result.team.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Team.get_info(team_id=team_id)
print(result.team.team_id, result.team.name)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Team.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |
| `description` | `str` | 非必填 | — |
| `name` | `str` | 非必填 | — |
| `resource_group_id` | `str` | 非必填 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 非必填 | — |

**出参**　`TeamUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.team` | `TeamInfo` | 必返 | 团队信息 |
| `result.team.team_id` | `str` | 必返 | 团队 ID |
| `result.team.name` | `str` | 可缺 | 名称 |
| `result.team.user_id` | `str` | 可缺 | 用户 ID |
| `result.team.description` | `str` | 可缺 | 描述 |
| `result.team.created_time` | `str` | 可缺 | 创建时间 |
| `result.team.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.team.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称 |
| `result.team.status` | `str` | 可缺 | 当前状态 |
| `result.team.qos` | `str` | 可缺 | 套餐。取值为 `economy`、`default`、`performance` |
| `result.team.read_only` | `bool` | 可缺 | 是否只读 |
| `result.team.plan` | `str` | 可缺 | 套餐 |
| `result.team.last_modified_time` | `str` | 可缺 | 最后修改时间 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Team.update(team_id=team_id, description="Daily report jobs")
print(result.team.team_id, result.team.name)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Team.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Team.delete(team_id=team_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## ApiKey

### `ApiKey.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 非必填 | — |
| `expire_time` | `str` | 非必填 | — |
| `ip_whitelist` | `list[IPConfig]` | 非必填 | — |
| `ip_blacklist` | `list[IPConfig]` | 非必填 | — |
| `allowed_vpcs` | `list[str] / None` | 非必填 | 省略、传 None 或 [] 均允许从任意 VPC 使用 |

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

### `ApiKey.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 非必填 | — |
| `status` | `str` | 非必填 | — |
| `max_results` | `int` | 非必填 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 服务默认 `None` |
| `resource_group_id` | `str` | 非必填 | — |
| `user_id` | `str` | 非必填 | — |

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

### `ApiKey.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |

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

### `ApiKey.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |
| `name` | `str` | 非必填 | — |
| `status` | `str` | 非必填 | — |
| `expire_time` | `str` | 非必填 | — |
| `ip_whitelist` | `list[IPConfig] / None` | 非必填 | 与黑名单不能同时非空。传列表时，未填或为 None 的黑名单会清空 |
| `ip_blacklist` | `list[IPConfig] / None` | 非必填 | 传列表时，未填或为 None 的白名单会清空。两份名单都未传列表时保留原值 |
| `allowed_vpcs` | `list[str] / None` | 非必填 | 省略或传 None 保留，[] 清空 |
| `empty_body` | `bool` | 非必填 | 单独传 True 清空全部 IP 和 VPC 来源限制 |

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

### `ApiKey.reset`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |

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

### `ApiKey.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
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

## Quota

### `Quota.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `max_results` | `int` | 非必填 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 服务默认 `None` |

**出参**　`CloudPaginator[QuotaInfo, QuotaPage]`，异步返回 `AsyncCloudPaginator[QuotaInfo, QuotaPage]`。`pages.next_items()` 返回 `list[QuotaInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `QuotaPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.quotas` | `list[QuotaInfo]` | 成功读页时必返 | 本页配额 |
| `item.tag_value` | `str` | 可缺 | 标签值 |
| `item.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `item.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `item.instance_count` | `int` | 可缺 | 实例数 |
| `item.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟扩容的 vCPU 配额 |
| `item.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数 |
| `item.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数 |
| `item.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数 |
| `item.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.Quota.list(max_results=20)
items = pages.next_items()
print([item.tag_value for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

### `Quota.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |

**出参**　`QuotaGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota` | `QuotaInfo` | 必返 | 配置的配额 |
| `result.quota.tag_value` | `str` | 可缺 | 标签值 |
| `result.quota.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.quota.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.quota.instance_count` | `int` | 可缺 | 实例数 |
| `result.quota.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟扩容的 vCPU 配额 |
| `result.quota.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数 |
| `result.quota.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数 |
| `result.quota.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数 |
| `result.quota.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数 |
| `result.usage` | `QuotaUsageInfo` | 必返 | 当前已使用的配额 |
| `result.usage.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.usage.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.usage.instance_count` | `int` | 可缺 | 实例数 |
| `result.usage.scaling_cpu_per_minute` | `int` 或 `float` | 可缺 | 团队独占 CPU 创建额度中已消耗、尚未回补的核数 |
| `result.usage.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数 |
| `result.usage.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数 |
| `result.usage.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数 |
| `result.usage.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Quota.get_info(team_id=team_id)
print(result.quota.cpu)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Quota.update`

**入参**　至少传一项配额。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `cpu` | `int 或 float` | 非必填 | 单位 vCPU。与 memory_size 同时传 -1 可清除两项配额。≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int` | 非必填 | 单位 MB。≥ `-1`，格式 `int32` |
| `instance_count` | `int` | 非必填 | 格式 `int32` |
| `scaling_cpu_per_minute` | `int / None` | 非必填 | 每分钟可新增的 vCPU 核数。0 禁止增加，-1 使用账号共享额度，省略或传 None 保留。格式 `int64` |
| `create_snapshot_concurrency` | `int` | 非必填 | 格式 `int32` |
| `pause_concurrency` | `int` | 非必填 | 格式 `int32` |
| `resume_concurrency` | `int` | 非必填 | 格式 `int32` |
| `create_sandbox_concurrency` | `int` | 非必填 | 格式 `int32` |

**出参**　`QuotaUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.quota` | `QuotaInfo` | 必返 | 配置的配额 |
| `result.quota.tag_value` | `str` | 可缺 | 标签值 |
| `result.quota.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.quota.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.quota.instance_count` | `int` | 可缺 | 实例数 |
| `result.quota.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟扩容的 vCPU 配额 |
| `result.quota.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数 |
| `result.quota.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数 |
| `result.quota.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数 |
| `result.quota.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数 |
| `result.usage` | `QuotaUsageInfo` | 必返 | 当前已使用的配额 |
| `result.usage.cpu` | `int` 或 `float` | 可缺 | CPU 核数（vCPU） |
| `result.usage.memory_size` | `int` | 可缺 | 内存容量（MB） |
| `result.usage.instance_count` | `int` | 可缺 | 实例数 |
| `result.usage.scaling_cpu_per_minute` | `int` 或 `float` | 可缺 | 团队独占 CPU 创建额度中已消耗、尚未回补的核数 |
| `result.usage.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数 |
| `result.usage.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数 |
| `result.usage.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数 |
| `result.usage.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Quota.update(team_id=team_id, cpu=cpu_limit, memory_size=memory_limit_mb)
print(result.quota.cpu)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Quota.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Quota.delete(team_id=team_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## Volume

### `Volume.create`

**入参**　四种存储配置任选一项。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `oss_volume_config` | `OSSVolumeConfig` | 非必填 | — |
| `role` | `str` | 非必填 | OSS、Agentic Bucket 或 AgenticFS 使用的角色 ARN |
| `vpc_config` | `dict` | 非必填 | AgenticFS 或 JuiceFS 使用的 VPC 配置 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 非必填 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 非必填 | — |
| `agentic_fs_volume_config` | `dict` | 非必填 | — |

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

### `Volume.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `name` | `str` | 非必填 | — |
| `status` | `'CREATING' / 'AVAILABLE' / 'ERROR' / 'DELETING'` | 非必填 | — |
| `resource_group_id` | `str` | 非必填 | — |
| `user_id` | `str` | 非必填 | — |
| `max_results` | `int` | 非必填 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 服务默认 `None` |
| `storage_class` | `'OSS' / 'AGENTIC_BUCKET' / 'AGENTIC_FS' / 'JUICE_FS'` | 非必填 | — |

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

### `Volume.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `str` | 必填 | — |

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

### `Volume.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `str` | 必填 | 状态为 AVAILABLE 或 ERROR 的卷 ID |
| `oss_volume_config` | `OSSVolumeConfig` | 非必填 | — |
| `role` | `str / None` | 非必填 | 省略保留，None 清除 |
| `vpc_config` | `dict / None` | 非必填 | 省略保留，None 清除。传字典时填写完整配置 |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 非必填 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 非必填 | — |
| `agentic_fs_volume_config` | `dict` | 非必填 | — |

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

### `Volume.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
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

## Snapshot

### `Snapshot.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `client_token` | `str` | 非必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 该团队中创建来源明确为 `pop` 的实例 ID。可见实例若来源为 `e2b`、缺失或未知，服务返回 403 |
| `snapshot_retention` | `int` | 非必填 | 快照保留秒数，省略时使用地域默认值。格式 `int64` |
| `name` | `str` | 非必填 | — |
| `resource_tags` | `list[dict]` | 非必填 | — |

**出参**　`SnapshotCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.snapshot` | `SnapshotInfo` | 必返 | 快照信息 |
| `result.snapshot.snapshot_id` | `str` | 必返 | 快照 ID |
| `result.snapshot.name` | `str` | 可缺 | 名称 |
| `result.snapshot.tag` | `str` | 可缺 | 快照标签 |
| `result.snapshot.team_id` | `str` | 可缺 | 团队 ID |
| `result.snapshot.team_name` | `str` | 可缺 | 团队名称 |
| `result.snapshot.user_id` | `str` | 可缺 | 用户 ID |
| `result.snapshot.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.snapshot.status` | `str` | 可缺 | 当前状态 |
| `result.snapshot.cpu_count` | `int` 或 `float` | 可缺 | 快照的 CPU 核数 |
| `result.snapshot.memory_mb` | `int` | 可缺 | 创建快照时的内存规格 |
| `result.snapshot.source_sandbox_id` | `str` | 可缺 | 源实例 ID |
| `result.snapshot.created_time` | `str` | 可缺 | 创建时间 |
| `result.snapshot.expired_time` | `str` | 可缺 | 到期时间 |
| `result.snapshot.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 资源标签 |
| `result.snapshot.resource_tags[].tag_key` | `str` | 可缺 | 标签键 |
| `result.snapshot.resource_tags[].tag_value` | `str` | 可缺 | 标签值 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Snapshot.create(team_id=team_id, sandbox_id=sandbox_id, name="reports-before-update")
print(result.snapshot.snapshot_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Snapshot.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 非必填 | — |
| `name` | `str` | 非必填 | — |
| `resource_group_id` | `str` | 非必填 | — |
| `max_results` | `int` | 非必填 | 服务默认 `20`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 服务默认 `None` |
| `resource_tags` | `list[dict]` | 非必填 | — |
| `resource_tags[].tag_key` | `str` | 非必填 | — |
| `resource_tags[].tag_value` | `str` | 非必填 | — |

**出参**　`CloudPaginator[SnapshotInfo, SnapshotPage]`，异步返回 `AsyncCloudPaginator[SnapshotInfo, SnapshotPage]`。`pages.next_items()` 返回 `list[SnapshotInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `SnapshotPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `pages.query` | `dict` | 必返 | 原始查询的副本，保存 Team、已传的业务筛选、页大小和初始游标。修改副本不会改变下一页查询 |
| `pages.limit` | `int` | 可缺 | 调用时指定的 max_results，省略时为 UNSET |
| `pages.name` | `str` | 可缺 | 调用时指定的快照名称，省略时为 UNSET |
| `pages.sandbox_id` | `str` | 可缺 | 调用时指定的源实例 ID，省略时为 UNSET |
| `page.snapshots` | `list[SnapshotInfo]` | 成功读页时必返 | 本页快照 |
| `item.snapshot_id` | `str` | 必返 | 快照 ID |
| `item.name` | `str` | 可缺 | 名称 |
| `item.tag` | `str` | 可缺 | 快照标签 |
| `item.team_id` | `str` | 可缺 | 团队 ID |
| `item.team_name` | `str` | 可缺 | 团队名称 |
| `item.user_id` | `str` | 可缺 | 用户 ID |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `item.status` | `str` | 可缺 | 当前状态 |
| `item.cpu_count` | `int` 或 `float` | 可缺 | 快照的 CPU 核数 |
| `item.memory_mb` | `int` | 可缺 | 创建快照时的内存规格 |
| `item.source_sandbox_id` | `str` | 可缺 | 源实例 ID |
| `item.created_time` | `str` | 可缺 | 创建时间 |
| `item.expired_time` | `str` | 可缺 | 到期时间 |
| `item.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 资源标签 |
| `item.resource_tags[].tag_key` | `str` | 可缺 | 标签键 |
| `item.resource_tags[].tag_value` | `str` | 可缺 | 标签值 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.total_count` | `int` | 可缺 | 匹配记录总数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.Snapshot.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.snapshot_id for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

### `Snapshot.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `snapshot_id` | `str` | 必填 | — |

**出参**　`SnapshotGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.snapshot` | `SnapshotInfo` | 必返 | 快照信息 |
| `result.snapshot.snapshot_id` | `str` | 必返 | 快照 ID |
| `result.snapshot.name` | `str` | 可缺 | 名称 |
| `result.snapshot.tag` | `str` | 可缺 | 快照标签 |
| `result.snapshot.team_id` | `str` | 可缺 | 团队 ID |
| `result.snapshot.team_name` | `str` | 可缺 | 团队名称 |
| `result.snapshot.user_id` | `str` | 可缺 | 用户 ID |
| `result.snapshot.resource_group_id` | `str` | 可缺 | 资源组 ID |
| `result.snapshot.status` | `str` | 可缺 | 当前状态 |
| `result.snapshot.cpu_count` | `int` 或 `float` | 可缺 | 快照的 CPU 核数 |
| `result.snapshot.memory_mb` | `int` | 可缺 | 创建快照时的内存规格 |
| `result.snapshot.source_sandbox_id` | `str` | 可缺 | 源实例 ID |
| `result.snapshot.created_time` | `str` | 可缺 | 创建时间 |
| `result.snapshot.expired_time` | `str` | 可缺 | 到期时间 |
| `result.snapshot.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 资源标签 |
| `result.snapshot.resource_tags[].tag_key` | `str` | 可缺 | 标签键 |
| `result.snapshot.resource_tags[].tag_value` | `str` | 可缺 | 标签值 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Snapshot.get_info(team_id=team_id, snapshot_id=snapshot_id)
print(result.snapshot.snapshot_id)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

### `Snapshot.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 最少字符 `1` |
| `snapshot_id` | `str` | 必填 | — |

**出参**　`OperationSuccessResult`。可用 `result.code` 或 `result["code"]` 读取，同样适用于 `message`、`request_id`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` | 必返 | 结果码 |
| `result.message` | `str` | 必返 | 结果说明 |
| `result.request_id` | `str` | 必返 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 必返 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.Snapshot.delete(team_id=team_id, snapshot_id=snapshot_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## CustomDomain

这五个方法通过所选地域的 Sandbox/2026-08-20 接口管理域名，使用客户端配置的 RAM 身份。以下 Python 示例使用新加坡（`ap-southeast-1`），域名、描述、证书名称和请求 ID 均已脱敏。异步调用使用 `client.AsyncCustomDomain` 并等待各方法的结果。异步列表先调用 `list()` 取得分页器，再用 `await pages.next_items()` 取页。

### `CustomDomain.create`

**入参**　在 DNS 服务中为控制域名（如 `api.sandbox.example.com`）和通配域名（如 `*.sandbox.example.com`）分别设置平台为本账号和地域提供的 CNAME。证书须覆盖通配域名。创建时传入通配域名、非空证书名称、PEM 完整证书链，以及匹配的未加密 RSA 私钥。省略 `tls_config` 可使用平台的 TLS 设置。[自定义域名配置](https://help.aliyun.com/zh/agent-sandbox/custom-domain-name)

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 非必填 | 自定义域名。 |
| `description` | `str` | 非必填 | 自定义域名的描述信息。 |
| `cert_config` | `RegionalCertConfigOptions` | 非必填 | 域名使用的 HTTPS 证书配置。 |
| `tls_config` | `RegionalTLSConfigOptions` | 非必填 | 域名使用的 TLS 协议配置。 |

**出参**　`CustomDomainCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.domain_name` | `str` | 可缺 | 自定义域名。 |
| `result.description` | `str` | 可缺 | 自定义域名的描述 |
| `result.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `result.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `result.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `result.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `result.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `result.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `result.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `result.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
from pathlib import Path

domain_name = "*.sandbox.example.com"
description = "sandbox-entry"
result = client.CustomDomain.create(
    domain_name=domain_name,
    description=description,
    cert_config={
        "cert_name": description,
        "certificate": Path("fullchain.pem").read_text(encoding="ascii"),
        "private_key": Path("private-key.pem").read_text(encoding="ascii"),
    },
)
print(result.domain_name, result.description)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
api.sandbox.example.com sandbox-entry
200 <请求 ID>
```

创建回执中的域名是控制域名。如需自定义 TLS，请在 `tls_config` 中填写该地域支持的 TLS 协议版本和加密套件组合。

### `CustomDomain.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `max_results` | `int` | 非必填 | 每页最多返回的记录数。。格式 `int32` |
| `next_token` | `str` | 非必填 | 下一页分页标记，供后续查询使用。 |
| `page_number` | `int` | 非必填 | 数字分页的页号，从 1 开始。 |
| `page_size` | `int` | 非必填 | 数字分页的每页条数。 |

**出参**　`CloudPaginator[RegionalCustomDomainRespInfo, CustomDomainPage]`，异步返回 `AsyncCloudPaginator[RegionalCustomDomainRespInfo, CustomDomainPage]`。`pages.next_items()` 返回 `list[RegionalCustomDomainRespInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `CustomDomainPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.custom_domains` | `list[RegionalCustomDomainRespInfo]` | 成功读页时必返 | 自定义域名。 |
| `item.domain_name` | `str` | 可缺 | 自定义域名。 |
| `item.description` | `str` | 可缺 | 自定义域名的描述 |
| `item.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `item.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `item.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `item.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `item.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `item.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `item.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `item.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `item.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `item.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `page.total` | `int` | 可缺 | 匹配查询的域名总数 |
| `page.has_more` | `bool` | 可缺 | 是否有下一页 |
| `page.next_offset` | `int` | 可缺 | 下一页偏移量 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.page_number` | `int` | 可缺 | 本次返回的数字页号。 |
| `page.page_size` | `int` | 可缺 | 本次返回的数字页长。 |
| `page.success` | `bool` | 可缺 | 服务返回的操作结果。 |
| `page.http_status_code` | `int` | 可缺 | 服务正文记录的 HTTP 状态码。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.CustomDomain.list(page_number=1, page_size=20)
items = pages.next_items()
print([item.domain_name for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。


**实际输出**

```text
['api.sandbox.example.com']
200 <请求 ID>
```

在杭州读取空列表时，同步和异步调用的第一页均返回 HTTP 200、0 个域名和非空请求 ID。

### `CustomDomain.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | 自定义域名 |

**出参**　`CustomDomainGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.domain_name` | `str` | 可缺 | 自定义域名。 |
| `result.description` | `str` | 可缺 | 自定义域名的描述 |
| `result.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `result.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `result.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `result.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `result.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `result.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `result.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `result.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.CustomDomain.get_info(domain_name=domain_name)
print(result.domain_name, result.description)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
api.sandbox.example.com sandbox-entry
200 <请求 ID>
```

新加坡可用 `*.sandbox.example.com` 或创建回执中的 `api.sandbox.example.com` 查询同一条绑定。对裸域名 `sandbox.example.com` 的查询返回 HTTP 404（`NotFound`）。在杭州查询未注册的域名，同步和异步调用也都收到 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。

### `CustomDomain.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | 域名。 |
| `description` | `str` | 非必填 | 自定义域名的新描述信息。 |
| `cert_config` | `RegionalCertConfigOptions` | 非必填 | 域名使用的新 HTTPS 证书配置。传入后整体覆盖原有配置。 |
| `tls_config` | `RegionalTLSConfigOptions` | 非必填 | 域名使用的新 TLS 协议配置。传入后整体覆盖原有配置。 |

**出参**　`CustomDomainUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.domain_name` | `str` | 可缺 | 自定义域名。 |
| `result.description` | `str` | 可缺 | 自定义域名的描述 |
| `result.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `result.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `result.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `result.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `result.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `result.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `result.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `result.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.CustomDomain.update(
    domain_name=domain_name,
    description="sandbox-entry-updated",
)
print(result.domain_name, result.description)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
api.sandbox.example.com sandbox-entry-updated
200 <请求 ID>
```

再次调用 `get_info` 可读到新描述。

### `CustomDomain.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | 要删除的域名。 |

**出参**　`CustomDomainDeleteResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.message` | `str` | 可缺 | 结果说明 |
| `result.code` | `str` | 可缺 | 结果码 |
| `result.request_id` | `str` | 可缺 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.CustomDomain.delete(domain_name=domain_name)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。


**实际输出**

```text
200 <请求 ID>
```

删除后再次调用 `get_info` 返回 HTTP 404（`NotFound`），列表中也查不到原绑定。

## ResourceGroup

### `ResourceGroup.change`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `resource_type` | `str` | 必填 | 资源类型 |
| `resource_id` | `str` | 必填 | 资源 ID |
| `new_resource_group_id` | `str` | 必填 | 新资源组Id |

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

## Metrics

### `Metrics.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 按 Team 查询时填写。省略时查询当前账号。账号配额和 Team 配额须分别查询。 |
| `template_id` | `str` | 非必填 | 要查询的模板 ID。请同时填写模板所属的 teamID。 |
| `sandbox_plan` | `str` | 非必填 | 按沙箱版本查询沙箱数量。仅适用于 sandboxCount，可选 eco、std、pro、ent。 |
| `group_by` | `list[str]` | 非必填 | 例如，按 teamID 分组可分别查看各 Team 的指标。可组合最多 4 个不同的分组键，可用键因指标而异。不填时返回查询范围的整体结果。 |
| `metric_names` | `list[str]` | 必填 | 每次请求指定 1～16 个不同的指标名称。可选指标及适用范围见监控指标目录。 |
| `sandbox_id` | `str` | 非必填 | 要查询的沙箱 ID。请同时填写所属的 teamID 和 templateID，并选择支持按沙箱查询的指标。 |
| `period` | `int` | 必填 | 单点和时序查询均须填写。时序查询中表示相邻数据点的间隔，单位为秒。可选值为 60、300、900、1800、3600、86400。。格式 `int32` |
| `time` | `str` | 非必填 | 单点查询的时刻，填写当前或过去的 UTC 时间，精确到秒。省略 time、startTime 和 endTime 时，查询当前时刻。 |
| `start_time` | `str` | 非必填 | 时序查询的开始时间，包含此时刻。请按示例填写 UTC 时间，精确到秒，并同时填写 endTime。 |
| `end_time` | `str` | 非必填 | 时序查询的结束时间，区间不含此时刻。使用 UTC 整秒时间，须晚于 startTime。一次最多查询 7 天。区间须包含至少一个按 period 对齐的时间点，且这些时间点不能晚于当前时间。 |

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
result = client.Metrics.get_info(team_id=team_id, metric_names=["cpuUsedCores"], period=60)
print(len(result.metric_data.results))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。


**实际输出**

在杭州按一个 Team 查询 `cpuUsedCores`、设置 60 秒周期时，同步和异步调用均返回 HTTP 200，包含 1 个指标结果，请求 ID 有值。

## ResourceUsage

### `ResourceUsage.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 非必填 | 按 Team 查询时填写。省略时查询当前账号。 |
| `template_id` | `str` | 非必填 | 要查询的模板 ID。请同时填写模板所属的 teamID。 |
| `snapshot_id` | `str` | 非必填 | 指定要查询历史用量的快照 ID。 |
| `sandbox_plan` | `str` | 非必填 | 要查询的沙箱版本，可选 eco、std、pro、ent。 |
| `group_by` | `list[str]` | 非必填 | 可按 teamID、templateID、snapshotID、sandboxPlan 的任意组合分组，各键只填一次。不填时按整个查询范围汇总。按 snapshotID 分组时，仅返回关联到快照的用量。 |
| `usage_names` | `list[str]` | 必填 | 每次请求指定 1～8 个不同的用量项名称。可选用量项见资源用量指标目录。 |
| `start_time` | `str` | 必填 | 查询的开始时间，包含此时刻。请填写 UTC 整点，例如 00:00 UTC。 |
| `end_time` | `str` | 必填 | 查询的结束时间，区间不含此时刻。请填写 UTC 整点，最晚可填当前小时的起点。一次可查询最多 7 天，结束时间须晚于开始时间。 |
| `granularity` | `str` | 必填 | 选 All 可查看整个查询区间的累计用量。选 Hour 按小时查看。选 Day 从 startTime 起每 24 小时汇总，最后一段可不足 24 小时。 |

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
result = client.ResourceUsage.get_info(team_id=team_id, usage_names=["activeVCPU"], start_time=start_time, end_time=end_time, granularity="Hour")
print(len(result.resource_usage.groups))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。


**实际输出**

在杭州按一个 Team 查询最近两个已结束的 UTC 整点小时，指定 `activeVCPU` 和 `Hour` 时，同步和异步调用均返回 HTTP 200。该时段有 0 个用量分组，请求 ID 有值。

## 嵌套输入字段

表中“必填”表示使用这项配置时需要提供该字段。

### `AgenticBucketVolumeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `agentic_bucket` | `str` | 必填 | — |
| `bucket_name` | `str` | 必填 | — |
| `bucket_path` | `str` | 非必填 | — |
| `endpoint` | `str` | 必填 | — |
| `read_only` | `bool` | 非必填 | — |

### `AllocateL4EndpointRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `internal_port` | `int` | 必填 | ≥ `1`，≤ `65535`，格式 `int32` |
| `protocol` | `str` | 非必填 | 服务默认 `tcp` |

### `ConnectSandboxRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `timeout` | `int` | 非必填 | 服务默认 `300`，≥ `1`，≤ `604740` |
| `memory` | `bool` | 非必填 | 服务默认 `True` |

### `CreateApiKeyInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | — |
| `expire_time` | `str` | 非必填 | — |
| `ip_whitelist` | `list[IPConfig]` | 非必填 | — |
| `ip_blacklist` | `list[IPConfig]` | 非必填 | — |
| `allowed_vpcs` | `list[str] / None` | 非必填 | — |

### `CreateDefaultTemplateInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `client_token` | `str` | 非必填 | 最少字符 `1` |
| `name` | `str` | 必填 | 最少字符 `1` |
| `runtime_config` | `CreateTemplateRuntimeConfig` | 非必填 | — |
| `build_config` | `CreateTemplateBuildConfig` | 必填 | — |
| `resource_tags` | `list[dict]` | 非必填 | — |
| `resource_tags[].tag_key` | `str` | 非必填 | — |
| `resource_tags[].tag_value` | `str` | 非必填 | — |
| `template_type` | `'default'` | 非必填 | 服务默认 `default` |

### `CreateIAM`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `managed_identity` | `ManagedIdentity` | 非必填 | — |

### `CreateLayerTemplateBuildConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `image` | `str` | 必填 | 正则 `\S` |
| `registry_config` | `dict` | 非必填 | — |
| `registry_config.auth_config` | `dict` | 非必填 | — |
| `registry_config.auth_config.user_name` | `str` | 非必填 | — |
| `registry_config.auth_config.password` | `str` | 非必填 | — |
| `vpc_config` | `dict` | 非必填 | — |
| `vpc_config.vpc_id` | `str` | 必填 | 正则 `\S` |
| `vpc_config.v_switch_id` | `str` | 必填 | 正则 `\S` |
| `vpc_config.security_group_id` | `str` | 必填 | 正则 `\S` |

镜像仓库需要认证时，在 `registry_config["auth_config"]` 中同时填写 `user_name` 和 `password`。其他情况下可省略或传空字典。

### `CreateLayerTemplateInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `client_token` | `str` | 非必填 | 最少字符 `1` |
| `name` | `str` | 必填 | 正则 `\S` |
| `template_type` | `'layer'` | 必填 | — |
| `build_config` | `CreateLayerTemplateBuildConfig` | 必填 | — |
| `runtime_config` | `None` | 非必填 | — |
| `qos` | `None` | 非必填 | — |
| `resource_tags` | `list[dict]` | 非必填 | — |
| `resource_tags[].tag_key` | `str` | 非必填 | — |
| `resource_tags[].tag_value` | `str` | 非必填 | — |

### `CreateNetwork`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `allow_internet_access` | `bool` | 非必填 | 服务默认 `True` |
| `allow_public_traffic` | `bool` | 非必填 | — |
| `allow_out` | `list[str]` | 非必填 | — |
| `deny_out` | `list[str]` | 非必填 | — |
| `mask_request_host` | `str` | 非必填 | — |
| `rules` | `NetworkRules` | 非必填 | — |

### `CreateSandboxRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `client_token` | `str` | 非必填 | 最少字符 `1` |
| `template_id` | `str` | 非必填 | 最少字符 `1` |
| `template_name` | `str` | 非必填 | 最少字符 `1` |
| `snapshot_id` | `str` | 非必填 | 格式 `uuid` |
| `snapshot_name` | `str` | 非必填 | 最少字符 `1` |
| `timeout` | `int` | 非必填 | ≥ `0`，≤ `604800`，格式 `int32` |
| `on_timeout` | `LifecycleOnTimeout` | 非必填 | 服务默认 `kill` |
| `auto_resume` | `bool` | 非必填 | 服务默认 `False` |
| `idle_timeout` | `int` | 非必填 | ≥ `1`，格式 `int64` |
| `paused_retention` | `int` | 非必填 | 格式 `int64` |
| `metadata` | `dict[str, str]` | 非必填 | — |
| `env_vars` | `dict[str, str]` | 非必填，仅输入 | — |
| `resource_tags` | `list[Tag]` | 非必填 | — |
| `network` | `CreateNetwork` | 非必填 | — |
| `iam` | `CreateIAM` | 非必填 | — |
| `ingress_vpc_config` | `VPCConfig` | 非必填 | — |
| `egress_vpc_config` | `VPCConfig` | 非必填 | — |
| `volume_mounts` | `VolumeMounts` | 非必填 | — |
| `sandbox_id` | `str` | 非必填 | 最少字符 `1` |
| `layer_template_mounts` | `list[LayerTemplateMount]` | 非必填 | — |

### `CreateSnapshotInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `client_token` | `str` | 非必填 | 最少字符 `1` |
| `sandbox_id` | `str` | 必填 | — |
| `snapshot_retention` | `int` | 非必填 | 格式 `int64` |
| `name` | `str` | 非必填 | — |
| `resource_tags` | `list[dict]` | 非必填 | — |
| `resource_tags[].tag_key` | `str` | 非必填 | — |
| `resource_tags[].tag_value` | `str` | 非必填 | — |

### `CreateTeamInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | — |
| `description` | `str` | 非必填 | — |
| `resource_group_id` | `str` | 非必填 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 非必填 | — |

### `CreateTemplateBuildConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `image` | `str` | 必填 | 最少字符 `1` |
| `vpc_config` | `CreateTemplateBuildNetworkConfig` | 非必填 | — |
| `registry_config` | `CreateTemplateRegistryConfig` | 非必填 | — |
| `os_type` | `str` | 非必填 | — |
| `start_command` | `str` | 非必填 | — |
| `ready_command` | `str` | 非必填 | — |
| `steps` | `list[TemplateBuildStep]` | 非必填 | — |
| `install_storage_clients` | `bool` | 非必填 | — |

### `CreateTemplateBuildNetworkConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str` | 非必填 | — |
| `v_switch_id` | `str` | 非必填 | — |
| `security_group_id` | `str` | 非必填 | — |

### `CreateTemplateInput`

`CreateDefaultTemplateInput / CreateLayerTemplateInput`。

### `CreateTemplateLogConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `project` | `str` | 非必填 | — |
| `logstore` | `str` | 非必填 | — |

### `CreateTemplateRegistryAuthConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `user_name` | `str` | 非必填 | — |
| `password` | `str` | 非必填 | — |

### `CreateTemplateRegistryCertConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `insecure` | `bool` | 非必填 | — |

### `CreateTemplateRegistryConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `auth_config` | `CreateTemplateRegistryAuthConfig` | 非必填 | — |
| `cert_config` | `CreateTemplateRegistryCertConfig` | 非必填 | — |

### `CreateTemplateRuntimeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `cpu` | `int 或 float` | 非必填 | ≥ `1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int` | 非必填 | ≥ `1`，格式 `int32` |
| `disk_size` | `int` | 非必填 | ≥ `1`，格式 `int32` |
| `allow_internet_access` | `bool` | 非必填 | — |
| `egress_vpc_config` | `CreateTemplateVPCConfig` | 非必填 | — |
| `allowed_vpcs` | `list[str] / None` | 非必填 | — |
| `log_config` | `CreateTemplateLogConfig` | 非必填 | — |

### `CreateTemplateVPCConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str` | 非必填 | — |
| `security_group_id` | `str` | 非必填 | — |
| `v_switch_ids` | `list[str]` | 非必填 | — |
| `role` | `str` | 非必填 | — |

### `CreateVolumeInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `oss_volume_config` | `OSSVolumeConfig` | 非必填 | — |
| `role` | `str` | 非必填 | — |
| `vpc_config` | `dict` | 非必填 | — |
| `vpc_config.vpc_id` | `str` | 必填 | — |
| `vpc_config.security_group_id` | `str` | 必填 | — |
| `vpc_config.v_switch_ids` | `list[str]` | 必填 | 最少项 `1` |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 非必填 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 非必填 | — |
| `agentic_fs_volume_config` | `dict` | 非必填 | — |
| `agentic_fs_volume_config.server_addr` | `str` | 必填 | — |
| `agentic_fs_volume_config.user_id` | `int` | 非必填 | 格式 `int32` |
| `agentic_fs_volume_config.group_id` | `int` | 非必填 | 格式 `int32` |

### `HTTPHeaderRule`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `transform` | `HTTPHeaderTransform` | 必填 | — |

### `HTTPHeaderTransform`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `tls_skip_verify` | `bool` | 非必填 | 服务默认 `False` |
| `headers` | `dict[str, str]` | 非必填，仅输入 | 最多字段 `20`，每个字典值最多字符 `2048` |
| `header_value_replacements` | `list[HeaderValueReplacement]` | 非必填，仅输入 | 最多项 `16` |

### `HeaderValueReplacement`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `placeholder` | `str` | 必填 | 最少字符 `8`，最多字符 `128` |
| `value` | `str` | 必填，仅输入 | — |

### `IPConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `ip_address` | `str` | 非必填 | — |
| `description` | `str` | 非必填 | — |

### `JuiceFSVolumeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | — |
| `base_url` | `str` | 必填 | — |
| `remote_dir` | `str` | 非必填 | — |
| `token` | `str` | 必填，仅输入 | — |
| `args` | `list[str]` | 非必填 | — |

### `LayerTemplateMount`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `mount_dir` | `str` | 必填 | 正则 `^/` |
| `layer_templates` | `list[LayerTemplateRef]` | 必填 | 最少项 `1`，最多项 `1` |

### `LayerTemplateRef`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `layer_template_id` | `str` | 必填 | 最少字符 `1` |

### `LifecycleOnTimeout`

`'kill' / 'pause' / 'pause_filesystem'`。

### `ManagedIdentity`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最少字符 `1` |
| `session_policy` | `dict` | 非必填 | — |
| `role_domains` | `list[str]` | 非必填 | — |
| `fail_strategy` | `'block' / 'allow'` | 非必填 | — |
| `oauth` | `OAuthConfiguration` | 非必填 | — |

### `NetworkRules`

`dict[str, list[HTTPHeaderRule]]`。每个字典值最多项 `1`

### `OAuthConfiguration`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `m2m` | `list[OAuthProvider]` | 非必填 | — |
| `user_federation` | `list[OAuthProvider]` | 非必填 | — |
| `user_assertion_ref` | `str` | 非必填 | 最少字符 `1` |
| `user_id` | `str` | 非必填 | 最少字符 `1` |
| `authorization_state` | `str` | 非必填 | 最少字符 `1` |
| `callback_url` | `str` | 非必填 | 格式 `uri` |

`user_assertion_ref` 和 `user_id` 最多填一项。`authorization_state` 和 `callback_url` 需同时填写，后者使用 URI。

### `OAuthProvider`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `provider` | `str` | 必填 | 最少字符 `1` |
| `scopes` | `list[str]` | 非必填 | 每项最少字符 `1` |
| `credential_ref` | `str` | 非必填 | 最少字符 `1` |
| `custom_parameters` | `dict` | 非必填 | — |

### `OSSVolumeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `bucket_name` | `str` | 必填 | — |
| `bucket_path` | `str` | 非必填 | — |
| `endpoint` | `str` | 必填 | — |
| `read_only` | `bool` | 非必填 | — |

### `PauseSandboxRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `memory` | `bool` | 非必填 | 服务默认 `True` |

### `PublicUpdateTemplateBuildConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `image` | `str / None` | 非必填 | — |
| `network_config` | `PublicUpdateTemplateBuildNetworkConfig / None` | 非必填 | — |
| `registry_config` | `PublicUpdateTemplateRegistryConfig / None` | 非必填 | — |
| `start_command` | `str / None` | 非必填 | — |
| `ready_command` | `str / None` | 非必填 | — |
| `steps` | `list[TemplateBuildStep] / None` | 非必填 | — |
| `install_storage_clients` | `bool / None` | 非必填 | — |

### `PublicUpdateTemplateBuildNetworkConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str / None` | 非必填 | — |
| `v_switch_id` | `str / None` | 非必填 | — |
| `security_group_id` | `str / None` | 非必填 | — |

### `PublicUpdateTemplateInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `runtime_config` | `PublicUpdateTemplateRuntimeConfig / None` | 非必填 | — |
| `build_config` | `PublicUpdateTemplateBuildConfig / None` | 非必填 | — |
| `qos` | `'economy' / 'default' / 'performance' / None` | 非必填 | — |

### `PublicUpdateTemplateLogConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `project` | `str / None` | 非必填 | — |
| `logstore` | `str / None` | 非必填 | — |

### `PublicUpdateTemplateRegistryAuthConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `user_name` | `str / None` | 非必填 | — |
| `password` | `str / None` | 非必填 | — |

### `PublicUpdateTemplateRegistryCertConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `insecure` | `bool / None` | 非必填 | — |

### `PublicUpdateTemplateRegistryConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `auth_config` | `PublicUpdateTemplateRegistryAuthConfig / None` | 非必填 | — |
| `cert_config` | `PublicUpdateTemplateRegistryCertConfig / None` | 非必填 | — |

### `PublicUpdateTemplateRuntimeConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `cpu` | `int 或 float / None` | 非必填 | ≥ `1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int / None` | 非必填 | ≥ `1`，格式 `int32` |
| `disk_size` | `int / None` | 非必填 | ≥ `1`，格式 `int32` |
| `allow_internet_access` | `bool / None` | 非必填 | — |
| `egress_vpc_config` | `PublicUpdateTemplateVPCConfig / None` | 非必填 | — |
| `allowed_vpcs` | `list[str] / None` | 非必填 | — |
| `log_config` | `PublicUpdateTemplateLogConfig / None` | 非必填 | — |

### `PublicUpdateTemplateVPCConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str / None` | 非必填 | — |
| `security_group_id` | `str / None` | 非必填 | — |
| `v_switch_ids` | `list[str] / None` | 非必填 | — |
| `role` | `str / None` | 非必填 | — |

### `RegionalCertConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `cert_name` | `str` | 非必填 | — |
| `certificate` | `str` | 非必填 | — |
| `private_key` | `str` | 非必填 | — |

### `RegionalCreateCustomDomainInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 非必填 | — |
| `description` | `str` | 非必填 | — |
| `cert_config` | `RegionalCertConfigOptions` | 非必填 | — |
| `tls_config` | `RegionalTLSConfigOptions` | 非必填 | — |

### `RegionalTLSConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `max_version` | `str` | 非必填 | — |
| `min_version` | `str` | 非必填 | — |
| `cipher_suites` | `list[str]` | 非必填 | — |

### `RegionalUpdateCustomDomainInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `description` | `str` | 非必填 | — |
| `cert_config` | `RegionalCertConfigOptions` | 非必填 | — |
| `tls_config` | `RegionalTLSConfigOptions` | 非必填 | — |

### `SandboxState`

`'running' / 'pausing' / 'paused' / 'resuming' / 'snapshotting' / 'pause_fail' / 'resume_fail' / 'snapshot_failed' / 'terminated'`。

### `SandboxVolumeMount`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 最少字符 `1` |
| `path` | `str` | 必填 | 正则 `^/` |

`name` 填当前 Team 的卷名，`path` 填实例内的绝对路径。同一卷可以挂到不同目录，每个目录只可使用一次。根目录、系统目录和隐藏目录不能挂载。

### `Tag`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `tag_key` | `str` | 必填 | 最少字符 `1` |
| `tag_value` | `str` | 必填 | — |

### `TeamQuotaInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `cpu` | `int 或 float` | 非必填 | ≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `int` | 非必填 | ≥ `-1`，格式 `int32` |
| `instance_count` | `int` | 非必填 | 格式 `int32` |
| `scaling_cpu_per_minute` | `int / None` | 非必填 | 格式 `int64` |
| `create_snapshot_concurrency` | `int` | 非必填 | 格式 `int32` |
| `pause_concurrency` | `int` | 非必填 | 格式 `int32` |
| `resume_concurrency` | `int` | 非必填 | 格式 `int32` |
| `create_sandbox_concurrency` | `int` | 非必填 | 格式 `int32` |

### `TemplateBuildStep`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `type` | `'USER' / 'WORKDIR' / 'ENV' / 'RUN'` | 必填 | — |
| `args` | `list[str]` | 必填 | 每项正则 `^[^\u0000]*$` |

按列表顺序执行。每个 `args` 都是字符串列表，字符串不能含空字符。自定义步骤只支持 `linux-amd64`，整份步骤按服务的 JSON 格式计算最多 16 KiB。

| type | args 的值及顺序 |
| --- | --- |
| `USER` | 用户名或十进制 UID，可附同类型的组，如 `app:app` 或 `1000:1000`。可选第二项是字符串 `"true"` 或 `"false"`，控制免密 sudo。 |
| `WORKDIR` | 一个非空路径。相对路径基于当前工作目录，初始目录为根目录。 |
| `ENV` | 一对或多对键和值，项数为偶数，例如 `["MODE", "test"]`。键符合 `^[A-Za-z_][A-Za-z0-9_]*$`，值允许空字符串，不能含 CR、LF 或 NUL。 |
| `RUN` | 第一项为非空命令，可选第二项为本条命令使用的用户名或十进制 UID。省略或传空字符串沿用当前用户。 |

### `UpdateApiKeyInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `name` | `str` | 非必填 | — |
| `status` | `str` | 非必填 | — |
| `expire_time` | `str` | 非必填 | — |
| `ip_whitelist` | `list[IPConfig] / None` | 非必填 | — |
| `ip_blacklist` | `list[IPConfig] / None` | 非必填 | — |
| `allowed_vpcs` | `list[str] / None` | 非必填 | — |

### `UpdateNetworkRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `allow_out` | `list[str]` | 非必填 | — |
| `deny_out` | `list[str]` | 非必填 | — |
| `allow_internet_access` | `bool` | 非必填 | — |
| `rules` | `NetworkRules` | 非必填 | — |

### `UpdateSandboxRequest`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `timeout` | `int` | 非必填 | ≥ `1`，≤ `604740` |
| `idle_timeout` | `int / None` | 非必填 | ≥ `1`，格式 `int64` |
| `network` | `UpdateNetworkRequest` | 非必填 | — |
| `volume_mounts` | `list[SandboxVolumeMount]` | 非必填 | 最少项 `1`，最多项 `50`，元素唯一 |

### `UpdateTeamInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `description` | `str` | 非必填 | — |
| `name` | `str` | 非必填 | — |
| `resource_group_id` | `str` | 非必填 | — |
| `qos` | `'economy' / 'default' / 'performance'` | 非必填 | — |

### `UpdateVolumeInput`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `oss_volume_config` | `OSSVolumeConfig` | 非必填 | — |
| `role` | `str / None` | 非必填 | — |
| `vpc_config` | `dict / None` | 非必填 | — |
| `vpc_config.vpc_id` | `str` | 必填 | — |
| `vpc_config.security_group_id` | `str` | 必填 | — |
| `vpc_config.v_switch_ids` | `list[str]` | 必填 | 最少项 `1` |
| `agentic_bucket_volume_config` | `AgenticBucketVolumeConfig` | 非必填 | — |
| `juice_fs_volume_config` | `JuiceFSVolumeConfig` | 非必填 | — |
| `agentic_fs_volume_config` | `dict` | 非必填 | — |
| `agentic_fs_volume_config.server_addr` | `str` | 必填 | — |
| `agentic_fs_volume_config.user_id` | `int` | 非必填 | 格式 `int32` |
| `agentic_fs_volume_config.group_id` | `int` | 非必填 | 格式 `int32` |

### `VPCConfig`

| Python 字段 | 类型或子结构 | 填写条件 | 取值限制 |
| --- | --- | --- | --- |
| `vpc_id` | `str` | 非必填 | — |
| `security_group_id` | `str` | 非必填 | — |
| `v_switch_ids` | `list[str]` | 非必填 | — |

### `VolumeMounts`

`list[SandboxVolumeMount]`。最多项 `50`，元素唯一
