# 使用 Agent Sandbox Python SDK 0.0.1

本指南适用于面向阿里云 `2026-12-15` API 的候选 SDK。请使用 Python 3.10 或更高版本。可通过 `help(client.Team.create)` 查看当前安装包接受的参数，本版本的团队名称参数为 `name`。[安装步骤](../README.md#从候选源码安装) · [从 preview 升级](versions.md)

## 从模板创建实例、写文件和执行命令

选择一个已提供该 API 的地域和该 Team 中已就绪的二代 Linux 模板。将地域主机名、Team ID 和模板 ID 分别设为 `SANDBOX_POP_ENDPOINT`、`SANDBOX_TEAM_ID`、`SANDBOX_TEMPLATE_ID`。使用对该 Team 有创建和删除 Sandbox 权限的 RAM 身份。SDK 默认读取阿里云凭据链，也可以用 `credential=` 传入已有的 `alibabacloud_credentials.client.Client`。[配置 RAM 凭据](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

```python
import os

from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
team_id = os.environ["SANDBOX_TEAM_ID"]
sb = client.Sandbox.create(
    team_id=team_id,
    template_id=os.environ["SANDBOX_TEMPLATE_ID"],
    timeout=120,
)
try:
    sb.files.write("/tmp/message.txt", "ready\n")
    print(sb.commands.run("cat /tmp/message.txt").stdout, end="")
finally:
    sb.kill()
```

命令成功时打印 `ready`。创建来源可以在 `template_id`、`template_name`、`snapshot_id` 或 `snapshot_name` 中任选一个。`finally` 删除这个实例，模板可以继续使用。

要访问已有实例，用 `sb = client.Sandbox.connect(sandbox_id, team_id=team_id)`。当标准地域服务返回实例信息并能提供 envd 版本时，即可使用 `sb.commands`、`sb.files`、`sb.pty`。异步代码通过 `await client.AsyncSandbox.connect(...)` 连接，然后用 `await sb.commands.run(...)` 执行命令。自定义地址或暂时无法连接 envd 时，请参考数据操作指南。[连接到实例](data.md) · [判断实例状态](sandbox-states.md)

## 查询团队

在有 `sandbox:ListTeams` 权限的 RAM 身份下，用上一节的客户端读取可见团队的 ID 和名称。

```python
pages = client.Team.list(max_results=10)
while pages.has_next:
    for team in pages.next_items():
        print(team.team_id, team.name)
```

每次 `next_items()` 读取一页。没有可见记录时不会打印任何行。异步列表也返回分页器，用 `await pages.next_items()` 读取一页。

### 判断地域是否提供此版本

下面是在杭州用有权列出 Team 的 RAM 身份运行这个版本时实际收到的错误。

```python
from agent_sandbox_sdk import AgentSandbox, CloudApiError

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
try:
    client.Team.list(max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

看到 `InvalidVersion` 时，请核实地域的 `2026-12-15` 服务可用性。仍使用旧地域服务的应用可留在 preview。

## 参数与错误

使用 `client.Sandbox` 和 `client.Template` 管理实例和模板。`Team`、`ApiKey` 和 `Quota` 分别管理团队、团队凭据和配额。`Volume`、`Snapshot`、`TemplateCache` 和 `WarmPool` 分别管理存储卷、快照、模板缓存和预热池。每组都提供对应的 `Async` 入口。[逐方法参数和返回值](control.md)

参数使用下划线命名，例如 `team_id`、`template_id` 和 `name`。可选参数省略时不发送。只有支持空值的字段才能显式传 `None`。对单次控制调用，可通过 `request_timeout` 设置客户端超时（秒），通过 `api_headers` 提供额外请求头。

失败时，`CloudApiError` 提供服务返回的 `code` 和 `request_id`。写操作超时后，请先查询资源状态。对于支持 `client_token` 的操作，重试同一请求应使用原来的值和相同参数。

## 上传本地文件

下面的 `sb` 是已连接到 envd 的实例。`local_path` 指向本机文件，`remote_path` 指向实例内有写权限的位置。`FileContent.open` 在上传期间保持文件打开，退出 `with` 后关闭。

```python
from agent_sandbox_sdk import FileContent


def upload_file(sb, local_path, remote_path):
    with FileContent.open(local_path) as source:
        return sb.files.write(remote_path, source)
```

`sb.files.write(remote_path, "report.pdf")` 会写入文本 `report.pdf`。需要在内存中读取一个小文件时，可用 `FileContent.from_path(local_path)` 取得字节。已有标准 Base64 内容时，可用 `FileContent.from_base64(encoded)` 解码。
