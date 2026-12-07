# 使用 Agent Sandbox Python SDK 预览版

使用 Python 3.10 或更高版本。在 SDK 源码目录运行 `python -m pip install .`，或用 `python -m pip install <wheel 文件路径>` 安装已有的 wheel。预览版的包版本为 `0.0.1rc0`，导入名为 `agent_sandbox_sdk`。

按方法查看参数和真实输出，或直接运行文件上传、异步批处理、终端和凭据管理示例。[逐方法手册](preview-methods.md) · [Python 示例](../examples/README.md)

## 创建实例、运行命令与清理

运行前，设置目标 Team 的 ID（`SANDBOX_TEAM_ID`）和该 Team 中已就绪的二代 Linux 模板 ID（`SANDBOX_TEMPLATE_ID`）。Team ID 可以向管理员获取，也可以用下文的 `Team.list()` 查询。已有这个 Team 的 API Key 时，通过运行环境设置 `SANDBOX_API_KEY`。

只用 RAM 凭据时，身份需要该 Team 的 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey` 权限。SDK 会尝试使用唯一有效且能读取完整值的 Key。找不到、找到多个或只能读到掩码时，请配置所选的 Key。[配置 Team API Key](configuration.md#配置-team-api-key)

```python
import os
from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
api_key = os.environ.get("SANDBOX_API_KEY") or None
client = AgentSandbox(
    endpoint="sandbox.cn-hangzhou.aliyuncs.com",
    api_key=api_key,
    api_key_team_id=team_id if api_key else None,
)
sb = client.Sandbox.create(team_id=team_id, template_id=os.environ["SANDBOX_TEMPLATE_ID"], timeout=120)
try:
    print(sb.sandbox_id)
    print(sb.commands.run("printf ready").stdout)
finally:
    sb.kill()
```

程序打印实例 ID 和 `ready`，最后释放实例。使用标准地域地址时，`create()` 和 `connect()` 返回的实例可以直接执行命令、读写文件和使用终端。[命令、终端和文件](data.md)

要保留文件和进程，可以暂停支持完整暂停的实例，稍后重连。用 `sb.pause()` 暂停，用 `sb.connect()` 恢复，恢复后继续从 `sb.files` 读取文件。若要让 VPC 中的其他客户端访问实例内的 TCP 服务，还需在账号开通入站 VPC，并在创建实例时配置它。[模板管理](preview-methods.md#template) · [四层端点](preview-methods.md#sandboxallocate_l4_endpoint) · [Sandbox 状态说明](sandbox-states.md)

## 从快照恢复文件

在自己的临时实例 `sb` 上独立运行此例。`marker` 填一个新的快照名称，`team_name` 填该实例所属 Team 的名称。先写入文件，再创建快照。

```python
sb.files.write("/tmp/sdk-gen2-roundtrip", b"hello from the snapshot\n")
result = client.Snapshot.create(
    team_id=team_id, sandbox_id=sb.sandbox_id, name=marker, request_timeout=90,
)
snapshot_id = result.snapshot.snapshot_id
```

`client.Snapshot.get_info(snapshot_id, team_id=team_id).snapshot.status` 为 `"Available"` 后，可以按快照全名创建另一个实例。

```python
copy = client.Sandbox.create(team_id=team_id, snapshot_name=f"{team_name}/{marker}", timeout=480)
try:
    print(copy.sandbox_id != sb.sandbox_id)
    print(bytes(copy.files.read("/tmp/sdk-gen2-roundtrip", format="bytes")))
finally:
    copy.kill()
```

**杭州二代实例实测输出**

```text
True
b'hello from the snapshot\n'
```

释放源实例请调用 `sb.kill()`。快照可单独保留，需要删除时调用 `client.Snapshot.delete(snapshot_id, team_id=team_id)`。

## 查询云资源

查询团队列表需要目标地域的 `sandbox:ListTeams` 权限。SDK 会读取已配置的角色、STS 临时凭据或访问密钥。也可以通过 `credential=` 传入 `alibabacloud_credentials.client.Client`。下面以杭州为例。[阿里云凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", request_timeout=10)
pages = client.Team.list(max_results=10)
while pages.has_next:
    for team in pages.next_items():
        print(team.team_id, team.name)
```

每行输出一个可见 Team 的 ID 和名称。当前页为空时没有记录输出。异步列表也立即返回分页器，在协程里调用 `await client.AsyncTeam.list(max_results=10).next_items()` 可读取第一页。

## 控制参数与错误

`Team`、`Quota` 和 `ApiKey` 用于管理团队、配额和凭据。要创建卷或快照，用 `Volume` 或 `Snapshot`。要预热二代模板，用 `WarmPool`。异步入口使用 `Async` 前缀，如 `client.AsyncSandbox`。自定义域名、资源组、资源标签、指标和资源用量通过相应的阿里云 POP API 管理或查询。[原生 POP 操作](configuration.md#原生-pop-操作)

Python 参数和配置字典使用小写加下划线。创建 Team 使用 `name`，按模板 ID 创建 Sandbox 使用 `template_id`，每页条数使用 `max_results`。用户自定义的环境变量、请求头和元数据键保留原样。可用 `help(client.Team.create)` 查看方法签名。

只有允许空值的字段才可传 `None`。例如 `Sandbox.connect()` 省略 `timeout` 时，连接后的实例时限为 300 秒。`Sandbox.get_info()` 返回的 `started_at`、`end_at` 分别是启动和到期时间，以 `Z` 结尾表示 UTC。

资源方法用 `request_timeout` 设置单次请求的超时（秒）。默认连接超时为 5 秒，读、写和等待可用连接各为 10 秒。传正数可把各项设为同一时限，传 `0` 可关闭这些超时。一次 SDK 调用可能包含多个请求，实际等待时间可能更长。可在单次调用中覆盖 `request_timeout` 和 `api_headers`。[实例内命令和文件的超时](data.md)

调用失败时，可从 `CloudApiError` 读取 `code`、`request_id`、`status_code` 和响应头。只读查询遇到 `Retry-After` 时可按提示稍后重试。SDK 不会自动重试写操作。

创建卷或快照超时，或没有拿到 ID 时，先按唯一的卷名，或按源实例和快照名查询。查到已创建的资源即可继续使用，避免重复创建。

## 上传本地文件

下面的 `sb` 是已连接到 envd 的实例。`local_path` 指向本机文件，`remote_path` 指向实例内有写权限的位置。`FileContent.open` 在上传期间保持文件打开，退出 `with` 后关闭。

```python
from agent_sandbox_sdk import FileContent


def upload_file(sb, local_path, remote_path):
    with FileContent.open(local_path) as source:
        return sb.files.write(remote_path, source)
```

`sb.files.write(remote_path, "report.pdf")` 会写入文本 `report.pdf`。需要在内存中读取一个小文件时，可用 `FileContent.from_path(local_path)` 取得字节。已有标准 Base64 内容时，可用 `FileContent.from_base64(encoded)` 解码。
