# 从 0.0.1-preview 迁移到 0.0.1

以下比较接受 `client.Team.create(name=...)` 的 preview 和 `0.0.1` 候选版。如果 `help(client.Team.create)` 显示 `team_name`，你安装的是早期版本。候选版需要所选地域支持，遇到 `InvalidVersion` 时请先确认地域可用性。[0.0.1 候选版安装说明](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/fba21712dee3ff4bd82a7ebd134a41721f4a3e0a/README.md#从候选源码安装)

**兼容扩展**表示已有方法增加可选用法。**新增支持**表示 preview 中调用会被拒绝、升级后可以使用的能力。**不兼容**标出需要修改的旧代码或不再适用的资源。**返回变化**和**权限放宽**分别说明要核对的返回值和授权。

| Python 方法 | 从 preview 升级后的使用差异 |
| --- | --- |
| `AgentSandbox(...)` | **不兼容（显式传 Team API Key）**　升级时要删除 `api_key` 和 `api_key_team_id`，保留原先传给 `Sandbox.create` 等方法的 `team_id`。已有 RAM 凭据可沿用，原先只有 Key 时需配置默认凭据链或传入 `credential=...`。<br>**只用 RAM** 时可以沿用 `AgentSandbox(endpoint=...)` 或 `AgentSandbox(endpoint=..., credential=...)`。`0.0.1` 直接用该身份管理实例。如果原来只有查 Key 的权限，须补上目标 Team 中实际用到的 Sandbox 权限，例如创建或查询实例。两种情况下，若传过 `create_api_key_if_missing` 或 `sandbox_endpoint`，即使值为 `False` 或 `None` 也要删除。`endpoint` 继续使用地域服务地址。<br>在 **preview** 中，首次用 RAM 管理某个 Team 的实例时，SDK 用 `sandbox:ListApiKeys` 查找已启用且未过期的 Key。只有一把且能通过 `sandbox:DescribeApiKey` 读到明文时，才会自动复用。存在多把或只读到掩码时，需显式提供 Key。没有有效 Key 时，仅当设置了 `create_api_key_if_missing=True` 且有 `sandbox:CreateApiKey` 权限，SDK 才会签发新的长期 Team Key。 |
| `client.Sandbox.create` | **兼容扩展**　传真实 `template_id` 的旧写法可以沿用，包括 `timeout`、`env_vars`、`metadata` 和 preview 已支持的 `network` 选项。新版还接受 `template_name`、`snapshot_id`、`snapshot_name`，每次只选一个来源。可以指定空闲超时、到期动作、IAM、VPC、卷和 Layer 挂载、资源标签或自定义 `sandbox_id`。这两版的 Python 签名都有这些参数，preview 会在提交前拒绝扩展项。<br>**不兼容（把名称当 ID，或只认 `201`）**　若旧代码用 `template_id="base"` 指代模板名，升级时应改传真实模板 ID，或确认目标 Team 有同名模板后使用 `template_name="base"`。创建成功时 preview 返回 `201`，新版约定为 `200`。方法正常返回后可直接取 `sb.sandbox_id`。[创建实例示例](#创建实例示例) |
| `client.Sandbox(...)` | **不兼容（创建或重连后直接操作实例内的数据）**　preview 在标准地域取得完整连接信息后，可直接调用 `sb.commands`、`sb.files` 或 `sb.pty`。`0.0.1` 需先用同一实例的实际 envd 版本和可信地址绑定，例如 `data = client.Sandbox(connection=sb.result, envd_version=version, envd_url=url)`，再调用 `data.commands` 等方法。生成给外部客户端的文件链接时还需该实例的 `envd_direct_url`。 |
| `client.Sandbox.list` | **兼容扩展**　`0.0.1` 可按 `template_id`、`resource_tags` 筛选，`state` 还可指定 `pausing`、`resuming`、`pause_fail` 或 `resume_fail`。<br>**不兼容（保存过旧游标）**　升级后省略 `next_token`，从第一页重新取游标。**返回变化**　preview 的 `pages.last_result.max_results` 可能为 `UNSET`，新版成功页包含该值。 |
| `client.Sandbox.get_info` | **不兼容（只用 `404` 判断终止，或依赖固定的详情状态集合）**　preview 把恢复中合并为 `running`，把暂停中或暂停、恢复失败合并为 `paused`。`0.0.1` 会区分这些状态。preview 对终止实例返回 `404`，新版还可能成功返回 `info.state == "terminated"`。处理终止时要覆盖仍可见的记录，已清除或不可见的实例仍可返回 `404`。<br>**返回变化**　preview 的 `info.team_id` 可能为 `UNSET`，新版成功查询时包含 Team ID。preview 不能把容量精确换成整数 MB 时，`info.memory_size` 或 `info.disk_size` 为 `UNSET`，原值在 `info.extra_fields` 的 `memoryMB` 或 `diskSizeMB` 中，单位为 MiB。 |
| `client.Sandbox.update` | **兼容扩展**　preview 每次只能改 `timeout` 或 `network`。新版可一次更新多项，也可改 `idle_timeout` 或追加 `volume_mounts`。追加卷时按原顺序带上已有挂载。创建或更新 `network` 时，preview 的规则 `transform` 只接受 `headers`，新版还接受 `header_value_replacements` 和 `tls_skip_verify`，后者要求规则指定 HTTPS 目标端口。<br>**不兼容（旧实例或固定成功码）**　新版只能更新由新版控制接口创建的运行中实例。preview 成功更新返回 `204`，`result.state` 可能为 `UNSET`，需用 `sb.get_info()` 查询。新版成功返回 `200` 并提供 `result.state`。 |
| `client.Sandbox.pause` | **兼容扩展**　preview 可省略 `memory` 或传 `True`。新版在实例支持时可传 `memory=False`，只保留文件系统，之后用 `connect` 冷启动。<br>**返回变化**　preview 成功暂停返回 `204`，`result.code`、`result.message` 可能为 `UNSET`。新版成功返回 `200` 并提供这两个字段。只认 `204` 的判断需要调整。 |
| `client.Sandbox.connect` | **兼容扩展**　新版可用 `memory=False` 从磁盘冷启动，仍可重连有权限访问的 preview 实例。<br>**不兼容（重连后继续读写文件等）**　升级后要用本次的 `sb.result` 重新绑定数据连接。**返回变化**　preview 的 `sb.result.sandbox.team_id` 可能为 `UNSET`，`template_id` 也可能返回 `"base"` 等名称。新版成功创建或重连时须返回匹配的 Team ID。preview 接受 `200` 或 `201` 的成功重连回执，新版约定为 `200`。 |
| `client.Sandbox.kill` | **返回变化**　preview 成功删除返回 `204`，`result.code`、`result.message`、`result.request_id` 可能为 `UNSET`。新版成功返回 `200` 并提供这三个字段。只认 `204` 的判断需要调整。 |
| `client.Sandbox.allocate_l4_endpoint` | **新增支持**　preview 抛出 `PreviewUnsupportedError`。`0.0.1` 可为创建时已配置入站端口转发 VPC 的运行中实例分配 TCP 端点，用 `result.host`、`result.port` 读取地址。 |
| `client.Template.create` | **新增支持**　preview 不能用 SDK 创建云模板。`0.0.1` 可在 Team 中创建二代普通模板或 Layer 模板。从 `result.template.template_id` 取 ID，再查询构建状态。 |
| `client.Template.list` | **新增支持**　preview 在首次调用 `pages.next_items()` 时抛出 `PreviewUnsupportedError`。`0.0.1` 可分页读取有权限查看的二代普通模板和 Layer 模板。 |
| `client.Template.get_info` | **新增支持**　preview 抛出 `PreviewUnsupportedError`。`0.0.1` 可读取二代普通模板或 Layer 模板的详情，用 `result.template.status` 查看构建状态。 |
| `client.Template.update` | **新增支持**　preview 抛出 `PreviewUnsupportedError`。`0.0.1` 可更新二代普通模板。需要重新构建时，新实例在构建成功后使用新配置。 |
| `client.Template.delete` | **新增支持**　preview 抛出 `PreviewUnsupportedError`。`0.0.1` 可按 `team_id` 和 `template_id` 删除二代普通模板或 Layer 模板。一代普通模板不在此方法的范围内。 |
| `client.Team.create` | **兼容扩展**　preview 不能显式指定 `qos`。`0.0.1` 创建团队时可传 `qos="economy"`、`"default"` 或 `"performance"`。 |
| `client.Team.update` | **兼容扩展**　preview 不能通过 `qos` 修改套餐。`0.0.1` 可用 `qos` 更新已有团队的套餐。 |
| `client.Team.list` | **兼容扩展**　新版可以传 `qos` 筛选团队。<br>**不兼容（保存过旧游标）**　preview 最多可读到第 10,000 页。升级后省略 `next_token`，从第一页重新取游标。如果原来按页码和总数翻页，可用 `pages.has_next` 判断是否继续。 |
| `client.Team.get_info` | **返回变化**　preview 遇到无法对应的旧套餐时，`result.team.qos` 为 `UNSET`。新版直接返回服务提供的套餐值，例如 `"performance"`。该字段仍可省略，读取时应继续处理 `UNSET`。 |
| `client.ApiKey.list` | **不兼容（保存过旧游标）**　preview 的 `max_results` 每页限 1 至 100，最多可读到第 10,000 页。升级时省略 `next_token`，从第一页取得新版游标。 |
| `client.ApiKey.update` | **权限放宽**　preview 除更新权限外还需有权读取这把 Key 的详情。`0.0.1` 按所属 Team 的更新权限操作。 |
| `client.ApiKey.reset` | **权限放宽**　preview 轮换 Key 还需要读取该 Key 详情的权限。`0.0.1` 按所属 Team 的轮换权限操作。 |
| `client.ApiKey.delete` | **权限放宽**　preview 删除 Key 还需要读取该 Key 详情的权限。`0.0.1` 按所属 Team 的删除权限操作。 |
| `client.Quota.update` | **兼容扩展**　preview 的正数 `memory_size` 只能传 1024 MB 的整数倍。新版按整数 MB 设置，例如 `memory_size=1536`。**返回变化**　preview 更新后 `result.usage` 可能为 `UNSET`，新版成功结果同时提供 `result.quota` 和 `result.usage`。 |
| `client.Volume.create` | **返回变化**　preview 创建成功可返回 `201`，新版约定为 `200`。只认 `201` 的判断需要调整，成功返回的 `result` 可以直接使用。 |
| `client.Volume.update` | **兼容扩展**　preview 修改挂载身份和网络时须一起提供 `role`、`vpc_config`。`0.0.1` 可单独更新其中一项，也可显式传 `None` 清除该项。 |
| `client.Snapshot.create` | **不兼容（快照来源或固定成功码）**　新版只能为由新版控制接口创建的实例制作快照，升级前用 preview 创建的实例不能作为源。preview 成功可返回 `201`，新版约定为 `200`。<br>**兼容扩展**　新版接受 `client_token` 和以秒计的 `snapshot_retention`。去重和按次设置快照保留期均需地域服务支持。 |
| `client.WarmPool.list` | **返回变化**　末页的 `pages.last_result.next_token` 在 preview 中可能为 `UNSET`，新版末页返回 `None`。原来用 `is UNSET` 判断末页的代码应改用 `pages.has_next`。 |

## 创建实例示例

先运行公共初始化，再选一个示例。每个示例创建一个实例，取得实例后用 `finally` 释放。将 `SANDBOX_POP_ENDPOINT` 设为地域服务地址（如 `sandbox.cn-hangzhou.aliyuncs.com`），`SANDBOX_TEAM_ID` 设为目标 Team ID。调用身份需要在该 Team 中创建和删除实例的权限。下面使用默认 RAM 凭据链。preview 的 RAM 查 Key 条件见上表，已有显式配置 Team Key 的 `client` 可直接复用。

```python
import os
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
team_id = os.environ["SANDBOX_TEAM_ID"]
```

### 沿用模板 ID 创建报表任务

把 `SANDBOX_TEMPLATE_ID` 设为该 Team 中就绪模板的真实 ID。以下调用两版均可使用。`env_vars` 把 `REPORT_FORMAT` 传给实例内的程序，`metadata` 给实例标记任务，`allow_public_traffic=False` 要求访问公网业务端口时携带流量令牌。

```python
from uuid import uuid4

run_id = str(uuid4())
sb = client.Sandbox.create(
    team_id=team_id,
    template_id=os.environ["SANDBOX_TEMPLATE_ID"],
    timeout=300,
    env_vars={"REPORT_FORMAT": "csv"},
    metadata={"job": "daily-report", "run_id": run_id},
    network={"allow_public_traffic": False},
)
try:
    print(type(sb).__name__, sb.result.api_metadata.status_code)
finally:
    sb.kill()
```

杭州 preview 运行这段代码的输出如下。

```text
Sandbox 201
```

业务代码可以在 `create` 正常返回后直接取 `sb.sandbox_id`。如果确实需要用状态码分支，两版共用的判断可写成 `sb.result.api_metadata.status_code in (200, 201)`。`0.0.1` 的成功码 `200` 来自该版本的接口约定。

### 按模板名创建并挂载已有卷

`0.0.1` 可以在目标 Team 内按名选择模板。以下假定已有就绪模板 `reports-python` 和卷 `reports`。卷按名称挂载到 `/mnt/reports`。`timeout=900` 和 `idle_timeout=180` 分别表示总时长 15 分钟和连续空闲 3 分钟，先到者触发 `on_timeout="kill"`。使用 `idle_timeout` 前需确认地域已提供空闲计时。

```python
sb = client.Sandbox.create(
    team_id=team_id,
    template_name="reports-python",
    timeout=900,
    idle_timeout=180,
    on_timeout="kill",
    volume_mounts=[{"name": "reports", "path": "/mnt/reports"}],
    resource_tags=[{"tag_key": "project", "tag_value": "reports"}],
)
try:
    print(sb.sandbox_id)
finally:
    sb.kill()
```

同一调用还可以按需指定已有资源。

- 工作负载身份名为 `reports-reader` 时，传 `iam={"managed_identity": {"name": "reports-reader"}}`。
- 要通过指定 VPC 出网，传 `egress_vpc_config={"vpc_id": vpc_id, "security_group_id": security_group_id, "v_switch_ids": [vswitch_id]}`。三个变量分别为现有 VPC、安全组和交换机的 ID。
- 要将已有 Layer 挂到 `/mnt/tools`，传 `layer_template_mounts=[{"mount_dir": "/mnt/tools", "layer_templates": [{"layer_template_id": layer_id}]}]`，其中 `layer_id` 为该 Layer 模板 ID。

### 从快照创建并保留同一请求的幂等标识

`0.0.1` 可以从快照恢复一个新实例。以下假定已有快照 `analytics/daily-report:stable`，名称格式为 `TeamName/name[:tag]`。如果按 ID 恢复，在首次提交前把 `snapshot_name` 换成 `snapshot_id=os.environ["SANDBOX_SNAPSHOT_ID"]`，值为该快照带连字符的 UUID。每次只选一个来源。

示例中的 `REPORT_CREATE_REQUEST_ID` 保存本次创建的 `client_token`。应用可在首次提交前用 `str(uuid4())` 生成并随任务保存。首次创建结果未明且服务允许重试时，读取原值并使用原参数。示例成功释放实例后，再运行属于新的创建，应换一个新值。

```python
sb = client.Sandbox.create(
    team_id=team_id,
    snapshot_name="analytics/daily-report:stable",
    client_token=os.environ["REPORT_CREATE_REQUEST_ID"],
)
try:
    print(sb.sandbox_id)
finally:
    sb.kill()
```

只有地域明确支持创建去重时，才可依赖以下重试行为。同一账号、同一 Team 在首次受理后 24 小时内，用原 `client_token` 和完全相同的创建参数重试，已成功的请求返回原实例 ID。省略标识或超过窗口后再次提交，可能创建另一个实例。服务返回 `IdempotencyRequestMismatch` 或 `IdempotencyOutcomeUnknown` 时应停止自动重试。preview 会在提交前拒绝 `client_token`。
