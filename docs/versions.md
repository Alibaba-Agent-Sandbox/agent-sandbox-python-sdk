# 从 0.0.1-preview 迁移到 0.0.1

这份指南适用于二代 Sandbox，对照当前 preview 和面向 2026-12-15 服务的 `0.0.1` 候选版。升级前请确认地域支持该版本。[候选版安装说明](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/feat/target-openapi-20261215/README.md#从候选源码安装)

| Python 方法 | 从 preview 升级后的使用差异 |
| --- | --- |
| `AgentSandbox(...)` | 原来只传 `endpoint` 或 `credential` 的代码可以沿用。请给 RAM 身份授予所用 Team 的实例操作权限，例如创建、查询或释放。原来用 Team API Key 时，删除 `api_key`、`api_key_team_id`，改用 RAM 凭据。显式设置过 `create_api_key_if_missing` 或 `sandbox_endpoint` 时也应删除。preview 用 RAM 查找当前 Team 唯一有效且可读取的 Key，只有显式开启自动创建才会在没有有效 Key 时新建。升级后使用 RAM 直接管理实例。 |
| `client.Sandbox.create` | 真实模板 ID 仍传 `template_id`。如果旧代码把名称写进 `template_id`，请改用 `template_name`。preview 按名称选模板还需要该 Team 的 `sandbox:ListTemplates` 权限。按名恢复快照时，preview 需要完整的 `TeamName/name[:tag]`。新版还可直接传 `snapshot_id`。每次只选一个来源。<br>新版新增空闲超时、暂停保留期、只保存文件系统的到期动作、OAuth、Layer 挂载、标签和 `client_token`。preview 的 `auto_resume=True` 需要同时传 `on_timeout="pause"`，新版还能与 `"kill"` 配合，在手动完整暂停后自动恢复。[创建示例](#创建实例示例)<br>通过新版的标准地域入口创建或重连实例后，实例服务可访问并报告可识别版本时，可直接执行 `sb.commands.run(...)`。自定义地址或无法自动识别版本时，使用同一实例的连接信息。[数据连接](data.md) |
| `client.Sandbox.list` | 新版可用 `template_id`、`resource_tags` 筛选，也可以单独查询 `pausing`、`resuming`、`pause_fail`、`resume_fail`。升级后从第一页重新取得 `next_token`。读取分页结果时，新版会给出 `pages.last_result.max_results`，preview 可能省略。 |
| `client.Sandbox.get_info` | 新版能区分暂停中、恢复中以及暂停或恢复失败；preview 将这些情况合并为 `running` 或 `paused`。判断是否停止轮询时，两版统一处理 `state == "terminated"` 和当前查不到实例的 404。需要确认删除结果时应保留两者的区别。[查询示例](#查询实例是否已终止或不可见)<br>新版详情包含实例所属的 `team_id`。preview 的容量无法精确换算成整数 MB 时，`info.extra_fields` 中仍可读到以 MiB 计的 `memoryMB` 和 `diskSizeMB`。 |
| `client.Sandbox.update` | preview 每次可以改 `timeout` 或 `network`，成功后需要当前配置时再调 `sb.get_info()`。新版支持同时更新多项，能设置 `idle_timeout`、在完整挂载列表末尾追加卷，并可直接读取返回的 `result.state`。新版要求实例正在运行且最初由新版控制接口创建。 |
| `client.Sandbox.pause` | 原有的 `sb.pause()` 可以沿用。新版在模板支持时也可用 `memory=False` 只保存文件系统，再用 `connect(memory=False)` 冷启动。需要读取返回值时，preview 的空结果是 `{}`，新版可读取服务返回的字段。[暂停示例](#读取暂停回执) |
| `client.Sandbox.connect` | 新版还能用 `memory=False` 从仅保存文件系统的暂停状态恢复。有权限时，可以重连升级前创建的实例。读取 `sb.result.sandbox` 时，新版提供实例所属的 Team ID，preview 可能省略该值或在 `template_id` 中返回模板别名。 |
| `client.Sandbox.kill` | 释放实例的写法相同。使用返回内容时，preview 可能返回 `{}`，新版返回结果中可以读取 `code`、`message` 和 `request_id`。 |
| `client.Sandbox.allocate_l4_endpoint` | **权限变化**　preview 使用具备 `sandbox-endpoint:allocate` 权限的 Team Key；升级后由 RAM 身份获得目标实例的端点分配权限。两版均需账号开通入站 VPC、创建实例时指定 `ingress_vpc_config`，并在实例运行时分配。 |
| `client.Template.create` | preview 创建后先从 `result.template.template_id` 取得 ID，需要构建状态时再查详情。新版同时返回配置和当前状态，并接受 `client_token`。普通模板创建成功后，可以单独调用 `Template.update(..., qos=...)` 修改套餐。 |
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
| `client.Snapshot.create` | 如果要给升级前创建的二代实例**新拍快照**，新版接口要求检查实例最初的创建方式，这类实例可能被拒绝，地域服务的实际结果仍待确认。已有快照仍按其所属 Team 和权限查询、列出和删除。新版还接受以秒计的 `snapshot_retention` 和同一次创建重试使用的 `client_token`。 |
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

只需要暂停实例时，调用 `sb.pause()` 即可。两版的返回值都可当字典使用。需要记录服务给出的消息时，可用 `result.get("message")`。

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
    print(type(sb).__name__, bool(sb.sandbox_id))
finally:
    sb.kill()
```

杭州 preview 运行这段代码的输出如下。

```text
Sandbox True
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
