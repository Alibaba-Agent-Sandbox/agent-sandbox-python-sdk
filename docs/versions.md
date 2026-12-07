# 从 0.0.1-preview 升级到 0.0.1

本文对照 `main` 的 preview 和使用 `2026-12-15` API 的 0.0.1 候选版。如果已安装的包仍用 `Team.create(team_name=...)`，请切换到候选源码。调用前请确认所在地域已开放该服务。收到 `InvalidVersion` 表示该端点未接受此 API 版本。下列变化也适用于异步方法，例如 `client.AsyncSandbox.create`。`UNSET` 表示服务没有返回该字段。[候选版安装说明](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/feat/target-openapi-20261215/README.md#从候选源码安装)

## 配置客户端

| Python 入口 | 变化 |
| --- | --- |
| `AgentSandbox(...)` | **删除入参**　`api_key: str`、`api_key_team_id: str`（原为选填，需成对传入）、`create_api_key_if_missing: bool`（原为选填，默认 `False`）、`sandbox_endpoint: str`（原为选填）。升级后删除这些关键字，地域地址填在 `endpoint`。 |
| `AgentSandbox(...)` | **认证变化**　原来只用 RAM 的代码可以继续用，给该 RAM 身份授予目标 Team 的实例操作权限。原来只用 Team API Key 的代码改用 RAM。已有阿里云默认凭据时，写 `AgentSandbox(endpoint=endpoint)` 即可。也可显式传 `credential`，类型为 `alibabacloud_credentials.client.Client`。[配置阿里云 RAM 凭据](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials) |
| `from agent_sandbox_sdk import PreviewTeamKeyError` | **删除异常**　移除这项导入及其异常处理。新版使用 RAM 操作实例，服务拒绝请求时可捕获 `CloudApiError`。 |

如果代码用 `except PreviewUnsupportedError` 处理 preview 不支持的参数，升级后服务可能接受这些参数。服务返回错误时应捕获 `CloudApiError`。

## Sandbox

### `client.Sandbox.create`

以下字段都可选，其中 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 必须选一个。「新增」表示 preview 需省略，0.0.1 可以传。

| 字段 | 变化 |
| --- | --- |
| `template_id: str`、`template_name: str` | **取值变化**　0.0.1 用 `template_id` 传真实 ID，用 `template_name` 传 Team 内的名称。旧代码若用 `template_id="base"` 表示名称，改填真实模板 ID。目标 Team 有名为 `base` 的模板时，也可用 `template_name="base"`。preview 按名称查找还需要 RAM 查询模板的权限，并拒绝 UUID 格式的模板 ID。 |
| `snapshot_id: str` | **新增入参**　按快照 UUID 恢复。 |
| `client_token: str` | **新增入参**　同一次创建重试时，使用相同的非空字符串和创建参数。 |
| `idle_timeout: int` | **新增入参**　连续空闲多少秒后执行到期动作。至少 1 秒，且小于 `timeout`。`timeout` 为 1 至 59 秒时按 60 秒计算。 |
| `paused_retention: int` | **新增入参**　实例暂停后保留的秒数。 |
| `on_timeout: str` | **取值变化**　原可选 `"kill"`、`"pause"`，新增 `"pause_filesystem"`，只保存文件系统。 |
| `auto_resume: bool` | **取值变化**　preview 只允许在 `on_timeout="pause"` 时传 `True`。0.0.1 也可配 `"kill"`，配 `"pause_filesystem"` 时仍不能传 `True`。 |
| `resource_tags: list[dict]` | **新增入参**　资源标签。每项必填 `tag_key: str`、`tag_value: str`。 |
| `layer_template_mounts: list[dict]` | **新增入参**　每项必填 `mount_dir: str`（绝对路径）和 `layer_templates: list[dict]`。后者填一个含 `layer_template_id: str` 的字典。 |
| `iam["managed_identity"]["oauth"]: dict` | **新增入参**　托管身份仍需填 `name: str`。OAuth 配置的字段见下表。 |

| OAuth 配置中的字段 | 0.0.1 入参 |
| --- | --- |
| `m2m`、`user_federation` | 选填，`list[dict]`，分别用于服务身份、用户身份。每项必填 `provider: str`，可选 `scopes: list[str]`、`credential_ref: str`、`custom_parameters: dict`。 |
| `user_assertion_ref`、`user_id` | 选填，均为 `str`。短期用户凭据引用和用户 ID 最多传一个。 |
| `authorization_state`、`callback_url` | 选填，均为 `str`，需成对传入。后者填写回调 URI。 |

### 查询、更新和连接实例

| Python 方法 | 入参或出参的变化 |
| --- | --- |
| `client.Sandbox.list` | **新增入参**　`template_id: str`、`resource_tags: list[dict]` 均可选。每个标签必填 `tag_key: str`、`tag_value: str`。<br>**入参变化**　`state: list[str]` 可选。原可筛选 `running`、`paused`、`snapshotting`、`snapshot_failed`、`terminated`，新增 `pausing`、`resuming`、`pause_fail`、`resume_fail`。preview 拒绝空列表。0.0.1 的 `state=[]` 表示不过滤状态。<br>**出参变化**　读取一页后，`pages.last_result.max_results: int` 从可能缺少变为必返回。 |
| `client.Sandbox.get_info` | **出参变化**　`info.state: str` 新增上面的四个状态。终止后，preview 抛出 404。0.0.1 还可能返回 `info.state == "terminated"`，查不到记录时仍抛出 404。 |
| `client.Sandbox.update` | **入参变化**　`sandbox_id: str` 必填。0.0.1 要求实例通过新版创建接口创建，并且正在运行。preview 的 `timeout: int` 与 `network: dict` 只能选一项，升级后可同时传。<br>**新增入参**　`idle_timeout: int 或 None`（选填，秒）须小于实际总时长，传 `None` 取消空闲超时。<br>**新增入参**　`volume_mounts: list[dict]`（选填，1 至 50 项）。每项必填 `name: str`、`path: str`。按原顺序给出已有挂载，再在末尾追加。<br>**错误变化**　修改已暂停实例的 `timeout` 时，preview 可能抛出 404，0.0.1 可抛出 409。 |
| `client.Sandbox.pause` | **入参变化**　`memory: bool` 可选。原可省略或传 `True`。模板支持时，0.0.1 也可传 `False`，只保存文件系统。 |
| `client.Sandbox.connect` | **入参变化**　`memory: bool` 可选。0.0.1 也可传 `False`，按磁盘内容冷启动。<br>**入参变化**　设置过空闲超时的实例，显式传 `timeout: int` 时，总时长须大于空闲超时。 |
| `client.Sandbox.pause`、`client.Sandbox.kill` | **出参变化**　preview 成功时可返回空字典 `{}`。0.0.1 的成功结果包含 `code: str`、`message: str`、`request_id: str`。 |
| `client.Sandbox.allocate_l4_endpoint` | **权限变化**　preview 使用有 `sandbox-endpoint:allocate` 权限的 Team API Key。0.0.1 需要 RAM 身份有权为目标实例分配私网端口。 |

### 实例返回字段

`create`、`connect` 从 `sb.result.sandbox` 取值，`get_info`、`update` 从返回的 `info` 取值，`list` 从 `pages.next_items()` 的每一项取值。

| 字段 | 出参变化 |
| --- | --- |
| `team_id: str`、`on_timeout: str`、`auto_resume: bool` | preview 可能缺少，0.0.1 必返回。`on_timeout` 的值为 `"kill"`、`"pause"` 或 `"pause_filesystem"`。 |
| `state: str`、`sandbox_id: str` | preview 创建或连接时可能缺少 `state`，更新成功时两个值都可能缺少。0.0.1 两项都必返回。列表项的 `state` 也能区分暂停中、恢复中和相应的失败状态。 |
| `cpu: int 或 float` | 可选。preview 接受整数核数，0.0.1 还可返回小数。 |
| `memory_size: int`、`disk_size: int` | 可选，单位 MB。preview 无法把原值精确换算成整数 MB 时，分别用 `extra_fields.get("memoryMB")`、`extra_fields.get("diskSizeMB")` 取原始 MiB（字段缺少时为 `None`）。0.0.1 使用 `memory_size`、`disk_size`。 |
| `template_id: str`、`template_name: str` | 可选。preview 的 `template_id` 可能是模板名。0.0.1 将 ID 和名称分别放在这两个字段。 |
| `pause_mode: str`、`snapshot_id: str`、`resource_tags: list[ResourceTagInfo]` | 0.0.1 可返回暂停方式（`"full"` 或 `"filesystem"`）、快照 ID 和资源标签。每个标签可读 `tag_key`、`tag_value`。 |
| `created_at: str`、`updated_at: str`、`timeout: int`、`idle_timeout: int`、`paused_retention: int` | 0.0.1 可返回创建时间、更新时间、总时长、空闲时长和暂停保留期。三个时长均以秒计。 |

`create`、`connect` 在 preview 使用实例返回的 envd 版本。0.0.1 可在标准地域地址自动读取版本。如果 `sb.commands`、`sb.files` 或 `sb.pty` 抛出 `DataConnectionUnavailable`，可用同一实例的连接信息手动绑定。通过 `sb.kill()` 仍可释放实例。不要依赖 preview 的 `sb.result.sandbox.extra_fields["envdVersion"]`、`["alias"]`、`["clientID"]`。

```python
data = client.Sandbox(connection=sb.result, envd_version=envd_version, envd_url=envd_url)
```

用这种方式手动绑定时，若 preview 的 `sb.result.sandbox.team_id` 为 `UNSET`，查询或释放仍用原来的 `sb`。0.0.1 的该字段必返回，也可在 `data` 上调用 `get_info()`、`kill()`。

## Template

### `client.Template.create`

| 变动 | Python 字段 | 0.0.1 的用法 |
| --- | --- | --- |
| 新增入参 | `client_token: str` | 选填，非空。同一次创建重试时沿用原值。 |
| 新增出参 | `result.template.name: str` | 必返回，模板名称。 |
| 新增出参 | `result.template.team_id: str` | 必返回，所属 Team 的 ID。 |
| 新增出参 | `result.template.resource_tags: list[TemplateInfoResourceTagsItem]` | 必返回。无标签时为 `[]`，有标签时读取每项的 `tag_key`、`tag_value`。 |
| 新增出参 | `result.template.status.state: str` | 必返回。取值为 `building`、`ready`、`updating`、`updateFailed` 或 `error`。 |
| 新增出参 | `result.template.qos: str` | 普通模板必返回，取值为 `economy`、`default` 或 `performance`。Layer 模板省略。 |

### 查询、更新和删除模板

| Python 方法 | 入参或出参的变化 |
| --- | --- |
| `client.Template.get_info`、`client.Template.list` | **出参变化**　普通模板的 `qos: str` 从 `UNSET` 变为 `"economy"`、`"default"` 或 `"performance"`。Layer 仍省略。详情读 `result.template.qos`，列表项读 `item.qos`。`name: str`、`resource_tags: list[TemplateInfoResourceTagsItem]`、`status.state: str` 在 0.0.1 必返回。普通模板的 `template_type: str` 在 preview 为 `"default"`，0.0.1 允许省略。 |
| `client.Template.update` | **新增入参**　普通模板可单独传 `qos: str 或 None`（选填），取值 `"economy"`、`"default"`、`"performance"`。传 `None` 恢复默认套餐。<br>**入参变化**　`runtime_config: dict 或 None`、`build_config: dict 或 None` 均可选，0.0.1 允许用 `None` 清除设置，具体字段见下表。<br>**新增出参**　preview 的 `result.template` 只有 `template_id`。0.0.1 还必返回 `name: str`、`team_id: str`、`resource_tags: list[TemplateInfoResourceTagsItem]`、`status.state: str` 和普通模板的 `qos: str`。 |
| `client.Template.update`、`client.Template.delete` | **权限变化**　preview 还需要读取该模板的权限。升级后按目标 Team 中的更新或删除权限调用。 |

### `client.Template.create`、`client.Template.update` 的其他出参

`Template.create`、`Template.update` 的 0.0.1 结果还可包含以下 `result.template` 属性，服务有值时返回。

| 新增出参 | 类型与取值 |
| --- | --- |
| `team_name`、`resource_group_id`、`created_time` | `str`，分别为 Team 名称、资源组 ID、创建时间。 |
| `template_type` | `str`，普通模板为 `"default"` 或省略，Layer 为 `"layer"`。`update` 只适用于普通模板。 |
| `runtime_config`、`build_config` | 分别为 `PublicTemplateRuntimeConfigInfo`、`PublicTemplateBuildConfigInfo`，包含本次返回的运行和构建配置。 |

`status.reason`（含 `message`、`step`）和 `status.finished_at`（完成时间）可能省略。

### `client.Template.update` 可清除的配置

以下字段均为选填。0.0.1 可以用 `None` 移除自定义值，恢复默认设置。整个 `runtime_config` 或 `build_config` 传 `None` 会清除该组可改的设置。省略的字段保留现值。

| 配置字典 | 可传 `None` 的键（下列类型为非空值的类型） |
| --- | --- |
| `runtime_config` | `cpu: float`、`memory_size: int`、`disk_size: int`、`allow_internet_access: bool`、`allowed_vpcs: list[str]`、`egress_vpc_config: dict`、`log_config: dict` |
| `runtime_config["egress_vpc_config"]` | `vpc_id: str`、`v_switch_ids: list[str]`、`security_group_id: str`、`role: str` |
| `runtime_config["log_config"]` | `project: str`、`logstore: str` |
| `build_config` | `image: str`、`network_config: dict`、`registry_config: dict`、`start_command: str`、`ready_command: str`、`steps: list[dict]`、`install_storage_clients: bool` |
| `build_config["network_config"]` | `vpc_id: str`、`v_switch_id: str`、`security_group_id: str` |
| `build_config["registry_config"]` | `auth_config: dict`、`cert_config: dict` |
| `build_config["registry_config"]["auth_config"]`、`build_config["registry_config"]["cert_config"]` | `auth_config` 的 `user_name: str`、`password: str`，以及 `cert_config` 的 `insecure: bool` |

## Team、ApiKey、Quota、Snapshot 和 Volume

| Python 方法 | 入参或出参的变化 |
| --- | --- |
| `client.Team.create`、`client.Team.update`、`client.Team.list` | **新增入参**　`qos: str`，选填。取值 `"economy"`、`"default"`、`"performance"`。在 `list` 中用于筛选。 |
| `client.Team.create`、`client.Team.get_info`、`client.Team.update`、`client.Team.list` | **出参变化**　`result.team.qos` 或列表项的 `item.qos`（可选，`str`）。preview 遇到无法识别的套餐名会省略，0.0.1 使用上述三个套餐名。服务没返回时为 `UNSET`。 |
| `client.ApiKey.create`、`client.ApiKey.get_info`、`client.ApiKey.update`、`client.ApiKey.reset`、`client.ApiKey.list` | **出参变化**　`result.api_key.team_id: str` 或列表项的 `item.team_id: str` 在 preview 成功时必有，0.0.1 可省略。`team_qos: str` 可选，preview 遇到无法识别的套餐名会省略，0.0.1 使用上述三个套餐名。 |
| `client.ApiKey.update`、`client.ApiKey.reset`、`client.ApiKey.delete` | **权限变化**　preview 还需要读取该 Key 的权限。0.0.1 按该 Team 中的更新、重置或删除权限调用。 |
| `client.ApiKey.list` | **入参变化**　`max_results: int` 可选。preview 限 1 至 100。0.0.1 SDK 接受 32 位有符号整数，超过 100 时实际每页上限由服务决定。 |
| `client.Quota.update` | **入参变化**　`memory_size: int` 可选，单位 MB。preview 的正数必须是 1024 的倍数。0.0.1 可填其他整数 MB，例如 `1536`。<br>**出参变化**　`result.usage: QuotaUsageInfo` 从可能缺少变为必返回。 |
| `client.Snapshot.create` | **入参变化**　`sandbox_id: str` 必填。preview 可用自己创建的二代实例。0.0.1 要求传同一 Team 中通过新版创建接口创建的实例 ID。<br>**新增入参**　`snapshot_retention: int`（选填，秒，需地域支持设置快照保留期）、`client_token: str`（选填，同一次创建的重试标识）。 |
| `client.Snapshot.delete` | **入参变化**　`snapshot_id: str` 必填。preview 可删除已过期但仍保存的快照。0.0.1 约定对已过期的 ID 返回 404，需地域支持。 |
| `client.Volume.update` | **入参变化**　`role: str 或 None`、`vpc_config: dict 或 None` 均可选。preview 修改挂载配置时两项须同时给出具体值。0.0.1 可单改一项，也可传 `None` 清除该项。 |
| `client.Volume.create`、`client.Volume.get_info`、`client.Volume.update`、`client.Volume.list` | **出参变化**　返回相应存储配置时，以下 `str` 字段从可能缺少变为必返回：`oss_volume_config.endpoint`，`agentic_bucket_volume_config.agentic_bucket`、`.bucket_name`、`.endpoint`，`juice_fs_volume_config.name`、`.base_url`。前三个方法从 `result.volume` 读取，列表从 `item` 读取。 |

## 分页和公共返回字段

| Python 方法 | 出参或用法的变化 |
| --- | --- |
| `Sandbox.list`、`Template.list`、`Team.list`、`ApiKey.list` | **入参变化**　`next_token: str 或 None` 可选。升级后从第一页开始，不要传 preview 保存的游标。`Team.list`、`ApiKey.list` 在 preview 中最多读取 10,000 页。 |
| `Template.list`、`Team.list`、`ApiKey.list` | **出参变化**　读取一页后，`pages.last_result.max_results: int` 在 preview 中必有，0.0.1 可省略。`Team.list` 的 `pages.last_result.total: int` 在 preview 必返回，0.0.1 可能省略。preview 的 Team 和 Key 分页还可从 `pages.last_metadata.envelope_fields` 读取 `pageNumber`、`pageSize`、`total`（整数），0.0.1 不提供这三个计数。 |
| `Snapshot.list` | **入参变化**　`next_token: str 或 None` 可选。0.0.1 约定游标只用于同一账号、Team 和筛选条件。升级时可省略游标，从第一页重新读取。<br>`max_results: int` 选填。preview 服务每页最多 100 条。0.0.1 接受 32 位有符号整数，实际页大小由地域服务决定。 |
| `Volume.list`、`Snapshot.list`、`WarmPool.list`、`TemplateCache.list` | **出参变化**　列表项的 `item.team_id: str` 在 preview 成功时必有，0.0.1 可省略。 |
| `WarmPool.list` | **出参变化**　最后一页的 `pages.last_result.next_token` 在 preview 可能是 `UNSET`，0.0.1 为 `None`。两版都可以用 `pages.has_next` 判断是否还有下一页。 |
| `Sandbox.create`、`Sandbox.connect`、`Sandbox.list` | **出参变化**　`code: str`、`message: str`、`request_id: str` 从可能缺少变为必返回。创建、连接从 `sb.result` 读取，列表从 `pages.last_result` 读取。 |
| `Sandbox.get_info`、`Sandbox.update`、`Sandbox.allocate_l4_endpoint` | **新增出参**　0.0.1 成功时，`result.api_metadata.envelope_fields` 中有 `"code"`、`"message"`、`"requestId"` 三个字符串。 |
| `ApiKey` 的 `create/get_info/update/reset`，`Team`、`Template`、`Volume`、`WarmPool` 的 `create/get_info/update`，`Snapshot`、`TemplateCache` 的 `create/get_info`，`Quota` 的 `get_info/update` | **出参变化**　上述方法的 `result.code: str`、`result.message: str`、`result.request_id: str` 在 preview 中可缺少，0.0.1 成功时必返回。 |
| `Team.delete`、`ApiKey.delete`、`Quota.delete`、`Template.delete`、`Volume.delete`、`Snapshot.delete`、`WarmPool.delete`、`TemplateCache.delete` | **出参变化**　成功结果的 `code: str`、`message: str`、`request_id: str` 在 preview 中可缺少，0.0.1 必返回。 |

## 调用示例

将地域地址、Team ID 和已就绪模板的真实 ID 填入下面三个环境变量，并配置 RAM 凭据。preview 示例还需能读取该 Team 唯一有效的 API Key。

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
team_id = os.environ["SANDBOX_TEAM_ID"]
sb = client.Sandbox.create(team_id=team_id, template_id=os.environ["SANDBOX_TEMPLATE_ID"], timeout=300)
try:
    print(sb.sandbox_id)
finally:
    sb.kill()
```

0.0.1 创建实例时可以同时设置 180 秒空闲超时和 900 秒总时长。将 `reports-python` 换成 Team 中的模板名称。

```python
sb = client.Sandbox.create(
    team_id=team_id, template_name="reports-python",
    idle_timeout=180, timeout=900, on_timeout="kill",
)
try:
    print(sb.sandbox_id)
finally:
    sb.kill()
```

0.0.1 按快照 ID 恢复时，填写快照 UUID 和本次创建的唯一标识。`Sandbox.create`、`Template.create`、`Snapshot.create` 的 `client_token` 都需地域提供去重能力。同一次创建可在 24 小时内用原参数、原标识重试。

```python
sb = client.Sandbox.create(
    team_id=team_id, snapshot_id=os.environ["SANDBOX_SNAPSHOT_ID"],
    client_token=os.environ["REPORT_CREATE_REQUEST_ID"],
)
try:
    print(sb.sandbox_id)
finally:
    sb.kill()
```

轮询实例时，可同时处理已终止和已查不到两种结果。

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
