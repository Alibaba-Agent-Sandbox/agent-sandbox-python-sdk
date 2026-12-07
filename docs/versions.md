# 从 0.0.1-preview 升级到 0.0.1

适用于二代 Sandbox。下表中的 0.0.1 是使用 `2026-12-15` 服务的候选版，请先确认地域已开放。[候选版安装说明](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/feat/target-openapi-20261215/README.md#从候选源码安装)

| Python 方法 | 入参、出参的变化（preview → 0.0.1） |
| --- | --- |
| `AgentSandbox(...)` | **入参**　`api_key`、`api_key_team_id` → `credential`（RAM 凭据，可用默认凭据）。移除 `sandbox_endpoint`、`create_api_key_if_missing`。地域服务地址填 `endpoint`。 |
| `client.Template.create` | **入参**　`client_token: str`，preview 省略，0.0.1 可选。<br>**出参**　`TemplateCreateResult`。其中 `result.template` 的必有字段<br>preview　`template_id`<br>0.0.1　`template_id`、`name`、`team_id`、`resource_tags`、`status.state` |
| `client.Template.get_info`、`client.Template.list` | **出参**　普通模板的套餐从 `UNSET` 变为套餐名。详情字段为 `result.template.qos`，列表项字段为 `item.qos`。 |
| `client.Template.update` | **入参**　0.0.1 可单独传 `qos="default"`。可传 `runtime_config={"allowed_vpcs": None}` 恢复默认值。<br>**出参**　preview 的 `result.template` 只有 `template_id`，0.0.1 还可读 `status.state`。 |
| `client.Sandbox.create` | **入参**　模板名传 `template_name`，真实 ID 传 `template_id`。0.0.1 还支持 `snapshot_id`、`idle_timeout`、`paused_retention`、`resource_tags`、`layer_template_mounts`、`iam["managed_identity"]["oauth"]` 和 `client_token`。<br>`on_timeout` 增加 `"pause_filesystem"`。`auto_resume=True` 在 preview 需配 `on_timeout="pause"`，0.0.1 也可配 `on_timeout="kill"`。<br>**出参**　`sb.result.sandbox.team_id` 在 preview 可能缺省，0.0.1 返回 Team ID。 |
| `client.Sandbox.list` | **入参**　0.0.1 可传 `template_id`、`resource_tags`。`state` 增加 `pausing`、`resuming`、`pause_fail`、`resume_fail`。<br>**出参**　`pages.last_result.max_results` 从可缺省变为必有。 |
| `client.Sandbox.get_info` | **出参**　`info.team_id` 从可缺省变为必有。`info.state` 增加 `pausing`、`resuming`、`pause_fail`、`resume_fail`。终止实例在 preview 返回 404，0.0.1 也可能返回 `info.state == "terminated"`。<br>0.0.1 的 `info.memory_size`、`info.disk_size` 用 MB。preview 无法换算成整数 MB 时，原值在 `info.extra_fields` 的 `memoryMB`、`diskSizeMB`（MiB）。 |
| `client.Sandbox.update` | **入参**　`timeout`、`network` 从二选一变为可同时传。0.0.1 还可传 `idle_timeout` 和 `volume_mounts`（完整列表，按原顺序追加）。`sandbox_id` 填通过新版创建且正在运行的实例 ID。<br>**出参**　`result.state` 从可缺省变为必有。 |
| `client.Sandbox.pause` | **入参**　`memory` 从仅支持 `True` 扩展为也支持 `False`（仅保存文件系统，需模板支持）。<br>**出参**　preview 可返回 `{}`，0.0.1 返回 `code`、`message`、`request_id`。 |
| `client.Sandbox.connect` | **入参**　0.0.1 可传 `memory=False` 恢复只保存文件系统的实例。<br>**出参**　`sb.result.sandbox.team_id` 从可缺省变为必有。preview 的 `sb.result.sandbox.template_id` 可能是模板别名。 |
| `client.Sandbox.kill` | **出参**　preview 可返回 `{}`，0.0.1 返回 `code`、`message`、`request_id`。 |
| `client.Team.create`、`client.Team.update`、`client.Team.list` | **入参**　0.0.1 可传 `qos`，取值为 `"economy"`、`"default"`、`"performance"`。列表按该值筛选。 |
| `client.Team.get_info` | **出参**　`result.team.qos` 在 preview 遇到无法识别的套餐时为 `UNSET`。0.0.1 返回套餐名，省略时仍为 `UNSET`。 |
| `client.ApiKey.list` | **入参**　preview 的 `max_results` 限 1 至 100。0.0.1 接受整数，每页上限由服务决定。 |
| `client.Quota.update` | **入参**　正数 `memory_size` 从 1024 的倍数扩展为整数 MB，如 `1536`。<br>**出参**　`result.usage` 从可缺省变为必有。 |
| `client.Volume.update` | **入参**　`role` 和 `vpc_config` 从必须一起传变为可单独传。0.0.1 可传 `None` 清除该项。 |
| `client.Snapshot.create` | **入参**　`snapshot_retention: int`（保留秒数）、`client_token: str`（同一次重试用同一值）。preview 省略，0.0.1 可选。 |
| `client.WarmPool.list` | **出参**　末页的 `pages.last_result.next_token` 在 preview 可能是 `UNSET`，0.0.1 为 `None`。 |

**分页参数**　`Sandbox.list`、`Template.list`、`Team.list` 和 `ApiKey.list` 升级后首次调用请省略 `next_token`。preview 的 Team 和 ApiKey 列表最多可读 10,000 页。两版都可用 `pages.has_next` 判断是否还有下一页。

**客户端凭据**　已有 RAM 配置可沿用，需具备目标 Team 的实例权限。preview 按模板名创建实例、更新或删除模板，以及更新、轮换或删除 Key，还需要读取相应资源的权限。分配私网端口时，preview 使用具备 `sandbox-endpoint:allocate` 权限的 Team Key，0.0.1 使用有端口分配权限的 RAM 身份。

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
