# 使用 Agent Sandbox Python SDK 0.0.1

本指南使用面向 POP `2026-12-15` 的候选 SDK，要求 Python 3.10 或更高版本。请从候选源码根目录执行 `python -m pip install .`，或安装由同一源码构建的 wheel，导入名为 `agent_sandbox_sdk`。较早的源码也使用包版本 `0.0.1`，可通过 `Team.create` 和 `Team.list` 的签名识别。[候选版安装步骤](../README.md#从候选源码安装) · [区分两个同版本号的安装包](versions.md#安装和凭据)

将 `SANDBOX_POP_ENDPOINT` 设为阿里云已提供 `2026-12-15` API 的地域主机名。只读的团队查询可验证当前身份对该操作的权限及地域对该 API 版本的支持。各操作的字段、返回和迁移条件见[控制方法参考](control.md)和[从 preview 迁移](versions.md)。

## 查询云资源

下面的只读示例需要所选地域的 `sandbox:ListTeams` RAM 权限。客户端使用阿里云官方凭据链，可以复用已配置的角色、STS 临时凭据或访问密钥，也可用 `credential=` 传入已有的 `alibabacloud_credentials.client.Client`。示例读取所配置的地域端点。[官方凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

```python
import os
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"], request_timeout=10)
pages = client.Team.list(max_results=10)
while pages.has_next:
    for team in pages.next_items():
        print(team.team_id, team.name)
```

每行输出一个可见 Team 的 ID 和名称。当前页为空时没有记录输出。异步列表也立即返回分页器，在协程里调用 `await client.AsyncTeam.list(max_results=10).next_items()` 可读取第一页。

### 如何识别当前地域的版本

2026-12-04 使用杭州 POP 主机和有权列出 Team 的 RAM 身份时，下面是从 `0.0.1` 安装包执行的只读调用与输出。旧服务接受同一身份查询。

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

## 在支持该 API 的地域创建实例

本分支的控制调用均使用 RAM 凭据。需要具备所选 Team 的 Sandbox 创建、查询和删除权限，并提供该 Team 可用的模板 ID。新版创建来源可选 `template_id`、`template_name`、`snapshot_id` 或 `snapshot_name`，每次指定一种。下面的环境变量供示例读取。`SANDBOX_POP_ENDPOINT` 为阿里云提供该版本 API 的地域主机名，`SANDBOX_TEAM_ID` 和 `SANDBOX_TEMPLATE_ID` 为有权使用的资源 ID。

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

这个示例读取新实例的 ID 和状态，最后删除自己创建的实例。`sb.result` 保存创建响应。新版控制合同缺少真实 envd 版本和完整路由。需要运行命令、传文件或使用终端时，要在实例仍可用时从平台取得该实例的真实版本、可信 envd 地址，以及含实例令牌的连接结果。

```python
def run_on_existing(client, connection, envd_version, envd_url):
    data = client.Sandbox(
        connection=connection,
        envd_version=envd_version,
        envd_url=envd_url,
    )
    return data.commands.run("printf ready").stdout
```

`connection` 取自同一个实例的成功创建或连接响应 `sb.result`。本地绑定可复用该结果，缺少必需字段时数据调用会抛出 `DataConnectionUnavailable`。需要生成外部上传、下载 URL 时，还需在绑定时传入单独确认过的 `envd_direct_url`。受保护的业务端口使用该端口的流量令牌。实例生命周期与 envd 健康可分别查询。[数据接口与连接条件](data.md) · [Sandbox 状态说明](sandbox-states.md)

## 控制参数与错误

客户端按九类资源提供控制方法，可通过 `client.Team`、`client.ApiKey`、`client.Quota`、`client.Template`、`client.Sandbox`、`client.TemplateCache`、`client.WarmPool`、`client.Snapshot`、`client.Volume` 访问。异步入口添加 `Async` 前缀，例如 `client.AsyncTeam`。Python 参数按公开 wire 字段拼写，例如 `teamId → team_id`，`templateId → template_id`，`name → name`。创建 Team 和 API Key 使用 `name`。

自定义域名和证书、资源组、资源标签、指标与资源用量使用对应的阿里云原生 POP 操作。已有资源仍可使用各自的字段，例如 `Team.list(resource_group_id=...)`、`Snapshot.create(..., resource_tags=...)` 和 `Quota.get_info(...).usage`。[按任务选择原生 POP 操作](versions.md#自定义域名资源治理和监控)

可选参数省略时不发送。`None` 只用于接受空值的字段。控制请求可以单独设置 `request_timeout`（秒）和 `api_headers`。列表返回懒分页器，取页成功后读 `pages.last_result` 获得当前页，读 `pages.last_metadata.status_code` 获取 HTTP 状态。每次读完一页后检查 `pages.has_next`。`CloudApiError` 包含服务给出的 `status_code`、`code` 和 `request_id`。写操作遇到网络错误时用已知身份核实资源，有幂等合同的创建操作还要求同次重试使用原 `client_token` 和相同参数。

## 上传本地文件

下面的 `sb` 是已连接到 envd 的实例。`local_path` 指向本机文件，`remote_path` 指向实例内有写权限的位置。`FileContent.open` 在上传期间保持文件打开，退出 `with` 后关闭。

```python
from agent_sandbox_sdk import FileContent


def upload_file(sb, local_path, remote_path):
    with FileContent.open(local_path) as source:
        return sb.files.write(remote_path, source)
```

`sb.files.write(remote_path, "report.pdf")` 会写入文本 `report.pdf`。需要在内存中读取一个小文件时，可用 `FileContent.from_path(local_path)` 取得字节。已有标准 Base64 内容时，可用 `FileContent.from_base64(encoded)` 解码。
