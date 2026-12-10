# 用同一个模板启动不同规格的实例

创建普通模板时同时填写 CPU 和内存，SDK 会准备多个规格。模板有一个公开名称。创建时填写的 CPU 和内存决定默认档。每次调用 `Sandbox.create` 只启动一台实例。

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

未配置自定义规格时，本例会创建四档。默认档为 1 核、2048 MB，内置三档为 2 核、4096 MB，4 核、8192 MB 和 8 核、16384 MB。相同规格只创建一次。默认档创建成功后，其余各档同时提交。例如另配 10 个不同规格，就并发提交这 10 个创建请求。每档各占一个模板配额，分别构建。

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
| 省略 `cpu` 和 `memory_size` | 有模板读取权限时使用默认档，本例为 1 核、2048 MB。只有 Team Key 且直接传模板 ID 时，使用该 ID 对应的规格 |
| 两项都传 | 按 CPU 和内存查找同一档，使用该档的真实模板 ID。没有这个组合时抛出 `ValueError` |
| 只传一项 | 立即抛出 `ValueError`，不会查询模板或创建实例 |
| 按 `snapshot_name` 恢复 | 沿用快照原规格。指定 CPU 或内存会抛出 `ValueError` |

默认档和所选档都有 ID 时，SDK 就会提交启动请求。若其中一档暂时查不到，抛出 `TemplateOperationError`。其他规格的构建状态不影响这次选择。

如果 `template_id` 是实例服务支持的模板别名，POP 查询可能返回 `TemplateNotFound`。省略规格时，SDK 将传入的标识提交给实例服务一次，返回创建结果或服务错误。指定规格时，SDK 需要查到模板，查询失败会直接返回该错误。

可以传 Team 内唯一的公开名称 `template_name`，或用真实模板 ID 指定规格。这两种用法均需要模板读取权限。只有 Team API Key 时，可省略规格直接传真实 ID 启动该档。此时实例返回的模板标识取自服务。实例 ID 在 `sb.sandbox_id`。创建实例时，`metadata` 的 `abx:profile-default`、`abx:profile-physical` 为保留键。

## 查询、更新和删除模板

| 操作 | 用法 |
| --- | --- |
| 查询各档 | `client.Template.get_info(template_id, team_id=team_id).template.profiles`。可传该模板任一档的 ID。返回的 `template.template_id` 是创建时填写的默认档 ID；`profiles[i].template_id` 是第 i 档自己的 ID。某档构建状态为 `error` 时，查询仍成功返回该状态；创建时声明的某档查不到时，查询抛出 `TemplateOperationError` |
| 列出模板 | `pages = client.Template.list(team_id=team_id)`，用 `pages.next_items()` 读一页。多规格模板按默认档显示一行。`prefix` 按公开名称的前缀匹配，区分大小写。省略或传空字符串时保留符合其他筛选条件的所有模板。带用户标签筛选时，各档都须可见并匹配。`max_results` 限制服务每页读取的模板数。合并后，三页可能分别有 10、5、8 个模板，也可能出现空页。`pages.has_next` 为 `True` 时继续读取 |
| 更新配置 | `client.Template.update(template_id, team_id=team_id, build_config={"image": image})` 更新各档的镜像。按规格清单创建的模板保留各档原有的 CPU 和内存，包括用 `[]` 创建的默认档。普通单规格模板可以修改 CPU 和内存 |
| 筛选实例 | `client.Sandbox.list(team_id=team_id, template_id=template_id).next_items()` 返回从该模板直接启动的实例，固定规格和多规格均可筛选。缺少某档的真实 ID 时，取页抛出 `TemplateOperationError`。每次读取一页。当前页可为空，`pages.has_next` 仍可为 `True`。服务返回的信息不足以判断某台实例是否匹配时，取页抛出 `PreviewUnsupportedError` |
| 删除模板 | `client.Template.delete(template_id, team_id=team_id)`。单规格只删传入的 ID。多规格可传其中任一档的 ID，SDK 删除同一次创建的各档，默认档最后删。传入的 ID 不存在或无权读取时，直接抛出查询错误 |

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

创建、更新、删除只要有一档失败，整次调用就失败。若默认档创建被服务明确拒绝，直接抛出服务错误。多档操作未完成时，抛出 `TemplateOperationError`。可从 `exc.template_id` 读取已知的默认档 ID，从 `exc.__cause__` 读取原始错误（如有）。

```python
from agent_sandbox_sdk import TemplateOperationError

try:
    client.Template.delete(template_id, team_id=team_id)
except TemplateOperationError as exc:
    print(exc.template_id, exc.__cause__)
    raise
```

其他档部分创建失败时，SDK 尝试删除这次已确认创建的档，仍有其他档可能存在时保留默认档。更新遇错停止，先前已成功的修改保留。删除遇错时，已删除的档不会恢复。若默认档的删除请求已经发出、回执未收到，需要按原 ID 确认是否仍然存在。异步调用在已经提交模板写入后被取消时，`TemplateOperationError` 的原因为 `asyncio.CancelledError`。

创建返回 ID 只表示创建请求已受理，不表示构建完成。构建状态用 `Template.get_info` 查询：`building` 可继续等待，`ready` 表示就绪，`error` 表示构建失败，原因见 `p.status.reason`。构建失败是返回数据，不会让 `get_info` 调用本身失败。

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
| 用默认档 ID 并指定默认规格启动 | `sandbox:GetTemplate` |
| 只用已配置的 Team API Key，直接传真实模板 ID 并省略规格 | 无须模板 RAM 权限，使用该 ID 对应的规格 |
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
