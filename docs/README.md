# 使用 Agent Sandbox Python SDK

Python 3.10+。在所需分支的源码目录运行 `python -m pip install .`，或者用 `python -m pip install /path/to/agent_sandbox_python_sdk-版本-py3-none-any.whl` 安装构建好的 wheel。导入名为 `agent_sandbox_sdk`。

| 分支 | Python 包版本 | 服务要求 |
| --- | --- | --- |
| `main` | `0.0.1rc0`（产品标识 `0.0.1-preview`） | 支持现行原生 API 的区域端点；40 个原生操作按各自 RAM 权限调用。 |
| `0.0.1` | `0.0.1` | 部署了目标合同的端点受理 8 个 Sandbox 控制操作和 5 个 Template 操作；其余 40 个操作使用原生 API。向服务提供方取得正确端点。 |

控制调用使用阿里云官方凭据链。可向 `AgentSandbox(credential=...)` 传入已有的 `alibabacloud_credentials.client.Client`，或设置官方支持的角色／STS／访问密钥来源。地域端点决定操作的地域。实例数据调用使用该实例的 envd token，独立受保护的业务端口使用自己的流量凭据。[官方凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

## 云资源

```python
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", request_timeout=10)
pages = client.Team.list(page_size=10)
while pages.has_next:
    for team in pages.next_items():
        print(team.team_name)

async def read_first_page():
    pages = client.AsyncTeam.list(page_size=10)
    return await pages.next_items()
```

控制参数保留 POP 字段的词义。`teamName` 对应 `team_name`，`templateID` 对应 `template_id`，`volumeName` 对应 `volume_name`。源字段本来叫 `name` 的 Template 创建方法使用 `name`。筛选和分页分别按该 API 接收 `max_results` 或 `page_size`。所有嵌套配置同样使用 Python 字段名。省略可选参数表示不发送；仅允许空值的字段接受显式 `None`。单次调用可覆盖 `request_timeout`（秒）和 `api_headers`。超时后写操作仍可能生效，SDK 不自动重放。

公开资源包括 Sandbox、Template、Team、Quota、ApiKey、Volume、Snapshot、CustomDomain、TemplateCache、WarmPool、Metrics 和 ResourceUsage。异步资源带 `Async` 前缀。`help(client.Team.create)` 等入口可查看完整参数和类型。云错误可读取 `CloudApiError.status_code`、`code`、`request_id`。请按实际响应中的资源 ID 管理自建资源。

## 创建与连接

`0.0.1` 的目标服务支持以下调用。实例可由模板 ID、模板名、快照 ID、快照名四选一创建。创建成功后，`sb.result` 保留服务返回的完整连接信息。

```python
def run_on_target(client, team_id, template_id, verified_envd_route):
    sb = client.Sandbox.create(template_id=template_id, team_id=team_id, timeout=120)
    try:
        # 目标草案未提供 envdVersion 和完整路由。由你的平台提供属于同一实例的资料。
        version, envd_url = verified_envd_route(sb.sandbox_id)
        data = client.Sandbox(connection=sb.result, envd_version=version, envd_url=envd_url)
        return data.commands.run("printf ready").stdout
    finally:
        sb.kill()
```

缺少已确认的数据连接时，控制句柄可查询或删除已创建的实例，访问数据子对象会抛出 `DataConnectionUnavailable`。提供 `envd_direct_url` 可使用已确认的外部文件直达地址。实例 `connect` 可能恢复或续期，连接失败会保留本地原有句柄。使用者只应删除自己拥有的资源。

preview 的现行 Sandbox 创建／连接基于 Team 的 E2B Key，现行 Template 与目标接口的 RAM 范围、PATCH 或返回字段也有差异。当前 preview 对无法按目标语义办理的 13 个 Sandbox／Template 方法在发送前抛出 `PreviewUnsupportedError`。已有现行实例可使用真实连接响应直接绑定，见[数据接口](data.md)。

## 文件与证书

```python
from agent_sandbox_sdk import FileContent

def upload(sb, local_file):
    with FileContent.open(local_file) as source:
        sb.files.write("/work/input.bin", source)

def set_certificate(client, domain, chain_path, key_path):
    return client.CustomDomain.update(
        domain_name=domain,
        cert_config={
            "certificate": FileContent.from_path(chain_path, encoding="ascii"),
            "private_key": FileContent.from_path(key_path, encoding="ascii"),
        },
    )
```

`files.write(remote_path, "report.pdf")` 写入该字符串。读取本地文件使用 `FileContent.open` 或 `from_path`；Base64 内容用 `from_base64` 解码，可指定 `encoding` 得到 PEM 文本。大文件在上传结束前保持源流打开。证书配置更新按服务的整组覆盖语义处理。
