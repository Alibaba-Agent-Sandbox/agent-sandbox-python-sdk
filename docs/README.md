# 使用 Agent Sandbox Python SDK 0.0.1

`0.0.1` 分支的 Python 包版本为 `0.0.1`，导入名为 `agent_sandbox_sdk`。使用 Python 3.10 或更高版本，在该分支的源码根目录执行 `python -m pip install .`。如已取得对应 wheel，也可把本地 wheel 文件路径交给 `python -m pip install`。

本文适用于 `0.0.1` 分支上使用 `Team.create(team_name=...)` 的安装包。[从 preview 升级时的方法差异](versions.md)

## 从模板创建实例

准备一个已就绪的二代 Linux 模板。配置有权在对应 Team 创建、查询和删除实例的 RAM 身份。SDK 默认读取阿里云凭据链，也支持通过 `credential=` 传入已有的 `alibabacloud_credentials.client.Client`。[配置角色、STS 或访问密钥](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

将 `SANDBOX_POP_ENDPOINT` 设为已开放本版本 Sandbox 服务的地域端点，将 `SANDBOX_TEAM_ID` 和 `SANDBOX_TEMPLATE_ID` 设为要使用的 Team 和模板 ID。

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

可从 `template_id`、`template_name`、`snapshot_id` 和 `snapshot_name` 中选一个创建来源。`sb.sandbox_id` 是新实例的 ID。`sb.kill()` 释放这个实例，模板可继续使用。

创建或连接已有实例后，`sb.result` 保存本次连接信息。在这个版本中，执行命令、读写文件或打开终端还需要该实例的实际 envd 版本和 HTTPS 地址。先在实例有效期内取得这两项信息，再按下面的方式使用它。缺少连接信息时，数据操作会抛出 `DataConnectionUnavailable`。[命令、文件和终端](data.md) · [判断实例状态](sandbox-states.md)

```python
def run_on_existing(client, sb, envd_version, envd_url):
    data = client.Sandbox(
        connection=sb.result,
        envd_version=envd_version,
        envd_url=envd_url,
    )
    return data.commands.run("printf ready").stdout
```

## 查询团队

下面的调用需要目标地域的 `sandbox:ListTeams` 权限。用上一节的客户端读取当前身份可见的 ID 和团队名称。

```python
pages = client.Team.list(page_size=10)
while pages.has_next:
    for team in pages.next_items():
        print(team.team_id, team.team_name)
```

`next_items()` 读取一页。没有可见记录时循环不输出内容。异步列表同样返回分页器，在协程里用 `await client.AsyncTeam.list(page_size=10).next_items()` 读取第一页。

## 控制参数与错误

使用 `client.Template` 管理模板，`client.Sandbox` 管理实例，`Team`、`Quota`、`ApiKey` 管理团队、配额和团队凭据。`Volume`、`Snapshot`、`TemplateCache` 和 `WarmPool` 分别管理存储卷、快照、模板缓存和预热池。异步入口在资源名之前加 `Async`，例如 `client.AsyncSandbox`。

参数使用下划线命名，如 `team_name`、`template_id` 和 `volume_name`，可用 `help(client.Team.create)` 查看方法签名和参数。各列表方法的页大小参数可能是 `page_size` 或 `max_results`。查询模板缓存时请向 `client.TemplateCache.list` 传入 `team_id`。

省略可选参数时 SDK 不发送该字段。只有支持空值的字段才能显式传入 `None`。用 `request_timeout` 指定单次控制调用的客户端超时（秒），用 `api_headers` 指定额外请求头。调用失败时可从 `CloudApiError` 读取 `code` 和 `request_id`。写操作超时后，先用资源 ID 或名称查询结果，再决定是否重试。

## 上传本地文件

下面的 `sb` 是已连接到 envd 的实例。`local_path` 指向本机文件，`remote_path` 指向实例内有写权限的位置。`FileContent.open` 在上传期间保持文件打开，退出 `with` 后关闭。

```python
from agent_sandbox_sdk import FileContent


def upload_file(sb, local_path, remote_path):
    with FileContent.open(local_path) as source:
        return sb.files.write(remote_path, source)
```

`sb.files.write(remote_path, "report.pdf")` 会写入文本 `report.pdf`。需要在内存中读取一个小文件时，可用 `FileContent.from_path(local_path)` 取得字节。已有标准 Base64 内容时，可用 `FileContent.from_base64(encoded)` 解码。
