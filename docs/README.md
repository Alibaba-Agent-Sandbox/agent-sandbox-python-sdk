# 使用 Agent Sandbox Python SDK 预览版

使用 Python 3.10 或更高版本。在 SDK 源码目录运行 `python -m pip install .`，或用 `python -m pip install <wheel 文件路径>` 安装已有的 wheel。预览版的包版本为 `0.0.1rc0`，导入名为 `agent_sandbox_sdk`。

| 想做什么 | 从哪里开始 |
| --- | --- |
| 查一个方法的入参、出参和调用示例 | [逐方法手册](preview-methods.md) · [读取请求 ID 和响应信息](preview-methods.md#读取请求-id-和公共响应信息) |
| 配置 RAM 凭据或已有的 Team API Key | [凭据与权限](configuration.md) |
| 给客户端设置默认值，临时切换超时、代理、凭据或日志 | [设置客户端默认值和单次覆盖](client-options.md#设置客户端默认值和单次覆盖) |
| 用一个模板创建不同 CPU 和内存的实例 | [多规格模板](template-profiles.md) |
| 运行命令、读写文件或打开终端 | [命令、文件与终端](data.md) |
| 查询暂停、恢复或终止状态 | [Sandbox 状态](sandbox-states.md) |
| 运行完整示例 | [示例与运行命令](../examples/README.md) |

## 创建实例、运行命令与清理

运行前，设置目标 Team 的 ID（`SANDBOX_TEAM_ID`）和该 Team 中已就绪的 Linux 模板 ID（`SANDBOX_TEMPLATE_ID`）。Team ID 可以向管理员获取，也可以用下文的 `Team.list()` 查询。已有这个 Team 的 API Key 时，通过运行环境设置 `SANDBOX_API_KEY`。

本例按模板 ID 启动并省略 CPU 和内存，不需要模板读取权限。仅配置 RAM 时，在 Team 中查找已有 Key 需要 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey`。SDK 会尝试使用唯一有效且能读取完整值的 Key。找不到、找到多个或只能读到掩码时，请配置所选的 Key。[配置 Team API Key](configuration.md#配置-team-api-key)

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

支持完整暂停的实例可以用 `sb.pause()` 暂停，用 `sb.connect()` 恢复。恢复后可以继续读取原来的文件。[Sandbox 状态](sandbox-states.md)

要用同一个镜像准备多个 CPU 和内存组合，可以在创建模板时设置默认规格，并在启动实例时选档。[创建多规格模板](template-profiles.md)

## 从快照恢复文件

此例需要仍在运行且支持快照的 MicroSandbox 实例 `sb`。`marker` 填新的快照名，`team_name` 填实例所属团队的名称。本例随后读取快照详情，使用具备 `sandbox:CreateSnapshot` 和 `sandbox:GetSnapshot` 权限的 RAM 身份。仅使用 Team Key 时也可以创建快照、在清单中查找并按 ID 恢复。

```python
sb.files.write("/tmp/sdk-gen2-roundtrip", b"hello from the snapshot\n")
result = client.Snapshot.create(
    team_id=team_id, sandbox_id=sb.sandbox_id, name=marker, request_timeout=90,
)
snapshot_id = result.snapshot.snapshot_id
```

用快照 ID 查询当前状态。

```python
info = client.Snapshot.get_info(snapshot_id, team_id=team_id)
print(info.snapshot.status)
```

状态为 `Available` 后，可以分别按快照 ID 或名称恢复。按 ID 时传 `snapshot_id=snapshot_id`，按名称时传 `snapshot_name=f"{team_name}/{marker}"`。创建时只传其中一项。下例使用名称。

```python
copy = client.Sandbox.create(team_id=team_id, snapshot_name=f"{team_name}/{marker}", timeout=480)
try:
    print(copy.sandbox_id != sb.sandbox_id)
    print(bytes(copy.files.read("/tmp/sdk-gen2-roundtrip", format="bytes")))
finally:
    copy.kill()
```

**杭州实例实测输出**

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

Team 和 API Key 最多可查询 10000 页。如果最后一页仍有未读记录，`next_items()` 会抛出 `PaginationContractError`。可以从异常的 `last_result.teams` 或 `last_result.api_keys` 读取该页记录。

## 控制参数与错误

`Team`、`Quota` 和 `ApiKey` 用于管理团队、配额和凭据。要创建卷或快照，用 `Volume` 或 `Snapshot`。异步入口使用 `Async` 前缀，如 `client.AsyncSandbox`。可用 CustomDomain 管理自定义域名，ResourceGroup 变更 Team 的资源组，Metrics 和 ResourceUsage 查询监控与用量。资源标签操作使用阿里云原生 POP。[原生 POP 操作](configuration.md#原生-pop-操作)

Python 参数和配置字典使用小写加下划线。创建 Team 使用 `name`，按模板 ID 创建 Sandbox 使用 `template_id`，每页条数使用 `max_results`。用户自定义的环境变量、请求头和元数据键保留原样。每个方法当前可用的参数见[方法手册](preview-methods.md)。

参数表标明每个入参是否必填。只有类型中包含 `None` 的参数才接受显式 `None`。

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

沙箱内的版本控制见 [Git 方法](git.md)。要配置连接、请求头、Cookie 或借用 HTTP 客户端，请看[客户端选项](client-options.md)。
