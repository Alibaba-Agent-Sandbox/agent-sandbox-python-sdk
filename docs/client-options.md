# 配置连接和 HTTP 客户端

## 设置客户端默认值和单次覆盖

在 `AgentSandbox(...)` 上设置程序的默认值。用 `client.with_options(...)` 为一次调用或一组调用选用其他值。原客户端以及同时运行的其他调用继续使用各自的配置。方法已有的 `request_timeout`、`api_headers` 和其他显式选项优先于该次调用使用的客户端。下例将超时设为 5 秒并为本次列表查询关闭限流重试。

```python
import os
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(api_url="sandbox.cn-hangzhou.aliyuncs.com", request_timeout=15, retries=2)
pages = client.with_options(request_timeout=5, retries=0).Template.list(
    team_id=os.environ["SANDBOX_TEAM_ID"], max_results=20,
)
while pages.has_next:
    for template in pages.next_items():
        print(template.template_id, template.name)
```

每一页都沿用发起查询时的地址、身份和选项。要从指定游标以新配置继续，请用新客户端重新调用 `list(next_token=...)`。异步调用使用同样的配置，例如 `pages = client.with_options(debug=True).AsyncTeam.list()`，再执行 `await pages.next_items()`。

单次可设置 `api_url`、`sandbox_endpoint`、`sandbox_url`、`domain`、`credential`、`api_key`、`api_key_team_id`、`request_timeout`、`api_headers`、`proxy`、`retries`、`logger` 和 `debug`。同地址、同身份下附加请求头按名称合并，方法上的值优先。创建、修改和删除的写入结果无法确定时，先按资源 ID 查询状态，再决定是否重新提交。未指定重试策略时，多规格模板读取沿用默认的瞬态故障重试，最多三次尝试。

需要多个实例共用自定义数据网关时，可用 `AgentSandbox(sandbox_url="https://envd.example.com", ...)` 设置 envd 请求及文件直连的默认地址。该地址会收到所连接实例的 envd 令牌，请使用受信任的网关。还可在传给 `ApiClient` 的 SDK `ConnectionConfig` 中显式设置 `sandbox_url`，根客户端显式配置的值优先。使用 `client.with_options(sandbox_url=...)` 可以只对这组调用更换地址。指定实例的 `envd_url`、`envd_direct_url` 分别覆盖相应的默认值。切换控制地址或身份时，请重新指定要使用的自定义数据网关。

用 `client.with_options(sandbox_url="")` 恢复按实例自动选址。对已连接的实例，`view = sb.with_options(sandbox_url="")` 会同时清除请求地址和文件直连地址的覆盖值，按已有回执重新选址。原实例的设置保持不变。如果无法从回执确认可信地址，调用 `view.is_running()` 或生成文件链接会抛出 `DataConnectionUnavailable`。

同一主机的协议或端口变化也会形成新地址。切换地域时，可在 `with_options` 中传入新地域的标准 `api_url`，同时提供该地域的 RAM `credential`，或提供目标 Team 的 `api_key` 和 `api_key_team_id`。SDK 会据此选择同地域的 Team Key 服务。按同样方式提供身份，在同地域的官方公网与 VPC POP 地址之间切换 `api_url` 时，已选定的私网或自定义 Team 网关继续使用。在同地域显式选用其他官方 Team 网关时，可提供 RAM `credential`，SDK 会按调用的 Team 查找已有 Key。若 POP 地址不变且客户端一直使用 RAM 查 Key，可直接沿用现有 RAM 凭据。切换到自定义 Team 网关时，显式提供 `sandbox_endpoint` 或 `domain`，并填写对应的 Key 和 Team ID。

首次构造 `AgentSandbox(api_key=..., api_key_team_id=...)` 时，原生 POP 方法仍可通过阿里云默认凭据链签名。通过 `with_options` 显式只选一把 Team Key 时，临时配置仅使用这把 Key。要在该配置上调用 POP 方法，请显式提供 `credential`。只显式换 RAM 凭据时，使用该 RAM 身份寻找已有 Team Key。原身份的应用请求头、Cookie 和自定义 HTTP 客户端仅用于原配置。

已经通过 `create` 或 `connect` 得到 `sb` 时，可用 `sb.with_options(request_timeout=3).get_info()` 查询本实例，或用 `sb.with_options(proxy="").files.list("/")` 临时直连。两种用法都复用已有实例。切换地址或 Team 时，请用新客户端和实际实例 ID 查询或重新连接。

`AgentSandbox(debug=True)` 和 `with_options(debug=True)` 在发送请求时输出诊断。`get_metrics(debug=True)` 是指标方法自己的选项，直接返回空列表。需要观察已连接实例的真实指标请求时用 `sb.with_options(debug=True).get_metrics()`。

## 自定义 HTTP 客户端

用 `ConnectionConfig` 计算 E2B 连接参数，用 `ApiClient` 给一个控制端点设置 HTTP 客户端。将它传给 `AgentSandbox` 后，同源 POP 请求使用 SDK 配置的 RAM 凭据签名。实例内的命令、文件、终端继续使用该实例自己的连接与令牌。

```python
import httpx
from agent_sandbox_sdk import AgentSandbox, ApiClient, ConnectionConfig

endpoint = "https://sandbox.cn-hangzhou.aliyuncs.com"
config = ConnectionConfig(api_url=endpoint)
http = ApiClient(config).with_headers({"X-Trace-Id": "example-1"})
http = http.with_timeout(httpx.Timeout(20, connect=5)).with_cookies({"language": "zh"})
client = AgentSandbox(endpoint=endpoint, api_client=http)
try:
    page = client.Team.list()
    print([team.name for team in page.next_items()])
finally:
    http.close()
```

`ApiClient(config, transport=None, *, headers=None, cookies=None, timeout=UNSET, verify_ssl=True, follow_redirects=False, raise_on_unexpected_status=False)` 接受同步或异步 HTTPX 传输、请求头、Cookie、分阶段超时和 TLS 验证配置。省略超时沿用连接配置，显式传入 `None` 可关闭四个阶段的时限。直接使用 HTTPX 客户端时可以启用同源重定向。SDK 的签名请求保留服务返回的原始状态，SDK 方法按自身合同抛出服务错误。创建 SDK 时 `config.api_url` 要匹配选定控制端点的协议、主机和端口。

用 `ApiClient(..., headers=...)` 设置 `Content-Type` 后，直接用 HTTPX 客户端发请求时会带上它，单个 HTTP 请求可另行设置。调用 SDK 的 POP 方法时，SDK 按请求体设置内容类型并签名。

| 方法 | 输入和结果 |
| --- | --- |
| `api.get_httpx_client()` | 返回创建或注入的 `httpx.Client`。同一对象反复调用复用客户端。 |
| `api.set_httpx_client(client)` | 接受 `httpx.Client` 并返回 `api`。同步控制请求可以使用此连接池。 |
| `api.get_async_httpx_client()` | 返回创建或注入的 `httpx.AsyncClient`。 |
| `api.set_async_httpx_client(async_client)` | 接受 `httpx.AsyncClient` 并返回 `api`。异步控制请求可以使用此连接池。 |
| `api.with_headers(headers)` | 接受 `dict[str, str]`，返回独立配置。已有业务头按名称覆盖，认证和签名头由 SDK 填写。 |
| `api.with_cookies(cookies)` | 接受 `dict[str, str]`，返回附加这些 Cookie 的新配置，并保留派生时已有的 Cookie。 |
| `api.with_timeout(timeout)` | 接受 `httpx.Timeout`，返回使用指定连接、读取、写入和连接池超时的新配置。方法上的 `request_timeout` 优先。 |

将需要不同配置的 `ApiClient` 分别传给 `AgentSandbox`。应用负责关闭自己注入的 HTTPX 客户端和底层传输。`api.close()` 关闭该对象创建的同步客户端，`await api.aclose()` 关闭它创建的异步及同步客户端。使用异步客户端时在所属事件循环中关闭。

已有实例可用 `sb.get_metrics()` 查询指标。它使用绑定的 Team Key 或调用时提供的 `api_key`。若未配置 Team Key，同一服务地址下 SDK 会使用句柄已确认的 Team ID，通过 RAM 查询可读取明文的既有有效 Key。这项查询需要 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey`，不会创建 Key。按 ID 使用 `client.Sandbox.get_metrics(sandbox_id)` 时，请提供该服务对应的 Team Key。已有按 ID 调用若依赖 `E2B_API_KEY`，还需设置与所选网关完全相同的 `E2B_API_URL` 或 `E2B_DOMAIN`。同时设置时以 `E2B_API_URL` 为准。指标网关始终来自客户端配置或本次 `api_url`、`domain`，使用私网或自定义 POP 地址时请同时选定相应网关。

同源的 `Sandbox.get_metrics` 和 `AsyncSandbox.get_metrics` 使用此 HTTP 客户端的请求头、Cookie 和超时。按次设置 `request_timeout` 覆盖其超时；显式 `proxy` 使用指定代理。查询另一个端点时请传入该端点的 Team API Key，原端点的 HTTP 客户端和 Cookie 仅用于原端点。

### 配置代理

`ApiClient(ConnectionConfig(proxy=""))` 可忽略环境代理并直连，仍使用配置的证书验证服务端。省略代理设置时沿用默认网络配置。

`ConnectionConfig`、`VolumeConnectionConfig` 和指标查询的 `proxy` 可传 URL 字符串、`httpx.URL` 或 `httpx.Proxy`。需要独立的代理认证或请求头时可按下例配置。将 `proxy` 传给一次 `get_metrics` 可以为该次查询选用另一代理。

```python
import os
import httpx
from agent_sandbox_sdk import ConnectionConfig

proxy = httpx.Proxy("http://proxy.example:8080",
                    auth=(os.environ["PROXY_USER"], os.environ["PROXY_PASSWORD"]),
                    headers={"X-Proxy-Route": "metrics"})
config = ConnectionConfig(proxy=proxy)
```

对于 HTTPS 目标，HTTP 代理在 CONNECT 握手收到代理认证和请求头，业务端在隧道内收到自己的请求头。对于明文 HTTP，合规的转发代理会移除代理专属头。源请求与代理配置有同名普通头时，源请求的值会送达业务端。指标查询同样保留业务请求头的值。SOCKS5/SOCKS5H 使用协议自身的用户名密码认证，握手没有 HTTP 请求头。`ApiClient` 和指标查询支持用 `httpx.Proxy("https://proxy.example.com", ssl_context=ctx)` 指定 HTTPS 代理的信任证书。envd 和模板构建的文件上传使用 E2B 传输，无法单独设置代理的 `ssl_context`。显式注入自定义 HTTP 传输时，该传输自行管理代理和请求头。

## 读取实例的连接配置

同步和异步实例都可以用 `cfg = sb.connection_config` 读取当前 envd 连接。用 `cfg.get_sandbox_url(sb.sandbox_id, sb.sandbox_domain)` 取命令和文件请求地址，用 `cfg.get_sandbox_direct_url(sb.sandbox_id, sb.sandbox_domain)` 取文件直连地址。直连地址缺失时返回空字符串。用 `cfg.get_request_timeout()` 取超时秒数。保护实例的 `cfg.sandbox_headers` 含该实例的 envd 令牌，仅用于该实例的 envd 地址。每次读取得到独立快照，重新连接后再次读取即可看到新配置。实例尚缺少数据连接时，读取属性会抛出 `DataConnectionUnavailable`。

## E2B 配置方法

| 方法 | 输入和结果 |
| --- | --- |
| `config.get_api_params(**opts)` | 返回包含生效配置的字典。单次可设置 `request_timeout`、`retries`、`headers`、`api_headers`、`api_key`、`validate_api_key`、`domain`、`api_url`、`debug`、`proxy`、`sandbox_url`。两个头字段合并为返回的 `headers`，其中 `api_headers` 优先。返回值还携带构造时的 `logger`。`validate_api_key` 保留上游的空操作语义。 |
| `config.get_request_timeout(request_timeout=None)` | 返回单次或默认超时秒数，初始默认是 60 秒，0 表示关闭超时并返回 `None`。 |
| `config.get_host(sandbox_id, sandbox_domain, port)` | 返回实例端口主机名，调试模式返回 `localhost:port`。 |
| `config.get_sandbox_url(sandbox_id, sandbox_domain)` | 返回 envd 请求地址，优先用显式 `sandbox_url`。 |
| `config.get_sandbox_direct_url(sandbox_id, sandbox_domain)` | 返回直连 envd 地址，优先用显式 `sandbox_url`。 |
| `ConnectionConfig.set_integration(integration)` | 设置自动生成的 `User-Agent` 的集成名，传 `None` 清除。 |
| `volume.get_api_params(**opts)` | `volume = VolumeConnectionConfig(...)`。返回 `domain`、`debug`、`token`、`api_url`、`request_timeout`、`headers`、`proxy`、`logger`，八项均支持单次覆盖。 |
| `volume.get_request_timeout(request_timeout=None)` | 返回卷连接超时秒数，与普通连接相同，0 返回 `None`。 |

`ConnectionConfig` 接受上述十一项配置以及构造期的 `extra_sandbox_headers` 和 `logger`。`VolumeConnectionConfig` 接受其八项配置。省略地址、域名或调试设置时沿用 E2B 的环境变量和默认值，在极速版使用时请明确选择地域。卷连接辅助方法可单独用于计算本地配置。极速版通过 POP 管理卷，在沙箱内通过挂载点读取文件。
