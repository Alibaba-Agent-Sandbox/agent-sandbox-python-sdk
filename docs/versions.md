# Python SDK 从 0.0.1-preview 到 0.0.1 的变化

下表对比 preview 和使用 `2026-12-15` 接口的 0.0.1 候选版，也适用于异步方法。0.0.1 的云端行为按接口约定列出。截至 2026 年 12 月 7 日，杭州尚无该接口版本的成功调用记录。[0.0.1 候选版](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/feat/target-openapi-20261215/README.md#从候选源码安装)

加粗表示升级后已有的调用、权限配置或结果处理可能需要调整。普通文字表示兼容变更。“新增”也包括 preview 已保留名称、到 0.0.1 才能传入或读到值的字段。箭头表示从 preview 到 0.0.1 的变化。两版都可以用属性读取已有的 `code`、`message`、`request_id`。`str | None` 表示有值时为字符串，缺值时为 `None`。其他标为 `UNSET` 的属性表示服务省略了该字段。列表中的 `page` 指 `pages.last_result`，`item` 指 `pages.next_items()` 返回的一项。

<table>
<thead><tr><th align="left">方法</th><th align="left">变化</th></tr></thead>
<tbody>
<tr>
<td valign="top"><code>AgentSandbox(...)</code></td>
<td>

入参

- 删除
  - **`api_key`（原选填，`str`）preview 的 Team API Key，须与 `api_key_team_id` 一起传。**
  - **`api_key_team_id`（原选填，`str`）Team API Key 所属的 Team ID。**
  - **`create_api_key_if_missing`（原选填，`bool`）默认 `False`。只有传 `True` 且指定 Team 没有有效 Key 时，preview 才可自动创建 Key。**
  - **`sandbox_endpoint`（原选填，`str`）preview 的 Sandbox 控制地址。** 0.0.1 使用必填的 `endpoint`（`str`）指定地域。
- 调整
  - `credential`（选填，`CredentialClient`）已有 RAM 配置可沿用。preview 可用 RAM 凭据查找 Team 中唯一有效且能读取完整值的 Key。 **0.0.1 要求 RAM 身份具有相应的 Sandbox 操作权限。只有查 Key 权限的身份需要补权。** **移除 `PreviewTeamKeyError` 异常。**

</td>
</tr>
<tr>
<td valign="top"><code>client.Sandbox.create</code></td>
<td>

入参

- 新增
  - `snapshot_id`（四选一，`str`）快照 UUID。与 `template_id`、`template_name`、`snapshot_name` 合计必选一项。
  - `client_token`（选填，`str`）非空的创建请求去重标识。支持该能力的地域约定有效期为首次受理后 24 小时。
  - `idle_timeout`（选填，`int`）空闲时限，单位为秒。至少为 1，且小于总时长。`timeout` 省略或为 0 时取服务默认值，1–59 秒按 60 秒计算。
  - `paused_retention`（选填，`int`）暂停后的保留时长，单位为秒。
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
  - `template_id`（四选一，`str`）**preview 可在此处传 `"base"` 等模板名。0.0.1 只接受模板 ID，按名称创建改用 `template_name`。** preview 拒绝 UUID 格式的模板 ID。
  - `template_name`（四选一，`str`）按 Team 内的名称创建。preview 须有列出模板的 RAM 权限，名称须唯一匹配一个二代普通模板。0.0.1 可直接按名称创建。
  - `on_timeout`（选填，`str`）`kill`、`pause` 以外新增 `pause_filesystem`，到期只保存文件系统。
  - `auto_resume`（选填，`bool`）`True` 原仅可搭配 `pause`，现在也可搭配 `kill`（默认值）。搭配 `pause_filesystem` 时可省略或传 `False`。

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
  - `sb.result.sandbox.timeout`（可缺，`int`）总时长，单位为秒。
  - `sb.result.sandbox.idle_timeout`（可缺，`int`）空闲时限，单位为秒。
  - `sb.result.sandbox.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
- 删除
  - **`sb.result.sandbox.extra_fields["alias"]`（原可缺，`str | int | None`）模板别名。**
  - **`sb.result.sandbox.extra_fields["clientID"]`（原可缺，`str | int | None`）客户端 ID。**
  - **`sb.result.sandbox.extra_fields["envdVersion"]`（原必返，非空 `str`）实例内的 envd 版本。**
  - **`sb.result.sandbox.extra_fields["memoryMB"]`（原可缺，`int | None`）原始内存容量，单位为 MiB。**
  - **`sb.result.sandbox.extra_fields["diskSizeMB"]`（原可缺，`int | None`）原始磁盘容量，单位为 MiB。**
- 调整
  - `sb`（必返，`Sandbox`）0.0.1 在标准地域端点自动查询同地域实例的 envd 版本。 **取不到版本时，preview 在创建时抛 `CloudResponseContractError`。0.0.1 先返回实例，访问 `commands`、`files`、`pty` 或调用 `is_running()`、`download_url()`、`upload_url()` 时抛 `DataConnectionUnavailable`。** 已知端口域名时 `get_host(port)` 仍可用。
  - `sb.result.code`　`str | None` → `str`（必返）。
  - `sb.result.message`　`str | None` → `str`（必返）。
  - `sb.result.request_id`　`str | None` → `str`（必返）。
  - `sb.result.sandbox.state`（必返，`str`）实例状态。preview 可能缺失。
  - `sb.result.sandbox.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `sb.result.sandbox.on_timeout`（必返，`str`）preview 可能缺失。 **只处理 `kill`、`pause` 的代码还可能读到 `pause_filesystem`。**
  - `sb.result.sandbox.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`sb.result.sandbox.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**
  - `sb.result.sandbox.cpu`（可缺，`int | float`）vCPU 核数。 **旧代码若按整数读取，须能处理小数。**
  - `sb.result.sandbox.memory_size`（可缺，`int`）内存容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。
  - `sb.result.sandbox.disk_size`（可缺，`int`）磁盘容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。

</td>
</tr>
<tr>
<td valign="top"><code>client.Sandbox.connect</code></td>
<td>

入参

- 调整
  - `memory`（选填，`bool`）preview 可省略或传 `True`。0.0.1 在实例支持时还可传 `False`，仅从磁盘恢复。
  - `timeout`（选填，`int`）1–604740 秒，1–59 秒按 60 秒计算。 **显式传值时，计算后的时长须大于实例已设置的 `idle_timeout`。** 省略时使用 300 秒。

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
  - `sb.result.sandbox.timeout`（可缺，`int`）总时长，单位为秒。
  - `sb.result.sandbox.idle_timeout`（可缺，`int`）空闲时限，单位为秒。
  - `sb.result.sandbox.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
- 删除
  - **`sb.result.sandbox.extra_fields["alias"]`（原可缺，`str | int | None`）模板别名。**
  - **`sb.result.sandbox.extra_fields["clientID"]`（原可缺，`str | int | None`）客户端 ID。**
  - **`sb.result.sandbox.extra_fields["envdVersion"]`（原必返，非空 `str`）实例内的 envd 版本。**
  - **`sb.result.sandbox.extra_fields["memoryMB"]`（原可缺，`int | None`）原始内存容量，单位为 MiB。**
  - **`sb.result.sandbox.extra_fields["diskSizeMB"]`（原可缺，`int | None`）原始磁盘容量，单位为 MiB。**
- 调整
  - `sb`（必返，`Sandbox`）0.0.1 在标准地域端点自动查询同地域实例的 envd 版本。 **取不到版本时，preview 在重连时抛 `CloudResponseContractError`。0.0.1 先返回实例，访问 `commands`、`files`、`pty` 或调用 `is_running()`、`download_url()`、`upload_url()` 时抛 `DataConnectionUnavailable`。** 已知端口域名时 `get_host(port)` 仍可用。
  - `sb.result.code`　`str | None` → `str`（必返）。
  - `sb.result.message`　`str | None` → `str`（必返）。
  - `sb.result.request_id`　`str | None` → `str`（必返）。
  - `sb.result.sandbox.state`（必返，`str`）实例状态。preview 可能缺失。
  - `sb.result.sandbox.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `sb.result.sandbox.on_timeout`（必返，`str`）preview 可能缺失。 **只处理 `kill`、`pause` 的代码还可能读到 `pause_filesystem`。**
  - `sb.result.sandbox.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`sb.result.sandbox.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**
  - `sb.result.sandbox.cpu`（可缺，`int | float`）vCPU 核数。 **旧代码若按整数读取，须能处理小数。**
  - `sb.result.sandbox.memory_size`（可缺，`int`）内存容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。
  - `sb.result.sandbox.disk_size`（可缺，`int`）磁盘容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。

</td>
</tr>
<tr>
<td valign="top"><code>client.Sandbox(connection=...)</code></td>
<td>

入参

- 调整
  - `envd_version`（必填，`str`）显式构造时仍须传实例的 envd 版本。preview 要求传入值与回执中的 `envdVersion`（若有）一致。 **0.0.1 的连接回执不再保证提供这个键。**

出参

- 调整
  - `sb.team_id`（必返，`str`）preview 的连接结果若缺少 Team ID，用它手动创建的实例无法调用 `sb.get_info()`、`sb.kill()` 等控制方法。0.0.1 的连接结果必含 Team ID。

</td>
</tr>
<tr>
<td valign="top"><code>client.Sandbox.get_info</code></td>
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
  - `info.timeout`（可缺，`int`）总时长，单位为秒。
  - `info.idle_timeout`（可缺，`int`）空闲时限，单位为秒。
  - `info.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
  - `info.api_metadata.envelope_fields["code"]`（必返，`str`）结果码。
  - `info.api_metadata.envelope_fields["message"]`（必返，`str`）结果消息。
  - `info.api_metadata.envelope_fields["requestId"]`（必返，`str`）请求 ID。
- 删除
  - **`info.extra_fields["alias"]`（原可缺，`str | int | None`）模板别名。**
  - **`info.extra_fields["clientID"]`（原可缺，`str | int | None`）客户端 ID。**
  - **`info.extra_fields["envdVersion"]`（原可缺，`str | int | None`）实例内的 envd 版本。**
  - **`info.extra_fields["memoryMB"]`（原可缺，`int | None`）原始内存容量，单位为 MiB。**
  - **`info.extra_fields["diskSizeMB"]`（原可缺，`int | None`）原始磁盘容量，单位为 MiB。**
- 调整
  - `info.state`（必返，`str`）**preview 将恢复中显示为 `running`，将暂停中、暂停失败、恢复失败显示为 `paused`。0.0.1 分别返回 `resuming`、`pausing`、`pause_fail`、`resume_fail`。** **只用 404 判断终止时，还需处理仍可见记录的 `state == "terminated"`。** 已清除或不可见的实例仍返回 404。
  - `info.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `info.on_timeout`（必返，`str`）preview 可能缺失。 **只处理 `kill`、`pause` 的代码还可能读到 `pause_filesystem`。**
  - `info.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`info.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**
  - `info.cpu`（可缺，`int | float`）vCPU 核数。 **旧代码若按整数读取，须能处理小数。**
  - `info.memory_size`（可缺，`int`）内存容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。
  - `info.disk_size`（可缺，`int`）磁盘容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。

</td>
</tr>
<tr>
<td valign="top"><code>client.Sandbox.list</code></td>
<td>

入参

- 新增
  - `template_id`（选填，`str`）按模板 ID 筛选。
  - `resource_tags`（选填，`list[dict]`）按资源标签筛选。
    - `tag_key`（每项必填，`str`）标签键，至少 1 个字符。
    - `tag_value`（每项必填，`str`）标签值，可为空字符串。
- 调整
  - `state`（选填，`list[str]`）在 `running`、`paused`、`snapshotting`、`snapshot_failed`、`terminated` 外，新增 `pausing`、`resuming`、`pause_fail`、`resume_fail`。空列表在 preview 会报错，在 0.0.1 表示不限状态。
  - **`next_token`（选填，`str | None`）分页游标不保证跨版本通用。**

出参

- 新增
  - `page.max_results`（必返，`int`）本页最多返回的实例数。
  - `item.template_name`（可缺，`str`）模板名称。
  - `item.snapshot_id`（可缺，`str`）源快照 ID。
  - `item.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `item.resource_tags`（可缺，`list[ResourceTagInfo]`）实例的资源标签。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `item.created_at`（可缺，`str`）创建时间，RFC 3339 格式。
  - `item.updated_at`（可缺，`str`）更新时间，RFC 3339 格式。
  - `item.timeout`（可缺，`int`）总时长，单位为秒。
  - `item.idle_timeout`（可缺，`int`）空闲时限，单位为秒。
  - `item.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
- 删除
  - **`item.extra_fields["alias"]`（原可缺，`str | int | None`）模板别名。**
  - **`item.extra_fields["clientID"]`（原可缺，`str | int | None`）客户端 ID。**
  - **`item.extra_fields["envdVersion"]`（原可缺，`str | int | None`）实例内的 envd 版本。**
  - **`item.extra_fields["memoryMB"]`（原可缺，`int | None`）原始内存容量，单位为 MiB。**
  - **`item.extra_fields["diskSizeMB"]`（原可缺，`int | None`）原始磁盘容量，单位为 MiB。**
- 调整
  - `page.code`　`None` → `str`（必返）。
  - `page.message`　`None` → `str`（必返）。
  - `page.request_id`　`str | None` → `str`（必返）。
  - **`item.state`（必返，`str`）原先返回 `running` 或 `paused` 的过渡和失败状态，现在可返回 `pausing`、`resuming`、`pause_fail`、`resume_fail`。**
  - `item.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `item.on_timeout`（必返，`str`）preview 可能缺失。 **只处理 `kill`、`pause` 的代码还可能读到 `pause_filesystem`。**
  - `item.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`item.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**
  - `item.cpu`（可缺，`int | float`）vCPU 核数。 **旧代码若按整数读取，须能处理小数。**
  - `item.memory_size`（可缺，`int`）内存容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。
  - `item.disk_size`（可缺，`int`）磁盘容量，单位为 MB。preview 仅在原始容量能精确换算为 32 位整数 MB 时返回。

</td>
</tr>
<tr>
<td valign="top"><code>client.Sandbox.update</code></td>
<td>

入参

- 新增
  - `idle_timeout`（选填，`int | None`）空闲时限，单位为秒。至少为 1，须小于有效总时长。`None` 清除显式设置，省略保留当前值。
  - `volume_mounts`（选填，`list[dict]`）完整挂载列表，1–50 项。原有项和顺序须保留，新项加在末尾，挂载路径不能重复。
    - `name`（每项必填，`str`）当前 Team 的卷名，至少 1 个字符。
    - `path`（每项必填，`str`）实例内的绝对挂载路径。
- 调整
  - **`sandbox_id`（必填，`str`）0.0.1 只接受该 Team 中由新版控制接口创建且正在运行的实例。暂停实例后更新 `timeout`，preview 可返回 404，0.0.1 对符合来源要求的暂停实例返回 409。**
  - `timeout`（选填，`int`）1–604740 秒，可与 `network` 同传。1–59 秒按 60 秒计算。同时传入 `idle_timeout` 时，总时长须大于空闲时长。仅更新 `timeout` 时，保留已设置的空闲时长。
  - `network`（选填，`dict`）可与 `timeout` 同时传入，preview 每次只能更新一项。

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
  - `info.template_name`（可缺，`str`）模板名称。
  - `info.snapshot_id`（可缺，`str`）源快照 ID。
  - `info.pause_mode`（暂停完成后可返回，`str`）`full` 表示同时保存内存和文件系统，`filesystem` 表示仅保存文件系统。
  - `info.resource_tags`（可缺，`list[ResourceTagInfo]`）实例的资源标签。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `info.created_at`（可缺，`str`）创建时间，RFC 3339 格式。
  - `info.updated_at`（可缺，`str`）更新时间，RFC 3339 格式。
  - `info.timeout`（可缺，`int`）总时长，单位为秒。
  - `info.idle_timeout`（可缺，`int`）空闲时限，单位为秒。
  - `info.paused_retention`（可缺，`int`）暂停后的保留时长，单位为秒。
  - `info.api_metadata.envelope_fields["code"]`（必返，`str`）结果码。
  - `info.api_metadata.envelope_fields["message"]`（必返，`str`）结果消息。
  - `info.api_metadata.envelope_fields["requestId"]`（必返，`str`）请求 ID。

</td>
</tr>
<tr>
<td valign="top"><code>client.Sandbox.pause</code></td>
<td>

入参

- 调整
  - `memory`（选填，`bool`）preview 可省略或传 `True`。0.0.1 在模板支持时还可传 `False`，仅保存文件系统。

出参

- 调整
  - `result.code`（必返，`str`）preview 的空结果 `{}` 上为 `None`。0.0.1 必含字典键 `"code"`。 **若用 `result == {}` 或 `if not result` 识别空回执，0.0.1 成功时两种判断均为假。**
  - `result.message`（必返，`str`）preview 的空结果 `{}` 上为 `None`。0.0.1 必含字典键 `"message"`。
  - `result.request_id`（必返，`str`）preview 的空结果 `{}` 上仍可能读到请求 ID。0.0.1 必含字典键 `"request_id"`。

</td>
</tr>
<tr>
<td valign="top"><code>client.Sandbox.kill</code></td>
<td>

出参

- 调整
  - `result.code`（必返，`str`）preview 的空结果 `{}` 上为 `None`。0.0.1 必含字典键 `"code"`。 **若用 `result == {}` 或 `if not result` 识别空回执，0.0.1 成功时两种判断均为假。**
  - `result.message`（必返，`str`）preview 的空结果 `{}` 上为 `None`。0.0.1 必含字典键 `"message"`。
  - `result.request_id`（必返，`str`）preview 的空结果 `{}` 上仍可能读到请求 ID。0.0.1 必含字典键 `"request_id"`。

</td>
</tr>
<tr>
<td valign="top"><code>client.Sandbox.allocate_l4_endpoint</code></td>
<td>

入参

- 调整
  - **`sandbox_id`（必填，`str`）preview 要求 Team API Key 有 `sandbox-endpoint:allocate` 权限。0.0.1 使用有权为该实例分配私网端口的 RAM 身份。**

出参

- 新增
  - `result.api_metadata.envelope_fields["code"]`（必返，`str`）结果码。
  - `result.api_metadata.envelope_fields["message"]`（必返，`str`）结果消息。
  - `result.api_metadata.envelope_fields["requestId"]`（必返，`str`）请求 ID。

</td>
</tr>
<tr>
<td valign="top"><code>client.Template.create</code></td>
<td>

入参

- 新增
  - `client_token`（选填，非空 `str`）创建请求的去重标识。支持去重的地域从首次受理起保留 24 小时。

出参

- 新增
  - `result.template.name`（必返，`str`）模板名称。
  - `result.template.team_id`（必返，`str`）所属 Team ID。
  - `result.template.resource_tags`（必返，`list[TemplateInfoResourceTagsItem]`）资源标签。没有标签时为 `[]`。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `result.template.status`（必返，`PublicTemplateStatusInfo`）模板状态。
    - `state`（必返，`str`）取 `building`、`ready`、`updating`、`updateFailed` 或 `error`。
    - `finished_at`（可缺，`str`）UTC RFC 3339 完成时间。仅在已就绪、更新失败或首次构建失败且已记录时间时返回。
    - `reason`（可缺，`PublicTemplateStatusReasonInfo`）状态原因。
      - `message`（可缺，`str`）原因说明。
      - `step`（可缺，`str`）对应步骤。
  - `result.template.qos`（普通模板必返，`str`）模板套餐，取 `economy`、`default` 或 `performance`。Layer 模板省略。
  - `result.template.template_type`（可缺，`str`）普通模板约定返回 `default`，SDK 也接受字段缺失。Layer 模板必返 `layer`。
  - `result.template.team_name`（可缺，`str`）所属 Team 名称。
  - `result.template.resource_group_id`（可缺，`str`）资源组 ID。
  - `result.template.created_time`（可缺，`str`）创建时间，UTC RFC 3339 格式。
  - `result.template.runtime_config`（可缺，`PublicTemplateRuntimeConfigInfo`）运行配置。
  - `result.template.build_config`（可缺，`PublicTemplateBuildConfigInfo`）构建配置。
- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Template.get_info</code></td>
<td>

出参

- 新增
  - `result.template.qos`（普通模板必返，`str`）套餐，取 `economy`、`default` 或 `performance`。
- 调整
  - `result.template.name`（`str`）模板名称，可缺 → 必返。
  - `result.template.resource_tags`（`list[TemplateInfoResourceTagsItem]`）标签列表，可缺 → 必返。无标签时为 `[]`。
  - `result.template.status`（`PublicTemplateStatusInfo`）可缺 → 必返，可以直接读取 `state`。
  - `result.template.template_type`（普通模板，`str`）preview 必返 `default`。0.0.1 仍约定返回 `default`。 **SDK 接受该字段缺失，此时读取该属性得到 `UNSET`。**
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Template.list</code></td>
<td>

入参

- 调整
  - **`next_token`（选填，`str | None`）两版的分页游标不保证通用。**

出参

- 新增
  - `item.qos`（普通模板必返，`str`）套餐，取 `economy`、`default` 或 `performance`。
- 调整
  - `item.name`（`str`）模板名称，可缺 → 必返。
  - `item.resource_tags`（`list[TemplateInfoResourceTagsItem]`）标签列表，可缺 → 必返。无标签时为 `[]`。
  - `item.status`（`PublicTemplateStatusInfo`）可缺 → 必返，可以直接读取 `state`。
  - `item.template_type`（普通模板，`str`）preview 必返 `default`。0.0.1 仍约定返回 `default`。 **SDK 接受该字段缺失，此时读取该属性得到 `UNSET`。**
  - **`page.max_results`（`int`）每页数量上限，必返 → 可缺。**

</td>
</tr>
<tr>
<td valign="top"><code>client.Template.update</code></td>
<td>

入参

- 新增
  - `qos`（选填，`str | None`）仅普通模板可传，须单独更新。取 `economy`、`default` 或 `performance`。`None` 恢复使用 Team 的套餐。
- 调整
  - `template_id`（必填，`str`）所需权限由读取和更新改为仅更新。 **传 Layer 模板 ID 时，异常由 `PreviewUnsupportedError` 改为 `CloudApiError`。**
  - `runtime_config`（选填，`dict | None`）整项或下列字段新增支持 `None`，清除对应的自定义配置。省略保留原值。
    - `cpu`（选填，`float | None`）CPU 核数，取正整数。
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
  - `build_config`（选填，`dict | None`）整项或下列字段新增支持 `None`，清除对应的可修改配置。省略保留原值。
    - `image`（选填，`str | None`）镜像地址。
    - `start_command`（选填，`str | None`）启动命令。
    - `ready_command`（选填，`str | None`）就绪检查命令。
    - `steps`（选填，`list[TemplateBuildStepOptions] | None`）构建步骤。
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
  - `result.template.name`（必返，`str`）模板名称。
  - `result.template.team_id`（必返，`str`）所属 Team ID。
  - `result.template.resource_tags`（必返，`list[TemplateInfoResourceTagsItem]`）资源标签。没有标签时为 `[]`。
    - `tag_key`（每项必返，`str`）标签键。
    - `tag_value`（每项必返，`str`）标签值。
  - `result.template.status`（必返，`PublicTemplateStatusInfo`）模板状态。
    - `state`（必返，`str`）取 `building`、`ready`、`updating`、`updateFailed` 或 `error`。
    - `finished_at`（可缺，`str`）UTC RFC 3339 完成时间。仅在已就绪、更新失败或首次构建失败且已记录时间时返回。
    - `reason`（可缺，`PublicTemplateStatusReasonInfo`）状态原因。
      - `message`（可缺，`str`）原因说明。
      - `step`（可缺，`str`）对应步骤。
  - `result.template.qos`（必返，`str`）模板套餐，取 `economy`、`default` 或 `performance`。
  - `result.template.template_type`（可缺，`str`）普通模板约定返回 `default`，SDK 也接受字段缺失。
  - `result.template.team_name`（可缺，`str`）所属 Team 名称。
  - `result.template.resource_group_id`（可缺，`str`）资源组 ID。
  - `result.template.created_time`（可缺，`str`）创建时间，UTC RFC 3339 格式。
  - `result.template.runtime_config`（可缺，`PublicTemplateRuntimeConfigInfo`）运行配置。
  - `result.template.build_config`（可缺，`PublicTemplateBuildConfigInfo`）构建配置。
- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Template.delete</code></td>
<td>

入参

- 调整
  - `template_id`（必填，`str`）所需权限由读取和删除改为仅删除。

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><code>client.Team.create</code></td>
<td>

入参

- 新增
  - `qos`（选填，`str`）团队套餐，取 `economy`、`default` 或 `performance`。

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Team.get_info</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Team.list</code></td>
<td>

入参

- 新增
  - `qos`（选填，`str`）按团队套餐筛选，取 `economy`、`default` 或 `performance`。
- 调整
  - `next_token`（选填，`str | None`）**升级后须使用本版返回的游标。** preview 最多支持 10,000 页。

出参

- 删除
  - **`pages.last_metadata.envelope_fields["pageNumber"]`（`int`）页码。**
  - **`pages.last_metadata.envelope_fields["pageSize"]`（`int`）每页数量。**
  - **`pages.last_metadata.envelope_fields["total"]`（`int`）总数。**
- 调整
  - **`page.total`（`int`）团队总数，必返 → 可缺。**
  - `page.max_results`（`int`）每页数量上限。 **必返 → SDK 允许缺失。** 服务约定在游标分页时返回。

</td>
</tr>
<tr>
<td valign="top"><code>client.Team.update</code></td>
<td>

入参

- 新增
  - `qos`（选填，`str`）团队套餐，取 `economy`、`default` 或 `performance`。

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Team.delete</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><code>client.ApiKey.create</code></td>
<td>

出参

- 调整
  - **`result.api_key.team_id`（`str`）所属 Team ID，必返 → 可缺。**
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.ApiKey.get_info</code></td>
<td>

出参

- 调整
  - **`result.api_key.team_id`（`str`）所属 Team ID，必返 → 可缺。**
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.ApiKey.list</code></td>
<td>

入参

- 调整
  - `max_results`（选填，`int`）preview 限 1–100。0.0.1 SDK 接受有符号 32 位整数，服务决定实际页大小。
  - `next_token`（选填，`str | None`）**升级后须使用本版返回的游标。** preview 最多支持 10,000 页。

出参

- 删除
  - **`pages.last_metadata.envelope_fields["pageNumber"]`（`int`）页码。**
  - **`pages.last_metadata.envelope_fields["pageSize"]`（`int`）每页数量。**
  - **`pages.last_metadata.envelope_fields["total"]`（`int`）总数。**
- 调整
  - **`item.team_id`（`str`）所属 Team ID，必返 → 可缺。**
  - **`page.max_results`（`int`）每页数量上限，必返 → 可缺。**

</td>
</tr>
<tr>
<td valign="top"><code>client.ApiKey.update</code></td>
<td>

入参

- 调整
  - `api_key_id`（必填，`str`）对目标 API Key 所需的权限由读取和更新改为仅更新。

出参

- 调整
  - **`result.api_key.team_id`（`str`）所属 Team ID，必返 → 可缺。**
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.ApiKey.reset</code></td>
<td>

入参

- 调整
  - `api_key_id`（必填，`str`）对目标 API Key 所需的权限由读取和重置改为仅重置。

出参

- 调整
  - **`result.api_key.team_id`（`str`）所属 Team ID，必返 → 可缺。**
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.ApiKey.delete</code></td>
<td>

入参

- 调整
  - `api_key_id`（必填，`str`）对目标 API Key 所需的权限由读取和删除改为仅删除。

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><code>client.Quota.get_info</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Quota.update</code></td>
<td>

入参

- 调整
  - `memory_size`（选填，`int`，MB）正数由 1024 的倍数改为 1–2,147,483,647 之间的任一整数。两版均可传 `0`，或与 `cpu=-1` 一起传 `-1`。

出参

- 调整
  - `result.usage`（`QuotaUsageInfo`）已用配额，可缺 → 必返。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Quota.delete</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><code>client.Volume.create</code></td>
<td>

出参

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
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Volume.get_info</code></td>
<td>

出参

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
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Volume.list</code></td>
<td>

出参

- 调整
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
<td valign="top"><code>client.Volume.update</code></td>
<td>

入参

- 调整
  - `role`（选填，`str | None`）preview 要求与 `vpc_config` 同传具体值。0.0.1 可单独传入，也可传 `None`。
  - `vpc_config`（选填，`dict | None`）preview 要求与 `role` 同传具体值。0.0.1 可单独传入，也可传 `None`。传字典时须填以下字段。
    - `vpc_id`（必填，`str`）VPC ID。
    - `security_group_id`（必填，`str`）安全组 ID。
    - `v_switch_ids`（必填，`list[str]`）交换机 ID，至少一项。

出参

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
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Volume.delete</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><code>client.Snapshot.create</code></td>
<td>

入参

- 新增
  - `snapshot_retention`（选填，`int`，秒）本次快照的保留时长，取有符号 64 位整数。省略时沿用现有策略，自定义时长需地域支持。
  - `client_token`（选填，非空 `str`）创建请求的去重标识。支持去重的地域从首次受理起保留 24 小时。
- 调整
  - **`sandbox_id`（必填，`str`）preview 可用其创建的二代实例 ID。0.0.1 的接口约定仅接受同一 Team 内由新版控制接口创建的实例 ID。**

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Snapshot.get_info</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.Snapshot.list</code></td>
<td>

入参

- 调整
  - `next_token`（选填，`str | None`）**0.0.1 的分页游标绑定账号、Team 和筛选条件，更换其中一项后继续使用原游标会被拒绝。**
  - `max_results`（选填，`int`）preview 服务每页最多 100 项。0.0.1 SDK 接受有符号 32 位整数，每页上限由服务决定。

出参

- 调整
  - **`item.team_id`（`str`）必返 → 可缺。**

</td>
</tr>
<tr>
<td valign="top"><code>client.Snapshot.delete</code></td>
<td>

入参

- 调整
  - **`snapshot_id`（必填，`str`）快照已过期且记录仍在时，preview 允许删除。0.0.1 的接口约定抛出 `CloudApiError`（404）。**

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><code>client.TemplateCache.create</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.TemplateCache.get_info</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.TemplateCache.list</code></td>
<td>

入参

- 调整
  - `max_results`（选填，`int`）preview 服务每页最多 100 项。0.0.1 SDK 接受有符号 32 位整数，每页上限由服务决定。

出参

- 调整
  - **`item.team_id`（`str`）必返 → 可缺。**

</td>
</tr>
<tr>
<td valign="top"><code>client.TemplateCache.delete</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
<tr>
<td valign="top"><code>client.WarmPool.create</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.WarmPool.get_info</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.WarmPool.list</code></td>
<td>

出参

- 调整
  - **`item.team_id`（`str`）必返 → 可缺。**
  - `page.next_token`（`str | None`）最后一页在 preview 可为 `UNSET`。0.0.1 必返 `None`。 **只用 `page.next_token is UNSET` 判断末页会漏判。** 两版均可用 `pages.has_next` 判断是否有下一页。

</td>
</tr>
<tr>
<td valign="top"><code>client.WarmPool.update</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><code>client.WarmPool.delete</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。字典键 `"code"` 从可缺改为必有。
  - `result.message`　`str | None` → `str`（必返）。字典键 `"message"` 从可缺改为必有。
  - `result.request_id`　`str | None` → `str`（必返）。字典键 `"request_id"` 从可缺改为必有。

</td>
</tr>
</tbody>
</table>
