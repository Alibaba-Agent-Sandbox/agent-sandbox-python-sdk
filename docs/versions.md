# 从 0.0.1-preview 迁移到 0.0.1

本页比较支持二代模板管理和空暂停回执的 preview 与十二月 `0.0.1` 候选版。较早的同版本号安装包可能仍在调用 `Template.create` 时抛出 `PreviewUnsupportedError`。使用候选版时，请确认所选地域已提供相应服务。[0.0.1 候选版安装说明](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/feat/target-openapi-20261215/README.md#从候选源码安装)

创建资源或连接实例后可直接使用返回对象。例如，`sb = client.Sandbox.create(...)` 正常返回后即可读取 `sb.sandbox_id`。SDK 接受带有效创建结果的 HTTP 200 或 201。只有按具体状态码分支的代码需要核对 `result.api_metadata.status_code`（实例用 `sb.result.api_metadata.status_code`）。

| Python 方法 | 从 preview 升级后的使用差异 |
| --- | --- |
| `AgentSandbox(...)` | **不兼容（显式传 Team API Key）**　升级时要删除 `api_key` 和 `api_key_team_id`，保留原先传给 `Sandbox.create` 等方法的 `team_id`。已有 RAM 凭据可沿用，原先只有 Key 时需配置默认凭据链或传入 `credential=...`。<br>**只用 RAM** 时可以沿用 `AgentSandbox(endpoint=...)` 或 `AgentSandbox(endpoint=..., credential=...)`。`0.0.1` 直接用该身份管理实例。如果原来只有查 Key 的权限，须补上目标 Team 中实际用到的 Sandbox 权限，例如创建或查询实例。两种情况下，若传过 `create_api_key_if_missing` 或 `sandbox_endpoint`，即使值为 `False` 或 `None` 也要删除。`endpoint` 继续使用地域服务地址。<br>在 **preview** 中，首次用 RAM 管理某个 Team 的实例时，SDK 用 `sandbox:ListApiKeys` 查找已启用且未过期的 Key。只有一把且能通过 `sandbox:DescribeApiKey` 读到明文时，才会自动复用。存在多把或只读到掩码时，需显式提供 Key。没有有效 Key 时，仅当设置了 `create_api_key_if_missing=True` 且有 `sandbox:CreateApiKey` 权限，SDK 才会签发新的长期 Team Key。 |
| `client.Sandbox.create` | **兼容扩展**　新版可直接指定 `snapshot_id`，也可设置 `idle_timeout`、`paused_retention`、`on_timeout="pause_filesystem"`、OAuth 身份设置、Layer 挂载、资源标签和 `client_token`。`auto_resume=True` 在 preview 需要搭配 `on_timeout="pause"`。新版也可搭配 `"kill"`，在手动完整暂停后由访问流量恢复。preview 按有名快照恢复时用完整的 `snapshot_name="TeamName/name:tag"`。两版每次都只选一个创建来源。<br>**旧调用需调整**　若曾把模板名称当作 `template_id`，升级时改用该 Team 内的 `template_name`，或继续传 `template_id` 并使用真实 ID。使用真实模板 ID 的代码可以沿用。按名调用时，preview 除 Team Key 外，还要有该 Team 的 RAM `sandbox:ListTemplates` 权限，且名称必须准确匹配二代普通模板。只有 Team Key 时可直接传真实 `template_id`。升级后按名创建使用目标 Team 的创建权限。[创建实例示例](#创建实例示例) |
| `client.Sandbox(...)` | **不兼容（创建或重连后直接操作实例内的数据）**　preview 在标准地域取得完整连接信息后，可直接调用 `sb.commands`、`sb.files` 或 `sb.pty`。`0.0.1` 需先用同一实例的实际 envd 版本和可信地址绑定，例如 `data = client.Sandbox(connection=sb.result, envd_version=version, envd_url=url)`，再调用 `data.commands` 等方法。生成给外部客户端的文件链接时还需该实例的 `envd_direct_url`。 |
| `client.Sandbox.list` | **兼容扩展**　`0.0.1` 可按 `template_id`、`resource_tags` 筛选，`state` 还可指定 `pausing`、`resuming`、`pause_fail` 或 `resume_fail`。<br>**不兼容（保存过旧游标）**　升级后省略 `next_token`，从第一页重新取游标。**返回变化**　preview 的 `pages.last_result.max_results` 可能为 `UNSET`，新版成功页包含该值。 |
| `client.Sandbox.get_info` | **兼容写法**　查询已终止的实例时，同时处理详情返回 `404` 和成功读到 `state == "terminated"` 两种情况。不可见的实例也可能返回 `404`。[查询示例](#查询实例是否已终止或不可见)<br>**状态更细**　preview 将恢复中显示为 `running`，将暂停中或暂停、恢复失败显示为 `paused`。升级后依赖这些值做分支的代码应同时处理 `resuming`、`pausing`、`pause_fail` 和 `resume_fail`。<br>**返回变化**　新版详情包含 `info.team_id`。preview 不能把容量精确换成整数 MB 时，可从 `info.extra_fields` 读取以 MiB 计的 `memoryMB`、`diskSizeMB`。 |
| `client.Sandbox.update` | **兼容扩展**　preview 每次只能改 `timeout` 或 `network`。新版可一次更新多项，也可改 `idle_timeout` 或追加 `volume_mounts`。追加卷时应保留已有挂载及顺序。<br>**源实例限制**　新版接口约定只允许更新从 POP 入口创建且正在运行的实例。<br>**返回变化**　preview 更新成功后如需当前状态，调用 `sb.get_info()`。新版更新成功后可直接读取返回的 `result.state`。 |
| `client.Sandbox.pause` | **兼容扩展**　preview 可省略 `memory` 或传 `True`。新版在实例支持时可传 `memory=False`，仅保留文件系统，稍后用 `connect` 冷启动。<br>**返回变化**　只需暂停时，原调用可沿用。preview 成功且响应体为空时，`print(sb.pause())` 输出 `{}`。新版成功回执包含服务返回的 `code`、`message` 和 `request_id`。[暂停回执示例](#读取暂停回执) |
| `client.Sandbox.connect` | **兼容扩展**　新版可用 `memory=False` 从磁盘冷启动，仍可重连有权限访问的 preview 实例。<br>**实例数据操作**　新版候选通过创建和重连取得的结果均需按 `client.Sandbox(...)` 一行绑定数据连接。<br>**返回变化**　preview 回执可能省略 Team ID，`template_id` 也可能是模板别名。新版连接回执包含实例实际所属的 Team ID。 |
| `client.Sandbox.kill` | **返回变化**　仅需要释放实例时，原调用可沿用。preview 成功且响应体为空时，返回 `{}`。新版成功回执包含 `code`、`message`、`request_id`。 |
| `client.Sandbox.allocate_l4_endpoint` | **权限变化**　preview 使用具备 `sandbox-endpoint:allocate` 权限的 Team Key；升级后由 RAM 身份获得目标实例的端点分配权限。两版均需账号开通入站 VPC、创建实例时指定 `ingress_vpc_config`，并在实例运行时分配。 |
| `client.Template.create` | **返回变化**　preview 创建后用 `result.template.template_id` 取得真实 ID，如需查看配置与构建状态，再调用 `Template.get_info`。新版在创建回执中一并返回配置和当前构建状态。<br>**兼容扩展**　新版可以用 `client_token` 重试同一次创建，并可为普通模板设置 `qos`。幂等去重需地域服务支持。 |
| `client.Template.list` | **返回变化**　遍历普通模板时，preview 的列表项可能缺少 `qos` 或部分构建配置。新版提供普通模板生效的 `qos`。Layer 模板无此字段。<br>**分页**　升级时省略保存的 `next_token`，从第一页重新取游标。 |
| `client.Template.get_info` | **返回变化**　读取二代普通模板时，preview 的 `result.template.qos` 可能缺省。新版详情给出普通模板当前生效的 `qos`，并根据构建进度返回最近受理的配置。 |
| `client.Template.update` | **兼容扩展**　新版可修改普通模板的 `qos`，并能用 `None` 清除可更新字段的覆盖，例如用 `runtime_config={"allowed_vpcs": None}` 恢复默认绑定。preview 支持传空列表清空绑定，但会在提交前拒绝这些显式重置和套餐修改。<br>**权限和返回**　preview 更新前需要能读取该模板详情。成功回执提供模板 ID，查询配置用 `Template.get_info`。新版按更新权限操作，并返回已受理的配置和当前状态。 |
| `client.Template.delete` | **权限变化**　preview 删除前需要能读取该模板详情。新版按该 Team 中目标模板的删除权限操作，删除 Layer 时仍受引用关系限制。 |
| `client.Team.create` | **兼容扩展**　preview 不能显式指定 `qos`。`0.0.1` 创建团队时可传 `qos="economy"`、`"default"` 或 `"performance"`。 |
| `client.Team.update` | **兼容扩展**　preview 不能通过 `qos` 修改套餐。`0.0.1` 可用 `qos` 更新已有团队的套餐。 |
| `client.Team.list` | **兼容扩展**　新版可以传 `qos` 筛选团队。<br>**不兼容（保存过旧游标）**　preview 最多可读到第 10,000 页。升级后省略 `next_token`，从第一页重新取游标。如果原来按页码和总数翻页，可用 `pages.has_next` 判断是否继续。 |
| `client.Team.get_info` | **返回变化**　preview 遇到无法对应的旧套餐时，`result.team.qos` 为 `UNSET`。新版直接返回服务提供的套餐值，例如 `"performance"`。该字段仍可省略，读取时应继续处理 `UNSET`。 |
| `client.ApiKey.list` | **不兼容（保存过旧游标）**　preview 的 `max_results` 每页限 1 至 100，最多可读到第 10,000 页。升级时省略 `next_token`，从第一页取得新版游标。 |
| `client.ApiKey.update` | **权限放宽**　preview 除更新权限外还需有权读取这把 Key 的详情。`0.0.1` 按所属 Team 的更新权限操作。 |
| `client.ApiKey.reset` | **权限放宽**　preview 轮换 Key 还需要读取该 Key 详情的权限。`0.0.1` 按所属 Team 的轮换权限操作。 |
| `client.ApiKey.delete` | **权限放宽**　preview 删除 Key 还需要读取该 Key 详情的权限。`0.0.1` 按所属 Team 的删除权限操作。 |
| `client.Quota.update` | **兼容扩展**　preview 的正数 `memory_size` 只能传 1024 MB 的整数倍。新版按整数 MB 设置，例如 `memory_size=1536`。**返回变化**　preview 更新后 `result.usage` 可能为 `UNSET`，新版成功结果同时提供 `result.quota` 和 `result.usage`。 |
| `client.Volume.update` | **兼容扩展**　preview 修改挂载身份和网络时须一起提供 `role`、`vpc_config`。`0.0.1` 可单独更新其中一项，也可显式传 `None` 清除该项。 |
| `client.Snapshot.create` | **源实例限制（待服务验证）**　此方法给指定实例新拍快照。十二月接口约定服务检查源实例的创建入口。同一台二代实例若由 preview 的 Sandbox 入口创建，换用新版 SDK 重连后创建来源仍是 E2B。按该约定，对可见的此类实例新拍快照会返回 `403`。接口文档将此检查列为待实现，目标地域的实际行为仍待确认。已有快照的查询、列表和删除按快照本身的账号、Team 和权限处理。<br>**兼容扩展**　新版接受 `client_token` 和以秒计的 `snapshot_retention`，实际去重和按次保留期需地域服务支持。 |
| `client.WarmPool.list` | **返回变化**　末页的 `pages.last_result.next_token` 在 preview 中可能为 `UNSET`，新版末页返回 `None`。原来用 `is UNSET` 判断末页的代码应改用 `pages.has_next`。 |

## 查询实例是否已终止或不可见

以下代码适用于两版。将 `SANDBOX_ID` 设为要查询的实例 ID。成功取得 `terminated` 明确表示已终止。`404` 只说明当前身份在这个 Team 中查不到该实例。其他服务错误继续抛出，便于调用方处理权限或临时故障。

```python
import os
from agent_sandbox_sdk import AgentSandbox, CloudApiError

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
try:
    info = client.Sandbox.get_info(
        team_id=os.environ["SANDBOX_TEAM_ID"],
        sandbox_id=os.environ["SANDBOX_ID"],
    )
except CloudApiError as error:
    if error.status_code != 404:
        raise
    terminal_or_missing = True
else:
    terminal_or_missing = info.state == "terminated"

print(terminal_or_missing)
```

## 读取暂停回执

用本次创建且支持暂停的二代实例 `sb` 运行以下代码。该调用会暂停实例。

```python
result = sb.pause()
print(result)
```

preview 收到空响应体时输出：

```text
{}
```

两版的 `OperationSuccessResult` 都是 `dict` 的子类，可以直接打印或用 `json.dumps(result)` 序列化。只有服务在响应体里给出了请求 ID，`result.get("request_id")` 才有值。新版成功回执约定包含 `code`、`message` 和 `request_id` 三项业务字段。HTTP 信息在 `result.api_metadata` 中，`status_code` 保留实际状态码，`request_id` 优先取响应体、其次取跟踪响应头。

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

在上述 `try` 块中，可通过 `sb.sandbox_id` 读取本次创建的实例 ID。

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
