# Python SDK 从 0.0.1-preview 到 0.0.1 的变化

## 逐方法入参和出参

列表方法中的 `page` 指 `pages.last_result`，`item` 指本页的一项。

“新增”也包括 preview 已有、到 0.0.1 才能使用的参数。0.0.1 按 `2026-12-15` 合同调用，需所选地域已提供该版本。[Go 方法和类型对照](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/blob/0.0.1/docs/versions.md)

<table>
<thead><tr><th align="left">方法</th><th align="left">变化</th></tr></thead>
<tbody>
<tr>
<td valign="top"><a id="sdk-agentsandbox" name="sdk-agentsandbox"></a><code>AgentSandbox(...)</code><br>【可能不兼容变更】</td>
<td>

入参

- 删除
  - **`api_key`（原选填，`str | None`）0.0.1 的 Sandbox 管控调用改用 RAM 签名。** 实例指标 `get_metrics` 仍使用 Team API Key，可在调用时传 `api_key` 或为对应的指标地址配置 `E2B_API_KEY`。
  - **`api_key_team_id`（原选填，`str | None`）原用于绑定 Team API Key 所属的 Team。** 各方法要求的 `team_id` 仍需填写。
  - **`create_api_key_if_missing`（原选填，`bool`）preview 仅在明确开启且没有有效 Key 时尝试创建。0.0.1 管控调用无需查找或创建 Team Key。**
  - **`sandbox_endpoint`（原选填，`str | None`）preview 的 Team Key 网关地址。**
  - **`domain`（原选填，`str | None`）preview 的 Team Key 网关基础域名。**
  - **`sandbox_url`（原选填，`str | None`）preview 的默认 envd 地址。** 0.0.1 可按实例设置 `envd_url` 和 `envd_direct_url`。
  - **`debug`（原选填，`bool`）preview 用于开启 HTTP 诊断。**
- 调整
  - `endpoint` 或 `api_url`（`str`，至少填一项）两版均可使用同一个标准公网地域 POP 地址，如 `sandbox.cn-hangzhou.aliyuncs.com`。preview 据此选择同地域的 Team Key 网关，0.0.1 直接向 POP 发送管控请求。
  - `credential`（选填，`CredentialClient | None`）两版均可传入同一个 RAM 凭据提供者，省略时使用阿里云默认凭据链。
  - `retries`（选填，类型标注从 `int | None` 改为 `int`，默认 `0`）**0.0.1 的限流重试适用于重连和实例指标查询，不再覆盖普通 GET 请求。**
  - preview 仅配置 RAM 凭据时，SDK 按需通过 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey` 查找指定 Team 中的 Key。有效 Key 须恰好有一把，且能读取明文。**0.0.1 要求调用者的 RAM 身份具备对应的 Sandbox 操作权限。仅有查找 Key 的权限不足以管理实例。**

出参

- 删除
  - **0.0.1 不再提供 `client.with_options(...)` 和 `sb.with_options(...)`。** 如需切换 RAM 身份或地域地址，使用对应的 `credential` 和 `endpoint` 或 `api_url` 创建客户端。
  - **移除自动查找 Team Key 时可能抛出的 `PreviewTeamKeyError`。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-create" name="sdk-sandbox-create"></a><code>client.Sandbox.create</code><br>【可能不兼容变更】</td>
<td>

入参

- 删除
  - **`mcp`（原选填，`dict[str, Any]`）原样提交 MCP 服务配置，包含显式空对象。0.0.1 创建请求未定义该参数。**
  - **`iam.tokens`（原选填，按名称索引的 `SandboxIamTokenOptions`）的每项包含字符串 `audience` 和 `token_type`。0.0.1 仅保留托管身份配置。**
  - **`network.https_ports`（原选填，`list[int]`）在 preview 可提交端口列表。0.0.1 创建请求未定义该字段。**
  - **`auto_pause_memory`（原选填，`bool`）可在 preview 区分省略、显式 true 和 false。0.0.1 使用 `on_timeout` 选择到期动作。**
  - **`secure`（原选填，`bool`）和 `iam.managed_identity.oauth.jwt`（原选填，`str`）。** 目标创建合同要求返回实例访问令牌，用户断言改用 `user_assertion_ref` 引用。
  - **preview 专用的存储和角色 metadata** 使用对应的卷、网络或身份结构迁移。两版创建时均可使用 `layer_template_mounts` 挂载 Layer。
- 新增
  - `iam.managed_identity.oauth.user_assertion_ref`（选填，`str`）及提供商的 `credential_ref`（选填，`str`）可传凭据引用。`user_federation` 提供商也可填 `scopes` 和 `custom_parameters`。
  - `client_token`（选填，非空 `str`）创建请求的去重标识。去重需服务支持，约定范围为同一账号和 Team，首次受理后 24 小时有效。
  - `idle_timeout`（选填，`int`）空闲时限，单位为秒。至少为 1，且小于实际采用的总时长。`timeout` 省略或为 0 时取服务默认值，1–59 秒按 60 秒计算。
  - `paused_retention`（选填，`int`）手动或自动暂停后的保留秒数，取值范围由服务校验。
  - `resource_tags`（选填，`list[dict]`）实例的资源标签。
    - `tag_key`（每项必填，`str`）标签键，至少 1 个字符。
    - `tag_value`（每项必填，`str`）标签值，可为空字符串。
- 调整
  - 两版均须从 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 中选择一项（非空 `str`）。**preview 省略规格时可将模板别名传给 `template_id`。0.0.1 按模板 ID 定位，按名称创建请传 `template_name`。**
  - `template_name`（非空 `str`）preview 可传普通名称或带构建标签的名称，按受管模板公开名选档需要模板读取权限。0.0.1 按指定 Team 中的模板名称创建。
  - `on_timeout`（选填，`str`）两版均接受 `kill`、`pause`、`pause_filesystem`。preview 对 `pause_filesystem` 发送 `autoPause=true` 和 `autoPauseMemory=false`，与显式要求保存内存冲突。
  - **`auto_resume`（选填，`bool`）设置为 true 时，preview 要求显式选用暂停类到期动作。0.0.1 允许 `kill` 或 `pause`，对 `pause_filesystem` 要求省略或传 false。**
  - `request_timeout`（选填，`float | None`，秒）0.0.1 还将此超时用于读取 envd 版本，读取超时最多设为 5 秒。未配置超时或设为 0 时，该步骤使用 5 秒。

出参

- 新增
  - `sb.result.sandbox.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `sb.result.sandbox.resource_tags`（可缺，`list[ResourceTagInfo]`）实例的资源标签。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `sb.result.sandbox.created_at`（可缺，`str`）创建时间，RFC 3339 格式。
  - `sb.result.sandbox.updated_at`（可缺，`str`）更新时间，RFC 3339 格式。
  - `sb.result.sandbox.timeout`（可缺，`int`）生效的总时长，单位为秒，返回按规则调整后的值。
  - `sb.result.sandbox.idle_timeout`（可缺，`int`）显式设置的空闲时限，单位为秒。清除该设置后省略。
  - `sb.result.sandbox.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
- 删除
  - **`CloudResponseContractError.sandbox_id`（原可缺，`str`）preview 的创建回执有可核对的实例 ID、但其他字段无效时，异常可携带该 ID。0.0.1 的此异常不提供该属性。**
- 调整
  - **实际回包的扩展字段从 `sb.result.sandbox.extra_fields` 中的原始键名改为类型化属性。** 同一对象上可读 `alias`、`client_id`、`envd_version`、`account_id`、`user_id`、`memory_mb`（原 `memoryMB`）、`disk_size_mb`（原 `diskSizeMB`）、`sandbox_idle_timeout_in_seconds`、`secure`。缺失为 `UNSET`，显式空值为 `None`。
  - `sb.result.sandbox.template_name`（可缺，`str`）preview 从已核实的多规格模板创建时返回公开名称。0.0.1 使用服务回执提供的名称。
  - `sb`（必返，同步 `Sandbox`、异步 `AsyncSandbox`）创建时无需手填 envd 版本。preview 从连接回执中取得。0.0.1 优先使用回执提供的实际版本，缺少时可用已验证的地域地址、实例域名和令牌查询。**preview 的回执缺少版本时抛 `CloudResponseContractError`。0.0.1 读取不到版本时仍返回实例，使用 `commands`、`files`、`pty`、`is_running()`、`download_url()` 或 `upload_url()` 时抛 `DataConnectionUnavailable`。** 已确认端口域名时仍可用 `get_host(port)`。
  - `sb.result.code`　`str | None` → `str`（必返）。
  - `sb.result.message`　`str | None` → `str`（必返）。
  - `sb.result.request_id`　`str | None` → 非空 `str`（必返）。
  - `sb.result.sandbox.domain`（必返，`str`）实例接入域名。**preview 要求非空。0.0.1 接受空字符串，此时仍返回实例，不能使用该域名访问实例端口。**
  - `sb.result.sandbox.access_token`（必返，`str`）命令和文件操作使用的实例令牌。**preview 在实例明确关闭 envd 认证时可缺令牌。目标回执要求该字段，空字符串无法用于要求实例令牌的数据方法。**
  - `sb.result.sandbox.state`（必返，`str`）实例状态。preview 可能缺失。
  - `sb.result.sandbox.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `sb.result.sandbox.on_timeout`（必返，`str`）preview 可能缺失。**除 `kill`、`pause` 外，还可返回 `pause_filesystem`。**
  - `sb.result.sandbox.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`sb.result.sandbox.template_id`（可缺，`str`）preview 从已核实的多规格模板创建时返回默认档真实 ID，其他创建回执可能返回模板名。0.0.1 返回服务提供的模板 ID。**
  - `sb.result.sandbox.cpu`（可缺，`int | float`）vCPU 核数。**preview 只返回整数，0.0.1 也可返回小数。**
  - `sb.result.sandbox.memory_size`（可缺，`int`）两版均以 MB 表示内存规格。preview 直接读取实例网关的 `memoryMB` 数值。
  - `sb.result.sandbox.disk_size`（可缺，`int`）两版均以 MB 表示磁盘规格。preview 直接读取实例网关的 `diskSizeMB` 数值。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-connect" name="sdk-sandbox-connect"></a><code>client.Sandbox.connect</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `memory`（选填，`bool`）两版均提交显式值。preview 网关可拒绝 `False` 并返回请求 ID，目标 POP 在实例支持时可从已保存的文件系统恢复。
  - `timeout`（选填，`int`）两版均提交原秒数，省略由服务决定。目标 POP 的有效时长还须大于实例的空闲时限。
  - `request_timeout`（选填，`float | None`，秒）0.0.1 还将此超时用于读取 envd 版本，读取超时最多设为 5 秒。未配置超时或设为 0 时，该步骤使用 5 秒。

出参

- 新增
  - `sb.result.sandbox.template_name`（可缺，`str`）模板名称。
  - `sb.result.sandbox.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `sb.result.sandbox.resource_tags`（可缺，`list[ResourceTagInfo]`）实例的资源标签。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `sb.result.sandbox.created_at`（可缺，`str`）创建时间，RFC 3339 格式。
  - `sb.result.sandbox.updated_at`（可缺，`str`）更新时间，RFC 3339 格式。
  - `sb.result.sandbox.timeout`（可缺，`int`）生效的总时长，单位为秒，返回按规则调整后的值。
  - `sb.result.sandbox.idle_timeout`（可缺，`int`）显式设置的空闲时限，单位为秒。清除该设置后省略。
  - `sb.result.sandbox.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
- 调整
  - **实际回包的扩展字段从 `sb.result.sandbox.extra_fields` 中的原始键名改为类型化属性。** 同一对象上可读 `alias`、`client_id`、`envd_version`、`account_id`、`user_id`、`memory_mb`（原 `memoryMB`）、`disk_size_mb`（原 `diskSizeMB`）、`sandbox_idle_timeout_in_seconds`、`secure`。缺失为 `UNSET`，显式空值为 `None`。
  - `sb`（必返，同步 `Sandbox`、异步 `AsyncSandbox`）重连时无需手填 envd 版本。preview 从连接回执中取得。0.0.1 优先使用回执提供的实际版本，缺少时可用已验证的地域地址、实例域名和令牌查询。**preview 的回执缺少版本时抛 `CloudResponseContractError`。0.0.1 读取不到版本时仍返回实例，使用 `commands`、`files`、`pty`、`is_running()`、`download_url()` 或 `upload_url()` 时抛 `DataConnectionUnavailable`。** 已确认端口域名时仍可用 `get_host(port)`。
  - `sb.result.code`　`str | None` → `str`（必返）。
  - `sb.result.message`　`str | None` → `str`（必返）。
  - `sb.result.request_id`　`str | None` → 非空 `str`（必返）。
  - `sb.result.sandbox.domain`（必返，`str`）实例接入域名。**preview 要求非空。0.0.1 接受空字符串，此时仍返回实例，不能使用该域名访问实例端口。**
  - `sb.result.sandbox.access_token`（必返，`str`）命令和文件操作使用的实例令牌。**preview 在实例明确关闭 envd 认证时可缺令牌。目标回执要求该字段，空字符串无法用于要求实例令牌的数据方法。**
  - `sb.result.sandbox.state`（必返，`str`）实例状态。preview 可能缺失。
  - `sb.result.sandbox.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `sb.result.sandbox.on_timeout`（必返，`str`）preview 可能缺失。**除 `kill`、`pause` 外，还可返回 `pause_filesystem`。**
  - `sb.result.sandbox.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`sb.result.sandbox.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**
  - `sb.result.sandbox.cpu`（可缺，`int | float`）vCPU 核数。**preview 只返回整数，0.0.1 也可返回小数。**
  - `sb.result.sandbox.memory_size`（可缺，`int`）两版均以 MB 表示内存规格。preview 直接读取实例网关的 `memoryMB` 数值。
  - `sb.result.sandbox.disk_size`（可缺，`int`）两版均以 MB 表示磁盘规格。preview 直接读取实例网关的 `diskSizeMB` 数值。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-constructor" name="sdk-sandbox-constructor"></a><code>client.Sandbox(connection=...)</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `envd_version`（`str`）手动绑定时填写实例实际版本。preview 可从回执 `connection.sandbox.extra_fields["envdVersion"]` 取值。0.0.1 在服务提供该扩展字段时用 `connection.sandbox.envd_version` 读取，服务省略时须从实例取得。两版的 `create()` 和 `connect()` 也能用可选的 `envd_version` 覆盖新句柄的连接设置。

出参

- 调整
  - `sb.team_id`（必返，`str`）preview 手动传入的连接结果若缺少 Team ID，读取此属性或调用实例的控制方法会抛 `DataConnectionUnavailable`。0.0.1 的连接结果必含 Team ID。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-get-info" name="sdk-sandbox-get-info"></a><code>client.Sandbox.get_info</code><br>【可能不兼容变更】</td>
<td>

出参

- 删除
  - **`info.sandbox_domain`（可缺或空，`str | None`）、`info.network.https_ports`（可缺或空，`list[int] | None`）和 `info.network.egress_proxy` 中的 `address`、`username` 是 preview 的详情字段。0.0.1 的实例详情模型未声明这些字段。**

- 新增
  - `info.template_name`（可缺，`str`）模板名称。
  - `info.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `info.resource_tags`（可缺，`list[ResourceTagInfo]`）实例的资源标签。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `info.created_at`（可缺，`str`）创建时间，RFC 3339 格式。
  - `info.updated_at`（可缺，`str`）更新时间，RFC 3339 格式。
  - `info.timeout`（可缺，`int`）生效的总时长，单位为秒，返回按规则调整后的值。
  - `info.idle_timeout`（可缺，`int`）显式设置的空闲时限，单位为秒。清除该设置后省略。
  - `info.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
  - `info.api_metadata.envelope_fields["code"]`（必返，`str`）结果码。
  - `info.api_metadata.envelope_fields["message"]`（必返，`str`）结果消息。
  - `info.api_metadata.envelope_fields["requestId"]`（必返，非空 `str`）请求 ID。
- 调整
  - `info.envd_access_token`（可缺，`str | None`）读取详情返回的实例令牌。服务返回的网络规则可从 `info.network.rules` 读取。
  - `info.volume_mounts`（可缺，`list[SandboxVolumeMountInfo]`）读取本次返回的挂载，每项有卷名 `name` 和目录 `path`。
  - **实际回包的扩展字段从 `info.extra_fields` 中的原始键名改为类型化属性。** 同一对象上可读 `alias`、`client_id`、`envd_version`、`account_id`、`user_id`、`memory_mb`（原 `memoryMB`）、`disk_size_mb`（原 `diskSizeMB`）、`sandbox_idle_timeout_in_seconds`、`secure`。缺失为 `UNSET`，显式空值为 `None`。
  - `info.sandbox_id`（必返，`str`）两版成功时均返回实例 ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `info.state`（必返，`str`）**恢复中由 `running` 细分为 `resuming`。暂停中、暂停失败、恢复失败由 `paused` 细分为 `pausing`、`pause_fail`、`resume_fail`。preview 对终止实例抛 `CloudApiError`（404）。0.0.1 对仍可见的终止记录返回 `terminated`。** 已清除或不可见时仍抛 404。SDK 也可返回后续新增的状态字符串。
  - `info.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `info.on_timeout`（必返，`str`）preview 可能缺失。**除 `kill`、`pause` 外，还可返回 `pause_filesystem`。**
  - `info.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`info.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**
  - `info.cpu`（可缺，`int | float`）vCPU 核数。**preview 只返回整数，0.0.1 也可返回小数。**
  - `info.memory_size`（可缺，`int`）两版均以 MB 表示内存规格。preview 直接读取实例网关的 `memoryMB` 数值。
  - `info.disk_size`（可缺，`int`）两版均以 MB 表示磁盘规格。preview 直接读取实例网关的 `diskSizeMB` 数值。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-list" name="sdk-sandbox-list"></a><code>client.Sandbox.list</code><br>【可能不兼容变更】</td>
<td>

入参

- 删除
  - **`order`（原选填，`str`，取 `asc` 或 `desc`）与 `started_after`（原选填，`datetime | str`，ISO 8601）在 preview 随每页提交。杭州网关接受两项，实测未改变排序或排除早于给定时间的实例。0.0.1 列表未定义这两项。**
  - **`metadata`（原选填，`dict[str, str]`）**。0.0.1 的列表合同按模板、状态和资源标签筛选。
- 调整
  - **`template_name`（选填，非空 `str`）在 preview 中，未按 `metadata` 筛选时，可按云模板名精确查询历史实例。若首页为空且没有后续页，可凭模板读取权限按受管模板公开名查找各档。按非空 `metadata` 筛选时，模板须在当前 Team 可见。0.0.1 需要 `sandbox:ListTemplates` 权限，先在当前 Team 中查找同名普通模板，再按返回的模板标识查询实例。无匹配或匹配到多个不同的标识时会报错。另起分页器按名称续查时还需 `sandbox:GetTemplate` 权限。两版都与 `template_id` 互斥。**
  - `resource_tags`（选填，`list[dict]`）两版都可按标签键值筛选，也可与模板名称同传。preview 的非空标签使用 RAM 签名的区域 POP，不能与非空的实例元数据筛选同时使用。0.0.1 将标签直接传给目标 POP。
  - `template_id`（选填，非空 `str`）preview 首次查询需要 `sandbox:GetTemplate` 权限。省略 `metadata` 或传空字典时，普通模板和返回 `TemplateNotFound` 的历史模板都用 RAM 直接按原 ID 查询。多规格模板按成员 ID 匹配，带资源标签时使用 RAM，否则使用 Team Key。**0.0.1 按传入的模板 ID 查询，不再合并其他规格。**
  - `state`（选填，`list[str]`）省略时，preview 的 POP 查询默认取 `running` 和 `paused`，实例网关使用服务默认范围。**0.0.1 默认包括仍可见的 `terminated` 记录。** 只查运行中和已暂停的实例时，两版均可传 `state=["running", "paused"]`。
  - `next_token`（选填，`str | None`）**跨版本的游标不保证通用，升级后请从第一页开始查询。**

出参

- 删除
  - **`item.sandbox_domain`（可缺或空，`str | None`）、`item.network.https_ports`（可缺或空，`list[int] | None`）及 `item.network.egress_proxy` 中的 `address` 和 `username` 在 preview 按实际响应提供。0.0.1 实例列表项未声明这些字段。**

- 新增
  - `item.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `item.timeout`（可缺，`int`）生效的总时长，单位为秒，返回按规则调整后的值。
  - `item.idle_timeout`（可缺，`int`）显式设置的空闲时限，单位为秒。清除该设置后省略。
  - `item.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
- 调整
  - `item.resource_tags`（可缺，`list[ResourceTagInfo]`）以及 `item.created_at`、`item.updated_at`（可缺，`str`）在 preview 的区域 POP 返回这些字段时可读，0.0.1 直接读取目标 POP 的响应。
  - `item.volume_mounts`（可缺，`list[SandboxVolumeMountInfo]`）读取本次返回的挂载，每项有卷名 `name` 和目录 `path`。
  - **实际回包的扩展字段从 `item.extra_fields` 中的原始键名改为类型化属性。** 同一对象上可读 `alias`、`client_id`、`envd_version`、`account_id`、`user_id`、`memory_mb`（原 `memoryMB`）、`disk_size_mb`（原 `diskSizeMB`）、`sandbox_idle_timeout_in_seconds`、`secure`。缺失为 `UNSET`，显式空值为 `None`。
  - `item.template_name`（可缺，`str`）preview 的原生查询可返回实际云模板名，按成员 ID 确认多规格来源后可返回公开名。0.0.1 在未指定模板 ID 时也可返回服务提供的名称。
  - `page.max_results`（必返，`int`）preview 的原生名称、标签查询可返回云端页上限，按模板 ID 的实例网关查询返回本次请求的页上限。0.0.1 每页均返回，1–100，默认 20。
  - `item.sandbox_id`（必返，`str`）两版成功时均返回实例 ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `page.code`（业务结果码）preview 的实例网关页为 `None`，原生 POP 页可返回 `str`。0.0.1 必返 `str`。
  - `page.message`（业务结果说明）preview 的实例网关页为 `None`，原生 POP 页可返回 `str`。0.0.1 必返 `str`。
  - `page.request_id`　`str | None` → 非空 `str`（必返）。
  - `item.state`（必返，`str`）**与 preview 的实例网关相比，0.0.1 将恢复中从 `running` 细分为 `resuming`，将暂停中、暂停失败、恢复失败从 `paused` 细分为 `pausing`、`pause_fail`、`resume_fail`。** SDK 也可返回后续新增的状态字符串。
  - `item.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `item.on_timeout`（必返，`str`）preview 可能缺失。**除 `kill`、`pause` 外，还可返回 `pause_filesystem`。**
  - `item.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`item.template_id`（可缺，`str`）preview 按多规格模板 ID 筛选并核实来源后返回默认档真实 ID。其余查询可能返回模板名。0.0.1 返回服务提供的模板 ID。**
  - `item.cpu`（可缺，`int | float`）vCPU 核数。**preview 只返回整数，0.0.1 也可返回小数。**
  - `item.memory_size`（可缺，`int`）两版均以 MB 表示内存规格。preview 直接读取实例网关或 POP 返回的数值。
  - `item.disk_size`（可缺，`int`）两版均以 MB 表示磁盘规格。preview 直接读取实例网关或 POP 返回的数值。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-update" name="sdk-sandbox-update"></a><code>client.Sandbox.update</code><br>【可能不兼容变更】</td>
<td>

入参

- 删除
  - **`network.https_ports`（原选填，`list[int]`）在 preview 可递交到运行中实例的网络更新接口。0.0.1 的网络更新对象未定义此项。**

- 新增
  - `idle_timeout`（选填，`int | None`）空闲时限，单位为秒。至少为 1，须小于有效总时长。`None` 清除显式设置，省略保留当前值。
  - `volume_mounts`（选填，`list[dict]`）完整挂载列表，1–50 项。原有项和顺序须保留，新项加在末尾，挂载路径不能重复。
    - `name`（每项必填，`str`）当前 Team 的卷名，至少 1 个字符。
    - `path`（每项必填，`str`）实例内的绝对路径。目录须唯一，不能是根目录、受保护的系统目录（如 `/bin`、`/opt`、`/var`、`/dev`）或隐藏目录。
- 调整
  - 0.0.1 以完整有序的挂载列表更新。preview 的独立追加方法只提交本次新增的命名卷或内联挂载。
  - `sandbox_id`（必填，非空 `str`）**0.0.1 仅允许更新当前 Team 中由 POP 创建的运行中实例。可见且未终止的实例若由 E2B 接口创建，或创建来源缺失、未知，更新时返回 403。二代实例也受此限制。** 符合来源要求的暂停实例更新 `timeout` 时，**preview 可返回 404，0.0.1 返回 409。** 已终止或不可见的实例返回 404。
  - `timeout`（选填，`int`）两版均提交原秒数。目标与 `idle_timeout` 同传时，按 POP 合同计算的有效总时长须更大。
  - `network`（选填，`dict`）preview 每次只能更新 `network` 或 `timeout` 之一。0.0.1 可与本方法的其他更新项同传。传入的网络配置整体替换现有出站配置。

出参

- 新增
  - `info.sandbox_id`（必返，`str`）实例 ID。
  - `info.team_id`（必返，`str`）所属 Team ID。
  - `info.state`（必返，`str`）实例当前状态。
  - `info.on_timeout`（必返，`str`）到期动作，`kill`、`pause` 或 `pause_filesystem`。
  - `info.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。
  - `info.template_id`（可缺，`str`）模板 ID。
  - `info.cpu`（可缺，`int | float`）vCPU 核数，可含小数。
  - `info.memory_size`（可缺，`int`）内存容量，单位为 MB。
  - `info.disk_size`（可缺，`int`）磁盘容量，单位为 MB。
  - `info.started_at`（可缺，`str`）启动时间，RFC 3339 格式。
  - `info.end_at`（可缺，`str`）预计到期时间，RFC 3339 格式。
  - `info.metadata`（可缺，`dict[str, str]`）实例的用户元数据。
  - `info.network`（可缺，`SandboxNetworkInfo`）实例的网络配置。
    - `allow_public_traffic`（可缺，`bool`）是否允许公网免令牌访问。
    - `mask_request_host`（可缺，`str`）请求使用的 Host 掩码。
    - `allow_internet_access`（可缺，`bool`）是否开启互联网出站访问。
    - `allow_out`（可缺，`list[str]`）允许的出站目标。
    - `deny_out`（可缺，`list[str]`）拒绝的出站目标。
  - `info.template_name`（可缺，`str`）模板名称。
  - `info.snapshot_id`（可缺，`str`）源快照 ID。
  - `info.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `info.resource_tags`（可缺，`list[ResourceTagInfo]`）实例的资源标签。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `info.created_at`（可缺，`str`）创建时间，RFC 3339 格式。
  - `info.updated_at`（可缺，`str`）更新时间，RFC 3339 格式。
  - `info.timeout`（可缺，`int`）生效的总时长，单位为秒，返回按规则调整后的值。
  - `info.idle_timeout`（可缺，`int`）显式设置的空闲时限，单位为秒。清除该设置后省略。
  - `info.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
  - `info.api_metadata.envelope_fields["code"]`（必返，`str`）结果码。
  - `info.api_metadata.envelope_fields["message"]`（必返，`str`）结果消息。
  - `info.api_metadata.envelope_fields["requestId"]`（必返，非空 `str`）请求 ID。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-append-mounts" name="sdk-sandbox-append-mounts"></a><code>client.Sandbox.append_mounts</code><br>【可能不兼容变更】</td>
<td>

- 删除
  - **preview 独立追加方法及其本次追加回执**。按需接收 `named_volume_mounts`（`list[SandboxVolumeMountOptions]`）与 `inline_volume_mounts`（`InlineVolumeMountsOptions`）。成功的空正文可以取得追加请求自己的 HTTP 状态和请求 ID。
  - 迁移已注册卷时使用 `Sandbox.update` 的 `volume_mounts`，传入完整的有序目标列表，原有挂载需保留为前缀。目标合同没有 OSS、AgenticFS、AgenticBucket、JuiceFS 的独立运行时内联追加入口。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-pause" name="sdk-sandbox-pause"></a><code>client.Sandbox.pause</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `memory`（选填，`bool`）两版均提交显式值。杭州 preview 对二代实例的 `memory=False` 请求返回过 204，0.0.1 合同也允许此值。具体保存和恢复结果取决于实例与服务。

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`（必返，`str`）preview 的空结果 `{}` 上为 `None`。0.0.1 必含字典键 `"message"`。
  - `result.request_id`（必返，`str`）preview 的空结果 `{}` 上仍可能读到请求 ID。0.0.1 必含字典键 `"request_id"`。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-kill" name="sdk-sandbox-kill"></a><code>client.Sandbox.kill</code><br>【可能不兼容变更】</td>
<td>

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`（必返，`str`）preview 的空结果 `{}` 上为 `None`。0.0.1 必含字典键 `"message"`。
  - `result.request_id`（必返，`str`）preview 的空结果 `{}` 上仍可能读到请求 ID。0.0.1 必含字典键 `"request_id"`。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-allocate-l4-endpoint" name="sdk-sandbox-allocate-l4-endpoint"></a><code>client.Sandbox.allocate_l4_endpoint</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`sandbox_id`（必填，`str`）preview 要求 Team API Key 有 `sandbox-endpoint:allocate` 权限。0.0.1 使用有权为该实例分配私网端口的 RAM 身份。**

出参

- 新增
  - `result.api_metadata.envelope_fields["code"]`（必返，`str`）结果码。
  - `result.api_metadata.envelope_fields["message"]`（必返，`str`）结果消息。
  - `result.api_metadata.envelope_fields["requestId"]`（必返，非空 `str`）请求 ID。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-create" name="sdk-template-create"></a><code>client.Template.create</code><br>【可能不兼容变更】</td>
<td>

入参

- 新增
  - `client_token`（选填，非空 `str`）创建请求的去重标识。服务支持时，有效期为首次受理后 24 小时。
- 删除
  - **`runtime_config["sandbox_config"]["generation"]`（原选填，`int`）是 preview 的运行代际写入参数。按 0.0.1 接口约定，创建普通模板时固定使用二代，Layer 使用独立的创建规则。**
  - **`build_config["envd_inject"]["enabled"]`（传入注入配置时必填，`bool`）是 preview 的 envd 注入开关。0.0.1 的创建和更新合同均省略此输入。**
  - **`build_config["registry_type"]`（原选填，`str`）0.0.1 的源镜像配置移除此字段。**
  - **`build_config["acr_instance_id"]`（原选填，`str`）0.0.1 移除指定源 ACR 企业版实例 ID 的参数。**
  - **`build_config["copy"]`（原选填，`TemplateImageCopyConfig`）0.0.1 移除镜像复制目标配置。**
  - **`build_config["copy"]["enabled"]`（原必填，`bool`）随复制配置移除。是否启用复制。**
  - **`build_config["copy"]["image"]`（原选填，`str`）随复制配置移除。目标镜像地址。**
  - **`build_config["copy"]["registry_type"]`（原选填，`str`）随复制配置移除。目标仓库类型。**
  - **`build_config["copy"]["acr_instance_id"]`（原选填，`str`）随复制配置移除。目标 ACR 企业版实例 ID。**
  - **`build_config["copy"]["registry_config"]`（原选填，`TemplateCopyRegistryConfig`）随复制配置移除。目标认证、TLS 和 VPC 配置。**
- 调整
  - **普通模板 `build_config.steps` 的步骤在 preview 可独立省略 `type`、`args`，也可传空步骤。0.0.1 每个步骤须提供类型和字符串参数数组，并按 USER、WORKDIR、ENV、RUN 的各自格式填写。非空步骤适用于 linux-amd64，归一化步骤总长度最多 16 KiB。**
  - **`build_config` 及其中的 `image` 在 preview 可省略，动作与源镜像字段可单独提交。0.0.1 创建普通或 Layer 模板时两项均必填。Layer 的构建仅接受源镜像、仓库和 VPC 配置，运行配置 `runtime_config` 只能省略或显式置空。**
  - **`team_id`（`str`）从普通模板的选填项改为必填。preview 单次创建只需 `sandbox:CreateTemplate`，多规格创建还需 `sandbox:ListTemplates`。0.0.1 按指定 Team 创建一个模板，需 `sandbox:CreateTemplate`。**

出参

- 新增
  - `result.template.team_id`（必返，`str`）所属 Team ID。
  - `result.template.resource_tags`（必返，`list[TemplateInfoResourceTagsItem]`）资源标签。没有标签时为 `[]`。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `result.template.status`（必返，`PublicTemplateStatusInfo`）模板状态。
    - `state`（必返，`str`）取 `building`、`ready`、`updating`、`updateFailed` 或 `error`。
    - `finished_at`（可缺，`str`）完成时间，UTC RFC 3339 格式。仅在已记录时间且状态为就绪、更新失败或首次构建失败时返回。
    - `reason`（可缺，`PublicTemplateStatusReasonInfo`）状态说明。
      - `message`（可缺，`str`）原因说明。
      - `step`（可缺，`str`）对应步骤。
  - `result.template.qos`（普通模板必返，`str`）模板套餐，取 `economy`、`default` 或 `performance`。Layer 模板省略。
  - `result.template.template_type`（`str`）preview 的写入回执可能只有模板 ID，类型为 `UNSET`。0.0.1 返回完整模板，普通模板为 `default`，Layer 模板为 `layer`。
  - `result.template.team_name`（可缺，`str`）所属 Team 名称。
  - `result.template.resource_group_id`（可缺，`str`）资源组 ID。
  - `result.template.created_time`（可缺，`str`）创建时间，UTC RFC 3339 格式。
  - `result.template.runtime_config`（可缺，`PublicTemplateRuntimeConfigInfo`）运行配置。
    - `cpu`（可缺，`int | float`）vCPU 核数。
    - `memory_size`（可缺，`int`）内存，单位 MB。
    - `disk_size`（可缺，`int`）磁盘容量，单位 MB。
    - `allow_internet_access`（可缺，`bool`）是否允许访问公网。
    - `allowed_vpcs`（可缺，`list[str]`）允许访问的来源 VPC ID。
    - `egress_vpc_config`（可缺，`PublicTemplateVPCConfigInfo`）出站 VPC 配置。
      - `vpc_id`（可缺，`str`）VPC ID。
      - `v_switch_ids`（可缺，`list[str]`）交换机 ID。
      - `security_group_id`（可缺，`str`）安全组 ID。
      - `role`（可缺，`str`）VPC 访问角色。
    - `log_config`（可缺，`PublicTemplateLogConfigInfo`）日志配置。
      - `project`（可缺，`str`）日志项目名称。
      - `logstore`（可缺，`str`）日志库名称。
  - `result.template.build_config`（可缺，`PublicTemplateBuildConfigInfo`）构建配置。
    - `image`（可缺，`str`）源镜像地址。
    - `os_type`（可缺，`str`）操作系统类型。
    - `start_command`（可缺，`str`）启动命令。
    - `ready_command`（可缺，`str`）就绪检查命令。
    - `steps`（可缺，`list[PublicTemplateStepInfo]`）按顺序执行的构建步骤。
      - `type`（每项可缺，`str`）指令类型，取 `USER`、`WORKDIR`、`ENV` 或 `RUN`。
      - `args`（每项可缺，`list[str]`）指令参数。
    - `install_storage_clients`（可缺，`bool`）是否安装存储客户端。
    - `network_config`（可缺，`PublicTemplateBuildNetworkConfigInfo`）构建时使用的网络。
      - `vpc_id`（可缺，`str`）VPC ID。
      - `v_switch_id`（可缺，`str`）交换机 ID。
      - `security_group_id`（可缺，`str`）安全组 ID。
- 调整
  - **从 preview 多规格回执的 `result.api_metadata.template_writes` 可读取每档的操作、模板 ID、服务请求 ID 和 HTTP 状态。0.0.1 每次处理一个模板，其写请求 ID 在 `result.api_metadata.request_id`。**
  - 服务在模板回包附加这些字段时，可从 `result.template` 读取 `runtime_config.sandbox_config.generation`、`build_config.envd_inject.enabled`、`build_config.acr_instance_id`、`build_config.copy`。复制配置含 `enabled`、`image`、`registry_type`、`acr_instance_id`。
  - `result.template.name`（必返，`str`）preview 在多规格模板回执中返回公开名称。0.0.1 的普通模板和 Layer 模板回执均返回名称。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-get-info" name="sdk-template-get-info"></a><code>client.Template.get_info</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `template_id`（必填，`str`）preview 查询普通模板需 `sandbox:GetTemplate`，查询多规格模板还需 `sandbox:ListTemplates`。0.0.1 用 `sandbox:GetTemplate` 查询指定 ID。按接口约定，可查询二代普通模板及 Layer。**查询一代或代际无法确认的普通模板时返回 404。**

出参

- 新增
  - `result.template.qos`（普通模板必返，`str`）套餐，取 `economy`、`default` 或 `performance`。
- 调整
  - 服务在模板回包附加这些字段时，可从 `result.template` 读取 `runtime_config.sandbox_config.generation`、`build_config.envd_inject.enabled`、`build_config.acr_instance_id`、`build_config.copy`。复制配置含 `enabled`、`image`、`registry_type`、`acr_instance_id`。
  - `result.template.team_id`（必返，`str`）两版成功时均返回 Team ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `result.template.template_id`（必返，`str`）preview 的普通模板回执返回传入的 ID。用任一成员 ID 查询多规格模板时，回执返回默认档真实 ID。**0.0.1 在历史模板缺少不透明 ID 时返回模板名。**
  - `result.template.name`（`str`）模板名称，可缺 → 必返。
  - `result.template.resource_tags`（`list[TemplateInfoResourceTagsItem]`）标签列表，可缺 → 必返。无标签时为 `[]`。
  - `result.template.status`（`PublicTemplateStatusInfo`）可缺 → 必返，可以直接读取 `state`。
    - `state`（必返，`str`）**`error` 也可能表示删除失败。**
  - `result.template.template_type`（`str`）两版都保留服务返回的类型。旧模板记录省略类型时，SDK 返回 `default`。
  - `result.template.runtime_config`（可缺，`PublicTemplateRuntimeConfigInfo`）0.0.1 在更新中或更新失败时可返回已受理的运行配置。
  - `result.template.build_config`（可缺，`PublicTemplateBuildConfigInfo`）0.0.1 在更新中或更新失败时可返回已受理的构建配置。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-list" name="sdk-template-list"></a><code>client.Template.list</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `prefix`（选填，`str`）仍可按名称前缀区分大小写筛选。0.0.1 在读取每页后按服务返回的模板名筛选，并保留服务游标。preview 多规格按创建时的公开名称筛选。省略或传空字符串时保留其他筛选条件。续页沿用首次传入的前缀。
  - **`next_token`（选填，`str | None`）两版的分页游标不保证通用。**

出参

- 新增
  - `item.qos`（普通模板必返，`str`）套餐，取 `economy`、`default` 或 `performance`。
- 调整
  - `page.templates`（必返，`list[TemplateInfo]`）**按 0.0.1 接口约定，列表只包含有权查看的二代普通模板和 Layer。一代及代际无法确认的普通模板不在列表中。**
  - 服务在模板回包附加这些字段时，可从 `item` 读取 `runtime_config.sandbox_config.generation`、`build_config.envd_inject.enabled`、`build_config.acr_instance_id`、`build_config.copy`。复制配置含 `enabled`、`image`、`registry_type`、`acr_instance_id`。
  - 调用 `pager.next_items()` 后，从 `pager.last_metadata.request_id` 读取本页请求 ID。当本页没有前缀匹配项且服务返回游标时，可以继续读取下一页。
  - `page.code`（`str | None`，缺省为 `None`）preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `item.team_id`（必返，`str`）两版成功时均返回 Team ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `item.name`（`str`）模板名称，可缺 → 必返。
  - `item.template_id`（必返，`str`）0.0.1 优先返回模板 ID。**历史模板缺少此 ID 时返回模板名。**
  - `item.resource_tags`（`list[TemplateInfoResourceTagsItem]`）标签列表，可缺 → 必返。无标签时为 `[]`。
  - `item.status`（`PublicTemplateStatusInfo`）可缺 → 必返，可以直接读取 `state`。
    - `state`（必返，`str`）**`error` 也可能表示删除失败。**
  - `item.template_type`（`str`）两版都保留服务返回的类型。旧模板记录省略类型时，SDK 返回 `default`。
  - `item.runtime_config`（可缺，`PublicTemplateRuntimeConfigInfo`）0.0.1 在更新中或更新失败时可返回已受理的运行配置。
  - `item.build_config`（可缺，`PublicTemplateBuildConfigInfo`）0.0.1 在更新中或更新失败时可返回已受理的构建配置。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-update" name="sdk-template-update"></a><code>client.Template.update</code><br>【可能不兼容变更】</td>
<td>

入参

- 删除
  - **`physical_only`（preview 选填，`bool`）在 0.0.1 移除。0.0.1 直接向传入的物理模板 ID 发出写请求。**
  - **`runtime_config["sandbox_config"]["generation"]`（原选填，`int`）是 preview 的运行代际写入参数。0.0.1 的创建和更新合同均省略此输入。**
  - **`build_config["envd_inject"]["enabled"]`（原选填，`bool`）是 preview 的 envd 注入开关。0.0.1 的创建和更新合同均省略此输入。**
  - **`build_config["registry_type"]`（原选填，`str`）0.0.1 的源镜像配置移除此字段。**
  - **`build_config["acr_instance_id"]`（原选填，`str`）0.0.1 移除指定源 ACR 企业版实例 ID 的参数。**
  - **`build_config["copy"]`（原选填，`TemplateImageCopyUpdateConfig`）0.0.1 移除镜像复制目标配置。**
  - **`build_config["copy"]["enabled"]`（原选填，`bool`）随复制配置移除。是否启用复制。**
  - **`build_config["copy"]["image"]`（原选填，`str`）随复制配置移除。目标镜像地址。**
  - **`build_config["copy"]["registry_type"]`（原选填，`str`）随复制配置移除。目标仓库类型。**
  - **`build_config["copy"]["acr_instance_id"]`（原选填，`str`）随复制配置移除。目标 ACR 企业版实例 ID。**
  - **`build_config["copy"]["registry_config"]`（原选填，`TemplateCopyRegistryConfig`）随复制配置移除。目标认证、TLS 和 VPC 配置。**
  - **`build_config["os_type"]`（原选填，`str`）0.0.1 只在创建时接受操作系统类型。**
- 调整
  - **普通模板 `build_config.steps` 的步骤在 preview 可独立省略 `type`、`args`，也可传空步骤。0.0.1 每个步骤须提供类型和字符串参数数组，并按 USER、WORKDIR、ENV、RUN 的各自格式填写。非空步骤适用于 linux-amd64，归一化步骤总长度最多 16 KiB。**
  - **`qos`（选填，`str` → `str | None`）preview 可传 `eco`、`std`、`pro`，可与运行或构建配置同时更新。0.0.1 普通模板单独更新该字段，取 `economy`、`default` 或 `performance`，传 `None` 恢复继承 Team 套餐。**
  - `template_id`（必填，`str`）preview 默认需要 `sandbox:GetTemplate` 和 `sandbox:UpdateTemplate`，操作多规格模板还需 `sandbox:ListTemplates`。指定 `physical_only=True` 对单个云模板 ID 写入时只需 `sandbox:UpdateTemplate`。0.0.1 只需 `sandbox:UpdateTemplate`，按传入的 ID 操作单个模板。**按 0.0.1 接口约定，仅可更新符合条件的二代普通模板。对一代、代际无法确认的普通模板或 Layer，即使只改 `qos` 也会返回 400。**
  - `runtime_config`（选填，`dict | None`）可传 `None` 恢复整组默认配置，也可单独清除下列字段。
    - `cpu`（选填，`int | float | None`）vCPU 核数，有值时须为正整数，如 `2` 或 `2.0`。
    - `memory_size`（选填，`int | None`）内存容量，至少 1 MB。
    - `disk_size`（选填，`int | None`）磁盘容量，至少 1 MB。
    - `allow_internet_access`（选填，`bool | None`）是否允许访问公网。
    - `allowed_vpcs`（选填，`list[str] | None`）允许访问的 VPC ID 列表。`[]` 清空列表。
    - `egress_vpc_config`（选填，`dict | None`）出站 VPC 配置。
      - `vpc_id`（选填，`str | None`）VPC ID。
      - `v_switch_ids`（选填，`list[str] | None`）交换机 ID 列表。
      - `security_group_id`（选填，`str | None`）安全组 ID。
      - `role`（选填，`str | None`）VPC 访问角色。
    - `log_config`（选填，`dict | None`）日志配置。
      - `project`（选填，`str | None`）日志项目名。
      - `logstore`（选填，`str | None`）日志库名。
  - `build_config`（选填，`dict | None`）可传 `None` 清除整组覆盖并保留 `os_type`，也可单独清除下列字段。
    - `image`（选填，`str | None`）镜像地址。
    - `start_command`（选填，`str | None`）启动命令，UTF-8 最多 16 KiB。
    - `ready_command`（选填，`str | None`）就绪检查命令，UTF-8 最多 16 KiB。
    - `steps`（选填，`list[TemplateBuildStepOptions] | None`）构建步骤。传 `None` 清除已设置的步骤。
      - `type`（每项必填，`str`）指令类型，取 `USER`、`WORKDIR`、`ENV` 或 `RUN`。
      - `args`（每项必填，`list[str]`）按指令顺序排列的参数。每个字符串都不能包含空字符（`\0`）。
    - `install_storage_clients`（选填，`bool | None`）是否安装存储客户端。
    - `network_config`（选填，`dict | None`）构建时使用的网络。
      - `vpc_id`（选填，`str | None`）VPC ID。
      - `v_switch_id`（选填，`str | None`）交换机 ID。
      - `security_group_id`（选填，`str | None`）安全组 ID。
    - `registry_config`（选填，`dict | None`）镜像仓库配置。
      - `auth_config`（选填，`dict | None`）仓库凭据。
        - `user_name`（选填，`str | None`）用户名。
        - `password`（选填，`str | None`）密码。
      - `cert_config`（选填，`dict | None`）仓库证书配置。
        - `insecure`（选填，`bool | None`）是否允许不安全的镜像仓库连接。

出参

- 新增
  - `result.template.team_id`（必返，`str`）所属 Team ID。
  - `result.template.resource_tags`（必返，`list[TemplateInfoResourceTagsItem]`）资源标签。没有标签时为 `[]`。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `result.template.status`（必返，`PublicTemplateStatusInfo`）模板状态。
    - `state`（必返，`str`）取 `building`、`ready`、`updating`、`updateFailed` 或 `error`。
    - `finished_at`（可缺，`str`）完成时间，UTC RFC 3339 格式。仅在已记录时间且状态为就绪、更新失败或首次构建失败时返回。
    - `reason`（可缺，`PublicTemplateStatusReasonInfo`）状态说明。
      - `message`（可缺，`str`）原因说明。
      - `step`（可缺，`str`）对应步骤。
  - `result.template.qos`（必返，`str`）模板套餐，取 `economy`、`default` 或 `performance`。
  - `result.template.template_type`（`str`）preview 的写入回执可能只有模板 ID，类型为 `UNSET`。按 0.0.1 接口约定，更新成功时返回 `default`。
  - `result.template.team_name`（可缺，`str`）所属 Team 名称。
  - `result.template.resource_group_id`（可缺，`str`）资源组 ID。
  - `result.template.created_time`（可缺，`str`）创建时间，UTC RFC 3339 格式。
  - `result.template.runtime_config`（可缺，`PublicTemplateRuntimeConfigInfo`）运行配置，可包含最近一次已受理的值。
    - `cpu`（可缺，`int | float`）vCPU 核数。
    - `memory_size`（可缺，`int`）内存，单位 MB。
    - `disk_size`（可缺，`int`）磁盘容量，单位 MB。
    - `allow_internet_access`（可缺，`bool`）是否允许访问公网。
    - `allowed_vpcs`（可缺，`list[str]`）允许访问的来源 VPC ID。
    - `egress_vpc_config`（可缺，`PublicTemplateVPCConfigInfo`）出站 VPC 配置。
      - `vpc_id`（可缺，`str`）VPC ID。
      - `v_switch_ids`（可缺，`list[str]`）交换机 ID。
      - `security_group_id`（可缺，`str`）安全组 ID。
      - `role`（可缺，`str`）VPC 访问角色。
    - `log_config`（可缺，`PublicTemplateLogConfigInfo`）日志配置。
      - `project`（可缺，`str`）日志项目名称。
      - `logstore`（可缺，`str`）日志库名称。
  - `result.template.build_config`（可缺，`PublicTemplateBuildConfigInfo`）构建配置，可包含最近一次已受理的值。
    - `image`（可缺，`str`）源镜像地址。
    - `os_type`（可缺，`str`）操作系统类型。
    - `start_command`（可缺，`str`）启动命令。
    - `ready_command`（可缺，`str`）就绪检查命令。
    - `steps`（可缺，`list[PublicTemplateStepInfo]`）按顺序执行的构建步骤。
      - `type`（每项可缺，`str`）指令类型，取 `USER`、`WORKDIR`、`ENV` 或 `RUN`。
      - `args`（每项可缺，`list[str]`）指令参数。
    - `install_storage_clients`（可缺，`bool`）是否安装存储客户端。
    - `network_config`（可缺，`PublicTemplateBuildNetworkConfigInfo`）构建时使用的网络。
      - `vpc_id`（可缺，`str`）VPC ID。
      - `v_switch_id`（可缺，`str`）交换机 ID。
      - `security_group_id`（可缺，`str`）安全组 ID。
- 调整
  - **从 preview 多规格回执的 `result.api_metadata.template_writes` 可读取每档的操作、模板 ID、服务请求 ID 和 HTTP 状态。0.0.1 每次处理一个模板，其写请求 ID 在 `result.api_metadata.request_id`。**
  - 服务在模板回包附加这些字段时，可从 `result.template` 读取 `runtime_config.sandbox_config.generation`、`build_config.envd_inject.enabled`、`build_config.acr_instance_id`、`build_config.copy`。复制配置含 `enabled`、`image`、`registry_type`、`acr_instance_id`。
  - `result.template.name`（必返，`str`）preview 在多规格模板回执中返回公开名称。0.0.1 更新成功时返回普通模板名称。
  - `result.template.template_id`（必返，`str`）preview 的普通模板回执返回传入的 ID。用任一成员 ID 更新多规格模板时，回执返回默认档真实 ID。**0.0.1 在历史模板缺少不透明 ID 时返回模板名。**
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-delete" name="sdk-template-delete"></a><code>client.Template.delete</code><br>【可能不兼容变更】</td>
<td>

入参

- 删除
  - **`physical_only`（preview 选填，`bool`）在 0.0.1 移除。0.0.1 直接向传入的物理模板 ID 发出写请求。**
- 调整
  - `template_id`（必填，`str`）preview 默认需要 `sandbox:GetTemplate` 和 `sandbox:DeleteTemplate`，操作多规格模板还需 `sandbox:ListTemplates`。指定 `physical_only=True` 对单个云模板 ID 写入时只需 `sandbox:DeleteTemplate`。0.0.1 只需 `sandbox:DeleteTemplate`，按传入的 ID 删除单个模板。按接口约定，删除 Layer 须通过权限和引用检查。**删除一代或代际无法确认的普通模板时返回 404。**

出参

- 调整
  - **从 preview 多规格回执的 `result.api_metadata.template_writes` 可读取每档的操作、模板 ID、服务请求 ID 和 HTTP 状态。0.0.1 每次处理一个模板，其写请求 ID 在 `result.api_metadata.request_id`。**
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-create" name="sdk-team-create"></a><code>client.Team.create</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`qos`（选填，`str`）preview 接受 `eco`、`std`、`pro`、`ent`。0.0.1 使用 `economy`、`default`、`performance`，升级时按目标套餐选值。**



出参

- 调整
  - `result.team.qos`（可缺，`str`）团队套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-get-info" name="sdk-team-get-info"></a><code>client.Team.get_info</code><br>【可能不兼容变更】</td>
<td>

出参

- 新增
  - `result.extra_fields`（`dict[str, Any]`）可读取服务在团队详情之外额外返回的字段，保留原字段名。preview 在此处返回 `{}`。
  - `result.team.extra_fields`（`dict[str, Any]`）可读取团队对象内额外返回的字段。preview 在此处返回 `{}`。

- 调整
  - `result.team.qos`（可缺，`str`）团队套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-list" name="sdk-team-list"></a><code>client.Team.list</code><br>【可能不兼容变更】</td>
<td>

入参

- 删除
  - **`page_number`（原选填，`int`）是 preview 的独立页码参数，与 `next_token` 互斥。**

- 调整
  - `next_token`（选填，`str | None`）两版查询首页时均可省略，按 `pages.has_next` 调用 `pages.next_items()` 续页。**preview 接受十进制页号字符串，如 `"2"`。0.0.1 手动续页时须原样传回本版同一查询返回的游标。**
  - **`qos`（选填，`str`）preview 接受 `eco`、`std`、`pro`、`ent`。0.0.1 使用 `economy`、`default`、`performance`，升级时按目标套餐选值。**

出参

- 删除
  - **`pages.last_metadata.envelope_fields["pageNumber"]`（`int`）页码。**
  - **`pages.last_metadata.envelope_fields["pageSize"]`（`int`）每页数量。**
  - **`pages.last_metadata.envelope_fields["total"]`（`int`）总数。**
- 调整
  - `pages.next_token`（`str | None`）preview 返回下一页的页号字符串，如 `"2"`。0.0.1 返回服务游标。两版读完末页后均为 `None`。
  - `page.code`（`str | None`，缺省为 `None`）preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `item.qos`（可缺，`str`）团队套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - **`page.teams`（`list[TeamInfo]`）缺省时，`next_items()` 的异常由 `CloudResponseContractError` 改为 `PaginationContractError`。**
  - **`page.total`（`int`）团队总数，必返 → 可缺。**
  - `page.max_results`（`int`）每页数量上限。 **必返 → SDK 允许缺失。** 服务约定在游标分页时返回。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-update" name="sdk-team-update"></a><code>client.Team.update</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`qos`（选填，`str`）preview 接受 `eco`、`std`、`pro`、`ent`。0.0.1 使用 `economy`、`default`、`performance`，升级时按目标套餐选值。**



出参

- 调整
  - `result.team.qos`（可缺，`str`）团队套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-delete" name="sdk-team-delete"></a><code>client.Team.delete</code><br>【可能不兼容变更】</td>
<td>

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-create" name="sdk-apikey-create"></a><code>client.ApiKey.create</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`team_id`（str）从可省略改为必填，用于目标 POP 路径。**

出参

- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-get-info" name="sdk-apikey-get-info"></a><code>client.ApiKey.get_info</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`team_id`（str）从可省略改为必填，用于目标 POP 路径。**

出参

- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-list" name="sdk-apikey-list"></a><code>client.ApiKey.list</code><br>【可能不兼容变更】</td>
<td>

入参

- 删除
  - **`page_number`（原选填，`int`）是 preview 的独立页码参数，与 `next_token` 互斥。**

- 调整
  - `next_token`（选填，`str | None`）两版查询首页时均可省略，按 `pages.has_next` 调用 `pages.next_items()` 续页。**preview 接受十进制页号字符串，如 `"2"`。0.0.1 手动续页时须原样传回本版同一查询返回的游标。**
  - **`team_id`（str）从可省略改为必填，用于目标 POP 路径。**

出参

- 删除
  - **`pages.last_metadata.envelope_fields["pageNumber"]`（`int`）页码。**
  - **`pages.last_metadata.envelope_fields["pageSize"]`（`int`）每页数量。**
  - **`pages.last_metadata.envelope_fields["total"]`（`int`）总数。**
- 调整
  - `pages.next_token`（`str | None`）preview 返回下一页的页号字符串，如 `"2"`。0.0.1 返回服务游标。两版读完末页后均为 `None`。
  - `page.code`（`str | None`，缺省为 `None`）preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `item.team_qos`（可缺，`str`）所属团队的套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - **`page.api_keys`（`list[ApiKeyInfo]`）缺省时，`next_items()` 的异常由 `CloudResponseContractError` 改为 `PaginationContractError`。**
  - **`page.max_results`（`int`）每页数量上限，必返 → 可缺。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-update" name="sdk-apikey-update"></a><code>client.ApiKey.update</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`team_id`（str）从可省略改为必填，用于目标 POP 路径。**
  - `api_key_id`（必填，`str`）preview 需要 `sandbox:DescribeApiKey` 和 `sandbox:UpdateApiKey`。0.0.1 只需后者。

出参

- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-reset" name="sdk-apikey-reset"></a><code>client.ApiKey.reset</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`team_id`（str）从可省略改为必填，用于目标 POP 路径。**
  - `api_key_id`（必填，`str`）preview 需要 `sandbox:DescribeApiKey` 和 `sandbox:ResetApiKey`。0.0.1 只需后者。

出参

- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-delete" name="sdk-apikey-delete"></a><code>client.ApiKey.delete</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`team_id`（str）从可省略改为必填，用于目标 POP 路径。**
  - `api_key_id`（必填，`str`）preview 需要 `sandbox:DescribeApiKey` 和 `sandbox:DeleteApiKey`。0.0.1 只需后者。

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-quota-get-info" name="sdk-quota-get-info"></a><code>client.Quota.get_info</code><br>【可能不兼容变更】</td>
<td>

出参

- 调整
  - `result.quota.memory_size`（可缺，`int`，MB）preview 的正值是 1024 的倍数。**0.0.1 可返回其他整 MB 值，例如 1537。**
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-quota-list" name="sdk-quota-list"></a><code>client.Quota.list</code><br>【可能不兼容变更】</td>
<td>

出参

- 调整
  - `page.code`（`str | None`，缺省为 `None`）preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `item.memory_size`（可缺，`int`，MB）preview 的正值是 1024 的倍数。**0.0.1 可返回其他整 MB 值，例如 1537。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-quota-update" name="sdk-quota-update"></a><code>client.Quota.update</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **四项并发的类型从可显式传 null 改为省略或整数，分别是 `create_snapshot_concurrency`、`pause_concurrency`、`create_sandbox_concurrency`、`resume_concurrency`。**
  - `memory_size`（选填，`int`，MB）preview 的正数须为 1024 的倍数。0.0.1 可传 1 至 2,147,483,647 之间的任一整数。两版均可传 `0`。传 `-1` 时须同时传 `cpu=-1`。

出参

- 调整
  - `result.quota.memory_size`（可缺，`int`，MB）preview 的正值是 1024 的倍数。**0.0.1 可返回其他整 MB 值，例如 1537。**
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-quota-delete" name="sdk-quota-delete"></a><code>client.Quota.delete</code><br>【可能不兼容变更】</td>
<td>

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-volume-create" name="sdk-volume-create"></a><code>client.Volume.create</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`juice_fs_volume_config`（选填）在 preview 可传空对象，或只传五个字段中的任意几项。0.0.1 选用 JuiceFS 后，`name`、`base_url`、`token`（`str`）均为必填。`remote_dir`（`str`）和 `args`（`list[str]`）仍为选填。**
  - `oss_volume_config.endpoint`（`str`）**选用 OSS 时由可省略改为必填。** 填写 OSS 服务地址。
  - `agentic_bucket_volume_config.endpoint`（`str`）**选用 Agentic Bucket 时由可省略改为必填。** 填写该存储服务的地址。

出参

- 删除
  - **`result.volume.token`、`result.volume.domain`（原可缺或空，`str | None`）是 preview 在服务实际返回时提供的卷内容服务令牌和域名，独立于 JuiceFS 挂载配置。0.0.1 卷响应未声明这两个顶层字段。**
  - **`result.volume.juice_fs_volume_config.token`（原可缺，`str`）在 preview 可读取服务返回的 JuiceFS 挂载令牌。0.0.1 将此字段声明为只写，未提供响应读取入口。**

- 调整
  - `result.volume.oss_volume_config` 返回该配置时
    - `endpoint`（`str`）可缺 → 必返。
  - `result.volume.agentic_bucket_volume_config` 返回该配置时
    - `agentic_bucket`（`str`）可缺 → 必返。
    - `bucket_name`（`str`）可缺 → 必返。
    - `endpoint`（`str`）可缺 → 必返。
  - `result.volume.juice_fs_volume_config` 返回该配置时
    - `name`（`str`）可缺 → 必返。
    - `base_url`（`str`）可缺 → 必返。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-volume-get-info" name="sdk-volume-get-info"></a><code>client.Volume.get_info</code><br>【可能不兼容变更】</td>
<td>

出参

- 删除
  - **`result.volume.token`、`result.volume.domain`（原可缺或空，`str | None`）是 preview 在服务实际返回时提供的卷内容服务令牌和域名，独立于 JuiceFS 挂载配置。0.0.1 卷响应未声明这两个顶层字段。**
  - **`result.volume.juice_fs_volume_config.token`（原可缺，`str`）在 preview 可读取服务返回的 JuiceFS 挂载令牌。0.0.1 将此字段声明为只写，未提供响应读取入口。**

- 调整
  - `result.volume.oss_volume_config` 返回该配置时
    - `endpoint`（`str`）可缺 → 必返。
  - `result.volume.agentic_bucket_volume_config` 返回该配置时
    - `agentic_bucket`（`str`）可缺 → 必返。
    - `bucket_name`（`str`）可缺 → 必返。
    - `endpoint`（`str`）可缺 → 必返。
  - `result.volume.juice_fs_volume_config` 返回该配置时
    - `name`（`str`）可缺 → 必返。
    - `base_url`（`str`）可缺 → 必返。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-volume-list" name="sdk-volume-list"></a><code>client.Volume.list</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`team_id`（str）从可省略改为必填，用于目标 POP 路径。**

出参

- 删除
  - **`item.token`、`item.domain`（原可缺或空，`str | None`）是 preview 在服务实际返回时提供的卷内容服务令牌和域名，独立于 JuiceFS 挂载配置。0.0.1 卷响应未声明这两个顶层字段。**
  - **`item.juice_fs_volume_config.token`（原可缺，`str`）在 preview 可读取服务返回的 JuiceFS 挂载令牌。0.0.1 将此字段声明为只写，未提供响应读取入口。**

- 调整
  - `page.code`（`str | None`，缺省为 `None`）preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `item.oss_volume_config` 返回该配置时
    - `endpoint`（`str`）可缺 → 必返。
  - `item.agentic_bucket_volume_config` 返回该配置时
    - `agentic_bucket`（`str`）可缺 → 必返。
    - `bucket_name`（`str`）可缺 → 必返。
    - `endpoint`（`str`）可缺 → 必返。
  - `item.juice_fs_volume_config` 返回该配置时
    - `name`（`str`）可缺 → 必返。
    - `base_url`（`str`）可缺 → 必返。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-volume-update" name="sdk-volume-update"></a><code>client.Volume.update</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`juice_fs_volume_config`（选填）在 preview 可传空对象，或只传五个字段中的任意几项。0.0.1 选用 JuiceFS 后，`name`、`base_url`、`token`（`str`）均为必填。`remote_dir`（`str`）和 `args`（`list[str]`）仍为选填。**
  - `oss_volume_config.endpoint`（`str`）**选用 OSS 时由可省略改为必填。** 填写 OSS 服务地址。
  - `agentic_bucket_volume_config.endpoint`（`str`）**选用 Agentic Bucket 时由可省略改为必填。** 填写该存储服务的地址。
  - `role`（选填，`str | None`）preview 要求与 `vpc_config` 同传具体值。0.0.1 可单独修改角色，传 `None` 清除角色。
  - `vpc_config`（选填，`dict | None`）preview 要求与 `role` 同传具体值。0.0.1 可单独修改 VPC 配置，传 `None` 清除配置。传字典时整体替换，须含以下字段。
    - `vpc_id`（必填，`str`）VPC ID。
    - `security_group_id`（必填，`str`）安全组 ID。
    - `v_switch_ids`（必填，`list[str]`）交换机 ID，至少一项。

出参

- 删除
  - **`result.volume.token`、`result.volume.domain`（原可缺或空，`str | None`）是 preview 在服务实际返回时提供的卷内容服务令牌和域名，独立于 JuiceFS 挂载配置。0.0.1 卷响应未声明这两个顶层字段。**
  - **`result.volume.juice_fs_volume_config.token`（原可缺，`str`）在 preview 可读取服务返回的 JuiceFS 挂载令牌。0.0.1 将此字段声明为只写，未提供响应读取入口。**

- 调整
  - `result.volume.oss_volume_config` 返回该配置时
    - `endpoint`（`str`）可缺 → 必返。
  - `result.volume.agentic_bucket_volume_config` 返回该配置时
    - `agentic_bucket`（`str`）可缺 → 必返。
    - `bucket_name`（`str`）可缺 → 必返。
    - `endpoint`（`str`）可缺 → 必返。
  - `result.volume.juice_fs_volume_config` 返回该配置时
    - `name`（`str`）可缺 → 必返。
    - `base_url`（`str`）可缺 → 必返。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-volume-delete" name="sdk-volume-delete"></a><code>client.Volume.delete</code><br>【可能不兼容变更】</td>
<td>

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-snapshot-create" name="sdk-snapshot-create"></a><code>client.Snapshot.create</code><br>【可能不兼容变更】</td>
<td>

入参

- 新增
  - `snapshot_retention`（选填，64 位 `int`，秒）快照保留时长。省略时按服务的保留策略处理。可设置的时长由服务决定。
  - `client_token`（选填，非空 `str`）快照创建请求的幂等标识。支持幂等的服务对同一账号、Team 下使用同一标识且参数相同的创建请求去重，有效期为首次受理后 24 小时。
- 调整
  - `sandbox_id`（必填，`str`）preview 接受由 `client.Sandbox.create` 创建的二代实例 ID。**0.0.1 要求源实例属于当前 Team、由 POP 创建且当前身份有权访问。按接口约定，创建来源为 E2B、缺失或未知的可见实例返回 403。**

出参

- 删除
  - **`result.snapshot.names`（原可缺或空，`list[str] | None`）在 preview 可读取服务返回的完整名称数组。0.0.1 的快照模型只声明单个名称 `name`。**

- 调整
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-snapshot-get-info" name="sdk-snapshot-get-info"></a><code>client.Snapshot.get_info</code><br>【可能不兼容变更】</td>
<td>

出参

- 删除
  - **`result.snapshot.names`（原可缺或空，`list[str] | None`）在 preview 可读取服务返回的完整名称数组。0.0.1 的快照模型只声明单个名称 `name`。**

- 调整
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-snapshot-list" name="sdk-snapshot-list"></a><code>client.Snapshot.list</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - **`team_id`（str）从可省略改为必填，用于目标 POP 路径。**
  - `next_token`（选填，`str | None`）**0.0.1 要求游标与原查询的账号、Team、筛选条件一致。**
  - `max_results`（选填，`int`）默认 20。两版 SDK 都接受 32 位整数，实际每页数量由服务决定。

出参

- 删除
  - **`item.names`（原可缺或空，`list[str] | None`）在 preview 可读取服务返回的完整名称数组。0.0.1 的快照模型只声明单个名称 `name`。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-snapshot-delete" name="sdk-snapshot-delete"></a><code>client.Snapshot.delete</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `snapshot_id`（必填，`str`）快照已过期但记录仍在时，preview 允许删除。**0.0.1 约定抛出 `CloudApiError`，`status_code` 为 404。**

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
</tbody>
</table>
