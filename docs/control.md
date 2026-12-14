# 控制方法、参数与返回值

本版的域名、资源组变更、指标和资源用量使用所在地域的 Sandbox/2026-08-20 接口。其他控制方法请使用已开放 `2026-12-15` API 的地域。若遇到 `InvalidVersion`，可先用团队列表检查地域支持情况。[检查地域](README.md#判断地域是否提供此版本)

## 按任务查找方法

| 任务 | 方法入口 |
| --- | --- |
| 创建、连接、查询、暂停或释放实例 | [Sandbox](#sandbox) |
| 创建、查询、更新或删除模板 | [Template](#template) |
| 管理团队和团队凭据 | [Team](#team) · [ApiKey](#apikey) |
| 查询或调整团队配额 | [Quota](#quota) |
| 管理卷和实例快照 | [Volume](#volume) · [Snapshot](#snapshot) |
| 管理自定义域名、移动团队资源组、查询指标和用量 | [CustomDomain](#customdomain) · [ResourceGroup](#resourcegroup) · [Metrics](#metrics) · [ResourceUsage](#resourceusage) |
| 执行命令、操作文件和终端 | [实例方法](data-examples.md) |

## 如何调用资源方法

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
```

把示例中的资源 ID 和镜像地址 `image` 换成自己的值。创建 OSS 卷时，`oss_volume_config={"bucket_name": "你的存储桶名称", "endpoint": "oss-cn-hangzhou.aliyuncs.com"}`，`role_arn` 是用于挂载的角色 ARN。设置配额时，`cpu_limit` 以 vCPU 为单位，`memory_limit_mb` 以 MB 为单位。

异步查询用 `await client.AsyncTeam.get_info(...)`。同步和异步的 `list(...)` 都直接返回分页器 `pages`。用 `pages.has_next` 判断是否还有下一页。

| 分页方法 | 入参 | 出参 |
| --- | --- | --- |
| `pages.next_items()`，异步为 `await pages.next_items()` | `request_timeout`、`api_headers`（均可省略） | 本页记录列表。例如 `Team.list` 对应 `list[TeamInfo]`。 |

在 `list(..., api_headers=headers)` 设置的请求头适用于每一页。用 `pages.next_items(api_headers=overrides)` 覆盖本页的同名请求头，其他请求头继续发送。下一页沿用列表的设置。

各方法还可传 `request_timeout`（请求超时秒数）和 `api_headers`（请求头字典）。支持 `client_token` 的地域允许在 24 小时内对同一次创建使用相同值和参数重试。

嵌套输入用字典填写，字段随各个方法列出。`[]` 表示列表项，`[host]` 表示按目标主机填写的规则。`env_vars` 和 `metadata` 中自定义的键保持原样。

Team、ApiKey、Template、Sandbox、Volume 和 Snapshot 列表都可以用 `max_results` 指定每页条数，用 `next_token` 续读。手动续读时保留原来的地域、Team、筛选条件和每页条数，原样传回上一页的非空游标。不要解析游标或在不同接口之间复用。CustomDomain 另支持按页码和每页条数查询。

### 读取请求 ID 和公共响应信息

创建或连接实例后读 `sb.result.api_metadata`。其他成功响应读 `result.api_metadata`，读取一页后用 `pages.last_metadata` 取得该页的信息。每次响应均可读取 `status_code` 和 `request_id`。

```python
from agent_sandbox_sdk import CloudApiError

try:
    client.Team.list(max_results=1).next_items()
except CloudApiError as error:
    print(error.status_code, error.code, error.request_id)
```

服务错误的 `error.code` 保留响应正文中的业务码类型。数字按数值读取，字符串按字符串读取，省略时为 `UNSET`。HTTP 状态码单独从 `error.status_code` 读取。

参数绑定时产生的本地异常没有云端请求 ID。服务已响应但必需字段缺失时，可从 `CloudResponseContractError` 读取 `field_path` 和当次请求 ID。实例内命令、文件和终端的错误使用相应的数据接口。[实例方法](data-examples.md)

出参表使用 Python 属性名。`可缺` 表示缺少该字段时读取为 `UNSET`，标明“缺值时为 None”的字段直接返回 `None`。嵌套字段的返回情况以父对象有值为前提，`[]` 表示列表中的一项。资源和列表项也可通过 `api_metadata`、`extra_fields` 读取响应信息和其他字段。

## Sandbox

<a id="sandboxcreate"></a>
- [`Sandbox.create`](sandbox.md#sandboxcreate)

<a id="sandboxlist"></a>
- [`Sandbox.list`](sandbox.md#sandboxlist)

<a id="sandboxget_info"></a>
- [`Sandbox.get_info`](sandbox.md#sandboxget_info)

<a id="sandboxupdate"></a>
- [`Sandbox.update`](sandbox.md#sandboxupdate)

<a id="sandboxpause"></a>
- [`Sandbox.pause`](sandbox.md#sandboxpause)

<a id="sandboxconnect"></a>
- [`Sandbox.connect`](sandbox.md#sandboxconnect)

<a id="sandboxkill"></a>
- [`Sandbox.kill`](sandbox.md#sandboxkill)

<a id="sandboxallocate_l4_endpoint"></a>
- [`Sandbox.allocate_l4_endpoint`](sandbox.md#sandboxallocate_l4_endpoint)


## Template

<a id="templatecreate"></a>
- [`Template.create`](template.md#templatecreate)

<a id="templatelist"></a>
- [`Template.list`](template.md#templatelist)

<a id="templateget_info"></a>
- [`Template.get_info`](template.md#templateget_info)

<a id="templateupdate"></a>
- [`Template.update`](template.md#templateupdate)

<a id="templatedelete"></a>
- [`Template.delete`](template.md#templatedelete)


## Team

<a id="teamcreate"></a>
- [`Team.create`](team.md#teamcreate)

<a id="teamlist"></a>
- [`Team.list`](team.md#teamlist)

<a id="teamget_info"></a>
- [`Team.get_info`](team.md#teamget_info)

<a id="teamupdate"></a>
- [`Team.update`](team.md#teamupdate)

<a id="teamdelete"></a>
- [`Team.delete`](team.md#teamdelete)


## ApiKey

<a id="apikeycreate"></a>
- [`ApiKey.create`](api-key.md#apikeycreate)

<a id="apikeylist"></a>
- [`ApiKey.list`](api-key.md#apikeylist)

<a id="apikeyget_info"></a>
- [`ApiKey.get_info`](api-key.md#apikeyget_info)

<a id="apikeyupdate"></a>
- [`ApiKey.update`](api-key.md#apikeyupdate)

<a id="apikeyreset"></a>
- [`ApiKey.reset`](api-key.md#apikeyreset)

<a id="apikeydelete"></a>
- [`ApiKey.delete`](api-key.md#apikeydelete)


## Quota

<a id="quotalist"></a>
- [`Quota.list`](quota.md#quotalist)

<a id="quotaget_info"></a>
- [`Quota.get_info`](quota.md#quotaget_info)

<a id="quotaupdate"></a>
- [`Quota.update`](quota.md#quotaupdate)

<a id="quotadelete"></a>
- [`Quota.delete`](quota.md#quotadelete)


## Volume

<a id="volumecreate"></a>
- [`Volume.create`](volume.md#volumecreate)

<a id="volumelist"></a>
- [`Volume.list`](volume.md#volumelist)

<a id="volumeget_info"></a>
- [`Volume.get_info`](volume.md#volumeget_info)

<a id="volumeupdate"></a>
- [`Volume.update`](volume.md#volumeupdate)

<a id="volumedelete"></a>
- [`Volume.delete`](volume.md#volumedelete)


## Snapshot

<a id="snapshotcreate"></a>
- [`Snapshot.create`](snapshot.md#snapshotcreate)

<a id="snapshotlist"></a>
- [`Snapshot.list`](snapshot.md#snapshotlist)

<a id="snapshotget_info"></a>
- [`Snapshot.get_info`](snapshot.md#snapshotget_info)

<a id="snapshotdelete"></a>
- [`Snapshot.delete`](snapshot.md#snapshotdelete)


## CustomDomain

<a id="customdomaincreate"></a>
- [`CustomDomain.create`](custom-domain.md#customdomaincreate)

<a id="customdomainlist"></a>
- [`CustomDomain.list`](custom-domain.md#customdomainlist)

<a id="customdomainget_info"></a>
- [`CustomDomain.get_info`](custom-domain.md#customdomainget_info)

<a id="customdomainupdate"></a>
- [`CustomDomain.update`](custom-domain.md#customdomainupdate)

<a id="customdomaindelete"></a>
- [`CustomDomain.delete`](custom-domain.md#customdomaindelete)


## ResourceGroup

<a id="resourcegroupchange"></a>
- [`ResourceGroup.change`](resource-group.md#resourcegroupchange)


## Metrics

<a id="metricsget_info"></a>
- [`Metrics.get_info`](metrics.md#metricsget_info)


## ResourceUsage

<a id="resourceusageget_info"></a>
- [`ResourceUsage.get_info`](resource-usage.md#resourceusageget_info)
