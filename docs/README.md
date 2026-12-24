# 使用 Agent Sandbox Python SDK 0.0.1

用 Python 3.10 或更高版本，在支持 `2026-12-15` API 的地域使用 0.0.1 候选版。[安装步骤](../README.md#从候选源码安装) · [从 preview 升级](versions.md)

| 想做什么 | 从哪里开始 |
| --- | --- |
| 从已就绪的模板创建实例、运行命令并释放 | [创建实例](#从模板创建实例写文件和执行命令) |
| 从镜像开始，等待构建、启动并清理 | [完整示例](template-to-sandbox.md) · [模板](template.md) · [配方](recipes.md) · [沙箱](sandbox.md) |
| 用 E2B 或模板专用接口访问实例 | [选择数据面插件](client-options.md#为沙箱选择数据面插件) |
| 管理数据与磁盘 | [快照](snapshot.md) · [存储卷](volume.md) |
| 管理团队与访问凭据 | [Team](team.md) · [API Key](api-key.md) · [配额](quota.md) |
| 配置域名、调整资源组 | [自定义域名](custom-domain.md) · [资源组](resource-group.md) |
| 了解团队的资源消耗 | [监控指标](metrics.md) · [资源用量](resource-usage.md) |
| 设置请求超时、代理和调试选项 | [客户端选项](client-options.md) |
| 分页读取列表，保存进度后继续 | [分页](pagination.md) |
| 配置 RAM 身份、了解方法所需权限 | [配置与权限](configuration.md) |
| 查一个控制方法的入参、出参或请求 ID | [控制方法手册](control.md) |
| 在已有实例中运行命令、操作文件或使用终端 | [命令、文件与终端](data.md) · [逐方法调用与返回](data-examples.md) |
| 判断暂停、恢复或终止状态 | [实例状态](sandbox-states.md) |
| 从 preview 迁移 | [逐方法变更](versions.md) |

如果尚未确认服务版本，可先[只读查询一次 Team](#判断地域是否提供此版本)。本版由 RAM 身份管理实例。命令和文件示例由 E2B 插件使用实例的 envd 令牌，无需向实例传递云账号的凭据。

## 从模板创建实例、写文件和执行命令

请先[安装 E2B 插件](client-options.md#为沙箱选择数据面插件)。选择一个已提供该 API 的地域和该 Team 中已就绪、运行 envd 的二代 Linux 模板。将地域主机名、Team ID 和模板 ID 分别设为 `SANDBOX_POP_ENDPOINT`、`SANDBOX_TEAM_ID`、`SANDBOX_TEMPLATE_ID`。使用对该 Team 有创建和删除 Sandbox 权限的 RAM 身份。SDK 默认读取阿里云凭据链，也可以用 `credential=` 传入已有的 `alibabacloud_credentials.client.Client`。[配置 RAM 凭据](configuration.md)

```python
import os

from agent_sandbox_e2b import E2BPlugin
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"], data_plane=E2BPlugin())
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

命令成功时打印 `ready`。`finally` 删除本次创建的实例，模板可继续使用。

对已有实例，沿用上面选择了 E2B 插件的客户端，调用 `sb = client.Sandbox.connect(sandbox_id, team_id=team_id)` 连接，然后用 `sb.commands`、`sb.files` 和 `sb.pty` 操作。异步代码用 `await client.AsyncSandbox.connect(...)` 和 `await sb.commands.run(...)`。若命令或文件方法抛出 `DataConnectionUnavailable`，请查看实例连接设置。[连接到实例](data.md) · [判断实例状态](sandbox-states.md)

## 查询团队

使用具有 `sandbox:ListTeams` 权限的 RAM 身份，可列出有权查看的团队 ID 和名称。

```python
pages = client.Team.list(max_results=10)
while pages.has_next:
    for team in pages.next_items():
        print(team.team_id, team.name)
```

每次 `next_items()` 读取一页。没有可见记录时不会打印任何行。异步列表也返回分页器，用 `await pages.next_items()` 读取一页。

### 判断地域是否提供此版本

下面是在杭州查询团队列表时收到的错误。

```python
from agent_sandbox_sdk import AgentSandbox, CloudApiError

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
try:
    client.Team.list(max_results=1).next_items()
except CloudApiError as exc:
    print((type(exc).__name__, exc.status_code, exc.code))
    # 向服务方查询本次请求时可提供 exc.request_id
```

```text
('CloudApiError', 400, 'InvalidVersion')
```

若所选地域尚未开放此版本，可继续使用 preview。

## 参数与错误

使用 `client.Sandbox` 和 `client.Template` 管理实例和模板。`Team`、`ApiKey` 和 `Quota` 分别管理团队、团队凭据和配额。`Volume` 和 `Snapshot` 分别管理存储卷和快照。每组都提供对应的 `Async` 入口。[逐方法参数和返回值](control.md)

参数使用下划线命名，如 `team_id`、`template_id`。按参数表区分省略和显式传入 `None`。客户端构造时可用 `request_timeout` 设置控制请求与新实例句柄的默认超时秒数，传 0 关闭该期限。也可逐次用 `request_timeout` 覆盖，用 `api_headers` 添加请求头。

失败时，`CloudApiError` 提供服务返回的 `code` 和 `request_id`。写操作超时后，请先查询资源状态。对于支持 `client_token` 的操作，重试同一请求应使用原来的值和相同参数。

## 上传本地文件

主 SDK 的 `FileContent` 在本机读取文件。上传时要用[已选择 E2B 插件的实例](client-options.md#为沙箱选择数据面插件)调用 `sb.files.write`。`local_path` 是本机文件路径，`remote_path` 是实例内可写的目标路径。

```python
from agent_sandbox_sdk import FileContent

def upload_file(sb, local_path, remote_path):
    with FileContent.open(local_path) as source:
        return sb.files.write(remote_path, source)
```

`sb.files.write(remote_path, "report.pdf")` 会写入文本 `report.pdf`。需要在内存中读取一个小文件时，可用 `FileContent.from_path(local_path)` 取得字节。已有标准 Base64 内容时，可用 `FileContent.from_base64(encoded)` 解码。

沙箱内的版本控制见 [Git 方法](git.md)。要配置连接、请求头、Cookie 或借用 HTTP 客户端，请看[客户端选项](client-options.md)。
