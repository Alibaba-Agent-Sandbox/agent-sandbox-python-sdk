# 用同一个模板启动不同规格的实例

创建普通模板时同时填写 CPU 和内存，SDK 会准备多个规格。模板有一个公开名称，默认档使用你填写的 CPU 和内存，即使其他档更小。每次调用 `Sandbox.create` 只启动一台实例。

## 自定义规格

要用自己的清单替换内置三档，在运行创建模板的程序前设置这个环境变量。

```sh
export AGENT_SANDBOX_TEMPLATE_PROFILES='[{"cpu":4,"memory_size":12288}]'
```

变量值是 JSON 数组，每项填写 `cpu`（正整数，单位核）和 `memory_size`（正整数，单位 MB）。下面的示例用 1 核、2048 MB 创建模板，最终只有 1 核、2048 MB（默认）和 4 核、12288 MB 两档。设为 `[]` 只创建填写的默认档。未设置或空字符串时使用内置三档。更改变量只影响以后创建的模板。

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
for p in result.template.profiles:
    print(p.cpu, p.memory_size, p.template_id)

info = client.Template.get_info(template_id, team_id=team_id).template
for p in info.profiles:
    print(p.cpu, p.memory_size, p.template_id,
          p.status.state if p.status is not UNSET else None)
```

同一 Team 中已有同名模板时，再用这个名称创建多规格模板会报错。要用原名称更换规格，先按现有模板 ID 删除，确认删除成功后再创建。新模板会获得新的 ID。

未配置自定义规格时，本例会创建四档。默认档为 1 核、2048 MB，内置三档为 2 核、4096 MB，4 核、8192 MB 和 8 核、16384 MB。相同规格只创建一次。如果去重后一共有 10 档，SDK 先创建默认档，取得它的真实 ID 后并发提交其余 9 档。若另配 10 个不同的附加档，就会提交全部 10 个附加请求。一次调用收齐结果。每档各占一个模板配额，分别构建。

只填 CPU、只填内存或都不填时，SDK 只提交一次普通模板创建请求，只发送已填的规格字段。服务拒绝时返回原错误。要明确只建指定的一档，填齐 CPU 和内存，并将 `AGENT_SANDBOX_TEMPLATE_PROFILES` 设为 `[]`。Layer 模板单独创建。

使用上面的自定义清单时，控制台显示 `abx_reports_1_2048_d`（默认档）和 `abx_reports_4_12288`。每个名称最长 36 字符。SDK 自动写入两个云资源标签。`abx-profile-set` 用于找出同一次创建的模板，`abx-profile-sizes` 用于记录创建时有哪些规格。你还可以填写 18 个自己的标签。写入标签的规格清单最长 128 个字符。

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
| 省略 `cpu` 和 `memory_size` | 有模板读取权限时使用默认档，本例为 1 核、2048 MB。只有 Team Key 且直接传模板 ID 时，使用该 ID 对应的规格 |
| 两项都传 | 按 CPU 和内存查找同一档，使用该档的真实模板 ID。没有这个组合时抛出 `ValueError` |
| 只传一项 | 立即抛出 `ValueError`，不会查询模板或创建实例 |
| 按 `snapshot_name` 恢复 | 沿用快照原规格。指定 CPU 或内存会抛出 `ValueError` |

SDK 核对传入 ID 对应的档、默认档和所选档。默认档或所选档暂时查不到时抛出 `TemplateOperationError`。其他档暂时不可见或规格发生变化，仍可启动已核实的所选档。创建回执中的 `sb.sandbox_id` 是新实例 ID，`sb.result.sandbox.template_id` 是已核实的默认档 ID。仅用 Team Key 直接启动时使用服务返回的模板标识。

如果 `template_id` 是实例服务支持的模板别名，POP 查询可能返回 `TemplateNotFound`。省略规格时，SDK 将传入的标识提交给实例服务一次，返回创建结果或服务错误。指定规格时，SDK 需要查到模板，查询失败会直接返回该错误。

按名称或按 ID 指定规格，需要该 Team 的模板读取权限。使用 Team Key 直接启动默认档时，传创建结果中的 `result.template.template_id`。创建实例时，`metadata` 的 `abx:profile-default`、`abx:profile-physical` 为保留键。

| 操作 | 用法 |
| --- | --- |
| 查询各档 | `client.Template.get_info(template_id, team_id=team_id).template.profiles`。可传该模板任一档的 ID。返回的 `template.template_id` 是创建时填写的默认档 ID；`profiles[i].template_id` 是第 i 档自己的 ID。详情查询返回各档实际构建状态。任一档缺失时抛出 `TemplateOperationError` |
| 列出模板 | `client.Template.list(team_id=team_id).next_items()`。多规格模板按默认档显示一行。`prefix` 按创建时填写的公开名称匹配，区分大小写。带用户标签筛选时，各档都须可见并匹配。省略或传空前缀时沿用其他条件 |
| 更新配置 | `client.Template.update(template_id, team_id=team_id, build_config={"image": image})` 更新各档的镜像。每档保留已有 CPU 和内存 |
| 筛选实例 | `client.Sandbox.list(team_id=team_id, template_id=template_id).next_items()` 返回从该模板直接启动的实例，固定规格和多规格均可筛选。缺少某档的真实 ID 时，取页抛出 `TemplateOperationError`。每次读取一页。当前页可为空，`pages.has_next` 仍可为 `True`。服务返回的信息不足以判断某台实例是否匹配时，取页抛出 `PreviewUnsupportedError` |
| 删除模板 | `client.Template.delete(template_id, team_id=team_id)`。单规格只删传入的 ID。多规格可传其中任一档的 ID，SDK 删除同一次创建的各档，默认档最后删。传入的 ID 不存在或无权读取时，直接抛出查询错误 |

`max_results=10` 表示每个服务页最多 10 个物理模板。合并后，第一页可能显示 10 个公开模板，第二页 5 个，第三页 8 个，某页也可能为空。只要 `pages.has_next` 就继续取页。手动翻页时保持 `prefix` 和其他筛选条件相同。

异步方法使用 `client.AsyncTemplate`、`client.AsyncSandbox`。分页用 `await pages.next_items()`。

## 调用和实际返回

以下是在杭州使用内置规格时，同一次调用过程的返回字段。示例用 `<T1>` 至 `<T4>` 代替模板 ID，`<S1>` 代替实例 ID。`image` 是可拉取的 Linux 镜像，`tags` 是本次创建时设置的资源标签。

| Python 调用 | 读取的字段和实际值 |
| --- | --- |
| `r = client.Template.create("reports", team_id=team_id, build_config={"image": image}, runtime_config={"cpu": 1, "memory_size": 2048}, resource_tags=tags)` | `r.template.template_id` → `'<T1>'`。 `[(p.cpu, p.memory_size, p.template_id) for p in r.template.profiles]` → `[(1, 2048, '<T1>'), (2, 4096, '<T2>'), (4, 8192, '<T3>'), (8, 16384, '<T4>')]` |
| `t = client.Template.get_info("<T1>", team_id=team_id).template` | `[(p.template_id, p.status.state) for p in t.profiles]` → `[('<T1>', 'ready'), ('<T2>', 'ready'), ('<T3>', 'ready'), ('<T4>', 'ready')]` |
| `items = client.Template.list(team_id=team_id, resource_tags=tags, max_results=1).next_items()` | `[t.template_id for t in items]` → `['<T1>']` |
| `sb = client.Sandbox.create(team_id=team_id, template_id="<T1>", cpu=4, memory_size=8192)` | `(sb.sandbox_id, sb.result.sandbox.template_id)` → `('<S1>', '<T1>')`。 `sb.commands.run("printf ready").stdout` → `'ready'` |
| `items = client.Sandbox.list(team_id=team_id, template_id="<T3>", state=["running"], max_results=10).next_items()` | `[(s.sandbox_id, s.template_id, s.state) for s in items]` → `[('<S1>', '<T1>', 'running')]` |
| `r = client.Template.update("<T3>", team_id=team_id, runtime_config={"allow_internet_access": False})` | `(r.template.template_id, r.code)` → `('<T1>', '200')`。四个原 ID 查得的出网设置均为 `False` |
| `r = client.Template.delete("<T1>", team_id=team_id)` | `(r.code, bool(r.request_id))` → `('200', True)`。按四个原 ID 分别查询均返回 404 |

代码中的 `"reports"` 代替本次创建的临时名称，表中仅列与选档有关的调用参数。删除模板前，本例已用 `sb.kill()` 释放实例。

## 失败后怎么处理

任一档的创建、更新或删除请求失败，整次调用就失败。服务直接拒绝默认档创建时，SDK 返回该服务错误。多个档的写入已开始后，应用会收到一个 `TemplateOperationError`。已受理的写入可能继续生效。

创建返回 ID 后，各档分别构建。用 `client.Template.get_info(...).template.profiles` 读取每档状态。所有档都是 `ready` 才表示整组就绪。首次构建中为 `building`，更新中为 `updating`。如果某档首次构建失败（`error`）或更新失败（`updateFailed`），可从详情读取该状态及服务返回的 `p.status.reason`。

部分创建失败后，SDK 尝试删除本次获得真实 ID 的档。还有其他档的结果未知或清理失败时保留默认档。更新失败会停止后续提交，已受理的修改保留。删除失败也会停止，已删除的档保持已删除。如果最后删除默认档时丢失回执，需另行核对默认档。

需要核对时，可从捕获的 `TemplateOperationError` 读取以下字段。

| 字段 | 可以核对什么 |
| --- | --- |
| `exc.template_id`、`exc.failed_template_id` | 已知的默认档 ID，以及出错请求已知的目标 ID。尚未取得的值为 `None` |
| `exc.remaining_template_ids`、`exc.missing_sizes` | 已取得且尚未确认删除的真实 ID，以及缺少 ID 的规格。列表缺项可能是暂时不可见 |
| `exc.creation_marker` | 创建结果不明且没拿到 ID 时的本次创建标记 |
| `exc.request_ids`、`exc.causes` | 服务实际给出的相关请求 ID 和底层错误，包含清理错误。第一个底层错误通常也可通过 `exc.__cause__` 取得 |

按创建回执或错误中的原 ID，在同一地域和 Team 的控制台或原生 POP `GetTemplate` 查询每个云模板。缺档时，SDK 的 `Template.get_info` 会返回整体失败。若缺少创建 ID 但取得了 `creation_marker`，用原生 `ListTemplates` 按标签 `abx-profile-set` 找到本次创建的候选，再核对云名和规格。列表暂未查到时稍后再查。只有能确认归属的资源才可单独清理。[控制台管理云模板](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates)

每个写请求只发一次。读取模板详情、模板列表或按模板筛选实例时，遇到 HTTP 429、502、503、504 或临时网络错误，各读请求最多发送三次。第二、三次分别等待 1 秒、2 秒，服务要求更长的 `Retry-After` 时按其等待。超过本次期限即停止。

## RAM 权限

下表各项的 RAM 资源范围均为 `"*"`，请求中填写目标 `team_id`。Sandbox 实例操作还需要所属 Team 的 API Key，可显式传入，也可用 RAM 凭据查询唯一有效且可读取完整值的既有 Key。[Sandbox API 授权元数据](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json)

| 功能 | RAM Action |
| --- | --- |
| 创建多规格模板 | `sandbox:ListTemplates`、`sandbox:CreateTemplate` |
| 创建部分失败后清理已确认创建的档 | `sandbox:DeleteTemplate` |
| 列出模板、按共同标签筛选 | `sandbox:ListTemplates` |
| 按模板名启动实例 | `sandbox:ListTemplates`。指定规格且列表缺少 CPU 或内存时，还需 `sandbox:GetTemplate` |
| 按 ID 查询、选规格或筛选实例，模板只有一档（含用 `[]` 创建的默认档） | `sandbox:GetTemplate` |
| 用默认档 ID 启动默认档 | `sandbox:GetTemplate` |
| 两档及以上，按 ID 查询所有档、从非默认档 ID 选档、从默认档 ID 启动另一档或筛选实例 | `sandbox:GetTemplate`、`sandbox:ListTemplates` |
| 按 ID 更新或删除模板 | `sandbox:GetTemplate`，以及 `sandbox:UpdateTemplate` 或 `sandbox:DeleteTemplate`。两档及以上还需 `sandbox:ListTemplates` |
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
