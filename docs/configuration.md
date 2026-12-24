# 客户端配置与权限

管理模板、实例和存储资源时，客户端向资源所在地域的 POP 地址发送 RAM 签名请求。运行命令、传输文件和访问实例中的应用使用实例各自的凭据。首次使用可先运行[只读查询](README.md#判断地域是否提供此版本)，再按[完整示例](template-to-sandbox.md)创建资源。

## 配置 RAM 凭据

应用已从密钥管理服务取得 RAM 用户的 AccessKey ID（`ak`）和 AccessKey Secret（`sk`）时，可直接构造 `cred` 传给 `credential`，无需设置凭据环境变量。请勿把密钥写入源码或日志。

```python
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config
from agent_sandbox_sdk import AgentSandbox

cred = CredentialClient(Config(
    type="access_key",
    access_key_id=ak,
    access_key_secret=sk,
))
client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", credential=cred)
```

使用 STS 临时凭据时，传入同一次签发的临时 `ak`、`sk`，将 `Config` 中的类型改为 `type="sts"` 并加上 `security_token=token`。直接传入的临时凭据到期前需更新。

省略 `credential` 时，SDK 使用阿里云默认凭据链。已绑定 RAM 角色的 ECS 实例可使用实例角色。若通过环境变量提供凭据，请在导入 SDK 和凭据库前设置 `ALIBABA_CLOUD_ACCESS_KEY_ID` 和 `ALIBABA_CLOUD_ACCESS_KEY_SECRET`，使用 STS 时还要设置 `ALIBABA_CLOUD_SECURITY_TOKEN`。运行期间取得新凭据时可显式构造并传入 `credential`。[阿里云 Python 凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

使用 [VPC 接入点](https://help.aliyun.com/zh/agent-sandbox/api-sandbox-2026-08-20-endpoint) 时，POP 地址只配置管理请求。如需私网访问实例，请单独核对[私网连接和实例地址](https://help.aliyun.com/zh/agent-sandbox/access-the-sandbox-instance-through-the-private-network)。

创建客户端时，`endpoint` 和 `api_url` 都表示地域 POP 地址，任选一个即可。请勿填写 Team Key 网关地址。Sandbox 管控操作直接使用 RAM 签名，无需查找 Team API Key。[实例指标 `get_metrics`](data-examples.md#sbget_metrics) 单独使用所属 Team 的 API Key，可在调用时传 `api_key` 或为对应地址设置 `E2B_API_KEY`。

| 配置 | 类型 | 用途 |
| --- | --- | --- |
| `endpoint`、`api_url` | `str`，至少填一项 | 资源所在地域的 POP 地址。同时提供时须指向同一协议、主机和端口。 |
| `credential` | `alibabacloud_credentials.client.Client`，非必填 | 省略时使用阿里云默认凭据链。 |
| `request_timeout` | `float`，非必填 | 控制和实例请求的默认秒数，0 关闭该期限。可以逐次覆盖。 |
| `api_headers` | `dict[str, str]`，非必填 | 附加控制请求头，实例 HTTP 请求使用其中的 User-Agent。 |
| `proxy` | `str`，非必填 | 控制和实例请求使用的 HTTP 或 SOCKS5 代理。 |
| `logger` | `logging.Logger`，非必填 | 接收请求日志。 |
| `api_client` | `ApiClient`，非必填 | 为 POP 或同地域的实例指标入口指定同源 HTTP 客户端，支持设置传输、证书验证、请求头和 Cookie。 |
| `sandbox_url` | `str`，非必填 | 插件可用的可信服务地址。E2B 的服务地址和文件直连地址也可在插件上分别指定。 |
| `data_plane` | `DataPlanePlugin` 或 `None`，非必填 | 默认为 `None`，仅管理实例。选用[数据面插件](client-options.md#为沙箱选择数据面插件)后，可调用对应的业务方法。 |
| `debug` | `bool`，非必填 | 设为 `True` 记录 HTTP 方法、主机和响应状态，默认关闭。 |
| `retries` | `int`，非必填 | GET 请求和重连遇到 429 且有有效的 Retry-After 时，允许的额外尝试次数。默认 0。显式值也用于同地域的实例指标查询。 |

[查看单次覆盖、代理和自定义 HTTP 客户端示例](client-options.md)

## 区分控制、数据和指标凭据

| 凭据 | 如何取得和使用 |
| --- | --- |
| RAM 身份 | 应用使用 RAM 角色、STS 凭据或 AK/SK 调用 POP。实例的创建、查询、更新、重连、释放也使用它。请按实际任务授权 |
| envd 访问令牌 | 服务在创建或重连时返回。E2B 插件用它请求本实例的命令、文件和终端服务。将下载链接交给外部程序时，受保护的实例还可能要求 `X-Access-Token` |
| 业务流量令牌 | 访问受保护的实例应用时，使用该实例回执中提供的业务流量令牌。应用自己的认证要求另行满足 |
| Team API Key | 只在使用 Team 网关查询单个实例的历史指标时需要。请在目标 Team 的 API Key 管理页取得已授权的有效 Key，或由管理员安全提供。无法使用掩码。SDK 不会自动用 RAM 查找或新建 Key |

查询团队监控用 [Metrics](metrics.md)，查询资源消耗用 [ResourceUsage](resource-usage.md)，均使用 RAM。使用 [API Key 管理方法](api-key.md) 会直接操作 Team 下的密钥，创建、重置和删除前请确认授权及影响范围。

## 按方法授予权限

以下策略仅允许列出指定账号和地域的 Team。将尖括号中的占位符换成实际值。

```json
{
  "Version": "1",
  "Statement": [{
    "Effect": "Allow",
    "Action": "sandbox:ListTeams",
    "Resource": "acs:sandbox:<region>:<account-id>:teams/*"
  }]
}
```

请管理员在 RAM 控制台的“权限管理 → 权限策略”中[创建自定义策略](https://help.aliyun.com/zh/ram/create-a-custom-policy)，用脚本编辑模式填入 JSON。再到“权限管理 → 授权”，选择应用实际使用的 RAM 用户或角色，[授予该策略](https://help.aliyun.com/zh/ram/user-guide/grant-permissions-to-a-ram-role)。

表中的 `teams/…` 之前均为 `acs:sandbox:<region>:<account-id>:`。花括号表示实际资源 ID。`ApiKey` 资源的 create、reset 和 delete 等权限只授予管理凭据的身份。实例内的 commands、files 和 pty 使用对应实例的访问令牌。

| Python 方法 | RAM Action | 资源范围 |
| --- | --- | --- |
| `CustomDomain.list` | `sandbox:ListCustomDomains` | `*` |
| `CustomDomain.create` | `sandbox:CreateCustomDomain` | `*` |
| `CustomDomain.get_info` | `sandbox:GetCustomDomain` | `*` |
| `CustomDomain.update` | `sandbox:UpdateCustomDomain` | `*` |
| `CustomDomain.delete` | `sandbox:DeleteCustomDomain` | `*` |
| `ResourceGroup.change` | `sandbox:ChangeResourceGroup` | `acs:sandbox:{regionId}:{accountId}:teams/{TeamID}` |
| `Metrics.get_info` | `sandbox:GetMetricData` | `*` |
| `ResourceUsage.get_info` | `sandbox:GetResourceUsage` | `*` |
| `ApiKey.create` | `sandbox:CreateApiKey` | `teams/{teamId}/apikeys/*` |
| `ApiKey.delete` | `sandbox:DeleteApiKey` | `teams/{teamId}/apikeys/*` |
| `ApiKey.get_info` | `sandbox:DescribeApiKey` | `teams/{teamId}/apikeys/*` |
| `ApiKey.list` | `sandbox:ListApiKeys` | `teams/{teamId}/apikeys/*` |
| `ApiKey.reset` | `sandbox:ResetApiKey` | `teams/{teamId}/apikeys/*` |
| `ApiKey.update` | `sandbox:UpdateApiKey` | `teams/{teamId}/apikeys/*` |
| `Quota.delete` | `sandbox:DeleteQuota` | `teams/{teamId}/quotas/*` |
| `Quota.get_info` | `sandbox:DescribeQuota` | `teams/{teamId}/quotas/*` |
| `Quota.list` | `sandbox:ListQuota` | `teams/{teamId}/quotas/*` |
| `Quota.update` | `sandbox:UpdateQuota` | `teams/{teamId}/quotas/*` |
| `Sandbox.allocate_l4_endpoint` | 本版接口未公布 Action 名 | 当前 Team 的指定实例 |
| `Sandbox.connect` | 本版接口未公布 Action 名 | 当前 Team 的指定实例 |
| `Sandbox.create` | 本版接口未公布 Action 名 | 当前 Team |
| `Sandbox.get_info` | 本版接口未公布 Action 名 | 当前 Team 的指定实例 |
| `Sandbox.kill` | 本版接口未公布 Action 名 | 当前 Team 的指定实例 |
| `Sandbox.list` | 本版实例列表未公布具体 RAM Action | 当前 Team 的实例 |
| `Sandbox.pause` | 本版接口未公布 Action 名 | 当前 Team 的指定实例 |
| `Sandbox.update` | 本版接口未公布 Action 名 | 当前 Team 的指定实例 |
| `Snapshot.create` | `sandbox:CreateSnapshot` | `teams/{teamId}/snapshots/*` |
| `Snapshot.delete` | `sandbox:DeleteSnapshot` | `teams/{teamId}/snapshots/{snapshotId}` |
| `Snapshot.get_info` | `sandbox:GetSnapshot` | `teams/{teamId}/snapshots/{snapshotId}` |
| `Snapshot.list` | `sandbox:ListSnapshots` | `teams/{teamId}/snapshots/*` |
| `Team.create` | `sandbox:CreateTeam` | `teams/{teamId}` |
| `Team.delete` | `sandbox:DeleteTeam` | `teams/{teamId}` |
| `Team.get_info` | `sandbox:GetTeam` | `teams/{teamId}` |
| `Team.list` | `sandbox:ListTeams` | `teams/*` |
| `Team.update` | `sandbox:UpdateTeam` | `teams/{teamId}` |
| `Template.create` | `sandbox:CreateTemplate` | `teams/{teamId}/templates/*` |
| `Template.delete` | `sandbox:DeleteTemplate` | `teams/{teamId}/templates/{templateId}` |
| `Template.get_info` | `sandbox:GetTemplate` | `teams/{teamId}/templates/{templateId}` |
| `Template.list` | `sandbox:ListTemplates` | `teams/{teamId}/templates/*` |
| `Template.update` | `sandbox:UpdateTemplate` | `teams/{teamId}/templates/{templateId}` |
| `Volume.create` | `sandbox:CreateVolume` | `acs:*:<region>:<account-id>:*`、`teams/{teamId}/volumes/*` |
| `Volume.delete` | `sandbox:DeleteVolume` | `teams/{teamId}/volumes/{volumeId}`、`acs:*:<region>:<account-id>:*` |
| `Volume.get_info` | `sandbox:GetVolume` | `teams/{teamId}/volumes/{volumeId}`、`acs:*:<region>:<account-id>:*` |
| `Volume.list` | `sandbox:ListVolumes` | `acs:*:<region>:<account-id>:*`、`teams/{teamId}/volumes/*` |
| `Volume.update` | `sandbox:UpdateVolume` | `acs:*:<region>:<account-id>:*`、`teams/{teamId}/volumes/{volumeId}` |

Sandbox 实例的八个控制方法均使用 RAM。为这些操作授权时，以目标地域在 RAM 中列出的 Action 和资源格式为准。[阿里云 Sandbox API](https://api.aliyun.com/product/Sandbox)

`Sandbox.create` 同时填写 `cpu` 和 `memory_size` 时还会读取已有模板：按 ID 选档需要 `sandbox:GetTemplate`；跨档或按名称选档需要 `sandbox:ListTemplates`，候选缺少规格时需要 `sandbox:GetTemplate`。资源范围分别是本 Team 的模板 ID 和模板列表。省略这两个选项不增加这些读权限要求。[选档用法](sandbox.md#sandboxcreate)

## 从已有连接回执构造实例

用 `sb = client.Sandbox(connection=receipt)` 在本地绑定服务返回的 `SandboxConnectionResult`。此操作不发起请求，沿用客户端选择的插件。只管理实例时，无需填写服务地址或版本。

手动指定 E2B 的连接信息时，先[安装插件](client-options.md#为沙箱选择数据面插件)，将地址与版本传给插件。

```python
from agent_sandbox_e2b import E2BPlugin
from agent_sandbox_sdk import AgentSandbox

plugin = E2BPlugin(envd_url=envd_url, envd_version=envd_version, envd_direct_url=file_origin)
client = AgentSandbox(endpoint=endpoint, data_plane=plugin)
sb = client.Sandbox(connection=receipt)
```

`envd_version` 填实例实际使用的版本。跨语言传递时建议采用三段版本号，例如 `0.6.1`。已知构建号 `0.6.1-microsandbox-20260602` 按 `0.6.1` 识别，回执中的原始值不变。只需在本地生成文件链接时，提供 `envd_direct_url` 和版本即可省略 `envd_url`。要运行命令或访问文件服务，需有 `envd_url` 或可继承的 `sandbox_url`。回执含实例凭据，只在可信环境内传递。[实例地址与文件签名](data.md#手动指定已有实例的连接信息)
