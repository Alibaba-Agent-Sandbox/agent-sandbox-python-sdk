# 0.0.1 控制方法、参数与返回值

此页适用于安装包 `agent-sandbox-python-sdk==0.0.1`、POP API 版本 `2026-12-15`。下表由公开合同和 SDK 声明生成，示例中的 `print` 展示成功后如何取值。表中写的是声明的返回结构。2026-12-04 杭州端点使用已通过旧版认证的 RAM 身份，对下列附实际输出的只读方法返回 `400 InvalidVersion`。示例的 `team_id` 来自同一账号旧版可见的真实 Team。写入部分展示合同与调用代码，正向云端输出有待可用部署。

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
```

将示例中的 `team_id`、`sandbox_id`、`api_key_id`、`volume_id`、`snapshot_id`、`template_id` 换为自己有权操作的真实 ID。`image` 为可用镜像地址，`domain` 为自己的域名，`role_arn` 为卷挂载角色，`oss_volume_config` 为存储配置，`cpu_limit` 和 `memory_limit_mb` 为要提交的实际配额。`cert_config` 更换证书时填写 PEM 文本 `certificate` 与 `private_key`，可另填证书名称 `cert_name`。删除、停用、重置、暂停及配置更新会改变对应资源。

同步入口从 `client.资源` 取用。异步入口用 `client.Async资源`，如 `await client.AsyncTeam.get_info(team_id=team_id)`。`list` 在同步和异步两种模式下立即返回分页器；访问下一页分别用 `pages.next_items()`、`await pages.next_items()`。当前页是 `pages.last_result`，HTTP 元数据是 `pages.last_metadata`。所有控制方法均支持仅限关键字的 `request_timeout: float | None`（单次 HTTP 请求超时秒数）及 `api_headers: dict[str, str] | None`（额外请求头）。省略时继承客户端配置。

整数字段传 Python `int`，例如 `max_results=1`。标记为 `int32` 或 `int64` 的字段还受相应有符号整数范围限制。模板与配额的 `cpu` 接受单精度浮点数范围内的整核数值。通过快照 ID 创建 Sandbox 时，`snapshot_id` 使用带连字符的 UUID。OAuth 回调 `callback_url` 接受绝对 URI，包括 `myapp:/oauth/callback`。

服务错误抛出 `CloudApiError`。从 `exc.headers.get("retry-after")` 读取服务提供的等待时间，HTTP 头以小写键和字符串值返回。预热池删除返回 202 时，从 `result.api_metadata.headers` 获取 `retry-after` 和进度路径 `location`。可用原 Team 和模板 ID 调用 `WarmPool.get_info` 查询。三个创建操作的 `client_token` 由调用方在首次请求时提供，重试同一业务请求时保持原值。SDK 不自动重放不确定的写入。

参数表中 JSON 表示请求体根字段，嵌套输入使用 Python 蛇形键，SDK 将其编码成列出的 wire 名。业务字典如 `metadata`、`env_vars` 的自定义键保持原样。服务默认值在省略参数后生效。账号权限、资源归属、运行状态和现有配置由目标服务校验。模型名在本页末尾的字段字典展开。服务可省略的输出字段由 `UNSET` 表示。不要记录 `api_key_value`、`access_token`、`traffic_access_token` 或私钥。

## Team

### `Team.create`

`CreateTeam` · `POST /pop/2026-12-15/teams` · 成功 HTTP 200。

```python
result = client.Team.create(name="reports", description="Report jobs")
print(result.team.name)
```

**Python 返回**　`TeamCreateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, team: E2BTeam`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `name` | `name` | JSON | `str` | 可省 | — |
| `description` | `description` | JSON | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | JSON | `str` | 可省 | — |
| `qos` | `qos` | JSON | `'economy' / 'default' / 'performance'` | 可省 | — |

创建成功后从 `result.team.team_id` 取得新 Team ID。`name` 和 `qos` 是此版本的公开名称。

### `Team.list`

`ListTeams` · `GET /pop/2026-12-15/teams` · 成功 HTTP 200。

```python
pages = client.Team.list(max_results=20)
items = pages.next_items()
print([item.name for item in items])
```

**Python 返回**　`CloudPaginator[TeamInfo, TeamPage]`。
**HTTP JSON 根字段**　`requestId: str, code: str, message: str, teams: list[E2BTeam], maxResults: int, nextToken: str, total: int`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `name` | `name` | query | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | query | `str` | 可省 | — |
| `max_results` | `maxResults` | query | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `nextToken` | query | `str / None` | 可省 | 服务默认 `None`，最少字符 `1` |
| `qos` | `qos` | query | `'economy' / 'default' / 'performance'` | 可省 | — |

用同一组筛选条件继续下一页。Team 名称是 `items[i].name`，枚举值从 `items[i].qos` 读取。

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Team.list(max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `Team.get_info`

`GetTeam` · `GET /pop/2026-12-15/teams/{teamId}` · 成功 HTTP 200。

```python
result = client.Team.get_info(team_id=team_id)
print(result.team.name)
```

**Python 返回**　`TeamGetResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, team: E2BTeam`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | — |

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Team.get_info(team_id=team_id)
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `Team.update`

`UpdateTeam` · `PATCH /pop/2026-12-15/teams/{teamId}` · 成功 HTTP 200。

```python
result = client.Team.update(team_id=team_id, description="Daily report jobs")
print(result.team.name)
```

**Python 返回**　`TeamUpdateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, team: E2BTeam`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | — |
| `description` | `description` | JSON | `str` | 可省 | — |
| `name` | `name` | JSON | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | JSON | `str` | 可省 | — |
| `qos` | `qos` | JSON | `'economy' / 'default' / 'performance'` | 可省 | — |

### `Team.delete`

`DeleteTeam` · `DELETE /pop/2026-12-15/teams/{teamId}` · 成功 HTTP 200。

```python
result = client.Team.delete(team_id=team_id)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | — |

## ApiKey

### `ApiKey.create`

`CreateApiKey` · `POST /pop/2026-12-15/teams/{teamId}/apiKeys` · 成功 HTTP 200。

```python
result = client.ApiKey.create(team_id=team_id, name="reports-reader")
print(result.api_key.api_key_id)
```

**Python 返回**　`ApiKeyCreateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, apiKey: ApiKey`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `name` | `name` | JSON | `str` | 可省 | — |
| `expire_time` | `expireTime` | JSON | `str` | 可省 | — |
| `ip_whitelist` | `ipWhitelist` | JSON | `list[IPConfig]` | 可省 | — |
| `ip_blacklist` | `ipBlacklist` | JSON | `list[IPConfig]` | 可省 | — |
| `allowed_vpcs` | `allowedVpcs` | JSON | `list[str] / None` | 可省 | — |

在指定 Team 中创建长期凭据。`allowed_vpcs` 可省略、传 None 或传空列表，三种情况都表示不限制来源 VPC。字段说明明确接受 null，结构化 schema 缺少 nullable 标记。需要取新凭据时读 `result.api_key.api_key_value` 并妥善保存。

### `ApiKey.list`

`ListApiKeys` · `GET /pop/2026-12-15/teams/{teamId}/apiKeys` · 成功 HTTP 200。

```python
pages = client.ApiKey.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.api_key_id for item in items])
```

**Python 返回**　`CloudPaginator[ApiKeyInfo, ApiKeyPage]`。
**HTTP JSON 根字段**　`requestId: str, code: str, message: str, apiKeys: list[ApiKey], maxResults: int, nextToken: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `name` | `name` | query | `str` | 可省 | — |
| `status` | `status` | query | `str` | 可省 | — |
| `max_results` | `maxResults` | query | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `nextToken` | query | `str / None` | 可省 | 服务默认 `None` |
| `resource_group_id` | `resourceGroupId` | query | `str` | 可省 | — |
| `user_id` | `userId` | query | `str` | 可省 | — |

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.ApiKey.list(team_id=team_id, max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `ApiKey.get_info`

`DescribeApiKey` · `GET /pop/2026-12-15/teams/{teamId}/apiKeys/{apiKeyId}` · 成功 HTTP 200。

```python
result = client.ApiKey.get_info(team_id=team_id, api_key_id=api_key_id)
print(result.api_key.api_key_id)
```

**Python 返回**　`ApiKeyGetResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, apiKey: ApiKey`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `apiKeyId` | path | `str` | 必填 | — |

### `ApiKey.update`

`UpdateApiKey` · `PATCH /pop/2026-12-15/teams/{teamId}/apiKeys/{apiKeyId}` · 成功 HTTP 200。

```python
result = client.ApiKey.update(team_id=team_id, api_key_id=api_key_id, status="inactive")
print(result.api_key.api_key_id)
```

**Python 返回**　`ApiKeyUpdateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, apiKey: ApiKey`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `apiKeyId` | path | `str` | 必填 | — |
| `name` | `name` | JSON | `str` | 可省 | — |
| `status` | `status` | JSON | `str` | 可省 | — |
| `expire_time` | `expireTime` | JSON | `str` | 可省 | — |
| `ip_whitelist` | `ipWhitelist` | JSON | `list[IPConfig] / None` | 可省 | — |
| `ip_blacklist` | `ipBlacklist` | JSON | `list[IPConfig] / None` | 可省 | — |
| `allowed_vpcs` | `allowedVpcs` | JSON | `list[str] / None` | 可省 | — |
| `empty_body` | — | SDK 选项 | `bool` | 可省 | 默认 False，True 发送空 JSON 实体 |

省略所有业务字段时默认不发送 HTTP 实体。单独传 SDK 选项 `empty_body=True` 会发送空 JSON 对象 `{}`，按合同清空全部 IP 与 VPC 来源限制。字段说明明确允许三个来源字段传 None，结构化 schema 缺少相应的 nullable 标记。两个 IP 名单均省略或传 None 时保留原值。任一侧发送数组时，另一侧省略或传 None 会清空该侧。两份非空名单互斥。`allowed_vpcs=None` 保留 VPC 限制，`[]` 清空。请求字段为 `allowedVpcs`。操作说明还出现 `vpcBindings`、`permissionPolicy`、`expectedPolicyVersion`，当前请求模型未定义这三个输入。

### `ApiKey.reset`

`ResetApiKey` · `POST /pop/2026-12-15/teams/{teamId}/apiKeys/{apiKeyId}/action/reset` · 成功 HTTP 200。

```python
result = client.ApiKey.reset(team_id=team_id, api_key_id=api_key_id)
print(result.api_key.api_key_id)
```

**Python 返回**　`ApiKeyResetResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, apiKey: ApiKey`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `apiKeyId` | path | `str` | 必填 | — |

重置会替换长期凭据，保留同一 Team 下的 Key ID、IP 名单和来源 VPC 集合。响应中的集合从 `result.api_key.allowed_vpcs` 读取。

### `ApiKey.delete`

`DeleteApiKey` · `DELETE /pop/2026-12-15/teams/{teamId}/apiKeys/{apiKeyId}` · 成功 HTTP 200。

```python
result = client.ApiKey.delete(team_id=team_id, api_key_id=api_key_id)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `api_key_id` | `apiKeyId` | path | `str` | 必填 | — |

## Quota

### `Quota.list`

`ListQuota` · `GET /pop/2026-12-15/quotas` · 成功 HTTP 200。

```python
pages = client.Quota.list(max_results=20)
items = pages.next_items()
print([item.tag_value for item in items])
```

**Python 返回**　`CloudPaginator[QuotaInfo, QuotaPage]`。
**HTTP JSON 根字段**　`quotas: list[Quota], nextToken: str, requestId: str, code: str, message: str, maxResults: int`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `max_results` | `maxResults` | query | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `nextToken` | query | `str / None` | 可省 | 服务默认 `None` |

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Quota.list(max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `Quota.get_info`

`GetTeamQuota` · `GET /pop/2026-12-15/teams/{teamId}/quota` · 成功 HTTP 200。

```python
result = client.Quota.get_info(team_id=team_id)
print(result.quota.cpu)
```

**Python 返回**　`QuotaGetResult`。
**HTTP JSON 根字段**　`quota: Quota, usage: QuotaUsage, requestId: str, code: str, message: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |

从 `result.quota` 读配置、`result.usage` 读已用额度。CPU 单位为 vCPU，内存单位为 MB。

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Quota.get_info(team_id=team_id)
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `Quota.update`

`UpdateTeamQuota` · `PUT /pop/2026-12-15/teams/{teamId}/quota` · 成功 HTTP 200。

```python
result = client.Quota.update(team_id=team_id, cpu=cpu_limit, memory_size=memory_limit_mb)
print(result.quota.cpu)
```

**Python 返回**　`QuotaUpdateResult`。
**HTTP JSON 根字段**　`quota: Quota, usage: QuotaUsage, requestId: str, code: str, message: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `cpu` | `cpu` | JSON | `int 或 float` | 可省 | ≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `memorySize` | JSON | `int` | 可省 | ≥ `-1`，格式 `int32` |
| `instance_count` | `instanceCount` | JSON | `int` | 可省 | 格式 `int32` |
| `scaling_cpu_per_minute` | `scalingCpuPerMinute` | JSON | `int / None` | 可省 | 格式 `int64` |
| `create_snapshot_concurrency` | `createSnapshotConcurrency` | JSON | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | `pauseConcurrency` | JSON | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | `resumeConcurrency` | JSON | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | `createSandboxConcurrency` | JSON | `int` | 可省 | 格式 `int32` |

至少传一个配额维度。CPU 按整核、内存按 MB 配置，清除两项时同时传 -1。scaling_cpu_per_minute 接受 -1、0、正整数或 None。-1 清除独占速率并恢复共享账号剩余速率，0 禁止新增 CPU 容量，正整数设置每分钟可新增的独占 vCPU 核数，None 或省略保留原值。

### `Quota.delete`

`DeleteTeamQuota` · `DELETE /pop/2026-12-15/teams/{teamId}/quota` · 成功 HTTP 200。

```python
result = client.Quota.delete(team_id=team_id)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |

## Sandbox

### `Sandbox.create`

`CreateSandbox` · `POST /pop/2026-12-15/teams/{teamId}/sandboxes` · 成功 HTTP 200。

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, timeout=300)
print(sb.sandbox_id, sb.result.sandbox.state)
```

**Python 返回**　`Sandbox`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, sandbox: SandboxConnection`。
**声明的响应头**　`Retry-After`（HTTP 429 / 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `client_token` | `clientToken` | JSON | `str` | 可省 | 最少字符 `1` |
| `template_id` | `templateId` | JSON | `str` | 可省 | 最少字符 `1` |
| `template_name` | `templateName` | JSON | `str` | 可省 | 最少字符 `1` |
| `snapshot_id` | `snapshotId` | JSON | `str` | 可省 | 格式 `uuid` |
| `snapshot_name` | `snapshotName` | JSON | `str` | 可省 | 最少字符 `1` |
| `timeout` | `timeout` | JSON | `int` | 可省 | ≥ `0`，≤ `604800`，格式 `int32` |
| `on_timeout` | `onTimeout` | JSON | `LifecycleOnTimeout` | 可省 | 服务默认 `kill` |
| `auto_resume` | `autoResume` | JSON | `bool` | 可省 | 服务默认 `False` |
| `idle_timeout` | `idleTimeout` | JSON | `int` | 可省 | ≥ `1`，格式 `int64` |
| `paused_retention` | `pausedRetention` | JSON | `int` | 可省 | 格式 `int64` |
| `metadata` | `metadata` | JSON | `dict[str, str]` | 可省 | — |
| `env_vars` | `envVars` | JSON | `dict[str, str]` | 可省 | — |
| `resource_tags` | `resourceTags` | JSON | `list[Tag]` | 可省 | — |
| `network` | `network` | JSON | `CreateNetwork` | 可省 | — |
| `iam` | `iam` | JSON | `CreateIAM` | 可省 | — |
| `ingress_vpc_config` | `ingressVpcConfig` | JSON | `VPCConfig` | 可省 | — |
| `egress_vpc_config` | `egressVpcConfig` | JSON | `VPCConfig` | 可省 | — |
| `volume_mounts` | `volumeMounts` | JSON | `VolumeMounts` | 可省 | — |
| `sandbox_id` | `sandboxId` | JSON | `str` | 可省 | 最少字符 `1` |
| `layer_template_mounts` | `layerTemplateMounts` | JSON | `list[LayerTemplateMount]` | 可省 | — |

从 template_id、template_name、snapshot_id、snapshot_name 中选择一项，snapshot_id 使用 UUID。显式指定正数 timeout 和 idle_timeout 时，idle_timeout 须小于归一化后的 timeout。timeout=0 或省略时由服务确定总时长。metadata 用于用户键。自定义实例 ID 用 sandbox_id，Layer 挂载用 layer_template_mounts。metadata 中的 fc.sandbox.id 和 layerTemplateMounts 会在提交前被拒绝，其他平台保留键由服务检查。命名卷使用本 Team 下的卷名，每个规范化挂载目录只能出现一次。client_token 支持同账号、Team、操作内使用原参数在 24 小时内重试，去重取决于服务部署。绑定数据接口需当前实例的可信 envd 版本、路由及访问令牌。

### `Sandbox.list`

`ListSandboxes` · `GET /pop/2026-12-15/teams/{teamId}/sandboxes` · 成功 HTTP 200。

```python
pages = client.Sandbox.list(team_id=team_id, state=["running"], max_results=20)
items = pages.next_items()
print([item.sandbox_id for item in items])
```

**Python 返回**　`CloudPaginator[SandboxInfo, SandboxPage]`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, sandboxes: list[Sandbox], maxResults: int, nextToken: str`。
**声明的响应头**　`Retry-After`（HTTP 429 / 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `next_token` | `nextToken` | query | `str / None` | 可省 | 服务默认 `None`，最少字符 `1` |
| `template_id` | `templateId` | query | `str` | 可省 | 最少字符 `1` |
| `max_results` | `maxResults` | query | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100` |
| `state` | `state` | query | `list[SandboxState]` | 可省 | 重复同名 query |
| `resource_tags` | `resourceTags` | query | `list[Tag]` | 可省 | 单个 JSON query 值 |

可见范围由 RAM 权限、Team 和服务留存确定。可返回仍可见的 terminated 记录。状态数组按重复 query 编码，资源标签为一个 JSON query 值。

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Sandbox.list(team_id=team_id, max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `Sandbox.get_info`

`GetSandbox` · `GET /pop/2026-12-15/teams/{teamId}/sandboxes/{sandboxId}` · 成功 HTTP 200。

```python
result = client.Sandbox.get_info(team_id=team_id, sandbox_id=sandbox_id)
print(result.sandbox_id, result.state)
```

**Python 返回**　`SandboxInfo`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, sandbox: Sandbox`。
**声明的响应头**　`Retry-After`（HTTP 429 / 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `sandboxId` | path | `str` | 必填 | 最少字符 `1` |

返回 `SandboxInfo`。服务仍保留的终态记录可有 state='terminated'；不可见或已清除的实例可返回 404。

### `Sandbox.update`

`UpdateSandbox` · `PATCH /pop/2026-12-15/teams/{teamId}/sandboxes/{sandboxId}` · 成功 HTTP 200。

```python
result = client.Sandbox.update(team_id=team_id, sandbox_id=sandbox_id, timeout=420)
print(result.sandbox_id, result.state)
```

**Python 返回**　`SandboxInfo`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, sandbox: Sandbox`。
**声明的响应头**　`Retry-After`（HTTP 429 / 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `sandboxId` | path | `str` | 必填 | 最少字符 `1` |
| `timeout` | `timeout` | JSON | `int` | 可省 | ≥ `1`，≤ `604740` |
| `idle_timeout` | `idleTimeout` | JSON | `int / None` | 可省 | ≥ `1`，格式 `int64` |
| `network` | `network` | JSON | `UpdateNetworkRequest` | 可省 | — |
| `volume_mounts` | `volumeMounts` | JSON | `list[SandboxVolumeMount]` | 可省 | 最少项 `1`，最多项 `50`，元素唯一 |

仅限 POP 创建且运行中的实例。timeout、idle_timeout、network、volume_mounts 至少传一项。idle_timeout=None 清除空闲时长，同次提交两个数值时，idle_timeout 须小于归一化后的 timeout。只传一个计时器时，由服务结合当前设置校验。network 整组替换。volume_mounts 是完整目标列表，规范化目录不能重复，已有挂载和顺序须保留，只能在末尾追加。

### `Sandbox.pause`

`PauseSandbox` · `POST /pop/2026-12-15/teams/{teamId}/sandboxes/{sandboxId}/action/pause` · 成功 HTTP 200。

```python
result = client.Sandbox.pause(team_id=team_id, sandbox_id=sandbox_id, memory=True)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。
**声明的响应头**　`Retry-After`（HTTP 429 / 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `sandboxId` | path | `str` | 必填 | 最少字符 `1` |
| `memory` | `memory` | JSON | `bool` | 可省 | 服务默认 `True` |

可用于新 POP 及已有 E2B 来源。memory=False 表示仅保留文件系统，需模板和部署支持。

### `Sandbox.connect`

`ConnectSandbox` · `POST /pop/2026-12-15/teams/{teamId}/sandboxes/{sandboxId}/action/connect` · 成功 HTTP 200。

```python
sb = client.Sandbox.connect(team_id=team_id, sandbox_id=sandbox_id, timeout=300)
print(sb.sandbox_id, sb.result.sandbox.state)
```

**Python 返回**　`Sandbox`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, sandbox: SandboxConnection`。
**声明的响应头**　`Retry-After`（HTTP 429 / 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `sandboxId` | path | `str` | 必填 | 最少字符 `1` |
| `timeout` | `timeout` | JSON | `int` | 可省 | 服务默认 `300`，≥ `1`，≤ `604740` |
| `memory` | `memory` | JSON | `bool` | 可省 | 服务默认 `True` |

可连接两种来源。已运行和本次恢复均可返回 200。省略 timeout 时默认 300 秒，续期只延长；memory=False 请求冷启动。连接后用新令牌重新绑定。

### `Sandbox.kill`

`DeleteSandbox` · `DELETE /pop/2026-12-15/teams/{teamId}/sandboxes/{sandboxId}` · 成功 HTTP 200。

```python
result = client.Sandbox.kill(team_id=team_id, sandbox_id=sandbox_id)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。
**声明的响应头**　`Retry-After`（HTTP 429 / 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `sandboxId` | path | `str` | 必填 | 最少字符 `1` |

### `Sandbox.allocate_l4_endpoint`

`AllocateSandboxL4Endpoint` · `POST /pop/2026-12-15/teams/{teamId}/sandboxes/{sandboxId}/action/allocateL4Endpoint` · 成功 HTTP 200。

```python
result = client.Sandbox.allocate_l4_endpoint(team_id=team_id, sandbox_id=sandbox_id, internal_port=8080)
print(result.host, result.port)
```

**Python 返回**　`L4EndpointInfo`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, endpoint: L4Endpoint`。
**声明的响应头**　`Retry-After`（HTTP 429 / 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `sandboxId` | path | `str` | 必填 | 最少字符 `1` |
| `internal_port` | `internalPort` | JSON | `int` | 必填 | ≥ `1`，≤ `65535`，格式 `int32` |
| `protocol` | `protocol` | JSON | `str` | 可省 | 服务默认 `tcp` |

protocol 只接受 TCP，大小写均可，省略时默认为 tcp。管理端口 49983 禁止映射。实例须运行中且创建时已配置入站端口转发 VPC。返回的 host、port 是直连地址。

## Template

### `Template.create`

`CreateTemplate` · `POST /pop/2026-12-15/teams/{teamId}/templates` · 成功 HTTP 200。

```python
result = client.Template.create(team_id=team_id, name="reports", build_config={"image": image})
print(result.template.template_id)
```

**Python 返回**　`TemplateCreateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, template: PublicTemplate`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `client_token` | `clientToken` | JSON | `str` | 可省 | 最少字符 `1` |
| `name` | `name` | JSON | `str` | 必填 | 普通模板 最少字符 `1`，Layer 模板 正则 `\S` |
| `runtime_config` | `runtimeConfig` | JSON | `CreateTemplateRuntimeConfig / None` | 可省 | — |
| `build_config` | `buildConfig` | JSON | `CreateTemplateBuildConfig / CreateLayerTemplateBuildConfig` | 必填 | — |
| `resource_tags` | `resourceTags` | JSON | `list[dict]` | 可省 | — |
| `template_type` | `templateType` | JSON | `'default' / 'layer'` | 普通模板可省，Layer 模板必填 | 普通模板 服务默认 `default` |
| `qos` | `qos` | JSON | `None` | 仅适用于 Layer 模板，可省 | — |

普通二代和 Layer 分支各有约束。两者都需要 name、build_config.image。普通分支无 qos；Layer 须显式 template_type='layer'、支持的构建字段为 image/vpc_config/registry_config，runtime_config 和 qos 只可省略或传 None。普通模板也可传 client.Template().from_image(...) 生成的配方作为 build_config。创建受理后从 result.template.status 读取构建状态。幂等 token 的 24 小时窗口依赖后端支持。

### `Template.list`

`ListTemplates` · `GET /pop/2026-12-15/teams/{teamId}/templates` · 成功 HTTP 200。

```python
pages = client.Template.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.template_id for item in items])
```

**Python 返回**　`CloudPaginator[TemplateInfo, TemplatePage]`。
**HTTP JSON 根字段**　`requestId: str, code: str, message: str, templates: list[PublicTemplate], nextToken: str, maxResults: int`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `max_results` | `maxResults` | query | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `nextToken` | query | `str / None` | 可省 | 服务默认 `None` |
| `resource_tags` | `resourceTags` | query | `list[dict]` | 可省 | 单个 JSON query 值 |
| `resource_tags[].tag_key` | `tagKey` | query JSON 数组项 | `str` | 可省 | — |
| `resource_tags[].tag_value` | `tagValue` | query JSON 数组项 | `str` | 可省 | — |

返回授权范围内的二代普通模板及 Layer；单个条目的 status 表示读取该条目时的构建状态。

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Template.list(team_id=team_id, max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `Template.get_info`

`GetTemplate` · `GET /pop/2026-12-15/teams/{teamId}/templates/{templateId}` · 成功 HTTP 200。

```python
result = client.Template.get_info(team_id=team_id, template_id=template_id)
print(result.template.template_id)
```

**Python 返回**　`TemplateGetResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, template: PublicTemplate`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `template_id` | `templateId` | path | `str` | 必填 | — |

### `Template.update`

`UpdateTemplate` · `PATCH /pop/2026-12-15/teams/{teamId}/templates/{templateId}` · 成功 HTTP 200。

```python
result = client.Template.update(team_id=team_id, template_id=template_id, qos="default")
print(result.template.template_id)
```

**Python 返回**　`TemplateUpdateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, template: PublicTemplate`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `template_id` | `templateId` | path | `str` | 必填 | — |
| `runtime_config` | `runtimeConfig` | JSON | `PublicUpdateTemplateRuntimeConfig / None` | 可省 | — |
| `build_config` | `buildConfig` | JSON | `PublicUpdateTemplateBuildConfig / None` | 可省 | — |
| `qos` | `qos` | JSON | `'economy' / 'default' / 'performance' / None` | 可省 | — |

只可更新二代普通模板。qos 须单独提交。配置对象递归合并，省略保留，允许 None 的字段清除覆盖，数组整体替换。构建受理后查 result.template.status；构建成功后新配置才对新实例生效。

### `Template.delete`

`DeleteTemplate` · `DELETE /pop/2026-12-15/teams/{teamId}/templates/{templateId}` · 成功 HTTP 200。

```python
result = client.Template.delete(team_id=team_id, template_id=template_id)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `template_id` | `templateId` | path | `str` | 必填 | — |

## Snapshot

### `Snapshot.create`

`CreateSnapshot` · `POST /pop/2026-12-15/teams/{teamId}/snapshots` · 成功 HTTP 200。

```python
result = client.Snapshot.create(team_id=team_id, sandbox_id=sandbox_id, name="reports-before-update")
print(result.snapshot.snapshot_id)
```

**Python 返回**　`SnapshotCreateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, snapshot: E2BSnapshot`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `client_token` | `clientToken` | JSON | `str` | 可省 | 最少字符 `1` |
| `sandbox_id` | `sandboxId` | JSON | `str` | 必填 | — |
| `snapshot_retention` | `snapshotRetention` | JSON | `int` | 可省 | 格式 `int64` |
| `name` | `name` | JSON | `str` | 可省 | — |
| `resource_tags` | `resourceTags` | JSON | `list[dict]` | 可省 | — |

源实例须由新 POP 入口创建。snapshot_retention 的单位为秒，省略沿用服务保留策略。幂等 token 和快照保留都需后端支持。

### `Snapshot.list`

`ListSnapshots` · `GET /pop/2026-12-15/teams/{teamId}/snapshots` · 成功 HTTP 200。

```python
pages = client.Snapshot.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.snapshot_id for item in items])
```

**Python 返回**　`CloudPaginator[SnapshotInfo, SnapshotPage]`。
**HTTP JSON 根字段**　`snapshots: list[E2BSnapshot], nextToken: str, maxResults: int`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `sandbox_id` | `sandboxId` | query | `str` | 可省 | — |
| `name` | `name` | query | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | query | `str` | 可省 | — |
| `max_results` | `maxResults` | query | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `nextToken` | query | `str / None` | 可省 | 服务默认 `None` |
| `resource_tags` | `resourceTags` | query | `list[dict]` | 可省 | 单个 JSON query 值 |
| `resource_tags[].tag_key` | `tagKey` | query JSON 数组项 | `str` | 可省 | — |
| `resource_tags[].tag_value` | `tagValue` | query JSON 数组项 | `str` | 可省 | — |

分页查询限定账号、Team 和筛选条件，游标仅在原查询内续用。根字段为 snapshots、nextToken、maxResults；HTTP 请求 ID 可从 pages.last_metadata 读取。

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Snapshot.list(team_id=team_id, max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `Snapshot.get_info`

`GetSnapshot` · `GET /pop/2026-12-15/teams/{teamId}/snapshots/{snapshotId}` · 成功 HTTP 200。

```python
result = client.Snapshot.get_info(team_id=team_id, snapshot_id=snapshot_id)
print(result.snapshot.snapshot_id)
```

**Python 返回**　`SnapshotGetResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, snapshot: E2BSnapshot`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `snapshot_id` | `snapshotId` | path | `str` | 必填 | — |

### `Snapshot.delete`

`DeleteSnapshot` · `DELETE /pop/2026-12-15/teams/{teamId}/snapshots/{snapshotId}` · 成功 HTTP 200。

```python
result = client.Snapshot.delete(team_id=team_id, snapshot_id=snapshot_id)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `snapshot_id` | `snapshotId` | path | `str` | 必填 | — |

## Volume

### `Volume.create`

`CreateVolume` · `POST /pop/2026-12-15/teams/{teamId}/volumes` · 成功 HTTP 200。

```python
result = client.Volume.create(team_id=team_id, name="reports", oss_volume_config=oss_volume_config, role=role_arn)
print(result.volume.volume_id)
```

**Python 返回**　`VolumeCreateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, volume: E2BVolume`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `name` | `name` | JSON | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `oss_volume_config` | `ossVolumeConfig` | JSON | `OSSVolumeConfig` | 可省 | — |
| `role` | `role` | JSON | `str` | 可省 | — |
| `vpc_config` | `vpcConfig` | JSON | `dict` | 可省 | — |
| `agentic_bucket_volume_config` | `agenticBucketVolumeConfig` | JSON | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `juiceFsVolumeConfig` | JSON | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `agenticFsVolumeConfig` | JSON | `dict` | 可省 | — |

需要且仅能选择一种存储配置。role 用于 OSS、Agentic Bucket 或 AgenticFS；vpc_config 用于 AgenticFS 或 JuiceFS。挂载时使用卷名称。

### `Volume.list`

`ListVolumes` · `GET /pop/2026-12-15/teams/{teamId}/volumes` · 成功 HTTP 200。

```python
pages = client.Volume.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.volume_id for item in items])
```

**Python 返回**　`CloudPaginator[VolumeInfo, VolumePage]`。
**HTTP JSON 根字段**　`requestId: str, code: str, message: str, volumes: list[E2BVolume], maxResults: int, nextToken: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `name` | `name` | query | `str` | 可省 | — |
| `status` | `status` | query | `'CREATING' / 'AVAILABLE' / 'ERROR' / 'DELETING'` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | query | `str` | 可省 | — |
| `user_id` | `userId` | query | `str` | 可省 | — |
| `max_results` | `maxResults` | query | `int` | 可省 | 服务默认 `20`，≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `nextToken` | query | `str / None` | 可省 | 服务默认 `None` |
| `storage_class` | `storageClass` | query | `'OSS' / 'AGENTIC_BUCKET' / 'AGENTIC_FS' / 'JUICE_FS'` | 可省 | — |

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Volume.list(team_id=team_id, max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `Volume.get_info`

`GetVolume` · `GET /pop/2026-12-15/teams/{teamId}/volumes/{volumeId}` · 成功 HTTP 200。

```python
result = client.Volume.get_info(team_id=team_id, volume_id=volume_id)
print(result.volume.volume_id)
```

**Python 返回**　`VolumeGetResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, volume: E2BVolume`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `volumeId` | path | `str` | 必填 | — |

### `Volume.update`

`UpdateVolume` · `PATCH /pop/2026-12-15/teams/{teamId}/volumes/{volumeId}` · 成功 HTTP 200。

```python
result = client.Volume.update(team_id=team_id, volume_id=volume_id, role=role_arn)
print(result.volume.volume_id)
```

**Python 返回**　`VolumeUpdateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, volume: E2BVolume`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `volumeId` | path | `str` | 必填 | — |
| `oss_volume_config` | `ossVolumeConfig` | JSON | `OSSVolumeConfig` | 可省 | — |
| `role` | `role` | JSON | `str / None` | 可省 | — |
| `vpc_config` | `vpcConfig` | JSON | `dict / None` | 可省 | — |
| `agentic_bucket_volume_config` | `agenticBucketVolumeConfig` | JSON | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `juiceFsVolumeConfig` | JSON | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `agenticFsVolumeConfig` | JSON | `dict` | 可省 | — |

仅 AVAILABLE 或 ERROR 状态可更新。role、vpc_config 省略表示保留，显式 None 可清除。提供 VPC 或存储对象会整体替换该对象。

### `Volume.delete`

`DeleteVolume` · `DELETE /pop/2026-12-15/teams/{teamId}/volumes/{volumeId}` · 成功 HTTP 200。

```python
result = client.Volume.delete(team_id=team_id, volume_id=volume_id)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | 最少字符 `1` |
| `volume_id` | `volumeId` | path | `str` | 必填 | — |

## TemplateCache

### `TemplateCache.create`

`CreateTemplateCache` · `POST /pop/2026-12-15/teams/{teamId}/templateCaches` · 成功 HTTP 200。

```python
result = client.TemplateCache.create(team_id=team_id, template_id=template_id)
print(result.template_cache.status)
```

**Python 返回**　`TemplateCacheCreateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, templateCache: PublicTemplateCache`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | — |
| `template_id` | `templateId` | JSON | `str` | 必填 | — |

### `TemplateCache.list`

`ListTemplateCache` · `GET /pop/2026-12-15/teams/{teamId}/templateCaches` · 成功 HTTP 200。

```python
pages = client.TemplateCache.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.status for item in items])
```

**Python 返回**　`CloudPaginator[TemplateCacheInfo, TemplateCachePage]`。
**HTTP JSON 根字段**　`requestId: str, code: str, message: str, templateCaches: list[PublicTemplateCache], nextToken: str, maxResults: int`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | — |
| `template_id` | `templateId` | query | `str` | 可省 | — |
| `status` | `status` | query | `str` | 可省 | — |
| `max_results` | `maxResults` | query | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `nextToken` | query | `str / None` | 可省 | 服务默认 `None` |

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.TemplateCache.list(team_id=team_id, max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `TemplateCache.get_info`

`DescribeTemplateCache` · `GET /pop/2026-12-15/teams/{teamId}/templateCaches/{templateId}` · 成功 HTTP 200。

```python
result = client.TemplateCache.get_info(team_id=team_id, template_id=template_id)
print(result.template_cache.status)
```

**Python 返回**　`TemplateCacheGetResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, templateCache: PublicTemplateCache`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `template_id` | `templateId` | path | `str` | 必填 | — |
| `team_id` | `teamId` | path | `str` | 必填 | — |

### `TemplateCache.delete`

`DeleteTemplateCache` · `DELETE /pop/2026-12-15/teams/{teamId}/templateCaches/{templateId}` · 成功 HTTP 200。

```python
result = client.TemplateCache.delete(team_id=team_id, template_id=template_id)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `template_id` | `templateId` | path | `str` | 必填 | — |
| `team_id` | `teamId` | path | `str` | 必填 | — |

## WarmPool

### `WarmPool.create`

`CreateWarmPool` · `POST /pop/2026-12-15/teams/{teamId}/warmPools` · 成功 HTTP 200。

```python
result = client.WarmPool.create(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 1})
print(result.warm_pool.capacity_policy)
```

**Python 返回**　`WarmPoolCreateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, warmPool: PublicWarmPool`。
**声明的响应头**　`Retry-After`（HTTP 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | — |
| `template_id` | `templateId` | JSON | `str` | 必填 | — |
| `capacity_policy` | `capacityPolicy` | JSON | `WarmPoolCapacityPolicyInput` | 必填 | — |

### `WarmPool.list`

`ListWarmPools` · `GET /pop/2026-12-15/teams/{teamId}/warmPools` · 成功 HTTP 200。

```python
pages = client.WarmPool.list(team_id=team_id, max_results=20)
items = pages.next_items()
print([item.template_id for item in items])
```

**Python 返回**　`CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`。
**HTTP JSON 根字段**　`requestId: str, code: str, message: str, warmPools: list[PublicWarmPoolConfig], maxResults: int, nextToken: str / None`。
**声明的响应头**　`Retry-After`（HTTP 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | — |
| `max_results` | `maxResults` | query | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `nextToken` | query | `str / None` | 可省 | 服务默认 `None` |

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.WarmPool.list(team_id=team_id, max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `WarmPool.get_info`

`DescribeWarmPool` · `GET /pop/2026-12-15/teams/{teamId}/warmPools/{templateId}` · 成功 HTTP 200。

```python
result = client.WarmPool.get_info(team_id=team_id, template_id=template_id)
print(result.warm_pool.capacity_policy)
```

**Python 返回**　`WarmPoolGetResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, warmPool: PublicWarmPool`。
**声明的响应头**　`Retry-After`（HTTP 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | — |
| `template_id` | `templateId` | path | `str` | 必填 | — |

在详情中读取 ready、target_capacity、current_error 等运行数据；列表仅返回配置摘要。

### `WarmPool.update`

`UpdateWarmPool` · `PUT /pop/2026-12-15/teams/{teamId}/warmPools/{templateId}` · 成功 HTTP 200。

```python
result = client.WarmPool.update(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 0})
print(result.warm_pool.capacity_policy)
```

**Python 返回**　`WarmPoolUpdateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, warmPool: PublicWarmPool`。
**声明的响应头**　`Retry-After`（HTTP 503）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | — |
| `template_id` | `templateId` | path | `str` | 必填 | — |
| `capacity_policy` | `capacityPolicy` | JSON | `WarmPoolCapacityPolicyInput` | 必填 | — |

### `WarmPool.delete`

`DeleteWarmPool` · `DELETE /pop/2026-12-15/teams/{teamId}/warmPools/{templateId}` · 成功 HTTP 202。

```python
result = client.WarmPool.delete(team_id=team_id, template_id=template_id)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。
**声明的响应头**　`Retry-After`（HTTP 202 / 503），`Location`（HTTP 202）。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `team_id` | `teamId` | path | `str` | 必填 | — |
| `template_id` | `templateId` | path | `str` | 必填 | — |

HTTP 202 表示已受理。按 Retry-After 等待，在同一账号、Team、权限下读取该预热池；404 WarmPoolNotFound 表示清理完成。

## CustomDomain

### `CustomDomain.create`

`CreateCustomDomain` · `POST /pop/2026-12-15/customDomains` · 成功 HTTP 200。

```python
result = client.CustomDomain.create(domain=domain, cert_config=cert_config)
print(result.custom_domain.domain)
```

**Python 返回**　`CustomDomainCreateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, customDomain: CustomDomainResp`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `domain` | `domain` | JSON | `str` | 可省 | — |
| `description` | `description` | JSON | `str` | 可省 | — |
| `cert_config` | `certConfig` | JSON | `CertConfig` | 可省 | — |
| `tls_config` | `tlsConfig` | JSON | `TLSConfig` | 可省 | — |

写入证书时成对提交 `cert_config.certificate` 与 `cert_config.private_key`。两项都是 PEM 文本，私钥须为与证书匹配的 RSA 私钥，证书须覆盖对应的通配域名。可用 `FileContent.from_path(path, encoding='ascii')` 或 `FileContent.from_base64(data, encoding='ascii')` 转换。

### `CustomDomain.list`

`ListCustomDomains` · `GET /pop/2026-12-15/customDomains` · 成功 HTTP 200。

```python
pages = client.CustomDomain.list(max_results=20)
items = pages.next_items()
print([item.domain for item in items])
```

**Python 返回**　`CloudPaginator[CustomDomainInfo, CustomDomainPage]`。
**HTTP JSON 根字段**　`customDomains: list[CustomDomainResp], requestId: str, code: str, message: str, maxResults: int, nextToken: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `max_results` | `maxResults` | query | `int` | 可省 | 服务默认 `20`，格式 `int32` |
| `next_token` | `nextToken` | query | `str / None` | 可省 | 服务默认 `None` |

**杭州端点实际运行（2026-12-04）**

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.CustomDomain.list(max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

### `CustomDomain.get_info`

`GetCustomDomain` · `GET /pop/2026-12-15/customDomains/{domain}` · 成功 HTTP 200。

```python
result = client.CustomDomain.get_info(domain=domain)
print(result.custom_domain.domain)
```

**Python 返回**　`CustomDomainGetResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, customDomain: CustomDomainResp`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `domain` | `domain` | path | `str` | 必填 | — |

### `CustomDomain.update`

`UpdateCustomDomain` · `PATCH /pop/2026-12-15/customDomains/{domain}` · 成功 HTTP 200。

```python
result = client.CustomDomain.update(domain=domain, cert_config=cert_config)
print(result.custom_domain.domain)
```

**Python 返回**　`CustomDomainUpdateResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str, customDomain: CustomDomainResp`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `domain` | `domain` | path | `str` | 必填 | — |
| `description` | `description` | JSON | `str` | 可省 | — |
| `cert_config` | `certConfig` | JSON | `CertConfig` | 可省 | — |
| `tls_config` | `tlsConfig` | JSON | `TLSConfig` | 可省 | — |

提交的证书配置会整体替换。更换证书时成对提供 PEM 证书和匹配的 RSA 私钥，证书有效性及域名覆盖由服务校验。私钥只用于写入。

### `CustomDomain.delete`

`DeleteCustomDomain` · `DELETE /pop/2026-12-15/customDomains/{domain}` · 成功 HTTP 200。

```python
result = client.CustomDomain.delete(domain=domain)
print(result.request_id)
```

**Python 返回**　`OperationSuccessResult`。
**HTTP JSON 根字段**　`code: str, message: str, requestId: str`。

| Python 参数 | wire 字段 | 位置 | 类型或子结构 | 传参 | 约束或编码 |
| --- | --- | --- | --- | --- | --- |
| `domain` | `domain` | path | `str` | 必填 | — |

## 嵌套接口字段

这些是 wire 模型及对应的 Python 字段。输入对象按字典传入；输出使用上文的 Python 返回对象访问。表中必填指其父对象已出现时的机器合同。

### `AgenticBucketVolumeConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `agentic_bucket` | `agenticBucket` | `str` | 必填 | — |
| `bucket_name` | `bucketName` | `str` | 必填 | — |
| `bucket_path` | `bucketPath` | `str` | 可省 | — |
| `endpoint` | `endpoint` | `str` | 必填 | — |
| `read_only` | `readOnly` | `bool` | 可省 | — |

### `AgenticFSVolumeConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `server_addr` | `serverAddr` | `str` | 可省 | — |
| `user_id` | `userId` | `int` | 可省 | 格式 `int32` |
| `group_id` | `groupId` | `int` | 可省 | 格式 `int32` |
| `agentic_space_id` | `agenticSpaceId` | `str` | 可省 | — |
| `access_point_id` | `accessPointId` | `str` | 可省 | — |
| `file_system_id` | `fileSystemId` | `str` | 可省 | — |

### `AllocateL4EndpointRequest`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `internal_port` | `internalPort` | `int` | 必填 | ≥ `1`，≤ `65535`，格式 `int32` |
| `protocol` | `protocol` | `str` | 可省 | 服务默认 `tcp` |

### `ApiKey`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `api_key_id` | `apiKeyId` | `str` | 可省 | — |
| `api_key_value` | `apiKeyValue` | `str` | 可省 | — |
| `api_key_mask` | `apiKeyMask` | `str` | 可省 | — |
| `name` | `name` | `str` | 可省 | — |
| `user_id` | `userId` | `str` | 可省 | — |
| `username` | `username` | `str` | 可省 | — |
| `created_time` | `createdTime` | `str` | 可省 | — |
| `expire_time` | `expireTime` | `str` | 可省 | — |
| `last_used_time` | `lastUsedTime` | `str` | 可省 | — |
| `team_id` | `teamId` | `str` | 可省 | — |
| `team_name` | `teamName` | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | `str` | 可省 | — |
| `status` | `status` | `str` | 可省 | — |
| `team_qos` | `teamQos` | `'economy' / 'default' / 'performance'` | 可省 | — |
| `source` | `source` | `str` | 可省 | — |
| `ip_whitelist` | `ipWhitelist` | `list[IPConfig]` | 可省 | — |
| `ip_blacklist` | `ipBlacklist` | `list[IPConfig]` | 可省 | — |
| `allowed_vpcs` | `allowedVpcs` | `list[str]` | 可省 | — |

### `ApiKeyEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |
| `api_key` | `apiKey` | `ApiKey` | 必填 | — |

### `CertConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `cert_name` | `certName` | `str` | 可省 | — |
| `certificate` | `certificate` | `str` | 可省 | — |
| `private_key` | `privateKey` | `str` | 可省，仅输入 | — |

写入或更换证书时成对提交 certificate 和 private_key。后者为与证书匹配的 PEM 编码 RSA 私钥，只用于写入。

### `ConnectSandboxRequest`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `timeout` | `timeout` | `int` | 可省 | 服务默认 `300`，≥ `1`，≤ `604740` |
| `memory` | `memory` | `bool` | 可省 | 服务默认 `True` |

### `CreateApiKeyInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | `name` | `str` | 可省 | — |
| `expire_time` | `expireTime` | `str` | 可省 | — |
| `ip_whitelist` | `ipWhitelist` | `list[IPConfig]` | 可省 | — |
| `ip_blacklist` | `ipBlacklist` | `list[IPConfig]` | 可省 | — |
| `allowed_vpcs` | `allowedVpcs` | `list[str] / None` | 可省 | — |

### `CreateCustomDomainInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `domain` | `domain` | `str` | 可省 | — |
| `description` | `description` | `str` | 可省 | — |
| `cert_config` | `certConfig` | `CertConfig` | 可省 | — |
| `tls_config` | `tlsConfig` | `TLSConfig` | 可省 | — |

### `CreateDefaultTemplateInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `client_token` | `clientToken` | `str` | 可省 | 最少字符 `1` |
| `name` | `name` | `str` | 必填 | 最少字符 `1` |
| `runtime_config` | `runtimeConfig` | `CreateTemplateRuntimeConfig` | 可省 | — |
| `build_config` | `buildConfig` | `CreateTemplateBuildConfig` | 必填 | — |
| `resource_tags` | `resourceTags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `tagKey` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `tagValue` | `str` | 可省 | — |
| `template_type` | `templateType` | `'default'` | 可省 | 服务默认 `default` |

### `CreateIAM`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `managed_identity` | `managedIdentity` | `ManagedIdentity` | 可省 | — |

### `CreateLayerTemplateBuildConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `image` | `image` | `str` | 必填 | 正则 `\S` |
| `registry_config` | `registryConfig` | `dict` | 可省 | — |
| `registry_config.auth_config` | `authConfig` | `dict` | 可省 | — |
| `registry_config.auth_config.user_name` | `userName` | `str` | 可省 | — |
| `registry_config.auth_config.password` | `password` | `str` | 可省 | — |
| `vpc_config` | `vpcConfig` | `dict` | 可省 | — |
| `vpc_config.vpc_id` | `vpcId` | `str` | 必填 | 正则 `\S` |
| `vpc_config.v_switch_id` | `vSwitchId` | `str` | 必填 | 正则 `\S` |
| `vpc_config.security_group_id` | `securityGroupId` | `str` | 必填 | 正则 `\S` |

registry_config.auth_config 可省略或传空字典。提供仓库认证时须同时填写 user_name 和 password。

### `CreateLayerTemplateInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `client_token` | `clientToken` | `str` | 可省 | 最少字符 `1` |
| `name` | `name` | `str` | 必填 | 正则 `\S` |
| `template_type` | `templateType` | `'layer'` | 必填 | — |
| `build_config` | `buildConfig` | `CreateLayerTemplateBuildConfig` | 必填 | — |
| `runtime_config` | `runtimeConfig` | `None` | 可省 | — |
| `qos` | `qos` | `None` | 可省 | — |
| `resource_tags` | `resourceTags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `tagKey` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `tagValue` | `str` | 可省 | — |

### `CreateNetwork`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `allow_internet_access` | `allowInternetAccess` | `bool` | 可省 | 服务默认 `True` |
| `allow_public_traffic` | `allowPublicTraffic` | `bool` | 可省 | — |
| `allow_out` | `allowOut` | `list[str]` | 可省 | — |
| `deny_out` | `denyOut` | `list[str]` | 可省 | — |
| `mask_request_host` | `maskRequestHost` | `str` | 可省 | — |
| `rules` | `rules` | `NetworkRules` | 可省 | — |

### `CreateSandboxRequest`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `client_token` | `clientToken` | `str` | 可省 | 最少字符 `1` |
| `template_id` | `templateId` | `str` | 可省 | 最少字符 `1` |
| `template_name` | `templateName` | `str` | 可省 | 最少字符 `1` |
| `snapshot_id` | `snapshotId` | `str` | 可省 | 格式 `uuid` |
| `snapshot_name` | `snapshotName` | `str` | 可省 | 最少字符 `1` |
| `timeout` | `timeout` | `int` | 可省 | ≥ `0`，≤ `604800`，格式 `int32` |
| `on_timeout` | `onTimeout` | `LifecycleOnTimeout` | 可省 | 服务默认 `kill` |
| `auto_resume` | `autoResume` | `bool` | 可省 | 服务默认 `False` |
| `idle_timeout` | `idleTimeout` | `int` | 可省 | ≥ `1`，格式 `int64` |
| `paused_retention` | `pausedRetention` | `int` | 可省 | 格式 `int64` |
| `metadata` | `metadata` | `dict[str, str]` | 可省 | — |
| `env_vars` | `envVars` | `dict[str, str]` | 可省，仅输入 | — |
| `resource_tags` | `resourceTags` | `list[Tag]` | 可省 | — |
| `network` | `network` | `CreateNetwork` | 可省 | — |
| `iam` | `iam` | `CreateIAM` | 可省 | — |
| `ingress_vpc_config` | `ingressVpcConfig` | `VPCConfig` | 可省 | — |
| `egress_vpc_config` | `egressVpcConfig` | `VPCConfig` | 可省 | — |
| `volume_mounts` | `volumeMounts` | `VolumeMounts` | 可省 | — |
| `sandbox_id` | `sandboxId` | `str` | 可省 | 最少字符 `1` |
| `layer_template_mounts` | `layerTemplateMounts` | `list[LayerTemplateMount]` | 可省 | — |

### `CreateSnapshotInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `client_token` | `clientToken` | `str` | 可省 | 最少字符 `1` |
| `sandbox_id` | `sandboxId` | `str` | 必填 | — |
| `snapshot_retention` | `snapshotRetention` | `int` | 可省 | 格式 `int64` |
| `name` | `name` | `str` | 可省 | — |
| `resource_tags` | `resourceTags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `tagKey` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `tagValue` | `str` | 可省 | — |

### `CreateTeamInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | `name` | `str` | 可省 | — |
| `description` | `description` | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | `str` | 可省 | — |
| `qos` | `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

### `CreateTemplateBuildConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `image` | `image` | `str` | 必填 | 最少字符 `1` |
| `vpc_config` | `vpcConfig` | `CreateTemplateBuildNetworkConfig` | 可省 | — |
| `registry_config` | `registryConfig` | `CreateTemplateRegistryConfig` | 可省 | — |
| `os_type` | `osType` | `str` | 可省 | — |
| `start_command` | `startCommand` | `str` | 可省 | — |
| `ready_command` | `readyCommand` | `str` | 可省 | — |
| `steps` | `steps` | `list[TemplateBuildStep]` | 可省 | — |
| `install_storage_clients` | `installStorageClients` | `bool` | 可省 | — |

### `CreateTemplateBuildNetworkConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `vpc_id` | `vpcId` | `str` | 可省 | — |
| `v_switch_id` | `vSwitchId` | `str` | 可省 | — |
| `security_group_id` | `securityGroupId` | `str` | 可省 | — |

### `CreateTemplateCacheInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `template_id` | `templateId` | `str` | 必填 | — |

### `CreateTemplateInput`

`CreateDefaultTemplateInput / CreateLayerTemplateInput`。

### `CreateTemplateLogConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `project` | `project` | `str` | 可省 | — |
| `logstore` | `logstore` | `str` | 可省 | — |

### `CreateTemplateRegistryAuthConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `user_name` | `userName` | `str` | 可省 | — |
| `password` | `password` | `str` | 可省 | — |

### `CreateTemplateRegistryCertConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `insecure` | `insecure` | `bool` | 可省 | — |

### `CreateTemplateRegistryConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `auth_config` | `authConfig` | `CreateTemplateRegistryAuthConfig` | 可省 | — |
| `cert_config` | `certConfig` | `CreateTemplateRegistryCertConfig` | 可省 | — |

### `CreateTemplateRuntimeConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `cpu` | `cpu` | `int 或 float` | 可省 | ≥ `1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `memorySize` | `int` | 可省 | ≥ `1`，格式 `int32` |
| `disk_size` | `diskSize` | `int` | 可省 | ≥ `1`，格式 `int32` |
| `allow_internet_access` | `allowInternetAccess` | `bool` | 可省 | — |
| `egress_vpc_config` | `egressVpcConfig` | `CreateTemplateVPCConfig` | 可省 | — |
| `allowed_vpcs` | `allowedVpcs` | `list[str] / None` | 可省 | — |
| `log_config` | `logConfig` | `CreateTemplateLogConfig` | 可省 | — |

### `CreateTemplateVPCConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `vpc_id` | `vpcId` | `str` | 可省 | — |
| `security_group_id` | `securityGroupId` | `str` | 可省 | — |
| `v_switch_ids` | `vSwitchIds` | `list[str]` | 可省 | — |
| `role` | `role` | `str` | 可省 | — |

### `CreateVolumeInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | `name` | `str` | 必填 | 最多字符 `128`，正则 `^[a-zA-Z0-9_-]+$` |
| `oss_volume_config` | `ossVolumeConfig` | `OSSVolumeConfig` | 可省 | — |
| `role` | `role` | `str` | 可省 | — |
| `vpc_config` | `vpcConfig` | `dict` | 可省 | — |
| `vpc_config.vpc_id` | `vpcId` | `str` | 必填 | — |
| `vpc_config.security_group_id` | `securityGroupId` | `str` | 必填 | — |
| `vpc_config.v_switch_ids` | `vSwitchIds` | `list[str]` | 必填 | 最少项 `1` |
| `agentic_bucket_volume_config` | `agenticBucketVolumeConfig` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `juiceFsVolumeConfig` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `agenticFsVolumeConfig` | `dict` | 可省 | — |
| `agentic_fs_volume_config.server_addr` | `serverAddr` | `str` | 必填 | — |
| `agentic_fs_volume_config.user_id` | `userId` | `int` | 可省 | 格式 `int32` |
| `agentic_fs_volume_config.group_id` | `groupId` | `int` | 可省 | 格式 `int32` |

### `CreateWarmPoolInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `template_id` | `templateId` | `str` | 必填 | — |
| `capacity_policy` | `capacityPolicy` | `WarmPoolCapacityPolicyInput` | 必填 | — |

### `CustomDomainEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |
| `custom_domain` | `customDomain` | `CustomDomainResp` | 必填 | — |

### `CustomDomainResp`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `domain` | `domain` | `str` | 可省 | — |
| `description` | `description` | `str` | 可省 | — |
| `created_at` | `createdAt` | `int` | 可省 | 格式 `int64` |
| `updated_at` | `updatedAt` | `int` | 可省 | 格式 `int64` |
| `cert_config` | `certConfig` | `CertConfig` | 可省 | — |
| `tls_config` | `tlsConfig` | `TLSConfig` | 可省 | — |

### `E2BSnapshot`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `snapshot_id` | `snapshotId` | `str` | 必填 | — |
| `name` | `name` | `str` | 可省 | — |
| `tag` | `tag` | `str` | 可省 | — |
| `team_id` | `teamId` | `str` | 可省 | — |
| `team_name` | `teamName` | `str` | 可省 | — |
| `user_id` | `userId` | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | `str` | 可省 | — |
| `status` | `status` | `str` | 可省 | — |
| `cpu_count` | `cpuCount` | `int 或 float` | 可省 | 格式 `float` |
| `memory_mb` | `memoryMB` | `int` | 可省 | 格式 `int32` |
| `source_sandbox_id` | `sourceSandboxId` | `str` | 可省 | — |
| `created_time` | `createdTime` | `str` | 可省 | — |
| `expired_time` | `expiredTime` | `str` | 可省 | — |
| `resource_tags` | `resourceTags` | `list[dict]` | 可省 | — |
| `resource_tags[].tag_key` | `tagKey` | `str` | 可省 | — |
| `resource_tags[].tag_value` | `tagValue` | `str` | 可省 | — |

### `E2BTeam`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | `teamId` | `str` | 可省 | — |
| `name` | `name` | `str` | 可省 | — |
| `user_id` | `userId` | `str` | 可省 | — |
| `description` | `description` | `str` | 可省 | — |
| `created_time` | `createdTime` | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | `str` | 可省 | — |
| `allow_update_team_name` | `allowUpdateTeamName` | `bool` | 可省 | — |
| `status` | `status` | `str` | 可省 | — |
| `qos` | `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |
| `read_only` | `readOnly` | `bool` | 可省 | — |

### `E2BVolume`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `volume_id` | `volumeId` | `str` | 可省 | — |
| `name` | `name` | `str` | 可省 | — |
| `team_id` | `teamId` | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | `str` | 可省 | — |
| `storage_class` | `storageClass` | `str` | 可省 | — |
| `status` | `status` | `str` | 可省 | — |
| `status_reason` | `statusReason` | `str` | 可省 | — |
| `created_at` | `createdAt` | `str` | 可省 | — |
| `updated_at` | `updatedAt` | `str` | 可省 | — |
| `oss_volume_config` | `ossVolumeConfig` | `OSSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `agenticFsVolumeConfig` | `AgenticFSVolumeConfig` | 可省 | — |
| `role` | `role` | `str` | 可省 | — |
| `vpc_config` | `vpcConfig` | `dict` | 可省 | — |
| `vpc_config.vpc_id` | `vpcId` | `str` | 可省 | — |
| `vpc_config.security_group_id` | `securityGroupId` | `str` | 可省 | — |
| `vpc_config.v_switch_ids` | `vSwitchIds` | `list[str]` | 可省 | — |
| `agentic_bucket_volume_config` | `agenticBucketVolumeConfig` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `juiceFsVolumeConfig` | `JuiceFSVolumeConfig` | 可省 | — |

### `HTTPHeaderRule`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `transform` | `transform` | `HTTPHeaderTransform` | 必填 | — |

### `HTTPHeaderTransform`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `tls_skip_verify` | `tlsSkipVerify` | `bool` | 可省 | 服务默认 `False` |
| `headers` | `headers` | `dict[str, str]` | 可省，仅输入 | 最多字段 `20`，每个字典值最多字符 `2048` |
| `header_value_replacements` | `headerValueReplacements` | `list[HeaderValueReplacement]` | 可省，仅输入 | 最多项 `16` |

### `HeaderValueReplacement`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `placeholder` | `placeholder` | `str` | 必填 | 最少字符 `8`，最多字符 `128` |
| `value` | `value` | `str` | 必填，仅输入 | — |

### `IPConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `ip_address` | `ipAddress` | `str` | 可省 | — |
| `description` | `description` | `str` | 可省 | — |

### `JuiceFSVolumeConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | `name` | `str` | 必填 | — |
| `base_url` | `baseUrl` | `str` | 必填 | — |
| `remote_dir` | `remoteDir` | `str` | 可省 | — |
| `token` | `token` | `str` | 必填，仅输入 | — |
| `args` | `args` | `list[str]` | 可省 | — |

### `L4Endpoint`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `host` | `host` | `str` | 必填 | — |
| `port` | `port` | `int` | 必填 | 格式 `int32` |
| `internal_port` | `internalPort` | `int` | 必填 | 格式 `int32` |
| `protocol` | `protocol` | `str` | 必填 | — |

### `L4EndpointEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | 最少字符 `1` |
| `endpoint` | `endpoint` | `L4Endpoint` | 必填 | — |

### `LayerTemplateMount`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `mount_dir` | `mountDir` | `str` | 必填 | 正则 `^/` |
| `layer_templates` | `layerTemplates` | `list[LayerTemplateRef]` | 必填 | 最少项 `1`，最多项 `1` |

### `LayerTemplateRef`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `layer_template_id` | `layerTemplateId` | `str` | 必填 | 最少字符 `1` |

### `LifecycleOnTimeout`

`'kill' / 'pause' / 'pause_filesystem'`。

### `ManagedIdentity`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | `name` | `str` | 必填 | 最少字符 `1` |
| `session_policy` | `sessionPolicy` | `dict` | 可省 | — |
| `role_domains` | `roleDomains` | `list[str]` | 可省 | — |
| `fail_strategy` | `failStrategy` | `'block' / 'allow'` | 可省 | — |
| `oauth` | `oauth` | `OAuthConfiguration` | 可省 | — |

### `NetworkRules`

`dict[str, list[HTTPHeaderRule]]`。每个字典值最多项 `1`

### `OAuthConfiguration`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `m2m` | `m2m` | `list[OAuthProvider]` | 可省 | — |
| `user_federation` | `userFederation` | `list[OAuthProvider]` | 可省 | — |
| `user_assertion_ref` | `userAssertionRef` | `str` | 可省 | 最少字符 `1` |
| `user_id` | `userId` | `str` | 可省 | 最少字符 `1` |
| `authorization_state` | `authorizationState` | `str` | 可省 | 最少字符 `1` |
| `callback_url` | `callbackUrl` | `str` | 可省 | 格式 `uri` |

user_assertion_ref 与 user_id 互斥。authorization_state 与 callback_url 成对提供，callback_url 使用 URI。凭据归属及可访问范围由服务校验。

### `OAuthProvider`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `provider` | `provider` | `str` | 必填 | 最少字符 `1` |
| `scopes` | `scopes` | `list[str]` | 可省 | 每项最少字符 `1` |
| `credential_ref` | `credentialRef` | `str` | 可省 | 最少字符 `1` |
| `custom_parameters` | `customParameters` | `dict` | 可省 | — |

### `OSSVolumeConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `bucket_name` | `bucketName` | `str` | 必填 | — |
| `bucket_path` | `bucketPath` | `str` | 可省 | — |
| `endpoint` | `endpoint` | `str` | 必填 | — |
| `read_only` | `readOnly` | `bool` | 可省 | — |

### `POPSuccess`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |

### `PauseSandboxRequest`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `memory` | `memory` | `bool` | 可省 | 服务默认 `True` |

### `PublicTemplate`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `qos` | `qos` | `'economy' / 'default' / 'performance'` | 可省，仅读取 | — |
| `template_id` | `templateId` | `str` | 必填 | — |
| `name` | `name` | `str` | 必填 | — |
| `team_id` | `teamId` | `str` | 必填 | — |
| `team_name` | `teamName` | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | `str` | 可省 | — |
| `runtime_config` | `runtimeConfig` | `PublicTemplateRuntimeConfig` | 可省 | — |
| `build_config` | `buildConfig` | `PublicTemplateBuildConfig` | 可省 | — |
| `created_time` | `createdTime` | `str` | 可省 | 格式 `date-time` |
| `status` | `status` | `PublicTemplateStatus` | 必填 | — |
| `resource_tags` | `resourceTags` | `list[dict]` | 必填 | — |
| `resource_tags[].tag_key` | `tagKey` | `str` | 必填 | — |
| `resource_tags[].tag_value` | `tagValue` | `str` | 必填 | — |
| `template_type` | `templateType` | `'default' / 'layer'` | 可省 | — |

### `PublicTemplateBuildConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `image` | `image` | `str` | 可省 | — |
| `network_config` | `networkConfig` | `PublicTemplateBuildNetworkConfig` | 可省 | — |
| `os_type` | `osType` | `str` | 可省 | — |
| `start_command` | `startCommand` | `str` | 可省 | — |
| `ready_command` | `readyCommand` | `str` | 可省 | — |
| `steps` | `steps` | `list[PublicTemplateStep]` | 可省 | — |
| `install_storage_clients` | `installStorageClients` | `bool` | 可省 | — |

### `PublicTemplateBuildNetworkConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `vpc_id` | `vpcId` | `str` | 可省 | — |
| `v_switch_id` | `vSwitchId` | `str` | 可省 | — |
| `security_group_id` | `securityGroupId` | `str` | 可省 | — |

### `PublicTemplateCache`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | `teamId` | `str` | 可省 | — |
| `template_id` | `templateId` | `str` | 可省 | — |
| `status` | `status` | `str` | 可省 | — |
| `status_reason` | `statusReason` | `str` | 可省 | — |
| `progress` | `progress` | `int` | 可省 | 格式 `int32` |
| `created_time` | `createdTime` | `str` | 可省 | — |
| `image_digest` | `imageDigest` | `str` | 可省 | — |
| `image_size_mb` | `imageSizeMB` | `int` | 可省 | 格式 `int32` |
| `ready_time` | `readyTime` | `str` | 可省 | — |

### `PublicTemplateLogConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `project` | `project` | `str` | 可省 | — |
| `logstore` | `logstore` | `str` | 可省 | — |

### `PublicTemplateRuntimeConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `cpu` | `cpu` | `int 或 float` | 可省 | 格式 `float` |
| `memory_size` | `memorySize` | `int` | 可省 | 格式 `int32` |
| `disk_size` | `diskSize` | `int` | 可省 | 格式 `int32` |
| `allow_internet_access` | `allowInternetAccess` | `bool` | 可省 | — |
| `egress_vpc_config` | `egressVpcConfig` | `PublicTemplateVPCConfig` | 可省 | — |
| `allowed_vpcs` | `allowedVpcs` | `list[str]` | 可省 | — |
| `log_config` | `logConfig` | `PublicTemplateLogConfig` | 可省 | — |

### `PublicTemplateStatus`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `state` | `state` | `'building' / 'ready' / 'updating' / 'updateFailed' / 'error'` | 必填 | — |
| `reason` | `reason` | `PublicTemplateStatusReason` | 可省 | — |
| `finished_at` | `finishedAt` | `str` | 可省 | 格式 `date-time` |

### `PublicTemplateStatusReason`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `message` | `message` | `str` | 可省 | — |
| `step` | `step` | `str` | 可省 | — |

### `PublicTemplateStep`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `type` | `type` | `str` | 可省 | — |
| `args` | `args` | `list[str]` | 可省 | — |

### `PublicTemplateVPCConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `vpc_id` | `vpcId` | `str` | 可省 | — |
| `security_group_id` | `securityGroupId` | `str` | 可省 | — |
| `v_switch_ids` | `vSwitchIds` | `list[str]` | 可省 | — |
| `role` | `role` | `str` | 可省 | — |

### `PublicUpdateTemplateBuildConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `image` | `image` | `str / None` | 可省 | — |
| `network_config` | `networkConfig` | `PublicUpdateTemplateBuildNetworkConfig / None` | 可省 | — |
| `registry_config` | `registryConfig` | `PublicUpdateTemplateRegistryConfig / None` | 可省 | — |
| `start_command` | `startCommand` | `str / None` | 可省 | — |
| `ready_command` | `readyCommand` | `str / None` | 可省 | — |
| `steps` | `steps` | `list[TemplateBuildStep] / None` | 可省 | — |
| `install_storage_clients` | `installStorageClients` | `bool / None` | 可省 | — |

### `PublicUpdateTemplateBuildNetworkConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `vpc_id` | `vpcId` | `str / None` | 可省 | — |
| `v_switch_id` | `vSwitchId` | `str / None` | 可省 | — |
| `security_group_id` | `securityGroupId` | `str / None` | 可省 | — |

### `PublicUpdateTemplateInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `runtime_config` | `runtimeConfig` | `PublicUpdateTemplateRuntimeConfig / None` | 可省 | — |
| `build_config` | `buildConfig` | `PublicUpdateTemplateBuildConfig / None` | 可省 | — |
| `qos` | `qos` | `'economy' / 'default' / 'performance' / None` | 可省 | — |

### `PublicUpdateTemplateLogConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `project` | `project` | `str / None` | 可省 | — |
| `logstore` | `logstore` | `str / None` | 可省 | — |

### `PublicUpdateTemplateRegistryAuthConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `user_name` | `userName` | `str / None` | 可省 | — |
| `password` | `password` | `str / None` | 可省 | — |

### `PublicUpdateTemplateRegistryCertConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `insecure` | `insecure` | `bool / None` | 可省 | — |

### `PublicUpdateTemplateRegistryConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `auth_config` | `authConfig` | `PublicUpdateTemplateRegistryAuthConfig / None` | 可省 | — |
| `cert_config` | `certConfig` | `PublicUpdateTemplateRegistryCertConfig / None` | 可省 | — |

### `PublicUpdateTemplateRuntimeConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `cpu` | `cpu` | `int 或 float / None` | 可省 | ≥ `1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `memorySize` | `int / None` | 可省 | ≥ `1`，格式 `int32` |
| `disk_size` | `diskSize` | `int / None` | 可省 | ≥ `1`，格式 `int32` |
| `allow_internet_access` | `allowInternetAccess` | `bool / None` | 可省 | — |
| `egress_vpc_config` | `egressVpcConfig` | `PublicUpdateTemplateVPCConfig / None` | 可省 | — |
| `allowed_vpcs` | `allowedVpcs` | `list[str] / None` | 可省 | — |
| `log_config` | `logConfig` | `PublicUpdateTemplateLogConfig / None` | 可省 | — |

### `PublicUpdateTemplateVPCConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `vpc_id` | `vpcId` | `str / None` | 可省 | — |
| `security_group_id` | `securityGroupId` | `str / None` | 可省 | — |
| `v_switch_ids` | `vSwitchIds` | `list[str] / None` | 可省 | — |
| `role` | `role` | `str / None` | 可省 | — |

### `PublicWarmPool`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | `teamId` | `str` | 可省 | — |
| `template_id` | `templateId` | `str` | 可省 | — |
| `capacity_policy` | `capacityPolicy` | `WarmPoolCapacityPolicy` | 可省 | — |
| `deleting` | `deleting` | `bool` | 可省 | — |
| `source_unavailable` | `sourceUnavailable` | `bool` | 可省 | — |
| `target_capacity` | `targetCapacity` | `int` | 可省 | 格式 `int64` |
| `ready` | `ready` | `int / None` | 可省 | 格式 `int64` |
| `preparing` | `preparing` | `int / None` | 可省 | 格式 `int64` |
| `releasing` | `releasing` | `int / None` | 可省 | 格式 `int64` |
| `capacity_observed_time` | `capacityObservedTime` | `str / None` | 可省 | — |
| `current_error` | `currentError` | `str / None` | 可省 | — |

### `PublicWarmPoolConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `team_id` | `teamId` | `str` | 可省 | — |
| `template_id` | `templateId` | `str` | 可省 | — |
| `capacity_policy` | `capacityPolicy` | `WarmPoolCapacityPolicy` | 可省 | — |
| `deleting` | `deleting` | `bool` | 可省 | — |

### `Quota`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `tag_value` | `tagValue` | `str` | 可省 | — |
| `cpu` | `cpu` | `int 或 float` | 可省 | ≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `memorySize` | `int` | 可省 | ≥ `-1`，格式 `int32` |
| `instance_count` | `instanceCount` | `int` | 可省 | 格式 `int32` |
| `scaling_cpu_per_minute` | `scalingCpuPerMinute` | `int` | 可省 | 格式 `int64` |
| `create_snapshot_concurrency` | `createSnapshotConcurrency` | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | `pauseConcurrency` | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | `resumeConcurrency` | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | `createSandboxConcurrency` | `int` | 可省 | 格式 `int32` |

### `QuotaUsage`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `cpu` | `cpu` | `int 或 float` | 可省 | ≥ `0`，格式 `float` |
| `memory_size` | `memorySize` | `int` | 可省 | ≥ `0`，格式 `int32` |
| `instance_count` | `instanceCount` | `int` | 可省 | 格式 `int64` |
| `scaling_cpu_per_minute` | `scalingCpuPerMinute` | `int 或 float` | 可省 | 格式 `double` |
| `create_snapshot_concurrency` | `createSnapshotConcurrency` | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | `pauseConcurrency` | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | `resumeConcurrency` | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | `createSandboxConcurrency` | `int` | 可省 | 格式 `int32` |

### `Sandbox`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `sandboxId` | `str` | 必填 | 最少字符 `1` |
| `team_id` | `teamId` | `str` | 必填 | 最少字符 `1` |
| `state` | `state` | `SandboxState` | 必填 | — |
| `pause_mode` | `pauseMode` | `'full' / 'filesystem'` | 可省 | — |
| `created_at` | `createdAt` | `str` | 可省 | 格式 `date-time` |
| `updated_at` | `updatedAt` | `str` | 可省 | 格式 `date-time` |
| `started_at` | `startedAt` | `str` | 可省 | 格式 `date-time` |
| `metadata` | `metadata` | `dict[str, str]` | 可省 | — |
| `cpu` | `cpu` | `int 或 float` | 可省，仅读取 | — |
| `memory_size` | `memorySize` | `int` | 可省，仅读取 | 格式 `int32` |
| `disk_size` | `diskSize` | `int` | 可省，仅读取 | 格式 `int32` |
| `network` | `network` | `SandboxNetwork` | 可省 | — |
| `resource_tags` | `resourceTags` | `list[Tag]` | 可省 | — |
| `template_id` | `templateId` | `str` | 可省 | — |
| `template_name` | `templateName` | `str` | 可省 | — |
| `snapshot_id` | `snapshotId` | `str` | 可省 | — |
| `end_at` | `endAt` | `str` | 可省 | 格式 `date-time` |
| `timeout` | `timeout` | `int` | 可省 | 格式 `int64` |
| `on_timeout` | `onTimeout` | `LifecycleOnTimeout` | 必填 | — |
| `auto_resume` | `autoResume` | `bool` | 必填 | — |
| `idle_timeout` | `idleTimeout` | `int` | 可省 | 格式 `int64` |
| `paused_retention` | `pausedRetention` | `int` | 可省 | 格式 `int64` |

### `SandboxConnection`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `sandbox_id` | `sandboxId` | `str` | 必填 | 最少字符 `1` |
| `team_id` | `teamId` | `str` | 必填 | 最少字符 `1` |
| `state` | `state` | `SandboxState` | 必填 | — |
| `pause_mode` | `pauseMode` | `'full' / 'filesystem'` | 可省 | — |
| `created_at` | `createdAt` | `str` | 可省 | 格式 `date-time` |
| `updated_at` | `updatedAt` | `str` | 可省 | 格式 `date-time` |
| `started_at` | `startedAt` | `str` | 可省 | 格式 `date-time` |
| `metadata` | `metadata` | `dict[str, str]` | 可省 | — |
| `cpu` | `cpu` | `int 或 float` | 可省，仅读取 | — |
| `memory_size` | `memorySize` | `int` | 可省，仅读取 | 格式 `int32` |
| `disk_size` | `diskSize` | `int` | 可省，仅读取 | 格式 `int32` |
| `network` | `network` | `SandboxNetwork` | 可省 | — |
| `resource_tags` | `resourceTags` | `list[Tag]` | 可省 | — |
| `template_id` | `templateId` | `str` | 可省 | — |
| `template_name` | `templateName` | `str` | 可省 | — |
| `snapshot_id` | `snapshotId` | `str` | 可省 | — |
| `end_at` | `endAt` | `str` | 可省 | 格式 `date-time` |
| `timeout` | `timeout` | `int` | 可省 | 格式 `int64` |
| `on_timeout` | `onTimeout` | `LifecycleOnTimeout` | 必填 | — |
| `auto_resume` | `autoResume` | `bool` | 必填 | — |
| `idle_timeout` | `idleTimeout` | `int` | 可省 | 格式 `int64` |
| `paused_retention` | `pausedRetention` | `int` | 可省 | 格式 `int64` |
| `domain` | `domain` | `str` | 必填 | — |
| `access_token` | `accessToken` | `str` | 必填 | — |
| `traffic_access_token` | `trafficAccessToken` | `str` | 可省 | — |

### `SandboxConnectionEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | 最少字符 `1` |
| `sandbox` | `sandbox` | `SandboxConnection` | 必填 | — |

### `SandboxEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | 最少字符 `1` |
| `sandbox` | `sandbox` | `Sandbox` | 必填 | — |

### `SandboxError`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |

### `SandboxList`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | 最少字符 `1` |
| `sandboxes` | `sandboxes` | `list[Sandbox]` | 必填 | — |
| `max_results` | `maxResults` | `int` | 必填 | ≥ `1`，≤ `100`，格式 `int32` |
| `next_token` | `nextToken` | `str` | 可省 | 最少字符 `1` |

### `SandboxNetwork`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `allow_public_traffic` | `allowPublicTraffic` | `bool` | 可省 | — |
| `mask_request_host` | `maskRequestHost` | `str` | 可省 | — |
| `allow_internet_access` | `allowInternetAccess` | `bool` | 可省 | — |
| `allow_out` | `allowOut` | `list[str]` | 可省 | — |
| `deny_out` | `denyOut` | `list[str]` | 可省 | — |

### `SandboxState`

`'running' / 'pausing' / 'paused' / 'resuming' / 'snapshotting' / 'pause_fail' / 'resume_fail' / 'snapshot_failed' / 'terminated'`。

### `SandboxVolumeMount`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | `name` | `str` | 必填 | 最少字符 `1` |
| `path` | `path` | `str` | 必填 | 正则 `^/` |

name 是当前 Team 下的卷名。path 使用规范化绝对路径，同一请求可多次绑定同一卷，每个目录只能出现一次。根目录、系统目录和隐藏目录禁止挂载，服务还会校验现有绑定和卷身份配置。

### `SnapshotEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |
| `snapshot` | `snapshot` | `E2BSnapshot` | 必填 | — |

### `SnapshotListResponse`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `snapshots` | `snapshots` | `list[E2BSnapshot]` | 必填 | — |
| `next_token` | `nextToken` | `str` | 可省 | — |
| `max_results` | `maxResults` | `int` | 可省 | 格式 `int32` |

### `TLSConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `max_version` | `maxVersion` | `str` | 可省 | — |
| `min_version` | `minVersion` | `str` | 可省 | — |
| `cipher_suites` | `cipherSuites` | `list[str]` | 可省 | — |

### `Tag`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `tag_key` | `tagKey` | `str` | 必填 | 最少字符 `1` |
| `tag_value` | `tagValue` | `str` | 必填 | — |

### `TeamEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |
| `team` | `team` | `E2BTeam` | 必填 | — |

### `TeamQuotaEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `quota` | `quota` | `Quota` | 必填 | — |
| `usage` | `usage` | `QuotaUsage` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |

### `TeamQuotaInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `cpu` | `cpu` | `int 或 float` | 可省 | ≥ `-1`，格式 `float`，须为 `1` 的整数倍 |
| `memory_size` | `memorySize` | `int` | 可省 | ≥ `-1`，格式 `int32` |
| `instance_count` | `instanceCount` | `int` | 可省 | 格式 `int32` |
| `scaling_cpu_per_minute` | `scalingCpuPerMinute` | `int / None` | 可省 | 格式 `int64` |
| `create_snapshot_concurrency` | `createSnapshotConcurrency` | `int` | 可省 | 格式 `int32` |
| `pause_concurrency` | `pauseConcurrency` | `int` | 可省 | 格式 `int32` |
| `resume_concurrency` | `resumeConcurrency` | `int` | 可省 | 格式 `int32` |
| `create_sandbox_concurrency` | `createSandboxConcurrency` | `int` | 可省 | 格式 `int32` |

### `TemplateBuildStep`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `type` | `type` | `'USER' / 'WORKDIR' / 'ENV' / 'RUN'` | 必填 | — |
| `args` | `args` | `list[str]` | 必填 | 每项正则 `^[^\u0000]*$` |

各步骤按数组顺序执行，args 的每一项都是字符串且不含 NUL。非空步骤仅适用于 linux-amd64，服务归一化后的 steps JSON 上限为 16 KiB。

| type | args 的值及顺序 |
| --- | --- |
| `USER` | 用户名或十进制 UID，可附同类型的组，如 `app:app` 或 `1000:1000`。可选第二项是字符串 `"true"` 或 `"false"`，控制免密 sudo。 |
| `WORKDIR` | 一个非空路径。相对路径基于当前工作目录，初始目录为根目录。 |
| `ENV` | 一对或多对键和值，项数为偶数，例如 `["MODE", "test"]`。键符合 `^[A-Za-z_][A-Za-z0-9_]*$`，值允许空字符串，不能含 CR、LF 或 NUL。 |
| `RUN` | 第一项为非空命令，可选第二项为本条命令使用的用户名或十进制 UID。省略或传空字符串沿用当前用户。 |

### `TemplateCacheEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |
| `template_cache` | `templateCache` | `PublicTemplateCache` | 必填 | — |

### `TemplateEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |
| `template` | `template` | `PublicTemplate` | 必填 | — |

### `UpdateApiKeyInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | `name` | `str` | 可省 | — |
| `status` | `status` | `str` | 可省 | — |
| `expire_time` | `expireTime` | `str` | 可省 | — |
| `ip_whitelist` | `ipWhitelist` | `list[IPConfig] / None` | 可省 | — |
| `ip_blacklist` | `ipBlacklist` | `list[IPConfig] / None` | 可省 | — |
| `allowed_vpcs` | `allowedVpcs` | `list[str] / None` | 可省 | — |

### `UpdateCustomDomainInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `description` | `description` | `str` | 可省 | — |
| `cert_config` | `certConfig` | `CertConfig` | 可省 | — |
| `tls_config` | `tlsConfig` | `TLSConfig` | 可省 | — |

### `UpdateNetworkRequest`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `allow_out` | `allowOut` | `list[str]` | 可省 | — |
| `deny_out` | `denyOut` | `list[str]` | 可省 | — |
| `allow_internet_access` | `allowInternetAccess` | `bool` | 可省 | — |
| `rules` | `rules` | `NetworkRules` | 可省 | — |

### `UpdateSandboxRequest`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `timeout` | `timeout` | `int` | 可省 | ≥ `1`，≤ `604740` |
| `idle_timeout` | `idleTimeout` | `int / None` | 可省 | ≥ `1`，格式 `int64` |
| `network` | `network` | `UpdateNetworkRequest` | 可省 | — |
| `volume_mounts` | `volumeMounts` | `list[SandboxVolumeMount]` | 可省 | 最少项 `1`，最多项 `50`，元素唯一 |

### `UpdateTeamInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `description` | `description` | `str` | 可省 | — |
| `name` | `name` | `str` | 可省 | — |
| `resource_group_id` | `resourceGroupId` | `str` | 可省 | — |
| `qos` | `qos` | `'economy' / 'default' / 'performance'` | 可省 | — |

### `UpdateVolumeInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `oss_volume_config` | `ossVolumeConfig` | `OSSVolumeConfig` | 可省 | — |
| `role` | `role` | `str / None` | 可省 | — |
| `vpc_config` | `vpcConfig` | `dict / None` | 可省 | — |
| `vpc_config.vpc_id` | `vpcId` | `str` | 必填 | — |
| `vpc_config.security_group_id` | `securityGroupId` | `str` | 必填 | — |
| `vpc_config.v_switch_ids` | `vSwitchIds` | `list[str]` | 必填 | 最少项 `1` |
| `agentic_bucket_volume_config` | `agenticBucketVolumeConfig` | `AgenticBucketVolumeConfig` | 可省 | — |
| `juice_fs_volume_config` | `juiceFsVolumeConfig` | `JuiceFSVolumeConfig` | 可省 | — |
| `agentic_fs_volume_config` | `agenticFsVolumeConfig` | `dict` | 可省 | — |
| `agentic_fs_volume_config.server_addr` | `serverAddr` | `str` | 必填 | — |
| `agentic_fs_volume_config.user_id` | `userId` | `int` | 可省 | 格式 `int32` |
| `agentic_fs_volume_config.group_id` | `groupId` | `int` | 可省 | 格式 `int32` |

### `UpdateWarmPoolInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `capacity_policy` | `capacityPolicy` | `WarmPoolCapacityPolicyInput` | 必填 | — |

### `VPCConfig`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `vpc_id` | `vpcId` | `str` | 可省 | — |
| `security_group_id` | `securityGroupId` | `str` | 可省 | — |
| `v_switch_ids` | `vSwitchIds` | `list[str]` | 可省 | — |

### `VolumeEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |
| `volume` | `volume` | `E2BVolume` | 必填 | — |

### `VolumeMounts`

`list[SandboxVolumeMount]`。最多项 `50`，元素唯一

### `WarmPoolCapacityPolicy`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `min_ready_sandboxes` | `minReadySandboxes` | `int` | 可省 | 格式 `int64` |
| `scheduled_policies` | `scheduledPolicies` | `list[WarmPoolScheduledPolicy]` | 可省 | — |

### `WarmPoolCapacityPolicyInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `min_ready_sandboxes` | `minReadySandboxes` | `int` | 必填 | 格式 `int64` |
| `scheduled_policies` | `scheduledPolicies` | `list[WarmPoolScheduledPolicyInput]` | 可省 | — |

### `WarmPoolEnvelope`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `code` | `code` | `str` | 必填 | — |
| `message` | `message` | `str` | 必填 | — |
| `request_id` | `requestId` | `str` | 必填 | — |
| `warm_pool` | `warmPool` | `PublicWarmPool` | 必填 | — |

### `WarmPoolScheduledPolicy`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | `name` | `str` | 可省 | — |
| `schedule_expression` | `scheduleExpression` | `str` | 可省 | — |
| `start_time` | `startTime` | `str` | 可省 | — |
| `end_time` | `endTime` | `str` | 可省 | — |
| `time_zone` | `timeZone` | `str` | 可省 | — |
| `target` | `target` | `int` | 可省 | 格式 `int64` |

### `WarmPoolScheduledPolicyInput`

| Python 字段 | wire 字段 | 类型或子结构 | 出现条件 | 约束 |
| --- | --- | --- | --- | --- |
| `name` | `name` | `str` | 必填 | — |
| `schedule_expression` | `scheduleExpression` | `str` | 必填 | — |
| `start_time` | `startTime` | `str` | 可省 | — |
| `end_time` | `endTime` | `str` | 可省 | — |
| `time_zone` | `timeZone` | `str` | 可省 | — |
| `target` | `target` | `int` | 必填 | 格式 `int64` |
