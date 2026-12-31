# 访问阿里云 Agent Sandbox 极速版

本文适用于 `v0.0.1-preview.2`。先[安装 SDK](../README.md#从源码安装)，再根据要做的事情选择凭据。配置好后可以直接运行[从模板到沙箱的完整示例](template-to-sandbox.md)。

## 先选择凭据

| 要做什么 | 准备什么 | 从哪里取得 |
| --- | --- | --- |
| 已有就绪模板，只需创建、连接、执行和释放实例 | 该 Team 的 API Key 明文、Team ID、模板 ID | 在 [Agent Sandbox 控制台](https://console.aliyun.com/sandbox)选择极速版和地域，再选择 Team；Key 由该 Team 的管理员提供 |
| 用 `Template.create/list/get_info/update/delete` 管理镜像模板，以及管理 Team、Key、配额、卷等资源 | 获得相应 RAM 授权的 AK/SK、STS 临时凭据或运行平台角色 | RAM 管理员授予实际用户或角色权限；长期 AccessKey 在 RAM 用户的认证管理中创建，临时凭据由应用的 STS/角色登录流程提供 |
| 管理模板后立即启动实例 | RAM 凭据，加指定 Team Key；也可让 RAM 身份只读查询已有 Key | 两者可以同时配置。若不提供 Key，需满足下文[自动查找条件](#配置-team-api-key) |

AK/SK 用于阿里云请求签名，Team API Key 用于指定 Team 的实例服务，两者不能互换。拥有 AK/SK 不等于拥有所有资源权限，须按[方法权限表](#按方法授予权限)授权。Team ID 是团队标识，不是账号 ID 或 API Key ID。[RAM AccessKey 创建说明](https://help.aliyun.com/zh/ram/user-guide/create-an-accesskey-pair) · [极速版 API Key 管理](https://help.aliyun.com/zh/agent-sandbox/api-key-management) · [创建和查找 Team](https://help.aliyun.com/zh/agent-sandbox/create-team)

创建或重连实例后，SDK 自动使用服务返回的 **envd 访问令牌**执行命令和文件操作，无须把 RAM 密钥交给沙箱。业务 HTTP 端口使用另一个 **traffic token**，需要直接调用该端口时再读取 `sb.traffic_access_token`。这两种实例令牌都不是 Team API Key，也不是模型 API Key。

## 选择地址和客户端选项

创建 `AgentSandbox` 时填写所用地域的 POP 地址。`endpoint` 和 `api_url` 均可使用，例如杭州的 `sandbox.cn-hangzhou.aliyuncs.com`。普通公网接入只需填一个 POP 地址，SDK 会选用同地域的实例网关；已有自定义或私网接入配置时，再设置对应地址。

| 地址 | 杭州公网示例 | 何时设置 |
| --- | --- | --- |
| POP 管理端点 | `endpoint="sandbox.cn-hangzhou.aliyuncs.com"`，或 `api_url="https://sandbox.cn-hangzhou.aliyuncs.com"` | 管理模板等资源；本页例子都使用 `endpoint` |
| Team 实例网关 | `sandbox_endpoint="https://api.cn-hangzhou.e2b.fc.aliyuncs.com"` | 标准地域通常自动选择；自定义网关时显式填写 |
| 实例命令、文件服务 | 创建/重连回执中的实例地址 | 默认自动承接；需要自定义路由时才使用 `sandbox_url`、`envd_url` 或 `envd_direct_url` |

不要把 POP 地址填进 `sandbox_endpoint`，也不要把实例内应用的 HTTP 地址当作 envd 地址。不同地域的模板和实例应使用对应地域的端点。[服务接入点](https://help.aliyun.com/zh/agent-sandbox/api-sandbox-2026-08-20-endpoint)


| 配置 | Python 类型 | 用途 |
| --- | --- | --- |
| `endpoint`、`api_url` | `str` | POP 管理地址。任选一个，同时提供时须指向同一协议、主机和端口。 |
| `api_client` | `ApiClient` | 可选。仅用于与其同源的 POP 或 Team 网关请求。省略 `sandbox_url` 时会继承该客户端显式配置的实例地址。[自定义 HTTP 客户端](client-options.md#自定义-http-客户端) |
| `credential` | `alibabacloud_credentials.client.Client` | RAM 凭据提供者。省略时使用阿里云默认凭据链。 |
| `api_key`、`api_key_team_id` | `str` | 成对填写已有 Team API Key 的明文和所属 Team ID。 |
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

下面给出三种替代方式，选择一种即可。生产应用可使用运行平台的 RAM 角色和阿里云默认凭据链；本机调试可使用管理员授权的 RAM 用户 AK/SK 或临时 STS 凭据。请勿把真实密钥写入源码、镜像、日志或提交到 Git。

### 通过环境变量使用 AK/SK

以下命令用于 Bash：输入不回显的 Secret，避免把真实密钥写进命令文本。先设置环境变量，再启动 Python。Windows、容器和 CI 中可由运行平台注入相同的变量名。

```bash
read -r -p "AccessKey ID: " ALIBABA_CLOUD_ACCESS_KEY_ID
read -r -s -p "AccessKey Secret: " ALIBABA_CLOUD_ACCESS_KEY_SECRET
printf '\n'
export ALIBABA_CLOUD_ACCESS_KEY_ID ALIBABA_CLOUD_ACCESS_KEY_SECRET
export SANDBOX_ENDPOINT=sandbox.cn-hangzhou.aliyuncs.com
```

使用长期 AK/SK 时不要混入另一组 STS Token。若原终端设置过临时凭据，请在确认改用长期 AK/SK 后运行 `unset ALIBABA_CLOUD_SECURITY_TOKEN`。使用 STS 时则保留同一次签发的完整三元组，见下节。

```python
import os
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(
    endpoint=os.environ["SANDBOX_ENDPOINT"],
    request_timeout=20,
)
```

`ALIBABA_CLOUD_*` 由阿里云默认凭据链读取；本页的 `SANDBOX_ENDPOINT`、`SANDBOX_TEAM_ID` 和 `SANDBOX_API_KEY` 由示例中的 `os.environ` 显式读取。SDK 不会自动加载项目 `.env` 文件。如果应用使用 dotenv，请在导入 SDK 或阿里云凭据库前加载；导入后才获得凭据时，按下面的方式显式构造 `credential`。

### 显式传入 AK/SK

应用从密钥管理服务取得凭据后，可直接构造凭据对象。本例继续读取刚才的环境变量；也可以把这两个值替换成应用已经读取的变量，无须修改进程环境。

```python
import os
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config
from agent_sandbox_sdk import AgentSandbox

credential = CredentialClient(Config(
    type="access_key",
    access_key_id=os.environ["ALIBABA_CLOUD_ACCESS_KEY_ID"],
    access_key_secret=os.environ["ALIBABA_CLOUD_ACCESS_KEY_SECRET"],
))
client = AgentSandbox(
    endpoint=os.environ["SANDBOX_ENDPOINT"],
    credential=credential,
    request_timeout=20,
)
```

### 使用 STS 临时凭据

STS 凭据包含临时 AccessKey ID、临时 AccessKey Secret 和 Security Token，必须来自同一次签发。取得临时凭据需要应用已有的角色登录、工作负载角色或 STS 授权流程。

```bash
read -r -p "STS AccessKey ID: " ALIBABA_CLOUD_ACCESS_KEY_ID
read -r -s -p "STS AccessKey Secret: " ALIBABA_CLOUD_ACCESS_KEY_SECRET
printf '\n'
read -r -s -p "STS Security Token: " ALIBABA_CLOUD_SECURITY_TOKEN
printf '\n'
export ALIBABA_CLOUD_ACCESS_KEY_ID ALIBABA_CLOUD_ACCESS_KEY_SECRET ALIBABA_CLOUD_SECURITY_TOKEN
export SANDBOX_ENDPOINT=sandbox.cn-hangzhou.aliyuncs.com
```

在启动 Python 前注入这三个变量时，可沿用默认凭据链。需要显式传入时，使用以下完整初始化代码：

```python
import os
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config
from agent_sandbox_sdk import AgentSandbox

credential = CredentialClient(Config(
    type="sts",
    access_key_id=os.environ["ALIBABA_CLOUD_ACCESS_KEY_ID"],
    access_key_secret=os.environ["ALIBABA_CLOUD_ACCESS_KEY_SECRET"],
    security_token=os.environ["ALIBABA_CLOUD_SECURITY_TOKEN"],
))
client = AgentSandbox(
    endpoint=os.environ["SANDBOX_ENDPOINT"],
    credential=credential,
    request_timeout=20,
)
```

这里直接传入的 STS 三元组不会自行续期。长时间运行的应用应使用能刷新的凭据提供者，或在到期前取得新凭据并构造新客户端。角色会话还受角色策略和会话策略约束。[阿里云 Python 凭据配置](https://help.aliyun.com/zh/sdk/developer-reference/v2-manage-python-access-credentials)

## 按方法授予权限

下面的最小策略仅允许查找和读取已有的 Team API Key。已提供 Team ID 时，SDK 直接在该 Team 中查找 Key，无需列出全部 Team。两个 Action 的授权资源均为 `*`，该策略的授权范围不限于单个 Team。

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
| `Template.create` | `sandbox:CreateTemplate`。创建多规格模板还需 `sandbox:ListTemplates`，创建部分失败后清理已创建的档需 `sandbox:DeleteTemplate` | `*` |
| `Template.delete` | `sandbox:GetTemplate`、`sandbox:DeleteTemplate`。两档及以上还需 `sandbox:ListTemplates` | `*` |
| `Template.get_info` | `sandbox:GetTemplate`。两档及以上还需 `sandbox:ListTemplates` | `*` |
| `Template.list` | `sandbox:ListTemplates` | `*` |
| `Template.update` | `sandbox:GetTemplate`、`sandbox:UpdateTemplate`。两档及以上还需 `sandbox:ListTemplates` | `*` |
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
| 查询模板别名、通过 `Template.build` 或 `Template.build_in_background` 构建模板、读取或修改构建标签、查询构建日志及状态 | 当前 Team 的 API Key。用 RAM 查找已有 Key 时需上文的 Key 查询权限。 |
| 列举物理模板 `Template.list_available`、卷清单 `Volume.list_available` | 绑定当前 Team 的 Key。也可用 RAM 查找该 Team 的有效 Key，所需权限见上方最小策略 |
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
| 未指定模板，传入 `metadata`（含空映射）和空的 `resource_tags` | Team Key 查询实例，空标签列表不随请求发送 |
| 普通模板 ID、模板名称或非空资源标签，且没有非空的 `metadata` | RAM 签名查询实例。只指定非空模板 ID 时还需读取模板详情 |
| 同时指定模板 ID 和云模板名 | RAM 签名查询实例，直接按两个条件查询，无需读取模板 |
| 多规格模板的任一成员 ID 或公开名 | RAM 核对模板成员并读取区域实例列表 |
| 非空 `metadata` | Team Key 读取实例列表。不能与模板 ID、模板名或非空资源标签同时筛选 |

### 仅使用 Team API Key

在控制台选择目标 Team，在 API Keys 页面创建 Key 后保存完整值，或请管理员通过密钥管理工具分发已有 Key。页面上的掩码不能用来鉴权，不要假定控制台始终允许再次读取旧 Key 的明文。本示例只读取已有凭据，不会创建或重置 Key。[控制台创建 Key](https://help.aliyun.com/zh/agent-sandbox/getting-started/create-api-key)

Team ID 可向管理员索取或通过 [Team 列表](team.md#查询云资源)取得。用 Bash 为示例程序设置三个变量：

```bash
export SANDBOX_ENDPOINT=sandbox.cn-hangzhou.aliyuncs.com
read -r -p "Team ID: " SANDBOX_TEAM_ID
read -r -s -p "Team API Key: " SANDBOX_API_KEY
printf '\n'
export SANDBOX_TEAM_ID SANDBOX_API_KEY
```

把 Key 的明文和所属 Team ID 一起传给客户端：

```python
import os
from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
client = AgentSandbox(
    endpoint=os.environ["SANDBOX_ENDPOINT"],
    api_key=os.environ["SANDBOX_API_KEY"],
    api_key_team_id=team_id,
)
```

`api_key_team_id` 填这把 Key 所属的 Team ID。通过显式 Key 创建实例时，`sb.team_id` 是你填写的值。

### 同时使用 RAM 和 Team API Key

需要先建模板再启动实例时，可同时使用两套凭据：RAM 管理模板，明确指定的 Key 调用实例服务。下面用 `CredentialClient()` 读取已经配置的 RAM 默认凭据链。

```python
import os
from alibabacloud_credentials.client import Client as CredentialClient
from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
client = AgentSandbox(
    endpoint=os.environ["SANDBOX_ENDPOINT"],
    credential=CredentialClient(),
    api_key=os.environ["SANDBOX_API_KEY"],
    api_key_team_id=team_id,
    request_timeout=20,
)
```

如果已经按上文构造了显式 AK/SK 或 STS 的 `credential`，把 `CredentialClient()` 替换成该对象即可。显式同时传入两种凭据时，快照管理使用 RAM；普通实例调用使用指定 Team Key。只提供 Key 不会获得模板管理权限。

### 仅有 RAM 凭据时查找已有 Key

只配置 RAM 凭据时，SDK 按需使用 `sandbox:ListApiKeys` 权限查找目标 Team 已启用且未过期的 Key，并按顺序使用 `sandbox:DescribeApiKey` 权限读取首个可获取完整明文的 Key。没有有效且可读明文的 Key 时抛出 `PreviewTeamKeyError`；需要固定使用特定 Key 或详情只返回掩码时，请显式配置 `api_key` 和 `api_key_team_id`。

自动查找只读，不创建或重置 Key，也不缓存 Key ID 和明文。需要新 Key 时，请使用拥有 `sandbox:CreateApiKey` 权限的 RAM 身份显式调用 [`client.ApiKey.create`](api-key.md#apikeycreate)。

更新、重置或删除 Key 时，只提供 Key ID 即可直接调用相应写操作。另传 `team_id` 时，SDK 先调用 `DescribeApiKey` 核对归属，核对成功后再提交写请求。删除前先用 `client.ApiKey.update(key_id, status="inactive")` 停用，再调用 `client.ApiKey.delete(key_id)`。直接删除活动 Key 会收到 `InvalidApiKeyStatus`。[Key 的调用与返回](api-key.md#apikey)

按真实模板 ID 启动且省略规格时，SDK 直接使用该 ID，无须模板读取权限。按 ID 选规格需要 `sandbox:GetTemplate`。如果要查找其他档，还需 `sandbox:ListTemplates`。只按名称启动且省略规格时，常规调用先直接将 `templateName` 提交给实例服务，仅在实例服务返回 HTTP 404 时通过 `sandbox:ListTemplates` 查找受管多规格默认档（携带 `idempotency_key` 且配置了可用 RAM 凭据时前置单次查找）。按名称选择 CPU 和内存需要 `sandbox:ListTemplates`，列表缺少目标规格时还需 `sandbox:GetTemplate`。[按模板启动的权限](template.md#ram-权限)

配置私网 TCP 访问时，需要先开通相应服务，Team Key 还需要 `sandbox.runtime.vpc.configure` 权限。给端口分配地址还需要 `sandbox-endpoint:allocate` 权限。[四层端点](sandbox.md#sandboxallocate_l4_endpoint)

模板别名、构建提交、构建状态和构建标签方法使用地域 Team Key 网关。显式提供 `api_key` 时，`api_key_team_id` 和方法的 `team_id` 都填写这个 Key 所属 Team。使用 RAM 自动读取已有 Key 时，需要上表中列出的 Team Key 查询权限。更新或删除标签只影响所选模板的构建标签。[模板方法](template.md#templateexists)

## 用只读请求确认配置

下面两种检查分别验证对应的服务入口。选其中一种与前文的客户端初始化代码放在同一个脚本中运行；均不创建资源，也不打印凭据。

**检查 RAM 签名和模板权限**

设置 `SANDBOX_TEAM_ID` 后，使用已获 `sandbox:ListTemplates` 权限的身份查询模板。若 RAM 身份仅用于查找已有 Key，可直接使用下面的实例列表检查。

```python
import os

pages = client.Template.list(team_id=os.environ["SANDBOX_TEAM_ID"], max_results=1)
items = pages.next_items()
print("HTTP", pages.last_metadata.status_code,
      "request", pages.last_metadata.request_id)
for template in items:
    print("Template", template.template_id, template.name)
```

**检查实例访问权限**

设置 `SANDBOX_TEAM_ID`，按状态查询实例。只配置 RAM 凭据时，此调用会查找指定 Team 的已有 Key。若显式提供了 Team API Key，则直接使用它。两种方式都不需要模板管理权限。

```python
import os

pages = client.Sandbox.list(
    team_id=os.environ["SANDBOX_TEAM_ID"], state=["running"], max_results=1,
)
items = pages.next_items()
print("HTTP", pages.last_metadata.status_code,
      "request", pages.last_metadata.request_id, "instances", len(items))
```

正常响应会打印 HTTP 状态、请求 ID（服务返回时）及条目数量。通过列表检查不代表已经具备模板创建、镜像拉取或沙箱数据访问权限；下一步运行[完整模板与沙箱示例](template-to-sandbox.md)验证实际任务。

## 配置错误如何定位

| 现象 | 优先核对 |
| --- | --- |
| 提示找不到 RAM 凭据 | 环境变量是否传到 Python 进程、是否在导入前设置；导入后取得的值改为显式传 `credential` |
| POP 返回 401/403 | 实际 RAM 用户或角色、AK/SK 与 STS Token 是否配套、凭据是否过期、失败操作的 Action 与资源范围 |
| Team 实例网关返回 401/403 | API Key 明文、状态、来源 IP/VPC 限制、Team 归属和地域；AK/SK 不能填进 `api_key` |
| `PreviewTeamKeyError` | 自动查找需要有效且可读取明文的 Key；没有有效 Key 或详情只有掩码时显式提供指定 Key |
| 已创建实例，命令或文件调用失败 | 先记录实例 ID 和请求 ID，核对实例地址、网络及 envd 令牌，按原 ID 连接；不要用重复创建来排查 |
| 连接超时、代理或证书错误 | 核对错误发生在 POP、Team 网关还是实例地址；参见[代理与单次覆盖](client-options.md) |

向维护者报告问题时附 SDK 版本、地域、调用方法、HTTP 状态及请求 ID，移除 API Key、AccessKey Secret、实例令牌和带签名的 URL。完整错误读取方式见[请求 ID 与异常](preview-methods.md#读取请求-id-和公共响应信息)。

## 配置多规格模板

创建普通模板时，填写 `team_id` 和非空名称，并为 CPU 核数和内存容量（MB）分别指定正整数，即可按规格清单创建模板。默认规格含小数核时只提交一个模板。多规格清单中的附加档可以填写小数核，可用规格由服务决定。[多规格模板用法和 RAM 权限](template.md#用同一个模板启动不同规格的实例)

## 连接实例

将标准公网地域 POP 地址填入 `endpoint` 或 `api_url`，SDK 会自动选用同地域的 Team Key 网关。自定义网关地址单独填入 `sandbox_endpoint`，不要将网关地址填入 POP 地址字段。杭州的标准网关地址为 `https://api.cn-hangzhou.e2b.fc.aliyuncs.com`。

通过标准公网地域地址创建或连接实例后，可直接使用 `sb.commands`、`sb.files` 和 `sb.pty`。访问实例内受保护的 Web 服务时，把 `sb.traffic_access_token` 放到请求头 `e2b-traffic-access-token` 中。

对已有实例调用 `sb.connect()` 后，从 `sb` 重新获取 `commands`、`files` 或 `pty`。之前保存的子对象仍使用旧连接。也可以用已有的 `sb.result` 和 `envd_version` [手动指定实例地址](data.md#手动指定实例地址)。只需在本地生成文件签名链接时，指定 `envd_direct_url` 即可，无需填写 `envd_url`。

更新实例的 `network` 会替换整组网络规则，请同时传入需要保留的配置。[Sandbox 参数与返回](sandbox.md#sandbox)

## 通过 PrivateLink 从 VPC 访问实例

客户端在专有网络（VPC）中运行时，可以通过 PrivateLink 访问沙箱。调用 `Sandbox.create` 等方法要先到达实例管控入口。运行命令、读写文件和访问业务端口还需要到达实例数据入口。下面以杭州为例，其他地域将 `cn-hangzhou` 换成沙箱所在地域。服务可用地域和可用区以控制台为准。

1. **管控。** 在运行 Python 的客户端 VPC 中创建接口终端节点，选择 `com.aliyuncs.privatelink.cn-hangzhou.sandbox`。创建、查询、连接和释放沙箱使用该节点。
2. **实例数据。** 同地域默认通过平台提供的 `100.x.x.x` 内网地址直连。如需通过 PrivateLink 访问实例数据，再为 `com.aliyuncs.privatelink.cn-hangzhou.sandbox.data` 创建一个节点。跨地域时，在客户端 VPC 分别接入沙箱所在地域的这两项服务。
3. **DNS 和安全组。** 两种终端节点均开启自定义服务域名。允许客户端向终端节点发起 TCP 443 连接，并在终端节点安全组的入方向允许客户端来源。使用沙箱服务域名建立 HTTPS 连接，终端节点生成的 `*.privatelink.aliyuncs.com` 域名不匹配沙箱服务的 TLS 证书。[阿里云私网接入指南](https://help.aliyun.com/zh/agent-sandbox/access-the-sandbox-instance-through-the-private-network)

如果还需要限制公网访问，请给模板绑定入站 VPC，限制之后创建的实例。要限制某个 Team Key 的管控请求，还需给该 Key 绑定来源 VPC。[关闭沙箱公网访问](https://help.aliyun.com/zh/agent-sandbox/restrict-sandbox-access-to-bound-vpcs)

### 用 SDK 创建或连接

[安装 SDK](../README.md#从源码安装)。在客户端 VPC 中运行下面的代码。将沙箱所在地域的 Team ID 和已有的 Team API Key 分别设置为 `SANDBOX_TEAM_ID` 和 `SANDBOX_API_KEY`。按模板 ID 创建或按实例 ID 连接时，只需该 Team 的 Key。可在[仅使用 Team API Key](#仅使用-team-api-key)查看如何取得 Team ID 和 Key。下例中的 `endpoint` 是模板等 RAM 管理 API 的私网 POP 地址，`sandbox_endpoint` 是实例管控地址。

```python
import os

from agent_sandbox_sdk import AgentSandbox

region = "cn-hangzhou"
team_id = os.environ["SANDBOX_TEAM_ID"]
client = AgentSandbox(
    endpoint=f"sandbox-vpc.{region}.aliyuncs.com",
    sandbox_endpoint=f"https://api.{region}-vpc.sandbox.aliyuncs.com",
    api_key=os.environ["SANDBOX_API_KEY"],
    api_key_team_id=team_id,
    request_timeout=15,
    proxy="",
)
```

**已有实例。** 将 `SANDBOX_ID` 设为该 Team 下正在运行、允许从此 VPC 访问的实例 ID。下例只运行一条测试命令，预期输出 `private-link-ready`。

```python
sb = client.Sandbox.connect(os.environ["SANDBOX_ID"], team_id=team_id)
print(sb.commands.run("printf private-link-ready", timeout=10).stdout)
```

**新建测试实例。** 将 `SANDBOX_TEMPLATE_ID` 设为该 Team 下已就绪的模板 ID，可从控制台的模板列表复制。在同一个客户端上运行下例。程序打印实例 ID，写入并读回 `private-link-ready`，最后释放本次新建的实例。

```python
test_sb = client.Sandbox.create(
    template_id=os.environ["SANDBOX_TEMPLATE_ID"], team_id=team_id, timeout=120,
)
try:
    print(test_sb.sandbox_id)
    path = "/tmp/private-link-check.txt"
    test_sb.files.write(path, "private-link-ready")
    print(test_sb.files.read(path))
finally:
    test_sb.kill()
```

选择官方私网网关时，同地域的官方公网回执域名也能绑定到该地域的私网端口。`sb.result.sandbox.domain` 和 `sb.sandbox_domain` 保留服务原值。用 `sb.envd_api_url`、`sb.envd_direct_url` 和 `sb.get_host(port)` 查看实际地址。不同地域或无法确认的回执域名需要核对配置。SDK 在私网请求失败时保留原错误，不会改用公网。若应用显式填写 `envd_url`、`envd_direct_url` 或 `sandbox_url`，请确保这些地址能在客户端网络中通过私网访问。

排查时请在同一台客户端依次核对以下两条链路。

1. **管控请求。** Team 网关域名应解析到管控终端节点。连接返回 `401` 或 `403` 时，核对 Team Key 的地域、归属和允许的来源 VPC。
2. **数据请求。** `sb.envd_api_url` 与 `sb.envd_direct_url` 的主机名应解析到平台内网地址或所配置的数据终端节点。以实际命令输出和文件读写确认可用。若使用系统代理，让私网域名绕过代理，或在 SDK 配置中传 `proxy=""` 直连。

如果前面连接的已有实例在 8080 运行受保护的 HTTP 服务，可以按以下方式发起一次实际请求。将 `/health` 替换为应用提供的健康路径。envd 命令和文件由 SDK 使用实例令牌，业务 HTTP 请求使用流量令牌。

```python
import httpx

token = sb.traffic_access_token
if not token:
    raise RuntimeError("实例未返回业务流量令牌")
response = httpx.get(
    f"https://{sb.get_host(8080)}/health",
    headers={"e2b-traffic-access-token": token},
    timeout=10,
    follow_redirects=False,
    trust_env=False,
)
response.raise_for_status()
print(response.status_code)
```

给受保护的实例生成文件签名链接后，下载客户端应按[文件签名链接](sandbox.md#sbdownload_url)使用实例令牌。请避免将带签名的 URL 或令牌写入日志。

### 公网管理 API 与私网实例数据

只为模板限制入站来源 VPC、Team Key 未绑定来源 VPC 时，可以继续使用公网 Team 网关。请从模板绑定的 VPC 内运行客户端。用公网 POP 地址（例如 `endpoint="sandbox.cn-hangzhou.aliyuncs.com"`）初始化客户端，由 SDK 选择同地域的公网 Team 网关。创建或连接取得 `sb` 后，按目标地域指定实例的私网地址。`region` 填沙箱所在地域的地域 ID。这个设置同时用于 envd 和文件直连。

```python
region = "cn-hangzhou"
private_domain = f"{region}-vpc.sandbox.aliyuncs.com"
sb = sb.with_options(sandbox_url=f"https://49983-{sb.sandbox_id}.{private_domain}")
business_url = f"https://8080-{sb.sandbox_id}.{private_domain}"
```

重连已有实例时，也可以用 `Sandbox.connect(..., envd_url=...)` 指定该实例在标准 HTTPS 端口上的官方私网 49983 地址。此时同地域的自动公网文件直连地址会换成该私网地址。如果另外指定了 `envd_direct_url`，文件链接沿用指定值。公网管理网关返回同地域的官方私网域名时，SDK 可直接使用该回执生成私网地址。

此配置下，业务端口使用示例里的私网 URL，MCP 服务可使用相同后缀和对应的服务端口。SDK 的 `get_host` 和 `get_mcp_url` 仍按网关及原回执生成。若需要 SDK 对同地域公网回执自动生成私网地址，或 Team Key 也绑定了来源 VPC，使用上面的 PrivateLink 管控入口。[关闭沙箱公网访问](https://help.aliyun.com/zh/agent-sandbox/restrict-sandbox-access-to-bound-vpcs)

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
