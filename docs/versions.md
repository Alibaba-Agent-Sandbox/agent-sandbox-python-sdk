# Python SDK 从 0.0.1-preview 迁移到 0.0.1

先确认目标地域已经提供 `2026-12-15`。如收到 `InvalidVersion`，请在该地域继续使用可用版本。自定义域名、资源组、监控和资源用量仍使用 `2026-08-20`。不要把 Team API Key 填入 RAM 凭据字段。

按调用顺序检查[客户端配置](configuration.md)、[创建模板](#sdk-template-create)、[创建实例](#sdk-sandbox-create)、[实例筛选](#sdk-sandbox-list)和[分页](pagination.md)。从本机文件构建镜像请查看[配方变化](#sdk-recipe-builder)。[从模板到运行命令的完整示例](template-to-sandbox.md)展示如何取回 ID、等待就绪并释放资源。

## 逐方法入参和出参

仅列有变化的调用。表中的新增和删除均以 preview 为起点。**【可能不兼容变更】** 标记需要检查调用或结果处理的项目。同步和异步调用的字段变化相同。`page` 是 `pages.last_result`，`item` 是当前页的一项。业务取值由服务判断，表中的接口约定不代表所有地域都已开放。状态、套餐等列出的字符串是合同约定值；响应中的新字符串仍按原值返回。[Go 方法和类型对照](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/blob/0.0.1/docs/versions.md)

<table>
<thead><tr><th align="left">方法</th><th align="left">变化</th></tr></thead>
<tbody>
<tr>
<td valign="top"><a id="sdk-agentsandbox" name="sdk-agentsandbox"></a><code>AgentSandbox(...)</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - **`api_key`（原非必填，`str | None`）0.0.1 的 Sandbox 管控调用改用 RAM 签名。** 实例指标 `get_metrics` 仍使用 Team API Key，可在调用时传 `api_key` 或为对应的指标地址配置 `E2B_API_KEY`。
  - **`api_key_team_id`（原非必填，`str | None`）原用于绑定 Team API Key 所属的 Team。** 各方法要求的 `team_id` 仍需填写。
  - **`sandbox_endpoint`（原非必填，`str | None`）preview 的 Team Key 网关地址。**
  - **`domain`（原非必填，`str | None`）preview 的 Team Key 网关基础域名。**
- 调整
  - `endpoint` 或 `api_url`（`str`，至少填一项）两版均可使用同一个标准公网地域 POP 地址，如 `sandbox.cn-hangzhou.aliyuncs.com`。preview 据此选择同地域的 Team Key 网关，0.0.1 直接向 POP 发送管控请求。
  - `credential`（非必填，`CredentialClient | None`）两版均可传入同一个 RAM 凭据提供者，省略时使用阿里云默认凭据链。
  - `retries`（非必填，`int | None`） 在 0.0.1 默认不额外重试。若需要限流重试，请显式给出次数。适用于读请求和重连的 429 响应，须有可用的 `Retry-After` 且等待时间未超过请求预算。
  - preview 仅配置 RAM 凭据时，SDK 按需通过 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey` 查找指定 Team 中的 Key。有效 Key 须恰好有一把，且能读取明文。**0.0.1 要求调用者的 RAM 身份具备对应的 Sandbox 操作权限。仅有查找 Key 的权限不足以管理实例。**

出参

- 删除
  - **移除自动查找 Team Key 时可能抛出的 `PreviewTeamKeyError`。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-client-with-options" name="sdk-client-with-options"></a><code>client.with_options</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `api_key`（`str | None`，原非必填）。
  - `api_key_team_id`（`str | None`，原非必填）。
  - `sandbox_endpoint`（`str | None`，原非必填）。
  - `domain`（`str | None`，原非必填）。

使用 [RAM 身份、POP 地址及本次请求选项](client-options.md)。仍可覆盖代理、重试、超时、调试及默认实例地址。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-with-options" name="sdk-sandbox-with-options"></a><code>sb.with_options</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `api_key`（`str | None`，原非必填）。
  - `api_key_team_id`（`str | None`，原非必填）。
  - `sandbox_endpoint`（`str | None`，原非必填）。
  - `domain`（`str | None`，原非必填）。

使用 [RAM 身份、POP 地址及本次请求选项](client-options.md)。仍可覆盖代理、重试、超时、调试及默认实例地址。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-metrics-by-id" name="sdk-sandbox-metrics-by-id"></a><code>client.Sandbox.get_metrics</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **查询单实例历史指标仍需 Team API Key。** 0.0.1 的管控客户端不再持有或查找这个 Key。请在调用中传 `api_key`（选填，`str`），或配置 `E2B_API_KEY` 和对应的指标网关地址。要使用 RAM 查询监控指标，请查看 [Metrics](metrics.md)。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-metrics" name="sdk-sandbox-metrics"></a><code>sb.get_metrics</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **查询单实例历史指标仍需 Team API Key。** 0.0.1 的管控客户端不再持有或查找这个 Key。请在调用中传 `api_key`（选填，`str`），或配置 `E2B_API_KEY` 和对应的指标网关地址。要使用 RAM 查询监控指标，请查看 [Metrics](metrics.md)。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-create" name="sdk-sandbox-create"></a><a href="sandbox.md#sandboxcreate"><code>client.Sandbox.create</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - **`network.egress_proxy`（原非必填，`dict | None`）中的 `address`、`username`、`password`（各为非必填 `str`） 在 0.0.1 的实例网络输入中没有对应字段。**
  - **`mcp`（原非必填，`dict[str, Any]`）原样提交 MCP 服务配置，包含显式空对象。0.0.1 创建请求未定义该参数。**
  - **`iam.tokens`（原非必填，按名称索引的 `SandboxIamTokenOptions`）的每项包含字符串 `audience` 和 `token_type`。0.0.1 仅保留托管身份配置。**
  - **`network.https_ports`（原非必填，`list[int]`）在 preview 可提交端口列表。0.0.1 创建请求未定义该字段。**
  - **`auto_pause_memory`（原非必填，`bool`）可在 preview 区分省略、显式 true 和 false。0.0.1 使用 `on_timeout` 选择到期动作。**
  - **`secure`（原非必填，`bool`）和 `iam.managed_identity.oauth.jwt`（原非必填，`str`）。** 目标创建合同要求返回实例访问令牌，用户断言改用 `user_assertion_ref` 引用。
- 新增
  - `iam.managed_identity.oauth.user_assertion_ref`（非必填，`str`）可传用户断言引用。
  - `iam.managed_identity.oauth.m2m[].credential_ref`、`iam.managed_identity.oauth.user_federation[].credential_ref`（非必填，`str`）可传对应授权配置的凭据引用。这里的 `provider` 是阿里云 Agent Identity 授权配置名称。
  - `iam.managed_identity.oauth.user_federation`（非必填，`list[OAuthProviderOptions]`）按目标合同独立提交授权配置，每项的 `provider` 为必填 `str`，还可填 `scopes` 和 `custom_parameters`。preview 仅通过网络规则引用用户委托授权，不另设该配置字段。
  - `client_token`（非必填，非空 `str`）创建请求的去重标识。去重需服务支持，约定范围为同一账号和 Team，首次受理后 24 小时有效。
  - `idle_timeout`（非必填，`int`）空闲时限，单位为秒。至少为 1，且小于实际采用的总时长。`timeout` 省略或为 0 时取服务默认值，1–59 秒按 60 秒计算。
  - `paused_retention`（非必填，`int`）手动或自动暂停后的保留秒数，取值范围由服务校验。
  - `resource_tags`（非必填，`list[dict]`）实例的资源标签。
    - `tag_key`（每项必填，`str`）标签键，至少 1 个字符。
    - `tag_value`（每项必填，`str`）标签值，可为空字符串。
- 调整
  - `cpu`（非必填，`int | float`）与 `memory_size`（非必填，`int`，MB）两版均保留。0.0.1 同时填写时，从现有模板中选择匹配规格的物理模板 ID，再创建实例；不会创建或修改模板。两项均省略时，将原模板 ID 或名称直接提交 POP。按 ID 选档需 `sandbox:GetTemplate`；跨档或按名称选档需 `sandbox:ListTemplates`，名称查询结果缺少规格时再读取相关详情。
  - `metadata`（非必填，`dict[str, str]`）仍按原键值提交。preview 使用的私有存储、角色键不保证在目标接口有相同效果；相应配置使用目标接口的卷、网络和身份字段。两版均保留 `layer_template_mounts`。
  - **`network.rules[host][].transform`（`dict`）由非必填改为每条规则必填。**
  - 两版均从 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 中选择一项（非空 `str`）。**preview 省略规格时可将模板别名传给 `template_id`。0.0.1 按模板 ID 定位，按名称创建请传 `template_name`。**
  - `template_name`（非空 `str`）preview 可传普通名称或带构建标签的名称，按受管模板公开名选档需要模板读取权限。0.0.1 省略规格时按指定 Team 中的模板名称创建；填写规格时先选择匹配的现有物理模板。
  - `on_timeout`（非必填，`str`）两版均接受 `kill`、`pause`、`pause_filesystem`。preview 对 `pause_filesystem` 发送 `autoPause=true` 和 `autoPauseMemory=false`，与显式要求保存内存冲突；0.0.1 原样提交到期动作字符串，由服务判定。
  - **`auto_resume`（非必填，`bool`）两版均按显式值提交。0.0.1 接口约定选择 `pause_filesystem` 时省略或传 false。**
  - `request_timeout`（非必填，`float | None`，秒）0.0.1 还将此超时用于读取 envd 版本，读取超时最多设为 5 秒。未配置超时或设为 0 时，该步骤使用 5 秒。

出参

- 删除
  - **`sb.result.sandbox.network.https_ports`（可缺或空，`list[int] | None`）及 `sb.result.sandbox.network.egress_proxy` 下的 `address`、`username`（各可缺或空，`str | None`） 在 0.0.1 的响应模型中没有对应属性。**
- 新增
  - `sb.result.sandbox.volume_mounts`（可缺，`list[SandboxVolumeMountInfo]`）可读取回执给出的挂载。每项必含卷名 `name` 和实例内路径 `path`，均为 `str`。
  - `sb.result.sandbox.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `sb.result.sandbox.created_at`（可缺，`str`）创建时间，RFC 3339 格式。
  - `sb.result.sandbox.updated_at`（可缺，`str`）更新时间，RFC 3339 格式。
  - `sb.result.sandbox.timeout`（可缺，`int`）生效的总时长，单位为秒，返回按规则调整后的值。
  - `sb.result.sandbox.idle_timeout`（可缺，`int`）显式设置的空闲时限，单位为秒。清除该设置后省略。
  - `sb.result.sandbox.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
- 调整
  - **`sb.result.sandbox.network.allow_internet_access`（可缺）从 `bool | None` 改为 `bool`。**
  - **`sb.result.sandbox.resource_tags`（可缺）从 `list[ResourceTagInfo] | None` 改为 `list[ResourceTagInfo]`，目标合同未声明 null。**
  - **`sb.result.sandbox.resource_tags[].tag_key` 从可缺或空的 `str | None` 改为每项必返 `str`。**
  - **`sb.result.sandbox.resource_tags[].tag_value` 从可缺或空的 `str | None` 改为每项必返 `str`。**
  - **`sb.result.sandbox.template_name`（可缺）从 `str | None` 改为 `str`，目标合同未声明 null。** 两版均可读取服务提供的名称，preview 已核实多规格来源时返回公开名称。
  - **实际回包的扩展字段从 `sb.result.sandbox.extra_fields` 中的原始键名改为类型化属性。** 同一对象上可读 `alias`、`client_id`、`envd_version`、`account_id`、`user_id`、`memory_mb`（原 `memoryMB`）、`disk_size_mb`（原 `diskSizeMB`）、`sandbox_idle_timeout_in_seconds`、`secure`。缺失为 `UNSET`，显式空值为 `None`。
  - `sb`（必返，同步 `Sandbox`、异步 `AsyncSandbox`）创建时无需手填 envd 版本。preview 从连接回执中取得。0.0.1 优先使用回执提供的实际版本，缺失或无法识别时可提供实际版本，或由 SDK 使用可信地址和实例令牌查询。**preview 的回执缺少版本时抛 `CloudResponseContractError`。0.0.1 读取不到版本时仍返回实例，使用 `commands`、`files`、`pty`、`is_running()`、`download_url()` 或 `upload_url()` 时抛 `DataConnectionUnavailable`。** 已确认端口域名时仍可用 `get_host(port)`。
  - `sb.result.code`　`str | None` → `str`（必返）。
  - `sb.result.message`　`str | None` → `str`（必返）。
  - `sb.result.request_id`　`str | None` → 非空 `str`（必返）。
  - `sb.result.sandbox.domain`（必返，`str`）实例接入域名。**preview 要求非空。0.0.1 接受空字符串，此时仍返回实例，不能使用该域名访问实例端口。**
  - `sb.result.sandbox.access_token`（必返，`str`）命令和文件操作使用的实例令牌。**preview 在实例明确关闭 envd 认证时可缺令牌。目标回执要求该字段，空字符串无法用于要求实例令牌的数据方法。**
  - `sb.result.sandbox.state`（必返，`str`）实例状态。preview 可能缺失。
  - `sb.result.sandbox.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `sb.result.sandbox.on_timeout`（必返，`str`）preview 可能缺失，0.0.1 必返。两版均保留服务返回的到期动作字符串。
  - `sb.result.sandbox.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`sb.result.sandbox.template_id`（可缺，`str`）preview 从已核实的多规格模板创建时返回默认档真实 ID，其他创建回执可能返回模板名。0.0.1 返回服务提供的模板 ID。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-secret-fill" name="sdk-secret-fill"></a><code>Secret.fill</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `secret`（`str`，必填）。

出参

- 删除
  - **`str`，用于引用密钥的占位符。**

0.0.1 没有对应的占位符生成方法。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-secret-iam-token" name="sdk-secret-iam-token"></a><code>Secret.iam_token</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `audience`（`str`，必填）。
  - `token_type`（`str`，必填）。

出参

- 删除
  - **`SandboxIamTokenOptions`。**
  - `audience`（`str`，必返）。
  - `token_type`（`str`，必返）。

0.0.1 的实例创建接口不再接收具名令牌定义。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-connect" name="sdk-sandbox-connect"></a><a href="sandbox.md#sandboxconnect"><code>client.Sandbox.connect</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - `memory`（非必填，`bool`）两版均提交显式值。preview 网关可拒绝 `False` 并返回请求 ID，目标 POP 在实例支持时可从已保存的文件系统恢复。
  - `timeout`（非必填，`int`）两版均提交原秒数，省略由服务决定。目标 POP 的有效时长还须大于实例的空闲时限。
  - `request_timeout`（非必填，`float | None`，秒）0.0.1 还将此超时用于读取 envd 版本，读取超时最多设为 5 秒。未配置超时或设为 0 时，该步骤使用 5 秒。

出参

- 删除
  - **`sb.result.sandbox.network.https_ports`（可缺或空，`list[int] | None`）及 `sb.result.sandbox.network.egress_proxy` 下的 `address`、`username`（各可缺或空，`str | None`） 在 0.0.1 的响应模型中没有对应属性。**
- 新增
  - `sb.result.sandbox.volume_mounts`（可缺，`list[SandboxVolumeMountInfo]`）可读取回执给出的挂载。每项必含卷名 `name` 和实例内路径 `path`，均为 `str`。
  - `sb.result.sandbox.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `sb.result.sandbox.created_at`（可缺，`str`）创建时间，RFC 3339 格式。
  - `sb.result.sandbox.updated_at`（可缺，`str`）更新时间，RFC 3339 格式。
  - `sb.result.sandbox.timeout`（可缺，`int`）生效的总时长，单位为秒，返回按规则调整后的值。
  - `sb.result.sandbox.idle_timeout`（可缺，`int`）显式设置的空闲时限，单位为秒。清除该设置后省略。
  - `sb.result.sandbox.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
- 调整
  - **`sb.result.sandbox.network.allow_internet_access`（可缺）从 `bool | None` 改为 `bool`。**
  - **`sb.result.sandbox.resource_tags`（可缺）从 `list[ResourceTagInfo] | None` 改为 `list[ResourceTagInfo]`，目标合同未声明 null。**
  - **`sb.result.sandbox.resource_tags[].tag_key` 从可缺或空的 `str | None` 改为每项必返 `str`。**
  - **`sb.result.sandbox.resource_tags[].tag_value` 从可缺或空的 `str | None` 改为每项必返 `str`。**
  - **`sb.result.sandbox.template_name`（可缺）从 `str | None` 改为 `str`，目标合同未声明 null。** 两版均可读取服务提供的名称，preview 已核实多规格来源时返回公开名称。
  - **实际回包的扩展字段从 `sb.result.sandbox.extra_fields` 中的原始键名改为类型化属性。** 同一对象上可读 `alias`、`client_id`、`envd_version`、`account_id`、`user_id`、`memory_mb`（原 `memoryMB`）、`disk_size_mb`（原 `diskSizeMB`）、`sandbox_idle_timeout_in_seconds`、`secure`。缺失为 `UNSET`，显式空值为 `None`。
  - `sb`（必返，同步 `Sandbox`、异步 `AsyncSandbox`）重连时无需手填 envd 版本。preview 从连接回执中取得。0.0.1 优先使用回执提供的实际版本，缺失或无法识别时可提供实际版本，或由 SDK 使用可信地址和实例令牌查询。**preview 的回执缺少版本时抛 `CloudResponseContractError`。0.0.1 读取不到版本时仍返回实例，使用 `commands`、`files`、`pty`、`is_running()`、`download_url()` 或 `upload_url()` 时抛 `DataConnectionUnavailable`。** 已确认端口域名时仍可用 `get_host(port)`。
  - `sb.result.code`　`str | None` → `str`（必返）。
  - `sb.result.message`　`str | None` → `str`（必返）。
  - `sb.result.request_id`　`str | None` → 非空 `str`（必返）。
  - `sb.result.sandbox.domain`（必返，`str`）实例接入域名。**preview 要求非空。0.0.1 接受空字符串，此时仍返回实例，不能使用该域名访问实例端口。**
  - `sb.result.sandbox.access_token`（必返，`str`）命令和文件操作使用的实例令牌。**preview 在实例明确关闭 envd 认证时可缺令牌。目标回执要求该字段，空字符串无法用于要求实例令牌的数据方法。**
  - `sb.result.sandbox.state`（必返，`str`）实例状态。preview 可能缺失。
  - `sb.result.sandbox.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `sb.result.sandbox.on_timeout`（必返，`str`）preview 可能缺失，0.0.1 必返。两版均保留服务返回的到期动作字符串。
  - `sb.result.sandbox.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`sb.result.sandbox.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-constructor" name="sdk-sandbox-constructor"></a><code>client.Sandbox(connection=...)</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - `envd_version`（`str`）手动绑定时填写实例实际版本。preview 可从回执 `connection.sandbox.extra_fields["envdVersion"]` 取值。0.0.1 在服务提供该扩展字段时用 `connection.sandbox.envd_version` 读取，服务省略时须从实例取得。在 `create` 和 `connect` 中，preview 要求显式传入的 `envd_version` 与回执一致。0.0.1 优先使用回执中的有效版本，仅在版本缺失或无法识别时采用调用者提供的版本。

出参

- 调整
  - `sb.team_id`（必返，`str`）preview 手动传入的连接结果若缺少 Team ID，读取此属性或调用实例的控制方法会抛 `DataConnectionUnavailable`。0.0.1 的连接结果必含 Team ID。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-get-info" name="sdk-sandbox-get-info"></a><a href="sandbox.md#sandboxget_info"><code>client.Sandbox.get_info</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

出参

- 删除
  - **`info.sandbox_domain`（可缺或空，`str | None`）、`info.network.https_ports`（可缺或空，`list[int] | None`）和 `info.network.egress_proxy` 中的 `address`、`username` 是 preview 的详情字段。0.0.1 的实例详情模型未声明这些字段。**

- 新增
  - `info.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `info.created_at`（可缺，`str`）创建时间，RFC 3339 格式。
  - `info.updated_at`（可缺，`str`）更新时间，RFC 3339 格式。
  - `info.timeout`（可缺，`int`）生效的总时长，单位为秒，返回按规则调整后的值。
  - `info.idle_timeout`（可缺，`int`）显式设置的空闲时限，单位为秒。清除该设置后省略。
  - `info.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
  - `info.api_metadata.envelope_fields["code"]`（必返，`str`）结果码。
  - `info.api_metadata.envelope_fields["message"]`（必返，`str`）结果消息。
  - `info.api_metadata.envelope_fields["requestId"]`（必返，非空 `str`）请求 ID。
- 调整
  - **`info.network.allow_internet_access`（可缺）从 `bool | None` 改为 `bool`。**
  - **`info.resource_tags`（可缺）从 `list[ResourceTagInfo] | None` 改为 `list[ResourceTagInfo]`，目标合同未声明 null。**
  - **`info.resource_tags[].tag_key` 从可缺或空的 `str | None` 改为每项必返 `str`。**
  - **`info.resource_tags[].tag_value` 从可缺或空的 `str | None` 改为每项必返 `str`。**
  - **`info.template_name`（可缺）从 `str | None` 改为 `str`，目标合同未声明 null。** 两版均可读取服务提供的名称，preview 已核实多规格来源时返回公开名称。
  - `info.envd_access_token`（可缺，`str | None`）读取详情返回的实例令牌。服务返回的网络规则可从 `info.network.rules` 读取。
  - `info.volume_mounts`（可缺，`list[SandboxVolumeMountInfo]`）读取本次返回的挂载，每项有卷名 `name` 和目录 `path`。
  - **实际回包的扩展字段从 `info.extra_fields` 中的原始键名改为类型化属性。** 同一对象上可读 `alias`、`client_id`、`envd_version`、`account_id`、`user_id`、`memory_mb`（原 `memoryMB`）、`disk_size_mb`（原 `diskSizeMB`）、`sandbox_idle_timeout_in_seconds`、`secure`。缺失为 `UNSET`，显式空值为 `None`。
  - `info.sandbox_id`（必返，`str`）两版成功时均返回实例 ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `info.state`（必返，`str`）**恢复中由 `running` 细分为 `resuming`。暂停中、暂停失败、恢复失败由 `paused` 细分为 `pausing`、`pause_fail`、`resume_fail`。preview 对终止实例抛 `CloudApiError`（404）。0.0.1 对仍可见的终止记录返回 `terminated`。** 已清除或不可见时仍抛 404。SDK 也可返回后续新增的状态字符串。
  - `info.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `info.on_timeout`（必返，`str`）preview 可能缺失，0.0.1 必返。两版均保留服务返回的到期动作字符串。
  - `info.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`info.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-list" name="sdk-sandbox-list"></a><a href="sandbox.md#sandboxlist"><code>client.Sandbox.list</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - **`order`（原非必填，`str`，取 `asc` 或 `desc`）与 `started_after`（原非必填，`datetime | str`，ISO 8601）在 preview 的实例网关查询中提交。杭州网关接受两项，实测未改变排序或排除早于给定时间的实例。0.0.1 列表未定义这两项。**
  - **`metadata`（原非必填，`dict[str, str]`）**。0.0.1 的列表合同按模板、状态和资源标签筛选。
  - **`template_name`（原非必填，`str`）在 0.0.1 移除。** 按模板筛选实例时请使用 `template_id`。
- 调整
  - **`template_id`（非必填，`str`）在 0.0.1 直接按单个实际 ID 查询。** preview 单传 ID 会先读取模板，普通模板或 `TemplateNotFound` 的历史模板按原 ID 查询，多规格模板通过区域 POP 合并各档。迁移后如需所有规格，请逐个查询各档 ID。
  - **`resource_tags`（非必填，`list[dict]`）的每项在 0.0.1 要求同时提供 `tag_key` 和 `tag_value`（字符串）。** preview 可只按键筛选，非空元数据不能与模板或非空标签同查。
  - `state`（非必填，`list[str]`）省略时由服务决定。preview 实例网关与区域 POP 的默认结果可以不同。0.0.1 合同包含仍可见的 `terminated` 记录。只需活跃实例时请显式选择 `running`、`paused`。
  - `next_token`（非必填，`str | None`）跨版本从第一页开始。0.0.1 续页时原样传回服务返回的游标。

出参

- 删除
  - **`item.sandbox_domain`（可缺或空，`str | None`）、`item.network.https_ports`（可缺或空，`list[int] | None`）及 `item.network.egress_proxy` 中的 `address` 和 `username` 在 preview 按实际响应提供。0.0.1 实例列表项未声明这些字段。**

- 新增
  - `item.envd_access_token`（可缺，`str | None`）服务返回的实例令牌。
  - `item.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `item.timeout`（可缺，`int`）生效的总时长，单位为秒，返回按规则调整后的值。
  - `item.idle_timeout`（可缺，`int`）显式设置的空闲时限，单位为秒。清除该设置后省略。
  - `item.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
- 调整
  - **`item.network.allow_internet_access`（可缺）从 `bool | None` 改为 `bool`。**
  - **`item.resource_tags`（可缺）从 `list[ResourceTagInfo] | None` 改为 `list[ResourceTagInfo]`，目标合同未声明 null。**
  - **`item.resource_tags[].tag_key` 从可缺或空的 `str | None` 改为每项必返 `str`。**
  - **`item.resource_tags[].tag_value` 从可缺或空的 `str | None` 改为每项必返 `str`。**
  - **`item.template_name`（可缺）从 `str | None` 改为 `str`，目标合同未声明 null。** 两版均可读取服务提供的名称，preview 已核实多规格来源时返回公开名称。
  - `item.created_at`、`item.updated_at`（可缺，`str`）在 preview 的区域 POP 返回这些字段时可读，0.0.1 直接读取目标 POP 的响应。
  - `item.volume_mounts`（可缺，`list[SandboxVolumeMountInfo]`）读取本次返回的挂载，每项有卷名 `name` 和目录 `path`。
  - **实际回包的扩展字段从 `item.extra_fields` 中的原始键名改为类型化属性。** 同一对象上可读 `alias`、`client_id`、`envd_version`、`account_id`、`user_id`、`memory_mb`（原 `memoryMB`）、`disk_size_mb`（原 `diskSizeMB`）、`sandbox_idle_timeout_in_seconds`、`secure`。缺失为 `UNSET`，显式空值为 `None`。
  - `page.max_results`（必返，`int`） 在 0.0.1 由服务返回。preview 可能不提供。
  - `item.sandbox_id`（必返，`str`）两版成功时均返回实例 ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `page.code`（业务结果码）preview 的实例网关页为 `None`，原生 POP 页可返回 `str`。0.0.1 必返 `str`。
  - `page.message`（业务结果说明）preview 的实例网关页为 `None`，原生 POP 页可返回 `str`。0.0.1 必返 `str`。
  - `page.request_id`　`str | None` → 非空 `str`（必返）。
  - `item.state`（必返，`str`）**与 preview 的实例网关相比，0.0.1 将恢复中从 `running` 细分为 `resuming`，将暂停中、暂停失败、恢复失败从 `paused` 细分为 `pausing`、`pause_fail`、`resume_fail`。** SDK 也可返回后续新增的状态字符串。
  - `item.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `item.on_timeout`（必返，`str`）preview 可能缺失，0.0.1 必返。两版均保留服务返回的到期动作字符串。
  - `item.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`item.template_id`（可缺，`str`）preview 按多规格模板 ID 筛选并核实来源后返回默认档真实 ID。其余查询可能返回模板名。0.0.1 返回服务提供的模板 ID。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-update" name="sdk-sandbox-update"></a><a href="sandbox.md#sandboxupdate"><code>client.Sandbox.update</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - **`network.egress_proxy`（原非必填，`dict | None`）中的 `address`、`username`、`password`（各为非必填 `str`） 在 0.0.1 的实例网络输入中没有对应字段。**
  - **`network.https_ports`（原非必填，`list[int]`）在 preview 可递交到运行中实例的网络更新接口。0.0.1 的网络更新对象未定义此项。**

- 新增
  - `idle_timeout`（非必填，`int | None`）空闲时限，单位为秒。至少为 1，须小于有效总时长。`None` 清除显式设置，省略保留当前值。
  - `volume_mounts`（非必填，`list[dict]`）完整挂载列表，1–50 项。原有项和顺序须保留，新项加在末尾，挂载路径不能重复。
    - `name`（每项必填，`str`）当前 Team 的卷名，至少 1 个字符。
    - `path`（每项必填，`str`）实例内的绝对路径。目录须唯一，不能是根目录、受保护的系统目录（如 `/bin`、`/opt`、`/var`、`/dev`）或隐藏目录。
- 调整
  - **`network.rules[host][].transform`（`dict`）由非必填改为每条规则必填。**
  - **`network.rules`（非必填）从 `dict | None` 改为 `dict`，请区分省略和空字典。**
  - 0.0.1 以完整有序的挂载列表更新。preview 的独立追加方法只提交本次新增的命名卷或内联挂载。
  - `sandbox_id`（必填，非空 `str`）**0.0.1 仅允许更新当前 Team 中由 POP 创建的运行中实例。可见且未终止的实例若由 E2B 接口创建，或创建来源缺失、未知，更新时返回 403。二代实例也受此限制。** 符合来源要求的暂停实例更新 `timeout` 时，**preview 可返回 404，0.0.1 返回 409。** 已终止或不可见的实例返回 404。
  - `timeout`（非必填，`int`）两版均提交原秒数。目标与 `idle_timeout` 同传时，按 POP 合同计算的有效总时长须更大。
  - `network`（非必填，`dict`）preview 每次只能更新 `network` 或 `timeout` 之一。0.0.1 可与本方法的其他更新项同传。传入的网络配置整体替换现有出站配置。

出参

- 调整
  - **`info.network.allow_internet_access`（可缺）从 `bool | None` 改为 `bool`。**
  - **`info.resource_tags`（可缺）从 `list[ResourceTagInfo] | None` 改为 `list[ResourceTagInfo]`，目标合同未声明 null。**
  - **`info.resource_tags[].tag_key` 从可缺或空的 `str | None` 改为每项必返 `str`。**
  - **`info.resource_tags[].tag_value` 从可缺或空的 `str | None` 改为每项必返 `str`。**
  - **`info.template_name`（可缺）从 `str | None` 改为 `str`，目标合同未声明 null。** 两版均可读取服务提供的名称，preview 已核实多规格来源时返回公开名称。
- 删除
  - **`info.sandbox_domain`（可缺或空，`str | None`）、`info.network.https_ports`（可缺或空，`list[int] | None`）及 `info.network.egress_proxy` 下的 `address`、`username`（各可缺或空，`str | None`） 在 0.0.1 的响应模型中没有对应属性。**
- 新增
  - 实例详情 `info` 还可读取 `volume_mounts`（`list[SandboxVolumeMountInfo]`，每项的 `name`、`path` 为必返字符串）、`network.rules`（`dict | None`）、`alias`、`client_id`、`envd_version`、`account_id`、`user_id`（`str | None`）、`memory_mb`、`disk_size_mb`、`sandbox_idle_timeout_in_seconds`（`int | None`）和 `secure`（`bool | None`），均可缺省。
  - `info.envd_access_token`（可缺，`str | None`）服务返回的实例令牌。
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
  - `info.snapshot_id`（可缺，`str`）源快照 ID。
  - `info.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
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
<td valign="top"><a id="sdk-sandbox-append-mounts" name="sdk-sandbox-append-mounts"></a><code>client.Sandbox.append_mounts</code><br><code>sb.append_mounts</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `sandbox_id`（`str`，资源方法必填，实例句柄自动提供）。
  - `team_id`（`str`，资源方法必填，实例句柄自动提供）。
  - `named_volume_mounts`（`list[SandboxVolumeMountOptions]`，非必填）。
  - `named_volume_mounts[].name`（`str`，每项必填）。
  - `named_volume_mounts[].path`（`str`，每项必填）。
  - `inline_volume_mounts`（`InlineVolumeMountsOptions`，非必填）。
  - `inline_volume_mounts.oss`（`InlineOSSMountsOptions`，非必填）。
  - `inline_volume_mounts.oss.mount_points`（`list[InlineOSSPointOptions]`，非必填）。
  - `inline_volume_mounts.oss.mount_points[].bucket_name`（`str`，非必填）。
  - `inline_volume_mounts.oss.mount_points[].bucket_path`（`str`，非必填）。
  - `inline_volume_mounts.oss.mount_points[].endpoint`（`str`，非必填）。
  - `inline_volume_mounts.oss.mount_points[].mount_dir`（`str`，非必填）。
  - `inline_volume_mounts.oss.mount_points[].read_only`（`bool`，非必填）。
  - `inline_volume_mounts.agentic_fs`（`InlineAgenticFSMountsOptions`，非必填）。
  - `inline_volume_mounts.agentic_fs.user_id`（`int`，非必填）。
  - `inline_volume_mounts.agentic_fs.group_id`（`int`，非必填）。
  - `inline_volume_mounts.agentic_fs.mount_points`（`list[InlineAgenticFSPointOptions]`，非必填）。
  - `inline_volume_mounts.agentic_fs.mount_points[].server_addr`（`str`，非必填）。
  - `inline_volume_mounts.agentic_fs.mount_points[].mount_dir`（`str`，非必填）。
  - `inline_volume_mounts.agentic_bucket`（`InlineAgenticBucketMountsOptions`，非必填）。
  - `inline_volume_mounts.agentic_bucket.mount_points`（`list[InlineAgenticBucketPointOptions]`，非必填）。
  - `inline_volume_mounts.agentic_bucket.mount_points[].agentic_bucket`（`str`，非必填）。
  - `inline_volume_mounts.agentic_bucket.mount_points[].bucket_name`（`str`，非必填）。
  - `inline_volume_mounts.agentic_bucket.mount_points[].bucket_path`（`str`，非必填）。
  - `inline_volume_mounts.agentic_bucket.mount_points[].endpoint`（`str`，非必填）。
  - `inline_volume_mounts.agentic_bucket.mount_points[].mount_dir`（`str`，非必填）。
  - `inline_volume_mounts.agentic_bucket.mount_points[].read_only`（`bool`，非必填）。
  - `inline_volume_mounts.juice_fs`（`InlineJuiceFSMountsOptions`，非必填）。
  - `inline_volume_mounts.juice_fs.envs`（`dict[str, str]`，非必填）。
  - `inline_volume_mounts.juice_fs.mount_points`（`list[InlineJuiceFSPointOptions]`，非必填）。
  - `inline_volume_mounts.juice_fs.mount_points[].volume_name`（`str`，非必填）。
  - `inline_volume_mounts.juice_fs.mount_points[].mount_dir`（`str`，非必填）。
  - `inline_volume_mounts.juice_fs.mount_points[].remote_dir`（`str`，非必填）。
  - `inline_volume_mounts.juice_fs.mount_points[].token`（`str`，非必填）。
  - `inline_volume_mounts.juice_fs.mount_points[].args`（`list[str]`，非必填）。
  - `request_timeout`（`float | None`，非必填）。
  - `api_headers`（`dict[str, str] | None`，非必填）。

出参

- 删除
  - **`OperationSuccessResult`。**
  - `result.code`（`str | None`，缺失时为 None）。
  - `result.message`（`str | None`，缺失时为 None）。
  - `result.request_id`（`str | None`，缺失时为 None）。
  - `result.extra_fields`（`dict[str, Any]`，必返）。
  - `result.api_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata.status_code`（`int`，必返）。
  - `result.api_metadata.request_id`（`str`，可缺）。
  - `result.api_metadata.headers`（`dict[str, str]`，必返）。
  - `result.api_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.api_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.api_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。

已注册卷改用 `Sandbox.update(volume_mounts=...)`，提交完整的有序挂载列表，保留原有项和顺序，将新项加在末尾。0.0.1 未提供运行中追加内联挂载的接口。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-pause" name="sdk-sandbox-pause"></a><a href="sandbox.md#sandboxpause"><code>client.Sandbox.pause</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - `memory`（非必填，`bool`）两版均提交显式值。杭州 preview 对二代实例的 `memory=False` 请求返回过 204，0.0.1 合同也允许此值。具体保存和恢复结果取决于实例与服务。

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`（必返，`str`）preview 的空结果 `{}` 上为 `None`。0.0.1 必含字典键 `"message"`。
  - `result.request_id`（必返，`str`）preview 的空结果 `{}` 上仍可能读到请求 ID。0.0.1 必含字典键 `"request_id"`。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-kill" name="sdk-sandbox-kill"></a><a href="sandbox.md#sandboxkill"><code>client.Sandbox.kill</code></a><br><strong>【可能不兼容变更】</strong></td>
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
<td valign="top"><a id="sdk-sandbox-allocate-l4-endpoint" name="sdk-sandbox-allocate-l4-endpoint"></a><a href="sandbox.md#sandboxallocate_l4_endpoint"><code>client.Sandbox.allocate_l4_endpoint</code></a><br><strong>【可能不兼容变更】</strong></td>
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
<td valign="top"><a id="sdk-template-create" name="sdk-template-create"></a><a href="template.md#templatecreate"><code>client.Template.create</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **Layer 模板的 `build_config` 仅保留 `image`、`registry_config.auth_config` 和 `vpc_config`。** 不再接收 `registry_config.cert_config.insecure`（`bool`）、`os_type`、`start_command`、`ready_command`（`str`）、`steps`（`list[dict]`）或 `install_storage_clients`（`bool`）。传 VPC 配置时，`vpc_id`、`v_switch_id` 和 `security_group_id` 从非必填改为必填字符串。
  - **`runtime_config.cpu`（非必填，`int | float`）、`runtime_config.memory_size`（非必填，`int`，MB） 在 0.0.1 指定单个模板的规格。** preview 可按这两个参数和 `AGENT_SANDBOX_TEMPLATE_PROFILES` 创建多档。0.0.1 不读取该变量。需要多个规格时，为每个规格指定不同名称，分别创建并保存各自的模板 ID。

- 新增
  - `qos`（非必填，`str | None`）当前服务合同仅为 Layer 声明空值，创建普通模板时应省略。SDK 将显式值交给服务端判定。
  - `client_token`（非必填，非空 `str`）创建请求的去重标识。服务支持时，有效期为首次受理后 24 小时。
- 删除
  - **`runtime_config["sandbox_config"]["generation"]`（原非必填，`int`）是 preview 的运行代际写入参数。按 0.0.1 接口约定，创建普通模板时固定使用二代，Layer 使用独立的创建规则。**
  - **`build_config["envd_inject"]["enabled"]`（原非必填，`bool`）是 preview 的 envd 注入开关。0.0.1 的创建和更新合同均省略此输入。**
  - **`build_config["registry_type"]`（原非必填，`str`）0.0.1 的源镜像配置移除此字段。**
  - **`build_config["acr_instance_id"]`（原非必填，`str`）0.0.1 移除指定源 ACR 企业版实例 ID 的参数。**
  - **`build_config["copy"]`（原非必填，`TemplateImageCopyConfig`）0.0.1 移除镜像复制目标配置。**
  - **`build_config["copy"]["enabled"]`（原非必填，`bool`）随复制配置移除。是否启用复制。**
  - **`build_config["copy"]["image"]`（原非必填，`str`）随复制配置移除。目标镜像地址。**
  - **`build_config["copy"]["registry_type"]`（原非必填，`str`）随复制配置移除。目标仓库类型。**
  - **`build_config["copy"]["acr_instance_id"]`（原非必填，`str`）随复制配置移除。目标 ACR 企业版实例 ID。**
  - **`build_config["copy"]["registry_config"]`（原非必填，`TemplateCopyRegistryConfig`）随复制配置移除。** 原可选子项为  `auth_config.user_name`、`auth_config.password`（`str`），`cert_config.insecure`（`bool`），`network_config.vpc_id`、`network_config.v_switch_id`、`network_config.security_group_id`（`str`）。
- 调整
  - **普通模板 `build_config.steps` 的步骤在 preview 可独立省略 `type`、`args`，也可传空步骤。0.0.1 每个步骤须提供类型和字符串参数数组，并按 USER、WORKDIR、ENV、RUN 的各自格式填写。非空步骤适用于 linux-amd64，归一化步骤总长度最多 16 KiB。**
  - **`build_config` 及其中的 `image` 在 preview 可省略，动作与源镜像字段可单独提交。0.0.1 创建普通或 Layer 模板时两项均必填。Layer 的构建仅接受源镜像、仓库和 VPC 配置，运行配置 `runtime_config` 只能省略或显式置空。**
  - **`team_id`（`str`）从普通模板的选填项改为必填。preview 单次创建只需 `sandbox:CreateTemplate`，多规格创建还需 `sandbox:ListTemplates`。0.0.1 按指定 Team 创建一个模板，需 `sandbox:CreateTemplate`。**

出参

- 删除
  - **`result.template.profiles`（原可缺，`list[TemplateProfileInfo]`）不再汇总各规格成员。** 每项原有 `cpu`（`int | float`）、`memory_size`（`int`，MB）、`cloud_name`（`str`），可含 `template_id`（`str`）与 `status`（`PublicTemplateStatusInfo`）。其中的 `state`、`finished_at`、`reason.message` 和 `reason.step` 均为可缺字符串。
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
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-get-info" name="sdk-template-get-info"></a><a href="template.md#templateget_info"><code>client.Template.get_info</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - `template_id`（必填，`str`）preview 查询普通模板需 `sandbox:GetTemplate`，查询多规格模板还需 `sandbox:ListTemplates`。0.0.1 用 `sandbox:GetTemplate` 查询指定 ID。按接口约定，可查询二代普通模板及 Layer。**查询一代或代际无法确认的普通模板时返回 404。**

出参

- 删除
  - **`result.template.profiles`（原可缺，`list[TemplateProfileInfo]`）不再汇总各规格成员。** 每项原有 `cpu`（`int | float`）、`memory_size`（`int`，MB）、`cloud_name`（`str`），可含 `template_id`（`str`）与 `status`（`PublicTemplateStatusInfo`）。其中的 `state`、`finished_at`、`reason.message` 和 `reason.step` 均为可缺字符串。
- 新增
  - `result.template.qos`（普通模板必返，`str`）套餐，取 `economy`、`default` 或 `performance`。
- 调整
  - 服务在模板回包附加这些字段时，可从 `result.template` 读取 `runtime_config.sandbox_config.generation`、`build_config.envd_inject.enabled`、`build_config.acr_instance_id`、`build_config.copy`。复制配置含 `enabled`、`image`、`registry_type`、`acr_instance_id`。
  - `result.template.team_id`（必返，`str`）两版成功时均返回 Team ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `result.template.template_id`（必返，`str`）preview 的普通模板回执返回传入的 ID。用任一成员 ID 查询多规格模板时，回执返回默认档真实 ID。**0.0.1 在历史模板缺少不透明 ID 时返回模板名。**
  - `result.template.name`（`str`）模板名称，可缺 → 必返。
  - `result.template.resource_tags`（`list[TemplateInfoResourceTagsItem]`）标签列表，可缺 → 必返。无标签时为 `[]`。
    - **`tag_key`（`str`）由每项可缺改为必返。**
    - **`tag_value`（`str`）由每项可缺改为必返。**
  - `result.template.status`（`PublicTemplateStatusInfo`）可缺 → 必返，可以直接读取 `state`。
    - `state`（必返，`str`）**`error` 也可能表示删除失败。**
  - `result.template.template_type`（`str`）两版均原样保留非空类型。服务省略该字段或返回空字符串时，SDK 返回 `default`。
  - `result.template.runtime_config`（可缺，`PublicTemplateRuntimeConfigInfo`）0.0.1 在更新中或更新失败时可返回已受理的运行配置。
  - `result.template.build_config`（可缺，`PublicTemplateBuildConfigInfo`）0.0.1 在更新中或更新失败时可返回已受理的构建配置。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-list" name="sdk-template-list"></a><a href="template.md#templatelist"><code>client.Template.list</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - `prefix`（非必填，`str`）仍可按名称前缀区分大小写筛选。0.0.1 在读取每页后按服务返回的模板名筛选，并保留服务游标。preview 多规格按创建时的公开名称筛选。省略或传空字符串时保留其他筛选条件。续页沿用首次传入的前缀。
  - **`next_token`（非必填，`str | None`）两版的分页游标不保证通用。**

出参

- 删除
  - **`item.profiles`（原可缺，`list[TemplateProfileInfo]`）不再汇总各规格成员。** 每项原有 `cpu`（`int | float`）、`memory_size`（`int`，MB）、`cloud_name`（`str`），可含 `template_id`（`str`）与 `status`（`PublicTemplateStatusInfo`）。其中的 `state`、`finished_at`、`reason.message` 和 `reason.step` 均为可缺字符串。
- 新增
  - `item.qos`（普通模板必返，`str`）套餐，取 `economy`、`default` 或 `performance`。
- 调整
  - `page.templates`（必返，`list[TemplateInfo]`）**按 0.0.1 接口约定，列表只包含有权查看的二代普通模板和 Layer。一代及代际无法确认的普通模板不在列表中。**
  - 服务在模板回包附加这些字段时，可从 `item` 读取 `runtime_config.sandbox_config.generation`、`build_config.envd_inject.enabled`、`build_config.acr_instance_id`、`build_config.copy`。复制配置含 `enabled`、`image`、`registry_type`、`acr_instance_id`。
  - 调用 `pager.next_items()` 后，从 `pager.last_metadata.request_id` 读取本页请求 ID。当本页没有前缀匹配项且服务返回游标时，可以继续读取下一页。
  - `item.team_id`（必返，`str`）两版成功时均返回 Team ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `item.name`（`str`）模板名称，可缺 → 必返。
  - `item.template_id`（必返，`str`）0.0.1 优先返回模板 ID。**历史模板缺少此 ID 时返回模板名。**
  - `item.resource_tags`（`list[TemplateInfoResourceTagsItem]`）标签列表，可缺 → 必返。无标签时为 `[]`。
    - **`tag_key`（`str`）由每项可缺改为必返。**
    - **`tag_value`（`str`）由每项可缺改为必返。**
  - `item.status`（`PublicTemplateStatusInfo`）可缺 → 必返，可以直接读取 `state`。
    - `state`（必返，`str`）**`error` 也可能表示删除失败。**
  - `item.template_type`（`str`）两版均原样保留非空类型。服务省略该字段或返回空字符串时，SDK 返回 `default`。
  - `item.runtime_config`（可缺，`PublicTemplateRuntimeConfigInfo`）0.0.1 在更新中或更新失败时可返回已受理的运行配置。
  - `item.build_config`（可缺，`PublicTemplateBuildConfigInfo`）0.0.1 在更新中或更新失败时可返回已受理的构建配置。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-update" name="sdk-template-update"></a><a href="template.md#templateupdate"><code>client.Template.update</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - **`runtime_config["sandbox_config"]["generation"]`（原非必填，`int`）是 preview 的运行代际写入参数。0.0.1 的创建和更新合同均省略此输入。**
  - **`build_config["envd_inject"]["enabled"]`（原非必填，`bool`）是 preview 的 envd 注入开关。0.0.1 的创建和更新合同均省略此输入。**
  - **`build_config["registry_type"]`（原非必填，`str`）0.0.1 的源镜像配置移除此字段。**
  - **`build_config["acr_instance_id"]`（原非必填，`str`）0.0.1 移除指定源 ACR 企业版实例 ID 的参数。**
  - **`build_config["copy"]`（原非必填，`TemplateImageCopyUpdateConfig`）0.0.1 移除镜像复制目标配置。**
  - **`build_config["copy"]["enabled"]`（原非必填，`bool`）随复制配置移除。是否启用复制。**
  - **`build_config["copy"]["image"]`（原非必填，`str`）随复制配置移除。目标镜像地址。**
  - **`build_config["copy"]["registry_type"]`（原非必填，`str`）随复制配置移除。目标仓库类型。**
  - **`build_config["copy"]["acr_instance_id"]`（原非必填，`str`）随复制配置移除。目标 ACR 企业版实例 ID。**
  - **`build_config["copy"]["registry_config"]`（原非必填，`TemplateCopyRegistryConfig`）随复制配置移除。** 原可选子项为  `auth_config.user_name`、`auth_config.password`（`str`），`cert_config.insecure`（`bool`），`network_config.vpc_id`、`network_config.v_switch_id`、`network_config.security_group_id`（`str`）。
  - **`build_config["os_type"]`（原非必填，`str`）0.0.1 只在创建时接受操作系统类型。**
- 调整
  - **普通模板 `build_config.steps` 的步骤在 preview 可独立省略 `type`、`args`，也可传空步骤。0.0.1 每个步骤须提供类型和字符串参数数组，并按 USER、WORKDIR、ENV、RUN 的各自格式填写。非空步骤适用于 linux-amd64，归一化步骤总长度最多 16 KiB。**
  - **`qos`（非必填，`str` → `str | None`）preview 可传 `eco`、`std`、`pro`，可与运行或构建配置同时更新。0.0.1 普通模板单独更新该字段，取 `economy`、`default` 或 `performance`，传 `None` 恢复继承 Team 套餐。**
  - `template_id`（必填，`str`）preview 需要 `sandbox:GetTemplate` 和 `sandbox:UpdateTemplate`，操作多规格模板还需 `sandbox:ListTemplates`。0.0.1 只需 `sandbox:UpdateTemplate`，按传入的 ID 操作单个模板。**按 0.0.1 接口约定，仅可更新符合条件的二代普通模板。对一代、代际无法确认的普通模板或 Layer，即使只改 `qos` 也会返回 400。**
  - `runtime_config`（非必填，`dict | None`）可传 `None` 恢复整组默认配置，也可单独清除下列字段。
    - `cpu`（非必填，`int | float | None`）vCPU 核数，SDK 可提交小数，由服务按规格判断。
    - `memory_size`（非必填，`int | None`）内存容量，至少 1 MB。
    - `disk_size`（非必填，`int | None`）磁盘容量，至少 1 MB。
    - `allow_internet_access`（非必填，`bool | None`）是否允许访问公网。
    - `allowed_vpcs`（非必填，`list[str] | None`）允许访问的 VPC ID 列表。`[]` 清空列表。
    - `egress_vpc_config`（非必填，`dict | None`）出站 VPC 配置。
      - `vpc_id`（非必填，`str | None`）VPC ID。
      - `v_switch_ids`（非必填，`list[str] | None`）交换机 ID 列表。
      - `security_group_id`（非必填，`str | None`）安全组 ID。
      - `role`（非必填，`str | None`）VPC 访问角色。
    - `log_config`（非必填，`dict | None`）日志配置。
      - `project`（非必填，`str | None`）日志项目名。
      - `logstore`（非必填，`str | None`）日志库名。
  - `build_config`（非必填，`dict | None`）可传 `None` 清除整组覆盖并保留 `os_type`，也可单独清除下列字段。
    - `image`（非必填，`str | None`）镜像地址。
    - `start_command`（非必填，`str | None`）启动命令，UTF-8 最多 16 KiB。
    - `ready_command`（非必填，`str | None`）就绪检查命令，UTF-8 最多 16 KiB。
    - `steps`（非必填，`list[TemplateBuildStepOptions] | None`）构建步骤。传 `None` 清除已设置的步骤。
      - `type`（每项必填，`str`）指令类型，取 `USER`、`WORKDIR`、`ENV` 或 `RUN`。
      - `args`（每项必填，`list[str]`）按指令顺序排列的参数。每个字符串都不能包含空字符（`\0`）。
    - `install_storage_clients`（非必填，`bool | None`）是否安装存储客户端。
    - `network_config`（非必填，`dict | None`）构建时使用的网络。
      - `vpc_id`（非必填，`str | None`）VPC ID。
      - `v_switch_id`（非必填，`str | None`）交换机 ID。
      - `security_group_id`（非必填，`str | None`）安全组 ID。
    - `registry_config`（非必填，`dict | None`）镜像仓库配置。
      - `auth_config`（非必填，`dict | None`）仓库凭据。
        - `user_name`（非必填，`str | None`）用户名。
        - `password`（非必填，`str | None`）密码。
      - `cert_config`（非必填，`dict | None`）仓库证书配置。
        - `insecure`（非必填，`bool | None`）是否允许不安全的镜像仓库连接。

出参

- 删除
  - **`result.template.profiles`（原可缺，`list[TemplateProfileInfo]`）不再汇总各规格成员。** 每项原有 `cpu`（`int | float`）、`memory_size`（`int`，MB）、`cloud_name`（`str`），可含 `template_id`（`str`）与 `status`（`PublicTemplateStatusInfo`）。其中的 `state`、`finished_at`、`reason.message` 和 `reason.step` 均为可缺字符串。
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
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-delete" name="sdk-template-delete"></a><a href="template.md#templatedelete"><code>client.Template.delete</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - `template_id`（必填，`str`）preview 需要 `sandbox:GetTemplate` 和 `sandbox:DeleteTemplate`，操作多规格模板还需 `sandbox:ListTemplates`。0.0.1 只需 `sandbox:DeleteTemplate`，按传入的 ID 删除单个模板。按接口约定，删除 Layer 须通过权限和引用检查。**删除一代或代际无法确认的普通模板时返回 404。**

出参

- 调整
  - **从 preview 多规格回执的 `result.api_metadata.template_writes` 可读取每档的操作、模板 ID、服务请求 ID 和 HTTP 状态。0.0.1 每次处理一个模板，其写请求 ID 在 `result.api_metadata.request_id`。**
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-operation-error" name="sdk-template-operation-error"></a><code>TemplateOperationError</code><br><strong>【可能不兼容变更】</strong></td>
<td>

出参

- 删除
  - **多规格操作异常及其逐档结果。**
  - `template_id`（`str | None`，异常属性）。
  - `failed_template_id`（`str | None`，异常属性）。
  - `remaining_template_ids`（`tuple[str, ...]`，异常属性）。
  - `missing_sizes`（`tuple[tuple[int | float, int], ...]`，异常属性）。
  - `creation_marker`（`str | None`，异常属性）。
  - `causes`（`tuple[BaseException, ...]`，异常属性）。
  - `template_writes`（`tuple[TemplateWriteReceipt, ...]`，异常属性）。
  - `request_ids`（`tuple[str, ...]`，异常属性）。

0.0.1 每次只操作一个模板。服务拒绝时从 `CloudApiError.request_id` 读取请求 ID。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-list-available" name="sdk-template-list-available"></a><code>client.Template.list_available</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `team_id`（`str`，必填）。
  - `limit`（`int / None`，非必填）。
  - `next_token`（`str / None`，非必填）。
  - `request_timeout`（`float / None`，非必填）。
  - `api_headers`（`dict[str, str] / None`，非必填）。

出参

- 删除
  - **`AvailableResourcePage`。**
  - `result.items`（`list[dict[str, Any]]`，必返）。
  - `result.next_token`（`str | None`，必返）。
  - `result.api_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata.status_code`（`int`，必返）。
  - `result.api_metadata.request_id`（`str`，可缺）。
  - `result.api_metadata.headers`（`dict[str, str]`，必返）。
  - `result.api_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.api_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.api_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。

用 [Template 列表](template.md#templatelist) 查询 Team 中可见的云模板。原网关目录中的别名、构建历史和统计信息没有完整对应字段。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-exists" name="sdk-template-exists"></a><code>client.Template.exists</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `name`（`str`，必填）。
  - `team_id`（`str`，必填）。
  - `request_timeout`（`float / None`，非必填）。
  - `api_headers`（`dict[str, str] / None`，非必填）。

出参

- 删除
  - **`bool`，存在性判断结果。**

按实际模板 ID 查询详情。若只有名称，可遍历模板列表并逐个核对完整名称。没有别名存在性接口。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-alias-exists" name="sdk-template-alias-exists"></a><code>client.Template.alias_exists</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `alias`（`str`，必填）。
  - `team_id`（`str`，必填）。
  - `request_timeout`（`float / None`，非必填）。
  - `api_headers`（`dict[str, str] / None`，非必填）。

出参

- 删除
  - **`bool`，存在性判断结果。**

目标接口只提供云模板名和 ID。不要将查无同名模板视作别名可用。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-build" name="sdk-template-build"></a><code>client.Template.build</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `template`（`FinalTemplateRecipe | e2b.template.main.TemplateFinal | e2b.template.main.TemplateBuilder`，必填）。
  - `name`（`str / None`，非必填）。
  - `alias`（`str / None`，非必填）。
  - `tags`（`list[str] / None`，非必填）。
  - `cpu_count`（`int`、`float` 或 `None`，非必填）。
  - `memory_mb`（`int / None`，非必填）。
  - `min_free_disk_mb`（`int / None`，非必填）。
  - `skip_cache`（`bool`，非必填）。
  - `on_build_logs`（`Callable[[LogEntry], None] / None`，非必填）。
  - `team_id`（`str`，必填）。
  - `request_timeout`（`float / None`，非必填）。
  - `api_headers`（`dict[str, str] / None`，非必填）。

出参

- 删除
  - **`TemplateBuildResult`。**
  - `result.template_id`（`str`，必返）。
  - `result.build_id`（`str`，必返）。
  - `result.name`（`str`，必返）。
  - `result.alias`（`str`，必返）。
  - `result.tags`（`list[str]`，必返）。
  - `result.extra_fields`（`dict[str, Any]`，必返）。
  - `result.request_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata.status_code`（`int`，必返）。
  - `result.api_metadata.request_id`（`str`，可缺）。
  - `result.api_metadata.headers`（`dict[str, str]`，必返）。
  - `result.api_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.api_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.api_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。
  - `result.request_metadata.status_code`（`int`，必返）。
  - `result.request_metadata.request_id`（`str`，可缺）。
  - `result.request_metadata.headers`（`dict[str, str]`，必返）。
  - `result.request_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.request_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.request_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。

改用 [创建模板](template.md#templatecreate) 提交镜像和构建步骤，再按模板 ID 查询状态。创建成功仅表示已受理。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-build-in-background" name="sdk-template-build-in-background"></a><code>client.Template.build_in_background</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `template`（`FinalTemplateRecipe | e2b.template.main.TemplateFinal | e2b.template.main.TemplateBuilder`，必填）。
  - `name`（`str / None`，非必填）。
  - `alias`（`str / None`，非必填）。
  - `tags`（`list[str] / None`，非必填）。
  - `cpu_count`（`int`、`float` 或 `None`，非必填）。
  - `memory_mb`（`int / None`，非必填）。
  - `min_free_disk_mb`（`int / None`，非必填）。
  - `skip_cache`（`bool`，非必填）。
  - `on_build_logs`（`Callable[[LogEntry], None] / None`，非必填）。
  - `team_id`（`str`，必填）。
  - `request_timeout`（`float / None`，非必填）。
  - `api_headers`（`dict[str, str] / None`，非必填）。

出参

- 删除
  - **`TemplateBuildResult`。**
  - `result.template_id`（`str`，必返）。
  - `result.build_id`（`str`，必返）。
  - `result.name`（`str`，必返）。
  - `result.alias`（`str`，必返）。
  - `result.tags`（`list[str]`，必返）。
  - `result.extra_fields`（`dict[str, Any]`，必返）。
  - `result.request_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata.status_code`（`int`，必返）。
  - `result.api_metadata.request_id`（`str`，可缺）。
  - `result.api_metadata.headers`（`dict[str, str]`，必返）。
  - `result.api_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.api_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.api_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。
  - `result.request_metadata.status_code`（`int`，必返）。
  - `result.request_metadata.request_id`（`str`，可缺）。
  - `result.request_metadata.headers`（`dict[str, str]`，必返）。
  - `result.request_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.request_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.request_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。

目标创建请求受理后会返回模板信息。保存模板 ID，后续按该 ID 查询构建状态。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-get-build-status" name="sdk-template-get-build-status"></a><code>client.Template.get_build_status</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `template_id`（`str`，必填）。
  - `build_id`（`str`，必填）。
  - `logs_offset`（`int / None`，非必填）。
  - `team_id`（`str`，必填）。
  - `request_timeout`（`float / None`，非必填）。
  - `api_headers`（`dict[str, str] / None`，非必填）。

出参

- 删除
  - **`TemplateBuildStatusResult`。**
  - `result.template_id`（`str`，必返）。
  - `result.build_id`（`str`，必返）。
  - `result.status`（`str`，必返）。
  - `result.logs`（`list[str]`，必返）。
  - `result.log_entries`（`list[dict[str, Any]]`，必返）。
  - `result.reason`（`dict[str, Any] | None`，可缺）。
  - `result.extra_fields`（`dict[str, Any]`，必返）。
  - `result.api_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata.status_code`（`int`，必返）。
  - `result.api_metadata.request_id`（`str`，可缺）。
  - `result.api_metadata.headers`（`dict[str, str]`，必返）。
  - `result.api_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.api_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.api_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。

用模板详情中的 `result.template.status.state` 查看当前状态。目标接口没有按构建 ID 查询某次日志的等价方法。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-build-logger" name="sdk-template-build-logger"></a><code>default_build_logger</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `min_level`（`LogEntryLevel | None`，非必填）。

出参

- 删除
  - **`Callable[[LogEntry], None]`，构建日志回调。**

下列类型也不再由 `agent_sandbox_sdk` 导出，请移除相应导入。

  - `LogEntry`，含 `timestamp`（`datetime`）、`level`（`LogEntryLevel`）和 `message`（`str`）。
  - `LogEntryLevel`，原日志级别为 `debug`、`info`、`warn` 或 `error`。
  - `LogEntryStart`，日志开始标记。
  - `LogEntryEnd`，日志结束标记。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-get-tags" name="sdk-template-get-tags"></a><code>client.Template.get_tags</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `template_id`（`str`，必填）。
  - `team_id`（`str`，必填）。
  - `request_timeout`（`float / None`，非必填）。
  - `api_headers`（`dict[str, str] / None`，非必填）。

出参

- 删除
  - **`TemplateTagsResult`。**
  - `result.items`（`list[dict[str, Any]]`，必返）。
  - `result.items[i]["tag"]`（`str`，必返）。
  - `result.items[i]["buildID"]`（`str`，必返）。
  - `result.items[i]["createdAt"]`（`str`，必返）。
  - `result.api_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata.status_code`（`int`，必返）。
  - `result.api_metadata.request_id`（`str`，可缺）。
  - `result.api_metadata.headers`（`dict[str, str]`，必返）。
  - `result.api_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.api_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.api_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。

构建标签与资源标签用途不同。资源标签无法还原某次构建的别名。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-assign-tags" name="sdk-template-assign-tags"></a><code>client.Template.assign_tags</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `target_name`（`str`，必填）。
  - `tags`（`str / list[str]`，必填）。
  - `team_id`（`str`，必填）。
  - `request_timeout`（`float / None`，非必填）。
  - `api_headers`（`dict[str, str] / None`，非必填）。

出参

- 删除
  - **`AssignedTemplateTags`。**
  - `result.build_id`（`str`，必返）。
  - `result.tags`（`list[str]`，必返）。
  - `result.extra_fields`（`dict[str, Any]`，必返）。
  - `result.api_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata.status_code`（`int`，必返）。
  - `result.api_metadata.request_id`（`str`，可缺）。
  - `result.api_metadata.headers`（`dict[str, str]`，必返）。
  - `result.api_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.api_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.api_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。

需要固定版本时保存实际的模板 ID。资源标签不指向构建 ID。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-remove-tags" name="sdk-template-remove-tags"></a><code>client.Template.remove_tags</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `name`（`str`，必填）。
  - `tags`（`str / list[str]`，必填）。
  - `team_id`（`str`，必填）。
  - `request_timeout`（`float / None`，非必填）。
  - `api_headers`（`dict[str, str] / None`，非必填）。

出参

- 删除
  - **`OperationSuccessResult`。**
  - `result.code`（`str | None`，缺失时为 None）。
  - `result.message`（`str | None`，缺失时为 None）。
  - `result.request_id`（`str | None`，缺失时为 None）。
  - `result.extra_fields`（`dict[str, Any]`，必返）。
  - `result.api_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata.status_code`（`int`，必返）。
  - `result.api_metadata.request_id`（`str`，可缺）。
  - `result.api_metadata.headers`（`dict[str, str]`，必返）。
  - `result.api_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.api_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.api_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。

目标接口没有移除构建别名的操作。不要用删除模板来代替。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-builder" name="sdk-recipe-builder"></a><code>client.Template(...)</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `file_context_path`（`str | Path | None`，非必填）。
  - `file_ignore_patterns`（`list[str] | None`，非必填）。

出参

- 删除
  - **指定本机上下文的构建器配置。**

仍可用 `client.Template()` 开始构造[镜像配方](recipes.md)。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-from-template" name="sdk-recipe-from-template"></a><code>builder.from_template</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `template`（`str`，必填）。

出参

- 删除
  - **`TemplateRecipe`，以另一模板为基础的配方。**

先在构建环境中生成目标地域可拉取的镜像，随后按[镜像配方](recipes.md)创建模板。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-from-dockerfile" name="sdk-recipe-from-dockerfile"></a><code>builder.from_dockerfile</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `dockerfile_content_or_path`（`str`，必填）。

出参

- 删除
  - **`TemplateRecipe`，从 Dockerfile 解析的配方。**

先在构建环境中生成目标地域可拉取的镜像，随后按[镜像配方](recipes.md)创建模板。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-from-aws" name="sdk-recipe-from-aws"></a><code>builder.from_aws_registry</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `image`（`str`，必填）。
  - `access_key_id`（`str`，必填）。
  - `secret_access_key`（`str`，必填）。
  - `region`（`str`，必填）。

出参

- 删除
  - **`TemplateRecipe`，含 AWS 仓库配置的配方。**

先在构建环境中生成目标地域可拉取的镜像，随后按[镜像配方](recipes.md)创建模板。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-from-gcp" name="sdk-recipe-from-gcp"></a><code>builder.from_gcp_registry</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `image`（`str`，必填）。
  - `service_account_json`（`str | dict`，必填）。

出参

- 删除
  - **`TemplateRecipe`，含 GCP 仓库配置的配方。**

先在构建环境中生成目标地域可拉取的镜像，随后按[镜像配方](recipes.md)创建模板。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-builder-skip-cache" name="sdk-recipe-builder-skip-cache"></a><code>builder.skip_cache</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - 无入参。

出参

- 删除
  - **`TemplateBuilder`，带缓存设置的构建器。**

目标创建请求没有跳过缓存的字段。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-skip-cache" name="sdk-recipe-skip-cache"></a><code>recipe.skip_cache</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - 无入参。

出参

- 删除
  - **`TemplateRecipe`，带缓存设置的配方。**

目标创建请求没有逐步骤的缓存开关。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-copy" name="sdk-recipe-copy"></a><code>recipe.copy</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `src`（`str | Path | list[str | Path]`，必填）。
  - `dest`（`str | Path`，必填）。
  - `force_upload`（`Literal[True] | None`，非必填）。
  - `user`（`str | None`，非必填）。
  - `mode`（`int | None`，非必填）。
  - `resolve_symlinks`（`bool | None`，非必填）。
  - `gzip`（`bool | None`，非必填）。

出参

- 删除
  - **`TemplateRecipe`，本机文件 COPY 步骤。**

先在构建环境中生成目标地域可拉取的镜像，随后按[镜像配方](recipes.md)创建模板。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-copy-items" name="sdk-recipe-copy-items"></a><code>recipe.copy_items</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `items`（`list[CopyItem]`，必填）。
  - `items[].src`（`str | Path | list[str | Path]`，必填）。
  - `items[].dest`（`str | Path`，必填）。
  - `items[].forceUpload`（`Literal[True] | None`，非必填）。
  - `items[].user`（`str | None`，非必填）。
  - `items[].mode`（`int | None`，非必填）。
  - `items[].resolveSymlinks`（`bool | None`，非必填）。
  - `items[].gzip`（`bool | None`，非必填）。

出参

- 删除
  - **`TemplateRecipe`，批量 COPY 步骤。**

先在构建环境中生成目标地域可拉取的镜像，随后按[镜像配方](recipes.md)创建模板。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-to-json" name="sdk-recipe-to-json"></a><code>builder.to_json</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `template`（`FinalTemplateRecipe`，必填）。

出参

- 删除
  - **`str`，网关配方的 JSON 文本。**

可在应用中保存创建模板用的镜像和步骤。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-recipe-to-dockerfile" name="sdk-recipe-to-dockerfile"></a><code>builder.to_dockerfile</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `template`（`FinalTemplateRecipe`，必填）。

出参

- 删除
  - **`str`，Dockerfile 文本。**

需要 Dockerfile 时请维护原始构建文件。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-create" name="sdk-team-create"></a><a href="team.md#teamcreate"><code>client.Team.create</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **`qos`（非必填，`str`）preview 接受 `eco`、`std`、`pro`、`ent`。0.0.1 使用 `economy`、`default`、`performance`，升级时按目标套餐选值。**



出参

- 新增
  - `result.team.plan`（可缺，`str`）可单独读取服务返回的套餐字段，和 `result.team.qos` 分别取值。
- 调整
  - `result.team.qos`（可缺，`str`）团队套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-get-info" name="sdk-team-get-info"></a><a href="team.md#teamget_info"><code>client.Team.get_info</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

出参

- 新增
  - `result.team.plan`（可缺，`str`）可单独读取服务返回的套餐字段，和 `result.team.qos` 分别取值。
  - `result.extra_fields`（`dict[str, Any]`）可读取服务在团队详情之外额外返回的字段，保留原字段名。preview 在此处返回 `{}`。
  - `result.team.extra_fields`（`dict[str, Any]`）可读取团队对象内额外返回的字段。preview 在此处返回 `{}`。

- 调整
  - `result.team.qos`（可缺，`str`）团队套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-list" name="sdk-team-list"></a><a href="team.md#teamlist"><code>client.Team.list</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - **`page_number`（原非必填，`int`）是 preview 的独立页码参数，与 `next_token` 互斥。**

- 调整
  - `next_token`（非必填，`str | None`）两版查询首页时均可省略，按 `pages.has_next` 调用 `pages.next_items()` 续页。**preview 将上一页给出的页码字符串（如 `"2"`）作为 `pageNumber` 发送。0.0.1 手动续页时须原样传回本版同一查询返回的游标。**
  - **`qos`（非必填，`str`）preview 接受 `eco`、`std`、`pro`、`ent`。0.0.1 使用 `economy`、`default`、`performance`，升级时按目标套餐选值。**

出参

- 新增
  - `item.plan`（可缺，`str`）可单独读取服务返回的套餐字段，和 `item.qos` 分别取值。
- 删除
  - **`pages.last_metadata.envelope_fields["pageNumber"]`（`int`）页码。**
  - **`pages.last_metadata.envelope_fields["pageSize"]`（`int`）每页数量。**
  - **`pages.last_metadata.envelope_fields["total"]`（`int`）总数。**
- 调整
  - `pages.next_token`（`str | None`）preview 返回下一页的页号字符串，如 `"2"`。0.0.1 返回服务游标。两版读完末页后均为 `None`。
  - `item.qos`（可缺，`str`）团队套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - **`page.teams`（`list[TeamInfo]`）缺省时，`next_items()` 的异常由 `CloudResponseContractError` 改为 `PaginationContractError`。**
  - **`page.total`（`int`）团队总数，必返 → 可缺。**
  - `page.max_results`（`int`）每页数量上限。 **必返 → SDK 允许缺失。** 服务约定在游标分页时返回。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-update" name="sdk-team-update"></a><a href="team.md#teamupdate"><code>client.Team.update</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **`qos`（非必填，`str`）preview 接受 `eco`、`std`、`pro`、`ent`。0.0.1 使用 `economy`、`default`、`performance`，升级时按目标套餐选值。**



出参

- 新增
  - `result.team.plan`（可缺，`str`）可单独读取服务返回的套餐字段，和 `result.team.qos` 分别取值。
- 调整
  - `result.team.qos`（可缺，`str`）团队套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-delete" name="sdk-team-delete"></a><a href="team.md#teamdelete"><code>client.Team.delete</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-create" name="sdk-apikey-create"></a><a href="api-key.md#apikeycreate"><code>client.ApiKey.create</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **`team_id`（`str`）从可省略改为必填，用于目标 POP 路径。**

出参

- 新增
  - `result.api_key.team_plan`（可缺，`str`）可单独读取服务返回的套餐字段，和 `result.api_key.team_qos` 分别取值。
- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-get-info" name="sdk-apikey-get-info"></a><a href="api-key.md#apikeyget_info"><code>client.ApiKey.get_info</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **`team_id`（`str`）从可省略改为必填，用于目标 POP 路径。**

出参

- 新增
  - `result.api_key.team_plan`（可缺，`str`）可单独读取服务返回的套餐字段，和 `result.api_key.team_qos` 分别取值。
- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-list" name="sdk-apikey-list"></a><a href="api-key.md#apikeylist"><code>client.ApiKey.list</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - **`page_number`（原非必填，`int`）是 preview 的独立页码参数，与 `next_token` 互斥。**

- 调整
  - `next_token`（非必填，`str | None`）两版查询首页时均可省略，按 `pages.has_next` 调用 `pages.next_items()` 续页。**preview 将上一页给出的页码字符串（如 `"2"`）作为 `pageNumber` 发送。0.0.1 手动续页时须原样传回本版同一查询返回的游标。**
  - **`team_id`（`str`）从可省略改为必填，用于目标 POP 路径。**

出参

- 新增
  - `item.team_plan`（可缺，`str`）可单独读取服务返回的套餐字段，和 `item.team_qos` 分别取值。
- 删除
  - **`pages.last_metadata.envelope_fields["pageNumber"]`（`int`）页码。**
  - **`pages.last_metadata.envelope_fields["pageSize"]`（`int`）每页数量。**
  - **`pages.last_metadata.envelope_fields["total"]`（`int`）总数。**
- 调整
  - `pages.next_token`（`str | None`）preview 返回下一页的页号字符串，如 `"2"`。0.0.1 返回服务游标。两版读完末页后均为 `None`。
  - `item.team_qos`（可缺，`str`）所属团队的套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - **`page.api_keys`（`list[ApiKeyInfo]`）缺省时，`next_items()` 的异常由 `CloudResponseContractError` 改为 `PaginationContractError`。**
  - **`page.max_results`（`int`）每页数量上限，必返 → 可缺。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-update" name="sdk-apikey-update"></a><a href="api-key.md#apikeyupdate"><code>client.ApiKey.update</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **`team_id`（`str`）从可省略改为必填，用于目标 POP 路径。**
  - `api_key_id`（必填，`str`）两版都需要 `sandbox:UpdateApiKey`。preview 另传 `team_id` 时还需 `sandbox:DescribeApiKey`。0.0.1 由服务按路径校验归属。

出参

- 新增
  - `result.api_key.team_plan`（可缺，`str`）可单独读取服务返回的套餐字段，和 `result.api_key.team_qos` 分别取值。
- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-reset" name="sdk-apikey-reset"></a><a href="api-key.md#apikeyreset"><code>client.ApiKey.reset</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **`team_id`（`str`）从可省略改为必填，用于目标 POP 路径。**
  - `api_key_id`（必填，`str`）两版都需要 `sandbox:ResetApiKey`。preview 另传 `team_id` 时还需 `sandbox:DescribeApiKey`。0.0.1 由服务按路径校验归属。

出参

- 新增
  - `result.api_key.team_plan`（可缺，`str`）可单独读取服务返回的套餐字段，和 `result.api_key.team_qos` 分别取值。
- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 原样返回服务给出的 `eco`、`std`、`pro` 或 `ent`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-delete" name="sdk-apikey-delete"></a><a href="api-key.md#apikeydelete"><code>client.ApiKey.delete</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **`team_id`（`str`）从可省略改为必填，用于目标 POP 路径。**
  - `api_key_id`（必填，`str`）两版都需要 `sandbox:DeleteApiKey`。preview 另传 `team_id` 时还需 `sandbox:DescribeApiKey`。0.0.1 由服务按路径校验归属。

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-quota-get-info" name="sdk-quota-get-info"></a><a href="quota.md#quotaget_info"><code>client.Quota.get_info</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

出参

- 调整
  - **`result.usage.memory_size`（可缺，MB）从 `int | float` 改为 `int`。**
  - `result.quota.cpu`（可缺）`int` → `int | float`。
  - `result.quota.memory_size`（可缺，`int`，MB）preview 的正值是 1024 的倍数。**0.0.1 可返回其他整 MB 值，例如 1537。**
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-quota-list" name="sdk-quota-list"></a><a href="quota.md#quotalist"><code>client.Quota.list</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

出参

- 调整
  - `item.cpu`（可缺）`int` → `int | float`。
  - `item.memory_size`（可缺，`int`，MB）preview 的正值是 1024 的倍数。**0.0.1 可返回其他整 MB 值，例如 1537。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-quota-update" name="sdk-quota-update"></a><a href="quota.md#quotaupdate"><code>client.Quota.update</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - `cpu`（非必填）`int` → `int | float`。服务决定可用的核数。
  - **四项并发参数从 `int | None` 改为 `int`，可省略，分别是 `create_snapshot_concurrency`、`pause_concurrency`、`create_sandbox_concurrency`、`resume_concurrency`。**
  - `memory_size`（非必填，`int`，MB）preview 的正数须为 1024 的倍数。0.0.1 以 MB 提交。两版均可传 `0`。按目标服务约定，传 `-1` 时须同时传 `cpu=-1`。

出参

- 调整
  - `result.usage`（`QuotaUsageInfo`）由可缺改为必返。
  - **`result.usage.memory_size`（可缺，MB）从 `int | float` 改为 `int`。**
  - `result.quota.cpu`（可缺）`int` → `int | float`。
  - `result.quota.memory_size`（可缺，`int`，MB）preview 的正值是 1024 的倍数。**0.0.1 可返回其他整 MB 值，例如 1537。**
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-quota-delete" name="sdk-quota-delete"></a><a href="quota.md#quotadelete"><code>client.Quota.delete</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-volume-create" name="sdk-volume-create"></a><a href="volume.md#volumecreate"><code>client.Volume.create</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **传入 `vpc_config` 后，其中的 `vpc_id`、`security_group_id`（`str`）和 `v_switch_ids`（`list[str]`）由非必填改为必填。**
  - **选用相应存储时，`oss_volume_config.bucket_name`、`agentic_bucket_volume_config.agentic_bucket`、`agentic_bucket_volume_config.bucket_name` 和 `agentic_fs_volume_config.server_addr` 均从非必填改为必填字符串。**
  - **`juice_fs_volume_config`（非必填）在 preview 可传空对象，或只传五个字段中的任意几项。0.0.1 选用 JuiceFS 后，`name`、`base_url`、`token`（`str`）均为必填。`remote_dir`（`str`）和 `args`（`list[str]`）仍为选填。**
  - `oss_volume_config.endpoint`（`str`）**选用 OSS 时由可省略改为必填。** 填写 OSS 服务地址。
  - `agentic_bucket_volume_config.endpoint`（`str`）**选用 Agentic Bucket 时由可省略改为必填。** 填写该存储服务的地址。

出参

- 删除
  - **`result.volume.token`、`result.volume.domain`（原可缺或空，`str | None`）是 preview 在服务实际返回时提供的卷内容服务令牌和域名，独立于 JuiceFS 挂载配置。0.0.1 卷响应未声明这两个顶层字段。**
  - **`result.volume.juice_fs_volume_config.token`（原可缺，`str`）在 preview 可读取服务返回的 JuiceFS 挂载令牌。0.0.1 将此字段声明为只写，未提供响应读取入口。**

- 调整
  - `result.volume.oss_volume_config` 返回该配置时
    - `bucket_name`、`endpoint`（`str`）可缺 → 必返。
  - `result.volume.agentic_bucket_volume_config` 返回该配置时
    - `agentic_bucket`（`str`）可缺 → 必返。
    - `bucket_name`（`str`）可缺 → 必返。
    - `endpoint`（`str`）可缺 → 必返。
  - `result.volume.juice_fs_volume_config` 返回该配置时
    - `name`（`str`）可缺 → 必返。
    - `base_url`（`str`）可缺 → 必返。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-volume-get-info" name="sdk-volume-get-info"></a><a href="volume.md#volumeget_info"><code>client.Volume.get_info</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

出参

- 删除
  - **`result.volume.token`、`result.volume.domain`（原可缺或空，`str | None`）是 preview 在服务实际返回时提供的卷内容服务令牌和域名，独立于 JuiceFS 挂载配置。0.0.1 卷响应未声明这两个顶层字段。**
  - **`result.volume.juice_fs_volume_config.token`（原可缺，`str`）在 preview 可读取服务返回的 JuiceFS 挂载令牌。0.0.1 将此字段声明为只写，未提供响应读取入口。**

- 调整
  - `result.volume.oss_volume_config` 返回该配置时
    - `bucket_name`、`endpoint`（`str`）可缺 → 必返。
  - `result.volume.agentic_bucket_volume_config` 返回该配置时
    - `agentic_bucket`（`str`）可缺 → 必返。
    - `bucket_name`（`str`）可缺 → 必返。
    - `endpoint`（`str`）可缺 → 必返。
  - `result.volume.juice_fs_volume_config` 返回该配置时
    - `name`（`str`）可缺 → 必返。
    - `base_url`（`str`）可缺 → 必返。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-volume-list" name="sdk-volume-list"></a><a href="volume.md#volumelist"><code>client.Volume.list</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **`team_id`（`str`）从可省略改为必填，用于目标 POP 路径。**

出参

- 删除
  - **`item.token`、`item.domain`（原可缺或空，`str | None`）是 preview 在服务实际返回时提供的卷内容服务令牌和域名，独立于 JuiceFS 挂载配置。0.0.1 卷响应未声明这两个顶层字段。**
  - **`item.juice_fs_volume_config.token`（原可缺，`str`）在 preview 可读取服务返回的 JuiceFS 挂载令牌。0.0.1 将此字段声明为只写，未提供响应读取入口。**

- 调整
  - `item.oss_volume_config` 返回该配置时
    - `bucket_name`、`endpoint`（`str`）可缺 → 必返。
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
<td valign="top"><a id="sdk-volume-update" name="sdk-volume-update"></a><a href="volume.md#volumeupdate"><code>client.Volume.update</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **选用相应存储时，`oss_volume_config.bucket_name`、`agentic_bucket_volume_config.agentic_bucket`、`agentic_bucket_volume_config.bucket_name` 和 `agentic_fs_volume_config.server_addr` 均从非必填改为必填字符串。**
  - **`juice_fs_volume_config`（非必填）在 preview 可传空对象，或只传五个字段中的任意几项。0.0.1 选用 JuiceFS 后，`name`、`base_url`、`token`（`str`）均为必填。`remote_dir`（`str`）和 `args`（`list[str]`）仍为选填。**
  - `oss_volume_config.endpoint`（`str`）**选用 OSS 时由可省略改为必填。** 填写 OSS 服务地址。
  - `agentic_bucket_volume_config.endpoint`（`str`）**选用 Agentic Bucket 时由可省略改为必填。** 填写该存储服务的地址。
  - `role`（非必填，`str | None`）0.0.1 可单独修改角色，传 `None` 清除角色。
  - `vpc_config`（非必填，`dict | None`）preview 不接收显式空值。0.0.1 可单独修改 VPC 配置，传 `None` 清除配置。传字典时整体替换，须含以下字段。
    - `vpc_id`（必填，`str`）VPC ID。
    - `security_group_id`（必填，`str`）安全组 ID。
    - `v_switch_ids`（必填，`list[str]`）交换机 ID，至少一项。

出参

- 删除
  - **`result.volume.token`、`result.volume.domain`（原可缺或空，`str | None`）是 preview 在服务实际返回时提供的卷内容服务令牌和域名，独立于 JuiceFS 挂载配置。0.0.1 卷响应未声明这两个顶层字段。**
  - **`result.volume.juice_fs_volume_config.token`（原可缺，`str`）在 preview 可读取服务返回的 JuiceFS 挂载令牌。0.0.1 将此字段声明为只写，未提供响应读取入口。**

- 调整
  - `result.volume.oss_volume_config` 返回该配置时
    - `bucket_name`、`endpoint`（`str`）可缺 → 必返。
  - `result.volume.agentic_bucket_volume_config` 返回该配置时
    - `agentic_bucket`（`str`）可缺 → 必返。
    - `bucket_name`（`str`）可缺 → 必返。
    - `endpoint`（`str`）可缺 → 必返。
  - `result.volume.juice_fs_volume_config` 返回该配置时
    - `name`（`str`）可缺 → 必返。
    - `base_url`（`str`）可缺 → 必返。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-volume-delete" name="sdk-volume-delete"></a><a href="volume.md#volumedelete"><code>client.Volume.delete</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-volume-list-available" name="sdk-volume-list-available"></a><code>client.Volume.list_available</code><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 删除
  - `team_id`（`str`，必填）。
  - `request_timeout`（`float / None`，非必填）。
  - `api_headers`（`dict[str, str] / None`，非必填）。

出参

- 删除
  - **`AvailableResourcePage`。**
  - `result.items`（`list[dict[str, Any]]`，必返）。
  - `result.next_token`（`str | None`，必返）。
  - `result.api_metadata`（`ApiMetadata`，必返）。
  - `result.api_metadata.status_code`（`int`，必返）。
  - `result.api_metadata.request_id`（`str`，可缺）。
  - `result.api_metadata.headers`（`dict[str, str]`，必返）。
  - `result.api_metadata.header_values`（`dict[str, list[str]]`，必返）。
  - `result.api_metadata.envelope_fields`（`Mapping[str, Any]`，必返）。
  - `result.api_metadata.template_writes`（`tuple[TemplateWriteReceipt, ...]`，必返）。

用 [Volume 列表](volume.md#volumelist) 按 Team 查询已注册的卷。它使用 RAM 签名，返回结构和可见范围与网关目录不同。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-snapshot-create" name="sdk-snapshot-create"></a><a href="snapshot.md#snapshotcreate"><code>client.Snapshot.create</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 新增
  - `snapshot_retention`（非必填，64 位 `int`，秒）快照保留时长。省略时按服务的保留策略处理。可设置的时长由服务决定。
  - `client_token`（非必填，非空 `str`）快照创建请求的幂等标识。支持幂等的服务对同一账号、Team 下使用同一标识且参数相同的创建请求去重，有效期为首次受理后 24 小时。
- 调整
  - `sandbox_id`（必填，`str`）preview 接受由 `client.Sandbox.create` 创建的二代实例 ID。**0.0.1 要求源实例属于当前 Team、由 POP 创建且当前身份有权访问。按接口约定，创建来源为 E2B、缺失或未知的可见实例返回 403。**

出参

- 删除
  - **`result.snapshot.names`（原可缺或空，`list[str] | None`）在 preview 可读取服务返回的完整名称数组。0.0.1 的快照模型只声明单个名称 `name`。**

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-snapshot-get-info" name="sdk-snapshot-get-info"></a><a href="snapshot.md#snapshotget_info"><code>client.Snapshot.get_info</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

出参

- 删除
  - **`result.snapshot.names`（原可缺或空，`list[str] | None`）在 preview 可读取服务返回的完整名称数组。0.0.1 的快照模型只声明单个名称 `name`。**

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-snapshot-list" name="sdk-snapshot-list"></a><a href="snapshot.md#snapshotlist"><code>client.Snapshot.list</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - **`team_id`（`str`）从可省略改为必填，用于目标 POP 路径。**
  - `next_token`（非必填，`str | None`）**0.0.1 要求游标与原查询的账号、Team、筛选条件一致。**
  - `max_results`（非必填，`int`）默认 20。两版 SDK 都接受 32 位整数，实际每页数量由服务决定。

出参

- 删除
  - **`item.names`（原可缺或空，`list[str] | None`）在 preview 可读取服务返回的完整名称数组。0.0.1 的快照模型只声明单个名称 `name`。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-snapshot-delete" name="sdk-snapshot-delete"></a><a href="snapshot.md#snapshotdelete"><code>client.Snapshot.delete</code></a><br><strong>【可能不兼容变更】</strong></td>
<td>

入参

- 调整
  - `snapshot_id`（必填，`str`）快照已过期但记录仍在时，preview 允许删除。**0.0.1 约定抛出 `CloudApiError`，`status_code` 为 404。**

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
</tbody>
</table>
