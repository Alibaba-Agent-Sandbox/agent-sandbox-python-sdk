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
  - **`api_key`（原选填，`str | None`）preview 的 Team API Key，须与 `api_key_team_id` 一起传。**
  - **`api_key_team_id`（原选填，`str | None`）Team API Key 所属的 Team ID。**
  - **`create_api_key_if_missing`（原选填，`bool`）默认 `False`。preview 仅在设为 `True` 且指定 Team 没有有效 Key 时自动申请创建。**
  - **`sandbox_endpoint`（原选填，`str | None`）preview 的 Sandbox 控制地址。** 0.0.1 使用必填的 `endpoint`（`str`）指定地域。
- 调整
  - `credential`（选填，`CredentialClient | None`）省略时使用默认凭据链。已有 RAM 凭据可以沿用。0.0.1 支持更细的授权范围，例如 `sandbox:GetTemplate` 可只授权一个模板。preview 用它查找 Team 中唯一有效的 Key 并读取明文。0.0.1 用它直接调用 Sandbox。**只有查 Key 权限的身份需要增加相应的 Sandbox 操作权限。** **0.0.1 移除原来查找 Team Key 时可能抛出的 `PreviewTeamKeyError`。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-create" name="sdk-sandbox-create"></a><code>client.Sandbox.create</code><br>【可能不兼容变更】</td>
<td>

入参

- 新增
  - `snapshot_id`（四选一，`str`）按快照 UUID 恢复。与 `template_id`、`template_name`、`snapshot_name` 合计必选一项。按名称恢复的 `snapshot_name` 仍取 `TeamName/name` 或 `TeamName/name:tag`。
  - `client_token`（选填，非空 `str`）创建请求的去重标识。去重需服务支持，约定范围为同一账号和 Team，首次受理后 24 小时有效。
  - `idle_timeout`（选填，`int`）空闲时限，单位为秒。至少为 1，且小于实际采用的总时长。`timeout` 省略或为 0 时取服务默认值，1–59 秒按 60 秒计算。
  - `paused_retention`（选填，`int`）手动或自动暂停后的保留秒数，取值范围由服务校验。
  - `resource_tags`（选填，`list[dict]`）实例的资源标签。
    - `tag_key`（每项必填，`str`）标签键，至少 1 个字符。
    - `tag_value`（每项必填，`str`）标签值，可为空字符串。
  - `layer_template_mounts`（选填，`list[dict]`）要挂载的 Layer 模板。
    - `mount_dir`（每项必填，`str`）实例内的绝对挂载路径。
    - `layer_templates`（每项必填，`list[dict]`）必须恰好有一项。
      - `layer_template_id`（每项必填，`str`）Layer 模板 ID，至少 1 个字符。
  - `iam["managed_identity"]["oauth"]`（选填，`dict`）托管身份的 OAuth 配置。设置时 `managed_identity["name"]` 必须是非空 `str`。
    - `m2m`（选填，`list[dict]`）机器身份使用的 OAuth 提供方。
      - `provider`（每项必填，`str`）提供方名称，至少 1 个字符。
      - `scopes`（每项选填，`list[str]`）授权范围，每个字符串至少 1 个字符。
      - `credential_ref`（每项选填，`str`）凭据引用，至少 1 个字符。
      - `custom_parameters`（每项选填，`dict`）提供方的自定义参数。
    - `user_federation`（选填，`list[dict]`）用户身份联合使用的 OAuth 提供方，每项字段与 `m2m` 相同。
    - `user_assertion_ref`（选填，`str`）用户身份断言引用，至少 1 个字符。与 `user_id` 最多选一项。
    - `user_id`（选填，`str`）用户 ID，至少 1 个字符。
    - `authorization_state`（选填，`str`）授权状态，至少 1 个字符。与 `callback_url` 成对传入。
    - `callback_url`（选填，`str`）OAuth 回调地址，必须是有效 URI。
- 调整
  - `template_id`（四选一，非空 `str`）**preview 可在这里传模板名（如 `"base"`）。0.0.1 按 ID 查找，按名称创建改用 `template_name`。** preview 拒绝 UUID 格式的模板 ID，0.0.1 接受此格式的实际模板 ID。
  - `template_name`（四选一，非空 `str`）preview 须有 `sandbox:ListTemplates` 权限，名称须匹配当前 Team 内唯一的二代普通模板。0.0.1 直接提交该 Team 的模板名称。 **名称找不到时，preview 在完成模板查询后抛 `ValueError`。0.0.1 收到服务拒绝时抛 `CloudApiError`。**
  - `snapshot_name`（四选一，非空 `str`）**名称未按 Team 限定时，preview 抛 `ValueError`。用快照恢复时同时传 `env_vars`、`volume_mounts`、`ingress_vpc_config`、`egress_vpc_config` 或 `iam`，preview 抛 `PreviewUnsupportedError`。0.0.1 交由服务校验，被拒绝时抛 `CloudApiError`。**
  - `on_timeout`（选填，`str`）`kill`、`pause` 以外新增 `pause_filesystem`，到期只保存文件系统。
  - `auto_resume`（选填，`bool`）默认 `False`。传 `True` 时，preview 的 `on_timeout` 须为 `pause`。0.0.1 还可为 `kill`。搭配 `pause_filesystem` 时须省略或传 `False`。
  - `request_timeout`（选填，`float | None`，秒）0.0.1 还将此超时用于读取 envd 版本，读取超时最多设为 5 秒。未配置超时或设为 0 时，该步骤使用 5 秒。

出参

- 新增
  - `sb.result.sandbox.snapshot_id`（可缺，`str`）源快照 ID。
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
  - **`sb.result.sandbox.extra_fields["alias"]`（原可缺，`str | int | None`）模板别名。**
  - **`sb.result.sandbox.extra_fields["clientID"]`（原可缺，`str | int | None`）客户端 ID。**
  - **`sb.result.sandbox.extra_fields["envdVersion"]`（原必返，非空 `str`）实例内的 envd 版本。**
  - **`sb.result.sandbox.extra_fields["memoryMB"]`（原可缺，`int | None`）原始内存容量，单位为 MiB。**
  - **`sb.result.sandbox.extra_fields["diskSizeMB"]`（原可缺，`int | None`）原始磁盘容量，单位为 MiB。**
- 调整
  - `sb.result.sandbox.template_name`（可缺，`str`）preview 从已核实的多规格模板创建时返回公开名称。0.0.1 使用服务回执提供的名称。
  - `sb`（必返，同步 `Sandbox`、异步 `AsyncSandbox`）创建时无需手填 envd 版本。preview 从连接回执中取得。0.0.1 在标准地域地址、有可用的同地域实例域名和实例令牌时尝试读取。**preview 的回执缺少版本时抛 `CloudResponseContractError`。0.0.1 读取不到版本时仍返回实例，使用 `commands`、`files`、`pty`、`is_running()`、`download_url()` 或 `upload_url()` 时抛 `DataConnectionUnavailable`。** 已确认端口域名时仍可用 `get_host(port)`。
  - `sb.result.code`　`str | None` → `str`（必返）。
  - `sb.result.message`　`str | None` → `str`（必返）。
  - `sb.result.request_id`　`str | None` → 非空 `str`（必返）。
  - `sb.result.sandbox.domain`（必返，`str`）实例接入域名。**preview 要求非空。0.0.1 接受空字符串，此时仍返回实例，不能使用该域名访问实例端口。**
  - `sb.result.sandbox.access_token`（必返，`str`）命令和文件操作使用的实例令牌。**preview 要求非空。0.0.1 接受空字符串，此时仍返回实例，不能使用需要该令牌的数据方法。**
  - `sb.result.sandbox.state`（必返，`str`）实例状态。preview 可能缺失。
  - `sb.result.sandbox.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `sb.result.sandbox.on_timeout`（必返，`str`）preview 可能缺失。**除 `kill`、`pause` 外，还可返回 `pause_filesystem`。**
  - `sb.result.sandbox.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`sb.result.sandbox.template_id`（可缺，`str`）preview 从已核实的多规格模板创建时返回默认档真实 ID，其他创建回执可能返回模板名。0.0.1 返回服务提供的模板 ID。**
  - `sb.result.sandbox.cpu`（可缺，`int | float`）vCPU 核数。**preview 只返回整数，0.0.1 也可返回小数。**
  - `sb.result.sandbox.memory_size`（可缺，`int`）内存容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。
  - `sb.result.sandbox.disk_size`（可缺，`int`）磁盘容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-connect" name="sdk-sandbox-connect"></a><code>client.Sandbox.connect</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `memory`（选填，`bool`）preview 可省略或传 `True`。0.0.1 在实例支持时还可传 `False`，从保存的文件系统重新启动，忽略已保存的内存。
  - `timeout`（选填，`int`）1–604740 秒，1–59 秒按 60 秒计算。实例设置了 `idle_timeout` 时，显式传入的 `timeout` 按上述规则计算后须大于它。省略时使用 300 秒，不作比较。
  - `request_timeout`（选填，`float | None`，秒）0.0.1 还将此超时用于读取 envd 版本，读取超时最多设为 5 秒。未配置超时或设为 0 时，该步骤使用 5 秒。

出参

- 新增
  - `sb.result.sandbox.template_name`（可缺，`str`）模板名称。
  - `sb.result.sandbox.snapshot_id`（可缺，`str`）源快照 ID。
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
  - **`sb.result.sandbox.extra_fields["alias"]`（原可缺，`str | int | None`）模板别名。**
  - **`sb.result.sandbox.extra_fields["clientID"]`（原可缺，`str | int | None`）客户端 ID。**
  - **`sb.result.sandbox.extra_fields["envdVersion"]`（原必返，非空 `str`）实例内的 envd 版本。**
  - **`sb.result.sandbox.extra_fields["memoryMB"]`（原可缺，`int | None`）原始内存容量，单位为 MiB。**
  - **`sb.result.sandbox.extra_fields["diskSizeMB"]`（原可缺，`int | None`）原始磁盘容量，单位为 MiB。**
- 调整
  - `sb`（必返，同步 `Sandbox`、异步 `AsyncSandbox`）重连时无需手填 envd 版本。preview 从连接回执中取得。0.0.1 在标准地域地址、有可用的同地域实例域名和实例令牌时尝试读取。**preview 的回执缺少版本时抛 `CloudResponseContractError`。0.0.1 读取不到版本时仍返回实例，使用 `commands`、`files`、`pty`、`is_running()`、`download_url()` 或 `upload_url()` 时抛 `DataConnectionUnavailable`。** 已确认端口域名时仍可用 `get_host(port)`。
  - `sb.result.code`　`str | None` → `str`（必返）。
  - `sb.result.message`　`str | None` → `str`（必返）。
  - `sb.result.request_id`　`str | None` → 非空 `str`（必返）。
  - `sb.result.sandbox.domain`（必返，`str`）实例接入域名。**preview 要求非空。0.0.1 接受空字符串，此时仍返回实例，不能使用该域名访问实例端口。**
  - `sb.result.sandbox.access_token`（必返，`str`）命令和文件操作使用的实例令牌。**preview 要求非空。0.0.1 接受空字符串，此时仍返回实例，不能使用需要该令牌的数据方法。**
  - `sb.result.sandbox.state`（必返，`str`）实例状态。preview 可能缺失。
  - `sb.result.sandbox.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `sb.result.sandbox.on_timeout`（必返，`str`）preview 可能缺失。**除 `kill`、`pause` 外，还可返回 `pause_filesystem`。**
  - `sb.result.sandbox.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`sb.result.sandbox.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**
  - `sb.result.sandbox.cpu`（可缺，`int | float`）vCPU 核数。**preview 只返回整数，0.0.1 也可返回小数。**
  - `sb.result.sandbox.memory_size`（可缺，`int`）内存容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。
  - `sb.result.sandbox.disk_size`（可缺，`int`）磁盘容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-constructor" name="sdk-sandbox-constructor"></a><code>client.Sandbox(connection=...)</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `envd_version`（`str`）两版只有手动构造 `Sandbox` 或 `AsyncSandbox` 时必填。preview 可读 `connection.sandbox.extra_fields["envdVersion"]`，传入值须与回执中的版本（若有）一致。**0.0.1 的连接回执没有这个键，手动构造时须另行取得实际版本。** 两版的 `create()`、`connect()` 均不接收此参数。

出参

- 调整
  - `sb.team_id`（必返，`str`）preview 手动传入的连接结果若缺少 Team ID，读取此属性或调用实例的控制方法会抛 `DataConnectionUnavailable`。0.0.1 的连接结果必含 Team ID。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-get-info" name="sdk-sandbox-get-info"></a><code>client.Sandbox.get_info</code><br>【可能不兼容变更】</td>
<td>

出参

- 新增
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
- 删除
  - **`info.volume_mounts`（原可缺，`list[SandboxVolumeMountInfo]`）：0.0.1 的实例查询结果移除此字段。preview 每项的 `name` 和 `path` 均为必返 `str`。**
  - **`info.extra_fields["alias"]`（原可缺，`str | int | None`）模板别名。**
  - **`info.extra_fields["clientID"]`（原可缺，`str | int | None`）客户端 ID。**
  - **`info.extra_fields["envdVersion"]`（原可缺，`str | int | None`）实例内的 envd 版本。**
  - **`info.extra_fields["memoryMB"]`（原可缺，`int | None`）原始内存容量，单位为 MiB。**
  - **`info.extra_fields["diskSizeMB"]`（原可缺，`int | None`）原始磁盘容量，单位为 MiB。**
- 调整
  - `info.sandbox_id`（必返，`str`）两版成功时均返回实例 ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `info.state`（必返，`str`）**恢复中由 `running` 细分为 `resuming`。暂停中、暂停失败、恢复失败由 `paused` 细分为 `pausing`、`pause_fail`、`resume_fail`。preview 对终止实例抛 `CloudApiError`（404）。0.0.1 对仍可见的终止记录返回 `terminated`。** 已清除或不可见时仍抛 404。SDK 也可返回后续新增的状态字符串。
  - `info.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `info.on_timeout`（必返，`str`）preview 可能缺失。**除 `kill`、`pause` 外，还可返回 `pause_filesystem`。**
  - `info.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`info.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**
  - `info.cpu`（可缺，`int | float`）vCPU 核数。**preview 只返回整数，0.0.1 也可返回小数。**
  - `info.memory_size`（可缺，`int`）内存容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。
  - `info.disk_size`（可缺，`int`）磁盘容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-list" name="sdk-sandbox-list"></a><code>client.Sandbox.list</code><br>【可能不兼容变更】</td>
<td>

入参

- 新增
  - `resource_tags`（选填，`list[dict]`）按资源标签筛选。
    - `tag_key`（每项必填，`str`）标签键，至少 1 个字符。
    - `tag_value`（每项必填，`str`）标签值，可为空字符串。
- 调整
  - `template_id`（选填，非空 `str`）两版都可按模板 ID 筛选。preview 用 Team API Key 读取一页实例，并用 RAM 的 `sandbox:GetTemplate` 核对来源。传多规格模板成员 ID 时还需 `sandbox:ListTemplates`，可匹配同一模板其他档创建的实例。0.0.1 使用 RAM 凭据调用 `ListSandboxes`，按传入的模板 ID 过滤。
  - `state`（选填，`list[str]`）在 `running`、`paused`、`snapshotting`、`snapshot_failed`、`terminated` 外，新增 `pausing`、`resuming`、`pause_fail`、`resume_fail`。省略时，两版均包含仍可见的 `terminated` 记录。空列表 `[]` 在 preview 会报错，在 0.0.1 表示不限状态。
  - **`next_token`（选填，非空 `str` 或 `None`）0.0.1 不保证能续用 preview 的分页游标。**

出参

- 新增
  - `item.snapshot_id`（可缺，`str`）源快照 ID。
  - `item.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `item.resource_tags`（可缺，`list[ResourceTagInfo]`）实例的资源标签。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `item.created_at`（可缺，`str`）创建时间，RFC 3339 格式。
  - `item.updated_at`（可缺，`str`）更新时间，RFC 3339 格式。
  - `item.timeout`（可缺，`int`）生效的总时长，单位为秒，返回按规则调整后的值。
  - `item.idle_timeout`（可缺，`int`）显式设置的空闲时限，单位为秒。清除该设置后省略。
  - `item.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
- 删除
  - **`item.volume_mounts`（原可缺，`list[SandboxVolumeMountInfo]`）：0.0.1 的实例查询结果移除此字段。preview 每项的 `name` 和 `path` 均为必返 `str`。**
  - **`item.extra_fields["alias"]`（原可缺，`str | int | None`）模板别名。**
  - **`item.extra_fields["clientID"]`（原可缺，`str | int | None`）客户端 ID。**
  - **`item.extra_fields["envdVersion"]`（原可缺，`str | int | None`）实例内的 envd 版本。**
  - **`item.extra_fields["memoryMB"]`（原可缺，`int | None`）原始内存容量，单位为 MiB。**
  - **`item.extra_fields["diskSizeMB"]`（原可缺，`int | None`）原始磁盘容量，单位为 MiB。**
- 调整
  - `item.template_name`（可缺，`str`）preview 按 `template_id` 筛选并核实来源后，可返回模板的公开名称。0.0.1 使用服务返回的名称。
  - `page.max_results`（必返，`int`）preview 按 `template_id` 筛选时返回本次请求的页上限。0.0.1 每页均返回，1–100，默认 20。
  - `item.sandbox_id`（必返，`str`）两版成功时均返回实例 ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `page.code`　`None` → `str`（必返）。
  - `page.message`　`None` → `str`（必返）。
  - `page.request_id`　`str | None` → 非空 `str`（必返）。
  - **`item.state`（必返，`str`）原先返回 `running` 或 `paused` 的过渡和失败状态，现在可返回 `pausing`、`resuming`、`pause_fail`、`resume_fail`。** SDK 也可返回后续新增的状态字符串。
  - `item.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `item.on_timeout`（必返，`str`）preview 可能缺失。**除 `kill`、`pause` 外，还可返回 `pause_filesystem`。**
  - `item.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`item.template_id`（可缺，`str`）preview 按多规格模板 ID 筛选并核实来源后返回默认档真实 ID。其余查询可能返回模板名。0.0.1 返回服务提供的模板 ID。**
  - `item.cpu`（可缺，`int | float`）vCPU 核数。**preview 只返回整数，0.0.1 也可返回小数。**
  - `item.memory_size`（可缺，`int`）内存容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。
  - `item.disk_size`（可缺，`int`）磁盘容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-sandbox-update" name="sdk-sandbox-update"></a><code>client.Sandbox.update</code><br>【可能不兼容变更】</td>
<td>

入参

- 新增
  - `idle_timeout`（选填，`int | None`）空闲时限，单位为秒。至少为 1，须小于有效总时长。`None` 清除显式设置，省略保留当前值。
  - `volume_mounts`（选填，`list[dict]`）完整挂载列表，1–50 项。原有项和顺序须保留，新项加在末尾，挂载路径不能重复。
    - `name`（每项必填，`str`）当前 Team 的卷名，至少 1 个字符。
    - `path`（每项必填，`str`）实例内的绝对路径。目录须唯一，不能是根目录、受保护的系统目录（如 `/bin`、`/opt`、`/var`、`/dev`）或隐藏目录。
- 调整
  - **`sandbox_id`（必填，非空 `str`）0.0.1 只允许更新该 Team 中通过新版控制接口创建的运行中实例。仍可见且未终止的 preview 实例按接口约定返回 403。对于符合来源要求的暂停实例，更新 `timeout` 在 0.0.1 返回 409，preview 原可返回 404。**
  - `timeout`（选填，`int`）1–604740 秒，1–59 秒按 60 秒计算。0.0.1 同时传入 `idle_timeout` 时，总时长须大于空闲时长。单独更新时保留原有的空闲时长设置。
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
<td valign="top"><a id="sdk-sandbox-pause" name="sdk-sandbox-pause"></a><code>client.Sandbox.pause</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `memory`（选填，`bool`）preview 可省略或传 `True`。0.0.1 在模板支持时还可传 `False`，仅保存文件系统。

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
  - **`build_config["registry_type"]`（原选填，str）0.0.1 的源镜像配置移除此字段。**
  - **`build_config["acr_instance_id"]`（原选填，str）0.0.1 移除指定源 ACR 企业版实例 ID 的参数。**
  - **`build_config["copy"]`（原选填，TemplateImageCopyConfig）0.0.1 移除镜像复制目标配置。**
  - **`build_config["copy"]["enabled"]`（原必填，bool）随复制配置移除。是否启用复制。**
  - **`build_config["copy"]["image"]`（原选填，str）随复制配置移除。目标镜像地址。**
  - **`build_config["copy"]["registry_type"]`（原选填，str）随复制配置移除。目标仓库类型。**
  - **`build_config["copy"]["acr_instance_id"]`（原选填，str）随复制配置移除。目标 ACR 企业版实例 ID。**
  - **`build_config["copy"]["registry_config"]`（原选填，TemplateCopyRegistryConfig）随复制配置移除。目标认证、TLS 和 VPC 配置。**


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
  - `result.template.template_type`（普通模板可缺，`str`）普通模板取 `default`。Layer 模板必返 `layer`。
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
  - `template_id`（必填，`str`）preview 查询普通模板需 `sandbox:GetTemplate`，查询多规格模板还需 `sandbox:ListTemplates`。0.0.1 用 `sandbox:GetTemplate` 查询指定 ID。

出参

- 新增
  - `result.template.qos`（普通模板必返，`str`）套餐，取 `economy`、`default` 或 `performance`。
- 删除
  - **`result.template.build_config.acr_instance_id`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供源 ACR 企业版实例 ID。**
- 调整
  - `result.template.team_id`（必返，`str`）两版成功时均返回Team ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `result.template.template_id`（必返，`str`）preview 的普通模板回执返回传入的 ID。用任一成员 ID 查询多规格模板时，回执返回默认档真实 ID。**0.0.1 在历史模板缺少不透明 ID 时返回模板名。**
  - `result.template.name`（`str`）模板名称，可缺 → 必返。
  - `result.template.resource_tags`（`list[TemplateInfoResourceTagsItem]`）标签列表，可缺 → 必返。无标签时为 `[]`。
  - `result.template.status`（`PublicTemplateStatusInfo`）可缺 → 必返，可以直接读取 `state`。
    - `state`（必返，`str`）**`error` 也可能表示删除失败。**
  - `result.template.template_type`（普通模板，`str`）preview 返回 `default`。**0.0.1 接受缺省，属性值可为 `UNSET`。**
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

- 删除
  - **`prefix`（原选填，str）0.0.1 的列表参数移除名称前缀。0.0.1 可以逐页按服务返回的模板名自行筛选。原 preview 多规格模板按创建时的公开名称匹配。各档在服务中的名称可能不同。**
- 调整
  - **`next_token`（选填，`str | None`）两版的分页游标不保证通用。**

出参

- 新增
  - `item.qos`（普通模板必返，`str`）套餐，取 `economy`、`default` 或 `performance`。
- 删除
  - **`item.build_config.acr_instance_id`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供源 ACR 企业版实例 ID。**
- 调整
  - `page.code`（`str | None`，缺省为 `None`）preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `item.team_id`（必返，`str`）两版成功时均返回Team ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `item.name`（`str`）模板名称，可缺 → 必返。
  - `item.template_id`（必返，`str`）0.0.1 优先返回模板 ID。历史模板缺少此 ID 时返回模板名。
  - `item.resource_tags`（`list[TemplateInfoResourceTagsItem]`）标签列表，可缺 → 必返。无标签时为 `[]`。
  - `item.status`（`PublicTemplateStatusInfo`）可缺 → 必返，可以直接读取 `state`。
    - `state`（必返，`str`）**`error` 也可能表示删除失败。**
  - `item.template_type`（普通模板，`str`）preview 返回 `default`。**0.0.1 接受缺省，属性值可为 `UNSET`。**
  - `item.runtime_config`（可缺，`PublicTemplateRuntimeConfigInfo`）0.0.1 在更新中或更新失败时可返回已受理的运行配置。
  - `item.build_config`（可缺，`PublicTemplateBuildConfigInfo`）0.0.1 在更新中或更新失败时可返回已受理的构建配置。
  - **`page.max_results`（`int`）每页数量上限，必返 → 可缺。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-update" name="sdk-template-update"></a><code>client.Template.update</code><br>【可能不兼容变更】</td>
<td>

入参

- 新增
  - `qos`（选填，`str | None`）仅普通模板可传，须单独更新。取 `economy`、`default` 或 `performance`。`None` 恢复使用 Team 的套餐。
- 删除
  - **`build_config["registry_type"]`（原选填，str）0.0.1 的源镜像配置移除此字段。**
  - **`build_config["acr_instance_id"]`（原选填，str）0.0.1 移除指定源 ACR 企业版实例 ID 的参数。**
  - **`build_config["copy"]`（原选填，TemplateImageCopyUpdateConfig）0.0.1 移除镜像复制目标配置。**
  - **`build_config["copy"]["enabled"]`（原选填，bool）随复制配置移除。是否启用复制。**
  - **`build_config["copy"]["image"]`（原选填，str）随复制配置移除。目标镜像地址。**
  - **`build_config["copy"]["registry_type"]`（原选填，str）随复制配置移除。目标仓库类型。**
  - **`build_config["copy"]["acr_instance_id"]`（原选填，str）随复制配置移除。目标 ACR 企业版实例 ID。**
  - **`build_config["copy"]["registry_config"]`（原选填，TemplateCopyRegistryConfig）随复制配置移除。目标认证、TLS 和 VPC 配置。**
  - **`build_config["os_type"]`（原选填，str）0.0.1 只在创建时接受操作系统类型。**
  - **`plan`（原选填，str）0.0.1 移除此订阅计划字段。使用 QoS 时按目标接口选择取值。**
- 调整
  - `template_id`（必填，`str`）preview 需要 `sandbox:GetTemplate` 和 `sandbox:UpdateTemplate`，操作多规格模板还需 `sandbox:ListTemplates`。0.0.1 只需 `sandbox:UpdateTemplate`，按传入的 ID 操作单个模板。 **更新 Layer 模板时，异常由 `PreviewUnsupportedError` 改为 `CloudApiError`。**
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
  - `result.template.qos`（普通模板必返，`str`）模板套餐，取 `economy`、`default` 或 `performance`。Layer 模板省略。
  - `result.template.template_type`（普通模板可缺，`str`）普通模板取 `default`。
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
  - `result.template.name`（必返，`str`）preview 在多规格模板回执中返回公开名称。0.0.1 的普通模板和 Layer 模板回执均返回名称。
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

- 调整
  - `template_id`（必填，`str`）preview 需要 `sandbox:GetTemplate` 和 `sandbox:DeleteTemplate`，操作多规格模板还需 `sandbox:ListTemplates`。0.0.1 只需 `sandbox:DeleteTemplate`，按传入的 ID 操作单个模板。

出参

- 调整
  - `result`（`OperationSuccessResult`）**preview 允许返回空字典。0.0.1 成功时包含三个键，`result == {}` 恒为 `False`。**
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-templatecache-create" name="sdk-templatecache-create"></a><code>client.TemplateCache.create</code></td>
<td>

入参

- 新增
  - `team_id`（必填，`str`）所属 Team ID。
  - `template_id`（必填，`str`）要缓存的模板 ID。

出参

- 新增
  - `result.code`（必返，`str`）结果码。
  - `result.message`（必返，`str`）结果消息。
  - `result.request_id`（必返，`str`）请求 ID。
  - `result.template_cache`（必返，`TemplateCacheInfo`）缓存详情。
    - `team_id`（可缺，`str`）所属 Team ID。
    - `template_id`（可缺，`str`）模板 ID。
    - `status`（可缺，`str`）缓存状态。
    - `status_reason`（可缺，`str`）状态说明。
    - `progress`（可缺，`int`）缓存进度。
    - `created_time`（可缺，`str`）创建时间。
    - `image_digest`（可缺，`str`）镜像 digest。
    - `image_size_mb`（可缺，`int`）镜像大小，单位 MB。
    - `ready_time`（可缺，`str`）就绪时间。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-templatecache-get-info" name="sdk-templatecache-get-info"></a><code>client.TemplateCache.get_info</code></td>
<td>

入参

- 新增
  - `template_id`（必填，`str`）缓存所属的模板 ID。
  - `team_id`（必填，`str`）所属 Team ID。

出参

- 新增
  - `result.code`（必返，`str`）结果码。
  - `result.message`（必返，`str`）结果消息。
  - `result.request_id`（必返，`str`）请求 ID。
  - `result.template_cache`（必返，`TemplateCacheInfo`）缓存详情。
    - `team_id`（可缺，`str`）所属 Team ID。
    - `template_id`（可缺，`str`）模板 ID。
    - `status`（可缺，`str`）缓存状态。
    - `status_reason`（可缺，`str`）状态说明。
    - `progress`（可缺，`int`）缓存进度。
    - `created_time`（可缺，`str`）创建时间。
    - `image_digest`（可缺，`str`）镜像 digest。
    - `image_size_mb`（可缺，`int`）镜像大小，单位 MB。
    - `ready_time`（可缺，`str`）就绪时间。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-templatecache-list" name="sdk-templatecache-list"></a><code>client.TemplateCache.list</code></td>
<td>

入参

- 新增
  - `team_id`（必填，`str`）所属 Team ID。
  - `template_id`（选填，`str`）按模板 ID 筛选。
  - `status`（选填，`str`）按缓存状态筛选。
  - `max_results`（选填，`int`）每页数量上限。
  - `next_token`（选填，`str | None`）分页游标。

出参

- 新增
  - `page.code`（`str | None`，缺省为 `None`）结果码。
  - `page.message`（`str | None`，缺省为 `None`）结果消息。
  - `page.request_id`（`str | None`，缺省为 `None`）请求 ID。
  - `page.template_caches`（可缺，`list[TemplateCacheInfo]`）本页缓存项。
  - `page.next_token`（可缺，`str`）下一页游标。
  - `page.max_results`（可缺，`int`）每页数量上限。
  - `item.team_id`（可缺，`str`）所属 Team ID。
  - `item.template_id`（可缺，`str`）模板 ID。
  - `item.status`（可缺，`str`）缓存状态。
  - `item.status_reason`（可缺，`str`）状态说明。
  - `item.progress`（可缺，`int`）缓存进度。
  - `item.created_time`（可缺，`str`）创建时间。
  - `item.image_digest`（可缺，`str`）镜像 digest。
  - `item.image_size_mb`（可缺，`int`）镜像大小，单位 MB。
  - `item.ready_time`（可缺，`str`）就绪时间。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-templatecache-delete" name="sdk-templatecache-delete"></a><code>client.TemplateCache.delete</code></td>
<td>

入参

- 新增
  - `template_id`（必填，`str`）缓存所属的模板 ID。
  - `team_id`（必填，`str`）所属 Team ID。

出参

- 新增
  - `result`（必返，`OperationSuccessResult`）成功回执，含 `code`、`message`、`request_id` 三个键。
  - `result.code`（必返，`str`）结果码。
  - `result.message`（必返，`str`）结果消息。
  - `result.request_id`（必返，`str`）请求 ID。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-warmpool-create" name="sdk-warmpool-create"></a><code>client.WarmPool.create</code></td>
<td>

入参

- 新增
  - `template_id`（必填，`str`）预热池绑定的模板 ID。
  - `team_id`（必填，`str`）所属 Team ID。
  - `capacity_policy`（必填，`WarmPoolCapacityPolicyOptions`）容量策略。
    - `min_ready_sandboxes`（必填，`int`）最小就绪实例数。
    - `scheduled_policies`（选填，`list[WarmPoolScheduledPolicyOptions]`）定时策略。
      - `name`（每项必填，`str`）策略名称。
      - `schedule_expression`（每项必填，`str`）定时表达式。
      - `target`（每项必填，`int`）目标容量。
      - `start_time`（每项选填，`str`）生效开始时间。
      - `end_time`（每项选填，`str`）生效结束时间。
      - `time_zone`（每项选填，`str`）时区。

出参

- 新增
  - `result.code`（必返，`str`）结果码。
  - `result.message`（必返，`str`）结果消息。
  - `result.request_id`（必返，`str`）请求 ID。
  - `result.warm_pool`（必返，`WarmPoolInfo`）预热池详情。
    - `team_id`（可缺，`str`）所属 Team ID。
    - `template_id`（可缺，`str`）模板 ID。
    - `capacity_policy`（可缺，`WarmPoolCapacityPolicyInfo`）容量策略。
      - `min_ready_sandboxes`（可缺，`int`）最小就绪实例数。
      - `scheduled_policies`（可缺，`list[WarmPoolScheduledPolicyInfo]`）定时策略。
        - `name`（每项可缺，`str`）策略名称。
        - `schedule_expression`（每项可缺，`str`）定时表达式。
        - `start_time`（每项可缺，`str`）开始时间。
        - `end_time`（每项可缺，`str`）结束时间。
        - `time_zone`（每项可缺，`str`）时区。
        - `target`（每项可缺，`int`）目标容量。
    - `deleting`（可缺，`bool`）是否正在删除。
    - `source_unavailable`（可缺，`bool`）源模板是否不可用。
    - `target_capacity`（可缺，`int`）目标容量。
    - `ready`（可缺，`int | None`）就绪实例数。
    - `preparing`（可缺，`int | None`）准备中实例数。
    - `releasing`（可缺，`int | None`）释放中实例数。
    - `capacity_observed_time`（可缺，`str | None`）容量观测时间。
    - `current_error`（可缺，`str | None`）当前错误信息。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-warmpool-get-info" name="sdk-warmpool-get-info"></a><code>client.WarmPool.get_info</code></td>
<td>

入参

- 新增
  - `template_id`（必填，`str`）预热池绑定的模板 ID。
  - `team_id`（必填，`str`）所属 Team ID。

出参

- 新增
  - `result.code`（必返，`str`）结果码。
  - `result.message`（必返，`str`）结果消息。
  - `result.request_id`（必返，`str`）请求 ID。
  - `result.warm_pool`（必返，`WarmPoolInfo`）预热池详情。
    - `team_id`（可缺，`str`）所属 Team ID。
    - `template_id`（可缺，`str`）模板 ID。
    - `capacity_policy`（可缺，`WarmPoolCapacityPolicyInfo`）容量策略。
      - `min_ready_sandboxes`（可缺，`int`）最小就绪实例数。
      - `scheduled_policies`（可缺，`list[WarmPoolScheduledPolicyInfo]`）定时策略。
        - `name`（每项可缺，`str`）策略名称。
        - `schedule_expression`（每项可缺，`str`）定时表达式。
        - `start_time`（每项可缺，`str`）开始时间。
        - `end_time`（每项可缺，`str`）结束时间。
        - `time_zone`（每项可缺，`str`）时区。
        - `target`（每项可缺，`int`）目标容量。
    - `deleting`（可缺，`bool`）是否正在删除。
    - `source_unavailable`（可缺，`bool`）源模板是否不可用。
    - `target_capacity`（可缺，`int`）目标容量。
    - `ready`（可缺，`int | None`）就绪实例数。
    - `preparing`（可缺，`int | None`）准备中实例数。
    - `releasing`（可缺，`int | None`）释放中实例数。
    - `capacity_observed_time`（可缺，`str | None`）容量观测时间。
    - `current_error`（可缺，`str | None`）当前错误信息。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-warmpool-list" name="sdk-warmpool-list"></a><code>client.WarmPool.list</code></td>
<td>

入参

- 新增
  - `team_id`（必填，`str`）所属 Team ID。
  - `max_results`（选填，`int`）每页数量上限。
  - `next_token`（选填，`str | None`）分页游标。

出参

- 新增
  - `page.code`（`str | None`，缺省为 `None`）结果码。
  - `page.message`（`str | None`，缺省为 `None`）结果消息。
  - `page.request_id`（`str | None`，缺省为 `None`）请求 ID。
  - `page.warm_pools`（可缺，`list[WarmPoolConfigInfo]`）本页预热池配置项。
  - `page.max_results`（可缺，`int`）每页数量上限。
  - `page.next_token`（必返，`str | None`）下一页游标，无下一页时为 `None`。
  - `item.team_id`（可缺，`str`）所属 Team ID。
  - `item.template_id`（可缺，`str`）模板 ID。
  - `item.capacity_policy`（可缺，`WarmPoolCapacityPolicyInfo`）容量策略。
    - `min_ready_sandboxes`（可缺，`int`）最小就绪实例数。
    - `scheduled_policies`（可缺，`list[WarmPoolScheduledPolicyInfo]`）定时策略。
      - `name`（每项可缺，`str`）策略名称。
      - `schedule_expression`（每项可缺，`str`）定时表达式。
      - `start_time`（每项可缺，`str`）开始时间。
      - `end_time`（每项可缺，`str`）结束时间。
      - `time_zone`（每项可缺，`str`）时区。
      - `target`（每项可缺，`int`）目标容量。
  - `item.deleting`（可缺，`bool`）是否正在删除。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-warmpool-update" name="sdk-warmpool-update"></a><code>client.WarmPool.update</code></td>
<td>

入参

- 新增
  - `template_id`（必填，`str`）预热池绑定的模板 ID。
  - `team_id`（必填，`str`）所属 Team ID。
  - `capacity_policy`（必填，`WarmPoolCapacityPolicyOptions`）容量策略。
    - `min_ready_sandboxes`（必填，`int`）最小就绪实例数。
    - `scheduled_policies`（选填，`list[WarmPoolScheduledPolicyOptions]`）定时策略。
      - `name`（每项必填，`str`）策略名称。
      - `schedule_expression`（每项必填，`str`）定时表达式。
      - `target`（每项必填，`int`）目标容量。
      - `start_time`（每项选填，`str`）生效开始时间。
      - `end_time`（每项选填，`str`）生效结束时间。
      - `time_zone`（每项选填，`str`）时区。

出参

- 新增
  - `result.code`（必返，`str`）结果码。
  - `result.message`（必返，`str`）结果消息。
  - `result.request_id`（必返，`str`）请求 ID。
  - `result.warm_pool`（必返，`WarmPoolInfo`）预热池详情。
    - `team_id`（可缺，`str`）所属 Team ID。
    - `template_id`（可缺，`str`）模板 ID。
    - `capacity_policy`（可缺，`WarmPoolCapacityPolicyInfo`）容量策略。
      - `min_ready_sandboxes`（可缺，`int`）最小就绪实例数。
      - `scheduled_policies`（可缺，`list[WarmPoolScheduledPolicyInfo]`）定时策略。
        - `name`（每项可缺，`str`）策略名称。
        - `schedule_expression`（每项可缺，`str`）定时表达式。
        - `start_time`（每项可缺，`str`）开始时间。
        - `end_time`（每项可缺，`str`）结束时间。
        - `time_zone`（每项可缺，`str`）时区。
        - `target`（每项可缺，`int`）目标容量。
    - `deleting`（可缺，`bool`）是否正在删除。
    - `source_unavailable`（可缺，`bool`）源模板是否不可用。
    - `target_capacity`（可缺，`int`）目标容量。
    - `ready`（可缺，`int | None`）就绪实例数。
    - `preparing`（可缺，`int | None`）准备中实例数。
    - `releasing`（可缺，`int | None`）释放中实例数。
    - `capacity_observed_time`（可缺，`str | None`）容量观测时间。
    - `current_error`（可缺，`str | None`）当前错误信息。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-warmpool-delete" name="sdk-warmpool-delete"></a><code>client.WarmPool.delete</code></td>
<td>

入参

- 新增
  - `template_id`（必填，`str`）预热池绑定的模板 ID。
  - `team_id`（必填，`str`）所属 Team ID。

出参

- 新增
  - `result`（必返，`OperationSuccessResult`）成功回执，含 `code`、`message`、`request_id` 三个键。
  - `result.code`（必返，`str`）结果码。
  - `result.message`（必返，`str`）结果消息。
  - `result.request_id`（必返，`str`）请求 ID。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-create" name="sdk-team-create"></a><code>client.Team.create</code><br>【可能不兼容变更】</td>
<td>

入参

- 新增
  - `qos`（选填，`str`）团队套餐，取 `economy`、`default` 或 `performance`。
- 删除
  - **`plan`（原选填，str）0.0.1 移除 eco、std、pro、ent 的订阅计划参数。迁移时按目标合同选择 QoS 值。**


出参

- 删除
  - **`result.team.plan`（原可缺，str）0.0.1 的团队对象移除原始订阅计划。**
- 调整
  - `result.team.qos`（可缺，`str`）团队套餐。preview 遇到 `eco`、`std`、`pro`、`ent` 时返回 `UNSET`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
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

- 删除
  - **`result.team.plan`（原可缺，str）0.0.1 的团队对象移除原始订阅计划。**
- 调整
  - `result.team.qos`（可缺，`str`）团队套餐。preview 遇到 `eco`、`std`、`pro`、`ent` 时返回 `UNSET`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-list" name="sdk-team-list"></a><code>client.Team.list</code><br>【可能不兼容变更】</td>
<td>

入参

- 新增
  - `qos`（选填，`str`）按团队套餐筛选，取 `economy`、`default` 或 `performance`。
- 删除
  - **`plan`（原选填，str）0.0.1 移除 eco、std、pro、ent 的订阅计划参数。迁移时按目标合同选择 QoS 值。**
- 调整
  - `next_token`（选填，`str | None`）**升级后须使用本版返回的游标。** preview 最多支持 10,000 页。

出参

- 删除
  - **`item.plan`（原可缺，str）0.0.1 的团队对象移除原始订阅计划。**
  - **`pages.last_metadata.envelope_fields["pageNumber"]`（`int`）页码。**
  - **`pages.last_metadata.envelope_fields["pageSize"]`（`int`）每页数量。**
  - **`pages.last_metadata.envelope_fields["total"]`（`int`）总数。**
- 调整
  - `page.code`（`str | None`，缺省为 `None`）preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `item.qos`（可缺，`str`）团队套餐。preview 遇到 `eco`、`std`、`pro`、`ent` 时返回 `UNSET`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - **`page.teams`（`list[TeamInfo]`）缺省时，`next_items()` 的异常由 `CloudResponseContractError` 改为 `PaginationContractError`。**
  - **`page.total`（`int`）团队总数，必返 → 可缺。**
  - `page.max_results`（`int`）每页数量上限。 **必返 → SDK 允许缺失。** 服务约定在游标分页时返回。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-team-update" name="sdk-team-update"></a><code>client.Team.update</code><br>【可能不兼容变更】</td>
<td>

入参

- 新增
  - `qos`（选填，`str`）团队套餐，取 `economy`、`default` 或 `performance`。
- 删除
  - **`plan`（原选填，str）0.0.1 移除 eco、std、pro、ent 的订阅计划参数。迁移时按目标合同选择 QoS 值。**


出参

- 删除
  - **`result.team.plan`（原可缺，str）0.0.1 的团队对象移除原始订阅计划。**
- 调整
  - `result.team.qos`（可缺，`str`）团队套餐。preview 遇到 `eco`、`std`、`pro`、`ent` 时返回 `UNSET`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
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

出参

- 删除
  - **`result.api_key.team_plan`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供Key 所属团队的原始订阅计划。**
- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 遇到 `eco`、`std`、`pro`、`ent` 时返回 `UNSET`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - **`result.api_key.team_id`（`str`）所属 Team ID，必返 → 可缺。**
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
  - `team_id`（必填，`str`）**Key 属于其他 Team 时，preview 能读取该 Key 才会抛出 `CloudResponseContractError`。0.0.1 由服务拒绝，抛出 `CloudApiError`。**

出参

- 删除
  - **`result.api_key.team_plan`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供Key 所属团队的原始订阅计划。**
- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 遇到 `eco`、`std`、`pro`、`ent` 时返回 `UNSET`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - **`result.api_key.team_id`（`str`）所属 Team ID，必返 → 可缺。**
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-list" name="sdk-apikey-list"></a><code>client.ApiKey.list</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `max_results`（选填，`int`）preview 限 1–100。0.0.1 可传有符号 32 位整数。实际返回数量由服务决定。
  - `next_token`（选填，`str | None`）**升级后须使用本版返回的游标。** preview 最多支持 10,000 页。

出参

- 删除
  - **`item.team_plan`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供Key 所属团队的原始订阅计划。**
  - **`pages.last_metadata.envelope_fields["pageNumber"]`（`int`）页码。**
  - **`pages.last_metadata.envelope_fields["pageSize"]`（`int`）每页数量。**
  - **`pages.last_metadata.envelope_fields["total"]`（`int`）总数。**
- 调整
  - `page.code`（`str | None`，缺省为 `None`）preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `item.team_qos`（可缺，`str`）所属团队的套餐。preview 遇到 `eco`、`std`、`pro`、`ent` 时返回 `UNSET`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - **`page.api_keys`（`list[ApiKeyInfo]`）缺省时，`next_items()` 的异常由 `CloudResponseContractError` 改为 `PaginationContractError`。**
  - **`item.team_id`（`str`）所属 Team ID，必返 → 可缺。**
  - **`page.max_results`（`int`）每页数量上限，必返 → 可缺。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-apikey-update" name="sdk-apikey-update"></a><code>client.ApiKey.update</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `api_key_id`（必填，`str`）preview 需要 `sandbox:DescribeApiKey` 和 `sandbox:UpdateApiKey`。0.0.1 只需后者。
  - `team_id`（必填，`str`）**Key 属于其他 Team 时，preview 能读取该 Key 才会抛出 `CloudResponseContractError`。0.0.1 由服务拒绝，抛出 `CloudApiError`。**

出参

- 删除
  - **`result.api_key.team_plan`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供Key 所属团队的原始订阅计划。**
- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 遇到 `eco`、`std`、`pro`、`ent` 时返回 `UNSET`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - **`result.api_key.team_id`（`str`）所属 Team ID，必返 → 可缺。**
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
  - `api_key_id`（必填，`str`）preview 需要 `sandbox:DescribeApiKey` 和 `sandbox:ResetApiKey`。0.0.1 只需后者。
  - `team_id`（必填，`str`）**Key 属于其他 Team 时，preview 能读取该 Key 才会抛出 `CloudResponseContractError`。0.0.1 由服务拒绝，抛出 `CloudApiError`。**

出参

- 删除
  - **`result.api_key.team_plan`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供Key 所属团队的原始订阅计划。**
- 调整
  - `result.api_key.team_qos`（可缺，`str`）所属团队的套餐。preview 遇到 `eco`、`std`、`pro`、`ent` 时返回 `UNSET`。0.0.1 有值时取 `economy`、`default` 或 `performance`。
  - **`result.api_key.team_id`（`str`）所属 Team ID，必返 → 可缺。**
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
  - `api_key_id`（必填，`str`）preview 需要 `sandbox:DescribeApiKey` 和 `sandbox:DeleteApiKey`。0.0.1 只需后者。
  - `team_id`（必填，`str`）**Key 属于其他 Team 时，preview 能读取该 Key 才会抛出 `CloudResponseContractError`。0.0.1 由服务拒绝，抛出 `CloudApiError`。**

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
  - `memory_size`（选填，`int`，MB）preview 的正数须为 1024 的倍数。0.0.1 可传 1 至 2,147,483,647 之间的任一整数。两版均可传 `0`。传 `-1` 时须同时传 `cpu=-1`。

出参

- 调整
  - `result.quota.memory_size`（可缺，`int`，MB）preview 的正值是 1024 的倍数。**0.0.1 可返回其他整 MB 值，例如 1537。**
  - `result.usage`（`QuotaUsageInfo`）已用配额，可缺 → 必返。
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

出参

- 删除
  - **`result.volume.user_id`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供卷所属用户的 ID。**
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
  - **`result.volume.user_id`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供卷所属用户的 ID。**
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

出参

- 删除
  - **`item.user_id`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供卷所属用户的 ID。**
- 调整
  - `page.code`（`str | None`，缺省为 `None`）preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - **`item.team_id`（`str`）必返 → 可缺。**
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
  - `role`（选填，`str | None`）preview 要求与 `vpc_config` 同传具体值。0.0.1 可单独修改角色，传 `None` 清除角色。
  - `vpc_config`（选填，`dict | None`）preview 要求与 `role` 同传具体值。0.0.1 可单独修改 VPC 配置，传 `None` 清除配置。传字典时整体替换，须含以下字段。
    - `vpc_id`（必填，`str`）VPC ID。
    - `security_group_id`（必填，`str`）安全组 ID。
    - `v_switch_ids`（必填，`list[str]`）交换机 ID，至少一项。

出参

- 删除
  - **`result.volume.user_id`（原可缺，str）0.0.1 移除此类型化字段。preview 在服务返回时提供卷所属用户的 ID。**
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
  - `sandbox_id`（必填，`str`）preview 接受由 `client.Sandbox.create` 创建的二代实例 ID。**0.0.1 规定源实例须属于当前 Team、通过 POP 创建，且当前身份有权访问该实例。**

出参

- 删除
  - **0.0.1 的响应合同移除 preview 可从 `result.api_metadata.envelope_fields` 读取的 `success`（可缺，`bool`）和 `httpStatusCode`（可缺，`int`）。实际 HTTP 状态继续从 `result.api_metadata.status_code` 读取。**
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
  - **0.0.1 的响应合同移除 preview 可从 `result.api_metadata.envelope_fields` 读取的 `success`（可缺，`bool`）和 `httpStatusCode`（可缺，`int`）。实际 HTTP 状态继续从 `result.api_metadata.status_code` 读取。**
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
  - `next_token`（选填，`str | None`）**0.0.1 要求游标与原查询的账号、Team、筛选条件一致。**
  - `max_results`（选填，`int`）默认 20。两版 SDK 都接受 32 位整数，实际每页数量由服务决定。

出参

- 删除
  - **`page.total_count`（原可缺，64 位 `int`）从 0.0.1 的分页结果中移除。**
  - **`page.code`、`page.message`、`page.request_id`（原可缺，`str | None`）从 0.0.1 的分页结果中移除。该页的请求 ID 仍可从 `pages.last_metadata.request_id` 读取。**
- 调整
  - **`item.team_id`（`str`）必返 → 可缺。**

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
