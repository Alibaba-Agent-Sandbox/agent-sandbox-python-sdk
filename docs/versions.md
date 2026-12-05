# 从 0.0.1-preview 迁移到 0.0.1

此页的逐方法表比较当前 preview 与十二月合同的候选 SDK。直接从 `0.0.1` 分支取得较早实现的读者，可先查看下面的[安装包识别方法](#安装和凭据)和[较早实现的调用差异](#已安装较早的-001-时)。

使用已统一参数的 preview 时，同一段业务代码可以继续调用 `Team.create(name=...)`、`Sandbox.create(team_id=..., template_id=...)` 和 `sb.files.write(path, data)`。两版的 46 个控制方法使用相同的 Python 业务参数、嵌套字段、资源类和结果属性路径。部署应用前需要调整的是 Sandbox 管控凭据、取回实例数据连接的方式，以及应用对服务返回字段、状态和支持选项的假设。

本文对照 preview `5057cc3`（Python 包版本 `0.0.1rc0`）和采用 POP `2026-12-15` 合同的 `0.0.1` 候选源码。两个包版本号都曾用于较早的接口，下文给出了识别方法。阿里云按地域提供托管服务。2026-12-05，在杭州用同一 RAM 身份执行 `Team.list(max_results=1).next_items()` 及其异步写法，preview 两次都读到含一个 `TeamInfo` 的 Python 列表，分页回执为 HTTP 200。候选版两次都抛出 `CloudApiError`，服务回执为 HTTP 400 `InvalidVersion`。下文的正式版控制行为依据十二月合同，杭州尚待该版本的成功回执。[Preview 的逐方法用法与实际输出](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/5057cc3cc0b1b10b65152c7bb6480bc844afc094/docs/preview-methods.md) · [十二月候选源码](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/9aca7a5edf1a69c2f0e54d764f7ce95c61268078)

| 项目 | 已统一结构的 preview | 0.0.1 |
| --- | --- | --- |
| 46 个控制方法，均含同步、异步入口 | 33 项转交现行 POP，7 项 Sandbox 操作使用 Team API Key。5 项 Template 远端操作和 Sandbox 四层端点分配会在本地报告限制。 | 46 项都直接调用 `2026-12-15` POP。 |
| 资源和实例数据 | 9 类资源，两个 Sandbox 入口 `client.Sandbox`、`client.AsyncSandbox`；实例内 25 个方法使用固定的 E2B 2.51.0。 | 相同。数据操作仍须取得同一实例的 envd 令牌、真实版本与可访问路由。 |
| Python 返回 | 只填充现行服务提供且能按目标语义表达的值。云端空回执、服务省略的字段或无法精确换算的实例容量，按下文规则读取。 | 按 POP 的成功信封和对应 HTTP 状态校验；缺少必填业务字段会抛出 `CloudResponseContractError`。 |

按同一业务方法的同步、异步变体合并计数，两版均有 46 个控制方法、25 个实例数据方法和 21 个分页、原生句柄、模板配方及文件辅助方法，共 92 项。构造器和属性另计。

### 直接调用阿里云 POP API

两个 Python 包都将下列任务交给阿里云原生 API。已有资源自身的参数继续保留，例如 `Team.list(resource_group_id=...)`、`Snapshot.create(resource_tags=...)` 和 `Quota.get_info(team_id=...).usage`。[阿里云 Sandbox API 目录](https://api.aliyun.com/product/Sandbox)

| 任务 | 原生操作 |
| --- | --- |
| 自定义域名和证书 | `CreateCustomDomain`、`ListCustomDomains`、`GetCustomDomain`、`UpdateCustomDomain`、`DeleteCustomDomain` |
| 管理资源组或将已有 Team 移入资源组 | 资源组由资源管理服务管理。移动 Team 用 Sandbox 的 `ChangeResourceGroup`，资源类型为 `Team`。 |
| 独立维护资源标签 | `ListTagResources`、`TagResources`、`UntagResources` |
| 监控与资源用量 | `GetMetricData`、`GetResourceUsage` |

## 安装和凭据

两版均支持 Python 3.10+，导入名为 `agent_sandbox_sdk`。在新的虚拟环境中，可从本次对照的固定源码安装十二月候选版，也可安装从该源码构建的 wheel。

```bash
python -m pip install "git+https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git@9aca7a5edf1a69c2f0e54d764f7ce95c61268078"
```

以下检查只读取本机安装包的签名。

```python
from inspect import signature
from agent_sandbox_sdk import AgentSandbox, __version__

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
print(__version__)
print("name" in signature(client.Team.create).parameters)
print("max_results" in signature(client.Team.list).parameters)
```

| 实际安装的源码 | `__version__` | `Team.create` 接受 `name` | `Team.list` 接受 `max_results` |
| --- | --- | --- | --- |
| 本文对照的 preview | `0.0.1rc0` | `True` | `True` |
| 十二月合同候选版 | `0.0.1` | `True` | `True` |
| `0.0.1` 分支较早的实现（`15c5845`） | `0.0.1` | `False`，使用 `team_name` | `False`，使用 `page_size` |
| 统一字段前的 preview | `0.0.1rc0` | `False`，使用 `team_name` | `False`，使用 `page_size` |

两个布尔值都为 `True` 时，可用相同的 Python 代码获取可见的团队。服务端仍需支持所装 SDK 请求的 API 版本。

```python
pages = client.Team.list(max_results=10)
teams = pages.next_items()
print([(t.team_id, t.name) for t in teams])
```

| 用途 | preview | 0.0.1 |
| --- | --- | --- |
| POP 管控 | `endpoint` 为地域 POP 主机名；可以传 `credential`，或使用阿里云 SDK 默认凭据链提供的 RAM 角色、STS、AK/SK。 | 同样使用 `endpoint` 和 `credential`，包括创建、查询、重连和删除实例。调用身份须具备目标 Team 和操作权限。 |
| Sandbox 管控 | 可传 `api_key` 与 `api_key_team_id`。只配置 RAM 时，SDK 可在调用者指定的 Team 查找唯一有效、可读明文的 Key。仅显式开启 `create_api_key_if_missing=True` 时在没有可用 Key 的 Team 签发。自定义控制地址可用 `sandbox_endpoint`。 | 构造器移除 `api_key`、`api_key_team_id`、`create_api_key_if_missing`、`sandbox_endpoint`。切换为该地域的 POP 主机名和获授权 RAM 身份。已有长期 Key 仍可由 `client.ApiKey` 管理；清理前确认其他应用是否在使用。 |
| 实例内命令和文件 | 标准地域返回可信连接信息时，SDK 可从创建或重连回执绑定数据对象。实例令牌从 `sb.result.sandbox.access_token` 读取。 | 同一属性路径。创建/连接合同只提供部分连接信息；绑定数据对象时须有平台确认的 envd 版本和访问地址。 |
| 受保护的业务端口 | 可从 `sb.traffic_access_token` 读取当前实例的业务流量令牌。 | 相同。该令牌、envd 令牌、Team Key 和 RAM 凭据各有自己的用途。 |
| 请求设置 | `request_timeout`、`api_headers` 可在客户端初始化或单次控制调用传入。 | 相同。`request_timeout` 控制 HTTP 调用，Sandbox 的 `timeout` 以秒计量实例生命周期。 |

## Python 字段、单位和返回对象

两版都将所选合同的字段转成 snake_case。`templateId` 写作 `template_id`，`name` 保持 `name`，`teamName` 作为快照或 Key 的归属字段时仍为 `team_name`。自由字典中的环境变量名、元数据键、域名和 HTTP Header 保留用户原始拼写。同步和异步有相同的业务参数和结果字段。

### 嵌套字段、读写方向与单位

| 对象 | 共同写法 | 迁移时可观察的差异 |
| --- | --- | --- |
| Team 与 ApiKey | `result.team.name`、`result.api_key.name`、`result.api_key.team_name`。Key 的来源 VPC 用 `allowed_vpcs`，IP 规则用 `[{"ip_address": ..., "description": ...}]`，明文和掩码分别读 `api_key_value`、`api_key_mask`。 | preview 对现行按 Key ID 的查询核对返回的 Team 与 Key ID；更新、轮换和删除会先执行一次有权限的详情查询。正式版按路径中的 Team 和 Key 鉴权。现行套餐 `eco/std/pro/ent` 缺少与 `economy/default/performance` 的换算依据，preview 对 `qos` 入参报告限制，无法映射的 `team.qos`、`api_key.team_qos` 为 `UNSET`。 |
| Quota | `team_id` 用于单项操作。`quota.tag_value` 是返回的 Team 标签值。`cpu` 用 vCPU，`memory_size` 用 MB，配置中的 `scaling_cpu_per_minute` 以核/分钟计量，使用量中的同名字段表示已消耗且尚未回补的核数，`create_sandbox_concurrency` 指基于快照创建实例。 | preview 按 1024 MB/GB 将可精确表示的值换成现行单位；更新配置须为整数 GB，配对清除可传 `cpu=-1, memory_size=-1`。旧用量 1.5 GB 可精确返回 1536 MB，无法表达的分数不舍入。旧更新回执通常只有 `quota`，此时 `result.usage is UNSET`，可显式查询用量。正式版更新要求同时返回 `quota` 和 `usage`。 |
| Volume | 卷名为 `name`，挂载身份在根字段 `role`、`vpc_config`。VPC 的 `v_switch_ids` 是列表。JuiceFS 用 `juice_fs_volume_config={"name": ..., "base_url": ..., "token": ...}`。Token 仅用于写入。 | preview 创建卷时将挂载身份放进旧服务的 `mountConfig`。更新时现行 API 对这组参数没有等价的独立补丁语义，单独设置其中一个或用 `None` 请求清除会在发出写请求前失败。正式版支持分别省略、更新或显式清除两个字段。 |
| Snapshot | `resource_tags=[{"tag_key": "app", "tag_value": "reports"}]` 用于创建和筛选，读取 `snapshot.resource_tags[i].tag_key`。`snapshot.cpu_count` 与 `snapshot.memory_mb` 保留快照 API 自身的名字。 | preview 在请求中转换现行的 `key/value`，仍由现行服务校验源实例。正式版要求源实例明确属于 POP 来源，允许声明 `client_token` 和以秒计的 `snapshot_retention`；服务合同注明相关后端能力仍需接入。 |
| Sandbox 连接和详情 | 创建、重连都返回实例句柄。`sb.result.sandbox.sandbox_id`、`sb.result.sandbox.template_id` 从同次连接回执读取，详情直接读 `info.cpu`、`info.memory_size`、`info.disk_size`。 | preview 的旧 `templateID` 有时返回 `base` 等模板名，需要管理模板时核实真实目录 ID。实例大小的旧字段以 MiB 表示，新字段要求整数 MB。preview 仅在能精确换算时填写；典型旧值 2048 MiB 无整数 MB 表示，此时 `memory_size is UNSET`，原来的整数可从 `info.extra_fields["memoryMB"]` 读取。正式版直接使用 POP 的 MB。 |
| Sandbox 请求身份与返回身份 | `sb.team_id` 可表示当前句柄进行后续控制操作所用的 Team，`sb.result.sandbox.team_id` 是服务返回的属性。 | 旧 E2B 回执可能缺 `teamID`，则业务属性为 `UNSET`，SDK 继续使用已经绑定的 Team 调用该实例。正式版成功连接要求服务返回匹配的 Team。 |
| TemplateCache、WarmPool | 使用真实 `team_id` 和 `template_id`。缓存读 `result.template_cache.progress`；池配置包含 `capacity_policy.min_ready_sandboxes` 和可选的 `scheduled_policies`。 | 预热池列表是配置摘要；实际就绪数量请读 `WarmPool.get_info(...).warm_pool.ready`。正式版要求列表含续页字段，现行服务末页可能省略。 |

### 分页与编码

所有列表都使用 `max_results`、`next_token`、`next_items()`；异步列表在 `await pages.next_items()` 处读取。当前页的条目、页对象和 HTTP 元数据分别通过返回列表、`pages.last_result` 和 `pages.last_metadata` 读取。

preview 的 Team 和 ApiKey 列表按现行服务的页码翻页，每页 1–100 项，最多读到第 10,000 页。续读时使用同一地域、Team、筛选条件和页大小。正式版使用服务返回的游标。`Team.list` 的每页范围仍为 1–100，`ApiKey.list` 的十二月合同声明 `max_results` 为 int32，缺省 20。切换制品、账号或查询条件后从第一页开始。Sandbox 的 preview 查询把 `state` 数组编码成逗号分隔值，正式版使用多个同名查询参数。标签数组在正式版编码成一个 JSON 查询值。

### HTTP 返回状态与错误处理

两版皆可从 `result.api_metadata.status_code` 和 `result.api_metadata.request_id` 读取真实回执。服务明确支持 JSON null 的字段用 `None` 表示，字段缺失用 `UNSET` 表示。preview 的 `Sandbox.update()` 可收到 HTTP 204 空体，此时返回相同的 `SandboxInfo` 类型，`state` 和 `sandbox_id` 都可能为 `UNSET`。需要最新状态时，单独调用 `sb.get_info()`。`pause()`、`kill()` 返回 `OperationSuccessResult`，缺少的回执码和消息同样保留为空缺。

下列为杭州现行服务上一次实际更新及其 Python 输出。示例使用已创建的实例句柄。

```python
result = sb.update(timeout=420)
print({"response_type": type(result).__name__, "status_code": result.api_metadata.status_code,
       "sandbox_id": result.sandbox_id, "timeout": result.timeout})
```

```text
{'response_type': 'SandboxInfo', 'status_code': 204, 'sandbox_id': UNSET, 'timeout': UNSET}
```

现行服务创建 Volume 和 Snapshot 可返回 HTTP 201 和真实资源 ID，正式版合同为 HTTP 200。预热池删除的 HTTP 202 表示已受理。十二月合同声明了响应头 `Location` 和 `Retry-After`，可从 `result.api_metadata.headers` 读取服务实际给出的值。确认释放时，用原 Team、模板和相同的读取权限查询详情，核实最终返回 HTTP 404 `WarmPoolNotFound`。收到写入回执解析错误时，请优先按 Team、资源 ID、唯一名称或源实例核查，直接重试可能再次创建资源。

### 旧实例如何交接

| 原有实例上的操作 | 正式版合同 |
| --- | --- |
| `Sandbox.get_info/list/kill` | 按 RAM 和 Team 检查可见性及操作权限；终态可见性取决于记录是否保留。 |
| `Sandbox.pause/connect` | 各操作条款允许处理可见的 E2B、旧 Inner 或缺少来源标记的实例。暂停模式及恢复能力另取决于实例和模板。 |
| `Sandbox.update`、以该实例为源的 `Snapshot.create` | 要求服务确认实例由 POP 创建。可见的旧来源或来源未知时，合同规定拒绝；不可见时可返回 404。 |
| `Sandbox.allocate_l4_endpoint` | 实例创建时须具备端口转发入站 VPC 配置，还需分配权限、有效端口和运行状态。实例来源不足以确定可用性。 |

### 创建、更新与重试

preview 用 `template_id` 创建，支持 `timeout`、`env_vars`、`metadata` 和可表达的 `network`。更新现有实例时，一次传 `timeout` 或一组可表达的网络配置。组合更新、`idle_timeout`、`volume_mounts`、`client_token`、显式 IAM、入站/出口 VPC、Layer 挂载、治理标签在对应的 preview 操作中会于请求前报告限制。

两版更新实例的 `network` 都会替换整组网络设置。提交时应带上要保留的现有规则。preview 可更新 `allow_internet_access`、`allow_out`、`deny_out` 和 `rules`，创建时还可设置 `allow_public_traffic`、`mask_request_host`。规则的 `transform` 可传 `headers`。`tls_skip_verify` 和 `header_value_replacements` 需要十二月合同。

正式版创建须在 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 中选择一种来源。同一次 PATCH 可设置时长、空闲计时、网络和挂载。对于 `volume_mounts`，应按原顺序传入全部已有的 `name` 和 `path` 绑定，再在末尾追加要挂载的卷。省略整个字段会保留挂载。向网络规则提供敏感 Header、凭据替换时，返回模型仅公开可读的网络字段。普通用户元数据和环境变量中的键原样保留。正式版只有 Sandbox、Template、Snapshot 的创建声明 `client_token`；合同将 24 小时去重列为服务端条件，同一创建重试须复用原 token 和原参数。

### Template 创建与更新

preview 的五个 Template 远端入口在发送前抛出 `PreviewUnsupportedError`，列表在取第一页时报告。杭州现行原生 POP 可以查询模板，其列表可能同时包含一代和二代模板，筛选与分页语义与十二月合同不同。在 preview 中可使用控制台已就绪模板的 ID 创建实例。本地模板配方可用于生成普通模板的构建输入。正式版可提交创建、列举、获取、更新和删除，读取 `result.template.template_id`。常规模板创建用 `build_config.image` 及可选的 `steps=[{"type": ..., "args": ...}]`；构建网络在创建用 `build_config.vpc_config`，读取或更新用 `build_config.network_config`，单个交换机用 `v_switch_id`。普通模板运行时允许的 VPC 用 `runtime_config.allowed_vpcs`。Layer 模板使用其自身的构建分支，仓库认证凭据和镜像配置按该分支的合同填写。

### 状态与实例数据面

| 现行 Sandbox 详情或列表 | 正式版详情或列表 |
| --- | --- |
| `running` 可表示运行或正在恢复。 | 区分 `running`、`resuming`。 |
| `paused` 可合并暂停中、已暂停、暂停失败及恢复失败。 | 区分 `pausing`、`paused`、`pause_fail`、`resume_fail`。 |
| `snapshotting`、`snapshot_failed` | 保留这两种实例状态。 |
| 终态详情返回 404。preview 的默认列表向现行服务显式请求全部五种可展示状态，可能包含 `terminated`。 | 详情及列表可返回仍保留的 `terminated` 记录。列表传播延迟和权限会影响能否查到刚删除的实例。 |

`sb.is_running()` 查询 envd 的健康状态。`get_info().state` 查询实例生命周期。实际运行命令、文件流和 PTY 还依赖模板、网络及实例令牌。正式版可从已取得的连接结果和平台确认的地址本地绑定数据客户端。

```python
control = client.Sandbox.connect(team_id=team_id, sandbox_id=sandbox_id)
data = client.Sandbox(
    connection=control.result,
    envd_version=confirmed_envd_version,
    envd_url=confirmed_envd_origin,
    envd_direct_url=confirmed_file_origin,
)
result = data.commands.run("printf ready")
print(result.stdout)
```

上例中的三个连接值须来自同一实例。只使用命令或普通文件读写时可省略 `envd_direct_url`；生成供外部调用的文件 URL 时需提供已确认的文件地址。两个版本的 `commands`、`files`、`pty` 及原生句柄都遵循固定 E2B 接口。`files.write(remote_path, "a.txt")` 写入字符串内容。传输本机文件可将 `FileContent.open(local_path)` 打开的文件传给 `files.write`。

### 命令流、文件和终端

切换控制 API 后，命令、文件和 PTY 仍使用 E2B 2.51.0。已有应用需要核实运行位置、实例的 envd 版本和访问方式。下表是杭州真实实例上的表现。[数据方法输入与输出](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/a03ad0f67f86e0216bbfc5306b9ccbccbb7aec0a/docs/data-examples.md) · [工作站命令流问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/30)

| 应用用法 | 两版共用的数据接口与已知条件 |
| --- | --- |
| 在后台命令运行时列出进程，或使用交互式终端 | preview 的同地域客户端完成了二代实例上的命令流和 PTY 场景。在工作站保持后台流打开时，同一客户端的 `commands.list(request_timeout=5)` 超时，另一个进程能列出同一 PID。官方 E2B 客户端也出现同样现象，原因仍待确认。迁移前请从应用实际运行的位置验证长连接。 |
| 判断目录是否刚创建 | 同一路径连续调用两次 `files.make_dir()`，envd `0.5.2` 实际返回 `True, True`，二代 `0.6.1` 返回 `True, False`。应用若只需确认目录存在，可读取 `files.get_info(path).type`。 |
| 在沙箱外使用上传和下载 URL | 在两代受保护实例上，仅访问签名文件 URL 均收到 403。向已核实的同一实例文件地址发送其 envd `X-Access-Token` 后，上传和下载成功。业务端口使用单独的流量令牌。 |
| 使用目录监听选项 | E2B 要求 `include_entry` 至少使用 envd `0.6.3`，`allow_network_mounts` 至少使用 `0.6.4`。上述两代实例只覆盖了低版本拒绝的行为。 |

十二月候选 SDK 的数据示例使用现行服务创建的实例，显式绑定该实例的真实 envd 版本、访问地址和令牌。十二月 POP 的创建或重连返回值能否直接用于完整业务链路，仍需在支持该版本的地域验证。

## 全部控制方法逐项对照

以下逐项给出两版共用的公开字段和结果。正式版参数按路径、query 和 JSON 分组；`*` 表示该根字段必填，组级互斥、条件必填和各字段取值仍以该操作的合同为准。表中两个 POP 端点分别省略前缀 `/pop/2026-08-20` 和 `/pop/2026-12-15`。Sandbox 的现行路由使用 E2B Team Key，其余旧路由使用 RAM。同步返回类型列也适用于对应异步操作，`Sandbox` 和分页器分别换成 `AsyncSandbox` 和 `AsyncCloudPaginator`。每个方法另接收请求级选项 `request_timeout` 和 `api_headers`。

### Team

| 方法 | 两版 Python 参数（正式版位置） | 共同结果类型 | preview 路由及限制 | 0.0.1 路由 |
| --- | --- | --- | --- | --- |
| `create` | JSON `name, description, resource_group_id, qos` | `TeamCreateResult` | `POST /teams`<br>写入旧字段 `teamName`。`qos` 需新服务。 | `POST /teams` |
| `list` | query `name, resource_group_id, max_results, next_token, qos` | `CloudPaginator[TeamInfo, TeamPage]` | `GET /teams`<br>`name` 传旧 `teamName`，旧页码转换为分页器游标。`qos` 筛选需新服务。 | `GET /teams` |
| `delete` | 路径 `team_id*` | `OperationSuccessResult` | `DELETE /teams/{teamID}`<br>删除条件由服务校验，处理统一成功回执。 | `DELETE /teams/{teamId}` |
| `get_info` | 路径 `team_id*` | `TeamGetResult` | `GET /teams/{teamID}`<br>从返回的 `teamName` 获取 `team.name`。 | `GET /teams/{teamId}` |
| `update` | 路径 `team_id*`；JSON `description, name, resource_group_id, qos` | `TeamUpdateResult` | `PUT /teams/{teamID}`<br>`name` 传给旧 `teamName`。`qos` 需新服务。 | `PATCH /teams/{teamId}` |

### ApiKey

| 方法 | 两版 Python 参数（正式版位置） | 共同结果类型 | preview 路由及限制 | 0.0.1 路由 |
| --- | --- | --- | --- | --- |
| `create` | 路径 `team_id*`；JSON `name, expire_time, ip_whitelist, ip_blacklist, allowed_vpcs` | `ApiKeyCreateResult` | `POST /api-keys`<br>`Team` 写入旧请求体，`name` 和 `allowed_vpcs` 转为 `apiKeyName`、`vpcBindings`。妥善保存本次签发的明文。 | `POST /teams/{teamId}/apiKeys` |
| `list` | 路径 `team_id*`；query `name, status, max_results, next_token, resource_group_id, user_id` | `CloudPaginator[ApiKeyInfo, ApiKeyPage]` | `GET /api-keys`<br>以 `teamID` 查询并核对每个条目的 `Team`，使用页码转换的游标。 | `GET /teams/{teamId}/apiKeys` |
| `delete` | 路径 `team_id*, api_key_id*` | `OperationSuccessResult` | `DELETE /api-keys/{apiKeyID}`<br>先核对归属，再删除该 ID。当前服务要求先将活跃 Key 更新为 `inactive`。 | `DELETE /teams/{teamId}/apiKeys/{apiKeyId}` |
| `get_info` | 路径 `team_id*, api_key_id*` | `ApiKeyGetResult` | `GET /api-keys/{apiKeyID}`<br>核对同一次详情响应的 `teamID` 和 `apiKeyID` 后交付结果。 | `GET /teams/{teamId}/apiKeys/{apiKeyId}` |
| `update` | 路径 `team_id*, api_key_id*`；JSON `name, status, expire_time, ip_whitelist, ip_blacklist, allowed_vpcs`；本地选项 `empty_body` | `ApiKeyUpdateResult` | `PUT /api-keys/{apiKeyID}`<br>先查询归属，再向旧 `PUT` 接口提交更新。省略、`None`、[] 和 `empty_body=True` 见下文。 | `PATCH /teams/{teamId}/apiKeys/{apiKeyId}` |
| `reset` | 路径 `team_id*, api_key_id*` | `ApiKeyResetResult` | `PUT /api-keys/{apiKeyID}/reset`<br>先查询归属，再轮换同一 Key。新旧值分别处理。 | `POST /teams/{teamId}/apiKeys/{apiKeyId}/action/reset` |

### Quota

| 方法 | 两版 Python 参数（正式版位置） | 共同结果类型 | preview 路由及限制 | 0.0.1 路由 |
| --- | --- | --- | --- | --- |
| `list` | query `max_results, next_token` | `CloudPaginator[QuotaInfo, QuotaPage]` | `GET /quotas`<br>每个列表条目读 `item.tag_value`，内存按 MB 提供。 | `GET /quotas` |
| `delete` | 路径 `team_id*` | `OperationSuccessResult` | `DELETE /quotas/tag`<br>旧 `query.tagValue` 取 `team_id`。 | `DELETE /teams/{teamId}/quota` |
| `get_info` | 路径 `team_id*` | `QuotaGetResult` | `GET /quotas/tag`<br>旧 `query.tagValue` 取调用者的 `team_id`，按 MB 读取 `quota` 和 `usage`。 | `GET /teams/{teamId}/quota` |
| `update` | 路径 `team_id*`；JSON `cpu, memory_size, instance_count, scaling_cpu_per_minute, create_snapshot_concurrency, pause_concurrency, resume_concurrency, create_sandbox_concurrency` | `QuotaUpdateResult` | `PUT /quotas/tag`<br>旧 `JSON`.`tagValue` 取 `team_id`。仅接受可精确表示的内存配置，旧回执可缺 `usage`。 | `PUT /teams/{teamId}/quota` |

### Sandbox

| 方法 | 两版 Python 参数（正式版位置） | 共同结果类型 | preview 路由及限制 | 0.0.1 路由 |
| --- | --- | --- | --- | --- |
| `create` | 路径 `team_id*`；JSON `client_token, template_id, template_name, snapshot_id, snapshot_name, timeout, on_timeout, auto_resume, idle_timeout, paused_retention, metadata, env_vars, resource_tags, network, iam, ingress_vpc_config, egress_vpc_config, volume_mounts, sandbox_id, layer_template_mounts` | `Sandbox` | `POST /sandboxes`<br>需 `template_id`；支持 `timeout`、`env_vars`、`metadata` 和可表达的 `network`。返回 `Sandbox`。 | `POST /teams/{teamId}/sandboxes` |
| `list` | 路径 `team_id*`；query `next_token, template_id, max_results, state, resource_tags` | `CloudPaginator[SandboxInfo, SandboxPage]` | `GET /v2/sandboxes`<br>支持 `next_token`、`max_results` 和五个可展示 `state`。无法按 `template_id` 或 `resource_tags` 可靠筛选。 | `GET /teams/{teamId}/sandboxes` |
| `get_info` | 路径 `team_id*, sandbox_id*` | `SandboxInfo` | `GET /sandboxes/{sandboxID}`<br>仅提供现行服务可观察的状态和资源字段；终态详情可返回 404。 | `GET /teams/{teamId}/sandboxes/{sandboxId}` |
| `kill` | 路径 `team_id*, sandbox_id*` | `OperationSuccessResult` | `DELETE /sandboxes/{sandboxID}`<br>204 空体映射到成功回执。 | `DELETE /teams/{teamId}/sandboxes/{sandboxId}` |
| `update` | 路径 `team_id*, sandbox_id*`；JSON `timeout, idle_timeout, network, volume_mounts` | `SandboxInfo` | `POST /sandboxes/{sandboxID}/timeout` 或 `PUT /sandboxes/{sandboxID}/network`<br>一次传 `timeout` 或一组受支持的 `network`。204 空体返回字段缺省的 `SandboxInfo`。 | `PATCH /teams/{teamId}/sandboxes/{sandboxId}` |
| `pause` | 路径 `team_id*, sandbox_id*`；JSON `memory` | `OperationSuccessResult` | `POST /sandboxes/{sandboxID}/pause`<br>`memory` 可省略或为 `True`。仅文件系统暂停会在请求前拒绝。 | `POST /teams/{teamId}/sandboxes/{sandboxId}/action/pause` |
| `connect` | 路径 `team_id*, sandbox_id*`；JSON `timeout, memory` | `Sandbox` | `POST /sandboxes/{sandboxID}/connect`<br>按 `Team`/实例绑定，`memory` 可省略或为 `True`；省略 `timeout` 使用 300 秒。 | `POST /teams/{teamId}/sandboxes/{sandboxId}/action/connect` |
| `allocate_l4_endpoint` | 路径 `team_id*, sandbox_id*`；JSON `internal_port*, protocol` | `L4EndpointInfo` | —<br>本地抛 `PreviewUnsupportedError`。 | `POST /teams/{teamId}/sandboxes/{sandboxId}/action/allocateL4Endpoint` |

### Template

| 方法 | 两版 Python 参数（正式版位置） | 共同结果类型 | preview 路由及限制 | 0.0.1 路由 |
| --- | --- | --- | --- | --- |
| `create` | 路径 `team_id*`；JSON `client_token, name*, runtime_config, build_config*, resource_tags, template_type, qos` | `TemplateCreateResult` | —<br>本地抛 `PreviewUnsupportedError`。 | `POST /teams/{teamId}/templates` |
| `list` | 路径 `team_id*`；query `max_results, next_token, resource_tags` | `CloudPaginator[TemplateInfo, TemplatePage]` | —<br>取第一页时抛 `PreviewUnsupportedError`。 | `GET /teams/{teamId}/templates` |
| `delete` | 路径 `team_id*, template_id*` | `OperationSuccessResult` | —<br>本地抛 `PreviewUnsupportedError`。 | `DELETE /teams/{teamId}/templates/{templateId}` |
| `get_info` | 路径 `team_id*, template_id*` | `TemplateGetResult` | —<br>本地抛 `PreviewUnsupportedError`。 | `GET /teams/{teamId}/templates/{templateId}` |
| `update` | 路径 `team_id*, template_id*`；JSON `runtime_config, build_config, qos` | `TemplateUpdateResult` | —<br>本地抛 `PreviewUnsupportedError`。 | `PATCH /teams/{teamId}/templates/{templateId}` |

### Snapshot

| 方法 | 两版 Python 参数（正式版位置） | 共同结果类型 | preview 路由及限制 | 0.0.1 路由 |
| --- | --- | --- | --- | --- |
| `create` | 路径 `team_id*`；JSON `client_token, sandbox_id*, snapshot_retention, name, resource_tags` | `SnapshotCreateResult` | `POST /snapshots`<br>`Team` 写入旧请求体；支持现行授权源和 `tag_key`/`tag_value`。`client_token`、`snapshot_retention` 会在发送前拒绝；可返回 201。 | `POST /teams/{teamId}/snapshots` |
| `list` | 路径 `team_id*`；query `sandbox_id, name, resource_group_id, max_results, next_token, resource_tags` | `CloudPaginator[SnapshotInfo, SnapshotPage]` | `GET /snapshots`<br>`Team` 进入 `query`；逐个标签转换后编码为单个筛选值。 | `GET /teams/{teamId}/snapshots` |
| `delete` | 路径 `team_id*, snapshot_id*` | `OperationSuccessResult` | `DELETE /snapshots/{snapshotID}`<br>`Team` 进入 `query`，删除服务校验归属及快照状态。 | `DELETE /teams/{teamId}/snapshots/{snapshotId}` |
| `get_info` | 路径 `team_id*, snapshot_id*` | `SnapshotGetResult` | `GET /snapshots/{snapshotID}`<br>以 `Team` 和快照 ID 定位，保留真实服务错误。 | `GET /teams/{teamId}/snapshots/{snapshotId}` |

### Volume

| 方法 | 两版 Python 参数（正式版位置） | 共同结果类型 | preview 路由及限制 | 0.0.1 路由 |
| --- | --- | --- | --- | --- |
| `create` | 路径 `team_id*`；JSON `name*, oss_volume_config, role, vpc_config, agentic_bucket_volume_config, juice_fs_volume_config, agentic_fs_volume_config` | `VolumeCreateResult` | `POST /volumes`<br>`Team` 和私有卷名在请求体，角色/VPC 映射到 `mountConfig`；可返回 `HTTP` 201。 | `POST /teams/{teamId}/volumes` |
| `list` | 路径 `team_id*`；query `name, status, resource_group_id, user_id, max_results, next_token, storage_class` | `CloudPaginator[VolumeInfo, VolumePage]` | `GET /volumes`<br>`Team` 和私有卷名通过 `query` 筛选，返回项可直接读 `name`。 | `GET /teams/{teamId}/volumes` |
| `delete` | 路径 `team_id*, volume_id*` | `OperationSuccessResult` | `DELETE /volumes/{volumeID}`<br>`Team` 通过 `query` 指定。 | `DELETE /teams/{teamId}/volumes/{volumeId}` |
| `get_info` | 路径 `team_id*, volume_id*` | `VolumeGetResult` | `GET /volumes/{volumeID}`<br>`Team` 通过 `query` 与 `volumeID` 一同定位。配置中只公开可读字段。 | `GET /teams/{teamId}/volumes/{volumeId}` |
| `update` | 路径 `team_id*, volume_id*`；JSON `oss_volume_config, role, vpc_config, agentic_bucket_volume_config, juice_fs_volume_config, agentic_fs_volume_config` | `VolumeUpdateResult` | `PUT /volumes/{volumeID}`<br>`Team` 进入 `query`，旧更新走 `PUT`；仅提交一个挂载设置或显式清除受限。 | `PATCH /teams/{teamId}/volumes/{volumeId}` |

### TemplateCache

| 方法 | 两版 Python 参数（正式版位置） | 共同结果类型 | preview 路由及限制 | 0.0.1 路由 |
| --- | --- | --- | --- | --- |
| `create` | 路径 `team_id*`；JSON `template_id*` | `TemplateCacheCreateResult` | `POST /template-caches`<br>`Team` 与模板均在 `JSON` 中。 | `POST /teams/{teamId}/templateCaches` |
| `list` | 路径 `team_id*`；query `template_id, status, max_results, next_token` | `CloudPaginator[TemplateCacheInfo, TemplateCachePage]` | `GET /template-caches`<br>旧 `query.teamID` 限定 `Team`。 | `GET /teams/{teamId}/templateCaches` |
| `delete` | 路径 `template_id*, team_id*` | `OperationSuccessResult` | `DELETE /template-caches/{templateID}`<br>`Team` 通过 `query` 指定，模板 ID 在路径中。 | `DELETE /teams/{teamId}/templateCaches/{templateId}` |
| `get_info` | 路径 `template_id*, team_id*` | `TemplateCacheGetResult` | `GET /template-caches/{templateID}`<br>`Team` 通过 `query` 指定，模板 ID 在路径中。 | `GET /teams/{teamId}/templateCaches/{templateId}` |

### WarmPool

| 方法 | 两版 Python 参数（正式版位置） | 共同结果类型 | preview 路由及限制 | 0.0.1 路由 |
| --- | --- | --- | --- | --- |
| `create` | 路径 `team_id*`；JSON `template_id*, capacity_policy*` | `WarmPoolCreateResult` | `POST /teams/{teamID}/warmPools`<br>`Team` 在路径，模板和容量策略在 `JSON` 中。 | `POST /teams/{teamId}/warmPools` |
| `list` | 路径 `team_id*`；query `max_results, next_token` | `CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]` | `GET /teams/{teamID}/warmPools`<br>两版都读配置摘要，末页的 `next_token` 在 `preview` 可缺省。 | `GET /teams/{teamId}/warmPools` |
| `delete` | 路径 `team_id*, template_id*` | `OperationSuccessResult` | `DELETE /teams/{teamID}/warmPools/{templateID}`<br>`HTTP` 202 表示删除已受理。 | `DELETE /teams/{teamId}/warmPools/{templateId}` |
| `get_info` | 路径 `team_id*, template_id*` | `WarmPoolGetResult` | `GET /teams/{teamID}/warmPools/{templateID}`<br>详情中 `ready`、`preparing`、`releasing` 的 0 表示数量为零。这三个计数、`capacity_observed_time` 和 `current_error` 均可返回 `None`（服务传 null）或 `UNSET`（服务省略）。 | `GET /teams/{teamId}/warmPools/{templateId}` |
| `update` | 路径 `team_id*, template_id*`；JSON `capacity_policy*` | `WarmPoolUpdateResult` | `PUT /teams/{teamID}/warmPools/{templateID}`<br>容量策略随 `PUT` 提交；实际就绪数需读详情。 | `PUT /teams/{teamId}/warmPools/{templateId}` |

### ApiKey 来源限制的四种提交方式

在同一个 Team 内，`ApiKey.update(api_key_id, team_id=...)` 未提供业务字段时不发送 JSON 实体；`empty_body=True` 会发送空对象，按服务条款清空全部来源限制。`allowed_vpcs=None` 或省略该字段时保留原 VPC 限制，`allowed_vpcs=[]` 则清空；非空列表替换原值。只更新 VPC 时保留 IP 限制。更新一侧非 null 的 IP 名单时，省略或置为 null 的另一侧被清空。两侧均省略或为 null 时保留；两侧均为非空数组时请求被拒绝。删除、轮换或更新一把 Key 前，preview 还需要当前身份具备详情查询权限。

### 识别保留旧字段名的早期 preview

若本机检查仍显示 `team_name` 或 `page_size`，说明安装的是字段统一之前的制品。早期制品的 46 个方法中，有 19 个与新接口的顶层参数名集合不同。下列是旧代码中常见的检索项；完成替换后，按上述两版共同的公开签名调用。

| 旧代码中的位置 | 统一后的调用 |
| --- | --- |
| `Team.create/update/list(team_name=...)`、`result.team.team_name` | 调用改用 `name`，读取 `result.team.name` 或列表项的 `.name`。关联资源自己的 `team_name` 保持原义。 |
| Team、ApiKey 列表的 `page_number/page_size` | 从 `max_results` 开始读取，获取 `pages.next_token`。切换版本时重新取第一页。 |
| Key 的 `api_key_name/vpc_bindings`，按 ID 的单项操作 | 改为 `name/allowed_vpcs`，显式传 `team_id`。余下有效配置用 `result.api_key` 读取。 |
| `Quota.update(tag_value=..., cpu_cores=..., memory_gb=...)` | 改成 `team_id/cpu/memory_size`；在业务代码中将 GB 精确换算成 MB。响应内的标签值仍用 `quota.tag_value`。 |
| 卷的 `volume_name` 和 `mount_config`、JuiceFS 的 `volume_name` | 根参数用 `name/role/vpc_config`，JuiceFS 后端卷用 `juice_fs_volume_config.name`。 |
| Snapshot 标签子项的 `key/value` | 用 `tag_key/tag_value`。 |
| 旧连接对象 `CurrentSandboxConnection` 及扁平的 `sb.result.envd_access_token` | 使用创建或重连产生的 `SandboxConnectionResult` 和 `sb.result.sandbox.access_token`；公开模型不再提供旧扁平入口。 |

## 已安装较早的 0.0.1 时

较早实现（源码 `15c5845`）的 33 个控制操作对接现行 POP，另有 13 个 Template/Sandbox 操作采用较早的 Team 路径合同。它和当前 preview 的 46 个控制方法中，有 19 个方法的顶层业务参数名集合不同。上文的逐方法表适用于十二月候选。下列差别可用于核查既有代码和实例交接。

| 用途 | 较早的 `0.0.1` 实现 | 当前 preview → 十二月候选 |
| --- | --- | --- |
| 设置 Team 的名称和分页 | `Team.create(team_name=...)`，`Team.list(page_size=10)`。 | 两版均写 `Team.create(name=...)`、`Team.list(max_results=10)`。 |
| 删除已有的 Team Key | `ApiKey.delete(api_key_id)` 返回 `ApiKeyDeleteResult`。 | 两版均写 `ApiKey.delete(api_key_id, team_id=team_id)`，返回 `OperationSuccessResult`。 |
| 暂停或重新连接 preview 创建的实例 | 较早的目标合同要求该实例为 POP 来源。 | 十二月合同允许对有权访问的旧来源实例执行 `pause` 或 `connect`。更新和从实例创建快照仍要求 POP 来源。 |
| 创建、获取数据句柄 | 创建 Sandbox 的请求没有 `client_token`。成功回执使用 `SandboxConnectionResult`。 | 两版签名都包含 `client_token`。preview 无法传递这个幂等字段，显式传入会在请求前拒绝。取得新实例的数据句柄时应复用同一创建或连接回执，并按上文核实 envd 信息。 |

## 切换时核对实际业务

1. 用新版源码或 wheel 建立新的 Python 环境。以要迁移的 RAM 身份调用 `Team.list(max_results=1).next_items()`，确认地域接受 `2026-12-15`；`InvalidVersion` 表示本次请求未进入该版本的业务处理。
2. 使用真实 Team 和已就绪的模板测试创建、连接、更新和删除。应用若依赖 `state`、`memory_size` 或用量，需处理 `UNSET`，并核实目标服务的计量单位和旧来源实例限制。
3. 为同一实例确认 envd 版本、路由及令牌，再运行应用需要的命令、文件读写或 PTY。用新分页器续读列表；核对自己创建的临时资源已经释放。
