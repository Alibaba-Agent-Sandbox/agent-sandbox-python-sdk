# 访问阿里云 Agent Sandbox 极速版

创建 `AgentSandbox` 时填写所用地域的 POP 地址。`endpoint` 和 `api_url` 均可使用，例如杭州的 `sandbox.cn-hangzhou.aliyuncs.com`。

| 配置 | Python 类型 | 用途 |
| --- | --- | --- |
| `endpoint`、`api_url` | `str` | POP 管理地址。任选一个，同时提供时须指向同一协议、主机和端口。 |
| `api_client` | `ApiClient` | 可选。仅用于与其同源的 POP 或 Team 网关请求。省略 `sandbox_url` 时会继承该客户端显式配置的实例地址。[自定义 HTTP 客户端](client-options.md#自定义-http-客户端) |
| `credential` | `alibabacloud_credentials.client.Client` | RAM 凭据提供者。省略时使用阿里云默认凭据链。 |
| `api_key`、`api_key_team_id` | `str` | 成对填写已有 Team API Key 的明文和所属 Team ID。 |
| `create_api_key_if_missing` | `bool` | 默认为 `False`。设为 `True` 时，若 Team 没有有效 Key，SDK 可创建一把长期 Key。与显式 Key 互斥。 |
| `sandbox_endpoint` | `str` | Team Key 服务的完整地址。标准公网 POP 地址会自动选用同地域的服务。 |
| `sandbox_url` | `str` | 多个实例共用的可信 envd 地址。可用 HTTPS 或本机回环 HTTP。默认也用于文件链接。使用依赖实例请求头的共享网关时，请[单独指定文件直连地址](data.md#手动指定实例地址)。 |
| `domain` | `str` | Team Key 服务的基础域名，例如 `cn-hangzhou.e2b.fc.aliyuncs.com`。控制地址为 `https://api.<domain>`。自定义基础域名可以包含端口，例如 `example.com:8443`。若同时填写 `sandbox_endpoint`，两者应指向同一服务。 |
| `request_timeout` | `float` | 控制请求和所创建实例句柄的数据请求默认超时（秒）。控制传输默认连接 5 秒、读写各 10 秒。传 0 关闭设置的期限。 |
| `api_headers` | `dict[str, str]` | 控制请求的附加请求头，可在单次调用中覆盖。 |
| `proxy` | `str` | 控制、实例指标和实例数据请求使用的代理 URL。设为 `""` 可直连并忽略系统代理。 |
| `logger` | `logging.Logger` | 指定 Python 日志记录器。配置 `debug=True` 可启用 HTTP 诊断。 |
| `retries` | `int` | HTTP GET 和按原实例 ID 重连收到 429 时的额外尝试次数，须有有效的 `Retry-After` 且没超过请求期限。默认 0。显式填写时也控制多规格模板的读取。 |
| `debug` | `bool` | 设为 `True` 时记录 HTTP 方法、主机和状态码。默认使用 Python 的 `agent_sandbox_sdk.http` 日志记录器。 |

一次调用可临时覆盖客户端的选项。分页和已连接实例也可沿用临时设置。[设置客户端默认值和单次覆盖](client-options.md#设置客户端默认值和单次覆盖)

## 参数校验和数据更新

服务决定套餐、配额、每页条数和构建指令等业务取值是否可用。SDK 会传递接口能表达的值。服务拒绝时可读取错误码和请求 ID。缺少路径参数、字段类型无法编码或同一请求给出冲突的来源时，SDK 会在发送前报错。

每次查询都向服务取数。要复用之前的结果，可在应用中自行保存。客户端会保留你提供的配置，已连接的实例会使用本次连接返回的访问令牌。需要获取新令牌时，按实例 ID 重新连接。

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

省略 `credential` 时，SDK 使用阿里云默认凭据链。已绑定 RAM 角色的 ECS 实例可使用实例角色。若通过环境变量提供凭据，请在导入 SDK 或阿里云凭据库前设置 `ALIBABA_CLOUD_ACCESS_KEY_ID` 和 `ALIBABA_CLOUD_ACCESS_KEY_SECRET`，使用 STS 时还要设置 `ALIBABA_CLOUD_SECURITY_TOKEN`。若程序在导入后才取得凭据，请按上例显式传入 `credential`。[阿里云 Python 凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

## 按方法授予权限

下面的最小策略仅允许查找和读取已有的 Team API Key。SDK 按调用中指定的 Team ID 查找。两个 Action 的授权资源均为 `*`，该策略的授权范围不限于单个 Team。

```json
{
  "Version": "1",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["sandbox:ListApiKeys", "sandbox:DescribeApiKey"],
    "Resource": "*"
  }]
}
```

请管理员在 RAM 控制台的“权限管理 → 权限策略”中[创建自定义策略](https://help.aliyun.com/zh/ram/create-a-custom-policy)，用脚本编辑模式填入 JSON。再到“权限管理 → 授权”，选择应用实际使用的 RAM 用户或角色，[授予该策略](https://help.aliyun.com/zh/ram/user-guide/grant-permissions-to-a-ram-role)。

下表列出云资源操作的权限。多规格模板还可能用到查找其他规格或清理已创建模板的权限。[多规格模板的 RAM 权限](template.md#ram-权限)

| 用户操作 | RAM Action | 服务声明的资源范围 |
| --- | --- | --- |
| `CustomDomain.list` | `sandbox:ListCustomDomains` | `*` |
| `CustomDomain.create` | `sandbox:CreateCustomDomain` | `*` |
| `CustomDomain.get_info` | `sandbox:GetCustomDomain` | `*` |
| `CustomDomain.update` | `sandbox:UpdateCustomDomain` | `*` |
| `CustomDomain.delete` | `sandbox:DeleteCustomDomain` | `*` |
| `ResourceGroup.change` | `sandbox:ChangeResourceGroup` | `acs:sandbox:{regionId}:{accountId}:teams/{TeamID}` |
| `Metrics.get_info` | `sandbox:GetMetricData` | `*` |
| `ResourceUsage.get_info` | `sandbox:GetResourceUsage` | `*` |
| `ApiKey.create` | `sandbox:CreateApiKey` | `*` |
| `ApiKey.delete` | `sandbox:DeleteApiKey`。提供 `team_id` 时还需 `sandbox:DescribeApiKey` | `*` |
| `ApiKey.get_info` | `sandbox:DescribeApiKey` | `*` |
| `ApiKey.list` | `sandbox:ListApiKeys` | `*` |
| `ApiKey.reset` | `sandbox:ResetApiKey`。提供 `team_id` 时还需 `sandbox:DescribeApiKey` | `*` |
| `ApiKey.update` | `sandbox:UpdateApiKey`。提供 `team_id` 时还需 `sandbox:DescribeApiKey` | `*` |
| `Quota.delete` | `sandbox:DeleteQuota` | `*` |
| `Quota.get_info` | `sandbox:DescribeQuota` | `*` |
| `Quota.list` | `sandbox:ListQuota` | `*` |
| `Quota.update` | `sandbox:UpdateQuota` | `*` |
| `Sandbox.list` 按模板名称、模板 ID 或资源标签查询 | 使用地域 POP 的实例列表读取权限。官方控制台权限表列为 `sandbox:ListSandboxesInner` | 官方控制台列出的 Team 范围为 `acs:sandbox:<region>:<account-id>:teams/<team-id>/templates/*/*` |
| `Sandbox.list` 单独按非空模板 ID 识别模板 | `sandbox:GetTemplate`。多规格模板有两档及以上时还需 `sandbox:ListTemplates` | `*` |
| `Sandbox.list` 按公开名查找多规格模板成员 | `sandbox:ListTemplates`、`sandbox:GetTemplate` | `*` |
| `Snapshot.create` | `sandbox:CreateSnapshot` | `*` |
| `Snapshot.delete` | `sandbox:DeleteSnapshot` | `*` |
| `Snapshot.get_info` | `sandbox:GetSnapshot` | `*` |
| `Snapshot.list` | `sandbox:ListSnapshots` | `*` |
| `Team.create` | `sandbox:CreateTeam` | `*` |
| `Team.delete` | `sandbox:DeleteTeam` | `*` |
| `Team.get_info` | `sandbox:GetTeam` | `*` |
| `Team.list` | `sandbox:ListTeams` | `acs:sandbox:{#regionId}:{#accountId}:teams/*` |
| `Team.update` | `sandbox:UpdateTeam` | `*` |
| `Template.create` | `sandbox:CreateTemplate` | `*` |
| `Template.delete` | 默认模式需要 `sandbox:GetTemplate` 和 `sandbox:DeleteTemplate`。指定 `physical_only=True` 只需 `sandbox:DeleteTemplate` | `*` |
| `Template.get_info` | `sandbox:GetTemplate` | `*` |
| `Template.list` | `sandbox:ListTemplates` | `*` |
| `Template.update` | 默认模式需要 `sandbox:GetTemplate` 和 `sandbox:UpdateTemplate`。指定 `physical_only=True` 只需 `sandbox:UpdateTemplate` | `*` |
| `Volume.create` | `sandbox:CreateVolume` | `*` |
| `Volume.delete` | `sandbox:DeleteVolume` | `*` |
| `Volume.get_info` | `sandbox:GetVolume` | `*` |
| `Volume.list` | `sandbox:ListVolumes` | `*` |
| `Volume.update` | `sandbox:UpdateVolume` | `*` |

将 Team ARN 中的地域和账号替换为实际值。[阿里云 Sandbox 操作授权定义](https://api.aliyun.com/product/Sandbox)

按模板 ID、模板名或资源标签查询时，SDK 向所选地域发送 RAM 签名的 `ListSandboxes`。请在 RAM 控制台为运行程序的用户或角色授予实例列表读取权限。上表的 Action 和 ARN 来自阿里云的控制台授权说明。该版公开 POP 目录未单列此调用的授权条款。[实例列表的 RAM 授权](https://help.aliyun.com/en/agent-sandbox/authorize-ram-users-to-access-the-console)

## 配置 Team API Key

要直接使用已有的 Team API Key，请在客户端设置 `api_key` 和它所属的 `api_key_team_id`。客户端同时显式配置 RAM 凭据和 Team Key 时，快照管理使用 RAM。可在单次配置中显式选择已有的 Key，或选择 RAM 凭据。

| 要做什么 | 需要的凭据与范围 |
| --- | --- |
| 查询模板别名、提交模板配方构建、读取或修改构建标签、查询构建日志及状态 | 当前 Team 的 API Key。用 RAM 查找已有 Key 时需上文的 Key 查询权限。 |
| 列举物理模板 `Template.list_available`、卷清单 `Volume.list_available` | 绑定当前 Team 的 Key。也可用 RAM 查找该 Team 的唯一有效 Key，所需权限见上方最小策略 |
| 从运行实例创建快照 `Snapshot.create`、按来源或名称列举 `Snapshot.list`、删除快照 `Snapshot.delete` | 绑定当前 Team 的 Key，或有相应快照权限的 RAM 身份 |
| 带资源标签创建快照、按标签筛选快照、查询快照完整详情 `Snapshot.get_info` | RAM，所需快照 Action 及资源范围见上表 |
| 按标签列模板与卷、管理多规格模板 `Template.list`、查看卷配置 `Volume.list` | RAM，所需模板或卷 Action 及范围见上表 |
| 调用 Team、Quota、API Key 管理、域名或资源组方法 | 有相应 Action 权限的 RAM 用户或角色，见上表 |

创建、查询详情、更新、暂停、重连、释放实例，以及分配 TCP 端点和追加挂载都使用所属 Team 的 API Key。按模板 ID 启动并省略规格时，无须读取模板。指定规格时还需[模板读取权限](template.md#ram-权限)。

[查询实例列表](sandbox.md#sandboxlist)时，根据筛选条件准备凭据。

| `Sandbox.list` 的筛选条件 | 所需凭据 |
| --- | --- |
| 省略模板条件和 `resource_tags`，如只指定实例状态 | Team Key |
| 省略 `metadata`，显式传入空的 `resource_tags` | RAM 签名查询实例，向区域 POP 提交 `[]` |
| 普通模板 ID、模板名称或非空资源标签，且没有非空的 `metadata` | RAM 签名查询实例。只指定非空模板 ID 时还需读取模板详情 |
| 同时指定模板 ID 和云模板名 | RAM 签名查询实例，直接按两个条件查询，无需读取模板 |
| 多规格模板的任一成员 ID 或公开名 | RAM 核对模板成员并读取区域实例列表 |
| 非空 `metadata` | Team Key 读取实例列表。不能与模板 ID、模板名或非空资源标签同时筛选 |

将已有 Key 的明文和所属 Team ID 一起传给客户端。Team ID 可向管理员索取或通过 [Team 列表](team.md#查询云资源)取得。Key 由 Team 管理员提供，也可使用创建时安全保存的值。

```python
import os
from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
client = AgentSandbox(
    endpoint="sandbox.cn-hangzhou.aliyuncs.com",
    api_key=os.environ["SANDBOX_API_KEY"],
    api_key_team_id=team_id,
)
```

`api_key_team_id` 填这把 Key 所属的 Team ID。通过显式 Key 创建实例时，`sb.team_id` 是你填写的值。

只配置 RAM 凭据时，SDK 按需使用 `sandbox:ListApiKeys` 权限查找目标 Team 已启用且未过期的 Key。若只有一把，SDK 再使用 `sandbox:DescribeApiKey` 权限获取当前明文。没有有效 Key 时默认报错。若有多把有效 Key，或详情只返回掩码，请显式配置要使用的 Key 明文和 Team ID。

若希望在没有有效 Key 时自动创建长期 Key，请设置 `create_api_key_if_missing=True` 并授予 `sandbox:CreateApiKey` 权限。此选项与显式 Key 互斥。创建回执中的明文只用于本次调用。SDK 不缓存自动获取的 Key ID 或明文，之后仍需上述两项查询权限。

同一客户端对同一 Team 最多发送一次自动创建请求。若创建结果不明，请先在控制台核对。多个进程共用一个 Team 时，可以预先配置同一把 Key，避免重复创建。

更新、重置或删除 Key 时，只提供 Key ID 即可直接调用相应写操作。另传 `team_id` 时，SDK 先调用 `DescribeApiKey` 核对归属，核对成功后再提交写请求。删除前先用 `client.ApiKey.update(key_id, status="inactive")` 停用，再调用 `client.ApiKey.delete(key_id)`。直接删除活动 Key 会收到 `InvalidApiKeyStatus`。[Key 的调用与返回](api-key.md#apikey)

按真实模板 ID 启动且省略规格时，SDK 直接使用该 ID，无须模板读取权限。按 ID 选规格需要 `sandbox:GetTemplate`。如果要查找其他档，还需 `sandbox:ListTemplates`。只按名称启动时，若缺少模板读取权限，SDK 将原名交给实例服务解析。按名称选择 CPU 和内存需要 `sandbox:ListTemplates`，列表缺少目标规格时还需 `sandbox:GetTemplate`。[按模板启动的权限](template.md#ram-权限)

配置私网 TCP 访问时，需要先开通相应服务，Team Key 还需要 `sandbox.runtime.vpc.configure` 权限。给端口分配地址还需要 `sandbox-endpoint:allocate` 权限。[四层端点](sandbox.md#sandboxallocate_l4_endpoint)

模板别名、构建提交、构建状态和构建标签方法使用地域 Team Key 网关。显式提供 `api_key` 时，`api_key_team_id` 和方法的 `team_id` 都填写这个 Key 所属 Team。使用 RAM 自动读取已有 Key 时，需要上表中列出的 Team Key 查询权限。更新或删除标签只影响所选模板的构建标签。[模板方法](template.md#templateexists)

## 配置多规格模板

创建普通模板时，填写 `team_id` 和非空名称，并为 CPU 核数和内存容量（MB）分别指定正整数，即可按规格清单创建模板。默认规格含小数核时只提交一个模板。多规格清单中的附加档可以填写小数核，可用规格由服务决定。[多规格模板用法和 RAM 权限](template.md#用同一个模板启动不同规格的实例)

## 连接实例

使用 [VPC 接入点](https://help.aliyun.com/zh/agent-sandbox/api-sandbox-2026-08-20-endpoint) 时，POP 地址只配置管理请求。需要 Team Key 的操作请另设 `sandbox_endpoint`。指定官方私网网关时，请选择同地域的 POP 地址。若回执仅提供公网域名，SDK 保留实例回执，不自动连接该公网地址。如需私网访问实例，请单独核对[私网连接和实例地址](https://help.aliyun.com/zh/agent-sandbox/access-the-sandbox-instance-through-the-private-network)。

将标准公网地域 POP 地址填入 `endpoint` 或 `api_url`，SDK 会自动选用同地域的 Team Key 网关。自定义网关地址单独填入 `sandbox_endpoint`，不要将网关地址填入 POP 地址字段。杭州的标准网关地址为 `https://api.cn-hangzhou.e2b.fc.aliyuncs.com`。

通过标准公网地域地址创建或连接实例后，可直接使用 `sb.commands`、`sb.files` 和 `sb.pty`。访问实例内受保护的 Web 服务时，把 `sb.traffic_access_token` 放到请求头 `e2b-traffic-access-token` 中。

对已有实例调用 `sb.connect()` 后，从 `sb` 重新获取 `commands`、`files` 或 `pty`。之前保存的子对象仍使用旧连接。也可以用已有的 `sb.result` 和 `envd_version` [手动指定实例地址](data.md#手动指定实例地址)。只需在本地生成文件签名链接时，指定 `envd_direct_url` 即可，无需填写 `envd_url`。

更新实例的 `network` 会替换整组网络规则，请同时传入需要保留的配置。[Sandbox 参数与返回](sandbox.md#sandbox)

## 使用出口 VPC

要让实例访问私网资源，在 `egress_vpc_config` 中填写同地域的 VPC、交换机和安全组 ID。

```python
sb = client.Sandbox.create(
    template_id=template_id, team_id=team_id,
    egress_vpc_config={"vpc_id": vpc_id, "v_switch_ids": [v_switch_id],
                       "security_group_id": security_group_id},
    network={"allow_public_traffic": False},
)
try:
    result = sb.commands.run("printf 'SDK-EGRESS-CMD\\n'", timeout=8, request_timeout=5)
    print(result.exit_code, repr(result.stdout))
finally:
    sb.kill()
```

**杭州实例实测输出**

```text
0 'SDK-EGRESS-CMD\n'
```

从 VPC 内连接沙箱的 TCP 服务时，另需在创建时指定 `ingress_vpc_config` 并申请端口。

## 原生 POP 操作

自定义域名、移动团队资源组、查询监控和资源用量可通过本 SDK 调用。独立的资源组管理和资源标签管理使用相应产品的 API。[资源管理 API](https://api.aliyun.com/product/ResourceManager) · [标签 API](https://api.aliyun.com/product/Tag)

SDK 也支持资源自身的相关字段。`Team.list(resource_group_id=...)` 按资源组筛选团队，`Snapshot.create(..., resource_tags=...)` 为新快照附上标签，`Quota.get_info(team_id=...)` 返回该 Team 的配额和服务提供的当前用量。
