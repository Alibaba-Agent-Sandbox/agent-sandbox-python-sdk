# 用同一个模板启动不同规格的实例

创建普通模板时同时填写 CPU 和内存，SDK 会准备多个规格。模板有一个公开名称，默认档使用你填写的 CPU 和内存，即使其他档更小。每次调用 `Sandbox.create` 只启动一台实例。

## 自定义规格

要用自己的清单替换内置三档，在运行创建模板的程序前设置这个环境变量。

```sh
export AGENT_SANDBOX_TEMPLATE_PROFILES='[{"cpu":4,"memory_size":12288}]'
```

变量值是 JSON 数组，每项填写 `cpu`（正整数，单位核）和 `memory_size`（正整数，单位 MB）。下面的示例用 1 核、2048 MB 创建模板，最终只有 1 核、2048 MB（默认）和 4 核、12288 MB 两档。设为 `[]` 只创建填写的默认档。未设置或空字符串时使用内置三档。更改变量只影响以后创建的模板。

## 创建模板

配置阿里云 RAM 凭据，把 `SANDBOX_TEAM_ID` 设为目标 Team 的 ID，`SANDBOX_TEMPLATE_IMAGE` 设为该地域可拉取的 Linux 镜像。[凭据配置](configuration.md)

```python
import os
from agent_sandbox_sdk import AgentSandbox

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
team_id = os.environ["SANDBOX_TEAM_ID"]

result = client.Template.create(
    name="reports", team_id=team_id,
    build_config={"image": os.environ["SANDBOX_TEMPLATE_IMAGE"]},
    runtime_config={"cpu": 1, "memory_size": 2048},
)
template_id = result.template.template_id
for p in result.template.profiles:
    print(p.cpu, p.memory_size, p.template_id)
```

`result.template.template_id` 是默认档的 ID。`profiles` 中每项的 `template_id` 属于该项 CPU 和内存对应的规格。创建成功时各档都有 ID，构建状态要另用 `Template.get_info` 查询。

同一 Team 中已有同名模板时，再用这个名称创建多规格模板会报错。要用原名称更换规格，先按现有模板 ID 删除，确认删除成功后再创建。新模板会获得新的 ID。

未配置自定义规格时，本例会创建四档。默认档为 1 核、2048 MB，内置三档为 2 核、4096 MB，4 核、8192 MB 和 8 核、16384 MB。相同规格只创建一次。如果去重后一共有 10 档，SDK 先创建默认档，取得它的真实 ID 后并发提交其余 9 档。若另外配置 10 个不同的附加档，SDK 就在同一次调用中提交全部 10 个附加请求。每档各占一个云模板配额，分别构建。

只填 CPU、只填内存或都不填时，SDK 只提交一次普通模板创建请求，只发送已填的规格字段。服务拒绝时返回原错误。要明确只建指定的一档，填齐 CPU 和内存，并将 `AGENT_SANDBOX_TEMPLATE_PROFILES` 设为 `[]`。Layer 模板单独创建。

使用上面的自定义清单时，控制台显示 `abx_reports_1_2048_d`（默认档）和 `abx_reports_4_12288`。公开名称以英文字母或数字开头，可包含英文字母、数字、连字符和下划线。控制台中每档的完整名称最长 36 个字符。SDK 自动写入两个资源标签。`abx-profile-set` 标识同一次创建的模板，`abx-profile-sizes` 记录创建时的规格。你还可以填写 18 个自己的标签。规格按 `1x2048.4x12288` 的格式写入标签，最长 128 个字符。

杭州实际返回的规格和 ID 如下。示例用 `<T1>`、`<T2>` 代替本次创建的模板 ID。

```pycon
>>> [(p.cpu, p.memory_size, p.template_id) for p in result.template.profiles]
[(1, 2048, '<T1>'), (4, 12288, '<T2>')]
```

## 选择规格

等 4 核、12288 MB 档的构建状态为 `ready` 后，传默认档的 `template_id` 和所需规格。SDK 会查到这档的真实 ID，用它启动实例。

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, cpu=4, memory_size=12288)
try:
    print(sb.result.sandbox.template_id)  # 默认档的模板 ID
    print(sb.commands.run("echo ready").stdout, end="")
finally:
    sb.kill()
```

| 输入 | 结果 |
| --- | --- |
| 省略 `cpu` 和 `memory_size` | 传物理模板 ID 时直接启动该档。按受管公开名称启动时使用经云端核实的默认档 |
| 两项都传 | 按 CPU 和内存查找同一档，使用该档的真实模板 ID。没有这个组合时抛出 `ValueError` |
| 只传一项 | 立即抛出 `ValueError`，不会查询模板或创建实例 |
| 按快照 ID 恢复传 `snapshot_id`，按快照名恢复传 `snapshot_name` | 两种方式均沿用快照原规格。指定 CPU 或内存会抛出 `ValueError` |

SDK 核对传入 ID 对应的档、默认档和所选档。默认档或所选档暂时不可见时抛出 `TemplateOperationError`。其他档暂时缺失、构建失败或规格发生变化时，仍可启动已核实的目标档。若同一真实 ID 出现在不同规格且涉及目标档，SDK 会在创建实例前报错。

按 `template_id` 启动且省略规格时，SDK 直接使用传入的 ID，无须模板读取权限。如果传的是实例服务支持的别名，也会使用原值创建。指定规格时需要查到云模板，POP 查询返回的 `TemplateNotFound` 等错误会直接返回。

按 `template_name` 启动且省略规格时，带标签的名称直接交给实例服务。不带标签的名称会尝试在 Team 内查询模板。查到唯一受管模板时使用默认档，仅匹配普通模板、没有匹配、无法取得 RAM 凭据或查询返回 401/403 时使用原名请求实例服务。多个匹配或其他查询错误会直接返回。按名称指定规格时需要模板读取权限。

`sb.sandbox_id` 是新实例 ID。核实受管模板并选档后，`sb.result.sandbox.template_id` 返回默认档的 ID。省略规格按物理 ID 直接启动时，这个字段取自实例服务，可能是云模板名，也可能缺省（`UNSET`）。按实例 ID 重连使用 `Sandbox.connect`。调用方自行提供的实例 `metadata` 原样保留。

## 查询、更新和删除模板

| 操作 | 用法 |
| --- | --- |
| 查询各档 | `client.Template.get_info(template_id, team_id=team_id).template.profiles`。可传该模板任一档的 ID。返回的 `template.template_id` 是创建时填写的默认档 ID；`profiles[i].template_id` 是第 i 档自己的 ID。某档构建状态为 `error` 时，查询仍成功返回该状态；创建时声明的某档查不到时，查询抛出 `TemplateOperationError` |
| 列出模板 | `pages = client.Template.list(team_id=team_id)`，用 `pages.next_items()` 读一页。多规格模板按默认档显示一行。`prefix` 按公开名称的前缀匹配，区分大小写。省略或传空字符串时保留符合其他筛选条件的所有模板。带用户标签筛选时，各档都须可见并匹配。`max_results` 限制服务每页读取的模板数。合并后，三页可能分别有 10、5、8 个模板，也可能出现空页。`pages.has_next` 为 `True` 时继续读取 |
| 更新配置 | `client.Template.update(template_id, team_id=team_id, build_config={"image": image})` 更新各档的镜像。按规格清单创建的模板保留各档原有的 CPU 和内存，包括用 `[]` 创建的默认档。普通单规格模板可以修改 CPU 和内存 |
| 筛选实例 | `client.Sandbox.list(team_id=team_id, template_id=template_id).next_items()` 返回从该模板直接启动的实例，固定规格和多规格均可筛选。缺少某档的真实 ID 时，取页抛出 `TemplateOperationError`。每次读取一页。当前页可为空，`pages.has_next` 仍可为 `True`。服务返回的信息不足以判断某台实例是否匹配时，取页抛出 `PreviewUnsupportedError` |
| 删除模板 | `client.Template.delete(template_id, team_id=team_id)`。单规格只删传入的 ID。多规格可传其中任一档的 ID，SDK 删除同一次创建的各档，默认档最后删。传入的 ID 不存在或无权读取时，直接抛出查询错误 |

例如，`prefix="rep"` 可以匹配公开名称 `reports`，`"Rep"` 不匹配。SDK 先按 `rep` 查询普通云模板，再按 `abx_rep` 查询受管云模板并还原公开名称。阶段切换时也可能返回空页。手动翻页须沿用同一个前缀和其他筛选条件。

要查看各档的构建状态，传入创建时返回的 ID。

```python
from agent_sandbox_sdk import UNSET

info = client.Template.get_info(template_id, team_id=team_id).template
for p in info.profiles:
    if p.status is not UNSET:
        print(p.template_id, p.cpu, p.memory_size, p.status.state)
```

异步方法使用 `client.AsyncTemplate`、`client.AsyncSandbox`。分页用 `await pages.next_items()`。仓库中的完整示例创建模板、等待所选规格就绪、启动实例、执行命令并清理资源。[可运行示例](../examples/template_profiles.py)

## 调用和实际返回

以下是在杭州使用内置规格时，同一次调用过程的返回字段。示例用 `<T1>` 至 `<T4>` 代替模板 ID，`<S1>` 代替实例 ID。`image` 是可拉取的 Linux 镜像，`tags` 是本次创建时设置的资源标签。

| Python 调用 | 读取的字段和实际值 |
| --- | --- |
| `r = client.Template.create("reports", team_id=team_id, build_config={"image": image}, runtime_config={"cpu": 1, "memory_size": 2048}, resource_tags=tags)` | `r.template.template_id` → `'<T1>'`。 `[(p.cpu, p.memory_size, p.template_id) for p in r.template.profiles]` → `[(1, 2048, '<T1>'), (2, 4096, '<T2>'), (4, 8192, '<T3>'), (8, 16384, '<T4>')]` |
| `t = client.Template.get_info("<T1>", team_id=team_id).template` | `[(p.template_id, p.status.state) for p in t.profiles]` → `[('<T1>', 'ready'), ('<T2>', 'ready'), ('<T3>', 'ready'), ('<T4>', 'ready')]` |
| `items = client.Template.list(team_id=team_id, resource_tags=tags, max_results=1).next_items()` | `[t.template_id for t in items]` → `['<T1>']` |
| `sb = client.Sandbox.create(team_id=team_id, template_id="<T1>", cpu=4, memory_size=8192)` | `(sb.sandbox_id, sb.result.sandbox.template_id)` → `('<S1>', '<T1>')`。重连该实例后调用 `out = connected.commands.run("printf ready")`，`(out.stdout, out.exit_code)` → `('ready', 0)` |
| `items = client.Sandbox.list(team_id=team_id, template_id="<T3>", state=["running"], max_results=10).next_items()` | `[(s.sandbox_id, s.template_id, s.state) for s in items]` → `[('<S1>', '<T1>', 'running')]` |
| `r = client.Template.update("<T3>", team_id=team_id, runtime_config={"allow_internet_access": False})` | `(r.template.template_id, r.code)` → `('<T1>', '200')`。四个原 ID 查得的出网设置均为 `False` |
| `r = client.Template.delete("<T1>", team_id=team_id)` | `(r.code, bool(r.request_id))` → `('200', True)`。按四个原 ID 分别查询均返回 404 |

代码中的 `"reports"` 代替本次创建的临时名称，表中仅列与选档有关的调用参数。删除模板前，本例已用 `sb.kill()` 释放实例。

## 失败后怎么处理

任一档的创建、更新或删除请求失败，整次调用就失败。服务直接拒绝默认档创建时，SDK 返回该服务错误。创建请求已提交却缺少有效回执，或多档写入未完成时，应用会收到一个 `TemplateOperationError`。已受理的写入可能继续生效。

创建返回 ID 后，各档分别构建。用 `client.Template.get_info(...).template.profiles` 读取每档状态。所有档都是 `ready` 才表示整组就绪。首次构建中为 `building`，更新中为 `updating`。如果某档首次构建失败（`error`）或更新失败（`updateFailed`），可从详情读取该状态及服务返回的 `p.status.reason`。

部分创建失败后，SDK 尝试删除本次获得真实 ID 的档。还有其他档的结果未知或清理失败时保留默认档。更新失败会停止后续提交，已受理的修改保留。删除失败也会停止，已删除的档保持已删除。如果最后删除默认档时丢失回执，需另行核对默认档。异步调用在提交写请求后收到取消时，可通过底层原因识别 `asyncio.CancelledError`。

需要核对时，可从捕获的 `TemplateOperationError` 读取以下字段。

成功后可遍历 `result.api_metadata.template_writes`。每条回执含操作名 `action`、云模板 ID `template_id`、请求 ID `request_id` 和 HTTP 状态 `status_code`。部分失败时从 `exc.template_writes` 读取同一组字段。

| 字段 | 可以核对什么 |
| --- | --- |
| `exc.template_id`、`exc.failed_template_id` | 已知的默认档 ID，以及出错请求已知的目标 ID。尚未取得的值为 `None` |
| `exc.remaining_template_ids`、`exc.missing_sizes` | 已取得且本次更新或删除尚未确认成功的真实 ID，以及缺少 ID 的规格。列表缺项可能是暂时不可见 |
| `exc.creation_marker` | 创建结果不明且没拿到 ID 时的本次创建标记 |
| `exc.request_ids`、`exc.causes` | 服务实际给出的相关请求 ID 和底层错误，包含清理错误。第一个底层错误通常也可通过 `exc.__cause__` 取得 |

按创建回执或错误中的原 ID，在同一地域和 Team 的控制台或原生 POP `GetTemplate` 查询每个云模板。缺档时，SDK 的 `Template.get_info` 会返回整体失败。若缺少创建 ID 但取得了 `creation_marker`，用原生 `ListTemplates` 按标签 `abx-profile-set` 找到本次创建的候选，再核对云名和规格。列表暂未查到时稍后再查。只有能确认归属的资源才可单独清理。[控制台管理云模板](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates)

每个写请求只发一次。省略 `retries` 时，读取模板详情、模板列表或按模板筛选实例时，遇到 HTTP 429、502、503、504 或临时网络错误，各读请求最多发送三次。第二、三次分别等待 1 秒、2 秒，服务要求更长的 `Retry-After` 时按其等待。超过本次期限即停止。显式设置 `retries` 时，每个读取请求按该次数处理带有效 `Retry-After` 的 429，传 0 取消这些重试。[设置客户端默认值和单次覆盖](client-options.md#设置客户端默认值和单次覆盖)

## RAM 权限

下表各项的 RAM 资源范围均为 `"*"`，请求中填写目标 `team_id`。Sandbox 实例操作还需要所属 Team 的 API Key，可显式传入，也可用 RAM 凭据查询唯一有效且可读取完整值的既有 Key。[Sandbox API 授权元数据](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json)

| 功能 | RAM Action |
| --- | --- |
| 创建多规格模板 | `sandbox:ListTemplates`、`sandbox:CreateTemplate` |
| 创建部分失败后清理已确认创建的档 | `sandbox:DeleteTemplate` |
| 列出模板、按共同标签筛选 | `sandbox:ListTemplates` |
| 按公开名称识别受管模板或选择规格 | `sandbox:ListTemplates`。指定规格且列表缺少 CPU 或内存时，还需 `sandbox:GetTemplate` |
| 按多规格模板公开名筛选实例 | 使用区域 POP 查询，并用 `sandbox:ListTemplates`、`sandbox:GetTemplate` 确认各档 ID。与实例 metadata 同传时还需 Team Key |
| 按 ID 查询、选规格或筛选实例，模板只有一档（含用 `[]` 创建的默认档） | `sandbox:GetTemplate` |
| 用默认档 ID 并指定默认规格启动 | `sandbox:GetTemplate` |
| 直接传真实模板 ID 并省略规格 | 无须模板读取权限，使用该 ID 对应的规格 |
| 两档及以上，按 ID 查询所有档、从非默认档 ID 选档、从默认档 ID 启动另一档或筛选实例 | `sandbox:GetTemplate`、`sandbox:ListTemplates` |
| 指定 `physical_only=True` 更新或删除单个云模板 ID | `sandbox:UpdateTemplate` 或 `sandbox:DeleteTemplate` |
| 按 ID 更新或删除整个模板 | `sandbox:GetTemplate`，以及 `sandbox:UpdateTemplate` 或 `sandbox:DeleteTemplate`。两档及以上还需 `sandbox:ListTemplates` |
| 按实例 ID 查询、重连、更新、暂停或终止 | 使用所属 Team 的 API Key，无须模板权限 |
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
