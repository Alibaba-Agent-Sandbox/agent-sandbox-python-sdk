# Python SDK 两个版本的选择与迁移

连接现行阿里云极速版服务，选择 `0.0.1-preview`，Python 包版本为 `0.0.1rc0`。端点已经部署目标 Team 路径下的 Template 和 Sandbox 控制 API 时，选择 `0.0.1`。两个版本均要求 Python 3.10+，导入名均为 `agent_sandbox_sdk`。可在相应分支源码目录运行 `python -m pip install .`，也可给 pip 传入该版本的 wheel 路径。

下表比较两个分支的 SDK 入口和调用行为，其中目标 Sandbox／Template 参数来自给定的 OpenAPI 草案。接入 `0.0.1` 前，请向部署方确认该地域已上线的操作、字段及所需权限。列表在 `next_items()` 或 `await next_items()` 时取页。

| 调用 | `0.0.1-preview` 现行端点 | `0.0.1` 目标端点 |
| --- | --- | --- |
| 客户端初始化 | POP 用 `endpoint`、`credential`。兼容控制可另传 `sandbox_endpoint`、`api_key`、`api_key_team_id`、`create_api_key_if_missing`。 | 移除这四个 preview 配置。控制调用统一使用 `endpoint` 和 RAM 凭据。 |
| `Sandbox.create` 选择来源 | 要求 `team_id`、`template_id`。 | 要求 `team_id`，并从 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 四选一。`snapshot_name` 格式为 `TeamName/name` 或 `TeamName/name:tag`。 |
| `Sandbox.create` 实例配置 | 可传 `timeout`、`metadata`、`env_vars`、`network`。`metadata` 用于用户键值，平台保留键会被拒绝。 | 可额外提交 `on_timeout`、`auto_resume`、`idle_timeout`、`paused_retention`、`resource_tags`、`iam`、`ingress_vpc_config`、`egress_vpc_config`、`volume_mounts`、`sandbox_id`、`layer_template_mounts`。草案中空闲超时及暂停保留期部分语义仍待网关实现。 |
| `Sandbox.list` | 可传 `team_id`、`next_token`、`max_results`、`state`。现行端点可能忽略模板过滤；对 `template_id`、`resource_tags`，preview 在首次取页时本地拒绝。每项是 `CurrentSandboxInfo`，页游标来自响应头。 | 额外支持 `template_id`、`resource_tags`。每项是 `SandboxInfo`，游标来自响应体。状态过滤可区分九种状态，preview 列表可区分五种。 |
| `Sandbox.get_info` | 返回 `CurrentSandboxInfo`，包括 `sandbox_id`、`state` 及服务实际返回的可选字段。删除后详情为 404。 | 返回 `SandboxInfo`，有明确的 Team、生命周期字段和更精确的状态。仍可见的终态记录可返回 `terminated`。 |
| `Sandbox.update` | 一次传 `timeout` 或 `network` 一项。成功返回 `EmptyOperationResult`。 | PATCH 可组合 `timeout`、`idle_timeout`、`network`、`volume_mounts`。草案中显式 `idle_timeout=None` 清除既有显式值，省略表示不更新该字段。成功返回 `SandboxInfo`。 |
| 创建／更新的 `network` | 创建支持 `allow_internet_access`、`allow_public_traffic`、`mask_request_host`、`allow_out`、`deny_out` 和兼容的 `rules`。更新仅支持 `allow_internet_access`、`allow_out`、`deny_out` 和兼容的 `rules`。 | 嵌套规则还可传 `transform.tls_skip_verify`、`transform.header_value_replacements`。更新网络时需提供整组期望配置。 |
| `Sandbox.pause` | `memory` 可省略或传 `True`；`False` 在本地拒绝。成功类型为 `EmptyOperationResult`。 | 接受 `memory=False` 请求仅保留文件系统，需要服务有相应能力。成功类型为 `OperationSuccessResult`。 |
| `Sandbox.connect` | 支持 `memory` 省略或 `True`。省略 `timeout` 时发送 300 秒。运行中重连与暂停恢复需分别确认。 | 可请求 `memory=False` 冷启动。省略 `timeout` 时原样省略，由服务应用默认 300 秒。更新、暂停和连接受实例来源约束，见下文。 |
| `Sandbox.kill` | 删除成功为 HTTP 204，返回 `EmptyOperationResult`。 | 目标删除合同为 HTTP 200、空响应体，仍返回 `EmptyOperationResult`。 |
| `Sandbox.allocate_l4_endpoint` | 调用在本地抛出 `PreviewUnsupportedError`。 | 参数为 `sandbox_id`、`team_id`、`internal_port`，可选 `protocol`（当前 TCP）。申请前需确认实例处于运行态，已配置允许端口转发的入站 VPC 并取得 RAM 权限。 |
| `Template.create` | 仅可在本地写镜像和步骤配方。提交创建请求在本地抛出 `PreviewUnsupportedError`。 | `name`、`team_id`、`build_config` 必填，另可传 `runtime_config`、`resource_tags`、`template_type`。创建无 `plan` 参数。 |
| `Template.list/get_info/update/delete` | 均在发送前拒绝。`list` 在取页时报告。 | 列表用 `team_id` 及可选的 `max_results`、`next_token`、`resource_tags`。详情、更新和删除须指定 `team_id`、`template_id`。更新可传 `runtime_config`、`build_config`、`plan`，相应字段允许显式空值。 |
| 实例数据连接 | 由 `Sandbox.create/connect` 返回的句柄持有 `CurrentSandboxConnection`。使用现行连接结果重新构造数据句柄时传 `connection`、`envd_url`，版本来自响应。 `CurrentSandboxConnection.from_response` 仅 preview 提供。 | 句柄持有 `SandboxConnectionResult`。重新绑定时需传 `connection`、`envd_version`、`envd_url`，实际实例版本和可信路由取自部署方。两版手工绑定均可另传 `envd_direct_url` 以使用文件 URL。 |
| 自定义域名、指标和资源用量 | 直接使用下文列出的原生 POP API。 | 当前分支仍提供 `CustomDomain.create/get_info/list/update/delete`、`Metrics.get_info`、`ResourceUsage.get_info` 及其异步入口。 |
| `Volume.create`、`Snapshot.create` | 支持 HTTP 200 和 201。201 响应须包含有效的卷 ID 或快照 ID。 | 当前分支只接受 HTTP 200 作为成功响应。若服务以 HTTP 201 返回已创建的资源，客户端会抛出 `CloudResponseContractError`。 |

杭州现行服务创建卷或快照时已实际返回过 HTTP 201。早期同为 `0.0.1rc0` 的安装包也可能在资源创建后抛出 `CloudResponseContractError`。遇到这种情况，请在对应 Team 按唯一卷名，或按快照名和源实例查询资源，再决定是否重试。

杭州现行 `base` 实例在默认 `pause()` 时可能返回 HTTP 400。依赖暂停保留工作区的应用，应先用所选模板确认暂停和恢复。运行中实例的 `connect()` 可以成功返回，随后仍可能出现 envd 健康检查或命令失败。杭州 `base` 实例的 `allow_internet_access` 已观察到关闭时业务 HTTPS 请求超时、还原后同一地址恢复可达。使用域名规则等其他配置时，应按应用实际访问的目标核对效果。

## Preview 中的原生 POP 操作

`main` 分支的 `0.0.1-preview` 将以下管理和查询操作交给相应的阿里云 POP API。使用早期 preview 源码或 wheel 的应用，可按下表迁移同步和异步调用。

这次调整沿用 Python 包版本 `0.0.1rc0`。升级已有安装时，请取得新的 `main` 源码，再在其根目录执行 `python -m pip install .`。部署记录可使用 Git 提交号或 wheel 的 SHA-256 区分同版本制品。

| 用途 | 早期 preview 入口 | 原生 POP 入口 |
| --- | --- | --- |
| 自定义域名和证书 | `CustomDomain.create/get_info/list/update/delete` | Sandbox 的 `CreateCustomDomain`、`GetCustomDomain`、`ListCustomDomains`、`UpdateCustomDomain`、`DeleteCustomDomain`。[Sandbox API](https://api.aliyun.com/product/Sandbox) |
| 指标查询 | `Metrics.get_info` | [GetMetricData](https://api.aliyun.com/api/Sandbox/2026-08-20/GetMetricData) |
| 按时间统计资源用量 | `ResourceUsage.get_info` | [GetResourceUsage](https://api.aliyun.com/api/Sandbox/2026-08-20/GetResourceUsage) |

将已有 Team 移入另一个资源组，可调用 Sandbox 原生 POP 操作 `ChangeResourceGroup`。其 JSON 请求体包含三个必填字符串。`resourceType` 填 `"Team"`，`resourceId` 填 Team ID，`newResourceGroupId` 填目标资源组 ID。管理资源组本身或独立管理资源标签时，使用资源管理或标签服务的 POP API。[ChangeResourceGroup](https://api.aliyun.com/api/Sandbox/2026-08-20/ChangeResourceGroup) · [资源管理 API](https://api.aliyun.com/product/ResourceManager) · [标签 API](https://api.aliyun.com/product/Tag)

两个 SDK 都提供资源自身的字段。`Team.list(resource_group_id=...)` 按资源组筛选团队，`Snapshot.create(..., resource_tags=...)` 可在创建快照时附带标签，`Quota.get_info(tag_value=...)` 返回该团队的配额和服务提供的当前用量。

## 配置凭据

使用 POP 的云操作需要 RAM 权限。可把已有的 `alibabacloud_credentials.client.Client` 传入 `AgentSandbox(credential=...)`，或让阿里云官方默认凭据链读取运行环境的角色、STS 或访问密钥。使用环境变量提供 AK 或 STS 时，请在启动 Python 前设置阿里云凭据变量。若应用自己加载 dotenv，请在导入 SDK 前完成。所固定的阿里云凭据库会在模块导入时读取这些变量。杭州原生 POP 端点示例为 `sandbox.cn-hangzhou.aliyuncs.com`。

在 preview 中，显式给出的 `api_key` 和 `api_key_team_id` 指定要使用的现有 Team 凭据。请传入该 Team 创建 Key 时保存的明文，并从密钥管理或进程环境读取。现行兼容端点按 Key 的真实归属鉴权，`sb.team_id` 在显式 Key 路径保存调用者声明的 Team。通过 RAM 查询 Key 时，SDK 会校验云端记录的 Team 归属。

未显式传 Key 时，客户端用 RAM 分页查询该 Team 已启用且未过期的 Key。POP 公开合同只在创建、导入或重置时返回 `apiKeyValue`，杭州当前服务的详情曾能读取已有 Key 的明文，其它部署可仅返回掩码。自动复用需要 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey`。遇到只有掩码或存在多把可用 Key 的情况，请提供所选 Key 的明文。默认配置只读。显式启用 `create_api_key_if_missing=True`，且确认没有可用 Key 时，客户端才会用 `sandbox:CreateApiKey` 尝试创建长期 Team 凭据。多个进程或不同客户端共用一个 Team 时，预先配置同一把已授权的 Key 可防止它们分别申请。认证被拒后，应处理该 Key 的权限或来源网络配置。

同一个客户端只在内存中保留它自己创建的 Key。后续调用仍按原来的 Team 和 Key ID 核实状态、有效期及可检测的轮换。即使 Team 后来新增其它 Key，也会继续用自己创建的那把，可用同一客户端清理实例。原 Key 已删除、停用、过期或发生可见轮换时，会要求显式提供凭据。重启进程或新建客户端后，要按已有 Key 的方式提供凭据。该 Key 会作为独立云资源持续存在。清理自己创建的 Key 时，先调用 `ApiKey.update(key_id, status="inactive")`，确认详情已停用，再调用 `ApiKey.delete(key_id)`。杭州现行服务会对直接删除活动 Key 返回 HTTP 400 `InvalidApiKeyStatus`。

在杭州的空测试 Team 中，启用 `create_api_key_if_missing=True` 后，首次读取 Sandbox 列表签发了一把 Key，第二次读取复用了它。同一客户端随后创建私有 `base` 实例，经 envd 写入并读回二进制文件，最后删除实例。单独查询实例返回 404，Team 中仍只有同一把 Key。显式配置 Key 和通过 RAM 复用唯一既有 Key 也可用于创建和连接实例。[Key 的调用及返回示例](preview-methods.md#apikey)

```python
import os
from agent_sandbox_sdk import AgentSandbox

team_id = os.environ["SANDBOX_TEAM_ID"]
client = AgentSandbox(
    endpoint="sandbox.cn-hangzhou.aliyuncs.com",
    sandbox_endpoint="https://api.cn-hangzhou.e2b.fc.aliyuncs.com",
    api_key=os.environ["SANDBOX_API_KEY"],
    api_key_team_id=team_id,
)
```

标准地域 POP 地址可以推导出同地域的兼容服务地址；自定义 POP 地址另需配置 `sandbox_endpoint` 以使用现行 Sandbox 控制接口。只有在使用可信的官方地域入口、连接响应返回同地域实例域名且含有效 envd 版本和令牌时，preview 才自动绑定实例数据路由。自定义网关需要用实际连接响应和实例的可信 `envd_url` 手工绑定；要生成文件传输 URL 时还需 `envd_direct_url`。从原生现行响应手工绑定的数据句柄没有 Team 信息，管理它时须在 `client.Sandbox` 或 `client.AsyncSandbox` 上显式给出 `sandbox_id`、`team_id`。

调用已有句柄的 `sb.connect()` 后，请从该句柄重新取得 `sb.commands`、`sb.files`、`sb.pty`。此前单独保存的子对象继续持有旧连接信息。客户端级 `request_timeout` 和 `api_headers` 配置控制请求，数据调用沿用 E2B 各方法的参数。

正式版仍提供 `client.ApiKey` 的显式管理方法。迁移到 `0.0.1` 时移除 preview 的 `sandbox_endpoint`、`api_key`、`api_key_team_id` 和 `create_api_key_if_missing` 配置，改为使用目标 POP 的地域端点和相应 Team 的 RAM 权限。数据调用始终使用实例的 envd 访问令牌；独立业务端口的流量凭据由该端口的认证策略决定。

## 迁移已有调用

调用 preview 的七个 Sandbox 控制方法时，公开参数使用 `template_id`、`team_id`、`env_vars` 等 Python 拼写。SDK 负责按当前服务编码，例如将 `network.allow_internet_access` 在现行创建请求中写为顶层 `allow_internet_access`，在网络更新体中也使用这个字段名，并把 `state=["running", "paused"]` 编码为现行服务的逗号分隔格式。preview 遇到无法适配的目标参数会在提交请求之前报告。切换到目标服务时，调用者仍传 Python 列表，SDK 将每个状态编码为独立的 POP 查询参数。

两版更新 `network` 均以整个网络组替换，请把要保留的出网列表和规则一并传入。preview 支持按精确域名或 IPv4 地址分组的 HTTP 规则 `transform.headers`（含空映射）。若规则还使用 `tls_skip_verify` 或 `header_value_replacements`，需要目标 POP 接口；preview 会在发出请求前报告这些字段。

目标服务按创建接口记录实例来源。preview 创建的实例属于 E2B 来源，目标 POP 创建的实例属于 POP 来源。在相应 Team 和 RAM 权限范围内，目标的 `list`、`get_info`、`kill` 允许两种来源和旧实例；尚可见的终止记录也可查询。对可见且未终止的实例，`update`、`pause`、`connect` 只接受明确的 POP 来源。E2B 来源、旧记录缺失来源或来源无法识别时返回 403，已运行的实例也受 `connect` 的这一约束。

迁移已有任务时，请在 preview 中完成旧实例还需执行的操作并转移要保留的数据，再按需通过目标 POP 新建实例。用目标列表开始一次新分页；旧服务的游标只在原列表中续用。只清理自己创建且已确认不再需要的实例或凭据；使用已有 Team Key 的任务结束后请保留该 Key。写操作超时后，先核实资源现状再决定后续操作。

检查依赖返回类型和状态的代码。现行详情将暂停中、已暂停及暂停或恢复失败均映射为 `paused`，目标 POP 分别返回这些状态。
