# 从 0.0.1-preview 迁移到 0.0.1

以下比较接受 `client.Team.create(name=...)` 的 preview 和 `0.0.1` 候选版。如果 `help(client.Team.create)` 显示 `team_name`，你安装的是早期版本。候选版需要所选地域支持，遇到 `InvalidVersion` 时请先确认地域可用性。[0.0.1 候选版安装说明](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/fba21712dee3ff4bd82a7ebd134a41721f4a3e0a/README.md#从候选源码安装)

| Python 方法 | 从 preview 升级后的使用差异 |
| --- | --- |
| `AgentSandbox(...)` | **显式传 Team API Key** 的用户要删除 `api_key` 和 `api_key_team_id`，保留原先传给 `Sandbox.create` 等方法的 `team_id`。已有 RAM 凭据可沿用，原先只有 Key 时需配置默认凭据链或传入 `credential=...`。<br>**只用 RAM** 的用户可以沿用 `AgentSandbox(endpoint=...)` 或 `AgentSandbox(endpoint=..., credential=...)`。`0.0.1` 直接用该身份管理实例。如果原来只有查 Key 的权限，须补上目标 Team 中实际用到的 Sandbox 权限，例如创建或查询实例。两种情况下，若传过 `create_api_key_if_missing` 或 `sandbox_endpoint`，即使值为 `False` 或 `None` 也要删除。`endpoint` 继续使用地域服务地址。<br>在 **preview** 中，首次用 RAM 管理某个 Team 的实例时，SDK 用 `sandbox:ListApiKeys` 查找已启用且未过期的 Key。只有一把且能通过 `sandbox:DescribeApiKey` 读到明文时，才会自动复用。存在多把或只读到掩码时，需显式提供 Key。没有有效 Key 时，仅当设置了 `create_api_key_if_missing=True` 且有 `sandbox:CreateApiKey` 权限，SDK 才会签发新的长期 Team Key。 |
| `client.Sandbox.create` | preview 只能用 `template_id` 创建，可配置 `timeout`、`env_vars`、`metadata` 和部分 `network` 选项。`0.0.1` 可在 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 中选一个来源，也可设置空闲超时、到期动作、IAM、VPC、卷和 Layer 挂载、标签或自定义 `sandbox_id`。<br>同一次创建重试可复用 `client_token`，去重需要地域服务支持。若代码检查 `sb.result.api_metadata.status_code`，成功创建在 preview 返回 `201`，在 `0.0.1` 为 `200`。 |
| `client.Sandbox(...)` | preview 在标准地域取得完整连接信息后，可直接用创建或重连返回的 `sb` 运行命令、读写文件。`0.0.1` 需先用同一实例绑定数据连接，例如 `data = client.Sandbox(connection=sb.result, envd_version=version, envd_url=url)`。生成供外部客户端使用的文件链接时，还需传入该实例的 `envd_direct_url`。 |
| `client.Sandbox.list` | preview 按 `template_id` 或 `resource_tags` 筛选会抛出 `PreviewUnsupportedError`。`0.0.1` 可使用这两个筛选条件，`state` 还可指定 `pausing`、`resuming`、`pause_fail`、`resume_fail`。升级后从第一页取新游标。若代码读取 `pages.last_result.max_results`，preview 可能为 `UNSET`（该次未返回），`0.0.1` 的成功页包含该值。 |
| `client.Sandbox.get_info` | preview 的 `running` 可能包括恢复中的实例，`paused` 可能包括正在暂停、暂停失败或恢复失败的实例。`0.0.1` 可分别返回这些状态。终止后 preview 查询详情返回 `404`，`0.0.1` 在记录仍可见时可返回 `info.state == "terminated"`。<br>preview 的 `info.team_id` 可能为 `UNSET`，`0.0.1` 成功查询时包含 Team ID。容量不能精确换成整数 MB 时，preview 的 `info.memory_size` 或 `info.disk_size` 为 `UNSET`，原值可从 `info.extra_fields` 的 `memoryMB` 或 `diskSizeMB` 读取，单位为 MiB。 |
| `client.Sandbox.update` | preview 每次只能更新 `timeout` 或 `network`。成功后 `result.state` 仍可能是 `UNSET`，要读当前状态可调用 `sb.get_info()`。`0.0.1` 可在一次调用中设置 `timeout`、`idle_timeout`、`network` 和 `volume_mounts`，成功后可读 `result.state`。追加卷时按原顺序带上已有挂载。`0.0.1` 可更新新版创建的运行中实例，用 preview 创建的实例无法继续用此方法更新。<br>创建或更新 `network` 时，preview 的单条规则 `transform` 只接受 `headers`。`0.0.1` 还接受 `header_value_replacements` 和 `tls_skip_verify`，后者要求规则指定 HTTPS 目标端口。 |
| `client.Sandbox.pause` | preview 的 `memory` 可省略或传 `True`。`0.0.1` 在实例支持时可传 `memory=False`，只保留文件系统，之后用 `connect` 冷启动。preview 成功暂停时 `result.code`、`result.message` 可为 `UNSET`，`0.0.1` 的成功结果提供这两个字段。 |
| `client.Sandbox.connect` | preview 拒绝 `memory=False`。`0.0.1` 可用它从磁盘冷启动，也可重连有权限访问的 preview 实例。重连后用本次的 `sb.result` 重新绑定数据连接。<br>preview 的连接结果可能省略 `sb.result.sandbox.team_id`，其中 `template_id` 也可能返回 `"base"` 等名称。`0.0.1` 成功创建或重连时须返回匹配的 Team ID。 |
| `client.Sandbox.kill` | preview 成功删除后，`result.code`、`result.message`、`result.request_id` 可能为 `UNSET`。`0.0.1` 的成功结果包含这三个字段。 |
| `client.Sandbox.allocate_l4_endpoint` | preview 抛出 `PreviewUnsupportedError`。`0.0.1` 可为创建时已配置入站端口转发 VPC 的运行中实例分配 TCP 端点，用 `result.host`、`result.port` 读取地址。 |
| `client.Template.create` | preview 不能用 SDK 创建云模板。`0.0.1` 可在 Team 中创建二代普通模板或 Layer 模板。从 `result.template.template_id` 取 ID，再查询构建状态。 |
| `client.Template.list` | preview 在首次调用 `pages.next_items()` 时抛出 `PreviewUnsupportedError`。`0.0.1` 可分页读取有权限查看的二代普通模板和 Layer 模板。 |
| `client.Template.get_info` | preview 抛出 `PreviewUnsupportedError`。`0.0.1` 可读取二代普通模板或 Layer 模板的详情，用 `result.template.status` 查看构建状态。 |
| `client.Template.update` | preview 抛出 `PreviewUnsupportedError`。`0.0.1` 可更新二代普通模板。需要重新构建时，新实例在构建成功后使用新配置。 |
| `client.Template.delete` | preview 抛出 `PreviewUnsupportedError`。`0.0.1` 可按 `team_id` 和 `template_id` 删除二代普通模板或 Layer 模板。一代普通模板不在此方法的范围内。 |
| `client.Team.create` | preview 不能显式指定 `qos`。`0.0.1` 创建团队时可传 `qos="economy"`、`"default"` 或 `"performance"`。 |
| `client.Team.update` | preview 不能通过 `qos` 修改套餐。`0.0.1` 可用 `qos` 更新已有团队的套餐。 |
| `client.Team.list` | preview 不能按 `qos` 筛选，`0.0.1` 可传 `qos` 筛选团队。preview 最多可读到第 10,000 页。升级后从第一页取新游标。如原先按页码和总数翻页，可改读 `pages.has_next`。 |
| `client.Team.get_info` | preview 遇到无法对应的旧套餐时，`result.team.qos` 为 `UNSET`。`0.0.1` 返回团队套餐时，可直接读取 `result.team.qos`，例如 `"performance"`。 |
| `client.ApiKey.list` | preview 的 `max_results` 每页限 1 至 100，最多可读到第 10,000 页。`0.0.1` 使用新的分页游标。升级时省略 `next_token`，从第一页取得新游标。 |
| `client.ApiKey.update` | preview 除更新权限外还需有权读取这把 Key 的详情。`0.0.1` 按所属 Team 的更新权限操作。 |
| `client.ApiKey.reset` | preview 轮换 Key 还需要读取该 Key 详情的权限。`0.0.1` 按所属 Team 的轮换权限操作。 |
| `client.ApiKey.delete` | preview 删除 Key 还需要读取该 Key 详情的权限。`0.0.1` 按所属 Team 的删除权限操作。 |
| `client.Quota.update` | preview 设置正数 `memory_size` 时只能传 1024 MB 的整数倍，更新后 `result.usage` 可能为 `UNSET`。`0.0.1` 按整数 MB 设置，例如 `memory_size=1536`，成功结果同时提供 `result.quota` 和 `result.usage`。 |
| `client.Volume.create` | 若程序检查 `result.api_metadata.status_code`，preview 创建成功可返回 `201`，`0.0.1` 的成功状态码为 `200`。 |
| `client.Volume.update` | preview 修改挂载身份和网络时须一起提供 `role`、`vpc_config`。`0.0.1` 可单独更新其中一项，也可显式传 `None` 清除该项。 |
| `client.Snapshot.create` | preview 可为符合条件的 preview 实例创建快照，成功可返回 `201`，不能传 `client_token` 或 `snapshot_retention`。`0.0.1` 可为新版创建的实例制作快照，升级前用 preview 创建的实例不能作为快照源。成功状态码为 `200`。可传 `client_token` 和以秒计的 `snapshot_retention`，去重与保留期需要地域服务支持。 |
| `client.WarmPool.list` | 读取末页后，preview 的 `pages.last_result.next_token` 可能是 `UNSET`，`0.0.1` 末页返回 `None`。需要判断是否继续取页时可使用 `pages.has_next`。 |
