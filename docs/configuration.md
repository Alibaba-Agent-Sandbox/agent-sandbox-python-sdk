# 客户端配置与权限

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

省略 `credential` 时，SDK 使用阿里云默认凭据链。已绑定 RAM 角色的 ECS 实例可使用实例角色。若通过环境变量提供凭据，设置 `ALIBABA_CLOUD_ACCESS_KEY_ID` 和 `ALIBABA_CLOUD_ACCESS_KEY_SECRET`，使用 STS 时还要设置 `ALIBABA_CLOUD_SECURITY_TOKEN`。[阿里云 Python 凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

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
| `retries` | `int`，非必填 | 同一实例遇到限流时重试连接的次数，默认 0。 |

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
| `Sandbox.list` | 本版实例列表未公布具体 RAM Action。按模板名查询还需 `sandbox:ListTemplates`，独立分页器续接已解析的模板名时还需 `sandbox:GetTemplate` | 实例列表限当前 Team，模板读取范围见 `Template.list` 和 `Template.get_info` |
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


## 从已有连接回执构造实例

已有服务返回的 `SandboxConnectionResult`、可信的 envd 版本和实例地址时，可以在本机构造实例句柄。正常调用 `Sandbox.create` 或 `Sandbox.connect` 已经返回句柄。

```python
sb = client.Sandbox(
    connection=receipt,
    envd_url=envd_url,
    envd_version=envd_version,
    envd_direct_url=file_origin,
)
```

`envd_direct_url` 是可选的外部文件传输地址。回执含实例凭据，只在可信环境内传递。[实例内操作](data.md)
