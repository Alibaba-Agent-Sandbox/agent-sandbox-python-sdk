# 从 0.0.1-preview 升级到 0.0.1

适用于二代 Sandbox。下表中的 0.0.1 是使用 `2026-12-15` 服务的候选版，请先确认地域已开放。[候选版安装说明](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/feat/target-openapi-20261215/README.md#从候选源码安装)

| Python 方法 | 升级后有什么变化 |
| --- | --- |
| `AgentSandbox(...)` | 已用 RAM 凭据的代码可沿用，需给该身份授予目标 Team 的实例操作权限。原来用 Team API Key 的，改用 RAM 凭据。删除传过的 `api_key`、`api_key_team_id`、`create_api_key_if_missing` 和 `sandbox_endpoint`，用 `endpoint` 指定地域。 |
| `client.Template.create` | **入参**　0.0.1 可传 `client_token`。<br>**返回**　preview 的 `result.template` 只有 `template_id`。0.0.1 还返回 `name`、`team_id`、`resource_tags` 和 `status.state`（构建状态）。 |
| `client.Template.get_info` | 普通模板的 `result.template.qos` 在 preview 为 `UNSET`，0.0.1 返回当前套餐。 |
| `client.Template.list` | 普通模板的列表项可读 `item.qos`。preview 缺少该值，也可能缺少部分 `item.build_config` 字段。 |
| `client.Template.update` | **入参**　普通模板可单独传 `qos="default"`。可传 `runtime_config={"allowed_vpcs": None}` 恢复默认 VPC 设置。<br>**返回**　preview 的 `result.template` 只有 `template_id`，0.0.1 还可读 `result.template.status.state`。preview 额外需要查询模板的权限。 |
| `client.Template.delete` | preview 需要查询和删除模板的权限。0.0.1 只需删除权限。 |
| `client.Sandbox.create` | **来源**　可用 `snapshot_id` 恢复快照。原来把模板名传给 `template_id` 的，改传 `template_name`。preview 按名创建还需 `sandbox:ListTemplates` 权限。<br>**入参**　0.0.1 支持 `idle_timeout`、`paused_retention`、`on_timeout="pause_filesystem"`、`resource_tags`、`layer_template_mounts`、`iam["managed_identity"]["oauth"]` 和 `client_token`。`auto_resume=True` 原来只能配 `on_timeout="pause"`，现在也可配 `"kill"`。 |
| `client.Sandbox.list` | 新增 `template_id`、`resource_tags` 筛选。`state` 可单独筛选 `pausing`、`resuming`、`pause_fail`、`resume_fail`。翻页后可读 `pages.last_result.max_results`，preview 可能缺少该值。 |
| `client.Sandbox.get_info` | `info.state` 可区分暂停中、恢复中和失败。实例已终止时，preview 返回 404，0.0.1 也可能返回 `info.state == "terminated"`。0.0.1 返回 `info.team_id`。preview 的内存或磁盘容量无法用整数 MB 表示时，可从 `info.extra_fields` 的 `memoryMB`、`diskSizeMB` 读取原值（MiB）。 |
| `client.Sandbox.update` | preview 每次只可传 `timeout` 或 `network`。0.0.1 可同时传两项，也可传 `idle_timeout`、`volume_mounts`（保留原挂载顺序，在末尾追加）。`sandbox_id` 需对应通过新版实例接口创建、正在运行的实例。成功后可直接读 `result.state`。 |
| `client.Sandbox.pause` | 模板支持时，可传 `memory=False` 只保存文件系统。preview 的返回值可为 `{}`，0.0.1 返回 `code`、`message` 和 `request_id`。 |
| `client.Sandbox.connect` | 可传 `memory=False` 恢复只保存文件系统的实例。`sb.result.sandbox.team_id` 在 preview 可能缺省，0.0.1 返回实例所属的 Team ID。preview 的 `sb.result.sandbox.template_id` 可能是模板别名。 |
| `client.Sandbox.kill` | preview 的返回值可为 `{}`，0.0.1 返回 `code`、`message` 和 `request_id`。 |
| `client.Sandbox.allocate_l4_endpoint` | preview 要求 Team API Key 具备 `sandbox-endpoint:allocate` 权限。0.0.1 由 RAM 身份申请端口，需授予对应权限。 |
| `client.Team.create`、`client.Team.update` | 0.0.1 可传 `qos` 设置套餐，取值为 `"economy"`、`"default"` 或 `"performance"`。 |
| `client.Team.list` | 可传 `qos` 筛选套餐。preview 最多可读 10,000 页。 |
| `client.Team.get_info` | preview 遇到无法识别的套餐时，`result.team.qos` 为 `UNSET`。0.0.1 可直接读取返回的套餐名，未提供时仍为 `UNSET`。 |
| `client.ApiKey.list` | preview 的 `max_results` 限 1 至 100，最多可读 10,000 页。 |
| `client.ApiKey.update`、`client.ApiKey.reset`、`client.ApiKey.delete` | preview 除操作本身的权限外，还需查询该 Key 的权限。0.0.1 只需相应操作的权限。 |
| `client.Quota.update` | 正数 `memory_size` 从 1024 MB 的整数倍放宽为整数 MB，例如 `1536`。0.0.1 返回 `result.usage`，preview 可能缺少该值。 |
| `client.Volume.update` | preview 要求 `role` 和 `vpc_config` 一起传。0.0.1 可单独修改其中一项，也可传 `None` 清除该项。 |
| `client.Snapshot.create` | 0.0.1 可传 `snapshot_retention`（保留时长，单位为秒）和 `client_token`（重试同一次创建时复用）。 |
| `client.WarmPool.list` | 末页的 `pages.last_result.next_token` 在 preview 可能是 `UNSET`，0.0.1 返回 `None`。两版都可用 `pages.has_next` 判断是否还有下一页。 |

如果保存过 Sandbox、Template、Team 或 ApiKey 列表的 `next_token`，升级后的第一次查询请省略它，从第一页开始。

## 创建实例

将 `SANDBOX_POP_ENDPOINT`、`SANDBOX_TEAM_ID` 分别设为地域地址和 Team ID。使用该 Team 的 RAM 身份运行。preview 还需能读取该 Team 唯一有效的 API Key，也可以直接使用已配置 Team API Key 的客户端。

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
team_id = os.environ["SANDBOX_TEAM_ID"]
```

两版都可按模板 ID 创建。将 `SANDBOX_TEMPLATE_ID` 设为已就绪模板的 ID。

```python
from uuid import uuid4

sb = client.Sandbox.create(
    team_id=team_id,
    template_id=os.environ["SANDBOX_TEMPLATE_ID"],
    timeout=300,
    env_vars={"REPORT_FORMAT": "csv"},
    metadata={"job": "daily-report", "run_id": str(uuid4())},
    network={"allow_public_traffic": False},
)
try:
    print(type(sb).__name__, bool(sb.sandbox_id))
finally:
    sb.kill()
```

preview 输出

```text
Sandbox True
```

0.0.1 按模板名创建，并在连续空闲 180 秒后释放实例。模板 `reports-python` 和卷 `reports` 需已存在。

```python
sb = client.Sandbox.create(
    team_id=team_id,
    template_name="reports-python",
    idle_timeout=180,
    timeout=900,
    on_timeout="kill",
    volume_mounts=[{"name": "reports", "path": "/mnt/reports"}],
    resource_tags=[{"tag_key": "project", "tag_value": "reports"}],
)
try:
    print(sb.sandbox_id)
finally:
    sb.kill()
```

0.0.1 按快照 ID 创建实例。将 `SANDBOX_SNAPSHOT_ID` 设为快照的 UUID。将 `REPORT_CREATE_REQUEST_ID` 设为本次创建的唯一标识。地域支持创建去重时，可在 24 小时内用原参数和同一标识重试。

```python
sb = client.Sandbox.create(
    team_id=team_id,
    snapshot_id=os.environ["SANDBOX_SNAPSHOT_ID"],
    client_token=os.environ["REPORT_CREATE_REQUEST_ID"],
)
try:
    print(sb.sandbox_id)
finally:
    sb.kill()
```

## 何时可以停止轮询

查到 `terminated` 表示已终止。404 表示当前身份在该 Team 查不到实例。两种情况都可以停止轮询。

```python
from agent_sandbox_sdk import CloudApiError

def terminal_or_missing(client, team_id, sandbox_id):
    try:
        info = client.Sandbox.get_info(team_id=team_id, sandbox_id=sandbox_id)
    except CloudApiError as error:
        if error.status_code == 404:
            return True
        raise
    return info.state == "terminated"
```
