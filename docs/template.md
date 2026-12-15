# Template

[控制方法与请求 ID](control.md) · [配置与权限](configuration.md) · [分页](pagination.md)

[完整示例：从镜像创建模板、等待就绪、运行命令并清理](template-to-sandbox.md)

[镜像、构建步骤和就绪检查的配方写法](recipes.md)

使用所选地域的 `2026-12-15` 接口。表中业务取值和范围由服务端判定，嵌套字段的必填条件在填写父对象时生效。示例中的 ID 和资源名称请换成自己的值。未附实际输出的示例仅展示调用和取值方式。

## `Template.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `client_token` | `str` | 非必填 | 同一次创建重试时复用的幂等标识。最少字符 `1` |
| `name` | `str` | 必填 | 团队内唯一的模板名称。普通模板 最少字符 `1`，Layer 模板 正则 `\S` |
| `runtime_config` | `dict / None` | 非必填 | Layer 模板只可省略或传 None |
| `runtime_config.cpu` | `int 或 float` | 仅适用于 普通模板，非必填 | CPU 核数（vCPU）。≥ `1`，格式 `float`，须为 `1` 的整数倍 |
| `runtime_config.memory_size` | `int` | 仅适用于 普通模板，非必填 | 内存容量（MB）。≥ `1`，格式 `int32` |
| `runtime_config.disk_size` | `int` | 仅适用于 普通模板，非必填 | 磁盘容量（MB）。≥ `1`，格式 `int32` |
| `runtime_config.allow_internet_access` | `bool` | 仅适用于 普通模板，非必填 | 是否允许访问公网 |
| `runtime_config.egress_vpc_config` | `dict` | 仅适用于 普通模板，非必填 | 出站 VPC 配置 |
| `runtime_config.egress_vpc_config.vpc_id` | `str` | 仅适用于 普通模板，非必填 | VPC ID |
| `runtime_config.egress_vpc_config.security_group_id` | `str` | 仅适用于 普通模板，非必填 | 安全组 ID |
| `runtime_config.egress_vpc_config.v_switch_ids` | `list[str]` | 仅适用于 普通模板，非必填 | 交换机 ID 列表 |
| `runtime_config.egress_vpc_config.role` | `str` | 仅适用于 普通模板，非必填 | 访问角色 |
| `runtime_config.allowed_vpcs` | `list[str] / None` | 仅适用于 普通模板，非必填 | 允许的来源 VPC ID |
| `runtime_config.log_config` | `dict` | 仅适用于 普通模板，非必填 | 日志配置 |
| `runtime_config.log_config.project` | `str` | 仅适用于 普通模板，非必填 | 日志项目名 |
| `runtime_config.log_config.logstore` | `str` | 仅适用于 普通模板，非必填 | 日志库名 |
| `build_config` | `dict / FinalTemplateRecipe` | 必填 | image 必填。普通模板也可传 `client.Template().from_image(image)` 返回的配方 |
| `build_config.image` | `str` | 必填 | 镜像地址。最少字符 `1` |
| `build_config.vpc_config` | `dict` | 非必填 | 构建时访问镜像仓库的网络。Layer 填写此项时需提供以下三个字段 |
| `build_config.vpc_config.vpc_id` | `str` | 普通模板非必填，Layer 模板必填 | VPC ID |
| `build_config.vpc_config.v_switch_id` | `str` | 普通模板非必填，Layer 模板必填 | 交换机 ID |
| `build_config.vpc_config.security_group_id` | `str` | 普通模板非必填，Layer 模板必填 | 安全组 ID |
| `build_config.registry_config` | `dict` | 非必填 | 镜像仓库连接设置 |
| `build_config.registry_config.auth_config` | `dict` | 非必填 | Layer 使用认证时同时传入用户名和密码。无需认证时可省略或传空字典 |
| `build_config.registry_config.auth_config.user_name` | `str` | 非必填 | 镜像仓库用户名 |
| `build_config.registry_config.auth_config.password` | `str` | 非必填 | 镜像仓库密码 |
| `build_config.registry_config.cert_config` | `dict` | 仅适用于 普通模板，非必填 | 证书配置 |
| `build_config.registry_config.cert_config.insecure` | `bool` | 仅适用于 普通模板，非必填 | 是否跳过镜像仓库的证书验证 |
| `build_config.os_type` | `str` | 仅适用于 普通模板，非必填 | 操作系统类型 |
| `build_config.start_command` | `str` | 仅适用于 普通模板，非必填 | 启动命令 |
| `build_config.ready_command` | `str` | 仅适用于 普通模板，非必填 | 就绪检查命令 |
| `build_config.steps` | `list[dict]` | 仅适用于 普通模板，非必填 | 按顺序执行的构建步骤 |
| `build_config.steps[].type` | `str` | 仅适用于 普通模板，必填 | 步骤类型。服务列出的值 `USER`、`WORKDIR`、`ENV`、`RUN` |
| `build_config.steps[].args` | `list[str]` | 仅适用于 普通模板，必填 | 参数列表。每项正则 `^[^\u0000]*$` |
| `build_config.install_storage_clients` | `bool` | 仅适用于 普通模板，非必填 | 是否安装存储客户端 |
| `resource_tags` | `list[dict]` | 非必填 | 资源标签 |
| `resource_tags[].tag_key` | `str` | 非必填 | 标签键 |
| `resource_tags[].tag_value` | `str` | 非必填 | 标签值 |
| `template_type` | `str` | 普通模板非必填，Layer 模板必填 | Layer 的 build_config 仅接受 image、vpc_config、registry_config。普通模板 服务默认 `default`，服务列出的值 `default`，Layer 模板 服务列出的值 `layer` |
| `qos` | `str / None` | 仅适用于 Layer 模板，非必填 | 当前服务合同仅为 Layer 声明空值，普通模板应省略。SDK 保留字符串和显式 None，由服务端判断是否接受 |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

按列表顺序执行。每个 `args` 都是字符串列表，字符串不能含空字符。自定义步骤只支持 `linux-amd64`，整份步骤按服务的 JSON 格式计算最多 16 KiB。

| type | args 的值及顺序 |
| --- | --- |
| `USER` | 用户名或十进制 UID，可附同类型的组，如 `app:app` 或 `1000:1000`。可选第二项是字符串 `"true"` 或 `"false"`，控制免密 sudo。 |
| `WORKDIR` | 一个非空路径。相对路径基于当前工作目录，初始目录为根目录。 |
| `ENV` | 一对或多对键和值，项数为偶数，例如 `["MODE", "test"]`。键符合 `^[A-Za-z_][A-Za-z0-9_]*$`，值允许空字符串，不能含 CR、LF 或 NUL。 |
| `RUN` | 第一项为非空命令，可选第二项为本条命令使用的用户名或十进制 UID。省略或传空字符串沿用当前用户。 |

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
| `result.template.template_type` | `str` | 必返 | 模板类型，例如 `default`、`layer`。服务省略该字段或返回空字符串时按 `default` 读取，其他字符串原样保留 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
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

## `Template.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 仅列出该 Team 中可见的二代普通模板和 Layer。最少字符 `1` |
| `max_results` | `int` | 非必填 | 每页最多返回的记录数。服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `str / None` | 非必填 | 上一页返回的游标。服务默认 `None` |
| `resource_tags` | `list[dict]` | 非必填 | 资源标签 |
| `resource_tags[].tag_key` | `str` | 非必填 | 标签键 |
| `resource_tags[].tag_value` | `str` | 非必填 | 标签值 |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |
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
| `item.template_type` | `str` | 必返 | 模板类型，例如 `default`、`layer`。服务省略该字段或返回空字符串时按 `default` 读取，其他字符串原样保留 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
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

## `Template.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `template_id` | `str` | 必填 | 二代普通模板或 Layer 的 ID。一代或代际不明的普通模板返回 404 |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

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
| `result.template.template_type` | `str` | 必返 | 模板类型，例如 `default`、`layer`。服务省略该字段或返回空字符串时按 `default` 读取，其他字符串原样保留 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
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

## `Template.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `template_id` | `str` | 必填 | 支持更新的二代普通模板 ID。一代、代际不明的普通模板和 Layer 返回 400，仅修改套餐也受此限制 |
| `runtime_config` | `dict / None` | 非必填 | 省略的字段保留原值。允许为空的字段传 None 恢复默认值，列表须完整填写 |
| `runtime_config.cpu` | `int 或 float / None` | 非必填 | CPU 核数（vCPU）。≥ `1`，格式 `float`，须为 `1` 的整数倍 |
| `runtime_config.memory_size` | `int / None` | 非必填 | 内存容量（MB）。≥ `1`，格式 `int32` |
| `runtime_config.disk_size` | `int / None` | 非必填 | 磁盘容量（MB）。≥ `1`，格式 `int32` |
| `runtime_config.allow_internet_access` | `bool / None` | 非必填 | 是否允许访问公网 |
| `runtime_config.egress_vpc_config` | `dict / None` | 非必填 | 出站 VPC 配置 |
| `runtime_config.egress_vpc_config.vpc_id` | `str / None` | 非必填 | VPC ID |
| `runtime_config.egress_vpc_config.security_group_id` | `str / None` | 非必填 | 安全组 ID |
| `runtime_config.egress_vpc_config.v_switch_ids` | `list[str] / None` | 非必填 | 交换机 ID 列表 |
| `runtime_config.egress_vpc_config.role` | `str / None` | 非必填 | 访问角色 |
| `runtime_config.allowed_vpcs` | `list[str] / None` | 非必填 | 允许的来源 VPC ID |
| `runtime_config.log_config` | `dict / None` | 非必填 | 日志配置 |
| `runtime_config.log_config.project` | `str / None` | 非必填 | 日志项目名 |
| `runtime_config.log_config.logstore` | `str / None` | 非必填 | 日志库名 |
| `build_config` | `dict / None` | 非必填 | 省略的字段保留原值。允许为空的字段传 None 恢复默认值，列表须完整填写 |
| `build_config.image` | `str / None` | 非必填 | 镜像地址 |
| `build_config.network_config` | `dict / None` | 非必填 | 构建网络配置 |
| `build_config.network_config.vpc_id` | `str / None` | 非必填 | VPC ID |
| `build_config.network_config.v_switch_id` | `str / None` | 非必填 | 交换机 ID |
| `build_config.network_config.security_group_id` | `str / None` | 非必填 | 安全组 ID |
| `build_config.registry_config` | `dict / None` | 非必填 | 镜像仓库连接设置 |
| `build_config.registry_config.auth_config` | `dict / None` | 非必填 | 镜像仓库认证信息 |
| `build_config.registry_config.auth_config.user_name` | `str / None` | 非必填 | 镜像仓库用户名 |
| `build_config.registry_config.auth_config.password` | `str / None` | 非必填 | 镜像仓库密码 |
| `build_config.registry_config.cert_config` | `dict / None` | 非必填 | 证书配置 |
| `build_config.registry_config.cert_config.insecure` | `bool / None` | 非必填 | 是否跳过镜像仓库的证书验证 |
| `build_config.start_command` | `str / None` | 非必填 | 启动命令 |
| `build_config.ready_command` | `str / None` | 非必填 | 就绪检查命令 |
| `build_config.steps` | `list[dict] / None` | 非必填 | 按顺序执行的构建步骤 |
| `build_config.steps[].type` | `str` | 必填 | 步骤类型。服务列出的值 `USER`、`WORKDIR`、`ENV`、`RUN` |
| `build_config.steps[].args` | `list[str]` | 必填 | 参数列表。每项正则 `^[^\u0000]*$` |
| `build_config.install_storage_clients` | `bool / None` | 非必填 | 是否安装存储客户端 |
| `qos` | `str / None` | 非必填 | 普通模板套餐。单独传入，None 恢复默认值。服务列出的值 `economy`、`default`、`performance` |
| `request_timeout` | `float` | 非必填 | 本次控制请求的超时秒数 |
| `api_headers` | `dict[str, str]` | 非必填 | 本次控制请求的附加请求头 |

按列表顺序执行。每个 `args` 都是字符串列表，字符串不能含空字符。自定义步骤只支持 `linux-amd64`，整份步骤按服务的 JSON 格式计算最多 16 KiB。

| type | args 的值及顺序 |
| --- | --- |
| `USER` | 用户名或十进制 UID，可附同类型的组，如 `app:app` 或 `1000:1000`。可选第二项是字符串 `"true"` 或 `"false"`，控制免密 sudo。 |
| `WORKDIR` | 一个非空路径。相对路径基于当前工作目录，初始目录为根目录。 |
| `ENV` | 一对或多对键和值，项数为偶数，例如 `["MODE", "test"]`。键符合 `^[A-Za-z_][A-Za-z0-9_]*$`，值允许空字符串，不能含 CR、LF 或 NUL。 |
| `RUN` | 第一项为非空命令，可选第二项为本条命令使用的用户名或十进制 UID。省略或传空字符串沿用当前用户。 |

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
| `result.template.template_type` | `str` | 必返 | 模板类型，例如 `default`、`layer`。服务省略该字段或返回空字符串时按 `default` 读取，其他字符串原样保留 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.header_values` | `dict[str, list[str]]` | 必返 | 按头名称保留多个值，过滤敏感头 |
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

## `Template.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | 团队 ID。最少字符 `1` |
| `template_id` | `str` | 必填 | 二代普通模板或 Layer 的 ID。一代或代际不明的普通模板返回 404 |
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
result = client.Template.delete(team_id=team_id, template_id=template_id)
print(dict(result))
print(result.api_metadata.status_code, result.api_metadata.request_id)
```
