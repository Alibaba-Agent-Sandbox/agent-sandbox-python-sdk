# 创建、连接和释放沙箱

模板定义镜像和运行配置。沙箱是从模板启动的实例，每台实例有自己的 `sandbox_id`。保存这个 ID，其他进程就能连接同一台实例。下面的方法按实例是否已经存在、你是否需要在里面工作来选择。[选择模板](template.md) · [暂停、恢复与终止状态](#sandbox-状态)

| 想做什么 | 调用 | 会发生什么 |
| --- | --- | --- |
| 启动一台实例 | [`client.Sandbox.create(template_id=..., team_id=...)`](#sandboxcreate) | 分配新实例，返回可执行命令和读写文件的句柄 |
| 只查已有实例状态 | [`client.Sandbox.get_info(sandbox_id, team_id=...)`](#sandboxget_info) | 返回实例信息，查询本身不会恢复实例 |
| 接着使用已有实例 | [`client.Sandbox.connect(sandbox_id, team_id=...)`](#sandboxconnect) | 返回该实例的句柄，已暂停的实例在服务允许时会恢复 |
| 调整本实例的运行时限或网络 | [`sb.update(...)`](#sandboxupdate) | 保留实例 ID，时限和网络选项分别提交 |
| 暂时停用 | [`sb.pause()`](#sandboxpause) | 支持暂停的实例可在服务规定的保留期内按原 ID 恢复 |
| 用完释放 | [`sb.kill()`](#sandboxkill) | 终止这一台实例，启动模板仍可复用 |

[配置凭据](configuration.md) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

**检索实例和更改配置**　[`list`](#sandboxlist)、[`update`](#sandboxupdate)、[`append_mounts`](#sandboxappend_mounts)、[`allocate_l4_endpoint`](#sandboxallocate_l4_endpoint)

**健康和访问地址**　[`is_running`](#sbis_running)、[`get_host`](#sbget_host)、[`upload_url`](#sbupload_url)、[`download_url`](#sbdownload_url)

**MCP 与实例指标**　[`get_mcp_url`](#sbget_mcp_url)、[`get_mcp_token`](#sbget_mcp_token)、[`get_metrics`](#sbget_metrics)

## 创建实例、运行命令与清理

运行前，设置目标 Team 的 ID（`SANDBOX_TEAM_ID`）和该 Team 中已就绪的 Linux 模板 ID（`SANDBOX_TEMPLATE_ID`）。在 [Agent Sandbox 控制台](https://console.aliyun.com/sandbox)选择对应地域和 Team，复制 Team ID，也可以向管理员索取。已有这个 Team 的 API Key 时，通过运行环境设置 `SANDBOX_API_KEY`。

本例按模板 ID 启动并省略 CPU 和内存，不需要模板读取权限。仅配置 RAM 时，在 Team 中查找已有 Key 需要 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey`。SDK 会尝试使用唯一有效且能读取完整值的 Key。找不到、找到多个或只能读到掩码时，请配置所选的 Key。[配置 Team API Key](configuration.md#配置-team-api-key)

```python
import os
from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
template_id = os.environ["SANDBOX_TEMPLATE_ID"]
api_key = os.environ.get("SANDBOX_API_KEY") or None
client = AgentSandbox(
    endpoint="sandbox.cn-hangzhou.aliyuncs.com",
    api_key=api_key,
    api_key_team_id=team_id if api_key else None,
)
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, timeout=120)
try:
    print(sb.sandbox_id)
    print(sb.commands.run("printf ready").stdout)
finally:
    sb.kill()
```

程序打印实例 ID 和 `ready`，最后释放实例。使用标准地域地址时，`create()` 和 `connect()` 返回的实例可以直接执行命令、读写文件和使用终端。[命令、终端和文件](data.md)

支持完整暂停的实例可以用 `sb.pause()` 暂停，用 `sb.connect()` 恢复。恢复后可以继续读取原来的文件。[Sandbox 状态](#sandbox-状态)

要用同一个镜像准备多个 CPU 和内存组合，可以在创建模板时设置默认规格，并在启动实例时选档。[创建多规格模板](template.md#用同一个模板启动不同规格的实例)

## Sandbox

### `Sandbox.create`

**入参**

分别用 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 选择启动来源，每次填写其中一项。省略规格时，传 `template_id` 直接按填写的 ID 启动；传 `template_name` 先按原名（`templateName`）提交给实例网关，网关返回 HTTP 404 时再按受管多规格模板名称查找默认档并启动。

`cpu` 和 `memory_size` 用来选择已有的云模板。例如，指定 `cpu=0.5, memory_size=2048` 时，SDK 会查找两项都匹配的模板，用该模板的真实 ID 启动实例。找不到匹配规格时不会创建实例。要设置新规格，请先[创建模板](template.md#templatecreate)。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `template_id` | `str` | 非必填 | 已就绪模板的 ID。按 ID 选规格需 `sandbox:GetTemplate`。用默认档 ID 启动默认档只查该 ID。需要查其他档时还需 `sandbox:ListTemplates`。省略规格时直接按填写的 ID 启动 |
| `team_id` | `str` | 必填 | Team ID |
| `idempotency_key` | `str` | 非必填 | 本次创建的幂等键，通过 `Idempotency-Key` 请求头发送。长度 1～255，仅允许小写 ASCII 字母、数字和连字符。见[创建请求的幂等重试](#创建请求的幂等重试) |
| `template_name` | `str` | 非必填 | 模板名称、`名称:构建标签` 或服务支持的镜像名称，按 `templateName` 提交。省略规格时，网关返回 404 后才用 `sandbox:ListTemplates` 查找受管多规格默认档（带 `idempotency_key` 且配置 RAM 时前置单次查找）；选规格或列表缺少 CPU 与内存时分别需要 `sandbox:ListTemplates` 和 `sandbox:GetTemplate` |
| `snapshot_id` | `str` | 非必填 | 快照 ID，按原值提交，由当前 Team 的实例服务解析 |
| `snapshot_name` | `str` | 非必填 | 使用 `TeamName/name[:tag]` 选择快照 |
| `cpu` | `int` 或 `float` | 非必填 | 要匹配的 vCPU 核数，可含小数。与 `memory_size` 同时填写或同时省略，只填一项会抛出 `ValueError` |
| `memory_size` | `int` | 非必填 | 要匹配的内存容量（MB）。按快照创建时与 `cpu` 一起省略 |
| `timeout` | `int` | 非必填 | 实例运行时限，以秒计，按原值提交，由实例网关应用服务限额 |
| `on_timeout` | `'kill' / 'pause' / 'pause_filesystem'` | 非必填 | 到期动作。`"kill"` 终止实例，`"pause"` 请求完整暂停，`"pause_filesystem"` 请求只保存文件系统。实际暂停和恢复方式取决于服务和模板。 |
| `auto_pause_memory` | `bool` | 非必填 | 显式指定到期暂停时是否保存内存。传 `on_timeout="pause"` 并省略此项时使用服务默认行为。`on_timeout="pause_filesystem"` 会请求 `False`，与显式的 `True` 冲突。 |
| `auto_resume` | `bool` | 非必填 | 省略时不发送此项。设为 `True` 时请同时配置 `on_timeout="pause"`，见[配置到期暂停和自动恢复](#配置到期暂停和自动恢复)。杭州服务在单独传 `True` 或同时传 `on_timeout="kill"` 时返回 HTTP 400，异常中可读请求 ID |
| `metadata` | `dict[str, str]` / `None` | 非必填 | 字符串键值对。可传现网的 `fc.sandbox.storage.*` 挂载配置、`fc.sandbox.auth.role`、`layerTemplateMounts` 等值。选档不会向元数据添加字段。结构化参数和元数据写入同一键时，以结构化参数为准，例如 `sandbox_id` 优先于 `metadata["fc.sandbox.id"]`。其他键按原值提交 |
| `mcp` | `dict[str, Any]` | 非必填 | 传入 MCP 服务配置的 JSON 对象，保留键名、嵌套值和显式空对象。MCP 网关进程与访问令牌由所选模板或应用准备。 |
| `secure` | `bool` | 非必填 | 是否要求 envd 实例令牌，默认 `True`。业务端口访问由网络策略控制 |
| `layer_template_mounts` | `list[LayerTemplateMountOptions]` | 非必填 | 每项填写实例内的 `mount_dir` 和 `layer_templates=[{"layer_template_id": layer_id}]`。同时传入 `metadata["layerTemplateMounts"]` 时，以结构化参数为准 |
| `layer_template_mounts[].mount_dir` | `str` | 必填 | 实例内的挂载目录 |
| `layer_template_mounts[].layer_templates` | `list[LayerTemplateRefOptions]` | 必填 | 挂载到该目录的 Layer 模板列表 |
| `layer_template_mounts[].layer_templates[].layer_template_id` | `str` | 必填 | Layer 模板的 ID |
| `env_vars` | `dict[str, str]` / `None` | 非必填 | 实例环境变量 |
| `network` | `SandboxNetworkCreateConfig` / `None` | 非必填 | `allow_public_traffic=False` 可禁止匿名访问业务端口。杭州实测，只传 `https_ports` 时创建返回 400，同时明确填写 `allow_internet_access` 和 `allow_public_traffic` 后创建返回 201。SDK 按原值提交，实际转发协议取决于部署 |
| `iam` | `SandboxIdentityConfig` | 非必填 | 工作负载身份。可提交具名 `tokens`，也可通过 `managed_identity` 配置托管身份 |
| `ingress_vpc_config` | `VpcConfig` | 非必填 | 入站 VPC、交换机和安全组，须先开通入站 VPC |
| `egress_vpc_config` | `VpcConfig` | 非必填 | 同地域的出口 VPC、交换机和安全组 |
| `volume_mounts` | `list[SandboxVolumeMountOptions]` | 非必填 | 从模板创建时按卷名和实例内的绝对路径挂载。SDK 原样提交路径，由服务判断能否挂载到该位置 |
| `sandbox_id` | `str` | 非必填 | 使用获准的自定义实例 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |
| `envd_url` | `str` | 非必填 | 该实例用于健康检查、文件 HTTP 和 RPC 的 envd 地址 |
| `envd_direct_url` | `str` | 非必填 | 生成上传和下载链接所用的外部实例地址 |
| `envd_version` | `str` | 非必填 | 该实例运行的 envd 版本 |
| `proxy` | `str` | 非必填 | 用于本次控制请求及新实例句柄的 HTTP 或 SOCKS5 代理 URL |
| `logger` | `logging.Logger` | 非必填 | 接收控制和实例请求的日志 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `SandboxNetworkCreateConfig` | `https_ports: list[int]`、`allow_internet_access: bool`、`allow_public_traffic: bool`、`allow_out: list[str]`、`deny_out: list[str]`、`mask_request_host: str`、`rules: dict[str, list[HttpHeaderRuleOptions]] / None`、`egress_proxy: SandboxEgressProxyOptions / None` |
| `SandboxEgressProxyOptions` | `address: str`、`username: str`、`password: str`。发给实例网关的 SOCKS5 代理配置。杭州拒绝非空配置，返回 HTTP 400。 |
| `HttpHeaderRuleOptions` | `transform: HttpHeaderTransformConfig`（非必填）。可省略 transform，也可传入空规则 `{}` 或空转换 `{"transform": {}}`。同一主机的多条规则按输入顺序发送，服务决定是否接受。 |
| `HttpHeaderTransformConfig` | `tls_skip_verify: bool`、`headers: dict[str, str]`、`header_value_replacements: list[HeaderValueReplacementOptions]`（均非必填），可以传入空对象。 |
| `HeaderValueReplacementOptions` | `placeholder*: str`、`value*: str` |
| `SandboxIdentityConfig` | `managed_identity: ManagedIdentityConfig`、`tokens: dict[str, SandboxIamTokenOptions]` |
| `SandboxIamTokenOptions` | `audience*: str`、`token_type*: str`。按所需令牌名称填写，例如 `{"work": {"audience": "service.example", "token_type": "JWT-SVID"}}`。 |
| `ManagedIdentityConfig` | `name*: str`、`session_policy: dict[str, Any]`、`role_domains: list[str]`、`fail_strategy: str`、`oauth: OAuthConfig` |
| `OAuthConfig` | `m2m: list[OAuthProviderOptions]`、`jwt: str`、`user_id: str`、`authorization_state: str`、`callback_url: str` |
| `OAuthProviderOptions` | `provider*: str`、`scopes: list[str]`、`custom_parameters: dict[str, Any]`。`provider` 是阿里云 Agent Identity 中的 OAuth 授权配置名，M2M 配置按该名称发送，同一名称只能出现一次。 |
| `VpcConfig` | `vpc_id: str`、`security_group_id: str`、`v_switch_ids: list[str]` |
| `SandboxVolumeMountOptions` | `name*: str`、`path*: str` |


应用 OAuth 的 `m2m` 按授权配置名填写，可传 `scopes` 和 `custom_parameters`。用户委托 OAuth 直接在访问目标的 `network.rules` 请求头或 `header_value_replacements` 的 `value` 中填写 `${fc.sandbox.identity.oauth.userFederation:授权配置名}`。无需在 `oauth` 中重复声明配置名列表。按用户标识配置时在 `user_id` 和 `jwt` 中选一项。授权回调同时提供 `authorization_state` 和 `callback_url`。

显式传入的 `network={}` 保持为空对象。空的 `oauth={}` 不会生成额外网络配置。

可在 `network["rules"]` 提交服务身份规则 `@fc.sandbox.identity`，并保留规则里的原始请求头名称。设置 `tls_skip_verify` 时，SDK 原样提交主机键，如 `example.com` 或 `example.com:443`。

**出参**　同步返回 `Sandbox`，异步返回 `AsyncSandbox`。

<a id="控制返回对象"></a>
<a id="preview-control-metadata"></a>
<a id="preview-control-sandbox-network"></a>
<a id="preview-control-sandbox-connection"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `sb.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `sb.team_id` | `str` | 必返 | 本次创建或连接指定的 Team ID。 |
| `sb.sandbox_domain` | `str` | 必返 | 实例回执中的原始域名。使用私网网关时，用 `sb.get_host(port)` 获取实际业务地址。 |
| `sb.traffic_access_token` | `str` 或 `None` | 必返 | 访问受保护业务端口的令牌。未提供时为 `None`。 |
| `sb.envd_api_url` | `str` | 有实例服务地址时可读 | 命令、文件和终端服务地址。 |
| `sb.envd_direct_url` | `str` | 有直连地址时可读 | 供外部客户端使用文件 URL 的实例专属地址。 |
| `sb.commands` | `Commands` 或 `AsyncCommands` | 数据连接可用时可读 | 命令操作。 |
| `sb.files` | `Filesystem` 或 `AsyncFilesystem` | 数据连接可用时可读 | 文件操作。 |
| `sb.pty` | `Pty` 或 `AsyncPty` | 数据连接可用时可读 | 交互式终端操作。 |
| `sb.result` | `SandboxConnectionResult` | 必返 | 本次创建或连接的结果。 |
| `sb.result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `sb.result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `sb.result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `sb.result.sandbox` | `SandboxConnectionInfo` | 必返 | 实例及其连接信息。 |
| `sb.result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `sb.result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `sb.result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `sb.result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `sb.result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `sb.result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`s = sb.result.sandbox`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `s.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `s.state` | `str` | 可缺 | 实例状态。 |
| `s.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `s.template_id` | `str` | 可缺 | 从多规格模板直接启动且来源已确认时返回默认档 ID。其他实例沿用服务返回的标识，可能是 `base` 等别名。普通模板的回执保留服务返回的空字符串。 |
| `s.template_name` | `str / None` | 可缺 | 服务返回的模板名称；已确认多规格来源时为公开名称。不根据模板 ID 或 alias 猜测。省略时为 `UNSET`，显式 null 为 `None`。 |
| `s.snapshot_id` | `str` | 可缺 | 服务返回的源快照 ID。 |
| `s.started_at` | `str` | 可缺 | 启动时间。 |
| `s.end_at` | `str` | 可缺 | 预计到期时间。 |
| `s.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `s.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `s.cpu` | `int` 或 `float` | 可缺 | 分配的 vCPU 核数。 |
| `s.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `s.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `s.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `s.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `s.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `s.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `s.network.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
| `s.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `s.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `s.network.rules` | `dict[str, list[dict[str, Any]]] / None` | 可缺 | 服务返回的目标主机及相应请求头规则。省略为 `UNSET`，显式空值为 `None`。 |
| `s.network.https_ports` | `list[int] / None` | 可缺 | 回包中的 HTTPS 端口列表。 |
| `s.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 可缺 | 回包中的出站代理信息。 |
| `s.network.egress_proxy.address` | `str / None` | 可缺 | 回包中的代理地址。 |
| `s.network.egress_proxy.username` | `str / None` | 可缺 | 回包中的代理用户名。 |
| `s.resource_tags` | `list[ResourceTagInfo] / None` | 服务返回时可读 | 云资源标签，省略时为 `UNSET`，显式 null 为 `None`。 |
| `s.resource_tags[i].tag_key` | `str / None` | 可缺 | 标签键。省略时为 `UNSET`，显式 null 为 `None`。 |
| `s.resource_tags[i].tag_value` | `str / None` | 可缺 | 标签值。省略时为 `UNSET`，显式 null 为 `None`。 |
| `s.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `s.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `s.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `s.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `s.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `s.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `s.domain` | `str` | 必返 | 实例流量入口的基础域名。 |
| `s.access_token` | `str` | 启用 envd 认证时必返 | 用于命令、文件与终端服务的实例令牌。 |
| `s.traffic_access_token` | `str` | 可缺 | 用于受保护业务端口的流量令牌。 |
| `s.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的附加字段，如 `envdVersion`、`accountID`、`userID`、`secure`、`clientID`、`alias`、`cpuCount`、`memoryMB`、`diskSizeMB`。实例令牌通过上表对应属性读取。 |

如果创建返回 HTTP 201，但 SDK 无法建立数据连接（例如服务返回的 envd 版本无法解析），捕获 `CloudResponseContractError`。通过 `exc.request_id` 查本次请求 ID，`getattr(exc, "sandbox_id", None)` 取已确认的实例 ID，`getattr(exc, "template_id", None)` 取回包中的模板标识，可能是别名或空字符串。先用实例 ID 调用 `client.Sandbox.get_info` 核对，再决定重连或释放。没有实例 ID 时，先在同一 Team 的实例列表中核对创建时间和自定义元数据，避免重复创建。

实例及嵌套的网络对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

读取模板名称和资源标签时，用 `value is UNSET` 判断服务是否省略字段，用 `value is None` 判断显式 null，其他情况读取返回值。标签键和值采用相同规则。

**调用**

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, timeout=120)
print({"sandbox_id": sb.sandbox_id, "template_id": sb.result.sandbox.template_id})
```

**实际输出**

```text
{'sandbox_id': '<sandbox-id>', 'template_id': '<template-reference>'}
```

#### 配置到期暂停和自动恢复

需要让实例在到期后休眠、再次访问时恢复，可在创建时同时设置 `on_timeout="pause"` 和 `auto_resume=True`。保存实例 ID，恢复后继续使用同一个实例。

```python
sb = client.Sandbox.create(
    template_id=template_id,
    team_id=team_id,
    timeout=600,
    on_timeout="pause",
    auto_resume=True,
)
print(sb.sandbox_id)
```

如果要永久释放实例，使用 [`Sandbox.kill`](#sandboxkill)。需要在销毁前运行命令时，在模板中[配置钩子](template.md#配置销毁前的钩子)。极速版官方暂停指南目前未开放通过内存选项配置仅保留文件系统的暂停。SDK 可以提交 `pause_filesystem` 或 `auto_pause_memory=False`，请求成功只能确认服务已受理。[极速版暂停与恢复指南](https://help.aliyun.com/zh/agent-sandbox/pause-and-resume)

#### 创建超时或断连后查找实例

即使客户端超时或断连，沙箱仍可能已经创建。极速版公开网关目前不支持按幂等键去重，重复提交可能新建并计费多台实例。[极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

沿用[快速开始](#创建实例运行命令与清理)中的客户端初始化和资源 ID。每个任务生成一个唯一标识，在调用 `create` 前将它保存到任务记录。下面是创建时设置元数据的方式。

```python
from uuid import uuid4

from agent_sandbox_sdk import CloudApiError

task_id = str(uuid4())
# 将 task_id 保存到任务记录后，再发送创建请求。
try:
    sb = client.Sandbox.create(
        template_id=template_id, team_id=team_id, metadata={"task_id": task_id}, timeout=600,
    )
except CloudApiError as exc:
    print(exc.request_id, getattr(exc, "sandbox_id", None))
    raise
```

拿到创建回执后，保存 `sb.sandbox_id`，任务结束时用 [`sb.kill()`](#sandboxkill) 释放实例。创建结果未确认时，按以下方式查询。

- 已经拿到实例 ID 时，用 `client.Sandbox.get_info(sandbox_id, team_id=team_id)` 查当前状态。
- 没拿到实例 ID 时，在原地域和 Team 先从任务记录取得原 `task_id`，再按以下方式查找。读完所有页，保留匹配的实例 ID。暂时没有结果时，可稍后再查。仍不能确认时，保留创建时间和请求 ID 并联系支持。

```python
pages = client.Sandbox.list(team_id=team_id, metadata={"task_id": task_id})
while pages.has_next:
    for item in pages.next_items():
        print(item.sandbox_id)
```

找到实例后，可用该 ID [连接](#sandboxconnect)，或按 ID [释放](#sandboxkill)。

#### 创建请求的幂等重试

[安装 SDK](../README.md#从源码安装)后，`Sandbox.create` 和 `AsyncSandbox.create` 可用 `idempotency_key` 参数发送 `Idempotency-Key` 请求头。以下步骤仅用于已开启幂等的网关。让应用依赖重试前，先在目标地域和 Team 的隔离环境确认同键同参返回相同实例 ID。

**首次创建前，准备并保存一次请求。** 从快速开始取得 `template_id` 和 `team_id`。此段也为本次测试准备任务标识。使用实际模板 ID，并省略 `cpu` 和 `memory_size`，方便跨进程复用同一请求。将下列 `creation` 连同首次请求时间、地域和网关地址保存到业务任务中。

```python
from uuid import uuid4

task_id = str(uuid4())
creation = {
    "template_id": template_id,
    "team_id": team_id,
    "idempotency_key": str(uuid4()),
    "metadata": {"task_id": task_id},
    "timeout": 600,
    "request_timeout": 120,
}
```

**发送请求。** 首次发送和后续重试均使用已保存的 `creation`。重试时只运行这一步，沿用原地域和网关。键从首次认领起有效 24 小时。超期后再用原键可能创建并计费一台新实例。

```python
from agent_sandbox_sdk import CloudApiError

try:
    sb = client.Sandbox.create(**creation)
except CloudApiError as exc:
    print(exc.status_code, exc.code, exc.error_code, exc.should_retry, exc.request_id)
    if sandbox_id := getattr(exc, "sandbox_id", None):
        print(sandbox_id)
    raise
else:
    print(sb.sandbox_id, sb.result.api_metadata.request_id)
```

保存收到的实例 ID，任务结束后用 [`sb.kill()`](#sandboxkill) 释放实例。网关同时返回数值 `code` 和语义码 `error_code` 时，可分别从 `exc.code` 和 `exc.error_code` 读取。未取得 HTTP 响应时，`exc.status_code` 为 `UNSET`。

| 结果 | 如何处理 |
| --- | --- |
| 首次成功或重放返回 `201` | 保存 `sb.sandbox_id` 并停止重试。需要当前状态时按实例 ID 查询。旧回执中的 ID 和域名仍可重放，即使实例已过期或删除 |
| 未收到完整响应 | 在入口已验证且键仍有效时，用原键、原路径和原参数重试。换键或去掉键可能新建一台实例 |
| `409 idempotency_in_progress`，`exc.should_retry is True` | 原请求仍在执行或结果尚未保存，退避后用原键重试 |
| `409 idempotency_request_mismatch` | 恢复原请求查询结果，核对路径、资源组及创建参数 |
| `504` 且网关报告创建结果未确认，例如 `create_outcome_unknown` | 停止自动重试。保存请求 ID 和收到的实例 ID，先核对资源 |
| `499` 且网关报告取消后的回滚未确认，`exc.should_retry is False` | 停止自动重试，按实例 ID 或原创建条件核对资源 |
| `422 idempotency_outcome_unknown` 或其他 `exc.should_retry is False` 的响应 | 停止自动重试。记录请求 ID，有实例 ID 时用 `Sandbox.get_info` 核对，否则用地域、Team、创建时间、模板及业务标识查询实例列表 |
| 临时错误且 `exc.should_retry is True`，例如可重试的 `429` 或 `503` | 在键有效期和业务期限内用原键退避重试。用 `exc.header_values.get("retry-after", [])` 读取服务指定的等待时间。`exc.should_retry is None` 表示服务没有给出明确的重试提示 |

SDK 每次调用只提交一次创建写请求。应用需要限制重试次数和总时长，并在键有效期前停止重试。SDK 的 `request_timeout` 约束 HTTP 等待，创建参数 `timeout` 约束实例寿命。

只配置 Team Key、按名称创建且不选规格时，带键请求直接把 `templateName` 交给网关解析。[显式传入 RAM `credential`](configuration.md#配置-ram-凭据)时，带键请求会前置单次查询受管多规格默认档，命中则发默认档真实 `templateID`，未命中则原样发 `templateName`，保证每次调用只提交一次创建写请求。跨版本或凭据配置重试时，名称解析可能改变提交值。需要跨配置重试时，请从首次调用起使用同一个实际 `template_id`。应用通过现有 HTTP 代码集成时，也可以在单次创建调用的 `api_headers` 中传键。SDK 使用 `POST /sandboxes`；直接通过 `POST /v2/sandboxes` 创建的客户端须沿用原路径。已开通的网关在同一 Team 的两个入口间共用键，切换路径会触发冲突。用原生 HTTP 调用时还需保留原资源组和查询串。

保持与首次请求完全相同的创建参数。网关将 `metadata`、`env_vars` 和 `network` 的省略和显式 `None` 视为等价。改成空对象、调整数组或查询串顺序、把省略的实例时限改为显式值，都可能触发冲突。若网关未能保存回执，或完整回执超过 2 MiB，后续可能只能得到 409 或 422。先核对原资源，再决定是否发起新的逻辑创建。排查时尽量使用请求 ID、实例 ID 和任务标识，避免把含实例令牌的完整响应放进日志或工单。

### `Sandbox.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `team_id` | `str` | 必填 | Team ID |
| `template_id` | `str` | 非必填 | 固定规格模板 ID 或多规格模板任一档 ID。汇总多规格模板时，缺少成员 ID 会抛出 `TemplateOperationError` |
| `template_name` | `str` | 非必填 | 云模板名称，保留大小写。单独按名称查询时也可用多规格模板的公开名。 |
| `resource_tags` | `list[ResourceTagOptions]` | 非必填 | 按云资源标签筛选，可与状态、模板名或模板 ID 同传。省略 `metadata` 时，空列表 `[]` 也会发送到区域 POP |
| `resource_tags[].tag_key` | `str` | 非必填 | 标签键。在杭州查询时，省略键会收到服务端的 `InvalidParameter` |
| `resource_tags[].tag_value` | `str` | 非必填 | 标签值。省略时匹配该键下的所有值，显式 `""` 只匹配空值 |
| `next_token` | `str / None` | 非必填 | 上一页的续页标记。查第一页时省略，显式空字符串按原值发送 |
| `max_results` | `int` | 非必填 | 请求的每页条数。省略时使用服务默认值 |
| `metadata` | `dict[str, str]` | 非必填 | 按实例元数据键值筛选。非空时不能与模板条件或非空资源标签同传。续页沿用相同条件 |
| `state` | `list[str]` | 非必填 | 省略时使用服务默认范围，区域 POP 可能返回已终止的实例。查历史终态请显式传 `["terminated"]` |
| `order` | `str` | 非必填 | 请求的排序方向，如 `asc`、`desc`。杭州服务接受这个字段，实测没有改变结果顺序。 |
| `started_after` | `datetime / str` | 非必填 | 起始时间。可传带时区的时间或 ISO 8601 字符串。未带时区的 `datetime` 按本机时区解释。杭州服务接受这个字段，实测仍返回指定时间以前的记录。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |


例如，查询带有 `stage` 标签的已终止实例。若只查测试环境，把筛选项改为 `{"tag_key": "stage", "tag_value": "test"}`。

```python
pages = client.Sandbox.list(
    team_id=team_id, state=["terminated"], resource_tags=[{"tag_key": "stage"}]
)
while pages.has_next:
    for item in pages.next_items():
        print(item.sandbox_id)
```

按模板或资源标签查询时，SDK 用 RAM 签名访问区域 POP。省略 `metadata` 且显式传入 `resource_tags=[]` 也会向区域 POP 发送 `[]`。若只有 Team Key，且无需按模板或标签筛选，请省略 `resource_tags`。区域 POP 列表可能不含实例元数据。[按筛选条件选择凭据](configuration.md#配置-team-api-key)

- 同时传 `template_id` 和 `template_name` 时，请使用云端的物理模板 ID 和名称。SDK 将两项原样提交给区域 POP，由服务决定筛选结果，无需读取模板或汇总其他规格。
- 只按非空 `template_id` 查询时，SDK 用 `GetTemplate` 识别多规格模板。普通模板以及详情返回 `404 TemplateNotFound` 的历史模板按原 ID 查询，保留服务返回的快照恢复记录。读取权限不足时返回服务错误。
- 只按非空 `template_name` 查询时，云模板名精确匹配优先，已删除的同名模板也可能命中。首页为空且没有后续游标时，SDK 再查找可见的同名多规格模板。如果这次补查模板列表收到 401 或 403，SDK 返回原来的空页。
- 汇总多规格模板时，SDK 按各档真实 ID 匹配当前页，返回默认档 ID 和公开名，排除快照恢复的实例。可通过 `item.extra_fields["templateID"]` 读取实例对应的真实档位 ID。服务返回档位名称时，可通过 `item.extra_fields["templateName"]` 读取。空页仍可能有下一页，完整遍历可能读取 Team 内所有符合其他条件的实例。见[分页续读](pagination.md)。

单独按 `metadata` 查询时，使用 Team Key。实例网关与区域 POP 没有同时按元数据和模板或资源标签筛选的接口。非空 `metadata` 与 `template_id`、`template_name` 或非空 `resource_tags` 同传时，SDK 在发请求前抛出 `PreviewUnsupportedError`。需要交集时，可用相同的 Team 和状态分别查完两组结果，按 `sandbox_id` 取交集。两次查询之间实例状态可能变化。

**出参**　同步返回 `CloudPaginator[SandboxInfo, SandboxPage]`，异步返回 `AsyncCloudPaginator[SandboxInfo, SandboxPage]`。

<a id="preview-control-pages"></a>
<a id="return-paginator"></a>
<a id="preview-control-page-sandbox"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 初始为 `True` | 能继续取页时为 `True`。读完最后一页或发现分页格式错误时为 `False`。 |
| `pages.query` | `dict` | 必返 | 原始查询的副本，保存 Team、已传的业务筛选、页大小和初始游标。修改副本不会改变下一页查询。 |
| `pages.limit` | `int` | 可缺 | 调用时指定的 max_results，省略时为 UNSET。 |
| `pages.next_token` | `str` 或 `None` | 可能为 `None` | 初始为传入的游标，省略时为 `None`。成功取页后是下一页的游标，读完为 `None`。 |
| `pages.last_result` | `SandboxPage` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近收到的整页结果。 |
| `pages.last_metadata` | `ApiMetadata` 或 `UNSET` | 取得首个响应前为 `UNSET` | 最近一页的响应信息，即 `last_result.api_metadata`。 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 初始为 `None` | 页中缺少条目列表或重复返回同一游标时保存的异常，`next_items()` 同时抛出该异常。 |
| `pages.pagination_error.message` | `str` | 发生分页错误时 | 错误说明。 |
| `pages.pagination_error.details` | `dict` | 发生分页错误时 | 空字典。 |
| `pages.pagination_error.last_result` | `SandboxPage` | 发生分页错误时 | 发生错误的那一页。 |

调用 `pages.next_items()`（异步加 `await`）返回 `list[SandboxInfo]`，本页无匹配项时为 `[]`。`page = pages.last_result`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `page.code` | `str` 或 `None` | POP 可返回 | 原生 POP 的业务结果码。实例网关页为 `None`。 |
| `page.message` | `str` 或 `None` | POP 可返回 | 原生 POP 的业务结果说明。实例网关页为 `None`。 |
| `page.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `page.sandboxes` | `list[SandboxInfo]` | 必返 | 本页条目列表，可以为空。 |
| `page.max_results` | `int` | 区域 POP 可返回 | 本页大小。初始传参可读 `pages.limit`。 |
| `page.next_token` | `str / None` | 可缺 | 非空游标可用于续页。空字符串、null 和省略都表示本次查询结束。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次实例列表请求的响应信息。 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `page.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 原生 POP 返回时可含 success、httpStatusCode 等响应信封字段。 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`item` 为本页列表中的一个 `SandboxInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `item.state` | `str` | 可缺 | 实例网关返回实例状态。原生 POP 省略该字段时为 `UNSET`。终止状态为 `terminated`。 |
| `item.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `item.template_id` | `str` | 可缺 | 服务返回的模板标识，实例网关有时只返回模板名称。汇总多规格模板时为默认档 ID。 |
| `item.template_name` | `str / None` | 可缺 | 模板名称。省略时为 `UNSET`，显式 null 为 `None`。 |
| `item.snapshot_id` | `str` | 可缺 | 服务返回的源快照 ID。 |
| `item.sandbox_domain` | `str / None` | 可缺 | 服务在该次实例回包中提供的域名。 |
| `item.started_at` | `str` | 可缺 | 启动时间。 |
| `item.end_at` | `str` | 可缺 | 预计到期时间。 |
| `item.created_at` | `str` | POP 返回时可读 | 创建时间。 |
| `item.updated_at` | `str` | POP 返回时可读 | 最后更新时间。 |
| `item.cpu` | `int` 或 `float` | 可缺 | 分配的 vCPU 核数。按服务返回的整数或小数读取。 |
| `item.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `item.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `item.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `item.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 实例当前挂载的卷。服务省略时为 `UNSET`，返回空数组时为 `[]`。 |
| `item.volume_mounts[i].name` | `str` | 每项必返 | 卷名称。 |
| `item.volume_mounts[i].path` | `str` | 每项必返 | 实例内的挂载目录。 |
| `item.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `item.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `item.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `item.network.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
| `item.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `item.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `item.network.rules` | `dict[str, list[dict[str, Any]]] / None` | 可缺 | 服务返回的目标主机及相应请求头规则。省略为 `UNSET`，显式空值为 `None`。 |
| `item.network.https_ports` | `list[int] / None` | 可缺 | 回包中的 HTTPS 端口列表。 |
| `item.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 可缺 | 回包中的出站代理信息。 |
| `item.network.egress_proxy.address` | `str / None` | 可缺 | 回包中的代理地址。 |
| `item.network.egress_proxy.username` | `str / None` | 可缺 | 回包中的代理用户名。 |
| `item.resource_tags` | `list[ResourceTagInfo] / None` | 服务返回时可读 | 云资源标签，省略时为 `UNSET`，显式 null 为 `None`。 |
| `item.resource_tags[i].tag_key` | `str / None` | 可缺 | 标签键。省略时为 `UNSET`，显式 null 为 `None`。 |
| `item.resource_tags[i].tag_value` | `str / None` | 可缺 | 标签值。省略时为 `UNSET`，显式 null 为 `None`。 |
| `item.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `item.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `item.pause_mode` | `str` | POP 返回时可读 | 最近一次暂停保存的内容。 |
| `item.timeout` | `int` | POP 返回时可读 | 实例总超时时长，单位秒。 |
| `item.idle_timeout` | `int` | POP 返回时可读 | 空闲超时，单位秒。 |
| `item.paused_retention` | `int` | POP 返回时可读 | 暂停后的保留时长，单位秒。 |
| `item.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的附加字段，如 `accountID`、`userID`、`sandboxIdleTimeoutInSeconds`、`secure`、`clientID`、`alias`、`envdVersion`、`cpuCount`、`memoryMB`、`diskSizeMB`。POP 还可能返回 `teamName`、`resourceGroupID` 和 `autoPause`。 |

本页的条目和嵌套对象也可读取 `api_metadata`（同一页的响应信息）和 `extra_fields`（附加字段）。

本次 HTTP 状态码和请求 ID 分别读取 `pages.last_metadata.status_code`、`pages.last_metadata.request_id`。先调用 `pages.next_items()` 读取该页。

**调用**

```python
items = client.Sandbox.list(team_id=team_id, max_results=2).next_items()
print([{"sandbox_id": s.sandbox_id, "state": s.state} for s in items])
```

**实际输出**

```text
[{'sandbox_id': '<sandbox-id-1>', 'state': 'running'}, {'sandbox_id': '<sandbox-id-2>', 'state': 'terminated'}]
```

### `Sandbox.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`SandboxInfo`。例如，实例网关返回 `memoryMB=2048` 时，`info.memory_size` 为 `2048`。服务未返回容量时，对应字段为 `UNSET`。

<a id="sandbox-详情与分页结果"></a>
<a id="preview-control-sandbox-info"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `info.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `info.state` | `str` | 必返 | 实例状态。可返回 `running`、`paused`、`snapshotting`、`snapshot_failed`。终止实例的详情查询返回 404。 |
| `info.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `info.template_id` | `str` | 可缺 | 实例服务返回的模板标识，可能是模板名称。 |
| `info.template_name` | `str / None` | 可缺 | 模板名称。省略时为 `UNSET`，显式 null 为 `None`。 |
| `info.snapshot_id` | `str` | 可缺 | 服务返回的源快照 ID。 |
| `info.sandbox_domain` | `str / None` | 可缺 | 服务在该次实例回包中提供的域名。 |
| `info.started_at` | `str` | 可缺 | 启动时间。 |
| `info.end_at` | `str` | 可缺 | 预计到期时间。 |
| `info.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `info.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `info.cpu` | `int` 或 `float` | 可缺 | 分配的 vCPU 核数。 |
| `info.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `info.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `info.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `info.volume_mounts` | `list[SandboxVolumeMountInfo]` | 可缺 | 实例当前挂载的卷。服务省略时为 `UNSET`，返回空数组时为 `[]`。 |
| `info.volume_mounts[i].name` | `str` | 每项必返 | 卷名称。 |
| `info.volume_mounts[i].path` | `str` | 每项必返 | 实例内的挂载目录。 |
| `info.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `info.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `info.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `info.network.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
| `info.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `info.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `info.resource_tags` | `list[ResourceTagInfo] / None` | 服务返回时可读 | 云资源标签，省略时为 `UNSET`，显式 null 为 `None`。 |
| `info.resource_tags[i].tag_key` | `str / None` | 可缺 | 标签键。省略时为 `UNSET`，显式 null 为 `None`。 |
| `info.resource_tags[i].tag_value` | `str / None` | 可缺 | 标签值。省略时为 `UNSET`，显式 null 为 `None`。 |
| `info.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `info.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `info.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `info.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `info.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `info.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `info.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `info.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `info.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `info.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `info.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `info.network.rules` | `dict[str, list[dict[str, Any]]] / None` | 可缺 | 返回的目标主机、请求头转换和规则内容 |
| `info.network.https_ports` | `list[int] / None` | 可缺 | 回包中的 HTTPS 端口列表。 |
| `info.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 可缺 | 回包中的出站代理信息。 |
| `info.network.egress_proxy.address` | `str / None` | 可缺 | 回包中的代理地址。 |
| `info.network.egress_proxy.username` | `str / None` | 可缺 | 回包中的代理用户名。 |
| `info.extra_fields["envdAccessToken"]` | `str` | 可缺 | 服务实际返回的该实例 envd 令牌 |
| `info.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的附加字段，如 `accountID`、`userID`、`sandboxIdleTimeoutInSeconds`、`secure`、`clientID`、`alias`、`envdVersion`、`cpuCount`、`memoryMB`、`diskSizeMB`。 |

**按实例 ID 查询**

本次 HTTP 状态码和请求 ID 分别读取 `info.api_metadata.status_code`、`info.api_metadata.request_id`。

**调用**

```python
info = client.Sandbox.get_info(sandbox_id, team_id=team_id)
print(type(info).__name__, {
    "state": info.state,
    "cpu": info.cpu,
    "memory_size": info.memory_size,
    "disk_size": info.disk_size,
    "same_id": info.sandbox_id == sandbox_id,
})
```

**实际输出**

```text
SandboxInfo {'state': 'running', 'cpu': 2, 'memory_size': 2048, 'disk_size': 15360, 'same_id': True}
```

**在已连接的实例上查询**

```python
info = sb.get_info()
print({"response_type": type(info).__name__,
       "state": info.state, "cpu": info.cpu, "memory_size": info.memory_size,
       "disk_size": info.disk_size, "team_id": info.team_id})
```

**实际输出**

```text
{'response_type': 'SandboxInfo', 'state': 'running', 'cpu': 2, 'memory_size': 2048, 'disk_size': 15360, 'team_id': UNSET}
```

### `Sandbox.update`

**入参**

每次调用可修改 `timeout` 或 `network` 中的一项。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `timeout` | `int` | 非必填 | 实例运行时限，以秒计，按原值提交。网关从本次更新时间开始计算 |
| `network` | `SandboxNetworkUpdateOptions` | 非必填 | 完整的网络策略，包含本次要保留的所有规则。可通过 `{"https_ports": [32131]}` 提交端口列表，杭州的运行中实例更新返回 204 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

配置字典中带 `*` 的键在传入该字典时必填。

| 配置类型 | 字段与类型 |
| --- | --- |
| `SandboxNetworkUpdateOptions` | `https_ports: list[int]`、`allow_out: list[str]`、`deny_out: list[str]`、`allow_internet_access: bool`、`rules: dict[str, list[HttpHeaderRuleOptions]]`、`egress_proxy: SandboxEgressProxyOptions / None` |
| `SandboxEgressProxyOptions` | `address: str`、`username: str`、`password: str`。发给实例网关的 SOCKS5 代理配置。杭州拒绝非空配置，返回 HTTP 400。 |
| `HttpHeaderRuleOptions` | `transform: HttpHeaderTransformConfig`（非必填）。可省略 transform，也可传入空规则 `{}` 或空转换 `{"transform": {}}`。同一主机的多条规则按输入顺序发送，服务决定是否接受。 |
| `HttpHeaderTransformConfig` | `tls_skip_verify: bool`、`headers: dict[str, str]`、`header_value_replacements: list[HeaderValueReplacementOptions]`（均非必填），可以传入空对象。 |
| `HeaderValueReplacementOptions` | `placeholder*: str`、`value*: str` |


传 `network={"rules": None}` 可请求服务清除规则。给运行中的实例追加挂载请调用 `sb.append_mounts(...)`。

可在 `network["rules"]` 提交服务身份规则 `@fc.sandbox.identity`，并保留规则里的原始请求头名称。设置 `tls_skip_verify` 时，SDK 原样提交主机键，如 `example.com` 或 `example.com:443`。

暂停后刚重连时，更新网络可能收到 HTTP 409。请先查看这次请求的错误信息和实例状态，确认实例可用后按需重新提交完整策略。SDK 不自动重发更新。

**出参**　`SandboxInfo`。HTTP 204 表示更新成功，响应没有实例详情。`info.network` 为 `UNSET`，直接访问它的子字段会触发 `AttributeError`。如需读取当前网络设置，另调 [Sandbox.get_info](#sandboxget_info)，先判断详情中的网络对象是否存在。

```python
from agent_sandbox_sdk import UNSET

detail = client.Sandbox.get_info(sandbox_id, team_id=team_id)
if detail.network is not UNSET:
    print(detail.network.https_ports)
    proxy = detail.network.egress_proxy
    if proxy is not UNSET and proxy is not None:
        print(proxy.address)
```

以下字段描述更新回执 `info`。

<a id="preview-control-sandbox-update"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `info.sandbox_id` | `str` | 始终为 `UNSET` | 实例 ID。 |
| `info.state` | `str` | 始终为 `UNSET` | 实例状态。 |
| `info.team_id` | `str` | 始终为 `UNSET` | 实例所属的 Team ID。 |
| `info.template_id` | `str` | 始终为 `UNSET` | 创建实例的模板标识，可能是模板别名，如 `base`。 |
| `info.template_name` | `str / None` | 始终为 `UNSET` | 模板名称。 |
| `info.snapshot_id` | `str` | 始终为 `UNSET` | 创建实例所用的源快照 ID。 |
| `info.sandbox_domain` | `str / None` | HTTP 204 时为 `UNSET` | 服务在该次实例回包中提供的域名。 |
| `info.started_at` | `str` | 始终为 `UNSET` | 启动时间。 |
| `info.end_at` | `str` | 始终为 `UNSET` | 预计到期时间。 |
| `info.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `info.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `info.cpu` | `int` 或 `float` | 始终为 `UNSET` | 分配的 vCPU 核数。 |
| `info.memory_size` | `int` | 始终为 `UNSET` | 内存容量，单位 MB。 |
| `info.disk_size` | `int` | 始终为 `UNSET` | 磁盘容量，单位 MB。 |
| `info.metadata` | `dict[str, str]` | 始终为 `UNSET` | 自定义元数据，键和值均为字符串。 |
| `info.network` | `SandboxNetworkInfo` | 始终为 `UNSET` | 实例网络设置。 |
| `info.network.https_ports` | `list[int] / None` | 此入口不提供 | 从实例详情中读取。 |
| `info.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 此入口不提供 | 从实例详情中读取。 |
| `info.network.egress_proxy.address` | `str / None` | 此入口不提供 | 从实例详情中读取。 |
| `info.network.egress_proxy.username` | `str / None` | 此入口不提供 | 从实例详情中读取。 |
| `info.volume_mounts` | `list[SandboxVolumeMountInfo]` | HTTP 204 时为 `UNSET` | 实例挂载的卷与目录。此响应没有卷条目，需查询 `Sandbox.get_info` 读取卷名和实例内的路径。 |
| `info.resource_tags` | `list[ResourceTagInfo] / None` | 始终为 `UNSET` | 云资源标签。 |
| `info.on_timeout` | `str` | 始终为 `UNSET` | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `info.auto_resume` | `bool` | 始终为 `UNSET` | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `info.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `info.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `info.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `info.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `info.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `info.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `info.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `info.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `info.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `info.extra_fields` | `dict[str, Any]` | 必返 | 空字典。 |

本次 HTTP 状态码和请求 ID 分别读取 `result.api_metadata.status_code`、`result.api_metadata.request_id`。

**调用**

```python
result = sb.update(timeout=900)
print({"response_type": type(result).__name__,
       "sandbox_id": result.sandbox_id, "timeout": result.timeout})
```

**实际输出**

```text
{'response_type': 'SandboxInfo', 'sandbox_id': UNSET, 'timeout': UNSET}
```

### `Sandbox.append_mounts`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 运行中的实例 ID。用已绑定的实例调用时自动提供 |
| `team_id` | `str` | 必填 | 实例所属的 Team。用已绑定的实例调用时自动提供 |
| `named_volume_mounts` | `list[SandboxVolumeMountOptions]` | 非必填 | 新增的已注册卷，每项填写卷名 `name` 与实例内目录 `path` |
| `named_volume_mounts[].name` | `str` | 必填 | 已注册卷的名称 |
| `named_volume_mounts[].path` | `str` | 必填 | 卷在实例内的绝对挂载路径 |
| `inline_volume_mounts` | `InlineVolumeMountsOptions` | 非必填 | 新增的内联挂载。按类型传 `oss`、`agentic_fs`、`agentic_bucket`、`juice_fs` |
| `inline_volume_mounts.oss` | `InlineOSSMountsOptions` | 非必填 | 直接挂载 OSS 存储桶的配置 |
| `inline_volume_mounts.oss.mount_points` | `list[InlineOSSPointOptions]` | 非必填 | 本次新增的挂载点列表 |
| `inline_volume_mounts.oss.mount_points[].bucket_name` | `str` | 非必填 | 存储桶名称 |
| `inline_volume_mounts.oss.mount_points[].bucket_path` | `str` | 非必填 | 存储桶内要挂载的路径 |
| `inline_volume_mounts.oss.mount_points[].endpoint` | `str` | 非必填 | 存储桶所在地域的访问端点 |
| `inline_volume_mounts.oss.mount_points[].mount_dir` | `str` | 非必填 | 实例内的挂载目录 |
| `inline_volume_mounts.oss.mount_points[].read_only` | `bool` | 非必填 | 是否以只读方式挂载 |
| `inline_volume_mounts.agentic_fs` | `InlineAgenticFSMountsOptions` | 非必填 | 直接挂载 AgenticFS 文件系统的配置 |
| `inline_volume_mounts.agentic_fs.user_id` | `int` | 非必填 | 访问文件系统使用的用户 ID |
| `inline_volume_mounts.agentic_fs.group_id` | `int` | 非必填 | 访问文件系统使用的用户组 ID |
| `inline_volume_mounts.agentic_fs.mount_points` | `list[InlineAgenticFSPointOptions]` | 非必填 | 本次新增的挂载点列表 |
| `inline_volume_mounts.agentic_fs.mount_points[].server_addr` | `str` | 非必填 | 文件系统挂载地址 |
| `inline_volume_mounts.agentic_fs.mount_points[].mount_dir` | `str` | 非必填 | 实例内的挂载目录 |
| `inline_volume_mounts.agentic_bucket` | `InlineAgenticBucketMountsOptions` | 非必填 | 直接挂载 AgenticBucket 的配置 |
| `inline_volume_mounts.agentic_bucket.mount_points` | `list[InlineAgenticBucketPointOptions]` | 非必填 | 本次新增的挂载点列表 |
| `inline_volume_mounts.agentic_bucket.mount_points[].agentic_bucket` | `str` | 非必填 | 关联的 Agentic Bucket 名称 |
| `inline_volume_mounts.agentic_bucket.mount_points[].bucket_name` | `str` | 非必填 | 存储桶名称 |
| `inline_volume_mounts.agentic_bucket.mount_points[].bucket_path` | `str` | 非必填 | 存储桶内要挂载的路径 |
| `inline_volume_mounts.agentic_bucket.mount_points[].endpoint` | `str` | 非必填 | 存储桶所在地域的访问端点 |
| `inline_volume_mounts.agentic_bucket.mount_points[].mount_dir` | `str` | 非必填 | 实例内的挂载目录 |
| `inline_volume_mounts.agentic_bucket.mount_points[].read_only` | `bool` | 非必填 | 是否以只读方式挂载 |
| `inline_volume_mounts.juice_fs` | `InlineJuiceFSMountsOptions` | 非必填 | 直接挂载 JuiceFS 文件系统的配置 |
| `inline_volume_mounts.juice_fs.envs` | `dict[str, str]` | 非必填 | JuiceFS 环境变量。保留 `BASE_URL` 等变量名的原始拼写 |
| `inline_volume_mounts.juice_fs.mount_points` | `list[InlineJuiceFSPointOptions]` | 非必填 | 本次新增的挂载点列表 |
| `inline_volume_mounts.juice_fs.mount_points[].volume_name` | `str` | 非必填 | JuiceFS 卷名 |
| `inline_volume_mounts.juice_fs.mount_points[].mount_dir` | `str` | 非必填 | 实例内的挂载目录 |
| `inline_volume_mounts.juice_fs.mount_points[].remote_dir` | `str` | 非必填 | JuiceFS 卷内要挂载的目录 |
| `inline_volume_mounts.juice_fs.mount_points[].token` | `str` | 非必填 | 访问 JuiceFS 卷的令牌 |
| `inline_volume_mounts.juice_fs.mount_points[].args` | `list[str]` | 非必填 | 传给 JuiceFS 客户端的挂载参数列表 |
| `request_timeout` | `float / None` | 非必填 | 此次追加请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 此次追加的控制请求头 |

创建模板时用 `build_config={"install_storage_clients": True}` 安装存储客户端。给实例配置可访问目标 Bucket 的执行角色，启动实例后即可追加已注册的 OSS 卷。

用 `sb.append_mounts(...)` 时省略实例和 Team ID，两者均由该句柄提供。每次只传本次新增的挂载。省略两类挂载时会发送 `{}`，由服务判断是否接受。重复提交同一处挂载时可收到服务错误。字段是否适用取决于所选后端和实例权限。[阿里云追加挂载说明](https://help.aliyun.com/zh/agent-sandbox/append-mount-volume)

**出参**　`OperationSuccessResult`。成功的空正文响应可用 `dict(result)` 读取。用 `result.api_metadata.status_code`、`result.request_id` 读取本次追加的 HTTP 状态和请求 ID。服务错误使用 `exc.request_id`、`exc.details`。


| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str / None` | 可缺 | 正文提供的业务结果码 |
| `result.message` | `str / None` | 可缺 | 正文提供的结果说明 |
| `result.request_id` | `str / None` | 可缺 | 本次服务请求 ID，可来自正文或响应头 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次响应的状态码、请求 ID 和响应头 |
| `result.extra_fields` | `dict[str, Any]` | 可为空 | 正文中的额外服务字段 |

**调用**

```python
try:
    result = sb.append_mounts(named_volume_mounts=[{"name": volume_name, "path": mount_path}])
except CloudApiError as exc:
    print(exc.status_code, exc.code, bool(exc.request_id))
else:
    print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
204 <请求 ID>
```

挂载成功后，可用实例的文件接口读取挂载目录中的对象。缺少 OSS 执行角色时，服务曾返回 HTTP 409。模板缺少存储客户端时，服务曾返回 HTTP 400。

实例暂停并重连后，即使详情已显示 `running` 且 envd 健康，追加挂载仍可能返回 HTTP 409 `sandbox must be running`。捕获异常后，从 `exc.request_id` 读取这次挂载请求的 ID。

### `Sandbox.pause`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 支持完整暂停的实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `memory` | `bool` | 非必填 | 省略时使用服务默认行为。显式布尔值按原值提交，存盘方式及支持范围由服务决定 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

<a id="preview-control-ack"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = sb.pause()
print(result)
```

**实际输出**

```text
{}
```

### `Sandbox.connect`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID。连接已暂停的实例会恢复运行 |
| `team_id` | `str` | 必填 | Team ID |
| `timeout` | `int` | 非必填 | 重新连接后的时限，单位为秒。省略时由网关决定默认值 |
| `memory` | `bool` | 非必填 | 省略时使用服务默认行为。显式布尔值按原值提交，可从服务错误读取请求 ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |
| `envd_url` | `str` | 非必填 | 该实例用于健康检查、文件 HTTP 和 RPC 的 envd 地址 |
| `envd_direct_url` | `str` | 非必填 | 生成上传和下载链接所用的外部实例地址 |
| `envd_version` | `str` | 非必填 | 该实例运行的 envd 版本 |
| `proxy` | `str` | 非必填 | 用于本次控制请求及新实例句柄的 HTTP 或 SOCKS5 代理 URL |
| `logger` | `logging.Logger` | 非必填 | 接收控制和实例请求的日志 |
| `retries` | `int` | 非必填 | 同一实例连接收到 HTTP 429 时允许的重试次数。服务须提供有效的 Retry-After 秒数且等待不超出期限。默认 0 |

**出参**　同步返回 `Sandbox`，异步返回 `AsyncSandbox`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `sb.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `sb.team_id` | `str` | 必返 | 本次创建或连接指定的 Team ID。 |
| `sb.sandbox_domain` | `str` | 必返 | 实例回执中的原始域名。使用私网网关时，用 `sb.get_host(port)` 获取实际业务地址。 |
| `sb.traffic_access_token` | `str` 或 `None` | 必返 | 访问受保护业务端口的令牌。未提供时为 `None`。 |
| `sb.envd_api_url` | `str` | 有实例服务地址时可读 | 命令、文件和终端服务地址。 |
| `sb.envd_direct_url` | `str` | 有直连地址时可读 | 供外部客户端使用文件 URL 的实例专属地址。 |
| `sb.commands` | `Commands` 或 `AsyncCommands` | 数据连接可用时可读 | 命令操作。 |
| `sb.files` | `Filesystem` 或 `AsyncFilesystem` | 数据连接可用时可读 | 文件操作。 |
| `sb.pty` | `Pty` 或 `AsyncPty` | 数据连接可用时可读 | 交互式终端操作。 |
| `sb.result` | `SandboxConnectionResult` | 必返 | 本次创建或连接的结果。 |
| `sb.result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `sb.result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `sb.result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `sb.result.sandbox` | `SandboxConnectionInfo` | 必返 | 实例及其连接信息。 |
| `sb.result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `sb.result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `sb.result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `sb.result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `sb.result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `sb.result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

`s = sb.result.sandbox`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `s.sandbox_id` | `str` | 必返 | 实例 ID。 |
| `s.state` | `str` | 可缺 | 实例状态。 |
| `s.team_id` | `str` | 可缺 | 实例所属的 Team ID。 |
| `s.template_id` | `str` | 可缺 | 实例服务返回的模板标识，可能是模板名称。 |
| `s.template_name` | `str / None` | 可缺 | 模板名称。省略时为 `UNSET`，显式 null 为 `None`。 |
| `s.snapshot_id` | `str` | 可缺 | 服务返回的源快照 ID。 |
| `s.started_at` | `str` | 可缺 | 启动时间。 |
| `s.end_at` | `str` | 可缺 | 预计到期时间。 |
| `s.created_at` | `str` | 始终为 `UNSET` | 创建时间。 |
| `s.updated_at` | `str` | 始终为 `UNSET` | 最后更新时间。 |
| `s.cpu` | `int` 或 `float` | 可缺 | 分配的 vCPU 核数。 |
| `s.memory_size` | `int` | 可缺 | 内存容量，单位 MB。 |
| `s.disk_size` | `int` | 可缺 | 磁盘容量，单位 MB。 |
| `s.metadata` | `dict[str, str]` | 可缺 | 自定义元数据，键和值均为字符串。 |
| `s.network` | `SandboxNetworkInfo` | 可缺 | 实例网络设置。 |
| `s.network.allow_public_traffic` | `bool` | 可缺 | 是否允许匿名访问实例的公网业务端口。 |
| `s.network.mask_request_host` | `str` | 可缺 | 转发到实例时使用的 Host 模板。 |
| `s.network.allow_internet_access` | `bool / None` | 可缺 | 服务返回的出网开关。显式 null 读作 `None`，字段省略读作 `UNSET`。 |
| `s.network.allow_out` | `list[str]` | 可缺 | 允许出站访问的目标列表。 |
| `s.network.deny_out` | `list[str]` | 可缺 | 禁止出站访问的目标列表。 |
| `s.network.rules` | `dict[str, list[dict[str, Any]]] / None` | 可缺 | 服务返回的目标主机及相应请求头规则。省略为 `UNSET`，显式空值为 `None`。 |
| `s.network.https_ports` | `list[int] / None` | 可缺 | 回包中的 HTTPS 端口列表。 |
| `s.network.egress_proxy` | `SandboxNetworkInfoEgressProxy / None` | 可缺 | 回包中的出站代理信息。 |
| `s.network.egress_proxy.address` | `str / None` | 可缺 | 回包中的代理地址。 |
| `s.network.egress_proxy.username` | `str / None` | 可缺 | 回包中的代理用户名。 |
| `s.resource_tags` | `list[ResourceTagInfo] / None` | 服务返回时可读 | 云资源标签，省略时为 `UNSET`，显式 null 为 `None`。 |
| `s.resource_tags[i].tag_key` | `str / None` | 可缺 | 标签键。省略时为 `UNSET`，显式 null 为 `None`。 |
| `s.resource_tags[i].tag_value` | `str / None` | 可缺 | 标签值。省略时为 `UNSET`，显式 null 为 `None`。 |
| `s.on_timeout` | `str` | 可缺 | 达到超时限制时执行的操作，如 `kill`（终止）或 `pause`（暂停）。 |
| `s.auto_resume` | `bool` | 可缺 | 是否允许访问流量自动恢复已完整暂停的实例。 |
| `s.pause_mode` | `str` | 始终为 `UNSET` | 最近一次暂停保存的内容。 |
| `s.timeout` | `int` | 始终为 `UNSET` | 实例总超时时长，单位秒。 |
| `s.idle_timeout` | `int` | 始终为 `UNSET` | 空闲超时，单位秒。 |
| `s.paused_retention` | `int` | 始终为 `UNSET` | 暂停后的保留时长，单位秒。 |
| `s.domain` | `str` | 必返 | 实例流量入口的基础域名。 |
| `s.access_token` | `str` | 启用 envd 认证时必返 | 用于命令、文件与终端服务的实例令牌。 |
| `s.traffic_access_token` | `str` | 可缺 | 用于受保护业务端口的流量令牌。 |
| `s.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的附加字段，如 `envdVersion`、`accountID`、`userID`、`secure`、`clientID`、`alias`、`cpuCount`、`memoryMB`、`diskSizeMB`。实例令牌通过上表对应属性读取。 |

重连已知实例时，如果服务返回 HTTP 200 但 SDK 无法建立数据连接，从 `CloudResponseContractError` 的 `request_id` 和 `field_path` 读取请求 ID 和出错字段。用传给 `connect` 的原实例 ID 调用 [Sandbox.get_info](#sandboxget_info) 查询状态。

实例及嵌套的网络对象也可读取 `api_metadata`（同一次响应）和 `extra_fields`（附加字段）。

**调用**

```python
connected = await client.AsyncSandbox.connect(
    sandbox_id=sandbox_id, team_id=team_id, timeout=900,
)
result = connected.result
print({"response_type": type(result).__name__,
       "same_instance": result.sandbox.sandbox_id == sandbox_id})
```

**实际输出**

```text
{'response_type': 'SandboxConnectionResult', 'same_instance': True}
```

### `Sandbox.kill`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 实例 ID |
| `team_id` | `str` | 必填 | Team ID |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`OperationSuccessResult`，可按字典读取。响应正文为空时，`dict(result)` 为 `{}`。正文中实际返回的键才出现在字典里。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.code` | `str` 或 `None` | 未返回时为 `None` | 业务结果码。 |
| `result.message` | `str` 或 `None` | 未返回时为 `None` | 业务结果说明。 |
| `result.request_id` | `str` 或 `None` | 未返回时为 `None` | 请求 ID。正文省略时取响应头。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
result = sb.kill()
print(result)
```

**实际输出**

```text
{}
```

**按实例 ID 删除**

```python
result = client.Sandbox.kill(sandbox_id, team_id=team_id)
print(dict(result))
print((result.code, result.message, bool(result.request_id)))
```

**实际输出**

```text
{}
(None, None, True)
```

### `Sandbox.allocate_l4_endpoint`

**入参**

团队需已开通入站 VPC，并在创建实例时配置入站网络。尚未开通的团队创建这类实例时，服务可返回 HTTP 400。

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 已配置入站 VPC 的运行中实例 ID |
| `team_id` | `str` | 必填 | 实例所属 Team |
| `internal_port` | `int` | 必填 | 实例在 `0.0.0.0` 监听的 TCP 端口，范围 1 至 65535，49983 为保留端口 |
| `protocol` | `str` | 非必填 | 省略时不发送该字段，由服务选择默认协议（当前为 `tcp`）。显式值按原样发送 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 附加请求头 |

**出参**　`L4EndpointInfo`。

<a id="preview-control-l4"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.host` | `str` | 必返 | 用于访问私网端口的主机地址。 |
| `result.port` | `int` | 必返 | 服务返回的对外端口。 |
| `result.internal_port` | `int` | 必返 | 实例内的目标端口。 |
| `result.protocol` | `str` | 必返 | 服务返回的传输协议。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次请求的响应信息。 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 响应状态码。 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 响应头，可为空。认证和令牌相关的头已过滤。 |
| `result.api_metadata.request_id` | `str` | 可缺 | 请求 ID。 |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射。 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可为空字典。 |

**调用**

```python
try:
    endpoint = client.Sandbox.allocate_l4_endpoint(sandbox_id, team_id=team_id, internal_port=8080)
except CloudApiError as error:
    print(type(error).__name__, error.status_code, error.code, bool(error.request_id))
else:
    print(endpoint.host, endpoint.port, endpoint.api_metadata.request_id)
```

**实际错误（实例未配置入站 VPC）**

```text
CloudApiError 503 503 True
```

## 配置实例身份

#### Secret.fill / Secret.iam_token

```python
from agent_sandbox_sdk import Secret

token = Secret.iam_token(audience="app/a", token_type="JWT-SVID")
iam = {"tokens": {"database": token}}
placeholder = Secret.fill("development.reader")
```

将示例的 `iam` 交给 Sandbox 创建请求，即可递交受众和令牌类型。实例网关决定是否签发令牌。

示例里的 `placeholder` 为 `${e2b.secrets.development.reader}`。仅在应用运行时能够解析 E2B Secret 占位符时使用。本方法只生成字符串，极速版尚无原生 Secret 管理和运行时替换的验证。名称须非空，并且不能包含花括号或控制字符。

## Sandbox 数据方法

下列示例中的 `sb` 由 `client.Sandbox.create()` 或 `connect()` 返回。异步实例使用 `client.AsyncSandbox`。命令、文件和终端操作使用 `await`。`get_host`、`download_url`、`upload_url` 在两种实例上都直接返回字符串。

实例操作的输出来自杭州的 Linux 实例（envd 0.6.1）。使用标准地域地址时无需填写 envd 版本。PID、时间及文件事件顺序可能不同。实例 ID、签名和临时目录名中的随机部分（`<run>`）已隐去。

运行本页的上传和下载链接示例前，在当前连接的实例上准备一个临时目录。每次重跑请生成新的目录名。使用完毕后，可以释放自己为示例创建的临时实例。

```python
import secrets

root = "/tmp/sdk-acceptance-" + secrets.token_hex(8)
sb.files.make_dir(root)
```

### 参数和返回对象

需要指定实例内用户时传 `user="guest"`。在 envd 0.4.0 之前，省略用户时客户端使用默认用户名，显式传 `user=""` 会省略用户名。从 0.4.0 起，未指定用户由实例决定。

命令返回 `CommandResult` 或后台句柄。读文件可选择文本、字节或需要关闭的流，单项写入取得 `WriteInfo`。目录列表和单个文件详情使用 `EntryInfo`。各方法的表格列出可传参数、对应类型和返回字段。

<a id="sb-is_running"></a>

### `sb.is_running`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`bool`。实例内的 envd 健康检查成功时为 `True`，网关返回 502 时为 `False`。请求超时会抛出异常。

**调用**

```python
print(repr(sb.is_running(request_timeout=7)))
```

**实际输出**

```text
True
```

<a id="sb-download_url"></a>

### `sb.download_url`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `use_signature_expiration` | `int / None` | 非必填 | 签名有效时间，单位为秒。默认 `None` |

**出参**　`str`，指定文件的下载 URL。外部程序下载受保护实例中的文件时，请求头 `X-Access-Token` 需要传入该实例的 `sb.result.sandbox.access_token`。

**调用**

```python
from urllib.parse import parse_qs, urlsplit
path = root + "/for-download"
sb.files.write(path, b"download\x00sdk", request_timeout=7)
url = sb.download_url(path, use_signature_expiration=60)
print(repr(sorted(parse_qs(urlsplit(url).query))))
```

**实际输出**

```text
['path', 'signature', 'signature_expiration']
```

<a id="sb-upload_url"></a>

### `sb.upload_url`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `use_signature_expiration` | `int / None` | 非必填 | 签名有效时间，单位为秒。默认 `None` |

**出参**　`str`，向指定路径上传文件的 URL。外部程序向受保护的实例上传时，请求头 `X-Access-Token` 需要传入该实例的 `sb.result.sandbox.access_token`。

**调用**

```python
from urllib.parse import parse_qs, urlsplit
path = root + "/for-upload"
url = sb.upload_url(path, use_signature_expiration=60)
print(repr(sorted(parse_qs(urlsplit(url).query))))
```

**实际输出**

```text
['path', 'signature', 'signature_expiration']
```

<a id="sb-get_host"></a>

### `sb.get_host`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `port` | `int` | 必填 | 实例中服务监听的端口 |

**出参**　`str`，指定业务端口的主机名。

**调用**

```python
host = sb.get_host(8080)
print(repr(host.replace(sb.sandbox_id, "<sandbox-id>")))
```

**实际输出**

```text
'8080-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com'
```

<a id="实例连接信息"></a>

<a id="currentsandboxconnection-from_response"></a>

### 已有实例的连接信息

在标准地域使用创建或连接返回的实例。已有实例回执和自定义网关时，可用 `client.Sandbox(connection=sb.result, envd_version=version, envd_url=url)` 或异步的 `client.AsyncSandbox(...)` 绑定本机句柄。仅生成文件签名链接时，可只传 `envd_direct_url` 作为文件地址，省略 `envd_url`。[设置实例地址](data.md#手动指定实例地址)

## 实例指标与 MCP 网关

### `sb.get_mcp_url`

**入参**

从已连接的实例直接调用，无需参数。

**出参**　返回字符串，包含实例的 HTTPS 业务域名、50005 端口路由和 `/mcp`。模板须在该端口运行兼容网关。受保护的业务端口还需实例的流量凭据。

```python
url = sb.get_mcp_url()
print(url == f"https://{sb.get_host(50005)}/mcp")
```

实际输出为 `True`。异步实例也可直接读取 URL。

### `sb.get_mcp_token`

**入参**

从已连接的实例直接调用，无需参数。异步调用使用 `await sb.get_mcp_token()`。

**出参**　返回类型为 `str | None`。每次调用都通过 envd 以 root 读取 `/etc/mcp-gateway/.token`，原样返回当前文件内容。文件不存在时抛出 `FileNotFoundException`。模型凭据和 Team API Key 各有自己的认证用途。

```python
token = sb.get_mcp_token()
print(bool(token))
```

在带令牌文件的实例上，实际输出为 `True`。杭州受保护实例上的测试网关使用此令牌完成了初始化、列出工具和调用工具。网关拒绝错误的 Bearer 令牌时返回 401，平台拒绝缺少流量令牌的请求时返回 403。

### `sb.get_metrics`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 按 ID 调用时填写非空的实例 ID。 `client.Sandbox.get_metrics(sandbox_id, ...)` 指定目标。实例方法使用已连接实例的 ID。 |
| `start`、`end` | `datetime` | 非必填 | 查询起止时间，发送 Unix 整秒。可以只指定一个时间。 |
| `api_key`、`domain`、`api_url` | `str` | 非必填 | Team API Key、地域域名、指标 API 地址。显式 URL 优先，更换地址需使用该端点的凭据。 |
| `headers`、`api_headers` | `dict[str, str]` | 非必填 | 额外请求头，同名时 `api_headers` 优先。 |
| `request_timeout`、`retries` | `float`、`int` | 非必填 | 请求时限以秒计，0 取消该时限。限流响应有有效 Retry-After 时按重试上限等待，传 0 禁用重试。 |
| `debug`、`validate_api_key` | `bool` | 非必填 | debug 模式返回空列表。上游已停用 API Key 格式校验，保留该选项。 |
| `proxy`、`sandbox_url` | HTTPX 代理配置、`str` | 非必填 | 代理用于指标请求。查询指标使用 Team 服务，设置实例数据地址 `sandbox_url` 不会改变指标请求地址。 |

**出参**　返回 `list[SandboxMetrics]`。查询窗口内可能没有采样。每个采样点包含以下字段，磁盘和页缓存的统计口径取决于地域服务。

| 出参字段 | Python 类型 | 含义 |
| --- | --- | --- |
| `timestamp` | `datetime` | 采样时间 |
| `cpu_count` | `int` 或 `float` | vCPU 核数，保留服务返回的小数 |
| `cpu_used_pct` | `float` | CPU 使用率，单位为百分比 |
| `mem_used`、`mem_total`、`mem_cache` | `int` | 已用内存、内存总量和页缓存，单位为字节 |
| `disk_used`、`disk_total` | `int` | 已用磁盘空间和磁盘总量，单位为字节 |

```python
from datetime import datetime, timedelta, timezone
now = datetime.now(timezone.utc)
samples = sb.get_metrics(start=now - timedelta(minutes=20), end=now)
print(any(point.cpu_count > 0 and point.mem_total > 0 for point in samples))
```

杭州已有采样的实例实际输出为 `True`。查询已终止实例可用 `client.Sandbox.get_metrics(sandbox_id, start=..., end=...)`，异步入口为 `client.AsyncSandbox.get_metrics`。此操作使用实例所在地域的 Team API Key。可在客户端配置 Key 或在本次调用显式传入 `api_key`。实例句柄也可用创建、连接时指定的 Team ID 或已有回执中的 Team ID，通过 RAM 只读查询唯一有效且可读取的 Key，需 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey`。按 ID 查询时，进程中的 `E2B_API_KEY` 只在显式设置的 `E2B_API_URL` 或 `E2B_DOMAIN` 与已选网关匹配时才会被采用。两种入口均从 Team 网关读取指标，无需连接 envd。[指标网关和客户端配置](client-options.md#自定义-http-客户端)

指标请求失败时，可以继续捕获 E2B 的 `SandboxException`，404 对应 `SandboxNotFoundException`。从异常的 `status_code`、`request_id`、`message` 和 `headers` 可读取 HTTP 状态、这次请求的 ID、服务消息和公开响应头。按 `header_values["响应头小写名"]` 可读取同名响应头的所有原始值。`code` 是业务码的文本，`raw_code` 保留服务返回的原类型，`details` 和 `access_denied_detail` 保留服务提供的错误详情。未提供的业务码和详情为 `UNSET`。

## Sandbox 状态

用 `sb.get_info().state` 查询已连接实例的状态。只有实例 ID 时，调用 `client.Sandbox.get_info(sandbox_id, team_id=team_id)`。

| 想知道什么 | 查询结果 |
| --- | --- |
| 实例是否在运行 | `running` 包括正在恢复的实例。恢复期间也可能暂时显示 `paused`。 |
| 实例是否已暂停 | `paused` 也可能表示正在暂停，或之前的暂停、恢复失败。 |
| 实例是否正在拍快照 | `snapshotting` 表示正在创建快照，`snapshot_failed` 表示这次操作失败。要使用某个快照，请另查该快照自身的状态。 |
| 实例是否已经终止 | 终止后的详情通常返回 404。列表仍可能包含 `state == "terminated"` 的记录。 |

### 停止跟踪一个实例

此例使用已配置 Team API Key 的客户端（`api_key` 和 `api_key_team_id`）。在该地域和 Team 中查询实例时，状态为 `terminated` 表示已终止，详情返回 404 表示当前无法查到该实例。下面的函数遇到这两种情况就停止轮询，其他错误会抛给调用方。

```python
from agent_sandbox_sdk import CloudApiError


def should_stop_polling(client, team_id, sandbox_id):
    try:
        info = client.Sandbox.get_info(sandbox_id, team_id=team_id)
    except CloudApiError as error:
        if error.status_code == 404:
            return True
        raise
    return info.state == "terminated"
```

### 列出终止记录

只查看运行中和已暂停的实例时，显式传 `state=["running", "paused"]`。只查看已终止的实例时，传 `state=["terminated"]` 并逐页读取。新删除的实例可能过一段时间才出现在列表里。实例到期时，服务会按照创建时的配置暂停或终止它。

```python
pages = client.Sandbox.list(team_id=team_id, state=["terminated"])
while pages.has_next:
    for item in pages.next_items():
        print(item.sandbox_id, item.state)
```

`next_items()` 读取一页。异步入口为 `client.AsyncSandbox.list(...)`，用 `await pages.next_items()` 取页。[查询的参数和返回示例](#sandboxlist)

### 查询生命周期事件

需要查看历史事件时，使用 Team Key 调用极速版的生命周期事件 REST API。事件接口支持团队或单个实例的查询。SDK 的状态方法提供实例状态和健康检查。[生命周期事件查询](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation#h3-levents-01)

### 检查实例是否可用

`sb.is_running()` 检查实例内的文件与命令服务。网关返回 502 时得到 `False`，认证失败或请求超时会抛出异常。如果要确认自己的 Web 服务已就绪，请访问该服务监听的端口。[命令、终端和文件](data.md)
