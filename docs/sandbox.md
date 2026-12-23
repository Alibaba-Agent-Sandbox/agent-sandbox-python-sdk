# Sandbox

[控制方法与请求 ID](control.md) · [配置与权限](configuration.md) · [分页](pagination.md)

[完整示例：从镜像创建模板、等待就绪、运行命令并清理](template-to-sandbox.md)

[选择数据面插件与管理本地会话](client-options.md#为沙箱选择数据面插件)

使用所选地域的 `2026-12-15` 接口。表中业务取值和范围由服务端判定，嵌套字段的必填条件在填写父对象时生效。示例中的 ID 和资源名称请换成自己的值。未附实际输出的示例仅展示调用和取值方式。

## `Sandbox.create`

**入参**　从 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 中选择一项。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `client_token` | `str` | 非必填 | 同一次创建重试时复用的幂等标识。最少字符 `1` |
| `template_id` | `str` | 非必填 | 模板 ID。最少字符 `1` |
| `template_name` | `str` | 非必填 | 模板名称。最少字符 `1` |
| `snapshot_id` | `str` | 非必填 | 快照 ID。格式 `uuid` |
| `snapshot_name` | `str` | 非必填 | 用于创建实例的快照名称，格式 `TeamName/name[:tag]`。最少字符 `1` |
| `timeout` | `int` | 非必填 | 总时长（秒）。省略或传 0 时使用地域默认值，1 至 59 按 60 秒计算。≥ `0`，≤ `604800`，格式 `int32` |
| `on_timeout` | `str` | 非必填 | 超时后的处理方式。服务默认 `kill`，服务列出的值 `kill`、`pause`、`pause_filesystem` |
| `auto_resume` | `bool` | 非必填 | 是否允许通过访问自动恢复暂停的实例。服务默认 `False` |
| `idle_timeout` | `int` | 非必填 | 空闲时长（秒），须小于实际总时长。≥ `1`，格式 `int64` |
| `paused_retention` | `int` | 非必填 | 暂停后的保留秒数。格式 `int64` |
| `metadata` | `dict[str, str]` | 非必填 | 自定义键值，不能使用平台保留键 |
| `env_vars` | `dict[str, str]` | 非必填 | 实例环境变量 |
| `resource_tags` | `list[dict]` | 非必填 | 资源标签 |
| `resource_tags[].tag_key` | `str` | 必填 | 标签键。最少字符 `1` |
| `resource_tags[].tag_value` | `str` | 必填 | 标签值 |
| `network` | `dict` | 非必填 | 实例网络设置 |
| `network.allow_internet_access` | `bool` | 非必填 | 是否允许访问公网。服务默认 `True` |
| `network.allow_public_traffic` | `bool` | 非必填 | 是否允许匿名访问公网业务端口 |
| `network.allow_out` | `list[str]` | 非必填 | 允许出站访问的目标 |
| `network.deny_out` | `list[str]` | 非必填 | 禁止出站访问的目标 |
| `network.mask_request_host` | `str` | 非必填 | 转发请求使用的 Host 模板 |
| `network.rules` | `dict[str, list[dict]]` | 非必填 | 按目标分组的网络规则。每个字典值最多项 `1` |
| `network.rules[host][].transform` | `dict` | 必填 | 访问该目标时对 HTTP 请求应用的转换。最少字段 `1` |
| `network.rules[host][].transform.tls_skip_verify` | `bool` | 非必填 | 是否跳过上游 TLS 证书校验。服务默认 `False` |
| `network.rules[host][].transform.headers` | `dict[str, str]` | 非必填 | 要写入的请求头，按名称给出值。最多字段 `20`，每个字典值最多字符 `2048` |
| `network.rules[host][].transform.header_value_replacements` | `list[dict]` | 非必填 | 请求头值中的占位符替换规则。最多项 `16` |
| `network.rules[host][].transform.header_value_replacements[].placeholder` | `str` | 必填 | 待替换的占位符。最少字符 `8`，最多字符 `128` |
| `network.rules[host][].transform.header_value_replacements[].value` | `str` | 必填 | 填入占位符位置的请求头值 |
| `iam` | `dict` | 非必填 | 实例身份设置 |
| `iam.managed_identity` | `dict` | 非必填 | 托管身份配置 |
| `iam.managed_identity.name` | `str` | 必填 | 名称。最少字符 `1` |
| `iam.managed_identity.session_policy` | `dict` | 非必填 | 限制当前会话权限的策略 |
| `iam.managed_identity.role_domains` | `list[str]` | 非必填 | 角色适用域名列表 |
| `iam.managed_identity.fail_strategy` | `str` | 非必填 | 托管身份处理失败时阻断或放行请求。服务列出的值 `block`、`allow` |
| `iam.managed_identity.oauth` | `dict` | 非必填 | OAuth 授权设置 |
| `iam.managed_identity.oauth.m2m` | `list[dict]` | 非必填 | 应用间授权配置 |
| `iam.managed_identity.oauth.m2m[].provider` | `str` | 必填 | 授权提供方。最少字符 `1` |
| `iam.managed_identity.oauth.m2m[].scopes` | `list[str]` | 非必填 | 请求的授权范围。每项最少字符 `1` |
| `iam.managed_identity.oauth.m2m[].credential_ref` | `str` | 非必填 | 凭据引用。最少字符 `1` |
| `iam.managed_identity.oauth.m2m[].custom_parameters` | `dict` | 非必填 | 授权请求使用的自定义参数 |
| `iam.managed_identity.oauth.user_federation` | `list[dict]` | 非必填 | 用户联合授权配置 |
| `iam.managed_identity.oauth.user_federation[].provider` | `str` | 必填 | 授权提供方。最少字符 `1` |
| `iam.managed_identity.oauth.user_federation[].scopes` | `list[str]` | 非必填 | 请求的授权范围。每项最少字符 `1` |
| `iam.managed_identity.oauth.user_federation[].credential_ref` | `str` | 非必填 | 凭据引用。最少字符 `1` |
| `iam.managed_identity.oauth.user_federation[].custom_parameters` | `dict` | 非必填 | 授权请求使用的自定义参数 |
| `iam.managed_identity.oauth.user_assertion_ref` | `str` | 非必填 | 用户身份断言的引用。最少字符 `1` |
| `iam.managed_identity.oauth.user_id` | `str` | 非必填 | 用户 ID。最少字符 `1` |
| `iam.managed_identity.oauth.authorization_state` | `str` | 非必填 | 授权回调时核对的状态值。最少字符 `1` |
| `iam.managed_identity.oauth.callback_url` | `str` | 非必填 | 授权完成后回调的地址。格式 `uri` |
| `ingress_vpc_config` | `dict` | 非必填 | 访问实例的入站 VPC 配置 |
| `ingress_vpc_config.vpc_id` | `str` | 非必填 | VPC ID |
| `ingress_vpc_config.security_group_id` | `str` | 非必填 | 安全组 ID |
| `ingress_vpc_config.v_switch_ids` | `list[str]` | 非必填 | 交换机 ID 列表 |
| `egress_vpc_config` | `dict` | 非必填 | 出站 VPC 配置 |
| `egress_vpc_config.vpc_id` | `str` | 非必填 | VPC ID |
| `egress_vpc_config.security_group_id` | `str` | 非必填 | 安全组 ID |
| `egress_vpc_config.v_switch_ids` | `list[str]` | 非必填 | 交换机 ID 列表 |
| `volume_mounts` | `list[dict]` | 非必填 | 按顺序指定的全部卷挂载项。最多项 `50`，元素唯一 |
| `volume_mounts[].name` | `str` | 必填 | 名称。最少字符 `1` |
| `volume_mounts[].path` | `str` | 必填 | 挂载在实例内的目录。正则 `^/` |
| `sandbox_id` | `str` | 非必填 | 自定义实例 ID。最少字符 `1` |
| `layer_template_mounts` | `list[dict]` | 非必填 | 实例需要挂载的 Layer 模板和目标目录 |
| `layer_template_mounts[].mount_dir` | `str` | 必填 | 实例内的挂载目录。正则 `^/` |
| `layer_template_mounts[].layer_templates` | `list[dict]` | 必填 | 需要挂载的 Layer 列表。最少项 `1`，最多项 `1` |
| `layer_template_mounts[].layer_templates[].layer_template_id` | `str` | 必填 | Layer 模板 ID。最少字符 `1` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |
| `data_plane` | `DataPlanePlugin` 或 `None` | 非必填 | 本次创建或按 ID 连接使用的[数据面插件](client-options.md#为沙箱选择数据面插件)。省略时沿用客户端设置，传 None 仅管理实例。已绑定的 sb.connect() 沿用原插件 |
| `envd_url` | `str` | 非必填 | 该实例用于健康检查、文件 HTTP 和 RPC 的 envd 地址 |
| `envd_direct_url` | `str` | 非必填 | 生成上传和下载链接所用的外部实例地址 |
| `envd_version` | `str` | 非必填 | 该实例运行的 envd 版本 |
| `proxy` | `str` | 非必填 | 用于本次控制请求及新实例句柄的 HTTP 或 SOCKS5 代理 URL |
| `logger` | `logging.Logger` | 非必填 | 接收控制和实例请求的日志 |
| `cpu` | `int / float` | 非必填 | 与 `memory_size` 同传，从已有模板中选择该 vCPU 规格，可含小数 |
| `memory_size` | `int` | 非必填 | 与 `cpu` 同传，所需内存容量（MB） |

省略 `cpu` 和 `memory_size` 时，直接按提供的模板或快照创建实例。显式填写两项时，SDK 根据云端模板实际规格选择一个物理模板 ID，再提交创建请求；这两个选档参数不写入实例请求体，也不修改模板规格或创建新模板。快照来源不能配选档参数。

按 ID 选档需要 `sandbox:GetTemplate`；切换到同一多规格模板的其他档位还需要 `sandbox:ListTemplates`。按名称选档会分页查询指定 Team 的模板（需要 `sandbox:ListTemplates`），列表缺少规格时再查询相关模板详情。可使用普通物理模板名称，或 preview 创建且云端标签仍完整的多规格模板公开名。仅当能够确认唯一的匹配物理 ID 时才创建。回执中的 `template_id` 保留服务返回的实际模板 ID。

`name` 填当前 Team 的卷名，`path` 填实例内的绝对路径。同一卷可以挂到不同目录，每个目录只可使用一次。根目录、系统目录和隐藏目录不能挂载。

**出参**　默认返回 `Sandbox`，异步返回 `AsyncSandbox`。指定插件时返回插件定义的实例类型。传 `data_plane=None` 时仅保留控制能力。下表的 envd 地址、文件、命令和终端成员仅适用于提供这些能力的接口。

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
| `sb.result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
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

## `Sandbox.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `next_token` | `str / None` | 非必填 | 上一页返回的游标。服务默认 `None`，最少字符 `1` |
| `template_id` | `str` | 非必填 | 模板 ID。最少字符 `1` |
| `max_results` | `int` | 非必填 | 每页最多返回的记录数。服务默认 `20`，≥ `1`，≤ `100` |
| `state` | `list[str]` | 非必填 | 按状态筛选，每个值对应一个 `state` 查询参数。空列表和省略都不发送 `state`，结果可包含仍可见的 `terminated` 记录 |
| `resource_tags` | `list[dict]` | 非必填 | 资源标签 |
| `resource_tags[].tag_key` | `str` | 必填 | 标签键。最少字符 `1` |
| `resource_tags[].tag_value` | `str` | 必填 | 标签值 |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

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
| `page.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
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

## `Sandbox.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 实例 ID。最少字符 `1` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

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
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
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

## `Sandbox.update`

**入参**　`timeout`、`idle_timeout`、`network`、`volume_mounts` 至少传一项。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 该团队中正在运行、创建来源明确为 `pop` 的实例 ID。可见且非终态的实例若来源为 `e2b`、缺失或未知，服务返回 403。实例代际和 SDK 版本都不能确定创建来源。最少字符 `1` |
| `timeout` | `int` | 非必填 | 总时长（秒）。1 至 59 按 60 秒计算。≥ `1`，≤ `604740` |
| `idle_timeout` | `int / None` | 非必填 | 空闲时长（秒），须小于实际总时长。None 取消空闲超时。≥ `1`，格式 `int64` |
| `network` | `dict` | 非必填 | 完整的新网络规则 |
| `network.allow_out` | `list[str]` | 非必填 | 允许出站访问的目标 |
| `network.deny_out` | `list[str]` | 非必填 | 禁止出站访问的目标 |
| `network.allow_internet_access` | `bool` | 非必填 | 是否允许访问公网 |
| `network.rules` | `dict[str, list[dict]]` | 非必填 | 按目标分组的网络规则。每个字典值最多项 `1` |
| `network.rules[host][].transform` | `dict` | 必填 | 访问该目标时对 HTTP 请求应用的转换。最少字段 `1` |
| `network.rules[host][].transform.tls_skip_verify` | `bool` | 非必填 | 是否跳过上游 TLS 证书校验。服务默认 `False` |
| `network.rules[host][].transform.headers` | `dict[str, str]` | 非必填 | 要写入的请求头，按名称给出值。最多字段 `20`，每个字典值最多字符 `2048` |
| `network.rules[host][].transform.header_value_replacements` | `list[dict]` | 非必填 | 请求头值中的占位符替换规则。最多项 `16` |
| `network.rules[host][].transform.header_value_replacements[].placeholder` | `str` | 必填 | 待替换的占位符。最少字符 `8`，最多字符 `128` |
| `network.rules[host][].transform.header_value_replacements[].value` | `str` | 必填 | 填入占位符位置的请求头值 |
| `volume_mounts` | `list[dict]` | 非必填 | 完整挂载列表，原有项顺序不变，新卷加在末尾。最少项 `1`，最多项 `50`，元素唯一 |
| `volume_mounts[].name` | `str` | 必填 | 名称。最少字符 `1` |
| `volume_mounts[].path` | `str` | 必填 | 挂载在实例内的目录。正则 `^/` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

`name` 填当前 Team 的卷名，`path` 填实例内的绝对路径。同一卷可以挂到不同目录，每个目录只可使用一次。根目录、系统目录和隐藏目录不能挂载。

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
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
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

## `Sandbox.pause`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 实例 ID。最少字符 `1` |
| `memory` | `bool` | 非必填 | 支持的模板可传 False，仅保存文件系统。服务默认 `True` |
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
result = client.Sandbox.pause(team_id=team_id, sandbox_id=sandbox_id, memory=True)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Sandbox.connect`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 实例 ID。最少字符 `1` |
| `timeout` | `int` | 非必填 | 运行秒数，仅延长剩余运行时间。服务默认 `300`，≥ `1`，≤ `604740` |
| `memory` | `bool` | 非必填 | 从仅保留文件系统的暂停状态恢复时传 False。服务默认 `True` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |
| `data_plane` | `DataPlanePlugin` 或 `None` | 非必填 | 本次创建或按 ID 连接使用的[数据面插件](client-options.md#为沙箱选择数据面插件)。省略时沿用客户端设置，传 None 仅管理实例。已绑定的 sb.connect() 沿用原插件 |
| `envd_url` | `str` | 非必填 | 该实例用于健康检查、文件 HTTP 和 RPC 的 envd 地址 |
| `envd_direct_url` | `str` | 非必填 | 生成上传和下载链接所用的外部实例地址 |
| `envd_version` | `str` | 非必填 | 该实例运行的 envd 版本 |
| `proxy` | `str` | 非必填 | 用于本次控制请求及新实例句柄的 HTTP 或 SOCKS5 代理 URL |
| `logger` | `logging.Logger` | 非必填 | 接收控制和实例请求的日志 |
| `retries` | `int` | 非必填 | 同一实例连接收到 HTTP 429 时允许的重试次数。服务须提供有效的 Retry-After 秒数且等待不超出期限。默认 0 |

**出参**　默认返回 `Sandbox`，异步返回 `AsyncSandbox`。指定插件时返回插件定义的实例类型。传 `data_plane=None` 时仅保留控制能力。下表的 envd 地址、文件、命令和终端成员仅适用于提供这些能力的接口。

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
| `sb.result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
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

## `Sandbox.kill`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 实例 ID。最少字符 `1` |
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
result = client.Sandbox.kill(team_id=team_id, sandbox_id=sandbox_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

## `Sandbox.allocate_l4_endpoint`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `sandbox_id` | `str` | 必填 | 创建时已设置 ingress_vpc_config 的运行中实例 ID。最少字符 `1` |
| `internal_port` | `int` | 必填 | 不能映射管理端口 49983。≥ `1`，≤ `65535`，格式 `int32` |
| `protocol` | `str` | 非必填 | 仅支持 TCP，大小写均可。服务默认 `tcp` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

**出参**　`L4EndpointInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.host` | `str` | 必返 | 端点主机名 |
| `result.port` | `int` | 必返 | 访问端口 |
| `result.internal_port` | `int` | 必返 | 实例内端口 |
| `result.protocol` | `str` | 必返 | 连接协议 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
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
