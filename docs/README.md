# 使用 Agent Sandbox Python SDK 0.0.1

本指南适用于从 `0.0.1` 分支安装、用 `Team.create(team_name=...)` 创建团队的 SDK。使用 Python 3.10 或更高版本，在源码目录运行 `python -m pip install .`。如果已经下载 wheel，把 `.` 换成该文件的路径。[从 preview 升级时的方法差异](versions.md)

## 从模板创建实例

准备一个已就绪的二代 Linux 模板，以及有权在其团队（Team）中创建、查询和删除实例的 RAM 身份。SDK 默认使用已配置的阿里云凭据。已有凭据客户端时，可用 `AgentSandbox(endpoint=..., credential=...)` 传入 `alibabacloud_credentials.client.Client`。[配置角色、STS 或访问密钥](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

示例从三个环境变量读取参数。

| SDK 参数 | 环境变量 | 要填的值 |
| --- | --- | --- |
| `endpoint` | `SANDBOX_POP_ENDPOINT` | 支持本 SDK 的地域服务地址 |
| `team_id` | `SANDBOX_TEAM_ID` | 模板所属的团队 ID |
| `template_id` | `SANDBOX_TEMPLATE_ID` | 已就绪的模板 ID |

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
sb = client.Sandbox.create(
    team_id=os.environ["SANDBOX_TEAM_ID"],
    template_id=os.environ["SANDBOX_TEMPLATE_ID"],
    timeout=120,
)
try:
    print(sb.sandbox_id, sb.get_info().state)
finally:
    sb.kill()
```

`create` 每次从 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 中选一个。返回的 `sb.sandbox_id` 是新实例 ID。`sb.kill()` 释放实例，模板可继续使用。

要在实例中执行命令或读写文件，请在释放前用 `sb.result`、同一实例的 `envd_version` 和 `envd_url` 连接。[命令、文件和终端](data.md) · [判断实例状态](sandbox-states.md)

## 查询团队

用上面的 `client` 分页读取团队 ID 和名称。调用需要目标地域的 `sandbox:ListTeams` 权限。

```python
pages = client.Team.list(page_size=10)
while pages.has_next:
    for team in pages.next_items():
        print(team.team_id, team.team_name)
```

`next_items()` 每次返回一页团队。异步读取第一页可用 `await client.AsyncTeam.list(page_size=10).next_items()`。

## 选择方法和参数

| 要做的事 | 从哪里调用 |
| --- | --- |
| 管理模板和实例 | `client.Template`、`client.Sandbox` |
| 管理团队、配额和团队凭据 | `client.Team`、`client.Quota`、`client.ApiKey` |
| 管理存储卷和快照 | `client.Volume`、`client.Snapshot` |
| 管理模板缓存和预热池 | `client.TemplateCache`、`client.WarmPool` |

在 Python 中用 `help(client.Team.create)` 查看参数。异步方法在资源名前加 `Async`，例如 `client.AsyncSandbox.create`。每页条数在 `Team.list` 中用 `page_size`，在 `Sandbox.list` 中用 `max_results`。查询模板缓存时要传 `client.TemplateCache.list(team_id=team_id)`。

`WarmPool.create()`、`WarmPool.get_info()` 和 `TemplateCache.delete()` 的结果都可以直接读 `result.code`、`result.message`、`result.request_id`。可选值缺失时为 `None`。请求 ID 优先取返回正文中的值，正文省略时取响应头中的值。

没有要填写的可选参数时直接省略。只有允许空值的参数才可传 `None`。用 `request_timeout` 设置单次请求的超时秒数，`api_headers` 可传额外的请求头。遇到 `CloudApiError` 可读取 `code` 和 `request_id`。创建或更新超时后，先按 ID 或名称查询资源，再决定是否重试。

如果查询实例时收到 `InvalidAction.NotFound`，请确认 `endpoint` 对应的地域已经开放该方法。

## 上传本地文件

下面的 `sb` 已连接到运行中的实例。`local_path` 是本机文件路径，`remote_path` 是实例内有写权限的目标路径。

```python
from agent_sandbox_sdk import FileContent


def upload_file(sb, local_path, remote_path):
    with FileContent.open(local_path) as source:
        return sb.files.write(remote_path, source)
```

`sb.files.write(remote_path, "report.pdf")` 会写入文本 `report.pdf`。需要在内存中读取一个小文件时，可用 `FileContent.from_path(local_path)` 取得字节。已有标准 Base64 内容时，可用 `FileContent.from_base64(encoded)` 解码。
