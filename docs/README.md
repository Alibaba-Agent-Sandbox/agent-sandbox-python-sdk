# 使用 Agent Sandbox Python SDK 0.0.1

`0.0.1` 分支的 Python 包版本为 `0.0.1`，导入名为 `agent_sandbox_sdk`。使用 Python 3.10 或更高版本，在该分支的源码根目录执行 `python -m pip install .`。如已取得对应 wheel，也可把本地 wheel 文件路径交给 `python -m pip install`。

Team、Quota、Volume 等云资源使用现行 POP API。Sandbox 和 Template 控制操作要求服务端部署对应的新版 Team 路由，请先向服务提供方确认端点。需要通过现行兼容服务创建实例时，可使用 `main` 分支的 preview。[两个版本的差异与迁移](versions.md)

## 查询云资源

下面的只读示例需要所选地域的 `sandbox:ListTeams` RAM 权限。客户端使用阿里云官方凭据链，可以复用已配置的角色、STS 临时凭据或访问密钥，也可用 `credential=` 传入已有的 `alibabacloud_credentials.client.Client`。示例使用杭州 POP 端点。其他地域请使用对应的服务端点。[官方凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", request_timeout=10)
pages = client.Team.list(page_size=10)
while pages.has_next:
    for team in pages.next_items():
        print(team.team_id, team.team_name)
```

每行输出一个可见 Team 的 ID 和名称。当前页为空时没有记录输出。异步列表也立即返回分页器，在协程里调用 `await client.AsyncTeam.list(page_size=10).next_items()` 可读取第一页。

## 在已部署新版 API 的端点创建实例

本分支的控制调用均使用 RAM 凭据。需要具备所选 Team 的 Sandbox 创建、查询和删除权限，并提供该 Team 可用的模板 ID。新版创建来源可选 `template_id`、`template_name`、`snapshot_id` 或 `snapshot_name`，每次指定一种。下面的环境变量供示例读取。`SANDBOX_POP_ENDPOINT` 为服务提供方确认已部署新版 Sandbox API 的端点，`SANDBOX_TEAM_ID` 和 `SANDBOX_TEMPLATE_ID` 为有权使用的资源 ID。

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

资源入口按业务对象分组。`Team`、`Quota`、`ApiKey` 分别管理团队、配额和团队凭据，`Volume`、`Snapshot`、`TemplateCache`、`WarmPool` 管理存储和计算资源，`CustomDomain`、`Metrics`、`ResourceUsage` 分别提供域名、指标与用量接口。异步入口使用 `Async` 前缀，如 `client.AsyncSandbox`。

控制参数使用 Python 的蛇形拼写。`teamName` 对应 `team_name`，`templateID` 对应 `template_id`，`volumeName` 对应 `volume_name`。原字段叫 `name` 时保留 `name`。嵌套配置也遵循此规则。分页按具体 API 使用 `page_size` 或 `max_results`。可用 `help(client.Team.create)` 查看方法签名。

省略可选参数时 SDK 不发送该字段，只有允许空值的字段接受显式 `None`。可在单次控制调用上覆盖 `request_timeout`（秒）与 `api_headers`。`CloudApiError` 提供 `status_code`、`code` 和 `request_id`。写操作超时后云资源可能已经变更，再次提交前请按资源身份查询当前状态。

通过现行杭州 POP 查询模板缓存时，请向 `client.TemplateCache.list` 显式传入 `team_id`。预热池列表可按 `pages.has_next` 取页。

## 从本地文件上传或更新证书

下面的 `sb` 是已连接到 envd 的实例。`local_path` 指向本机文件，`remote_path` 指向实例内有写权限的位置。`FileContent.open` 在上传期间保持文件打开，退出 `with` 后关闭。

```python
from agent_sandbox_sdk import FileContent


def upload_file(sb, local_path, remote_path):
    with FileContent.open(local_path) as source:
        return sb.files.write(remote_path, source)
```

`sb.files.write(remote_path, "report.pdf")` 会写入文本 `report.pdf`。需要在内存中读取一个小文件时，可用 `FileContent.from_path(local_path)` 取得字节。已有标准 Base64 内容时，可用 `FileContent.from_base64(encoded)` 解码。

给已有自定义域名换证书需要该域名的更新权限，以及覆盖该域名的完整 PEM 证书链和匹配的 PEM 私钥。`cert_config` 会整体替换原证书配置。下面的函数从本机文件读取 PEM 文本，提交要生效的名称、证书链和私钥。

```python
from agent_sandbox_sdk import FileContent


def update_certificate(client, domain_name, cert_name, chain_path, key_path):
    return client.CustomDomain.update(
        domain_name=domain_name,
        cert_config={
            "cert_name": cert_name,
            "certificate": FileContent.from_path(chain_path, encoding="ascii"),
            "private_key": FileContent.from_path(key_path, encoding="ascii"),
        },
    )
```

以 Base64 保存 PEM 时，用 `FileContent.from_base64(encoded, encoding="ascii")` 取得相同的文本输入。域名的实际 HTTPS 访问还需要 DNS 正确指向服务入口。
