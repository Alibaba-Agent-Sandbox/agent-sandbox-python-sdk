# 读取列表结果和续页

模板、沙箱、团队等资源的列表都可分页。阅读当前页的条目及请求 ID 后，再按返回的分页信息继续读取。最后一页由分页状态或游标决定，一页为空时也应检查是否还有下一页。[模板列表](template.md#templatelist) · [实例列表](sandbox.md#sandboxlist)

## 分页器

Team、ApiKey、Template、Sandbox、Volume 和 Snapshot 列表都可以用 `max_results` 指定每页条数，用 `next_token` 续读。手动续读时保留原来的地域、Team、筛选条件和每页条数，原样传回上一页的非空游标。不要解析游标或在不同接口之间复用。Team 和 ApiKey 也支持从指定页码开始，页码与游标二选一。CustomDomain 另支持按页码和每页条数查询。

Python 的 `list()` 返回分页器。用 `pages.next_items()` 读取首页及后续页，异步代码使用 `await pages.next_items()`。

### 分页续读

查询实例时，同时传 `template_id` 和 `template_name` 会直接使用区域 POP 的游标。手动续页时保留这两个原始值。省略状态时，服务可能返回已终止的实例。

汇总多规格模板时，区域 POP 的一页可能只有其他模板的实例。此时当前页为空。只要 `pages.has_next` 仍为 `True`，就继续调用 `pages.next_items()`。如果已有按多规格 ID 查询时取得的实例网关游标，请从首页重新查询。

<a id="cloudpaginator-next_items"></a>

#### `CloudPaginator.next_items`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 用关键字传入。请求超时，单位为秒。默认 `None` |
| `api_headers` | `dict[str, str] / None` | 非必填 | 用关键字传入。附加请求头。默认 `None` |

**出参**　当前页的列表，没有匹配项时返回 `[]`。异步用 `await pages.next_items()`。

| 分页器来源 | 返回类型 |
| --- | --- |
| `Sandbox.list()` | `list[SandboxInfo]` |
| `Template.list()` | `list[TemplateInfo]` |
| `Team.list()` | `list[TeamInfo]` |
| `ApiKey.list()` | `list[ApiKeyInfo]` |
| `Quota.list()` | `list[QuotaInfo]` |
| `Volume.list()` | `list[VolumeInfo]` |
| `Snapshot.list()` | `list[SnapshotInfo]` |

<details><summary>SandboxInfo · 实例</summary>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `item.state` | `str` | 可缺 | 实例网关返回实例状态。原生 POP 省略该字段时为 `UNSET`。终止状态为 `terminated`。 |
| `item.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `item.template_id` | `str` | 可缺 | 服务返回的模板标识，实例网关有时只返回模板名称。汇总多规格模板时为默认档 ID。 |
| `item.template_name` | `str` | 可缺 | 模板名称。 |
| `item.snapshot_id` | `str` | 可缺 | 服务返回的源快照 ID。 |
| `item.sandbox_domain` | `str / None` | 可缺 | 服务在该次实例回包中提供的域名。 |
| `item.started_at` | `str` | 可缺 | 启动时间。 |
| `item.end_at` | `str` | 可缺 | 预计到期时间。 |
| `item.created_at` | `str` | POP 返回时可读 | 创建时间。 |
| `item.updated_at` | `str` | POP 返回时可读 | 最后更新时间。 |
| `item.cpu` | `int` 或 `float` | 可缺 | 分配的 vCPU 核数。实例网关返回整数，区域 POP 可返回小数。 |
| `item.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `item.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `item.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `item.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 实例当前挂载的卷。服务省略时为 `UNSET`，返回空数组时为 `[]`。 |
| `item.volume_mounts[i].name` | `str` | 每项必返 | 卷名称。 |
| `item.volume_mounts[i].path` | `str` | 每项必返 | 实例内的挂载目录。 |
| `item.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `item.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `item.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `item.network.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
| `item.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `item.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `item.network.rules` | `dict[str, list[dict[str, Any]]] / None` | 可缺 | 服务返回的目标主机及相应请求头规则。省略为 `UNSET`，显式空值为 `None`。 |
| `item.network.https_ports` | `list[int] / None` | 可缺 | 回包中的 HTTPS 端口列表。 |
| `item.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 可缺 | 回包中的出站代理信息。 |
| `item.network.egress_proxy.address` | `str / None` | 可缺 | 回包中的代理地址。 |
| `item.network.egress_proxy.username` | `str / None` | 可缺 | 回包中的代理用户名。 |
| `item.resource_tags` | `list[ResourceTagInfo]` | POP 返回时可读 | 实例的云资源标签。 |
| `item.resource_tags[i].tag_key` | `str` | 含条目时必返 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 含条目时必返 | 标签值。 |
| `item.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `item.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `item.pause_mode` | `str` | POP 返回时可读 | 最近一次暂停保存的内容。 |
| `item.timeout` | `int` | POP 返回时可读 | 实例总超时时长，单位秒。 |
| `item.idle_timeout` | `int` | POP 返回时可读 | 空闲超时，单位秒。 |
| `item.paused_retention` | `int` | POP 返回时可读 | 暂停后的保留时长，单位秒。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 按服务回包保留 `accountID`、`userID`、`sandboxIdleTimeoutInSeconds`、`secure`、`clientID`、`alias`、`envdVersion`、`memoryMB`、`diskSizeMB`。POP 还可能返回 `teamName`、`resourceGroupID` 和 `autoPause`。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |

</details>

<details><summary>TemplateInfo · 模板</summary>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.template_id` | `str` | 必返 | 模板 ID。 |
| `item.name` | `str` | 可缺 | 模板名称。 |
| `item.team_id` | `str` | 必返 | 模板所属的 Team ID。 |
| `item.team_name` | `str` | 可缺 | 模板所属的 Team 名称。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.resource_tags` | `list[TemplateInfoResourceTagsItem]` | 可缺 | 资源标签。 |
| `item.resource_tags[i].tag_key` | `str` | 必返 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 必返 | 标签值。 |
| `item.runtime_config` | `PublicTemplateRuntimeConfigInfo` | 普通模板可返回，Layer 始终为 `UNSET` | 模板的资源与网络配置。 |
| `item.build_config` | `PublicTemplateBuildConfigInfo` | 可缺 | 镜像及构建配置。 |
| `item.created_time` | `str` | 可缺 | 创建时间。 |
| `item.status` | `PublicTemplateStatusInfo` | 可缺 | 构建状态和失败原因。 |
| `item.template_type` | `str` | 必返 | 模板类型，`default` 表示普通模板，`layer` 表示 Layer。 |
| `item.profiles` | `list[TemplateProfileInfo]` | 列表为 `UNSET` | 各档 ID、规格和构建状态从 `Template.get_info` 读取。 |
| `item.runtime_config.cpu` | `int` 或 `float` | 可缺 | 模板配置的 vCPU 核数。 |
| `item.runtime_config.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `item.runtime_config.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `item.runtime_config.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
| `item.runtime_config.egress_vpc_config` | `PublicTemplateVPCConfigInfo` | 可缺 | 实例的出站 VPC 配置。 |
| `item.runtime_config.allowed_vpcs` | `list[str]` | 可缺 | 允许的入站来源 VPC ID。 |
| `item.runtime_config.log_config` | `PublicTemplateLogConfigInfo` | 可缺 | 日志投递位置。 |
| `item.runtime_config.egress_vpc_config.vpc_id` | `str` | 可缺 | 出站 VPC ID。 |
| `item.runtime_config.egress_vpc_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 可缺 | 交换机 ID 列表。 |
| `item.runtime_config.egress_vpc_config.role` | `str` | 可缺 | 用于配置出站网络的 RAM 角色。 |
| `item.runtime_config.log_config.project` | `str` | 可缺 | 日志服务 Project 名称。 |
| `item.runtime_config.log_config.logstore` | `str` | 可缺 | 日志服务 Logstore 名称。 |
| `item.build_config.image` | `str` | 可缺 | 源镜像地址。 |
| `item.build_config.network_config` | `PublicTemplateBuildNetworkConfigInfo` | 可缺 | 构建时使用的网络。 |
| `item.build_config.os_type` | `str` | 可缺 | 操作系统和架构。 |
| `item.build_config.acr_instance_id` | `str` | 可缺 | 服务返回的源 ACR 企业版实例 ID。 |
| `item.build_config.start_command` | `str` | 可缺 | 启动命令。 |
| `item.build_config.ready_command` | `str` | 可缺 | 就绪检查命令。 |
| `item.build_config.steps` | `list[PublicTemplateStepInfo]` | 可缺 | 按执行顺序排列的构建步骤。 |
| `item.build_config.install_storage_clients` | `bool` | 可缺 | 是否安装存储客户端。 |
| `item.build_config.network_config.vpc_id` | `str` | 可缺 | 构建网络的 VPC ID。 |
| `item.build_config.network_config.v_switch_id` | `str` | 可缺 | 交换机 ID。 |
| `item.build_config.network_config.security_group_id` | `str` | 可缺 | 安全组 ID。 |
| `item.build_config.steps[i].type` | `str` | 可缺 | 构建指令类型，如 `RUN`、`ENV`、`USER`、`WORKDIR`。 |
| `item.build_config.steps[i].args` | `list[str]` | 可缺 | 按原顺序排列的指令参数。 |
| `item.status.state` | `str` | 必返 | `building` 构建中，`ready` 已就绪，`updating` 更新中，`updateFailed` 更新失败，`error` 构建失败。 |
| `item.status.reason` | `PublicTemplateStatusReasonInfo` | 可缺 | 失败原因。 |
| `item.status.finished_at` | `str` | 可缺 | 构建或更新的完成时间。 |
| `item.status.reason.message` | `str` | 可缺 | 错误说明。 |
| `item.status.reason.step` | `str` | 可缺 | 出错的步骤。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>TeamInfo · 团队</summary>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.team_id` | `str` | 可缺 | 团队 ID。 |
| `item.name` | `str` | 可缺 | 团队名称。 |
| `item.user_id` | `str` | 可缺 | 团队所属用户 ID。 |
| `item.description` | `str` | 可缺 | 团队说明。 |
| `item.created_time` | `str` | 可缺 | 团队创建时间。 |
| `item.resource_group_id` | `str` | 可缺 | 所属资源组 ID。 |
| `item.allow_update_team_name` | `bool` | 可缺 | 是否允许修改团队名称。 |
| `item.status` | `str` | 可缺 | 团队状态，如 `active`、`deleting`、`delete_failed`。 |
| `item.qos` | `str` | 可缺 | 团队套餐。保留服务返回的套餐代码，如 `eco`、`std`、`pro`、`ent`。 |
| `item.read_only` | `bool` | 可缺 | 团队是否只读。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>ApiKeyInfo · Team API Key</summary>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.api_key_id` | `str` | 可缺 | Key 资源 ID。 |
| `item.api_key_value` | `str` | 可缺 | 完整凭据。列表通常仅返回掩码。 |
| `item.api_key_mask` | `str` | 可缺 | 用于显示的掩码，无法用它鉴权。 |
| `item.name` | `str` | 可缺 | Key 名称。 |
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
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 含整数 `pageNumber`（页码）、`pageSize`（每页条数）和 `total`（匹配总数）。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>QuotaInfo · 团队配额</summary>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.tag_value` | `str` | 可缺 | 计量该配额的 Team ID。 |
| `item.cpu` | `float` | 可缺 | vCPU 配额，单位核。 |
| `item.memory_size` | `int` | 可缺 | 内存配额，单位 MB。 |
| `item.instance_count` | `int` | 可缺 | 实例数配额。 |
| `item.scaling_cpu_per_minute` | `int` | 可缺 | 每分钟可分配的 vCPU 核数。 |
| `item.create_snapshot_concurrency` | `int` | 可缺 | 创建快照的并发数上限。 |
| `item.pause_concurrency` | `int` | 可缺 | 暂停实例的并发数上限。 |
| `item.resume_concurrency` | `int` | 可缺 | 恢复实例的并发数上限。 |
| `item.create_sandbox_concurrency` | `int` | 可缺 | 从快照创建实例的并发数上限。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>VolumeInfo · 存储卷</summary>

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
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

<details><summary>SnapshotInfo · 快照</summary>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.snapshot_id` | `str` | 必返 | 快照 ID。 |
| `item.name` | `str` | 可缺 | 快照名称。 |
| `item.names` | `list[str] / None` | 可缺 | 服务返回的完整快照名数组，空数组和显式 null 均保留。 |
| `item.tag` | `str` | 可缺 | 快照的版本标签。 |
| `item.team_id` | `str` | 可缺 | 服务返回的所属 Team ID。 |
| `item.team_name` | `str` | 可缺 | 所属 Team 名称。 |
| `item.user_id` | `str` | 可缺 | 快照所属用户 ID。 |
| `item.resource_group_id` | `str` | 可缺 | 资源组 ID。 |
| `item.status` | `str` | 可缺 | 快照状态，例如 `Available`。 |
| `item.cpu_count` | `float` | 可缺 | 创建快照时的 vCPU 核数。 |
| `item.memory_mb` | `int` | 可缺 | 创建快照时的内存规格，单位 MB。 |
| `item.source_sandbox_id` | `str` | 可缺 | 源实例 ID。 |
| `item.created_time` | `str` | 可缺 | 快照创建时间。 |
| `item.expired_time` | `str` | 可缺 | 快照到期时间。 |
| `item.resource_tags` | `list[SnapshotInfoResourceTagsItem]` | 可缺 | 云资源标签，与快照版本标签 `tag` 分开。 |
| `item.resource_tags[i].tag_key` | `str` | 可缺 | 标签键。 |
| `item.resource_tags[i].tag_value` | `str` | 可缺 | 标签值。 |
| `item.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `item.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `item.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `item.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `item.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

</details>

**调用**

```python
pages = client.Team.list(max_results=1)
items = pages.next_items(request_timeout=12)
print([(type(t).__name__, bool(t.team_id), bool(t.name)) for t in items])
```

**实际输出**

```text
[('TeamInfo', True, True)]
```
