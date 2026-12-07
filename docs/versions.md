# Python SDK 从 0.0.1-preview 到 0.0.1 的变化

[可能不兼容的变更](#upgrade-breaking) · [能力增强／参数增加](#upgrade-additions) · [逐方法入参和出参](#逐方法入参和出参)

列表方法中的 `page` 指 `pages.last_result`，`item` 指本页的一项。

<table>
<thead><tr><th align="left">方法</th><th align="left">变化</th></tr></thead>
<tbody>
<tr><th colspan="2" scope="rowgroup" align="left"><a id="upgrade-breaking" name="upgrade-breaking"></a>可能不兼容的变更</th></tr>
<tr><td><a href="#sdk-agentsandbox"><code>AgentSandbox(...)</code></a></td><td><strong>移除 <code>api_key</code>，初始化时无法再直接传入 Team API Key。</strong></td></tr>
<tr><td><a href="#sdk-agentsandbox"><code>AgentSandbox(...)</code></a></td><td><strong>移除 <code>api_key_team_id</code>，原来用于指定传入的 Team API Key 所属团队。</strong></td></tr>
<tr><td><a href="#sdk-agentsandbox"><code>AgentSandbox(...)</code></a></td><td><strong>移除 <code>create_api_key_if_missing</code>，初始化时不能再开启自动创建 Team API Key。</strong></td></tr>
<tr><td><a href="#sdk-agentsandbox"><code>AgentSandbox(...)</code></a></td><td><strong>移除 <code>sandbox_endpoint</code>，Sandbox 控制操作使用 <code>endpoint</code> 指定的地域地址。</strong></td></tr>
<tr><td><a href="#sdk-agentsandbox"><code>AgentSandbox(...)</code></a></td><td><strong>Sandbox 控制操作使用 RAM 身份。只有查找 Team Key 权限的身份须增加对应的 Sandbox 操作权限。</strong></td></tr>
<tr><td><a href="#sdk-agentsandbox"><code>AgentSandbox(...)</code></a></td><td><strong>移除 <code>PreviewTeamKeyError</code> 异常。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong>原来在 <code>template_id</code> 中填写模板名称的调用须改用 <code>template_name</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong><code>template_name</code> 找不到时，异常从 <code>ValueError</code> 变为 <code>CloudApiError</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong><code>snapshot_name</code> 没有 Team 名称前缀时，preview 抛 <code>ValueError</code>，0.0.1 在服务拒绝时抛 <code>CloudApiError</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong>用快照恢复时同时传 <code>env_vars</code>、<code>volume_mounts</code>、<code>ingress_vpc_config</code>、<code>egress_vpc_config</code> 或 <code>iam</code>，参数被拒绝时的异常从 <code>PreviewUnsupportedError</code> 变为 <code>CloudApiError</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong>创建结果的其他字段无效时，<code>CloudResponseContractError</code> 不再提供 <code>sandbox_id</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong><code>sb.result.sandbox.extra_fields</code> 移除 <code>alias</code>、<code>clientID</code>、<code>envdVersion</code>、<code>memoryMB</code>、<code>diskSizeMB</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong>preview 缺少 envd 版本时抛 <code>CloudResponseContractError</code>。0.0.1 仍返回 <code>sb</code>，访问 <code>commands</code>、<code>files</code>、<code>pty</code> 或调用 <code>is_running()</code>、<code>download_url()</code>、<code>upload_url()</code> 时抛 <code>DataConnectionUnavailable</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong><code>sb.result.sandbox.domain</code> 可为空字符串，此时不能通过该域名访问实例端口。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong><code>sb.result.sandbox.access_token</code> 可为空字符串，此时需要该令牌的数据方法不可用。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong><code>sb.result.sandbox.on_timeout</code> 新增返回值 <code>pause_filesystem</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong><code>sb.result.sandbox.template_id</code> 从可能返回模板名改为返回模板 ID。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><strong><code>sb.result.sandbox.cpu</code> 从整数扩展为整数或小数。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><strong><code>sb.result.sandbox.extra_fields</code> 移除 <code>alias</code>、<code>clientID</code>、<code>envdVersion</code>、<code>memoryMB</code>、<code>diskSizeMB</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><strong>preview 缺少 envd 版本时抛 <code>CloudResponseContractError</code>。0.0.1 仍返回 <code>sb</code>，访问 <code>commands</code>、<code>files</code>、<code>pty</code> 或调用 <code>is_running()</code>、<code>download_url()</code>、<code>upload_url()</code> 时抛 <code>DataConnectionUnavailable</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><strong><code>sb.result.sandbox.domain</code> 可为空字符串，此时不能通过该域名访问实例端口。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><strong><code>sb.result.sandbox.access_token</code> 可为空字符串，此时需要该令牌的数据方法不可用。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><strong><code>sb.result.sandbox.on_timeout</code> 新增返回值 <code>pause_filesystem</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><strong><code>sb.result.sandbox.template_id</code> 从可能返回模板名改为返回模板 ID。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><strong><code>sb.result.sandbox.cpu</code> 从整数扩展为整数或小数。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-constructor"><code>client.Sandbox(connection=...)</code></a></td><td><strong>手动构造 <code>Sandbox</code> 或 <code>AsyncSandbox</code> 仍须传实际 <code>envd_version</code>，0.0.1 的 <code>connection.sandbox.extra_fields</code> 已移除 <code>envdVersion</code>。正常调用 <code>create()</code>、<code>connect()</code> 均无需传版本。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><strong><code>info.extra_fields</code> 移除 <code>alias</code>、<code>clientID</code>、<code>envdVersion</code>、<code>memoryMB</code>、<code>diskSizeMB</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><strong><code>info.state</code> 对恢复中的实例从 <code>running</code> 改为 <code>resuming</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><strong><code>info.state</code> 原先用 <code>paused</code> 表示暂停中、暂停失败和恢复失败，现分别返回 <code>pausing</code>、<code>pause_fail</code>、<code>resume_fail</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><strong>查询已终止的实例，preview 抛 404，0.0.1 对仍可见的记录返回的 <code>info.state</code> 为 <code>"terminated"</code>，已清除或不可见时仍抛 404。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><strong><code>info.on_timeout</code> 新增返回值 <code>pause_filesystem</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><strong><code>info.template_id</code> 从可能返回模板名改为返回模板 ID。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><strong><code>info.cpu</code> 从整数扩展为整数或小数。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><strong>preview 返回的 <code>next_token</code> 可能无法在 0.0.1 继续翻页。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><strong><code>item.extra_fields</code> 移除 <code>alias</code>、<code>clientID</code>、<code>envdVersion</code>、<code>memoryMB</code>、<code>diskSizeMB</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><strong><code>item.state</code> 原先把过渡和失败状态归入 <code>running</code> 或 <code>paused</code>，现在可返回 <code>resuming</code>、<code>pausing</code>、<code>pause_fail</code>、<code>resume_fail</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><strong><code>item.on_timeout</code> 新增返回值 <code>pause_filesystem</code>。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><strong><code>item.template_id</code> 从可能返回模板名改为返回模板 ID。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><strong><code>item.cpu</code> 从整数扩展为整数或小数。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td><strong><code>sandbox_id</code> 仅支持该 Team 中通过 POP 创建的运行中实例，仍可见且未终止的 preview 实例按接口约定返回 403。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td><strong>对通过 POP 创建的已暂停实例调整 <code>timeout</code>，原来可返回 404，0.0.1 返回 409。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-pause"><code>client.Sandbox.pause</code></a></td><td><strong>成功时，preview 的 <code>result</code> 可能是 <code>{}</code>，0.0.1 的 <code>result</code> 一定非空。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-kill"><code>client.Sandbox.kill</code></a></td><td><strong>成功时，preview 的 <code>result</code> 可能是 <code>{}</code>，0.0.1 的 <code>result</code> 一定非空。</strong></td></tr>
<tr><td><a href="#sdk-sandbox-allocate-l4-endpoint"><code>client.Sandbox.allocate_l4_endpoint</code></a></td><td><strong>为 <code>sandbox_id</code> 分配私网端口改用有相应权限的 RAM 身份，preview 使用带 <code>sandbox-endpoint:allocate</code> 权限的 Team API Key。</strong></td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td><strong>preview 的 <code>result.template.template_id</code> 与入参 <code>template_id</code> 相同，0.0.1 对缺少独立 ID 的历史模板返回模板名。</strong></td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td><strong><code>result.template.status.state</code> 取 <code>error</code> 时也可能表示删除失败。</strong></td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td><strong>普通模板的 <code>result.template.template_type</code> 原来返回 <code>default</code>，现在省略时为 <code>UNSET</code>。</strong></td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td><strong>两版的分页游标 <code>next_token</code> 不保证通用。</strong></td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td><strong><code>item.status.state</code> 取 <code>error</code> 时也可能表示删除失败。</strong></td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td><strong>普通模板的 <code>item.template_type</code> 原来返回 <code>default</code>，现在省略时为 <code>UNSET</code>。</strong></td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td><strong>成功页的 <code>page.code</code> 有值时，可以是 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td><strong>每页数量上限 <code>page.max_results</code> 从必返变为可缺。</strong></td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><strong>更新 Layer 模板时，异常由 <code>PreviewUnsupportedError</code> 改为 <code>CloudApiError</code>。</strong></td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><strong>preview 的 <code>result.template.template_id</code> 与入参 <code>template_id</code> 相同，0.0.1 对缺少独立 ID 的历史模板返回模板名。</strong></td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-template-delete"><code>client.Template.delete</code></a></td><td><strong>成功时，preview 的 <code>result</code> 可能是 <code>{}</code>，0.0.1 的 <code>result</code> 一定非空。</strong></td></tr>
<tr><td><a href="#sdk-template-delete"><code>client.Template.delete</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-team-create"><code>client.Team.create</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-team-get-info"><code>client.Team.get_info</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-team-list"><code>client.Team.list</code></a></td><td><strong>升级后须使用本版返回的 <code>next_token</code>。</strong></td></tr>
<tr><td><a href="#sdk-team-list"><code>client.Team.list</code></a></td><td><strong>移除 <code>pages.last_metadata.envelope_fields</code> 中的 <code>"pageNumber"</code>、<code>"pageSize"</code> 和 <code>"total"</code>。</strong></td></tr>
<tr><td><a href="#sdk-team-list"><code>client.Team.list</code></a></td><td><strong>成功页的 <code>page.code</code> 有值时，可以是 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-team-list"><code>client.Team.list</code></a></td><td><strong>返回结果缺少 <code>page.teams</code> 时，<code>next_items()</code> 抛出的异常由 <code>CloudResponseContractError</code> 改为 <code>PaginationContractError</code>。</strong></td></tr>
<tr><td><a href="#sdk-team-list"><code>client.Team.list</code></a></td><td><strong>团队总数 <code>page.total</code> 从必返变为可缺。</strong></td></tr>
<tr><td><a href="#sdk-team-list"><code>client.Team.list</code></a></td><td><strong>每页数量上限 <code>page.max_results</code> 从必返变为 SDK 允许缺省，服务约定在游标分页时返回。</strong></td></tr>
<tr><td><a href="#sdk-team-update"><code>client.Team.update</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-team-delete"><code>client.Team.delete</code></a></td><td><strong>成功时，preview 的 <code>result</code> 可能是 <code>{}</code>，0.0.1 的 <code>result</code> 一定非空。</strong></td></tr>
<tr><td><a href="#sdk-team-delete"><code>client.Team.delete</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-apikey-create"><code>client.ApiKey.create</code></a></td><td><strong><code>result.api_key.team_id</code> 从必返变为可缺。</strong></td></tr>
<tr><td><a href="#sdk-apikey-create"><code>client.ApiKey.create</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-apikey-get-info"><code>client.ApiKey.get_info</code></a></td><td><strong>当 <code>team_id</code> 与 Key 所属团队不符时，preview 对可读取的 Key 抛 <code>CloudResponseContractError</code>，0.0.1 的请求被拒绝时抛 <code>CloudApiError</code>。</strong></td></tr>
<tr><td><a href="#sdk-apikey-get-info"><code>client.ApiKey.get_info</code></a></td><td><strong><code>result.api_key.team_id</code> 从必返变为可缺。</strong></td></tr>
<tr><td><a href="#sdk-apikey-get-info"><code>client.ApiKey.get_info</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-apikey-list"><code>client.ApiKey.list</code></a></td><td><strong>升级后须使用本版返回的 <code>next_token</code>。</strong></td></tr>
<tr><td><a href="#sdk-apikey-list"><code>client.ApiKey.list</code></a></td><td><strong>移除 <code>pages.last_metadata.envelope_fields</code> 中的 <code>"pageNumber"</code>、<code>"pageSize"</code> 和 <code>"total"</code>。</strong></td></tr>
<tr><td><a href="#sdk-apikey-list"><code>client.ApiKey.list</code></a></td><td><strong>成功页的 <code>page.code</code> 有值时，可以是 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-apikey-list"><code>client.ApiKey.list</code></a></td><td><strong>返回结果缺少 <code>page.api_keys</code> 时，<code>next_items()</code> 抛出的异常由 <code>CloudResponseContractError</code> 改为 <code>PaginationContractError</code>。</strong></td></tr>
<tr><td><a href="#sdk-apikey-list"><code>client.ApiKey.list</code></a></td><td><strong>列表项的 <code>item.team_id</code> 从必返变为可缺。</strong></td></tr>
<tr><td><a href="#sdk-apikey-list"><code>client.ApiKey.list</code></a></td><td><strong>每页数量上限 <code>page.max_results</code> 从必返变为可缺。</strong></td></tr>
<tr><td><a href="#sdk-apikey-update"><code>client.ApiKey.update</code></a></td><td><strong>当 <code>team_id</code> 与 Key 所属团队不符时，preview 对可读取的 Key 抛 <code>CloudResponseContractError</code>，0.0.1 的请求被拒绝时抛 <code>CloudApiError</code>。</strong></td></tr>
<tr><td><a href="#sdk-apikey-update"><code>client.ApiKey.update</code></a></td><td><strong><code>result.api_key.team_id</code> 从必返变为可缺。</strong></td></tr>
<tr><td><a href="#sdk-apikey-update"><code>client.ApiKey.update</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-apikey-reset"><code>client.ApiKey.reset</code></a></td><td><strong>当 <code>team_id</code> 与 Key 所属团队不符时，preview 对可读取的 Key 抛 <code>CloudResponseContractError</code>，0.0.1 的请求被拒绝时抛 <code>CloudApiError</code>。</strong></td></tr>
<tr><td><a href="#sdk-apikey-reset"><code>client.ApiKey.reset</code></a></td><td><strong><code>result.api_key.team_id</code> 从必返变为可缺。</strong></td></tr>
<tr><td><a href="#sdk-apikey-reset"><code>client.ApiKey.reset</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-apikey-delete"><code>client.ApiKey.delete</code></a></td><td><strong>当 <code>team_id</code> 与 Key 所属团队不符时，preview 对可读取的 Key 抛 <code>CloudResponseContractError</code>，0.0.1 的请求被拒绝时抛 <code>CloudApiError</code>。</strong></td></tr>
<tr><td><a href="#sdk-apikey-delete"><code>client.ApiKey.delete</code></a></td><td><strong>成功时，preview 的 <code>result</code> 可能是 <code>{}</code>，0.0.1 的 <code>result</code> 一定非空。</strong></td></tr>
<tr><td><a href="#sdk-apikey-delete"><code>client.ApiKey.delete</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-quota-get-info"><code>client.Quota.get_info</code></a></td><td><strong><code>result.quota.memory_size</code> 大于零时，preview 返回 1024 MB 的整数倍，0.0.1 可返回其他整 MB 值。</strong></td></tr>
<tr><td><a href="#sdk-quota-get-info"><code>client.Quota.get_info</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-quota-list"><code>client.Quota.list</code></a></td><td><strong>成功页的 <code>page.code</code> 有值时，可以是 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-quota-list"><code>client.Quota.list</code></a></td><td><strong><code>item.memory_size</code> 大于零时，preview 返回 1024 MB 的整数倍，0.0.1 可返回其他整 MB 值。</strong></td></tr>
<tr><td><a href="#sdk-quota-update"><code>client.Quota.update</code></a></td><td><strong><code>result.quota.memory_size</code> 大于零时，preview 返回 1024 MB 的整数倍，0.0.1 可返回其他整 MB 值。</strong></td></tr>
<tr><td><a href="#sdk-quota-update"><code>client.Quota.update</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-quota-delete"><code>client.Quota.delete</code></a></td><td><strong>成功时，preview 的 <code>result</code> 可能是 <code>{}</code>，0.0.1 的 <code>result</code> 一定非空。</strong></td></tr>
<tr><td><a href="#sdk-quota-delete"><code>client.Quota.delete</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-volume-create"><code>client.Volume.create</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-volume-get-info"><code>client.Volume.get_info</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-volume-list"><code>client.Volume.list</code></a></td><td><strong>成功页的 <code>page.code</code> 有值时，可以是 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-volume-list"><code>client.Volume.list</code></a></td><td><strong>列表项原先一定包含 <code>item.team_id</code>，0.0.1 可省略该字段。</strong></td></tr>
<tr><td><a href="#sdk-volume-update"><code>client.Volume.update</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-volume-delete"><code>client.Volume.delete</code></a></td><td><strong>成功时，preview 的 <code>result</code> 可能是 <code>{}</code>，0.0.1 的 <code>result</code> 一定非空。</strong></td></tr>
<tr><td><a href="#sdk-volume-delete"><code>client.Volume.delete</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-snapshot-create"><code>client.Snapshot.create</code></a></td><td><strong>0.0.1 约定 <code>sandbox_id</code> 指定的源实例须属于当前 Team、通过 POP 创建，且当前身份有权访问。</strong></td></tr>
<tr><td><a href="#sdk-snapshot-create"><code>client.Snapshot.create</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-snapshot-get-info"><code>client.Snapshot.get_info</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-snapshot-list"><code>client.Snapshot.list</code></a></td><td><strong>分页游标 <code>next_token</code> 只可用于原查询的账号、Team 和筛选条件。</strong></td></tr>
<tr><td><a href="#sdk-snapshot-list"><code>client.Snapshot.list</code></a></td><td><strong>列表项原先一定包含 <code>item.team_id</code>，0.0.1 可省略该字段。</strong></td></tr>
<tr><td><a href="#sdk-snapshot-delete"><code>client.Snapshot.delete</code></a></td><td><strong><code>snapshot_id</code> 对应的快照已过期且记录仍在时，preview 允许删除，0.0.1 规定抛出 <code>CloudApiError</code>（404）。</strong></td></tr>
<tr><td><a href="#sdk-snapshot-delete"><code>client.Snapshot.delete</code></a></td><td><strong>成功时，preview 的 <code>result</code> 可能是 <code>{}</code>，0.0.1 的 <code>result</code> 一定非空。</strong></td></tr>
<tr><td><a href="#sdk-snapshot-delete"><code>client.Snapshot.delete</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-templatecache-create"><code>client.TemplateCache.create</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-templatecache-get-info"><code>client.TemplateCache.get_info</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-templatecache-list"><code>client.TemplateCache.list</code></a></td><td><strong>成功页的 <code>page.code</code> 有值时，可以是 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-templatecache-list"><code>client.TemplateCache.list</code></a></td><td><strong>列表项原先一定包含 <code>item.team_id</code>，0.0.1 可省略该字段。</strong></td></tr>
<tr><td><a href="#sdk-templatecache-delete"><code>client.TemplateCache.delete</code></a></td><td><strong>成功时，preview 的 <code>result</code> 可能是 <code>{}</code>，0.0.1 的 <code>result</code> 一定非空。</strong></td></tr>
<tr><td><a href="#sdk-templatecache-delete"><code>client.TemplateCache.delete</code></a></td><td><strong>成功时，<code>result.code</code> 可为 <code>"200"</code> 以外的字符串。</strong></td></tr>
<tr><td><a href="#sdk-warmpool-list"><code>client.WarmPool.list</code></a></td><td><strong>列表项原先一定包含 <code>item.team_id</code>，0.0.1 可省略该字段。</strong></td></tr>
<tr><td><a href="#sdk-warmpool-list"><code>client.WarmPool.list</code></a></td><td><strong>末页的 <code>page.next_token</code> 从可能为 <code>UNSET</code> 改为 <code>None</code>。</strong></td></tr>
<tr><td><a href="#sdk-warmpool-delete"><code>client.WarmPool.delete</code></a></td><td><strong>成功时，preview 的 <code>result</code> 可能是 <code>{}</code>，0.0.1 的 <code>result</code> 一定非空。</strong></td></tr>
</tbody>
<tbody>
<tr><th colspan="2" scope="rowgroup" align="left"><a id="upgrade-additions" name="upgrade-additions"></a>能力增强／参数增加</th></tr>
<tr><td><a href="#sdk-agentsandbox"><code>AgentSandbox(...)</code></a></td><td><code>credential</code> 可沿用已有 RAM 凭据，<code>sandbox:GetTemplate</code> 等操作可按单个资源授权。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>新增按 <code>snapshot_id</code>（快照 UUID）创建，与 <code>template_id</code>、<code>template_name</code>、<code>snapshot_name</code> 四选一。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>在支持请求去重的地域，可传 <code>client_token</code> 标识同一账号和 Team 下的创建请求，首次受理后 24 小时有效。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>可传 <code>idle_timeout</code> 设置空闲时限，单位为秒，须小于实际总时长。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>可传 <code>paused_retention</code> 设置暂停后保留的秒数。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>可传 <code>resource_tags</code> 设置资源标签，每项包含 <code>tag_key</code>、<code>tag_value</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>可传 <code>layer_template_mounts</code> 设置 Layer 挂载，每个 <code>mount_dir</code> 对应的 <code>layer_templates</code> 含一个 <code>layer_template_id</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>设置 <code>iam["managed_identity"]["oauth"]</code> 须填写托管身份的 <code>name</code>，可配置 <code>m2m</code>、<code>user_federation</code>，每项必填 <code>provider</code>，可选 <code>scopes</code>、<code>credential_ref</code>、<code>custom_parameters</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>托管身份的 <code>oauth</code> 新增 <code>user_assertion_ref</code>、<code>user_id</code>，最多传一项。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>托管身份的 <code>oauth</code> 新增 <code>authorization_state</code> 和 <code>callback_url</code>，两项须一起传。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><code>template_id</code> 开始接受 UUID 格式的实际模板 ID。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>按 <code>template_name</code> 创建时可直接指定该 Team 的模板名，省去 preview 查找模板所需的 <code>sandbox:ListTemplates</code> 权限。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><code>on_timeout</code> 新增 <code>pause_filesystem</code>，到期只保存文件系统。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><code>auto_resume=True</code> 原来只能和 <code>on_timeout="pause"</code> 同用，现在也可和 <code>on_timeout="kill"</code> 同用。使用 <code>pause_filesystem</code> 时须省略 <code>auto_resume</code> 或传 <code>False</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><code>request_timeout</code> 也用于读取 envd 版本，这一步的超时设置上限为 5 秒。省略或传 0 时取 5 秒。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>可从 <code>sb.result.sandbox.template_name</code> 读取模板名称。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>可从 <code>sb.result.sandbox.snapshot_id</code> 读取源快照 ID。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>暂停后可读取 <code>sb.result.sandbox.pause_mode</code>，<code>full</code> 表示保留内存和文件系统，<code>filesystem</code> 表示只保留文件系统。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>可从 <code>sb.result.sandbox.resource_tags</code> 读取资源标签，每项含 <code>tag_key</code>、<code>tag_value</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>可从 <code>sb.result.sandbox.created_at</code>、<code>sb.result.sandbox.updated_at</code> 读取创建和更新时间。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>可从 <code>sb.result.sandbox</code> 的 <code>timeout</code>、<code>idle_timeout</code>、<code>paused_retention</code> 读取总时长、空闲时限、暂停保留时长，单位均为秒。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>创建实例时，SDK 可在标准地域地址用同地域的实例域名和令牌自动读取 envd 版本。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td>未取得 envd 版本时，只要已确认实例端口域名，仍可调用 <code>sb.get_host(port)</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><code>sb.result</code> 的 <code>code</code>、<code>message</code>、<code>request_id</code> 均改为必返字符串，<code>request_id</code> 非空。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><code>sb.result.sandbox</code> 的 <code>state</code>、<code>team_id</code>、<code>on_timeout</code>、<code>auto_resume</code> 改为必返。</td></tr>
<tr><td><a href="#sdk-sandbox-create"><code>client.Sandbox.create</code></a></td><td><code>sb.result.sandbox.memory_size</code>、<code>sb.result.sandbox.disk_size</code> 可直接返回整 MB 值，preview 仅在原始 MiB 值能精确换算成 32 位整数 MB 时返回。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td>实例支持时可传 <code>memory=False</code>，从已保存的文件系统重新启动。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td>实例已设置 <code>idle_timeout</code> 时，显式传入的 <code>timeout</code> 按至少 60 秒计算，须大于该空闲时限。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><code>request_timeout</code> 也用于读取 envd 版本，这一步的超时设置上限为 5 秒。省略或传 0 时取 5 秒。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td>可从 <code>sb.result.sandbox.template_name</code> 读取模板名称。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td>可从 <code>sb.result.sandbox.snapshot_id</code> 读取源快照 ID。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td>暂停后可读取 <code>sb.result.sandbox.pause_mode</code>，<code>full</code> 表示保留内存和文件系统，<code>filesystem</code> 表示只保留文件系统。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td>可从 <code>sb.result.sandbox.resource_tags</code> 读取资源标签，每项含 <code>tag_key</code>、<code>tag_value</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td>可从 <code>sb.result.sandbox.created_at</code>、<code>sb.result.sandbox.updated_at</code> 读取创建和更新时间。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td>可从 <code>sb.result.sandbox</code> 的 <code>timeout</code>、<code>idle_timeout</code>、<code>paused_retention</code> 读取总时长、空闲时限、暂停保留时长，单位均为秒。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td>连接实例时，SDK 可在标准地域地址用同地域的实例域名和令牌自动读取 envd 版本。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td>未取得 envd 版本时，只要已确认实例端口域名，仍可调用 <code>sb.get_host(port)</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><code>sb.result</code> 的 <code>code</code>、<code>message</code>、<code>request_id</code> 均改为必返字符串，<code>request_id</code> 非空。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><code>sb.result.sandbox</code> 的 <code>state</code>、<code>team_id</code>、<code>on_timeout</code>、<code>auto_resume</code> 改为必返。</td></tr>
<tr><td><a href="#sdk-sandbox-connect"><code>client.Sandbox.connect</code></a></td><td><code>sb.result.sandbox.memory_size</code>、<code>sb.result.sandbox.disk_size</code> 可直接返回整 MB 值，preview 仅在原始 MiB 值能精确换算成 32 位整数 MB 时返回。</td></tr>
<tr><td><a href="#sdk-sandbox-constructor"><code>client.Sandbox(connection=...)</code></a></td><td>手动构造时，连接结果必含 Team ID，可直接读取 <code>sb.team_id</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td>可从 <code>info.template_name</code> 读取模板名称。</td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td>可从 <code>info.snapshot_id</code> 读取源快照 ID。</td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td>暂停后可读取 <code>info.pause_mode</code>，<code>full</code> 表示保留内存和文件系统，<code>filesystem</code> 表示只保留文件系统。</td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td>可从 <code>info.resource_tags</code> 读取资源标签，每项含 <code>tag_key</code>、<code>tag_value</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td>可从 <code>info.created_at</code>、<code>info.updated_at</code> 读取创建和更新时间。</td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td>可从 <code>info</code> 的 <code>timeout</code>、<code>idle_timeout</code>、<code>paused_retention</code> 读取总时长、空闲时限、暂停保留时长，单位均为秒。</td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><code>info.api_metadata.envelope_fields</code> 新增必返键 <code>code</code>、<code>message</code> 和 <code>requestId</code>（非空）。</td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><code>info.sandbox_id</code> 的类型标注从 <code>str | UnsetType</code> 收紧为 <code>str</code>，两版成功时均返回该字段。</td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><code>info.team_id</code>、<code>info.on_timeout</code>、<code>info.auto_resume</code> 改为必返。</td></tr>
<tr><td><a href="#sdk-sandbox-get-info"><code>client.Sandbox.get_info</code></a></td><td><code>info.memory_size</code>、<code>info.disk_size</code> 可直接返回整 MB 值，preview 仅在原始 MiB 值能精确换算成 32 位整数 MB 时返回。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td>可用 <code>template_id</code> 按模板 ID 筛选。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td>可用 <code>resource_tags</code> 按资源标签筛选，每项包含 <code>tag_key</code>、<code>tag_value</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><code>state</code> 可按 <code>pausing</code>、<code>resuming</code>、<code>pause_fail</code>、<code>resume_fail</code> 四种状态筛选。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><code>state=[]</code> 从报错改为查询所有状态。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><code>page.max_results</code> 新增为必返字段，表示本次每页最多返回的条数。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td>可从 <code>item.template_name</code> 读取模板名称。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td>可从 <code>item.snapshot_id</code> 读取源快照 ID。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td>暂停后可读取 <code>item.pause_mode</code>，<code>full</code> 表示保留内存和文件系统，<code>filesystem</code> 表示只保留文件系统。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td>可从 <code>item.resource_tags</code> 读取资源标签，每项含 <code>tag_key</code>、<code>tag_value</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td>可从 <code>item.created_at</code>、<code>item.updated_at</code> 读取创建和更新时间。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td>可从 <code>item</code> 的 <code>timeout</code>、<code>idle_timeout</code>、<code>paused_retention</code> 读取总时长、空闲时限、暂停保留时长，单位均为秒。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><code>item.sandbox_id</code> 的类型标注从 <code>str | UnsetType</code> 收紧为 <code>str</code>，两版成功时均返回该字段。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><code>page.code</code>、<code>page.message</code> 从 <code>None</code> 改为必返字符串。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><code>page.request_id</code> 从可能为 <code>None</code> 改为必返的非空字符串。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><code>item.team_id</code>、<code>item.on_timeout</code>、<code>item.auto_resume</code> 改为必返。</td></tr>
<tr><td><a href="#sdk-sandbox-list"><code>client.Sandbox.list</code></a></td><td><code>item.memory_size</code>、<code>item.disk_size</code> 可直接返回整 MB 值，preview 仅在原始 MiB 值能精确换算成 32 位整数 MB 时返回。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>可用 <code>idle_timeout</code> 设置空闲时限（秒），传 <code>None</code> 可清除该设置。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>可用 <code>volume_mounts</code> 追加卷挂载，保留原有项及顺序，在末尾添加含 <code>name</code>、<code>path</code> 的新项。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>同时设置 <code>timeout</code> 和 <code>idle_timeout</code> 时，总时长须大于空闲时限。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>单独更新 <code>timeout</code> 时保留已设置的 <code>idle_timeout</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td><code>network</code> 可与 <code>timeout</code> 等更新项同时传入，传入的网络配置整体替换原有出站配置。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>更新结果新增必返字段 <code>info.sandbox_id</code>、<code>info.team_id</code>、<code>info.state</code>、<code>info.on_timeout</code>、<code>info.auto_resume</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>更新后可从 <code>info.template_id</code> 读取模板 ID。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>更新后可从 <code>info.cpu</code> 读取 vCPU 核数，值可含小数。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>更新后可从 <code>info.memory_size</code>、<code>info.disk_size</code> 读取内存和磁盘容量，单位为 MB。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>更新后可从 <code>info.started_at</code>、<code>info.end_at</code> 读取启动时间和预计到期时间。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>更新后可从 <code>info.metadata</code> 读取用户元数据。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>更新后可从 <code>info.network</code> 读取 <code>allow_public_traffic</code>、<code>mask_request_host</code>、<code>allow_internet_access</code>、<code>allow_out</code>、<code>deny_out</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>可从 <code>info.template_name</code> 读取模板名称。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>可从 <code>info.snapshot_id</code> 读取源快照 ID。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>暂停后可读取 <code>info.pause_mode</code>，<code>full</code> 表示保留内存和文件系统，<code>filesystem</code> 表示只保留文件系统。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>可从 <code>info.resource_tags</code> 读取资源标签，每项含 <code>tag_key</code>、<code>tag_value</code>。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>可从 <code>info.created_at</code>、<code>info.updated_at</code> 读取创建和更新时间。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td>可从 <code>info</code> 的 <code>timeout</code>、<code>idle_timeout</code>、<code>paused_retention</code> 读取总时长、空闲时限、暂停保留时长，单位均为秒。</td></tr>
<tr><td><a href="#sdk-sandbox-update"><code>client.Sandbox.update</code></a></td><td><code>info.api_metadata.envelope_fields</code> 新增必返键 <code>code</code>、<code>message</code> 和 <code>requestId</code>（非空）。</td></tr>
<tr><td><a href="#sdk-sandbox-pause"><code>client.Sandbox.pause</code></a></td><td>模板支持时可传 <code>memory=False</code>，暂停只保留文件系统。</td></tr>
<tr><td><a href="#sdk-sandbox-pause"><code>client.Sandbox.pause</code></a></td><td><code>result</code> 的 <code>code</code>、<code>message</code>、<code>request_id</code> 三个键从可能缺失改为必有，字段值均为字符串。</td></tr>
<tr><td><a href="#sdk-sandbox-kill"><code>client.Sandbox.kill</code></a></td><td><code>result</code> 的 <code>code</code>、<code>message</code>、<code>request_id</code> 三个键从可能缺失改为必有，字段值均为字符串。</td></tr>
<tr><td><a href="#sdk-sandbox-allocate-l4-endpoint"><code>client.Sandbox.allocate_l4_endpoint</code></a></td><td><code>result.api_metadata.envelope_fields</code> 新增必返键 <code>code</code>、<code>message</code> 和 <code>requestId</code>（非空）。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增 <code>client_token</code> 用于创建请求去重，服务支持时有效期为首次受理后 24 小时。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增必返的模板名称 <code>result.template.name</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增所属团队信息，必返 <code>result.template.team_id</code>，可返回 <code>result.template.team_name</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增必返的 <code>result.template.resource_tags</code>，每项含 <code>tag_key</code>、<code>tag_value</code>，无标签时返回 <code>[]</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增必返的 <code>result.template.status</code>，含 <code>state</code>，还可返回 <code>finished_at</code> 和 <code>reason</code>，后者的 <code>message</code>、<code>step</code> 均可缺。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增模板套餐 <code>result.template.qos</code>，普通模板必返 <code>economy</code>、<code>default</code> 或 <code>performance</code>，Layer 模板省略。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增类型 <code>result.template.template_type</code>，普通模板可返回 <code>default</code>，Layer 模板必返 <code>layer</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增可选的资源组 ID <code>result.template.resource_group_id</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增可选的创建时间 <code>result.template.created_time</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增可选的 <code>result.template.runtime_config</code>，可读取 <code>cpu</code>、<code>memory_size</code> 和 <code>disk_size</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td><code>result.template.runtime_config</code> 可返回网络访问设置 <code>allow_internet_access</code>、<code>allowed_vpcs</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td><code>result.template.runtime_config.egress_vpc_config</code> 可返回 <code>vpc_id</code>、<code>v_switch_ids</code>、<code>security_group_id</code> 和 <code>role</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td><code>result.template.runtime_config.log_config</code> 可返回日志项目 <code>project</code> 和日志库 <code>logstore</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>新增可选的 <code>result.template.build_config</code>，可读取镜像 <code>image</code> 和操作系统 <code>os_type</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td><code>result.template.build_config</code> 可返回启动命令 <code>start_command</code> 和就绪检查命令 <code>ready_command</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td><code>result.template.build_config.steps</code> 可返回按顺序排列的构建步骤，每项可含 <code>type</code> 和 <code>args</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td><code>result.template.build_config.install_storage_clients</code> 可返回是否安装存储客户端。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td><code>result.template.build_config.network_config</code> 可返回 <code>vpc_id</code>、<code>v_switch_id</code> 和 <code>security_group_id</code>。</td></tr>
<tr><td><a href="#sdk-template-create"><code>client.Template.create</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td>普通模板新增必返的套餐 <code>result.template.qos</code>，取 <code>economy</code>、<code>default</code> 或 <code>performance</code>。</td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td><code>result.template.team_id</code> 的类型标注收紧为 <code>str</code>，两版成功时都返回团队 ID。</td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td><code>result.template.name</code> 从可缺变为必返。</td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td><code>result.template.resource_tags</code> 从可缺变为必返，无标签时为 <code>[]</code>。</td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td><code>result.template.status</code> 从可缺变为必返，可直接读取 <code>result.template.status.state</code>。</td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td>模板正在更新或更新失败时，<code>result.template.runtime_config</code>、<code>result.template.build_config</code> 可返回该次已接受的配置。</td></tr>
<tr><td><a href="#sdk-template-get-info"><code>client.Template.get_info</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td>普通模板新增必返的套餐 <code>item.qos</code>，取 <code>economy</code>、<code>default</code> 或 <code>performance</code>。</td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td><code>item.team_id</code> 的类型标注收紧为 <code>str</code>，两版成功时都返回团队 ID。</td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td><code>item.name</code> 从可缺变为必返。</td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td><code>item.resource_tags</code> 从可缺变为必返，无标签时为 <code>[]</code>。</td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td><code>item.status</code> 从可缺变为必返，可直接读取 <code>item.status.state</code>。</td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td>模板正在更新或更新失败时，<code>item.runtime_config</code>、<code>item.build_config</code> 可返回该次已接受的配置。</td></tr>
<tr><td><a href="#sdk-template-list"><code>client.Template.list</code></a></td><td><code>item.template_id</code> 优先返回模板 ID，历史模板缺少独立 ID 时返回模板名。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>普通模板修改套餐须单独传 <code>qos</code>，取 <code>economy</code>、<code>default</code> 或 <code>performance</code>，传 <code>None</code> 恢复团队套餐。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>按 <code>template_id</code> 更新只需 <code>sandbox:UpdateTemplate</code> 权限，省去额外的 <code>sandbox:GetTemplate</code> 权限。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>传 <code>runtime_config=None</code> 可恢复整组运行配置的默认值。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>在 <code>runtime_config</code> 中可分别给 <code>cpu</code>、<code>memory_size</code> 或 <code>disk_size</code> 传 <code>None</code>，清除对应设置。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>在 <code>runtime_config</code> 中给 <code>allow_internet_access</code> 传 <code>None</code> 可清除公网访问设置。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>在 <code>runtime_config</code> 中给 <code>allowed_vpcs</code> 传 <code>None</code> 可恢复默认值，传 <code>[]</code> 则清空允许的 VPC 列表。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>runtime_config["egress_vpc_config"]</code> 整项及其 <code>vpc_id</code>、<code>v_switch_ids</code>、<code>security_group_id</code>、<code>role</code> 均可单独传 <code>None</code> 清除。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>runtime_config["log_config"]</code> 整项及其 <code>project</code>、<code>logstore</code> 均可单独传 <code>None</code> 清除。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>传 <code>build_config=None</code> 清除整组构建配置的覆盖值，保留 <code>os_type</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>在 <code>build_config</code> 中可分别给 <code>image</code>、<code>start_command</code> 或 <code>ready_command</code> 传 <code>None</code>，清除对应设置。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>在 <code>build_config</code> 中给 <code>steps</code> 传 <code>None</code> 可清除构建步骤，提供步骤时每项仍须含 <code>type</code> 和 <code>args</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>在 <code>build_config</code> 中给 <code>install_storage_clients</code> 传 <code>None</code> 可清除存储客户端安装设置。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>build_config["network_config"]</code> 整项及其 <code>vpc_id</code>、<code>v_switch_id</code>、<code>security_group_id</code> 均可单独传 <code>None</code> 清除。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>build_config["registry_config"]</code>、其下的 <code>auth_config</code> 及凭据字段 <code>user_name</code>、<code>password</code> 均可单独传 <code>None</code> 清除。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>build_config["registry_config"]["cert_config"]</code> 整项及其 <code>insecure</code> 都可传 <code>None</code> 清除。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>新增必返的模板名称 <code>result.template.name</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>新增所属团队信息，必返 <code>result.template.team_id</code>，可返回 <code>result.template.team_name</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>新增必返的 <code>result.template.resource_tags</code>，每项含 <code>tag_key</code>、<code>tag_value</code>，无标签时返回 <code>[]</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>新增必返的 <code>result.template.status</code>，含 <code>state</code>，还可返回 <code>finished_at</code> 和 <code>reason</code>，后者的 <code>message</code>、<code>step</code> 均可缺。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>新增模板套餐 <code>result.template.qos</code>，普通模板必返 <code>economy</code>、<code>default</code> 或 <code>performance</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>普通模板新增可选的 <code>result.template.template_type</code>，有值时为 <code>default</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>新增可选的资源组 ID <code>result.template.resource_group_id</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>新增可选的创建时间 <code>result.template.created_time</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>新增可选的 <code>result.template.runtime_config</code>，可读取 <code>cpu</code>、<code>memory_size</code> 和 <code>disk_size</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>result.template.runtime_config</code> 可返回最近一次已受理的运行配置。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>result.template.runtime_config</code> 可返回网络访问设置 <code>allow_internet_access</code>、<code>allowed_vpcs</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>result.template.runtime_config.egress_vpc_config</code> 可返回 <code>vpc_id</code>、<code>v_switch_ids</code>、<code>security_group_id</code> 和 <code>role</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>result.template.runtime_config.log_config</code> 可返回日志项目 <code>project</code> 和日志库 <code>logstore</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>新增可选的 <code>result.template.build_config</code>，可读取镜像 <code>image</code> 和操作系统 <code>os_type</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>result.template.build_config</code> 可返回最近一次已受理的构建配置。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>result.template.build_config</code> 可返回启动命令 <code>start_command</code> 和就绪检查命令 <code>ready_command</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>result.template.build_config.steps</code> 可返回按顺序排列的构建步骤，每项可含 <code>type</code> 和 <code>args</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>result.template.build_config.install_storage_clients</code> 可返回是否安装存储客户端。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td><code>result.template.build_config.network_config</code> 可返回 <code>vpc_id</code>、<code>v_switch_id</code> 和 <code>security_group_id</code>。</td></tr>
<tr><td><a href="#sdk-template-update"><code>client.Template.update</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-template-delete"><code>client.Template.delete</code></a></td><td>按 <code>template_id</code> 删除只需 <code>sandbox:DeleteTemplate</code> 权限，省去额外的 <code>sandbox:GetTemplate</code> 权限。</td></tr>
<tr><td><a href="#sdk-template-delete"><code>client.Template.delete</code></a></td><td>成功结果必含 <code>code</code>、<code>message</code>、<code>request_id</code> 三个字典键，值均为字符串。</td></tr>
<tr><td><a href="#sdk-team-create"><code>client.Team.create</code></a></td><td>新增 <code>qos</code>，可指定团队套餐 <code>economy</code>、<code>default</code> 或 <code>performance</code>。</td></tr>
<tr><td><a href="#sdk-team-create"><code>client.Team.create</code></a></td><td><code>result.team.qos</code> 有值时为 <code>economy</code>、<code>default</code> 或 <code>performance</code>。preview 遇到旧套餐值 <code>eco</code>、<code>std</code>、<code>pro</code>、<code>ent</code> 时返回 <code>UNSET</code>。</td></tr>
<tr><td><a href="#sdk-team-create"><code>client.Team.create</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-team-get-info"><code>client.Team.get_info</code></a></td><td><code>result.extra_fields</code> 和 <code>result.team.extra_fields</code> 原来返回 <code>{}</code>，现在可按原字段名分别读取结果和团队对象的额外字段。</td></tr>
<tr><td><a href="#sdk-team-get-info"><code>client.Team.get_info</code></a></td><td><code>result.team.qos</code> 有值时为 <code>economy</code>、<code>default</code> 或 <code>performance</code>。preview 遇到旧套餐值 <code>eco</code>、<code>std</code>、<code>pro</code>、<code>ent</code> 时返回 <code>UNSET</code>。</td></tr>
<tr><td><a href="#sdk-team-get-info"><code>client.Team.get_info</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-team-list"><code>client.Team.list</code></a></td><td>新增 <code>qos</code> 筛选条件，可按 <code>economy</code>、<code>default</code> 或 <code>performance</code> 查询团队。</td></tr>
<tr><td><a href="#sdk-team-list"><code>client.Team.list</code></a></td><td>分页器使用服务返回的 <code>next_token</code> 继续读取，取消 preview 的 10,000 页限制。</td></tr>
<tr><td><a href="#sdk-team-list"><code>client.Team.list</code></a></td><td><code>item.qos</code> 有值时为 <code>economy</code>、<code>default</code> 或 <code>performance</code>。preview 遇到旧套餐值 <code>eco</code>、<code>std</code>、<code>pro</code>、<code>ent</code> 时返回 <code>UNSET</code>。</td></tr>
<tr><td><a href="#sdk-team-update"><code>client.Team.update</code></a></td><td>新增 <code>qos</code>，可将团队套餐改为 <code>economy</code>、<code>default</code> 或 <code>performance</code>。</td></tr>
<tr><td><a href="#sdk-team-update"><code>client.Team.update</code></a></td><td><code>result.team.qos</code> 有值时为 <code>economy</code>、<code>default</code> 或 <code>performance</code>。preview 遇到旧套餐值 <code>eco</code>、<code>std</code>、<code>pro</code>、<code>ent</code> 时返回 <code>UNSET</code>。</td></tr>
<tr><td><a href="#sdk-team-update"><code>client.Team.update</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-team-delete"><code>client.Team.delete</code></a></td><td>成功结果必含 <code>code</code>、<code>message</code>、<code>request_id</code> 三个字典键，值均为字符串。</td></tr>
<tr><td><a href="#sdk-apikey-create"><code>client.ApiKey.create</code></a></td><td><code>result.api_key.team_qos</code> 有值时为 <code>economy</code>、<code>default</code> 或 <code>performance</code>。preview 遇到旧套餐值 <code>eco</code>、<code>std</code>、<code>pro</code>、<code>ent</code> 时返回 <code>UNSET</code>。</td></tr>
<tr><td><a href="#sdk-apikey-create"><code>client.ApiKey.create</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-apikey-get-info"><code>client.ApiKey.get_info</code></a></td><td><code>result.api_key.team_qos</code> 有值时为 <code>economy</code>、<code>default</code> 或 <code>performance</code>。preview 遇到旧套餐值 <code>eco</code>、<code>std</code>、<code>pro</code>、<code>ent</code> 时返回 <code>UNSET</code>。</td></tr>
<tr><td><a href="#sdk-apikey-get-info"><code>client.ApiKey.get_info</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-apikey-list"><code>client.ApiKey.list</code></a></td><td><code>max_results</code> 可传的值从 1–100 放宽到有符号 32 位整数，服务决定实际返回数量。</td></tr>
<tr><td><a href="#sdk-apikey-list"><code>client.ApiKey.list</code></a></td><td>分页器使用服务返回的 <code>next_token</code> 继续读取，取消 preview 的 10,000 页限制。</td></tr>
<tr><td><a href="#sdk-apikey-list"><code>client.ApiKey.list</code></a></td><td><code>item.team_qos</code> 有值时为 <code>economy</code>、<code>default</code> 或 <code>performance</code>。preview 遇到旧套餐值 <code>eco</code>、<code>std</code>、<code>pro</code>、<code>ent</code> 时返回 <code>UNSET</code>。</td></tr>
<tr><td><a href="#sdk-apikey-update"><code>client.ApiKey.update</code></a></td><td>按 <code>api_key_id</code> 操作只需 <code>sandbox:UpdateApiKey</code> 权限，省去额外的 <code>sandbox:DescribeApiKey</code> 权限。</td></tr>
<tr><td><a href="#sdk-apikey-update"><code>client.ApiKey.update</code></a></td><td><code>result.api_key.team_qos</code> 有值时为 <code>economy</code>、<code>default</code> 或 <code>performance</code>。preview 遇到旧套餐值 <code>eco</code>、<code>std</code>、<code>pro</code>、<code>ent</code> 时返回 <code>UNSET</code>。</td></tr>
<tr><td><a href="#sdk-apikey-update"><code>client.ApiKey.update</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-apikey-reset"><code>client.ApiKey.reset</code></a></td><td>按 <code>api_key_id</code> 操作只需 <code>sandbox:ResetApiKey</code> 权限，省去额外的 <code>sandbox:DescribeApiKey</code> 权限。</td></tr>
<tr><td><a href="#sdk-apikey-reset"><code>client.ApiKey.reset</code></a></td><td><code>result.api_key.team_qos</code> 有值时为 <code>economy</code>、<code>default</code> 或 <code>performance</code>。preview 遇到旧套餐值 <code>eco</code>、<code>std</code>、<code>pro</code>、<code>ent</code> 时返回 <code>UNSET</code>。</td></tr>
<tr><td><a href="#sdk-apikey-reset"><code>client.ApiKey.reset</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-apikey-delete"><code>client.ApiKey.delete</code></a></td><td>按 <code>api_key_id</code> 操作只需 <code>sandbox:DeleteApiKey</code> 权限，省去额外的 <code>sandbox:DescribeApiKey</code> 权限。</td></tr>
<tr><td><a href="#sdk-apikey-delete"><code>client.ApiKey.delete</code></a></td><td>成功结果必含 <code>code</code>、<code>message</code>、<code>request_id</code> 三个字典键，值均为字符串。</td></tr>
<tr><td><a href="#sdk-quota-get-info"><code>client.Quota.get_info</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-quota-update"><code>client.Quota.update</code></a></td><td><code>memory_size</code> 大于零时，原来须为 1024 MB 的倍数，现可取 1 至 2,147,483,647 MB 之间的任一整数。</td></tr>
<tr><td><a href="#sdk-quota-update"><code>client.Quota.update</code></a></td><td>成功结果必含已用配额 <code>result.usage</code>。</td></tr>
<tr><td><a href="#sdk-quota-update"><code>client.Quota.update</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-quota-delete"><code>client.Quota.delete</code></a></td><td>成功结果必含 <code>code</code>、<code>message</code>、<code>request_id</code> 三个字典键，值均为字符串。</td></tr>
<tr><td><a href="#sdk-volume-create"><code>client.Volume.create</code></a></td><td>返回 <code>result.volume.oss_volume_config</code> 时，必含 <code>endpoint</code>。</td></tr>
<tr><td><a href="#sdk-volume-create"><code>client.Volume.create</code></a></td><td>返回 <code>result.volume.agentic_bucket_volume_config</code> 时，必含 <code>agentic_bucket</code>、<code>bucket_name</code>、<code>endpoint</code>。</td></tr>
<tr><td><a href="#sdk-volume-create"><code>client.Volume.create</code></a></td><td>返回 <code>result.volume.juice_fs_volume_config</code> 时，必含 <code>name</code>、<code>base_url</code>。</td></tr>
<tr><td><a href="#sdk-volume-create"><code>client.Volume.create</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-volume-get-info"><code>client.Volume.get_info</code></a></td><td>返回 <code>result.volume.oss_volume_config</code> 时，必含 <code>endpoint</code>。</td></tr>
<tr><td><a href="#sdk-volume-get-info"><code>client.Volume.get_info</code></a></td><td>返回 <code>result.volume.agentic_bucket_volume_config</code> 时，必含 <code>agentic_bucket</code>、<code>bucket_name</code>、<code>endpoint</code>。</td></tr>
<tr><td><a href="#sdk-volume-get-info"><code>client.Volume.get_info</code></a></td><td>返回 <code>result.volume.juice_fs_volume_config</code> 时，必含 <code>name</code>、<code>base_url</code>。</td></tr>
<tr><td><a href="#sdk-volume-get-info"><code>client.Volume.get_info</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-volume-list"><code>client.Volume.list</code></a></td><td>返回 <code>item.oss_volume_config</code> 时，必含 <code>endpoint</code>。</td></tr>
<tr><td><a href="#sdk-volume-list"><code>client.Volume.list</code></a></td><td>返回 <code>item.agentic_bucket_volume_config</code> 时，必含 <code>agentic_bucket</code>、<code>bucket_name</code>、<code>endpoint</code>。</td></tr>
<tr><td><a href="#sdk-volume-list"><code>client.Volume.list</code></a></td><td>返回 <code>item.juice_fs_volume_config</code> 时，必含 <code>name</code>、<code>base_url</code>。</td></tr>
<tr><td><a href="#sdk-volume-update"><code>client.Volume.update</code></a></td><td>修改 <code>role</code> 时可省略 <code>vpc_config</code>。</td></tr>
<tr><td><a href="#sdk-volume-update"><code>client.Volume.update</code></a></td><td>传 <code>role=None</code> 可清除角色。</td></tr>
<tr><td><a href="#sdk-volume-update"><code>client.Volume.update</code></a></td><td>可单独整体替换 <code>vpc_config</code>，需传入 <code>vpc_id</code>、<code>security_group_id</code> 和至少含一项的 <code>v_switch_ids</code>。</td></tr>
<tr><td><a href="#sdk-volume-update"><code>client.Volume.update</code></a></td><td>传 <code>vpc_config=None</code> 可清除 VPC 配置。</td></tr>
<tr><td><a href="#sdk-volume-update"><code>client.Volume.update</code></a></td><td>返回 <code>result.volume.oss_volume_config</code> 时，必含 <code>endpoint</code>。</td></tr>
<tr><td><a href="#sdk-volume-update"><code>client.Volume.update</code></a></td><td>返回 <code>result.volume.agentic_bucket_volume_config</code> 时，必含 <code>agentic_bucket</code>、<code>bucket_name</code>、<code>endpoint</code>。</td></tr>
<tr><td><a href="#sdk-volume-update"><code>client.Volume.update</code></a></td><td>返回 <code>result.volume.juice_fs_volume_config</code> 时，必含 <code>name</code>、<code>base_url</code>。</td></tr>
<tr><td><a href="#sdk-volume-update"><code>client.Volume.update</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-volume-delete"><code>client.Volume.delete</code></a></td><td>成功结果必含 <code>code</code>、<code>message</code>、<code>request_id</code> 三个字典键，值均为字符串。</td></tr>
<tr><td><a href="#sdk-snapshot-create"><code>client.Snapshot.create</code></a></td><td>服务支持为单个快照指定保留时长时，可传 <code>snapshot_retention</code> 设置秒数。</td></tr>
<tr><td><a href="#sdk-snapshot-create"><code>client.Snapshot.create</code></a></td><td>新增 <code>client_token</code>，服务支持时可在 24 小时内对同一账号和 Team 下标识、参数均相同的创建请求去重。</td></tr>
<tr><td><a href="#sdk-snapshot-create"><code>client.Snapshot.create</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-snapshot-get-info"><code>client.Snapshot.get_info</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-snapshot-list"><code>client.Snapshot.list</code></a></td><td><code>max_results</code> 仍接受 32 位整数。preview 每页最多 100 项，0.0.1 未指定每页上限。</td></tr>
<tr><td><a href="#sdk-snapshot-delete"><code>client.Snapshot.delete</code></a></td><td>成功结果必含 <code>code</code>、<code>message</code>、<code>request_id</code> 三个字典键，值均为字符串。</td></tr>
<tr><td><a href="#sdk-templatecache-create"><code>client.TemplateCache.create</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-templatecache-get-info"><code>client.TemplateCache.get_info</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-templatecache-list"><code>client.TemplateCache.list</code></a></td><td><code>max_results</code> 仍接受 32 位整数。preview 每页最多 100 项，0.0.1 未指定每页上限。</td></tr>
<tr><td><a href="#sdk-templatecache-delete"><code>client.TemplateCache.delete</code></a></td><td>成功结果必含 <code>code</code>、<code>message</code>、<code>request_id</code> 三个字典键，值均为字符串。</td></tr>
<tr><td><a href="#sdk-warmpool-create"><code>client.WarmPool.create</code></a></td><td>0.0.1 明确 <code>result.warm_pool</code> 可含 <code>source_unavailable</code>、<code>target_capacity</code>、<code>ready</code>、<code>preparing</code>、<code>releasing</code>、<code>capacity_observed_time</code>、<code>current_error</code>。preview 收到这些字段时也可读取。</td></tr>
<tr><td><a href="#sdk-warmpool-create"><code>client.WarmPool.create</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-warmpool-get-info"><code>client.WarmPool.get_info</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-warmpool-update"><code>client.WarmPool.update</code></a></td><td>0.0.1 明确 <code>result.warm_pool</code> 可含 <code>source_unavailable</code>、<code>target_capacity</code>、<code>ready</code>、<code>preparing</code>、<code>releasing</code>、<code>capacity_observed_time</code>、<code>current_error</code>。preview 收到这些字段时也可读取。</td></tr>
<tr><td><a href="#sdk-warmpool-update"><code>client.WarmPool.update</code></a></td><td>成功时必返 <code>result.code</code>、<code>result.message</code>、<code>result.request_id</code>，三项均为字符串。</td></tr>
<tr><td><a href="#sdk-warmpool-delete"><code>client.WarmPool.delete</code></a></td><td>成功结果必含 <code>code</code>、<code>message</code>、<code>request_id</code> 三个字典键，值均为字符串。</td></tr>
</tbody>
</table>

## 逐方法入参和出参

“新增”也包括 preview 已有、到 0.0.1 才能使用的参数。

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
  - **`CloudResponseContractError.sandbox_id`（原可缺，`str`）preview 的创建回执有可核对的实例 ID、但其他字段无效时，异常可携带该 ID。0.0.1 的此异常不提供该属性。**
  - **`sb.result.sandbox.extra_fields["alias"]`（原可缺，`str | int | None`）模板别名。**
  - **`sb.result.sandbox.extra_fields["clientID"]`（原可缺，`str | int | None`）客户端 ID。**
  - **`sb.result.sandbox.extra_fields["envdVersion"]`（原必返，非空 `str`）实例内的 envd 版本。**
  - **`sb.result.sandbox.extra_fields["memoryMB"]`（原可缺，`int | None`）原始内存容量，单位为 MiB。**
  - **`sb.result.sandbox.extra_fields["diskSizeMB"]`（原可缺，`int | None`）原始磁盘容量，单位为 MiB。**
- 调整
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
  - **`sb.result.sandbox.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**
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
  - `template_id`（选填，非空 `str`）按模板 ID 筛选。
  - `resource_tags`（选填，`list[dict]`）按资源标签筛选。
    - `tag_key`（每项必填，`str`）标签键，至少 1 个字符。
    - `tag_value`（每项必填，`str`）标签值，可为空字符串。
- 调整
  - `state`（选填，`list[str]`）在 `running`、`paused`、`snapshotting`、`snapshot_failed`、`terminated` 外，新增 `pausing`、`resuming`、`pause_fail`、`resume_fail`。省略时，两版均包含仍可见的 `terminated` 记录。空列表 `[]` 在 preview 会报错，在 0.0.1 表示不限状态。
  - **`next_token`（选填，非空 `str` 或 `None`）0.0.1 不保证能续用 preview 的分页游标。**

出参

- 新增
  - `page.max_results`（必返，`int`）本次分页采用的每页上限，1–100，默认 20。
  - `item.template_name`（可缺，`str`）模板名称。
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
  - **`item.extra_fields["alias"]`（原可缺，`str | int | None`）模板别名。**
  - **`item.extra_fields["clientID"]`（原可缺，`str | int | None`）客户端 ID。**
  - **`item.extra_fields["envdVersion"]`（原可缺，`str | int | None`）实例内的 envd 版本。**
  - **`item.extra_fields["memoryMB"]`（原可缺，`int | None`）原始内存容量，单位为 MiB。**
  - **`item.extra_fields["diskSizeMB"]`（原可缺，`int | None`）原始磁盘容量，单位为 MiB。**
- 调整
  - `item.sandbox_id`（必返，`str`）两版成功时均返回实例 ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `page.code`　`None` → `str`（必返）。
  - `page.message`　`None` → `str`（必返）。
  - `page.request_id`　`str | None` → 非空 `str`（必返）。
  - **`item.state`（必返，`str`）原先返回 `running` 或 `paused` 的过渡和失败状态，现在可返回 `pausing`、`resuming`、`pause_fail`、`resume_fail`。** SDK 也可返回后续新增的状态字符串。
  - `item.team_id`（必返，`str`）所属 Team ID。preview 可能缺失。
  - `item.on_timeout`（必返，`str`）preview 可能缺失。**除 `kill`、`pause` 外，还可返回 `pause_filesystem`。**
  - `item.auto_resume`（必返，`bool`）是否允许流量自动恢复完整暂停的实例。preview 可能缺失。
  - **`item.template_id`（可缺，`str`）preview 可能返回模板名，0.0.1 返回模板 ID。**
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

出参

- 新增
  - `result.template.name`（必返，`str`）模板名称。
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
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-template-get-info" name="sdk-template-get-info"></a><code>client.Template.get_info</code><br>【可能不兼容变更】</td>
<td>

出参

- 新增
  - `result.template.qos`（普通模板必返，`str`）套餐，取 `economy`、`default` 或 `performance`。
- 调整
  - `result.template.team_id`（必返，`str`）两版成功时均返回Team ID。0.0.1 的类型标注从 `str | UnsetType` 收紧为 `str`。
  - `result.template.template_id`（必返，`str`）preview 成功时与入参 `template_id` 相同。**0.0.1 在历史模板缺少不透明 ID 时返回模板名。**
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

- 调整
  - **`next_token`（选填，`str | None`）两版的分页游标不保证通用。**

出参

- 新增
  - `item.qos`（普通模板必返，`str`）套餐，取 `economy`、`default` 或 `performance`。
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
- 调整
  - `template_id`（必填，`str`）preview 需要 `sandbox:GetTemplate` 和 `sandbox:UpdateTemplate`。0.0.1 只需后者。 **更新 Layer 模板时，异常由 `PreviewUnsupportedError` 改为 `CloudApiError`。**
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
  - `result.template.name`（必返，`str`）模板名称。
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
  - `result.template.template_id`（必返，`str`）preview 成功时与入参 `template_id` 相同。**0.0.1 在历史模板缺少不透明 ID 时返回模板名。**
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
  - `template_id`（必填，`str`）preview 需要 `sandbox:GetTemplate` 和 `sandbox:DeleteTemplate`。0.0.1 只需后者。

出参

- 调整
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

- 新增
  - `qos`（选填，`str`）团队套餐，取 `economy`、`default` 或 `performance`。

出参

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
- 调整
  - `next_token`（选填，`str | None`）**升级后须使用本版返回的游标。** preview 最多支持 10,000 页。

出参

- 删除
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

出参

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
  - `max_results`（选填，`int`）preview 每页最多 100 项。两版 SDK 都接受 32 位整数。0.0.1 未明确每页上限。

出参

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
<tr>
<td valign="top"><a id="sdk-templatecache-create" name="sdk-templatecache-create"></a><code>client.TemplateCache.create</code><br>【可能不兼容变更】</td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-templatecache-get-info" name="sdk-templatecache-get-info"></a><code>client.TemplateCache.get_info</code><br>【可能不兼容变更】</td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-templatecache-list" name="sdk-templatecache-list"></a><code>client.TemplateCache.list</code><br>【可能不兼容变更】</td>
<td>

入参

- 调整
  - `max_results`（选填，`int`）preview 每页最多 100 项。两版 SDK 都接受 32 位整数。0.0.1 未明确每页上限。

出参

- 调整
  - `page.code`（`str | None`，缺省为 `None`）preview 有值时只接受 `"200"`。**0.0.1 不限定成功业务码的具体字符串。**
  - **`item.team_id`（`str`）必返 → 可缺。**

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-templatecache-delete" name="sdk-templatecache-delete"></a><code>client.TemplateCache.delete</code><br>【可能不兼容变更】</td>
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
<td valign="top"><a id="sdk-warmpool-create" name="sdk-warmpool-create"></a><code>client.WarmPool.create</code></td>
<td>

出参

- 调整
  - `result.warm_pool`（`WarmPoolInfo`）0.0.1 的返回值可包含以下七项容量与状态信息，均可省略。preview 收到这些字段时也会返回。
    - `source_unavailable`（`bool`）关联模板的来源是否不可用。
    - `target_capacity`（`int`）目标实例数。
    - `ready`（`int | None`）已就绪实例数。
    - `preparing`（`int | None`）准备中的实例数。
    - `releasing`（`int | None`）释放中的实例数。
    - `capacity_observed_time`（`str | None`）最近一次获取容量数据的时间。
    - `current_error`（`str | None`）当前错误信息。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-warmpool-get-info" name="sdk-warmpool-get-info"></a><code>client.WarmPool.get_info</code></td>
<td>

出参

- 调整
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-warmpool-list" name="sdk-warmpool-list"></a><code>client.WarmPool.list</code><br>【可能不兼容变更】</td>
<td>

出参

- 调整
  - **`item.team_id`（`str`）必返 → 可缺。**
  - `page.next_token`（`str | None`）preview 末页可以省略该字段，属性值为 `UNSET`。**0.0.1 的末页用 `None` 表示。** 分页器自身的 `pages.has_next` 在两版的末页均为 `False`。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-warmpool-update" name="sdk-warmpool-update"></a><code>client.WarmPool.update</code></td>
<td>

出参

- 调整
  - `result.warm_pool`（`WarmPoolInfo`）0.0.1 的返回值可包含以下七项容量与状态信息，均可省略。preview 收到这些字段时也会返回。
    - `source_unavailable`（`bool`）关联模板的来源是否不可用。
    - `target_capacity`（`int`）目标实例数。
    - `ready`（`int | None`）已就绪实例数。
    - `preparing`（`int | None`）准备中的实例数。
    - `releasing`（`int | None`）释放中的实例数。
    - `capacity_observed_time`（`str | None`）最近一次获取容量数据的时间。
    - `current_error`（`str | None`）当前错误信息。
  - `result.code`　`str | None` → `str`（必返）。
  - `result.message`　`str | None` → `str`（必返）。
  - `result.request_id`　`str | None` → `str`（必返）。

</td>
</tr>
<tr>
<td valign="top"><a id="sdk-warmpool-delete" name="sdk-warmpool-delete"></a><code>client.WarmPool.delete</code><br>【可能不兼容变更】</td>
<td>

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
