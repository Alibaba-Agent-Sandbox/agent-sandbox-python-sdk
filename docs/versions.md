# Python SDK 两个版本的选择与迁移

从统一了字段的 preview 升级到十二月 POP 合同，请使用逐方法迁移指南。它对照 46 个控制方法的 Python 入参、嵌套结构、结果属性、调用权限和对应路由，并给出实例数据连接的使用条件。[十二月合同的完整对照](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/a03ad0f67f86e0216bbfc5306b9ccbccbb7aec0a/docs/versions.md)

下表用于识别手上的源码或安装包。当前 `0.0.1` 分支所含的早期实现与十二月候选都使用 Python 包版本 `0.0.1`。

| 源码与包版本 | 创建 Team / 读取一页 Team | 控制服务 |
| --- | --- | --- |
| preview（`5057cc3`、`0.0.1rc0`） | `Team.create(name=...)` / `Team.list(max_results=10).next_items()` | 现行服务。7 个 Sandbox 方法使用 Team Key，33 个操作使用 RAM。5 个 Template 操作及 Sandbox 的 L4 分配在本地报告限制。 |
| 本分支的实现（`15c5845`、`0.0.1`） | `Team.create(team_name=...)` / `Team.list(page_size=10).next_items()` | 33 个现行 POP 操作及较早的 13 个 Team 路径 Template/Sandbox 操作，均使用 RAM。 |
| 十二月候选（`9aca7a5`、`0.0.1`） | 与上述 preview 相同 | 46 个控制方法均使用 `2026-12-15` POP 和 RAM。杭州的同步、异步 Team 查询在 2026-12-05 均返回 `400 InvalidVersion`。 |

在现有 Python 环境中可运行以下检查。较早分支的包输出 `0.0.1 False False`，十二月候选输出 `0.0.1 True True`，上述 preview 输出 `0.0.1rc0 True True`。

```python
from inspect import signature
from agent_sandbox_sdk import AgentSandbox, __version__

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
print(__version__, "name" in signature(client.Team.create).parameters,
      "max_results" in signature(client.Team.list).parameters)
```

## 迁移到本分支的较早实现

本节比较上述 preview 与 `15c5845`。在这两个实现间，19 个控制方法的顶层业务参数名称集合有差异。例如，preview 管理已有 Key 时向 `ApiKey.delete(api_key_id, team_id=...)` 传入 Team，本分支方法仅接收 Key ID 及调用设置。采用十二月候选时，两版的 46 个业务签名已统一，可直接使用首段所链接的逐方法表。[Preview 的方法、参数与返回示例](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/5057cc3cc0b1b10b65152c7bb6480bc844afc094/docs/preview-methods.md)

| 使用场景 | preview（`5057cc3`） | 本分支的实现（`15c5845`） |
| --- | --- | --- |
| 初始化 | `endpoint` 用于 POP。Sandbox 管控另用同地域兼容服务与 Team API Key。标准地域 POP 域名可推导出兼容服务地址；自定义地址使用 `sandbox_endpoint`。 | `endpoint` 为阿里云提供相应控制 API 的地域 POP 主机名。Sandbox 与 Template 管控也使用 RAM。 |
| `Sandbox.create` | 仅以 `template_id` 为创建来源，可传 `timeout`、用户 `metadata`、`env_vars`，以及 `network` 下的 `allow_internet_access`、`allow_public_traffic`、`mask_request_host`、`allow_out`、`deny_out` 和兼容的 `rules`。 | `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 四选一。可使用目标合同的生命周期、资源标签、IAM、VPC 和挂载等字段。 |
| `Sandbox.list` | 支持 `next_token`、`max_results` 和 `state`。现行部署会忽略模板筛选，preview 在发送前拒绝 `template_id`。状态以 Python 列表传入，按现行服务的五种值筛选。分页项为 `SandboxInfo`，下一页游标来自响应头。 | 还支持 `template_id` 和 `resource_tags`，状态可按九种精确值筛选。分页项为 `SandboxInfo`，下一页游标来自响应体。 |
| `Sandbox.get_info` | 返回 `SandboxInfo`，包括 `sandbox_id`、`state` 和服务实际给出的可选字段。终止实例的详情返回 404。 | 返回 `SandboxInfo`，可区分过渡或失败状态，包含 `team_id` 和服务提供的生命周期、网络等字段。 |
| `Sandbox.update` | 每次仅支持 `timeout`，或单独传 `network`。现行网络更新是整组替换，支持 `allow_internet_access`、`allow_out`、`deny_out` 及兼容的 `rules`。收到 HTTP 204 空体时返回 `SandboxInfo`，省略的 `sandbox_id`、`timeout` 等属性为 `UNSET`。 | 支持目标 PATCH，可按合同组合 `timeout`、`idle_timeout`、`network`、`volume_mounts`。成功返回更新后的 `SandboxInfo`。 |
| `Sandbox.pause`、`Sandbox.connect` | 支持省略 `memory` 或传 `True`。仅保留文件系统的 `memory=False` 在本地拒绝。暂停／恢复受账号、模板及实例运行时支持限制。连接未传 `timeout` 时 SDK 提交 300 秒。暂停成功返回 `OperationSuccessResult`。 | SDK 保留 `timeout` 的省略语义，由目标服务应用 300 秒默认值。两项操作在本分支的较早合同中均要求实例来源为 POP。十二月合同允许对有权访问的旧来源实例执行暂停和重连。暂停成功返回 `OperationSuccessResult`。 |
| `Sandbox.kill` | 调用当前兼容服务，收到 HTTP 204 后返回 `OperationSuccessResult`。 | 调用 Team 路径下的删除操作，使用目标服务的成功响应。 |
| 连接句柄 | 创建或连接得到的 `Sandbox`（异步为 `AsyncSandbox`）通过 `result` 提供 `SandboxConnectionResult`，实例令牌取自 `sb.result.sandbox.access_token`。官方地域兼容端点返回同地域域名和真实 envd 版本时，可直接访问 `commands`、`files` 和 `pty`。 | 句柄的 `result` 为 `SandboxConnectionResult`。目标响应缺少真实 envd 版本及完整路由，建立数据连接需要另外提供该实例的可信信息。 |
| `Sandbox.allocate_l4_endpoint` | 在发送前抛 `PreviewUnsupportedError`。 | 两种来源的实例均可申请，要求具有相应 RAM 权限、创建时已配置端口转发入站 VPC、实例当前为运行态。 |
| `Template.create/list/get_info/update/delete` | 五个入口都抛出 `PreviewUnsupportedError`。调用 `Template.list()` 可先取得分页器，第一次 `next_items()` 时才抛错，未发送请求。 | 五个方法使用目标 Team Template API。创建用 `name`，详情、更新和删除用 `template_id`。 |

杭州现行 `base` 实例在默认 `pause()` 时可能返回 HTTP 400。二代实例上已实际暂停、恢复并读回原文件。依赖暂停保留工作区的应用，应先用所选模板确认暂停和恢复。运行中实例的 `connect()` 可以成功返回，随后仍可能出现 envd 健康检查或命令失败。整组网络更新返回 204 时，实际所需的出网规则和连接可用性应通过业务请求确认。

## 配置凭据

使用 POP 的云操作需要 RAM 权限。可把已有的 `alibabacloud_credentials.client.Client` 传入 `AgentSandbox(credential=...)`，或让阿里云官方默认凭据链读取运行环境的角色、STS 或访问密钥。杭州原生 POP 端点示例为 `sandbox.cn-hangzhou.aliyuncs.com`。

在 preview 中，显式给出的 `api_key` 和 `api_key_team_id` 指定要使用的现有 Team 凭据。请传入该 Team 创建 Key 时保存的明文，并从密钥管理或进程环境读取。现行兼容端点按 Key 的真实归属鉴权，`sb.team_id` 在显式 Key 路径保存调用者声明的 Team。通过 RAM 查询 Key 时，SDK 会校验云端记录的 Team 归属。

未显式传 Key 时，客户端用 RAM 分页查询该 Team 已启用且未过期的 Key。现行 POP 合同只保证创建、导入或重置操作返回明文 `apiKeyValue`。杭州实测也曾从详情读到既有 Key 的明文，其他地域或权限条件下可能只返回掩码。自动复用需要 `sandbox:ListApiKeys` 和 `sandbox:DescribeApiKey`。遇到只有掩码或存在多把可用 Key 的情况，请提供所选 Key 的明文。默认配置只读。显式启用 `create_api_key_if_missing=True`，且确认没有可用 Key 时，客户端才会用 `sandbox:CreateApiKey` 尝试创建长期 Team 凭据。多个进程或不同客户端共用一个 Team 时，预先配置同一把已授权的 Key 可防止它们分别申请。认证被拒后，应处理该 Key 的权限或来源网络配置。

同一个客户端只在内存中保留它自己创建的 Key。后续调用仍按原来的 Team 和 Key ID 核实状态、有效期及可检测的轮换。即使 Team 后来新增其它 Key，也会继续用自己创建的那把，可用同一客户端清理实例。原 Key 已删除、停用、过期或发生可见轮换时，会要求显式提供凭据。重启进程或新建客户端后，要按已有 Key 的方式提供凭据。该 Key 会作为独立云资源持续存在；任务负责人可在无需使用时禁用或删除自己创建的 Key。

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

本分支仍提供 `client.ApiKey` 的显式管理方法。迁移到 `0.0.1` 时移除 preview 的 `sandbox_endpoint`、`api_key`、`api_key_team_id` 和 `create_api_key_if_missing` 配置，改为使用目标 POP 的地域端点和相应 Team 的 RAM 权限。数据调用始终使用实例的 envd 访问令牌；独立业务端口的流量凭据由该端口的认证策略决定。

## 直接调用阿里云 POP API

在两个版本中，下面五类任务都直接使用阿里云原生 API。已有代码若访问表中的 SDK 入口，可改为调用同一行的服务操作。

| 任务 | 旧代码中的独立入口 | 原生 API |
| --- | --- | --- |
| 管理自定义域名和证书 | `CustomDomain.create`、`list`、`get_info`、`update`、`delete` | Sandbox 的 `CreateCustomDomain`、`ListCustomDomains`、`GetCustomDomain`、`UpdateCustomDomain`、`DeleteCustomDomain`。[Sandbox API](https://api.aliyun.com/product/Sandbox) |
| 移动 Team 或管理资源组 | — | 移动 Team 使用 `ChangeResourceGroup`，传入 `resourceType="Team"`、`resourceId`、`newResourceGroupId`。[Sandbox API](https://api.aliyun.com/api/Sandbox/2026-08-20/ChangeResourceGroup) · [资源管理 API](https://api.aliyun.com/product/ResourceManager) |
| 独立管理资源标签 | — | [标签 API](https://api.aliyun.com/product/Tag) |
| 查询指标 | `Metrics.get_info` | [GetMetricData](https://api.aliyun.com/api/Sandbox/2026-08-20/GetMetricData) |
| 查询资源用量 | `ResourceUsage.get_info` | [GetResourceUsage](https://api.aliyun.com/api/Sandbox/2026-08-20/GetResourceUsage) |

资源自己的字段仍按原操作传递。例如，`Team.list(resource_group_id=...)` 按资源组筛选 Team，`Snapshot.create(..., resource_tags=...)` 在创建快照时附带标签，`Quota.get_info(...).usage` 返回所查配额的用量。

## 迁移已有调用

调用 preview 的七个 Sandbox 控制方法时，公开参数使用 `template_id`、`team_id`、`env_vars` 等 Python 拼写。SDK 负责按当前服务编码，例如将 `network.allow_internet_access` 在现行创建请求中写为顶层 `allow_internet_access`，在网络更新体中也使用这个字段名，并把 `state=["running", "paused"]` 编码为现行服务的逗号分隔格式。preview 遇到无法适配的目标参数会在提交请求之前报告。切换到目标服务时，调用者仍传 Python 列表，SDK 将每个状态编码为独立的 POP 查询参数。

两版更新 `network` 均以整个网络组替换，请把要保留的出网列表和规则一并传入。preview 支持按精确域名或 IPv4 地址分组的 HTTP 规则 `transform.headers`（含空映射）。若规则还使用 `tls_skip_verify` 或 `header_value_replacements`，需要目标 POP 接口；preview 会在发出请求前报告这些字段。

目标服务按创建接口记录实例来源。preview 创建的实例属于 E2B 来源，目标 POP 创建的实例属于 POP 来源。在相应 Team 和 RAM 权限范围内，目标的 `list`、`get_info`、`kill` 允许两种来源和旧实例；尚可见的终止记录也可查询。本分支的较早合同对可见且未终止的实例规定，`update`、`pause`、`connect` 只接受明确的 POP 来源。E2B 来源、旧记录缺失来源或来源无法识别时返回 403，已运行的实例也受 `connect` 的这一约束。

迁移已有任务时，请在 preview 中完成旧实例还需执行的操作并转移要保留的数据，再按需通过目标 POP 新建实例。用目标列表开始一次新分页；旧服务的游标只在原列表中续用。只清理自己创建且已确认不再需要的实例或凭据；使用已有 Team Key 的任务结束后请保留该 Key。写操作超时后，先核实资源现状再决定后续操作。

检查依赖返回类型和状态的代码。现行详情将暂停中、已暂停及暂停或恢复失败均映射为 `paused`，目标 POP 分别返回这些状态。
