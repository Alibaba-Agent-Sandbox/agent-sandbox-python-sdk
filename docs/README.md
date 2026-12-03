# 使用 Agent Sandbox Python SDK 预览版

`main` 分支的 `0.0.1-preview` 对接现行阿里云 Agent Sandbox 极速版服务。Python 包版本为 `0.0.1rc0`，导入名为 `agent_sandbox_sdk`。使用 Python 3.10 或更高版本，在该分支的源码根目录执行 `python -m pip install .`。如已取得对应 wheel，也可把本地 wheel 文件路径交给 `python -m pip install`。[两个版本的差异与迁移](versions.md)

逐方法手册列出各操作的参数、同步和异步用法、返回类型及实际观察。需要运行完整程序时，可从资源查询、单文件上传、异步批量文件处理和终端监听四个示例中选择。[逐方法手册](preview-methods.md) · [可运行的 Python 示例](../examples/README.md)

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

## 创建实例、运行命令与清理

preview 的 `Sandbox.create`、`list`、`get_info`、`update`、`pause`、`connect` 和 `kill` 使用 Team API Key。这个示例读取 `SANDBOX_TEAM_ID`，其值来自上面的查询或 Team 管理员。若同时提供 `SANDBOX_API_KEY`，请使用该 Team 的管理员为你提供的有效明文 Key，并通过运行环境的密钥管理配置注入。

只提供 Team ID 时，客户端用 RAM 在该 Team 查找唯一有效且可读取明文的已有 Key，需要 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey` 权限。未找到可用 Key、存在多个候选或服务只返回掩码时，请显式提供所选 Key。默认配置只查找已有凭据。[Team Key 配置与迁移](versions.md)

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
sb = client.Sandbox.create(team_id=team_id, template_id="base", timeout=120)
try:
    print(sb.sandbox_id)
    print(sb.commands.run("printf ready").stdout)
finally:
    sb.kill()
```

这段代码使用 Team 可访问的 `base` 模板创建一个短期实例，输出实例 ID 和 `ready`，最后删除本次创建的实例。官方地域端点返回可信路由、envd 版本和实例令牌时，就可以使用 `commands`、`files` 和 `pty`。实例数据使用 envd 令牌，受保护的业务端口使用独立的流量令牌。[数据接口与连接条件](data.md)

需要保留任务现场时，请选择支持完整暂停的模板。杭州的 `base` 模板在 `pause()` 时曾返回 HTTP 400，二代 Linux 模板已观察到暂停后重新连接并读回原文件。`is_running()` 检查 envd 健康，生命周期通过 `get_info().state` 查询。preview 的五个目标 `Template` 控制方法和 `Sandbox.allocate_l4_endpoint` 会在本地抛出 `PreviewUnsupportedError`。[Sandbox 状态说明](sandbox-states.md)

## 控制参数与错误

资源入口按业务对象分组。`Team`、`Quota`、`ApiKey` 分别管理团队、配额和团队凭据，`Volume`、`Snapshot`、`TemplateCache`、`WarmPool` 管理存储和计算资源，`CustomDomain`、`Metrics`、`ResourceUsage` 分别提供域名、指标与用量接口。异步入口使用 `Async` 前缀，如 `client.AsyncSandbox`。

控制参数使用 Python 的蛇形拼写。`teamName` 对应 `team_name`，`templateID` 对应 `template_id`，`volumeName` 对应 `volume_name`。原字段叫 `name` 时保留 `name`。嵌套配置也遵循此规则。分页按具体 API 使用 `page_size` 或 `max_results`。可用 `help(client.Team.create)` 查看方法签名。

省略可选参数时 SDK 不发送该字段，只有允许空值的字段接受显式 `None`。可在单次控制调用上覆盖 `request_timeout`（秒）与 `api_headers`。`CloudApiError` 提供 `status_code`、`code` 和 `request_id`。写操作超时后云资源可能已经变更，再次提交前请按资源身份查询当前状态。

在杭州查询模板缓存时，请显式传入 `team_id`。管理预热池需要为账号开通该能力，空列表只说明此次查询没有找到匹配项。

创建卷或快照时，杭州服务可通过 HTTP 201 返回新资源。分别从 `result.volume.volume_id` 和 `result.snapshot.snapshot_id` 取 ID，`result.api_metadata.status_code` 保留服务的状态码。若创建请求超时或响应中缺少有效 ID，请先在相应 Team 中按唯一卷名，或按源实例和快照名查询，确认服务是否已创建资源。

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
