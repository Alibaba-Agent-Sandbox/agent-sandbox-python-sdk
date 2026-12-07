# 使用 Agent Sandbox Python SDK 预览版

`main` 分支的 `0.0.1-preview` 对接现行阿里云 Agent Sandbox 极速版服务。Python 包版本为 `0.0.1rc0`，导入名为 `agent_sandbox_sdk`。使用 Python 3.10 或更高版本，在该分支的源码根目录执行 `python -m pip install .`。如已取得对应 wheel，也可把本地 wheel 文件路径交给 `python -m pip install`。

需要查询某个方法时，手册提供 Python 参数、取值代码和运行输出。示例可直接运行，包含文件上传、异步批处理、终端监听、云资源查询和 Team Key 轮换。[逐方法手册](preview-methods.md) · [可运行的 Python 示例](../examples/README.md)

## 创建实例、运行命令与清理

运行前，设置目标 Team 的 ID（`SANDBOX_TEAM_ID`）和该 Team 中已就绪的二代 Linux 模板 ID（`SANDBOX_TEMPLATE_ID`）。Team ID 可以向管理员获取，也可以用下文的 `Team.list()` 查询。已有这个 Team 的 API Key 时，通过运行环境设置 `SANDBOX_API_KEY`。

只提供 Team ID 时，客户端用 RAM 在该 Team 查找唯一有效且可读取明文的已有 Key，需要 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey` 权限。未找到可用 Key、存在多个候选或服务只返回掩码时，请显式提供所选 Key。默认配置只查找已有凭据。[配置 Team API Key](configuration.md#配置-team-api-key)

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

程序输出实例 ID 和 `ready`，随后释放本次创建的实例。在标准地域地址上，`create()` 和 `connect()` 返回的实例都可以直接执行命令、读写文件、操作终端。SDK 会读取实例中文件与命令服务（envd）的版本和凭据。[命令、终端和文件](data.md)

要保留文件和进程，可以暂停支持完整暂停的实例，稍后重连。用 `sb.pause()` 暂停，用 `sb.connect()` 恢复，恢复后继续从 `sb.files` 读取文件。若要让 VPC 中的其他客户端访问实例内的 TCP 服务，还需在账号开通入站 VPC，并在创建实例时配置它。[模板管理](preview-methods.md#template) · [四层端点](preview-methods.md#sandboxallocate_l4_endpoint) · [Sandbox 状态说明](sandbox-states.md)

## 查询云资源

下面的只读示例需要所选地域的 `sandbox:ListTeams` RAM 权限。客户端使用阿里云官方凭据链，可以复用已配置的角色、STS 临时凭据或访问密钥，也可用 `credential=` 传入已有的 `alibabacloud_credentials.client.Client`。示例使用杭州 POP 端点。其他地域请使用对应的服务端点。[官方凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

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

可选业务参数按各方法的约定处理。只有允许空值的字段接受显式 `None`。例如，preview 的 `Sandbox.connect()` 省略 `timeout` 时，客户端会发送 `300`，用于设置连接后的实例时限（秒）。可从 `Sandbox.get_info()` 的结果读取服务返回的 `started_at`（实例启动时间）和 `end_at`（到期时间）。以 `Z` 结尾的时间使用 UTC。

各资源的控制方法都使用 `request_timeout` 设置客户端 HTTP 超时，单位为秒。缺省时，连接超时为 5 秒，读取、写入和等待连接池的超时各为 10 秒。传入正数会为这些阶段分别设置相同的时限，传 `0` 会关闭这些 HTTP 超时。一次调用可能经历多个阶段，经 RAM 查找 Team Key 也可能发出多个请求，因此调用总耗时可以超过该值。单次控制调用可覆盖客户端的 `request_timeout` 和 `api_headers`。实例内的命令和文件操作使用各自的 E2B 超时参数。[命令与文件的超时](data.md)

`CloudApiError` 提供 `status_code`、`code`、`request_id` 和响应头。服务返回 `Retry-After` 时，可据此安排下一次查询。控制方法没有通用的写入幂等键，也不会自动重发写请求。写入超时后请先查询资源，确认是否已生效。

创建卷后从 `result.volume.volume_id` 取 ID，创建快照后从 `result.snapshot.snapshot_id` 取 ID。如果创建超时或拿不到 ID，先按唯一卷名或按源实例和快照名查询，确认资源是否已经创建，再决定是否重试。

## 上传本地文件

下面的 `sb` 是已连接到 envd 的实例。`local_path` 指向本机文件，`remote_path` 指向实例内有写权限的位置。`FileContent.open` 在上传期间保持文件打开，退出 `with` 后关闭。

```python
from agent_sandbox_sdk import FileContent


def upload_file(sb, local_path, remote_path):
    with FileContent.open(local_path) as source:
        return sb.files.write(remote_path, source)
```

`sb.files.write(remote_path, "report.pdf")` 会写入文本 `report.pdf`。需要在内存中读取一个小文件时，可用 `FileContent.from_path(local_path)` 取得字节。已有标准 Base64 内容时，可用 `FileContent.from_base64(encoded)` 解码。
