# 用同一个模板启动不同规格的实例

创建普通模板时同时填写 CPU 和内存，SDK 会准备多个规格。模板有一个公开名称，默认档使用你填写的 CPU 和内存。每次调用 `Sandbox.create` 只启动一台实例。

## 创建模板

配置有权限的阿里云 RAM 凭据，把 `SANDBOX_TEAM_ID` 设为目标 Team 的 ID，`SANDBOX_TEMPLATE_IMAGE` 设为该地域可拉取的 Linux 镜像。模板和各档规格可通过同一 Team 的 SDK 客户端直接查询。[凭据配置](configuration.md)

```python
import os
from agent_sandbox_sdk import AgentSandbox, UNSET

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
team_id = os.environ["SANDBOX_TEAM_ID"]

result = client.Template.create(
    name="reports", team_id=team_id,
    build_config={"image": os.environ["SANDBOX_TEMPLATE_IMAGE"]},
    runtime_config={"cpu": 1, "memory_size": 2048},
)
template_id = result.template.template_id
info = client.Template.get_info(template_id, team_id=team_id).template
for p in info.profiles:
    print(p.cpu, p.memory_size, p.template_id,
          p.status.state if p.status is not UNSET else None)
```

本例的默认档为 1 核、2048 MB，另外三档为 2 核、4096 MB，4 核、8192 MB 和 8 核、16384 MB。如果默认档正好是其中一档，只创建三档。每档各占一个模板配额，分别构建。只填 CPU、只填内存或两项都省略时，仍创建单个模板。Layer 独立管理。

要增加规格，在创建前将 `AGENT_SANDBOX_TEMPLATE_PROFILES_FILE` 设为 UTF-8 JSON 文件的路径，例如文件内容为 `[{"cpu": 4, "memory_size": 12288}]`。相同组合只建立一次。查询、启动和删除可直接使用模板 ID，无须再提供文件。

在控制台，示例的默认档名为 `abx_reports_1_2048_d`，4 核档名为 `abx_reports_4_8192`。每个生成的名称最长 36 字符。创建时最多可传 18 个自定义资源标签；`abx-profile-set` 和 `abx-profile-sizes` 用于识别同一模板的各档，请保留其值。规格清单（如 `1x2048.2x4096.4x8192.8x16384`）最长 128 字符。

## 选择规格

所有档的 `p.status.state` 为 `"ready"` 后，可以按默认规格启动，或指定这一台实例的规格。

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, cpu=4, memory_size=8192)
try:
    print(sb.result.sandbox.template_id)  # 默认档的模板 ID
    print(sb.commands.run("echo ready").stdout, end="")
finally:
    sb.kill()
```

| 输入 | 结果 |
| --- | --- |
| 省略 `cpu` 和 `memory_size` | 使用模板的默认档，本例为 1 核、2048 MB |
| 两项都传 | 使用同时匹配两个值的规格 |
| 只传一项 | 使用唯一匹配的规格。有多个匹配或没有匹配时抛出 `ValueError`，并列出可选组合 |
| 按 `snapshot_name` 恢复 | 沿用快照原规格。指定 CPU 或内存会抛出 `ValueError` |

按名称或按任一成员 ID 选档，需要该 Team 的模板读取权限。只有 Team API Key 时，省略规格可以直接从已知的物理模板 ID 启动；需要默认档时，传创建结果中的 `result.template.template_id`。从多规格模板创建实例时，`metadata` 的 `abx:profile-default`、`abx:profile-physical`、`abx:profile-name` 为保留键。

| 操作 | 用法 |
| --- | --- |
| 查询各档 | `client.Template.get_info(template_id, team_id=team_id).template.profiles`。可传任一仍可见的原始成员 ID |
| 列出模板 | `client.Template.list(team_id=team_id).next_items()`。多规格模板按默认档显示一行。带用户标签筛选时，各档都须可见并匹配 |
| 获取某档的物理 ID | `client.Template.resolve_id(template_id, team_id=team_id, cpu=4, memory_size=8192)`。预热池和模板缓存按该 ID 操作 |
| 更新配置 | `client.Template.update(template_id, team_id=team_id, build_config={"image": image})` 更新各档的镜像。每档保留已有 CPU 和内存 |
| 筛选实例 | `client.Sandbox.list(team_id=team_id, template_id=template_id).next_items()` 返回该多规格模板启动的实例。每次读取一页。当前页可为空，`pages.has_next` 仍可为 `True`。候选实例的来源无法确认时，取页抛出 `PreviewUnsupportedError` |
| 重连实例 | `client.Sandbox.connect(sandbox_id, team_id=team_id)`。省略规格，直接连接同一个实例。无法核实原模板时，查询和重连保留服务返回的来源 |
| 删除模板 | `client.Template.delete(template_id, team_id=team_id)` 删除当前能核实的各档，默认档最后删。已删除的物理 ID 再查详情会得到 404 |

异步方法使用 `client.AsyncTemplate`、`client.AsyncSandbox`。分页用 `await pages.next_items()`。

## 失败后怎么处理

创建、更新、删除均可能部分成功。捕获 `TemplateOperationIncomplete`，可以读取本次调用已确认的物理 ID 和每档的结果。

```python
from agent_sandbox_sdk import TemplateOperationIncomplete

try:
    client.Template.delete(template_id, team_id=team_id)
except TemplateOperationIncomplete as exc:
    for p in exc.members:
        code = p.error.code if p.error is not UNSET else None
        print(p.cpu, p.memory_size, p.template_id, p.operation_state, code)
    raise
```

| 结果 | 含义 |
| --- | --- |
| `done`、`pending` | 该档已收到成功回执，或本次尚未执行 |
| `failed` | 服务明确拒绝，错误可带 `code`、`request_id`。删除时若原名称已属另一批，返回 `TemplateIdentityConflict` 并保留默认档 |
| `unknown` | 写请求可能已经生效。按已确认的原始 ID 检查资源，避免重复创建 |
| `missing` | 目前看不到这一档。无法据此判断是否曾经创建或已被删除 |
| 创建返回了 ID，构建状态为 `building` 或 `error` | `building` 可用原 ID 继续查询。`error` 表示构建失败，原因见 `p.status.reason` |
| 只有部分档删掉 | 用仍可见的成员 ID 查询，再次删除仍可确认的成员。如果最后一次删除默认档的请求丢失回执，默认档也可能已经删除 |

默认创建不接受 `client_token`，也不生成可恢复的操作 ID。创建失败后，只要默认档仍在，就能用它查看其余可见规格。写请求不会自动重试。模板详情、模板列表及实例列表在 HTTP 429、502、503、504，或网络超时、临时 DNS 解析失败、连接被拒绝、重置或在读写时中断的情况下，最多尝试三次，第二、三次分别至少等待 1 秒、2 秒。若有更晚的 `Retry-After`，按服务给出的时间等待。超出本次读取时限时停止。HTTP 400、401、403、404、409、500，以及证书验证和参数错误都不重试。

之前显式配置过 `template_profile_store` 的客户端，可以继续用原配置管理那批模板及其 `get_operation`、`resume`、`cancel`。普通客户端创建的模板，请用普通客户端更新或删除。[旧配置的操作方法](preview-methods.md#templateget_operation)

## RAM 权限

下表各项的 RAM 资源范围均为 `"*"`，请求中填写目标 `team_id`。Sandbox 实例操作还需要所属 Team 的 API Key，可显式传入，也可用 RAM 凭据查询唯一有效且可读取完整值的既有 Key。[Sandbox API 授权元数据](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json)

| 功能 | RAM Action |
| --- | --- |
| 创建多规格模板 | `sandbox:ListTemplates`、`sandbox:CreateTemplate` |
| 列出模板、按共同标签筛选 | `sandbox:ListTemplates` |
| 查询各档、解析物理 ID、按多规格模板名或 ID 启动、按模板筛选实例 | `sandbox:GetTemplate`、`sandbox:ListTemplates` |
| 更新或删除多规格模板 | 上述两个读权限，以及 `sandbox:UpdateTemplate` 或 `sandbox:DeleteTemplate` |
| 已知实例 ID 时查询或重连 | Team API Key。要返回多规格模板的默认 ID，还需 `sandbox:GetTemplate`、`sandbox:ListTemplates` |
| 通过 RAM 查找既有 Team API Key | `sandbox:ListApiKeys`、`sandbox:DescribeApiKey` |

已配置 Team Key、仅需选档启动时，RAM 管理员可在「权限管理 → 权限策略」创建下列自定义策略，再授予实际运行应用的 RAM 用户或角色。

```json
{
  "Version": "1",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["sandbox:GetTemplate", "sandbox:ListTemplates"],
    "Resource": "*"
  }]
}
```
