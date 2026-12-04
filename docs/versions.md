# 从 0.0.1-preview 迁移到 0.0.1

两版均要求 Python 3.10+，导入名均为 `agent_sandbox_sdk`。本文对照 preview 安装包 `0.0.1rc0`（源码 `6afa95a`）与采用 POP API `2026-12-15` 的 `0.0.1` 实现（源码 `acecb7d`）。新版的全部云资源，包括 Team、Quota 和 Volume，都使用新 POP 版本。请确认阿里云在所选地域已提供该版本。[Preview 源码](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/6afa95aca7795403df6392fc3550a465f6c0d0ba) · [0.0.1 源码](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/acecb7de119f88abafa2693e239fcbac1c4b27aa)

| 需要迁移的部分 | preview | 0.0.1 |
| --- | --- | --- |
| 控制入口 | 46 个同步操作及对应异步入口。7 个 Sandbox 操作适配现行 E2B 网关，33 个操作使用原生 POP；5 个 Template 操作和 Sandbox 四层端点在发请求前拒绝。 | 合同共 57 项，其中 51 项通过 10 组资源公开，同步和异步使用相同的业务字段。原有 46 个入口在目标版均有对应项，新增 5 个 CustomDomain 入口。6 项保留给直接使用 POP 的调用方。 |
| 实例操作 | `Sandbox`、`AsyncSandbox`，使用固定的 E2B 2.51.0。标准云入口在条件满足时可直接绑定 envd。 | 两个实例类型、25 个实例数据方法及其原生子对象继续可用。来自目标控制服务的连接结果需要补同一实例经核实的 envd 版本和路由。 |
| 辅助方法 | 除 21 个共有的进程/流/分页/配方/文件工具，还有 `CurrentSandboxConnection.from_response`。 | 21 个共有工具。手工绑定使用目标创建/连接结果。在编辑器内搜索旧连接导入和类型标注并替换。 |

按同步与异步算同一项，不将资源构造器和属性另计，preview 是 46 + 25 + 22 = 93 个条目，目标版是 51 + 25 + 21 = 97 个条目。这里计数的是公开入口，云端服务需按目标账号、地域和模板分别提供对应能力。

### 自定义域名、资源治理和监控

| 任务 | preview 的调用入口 | 0.0.1 的调用入口 |
| --- | --- | --- |
| 管理自定义域名和证书 | 原生 POP | `client.CustomDomain` 和 `client.AsyncCustomDomain` 的 [create、list、get_info、update、delete](#customdomain) |
| 将资源移入资源组 | 原生 POP `ChangeResourceGroup`，移动 Team 时传 `resourceType="Team"` | 原生 POP `ChangeResourceGroup` |
| 独立查询、添加、移除资源标签 | 原生 POP | 原生 POP `ListTagResources`、`TagResources`、`UntagResources` |
| 查询指标 | 原生 POP | 原生 POP `GetMetricData` |
| 查询资源用量 | 原生 POP | 原生 POP `GetResourceUsage` |

资源自身声明的字段仍可在相应方法中使用。例如，两版的 `client.Team.list(resource_group_id=...)` 都能按资源组筛选团队，`client.Snapshot.create(..., resource_tags=...)` 都能在创建时附带标签。单个团队的配额用量可从 `client.Quota.get_info(...).usage` 读取，两个版本的查询参数见 [Quota 对照](#quota)。

## 安装和凭据

在新的 Python 虚拟环境中安装本文对照的固定提交，保留原环境处理仍依赖 preview 的任务。

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "git+https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git@acecb7de119f88abafa2693e239fcbac1c4b27aa"
python - <<'PY'
from inspect import signature
from agent_sandbox_sdk import AgentSandbox, __version__

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
print(__version__, "name" in signature(client.Team.create).parameters)
PY
```

这项本机检查会打印 `0.0.1 True`。`True` 表示 `Team.create` 接受新版合同的 `name` 参数。已有从同一提交构建的 wheel 时，也可将文件路径传给 `python -m pip install`。

| 配置 / 令牌 | preview 的来源与用途 | 0.0.1 的处理 |
| --- | --- | --- |
| `endpoint`、`credential` | 原生 POP 操作使用地域 POP 主机名和官方 RAM 凭据链（如角色、STS 或 AK/SK）。 | 全部 51 项控制操作使用部署了 `2026-12-15` 的 POP 主机名和授权 RAM 身份。云端依然逐操作校验账号、Team 和资源权限。 |
| `sandbox_endpoint` | 自定义现行 E2B 控制地址。标准地域 POP 主机名可推导兼容地址。 | 从构造参数移除，原 E2B 控制 URL 不能作为新 POP 端点。 |
| `api_key`、`api_key_team_id` | 可显式提供与 Team 匹配的长期 Key，通过 E2B 控制路由管理实例。 | 从构造参数移除。需为调用者准备拥有目标 Team 权限的 RAM 身份。 |
| `create_api_key_if_missing` | 未显式配置 Key 时，可用 RAM 查找 Team 唯一有效可读的 Key。空 Team 仅在显式开启时创建。 | 移除此选项。普通 Sandbox 管控直接签名；显式 `client.ApiKey` 管理仍可按需调用。升级过程不修改已有 Key，处置长期 Key 前请核对其他使用者。 |
| envd 实例令牌 | 现行连接结果 `envd_access_token` 用于 `commands/files/pty`。 | 目标连接返回 `sb.result.sandbox.access_token`。实例归属、版本与可信路由都满足后，数据客户端才使用该令牌。 |
| 业务端口令牌 | 受保护端口使用独立的 `traffic_access_token`。 | 来源为目标连接的 `trafficAccessToken`，权限和路由与 envd、RAM、Team Key 分开。 |
| 请求级设置 | `request_timeout`、`api_headers` 作用于控制面；E2B 各方法另有各自的超时。 | 同样可在客户端和单次调用设置。`request_timeout` 为 HTTP 请求超时；创建/更新/连接的 `timeout` 是 Sandbox 生命周期秒数。 |

preview 进程的显式凭据初始化如下。

```python
import os
from agent_sandbox_sdk import AgentSandbox

before = AgentSandbox(
    endpoint=os.environ["SANDBOX_POP_ENDPOINT"],
    api_key=os.environ["SANDBOX_API_KEY"],
    api_key_team_id=os.environ["SANDBOX_TEAM_ID"],
)
```

新的 `0.0.1` 环境独立初始化 RAM 客户端。

```python
import os
from agent_sandbox_sdk import AgentSandbox

after = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
pages = after.Team.list(max_results=10)
items = pages.next_items()
print([(item.team_id, item.name) for item in items])
```

杭州 2026-12-04 使用同一 RAM 身份时，旧版本列表可读；目标 `after.Team.list(max_results=1).next_items()` 返回的 `(type(exc).__name__, exc.status_code, exc.code)` 实际为 `('CloudApiError', 400, 'InvalidVersion')`。如果收到 `InvalidVersion`，先确认该地域何时提供目标版本。在云端接受目标请求前，继续使用原环境和旧服务完成已有任务。

## Python 字段、单位和返回对象

新合同的公开字段优先。旧版 `teamName` 生成 `team_name`，新版同一创建入参改成 `name`，因此迁移到 `Team.create(name=...)`。关联对象上的 `teamName`（例如 Snapshot 或 ApiKey 的所属 Team 名）依原名继续为 `team_name`。下文表中的改名均局限于指定操作和结构。

| 对象 | 需要改写的输入与单位 | 需要改写的结果处理 |
| --- | --- | --- |
| Team | 创建/筛选/更新的 `team_name → name`、`plan → qos`。新 `qos` 仅取 `economy`、`default`、`performance`。部署时按选定的新服务等级设置，旧值不能照搬。 | `result.team.team_name → result.team.name`、`.plan → .qos`。列表项直接读 `item.name`。删除返回统一的 `OperationSuccessResult`。 |
| ApiKey | 各操作的 `team_id` 都成为必填路径段。创建、更新、筛选的 `api_key_name → name`，来源 VPC 的 `vpc_bindings → allowed_vpcs`。`ip_whitelist`、`ip_blacklist` 各含 `ip_address` 和可选 `description`。 | 业务对象仍从 `result.api_key` 读取。`.api_key_name → .name`、`.team_plan → .team_qos`、`.vpc_bindings → .allowed_vpcs`。名单在 `result.api_key.ip_whitelist/ip_blacklist`，原先的根名单不再是目标字段。仅安全持有返回的明文。 |
| Quota | 指定 Team 的读/改/删用路径 `team_id` 替代 `tag_value`。`cpu_cores → cpu`（vCPU，配置按整核）、`memory_gb → memory_size`（MB）、`scaling_cpu_cores_per_minute → scaling_cpu_per_minute`、`create_sandbox_with_snapshot_concurrency → create_sandbox_concurrency`。请按目标额度重新表达内存和并发维度，旧 GB 数字直接传会缩小配额。`instance_count` 和其余三个并发名保留。 | `result.quota`、`result.usage` 及 `list` 的配额条目改读新字段；`quota.tag_value` 仍是响应字段。单项更新返回 `quota` 和 `usage`。清除成对 CPU/内存配置时同传 `cpu=-1, memory_size=-1`。 |
| Volume | `volume_name → name`，挂载配置 `mount_config.role/vpc_config → role/vpc_config` 两个根字段。创建时从 `oss_volume_config`、`agentic_bucket_volume_config`、`agentic_fs_volume_config`、`juice_fs_volume_config` 四择一。选项须与存储类型匹配。更新仅适用于 `AVAILABLE` 或 `ERROR`；省略保留，显式 `role=None` 或 `vpc_config=None` 清除相应配置，显式对象整组替换。 | `result.volume.volume_name → result.volume.name`，挂载角色和 VPC 直接从卷对象读。目标卷模型不声明 `user_id`；列表查询仍有 `user_id` 过滤。 |
| Snapshot | 创建新增 `client_token` 和 `snapshot_retention`（秒，实际保留功能需服务端支持）。源实例须由新 POP 入口创建。四个操作的 Team 都在路径；资源列表仍可按源实例、名称、资源组、资源标签筛选。 | 详情/创建使用 `result.snapshot`，目标响应根不再含旧 `success`、`http_status_code`。列表仅声明 `snapshots`、`next_token`、`max_results`，读取 HTTP 状态和请求 ID 用分页器的 `last_metadata`。 |
| TemplateCache、WarmPool | 缓存和池都以 `team_id`、`template_id` 确认归属。新缓存列表的 Team 在路径；创建/更新池继续使用 `capacity_policy.min_ready_sandboxes` 及可选 `scheduled_policies`。 | 缓存读 `result.template_cache`，池读 `result.warm_pool`。池的列表项仅有配置、删除状态等摘要；就绪数、准备中数量、错误等从详情读。删除池返回 HTTP 202，按 `Retry-After` 等待后在同 Team 查询；服务记录的 `404 WarmPoolNotFound` 表示清理完成。 |
| CustomDomain | preview 通过原生阿里云 SDK 使用，此版提供 `create/list/get_info/update/delete`；路径字段为 `domain`。写入或替换证书时同时提交 JSON 中的 PEM 证书和匹配的 RSA 私钥，可显式从本地路径或 Base64 转换。 | 详情/创建/更新读 `result.custom_domain.domain`、`cert_config`、`tls_config` 等。私钥为写入凭据。域名解析、证书链及数据面的 TLS 仍需按部署配置。 |

```python
# 两个独立版本环境中的同一项团队操作
old = before.Team.create(team_name="preview-reports")
print(old.team.team_name)

new = after.Team.create(name="target-reports")
print(new.team.name)
# 创建持久 Team 会产生真实资源。用 result.team.team_id 识别、管理自己创建的 Team。
```

### 嵌套字段、读写方向与单位

表中的 Python 字段是对应父对象下的相对路径。preview 的 Template 云操作、Sandbox 的 IAM 和挂载等会在提交前拒绝；这类旧字段是已声明的参数，已有本地配置可以迁移，并无相应的 preview 云结果可复制。

| 对象 / 操作 | preview 中实际可读或可写的值 | 迁移到 0.0.1 |
| --- | --- | --- |
| Sandbox 详情、列表的规格 | `CurrentSandboxInfo` 公开 `sandbox_id/state/template_id/started_at/end_at/envd_version/metadata`，其余响应字段保留原始 wire 键在 `extra_fields`。没有标准化的 CPU、内存、磁盘属性。 | `SandboxInfo.cpu` 是实例实际 vCPU 数，可为小数。`memory_size`、`disk_size` 都是 **MB 整数**。历史实例缺失时为 `UNSET`。`team_id/state/on_timeout/auto_resume` 随实例身份返回；详情和列表均没有 `envd_version`。`metadata` 省略时为 `UNSET`；在旧版详情它还可能是显式 `None`。不要由模板默认规格或实例健康状态代填。 |
| Sandbox 连接与分页 | `sb.result` 为 `CurrentSandboxConnection`，直接读 `.sandbox_id/.domain/.envd_version/.envd_access_token`；列表实体是数组，续页取响应头 `x-next-token`。 | `sb.result.sandbox.sandbox_id/domain/access_token` 位于连接信封内，同时带可选 `traffic_access_token`。`sb.sandbox_id` 仍可直接读。列表取 JSON `sandboxes/maxResults/nextToken`，SDK 分页器负责续页。 |
| Sandbox 出站网络 | `network.rules[host][0].transform.headers` 可传整组 Header。创建的 `network.allow_internet_access` 转为旧请求的顶层开关；更新仅能选网络一组。preview 会拒绝 `tls_skip_verify`、`header_value_replacements`。 | 创建和更新均可提交 `rules[host][0].transform`，额外支持 `tls_skip_verify`、`header_value_replacements=[{"placeholder": ..., "value": ...}]`。使用跳过 TLS 校验的选项要按合同指明 HTTPS 目标端口。读取的 `sandbox.network` 只列 `allow_public_traffic/mask_request_host/allow_internet_access/allow_out/deny_out`；写入的替换内容、秘密及完整规则无对应读属性。 |
| Sandbox IAM / VPC / 挂载 | preview 不能以 `metadata` 保留键或 `@fc.sandbox.identity` 网络规则携带平台身份，亦不提交 `iam`、端口转发 VPC、卷或 Layer 挂载。 | `iam.managed_identity.name` 必填，可配置 `session_policy/role_domains/fail_strategy/oauth`；OAuth 的 `m2m/user_federation` 分支包含对应 provider 配置。此身份在创建时设置。`ingress_vpc_config` 用于端口转发、`egress_vpc_config` 用于出口，使用 `vpc_id/security_group_id/v_switch_ids`。`volume_mounts=[{"name": ..., "path": ...}]` 使用卷名和实例内路径；`layer_template_mounts=[{"mount_dir": ..., "layer_templates": [{"layer_template_id": ...}]}]` 使用 Layer 模板 ID。这些写入结构没有逐项出现在 Sandbox 详情中。 |
| 治理标签与用户 metadata | preview 的 Snapshot 创建/列表筛选接收 `resource_tags=[{"key": ..., "value": ...}]`，返回的 Snapshot 标签已是 `tag_key/tag_value`。模板的旧预留输入也使用 `key/value`；Sandbox preview 不能按治理标签创建/过滤。 | 写入或筛选 Snapshot、Template、Sandbox 均使用 `[{"tag_key": "app", "tag_value": "reports"}]`，wire 为 `tagKey/tagValue`。Sandbox 的标签对象要求两个字段同时提供。Template 和 Snapshot 列表筛选的两个子字段在 schema 中均可省略。这三个列表都把整组标签编码成单个 JSON query 值。收到的条目读 `.tag_key/.tag_value`。`metadata`、`env_vars` 仍是用户自定义的字符串字典，里面的键保持原样。 |
| 普通 Template 构建 / 镜像仓库 | 旧预留构建配置有 `acr_instance_id` 和 `registry_config.network_config`，旧步骤类型曾列出 `force`。本地配方可组成 `type/args`。 | 服务根据 `build_config.image` 解析 ACR，移除 `acr_instance_id`。创建时将构建网络放到 `build_config.vpc_config`；更新/读回则为 `build_config.network_config`。这处网络使用单个 `v_switch_id`。普通模板写入的 `registry_config` 可含 `auth_config.user_name/password`、`cert_config.insecure`；读对象没有 `registry_config`。步骤只接收 `type/args`，`os_type` 仅在创建时设定。 |
| Template 运行时 / Layer | 普通模板旧预留 `runtime_config.ingress_vpc_bindings`；Layer 曾有同名的运行时输入，以及 `build_config.acr_instance_id`。 | 普通模板改用 `runtime_config.allowed_vpcs`，出口 VPC 仍在 `egress_vpc_config`。创建和更新时提供的 `cpu` 数值须为正整数核数，`memory_size/disk_size` 单位均为 MB。普通模板更新可用 `runtime_config={"egress_vpc_config": None}` 清除出口 VPC 配置覆盖。Layer 只提供 `image`、`registry_config.auth_config`、`vpc_config` 三类构建输入。Layer 的镜像仓库认证可省略或用空字典，提供凭据时须同时传 `user_name` 和 `password`。 |
| Volume 挂载身份 / 存储类型 | `mount_config.role/vpc_config` 位于嵌套对象中。OSS、Agentic Bucket、AgenticFS 模型虽列字段，是否必填部分依服务。 | `role` 和 `vpc_config` 提到卷根，`vpc_config.v_switch_ids` 是列表。OSS 供应配置须有 `bucket_name/endpoint`；Agentic Bucket 还须有 `agentic_bucket`。两种的 `bucket_path`、`read_only` 保留。AgenticFS 的写入对象含必需 `server_addr` 及可选 `user_id/group_id`；详情另可读 `agentic_space_id/access_point_id/file_system_id`，这些原有读侧字段依旧不是写参数。 |
| Volume 的 JuiceFS 凭证 | `juice_fs_volume_config.volume_name` 标识 JuiceFS 卷，预览版的输入和输出模型都声明 `token`。字段声明不保证服务会返回凭据。 | 改为 `juice_fs_volume_config.name`。提交这个配置时 `name/base_url/token` 必填，`remote_dir/args` 可省。`token` 只写，返回对象只可读取 `name/base_url/remote_dir/args`。更新存储对象时从调用方凭据来源准备 token，不能把查询返回值直接序列化后写回。 |
| Quota 已占用量与限制 | 配置的 `quota.cpu_cores/memory_gb` 是整数；用量的 `usage.cpu_cores/memory_gb` 可含小数，内存单位为 GB；preview 更新的并发参数可以显式传 `None` 保留。 | 上限 `quota.cpu` 按整核配置，已占用的 `usage.cpu` 允许小数；两处 `memory_size` 均为 MB。`usage.scaling_cpu_per_minute` 是独占额度中已消耗尚未回补的核数，可为 0、小数或缺失。新字段 `usage.create_sandbox_concurrency` 仍指**基于快照创建实例**已占用的并发。四项并发调整传整数；想保留某维度就省略它。新输入 `scaling_cpu_per_minute` 省略或传 `None` 保留配置，正整数设置独占速率，0 禁止新增 CPU 容量，-1 清除独占设置并恢复共享账号剩余速率。 |
| ApiKey 明文 / 来源 | `api_key_value` 为服务实际返回的明文，`api_key_mask` 为展示值。杭州 preview 签发/轮换返回过可用明文，列表返回掩码；一次详情能读到当前 Key，不构成其他部署的保证。 | 从 `result.api_key` 分别读取 `api_key_id/api_key_value/api_key_mask`；服务省略明文时该字段为 `UNSET`。名单成员 `ip_address/description` 的结构保留。`allowed_vpcs` 作用于 Key 的管控流量；重置保留该集合。不要把掩码作为实例访问凭据，也不要把该集合当作模板的入站 VPC 绑定。 |
| Snapshot 规格与来源 | 读取 `result.snapshot.cpu_count/memory_mb/source_sandbox_id`、`created_time/expired_time` 和 `resource_tags`。 | 这些 Snapshot 字段在新版保持，其中 `cpu_count` 是数值、`memory_mb` 是 MB 整数；与新 Sandbox 规格的 `cpu/memory_size` 拼写不同。创建输入 `snapshot_retention` 是秒数，读取返回到期时间 `expired_time`，不能从未提供的时间戳反推用户输入。 |
| 缓存、预热池 | 缓存详情读取 `progress/image_digest/image_size_mb/ready_time`；池配置使用 `capacity_policy.min_ready_sandboxes` 与 `scheduled_policies`。 | 这些嵌套字段保持。计划项继续使用 `name/schedule_expression/start_time/end_time/time_zone/target`。详情的 `target_capacity/ready/preparing/releasing/current_error` 与池列表的配置摘要分别读取。 |

### 分页与编码

- preview 的 Team/ApiKey 采用 `page_number`、`page_size`；0.0.1 全部列表用 `max_results`、`next_token`。`total` 在目标 Team 列表可选，ApiKey 列表没有它。跨版本或变更 Team、筛选条件时从首页重新查询，所有页使用相同查询条件。
- 同步 `pages = client.Team.list(max_results=20)`，异步 `pages = client.AsyncTeam.list(max_results=20)`。在分页器上调用 `pages.next_items()` 或 `await pages.next_items()`。当前条目是列表；当前页模型和传输元数据分别从 `pages.last_result` 和 `pages.last_metadata` 读取。
- preview 的 `Sandbox.list(state=["running", "paused"])` 发送一个逗号分隔的筛选值。目标接口对 `state` 发送多个同名 query 参数，标签筛选 `resource_tags` 编码为一个 JSON query 值。业务代码继续传 Python 列表。新 `max_results` 发送为 `maxResults`，旧 Sandbox 列表的 wire 名是 `limit`。
- `None`、`[]` 和省略有独立含义。例如 `ApiKey.update(team_id=team_id, api_key_id=api_key_id, allowed_vpcs=[])` 清空来源 VPC，省略或 `None` 保留。任一 IP 名单传非空数组会替换该侧，同时清空省略/空值的另一侧。更新 API Key 时应传入希望修改的字段。仅传资源 ID 时不发送 HTTP 实体；若要清空全部来源限制，使用 `empty_body=True` 显式发送 `{}`，此选项与其他业务更新字段互斥。两侧非空名单不能同时设置；来源 VPC 和 IP 限制可同时生效。更新说明中的旧称 `vpcBindings` 以结构化公开字段 `allowedVpcs` 为准。说明中还提到 `permissionPolicy`、`expectedPolicyVersion`，该版请求模型没有这两个字段。

### HTTP 返回状态与错误处理

preview 在杭州创建卷/快照时收到过 HTTP 201，现行 SDK 接受有资源 ID 的 200/201。目标合同的 `Volume.create`、`Snapshot.create` 仅声明 HTTP 200 和包含业务对象的 JSON 信封。若在声称部署目标合同的环境中收到未声明的成功状态或损坏的响应，SDK 会抛 `CloudResponseContractError`；资源可能已经创建，先按 Team、名称、源实例核实。preview 的 Sandbox 删除/暂停/更新成功可返回空体，新版删除和暂停必须返回含 `code`、`message`、`requestId` 的 JSON，更新必须返回 Sandbox 资源。HTTP 状态从 `result.api_metadata.status_code` 读取，根业务码仍是字符串。

### 旧实例如何交接

| 能力 | preview 创建的实例 | 用 0.0.1 创建的实例 |
| --- | --- | --- |
| `Sandbox.list/get_info/kill` | 新版允许在通过账户、Team 与相应 RAM 权限校验后查询或删除。已清除、不可见时详情仍可为 404。 | 适用相同的访问检查。 |
| `Sandbox.pause/connect` | 新版两项具体接口说明均允许 E2B 来源、旧 Inner 和缺失来源标志的实例。服务逐项鉴权。 | 同样可调用。`connect` 确保实例运行，运行态和恢复后均约定 200。 |
| `Sandbox.update` | 可见且非终态的旧来源、缺少来源或来源未知实例会被拒绝（403）。 | 仅可在服务确认实例运行中更新，终止或不可见可返回 404，其他非运行态可返回 409。 |
| `Snapshot.create` | 源实例属于旧 E2B 或来源缺失时，目标合同规定 403；资源不可见时可为 404。 | 可在校验源实例归属和快照权限后创建。 |
| `Sandbox.allocate_l4_endpoint` | 两类来源均须在创建时配置端口转发入站 VPC，当前处于运行中，有分配权限。 | 同样适用。协议为 TCP，大小写均可，缺省为 tcp。管理端口 49983 禁止映射，重复申请同一端口返回现有端点。L4 直连有独立的访问边界。 |

`Sandbox.pause(memory=False)` 只保留文件系统。`connect(memory=False)` 冷启动；未落盘写入可能丢失。文件系统型暂停的实例按接口要求显式重连。应用依赖运行时状态时，要重新检查监听端口和工作区。业务进程就绪可通过实际业务请求确认。此前 preview 的 `base` 模板曾返回暂停不支持；能否暂停/恢复仍与模板和地域有关。

### 创建、更新与重试

- preview 只能用 `template_id` 创建。目标创建要求 `template_id`、`template_name`、`snapshot_id`、`snapshot_name` 四选一。新增可传 `on_timeout`（`kill`、`pause`、`pause_filesystem`）、`auto_resume`、`idle_timeout`、`paused_retention`、`iam`、`ingress_vpc_config`、`egress_vpc_config`、`volume_mounts`、`layer_template_mounts`、`resource_tags`、可选自定义 `sandbox_id` 和 `client_token`。`metadata` 只容纳用户键值；挂载/身份/入站和出站配置按类型化字段填写。挂载按 Team 内的卷名 `name` 和实例内目录 `path`。创建时固定安全访问。
- preview 的网络/时长分两种调用，一次只传一个组；目标用单个 `Sandbox.update` PATCH 同时传 `timeout`、`idle_timeout`、`network`、`volume_mounts` 中至少一项。省略某组时保留；网络全量替换，组内省略会清空原配置；挂载须提交完整目标列表，保留原绑定和顺序，仅末尾追加。计时器可单独更改，`idle_timeout=None` 清除显式空闲计时。服务承诺一次校验、一次运行时更新，持久化投影最终一致。网络 GET 的创建投影不能单独证明运行时网络已经切换。
- 创建的 `timeout` 为秒，0 或省略沿用服务默认值，正数不足 60 按 60 处理，上限 604800。更新/显式连接范围是 1–604740 秒；连接时省略为 300 秒，只能延长当前剩余寿命。显式空闲时长须小于归一化后的总时长；保留期、空闲时间与网络效果依赖网关落地。暂停、快照和快照资源自身的状态分别处理。
- 只有 `Sandbox.create`、`Template.create`、`Snapshot.create` 声明 `client_token`。同一账号、Team、创建操作内，24 小时内重试须复用首次的 token 和相同参数，重试仍需鉴权。不同 token 或窗口已过可再次创建。合同将后端去重标为待实现；遇到写入结果未知，先按资源 ID/唯一名称及配置核对。SDK 不为普通写操作生成统一的幂等头或主动重放。八个 Sandbox 操作的 429、503 和五个 WarmPool 操作的 503 声明了 `Retry-After`。失败会抛出 `CloudApiError`，可用 `exc.headers.get("retry-after")` 读取秒数。预热池删除成功 HTTP 202 的 `result.api_metadata.headers` 可取 `retry-after` 和 `location`；随后用同一 Team 调用 `WarmPool.get_info` 查询清理进度。两种入口返回的 HTTP 头值均为字符串。合同未给所有操作定义通用的 `Should-Retry` 或 `Rate-limit-*` 响应头。

### Template 创建与更新

preview 中 `Template().from_image(...).run_cmd(...)` 等配方是本地操作，五个远程控制入口会拒绝提交。目标版公开同名业务方法；新动作名为 `CreateTemplate`、`ListTemplates`、`GetTemplate`、`UpdateTemplate`、`DeleteTemplate`，Python 名无 `V2`。分页取回的条目是模板对象；创建/更新/单项详情要先从 `result.template` 取对象。

```python
template = after.Template.create(
    team_id=team_id,
    name="reports",
    build_config={"image": image},
    runtime_config={"cpu": 1, "memory_size": 2048},
)
detail = after.Template.get_info(team_id=team_id, template_id=template.template.template_id)
print(detail.template.name, detail.template.status.state)
```

- `template_type="default"` 是普通二代模板。`template_type="layer"` 在有 Layer 权限的账号使用，只接收镜像、镜像仓库和构建 VPC，必须提供 `name`、`build_config.image`。Layer 的 `runtime_config`、`qos` 仅可省略或为 `None`。普通创建的分支没有 `qos`，普通模板的套餐由后续独立更新设置。输入 `runtime_config.allowed_vpcs` 管的是访问数据端点的来源 VPC；`egress_vpc_config` 管出口，API Key 的 `allowed_vpcs` 仅管控来源。
- 当前接口可查看二代普通模板和 Layer；一代或无法判定代际的普通模板需用原管理渠道。仅支持更新可识别的二代普通模板。Layer 和一代模板的更新会拒绝。
- `Template.update` 从旧预留参数 `plan` 改为 `qos`，且调套餐要单独提交。配置 PATCH 递归合并对象，省略保留，允许空值的字段可用 `None` 清除覆盖，数组整体替换。清空入站绑定用 `runtime_config={"allowed_vpcs": []}`；清除覆盖并恢复默认用 `{"allowed_vpcs": None}`。构建字段在创建与更新合同分别称 `build_config.vpc_config`、`build_config.network_config`。
- 接受创建或更新请求返回 200 并有当前状态。新实例是否使用这份配置取决于构建成功，旧实例沿用创建时配置。模板步骤限 `USER`、`WORKDIR`、`ENV`、`RUN`，实例 `files.write` 和镜像构建时的文件拷贝是两个接口。

### 状态与实例数据面

| POP 详情/列表 state | 现行 E2B 详情/列表等效显示 |
| --- | --- |
| `running`、`resuming` | 均可显示 `running`。 |
| `paused`、`pausing`、`pause_fail`、`resume_fail` | 均可显示 `paused`。 |
| `snapshotting`、`snapshot_failed` | 仍分别显示相应状态。 |
| `terminated` | 现行详情返回 404，列表显式查询终态时可能可见。目标详情/列表可返回仍保留的终态记录，目标列表默认包括可见终态。两版查询均需考虑传播延迟。 |

目标创建/连接返回 `Sandbox` 或 `AsyncSandbox` 管理句柄。`sb.result.sandbox` 是协议连接资源；`access_token` 用于 envd，`traffic_access_token` 用于受保护业务端口。目标合同只返回基础 `domain`，未给出真实 envd 版本和完整的服务/文件路由。请从部署方取得同一实例的可信值，再在本地绑定。禁止凭实测过的其他模板给实例写死 `0.5.2` 或 `0.6.1`。

```python
control = after.Sandbox.connect(team_id=team_id, sandbox_id=sandbox_id)
data = after.Sandbox(
    connection=control.result,
    envd_version=confirmed_version,
    envd_url=confirmed_service_url,
    envd_direct_url=confirmed_file_origin,  # 仅 upload_url/download_url 需要
)
command = data.commands.run("printf ready")
print(command.stdout)
```

从现行杭州服务取得真实实例身份、版本和令牌后，0.0.1 安装包用它们绑定了真实 envd。二代 0.6.1 在同地域客户端上可同步、异步执行实例数据方法；受保护实例的文件 URL 单独请求返回 403，携带正确实例令牌的下载和上传返回 200。0.5.2 上写入后读取了相同字节。目标 POP 创建与环境发现仍依赖地域部署。

针对新连接的实例令牌重新绑定并从新句柄取 `commands/files/pty`。文件内容继续用 `str`、`bytes` 或打开的 IO；`sb.files.write("/tmp/a", "a.txt")` 写入字符串 `a.txt`。发送本机文件用 `with FileContent.open(local_path) as f: sb.files.write(remote_path, f)`，发送 Base64 二进制用 `FileContent.from_base64(encoded)`。更新域名证书时把转换后的 PEM 文本传入 `cert_config.certificate/private_key`。公网文件 URL 和业务路由分别遵循实例的保护策略。`is_running()` 查询 envd 健康；生命周期 `running` 本身不能回答命令流、文件或业务端口是否已就绪。

## 全部控制方法逐项对照

下表同时列出实际 wire 路由和支持的 Python 字段。旧 POP 与目标 POP 路径分别省略共同前缀 `/pop/2026-08-20` 与 `/pop/2026-12-15`；旧 E2B 路由是完整相对路径。参数按路径、查询和 JSON 分组；`request_timeout`、`api_headers` 为两版共有的客户端选项。旧版明确本地拒绝的入口没有远端成功返回。每项均有对应异步方法。返回列描述同步类型，异步资源控制结果具有相同业务字段，列表使用 `AsyncCloudPaginator`。

`*` 表示该参数属于必填的根字段。来源四选一、模板分支和卷的存储类型选择等组级约束见上文。

### Team

| 方法 | preview 所用接口与有效参数 | 0.0.1 接口与参数 | Python 返回（preview → 0.0.1） |
| --- | --- | --- | --- |
| `create` | `POST /teams`<br>JSON `description, plan, resource_group_id, team_name` | `POST /teams`<br>JSON `name, description, resource_group_id, qos` | `TeamCreateResult`（类型名相同，字段见上文） |
| `list` | `GET /teams`<br>query `team_name, resource_group_id, page_number, page_size, plan` | `GET /teams`<br>query `name, resource_group_id, max_results, next_token, qos` | `CloudPaginator[TeamInfo, TeamPage]`（类型名相同，字段见上文） |
| `delete` | `DELETE /teams/{teamID}`<br>路径 `team_id*` | `DELETE /teams/{teamId}`<br>路径 `team_id*` | `TeamDeleteResult` → `OperationSuccessResult` |
| `get_info` | `GET /teams/{teamID}`<br>路径 `team_id*` | `GET /teams/{teamId}`<br>路径 `team_id*` | `TeamGetResult`（类型名相同，字段见上文） |
| `update` | `PUT /teams/{teamID}`<br>路径 `team_id*`；JSON `description, plan, resource_group_id, team_name` | `PATCH /teams/{teamId}`<br>路径 `team_id*`；JSON `description, name, resource_group_id, qos` | `TeamUpdateResult`（类型名相同，字段见上文） |

### ApiKey

| 方法 | preview 所用接口与有效参数 | 0.0.1 接口与参数 | Python 返回（preview → 0.0.1） |
| --- | --- | --- | --- |
| `create` | `POST /api-keys`<br>JSON `api_key_name, expire_time, team_id, ip_whitelist, ip_blacklist, vpc_bindings` | `POST /teams/{teamId}/apiKeys`<br>路径 `team_id*`；JSON `name, expire_time, ip_whitelist, ip_blacklist, allowed_vpcs` | `ApiKeyCreateResult`（类型名相同，字段见上文） |
| `list` | `GET /api-keys`<br>query `api_key_name, status, page_number, page_size, team_id, resource_group_id, user_id` | `GET /teams/{teamId}/apiKeys`<br>路径 `team_id*`；query `name, status, max_results, next_token, resource_group_id, user_id` | `CloudPaginator[ApiKeyInfo, ApiKeyPage]`（类型名相同，字段见上文） |
| `delete` | `DELETE /api-keys/{apiKeyID}`<br>路径 `api_key_id*` | `DELETE /teams/{teamId}/apiKeys/{apiKeyId}`<br>路径 `team_id*, api_key_id*` | `ApiKeyDeleteResult` → `OperationSuccessResult` |
| `get_info` | `GET /api-keys/{apiKeyID}`<br>路径 `api_key_id*` | `GET /teams/{teamId}/apiKeys/{apiKeyId}`<br>路径 `team_id*, api_key_id*` | `ApiKeyGetResult`（类型名相同，字段见上文） |
| `update` | `PUT /api-keys/{apiKeyID}`<br>路径 `api_key_id*`；JSON `api_key_name, status, expire_time, ip_whitelist, ip_blacklist, vpc_bindings` | `PATCH /teams/{teamId}/apiKeys/{apiKeyId}`<br>路径 `team_id*, api_key_id*`；JSON `name, status, expire_time, ip_whitelist, ip_blacklist, allowed_vpcs`；本地选项 `empty_body` | `ApiKeyUpdateResult`（类型名相同，字段见上文） |
| `reset` | `PUT /api-keys/{apiKeyID}/reset`<br>路径 `api_key_id*` | `POST /teams/{teamId}/apiKeys/{apiKeyId}/action/reset`<br>路径 `team_id*, api_key_id*` | `ApiKeyResetResult`（类型名相同，字段见上文） |

### Quota

| 方法 | preview 所用接口与有效参数 | 0.0.1 接口与参数 | Python 返回（preview → 0.0.1） |
| --- | --- | --- | --- |
| `list` | `GET /quotas`<br>query `max_results, next_token` | `GET /quotas`<br>query `max_results, next_token` | `CloudPaginator[QuotaInfo, QuotaPage]`（类型名相同，字段见上文） |
| `delete` | `DELETE /quotas/tag`<br>query `tag_value` | `DELETE /teams/{teamId}/quota`<br>路径 `team_id*` | `QuotaDeleteResult` → `OperationSuccessResult` |
| `get_info` | `GET /quotas/tag`<br>query `tag_value` | `GET /teams/{teamId}/quota`<br>路径 `team_id*` | `QuotaGetResult`（类型名相同，字段见上文） |
| `update` | `PUT /quotas/tag`<br>JSON `tag_value, cpu_cores, memory_gb, instance_count, scaling_cpu_cores_per_minute, create_snapshot_concurrency, pause_concurrency, create_sandbox_with_snapshot_concurrency, resume_concurrency` | `PUT /teams/{teamId}/quota`<br>路径 `team_id*`；JSON `cpu, memory_size, instance_count, scaling_cpu_per_minute, create_snapshot_concurrency, pause_concurrency, resume_concurrency, create_sandbox_concurrency` | `QuotaUpdateResult`（类型名相同，字段见上文） |

### Sandbox

| 方法 | preview 所用接口与有效参数 | 0.0.1 接口与参数 | Python 返回（preview → 0.0.1） |
| --- | --- | --- | --- |
| `create` | E2B `POST /sandboxes`<br>Team 从 API Key 确定。JSON 接收 template_id*、timeout、metadata、env_vars 和受限的 network。 | `POST /teams/{teamId}/sandboxes`<br>路径 `team_id*`；JSON `client_token, template_id, template_name, snapshot_id, snapshot_name, timeout, on_timeout, auto_resume, idle_timeout, paused_retention, metadata, env_vars, resource_tags, network, iam, ingress_vpc_config, egress_vpc_config, volume_mounts, sandbox_id, layer_template_mounts` | `Sandbox`（类型名相同，字段见上文） |
| `list` | E2B `GET /v2/sandboxes`<br>Team 从 API Key 确定。query next_token、max_results（wire limit）、state（逗号分隔）。 | `GET /teams/{teamId}/sandboxes`<br>路径 `team_id*`；query `next_token, template_id, max_results, state, resource_tags` | `CloudPaginator[CurrentSandboxInfo, CurrentSandboxPage]` → `CloudPaginator[SandboxInfo, SandboxPage]` |
| `get_info` | E2B `GET /sandboxes/{sandboxID}`<br>路径 sandbox_id*；公开参数 team_id* 选择管理 Key。 | `GET /teams/{teamId}/sandboxes/{sandboxId}`<br>路径 `team_id*, sandbox_id*` | `CurrentSandboxInfo` → `SandboxInfo` |
| `kill` | E2B `DELETE /sandboxes/{sandboxID}`<br>路径 sandbox_id*；公开参数 team_id* 选择管理 Key。 | `DELETE /teams/{teamId}/sandboxes/{sandboxId}`<br>路径 `team_id*, sandbox_id*` | `EmptyOperationResult` → `OperationSuccessResult` |
| `update` | E2B `POST /sandboxes/{sandboxID}/timeout 或 PUT /sandboxes/{sandboxID}/network`<br>路径 sandbox_id*；team_id* 选择管理 Key。JSON 二选一，timeout 或受限网络。 | `PATCH /teams/{teamId}/sandboxes/{sandboxId}`<br>路径 `team_id*, sandbox_id*`；JSON `timeout, idle_timeout, network, volume_mounts` | `EmptyOperationResult` → `SandboxInfo` |
| `pause` | E2B `POST /sandboxes/{sandboxID}/pause`<br>路径 sandbox_id*；team_id* 选择管理 Key。memory 省略或 True。 | `POST /teams/{teamId}/sandboxes/{sandboxId}/action/pause`<br>路径 `team_id*, sandbox_id*`；JSON `memory` | `EmptyOperationResult` → `OperationSuccessResult` |
| `connect` | E2B `POST /sandboxes/{sandboxID}/connect`<br>路径 sandbox_id*；team_id* 选择管理 Key。JSON timeout（默认 300），memory 省略或 True。 | `POST /teams/{teamId}/sandboxes/{sandboxId}/action/connect`<br>路径 `team_id*, sandbox_id*`；JSON `timeout, memory` | `Sandbox`（类型名相同，字段见上文） |
| `allocate_l4_endpoint` | 本地拒绝分配 | `POST /teams/{teamId}/sandboxes/{sandboxId}/action/allocateL4Endpoint`<br>路径 `team_id*, sandbox_id*`；JSON `internal_port*, protocol` | `无云返回` → `L4EndpointInfo` |

### Template

| 方法 | preview 所用接口与有效参数 | 0.0.1 接口与参数 | Python 返回（preview → 0.0.1） |
| --- | --- | --- | --- |
| `create` | 本地拒绝提交 | `POST /teams/{teamId}/templates`<br>路径 `team_id*`；JSON `client_token, name*, runtime_config, build_config*, resource_tags, template_type, qos` | `无云返回` → `TemplateCreateResult` |
| `list` | 本地拒绝提交；在取页时报告 | `GET /teams/{teamId}/templates`<br>路径 `team_id*`；query `max_results, next_token, resource_tags` | `无云返回` → `CloudPaginator[TemplateInfo, TemplatePage]` |
| `delete` | 本地拒绝提交 | `DELETE /teams/{teamId}/templates/{templateId}`<br>路径 `team_id*, template_id*` | `无云返回` → `OperationSuccessResult` |
| `get_info` | 本地拒绝提交 | `GET /teams/{teamId}/templates/{templateId}`<br>路径 `team_id*, template_id*` | `无云返回` → `TemplateGetResult` |
| `update` | 本地拒绝提交 | `PATCH /teams/{teamId}/templates/{templateId}`<br>路径 `team_id*, template_id*`；JSON `runtime_config, build_config, qos` | `无云返回` → `TemplateUpdateResult` |

### Snapshot

| 方法 | preview 所用接口与有效参数 | 0.0.1 接口与参数 | Python 返回（preview → 0.0.1） |
| --- | --- | --- | --- |
| `create` | `POST /snapshots`<br>JSON `team_id*, sandbox_id*, name, resource_tags` | `POST /teams/{teamId}/snapshots`<br>路径 `team_id*`；JSON `client_token, sandbox_id*, snapshot_retention, name, resource_tags` | `SnapshotCreateResult`（类型名相同，字段见上文） |
| `list` | `GET /snapshots`<br>query `team_id, sandbox_id, name, resource_group_id, max_results, next_token, resource_tags` | `GET /teams/{teamId}/snapshots`<br>路径 `team_id*`；query `sandbox_id, name, resource_group_id, max_results, next_token, resource_tags` | `CloudPaginator[SnapshotInfo, SnapshotPage]`（类型名相同，字段见上文） |
| `delete` | `DELETE /snapshots/{snapshotID}`<br>路径 `snapshot_id*`；query `team_id*` | `DELETE /teams/{teamId}/snapshots/{snapshotId}`<br>路径 `team_id*, snapshot_id*` | `SnapshotDeleteResult` → `OperationSuccessResult` |
| `get_info` | `GET /snapshots/{snapshotID}`<br>路径 `snapshot_id*`；query `team_id*` | `GET /teams/{teamId}/snapshots/{snapshotId}`<br>路径 `team_id*, snapshot_id*` | `SnapshotGetResult`（类型名相同，字段见上文） |

### Volume

| 方法 | preview 所用接口与有效参数 | 0.0.1 接口与参数 | Python 返回（preview → 0.0.1） |
| --- | --- | --- | --- |
| `create` | `POST /volumes`<br>JSON `agentic_bucket_volume_config, agentic_fs_volume_config, juice_fs_volume_config, mount_config, oss_volume_config, team_id, volume_name` | `POST /teams/{teamId}/volumes`<br>路径 `team_id*`；JSON `name*, oss_volume_config, role, vpc_config, agentic_bucket_volume_config, juice_fs_volume_config, agentic_fs_volume_config` | `VolumeCreateResult`（类型名相同，字段见上文） |
| `list` | `GET /volumes`<br>query `volume_name, status, team_id, resource_group_id, user_id, max_results, next_token, storage_class` | `GET /teams/{teamId}/volumes`<br>路径 `team_id*`；query `name, status, resource_group_id, user_id, max_results, next_token, storage_class` | `CloudPaginator[VolumeInfo, VolumePage]`（类型名相同，字段见上文） |
| `delete` | `DELETE /volumes/{volumeID}`<br>路径 `volume_id*`；query `team_id` | `DELETE /teams/{teamId}/volumes/{volumeId}`<br>路径 `team_id*, volume_id*` | `VolumeDeleteResult` → `OperationSuccessResult` |
| `get_info` | `GET /volumes/{volumeID}`<br>路径 `volume_id*`；query `team_id` | `GET /teams/{teamId}/volumes/{volumeId}`<br>路径 `team_id*, volume_id*` | `VolumeGetResult`（类型名相同，字段见上文） |
| `update` | `PUT /volumes/{volumeID}`<br>路径 `volume_id*`；query `team_id`；JSON `agentic_bucket_volume_config, agentic_fs_volume_config, juice_fs_volume_config, mount_config, oss_volume_config` | `PATCH /teams/{teamId}/volumes/{volumeId}`<br>路径 `team_id*, volume_id*`；JSON `oss_volume_config, role, vpc_config, agentic_bucket_volume_config, juice_fs_volume_config, agentic_fs_volume_config` | `VolumeUpdateResult`（类型名相同，字段见上文） |

### TemplateCache

| 方法 | preview 所用接口与有效参数 | 0.0.1 接口与参数 | Python 返回（preview → 0.0.1） |
| --- | --- | --- | --- |
| `create` | `POST /template-caches`<br>JSON `team_id, template_id` | `POST /teams/{teamId}/templateCaches`<br>路径 `team_id*`；JSON `template_id*` | `TemplateCacheCreateResult`（类型名相同，字段见上文） |
| `list` | `GET /template-caches`<br>query `team_id, template_id, status, max_results, next_token` | `GET /teams/{teamId}/templateCaches`<br>路径 `team_id*`；query `template_id, status, max_results, next_token` | `CloudPaginator[TemplateCacheInfo, TemplateCachePage]`（类型名相同，字段见上文） |
| `delete` | `DELETE /template-caches/{templateID}`<br>路径 `template_id*`；query `team_id` | `DELETE /teams/{teamId}/templateCaches/{templateId}`<br>路径 `template_id*, team_id*` | `TemplateCacheDeleteResult` → `OperationSuccessResult` |
| `get_info` | `GET /template-caches/{templateID}`<br>路径 `template_id*`；query `team_id` | `GET /teams/{teamId}/templateCaches/{templateId}`<br>路径 `template_id*, team_id*` | `TemplateCacheGetResult`（类型名相同，字段见上文） |

### WarmPool

| 方法 | preview 所用接口与有效参数 | 0.0.1 接口与参数 | Python 返回（preview → 0.0.1） |
| --- | --- | --- | --- |
| `create` | `POST /teams/{teamID}/warmPools`<br>路径 `team_id*`；JSON `template_id*, capacity_policy*` | `POST /teams/{teamId}/warmPools`<br>路径 `team_id*`；JSON `template_id*, capacity_policy*` | `WarmPoolCreateResult`（类型名相同，字段见上文） |
| `list` | `GET /teams/{teamID}/warmPools`<br>路径 `team_id*`；query `max_results, next_token` | `GET /teams/{teamId}/warmPools`<br>路径 `team_id*`；query `max_results, next_token` | `CloudPaginator[WarmPoolConfigInfo, WarmPoolPage]`（类型名相同，字段见上文） |
| `delete` | `DELETE /teams/{teamID}/warmPools/{templateID}`<br>路径 `team_id*, template_id*` | `DELETE /teams/{teamId}/warmPools/{templateId}`<br>路径 `team_id*, template_id*` | `WarmPoolDeleteResult` → `OperationSuccessResult` |
| `get_info` | `GET /teams/{teamID}/warmPools/{templateID}`<br>路径 `team_id*, template_id*` | `GET /teams/{teamId}/warmPools/{templateId}`<br>路径 `team_id*, template_id*` | `WarmPoolGetResult`（类型名相同，字段见上文） |
| `update` | `PUT /teams/{teamID}/warmPools/{templateID}`<br>路径 `team_id*, template_id*`；JSON `capacity_policy*` | `PUT /teams/{teamId}/warmPools/{templateId}`<br>路径 `team_id*, template_id*`；JSON `capacity_policy*` | `WarmPoolUpdateResult`（类型名相同，字段见上文） |

### CustomDomain

| 方法 | preview 所用接口与有效参数 | 0.0.1 接口与参数 | Python 返回（preview → 0.0.1） |
| --- | --- | --- | --- |
| `create` | 仅可通过原生 POP 使用 | `POST /customDomains`<br>JSON `domain, description, cert_config, tls_config` | `无` → `CustomDomainCreateResult` |
| `list` | 仅可通过原生 POP 使用 | `GET /customDomains`<br>query `max_results, next_token` | `无` → `CloudPaginator[CustomDomainInfo, CustomDomainPage]` |
| `delete` | 仅可通过原生 POP 使用 | `DELETE /customDomains/{domain}`<br>路径 `domain*` | `无` → `OperationSuccessResult` |
| `get_info` | 仅可通过原生 POP 使用 | `GET /customDomains/{domain}`<br>路径 `domain*` | `无` → `CustomDomainGetResult` |
| `update` | 仅可通过原生 POP 使用 | `PATCH /customDomains/{domain}`<br>路径 `domain*`；JSON `description, cert_config, tls_config` | `无` → `CustomDomainUpdateResult` |

## 切换时核对实际业务

1. 用能访问所需 Team 的 RAM 身份读取一页新 Team，按实际部署确认签名、操作版本和权限。重新开始分页。
2. 用准备迁移的 Team、模板、旧实例和已经核实的目标字段分别测试业务流程，比较依赖的值、单位和类型。对同名列表项、查询投影、写入后状态分别核对。
3. 在可投入使用的新 POP 实例上取得真实连接数据，验证应用用到的命令流、文件、终端和业务端口；用自己的样例比对传输字节。
4. 如果旧实例仍需修改、旧来源快照或尚未部署的目标能力，保留 preview 的执行路径与凭据，待依赖迁移后再停用。只删除自己创建并确认可清理的资源。
