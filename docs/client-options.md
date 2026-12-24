# 配置连接和 HTTP 客户端

## 设置客户端默认值和单次覆盖

在 `AgentSandbox(..., data_plane=plugin)` 设置默认[数据面插件](#为沙箱选择数据面插件)。创建和按 ID 连接时可以覆盖。

`client.with_options(...)` 返回独立客户端。以下查询的所有分页使用 8 秒超时和追踪头，原客户端保持 20 秒。需要只改一页时，可向 `next_items` 传入 `request_timeout` 或 `api_headers`。

```python
import os
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"], request_timeout=20)
query = client.with_options(
    request_timeout=8, retries=0, api_headers={"X-Trace-Id": "my-list"}
)
pages = query.Team.list(max_results=10)
while pages.has_next:
    items = pages.next_items()
    print(pages.last_metadata.request_id, len(items))
```

单次可覆盖 `api_url`、`credential`、`request_timeout`、`api_headers`、`proxy`、`retries`、`debug`、`logger` 和 `sandbox_url`。方法上的参数优先于派生客户端，派生客户端优先于原客户端。请求头按名称合并。要绕过系统代理可传 `proxy=""`。

已有实例可用 `view = sb.with_options(request_timeout=3, debug=True)` 取得同一实例的句柄，再调用 `view.get_info()`。选择 E2B 插件后还能调用 `view.files.list("/")`。实例数据请求默认使用创建或重连时的配置。使用 `sb.with_options(sandbox_url="")` 清除自定义数据地址时，SDK 将按原回执重新选择可确认的实例地址。原句柄不受影响。清空通用地址不会修改插件构造时显式传入的地址。

`with_options` 只在本机生成新对象。更换 `sandbox_url` 后，插件不会借用旧地址探测到的版本。若回执缺少版本，或需要在更换代理后重新探测，请用更新后的客户端按 ID 连接原实例，或给 `E2BPlugin` 传入已确认的 `envd_version`。业务端口地址不能代替 envd 地址。

如果默认插件指定了固定服务地址，更换控制端点或 RAM 身份时请新建客户端，重新选择对应的插件地址。其他情况更换 POP 地址时，用 `client.with_options(api_url=url, credential=cred)` 明确提供新地址的凭据。更换服务地址或身份后，请重新指定需要的请求头和自定义数据地址。对已连接的实例更换 RAM 凭据，只影响后续管理请求。实例地址和实例令牌仍来自原连接。如需更换地域或刷新令牌，请在对应客户端按 ID 连接。

`debug=True` 可启用客户端 HTTP 诊断。单独传给 `get_metrics(debug=True)` 的选项沿用指标接口的行为，直接返回空列表。

<a id="为沙箱选择数据面插件"></a>

**为沙箱选择数据面插件**

一个沙箱对象至多绑定一个数据面插件。SDK 用 RAM 凭据创建、重连和释放实例。模板中运行的服务决定可用的业务能力，Python 插件提供调用这些能力的方法。安装插件不会修改模板，也不会自动切换其他实例的接口。

| 需要做什么 | 调用方式 |
| --- | --- |
| 只使用主 SDK | 创建客户端时省略 `data_plane`。安装了插件也不会自动启用 |
| 为客户端选择默认插件 | `AgentSandbox(endpoint=endpoint, data_plane=plugin)` |
| 为一次创建或按 ID 连接选择插件 | `client.Sandbox.create(..., data_plane=plugin)` 或 `client.Sandbox.connect(..., data_plane=plugin)`。本次选择优先于客户端设置 |
| 只管理实例，不调用 envd | 在上述任一入口传 `data_plane=None`。返回的对象没有 `files` 或 `commands` |
| 刷新同一个对象的连接 | `sb.connect()` 沿用插件。成功后从 `sb` 重新取得业务对象 |
| 结束本地会话，保留远端实例 | `sb.close()` 或退出 `with sb`。异步用 `await sb.aclose()` 或 `async with sb` |
| 释放远端实例 | `sb.kill()` 或 `await sb.kill()` |

同步和异步入口分别为 `client.Sandbox` 和 `client.AsyncSandbox`。插件决定业务方法的参数、返回类型和是否需要 `await`。通过 `client.with_options(...)` 派生的客户端保留默认插件，`sb.with_options(...)` 返回独立的本地会话。

**使用 E2B 插件**

使用支持 Sandbox `2026-12-15` API 的地域、已配置的 [RAM 身份](configuration.md#配置-ram-凭据)和该 Team 中运行 envd 的就绪模板。按[安装说明](../README.md#从候选源码安装)安装含有 `DataPlanePlugin` 的 SDK 源码。要显式选择 [E2B Python 1.0.0 插件](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/tree/main/e2b/python/1.0.0)，在同一虚拟环境中安装该插件。

```bash
python -m pip install "git+https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin.git@main#subdirectory=e2b/python/1.0.0"
```

设置地域端点、Team ID 和模板 ID 后运行下例。它创建一台临时实例，预期打印 `hello`，最后释放实例。

```python
import os
from agent_sandbox_sdk import AgentSandbox
from agent_sandbox_e2b import E2BPlugin

client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
team_id = os.environ["SANDBOX_TEAM_ID"]
sb = client.Sandbox.create(
    team_id=team_id, template_id=os.environ["SANDBOX_TEMPLATE_ID"],
    data_plane=E2BPlugin(),
)
try:
    sb.files.write("/tmp/test.txt", "hello")
    print(sb.files.read("/tmp/test.txt"))
finally:
    sb.kill()
```

使用 envd 的插件可沿用[实例连接选项](data.md#手动指定已有实例的连接信息)。只有缺少可识别的版本且已取得可信地址和实例令牌时，E2B 插件才尝试从实例的 `/health` 读取版本。数据连接不可用时，可通过已取得的 `sb.sandbox_id` 查询或释放实例，无需重复创建。

**接入只提供业务接口的模板**

例如模板在 8080 端口提供报表服务。可以在应用里定义一个插件，让 `sb.reports.url` 返回该实例的报表地址。这个示例只生成地址，不发送请求或验证服务是否就绪。若服务需要平台流量令牌，仅向该实例受信的业务地址发送 `connection.traffic_access_token`，缺少所需令牌时停止请求。

```python
from agent_sandbox_sdk import AsyncSandboxHandle, DataConnection, DataPlanePlugin, SandboxHandle

class Reports:
    def __init__(self, connection: DataConnection):
        self.url = f"https://{connection.get_host(8080)}/reports"

class ReportsSandbox(SandboxHandle[Reports]):
    @property
    def reports(self) -> Reports:
        return self.data

class AsyncReportsSandbox(AsyncSandboxHandle[Reports]):
    @property
    def reports(self) -> Reports:
        return self.data

reports = DataPlanePlugin(
    sync=ReportsSandbox, asynchronous=AsyncReportsSandbox,
    bind=Reports, bind_async=Reports,
)
```

沿用上面的 `client` 和 `team_id`，用已有报表实例的 ID 连接。退出时只关闭本地会话，实例继续运行和计费。

```python
with client.Sandbox.connect(os.environ["SANDBOX_ID"], team_id=team_id, data_plane=reports) as sb:
    print(sb.reports.url)
```

该对象没有文件和命令方法，也不会探测 envd。服务仍需按 POP 合同返回完整的连接回执，包括 `domain` 和 `accessToken`。业务地址无法确认时，`get_host` 会抛出 `DataConnectionUnavailable`。

仅加载可信插件。插件与应用在同一 Python 进程中运行。两个工厂都是同步的本地构造函数，首次访问 `self.data` 时才执行。`bind_async` 可返回提供异步方法的对象。插件可以增加业务成员，不能替换 `kill` 等控制方法。会话对象可实现 `close()` 或异步 `aclose()` 释放本地资源。默认的 `access="traffic"` 仅在业务域名可信时提供可用的流量令牌。在线回执中的地域或域名与控制端点不符时，单独指定实例服务地址不能授权业务流量。需要实例服务凭据的插件使用 `access="instance"`，在路由已确认或已显式指定服务地址时读取 `connection.access_token`。不要将两种令牌混用。

插件可选配 `prepare(connection)` 和 `async def prepare_async(connection)`。在线创建或连接成功后，这两个入口分别为同步和异步句柄确认服务版本，返回原连接或只更新 `service_version` 的副本。重连时，准备函数收到本次请求的 `request_timeout`，后续构造业务客户端时仍使用句柄的默认超时。本地绑定和 `with_options` 不发起探测。准备失败后仍可读取 `sb.result` 或释放实例，首次访问业务接口时再抛出错误。异步任务在准备期间取消时，原始 `CancelledError` 携带 `sandbox_id` 和 `request_id`。Python 3.10 在等待另一个任务时可能将原异常保存在外层异常的 `__context__`。

## 自定义 HTTP 客户端

用 `agent_sandbox_sdk.ConnectionConfig` 计算控制请求参数，用 `ApiClient` 给一个控制端点设置 HTTP 客户端。将它传给 `AgentSandbox` 后，同源 POP 请求使用 SDK 配置的 RAM 凭据签名。实例内的命令、文件、终端继续使用该实例自己的连接与令牌。

```python
import httpx
from agent_sandbox_sdk import AgentSandbox, ApiClient, ConnectionConfig

endpoint = "https://sandbox.cn-hangzhou.aliyuncs.com"
config = ConnectionConfig(api_url=endpoint, domain="cn-hangzhou.sandbox.aliyuncs.com")
http = ApiClient(config).with_headers({"X-Trace-Id": "example-1"})
http = http.with_timeout(httpx.Timeout(20, connect=5)).with_cookies({"language": "zh"})
client = AgentSandbox(endpoint=endpoint, api_client=http)
try:
    page = client.Team.list()
    print([team.name for team in page.next_items()])
finally:
    http.close()
```

`ApiClient(config, transport=None, *, headers=None, cookies=None, timeout=UNSET, verify_ssl=True, follow_redirects=False, raise_on_unexpected_status=False)` 接受同步或异步 HTTPX 传输、请求头、Cookie、分阶段超时和 TLS 验证配置。省略超时沿用连接配置，显式传入 `None` 可关闭四个阶段的时限。直接使用 HTTPX 客户端时可以启用同源重定向。SDK 的签名请求保留服务返回的原始状态，SDK 方法按自身合同抛出服务错误。创建 SDK 时 `config.api_url` 的协议、主机和端口须匹配 POP 地址或 SDK 根据标准公网 POP 地址推导的实例指标入口。

| 方法 | 输入和结果 |
| --- | --- |
| `api.get_httpx_client()` | 返回创建或注入的 `httpx.Client`。同一对象反复调用复用客户端。 |
| `api.set_httpx_client(client)` | 接受 `httpx.Client` 并返回 `api`。同步控制请求可以使用此连接池。 |
| `api.get_async_httpx_client()` | 返回创建或注入的 `httpx.AsyncClient`。 |
| `api.set_async_httpx_client(async_client)` | 接受 `httpx.AsyncClient` 并返回 `api`。异步控制请求可以使用此连接池。 |
| `api.with_headers(headers)` | 接受 `dict[str, str]`，返回独立配置。已有业务头按名称覆盖，认证和签名头由 SDK 填写。 |
| `api.with_cookies(cookies)` | 接受 `dict[str, str]`，返回附加这些 Cookie 的新配置。 |
| `api.with_timeout(timeout)` | 接受 `httpx.Timeout`，返回使用指定连接、读取、写入和连接池超时的新配置。方法上的 `request_timeout` 优先。 |

将需要不同配置的 `ApiClient` 分别传给 `AgentSandbox`。应用负责关闭自己注入的 HTTPX 客户端和底层传输。`api.close()` 关闭该对象创建的同步客户端，`await api.aclose()` 关闭它创建的异步及同步客户端。使用异步客户端时在所属事件循环中关闭。

同源的 `Sandbox.get_metrics` 和 `AsyncSandbox.get_metrics` 使用此 HTTP 客户端的请求头、Cookie 和超时。按次设置 `request_timeout` 覆盖其超时；显式 `proxy` 使用指定代理。查询另一个端点时请传入该端点的 Team API Key，原端点的 HTTP 客户端和 Cookie 仅用于原端点。

### 配置代理

控制请求的 `ConnectionConfig` 和指标查询的 `proxy` 可传 URL 字符串、`httpx.URL` 或 `httpx.Proxy`。需要独立的代理认证或请求头时可按下例配置。将 `proxy` 传给一次 `get_metrics` 可以为该次查询选用另一代理。

```python
import os
import httpx
from agent_sandbox_sdk import ConnectionConfig

proxy = httpx.Proxy("http://proxy.example:8080",
                    auth=(os.environ["PROXY_USER"], os.environ["PROXY_PASSWORD"]),
                    headers={"X-Proxy-Route": "metrics"})
config = ConnectionConfig(proxy=proxy)
```

对于 HTTPS 目标，HTTP 代理在 CONNECT 握手收到代理认证和请求头，业务端在隧道内收到自己的请求头。对于明文 HTTP，合规的转发代理会移除代理专属头。源请求与代理配置有同名普通头时，源请求的值会送达业务端。这也适用于指标查询。SOCKS5/SOCKS5H 使用协议自身的用户名密码认证，握手没有 HTTP 请求头。`ApiClient` 和实例指标请求可用 `httpx.Proxy("https://proxy.example.com", ssl_context=ctx)` 配置 HTTPS 代理证书。envd 仅使用代理地址。显式注入自定义 HTTP 传输时，该传输自行管理代理和请求头。

## 读取实例的连接配置

选择 E2B 插件后，同步和异步实例都可以用 `cfg = sb.connection_config` 读取当前 envd 连接。用 `cfg.get_sandbox_url(sb.sandbox_id, sb.sandbox_domain)` 取命令和文件请求地址，用 `cfg.get_sandbox_direct_url(sb.sandbox_id, sb.sandbox_domain)` 取文件直连地址。直连地址缺失时返回空字符串。用 `cfg.get_request_timeout()` 取超时秒数。保护实例的 `cfg.sandbox_headers` 含该实例的 envd 令牌，仅用于该实例的 envd 地址。每次读取得到独立快照，重新连接后再次读取即可看到新配置。实例尚缺少数据连接时，读取属性会抛出 `DataConnectionUnavailable`。

## E2B 配置方法

控制客户端使用 `agent_sandbox_sdk.ConnectionConfig`，支持 `get_api_params`、`get_request_timeout` 和 `set_integration`。构造 `ApiClient` 时请明确提供控制地址，例如 `ConnectionConfig(api_url="https://sandbox.cn-hangzhou.aliyuncs.com")`。主 SDK 的配置对象不从 E2B 环境变量选择地址和身份。

以下表格中的 `config` 和 `volume` 分别使用 **插件** 导出的 `agent_sandbox_e2b.ConnectionConfig` 和 `agent_sandbox_e2b.VolumeConnectionConfig`。

| 方法 | 输入和结果 |
| --- | --- |
| `config.get_api_params(**opts)` | 返回包含生效配置的字典。单次可设置 `request_timeout`、`retries`、`headers`、`api_headers`、`api_key`、`validate_api_key`、`domain`、`api_url`、`debug`、`proxy`、`sandbox_url`。两个头字段合并为返回的 `headers`，其中 `api_headers` 优先。返回值还携带构造时的 `logger`。`validate_api_key` 保留上游的空操作语义。 |
| `config.get_request_timeout(request_timeout=None)` | 返回单次或默认超时秒数，初始默认是 60 秒，0 表示关闭超时并返回 `None`。 |
| `config.get_host(sandbox_id, sandbox_domain, port)` | 返回实例端口主机名，调试模式返回 `localhost:port`。 |
| `config.get_sandbox_url(sandbox_id, sandbox_domain)` | 返回 envd 请求地址，优先用显式 `sandbox_url`。 |
| `config.get_sandbox_direct_url(sandbox_id, sandbox_domain)` | 独立配置优先使用显式 `sandbox_url`。实例绑定的配置返回实际文件直连地址，仅有共享网关时可为空。 |
| `ConnectionConfig.set_integration(integration)` | 设置自动生成的 `User-Agent` 的集成名，传 `None` 清除。 |
| `volume.get_api_params(**opts)` | `volume = VolumeConnectionConfig(...)`。返回 `domain`、`debug`、`token`、`api_url`、`request_timeout`、`headers`、`proxy`、`logger`，八项均支持单次覆盖。 |
| `volume.get_request_timeout(request_timeout=None)` | 返回卷连接超时秒数，与普通连接相同，0 返回 `None`。 |

`ConnectionConfig` 接受上述十一项配置以及构造期的 `extra_sandbox_headers` 和 `logger`。`VolumeConnectionConfig` 接受其八项配置。省略地址、域名或调试设置时沿用 E2B 的环境变量和默认值，在极速版使用时请明确选择地域。卷连接辅助方法可单独用于计算本地配置。极速版通过 POP 管理卷，在沙箱内通过挂载点读取文件。
